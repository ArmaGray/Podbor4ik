import asyncio
import base64
import gzip
import json
import logging
import math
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
ALLOWED_USER_ID = 473133388
PUBLIC_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip().rstrip("/")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = {
    "😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "🙃", "😉", "😊", "😇",
    "🥰", "😍", "🤩", "😘", "😗", "😚", "😙", "🥲", "😋", "😛", "😜", "🤪", "😝",
    "🤑", "🤗", "🤭", "🤫", "🤔", "🤐", "🤨", "😐", "😑", "😶", "😏", "😒", "🙄",
    "😬", "🤥", "😌", "😔", "😪", "🤤", "😴", "😷", "🤒", "🤕", "🤢", "🤮", "🤧",
    "🥵", "🥶", "🥴", "😵", "🤯", "🤠", "🥳", "🥸", "😎", "🤓", "🧐", "😕", "😟",
    "🙁", "😮", "😯", "😲", "😳", "🥺", "😦", "😧", "😨", "😰", "😥", "😢", "😭",
    "😱", "😖", "😣", "😞", "😓", "😩", "😫", "🥱", "😤", "😡", "😠", "🤬", "😈",
    "👿", "💀", "💩", "🤡", "👹", "👺", "👻", "👽", "👾", "🤖", "😺", "😸", "😹",
    "😻", "😼", "😽", "🙀", "😿", "😾", "🙈", "🙉", "🙊",
    "💋", "💌", "💘", "💝", "💖", "💗", "💓", "💞", "💕", "💟", "💔", "🧡", "💛",
    "💚", "💙", "💜", "🤎", "🖤", "🤍", "💯", "💢", "💥", "💫", "💦", "💨", "🕳",
    "💣", "💬", "💭", "💤",
    "👋", "🤚", "🖐", "✋", "🖖", "👌", "🤌", "🤏", "✌", "🤞", "🤟", "🤘", "🤙",
    "👈", "👉", "👆", "👇", "👍", "👎", "✊", "👊", "🤛", "🤜", "👏", "🙌", "👐",
    "🤲", "🤝", "🙏", "✍", "💅", "🤳", "💪", "👀", "👁", "👅", "👄",
    "🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷",
    "🐸", "🐵", "🐔", "🐧", "🐦", "🐤", "🦆", "🦅", "🦉", "🦇", "🐺", "🐗", "🐴",
    "🦄", "🐝", "🐛", "🦋", "🐌", "🐞", "🐜", "🕷", "🕸", "🦂", "🐢", "🐍", "🦎",
    "🦖", "🦕", "🐙", "🦑", "🦐", "🦞", "🦀", "🐡", "🐠", "🐟", "🐬", "🐳", "🐋",
    "🦈", "🐊", "🐅", "🐆", "🦓", "🦍", "🦧", "🐘", "🦛", "🦏", "🐪", "🐫", "🦒",
    "🦘", "🐃", "🐂", "🐄", "🐎", "🐖", "🐏", "🐑", "🦙", "🐐", "🦌", "🐕", "🐩",
    "🦮", "🐈", "🐓", "🦃", "🦚", "🦜", "🦢", "🦩", "🕊", "🐇", "🦝", "🦨", "🦡",
    "🦦", "🦥", "🐁", "🐀", "🐿", "🦔", "🐾", "🐉", "🐲",
    "🌵", "🎄", "🌲", "🌳", "🌴", "🌱", "🌿", "🍀", "🎍", "🎋", "🍃", "🍂", "🍁",
    "🍄", "🌾", "💐", "🌷", "🌹", "🥀", "🌺", "🌸", "🌼", "🌻", "🌞", "🌝", "🌛",
    "🌜", "🌚", "🌕", "🌖", "🌗", "🌘", "🌑", "🌒", "🌓", "🌔", "🌙", "🌎", "🌍",
    "🌏", "💫", "⭐", "🌟", "✨", "⚡", "☄", "💥", "🔥", "🌪", "🌈", "☀", "🌤",
    "⛅", "🌥", "☁", "🌦", "🌧", "⛈", "🌩", "🌨", "❄", "☃", "⛄", "🌬", "💨",
    "💧", "💦", "☔", "☂", "🌊", "🌫",
    "🍏", "🍎", "🍐", "🍊", "🍋", "🍌", "🍉", "🍇", "🍓", "🍈", "🍒", "🍑", "🥭",
    "🍍", "🥥", "🥝", "🍅", "🍆", "🥑", "🥦", "🥬", "🥒", "🌶", "🌽", "🥕", "🧄",
    "🧅", "🥔", "🍠", "🥐", "🥯", "🍞", "🥖", "🥨", "🧀", "🥚", "🍳", "🧈", "🥞",
    "🧇", "🥓", "🥩", "🍗", "🍖", "🦴", "🌭", "🍔", "🍟", "🍕", "🥪", "🥙", "🧆",
    "🌮", "🌯", "🥗", "🥘", "🥫", "🍝", "🍜", "🍲", "🍛", "🍣", "🍱", "🥟", "🦪",
    "🍤", "🍙", "🍚", "🍘", "🍥", "🥠", "🥮", "🍢", "🍡", "🍧", "🍨", "🍦", "🥧",
    "🧁", "🍰", "🎂", "🍮", "🍭", "🍬", "🍫", "🍿", "🍩", "🍪", "🌰", "🥜", "🍯",
    "🥛", "🍼", "☕", "🍵", "🧃", "🥤", "🍶", "🍺", "🍻", "🥂", "🍷", "🥃", "🍸",
    "🍹", "🧉", "🍾", "🧊",
    "⚽", "🏀", "🏈", "⚾", "🥎", "🎾", "🏐", "🏉", "🥏", "🎱", "🪀", "🏓", "🏸",
    "🏒", "🏑", "🥍", "🏏", "🥅", "⛳", "🪁", "🏹", "🎣", "🤿", "🥊", "🥋", "🎽",
    "🛹", "🛷", "⛸", "🥌", "🎿", "⛷", "🏂", "🪂", "🏆", "🥇", "🥈", "🥉", "🏅",
    "🎖", "🏵", "🎗", "🎫", "🎟", "🎪", "🎭", "🎨", "🎬", "🎤", "🎧", "🎼", "🎹",
    "🥁", "🎷", "🎺", "🎸", "🪕", "🎻", "🎲", "♟", "🎯", "🎳", "🎮", "🎰", "🧩",
    "🚗", "🚕", "🚙", "🚌", "🚎", "🏎", "🚓", "🚑", "🚒", "🚐", "🚚", "🚛", "🚜",
    "🏍", "🛵", "🚲", "🛴", "🚨", "🚔", "🚍", "🚘", "🚖", "🚡", "🚠", "🚟", "🚃",
    "🚋", "🚞", "🚝", "🚄", "🚅", "🚈", "🚂", "🚆", "🚇", "🚊", "🚉", "✈", "🛫",
    "🛬", "💺", "🚁", "🛰", "🚀", "🛸", "🛎", "🧳", "⌛", "⏳", "⌚", "⏰", "⏱",
    "⏲", "🕰", "🌡", "🎈", "🎉", "🎊", "🎎", "🎏", "🎐", "🧧", "🎀", "🎁", "🎗",
    "🔮", "🧿", "🕹", "🖼", "🛍", "🛒", "💎", "👑", "💍", "💄", "👓", "🕶", "🥽",
    "🥼", "🦺", "👔", "👕", "👖", "🧣", "🧤", "🧥", "🧦", "👗", "👘", "🥻", "🩱",
    "🩲", "🩳", "👙", "👚", "👛", "👜", "👝", "🎒", "👞", "👟", "🥾", "🥿", "👠",
    "👡", "🩰", "👢", "🎩", "🎓", "🧢", "⛑", "📿",
    "🏠", "🏡", "🏢", "🏣", "🏤", "🏥", "🏦", "🏨", "🏩", "🏪", "🏫", "🏬", "🏭",
    "🏯", "🏰", "💒", "🗼", "🗽", "⛪", "🕌", "🛕", "🕍", "⛩", "🕋", "⛲", "⛺",
    "🌁", "🌃", "🏙", "🌄", "🌅", "🌆", "🌇", "🌉", "🎠", "🎡", "🎢", "💈",
    "📱", "📲", "💻", "⌨", "🖥", "🖨", "🖱", "🖲", "🕹", "🗜", "💽", "💾", "💿",
    "📀", "📼", "📷", "📸", "📹", "🎥", "📽", "🎞", "📞", "☎", "📟", "📠", "📺",
    "📻", "🎙", "🎚", "🎛", "🧭", "📡", "🔋", "🔌", "💡", "🔦", "🕯", "🪔",
    "🧯", "🛢", "💸", "💵", "💴", "💶", "💷", "💰", "💳", "🪙", "⚖", "🧰", "🔧",
    "🔨", "⚒", "🛠", "⛏", "🔩", "⚙", "🧱", "⛓", "🧲", "🔫", "🧨", "🪓", "🔪",
    "🗡", "🛡", "🚬", "⚰", "⚱", "🏺", "🔬", "🔭", "💉", "🩸", "💊", "🩹",
    "🩺", "🚪", "🛏", "🛋", "🪑", "🚽", "🚿", "🛁", "🪒", "🧴", "🧷", "🧹", "🧺",
    "🧻", "🧼", "🧽",
    "🔒", "🔓", "🔏", "🔐", "🔑", "🗝", "🔔", "🔕", "🔖", "🏷", "📌", "📍", "📎",
    "🖇", "📏", "📐", "✂", "🗃", "🗄", "🗑", "📁", "📂", "🗂", "🗞", "📰", "📓",
    "📔", "📒", "📕", "📗", "📘", "📙", "📚", "📖", "📜", "📃", "📄", "📑", "📊",
    "📈", "📉", "📆", "📅", "🗓", "📇", "📋", "🔎", "🔍",
    "✅", "✔", "❌", "❎", "➕", "➖", "➗", "✖", "❓", "❔", "❕", "❗", "〰",
    "💱", "💲", "🔱", "📛", "🔰", "⭕", "☑", "🔘", "🔴", "🟠", "🟡", "🟢", "🔵",
    "🟣", "⚫", "⚪", "🟤", "🔺", "🔻", "🔸", "🔹", "🔶", "🔷", "🔳", "🔲", "▪",
    "▫", "◾", "◽", "◼", "◻", "🟥", "🟧", "🟨", "🟩", "🟦", "🟪", "⬛", "⬜",
    "🟫", "🔈", "🔇", "🔉", "🔊", "📣", "📢", "👁", "🗨", "🗯", "♠", "♣",
    "♥", "♦", "🃏", "🎴", "🀄", "🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗",
    "🕘", "🕙", "🕚", "🕛", "🎵", "🎶", "📶", "📳", "📴", "♻", "☣", "☢",
    "⚠", "🚸", "⛔", "🚫", "🚳", "🚭", "🚯", "🚱", "🚷", "📵", "🔞", "🅰", "🅱",
    "🆎", "🆑", "🅾", "🆘", "🆔", "🆕", "🆖", "🆗", "🆙", "🆒", "🆓", "🔤", "🔡",
    "🔠", "🔣", "🔢", "ℹ", "🅿", "Ⓜ", "♿", "🚹", "🚺", "🚻", "🚼", "🚾", "🛂",
    "🛃", "🛄", "🛅", "🚰", "🚮", "🎦", "🈁", "🈂", "🈷", "🈶", "🈯", "🉐",
    "🈹", "🈚", "🈲", "🉑", "🈸", "🈴", "🈳", "㊗", "㊙", "🈺", "🈵",
    "⬆", "↗", "➡", "↘", "⬇", "↙", "⬅", "↖", "↕", "↔", "↩", "↪", "⤴", "⤵",
    "🔃", "🔄", "🔙", "🔚", "🔛", "🔜", "🔝", "🔀", "🔁", "🔂", "▶", "⏩", "⏭",
    "⏯", "◀", "⏪", "⏮", "🔼", "⏫", "🔽", "⏬", "⏸", "⏹", "⏺", "⏏"
}

