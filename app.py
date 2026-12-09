import os
import io
import re
import json
import time
import gzip
import math
import random
import asyncio
import logging
import aiohttp
from aiohttp import web
from PIL import Image, ImageDraw, ImageFont

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, InputSticker, BufferedInputFile
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

ALLOWED_USERS = {473133388, 6829293240}

PACK_QUEUE_LOCK = asyncio.Lock()
LAST_CREATE_TS = 0.0

DIGIT_KEYCAPS = {
    "0": "0\ufe0f\u20e3",
    "1": "1\ufe0f\u20e3",
    "2": "2\ufe0f\u20e3",
    "3": "3\ufe0f\u20e3",
    "4": "4\ufe0f\u20e3",
    "5": "5\ufe0f\u20e3",
    "6": "6\ufe0f\u20e3",
    "7": "7\ufe0f\u20e3",
    "8": "8\ufe0f\u20e3",
    "9": "9\ufe0f\u20e3",
}

ALL_KEYCAP_VALUES = set(DIGIT_KEYCAPS.values())

SAFE_SINGLE_EMOJIS = {
    "😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "🙃", "😉", "😊", "😇",
    "🥰", "😍", "🤩", "😘", "😗", "😚", "😙", "🥲", "😋", "😛", "😜", "🤪", "😝",
    "🤑", "🤗", "🤭", "🤫", "🤔", "🤐", "🤨", "😐", "😑", "😶", "😏", "😒", "🙄",
    "😬", "🤥", "😌", "😔", "😪", "🤤", "😴", "😷", "🤒", "🤕", "🤢", "🤮", "🤧",
    "🥵", "🥶", "🥴", "😵", "🤯", "🤠", "🥳", "🥸", "😎", "🤓", "🧐", "😕", "😟",
    "🙁", "😮", "😯", "😲", "😳", "🥺", "😦", "😧", "😨", "😰", "😥", "😢", "😭",
    "😱", "😖", "😣", "😞", "😓", "😩", "😫", "🥱", "😤", "😡", "😠", "🤬", "😈",
    "👿", "💀", "💩", "🤡", "👹", "👺", "👻", "👽", "👾", "🤖", "😺", "😸", "😹",
    "😻", "😼", "😽", "🙀", "😿", "😾", "👋", "🤚", "🖐", "✋", "🖖", "👌", "🤌",
    "🤏", "✌", "🤞", "🤟", "🤘", "🤙", "👈", "👉", "👆", "👇", "☝", "👍", "👎",
    "✊", "👊", "🤛", "🤜", "👏", "🙌", "👐", "🤲", "🤝", "🙏", "✍", "💅", "🤳",
    "💪", "🧠", "👀", "👁", "👅", "👄", "💋", "💘", "💝", "💖", "💗", "💓", "💞",
    "💕", "💟", "❣", "💔", "❤", "🧡", "💛", "💚", "💙", "💜", "🤎", "🖤", "🤍",
    "💯", "💢", "💥", "💫", "💦", "💨", "🕳", "💣", "💬", "💭", "💤", "🐶", "🐱",
    "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵",
    "🙈", "🙉", "🙊", "🐔", "🐧", "🐦", "🐤", "🦆", "🦅", "🦉", "🦇", "🐺", "🐗",
    "🐴", "🦄", "🐝", "🐛", "🦋", "🐌", "🐞", "🐜", "🕷", "🐢", "🐍", "🦎", "🦖",
    "🦕", "🐙", "🦑", "🦐", "🦞", "🦀", "🐡", "🐠", "🐟", "🐬", "🐳", "🐋", "🦈",
    "🐊", "🐅", "🐆", "🦓", "🦍", "🦧", "🐘", "🦛", "🦏", "🐪", "🐫", "🦒", "🦘",
    "🐃", "🐂", "🐄", "🐎", "🐖", "🐏", "🐑", "🦙", "🐐", "🦌", "🐕", "🐩", "🐈",
    "🐓", "🦃", "🦚", "🦜", "🦢", "🦩", "🕊", "🐇", "🦝", "🦨", "🦡", "🦦", "🦥",
    "🐁", "🐀", "🐿", "🦔", "🐾", "🐉", "🐲", "🌵", "🎄", "🌲", "🌳", "🌴", "🌱",
    "🌿", "☘", "🍀", "🎍", "🎋", "🍃", "🍂", "🍁", "🍄", "🐚", "🌾", "💐", "🌷",
    "🌹", "🥀", "🌺", "🌸", "🌼", "🌻", "🌞", "🌝", "🌛", "🌜", "🌚", "🌕", "🌖",
    "🌗", "🌘", "🌑", "🌒", "🌓", "🌔", "🌙", "🌎", "🌍", "🌏", "🪐", "💫", "⭐",
    "🌟", "✨", "⚡", "☄", "💥", "🔥", "🌪", "🌈", "☀", "🌤", "⛅", "🌥", "☁",
    "🌦", "🌧", "⛈", "🌩", "🌨", "❄", "☃", "⛄", "🌬", "💨", "💧", "💦", "☔",
    "☂", "🌊", "🌫", "🍏", "🍎", "🍐", "🍊", "🍋", "🍌", "🍉", "🍇", "🍓", "🫐",
    "🍈", "🍒", "🍑", "🥭", "🍍", "🥥", "🥝", "🍅", "🍆", "🥑", "🥦", "🥬", "🥒",
    "🌶", "🫑", "🌽", "🥕", "🫒", "🧄", "🧅", "🥔", "🍠", "🥐", "🥯", "🍞", "🥖",
    "🥨", "🧀", "🥚", "🍳", "🧈", "🥞", "🧇", "🥓", "🥩", "🍗", "🍖", "🦴", "🌭",
    "🍔", "🍟", "🍕", "🫓", "🥪", "🥙", "🧆", "🌮", "🌯", "🫔", "🥗", "🥘", "🫕",
    "🥫", "🍝", "🍜", "🍲", "🍛", "🍣", "🍱", "🥟", "🦪", "🍤", "🍙", "🍚", "🍘",
    "🍥", "🥠", "🥮", "🍢", "🍡", "🍧", "🍨", "🍦", "🥧", "🧁", "🍰", "🎂", "🍮",
    "🍭", "🍬", "🍫", "🍿", "🍩", "🍪", "🌰", "🥜", "🍯", "🥛", "🍼", "🫖", "☕",
    "🍵", "🧃", "🥤", "🧋", "🍶", "🍺", "🍻", "🥂", "🍷", "🥃", "🍸", "🍹", "🧉",
    "🍾", "🧊", "🥄", "🍴", "🍽", "🥣", "🥡", "🥢", "🧂", "⚽", "🏀", "🏈", "⚾",
    "🥎", "🎾", "🏐", "🏉", "🥏", "🎱", "🪀", "🏓", "🏸", "🏒", "🏑", "🥍", "🏏",
    "🪃", "🥅", "⛳", "🪁", "🏹", "🎣", "🤿", "🥊", "🥋", "🎽", "🛹", "🛼", "🛷",
    "⛸", "🥌", "🎿", "⛷", "🏂", "🪂", "🏋", "🤸", "🤺", "⛹", "🤾", "🏌", "🏇",
    "🧘", "🏄", "🏊", "🤽", "🚣", "🧗", "🚵", "🚴", "🏆", "🥇", "🥈", "🥉", "🏅",
    "🎖", "🏵", "🎗", "🎫", "🎟", "🎪", "🎭", "🎨", "🎬", "🎤", "🎧", "🎼", "🎹",
    "🥁", "🪘", "🎷", "🎺", "🪗", "🎸", "🪕", "🎻", "🎲", "♟", "🎯", "🎳", "🎮",
    "🎰", "🧩", "🚗", "🚕", "🚙", "🚌", "🚎", "🏎", "🚓", "🚑", "🚒", "🚐", "🛻",
    "🚚", "🚛", "🚜", "🦯", "🦽", "🦼", "🛴", "🚲", "🛵", "🏍", "🛺", "🚨", "🚔",
    "🚍", "🚘", "🚖", "🚡", "🚠", "🚟", "🚃", "🚋", "🚞", "🚝", "🚄", "🚅", "🚈",
    "🚂", "🚆", "🚇", "🚊", "🚉", "✈", "🛫", "🛬", "🛩", "💺", "🛰", "🚀", "🛸",
    "🚁", "🛶", "⛵", "🚤", "🛥", "🛳", "⛴", "🚢", "⚓", "🪝", "⛽", "🚧", "🚦",
    "🚥", "🚏", "🗺", "🗿", "🗽", "🗼", "🏰", "🏯", "🏟", "🎡", "🎢", "🎠", "⛲",
    "⛱", "🏖", "🏝", "🏜", "🌋", "⛰", "🏔", "🗻", "🏕", "⛺", "🏠", "🏡", "🏘",
    "🏚", "🏗", "🏭", "🏢", "🏬", "🏣", "🏤", "🏥", "🏦", "🏨", "🏪", "🏫", "🏩",
    "💒", "🏛", "⛪", "🕌", "🕍", "🛕", "🕋", "⛩", "🛤", "🛣", "🗾", "🎑", "🏞",
    "🌅", "🌄", "🌠", "🎇", "🎆", "🌇", "🌆", "🏙", "🌃", "🌌", "🌉", "🌁", "⌚",
    "📱", "📲", "💻", "⌨", "🖥", "🖨", "🖱", "🖲", "🕹", "🗜", "💽", "💾", "💿",
    "📀", "📼", "📷", "📸", "📹", "🎥", "📽", "🎞", "📞", "☎", "📟", "📠", "📺",
    "📻", "🎙", "🎚", "🎛", "🧭", "⏱", "⏲", "⏰", "🕰", "⌛", "⏳", "📡", "🔋",
    "🔌", "💡", "🔦", "🕯", "🪔", "🧯", "🛢", "💸", "💵", "💴", "💶", "💷", "🪙",
    "💰", "💳", "💎", "⚖", "🪜", "🧰", "🪛", "🔧", "🔨", "⚒", "🛠", "⛏", "🪚",
    "🔩", "⚙", "🪤", "🧱", "⛓", "🧲", "🔫", "💣", "🧨", "🪓", "🔪", "🗡", "⚔",
    "🛡", "🚬", "⚰", "🪦", "⚱", "🏺", "🔮", "📿", "🧿", "💈", "⚗", "🔭", "🔬",
    "🕳", "🩹", "🩺", "💊", "💉", "🩸", "🧬", "🦠", "🧫", "🧪", "🌡", "🧹", "🪠",
    "🧺", "🧻", "🚽", "🚰", "🚿", "🛁", "🛀", "🧼", "🪥", "🪒", "🧽", "🪣", "🧴",
    "🛎", "🔑", "🗝", "🚪", "🪑", "🛋", "🛏", "🛌", "🧸", "🪆", "🖼", "🪞", "🪟",
    "🛍", "🛒", "🎁", "🎈", "🎏", "🎀", "🪄", "🪅", "🎊", "🎉", "🎎", "🏮", "🎐",
    "🧧", "✉", "📩", "📨", "📧", "💌", "📥", "📤", "📦", "🏷", "🪧", "📪", "📫",
    "📬", "📭", "📮", "📯", "📜", "📃", "📄", "📑", "🧾", "📊", "📈", "📉", "🗒",
    "🗓", "📆", "📅", "🗑", "📇", "🗃", "🗳", "🗄", "📋", "📁", "📂", "🗂", "🗞",
    "📰", "📓", "📔", "📒", "📕", "📗", "📘", "📙", "📚", "📖", "🔖", "🧷", "🔗",
    "📎", "🖇", "📐", "📏", "🧮", "📌", "📍", "✂", "🖊", "🖋", "✒", "🖌", "🖍",
    "📝", "✏", "🔍", "🔎", "🔏", "🔐", "🔒", "🔓", "❤", "🧡", "💛", "💚", "💙",
    "💜", "🖤", "🤍", "🤎", "💔", "❣", "💕", "💞", "💓", "💗", "💖", "💘", "💝",
    "💟", "☮", "✝", "☪", "🕉", "☸", "✡", "🔯", "🕎", "☯", "☦", "🛐", "⛎",
    "♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐", "♑", "♒", "♓", "🆔", "⚛",
    "🉑", "☢", "☣", "📴", "📳", "🈶", "🈚", "🈸", "🈺", "🈷", "✴", "🆚", "💮",
    "🉐", "㊙", "㊗", "🈴", "🈵", "🈹", "🈲", "🅰", "🅱", "🆎", "🆑", "🅾", "🆘",
    "❌", "⭕", "🛑", "⛔", "📛", "🚫", "💯", "💢", "♨", "🚷", "🚯", "🚳", "🚱",
    "🔞", "📵", "🚭", "❗", "❕", "❓", "❔", "‼", "⁉", "🔅", "🔆", "〽", "⚠",
    "🚸", "🔱", "⚜", "🔰", "♻", "✅", "🈯", "💹", "❇", "✳", "❎", "🌐", "💠",
    "Ⓜ", "🌀", "💤", "🏧", "🚾", "♿", "🅿", "🛗", "🈳", "🈂", "🛂", "🛃", "🛄",
    "🛅", "🚹", "🚺", "🚼", "⚧", "🚻", "🚮", "🎦", "📶", "🈁", "🔣", "ℹ", "🔤",
    "🔡", "🔠", "🆖", "🆗", "🆙", "🆒", "🆕", "🆓", "🔟", "🔢", "▶", "⏸", "⏯",
    "⏹", "⏺", "⏏", "🎦", "🔅", "🔆", "📶", "📳", "📴", "♀", "♂", "⚧", "✖",
    "➕", "➖", "➗", "♾", "‼", "⁉", "❓", "❔", "❕", "❗", "〰", "💱", "💲",
    "⚕", "♻", "⚜", "🔱", "📛", "🔰", "⭕", "✅", "☑", "✔", "❌", "❎", "➰",
    "➿", "〽", "✳", "✴", "❇", "©", "®", "™", "🔝", "🔙", "🔛", "🔜", "🔚",
    "⬆", "⬇", "⬅", "➡", "↗", "↘", "↙", "↖", "↕", "↔", "↩", "↪", "⤴", "⤵",
    "🔃", "🔄", "🔀", "🔁", "🔂", "⏩", "⏪", "⏫", "⏬", "🔼", "🔽", "⬅", "⬆",
    "⬇", "➡", "⬛", "⬜", "◼", "◻", "◾", "◽", "▪", "▫", "🔶", "🔷", "🔸",
    "🔹", "🔺", "🔻", "💠", "🔘", "🔳", "🔲"
}

