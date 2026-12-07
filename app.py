import asyncio
import base64
import gzip
import json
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
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY", "").strip()
    or os.environ.get("OPENROUTER_API_KEY", "").strip()
)
ALLOWED_USER_ID = 473133388
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = {
    "😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "🙃", "😉", "😊", "😇",
    "🥰", "😍", "🤩", "😘", "😗", "😚", "😙", "😋", "😛", "😜", "🤪", "😝", "🤑",
    "🤗", "🤭", "🤫", "🤔", "🤐", "🤨", "😐", "😑", "😶", "😏", "😒", "🙄", "😬",
    "🤥", "😌", "😔", "😪", "🤤", "😴", "😷", "🤒", "🤕", "🤢", "🤮", "🤧", "🥵",
    "🥶", "🥴", "😵", "🤯", "🤠", "🥳", "😎", "🤓", "🧐", "😕", "😟", "🙁", "😮",
    "😯", "😲", "😳", "🥺", "😦", "😧", "😨", "😰", "😥", "😢", "😭", "😱", "😖",
    "😣", "😞", "😓", "😩", "😫", "🥱", "😤", "😡", "😠", "🤬", "😈", "👿", "💀",
    "💩", "🤡", "👹", "👺", "👻", "👽", "👾", "🤖", "😺", "😸", "😹", "😻", "😼",
    "😽", "🙀", "😿", "😾", "🙈", "🙉", "🙊", "💋", "💌", "💘", "💝", "💖", "💗",
    "💓", "💞", "💕", "💟", "💔", "🧡", "💛", "💚", "💙", "💜", "🤎", "🖤", "🤍",
    "💯", "💢", "💥", "💫", "💦", "💨", "🕳", "💣", "💬", "🗨", "🗯", "💭", "💤",
    "👋", "🤚", "🖐", "✋", "🖖", "👌", "🤏", "✌", "🤞", "🤟", "🤘", "🤙", "👈",
    "👉", "👆", "🖕", "👇", "☝", "👍", "👎", "✊", "👊", "🤛", "🤜", "👏", "🙌",
    "👐", "🤲", "🤝", "🙏", "✍", "💅", "🤳", "💪", "🦵", "🦶", "👂", "🦻", "👃",
    "🧠", "🦷", "🦴", "👀", "👁", "👅", "👄", "👶", "🧒", "👦", "👧", "🧑", "👱",
    "👨", "🧔", "👩", "🧓", "👴", "👵", "🙍", "🙎", "🙅", "🙆", "💁", "🙋", "🧏",
    "🙇", "🤦", "🤷", "👮", "🕵", "💂", "👷", "🤴", "👸", "👳", "👲", "🧕", "🤵",
    "👰", "🤰", "🤱", "👼", "🎅", "🤶", "🦸", "🦹", "🧙", "🧚", "🧛", "🧜", "🧝",
    "🧞", "🧟", "💆", "💇", "🚶", "🏃", "💃", "🕺", "🕴", "👯", "🧖", "🧗", "🤺",
    "🏇", "⛷", "🏂", "🏌", "🏄", "🚣", "🏊", "⛹", "🏋", "🚴", "🚵", "🤸", "🤼",
    "🤽", "🤾", "🤹", "🧘", "🛀", "🛌", "👭", "👫", "👬", "💏", "💑", "👪", "🗣",
    "👤", "👥", "👣", "🐵", "🐒", "🦍", "🦧", "🐶", "🐕", "🦮", "🐩", "🐺", "🦊",
    "🦝", "🐱", "🐈", "🦁", "🐯", "🐅", "🐆", "🐴", "🐎", "🦄", "🦓", "🦌", "🐮",
    "🐂", "🐃", "🐄", "🐷", "🐖", "🐗", "🐽", "🐏", "🐑", "🐐", "🐪", "🐫", "🦙",
    "🦒", "🐘", "🦏", "🦛", "🐭", "🐁", "🐀", "🐹", "🐰", "🐇", "🐿", "🦔", "🦇",
    "🐻", "🐨", "🐼", "🦥", "🦦", "🦨", "🦘", "🦡", "🐾", "🦃", "🐔", "🐓", "🐣",
    "🐤", "🐥", "🐦", "🐧", "🕊", "🦅", "🦆", "🦢", "🦉", "🦩", "🦚", "🦜", "🐸",
    "🐊", "🐢", "🦎", "🐍", "🐲", "🐉", "🦕", "🦖", "🐳", "🐋", "🐬", "🐟", "🐠",
    "🐡", "🦈", "🐙", "🐚", "🐌", "🦋", "🐛", "🐜", "🐝", "🐞", "🦗", "🕷", "🕸",
    "🦂", "🦟", "🦠", "💐", "🌸", "💮", "🏵", "🌹", "🥀", "🌺", "🌻", "🌼", "🌷",
    "🌱", "🌲", "🌳", "🌴", "🌵", "🌾", "🌿", "☘", "🍀", "🍁", "🍂", "🍃", "🍇",
    "🍈", "🍉", "🍊", "🍋", "🍌", "🍍", "🥭", "🍎", "🍏", "🍐", "🍑", "🍒", "🍓",
    "🥝", "🍅", "🥥", "🥑", "🍆", "🥔", "🥕", "🌽", "🌶", "🥒", "🥬", "🥦", "🧄",
    "🧅", "🍄", "🥜", "🌰", "🍞", "🥐", "🥖", "🥨", "🥯", "🥞", "🧇", "🧀", "🍖",
    "🍗", "🥩", "🥓", "🍔", "🍟", "🍕", "🌭", "🥪", "🌮", "🌯", "🥙", "🧆", "🥚",
    "🍳", "🥘", "🍲", "🥣", "🥗", "🍿", "🧈", "🧂", "🥫", "🍱", "🍘", "🍙", "🍚",
    "🍛", "🍜", "🍝", "🍠", "🍢", "🍣", "🍤", "🍥", "🥮", "🍡", "🥟", "🥠", "🥡",
    "🦀", "🦞", "🦐", "🦑", "🦪", "🍦", "🍧", "🍨", "🍩", "🍪", "🎂", "🍰", "🧁",
    "🥧", "🍫", "🍬", "🍭", "🍮", "🍯", "🍼", "🥛", "☕", "🍵", "🍶", "🍾", "🍷",
    "🍸", "🍹", "🍺", "🍻", "🥂", "🥃", "🥤", "🧃", "🧉", "🧊", "🥢", "🍽", "🍴",
    "🥄", "🔪", "🏺", "🌍", "🌎", "🌏", "🌐", "🗺", "🧭", "🏔", "⛰", "🌋", "🗻",
    "🏕", "🏖", "🏜", "🏝", "🏞", "🏟", "🏛", "🏗", "🧱", "🏘", "🏚", "🏠", "🏡",
    "🏢", "🏣", "🏤", "🏥", "🏦", "🏨", "🏩", "🏪", "🏫", "🏬", "🏭", "🏯", "🏰",
    "💒", "🗼", "🗽", "⛪", "🕌", "🛕", "🕍", "⛩", "🕋", "⛲", "⛺", "🌁", "🌃",
    "🏙", "🌄", "🌅", "🌆", "🌇", "🌉", "♨", "🎠", "🎡", "🎢", "💈", "🎪", "🚂",
    "🚃", "🚄", "🚅", "🚆", "🚇", "🚈", "🚉", "🚊", "🚝", "🚞", "🚋", "🚌", "🚍",
    "🚎", "🚐", "🚑", "🚒", "🚓", "🚔", "🚕", "🚖", "🚗", "🚘", "🚙", "🚚", "🚛",
    "🚜", "🏎", "🏍", "🛵", "🦽", "🦼", "🛺", "🚲", "🛴", "🛹", "🚏", "🛣", "🛤",
    "🛢", "⛽", "🚨", "🚥", "🚦", "🛑", "🚧", "⚓", "⛵", "🛶", "🚤", "🛳", "⛴",
    "🛥", "🚢", "✈", "🛩", "🛫", "🛬", "🪂", "💺", "🚁", "🚟", "🚠", "🚡", "🛰",
    "🚀", "🛸", "🛎", "🧳", "⌛", "⏳", "⌚", "⏰", "⏱", "⏲", "🕰", "🕛", "🕧",
    "🕐", "🕜", "🕑", "🕝", "🕒", "🕞", "🕓", "🕟", "🕔", "🕠", "🕕", "🕡", "🕖",
    "🕢", "🕗", "🕣", "🕘", "🕤", "🕙", "🕥", "🕚", "🕦", "🌑", "🌒", "🌓", "🌔",
    "🌕", "🌖", "🌗", "🌘", "🌙", "🌚", "🌛", "🌜", "🌡", "☀", "🌝", "🌞", "🪐",
    "⭐", "🌟", "🌠", "🌌", "☁", "⛅", "⛈", "🌤", "🌥", "🌦", "🌧", "🌨", "🌩",
    "🌪", "🌫", "🌬", "🌀", "🌈", "🌂", "☂", "☔", "⛱", "⚡", "❄", "☃", "⛄",
    "☄", "🔥", "💧", "🌊", "🎃", "🎄", "🎆", "🎇", "🧨", "✨", "🎈", "🎉", "🎊",
    "🎋", "🎍", "🎎", "🎏", "🎐", "🎑", "🧧", "🎀", "🎁", "🎗", "🎟", "🎫", "🎖",
    "🏆", "🏅", "🥇", "🥈", "🥉", "⚽", "⚾", "🥎", "🏀", "🏐", "🏈", "🏉", "🎾",
    "🥏", "🎳", "🏏", "🏑", "🏒", "🥍", "🏓", "🏸", "🥊", "🥋", "🥅", "⛳", "⛸",
    "🎣", "🤿", "🎽", "🎿", "🛷", "🥌", "🎯", "🪀", "🪁", "🎱", "🔮", "🧿", "🎮",
    "🕹", "🎰", "🎲", "🧩", "🧸", "♠", "♥", "♦", "♣", "♟", "🃏", "🀄", "🎴",
    "🎭", "🖼", "🎨", "🧵", "🧶", "👓", "🕶", "🥽", "🥼", "🦺", "👔", "👕", "👖",
    "🧣", "🧤", "🧥", "🧦", "👗", "👘", "🥻", "🩱", "🩲", "🩳", "👙", "👚", "👛",
    "👜", "👝", "🛍", "🎒", "👞", "👟", "🥾", "🥿", "👠", "👡", "🩰", "👢", "👑",
    "👒", "🎩", "🎓", "🧢", "⛑", "📿", "💄", "💍", "💎", "🔇", "🔈", "🔉", "🔊",
    "📢", "📣", "📯", "🔔", "🔕", "🎼", "🎵", "🎶", "🎙", "🎚", "🎛", "🎤", "🎧",
    "📻", "🎷", "🎸", "🎹", "🎺", "🎻", "🪕", "🥁", "📱", "📲", "☎", "📞", "📟",
    "📠", "🔋", "🔌", "💻", "🖥", "🖨", "⌨", "🖱", "🖲", "💽", "💾", "💿", "📀",
    "🧮", "🎥", "🎞", "📽", "🎬", "📺", "📷", "📸", "📹", "📼", "🔍", "🔎", "🕯",
    "💡", "🔦", "🏮", "🪔", "📔", "📕", "📖", "📗", "📘", "📙", "📚", "📓", "📒",
    "📃", "📜", "📄", "📰", "🗞", "📑", "🔖", "🏷", "💰", "🪙", "💴", "💵", "💶",
    "💷", "💸", "💳", "🧾", "💹", "✉", "📧", "📨", "📩", "📤", "📥", "📦", "📫",
    "📪", "📬", "📭", "📮", "🗳", "✏", "✒", "🖋", "🖊", "🖌", "🖍", "📝", "💼",
    "📁", "📂", "🗂", "📅", "📆", "🗒", "🗓", "📇", "📈", "📉", "📊", "📋", "📌",
    "📍", "📎", "🖇", "📏", "📐", "✂", "🗃", "🗄", "🗑", "🔒", "🔓", "🔏", "🔐",
    "🔑", "🗝", "🔨", "🪓", "⛏", "⚒", "🛠", "🗡", "⚔", "🔫", "🏹", "🛡", "🔧",
    "🔩", "⚙", "🗜", "⚖", "🦯", "🔗", "⛓", "🧰", "🧲", "⚗", "🧪", "🧫", "🧬",
    "🔬", "🔭", "📡", "💉", "🩸", "💊", "🩹", "🩺", "🚪", "🛏", "🛋", "🪑", "🚽",
    "🚿", "🛁", "🪒", "🧴", "🧷", "🧹", "🧺", "🧻", "🧼", "🧽", "🧯", "🛒", "🚬",
    "⚰", "⚱", "🗿", "🏧", "🚮", "🚰", "♿", "🚹", "🚺", "🚻", "🚼", "🚾", "🛂",
    "🛃", "🛄", "🛅", "⚠", "🚸", "⛔", "🚫", "🚳", "🚭", "🚯", "🚱", "🚷", "📵",
    "🔞", "☢", "☣", "⬆", "↗", "➡", "↘", "⬇", "↙", "⬅", "↖", "↕", "↔", "↩",
    "↪", "⤴", "⤵", "🔃", "🔄", "🔙", "🔚", "🔛", "🔜", "🔝", "🛐", "⚛", "🕉",
    "✡", "☸", "☯", "✝", "☦", "☪", "☮", "🕎", "🔯", "♈", "♉", "♊", "♋", "♌",
    "♍", "♎", "♏", "♐", "♑", "♒", "♓", "⛎", "🔀", "🔁", "🔂", "▶", "⏩", "⏭",
    "⏯", "◀", "⏪", "⏮", "🔼", "⏫", "🔽", "⏬", "⏸", "⏹", "⏺", "⏏", "🎦", "🔅",
    "🔆", "📶", "📳", "📴", "♀", "♂", "⚧", "✖", "➕", "➖", "➗", "♾", "‼", "⁉",
    "❓", "❔", "❕", "❗", "〰", "💱", "💲", "⚕", "♻", "⚜", "🔱", "📛", "🔰", "⭕",
    "✅", "☑", "✔", "❌", "❎", "➰", "➿", "〽", "✳", "✴", "❇", "©", "®", "™",
    "🔠", "🔡", "🔢", "🔣", "🔤", "🅰", "🆎", "🅱", "🆑", "🆒", "🆓", "ℹ", "🆔",
    "Ⓜ", "🆕", "🆖", "🅾", "🆗", "🅿", "🆘", "🆙", "🆚", "🈁", "🈂", "🈷", "🈶",
    "🈯", "🉐", "🈹", "🈚", "🈲", "🉑", "🈸", "🈴", "🈳", "㊗", "㊙", "🈺", "🈵",
    "🔴", "🟠", "🟡", "🟢", "🔵", "🟣", "🟤", "⚫", "⚪", "🟥", "🟧", "🟨", "🟩",
    "🟦", "🟪", "🟫", "⬛", "⬜", "◼", "◻", "◾", "◽", "▪", "▫", "🔶", "🔷", "🔸",
    "🔹", "🔺", "🔻", "💠", "🔘", "🔳", "🔲", "🏁", "🚩", "🎌", "🏴", "🏳"
}