DIGIT_POOLS = {
    "0": ["🔢", "⭕", "💯", "🎱", "🔘", "🔵"],
    "1": ["🥇", "☝", "🔢", "💯", "🏆", "⭐"],
    "2": ["🥈", "✌", "🔢", "💯", "👯", "⭐"],
    "3": ["🥉", "🔢", "💯", "☘", "🔱", "⭐"],
    "4": ["🔢", "💯", "🍀", "🎲", "🎯", "⭐"],
    "5": ["🖐", "🔢", "💯", "⭐", "🏅", "🎯"],
    "6": ["🔢", "💯", "🎲", "🎯", "🎱", "⭐"],
    "7": ["🔢", "💯", "🎰", "🍀", "🌟", "🎯"],
    "8": ["🎱", "🔢", "💯", "♾", "🎯", "⭐"],
    "9": ["🔢", "💯", "🎯", "🏅", "🌟", "⭐"],
}

LETTER_POOL = ["🔤", "🔠", "🔡", "🅰", "🅱", "🆎", "🅾", "💬", "💭"]

ICON_KEYWORD_MAP = [
    (["house", "home", "building", "дом", "домик"], ["🏠", "🏡", "🏘", "🏢", "🔑", "🚪"]),
    (["butterfly", "бабочк"], ["🦋", "🌸", "🌺", "✨", "🌿", "🐞"]),
    (["spider", "паук", "web", "паутин"], ["🕷", "🕸", "🦇", "💀", "👻", "🖤"]),
    (["camera", "photo", "камер", "фото"], ["📷", "📸", "🎥", "📹", "🖼", "✨"]),
    (["rocket", "ракет", "space", "космос"], ["🚀", "🛸", "🛰", "🌌", "⭐", "🔥"]),
    (["plane", "airplane", "flight", "самолет", "самолёт", "send", "telegram"], ["✈", "🛫", "🛬", "🚀", "🕊", "💨"]),
    (["wallet", "money", "cash", "dollar", "sold", "кошел", "деньг", "доллар", "продан"], ["💰", "💵", "💸", "💳", "💲", "🤑"]),
    (["bell", "notif", "ring", "колокол", "уведом"], ["🔔", "🔕", "📢", "📣", "⏰", "✨"]),
    (["phone", "call", "телефон", "звонок"], ["📞", "☎", "📱", "📲", "💬", "🔔"]),
    (["heart", "love", "like", "сердц", "люб"], ["❤", "💖", "💗", "💓", "💕", "🤍", "🖤", "💘"]),
    (["check", "ok", "done", "yes", "tick", "галочк", "готово"], ["✅", "✔", "☑", "🆗", "👍", "💯"]),
    (["cross", "cancel", "no", "close", "404", "error", "крест", "ошибк"], ["❌", "❎", "🚫", "⛔", "⚠", "❗"]),
    (["vpn", "lock", "shield", "security", "key", "замок", "безопас"], ["🔒", "🔐", "🛡", "🔑", "🗝", "🌐"]),
    (["pro", "vip", "crown", "king", "корон", "премиум"], ["👑", "💎", "⭐", "🌟", "🏆", "🔥"]),
    (["star", "звезд", "звёзд"], ["⭐", "🌟", "✨", "💫", "🌠", "🏆"]),
    (["medal", "award", "trophy", "медал", "кубок", "наград"], ["🏅", "🎖", "🏆", "🥇", "⭐", "🎉"]),
    (["fire", "flame", "hot", "огон", "огн", "плам"], ["🔥", "⚡", "💥", "✨", "💯", "🌶"]),
    (["spiral", "swirl", "spin", "circle", "load", "спирал", "круг", "загруз"], ["🌀", "🔄", "🔃", "💫", "⭕", "🔵"]),
    (["chat", "message", "comment", "сообщ", "чат"], ["💬", "💭", "🗨", "📩", "📨", "✉"]),
    (["cat", "kitty", "кот", "кошк"], ["🐱", "😺", "😸", "😻", "🐾", "🐈"]),
    (["cube", "box", "3d", "куб", "короб"], ["🧊", "📦", "🎲", "🔷", "🟦", "🟪"]),
    (["exit", "door", "run", "выход", "двер"], ["🚪", "🏃", "➡", "🔙", "🔚", "🔓"]),
    (["search", "find", "magnif", "поиск", "луп"], ["🔍", "🔎", "👀", "👁", "📄", "💡"]),
    (["flag", "флаг"], ["🚩", "🏁", "🏳", "🏴", "📌", "📍"]),
    (["sock", "носок"], ["🧦", "👟", "👢", "❄", "🎄", "🎁"]),
    (["screw", "bolt", "tool", "винт", "болт", "инструм"], ["🔩", "🔧", "🔨", "⚙", "🛠", "🧰"]),
    (["thumb", "палец", "лайк"], ["👍", "👌", "👏", "🙌", "💪", "✨"]),
    (["mouth", "lips", "kiss", "губ", "рот", "поцел"], ["👄", "💋", "😘", "😗", "😙", "😚"]),
    (["new", "нов"], ["🆕", "✨", "🌟", "🔥", "🎉", "💥"]),
]