ARROW_LIST = {"⬆", "⬇", "⬅", "➡", "↗", "↘", "↙", "↖", "↕", "↔", "🔄", "🔃", "↩", "↪", "⤴", "⤵", "🔝", "🔙", "🔛", "🔜", "🔚"}
LETTER_LIST = {"🔤", "🔡", "🔠", "🅰", "🅱", "🆎", "🅾", "🆔", "Ⓜ", "🅿", "🆕", "🆓", "🆒", "🆗", "🆙", "🆖", "🆘", "🆚"}

KEYWORD_MAP = {
    "house": ["🏠", "🏡", "🏘", "🚪"],
    "home": ["🏠", "🏡", "🏘", "🚪"],
    "дом": ["🏠", "🏡", "🏘", "🚪"],
    "butterfly": ["🦋", "🌸", "✨", "🌿"],
    "бабоч": ["🦋", "🌸", "✨", "🌿"],
    "spider": ["🕷", "🕸", "🖤", "⚠"],
    "паук": ["🕷", "🕸", "🖤", "⚠"],
    "camera": ["📷", "📸", "🎥", "🖼"],
    "камер": ["📷", "📸", "🎥", "🖼"],
    "photo": ["📷", "📸", "🖼", "✨"],
    "rocket": ["🚀", "🔥", "✨", "🌌"],
    "ракет": ["🚀", "🔥", "✨", "🌌"],
    "plane": ["✈", "🛫", "🛬", "🌍"],
    "самол": ["✈", "🛫", "🛬", "🌍"],
    "wallet": ["👛", "💰", "💳", "💵"],
    "кошел": ["👛", "💰", "💳", "💵"],
    "money": ["💰", "💵", "💸", "💲"],
    "cash": ["💵", "💰", "💸", "💲"],
    "dollar": ["💲", "💵", "💰", "💸"],
    "card": ["💳", "💰", "💵", "🏦"],
    "карт": ["💳", "💰", "💵", "🏦"],
    "bag": ["💰", "🛍", "💵", "💎"],
    "мешок": ["💰", "💵", "💎", "💲"],
    "bell": ["🔔", "🔕", "📢", "✨"],
    "звон": ["🔔", "🔕", "📢", "✨"],
    "колокол": ["🔔", "🔕", "📢", "✨"],
    "phone": ["📞", "☎", "📱", "📲"],
    "call": ["📞", "☎", "📱", "💬"],
    "телеф": ["📞", "☎", "📱", "📲"],
    "трубк": ["📞", "☎", "📱", "💬"],
    "lock": ["🔒", "🔐", "🔑", "🛡"],
    "замок": ["🔒", "🔐", "🔑", "🛡"],
    "key": ["🔑", "🗝", "🔒", "🔐"],
    "ключ": ["🔑", "🗝", "🔒", "🔐"],
    "vpn": ["🛡", "🌐", "🔒", "🚀"],
    "shield": ["🛡", "🔒", "✅", "⚔"],
    "pro": ["👑", "💎", "⭐", "🔥"],
    "vip": ["👑", "💎", "⭐", "✨"],
    "crown": ["👑", "💎", "🏆", "⭐"],
    "корон": ["👑", "💎", "🏆", "⭐"],
    "sold": ["🏷", "✅", "💰", "🤝"],
    "sale": ["🏷", "💰", "🔥", "🛍"],
    "404": ["🚫", "❌", "⚠", "🔍"],
    "error": ["❌", "⚠", "🚫", "❗"],
    "exit": ["🚪", "🏃", "➡", "👋"],
    "выход": ["🚪", "🏃", "➡", "👋"],
    "door": ["🚪", "🏠", "🔑", "🚶"],
    "hand": ["🤲", "🙌", "🤝", "👏"],
    "руки": ["🤲", "🙌", "🤝", "👏"],
    "ладон": ["🤲", "🙌", "💕", "💖"],
    "heart": ["❤", "💖", "💕", "💓"],
    "сердц": ["❤", "💖", "💕", "💓"],
    "love": ["❤", "🥰", "😍", "💖"],
    "like": ["👍", "🔥", "💯", "👏"],
    "thumb": ["👍", "👌", "💯", "🔥"],
    "палец": ["👍", "👌", "👆", "💯"],
    "check": ["✅", "✔", "☑", "👍"],
    "tick": ["✅", "✔", "☑", "👌"],
    "галоч": ["✅", "✔", "☑", "👍"],
    "fire": ["🔥", "💥", "⚡", "💯"],
    "flame": ["🔥", "💥", "⚡", "✨"],
    "огон": ["🔥", "💥", "⚡", "💯"],
    "lightning": ["⚡", "🔥", "💥", "🔋"],
    "bolt": ["⚡", "🔥", "💥", "✨"],
    "молн": ["⚡", "🔥", "💥", "🔋"],
    "umbrella": ["☂", "☔", "🌧", "💧"],
    "зонт": ["☂", "☔", "🌧", "💧"],
    "lips": ["👄", "💋", "😘", "💄"],
    "kiss": ["💋", "😘", "👄", "💕"],
    "губ": ["👄", "💋", "😘", "💄"],
    "star": ["⭐", "🌟", "✨", "💫"],
    "звезд": ["⭐", "🌟", "✨", "💫"],
    "sparkle": ["✨", "🌟", "💫", "⭐"],
    "diamond": ["💎", "✨", "👑", "💠"],
    "gem": ["💎", "✨", "👑", "💠"],
    "брилл": ["💎", "✨", "👑", "💠"],
    "flag": ["🚩", "🏁", "🏳", "🏴"],
    "флаг": ["🚩", "🏁", "🏳", "🏴"],
    "chat": ["💬", "💭", "🗨", "📩"],
    "msg": ["💬", "📩", "✉", "📱"],
    "сообщ": ["💬", "📩", "✉", "📱"],
    "mail": ["✉", "📩", "📧", "📨"],
    "письм": ["✉", "📩", "📧", "📨"],
    "music": ["🎵", "🎶", "🎧", "🎤"],
    "note": ["🎵", "🎶", "🎼", "🎧"],
    "музык": ["🎵", "🎶", "🎧", "🎤"],
    "run": ["🏃", "💨", "⚡", "👟"],
    "бег": ["🏃", "💨", "⚡", "👟"],
    "question": ["❓", "❔", "🤔", "⁉"],
    "вопрос": ["❓", "❔", "🤔", "⁉"],
    "exclam": ["❗", "❕", "⚠", "‼"],
    "воскл": ["❗", "❕", "⚠", "‼"],
    "percent": ["💯", "📊", "🏷", "📈"],
    "процент": ["💯", "📊", "🏷", "📈"],
    "plus": ["➕", "✨", "✅", "🆙"],
    "minus": ["➖", "🚫", "🔻", "✖"],
    "spiral": ["🌀", "💫", "🔄", "🌌"],
    "спирал": ["🌀", "💫", "🔄", "🌌"],
    "autumn": ["🍂", "🍁", "🍄", "🌧"],
    "осен": ["🍂", "🍁", "🍄", "🌧"],
}