DIGIT_GROUPS = {
    "0": ["🔢", "💯", "⭕", "🔵", "⚪", "🎯"],
    "1": ["🔢", "🥇", "☝", "🏆", "⭐", "💯"],
    "2": ["🔢", "🥈", "✌", "👯", "💫", "💯"],
    "3": ["🔢", "🥉", "👌", "☘", "✨", "💯"],
    "4": ["🔢", "🍀", "🎲", "💠", "✨", "💯"],
    "5": ["🔢", "🖐", "⭐", "✋", "✨", "💯"],
    "6": ["🔢", "🎲", "🎯", "💫", "✨", "💯"],
    "7": ["🔢", "🎰", "🍀", "🌟", "✨", "💯"],
    "8": ["🔢", "🎱", "♾", "💫", "✨", "💯"],
    "9": ["🔢", "💯", "🔥", "🌟", "✨", "🎯"],
}

LETTER_GROUP = ["🔤", "🅰", "🅱", "🔠", "🔡", "💬", "💭", "ℹ"]

EMOTION_GROUPS = [
    ["😂", "🤣", "😆", "😹", "😄", "😁", "😃", "😀"],
    ["😊", "🙂", "☺", "😇", "😌", "🥰", "😍", "🤩"],
    ["😭", "😢", "🥺", "😥", "😓", "😞", "😔", "💔"],
    ["😡", "😠", "🤬", "😤", "💢", "👿", "😈", "💥"],
    ["😱", "😨", "😰", "😮", "😯", "😲", "😳", "🤯"],
    ["😎", "😏", "😜", "🤪", "😛", "😝", "🥳", "🔥"],
    ["❤️", "🧡", "💛", "💚", "💙", "💜", "💖", "💕", "💗", "💓", "💘", "💝"],
    ["👍", "👌", "✌", "🤞", "🤟", "🤘", "👏", "🙌", "💪", "✅", "✔", "🆗"],
    ["🔥", "⚡", "💥", "✨", "⭐", "🌟", "💯", "🚀"],
    ["⬆", "⬇", "⬅", "➡", "↗", "↘", "↙", "↖", "🔄", "🔃"],
    ["💲", "💵", "💰", "💸", "💳", "🤑", "💎", "🪙"],
]


