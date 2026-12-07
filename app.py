import asyncio
import base64
import gzip
import json
import logging
import os
import re
import time
from io import BytesIO
from PIL import Image, ImageOps
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY", "")).strip()
ALLOWED_USER_ID = 473133388
SELF_URL = "https://podbor4ik.onrender.com"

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
    "💋", "💌", "💘", "💝", "💖", "💗", "💓", "💞", "💕", "💟", "💔", "❤️", "🧡",
    "💛", "💚", "💙", "💜", "🤎", "🖤", "🤍", "💯", "💢", "💥", "💫", "💦", "💨",
    "🕳", "💣", "💬", "💭", "💤",
    "👋", "🤚", "🖐", "✋", "🖖", "👌", "🤌", "🤏", "✌️", "🤞", "🤟", "🤘", "🤙",
    "👈", "👉", "👆", "🖕", "👇", "☝️", "👍", "👎", "✊", "👊", "🤛", "🤜", "👏",
    "🙌", "👐", "🤲", "🤝", "🙏", "💪", "👀", "👁", "🧠", "🫀", "🫁", "🦷", "🦴",
    "🐶", "🐱", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼", "🐻‍❄️", "🐨", "🐯", "🦁", "🐮",
    "🐷", "🐸", "🐵", "🙈", "🙉", "🙊", "🐔", "🐧", "🐦", "🐤", "🦆", "🦅", "🦉",
    "🦇", "🐺", "🐗", "🐴", "🦄", "🐝", "🐛", "🦋", "🐌", "🐞", "🐜", "🦟", "🦗",
    "🕷", "🦂", "🐢", "🐍", "🦎", "🦖", "🦕", "🐙", "🦑", "🦐", "🦞", "🦀", "🐡",
    "🐠", "🐟", "🐬", "🐳", "🐋", "🦈", "🐊", "🐅", "🐆", "🦓", "🦍", "🦧", "🐘",
    "🦛", "🦏", "🐪", "🐫", "🦒", "🦘", "🐃", "🐂", "🐄", "🐎", "🐖", "🐏", "🐑",
    "🦙", "🐐", "🦌", "🐕", "🐩", "🦮", "🐈", "🐓", "🦃", "🦚", "🦜", "🦢", "🦩",
    "🕊", "🐇", "🦝", "🦨", "🦡", "🦦", "🦥", "🐁", "🐀", "🐿", "🦔",
    "🌸", "💮", "🏵", "🌹", "🥀", "🌺", "🌻", "🌼", "🌷", "🌱", "🌲", "🌳", "🌴",
    "🌵", "🌾", "🌿", "☘️", "🍀", "🍁", "🍂", "🍃", "🌍", "🌎", "🌏", "🌐", "🌑",
    "🌒", "🌓", "🌔", "🌕", "🌖", "🌗", "🌘", "🌙", "🌚", "🌛", "🌜", "☀️", "🌝",
    "🌞", "⭐", "🌟", "🌠", "☁️", "⛅", "⛈", "🌤", "🌥", "🌦", "🌧", "🌨", "🌩",
    "🌪", "🌫", "🌬", "🌀", "🌈", "🌂", "☂️", "☔", "⚡", "❄️", "☃️", "⛄", "☄️",
    "🔥", "💧", "🌊",
    "🍏", "🍎", "🍐", "🍊", "🍋", "🍌", "🍉", "🍇", "🍓", "🫐", "🍈", "🍒", "🍑",
    "🥭", "🍍", "🥥", "🥝", "🍅", "🍆", "🥑", "🥦", "🥬", "🥒", "🌶", "🫑", "🌽",
    "🥕", "🫒", "🧄", "🧅", "🥔", "🍠", "🥐", "🥯", "🍞", "🥖", "🥨", "🧀", "🥚",
    "🍳", "🧈", "🥞", "🧇", "🥓", "🥩", "🍗", "🍖", "🌭", "🍔", "🍟", "🍕", "🫓",
    "🥪", "🥙", "🧆", "🌮", "🌯", "🫔", "🥗", "🥘", "🫕", "🥫", "🍝", "🍜", "🍲",
    "🍛", "🍣", "🍱", "🥟", "🦪", "🍤", "🍙", "🍚", "🍘", "🍥", "🥠", "🥮", "🍢",
    "🍡", "🍧", "🍨", "🍦", "🥧", "🧁", "🍰", "🎂", "🍮", "🍭", "🍬", "🍫", "🍿",
    "🍩", "🍪", "🌰", "🥜", "🍯", "🥛", "🍼", "☕", "🫖", "🍵", "🧃", "🥤", "🧋",
    "🍶", "🍺", "🍻", "🥂", "🍷", "🥃", "🍸", "🍹", "🧉", "🍾", "🧊",
    "⚽", "🏀", "🏈", "⚾", "🥎", "🎾", "🏐", "🏉", "🥏", "🎱", "🪀", "🏓", "🏸",
    "🏒", "🏑", "🥍", "🏏", "🪃", "🥅", "⛳", "🪁", "🏹", "🎣", "🤿", "🥊", "🥋",
    "🎽", "🛹", "🛼", "🛷", "⛸", "🥌", "🎿", "⛷", "🏂", "🪂", "🏋️", "🤼", "🤸",
    "⛹️", "🤺", "🤾", "🏌️", "🏇", "🧘", "🏄", "🏊", "🤽", "🚣", "🧗", "🚵", "🚴",
    "🏆", "🥇", "🥈", "🥉", "🏅", "🎖", "🏵", "🎗", "🎫", "🎟", "🎪", "🤹", "🎭",
    "🩰", "🎨", "🎬", "🎤", "🎧", "🎼", "🎹", "🥁", "🪘", "🎷", "🎺", "🪗", "🎸",
    "🪕", "🎻", "🎲", "♟", "🎯", "🎳", "🎮", "🎰", "🧩",
    "🚗", "🚕", "🚙", "🚌", "🚎", "🏎", "🚓", "🚑", "🚒", "🚐", "🛻", "🚚", "🚛",
    "🚜", "🦯", "🦽", "🦼", "🛴", "🚲", "🛵", "🏍", "🛺", "🚨", "🚔", "🚍", "🚘",
    "🚖", "🚡", "🚠", "🚟", "🚃", "🚋", "🚞", "🚝", "🚄", "🚅", "🚈", "🚂", "🚆",
    "🚇", "🚊", "🚉", "✈️", "🛫", "🛬", "🛩", "💺", "🛰", "🚀", "🛸", "🚁", "🛶",
    "⛵", "🚤", "🛥", "🛳", "⛴", "🚢", "⚓", "🪝", "⛽", "🚧", "🚦", "🚥", "🚏",
    "🗺", "🗿", "🗽", "🗼", "🏰", "🏯", "🏟", "🎡", "🎢", "🎠", "⛲", "⛱", "🏖",
    "🏝", "🏜", "🌋", "⛰", "🏔", "🗻", "🏕", "⛺", "🏠", "🏡", "🏘", "🏚", "🏗",
    "🏭", "🏢", "🏬", "🏣", "🏤", "🏥", "🏦", "🏨", "🏪", "🏫", "🏩", "💒", "🏛",
    "⛪", "🕌", "🕍", "🛕", "🕋", "⛩", "🛤", "🛣", "🗾", "🎑", "🏞", "🌅", "🌄",
    "🌠", "🎇", "🎆", "🌇", "🌆", "🏙", "🌃", "🌌", "🌉", "🌁",
    "⌚", "📱", "📲", "💻", "⌨️", "🖥", "🖨", "🖱", "🖲", "🕹", "🗜", "💽", "💾",
    "💿", "📀", "📼", "📷", "📸", "📹", "🎥", "📽", "🎞", "📞", "☎️", "📟", "📠",
    "📺", "📻", "🎙", "🎚", "🎛", "🧭", "⏱", "⏲", "⏰", "🕰", "⌛", "⏳", "📡",
    "🔋", "🔌", "💡", "🔦", "🕯", "🪔", "🧯", "🛢", "💸", "💵", "💴", "💶", "💷",
    "🪙", "💰", "💳", "💎", "⚖️", "🪜", "🧰", "🪛", "🔧", "🔨", "⚒", "🛠", "⛏",
    "🪚", "🔩", "⚙️", "🪤", "🧱", "⛓", "🧲", "🔫", "💣", "🧨", "🪓", "🔪", "🗡",
    "⚔️", "🛡", "🚬", "⚰️", "🪦", "⚱️", "🏺", "🔮", "📿", "🧿", "💈", "⚗️", "🔭",
    "🔬", "🕳", "🩹", "🩺", "💊", "💉", "🩸", "🧬", "🦠", "🧫", "🧪", "🌡", "🧹",
    "🪠", "🧺", "🧻", "🚽", "🚰", "🚿", "🛁", "🛀", "🧼", "🪥", "🪒", "🧽", "🪣",
    "🧴", "🛎", "🔑", "🗝", "🚪", "🪑", "🛋", "🛏", "🛌", "🧸", "🪆", "🖼", "🪞",
    "🪟", "🛍", "🛒", "🎁", "🎈", "🎏", "🎀", "🪄", "🪅", "🎊", "🎉", "🎎", "🏮",
    "🎐", "🧧", "✉️", "📩", "📨", "📧", "💌", "📥", "📤", "📦", "🏷", "📪", "📫",
    "📬", "📭", "📮", "📯", "📜", "📃", "📄", "📑", "🧾", "📊", "📈", "📉", "🗒",
    "🗓", "📆", "📅", "🗑", "📇", "🗃", "🗳", "🗄", "📋", "📁", "📂", "🗂", "🗞",
    "📰", "📓", "📔", "📒", "📕", "📗", "📘", "📙", "📚", "📖", "🔖", "🧷", "🔗",
    "📎", "🖇", "📐", "📏", "🧮", "📌", "📍", "✂️", "🖊", "🖋", "✒️", "🖌", "🖍",
    "📝", "✏️", "🔍", "🔎", "🔏", "🔐", "🔒", "🔓",
    "❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "💔", "❣️", "💕", "💞",
    "💓", "💗", "💖", "💘", "💝", "💟", "☮️", "✝️", "☪️", "🕉", "☸️", "✡️", "🔯",
    "🕎", "☯️", "☦️", "🛐", "⛎", "♈", "♉", "♊", "♋", "♌", "♍", "♎", "♏", "♐",
    "♑", "♒", "♓", "🆔", "⚛️", "🉑", "☢️", "☣️", "📴", "📳", "🈶", "🈚", "🈸",
    "🈺", "🈷️", "✴️", "🆚", "💮", "🉐", "㊙️", "㊗️", "🈴", "🈵", "🈹", "🈲", "🅰️",
    "🅱️", "🆎", "🆑", "🅾️", "🆘", "❌", "⭕", "🛑", "⛔", "📛", "🚫", "💯", "💢",
    "♨️", "🚷", "🚯", "🚳", "🚱", "🔞", "📵", "🚭", "❗", "❕", "❓", "❔", "‼️",
    "⁉️", "🔅", "🔆", "〽️", "⚠️", "🚸", "🔱", "⚜️", "🔰", "♻️", "✅", "🈯", "💹",
    "❇️", "✳️", "❎", "🌐", "💠", "Ⓜ️", "🌀", "💤", "🏧", "🚾", "♿", "🅿️", "🈳",
    "🈂️", "🛂", "🛃", "🛄", "🛅", "🚹", "🚺", "🚼", "⚧", "🚻", "🚮", "🎦", "📶",
    "🈁", "🔣", "ℹ️", "🔤", "🔡", "🔠", "🆖", "🆗", "🆙", "🆒", "🆕", "🆓", "0️⃣",
    "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟", "🔢", "#️⃣",
    "*️⃣", "⏏️", "▶️", "⏸", "⏯", "⏹", "⏺", "⏭", "⏮", "⏩", "⏪", "⏫", "⏬",
    "◀️", "🔼", "🔽", "➡️", "⬅️", "⬆️", "⬇️", "↗️", "↘️", "↙️", "↖️", "↕️", "↔️",
    "↪️", "↩️", "⤴️", "⤵️", "🔀", "🔁", "🔂", "🔄", "🔃", "🎵", "🎶", "➕", "➖",
    "➗", "✖️", "♾", "💲", "💱", "™️", "©️", "®️", "👁️‍🗨️", "🔚", "🔙", "🔛", "🔝",
    "🔜", "〰️", "➰", "➿", "✔️", "☑️", "🔘", "🔴", "🟠", "🟡", "🟢", "🔵", "🟣",
    "⚫", "⚪", "🟤", "🔺", "🔻", "🔸", "🔹", "🔶", "🔷", "🔳", "🔲", "▪️", "▫️",
    "◾", "◽", "◼️", "◻️", "🟥", "🟧", "🟨", "🟩", "🟦", "🟪", "⬛", "⬜", "🟫",
    "🔈", "🔇", "🔉", "🔊", "🔔", "🔕", "📣", "📢", "💬", "💭", "🗯", "♠️", "♣️",
    "♥️", "♦️", "🃏", "🎴", "🀄", "🕐", "🕑", "🕒", "🕓", "🕔", "🕕", "🕖", "🕗",
    "🕘", "🕙", "🕚", "🕛", "🕜", "🕝", "🕞", "🕟", "🕠", "🕡", "🕢", "🕣", "🕤",
    "🕥", "🕦", "🕧"
}