def clean_single_emoji(raw: str) -> str:
    if not raw:
        return ""
    s = raw.strip()
    if s in ALL_KEYCAP_VALUES:
        return s
    base = s.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u200d", "")
    for ch in base:
        if ch in SAFE_SINGLE_EMOJIS:
            return ch
    return ""


def parse_emoji_tokens(text: str) -> list:
    if not text:
        return []
    result = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in DIGIT_KEYCAPS:
            rest = text[i+1:i+3]
            if "\u20e3" in rest:
                kc = DIGIT_KEYCAPS[ch]
                if kc not in result:
                    result.append(kc)
                i += 1
                while i < n and text[i] in ("\ufe0f", "\ufe0e", "\u20e3"):
                    i += 1
                continue
        if ch in SAFE_SINGLE_EMOJIS:
            if ch not in result:
                result.append(ch)
        i += 1
    return result


def clean_pack_title(title: str) -> str:
    if not title:
        return "Custom Pack"
    cleaned = re.sub(r"\s*\(AI\)\s*", " ", title, flags=re.IGNORECASE).strip()
    return cleaned[:64] if cleaned else "Custom Pack"


def sanitize_short_name(base: str, bot_username: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9_]", "_", base)
    clean = re.sub(r"_+", "_", clean).strip("_")
    if not clean or not clean[0].isalpha():
        clean = "pack_" + clean
    suffix = f"_by_{bot_username}"
    max_len = 64 - len(suffix)
    rand_tag = f"_{random.randint(1000, 9999)}"
    core = clean[: max(1, max_len - len(rand_tag))] + rand_tag
    return core + suffix


