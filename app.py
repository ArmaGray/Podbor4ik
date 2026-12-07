import asyncio
import gzip
import io
import json
import logging
import os
import re
import time
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker
from PIL import Image

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "9092859378:AAGPqSEUtmrVcIe4xv5rf7LjBGPtP79X8Yo").strip()
API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
SELF_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐✋🖖👌🤌🤏✌🤞🤟🤘🤙👈👉👆🖕👇☝👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁👅👄💋"
    "👶🧒👦👧🧑👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷🕸🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🐓🦃🦚🦜🦢🦩🕊🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿🦔"
    "💐🌸💮🏵🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘🍀🍁🍂🍃🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶🫑🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "🌍🌎🌏🌐🗺🧭🏔⛰🌋🗻🏕🏖🏜🏝🏞🏟🏛🏗🧱🪨🪵🛖🏘🏚🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩🕋⛲⛺🌁🌃🏙🌄🌅🌆🌇🌉♨🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎🏍🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣🛤🛢⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳⛴🛥🚢✈🛩🛫🛬🪂💺🚁🚟🚠🚡🛰🚀🛸🛎🧳⌛⏳⌚⏰⏱⏲🕰🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡☀🌝🌞🪐⭐🌟🌠🌌☁⛅⛈🌤🌥🌦🌧🌨🌩🌪🌫🌬🌀🌈🌂☂☔⛱⚡❄☃⛄☄🔥💧🌊"
    "🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗🎟🎫🎖🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹🎰🎲🧩🧸🪅🪆♠♥♦♣♟🃏🀄🎴🎭🖼🎨🧵🪡🧶🪢"
    "👓🕶🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖⛑📿💄💍💎🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙🎚🎛🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎📞📟📠🔋🔌💻🖥🖨⌨🖱🖲💽💾💿📀🧮🎥🎞📽🎬📺📷📸📹📼🔍🔎🕯💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞📑🔖🏷💰🪙💴💵💶💷💸💳🧾💹✉📧📨📩📤📥📦📫📪📬📭📮🗳✏✒🖋🖊🖌🖍📝💼📁📂🗂📅📆🗒🗓📇📈📉📊📋📌📍📎🖇📏📐✂🗃🗄🗑🔒🔓🔏🔐🔑🗝🔨🪓⛏⚒🛠🗡⚔🔫🪃🏹🛡🪚🔧🪛🔩⚙🗜⚖🦯🔗⛓🪝🧰🧲🪜⚗🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏🛋🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰🪦⚱🗿🪧"
    "🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢☣⬆↗➡↘⬇↙⬅↖↕↔↩↪⤴⤵🔃🔄🔙🔚🔛🔜🔝🛐⚛🕉✡☸☯✝☦☪☮🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓🔀🔁🔂▶⏩⏭⏯◀⏪⏮🔼⏫🔽⏬⏸⏹⏺⏏🎦🔅🔆📶📳📴♀♂⚧✖➕➖➗♾‼⁉❓❔❕❗〰💱💲⚕♻⚜🔱📛🔰⭕✅☑✔❌❎➰➿〽✳✴❇©®™🔠🔡🔢🔣🔤🅰🆎🅱🆑🆒🆓ℹ🆔Ⓜ🆕🆖🅾🆗🅿🆘🆙🆚🈁🈂🈷🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗㊙🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼◻◾◽▪▫🔶🔷🔸🔹🔺🔻💠🔘🔳🔲"
)

def clean_emoji_char(ch: str) -> str:
    if not ch:
        return ""
    c = ch.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u200d", "").replace("\u20e3", "")
    if len(c) == 1 and c in SAFE_EMOJIS:
        return c
    return ""

def extract_valid_emojis(text: str) -> list[str]:
    if not text:
        return []
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    res = []
    seen = set()
    for ch in text:
        c = clean_emoji_char(ch)
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    return res

