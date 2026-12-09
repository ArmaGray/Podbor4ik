import os
import re
import io
import json
import gzip
import time
import math
import base64
import asyncio
import logging
from typing import List, Dict, Tuple, Optional

import aiohttp
from aiohttp import web
from PIL import Image, ImageDraw
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, InputSticker, BufferedInputFile

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("podbor4ik")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()

ALLOWED_USER_IDS = {473133388, 6829293240}
extra_ids = os.environ.get("ALLOWED_USER_ID", "").strip()
if extra_ids:
    for part in re.split(r"[,\s;]+", extra_ids):
        if part.isdigit():
            ALLOWED_USER_IDS.add(int(part))

RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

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

ARROW_MAP = {
    "up": "⬆️",
    "down": "⬇️",
    "left": "⬅️",
    "right": "➡️",
    "up_right": "↗️",
    "down_right": "↘️",
    "down_left": "↙️",
    "up_left": "↖️",
}

SAFE_BASE_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁☹😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐✋🖖👌🤌🤏✌🤞🤟🤘🤙👈👉👆🖕👇☝👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐵🐒🦍🦧🐶🐕🦮🐕‍🦺🐩🐺🦊🦝🐱🐈🦁🐯🐅🐆🐴🐎🦄🦓🦌🦬🐮🐂🐃🐄🐷🐖🐗🐽🐏🐑🐐🐪🐫🦙🦒🐘🦣🦏🦛🐭🐁🐀🐹🐰🐇🐿🦫🦔🦇🐻🐨🐼🦥🦦🦨🦘🦡🐾🦃🐔🐓🐣🐤🐥🐦🐧🕊🦅🦆🦢🦉🦤🦩🦚🦜🐸🐊🐢🦎🐍🐲🐉🦕🦖🐳🐋🐬🦭🐟🐠🐡🦈🐙🐚🐌🦋🐛🐜🐝🪲🐞🦗🪳🕷🕸🦂🦟🪰🪱🦠"
    "💐🌸💮🪷🏵🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘🍀🍁🍂🍃🍄🌰🦀🦞🦐🦑🦪"
    "🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶🫑🥒🥬🥦🧄🧅🥜🫘🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🫗🥤🧋🧃🧉🧊"
    "🌍🌎🌏🌐🗺🧭🏔⛰🌋🗻🏕🏖🏜🏝🏞🏟🏛🏗🧱🪨🪵🛖🏘🏚🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩🕋⛲⛺🌁🌃🏙🌄🌅🌆🌇🌉♨🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎🏍🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣🛤🛢⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳⛴🛥🚢✈🛩🛫🛬🪂💺🚁🚟🚠🚡🛰🚀🛸"
    "🛎🧳⌛⏳⌚⏰⏱⏲🕰🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡☀🌝🌞🪐⭐🌟🌠🌌☁⛅⛈🌤🌥🌦🌧🌨🌩🌪🌫🌬🌀🌈🌂☂☔⛱⚡❄☃⛄☄🔥💧🌊"
    "🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗🎟🎫🎖🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹🎰🎲🧩🧸🪅🪩♠♥♦♣♟🃏🀄🎴🎭🖼🎨🧵🪡🧶🪢"
    "👓🕶🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖⛑📿💄💍💎"
    "🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙🎚🎛🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎📞📟📠🔋🔌💻🖥🖨⌨🖱🖲💽💾💿📀🧮🎥🎞📽🎬📺📷📸📹📼🔍🔎🕯💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞📑🔖🏷💰🪙💴💵💶💷💸💳🧾💹✉📧📨📩📤📥📦📫📪📬📭📮🗳✏✒🖋🖊🖌🖍📝💼📁📂🗂📅📆🗒🗓📇📈📉📊📋📌📍📎🖇📏📐✂🗃🗄🗑🔒🔓🔏🔐🔑🗝🔨🪓⛏⚒🛠🗡⚔🔫🪃🏹🛡🪚🔧🪛🔩⚙🗜⚖🦯🔗⛓🪝🧰🧲🪜⚗🧪🧫🧬🔬🔭📡💉🩸💊🩹🩼🩺🚪🛗🪞🪟🛏🛋🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🫧🪥🧽🧯🛒🚬⚰🪦⚱🗿🪧🪪"
    "🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢☣⬆↗➡↘⬇↙⬅↖↕↔↩↪⤴⤵🔃🔄🔙🔚🔛🔜🔝🛐⚛🕉✡☸☯✝☦☪☮🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶⏩⏭⏯◀⏪⏮🔼⏫🔽⏬⏸⏹⏺⏏🎦🔅🔆📶📳📴♀♂⚧✖➕➖➗♾‼⁉❓❔❕❗〰💱💲⚕♻⚜🔱📛🔰⭕✅☑✔❌❎➰➿〽✳✴❇©®™"
    "🔟🔠🔡🔢🔣🔤🅰🆎🅱🆑🆒🆓ℹ🆔Ⓜ🆕🆖🅾🆗🅿🆘🆙🆚🈁🈂🈷🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗㊙ operar 🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼◻◾◽▪▫🔶🔷🔸🔹🔺🔻💠🔘🔳🔲🏁🚩🎌🏴🏳"
)