def extract_sticker_set_name(text: str) -> str:
    if not text:
        return ""
    m = re.search(r"(?:t\.me|telegram\.me)/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", text)
    if m:
        return m.group(1)
    m2 = re.match(r"^([a-zA-Z][a-zA-Z0-9_]{3,63})$", text.strip())
    if m2:
        return m2.group(1)
    return ""


def angle_to_arrow(deg: float) -> str:
    d = deg % 360
    if 337.5 <= d or d < 22.5:
        return "➡"
    if 22.5 <= d < 67.5:
        return "↘"
    if 67.5 <= d < 112.5:
        return "⬇"
    if 112.5 <= d < 157.5:
        return "↙"
    if 157.5 <= d < 202.5:
        return "⬅"
    if 202.5 <= d < 247.5:
        return "↖"
    if 247.5 <= d < 292.5:
        return "⬆"
    return "↗"


def inspect_tgs_bytes(data: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None, "shapes_count": 0, "closed_count": 0}
    try:
        raw = gzip.decompress(data)
        obj = json.loads(raw.decode("utf-8", errors="ignore"))
    except Exception:
        return info

    def walk(node):
        if isinstance(node, dict):
            nm = node.get("nm")
            if isinstance(nm, str) and nm.strip():
                low = nm.strip()
                if not re.match(r"^(Layer|Shape|Group|Fill|Stroke|Transform|Path|Trim|Merge|Repeater|Ellipse|Rectangle|Polystar)\s*\d*$", low, re.I):
                    info["names"].append(low)
            t = node.get("t")
            if isinstance(t, dict):
                d = t.get("d")
                if isinstance(d, dict):
                    k = d.get("k")
                    if isinstance(k, list):
                        for item in k:
                            if isinstance(item, dict) and isinstance(item.get("s"), dict):
                                txt = item["s"].get("t")
                                if isinstance(txt, str) and txt.strip():
                                    info["texts"].append(txt.strip())
            ks = node.get("ks")
            if isinstance(ks, dict) and "r" in ks:
                r_val = ks["r"]
                if isinstance(r_val, dict):
                    k_val = r_val.get("k")
                    if isinstance(k_val, (int, float)) and k_val != 0:
                        info["rotation"] = float(k_val)
            if node.get("ty") == "sh":
                info["shapes_count"] += 1
                it_ks = node.get("ks", {}).get("k", {})
                if isinstance(it_ks, dict) and it_ks.get("c") is True:
                    info["closed_count"] += 1
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for el in node:
                walk(el)

    walk(obj)
    info["texts"] = list(dict.fromkeys(info["texts"]))[:5]
    info["names"] = list(dict.fromkeys(info["names"]))[:8]
    return info