LETTER_ONLY_EMOJIS = ["🔤", "🔠", "🔡", "🅰️", "🅱️", "🆎", "🅾️"]

DIGIT_MAP = {
    "0": ["0️⃣", "🔢", "⭕", "🔵", "⚪"],
    "1": ["1️⃣", "🥇", "☝️", "🔢", "🔵"],
    "2": ["2️⃣", "🥈", "✌️", "🔢", "🔵"],
    "3": ["3️⃣", "🥉", "🔢", "🔵", "🔺"],
    "4": ["4️⃣", "🔢", "🍀", "🟦", "🔹"],
    "5": ["5️⃣", "🖐", "🔢", "⭐", "🔵"],
    "6": ["6️⃣", "🔢", "🎲", "🔵", "🔹"],
    "7": ["7️⃣", "🎰", "🔢", "🍀", "⭐"],
    "8": ["8️⃣", "🎱", "♾", "🔢", "🔵"],
    "9": ["9️⃣", "🔢", "🔵", "🔹", "⭐"],
}

ARROW_MAP = {
    "up": ["⬆️", "🔼", "⏫", "☝️", "📈"],
    "down": ["⬇️", "🔽", "⏬", "👇", "📉"],
    "left": ["⬅️", "◀️", "⏪", "👈", "↩️"],
    "right": ["➡️", "▶️", "⏩", "👉", "↪️"],
    "up_right": ["↗️", "📈", "⬆️", "➡️", "🚀"],
    "down_right": ["↘️", "📉", "⬇️", "➡️", "⤵️"],
    "down_left": ["↙️", "⬇️", "⬅️", "📉", "↪️"],
    "up_left": ["↖️", "⬆️", "⬅️", "📈", "⤴️"],
}

