import os
import re
import time
import asyncio
import logging
import traceback
from io import BytesIO
from typing import List, Optional, Tuple

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message, InputSticker, BufferedInputFile
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from PIL import Image

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

router = Router()

# Карта подбора 1-2 точных стандартных эмодзи по исходному эмодзи или смыслу
EMOJI_FALLBACK_MAP = {
    "😀": ["😀", "😊"], "😃": ["😃", "😄"], "😄": ["😄", "😁"], "😁": ["😁", "😆"],
    "😆": ["😆", "😂"], "😅": ["😅", "😂"], "🤣": ["🤣", "😂"], "😂": ["😂", "🤣"],
    "🙂": ["🙂", "😊"], "🙃": ["🙃", "😜"], "😉": ["😉", "😏"], "😊": ["😊", "🥰"],
    "😇": ["😇", "✨"], "🥰": ["🥰", "❤️"], "😍": ["😍", "❤️"], "🤩": ["🤩", "✨"],
    "😘": ["😘", "❤️"], "😗": ["😗", "😚"], "😚": ["😚", "🥰"], "😙": ["😙", "😊"],
    "😋": ["😋", "🤤"], "😛": ["😛", "😜"], "😜": ["😜", "🤪"], "🤪": ["🤪", "😜"],
    "😝": ["😝", "😆"], "🤑": ["🤑", "💸"], "🤗": ["🤗", "❤️"], "🤭": ["🤭", "🤫"],
    "🤫": ["🤫", "🤐"], "🤔": ["🤔", "🧐"], "🤐": ["🤐", "😶"], "🤨": ["🤨", "🧐"],
    "😐": ["😐", "😶"], "😑": ["😑", "😒"], "😶": ["😶", "🌫️"], "😏": ["😏", "😎"],
    "😒": ["😒", "🙄"], "🙄": ["🙄", "😒"], "😬": ["😬", "😅"], "😮‍💨": ["😮‍💨", "💨"],
    "🤥": ["🤥", "🤡"], "😌": ["😌", "✨"], "😔": ["😔", "😢"], "😪": ["😪", "😴"],
    "🤤": ["🤤", "😋"], "😴": ["😴", "💤"], "😷": ["😷", "🤒"], "🤒": ["🤒", "🌡️"],
    "🤕": ["🤕", "🩹"], "🤢": ["🤢", "🤮"], "🤮": ["🤮", "🤢"], "🤧": ["🤧", "🤒"],
    "🥵": ["🥵", "🔥"], "🥶": ["🥶", "❄️"], "🥴": ["🥴", "😵‍💫"], "😵": ["😵", "💫"],
    "😵‍💫": ["😵‍💫", "🌀"], "🤯": ["🤯", "💥"], "🤠": ["🤠", "🐎"], "🥳": ["🥳", "🎉"],
    "😎": ["😎", "🔥"], "🤓": ["🤓", "📚"], "🧐": ["🧐", "🔍"], "😕": ["😕", "😟"],
    "😟": ["😟", "😔"], "🙁": ["🙁", "☹️"], "☹️": ["☹️", "😢"], "😮": ["😮", "😲"],
    "😯": ["😯", "😮"], "😲": ["😲", "😱"], "😳": ["😳", "🙈"], "🥺": ["🥺", "🥹"],
    "🥹": ["🥹", "🥺"], "😦": ["😦", "😨"], "😧": ["😧", "😰"], "😨": ["😨", "😱"],
    "😰": ["😰", "😥"], "😥": ["😥", "😢"], "😢": ["😢", "😭"], "😭": ["😭", "😢"],
    "😱": ["😱", "😨"], "😖": ["😖", "😣"], "😣": ["😣", "😫"], "😞": ["😞", "😔"],
    "😓": ["😓", "😥"], "😩": ["😩", "😫"], "😫": ["😫", "😩"], "🥱": ["🥱", "😴"],
    "😤": ["😤", "😠"], "😡": ["😡", "🤬"], "😠": ["😠", "😤"], "🤬": ["🤬", "😡"],
    "😈": ["😈", "🔥"], "👿": ["👿", "💢"], "💀": ["💀", "☠️"], "☠️": ["☠️", "💀"],
    "💩": ["💩", "🤡"], "🤡": ["🤡", "🎭"], "👹": ["👹", "👺"], "👺": ["👺", "👹"],
    "👻": ["👻", "🎃"], "👽": ["👽", "🛸"], "👾": ["👾", "🎮"], "🤖": ["🤖", "⚙️"],
    "😺": ["😺", "🐱"], "😸": ["😸", "🐱"], "😹": ["😹", "😂"], "😻": ["😻", "❤️"],
    "😼": ["😼", "🐱"], "😽": ["😽", "🐱"], "🙀": ["🙀", "😱"], "😿": ["😿", "😢"],
    "😾": ["😾", "😠"], "❤️": ["❤️", "💖"], "🧡": ["🧡", "❤️"], "💛": ["💛", "✨"],
    "💚": ["💚", "🍀"], "💙": ["💙", "💎"], "💜": ["💜", "🔮"], "🖤": ["🖤", "🥀"],
    "🤍": ["🤍", "🕊️"], "🤎": ["🤎", "🧸"], "💔": ["💔", "😢"], "❤️‍🔥": ["❤️‍🔥", "🔥"],
    "💕": ["💕", "❤️"], "💞": ["💞", "💖"], "💓": ["💓", "❤️"], "💗": ["💗", "💖"],
    "💖": ["💖", "✨"], "💘": ["💘", "❤️"], "💝": ["💝", "🎁"], "🔥": ["🔥", "⚡"],
    "✨": ["✨", "⭐"], "⭐": ["⭐", "✨"], "🌟": ["🌟", "✨"], "💫": ["💫", "✨"],
    "💥": ["💥", "🔥"], "💢": ["💢", "😤"], "💦": ["💦", "💧"], "💨": ["💨", "🌪️"],
    "👍": ["👍", "👌"], "👎": ["👎", "🙅"], "👌": ["👌", "👍"], "✌️": ["✌️", "😎"],
    "🤞": ["🤞", "🍀"], "🤟": ["🤟", "🤘"], "🤘": ["🤘", "🔥"], "🤙": ["🤙", "😎"],
    "👏": ["👏", "🎉"], "🙌": ["🙌", "🎉"], "👐": ["👐", "🤗"], "🤲": ["🤲", "🙏"],
    "🤝": ["🤝", "👍"], "🙏": ["🙏", "✨"], "💪": ["💪", "🔥"], "🧠": ["🧠", "💡"],
    "👀": ["👀", "👁️"], "👁️": ["👁️", "👀"], "💋": ["💋", "❤️"], "👑": ["👑", "💎"],
    "💎": ["💎", "✨"], "🎉": ["🎉", "🥳"], "🎊": ["🎊", "🎉"], "🎁": ["🎁", "🎀"],
    "🎈": ["🎈", "🎉"], "🏆": ["🏆", "🥇"], "🥇": ["🥇", "🏆"], "🎮": ["🎮", "🕹️"],
    "🎲": ["🎲", "🎰"], "🎯": ["🎯", "🔥"], "🎵": ["🎵", "🎶"], "🎶": ["🎶", "🎵"],
    "🐶": ["🐶", "🐾"], "🐱": ["🐱", "🐾"], "🐭": ["🐭", "🧀"], "🐹": ["🐹", "🐾"],
    "🐰": ["🐰", "🥕"], "🦊": ["🦊", "🍂"], "🐻": ["🐻", "🍯"], "🐼": ["🐼", "🎋"],
    "🐨": ["🐨", "🌿"], "🐯": ["🐯", "🔥"], "🦁": ["🦁", "👑"], "🐮": ["🐮", "🥛"],
    "🐷": ["🐷", "🐽"], "🐸": ["🐸", "🌿"], "🐵": ["🐵", "🍌"], "🙈": ["🙈", "😳"],
    "🙉": ["🙉", "🙊"], "🙊": ["🙊", "🤫"], "🐔": ["🐔", "🥚"], "🐧": ["🐧", "❄️"],
    "🐦": ["🐦", "🪶"], "🐤": ["🐤", "🐣"], "🦆": ["🦆", "💧"], "🦅": ["🦅", "🪶"],
    "🦉": ["🦉", "🌙"], "🦇": ["🦇", "🌙"], "🐺": ["🐺", "🌙"], "🐗": ["🐗", "🌲"],
    "🐴": ["🐴", "🐎"], "🦄": ["🦄", "✨"], "🐝": ["🐝", "🍯"], "🐛": ["🐛", "🌿"],
    "🦋": ["🦋", "✨"], "🐌": ["🐌", "🌿"], "🐞": ["🐞", "🍀"], "🐢": ["🐢", "🌿"],
    "🐍": ["🐍", "🌿"], "🦎": ["🦎", "🌿"], "🦖": ["🦖", "🔥"], "🦕": ["🦕", "🌿"],
    "🐙": ["🐙", "🌊"], "🦑": ["🦑", "🌊"], "🦐": ["🦐", "🌊"], "🦞": ["🦞", "🌊"],
    "🦀": ["🦀", "🌊"], "🐡": ["🐡", "🌊"], "🐠": ["🐠", "🌊"], "🐟": ["🐟", "🌊"],
    "🐬": ["🐬", "🌊"], "🐳": ["🐳", "🌊"], "🐋": ["🐋", "🌊"], "🦈": ["🦈", "🌊"],
    "🐊": ["🐊", "🌿"], "🐅": ["🐅", "🔥"], "🐆": ["🐆", "⚡"], "🦓": ["🦓", "🌿"],
    "🦍": ["🦍", "💪"], "🦧": ["🦧", "🌴"], "🐘": ["🐘", "🌿"], "🦛": ["🦛", "💧"],
    "🦏": ["🦏", "💪"], "🐪": ["🐪", "🏜️"], "🐫": ["🐫", "🏜️"], "🦒": ["🦒", "🌿"],
    "🦘": ["🦘", "🌿"], "🦬": ["🦬", "💪"], "🐃": ["🐃", "🌿"], "🐂": ["🐂", "💪"],
    "🐄": ["🐄", "🥛"], "🐎": ["🐎", "💨"], "🐖": ["🐖", "🐽"], "🐏": ["🐏", "🌿"],
    "🐑": ["🐑", "☁️"], "🦙": ["🦙", "🌿"], "🐐": ["🐐", "🌿"], "🦌": ["🦌", "🌲"],
    "🐕": ["🐕", "🐾"], "🐩": ["🐩", "✨"], "🦮": ["🦮", "🐾"], "🐈": ["🐈", "🐾"],
    "🐈‍⬛": ["🐈‍⬛", "🌙"], "🪶": ["🪶", "🕊️"], "🐓": ["🐓", "🌅"], "🦃": ["🦃", "🍂"],
    "🦚": ["🦚", "✨"], "🦜": ["🦜", "🌴"], "🦢": ["🦢", "💧"], "🦩": ["🦩", "🌸"],
    "🕊️": ["🕊️", "🤍"], "🐇": ["🐇", "🥕"], "🦝": ["🦝", "🌙"], "🦨": ["🦨", "🌿"],
    "🦡": ["🦡", "🌲"], "🦫": ["🦫", "🪵"], "🦦": ["🦦", "💧"], "🦥": ["🦥", "💤"],
    "🐁": ["🐁", "🧀"], "🐀": ["🐀", "🧀"], "🐿️": ["🐿️", "🌰"], "🦔": ["🦔", "🌲"],
}