CATEGORY_BANKS = {
    "smile": ["😀", "😃", "😄", "😁", "😆", "😊", "🙂", "😇"],
    "laugh": ["😂", "🤣", "😆", "😹", "😄", "😁", "😜", "🤪"],
    "love": ["❤️", "😍", "🥰", "😘", "💖", "💕", "💓", "💗"],
    "sad": ["😢", "😭", "🥺", "😞", "😔", "💔", "😥", "😓"],
    "angry": ["😡", "😠", "🤬", "💢", "😤", "👿", "🔥", "💥"],
    "shock": ["😱", "😨", "😰", "😳", "😲", "😮", "🤯", "😵"],
    "cool": ["😎", "😏", "🔥", "💯", "✨", "🚀", "👑", "👌"],
    "think": ["🤔", "🧐", "🤨", "😶", "😐", "🙄", "💭", "💡"],
    "party": ["🥳", "🎉", "🎊", "🎈", "🎁", "🥂", "✨", "🌟"],
    "check": ["✅", "☑️", "✔️", "👍", "🆗", "💯", "👏", "🎯"],
    "cross": ["❌", "❎", "🚫", "⛔", "👎", "🚷", "❗", "💢"],
    "money": ["💲", "💰", "💵", "💴", "💶", "💷", "💸", "💳"],
    "fire": ["🔥", "💥", "⚡", "✨", "💯", "🚀", "🌶️", "⭐"],
    "star": ["⭐", "🌟", "✨", "💫", "🌠", "🏆", "🥇", "👑"],
    "plane": ["✈️", "🛫", "🛬", "🚀", "🛸", "🚁", "🌍", "☁️"],
    "rocket": ["🚀", "🛸", "✈️", "🔥", "⚡", "💥", "🌟", "💫"],
    "house": ["🏠", "🏡", "🏘️", "🏢", "🏰", "🏛️", "🚪", "🔑"],
    "butterfly": ["🦋", "🌸", "🌺", "🌻", "🌷", "✨", "🧚", "🌿"],
    "spider": ["🕷️", "🕸️", "🦂", "🐜", "🪲", "🎃", "👻", "💀"],
    "cat": ["🐱", "😺", "😸", "😻", "🐈", "🐾", "🦊", "🐯"],
    "camera": ["📷", "📸", "🎥", "📹", "🎬", "🎞️", "🖼️", "✨"],
    "bell": ["🔔", "🔕", "📢", "📣", "⏰", "⏱️", "🎵", "🎶"],
    "phone": ["📱", "📲", "☎️", "📞", "💬", "📩", "💻", "🖥️"],
    "chat": ["💬", "💭", "🗨️", "📩", "✉️", "📝", "🗣️", "📢"],
    "lock": ["🔒", "🔓", "🔐", "🔑", "🛡️", "🔏", "🚫", "⚠️"],
    "warning": ["⚠️", "❗", "‼️", "❓", "⁉️", "🚫", "⛔", "🚨"],
    "question": ["❓", "❔", "⁉️", "🤔", "🧐", "🤷", "💭", "💡"],
    "exclamation": ["❗", "❕", "‼️", "⚠️", "🚨", "💥", "⚡", "🔥"],
    "music": ["🎵", "🎶", "🎼", "🎧", "🎤", "🎸", "🎹", "🔊"],
    "crown": ["👑", "🏆", "🥇", "🎖️", "💎", "⭐", "🌟", "✨"],
    "gift": ["🎁", "🎀", "🎈", "🎉", "🎊", "🎂", "🍰", "💐"],
    "calendar": ["📅", "📆", "🗓️", "⏰", "⏳", "⌛", "📋", "📝"],
    "search": ["🔍", "🔎", "🧐", "🤔", "👀", "👁️", "💡", "📋"],
    "trash": ["🗑️", "♻️", "🧹", "🧺", "📦", "❌", "🚫", "💨"],
    "folder": ["📁", "📂", "🗂️", "📄", "📃", "📋", "📝", "📎"],
    "umbrella": ["☂️", "☔", "🌧️", "🌦️", "💧", "🌊", "🌈", "☁️"],
    "lips": ["👄", "💋", "💄", "😘", "😍", "💖", "💕", "🥰"],
    "thumb_up": ["👍", "👌", "👏", "🙌", "🤝", "✅", "💯", "🔥"],
    "cube": ["🧊", "📦", "🎲", "🧩", "🔷", "🔶", "🟦", "🟪"],
    "screw": ["🔩", "🔧", "🔨", "🛠️", "⚙️", "🗜️", "⛓️", "🔗"],
    "arrow_up": ["⬆️", "🔼", "⏫", "⤴️", "🚀", "📈", "☝️", "👆"],
    "arrow_down": ["⬇️", "🔽", "⏬", "⤵️", "📉", "👇", "🪂", "💧"],
    "arrow_left": ["⬅️", "◀️", "⏪", "↩️", "🔙", "👈", "🔄", "🔀"],
    "arrow_right": ["➡️", "▶️", "⏩", "↪️", "🔜", "👉", "🔄", "🔀"],
    "arrow_up_right": ["↗️", "⬆️", "➡️", "📈", "🚀", "⤴️", "👆", "👉"],
    "arrow_down_right": ["↘️", "⬇️", "➡️", "📉", "⤵️", "👇", "👉", "🔄"],
    "arrow_down_left": ["↙️", "⬇️", "⬅️", "📉", "↩️", "👇", "👈", "🔄"],
    "arrow_up_left": ["↖️", "⬆️", "⬅️", "📈", "↪️", "👆", "👈", "🔄"],
    "cyclone": ["🌀", "🌪️", "🌊", "💫", "🔄", "🔃", "✨", "⚡"],
    "letter": ["🔤", "🔠", "🔡", "🅰️", "🅱️", "🆎", "🅾️"],
    "digit": ["🔢", "💯", "🥇", "🥈", "🥉", "🎱", "🎯"],
    "default": ["✨", "⭐", "💫", "🔥", "👍", "😎", "🚀", "💎"]
}