def sanitize_emoji_for_telegram(raw: str) -> str:
    if not raw:
        return ""
    cleaned = raw.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u20e3", "").strip()
    if cleaned in SAFE_TELEGRAM_EMOJIS:
        return cleaned
    for ch in cleaned:
        if ch in SAFE_TELEGRAM_EMOJIS:
            return ch
    return ""

def sanitize_emoji_list(raw_list: list[str], fallback: str = "😀") -> list[str]:
    result = []
    seen = set()
    for item in raw_list:
        valid = sanitize_emoji_for_telegram(item)
        if valid and valid not in seen:
            seen.add(valid)
            result.append(valid)
    if not result:
        fb = sanitize_emoji_for_telegram(fallback) or "😀"
        result.append(fb)
    return result[:8]

def pad_emojis(base_list: list[str], target_min: int = 6) -> list[str]:
    clean = sanitize_emoji_list(base_list)
    first = clean[0]
    if first in {"🔢", "💯", "🥇", "🥈", "🥉"}:
        pool = ["🔢", "💯", "🎯", "⭐", "🏅", "✨"]
    elif first in {"🔤", "🔠", "🔡", "🅰", "🅱", "🆎", "🅾"}:
        pool = LETTER_POOL
    elif first in {"⬆", "↗", "➡", "↘", "⬇", "↙", "⬅", "↖"}:
        pool = [first, "🔄", "🔃", "📍", "🎯", "💨"]
    elif first in {"❤", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "💖", "💗", "💓", "💕", "💘"}:
        pool = ["❤", "💖", "💗", "💓", "💕", "🤍", "🖤", "💘"]
    elif first in {"😂", "🤣", "😆", "😄", "😁", "😸", "😹"}:
        pool = ["😂", "🤣", "😆", "😄", "😁", "😉", "😊"]
    elif first in {"😭", "😢", "🥺", "😥", "😓", "😿"}:
        pool = ["😭", "😢", "🥺", "😥", "💔", "😞"]
    elif first in {"😡", "😠", "🤬", "😤", "💢", "👿"}:
        pool = ["😡", "😠", "🤬", "😤", "💢", "🔥"]
    elif first in {"😍", "🥰", "😘", "🤩", "😻"}:
        pool = ["😍", "🥰", "😘", "💖", "💕", "✨"]
    else:
        pool = ["✨", "⭐", "🔥", "💫", "👍", "😊", "🎯", "💡"]

    seen = set(clean)
    for item in pool:
        if len(clean) >= target_min:
            break
        valid = sanitize_emoji_for_telegram(item)
        if valid and valid not in seen:
            seen.add(valid)
            clean.append(valid)
    return sanitize_emoji_list(clean)