def clean_emoji_for_telegram(ch: str) -> str | None:
    if not ch:
        return None
    if ch in SAFE_TELEGRAM_EMOJIS:
        return ch
    stripped = ch.replace("\ufe0f", "")
    if stripped in SAFE_TELEGRAM_EMOJIS:
        return stripped
    with_vs = stripped + "\ufe0f"
    if with_vs in SAFE_TELEGRAM_EMOJIS:
        return with_vs
    return None

def extract_valid_emojis(text: str) -> list[str]:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    res = []
    seen = set()
    i = 0
    n = len(text)
    while i < n:
        matched = None
        for length in (4, 3, 2, 1):
            if i + length <= n:
                chunk = text[i:i+length]
                valid = clean_emoji_for_telegram(chunk)
                if valid:
                    matched = valid
                    i += length
                    break
        if matched:
            if matched not in seen:
                seen.add(matched)
                res.append(matched)
        else:
            i += 1
    return res

def extract_tgs_hints(tgs_bytes: bytes) -> str:
    try:
        raw = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw)
        hints = []
        if isinstance(data, dict):
            nm = str(data.get("nm", "")).strip()
            if nm and not nm.lower().startswith("comp"):
                hints.append(nm)
            for layer in data.get("layers", []):
                if isinstance(layer, dict):
                    lnm = str(layer.get("nm", "")).strip()
                    if lnm and not any(lnm.lower().startswith(p) for p in ("shape", "layer", "null", "pre-comp", "solid", "mask", "group", "ellipse", "rect", "path", "fill", "stroke")):
                        hints.append(lnm)
                    t_data = layer.get("t", {})
                    if isinstance(t_data, dict):
                        d_list = t_data.get("d", {}).get("k", [])
                        for item in d_list:
                            txt = str(item.get("s", {}).get("t", "")).strip()
                            if txt:
                                hints.append(f"text:{txt}")
        unique_hints = []
        seen = set()
        for h in hints:
            if h not in seen and len(h) <= 40:
                seen.add(h)
                unique_hints.append(h)
        return ", ".join(unique_hints[:8])
    except Exception:
        return ""