def normalize_telegram_emoji(ch: str) -> Optional[str]:
    if not ch:
        return None
    ch = ch.strip()
    if ch in DIGIT_KEYCAPS.values():
        return ch
    if len(ch) == 1 and ch in DIGIT_KEYCAPS:
        return DIGIT_KEYCAPS[ch]
    if len(ch) >= 2 and ch[0] in DIGIT_KEYCAPS and "\u20e3" in ch:
        return DIGIT_KEYCAPS[ch[0]]
    clean = ch.replace("\ufe0f", "").replace("\ufe0e", "")
    if clean in SAFE_BASE_EMOJIS:
        return clean
    if ch in SAFE_BASE_EMOJIS:
        return ch
    return None

def format_emoji_list(raw_list: List[str], min_count: int = 3, max_count: int = 4) -> List[str]:
    res = []
    for item in raw_list:
        norm = normalize_telegram_emoji(item)
        if norm and norm not in res:
            res.append(norm)
        if len(res) >= max_count:
            break
    return res

def extract_emojis_from_text(text: str) -> List[str]:
    found = []
    # Check keycap digits first
    for m in re.finditer(r"([0-9])\ufe0f?\u20e3", text):
        found.append(DIGIT_KEYCAPS[m.group(1)])
    # Check single chars
    for ch in text:
        norm = normalize_telegram_emoji(ch)
        if norm and norm not in found:
            found.append(norm)
    return found

def parse_tgs_metadata(raw_bytes: bytes) -> Dict:
    info = {
        "texts": [],
        "names": [],
        "rotations": [],
        "is_tgs": False,
    }
    try:
        data = gzip.decompress(raw_bytes)
        obj = json.loads(data.decode("utf-8", errors="ignore"))
        info["is_tgs"] = True
    except Exception:
        return info

    def walk(node):
        if isinstance(node, dict):
            nm = node.get("nm")
            if isinstance(nm, str) and nm.strip():
                clean_nm = nm.strip()
                if not re.match(r"^(Layer|Shape|Group|Fill|Stroke|Transform|Path|Trim|Ellipse|Rectangle|Polystar)\s*\d*$", clean_nm, re.I):
                    if clean_nm not in info["names"]:
                        info["names"].append(clean_nm)
            # Text document
            t_obj = node.get("t")
            if isinstance(t_obj, dict):
                d_obj = t_obj.get("d")
                if isinstance(d_obj, dict) and isinstance(d_obj.get("k"), list):
                    for kf in d_obj["k"]:
                        s_val = kf.get("s", {}).get("t") if isinstance(kf, dict) else None
                        if isinstance(s_val, str) and s_val.strip():
                            if s_val.strip() not in info["texts"]:
                                info["texts"].append(s_val.strip())
            # Rotation in transform ks
            ks = node.get("ks")
            if isinstance(ks, dict) and "r" in ks:
                r_val = ks["r"]
                if isinstance(r_val, dict):
                    k = r_val.get("k")
                    if isinstance(k, (int, float)):
                        info["rotations"].append(float(k))
                    elif isinstance(k, list) and k and isinstance(k[0], dict) and isinstance(k[0].get("s"), list):
                        info["rotations"].append(float(k[0]["s"][0]))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for el in node:
                walk(el)

    walk(obj)
    return info

