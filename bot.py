import os
import io
import re
import gzip
import json
import asyncio
import logging
from typing import List, Tuple, Optional

from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, BufferedInputFile, InputSticker
from aiogram.filters import CommandStart
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from PIL import Image
import google.generativeai as genai

# ================= КОНФИГУРАЦИЯ =================
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")

# Лимит параллельных запросов (защита от FloodWait и таймаутов)
MAX_CONCURRENT_AI = 10
MAX_CONCURRENT_TG = 5

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Настройка Gemini 2.5 Flash (максимальная скорость и точность распознавания)
genai.configure(api_key=GEMINI_API_KEY)
ai_model = genai.GenerativeModel("gemini-2.5-flash")

router = Router()
ai_semaphore = asyncio.Semaphore(MAX_CONCURRENT_AI)
tg_semaphore = asyncio.Semaphore(MAX_CONCURRENT_TG)


def render_sticker_to_png(file_bytes: bytes, is_animated: bool, is_video: bool) -> Optional[bytes]:
    """
    Извлекает статичный PNG-кадр из стикера (WEBP, TGS) для отправки в нейросеть.
    """
    try:
        if is_animated:
            # Распаковка TGS (gzip JSON Lottie) и извлечение базового кадра или рендер
            raw_json = gzip.decompress(file_bytes).decode("utf-8")
            # Если установлен rlottie-python / cairosvg, можно рендерить полноценно,
            # здесь используем fallback-извлечение встроенных ассетов или базовую отрисовку
            data = json.loads(raw_json)
            for asset in data.get("assets", []):
                p = asset.get("p", "")
                if p.startswith("data:image/"):
                    import base64
                    b64_data = p.split(",", 1)[1]
                    img = Image.open(io.BytesIO(base64.b64decode(b64_data))).convert("RGBA")
                    img.thumbnail((256, 256))
                    out = io.BytesIO()
                    img.save(out, format="PNG")
                    return out.getvalue()
            return None
        elif not is_video:
            img = Image.open(io.BytesIO(file_bytes)).convert("RGBA")
            # Белый фон для лучшего распознавания темных иконок
            bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
            bg.paste(img, (0, 0), img)
            bg = bg.convert("RGB")
            bg.thumbnail((256, 256))
            out = io.BytesIO()
            bg.save(out, format="PNG")
            return out.getvalue()
    except Exception as e:
        logger.warning(f"Ошибка конвертации превью для ИИ: {e}")
    return None


async def pick_emojis_via_ai(image_bytes: Optional[bytes], fallback_emoji: str) -> List[str]:
    """
    Подбирает 1-2 стандартных эмодзи по изображению с помощью Gemini.
    """
    if not image_bytes:
        return [fallback_emoji] if fallback_emoji else ["😀"]

    prompt = (
        "Посмотри на этот кастомный эмодзи или иконку. "
        "Подбери 1 или максимум 2 самых точных стандартных Unicode-эмодзи для подсказок в Telegram. "
        "Верни ТОЛЬКО сами символы эмодзи подряд без пробелов, запятых, слов и пояснений. "
        "Пример ответа: 🔥❤️ или 🚀"
    )

    async with ai_semaphore:
        try:
            image_part = {"mime_type": "image/png", "data": image_bytes}
            response = await asyncio.to_thread(
                ai_model.generate_content,
                [prompt, image_part],
                generation_config={"temperature": 0.2, "max_output_tokens": 15}
            )
            text = (response.text or "").strip()
            # Фильтрация: оставляем только валидные символы эмодзи (убираем буквы/цифры/пробелы)
            cleaned = re.sub(r"[a-zA-Zа-яА-Я0-9\s.,!?:;\-_()\[\]{}\"']+", "", text)
            emojis = list(cleaned)
            # Ограничиваем строго 1-2 эмодзи
            unique_emojis = []
            for ch in emojis:
                if ch not in unique_emojis and ord(ch) > 0x2000:
                    unique_emojis.append(ch)
                if len(unique_emojis) == 2:
                    break
            if unique_emojis:
                return unique_emojis
        except Exception as e:
            logger.error(f"Ошибка ИИ при подборе эмодзи: {e}")

    return [fallback_emoji] if fallback_emoji else ["😀"]


