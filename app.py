import asyncio
import base64
import logging
import os
import re
import time
from io import BytesIO
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()

if not BOT_TOKEN:
    logging.error("CRITICAL: BOT_TOKEN is not set in Render Environment Variables!")
if not OPENROUTER_API_KEY:
    logging.error("CRITICAL: OPENROUTER_API_KEY is not set in Render Environment Variables!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

OPENROUTER_HOST = "openrouter.ai"
OPENROUTER_PATH = "/api/v1/chat/completions"

FREE_MODELS = [
    "google/gemini-2.0-flash-lite-preview-02-05:free",
    "google/gemini-2.0-flash-exp:free",
    "qwen/qwen2.5-vl-72b-instruct:free",
]

async def get_emojis_from_ai(session: ClientSession, image_bytes: bytes) -> tuple[list[str], str]:
    if not OPENROUTER_API_KEY:
        return ["😀"], "OPENROUTER_API_KEY не задан в Render"

    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    url = f"https://{OPENROUTER_HOST}{OPENROUTER_PATH}"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    last_error = ""
    for model_name in FREE_MODELS:
        payload = {
            "model": model_name,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Look at this sticker or emoji (consider both image and text). "
                                "Return ONLY 5 to 10 most fitting standard Unicode emojis in a row "
                                "without spaces, words, or punctuation."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/webp;base64,{b64_img}"},
                        },
                    ],
                }
            ],
        }
        try:
            async with session.post(url, json=payload, headers=headers, timeout=25) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    choices = data.get("choices") or []
                    if choices:
                        text = (choices[0].get("message", {}).get("content") or "").strip()
                        seen = set()
                        unique_emojis = []
                        for ch in text:
                            if ord(ch) > 1000 and ch not in seen:
                                seen.add(ch)
                                unique_emojis.append(ch)
                        if unique_emojis:
                            return unique_emojis[:10], ""
                        last_error = f"{model_name}: пустой ответ"
                    else:
                        last_error = f"{model_name}: нет choices в ответе"
                else:
                    err_text = await resp.text()
                    last_error = f"{model_name} HTTP {resp.status}: {err_text[:100]}"
        except Exception as e:
            last_error = f"{model_name}: {e}"

    return ["😀"], last_error or "Не удалось получить ответ ни от одной модели"

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    logging.info(f"Received /start from user {message.from_user.id}")
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).

"
        "Я сделаю копию без обрезок и подберу до 10 стандартных эмодзи к каждому элементу!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    logging.info(f"Received pack link from user {message.from_user.id}: {message.text}")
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Проверяю ИИ и подбираю эмодзи...")

    input_stickers = []
    first_ai_error = ""

    async with ClientSession() as session:
        for idx, item in enumerate(sticker_set.stickers, 1):
            thumb = item.thumbnail if item.thumbnail else item
            file_io = BytesIO()
            await bot.download(thumb, destination=file_io)

            matched_emojis, ai_err = await get_emojis_from_ai(session, file_io.getvalue())

            if idx == 1 and ai_err:
                await status_msg.edit_text(
                    f"❌ Ошибка OpenRouter на первом элементе:
`{ai_err}`

"
                    "Проверьте переменную OPENROUTER_API_KEY в Render!"
                )
                return

            if ai_err and not first_ai_error:
                first_ai_error = ai_err

            input_stickers.append(
                InputSticker(
                    sticker=item.file_id,
                    format=detect_format(item),
                    emoji_list=matched_emojis,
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
                    sticker_type=sticker_set.sticker_type,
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
                        sticker=extra_sticker,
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
        warn_text = f"\n\n⚠️ Предупреждение ИИ: {first_ai_error[:150]}" if first_ai_error else ""
        await status_msg.edit_text(
            f"✅ Готово! Клон пака создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
        )

    except Exception as e:
        logging.exception("Error while creating sticker set")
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
    logging.info(f"Web server listening on port {port}")

async def main():
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    me = await bot.get_me()
    logging.info(f"Bot @{me.username} started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