def analyze_arrow_direction_from_image(img_bytes: bytes) -> str | None:
    try:
        im = Image.open(BytesIO(img_bytes)).convert("RGBA")
        alpha = im.split()[3]
        bbox = alpha.getbbox()
        if not bbox:
            return None
        cropped = alpha.crop(bbox)
        w, h = cropped.size
        if w < 10 or h < 10:
            return None
        cx, cy = w / 2.0, h / 2.0
        # Compute weighted centroid of non-transparent pixels
        pixels = cropped.load()
        total_w = 0.0
        sum_x = 0.0
        sum_y = 0.0
        for y in range(h):
            for x in range(w):
                a = pixels[x, y]
                if a > 40:
                    sum_x += x * a
                    sum_y += y * a
                    total_w += a
        if total_w == 0:
            return None
        wx = (sum_x / total_w - cx) / (w / 2.0)
        wy = (sum_y / total_w - cy) / (h / 2.0)
        # Arrowhead is denser than shaft, so center of mass shifts toward the tip
        if abs(wx) < 0.06 and abs(wy) < 0.06:
            return None
        if abs(wx) > abs(wy) * 1.6:
            return "right" if wx > 0 else "left"
        if abs(wy) > abs(wx) * 1.6:
            return "down" if wy > 0 else "up"
        if wx > 0 and wy < 0:
            return "up_right"
        if wx > 0 and wy > 0:
            return "down_right"
        if wx < 0 and wy > 0:
            return "down_left"
        return "up_left"
    except Exception:
        return None