def clean_emoji(ch: str) -> str:
    if not ch:
        return ""
    base = ch.replace("\ufe0f", "").replace("\u200d", "").strip()
    if base in SAFE_TELEGRAM_EMOJIS:
        return base
    return ""


def extract_safe_emojis(text: str) -> list[str]:
    seen = set()
    res = []
    for ch in text:
        c = clean_emoji(ch)
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    return res


def pad_emojis(emojis: list[str], hint: str = "", fallback_base: str = "😀") -> list[str]:
    clean_hint = hint.strip()
    if clean_hint in DIGIT_GROUPS:
        return DIGIT_GROUPS[clean_hint][:7]
    if len(clean_hint) == 1 and clean_hint.isalpha():
        return LETTER_GROUP[:7]

    seen = set()
    result = []
    for e in emojis:
        c = clean_emoji(e)
        if c and c not in seen:
            seen.add(c)
            result.append(c)

    if not result:
        fb = clean_emoji(fallback_base) or "😀"
        result.append(fb)
        seen.add(fb)

    if len(result) < 6:
        primary = result[0]
        matched_group = None
        for grp in EMOTION_GROUPS:
            if primary in grp:
                matched_group = grp
                break
        if not matched_group:
            matched_group = ["😀", "😄", "😊", "✨", "🔥", "👍", "💯"]
        for cand in matched_group:
            c = clean_emoji(cand)
            if c and c not in seen:
                seen.add(c)
                result.append(c)
            if len(result) >= 6:
                break

    return result[:8]


