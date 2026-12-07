import asyncio
import base64
import logging
import os
import re
import time
from io import BytesIO
from PIL import Image
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная окружения BOT_TOKEN!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GROQ_URL = "https://" + "api.groq.com" + "/openai/v1/chat/completions"
GROQ_MODELS_URL = "https://" + "api.groq.com" + "/openai/v1/models"

PREFERRED_VISION_MODELS = [
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.2-90b-vision-preview",
    "llama-3.2-11b-vision-preview",
]

CACHED_MODEL: str | None = None

def prepare_jpeg_base64(image_bytes: bytes) -> str:
    img = Image.open(BytesIO(image_bytes)).convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    combined = Image.alpha_composite(bg, img).convert("RGB")
    combined.thumbnail((512, 512))
    out = BytesIO()
    combined.save(out, format="JPEG", quality=85)
    return base64.b64encode(out.getvalue()).decode("utf-8")

async def resolve_vision_model(session: ClientSession) -> tuple[str | None, str]:
    global CACHED_MODEL
    if CACHED_MODEL:
        return CACHED_MODEL, ""

    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(GROQ_MODELS_URL, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                err = await resp.text()
                return None, f"Ошибка списка моделей HTTP {resp.status}: {err[:150]}"
            data = await resp.json()
            available = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
            logging.info("Available Groq models: %s", available)

            for candidate in PREFERRED_VISION_MODELS:
                if candidate in available:
                    CACHED_MODEL = candidate
                    return CACHED_MODEL, ""

            for mid in available:
                low = mid.lower()
                if ("vision" in low or "llama-4" in low or "scout" in low or "maverick" in low or "vl" in low) and "guard" not in low:
                    CACHED_MODEL = mid
                    return CACHED_MODEL, ""

            return None, f"Нет доступных vision-моделей. Доступны: {', '.join(available[:10])}"
    except Exception as e:
        return None, str(e)

async def get_emojis_from_ai(session: ClientSession, image_bytes: bytes) -> tuple[list[str], str]:
    if not GROQ_API_KEY:
        return ["😀"], "Ключ GROQ_API_KEY не задан в настройках Render!"

    model_name, model_err = await resolve_vision_model(session)
    if not model_name:
        return ["😀"], model_err

    try:
        b64_img = await asyncio.to_thread(prepare_jpeg_base64, image_bytes)
    except Exception as e:
        return ["😀"], f"Ошибка картинки: {e}"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "temperature": 0.2,
        "max_tokens": 60,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Look at this sticker or emoji (consider both image and any text on it). "
                            "Reply with ONLY 5 to 10 most fitting standard Unicode emojis in a single row "
                            "without spaces, words, numbers, or punctuation."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}
                    }
                ]
            }
        ]
    }

    try:
        async with session.post(GROQ_URL, json=payload, headers=headers, timeout=25) as resp:
            if resp.status == 429:
                return ["😀"], "RATE_LIMIT"
            if resp.status != 200:
                err_text = await resp.text()
                return ["😀"], f"{model_name} HTTP {resp.status}: {err_text[:180]}"

            data = await resp.json()
            text = (data["choices"][0]["message"]["content"] or "").strip()
            seen = set()
            unique_emojis = []
            for ch in text:
                if ord(ch) > 1000 and ch not in seen and ch not in ("\u200d", "\ufe0f"):
                    seen.add(ch)
                    unique_emojis.append(ch)
            if unique_emojis:
                return unique_emojis[:10], ""
            return ["😀"], f"Пустой ответ от {model_name}: {text[:50]}"
    except Exception as e:
        return ["😀"], f"{model_name}: {e}"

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
        "Я сделаю копию без обрезок и подберу до 10 стандартных эмодзи к каждому элементу!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подбираю эмодзи через ИИ...")

    input_stickers = []
    first_ai_error = ""

    async with ClientSession() as session:
        for idx, item in enumerate(sticker_set.stickers, 1):
            thumb = item.thumbnail if item.thumbnail else item
            file_io = BytesIO()
            await bot.download(thumb, destination=file_io)
            raw_bytes = file_io.getvalue()

            matched_emojis, ai_err = await get_emojis_from_ai(session, raw_bytes)

            if ai_err == "RATE_LIMIT":
                await asyncio.sleep(5.0)
                matched_emojis, ai_err = await get_emojis_from_ai(session, raw_bytes)

            if idx == 1 and ai_err and ai_err != "RATE_LIMIT":
                await status_msg.edit_text(
                    f"❌ Ошибка Groq API:\n`{ai_err}`"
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

            await asyncio.sleep(1.5)

            if idx % 10 == 0 or idx == total:
                try:
                    await status_msg.edit_text(f"Обработано ИИ: {idx} из {total}...")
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
                    try:
                        await status_msg.edit_text(
                            f"Пауза Telegram {e.retry_after} сек. на элементе {extra_idx} из {total}..."
                        )
                    except Exception:
                        pass
                    await asyncio.sleep(e.retry_after + 1)

            await asyncio.sleep(1.5)
            if extra_idx % 10 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n\n⚠️ Замечание: {first_ai_error[:150]}" if first_ai_error else ""
        await status_msg.edit_text(
            f"✅ Готово! Клон пака создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is live!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