def prepare_preview_jpeg(img_bytes: bytes) -> bytes:
    im = Image.open(BytesIO(img_bytes)).convert("RGBA")
    bg = Image.new("RGBA", im.size, (150, 150, 150, 255))
    combined = Image.alpha_composite(bg, im).convert("RGB")
    combined = ImageOps.contain(combined, (160, 160))
    out = BytesIO()
    combined.save(out, format="JPEG", quality=85)
    return out.getvalue()

def classify_item_strictly(base_emoji: str, tgs_hint: str, img_bytes: bytes) -> tuple[str, list[str] | None]:
    hint_low = tgs_hint.lower()
    clean_base = clean_emoji_for_telegram(base_emoji) or ""

    # 1. Check strict digits 0-9
    digit_match = re.search(r"(?:text:|digit|num|^|)([0-9])(?:|$)", hint_low)
    if digit_match:
        d = digit_match.group(1)
        return "digit", DIGIT_MAP[d]
    for d_str, d_emo in [("0", "0️⃣"), ("1", "1️⃣"), ("2", "2️⃣"), ("3", "3️⃣"), ("4", "4️⃣"),
                         ("5", "5️⃣"), ("6", "6️⃣"), ("7", "7️⃣"), ("8", "8️⃣"), ("9", "9️⃣")]:
        if clean_base == d_emo:
            return "digit", DIGIT_MAP[d_str]

    # 2. Check strict single letters (Latin/Cyrillic)
    letter_match = re.search(r"text:([a-zA-Zа-яА-ЯёЁ])(?:|$)", tgs_hint)
    if letter_match:
        return "letter", LETTER_ONLY_EMOJIS

    # 3. Check arrows
    arrow_bases = {
        "⬆️": "up", "🔼": "up", "⏫": "up",
        "⬇️": "down", "🔽": "down", "⏬": "down",
        "⬅️": "left", "◀️": "left", "⏪": "left",
        "➡️": "right", "▶️": "right", "⏩": "right",
        "↗️": "up_right", "↘️": "down_right", "↙️": "down_left", "↖️": "up_left",
    }
    if clean_base in arrow_bases or "arrow" in hint_low or "стрел" in hint_low:
        visual_dir = analyze_arrow_direction_from_image(img_bytes)
        direction = visual_dir or arrow_bases.get(clean_base, "down")
        return "arrow", ARROW_MAP[direction]

    # 4. Check hearts explicitly
    heart_bases = {"❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "💔", "❣️", "💕", "💞", "💓", "💗", "💖", "💘", "💝", "💟", "♥️"}
    if clean_base in heart_bases or "heart" in hint_low or "love" in hint_low or "серд" in hint_low:
        return "heart", ["❤️", "🤍", "🖤", "💕", "💖", "💓", "💘"]

    return "general", None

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
                    if any(skip in low for skip in ("whisper", "guard", "tts", "orpheus", "muse", "compound")):
                        continue
                    if "vision" in low or "llama-4" in low or "qwen3.8" in low or "vl" in low:
                        vision_models.append(mid)
                    else:
                        text_models.append(mid)
    except Exception as e:
        logging.warning(f"Failed to fetch models: {e}")

    # Prioritize best models
    preferred_text = ["qwen/qwen3.8-27b", "llama-3.3-70b-versatile", "openai/gpt-oss-120b", "llama-3.1-8b-instant"]
    ordered_text = [m for m in preferred_text if m in text_models] + [m for m in text_models if m not in preferred_text]
    if not ordered_text:
        ordered_text = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    return vision_models, ordered_text

async def analyze_single_item_with_ai(
    session: ClientSession,
    vision_models: list[str],
    text_models: list[str],
    pack_title: str,
    idx: int,
    base_emoji: str,
    tgs_hint: str,
    jpeg_bytes: bytes | None,
) -> list[str]:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    prompt = (
        f"You are analyzing sticker/emoji #{idx} from Telegram pack '{pack_title}'.\n"
        f"Original tag: '{base_emoji}'. Internal animation/layer metadata: '{tgs_hint or 'none'}'.\n"
        "Look closely at the image (if attached) and metadata. Identify the EXACT object, symbol, punctuation mark, "
        "emotion, or action depicted (for example: spiral/cyclone, checkmark, dollar sign, censorship/angry cloud, "
        "sunglasses/eyes, fire/flame, airplane, heart, exclamation mark, question mark, laugh, cry, etc.).\n"
        "Rules:\n"
        "1. Return ONLY 6 to 8 relevant standard Unicode emojis in a single line without spaces or text.\n"
        "2. NEVER output digit emojis (0️⃣-9️⃣, 🔟) or letter emojis (🔤, 🅰️) unless the image is literally a number or a letter!\n"
        "3. Match the exact visual meaning first, then related synonyms."
    )

    # Try vision model first if available and image exists
    if vision_models and jpeg_bytes:
        b64 = base64.b64encode(jpeg_bytes).decode("utf-8")
        for v_model in vision_models[:2]:
            payload = {
                "model": v_model,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }
                ],
                "temperature": 0.2,
                "max_tokens": 120,
            }
            for attempt in range(3):
                try:
                    async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=20) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            raw_txt = data["choices"][0]["message"]["content"]
                            emojis = extract_valid_emojis(raw_txt)
                            if len(emojis) >= 3:
                                return emojis[:8]
                            break
                        elif resp.status == 429:
                            await asyncio.sleep(2.5 * (attempt + 1))
                        else:
                            break
                except Exception:
                    await asyncio.sleep(1.0)

    # Fallback to smart text reasoning using metadata + base emoji + pack context
    for t_model in text_models[:3]:
        payload = {
            "model": t_model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 120,
        }
        for attempt in range(3):
            try:
                async with session.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers, timeout=20) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        raw_txt = data["choices"][0]["message"]["content"]
                        emojis = extract_valid_emojis(raw_txt)
                        if len(emojis) >= 3:
                            return emojis[:8]
                        break
                    elif resp.status == 429:
                        await asyncio.sleep(2.5 * (attempt + 1))
                    else:
                        break
            except Exception:
                await asyncio.sleep(1.0)

    clean_b = clean_emoji_for_telegram(base_emoji)
    return [clean_b] if clean_b else ["😀"]

