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

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

MODELS = [
    "google/gemini-2.0-flash-lite-preview-02-05:free",
    "google/gemini-2.0-flash-exp:free",
    "qwen/qwen2.5-vl-72b-instruct:free",
]

async def get_emojis_from_ai(session: ClientSession, image_bytes: bytes) -> tuple[list[str], str]:
    b64_img = base64.b64encode(image_bytes).decode("utf-8")
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    last_err = ""
    for model_name in MODELS:
        try:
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
            async with session.post(url, json=payload, headers=headers, timeout=25) as resp:
                if resp.status != 200:
                    err_text = await resp.text()
                    last_err = f"{model_name} HTTP {resp.status}: {err_text[:100]}"
                    continue
                data = await resp.json()
                text = data["choices"][0]["message"]["content"].strip()
                seen = set()
                unique_emojis = []
                for ch in text:
                    if ord(ch) > 1000 and ch not in seen:
                        seen.add(ch)
                        unique_emojis.append(ch)
                if unique_emojis:
                    return unique_emojis[:10], ""
                last_err = f"{model_name}: empty response"
        except Exception as e:
            last_err = f"{model_name}: {e}"
    return ["😀"], last_err

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...)."
        + chr(10)
        + chr(10)
        + "Я сделаю копию без обрезок и подберу до 10 стандартных эмодзи к каждому элементу!"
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
                    f"❌ Ошибка OpenRouter:\n`{ai_err}`\n\n"
                    "Проверьте переменную OPENROUTER_API_KEY в настройках Render!"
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