def extract_tgs_metadata(raw_bytes: bytes) -> str:
    try:
        decompressed = gzip.decompress(raw_bytes)
        data = json.loads(decompressed.decode("utf-8", errors="ignore"))
        tokens = []

        def walk(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k in ("nm", "t") and isinstance(v, str):
                        s = v.strip()
                        if s and len(s) <= 30 and not s.startswith(("Layer", "Shape", "Group", "Comp", "Pre-comp", "Outlines")):
                            tokens.append(s)
                    else:
                        walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(data)
        unique = []
        seen = set()
        for t in tokens:
            if t not in seen:
                seen.add(t)
                unique.append(t)
        return " ".join(unique[:8])
    except Exception:
        return ""


def make_gray_preview_jpeg(image_bytes: bytes) -> bytes:
    try:
        im = Image.open(BytesIO(image_bytes)).convert("RGBA")
        bg = Image.new("RGBA", im.size, (160, 160, 160, 255))
        bg.paste(im, (0, 0), im)
        out = BytesIO()
        bg.convert("RGB").save(out, format="JPEG", quality=85)
        return out.getvalue()
    except Exception:
        return image_bytes


def build_grid_image(jpeg_list: list[bytes]) -> bytes:
    cols = 3
    rows = (len(jpeg_list) + cols - 1) // cols
    cell_w, cell_h = 160, 160
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (160, 160, 160))
    for i, jb in enumerate(jpeg_list):
        try:
            tile = Image.open(BytesIO(jb)).convert("RGB").resize((cell_w - 8, cell_h - 8))
            r, c = divmod(i, cols)
            canvas.paste(tile, (c * cell_w + 4, r * cell_h + 4))
        except Exception:
            pass
    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return out.getvalue()


