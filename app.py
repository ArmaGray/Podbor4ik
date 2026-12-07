import asyncio
import base64
import logging
import os
import re
import time
from io import BytesIO
from aiohttp import web, ClientSession
from PIL import Image
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or ""
).strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GROQ_BASE = "https://api.groq.com/openai/v1"

# В документации Groq vision-модели на 2026 год: qwen/qwen3.8-27b и meta-llama/llama-4-scout-17b-16e-instruct
VISION_MODELS = [
    "qwen/qwen3.8-27b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-models/muse-spark-open"
]

def prepare_jpeg_base64(image_bytes: bytes) -> str:
    img = Image.open(BytesIO(image_bytes)).convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    combined = Image.alpha_composite(bg, img).convert("RGB")
    combined.thumbnail((256, 256))
    out = BytesIO()
    combined.save(out, format="JPEG", quality=85)
    return base64.b64encode(out.getvalue()).decode("utf-8")

def extract_clean_emojis(raw_text: str) -> list[str]:
    clean_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()
    seen = set()
    result = []
    for ch in clean_text:
        code = ord(ch)
        if (0x1F300 <= code <= 0x1FAFF or 0x2600 <= code <= 0x27BF) and ch not in seen:
            seen.add(ch)
            result.append(ch)
    return result[:10]

async def analyze_sticker_image(session: ClientSession, image_bytes: bytes, fallback_emoji: str) -> tuple[list[str], str]:
    b64_img = await asyncio.to_thread(prepare_jpeg_base64, image_bytes)
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    prompt = (
        "Look closely at this sticker/emoji image. Describe its exact facial expression, emotion, gesture, or object "
        "by outputting ONLY 5 to 8 matching standard Unicode emojis in a single row without spaces, text, or explanation."
    )

    last_err = ""
    for model_id in VISION_MODELS:
        payload = {
            "model": model_id,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                    ]
                }
            ],
            "temperature": 0.4,
            "max_completion_tokens": 250
        }
        try:
            async with session.post(f"{GROQ_BASE}/chat/completions", json=payload, headers=headers, timeout=25) as resp:
                if resp.status == 429:
                    await asyncio.sleep(3.0)
                    continue
                if resp.status != 200:
                    err_body = await resp.text()
                    last_err = f"{model_id} HTTP {resp.status}: {err_body[:120]}"
                    continue
                data = await resp.json()
                content = data["choices"][0]["message"]["content"]
                emojis = extract_clean_emojis(content)
                if emojis:
                    return emojis, ""
                last_err = f"{model_id}: пустой список эмодзи"
        except Exception as e:
            last_err = f"{model_id}: {e}"

    return [fallback_emoji or "😊"], last_err

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я рассмотрю КАЖДУЮ картинку с помощью нейросети и подберу индивидуальные смайлики по смыслу!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not GROQ_API_KEY:
        await message.reply("❌ Не задан GROQ_API_KEY в настройках Render.")
        return

    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", message.text)
    if not match:
        await message.reply("Не удалось распознать ссылку на набор.")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Читаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"Не удалось загрузить пак. Ошибка: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Найдено элементов: {total}. Нейросеть смотрит каждую картинку...")

    input_stickers = []
    first_ai_error = ""

    async with ClientSession() as session:
        for idx, item in enumerate(sticker_set.stickers, 1):
            # Скачиваем превью картинки (подходит и для обычных, и для анимированных/видео стикеров)
            target_file = item.thumbnail if item.thumbnail else item
            file_io = BytesIO()
            await bot.download(target_file, destination=file_io)

            matched_emojis, ai_err = await analyze_sticker_image(
                session, file_io.getvalue(), item.emoji or "😊"
            )

            if idx == 1 and ai_err:
                await status_msg.edit_text(
                    f"❌ Нейросеть не смогла распознать картинку:\n`{ai_err}`"
                )
                return

            if ai_err and not first_ai_error:
                first_ai_error = ai_err

            input_stickers.append(
                InputSticker(
                    sticker=item.file_id,
                    format=detect_format(item),
                    emoji_list=matched_emojis
                )
            )

            # Пауза, чтобы не превысить лимит запросов Groq (30 запросов в минуту на бесплатном тарифе)
            await asyncio.sleep(2.1)

            if idx % 5 == 0 or idx == total:
                try:
                    await status_msg.edit_text(
                        f"ИИ просмотрел картинок: {idx} из {total}...\n"
                        f"Последний подбор: {''.join(matched_emojis)}"
                    )
                except Exception:
                    pass

    bot_info = await bot.get_me()
    new_pack_name = f"ai_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = f"{sticker_set.title} (AI)"[:64]

    try:
        first_batch = input_stickers[:50]
        while True:
            try:
                await bot.create_new_sticker_set(
                    user_id=message.from_user.id,
                    name=new_pack_name,
                    title=new_pack_title,
                    stickers=first_batch,
                    sticker_type=sticker_set.sticker_type
                )
                break
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 1)

        extra_list = input_stickers[50:]
        for extra_idx, extra_sticker in enumerate(extra_list, 51):
            while True:
                try:
                    await bot.add_sticker_to_set(
                        user_id=message.from_user.id,
                        name=new_pack_name,
                        sticker=extra_sticker
                    )
                    break
                except TelegramRetryAfter as e:
                    await asyncio.sleep(e.retry_after + 1)

            await asyncio.sleep(1.5)
            if extra_idx % 10 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn = f"\n⚠️ {first_ai_error[:100]}" if first_ai_error else ""
        await status_msg.edit_text(
            f"✅ Готово! Индивидуальный подбор для {total} элементов завершён:\n"
            f"https://t.me/{prefix}/{new_pack_name}{warn}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN is missing!")
        return
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
