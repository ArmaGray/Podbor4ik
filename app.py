import asyncio
import os
import re
import time
from io import BytesIO
from aiohttp import web
from PIL import Image
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InputSticker
from google import genai

BOT_TOKEN = "9092859378:AAGPqSEUtmrVcIe4xv5rf7LjBGPtP79X8Yo"
GEMINI_API_KEY = "AQ.Ab8RN6K7oO88qLpcJgD_a8yX6ycBDooBzG3PpK14fT2bn48YRQ"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai_client = genai.Client(api_key=GEMINI_API_KEY)

def get_emojis_from_ai(image_bytes: bytes) -> tuple[list[str], str | None]:
    try:
        img = Image.open(BytesIO(image_bytes))
        prompt = (
            "Look at this sticker or emoji (consider both image and text). "
            "Return ONLY 5 to 10 most fitting standard Unicode emojis in a row "
            "without spaces, words, or punctuation."
        )
        response = ai_client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=[prompt, img]
        )
        text = response.text.strip()
        seen = set()
        unique_emojis = []
        for ch in text:
            if ord(ch) > 1000 and ch not in seen:
                seen.add(ch)
                unique_emojis.append(ch)
        if unique_emojis:
            return unique_emojis[:10], None
        return ["😀"], "Empty AI response"
    except Exception as e:
        print(f"AI Error: {e}")
        return ["😀"], str(e)

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подбираю до 10 эмодзи на каждый...")

    input_stickers = []
    first_error = None

    for idx, item in enumerate(sticker_set.stickers, 1):
        thumb = item.thumbnail if item.thumbnail else item
        file_io = BytesIO()
        await bot.download(thumb, destination=file_io)

        matched_emojis, err = await asyncio.to_thread(get_emojis_from_ai, file_io.getvalue())
        if err and not first_error:
            first_error = err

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
                await status_msg.edit_text(f"Обработано {idx} из {total}...")
            except Exception:
                pass

    bot_info = await bot.get_me()
    new_pack_name = f"ai_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = f"{sticker_set.title} (AI)"[:64]

    try:
        first_batch = input_stickers[:50]
        await bot.create_new_sticker_set(
            user_id=message.from_user.id,
            name=new_pack_name,
            title=new_pack_title,
            stickers=first_batch,
            sticker_type=sticker_set.sticker_type
        )

        for extra_sticker in input_stickers[50:]:
            await bot.add_sticker_to_set(
                user_id=message.from_user.id,
                name=new_pack_name,
                sticker=extra_sticker
            )

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        result_text = f"Готово! Клон пака создан:\nhttps://t.me/{prefix}/{new_pack_name}"
        if first_error:
            result_text += f"\n\nВнимание: часть элементов получила стандартный смайл из-за ошибки ИИ: {first_error[:200]}"
        await status_msg.edit_text(result_text)

    except Exception as e:
        await status_msg.edit_text(f"Ошибка при сборке пака:\n{e}")

async def health_check(request):
    return web.Response(text="Bot is running 24/7!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    await start_web_server()
    print("Bot started successfully 24/7!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