async def get_available_models(session: ClientSession) -> tuple[list[str], list[str]]:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    vision_models = []
    text_models = []
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                for m in data.get("data", []):
                    mid = m.get("id", "")
                    low = mid.lower()
                    if any(bad in low for bad in ("whisper", "guard", "orpheus", "muse", "tts", "stt")):
                        continue
                    if "vision" in low or "llama-4" in low or "qwen" in low:
                        vision_models.append(mid)
                    else:
                        text_models.append(mid)
    except Exception as e:
        logging.warning(f"Failed to list models: {e}")

    if not text_models:
        text_models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    return vision_models, text_models


async def call_groq_chat(session: ClientSession, models: list[str], messages: list[dict], max_tokens: int = 500) -> tuple[str, str]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    last_err = ""
    for model in models:
        for attempt in range(3):
            payload = {
                "model": model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": max_tokens,
            }
            try:
                async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        content = data["choices"][0]["message"]["content"]
                        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
                        return content, ""
                    last_err = f"{model} HTTP {resp.status}"
                    if resp.status == 429:
                        await asyncio.sleep(2.5 * (attempt + 1))
                        continue
                    break
            except Exception as e:
                last_err = str(e)
                await asyncio.sleep(1.5)
    return "", last_err


async def analyze_batch(
    session: ClientSession,
    batch_items: list[dict],
    vision_models: list[str],
    text_models: list[str],
    pack_title: str,
) -> tuple[list[list[str]], str]:
    n = len(batch_items)
    results: list[list[str]] = [[] for _ in range(n)]
    warning = ""

    need_ai_indices = []
    for i, item in enumerate(batch_items):
        meta = item["tgs_meta"].strip()
        if meta in DIGIT_GROUPS:
            results[i] = DIGIT_GROUPS[meta][:7]
        elif len(meta) == 1 and meta.isalpha():
            results[i] = LETTER_GROUP[:7]
        else:
            need_ai_indices.append(i)

    if not need_ai_indices:
        return results, ""

    if vision_models:
        sub_jpegs = [batch_items[i]["jpeg"] for i in need_ai_indices]
        grid_bytes = build_grid_image(sub_jpegs)
        b64 = base64.b64encode(grid_bytes).decode("utf-8")
        hints_lines = []
        for idx_pos, orig_i in enumerate(need_ai_indices, 1):
            hint = batch_items[orig_i]["tgs_meta"] or batch_items[orig_i]["orig_emoji"]
            hints_lines.append(f"{idx_pos}: hint='{hint}'")

        prompt = (
            f"You see a 3-column grid of {len(need_ai_indices)} numbered sticker icons (left-to-right, top-to-bottom) "
            f"from pack '{pack_title}'.\n"
            "For EACH numbered cell, output 6 matching standard single Unicode emojis.\n"
            "Rules:\n"
            "- If a cell is a digit 0-9, output number-related emojis (like 🔢 💯 🥇 🎲).\n"
            "- If a cell is a letter A-Z / А-Я, output ONLY text/letter emojis: 🔤 🅰 🅱 🔠 🔡 💬 💭.\n"
            "- If a cell is an icon/face/symbol, match its exact visual meaning and emotion.\n"
            "Format strictly one line per item: '1: 😀😄😊✨🔥👍'\n"
            "Hints:\n" + "\n".join(hints_lines)
        )
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                ],
            }
        ]
        reply, err = await call_groq_chat(session, vision_models, messages, max_tokens=650)
        if reply:
            for line in reply.splitlines():
                m = re.match(r"^\s*(\d+)\s*[:.)-]\s*(.+)$", line)
                if m:
                    num = int(m.group(1))
                    if 1 <= num <= len(need_ai_indices):
                        orig_i = need_ai_indices[num - 1]
                        parsed = extract_safe_emojis(m.group(2))
                        if parsed:
                            results[orig_i] = pad_emojis(
                                parsed,
                                hint=batch_items[orig_i]["tgs_meta"],
                                fallback_base=batch_items[orig_i]["orig_emoji"],
                            )
        elif err:
            warning = err

    still_missing = [i for i in need_ai_indices if not results[i]]
    if still_missing and text_models:
        lines_in = []
        for idx_pos, orig_i in enumerate(still_missing, 1):
            desc = batch_items[orig_i]["tgs_meta"] or batch_items[orig_i]["orig_emoji"]
            lines_in.append(f"{idx_pos}: {desc}")

        text_prompt = (
            f"Sticker pack: '{pack_title}'. For each item below, give 6 fitting single Unicode emojis.\n"
            "If item is a digit 0-9 -> use 🔢 💯 🥇 🎲. If a single letter -> use ONLY 🔤 🅰 🅱 🔠 🔡 💬.\n"
            "Format strictly: '1: 😀😄😊✨🔥👍'\n"
            + "\n".join(lines_in)
        )
        reply_t, err_t = await call_groq_chat(
            session, text_models, [{"role": "user", "content": text_prompt}], max_tokens=500
        )
        if reply_t:
            for line in reply_t.splitlines():
                m = re.match(r"^\s*(\d+)\s*[:.)-]\s*(.+)$", line)
                if m:
                    num = int(m.group(1))
                    if 1 <= num <= len(still_missing):
                        orig_i = still_missing[num - 1]
                        parsed = extract_safe_emojis(m.group(2))
                        if parsed:
                            results[orig_i] = pad_emojis(
                                parsed,
                                hint=batch_items[orig_i]["tgs_meta"],
                                fallback_base=batch_items[orig_i]["orig_emoji"],
                            )
        elif err_t and not warning:
            warning = err_t

    for i in range(n):
        if not results[i]:
            results[i] = pad_emojis(
                [],
                hint=batch_items[i]["tgs_meta"],
                fallback_base=batch_items[i]["orig_emoji"],
            )

    return results, warning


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
        "Я сделаю копию с чистым названием и подберу по 6–8 подходящих смайликов для каждого элемента!"
    )