# Базовые наборы эмодзи для букв / символов (когда у исходного эмодзи стоит буква или редкий символ)
LETTER_AND_SYMBOL_FALLBACKS = [
    ["🔤", "✨"],
    ["🔠", "⭐"],
    ["📝", "✨"],
    ["💬", "✨"],
    ["✨", "⭐"],
]

# Защита от слишком частых параллельных сборок одним пользователем
ACTIVE_USERS = set()


def normalize_emoji_list(raw_emoji: Optional[str], index: int = 0) -> List[str]:
    """
    Подбирает 1-2 стандартных валидных эмодзи для подсказок Telegram
    на основе исходного эмодзи стикера/эмодзи.
    """
    if not raw_emoji:
        return LETTER_AND_SYMBOL_FALLBACKS[index % len(LETTER_AND_SYMBOL_FALLBACKS)]

    cleaned = raw_emoji.strip()
    if cleaned in EMOJI_FALLBACK_MAP:
        return EMOJI_FALLBACK_MAP[cleaned][:2]

    # Если передана строка из нескольких эмодзи, пробуем взять первый и подобрать пару
    first_char = cleaned[0]
    if first_char in EMOJI_FALLBACK_MAP:
        return EMOJI_FALLBACK_MAP[first_char][:2]

    # Если это валидный одиночный эмодзи вне словаря — оставляем его и добавляем нейтральный усилитель
    if ord(first_char) > 0x2600:
        return [first_char, "✨"]

    return LETTER_AND_SYMBOL_FALLBACKS[index % len(LETTER_AND_SYMBOL_FALLBACKS)]