def angle_to_arrow(deg: float) -> str:
    norm = deg % 360
    if norm < 22.5 or norm >= 337.5:
        return "⬆"
    elif norm < 67.5:
        return "↗"
    elif norm < 112.5:
        return "➡"
    elif norm < 157.5:
        return "↘"
    elif norm < 202.5:
        return "⬇"
    elif norm < 247.5:
        return "↙"
    elif norm < 292.5:
        return "⬅"
    else:
        return "↖"

def inspect_tgs_metadata(tgs_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None}
    try:
        raw_json = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw_json)
        layers = data.get("layers", [])
        for layer in layers:
            nm = str(layer.get("nm", "")).strip()
            if nm and not nm.lower().startswith(("shape", "layer", "comp", "null", "group", "fill", "stroke", "transform")):
                info["names"].append(nm)
            t_obj = layer.get("t", {})
            if isinstance(t_obj, dict):
                d_list = t_obj.get("d", {}).get("k", [])
                for k_item in d_list:
                    txt = str(k_item.get("s", {}).get("t", "")).strip()
                    if txt:
                        info["texts"].append(txt)
            ks = layer.get("ks", {})
            r_val = ks.get("r", {}).get("k")
            if isinstance(r_val, (int, float)) and r_val != 0:
                info["rotation"] = float(r_val)
            elif isinstance(r_val, list) and r_val and isinstance(r_val[-1], dict):
                end_s = r_val[-1].get("s")
                if isinstance(end_s, list) and end_s:
                    info["rotation"] = float(end_s[0])
    except Exception:
        pass
    return info