def angle_to_arrow(deg: float) -> str:
    d = deg % 360
    if d < 22.5 or d >= 337.5:
        return "⬆️"
    elif d < 67.5:
        return "↗️"
    elif d < 112.5:
        return "➡️"
    elif d < 157.5:
        return "↘️"
    elif d < 202.5:
        return "⬇️"
    elif d < 247.5:
        return "↙️"
    elif d < 292.5:
        return "⬅️"
    else:
        return "↖️"

def detect_arrow_from_image(img: Image.Image) -> Optional[str]:
    try:
        rgba = img.convert("RGBA").resize((64, 64))
        pixels = rgba.load()
        xs, ys = [], []
        for y in range(64):
            for x in range(64):
                if pixels[x, y][3] > 60:
                    xs.append(x)
                    ys.append(y)
        if not xs:
            return None
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        dx = cx - 31.5
        dy = cy - 31.5
        if abs(dx) < 1.8 and abs(dy) < 1.8:
            return None
        if abs(dx) > abs(dy) * 1.3:
            return "➡️" if dx > 0 else "⬅️"
        elif abs(dy) > abs(dx) * 1.3:
            return "⬇️" if dy > 0 else "⬆️"
        else:
            if dx > 0 and dy < 0:
                return "↗️"
            if dx > 0 and dy > 0:
                return "↘️"
            if dx < 0 and dy > 0:
                return "↙️"
            return "↖️"
    except Exception:
        return None

def render_preview_on_gray(img_bytes: Optional[bytes]) -> Optional[Image.Image]:
    if not img_bytes:
        return None
    try:
        im = Image.open(io.BytesIO(img_bytes))
        im.seek(0)
        im = im.convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", (128, 128), (160, 160, 160, 255))
        bg.alpha_composite(im)
        return bg.convert("RGB")
    except Exception:
        return None

def classify_strict_category(orig_emoji: str, tgs_meta: Dict, preview_img: Optional[Image.Image]) -> Optional[List[str]]:
    texts = [t.strip() for t in tgs_meta.get("texts", []) if t.strip()]
    names = " ".join(tgs_meta.get("names", [])).lower()
    rotations = tgs_meta.get("rotations", [])

    # 1. Single digit 0-9
    for t in texts:
        if re.fullmatch(r"[0-9]", t):
            return [DIGIT_KEYCAPS[t]]
        if t == "10":
            return ["🔟"]
    m_num = re.search(r"\b(digit|num|number)[_\-\s]*([0-9])\b", names)
    if m_num:
        return [DIGIT_KEYCAPS[m_num.group(2)]]
    if orig_emoji and orig_emoji[0] in DIGIT_KEYCAPS and ("\u20e3" in orig_emoji or len(orig_emoji) == 1):
        return [DIGIT_KEYCAPS[orig_emoji[0]]]

    # 2. Single letter (Cyrillic or Latin)
    for t in texts:
        if re.fullmatch(r"[A-Za-zА-Яа-яЁё]", t):
            return ["🔤"]
    if re.search(r"\b(letter|char|alphabet)[_\-\s]*[a-zа-яё]\b", names):
        return ["🔤"]
    if orig_emoji in {"🔤", "🔠", "🔡", "🅰", "🅰️", "🅱", "🅱️", "🆎", "🅾", "🅾️"} and not texts:
        # Check if metadata has multi-letter word like VPN/PRO/SOLD
        if not any(len(t) >= 2 for t in texts):
            return ["🔤"]

    # 3. Punctuation ? / !
    if texts == ["?"] or orig_emoji in {"❓", "❔"}:
        return ["❓"]
    if texts == ["!"] or orig_emoji in {"❗", "❕"}:
        return ["❗"]

    # 4. Arrows
    arrow_emojis = {"⬆", "⬆️", "⬇", "⬇️", "⬅", "⬅️", "➡", "➡️", "↗", "↗️", "↘", "↘️", "↙", "↙️", "↖", "↖️"}
    is_arrow = (
        orig_emoji in arrow_emojis
        or "arrow" in names
        or "стрелк" in names
        or any(t in {"↑", "↓", "←", "→", "↗", "↘", "↙", "↖"} for t in texts)
    )
    if is_arrow:
        if "up" in names and "right" in names:
            return ["↗️"]
        if "down" in names and "right" in names:
            return ["↘️"]
        if "down" in names and "left" in names:
            return ["↙️"]
        if "up" in names and "left" in names:
            return ["↖️"]
        if "up" in names or "вверх" in names:
            return ["⬆️"]
        if "down" in names or "вниз" in names:
            return ["⬇️"]
        if "left" in names or "влево" in names:
            return ["⬅️"]
        if "right" in names or "вправо" in names:
            return ["➡️"]
        if rotations:
            return [angle_to_arrow(rotations[-1])]
        if preview_img is not None:
            detected = detect_arrow_from_image(preview_img)
            if detected:
                return [detected]
        norm_orig = normalize_telegram_emoji(orig_emoji)
        if norm_orig in {"⬆️", "⬇️", "⬅️", "➡️", "↗️", "↘️", "↙️", "↖️"}:
            return [norm_orig]
        return ["➡️"]

    return None