async def process_single_sticker(
    bot: Bot,
    sticker,
    index: int
) -> Tuple[int, Optional[InputSticker], str]:
    """
    Скачивает стикер, подбирает 1-2 эмодзи и формирует InputSticker.
    """
    async with tg_semaphore:
        try:
            file_info = await bot.get_file(sticker.file_id)
            file_io = io.BytesIO()
            await bot.download_file(file_info.file_path, destination=file_io)
            raw_bytes = file_io.getvalue()
        except Exception as e:
            logger.error(f"Не удалось скачать стикер #{index}: {e}")
            return index, None, ""

    # Определяем формат
    if sticker.is_animated:
        fmt = "animated"
        ext = "tgs"
    elif sticker.is_video:
        fmt = "video"
        ext = "webm"
    else:
        fmt = "static"
        ext = "webp"

    # Рендерим превью для нейросети и подбираем 1-2 эмодзи
    png_preview = render_sticker_to_png(raw_bytes, sticker.is_animated, sticker.is_video)
    matched_emojis = await pick_emojis_via_ai(png_preview, sticker.emoji or "😀")

    input_sticker = InputSticker(
        sticker=BufferedInputFile(raw_bytes, filename=f"emoji_{index}.{ext}"),
        emoji_list=matched_emojis,
        format=fmt
    )
    return index, input_sticker, "".join(matched_emojis)


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Отправь мне любой кастомный эмодзи из нужного набора или ссылку вида `https://t.me/addemoji/...`.
"
        "Я мгновенно подберу к каждому элементу 1–2 стандартных эмодзи через нейросеть и выпущу клон набора без задержек.",
        parse_mode="Markdown"
    )


@router.message()
async def handle_clone_request(message: Message, bot: Bot):
    set_name = None

    # 1. Проверка, прислал ли пользователь кастомный эмодзи в тексте
    if message.entities:
        for ent in message.entities:
            if ent.type == "custom_emoji" and ent.custom_emoji_id:
                stickers = await bot.get_custom_emoji_stickers([ent.custom_emoji_id])
                if stickers:
                    set_name = stickers[0].set_name
                    break

    # 2. Проверка, прислал ли пользователь обычный стикер
    if not set_name and message.sticker:
        set_name = message.sticker.set_name

    # 3. Проверка ссылки на набор (t.me/addemoji/NAME или t.me/addstickers/NAME)
    if not set_name and message.text:
        match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", message.text)
        if match:
            set_name = match.group(1)

    if not set_name:
        await message.answer("Не удалось определить набор. Пришли кастомный эмодзи из пака или ссылку на него.")
        return

    status_msg = await message.answer(f"⏳ Загружаю набор `{set_name}` и запускаю параллельный подбор эмодзи...", parse_mode="Markdown")

    try:
        sticker_set = await bot.get_sticker_set(set_name)
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка получения набора: {e}")
        return

    stickers = sticker_set.stickers
    total = len(stickers)
    if total == 0:
        await status_msg.edit_text("❌ Набор пуст.")
        return

    # Параллельная обработка всех стикеров (скачивание + ИИ-подбор 1-2 эмодзи)
    tasks = [process_single_sticker(bot, st, idx) for idx, st in enumerate(stickers)]
    results = await asyncio.gather(*tasks)

    # Сортируем по исходному порядку
    results.sort(key=lambda x: x[0])
    prepared_stickers: List[InputSticker] = [r[1] for r in results if r[1] is not None]

    if not prepared_stickers:
        await status_msg.edit_text("❌ Не удалось обработать ни один элемент набора.")
        return

    bot_info = await bot.get_me()
    new_set_name = f"clone_{os.urandom(4).hex()}_by_{bot_info.username}"
    new_title = f"{sticker_set.title} (Smart Clone)"
    sticker_type = sticker_set.sticker_type  # "custom_emoji" или "regular"

    await status_msg.edit_text(f"⚡ Нейросеть подобрала эмодзи для {len(prepared_stickers)}/{total} элементов. Создаю набор...")

    # Создание нового набора (первые стикеры передаются сразу при создании)
    # Telegram API позволяет передать до 50 стикеров сразу в create_new_sticker_set
    first_batch = prepared_stickers[:50]
    remaining = prepared_stickers[50:]

    try:
        await bot.create_new_sticker_set(
            user_id=message.from_user.id,
            name=new_set_name,
            title=new_title,
            stickers=first_batch,
            sticker_type=sticker_type
        )
    except TelegramRetryAfter as e:
        await asyncio.sleep(e.retry_after)
        await bot.create_new_sticker_set(
            user_id=message.from_user.id,
            name=new_set_name,
            title=new_title,
            stickers=first_batch,
            sticker_type=sticker_type
        )
    except TelegramBadRequest as e:
        await status_msg.edit_text(f"❌ Ошибка Telegram при создании пака: {e.message}")
        return

    # Если в наборе больше 50 элементов — добавляем остальные без искусственных пауз
    for st in remaining:
        while True:
            try:
                await bot.add_sticker_to_set(
                    user_id=message.from_user.id,
                    name=new_set_name,
                    sticker=st
                )
                break
            except TelegramRetryAfter as e:
                # Спим только если сам Telegram вернул FloodWait
                await asyncio.sleep(e.retry_after)
            except Exception as e:
                logger.error(f"Ошибка добавления стикера в пак: {e}")
                break

    link_prefix = "addemoji" if sticker_type == "custom_emoji" else "addstickers"
    await status_msg.edit_text(
        f"✅ **Готово без задержек!**

"
        f"📦 Элементов: **{len(prepared_stickers)}**
"
        f"🔗 Ссылка на клон: https://t.me/{link_prefix}/{new_set_name}",
        parse_mode="Markdown"
    )


async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