def match_by_metadata_or_char(meta: dict, orig_emojis: list[str]) -> list[str] | None:
    all_tokens = " ".join(meta.get("texts", []) + meta.get("names", [])).strip()
    clean_text = "".join(meta.get("texts", [])).strip()

    if len(clean_text) == 1 and clean_text in DIGIT_POOLS:
        return pad_emojis(DIGIT_POOLS[clean_text], 6)

    if len(clean_text) == 1 and clean_text.isalpha():
        return pad_emojis(LETTER_POOL, 6)

    low = all_tokens.lower()
    if "arrow" in low or "стрел" in low:
        if "up" in low or "вверх" in low:
            return pad_emojis(["⬆", "🔼", "⏫", "🔝", "⤴", "🚀"], 6)
        if "down" in low or "вниз" in low:
            return pad_emojis(["⬇", "🔽", "⏬", "⤵", "📍", "💧"], 6)
        if "left" in low or "влево" in low:
            return pad_emojis(["⬅", "◀", "⏪", "↩", "🔙", "👈"], 6)
        if "right" in low or "вправо" in low:
            return pad_emojis(["➡", "▶", "⏩", "↪", "🔜", "👉"], 6)
        if meta.get("rotation") is not None:
            arr = angle_to_arrow(meta["rotation"])
            return pad_emojis([arr], 6)

    for keywords, emojis in ICON_KEYWORD_MAP:
        for kw in keywords:
            if kw in low:
                return pad_emojis(emojis, 6)

    return None