def build_grid_image(items: List[Tuple[int, Optional[Image.Image]]]) -> Optional[str]:
    valid = [(idx, im) for idx, im in items if im is not None]
    if not valid:
        return None
    cols = min(4, len(valid))
    rows = math.ceil(len(valid) / cols)
    cell_w, cell_h = 140, 160
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (140, 140, 140))
    draw = ImageDraw.Draw(canvas)
    for pos, (idx, im) in enumerate(valid):
        r = pos // cols
        c = pos % cols
        x0 = c * cell_w + 6
        y0 = r * cell_h + 24
        canvas.paste(im, (x0, y0))
        draw.text((x0 + 4, r * cell_h + 4), f"#{idx}", fill=(255, 255, 255))
    buf = io.BytesIO()
    canvas.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")

async def query_openrouter(session: aiohttp.ClientSession, prompt: str, b64_img: Optional[str]) -> Dict[int, List[str]]:
    if not OPENROUTER_API_KEY:
        return {}
    models = [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "qwen/qwen2.5-vl-72b-instruct:free",
        "openrouter/free",
    ]
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": RENDER_URL,
        "X-Title": "Podbor4ik",
    }
    for model in models:
        for attempt in range(2):
            content = [{"type": "text", "text": prompt}]
            if b64_img:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"},
                })
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0.25,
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
                        break
                    data = await resp.json()
                    txt = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    parsed = parse_numbered_emojis(txt)
                    if parsed:
                        return parsed
                    break
            except Exception:
                await asyncio.sleep(1.0)
    return {}

async def query_groq(session: aiohttp.ClientSession, prompt: str) -> Dict[int, List[str]]:
    if not GROQ_API_KEY:
        return {}
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    models = ["qwen/qwen3.8-27b", "llama-3.3-70b-versatile", "openai/gpt-oss-120b"]
    for model in models:
        for attempt in range(2):
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.25,
                "max_tokens": 700,
            }
            try:
                async with session.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=25),
                ) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(2.5)
                        continue
                    if resp.status != 200:
                        break
                    data = await resp.json()
                    txt = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    txt = re.sub(r"<think>.*?</think>", "", txt, flags=re.S)
                    parsed = parse_numbered_emojis(txt)
                    if parsed:
                        return parsed
                    break
            except Exception:
                await asyncio.sleep(1.0)
    return {}

def parse_numbered_emojis(text: str) -> Dict[int, List[str]]:
    result = {}
    for line in text.splitlines():
        m = re.match(r"^\s*#?(\d+)\s*[:\-\)\.]\s*(.+)$", line.strip())
        if m:
            idx = int(m.group(1))
            ems = format_emoji_list(extract_emojis_from_text(m.group(2)), min_count=3, max_count=4)
            if ems:
                result[idx] = ems
    return result