def prepare_preview_image(raw_bytes: bytes) -> Image.Image:
    try:
        im = Image.open(io.BytesIO(raw_bytes))
        if getattr(im, "is_animated", False) and getattr(im, "n_frames", 1) > 1:
            mid = im.n_frames // 2
            im.seek(mid)
        im = im.convert("RGBA")
    except Exception:
        im = Image.new("RGBA", (128, 128), (160, 160, 160, 255))

    bg = Image.new("RGBA", im.size, (160, 160, 160, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB")
    comp.thumbnail((160, 160), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (180, 180), (160, 160, 160))
    x = (180 - comp.width) // 2
    y = (180 - comp.height) // 2
    canvas.paste(comp, (x, y))
    return canvas


def build_grid_jpeg(items: list) -> bytes:
    cols = 4
    rows = math.ceil(len(items) / cols)
    cell_w, cell_h = 190, 215
    grid = Image.new("RGB", (cols * cell_w, rows * cell_h), (145, 145, 145))
    draw = ImageDraw.Draw(grid)
    font = ImageFont.load_default()

    for idx, item in enumerate(items):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w + 5
        y0 = r * cell_h + 25
        draw.rectangle([x0 - 2, y0 - 22, x0 + 182, y0 + 182], outline=(90, 90, 90), width=1)
        draw.text((x0 + 4, y0 - 18), f"#{item['local_idx']}", fill=(255, 255, 255), font=font)
        grid.paste(item["thumb_img"], (x0, y0))

    buf = io.BytesIO()
    grid.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def classify_deterministic(item: dict) -> list:
    orig = (item.get("orig_emoji") or "").strip()
    tgs = item.get("tgs_info") or {}
    texts = tgs.get("texts") or []
    names = tgs.get("names") or []
    rot = tgs.get("rotation")

    combined_text = " ".join(texts + names).strip()

    # 1. Exact single digit
    if len(texts) == 1 and texts[0] in DIGIT_KEYCAPS:
        return [DIGIT_KEYCAPS[texts[0]]]
    orig_clean = orig.replace("\ufe0f", "").replace("\u20e3", "")
    if len(orig_clean) == 1 and orig_clean in DIGIT_KEYCAPS:
        return [DIGIT_KEYCAPS[orig_clean]]

    # 2. Exact single letter (Latin or Cyrillic)
    if len(texts) == 1 and re.match(r"^[A-Za-zА-Яа-яЁё]$", texts[0]):
        return ["🔤"]
    if orig in LETTER_LIST:
        return ["🔤"]

    # 3. Exact punctuation ? or !
    if texts == ["?"] or orig in ("❓", "❔"):
        return ["❓"]
    if texts == ["!"] or orig in ("❗", "❕"):
        return ["❗"]

    # 4. Arrows
    orig_base = clean_single_emoji(orig)
    if orig_base in ARROW_LIST or "arrow" in combined_text.lower() or "стрел" in combined_text.lower():
        if rot is not None:
            return [angle_to_arrow(rot)]
        if orig_base in ARROW_LIST:
            return [orig_base]
        return ["➡"]

    # 5. Keyword matching from TGS metadata
    low_all = combined_text.lower()
    for kw, em_list in KEYWORD_MAP.items():
        if kw in low_all:
            return em_list[:4]

    return []


async def call_openrouter_vision(session: aiohttp.ClientSession, jpeg_bytes: bytes, items: list) -> dict:
    if not OPENROUTER_API_KEY:
        return {}
    import base64
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")

    hints = []
    for it in items:
        tgs = it.get("tgs_info") or {}
        meta = []
        if it.get("orig_emoji"):
            meta.append(f"tag:{it['orig_emoji']}")
        if tgs.get("texts"):
            meta.append(f"txt:{','.join(tgs['texts'])}")
        if tgs.get("names"):
            meta.append(f"layer:{','.join(tgs['names'][:3])}")
        hints.append(f"#{it['local_idx']} ({'; '.join(meta) if meta else 'icon'})")

    prompt = (
        "Analyze each numbered icon cell (#1..#" + str(len(items)) + ") in the image.\n"
        "Hints: " + " | ".join(hints) + "\n"
        "Rules:\n"
        "- If cell is a single letter (A-Z, А-Я): return ONLY 🔤\n"
        "- If cell is a single digit (0-9): return ONLY its keycap 0️⃣..9️⃣\n"
        "- If cell is an arrow: return ONLY 1 matching arrow (⬆ ⬇ ⬅ ➡ ↗ ↘ ↙ ↖)\n"
        "- For ANY other icon/character/symbol: return 3 to 4 distinct relevant Unicode emojis matching what is drawn.\n"
        "- Never repeat identical emoji sets across different icons.\n"
        "Output strictly one line per item: #1: emoji1 emoji2 emoji3"
    )

    models = [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "openrouter/free",
    ]

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": RENDER_EXTERNAL_URL,
        "X-Title": "Podbor4ik",
    }

    for model in models:
        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    ],
                }
            ],
            "temperature": 0.3,
            "max_tokens": 700,
        }
        try:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=35),
            ) as resp:
                if resp.status == 429:
                    await asyncio.sleep(2.5)
                    continue
                if resp.status != 200:
                    continue
                data = await resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                if not content:
                    continue
                parsed = parse_numbered_lines(content, len(items))
                if len(parsed) >= max(1, len(items) // 2):
                    return parsed
        except Exception as e:
            logger.warning(f"OpenRouter model {model} error: {e}")
            continue

    return {}


async def call_groq_fallback(session: aiohttp.ClientSession, items: list) -> dict:
    if not GROQ_API_KEY:
        return {}
    lines = []
    for it in items:
        tgs = it.get("tgs_info") or {}
        desc = []
        if it.get("orig_emoji"):
            desc.append(f"orig={it['orig_emoji']}")
        if tgs.get("texts"):
            desc.append(f"text={tgs['texts']}")
        if tgs.get("names"):
            desc.append(f"layers={tgs['names']}")
        if tgs.get("shapes_count"):
            desc.append(f"shapes={tgs['shapes_count']}")
        lines.append(f"#{it['local_idx']}: {', '.join(desc) if desc else 'abstract icon'}")

    prompt = (
        "Assign relevant Unicode emojis to each numbered item:\n"
        + "\n".join(lines)
        + "\nRules: single letter -> 🔤; single digit -> 0️⃣..9️⃣; arrow -> 1 arrow; "
        "other icons -> 3-4 distinct relevant emojis. Format: #1: emoji1 emoji2 emoji3"
    )

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "qwen/qwen3.8-27b",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
        "max_tokens": 700,
    }
    try:
        async with session.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=aiohttp.ClientTimeout(total=25),
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
                return parse_numbered_lines(content, len(items))
    except Exception as e:
        logger.warning(f"Groq fallback error: {e}")
    return {}