def prepare_grid_image(images_bytes_list: list[bytes]) -> bytes:
    cols = 4
    rows = max(1, math.ceil(len(images_bytes_list) / cols))
    cell_size = 160
    canvas = Image.new("RGB", (cols * cell_size, rows * cell_size), (160, 160, 160))
    for i, img_bytes in enumerate(images_bytes_list):
        if not img_bytes:
            continue
        try:
            im = Image.open(BytesIO(img_bytes)).convert("RGBA")
            bg = Image.new("RGBA", im.size, (160, 160, 160, 255))
            comp = Image.alpha_composite(bg, im).convert("RGB")
            comp.thumbnail((cell_size - 16, cell_size - 16), Image.Resampling.LANCZOS)
            r = i // cols
            c = i % cols
            x = c * cell_size + (cell_size - comp.width) // 2
            y = r * cell_size + (cell_size - comp.height) // 2
            canvas.paste(comp, (x, y))
        except Exception:
            pass
    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return out.getvalue()

async def fetch_available_models(session: ClientSession) -> list[str]:
    if not GROQ_API_KEY:
        return []
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()
            models = [m["id"] for m in data.get("data", []) if "id" in m]
            blocked = ("whisper", "guard", "orpheus", "playai", "tts", "muse")
            filtered = [m for m in models if not any(b in m.lower() for b in blocked)]
            priority = [
                "meta-llama/llama-4-scout-17b-16e-instruct",
                "qwen/qwen3.8-27b",
                "qwen/qwen3-32b",
                "llama-3.3-70b-versatile",
                "openai/gpt-oss-120b",
            ]
            ordered = [p for p in priority if p in filtered]
            for m in filtered:
                if m not in ordered:
                    ordered.append(m)
            return ordered
    except Exception:
        return []