KEYWORD_EMOJIS = [
    (["vpn", "shield", "security", "protect", "guard"], ["🛡", "🔒", "🌐", "🔑"]),
    (["pro", "vip", "premium", "crown", "king"], ["👑", "💎", "⭐", "✨"]),
    (["404", "error", "warn", "alert", "bug"], ["⚠", "🚫", "❌", "🛑"]),
    (["sold", "sale", "shop", "buy", "cart", "bag"], ["🛍", "🏷", "💸", "🛒"]),
    (["exit", "door", "out", "leave"], ["🚪", "🚶", "🔙", "🏃"]),
    (["house", "home", "дом"], ["🏠", "🏡", "🔑", "🛋"]),
    (["butterfly", "бабочк"], ["🦋", "🌸", "✨", "🌿"]),
    (["spider", "паук", "web"], ["🕷", "🕸", "🖤", "🐾"]),
    (["camera", "photo", "камер", "фото"], ["📷", "📸", "🎬", "✨"]),
    (["wallet", "money", "cash", "dollar", "кошел", "деньг"], ["💰", "💵", "💳", "💲"]),
    (["rocket", "ракет", "space"], ["🚀", "🔥", "✨", "🌌"]),
    (["plane", "fly", "самолет", "самолёт", "tg", "telegram"], ["✈", "🛫", "📨", "💨"]),
    (["fire", "flame", "hot", "огон"], ["🔥", "⚡", "💥", "💯"]),
    (["heart", "love", "серд", "люб"], ["❤", "💕", "💖", "💘"]),
    (["like", "thumb", "палец", "класс"], ["👍", "🔥", "💯", "👏"]),
    (["check", "ok", "done", "tick", "галоч"], ["✅", "✔", "👍", "🆗"]),
    (["cross", "close", "no", "крест"], ["❌", "🚫", "✖", "🛑"]),
    (["bell", "notif", "звон", "колокол"], ["🔔", "📢", "⏰", "✨"]),
    (["phone", "call", "трубк", "телеф"], ["📞", "☎", "📱", "💬"]),
    (["lock", "key", "замок", "ключ"], ["🔒", "🔑", "🛡", "🔐"]),
    (["star", "звезд", "звёзд"], ["⭐", "🌟", "✨", "💫"]),
    (["sun", "солнц"], ["☀", "🌞", "✨", "🌤"]),
    (["moon", "луна", "night"], ["🌙", "✨", "🌌", "💤"]),
    (["music", "note", "музык", "нот"], ["🎵", "🎶", "🎧", "🎼"]),
    (["gift", "present", "подар"], ["🎁", "🎀", "🎉", "✨"]),
    (["crown", "корон"], ["👑", "💎", "✨", "🏆"]),
    (["trophy", "cup", "medal", "кубок", "медал"], ["🏆", "🥇", "🎖", "✨"]),
    (["eye", "look", "глаз"], ["👀", "👁", "🔍", "✨"]),
    (["lips", "kiss", "губ", "поцел"], ["👄", "💋", "😘", "💕"]),
    (["skull", "dead", "череп"], ["💀", "☠", "🖤", "⚡"]),
    (["ghost", "привид"], ["👻", "✨", "🌙", "🤍"]),
    (["cat", "kitty", "кот", "кош"], ["🐱", "😺", "🐾", "💕"]),
    (["dog", "puppy", "соб", "пес"], ["🐶", "🐕", "🐾", "🦴"]),
]

def smart_local_fallback(orig_emoji: str, tgs_meta: Dict) -> List[str]:
    blob = (" ".join(tgs_meta.get("texts", [])) + " " + " ".join(tgs_meta.get("names", []))).lower()
    for keys, ems in KEYWORD_EMOJIS:
        if any(k in blob for k in keys):
            return ems[:4]
    norm = normalize_telegram_emoji(orig_emoji)
    if norm and norm not in {"😊", "🤩", "😀"}:
        # Pair with complementary relevant emojis
        pairs = {
            "❤": ["❤", "💕", "💖", "💘"],
            "🔥": ["🔥", "⚡", "💥", "💯"],
            "👍": ["👍", "🔥", "💯", "👏"],
            "✅": ["✅", "✔", "👍", "🆗"],
            "💰": ["💰", "💵", "💳", "💲"],
            "🚀": ["🚀", "🔥", "✨", "💫"],
            "✈": ["✈", "🛫", "📨", "💨"],
            "👑": ["👑", "💎", "⭐", "✨"],
            "⭐": ["⭐", "🌟", "✨", "💫"],
            "🎵": ["🎵", "🎶", "🎧", "🎼"],
            "📷": ["📷", "📸", "🎬", "✨"],
            "🔒": ["🔒", "🔑", "🛡", "🔐"],
            "🔔": ["🔔", "📢", "⏰", "✨"],
            "🏠": ["🏠", "🏡", "🔑", "✨"],
            "🦋": ["🦋", "🌸", "✨", "🌿"],
            "🕷": ["🕷", "🕸", "🖤", "🐾"],
            "📞": ["📞", "☎", "📱", "💬"],
            "👄": ["👄", "💋", "😘", "💕"],
        }
        if norm in pairs:
            return pairs[norm]
        return [norm, "✨", "💫"]
    return ["✨", "💫", "⭐"]

