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
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or ""
).strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GROQ_URL = "https://" + "api.groq.com" + "/openai/v1/chat/completions"

# На бесплатном тарифе Groq сейчас доступны текстовые модели (qwen/qwen3.8-27b, openai/gpt-oss-120b),
# поэтому используем исходный эмодзи стикера и название пака для подбора 5-10 точных эмодзи через Groq.
MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
]


async def get_emojis_from_groq(session: ClientSession, base_emoji: str, pack_title: str) -> tuple[list[str], str]:
    if not GROQ_API_KEY:
        return [base_emoji or "😀"], "Переменная GROQ_API_KEY не задана в настройках Render!"

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    prompt = (
        f"Sticker pack theme: '{pack_title}'. Base emoji of this sticker: {base_emoji}. "
        "Return ONLY 5 to 10 most fitting and closely related standard Unicode emojis in a single row "
        "without spaces, words, explanations, or punctuation. Start with the base emoji."
    )

    last_error = "Неизвестная ошибка"

    for model_name in MODELS:
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.4,
            "max_tokens": 60,
        }
        try:
            async with session.post(GROQ_URL, json=payload, headers=headers, timeout=20) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    text = (data["choices"][0]["message"]["content"] or "").strip()
                    seen = set()
                    unique_emojis = []
                    if base_emoji:
                        seen.add(base_emoji)
                        unique_emojis.append(base_emoji)
                    for ch in text:
                        if ord(ch) > 1000 and ch not in seen and ch not in {"\ufe0f", "\u200d"}:
                            seen.add(ch)
                            unique_emojis.append(ch)
                    if len(unique_emojis) >= 2:
                        return unique_emojis[:10], ""
                    last_error = f"{model_name}: пустой ответ"
                elif resp.status == 429:
                    await asyncio.sleep(3)
                    last_error = f"{model_name}: лимит запросов (429)"
                else:
                    err_text = await resp.text()
                    last_error = f"{model_name} HTTP {resp.status}: {err_text[:150]}"
        except Exception as e:
            last_error = f"{model_name}: {e}"

    return [base_emoji or "😀"], last_error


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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подбираю эмодзи через Groq...")

    input_stickers = []
    first_ai_error = ""
    cache: dict[str, list[str]] = {}

    async with ClientSession() as session:
        for idx, item in enumerate(sticker_set.stickers, 1):
            base_emoji = item.emoji or "😀"

            if base_emoji in cache:
                matched_emojis = cache[base_emoji]
                ai_err = ""
            else:
                matched_emojis, ai_err = await get_emojis_from_groq(session, base_emoji, sticker_set.title)
                if not ai_err:
                    cache[base_emoji] = matched_emojis
                await asyncio.sleep(1.2)

            if idx == 1 and ai_err:
                await status_msg.edit_text(
                    f"❌ Ошибка Groq API:\n`{ai_err}`\n\n"
                    "Проверьте переменную GROQ_API_KEY в настройках Render!"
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
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN is not set!")
        return
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