def extract_pack_name(text: str) -> Optional[str]:
    if not text:
        return None
    match = re.search(
        r"(?:https?://)?(?:t\.me|telegram\.me|telegram\.dog)/(?:addstickers|addemoji)/([A-Za-z0-9_]+)",
        text,
        re.IGNORECASE,
    )
    if match:
        return match.group(1)
    # Если прислали просто короткое имя набора
    clean = text.strip()
    if re.fullmatch(r"[A-Za-z0-9_]{3,64}", clean):
        return clean
    return None


def resize_static_image(data: bytes, is_emoji: bool) -> bytes:
    """
    Приводит статическое изображение к точному формату Telegram:
    100x100 PNG для custom_emoji или 512x512 PNG для обычных стикеров.
    """
    target_size = (100, 100) if is_emoji else (512, 512)
    with Image.open(BytesIO(data)) as img:
        img = img.convert("RGBA")
        img.thumbnail(target_size, Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", target_size, (0, 0, 0, 0))
        offset = (
            (target_size[0] - img.width) // 2,
            (target_size[1] - img.height) // 2,
        )
        canvas.paste(img, offset)
        out = BytesIO()
        canvas.save(out, format="PNG", optimize=True)
        return out.getvalue()


async def safe_telegram_call(
    coro_factory,
    status_msg: Optional[Message] = None,
    step_label: str = "обработка",
    max_attempts: int = 8,
):
    """
    Безопасная обёртка над вызовами Telegram Bot API:
    - Корректно переживает TelegramRetryAfter (FloodWait), не зависая навсегда
    - Имеет жёсткий таймаут на каждый сетевой запрос (чтобы не висеть на сокете)
    - Повторяет попытку после ожидания строго по таймеру
    """
    for attempt in range(1, max_attempts + 1):
        try:
            return await asyncio.wait_for(coro_factory(), timeout=35.0)
        except TelegramRetryAfter as e:
            wait_sec = int(getattr(e, "retry_after", 5)) + 2
            logger.warning(f"TelegramRetryAfter ({wait_sec}s) на шаге '{step_label}', попытка {attempt}/{max_attempts}")
            if status_msg:
                try:
                    await status_msg.edit_text(
                        f"⏳ Лимит Telegram ({wait_sec} сек.) на этапе: {step_label}.
"
                        f"Автоматически продолжу сразу после таймера..."
                    )
                except Exception:
                    pass
            # Спим порциями по 5 секунд, чтобы цикл событий оставался отзывчивым и не зависал
            remaining = wait_sec
            while remaining > 0:
                chunk = min(5, remaining)
                await asyncio.sleep(chunk)
                remaining -= chunk
        except asyncio.TimeoutError:
            logger.warning(f"Таймаут сетевого запроса на шаге '{step_label}', попытка {attempt}/{max_attempts}")
            if attempt == max_attempts:
                raise
            await asyncio.sleep(2.0)
        except Exception as e:
            # Проверяем текстовый Flood control на случай нестандартного ответа API
            err_str = str(e)
            retry_match = re.search(r"retry after (\d+)", err_str, re.IGNORECASE)
            if retry_match:
                wait_sec = int(retry_match.group(1)) + 2
                logger.warning(f"Flood control ({wait_sec}s) на шаге '{step_label}', попытка {attempt}/{max_attempts}")
                if status_msg:
                    try:
                        await status_msg.edit_text(
                            f"⏳ Лимит Telegram ({wait_sec} сек.) на этапе: {step_label}.
"
                            f"Автоматически продолжу сразу после таймера..."
                        )
                    except Exception:
                        pass
                remaining = wait_sec
                while remaining > 0:
                    chunk = min(5, remaining)
                    await asyncio.sleep(chunk)
                    remaining -= chunk
                continue
            raise
    raise RuntimeError(f"Не удалось выполнить операцию '{step_label}' после {max_attempts} попыток.")


async def download_and_prepare_sticker(
    bot: Bot,
    sticker,
    index: int,
    is_emoji: bool,
) -> Optional[InputSticker]:
    """
    Скачивает файл стикера/эмодзи, при необходимости конвертирует и формирует InputSticker.
    """
    try:
        file_info = await asyncio.wait_for(bot.get_file(sticker.file_id), timeout=20.0)
        buf = BytesIO()
        await asyncio.wait_for(bot.download_file(file_info.file_path, destination=buf), timeout=25.0)
        raw_bytes = buf.getvalue()

        if sticker.is_video:
            fmt = "video"
            filename = f"item_{index}.webm"
            final_bytes = raw_bytes
        elif sticker.is_animated:
            fmt = "animated"
            filename = f"item_{index}.tgs"
            final_bytes = raw_bytes
        else:
            fmt = "static"
            filename = f"item_{index}.png"
            final_bytes = await asyncio.to_thread(resize_static_image, raw_bytes, is_emoji)

        emoji_list = normalize_emoji_list(sticker.emoji, index)

        return InputSticker(
            sticker=BufferedInputFile(final_bytes, filename=filename),
            format=fmt,
            emoji_list=emoji_list,
        )
    except Exception as e:
        logger.error(f"Ошибка подготовки элемента #{index}: {e}")
        return None


@router.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришли ссылку на набор эмодзи или стикеров "
        "(<code>t.me/addemoji/...</code> или <code>t.me/addstickers/...</code>).
"
        "Я без задержек соберу клон набора и подберу по 1–2 точных стандартных эмодзи "
        "для подсказок к каждой иконке!",
        parse_mode="HTML",
    )