async def analyze_batch(
    session: aiohttp.ClientSession,
    batch_items: List[Dict],
) -> Dict[int, List[str]]:
    b64_grid = build_grid_image([(it["idx"], it["preview"]) for it in batch_items])
    desc_lines = []
    for it in batch_items:
        meta = it["meta"]
        parts = []
        if meta.get("texts"):
            parts.append(f"текст внутри: {', '.join(meta['texts'])}")
        if meta.get("names"):
            parts.append(f"слои: {', '.join(meta['names'][:5])}")
        if it["orig"]:
            parts.append(f"базовый тег: {it['orig']}")
        desc_lines.append(f"#{it['idx']}: " + ("; ".join(parts) if parts else "иконка на картинке"))

    prompt = (
        "Перед тобой пронумерованные иконки/стикеры из набора Telegram (#N) и их метаданные.\n"
        "Для КАЖДОГО номера #N подбери строго 3 или 4 РАЗНЫХ подходящих по смыслу Unicode-эмодзи.\n"
        "Правила:\n"
        "- Смотри на изображение каждой карточки #N и учитывай текст/слои.\n"
        "- Не ставь одинаковые наборы смайликов разным иконкам.\n"
        "- Не используй цифры и буквы для обычных значков.\n"
        "- Отвечай СТРОГО в формате:\n"
        "#1: 😀 😄 😁\n"
        "#2: 🔥 ⚡ 💥\n\n"
        "Список элементов:\n" + "\n".join(desc_lines)
    )

    res = await query_openrouter(session, prompt, b64_grid)
    missing = [it for it in batch_items if it["idx"] not in res or len(res[it["idx"]]) < 3]
    if missing:
        miss_lines = [line for line in desc_lines if any(line.startswith(f"#{m['idx']}:") for m in missing)]
        groq_prompt = (
            "Подбери строго 3-4 подходящих по смыслу Unicode-эмодзи для каждого элемента по его тексту и слоям.\n"
            "Формат ответа строго: #N: 😀 😄 😁\n\n" + "\n".join(miss_lines)
        )
        groq_res = await query_groq(session, groq_prompt)
        for k, v in groq_res.items():
            if len(v) >= 3:
                res[k] = v

    for it in batch_items:
        idx = it["idx"]
        if idx not in res or len(res[idx]) < 3:
            res[idx] = smart_local_fallback(it["orig"], it["meta"])
        else:
            res[idx] = res[idx][:4]
    return res

dp = Dispatcher()

def is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USER_IDS

@dp.message(CommandStart())
async def cmd_start(message: Message):
    if not is_allowed(message.from_user.id):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришли ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n"
        "Я сделаю копию с чистым названием и подберу подходящие эмодзи к каждому элементу!"
    )