async def analyze_batch_with_groq(
    session: ClientSession,
    models: list[str],
    items_desc: list[str],
    grid_jpeg: bytes
) -> dict[int, list[str]]:
    if not models or not GROQ_API_KEY:
        return {}

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    b64_img = base64.b64encode(grid_jpeg).decode("utf-8")
    prompt_text = (
        "You are an emoji tagging assistant. For each numbered item below, output 6 to 8 standard single Unicode emojis "
        "that accurately represent its meaning, object, emotion, letter, digit, or arrow direction.\n"
        "Strict rules:\n"
        "- Format strictly as: 1: 😀😃😄😁😆😅\n"
        "- Never put digits or keycap numbers on icons.\n"
        "- For letters, use letter/text emojis.\n"
        "- For arrows, match the exact direction.\n"
        "- Do not include explanations or markdown.\n\n"
        "Items:\n" + "\n".join(items_desc)
    )

    for model_name in models[:3]:
        is_vision = any(v in model_name.lower() for v in ("vision", "scout", "maverick", "qwen3.8", "vl"))
        if is_vision:
            messages = [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_text},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                ]
            }]
        else:
            messages = [{"role": "user", "content": prompt_text}]

        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 900
        }

        for attempt in range(3):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(3 + attempt * 2)
                        continue
                    if resp.status != 200:
                        break
                    data = await resp.json()
                    raw_reply = data["choices"][0]["message"]["content"]
                    raw_reply = re.sub(r"<think>.*?</think>", "", raw_reply, flags=re.DOTALL)
                    parsed: dict[int, list[str]] = {}
                    for line in raw_reply.splitlines():
                        m = re.match(r"^\s*(\d+)\s*[:.\-\)]\s*(.+)$", line)
                        if m:
                            idx = int(m.group(1))
                            chars = list(m.group(2).strip())
                            valid_list = sanitize_emoji_list(chars)
                            if valid_list:
                                parsed[idx] = pad_emojis(valid_list, 6)
                    if parsed:
                        return parsed
            except Exception:
                await asyncio.sleep(1.5)
    return {}

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.from_user.id != ALLOWED_USER_ID)
async def block_unauthorized(message: Message):
    await message.answer("⛔️ Доступ запрещён, это частный бот.")

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 6–8 точных смайликов к каждому элементу!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Анализирую содержимое и подбираю эмодзи...")

    final_emoji_lists: list[list[str]] = [[] for _ in range(total)]
    unresolved_indices: list[int] = []
    item_descriptions: dict[int, str] = {}
    thumb_bytes_map: dict[int, bytes] = {}

    for idx, item in enumerate(sticker_set.stickers):
        orig_list = [item.emoji] if item.emoji else ["😀"]
        meta = {"texts": [], "names": [], "rotation": None}

        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                meta = inspect_tgs_metadata(tgs_io.getvalue())
            except Exception:
                pass

        thumb = item.thumbnail if item.thumbnail else (item if not item.is_animated and not item.is_video else None)
        if thumb:
            try:
                th_io = BytesIO()
                await bot.download(thumb, destination=th_io)
                thumb_bytes_map[idx] = th_io.getvalue()
            except Exception:
                pass

        direct_match = match_by_metadata_or_char(meta, orig_list)
        if direct_match:
            final_emoji_lists[idx] = direct_match
        else:
            unresolved_indices.append(idx)
            desc_parts = [f"original_tag={''.join(orig_list)}"]
            if meta["texts"]:
                desc_parts.append(f"text={' '.join(meta['texts'])}")
            if meta["names"]:
                desc_parts.append(f"layers={','.join(meta['names'][:5])}")
            if meta["rotation"] is not None:
                desc_parts.append(f"rotation_deg={meta['rotation']}")
            item_descriptions[idx] = "; ".join(desc_parts)

    async with ClientSession() as session:
        models = await fetch_available_models(session)
        batch_size = 20
        for start in range(0, len(unresolved_indices), batch_size):
            batch_idxs = unresolved_indices[start:start + batch_size]
            descs = []
            imgs = []
            for local_num, real_idx in enumerate(batch_idxs, 1):
                descs.append(f"{local_num}. {item_descriptions.get(real_idx, '')}")
                imgs.append(thumb_bytes_map.get(real_idx, b""))

            grid_jpeg = prepare_grid_image(imgs)
            ai_res = await analyze_batch_with_groq(session, models, descs, grid_jpeg)

            for local_num, real_idx in enumerate(batch_idxs, 1):
                orig_fb = sticker_set.stickers[real_idx].emoji or "😀"
                if local_num in ai_res and ai_res[local_num]:
                    final_emoji_lists[real_idx] = pad_emojis(ai_res[local_num], 6)
                else:
                    final_emoji_lists[real_idx] = pad_emojis([orig_fb], 6)

            await asyncio.sleep(1.0)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers):
        safe_emojis = sanitize_emoji_list(final_emoji_lists[idx], fallback=item.emoji or "😀")
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=safe_emojis
            )
        )

    await status_msg.edit_text(f"Собираю набор в Telegram ({total} шт.)...")

    bot_info = await bot.get_me()
    new_pack_name = f"pack_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = sticker_set.title[:64]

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
            if extra_idx % 25 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в набор: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}"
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

async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(PUBLIC_URL, timeout=10):
                    pass
            except Exception:
                pass
            await asyncio.sleep(600)

async def main():
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