def is_authorized(message: Message) -> bool:
    return message.from_user and message.from_user.id == ALLOWED_USER_ID

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и индивидуально разберу каждый элемент!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю и разбираю каждый элемент...")

    items_data = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        tgs_hint = ""
        thumb_bytes = b""

        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item.file_id, destination=tgs_io)
                tgs_hint = extract_tgs_hints(tgs_io.getvalue())
            except Exception:
                pass

        try:
            target_file = item.thumbnail if item.thumbnail else (item if not item.is_animated and not item.is_video else None)
            if target_file:
                img_io = BytesIO()
                await bot.download(target_file, destination=img_io)
                thumb_bytes = img_io.getvalue()
        except Exception:
            pass

        items_data.append({
            "idx": idx,
            "item": item,
            "base_emoji": item.emoji or "😀",
            "tgs_hint": tgs_hint,
            "thumb_bytes": thumb_bytes,
        })

    await status_msg.edit_text(f"Анализирую каждый из {total} элементов индивидуально...")

    input_stickers = []
    async with ClientSession() as session:
        vision_models, text_models = await get_available_models(session)

        for entry in items_data:
            idx = entry["idx"]
            item = entry["item"]
            base_emoji = entry["base_emoji"]
            tgs_hint = entry["tgs_hint"]
            thumb_bytes = entry["thumb_bytes"]

            category, fixed_emojis = classify_item_strictly(base_emoji, tgs_hint, thumb_bytes)
            if fixed_emojis:
                final_emojis = fixed_emojis
            else:
                jpeg_bytes = None
                if thumb_bytes:
                    try:
                        jpeg_bytes = prepare_preview_jpeg(thumb_bytes)
                    except Exception:
                        jpeg_bytes = None

                final_emojis = await analyze_single_item_with_ai(
                    session=session,
                    vision_models=vision_models,
                    text_models=text_models,
                    pack_title=sticker_set.title,
                    idx=idx,
                    base_emoji=base_emoji,
                    tgs_hint=tgs_hint,
                    jpeg_bytes=jpeg_bytes,
                )
                await asyncio.sleep(0.8)

            # Ensure clean valid emojis for Telegram
            cleaned = []
            for em in final_emojis:
                c = clean_emoji_for_telegram(em)
                if c and c not in cleaned:
                    cleaned.append(c)
            if not cleaned:
                fallback = clean_emoji_for_telegram(base_emoji) or "😀"
                cleaned = [fallback]

            fmt = "animated" if item.is_animated else ("video" if item.is_video else "static")
            input_stickers.append(
                InputSticker(
                    sticker=item.file_id,
                    format=fmt,
                    emoji_list=cleaned[:8],
                )
            )

            if idx % 10 == 0 or idx == total:
                try:
                    await status_msg.edit_text(f"Разобрано индивидуально: {idx} из {total}...")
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
            await asyncio.sleep(1.0)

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
                async with session.get(SELF_URL, timeout=10) as resp:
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
