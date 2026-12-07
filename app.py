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
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

def prepare_jpeg(image_bytes: bytes) -> str:
    img = Image.open(BytesIO(image_bytes)).convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    combined = Image.alpha_composite(bg, img).convert("RGB")
    combined.thumbnail((256, 256))
    out = BytesIO()
    combined.save(out, format="JPEG", quality=80)
    return base64.b64encode(out.getvalue()).decode("utf-8")

async def find_vision_models(session: ClientSession) -> list[str]:
    url = "https://" + "api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    preferred = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "qwen/qwen3.8-27b",
        "llama-3.2-90b-vision-preview",
        "llama-3.2-11b-vision-preview"
    ]
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                available = {m["id"] for m in data.get("data", []) if "id" in m}
                # Исключаем служебные/аудио/guard модели, которые не понимают картинки
                valid = [
                    m for m in preferred
                    if m in available and "guard" not in m and "whisper" not in m and "orpheus" not in m and "muse" not in m
                ]
                if valid:
                    return valid
    except Exception as e:
        logging.error(f"Models check failed: {e}")
    return ["meta-llama/llama-4-scout-17b-16e-instruct", "qwen/qwen3.8-27b"]

async def analyze_one_sticker(
    idx: int,
    item,
    session: ClientSession,
    models: list[str],
    sem: asyncio.Semaphore
) -> tuple[int, InputSticker, str]:
    async with sem:
        thumb = item.thumbnail if item.thumbnail else item
        file_io = BytesIO()
        await bot.download(thumb, destination=file_io)
        b64_img = await asyncio.to_thread(prepare_jpeg, file_io.getvalue())

        url = "https://" + "api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }

        prompt = (
            "Look at this sticker/emoji. Describe its exact facial expression, emotion, gesture, or object "
            "using ONLY 5 to 8 relevant standard Unicode emojis in a single row. "
            "No text, no spaces, no explanations."
        )

        last_err = ""
        emojis_found = []

        for model_name in models:
            payload = {
                "model": model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                        ]
                    }
                ],
                "temperature": 0.2,
                "max_tokens": 120
            }

            for attempt in range(3):
                try:
                    async with session.post(url, json=payload, headers=headers, timeout=25) as resp:
                        if resp.status == 429:
                            retry_after = float(resp.headers.get("Retry-After", 3.0))
                            await asyncio.sleep(min(retry_after, 8.0))
                            continue
                        if resp.status != 200:
                            err_body = await resp.text()
                            last_err = f"{model_name} HTTP {resp.status}: {err_body[:100]}"
                            break

                        data = await resp.json()
                        raw_text = data["choices"][0]["message"]["content"]
                        clean_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL).strip()

                        seen = set()
                        for ch in clean_text:
                            if ord(ch) > 1000 and ch not in seen:
                                seen.add(ch)
                                emojis_found.append(ch)
                        if emojis_found:
                            break
                except Exception as e:
                    last_err = str(e)
                    await asyncio.sleep(1.5)

            if emojis_found:
                break

        if not emojis_found:
            fallback = item.emoji if item.emoji else "😀"
            emojis_found = [fallback]

        fmt = "animated" if item.is_animated else ("video" if item.is_video else "static")
        sticker_obj = InputSticker(
            sticker=item.file_id,
            format=fmt,
            emoji_list=emojis_found[:10]
        )
        return idx, sticker_obj, ("" if len(emojis_found) > 1 else last_err)

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я быстро и точно подберу индивидуальные смайлики для каждой картинки!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Запускаю параллельный анализ ИИ...")

    async with ClientSession() as session:
        models = await find_vision_models(session)
        # Ограничиваем до 3 одновременных запросов, чтобы ускорить в 3 раза и не упереться в лимит Groq
        sem = asyncio.Semaphore(3)
        tasks = [
            asyncio.create_task(analyze_one_sticker(idx, item, session, models, sem))
            for idx, item in enumerate(sticker_set.stickers, 1)
        ]

        results = []
        first_err = ""
        completed = 0

        for coro in asyncio.as_completed(tasks):
            res = await coro
            results.append(res)
            completed += 1
            if res[2] and not first_err:
                first_err = res[2]
            if completed % 10 == 0 or completed == total:
                try:
                    await status_msg.edit_text(f"Распознано картинок: {completed} из {total}...")
                except Exception:
                    pass

    results.sort(key=lambda x: x[0])
    input_stickers = [r[1] for r in results]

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
            await asyncio.sleep(0.5)

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n\n⚠️ Замечание: {first_err}" if first_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Индивидуальный подбор для {total} элементов завершён:\n"
            f"https://t.me/{prefix}/{new_pack_name}{warn_text}"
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
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