def parse_numbered_lines(text: str, count: int) -> dict:
    out = {}
    for line in text.splitlines():
        m = re.match(r"^\s*#?(\d+)\s*[:.\-)\]]\s*(.+)$", line.strip())
        if m:
            idx = int(m.group(1))
            if 1 <= idx <= count:
                tokens = parse_emoji_tokens(m.group(2))
                if tokens:
                    out[idx] = enforce_category_rules(tokens)
    return out


def enforce_category_rules(tokens: list) -> list:
    if not tokens:
        return ["✨", "💫", "⭐"]
    first = tokens[0]
    if first in ALL_KEYCAP_VALUES:
        return [first]
    if first in LETTER_LIST:
        return ["🔤"]
    if first in ARROW_LIST:
        return [first]
    if first in ("❓", "❔"):
        return ["❓"]
    if first in ("❗", "❕"):
        return ["❗"]

    filtered = [t for t in tokens if t not in ALL_KEYCAP_VALUES and t not in LETTER_LIST]
    if not filtered:
        filtered = ["✨", "💫", "⭐"]
    dedup = []
    for t in filtered:
        if t not in dedup:
            dedup.append(t)
    extras = ["✨", "💫", "⭐", "🔥", "💎", "🎯", "⚡", "🌟"]
    random.shuffle(extras)
    while len(dedup) < 3:
        cand = extras.pop()
        if cand not in dedup:
            dedup.append(cand)
    return dedup[:4]