@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not GROQ_API_KEY:
        await message.reply("❌ Не задан GROQ_API_KEY в переменных Render.")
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю превью и метаданные...")

    prepared = []
    for item in sticker_set.stickers:
        tgs_meta = ""
        if item.is_animated:
            tgs_io = BytesIO()
            try:
                await bot.download(item, destination=tgs_io)
                tgs_meta = extract_tgs_metadata(tgs_io.getvalue())
            except Exception:
                pass

        thumb = item.thumbnail if item.thumbnail else item
        thumb_io = BytesIO()
        jpeg_bytes = b""
        try:
            await bot.download(thumb, destination=thumb_io)
            jpeg_bytes = make_gray_preview_jpeg(thumb_io.getvalue())
        except Exception:
            pass

        orig_emoji = clean_emoji(item.emoji or "") or "😀"
        prepared.append({
            "sticker": item,
            "tgs_meta": tgs_meta,
            "jpeg": jpeg_bytes,
            "orig_emoji": orig_emoji,
        })

    input_stickers = []
    batch_size = 6

    async with ClientSession() as session:
        vision_models, text_models = await get_available_models(session)
        for start_idx in range(0, total, batch_size):
            batch = prepared[start_idx : start_idx + batch_size]
            emoji_lists, _ = await analyze_batch(
                session, batch, vision_models, text_models, sticker_set.title
            )

            for item_dict, elist in zip(batch, emoji_lists):
                st = item_dict["sticker"]
                safe_list = [clean_emoji(x) for x in elist if clean_emoji(x)]
                if not safe_list:
                    safe_list = ["😀"]
                input_stickers.append(
                    InputSticker(
                        sticker=st.file_id,
                        format=detect_format(st),
                        emoji_list=safe_list[:8],
                    )
                )

            done = min(start_idx + batch_size, total)
            if done % 18 == 0 or done == total:
                try:
                    await status_msg.edit_text(f"Подобрано эмодзи: {done} из {total}...")
                except Exception:
                    pass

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
                    await asyncio.sleep(e.retry_after + 1)
            await asyncio.sleep(0.8)

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")


async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")


async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_URL, timeout=15) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
            except Exception as e:
                logging.warning(f"Self-ping failed: {e}")
            await asyncio.sleep(600)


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
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