@router.message(F.text)
async def handle_pack_link(message: Message, bot: Bot):
    user_id = message.from_user.id
    pack_name = extract_pack_name(message.text)

    if not pack_name:
        await message.answer(
            "Пришли корректную ссылку вида <code>https://t.me/addemoji/...</code> "
            "или <code>https://t.me/addstickers/...</code>.",
            parse_mode="HTML",
        )
        return

    if user_id in ACTIVE_USERS:
        await message.answer("⏳ Предыдущий набор ещё собирается. Дождись его завершения!")
        return

    ACTIVE_USERS.add(user_id)
    status_msg = await message.answer(f"🔍 Загружаю набор <code>{pack_name}</code>...", parse_mode="HTML")

    try:
        sticker_set = await safe_telegram_call(
            lambda: bot.get_sticker_set(pack_name),
            status_msg=status_msg,
            step_label="получение исходного набора",
        )

        items = sticker_set.stickers
        if not items:
            await status_msg.edit_text("❌ В этом наборе нет элементов.")
            return

        is_emoji = (sticker_set.sticker_type == "custom_emoji")
        total = len(items)

        await status_msg.edit_text(
            f"⚙️ Найдено элементов: <b>{total}</b>.
"
            f"Подготавливаю файлы и подбираю эмодзи...",
            parse_mode="HTML",
        )

        # Параллельно скачиваем и подготавливаем файлы батчами по 8 штук, чтобы не упереться в таймаут
        prepared_stickers: List[InputSticker] = []
        batch_size = 8
        for start_idx in range(0, total, batch_size):
            batch = items[start_idx : start_idx + batch_size]
            tasks = [
                download_and_prepare_sticker(bot, st, start_idx + offset, is_emoji)
                for offset, st in enumerate(batch)
            ]
            results = await asyncio.gather(*tasks)
            for res in results:
                if res is not None:
                    prepared_stickers.append(res)

            try:
                await status_msg.edit_text(
                    f"📥 Подготовлено файлов: <b>{len(prepared_stickers)}/{total}</b>...",
                    parse_mode="HTML",
                )
            except Exception:
                pass

        if not prepared_stickers:
            await status_msg.edit_text("❌ Не удалось подготовить ни одного элемента из набора.")
            return

        bot_info = await bot.get_me()
        bot_username = bot_info.username
        suffix = f"_by_{bot_username}"
        ts_code = int(time.time()) % 1000000
        base_prefix = re.sub(r"[^A-Za-z0-9_]", "", pack_name)[:32] or "pack"
        new_name = f"{base_prefix}_{ts_code}{suffix}"
        new_title = f"{sticker_set.title} (клон)"[:64]

        await status_msg.edit_text(
            f"🚀 Создаю набор <b>{new_title}</b> (1/{len(prepared_stickers)})...",
            parse_mode="HTML",
        )

        # Создаём набор с первым элементом (createNewStickerSet принимает до 50, но 1-й гарантирует атомарный старт)
        first_chunk = prepared_stickers[:1]
        await safe_telegram_call(
            lambda: bot.create_new_sticker_set(
                user_id=user_id,
                name=new_name,
                title=new_title,
                stickers=first_chunk,
                sticker_type="custom_emoji" if is_emoji else "regular",
            ),
            status_msg=status_msg,
            step_label="создание набора",
        )

        # Добавляем остальные элементы по одному с защитой от FloodWait и прогресс-баром
        added_count = 1
        last_ui_update = time.monotonic()

        for idx, sticker_item in enumerate(prepared_stickers[1:], start=2):
            await safe_telegram_call(
                lambda s=sticker_item: bot.add_sticker_to_set(
                    user_id=user_id,
                    name=new_name,
                    sticker=s,
                ),
                status_msg=status_msg,
                step_label=f"добавление {idx}/{len(prepared_stickers)}",
            )
            added_count += 1

            # Небольшая контролируемая пауза, чтобы не провоцировать 300-секундный FloodWait на больших паках
            await asyncio.sleep(0.35)

            now = time.monotonic()
            if now - last_ui_update >= 2.5 or added_count == len(prepared_stickers):
                last_ui_update = now
                try:
                    await status_msg.edit_text(
                        f"📦 Загружаю в набор: <b>{added_count}/{len(prepared_stickers)}</b>...",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass

        link_prefix = "addemoji" if is_emoji else "addstickers"
        pack_url = f"https://t.me/{link_prefix}/{new_name}"

        await status_msg.edit_text(
            f"✅ <b>Готово!</b> Набор успешно создан ({added_count} шт.).

"
            f"👉 <a href='{pack_url}'>Открыть и добавить набор</a>
"
            f"<code>{pack_url}</code>",
            parse_mode="HTML",
            disable_web_page_preview=False,
        )

    except TelegramBadRequest as e:
        logger.error(f"TelegramBadRequest: {e}")
        await status_msg.edit_text(f"❌ Ошибка Telegram API: <code>{e.message}</code>", parse_mode="HTML")
    except Exception as e:
        logger.error(f"Ошибка при сборке набора: {traceback.format_exc()}")
        await status_msg.edit_text(f"❌ Не удалось завершить сборку: <code>{str(e)}</code>", parse_mode="HTML")
    finally:
        ACTIVE_USERS.discard(user_id)


async def main():
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE" or not BOT_TOKEN:
        raise RuntimeError("Укажите токен бота в переменной окружения BOT_TOKEN или прямо в коде!")

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    logger.info("Бот запущен и готов к работе...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