async def tg_api_call_with_retry(coro_factory, status_msg: Message = None, step_label: str = ""):
    for attempt in range(5):
        try:
            return await coro_factory()
        except TelegramRetryAfter as e:
            wait_sec = int(getattr(e, "retry_after", 30)) + 2
            logger.warning(f"TelegramRetryAfter ({step_label}): waiting {wait_sec}s")
            if status_msg:
                try:
                    await status_msg.edit_text(
                        f"⏳ Telegram попросил паузу {wait_sec} сек. ({step_label}).\n"
                        f"Жду автоматически и продолжаю сборку..."
                    )
                except Exception:
                    pass
            await asyncio.sleep(wait_sec)
        except TelegramBadRequest as e:
            raise e


async def self_ping_loop():
    await asyncio.sleep(30)
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_EXTERNAL_URL, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    logger.info(f"Self-ping status: {resp.status}")
            except Exception as e:
                logger.warning(f"Self-ping failed: {e}")
            await asyncio.sleep(600)


async def start_web_server():
    app = web.Application()

    async def health(request):
        return web.Response(text="Podbor4ik is running!")

    app.router.add_get("/", health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Web server listening on port {port}")


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message):
    if message.from_user.id not in ALLOWED_USERS:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришли ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n"
        "Я сделаю копию с чистым названием и подберу подходящие эмодзи к каждому элементу!"
    )