def pad_with_bank(emojis: list[str], bank_key: str, target: int = 6) -> list[str]:
    res = []
    seen = set()
    for e in emojis:
        c = clean_emoji_char(e)
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    bank = CATEGORY_BANKS.get(bank_key, CATEGORY_BANKS["default"])
    for b in bank:
        if len(res) >= target:
            break
        c = clean_emoji_char(b)
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    if not res:
        res = ["✨", "⭐", "💫", "🔥", "👍"]
    return res[:8]

def detect_arrow_direction_from_image(img_bytes: bytes) -> str:
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("RGBA")
        w, h = im.size
        pixels = im.load()
        xs, ys = [], []
        for y in range(h):
            for x in range(w):
                if pixels[x, y][3] > 60:
                    xs.append(x)
                    ys.append(y)
        if len(xs) < 10:
            return "arrow_right"
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        bw = max(1, max_x - min_x)
        bh = max(1, max_y - min_y)
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        mid_x = (min_x + max_x) / 2.0
        mid_y = (min_y + max_y) / 2.0
        dx = (cx - mid_x) / bw
        dy = (cy - mid_y) / bh
        if abs(dx) > abs(dy) * 1.2:
            return "arrow_right" if dx > 0 else "arrow_left"
        elif abs(dy) > abs(dx) * 1.2:
            return "arrow_down" if dy > 0 else "arrow_up"
        else:
            if dx >= 0 and dy < 0:
                return "arrow_up_right"
            if dx >= 0 and dy >= 0:
                return "arrow_down_right"
            if dx < 0 and dy >= 0:
                return "arrow_down_left"
            return "arrow_up_left"
    except Exception:
        return "arrow_right"

def inspect_tgs_metadata(tgs_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None, "pack_meta": ""}
    try:
        raw = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw)
        if isinstance(data.get("nm"), str) and data["nm"].strip():
            info["pack_meta"] = data["nm"].strip()

        def walk(obj):
            if isinstance(obj, dict):
                if "nm" in obj and isinstance(obj["nm"], str):
                    nm = obj["nm"].strip()
                    if nm and not re.match(r"^(Layer|Shape|Group|Path|Fill|Stroke|Transform|Ellipse|Rectangle)\s*\d*$", nm, re.I):
                        info["names"].append(nm)
                if "t" in obj and isinstance(obj["t"], dict):
                    d = obj["t"].get("d", {})
                    if isinstance(d, dict) and "k" in d and isinstance(d["k"], list):
                        for item in d["k"]:
                            if isinstance(item, dict) and "s" in item and isinstance(item["s"], dict):
                                txt = item["s"].get("t", "")
                                if isinstance(txt, str) and txt.strip():
                                    info["texts"].append(txt.strip())
                if "ks" in obj and isinstance(obj["ks"], dict):
                    r = obj["ks"].get("r", {})
                    if isinstance(r, dict):
                        val = r.get("k")
                        if isinstance(val, (int, float)) and val != 0:
                            info["rotation"] = val
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(data)
    except Exception:
        pass
    info["texts"] = list(dict.fromkeys(info["texts"]))[:5]
    info["names"] = list(dict.fromkeys(info["names"]))[:10]
    return info