@dp.message(F.text)
async def handle_link(message: Message, bot: Bot):
    if not is_allowed(message.from_user.id):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return

    text = (message.text or "").strip()
    m = re.search(r"t\.me/(addemoji|addstickers)/([A-Za-z0-9_]+)", text)
    if not m:
        await message.answer("Пришли ссылку вида `https://t.me/addemoji/...` или `https://t.me/addstickers/...`", parse_mode="Markdown")
        return

    pack_kind = m.group(1)
    pack_name = m.group(2)
    status_msg = await message.answer("⏳ Загружаю набор и анализирую элементы...")

    try:
        sticker_set = await bot.get_sticker_set(pack_name)
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось получить набор: {e}")
        return

    stickers = sticker_set.stickers
    if not stickers:
        await status_msg.edit_text("❌ В наборе нет элементов.")
        return

    total = len(stickers)
    me = await bot.get_me()
    bot_username = me.username

    downloaded = []
    for i, st in enumerate(stickers, start=1):
        try:
            f_info = await bot.get_file(st.file_id)
            buf = io.BytesIO()
            await bot.download_file(f_info.file_path, buf)
            raw_bytes = buf.getvalue()
        except Exception:
            raw_bytes = b""

        thumb_bytes = None
        if st.thumbnail:
            try:
                t_info = await bot.get_file(st.thumbnail.file_id)
                t_buf = io.BytesIO()
                await bot.download_file(t_info.file_path, t_buf)
                thumb_bytes = t_buf.getvalue()
            except Exception:
                thumb_bytes = None

        tgs_meta = parse_tgs_metadata(raw_bytes) if st.is_animated else {"texts": [], "names": [], "rotations": [], "is_tgs": False}
        preview_img = None
        if not st.is_animated and not st.is_video and raw_bytes:
            preview_img = render_preview_on_gray(raw_bytes)
        if preview_img is None and thumb_bytes:
            preview_img = render_preview_on_gray(thumb_bytes)

        downloaded.append({
            "idx": i,
            "sticker": st,
            "raw_bytes": raw_bytes,
            "orig": st.emoji or "",
            "meta": tgs_meta,
            "preview": preview_img,
        })

    assigned: Dict[int, List[str]] = {}
    need_ai = []

    for item in downloaded:
        strict = classify_strict_category(item["orig"], item["meta"], item["preview"])
        if strict:
            assigned[item["idx"]] = strict
        else:
            need_ai.append(item)

    if need_ai:
        await status_msg.edit_text(f"🧠 Подбираю эмодзи для {len(need_ai)} из {total} элементов...")
        async with aiohttp.ClientSession() as session:
            batch_size = 8
            for start in range(0, len(need_ai), batch_size):
                batch = need_ai[start:start + batch_size]
                batch_res = await analyze_batch(session, batch)
                assigned.update(batch_res)

    await status_msg.edit_text(f"📦 Собираю новый набор ({total} шт.)...")

    suffix = f"_by_{bot_username}"
    clean_base = re.sub(r"_by_[A-Za-z0-9_]+$", "", pack_name)
    ts_tag = str(int(time.time()))[-5:]
    max_base_len = 64 - len(suffix) - len(ts_tag) - 2
    new_short_name = f"{clean_base[:max_base_len]}_{ts_tag}{suffix}"
    new_title = sticker_set.title

    sticker_type = "custom_emoji" if (pack_kind == "addemoji" or sticker_set.sticker_type == "custom_emoji") else "regular"

    def make_input_sticker(it: Dict) -> InputSticker:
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
        emojis = assigned.get(it["idx"], ["✨", "💫", "⭐"])
        return InputSticker(
            sticker=BufferedInputFile(it["raw_bytes"], filename=f"item_{it['idx']}.{ext}"),
            format=fmt,
            emoji_list=emojis,
        )

    first_batch = [make_input_sticker(it) for it in downloaded[:50]]
    try:
        await bot.create_new_sticker_set(
            user_id=message.from_user.id,
            name=new_short_name,
            title=new_title,
            stickers=first_batch,
            sticker_type=sticker_type,
        )
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось создать набор в Telegram: {e}")
        return

    for idx in range(50, len(downloaded)):
        inp = make_input_sticker(downloaded[idx])
        for attempt in range(3):
            try:
                await bot.add_sticker_to_set(
                    user_id=message.from_user.id,
                    name=new_short_name,
                    sticker=inp,
                )
                break
            except Exception as e:
                err_s = str(e)
                m_wait = re.search(r"retry after (\d+)", err_s, re.I)
                if m_wait:
                    await asyncio.sleep(int(m_wait.group(1)) + 1)
                else:
                    await asyncio.sleep(1.5)
        if idx % 25 == 0:
            await asyncio.sleep(0.8)

    link_prefix = "addemoji" if sticker_type == "custom_emoji" else "addstickers"
    final_url = f"https://t.me/{link_prefix}/{new_short_name}"
    await status_msg.edit_text(
        f"✅ Готово! Набор **«{new_title}»** ({total} шт.) создан:\n{final_url}",
        parse_mode="Markdown",
    )

async def handle_health(request):
    return web.Response(text="Podbor4ik is running!")

async def self_ping_loop():
    await asyncio.sleep(30)
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_URL, timeout=aiohttp.ClientTimeout(total=10)):
                    pass
            except Exception:
                pass
            await asyncio.sleep(600)

async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")

    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    bot = Bot(token=BOT_TOKEN)
    await bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(self_ping_loop())
    logger.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