@dp.message(F.text)
async def handle_pack_link(message: Message):
    if message.from_user.id not in ALLOWED_USERS:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return

    set_name = extract_sticker_set_name(message.text or "")
    if not set_name:
        await message.answer("Пришли корректную ссылку вида https://t.me/addemoji/название или https://t.me/addstickers/название")
        return

    bot: Bot = message.bot
    status_msg = await message.answer("⏳ Встаю в очередь и загружаю набор...")

    async with PACK_QUEUE_LOCK:
        global LAST_CREATE_TS
        try:
            src_set = await bot.get_sticker_set(set_name)
        except Exception as e:
            await status_msg.edit_text(f"❌ Не удалось получить набор `{set_name}`: {e}")
            return

        stickers = src_set.stickers
        total = len(stickers)
        if total == 0:
            await status_msg.edit_text("❌ Набор пуст.")
            return

        await status_msg.edit_text(f"📥 Загружаю и разбираю элементы: 0 из {total}...")

        items = []
        for i, st in enumerate(stickers):
            orig_em = st.emoji or ""
            tgs_info = {}
            raw_file_bytes = b""
            thumb_bytes = b""

            try:
                f_info = await bot.get_file(st.file_id)
                buf = io.BytesIO()
                await bot.download_file(f_info.file_path, buf)
                raw_file_bytes = buf.getvalue()
                if st.is_animated:
                    tgs_info = inspect_tgs_bytes(raw_file_bytes)
            except Exception as e:
                logger.warning(f"Download main file error #{i}: {e}")

            if st.thumbnail:
                try:
                    t_info = await bot.get_file(st.thumbnail.file_id)
                    tbuf = io.BytesIO()
                    await bot.download_file(t_info.file_path, tbuf)
                    thumb_bytes = tbuf.getvalue()
                except Exception:
                    pass

            if not thumb_bytes and not st.is_animated and not st.is_video and raw_file_bytes:
                thumb_bytes = raw_file_bytes

            thumb_img = prepare_preview_image(thumb_bytes)
            items.append({
                "idx": i,
                "sticker": st,
                "orig_emoji": orig_em,
                "tgs_info": tgs_info,
                "raw_bytes": raw_file_bytes,
                "thumb_img": thumb_img,
                "final_emojis": [],
            })

            if (i + 1) % 25 == 0 or (i + 1) == total:
                try:
                    await status_msg.edit_text(f"📥 Загружаю и разбираю элементы: {i + 1} из {total}...")
                except Exception:
                    pass

        unresolved = []
        for it in items:
            det = classify_deterministic(it)
            if det:
                it["final_emojis"] = det
            else:
                unresolved.append(it)

        if unresolved:
            await status_msg.edit_text(f"🧠 Анализирую значки ({len(unresolved)} шт.)...")
            batch_size = 8
            async with aiohttp.ClientSession() as session:
                for b_start in range(0, len(unresolved), batch_size):
                    batch = unresolved[b_start: b_start + batch_size]
                    for loc_i, it in enumerate(batch, start=1):
                        it["local_idx"] = loc_i

                    jpeg_grid = build_grid_jpeg(batch)
                    ai_res = await call_openrouter_vision(session, jpeg_grid, batch)
                    if len(ai_res) < len(batch):
                        fb_res = await call_groq_fallback(session, batch)
                        for k, v in fb_res.items():
                            if k not in ai_res:
                                ai_res[k] = v

                    for it in batch:
                        loc_i = it["local_idx"]
                        if loc_i in ai_res:
                            it["final_emojis"] = ai_res[loc_i]
                        else:
                            orig_clean = clean_single_emoji(it["orig_emoji"])
                            base_list = [orig_clean] if orig_clean else []
                            it["final_emojis"] = enforce_category_rules(base_list)

                    done_cnt = min(b_start + batch_size, len(unresolved))
                    if done_cnt % 16 == 0 or done_cnt == len(unresolved):
                        try:
                            await status_msg.edit_text(f"🧠 Анализирую значки: {done_cnt} из {len(unresolved)}...")
                        except Exception:
                            pass

        me = await bot.get_me()
        new_short_name = sanitize_short_name(set_name, me.username)
        new_title = clean_pack_title(src_set.title)
        sticker_type = src_set.sticker_type

        input_stickers = []
        for it in items:
            st = it["sticker"]
            if st.is_animated:
                fmt = "animated"
                ext = "tgs"
            elif st.is_video:
                fmt = "video"
                ext = "webm"
            else:
                fmt = "static"
                ext = "webp"

            file_obj = BufferedInputFile(it["raw_bytes"], filename=f"item_{it['idx']}.{ext}")
            em_list = it["final_emojis"] or ["✨", "💫", "⭐"]
            input_stickers.append(
                InputSticker(
                    sticker=file_obj,
                    format=fmt,
                    emoji_list=em_list,
                )
            )

        now = time.time()
        since_last = now - LAST_CREATE_TS
        if since_last < 12.0:
            await asyncio.sleep(12.0 - since_last)

        await status_msg.edit_text(f"📦 Создаю набор в Telegram ({total} шт.)...")

        first_batch = input_stickers[:50]
        rest_stickers = input_stickers[50:]

        try:
            await tg_api_call_with_retry(
                lambda: bot.create_new_sticker_set(
                    user_id=message.from_user.id,
                    name=new_short_name,
                    title=new_title,
                    stickers=first_batch,
                    sticker_type=sticker_type,
                ),
                status_msg=status_msg,
                step_label="создание основы набора",
            )
            LAST_CREATE_TS = time.time()
        except Exception as e:
            await status_msg.edit_text(f"❌ Не удалось создать набор в Telegram: {e}")
            return

        if rest_stickers:
            for idx_add, inp_st in enumerate(rest_stickers, start=51):
                await asyncio.sleep(1.8)
                try:
                    await tg_api_call_with_retry(
                        lambda s=inp_st: bot.add_sticker_to_set(
                            user_id=message.from_user.id,
                            name=new_short_name,
                            sticker=s,
                        ),
                        status_msg=status_msg,
                        step_label=f"элемент {idx_add}/{total}",
                    )
                except Exception as e:
                    logger.warning(f"Failed adding sticker #{idx_add}: {e}")

                if idx_add % 15 == 0 or idx_add == total:
                    try:
                        await status_msg.edit_text(f"📦 Добавляю элементы в набор: {idx_add} из {total}...")
                    except Exception:
                        pass

        prefix = "addemoji" if sticker_type == "custom_emoji" else "addstickers"
        link = f"https://t.me/{prefix}/{new_short_name}"
        await status_msg.edit_text(
            f"✅ Готово! Набор «{new_title}» успешно создан ({total} шт.).\n\n"
            f"🔗 Ссылка: {link}"
        )


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")
    bot = Bot(token=BOT_TOKEN)
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