def classify_by_clues(base_emoji: str, tgs_info: dict, thumb_bytes: bytes | None) -> tuple[str | None, str]:
    texts = tgs_info.get("texts", [])
    names = tgs_info.get("names", [])
    pack_meta = tgs_info.get("pack_meta", "")
    rot = tgs_info.get("rotation")
    combined = " ".join(texts + names + ([pack_meta] if pack_meta else [])).lower()

    for t in texts:
        t_clean = t.strip()
        if len(t_clean) == 1:
            if t_clean.isdigit():
                return "digit", f"Цифра {t_clean}"
            if t_clean.isalpha():
                return "letter", f"Буква {t_clean}"
            if t_clean == "!":
                return "exclamation", "Восклицательный знак"
            if t_clean == "?":
                return "question", "Вопросительный знак"
            if t_clean == "$":
                return "money", "Знак доллара"

    if any(k in combined for k in ["arrow", "стрел", "pointer", "cursor", "direction"]):
        if "up" in combined and "right" in combined:
            return "arrow_up_right", "Стрелка вверх-вправо"
        if "down" in combined and "right" in combined:
            return "arrow_down_right", "Стрелка вниз-вправо"
        if "down" in combined and "left" in combined:
            return "arrow_down_left", "Стрелка вниз-влево"
        if "up" in combined and "left" in combined:
            return "arrow_up_left", "Стрелка вверх-влево"
        if "up" in combined or "top" in combined:
            return "arrow_up", "Стрелка вверх"
        if "down" in combined or "bottom" in combined:
            return "arrow_down", "Стрелка вниз"
        if "left" in combined or "back" in combined or "prev" in combined:
            return "arrow_left", "Стрелка влево"
        if "right" in combined or "next" in combined or "forward" in combined:
            return "arrow_right", "Стрелка вправо"
        if rot is not None:
            deg = rot % 360
            if 337.5 <= deg or deg < 22.5:
                return "arrow_up", "Стрелка вверх"
            elif 22.5 <= deg < 67.5:
                return "arrow_up_right", "Стрелка вверх-вправо"
            elif 67.5 <= deg < 112.5:
                return "arrow_right", "Стрелка вправо"
            elif 112.5 <= deg < 157.5:
                return "arrow_down_right", "Стрелка вниз-вправо"
            elif 157.5 <= deg < 202.5:
                return "arrow_down", "Стрелка вниз"
            elif 202.5 <= deg < 247.5:
                return "arrow_down_left", "Стрелка вниз-влево"
            elif 247.5 <= deg < 292.5:
                return "arrow_left", "Стрелка влево"
            else:
                return "arrow_up_left", "Стрелка вверх-влево"
        if thumb_bytes:
            d = detect_arrow_direction_from_image(thumb_bytes)
            return d, f"Стрелка ({d})"

    keyword_map = [
        (["heart", "love", "сердц", "люб"], "love"),
        (["house", "home", "дом"], "house"),
        (["butterfly", "бабочк"], "butterfly"),
        (["spider", "паук", "web"], "spider"),
        (["cat", "kitty", "кот", "кош"], "cat"),
        (["rocket", "ракет"], "rocket"),
        (["plane", "airplane", "flight", "самолет", "самолёт"], "plane"),
        (["check", "done", "ok", "yes", "галоч", "успех"], "check"),
        (["cross", "close", "no", "error", "404", "крест", "ошиб"], "cross"),
        (["money", "dollar", "cash", "wallet", "sold", "coin", "деньг", "доллар", "кошел"], "money"),
        (["fire", "flame", "hot", "огон", "плам"], "fire"),
        (["star", "звезд", "звёзд"], "star"),
        (["camera", "photo", "камер", "фото"], "camera"),
        (["bell", "notif", "звон", "колокол"], "bell"),
        (["phone", "call", "телефон", "звонок"], "phone"),
        (["chat", "message", "msg", "чат", "сообщ"], "chat"),
        (["lock", "vpn", "security", "shield", "замок", "безопас"], "lock"),
        (["warn", "alert", "вниман"], "warning"),
        (["music", "sound", "audio", "музык", "звук"], "music"),
        (["crown", "pro", "vip", "king", "корон"], "crown"),
        (["gift", "present", "подар"], "gift"),
        (["calendar", "date", "autumn", "календар"], "calendar"),
        (["search", "find", "поиск", "лупа"], "search"),
        (["trash", "delete", "мусор", "корзин"], "trash"),
        (["folder", "file", "папк", "файл"], "folder"),
        (["umbrella", "зонт"], "umbrella"),
        (["lips", "kiss", "mouth", "губ", "поцелу"], "lips"),
        (["thumb", "like", "лайк", "палец"], "thumb_up"),
        (["cube", "box", "куб", "короб"], "cube"),
        (["screw", "bolt", "винт", "болт", "шуруп"], "screw"),
        (["spiral", "cyclone", "spin", "спирал"], "cyclone"),
    ]
    for keys, cat in keyword_map:
        if any(k in combined for k in keys):
            return cat, f"Объект ({cat}): {combined[:60]}"

    b = clean_emoji_char(base_emoji)
    if b in ["⬆️", "🔼", "⏫"]:
        return "arrow_up", "Базовый эмодзи стрелка вверх"
    if b in ["⬇️", "🔽", "⏬"]:
        return "arrow_down", "Базовый эмодзи стрелка вниз"
    if b in ["⬅️", "◀️", "⏪"]:
        return "arrow_left", "Базовый эмодзи стрелка влево"
    if b in ["➡️", "▶️", "⏩"]:
        return "arrow_right", "Базовый эмодзи стрелка вправо"
    if b == "↗️":
        return "arrow_up_right", "Базовый эмодзи стрелка вверх-вправо"
    if b == "↘️":
        return "arrow_down_right", "Базовый эмодзи стрелка вниз-вправо"
    if b == "↙️":
        return "arrow_down_left", "Базовый эмодзи стрелка вниз-влево"
    if b == "↖️":
        return "arrow_up_left", "Базовый эмодзи стрелка вверх-влево"

    desc = []
    if texts:
        desc.append("текст=" + ",".join(texts))
    if names:
        desc.append("слои=" + ",".join(names[:5]))
    if pack_meta:
        desc.append("имя=" + pack_meta)
    if b:
        desc.append("базовый=" + b)
    return None, "; ".join(desc) if desc else "иконка"

async def get_available_model(session: ClientSession) -> str:
    if not API_KEY:
        return ""
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                models = [m["id"] for m in data.get("data", [])]
                preferred = [
                    "qwen/qwen3.8-27b",
                    "llama-3.3-70b-versatile",
                    "openai/gpt-oss-120b",
                    "llama-3.1-8b-instant",
                ]
                for p in preferred:
                    if p in models:
                        return p
                for m in models:
                    if not any(x in m.lower() for x in ["whisper", "guard", "orpheus", "muse", "tts"]):
                        return m
    except Exception:
        pass
    return "llama-3.3-70b-versatile"

async def ask_groq_batch(session: ClientSession, model: str, items_desc: list[tuple[int, str]], pack_title: str) -> dict[int, list[str]]:
    if not API_KEY or not items_desc:
        return {}
    lines = [f"{idx}: {desc}" for idx, desc in items_desc]
    prompt = (
        f"Набор эмодзи: '{pack_title}'. Подбери по 6-7 точных стандартных одиночных Unicode-эмодзи для каждого пункта.\n"
        "Правила:\n"
        "1. Строго одиночные базовые эмодзи (без модификаторов клавиш и цвета кожи).\n"
        "2. Если указана буква — только буквенные значки (🔤🔠🔡🅰️🅱️🆎🅾️).\n"
        "3. Если указана цифра — только числовые/рейтинговые значки (🔢💯🥇🥈🥉🎱🎯).\n"
        "4. Если указана стрелка — строго в ту же сторону.\n"
        "5. Не повторяй одинаковые наборы смайликов для разных пунктов.\n"
        "Формат ответа строго построчно: НОМЕР: ЭМОДЗИ_БЕЗ_ПРОБЕЛОВ\n\n"
        + "\n".join(lines)
    )
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
        "max_tokens": 1200
    }
    for attempt in range(4):
        try:
            async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                if resp.status == 429:
                    await asyncio.sleep(3 + attempt * 2)
                    continue
                if resp.status != 200:
                    return {}
                data = await resp.json()
                content = data["choices"][0]["message"]["content"]
                result = {}
                for line in content.splitlines():
                    m = re.match(r"^\s*(\d+)\s*[:\-\.\)]\s*(.+)$", line)
                    if m:
                        idx = int(m.group(1))
                        ems = extract_valid_emojis(m.group(2))
                        if ems:
                            result[idx] = ems[:8]
                return result
        except Exception:
            await asyncio.sleep(2)
    return {}

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message()
async def handle_all_messages(message: Message):
    if not message.from_user or message.from_user.id != ALLOWED_USER_ID:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return

    text = message.text or ""
    if text.startswith("/start"):
        await message.answer(
            "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
            "Я сделаю копию с чистым названием и подберу по 6–7 точных смайликов к каждому элементу!"
        )
        return

    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", text)
    if not match:
        await message.reply("Пришлите ссылку вида https://t.me/addemoji/... или https://t.me/addstickers/...")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Читаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось загрузить пак:\n{e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Найдено элементов: {total}. Анализирую содержимое и анимации...")

    final_emojis: dict[int, list[str]] = {}
    ai_queue: list[tuple[int, str]] = []

    for idx, item in enumerate(sticker_set.stickers):
        base_em = item.emoji or ""
        tgs_info = {"texts": [], "names": [], "rotation": None, "pack_meta": ""}
        thumb_bytes = None

        if item.is_animated:
            try:
                f_io = io.BytesIO()
                await bot.download(item, destination=f_io)
                tgs_info = inspect_tgs_metadata(f_io.getvalue())
            except Exception:
                pass

        if item.thumbnail:
            try:
                t_io = io.BytesIO()
                await bot.download(item.thumbnail, destination=t_io)
                thumb_bytes = t_io.getvalue()
            except Exception:
                pass

        cat, desc = classify_by_clues(base_em, tgs_info, thumb_bytes)
        if cat:
            final_emojis[idx] = pad_with_bank([], cat, target=6)
        else:
            ai_queue.append((idx, desc))

    if ai_queue:
        async with ClientSession() as session:
            model = await get_available_model(session)
            batch_size = 20
            for start in range(0, len(ai_queue), batch_size):
                batch = ai_queue[start:start + batch_size]
                ai_res = await ask_groq_batch(session, model, batch, sticker_set.title)
                for idx, desc in batch:
                    if idx in ai_res and ai_res[idx]:
                        final_emojis[idx] = pad_with_bank(ai_res[idx], "default", target=6)
                    else:
                        base_c = clean_emoji_char(sticker_set.stickers[idx].emoji or "")
                        final_emojis[idx] = pad_with_bank([base_c] if base_c else [], "default", target=6)
                await asyncio.sleep(1.0)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers):
        ems = final_emojis.get(idx) or ["✨", "⭐", "💫", "🔥", "👍"]
        safe_list = []
        for e in ems:
            c = clean_emoji_char(e)
            if c and c not in safe_list:
                safe_list.append(c)
        if not safe_list:
            safe_list = ["😀"]
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=safe_list[:8]
            )
        )

    await status_msg.edit_text(f"Собираю готовый набор ({total} шт.)...")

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

            await asyncio.sleep(0.6)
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

async def self_ping_loop():
    await asyncio.sleep(60)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(SELF_URL, timeout=10):
                    pass
            except Exception:
                pass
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
