import os
import re
import io
import gc
import json
import gzip
import time
import math
import base64
import random
import asyncio
import logging
from typing import List, Dict, Tuple, Optional

import aiohttp
from aiohttp import web
from PIL import Image, ImageDraw
from aiogram import Bot, Dispatcher, F
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.filters import CommandStart, Command
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest
from aiogram.types import Message, InputSticker, BufferedInputFile

try:
    from lottie.importers.core import import_tgs
    from lottie.exporters.svg import export_svg
    import cairosvg
    HAS_TGS_RENDER = True
except Exception:
    HAS_TGS_RENDER = False

try:
    import av
    HAS_WEBM_RENDER = True
except Exception:
    HAS_WEBM_RENDER = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    force=True,
)
logger = logging.getLogger("podbor4ik")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

# Интервал между назначением каждого эмодзи в Telegram и запросами к ИИ
ASSIGN_INTERVAL_SEC = float(os.environ.get("ASSIGN_INTERVAL_SEC", "2.0"))

ALLOWED_USER_IDS = {473133388, 6829293240}
extra_ids = os.environ.get("ALLOWED_USER_ID", "").strip()
if extra_ids:
    for part in re.split(r"[,\s;]+", extra_ids):
        if part.isdigit():
            ALLOWED_USER_IDS.add(int(part))

RENDER_SEM = asyncio.Semaphore(2)
ACTIVE_TASKS: Dict[int, asyncio.Task] = {}
USER_COOLDOWN_UNTIL: Dict[int, float] = {}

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
    "#": "#\ufe0f\u20e3",
    "*": "*\ufe0f\u20e3",
}

LETTER_EMOJIS = ["🔡", "🔤"]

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
    "🔟🔠🔡🔢🔣🔤🅰🆎🅱🆑🆒🆓ℹ🆔Ⓜ🆕🆖🅾🆗🅿🆘🆙🆚🈁🈂🈷🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗㊙🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼◻◾◽▪▫🔶🔷🔸🔹🔺🔻💠🔘🔳🔲🏁🚩🎌🏴🏳"
)

DIVERSE_FALLBACK_POOLS = [
    ["😂", "🤣"],
    ["😍", "🥰"],
    ["😭", "😢"],
    ["😡", "🤬"],
    ["😎", "🔥"],
    ["😱", "🤯"],
    ["😴", "💤"],
    ["🤔", "🧐"],
    ["🥳", "🎉"],
    ["❤️", "💕"],
    ["👍", "👏"],
    ["🙏", "✨"],
]


def normalize_telegram_emoji(ch: str) -> Optional[str]:
    if not ch or not isinstance(ch, str):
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


def format_emoji_list(raw_list: List[str], min_count: int = 1, max_count: int = 2) -> List[str]:
    res = []
    for item in raw_list:
        norm = normalize_telegram_emoji(item)
        if norm and norm not in res:
            res.append(norm)
        if len(res) >= max_count:
            break
    return res if len(res) >= min_count else []


def extract_emojis_from_text(text: str) -> List[str]:
    if not isinstance(text, str):
        return []
    found = []
    for m in re.finditer(r"([0-9#*])\ufe0f?\u20e3", text):
        found.append(DIGIT_KEYCAPS[m.group(1)])
    for ch in text:
        norm = normalize_telegram_emoji(ch)
        if norm and norm not in found:
            found.append(norm)
    return found


def extract_openai_message_text(data) -> str:
    """Безопасно извлекает текст ответа из OpenRouter / Groq при любом формате ответа."""
    if not isinstance(data, dict):
        return ""
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first = choices[0]
    if not isinstance(first, dict):
        return ""
    msg = first.get("message")
    if not isinstance(msg, dict):
        return ""
    content = msg.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                txt = part.get("text")
                if isinstance(txt, str):
                    parts.append(txt)
        return "\n".join(parts)
    return ""


def is_icon_font_text(text: str, font_names: List[str]) -> bool:
    font_blob = " ".join(font_names).lower()
    icon_font_markers = (
        "awesome", "material", "icon", "glyph", "wingding", "webding",
        "symbol", "icomoon", "feather", "remix", "fluent", "sf-pro-display",
        "phosphor", "tabler", "heroicon", "lucide", "bootstrap", "ionicons"
    )
    if any(m in font_blob for m in icon_font_markers):
        return True
    for ch in text:
        code = ord(ch)
        if 0xE000 <= code <= 0xF8FF or 0xF0000 <= code <= 0xFFFFD:
            return True
    return False


def parse_tgs_metadata(raw_bytes: bytes) -> Dict:
    info = {
        "texts": [],
        "fonts": [],
        "names": [],
        "is_icon_font": False,
        "is_tgs": False,
    }
    if not raw_bytes:
        return info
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
                if not re.match(
                    r"^(Layer|Shape|Group|Fill|Stroke|Transform|Path|Trim|Ellipse|Rectangle|Polystar|Слой|Фигура|Группа)\s*\d*$",
                    clean_nm,
                    re.I,
                ):
                    if clean_nm not in info["names"] and len(info["names"]) < 10:
                        info["names"].append(clean_nm)

            f_name = node.get("fName") or node.get("fFamily")
            if isinstance(f_name, str) and f_name.strip():
                if f_name.strip() not in info["fonts"]:
                    info["fonts"].append(f_name.strip())

            t_obj = node.get("t")
            if isinstance(t_obj, dict):
                d_obj = t_obj.get("d")
                if isinstance(d_obj, dict) and isinstance(d_obj.get("k"), list):
                    for kf in d_obj["k"]:
                        if not isinstance(kf, dict):
                            continue
                        s_dict = kf.get("s")
                        if not isinstance(s_dict, dict):
                            continue
                        s_val = s_dict.get("t")
                        font_val = s_dict.get("f")
                        if isinstance(font_val, str) and font_val.strip():
                            if font_val.strip() not in info["fonts"]:
                                info["fonts"].append(font_val.strip())
                        if isinstance(s_val, str) and s_val.strip():
                            if s_val.strip() not in info["texts"]:
                                info["texts"].append(s_val.strip())

            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for el in node:
                walk(el)

    walk(obj)
    for txt in info["texts"]:
        if is_icon_font_text(txt, info["fonts"]):
            info["is_icon_font"] = True
            break
    if not info["texts"] and any(
        m in " ".join(info["fonts"]).lower()
        for m in ("awesome", "material", "icon", "glyph", "wingding", "webding", "symbol", "icomoon")
    ):
        info["is_icon_font"] = True

    return info


def _sync_render_image_on_contrast_bg(img_bytes: bytes) -> Optional[Image.Image]:
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            im.seek(0)
            rgba = im.convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (128, 128), (165, 165, 165, 255))
            bg.alpha_composite(rgba)
            return bg.convert("RGB")
    except Exception:
        return None


def _sync_render_tgs_frame(raw_bytes: bytes) -> Optional[Image.Image]:
    if not HAS_TGS_RENDER or not raw_bytes:
        return None
    try:
        anim = import_tgs(io.BytesIO(raw_bytes))
        mid_frame = int((anim.in_point + anim.out_point) / 2)
        svg_buf = io.StringIO()
        export_svg(anim, svg_buf, frame=mid_frame)
        png_bytes = cairosvg.svg2png(
            bytestring=svg_buf.getvalue().encode("utf-8"),
            output_width=128,
            output_height=128,
        )
        return _sync_render_image_on_contrast_bg(png_bytes)
    except Exception:
        return None


def _sync_render_webm_frame(raw_bytes: bytes) -> Optional[Image.Image]:
    if not HAS_WEBM_RENDER or not raw_bytes:
        return None
    try:
        with av.open(io.BytesIO(raw_bytes)) as container:
            frames = []
            for i, frame in enumerate(container.decode(video=0)):
                frames.append(frame)
                if i >= 6:
                    break
            if not frames:
                return None
            chosen = frames[len(frames) // 2].to_image().convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (128, 128), (165, 165, 165, 255))
            bg.alpha_composite(chosen)
            return bg.convert("RGB")
    except Exception:
        return None


async def render_preview_async(
    raw_bytes: bytes,
    thumb_bytes: bytes,
    is_animated: bool,
    is_video: bool,
) -> Optional[Image.Image]:
    async with RENDER_SEM:
        try:
            if thumb_bytes:
                img = await asyncio.wait_for(
                    asyncio.to_thread(_sync_render_image_on_contrast_bg, thumb_bytes),
                    timeout=5.0,
                )
                if img is not None:
                    return img

            if raw_bytes:
                if is_animated:
                    return await asyncio.wait_for(
                        asyncio.to_thread(_sync_render_tgs_frame, raw_bytes),
                        timeout=8.0,
                    )
                if is_video:
                    return await asyncio.wait_for(
                        asyncio.to_thread(_sync_render_webm_frame, raw_bytes),
                        timeout=8.0,
                    )
                return await asyncio.wait_for(
                    asyncio.to_thread(_sync_render_image_on_contrast_bg, raw_bytes),
                    timeout=5.0,
                )
        except asyncio.TimeoutError:
            logger.warning("Preview render timed out for an item")
        except Exception:
            pass
    return None


def classify_strict_category(orig_emoji: str, tgs_meta: Dict) -> Optional[List[str]]:
    if tgs_meta.get("is_icon_font"):
        return None

    texts = [t.strip() for t in tgs_meta.get("texts", []) if t.strip()]
    names = " ".join(tgs_meta.get("names", [])).lower()

    for t in texts:
        if t in DIGIT_KEYCAPS:
            return [DIGIT_KEYCAPS[t]]
        if t == "10":
            return ["🔟"]
    m_num = re.search(r"\b(digit|num|number|цифра)[_\-\s]*([0-9])\b", names)
    if m_num:
        return [DIGIT_KEYCAPS[m_num.group(2)]]
    if orig_emoji:
        if orig_emoji == "🔟":
            return ["🔟"]
        if orig_emoji[0] in DIGIT_KEYCAPS and ("\u20e3" in orig_emoji or len(orig_emoji) == 1):
            return [DIGIT_KEYCAPS[orig_emoji[0]]]

    for t in texts:
        if re.fullmatch(r"[A-Za-zА-Яа-яЁё]", t):
            return LETTER_EMOJIS
    if re.search(r"\b(letter|char|alphabet|буква)[_\-\s]*[a-zа-яё]\b", names):
        return LETTER_EMOJIS
    if orig_emoji in {"🔤", "🔠", "🔡", "🅰", "🅰️", "🅱", "🅱️", "🆎", "🅾", "🅾️", "🅿", "🅿️", "Ⓜ", "Ⓜ️"}:
        if not any(len(t) >= 2 for t in texts):
            return LETTER_EMOJIS

    return None


def _sync_build_grid_image(items: List[Tuple[int, Optional[Image.Image]]]) -> Optional[str]:
    valid = [(idx, im) for idx, im in items if im is not None]
    if not valid:
        return None
    cols = min(3, len(valid))
    rows = math.ceil(len(valid) / cols)
    cell_w, cell_h = 152, 172
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (140, 140, 140))
    draw = ImageDraw.Draw(canvas)
    for pos, (idx, im) in enumerate(valid):
        r = pos // cols
        c = pos % cols
        x0 = c * cell_w + 12
        y0 = r * cell_h + 30
        canvas.paste(im, (x0, y0))
        draw.text((x0 + 4, r * cell_h + 8), f"#{idx}", fill=(255, 255, 255))
    buf = io.BytesIO()
    canvas.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def parse_numbered_emojis(text: str) -> Dict[int, List[str]]:
    if not isinstance(text, str) or not text.strip():
        return {}
    # Убираем теги размышлений, если модель их вывела
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    result = {}
    for line in text.splitlines():
        # Поддерживаем форматы: "#1: 😂", "1. 😂", "**#1**: 😂", "- 1) 😂", "1 | 😂"
        clean_line = line.replace("*", "").replace("`", "").strip()
        m = re.match(r"^[\-•>]?\s*#?(\d+)\s*[:\-\)\.\|\=\—\–]\s*(.+)$", clean_line)
        if m:
            idx = int(m.group(1))
            ems = format_emoji_list(extract_emojis_from_text(m.group(2)), min_count=1, max_count=2)
            if ems:
                result[idx] = ems
    return result


async def query_gemini_direct(session: aiohttp.ClientSession, prompt: str, b64_img: Optional[str]) -> Tuple[Dict[int, List[str]], str]:
    if not GEMINI_API_KEY:
        return {}, "no_key"
    models = ["gemini-2.5-flash", "gemini-2.0-flash"]
    last_err = ""
    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        parts = [{"text": prompt}]
        if b64_img:
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": b64_img,
                }
            })
        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": 0.2, "maxOutputTokens": 900},
        }
        try:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=22)) as resp:
                if resp.status != 200:
                    last_err = f"Gemini HTTP {resp.status}"
                    continue
                data = await resp.json(content_type=None)
                if not isinstance(data, dict):
                    last_err = "Gemini bad json"
                    continue
                candidates = data.get("candidates")
                if not isinstance(candidates, list) or not candidates:
                    last_err = "Gemini empty candidates"
                    continue
                first_cand = candidates[0] if isinstance(candidates[0], dict) else {}
                content_obj = first_cand.get("content") if isinstance(first_cand.get("content"), dict) else {}
                c_parts = content_obj.get("parts") if isinstance(content_obj.get("parts"), list) else []
                txt = ""
                for p in c_parts:
                    if isinstance(p, dict) and isinstance(p.get("text"), str):
                        txt += p["text"] + "\n"
                parsed = parse_numbered_emojis(txt)
                if parsed:
                    return parsed, "ok"
                last_err = "Gemini unparsed"
        except Exception as e:
            last_err = f"Gemini {type(e).__name__}"
    return {}, last_err


async def query_groq_vision(session: aiohttp.ClientSession, prompt: str, b64_img: Optional[str]) -> Tuple[Dict[int, List[str]], str]:
    if not GROQ_API_KEY:
        return {}, "no_key"
    if not b64_img:
        return {}, "no_img"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    models = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
    ]
    last_err = ""
    for model in models:
        payload = {
            "model": model,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                ],
            }],
            "temperature": 0.2,
            "max_tokens": 900,
        }
        try:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=22),
            ) as resp:
                if resp.status != 200:
                    err_txt = await resp.text()
                    last_err = f"GroqV HTTP {resp.status}: {err_txt[:50]}"
                    continue
                data = await resp.json(content_type=None)
                txt = extract_openai_message_text(data)
                parsed = parse_numbered_emojis(txt)
                if parsed:
                    return parsed, "ok"
                last_err = "GroqV unparsed"
        except Exception as e:
            last_err = f"GroqV {type(e).__name__}"
            continue
    return {}, last_err


async def query_openrouter(session: aiohttp.ClientSession, prompt: str, b64_img: Optional[str]) -> Tuple[Dict[int, List[str]], str]:
    if not OPENROUTER_API_KEY:
        return {}, "no_key"
    # Актуальные бесплатные мультимодальные (Vision) модели OpenRouter (декабрь 2026)
    vision_models = [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "meta/muse-ember-1.1:free",
        "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "openrouter/free",
    ]
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": RENDER_URL,
        "X-Title": "Podbor4ik",
    }
    last_err = ""
    for model in vision_models:
        content = [{"type": "text", "text": prompt}]
        if b64_img:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"},
            })
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.2,
            "max_tokens": 1200,
        }
        try:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=25),
            ) as resp:
                if resp.status != 200:
                    last_err = f"OR({model.split('/')[-1][:12]}) HTTP {resp.status}"
                    continue
                data = await resp.json(content_type=None)
                if not isinstance(data, dict):
                    last_err = "OR bad json"
                    continue
                if isinstance(data.get("error"), dict):
                    err_msg = str(data["error"].get("message", "api_err"))[:45]
                    last_err = f"OR {err_msg}"
                    continue
                txt = extract_openai_message_text(data)
                parsed = parse_numbered_emojis(txt)
                if parsed:
                    return parsed, "ok"
                snippet = re.sub(r"\s+", " ", txt).strip()[:45]
                last_err = f"OR({model.split('/')[-1][:10]}) empty:{snippet or 'none'}"
        except Exception as e:
            last_err = f"OR {type(e).__name__}"
            continue
    return {}, last_err


async def query_groq_text(session: aiohttp.ClientSession, prompt: str) -> Dict[int, List[str]]:
    if not GROQ_API_KEY:
        return {}
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    models = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    for model in models:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 600,
        }
        try:
            async with session.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json(content_type=None)
                txt = extract_openai_message_text(data)
                parsed = parse_numbered_emojis(txt)
                if parsed:
                    return parsed
        except Exception:
            continue
    return {}


async def query_openrouter_text(session: aiohttp.ClientSession, prompt: str) -> Dict[int, List[str]]:
    if not OPENROUTER_API_KEY:
        return {}
    models = [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "meta/muse-ember-1.1:free",
        "z-ai/glm-5.3:free",
        "openrouter/free",
    ]
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": RENDER_URL,
        "X-Title": "Podbor4ik",
    }
    for model in models:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "max_tokens": 800,
        }
        try:
            async with session.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json(content_type=None)
                txt = extract_openai_message_text(data)
                parsed = parse_numbered_emojis(txt)
                if parsed:
                    return parsed
        except Exception:
            continue
    return {}


KEYWORD_EMOJIS = [
    (["vpn", "shield", "security", "protect", "guard"], ["🛡", "🔒"]),
    (["pro", "vip", "premium", "crown", "king"], ["👑", "💎"]),
    (["404", "error", "warn", "alert", "bug"], ["⚠", "❌"]),
    (["sold", "sale", "shop", "buy", "cart", "bag"], ["🛍", "🏷"]),
    (["exit", "door", "out", "leave"], ["🚪", "🔙"]),
    (["house", "home", "дом"], ["🏠", "🏡"]),
    (["butterfly", "бабочк"], ["🦋", "🌸"]),
    (["spider", "паук", "web"], ["🕷", "🕸"]),
    (["camera", "photo", "камер", "фото"], ["📷", "📸"]),
    (["wallet", "money", "cash", "dollar", "кошел", "деньг"], ["💰", "💵"]),
    (["rocket", "ракет", "space"], ["🚀", "🔥"]),
    (["plane", "fly", "самолет", "самолёт", "tg", "telegram"], ["✈", "📨"]),
    (["fire", "flame", "hot", "огон"], ["🔥", "⚡"]),
    (["heart", "love", "серд", "люб"], ["❤", "💕"]),
    (["like", "thumb", "палец", "класс"], ["👍", "🔥"]),
    (["check", "ok", "done", "tick", "галоч"], ["✅", "✔"]),
    (["cross", "close", "no", "крест"], ["❌", "🚫"]),
    (["bell", "notif", "звон", "колокол"], ["🔔", "⏰"]),
    (["phone", "call", "трубк", "телеф"], ["📞", "📱"]),
    (["lock", "key", "замок", "ключ"], ["🔒", "🔑"]),
    (["star", "звезд", "звёзд"], ["⭐", "🌟"]),
    (["sun", "солнц"], ["☀", "🌞"]),
    (["moon", "луна", "night"], ["🌙", "🌌"]),
    (["music", "note", "музык", "нот"], ["🎵", "🎶"]),
    (["gift", "present", "подар"], ["🎁", "🎀"]),
    (["trophy", "cup", "medal", "кубок", "медал"], ["🏆", "🥇"]),
    (["eye", "look", "глаз"], ["👀", "👁"]),
    (["lips", "kiss", "губ", "поцел"], ["👄", "💋"]),
    (["skull", "dead", "череп"], ["💀", "☠"]),
    (["ghost", "привид"], ["👻", "🌙"]),
    (["cat", "kitty", "кот", "кош"], ["🐱", "😺"]),
    (["dog", "puppy", "соб", "пес"], ["🐶", "🐕"]),
    (["settings", "gear", "cog", "настрой"], ["⚙", "🔧"]),
    (["search", "find", "magnif", "поиск", "лупа"], ["🔍", "🔎"]),
    (["trash", "delete", "bin", "корзин", "удал"], ["🗑", "❌"]),
    (["link", "chain", "url", "ссылк"], ["🔗", "🌐"]),
    (["download", "upload", "cloud", "облак", "скач"], ["☁", "📥"]),
    (["chat", "message", "comment", "чат", "сообщ"], ["💬", "📨"]),
    (["user", "profile", "person", "профил", "человек"], ["👤", "🪪"]),
]


def smart_local_fallback(orig_emoji: str, tgs_meta: Dict, item_idx: int = 0) -> List[str]:
    blob = (" ".join(tgs_meta.get("texts", [])) + " " + " ".join(tgs_meta.get("names", []))).lower()
    for keys, ems in KEYWORD_EMOJIS:
        if any(k in blob for k in keys):
            return ems[:2]
    norm = normalize_telegram_emoji(orig_emoji)
    if norm and norm not in {"🔤", "🔠", "🔡", "😊", "😀", "🙂"}:
        return [norm]
    pool = DIVERSE_FALLBACK_POOLS[item_idx % len(DIVERSE_FALLBACK_POOLS)]
    return pool[:2]


async def analyze_batch(
    session: aiohttp.ClientSession,
    batch_items: List[Dict],
    pack_title: str,
    sem: asyncio.Semaphore,
    stats: Dict[str, int],
    errors_log: List[str],
) -> Dict[int, List[str]]:
    async with sem:
        b64_grid = await asyncio.to_thread(
            _sync_build_grid_image,
            [(it["idx"], it["preview"]) for it in batch_items],
        )
        for it in batch_items:
            it["preview"] = None

        desc_lines = []
        for it in batch_items:
            meta = it["meta"]
            parts = []
            if it.get("orig"):
                parts.append(f"исходный эмодзи: {it['orig']}")
            if meta.get("is_icon_font"):
                parts.append("иконка символьного шрифта")
            elif meta.get("texts"):
                parts.append("текст: " + ", ".join(meta["texts"]))
            if meta.get("names"):
                parts.append("слои: " + ", ".join(meta["names"][:5]))
            desc_lines.append("#" + str(it["idx"]) + ": " + ("; ".join(parts) if parts else "смотри на картинку #N"))

        vision_prompt = (
            f"Набор Telegram: «{pack_title}».\n"
            "На изображении пронумерованные стикеры/эмодзи (#N) на сером фоне.\n"
            "Для КАЖДОГО номера #N посмотри на картинку и подбери 1 или 2 самых точных стандартных Unicode-эмодзи по смыслу, предмету, жесту или эмоции персонажа.\n"
            "Правила:\n"
            "- Строго 1 или 2 разных стандартных Unicode-эмодзи на номер.\n"
            "- Отражай конкретную эмоцию, жест или объект каждой картинки (смех 😂, плач 😭, злость 😡, влюблённость 😍, сон 😴, испуг 😱, приветствие 👋, сердечко ❤, звёздочки ✨, собачка 🐶 и т.д.).\n"
            "- Отвечай СТРОГО списком без рассуждений и пояснений:\n"
            "#1: 😂 🤣\n"
            "#2: 😭\n\n"
            "Список:\n" + "\n".join(desc_lines)
        )

        res: Dict[int, List[str]] = {}

        if b64_grid:
            if not res and GROQ_API_KEY:
                res, err = await query_groq_vision(session, vision_prompt, b64_grid)
                if not res and err not in errors_log:
                    errors_log.append(err)
            if not res and GEMINI_API_KEY:
                res, err = await query_gemini_direct(session, vision_prompt, b64_grid)
                if not res and err not in errors_log:
                    errors_log.append(err)
            if not res and OPENROUTER_API_KEY:
                res, err = await query_openrouter(session, vision_prompt, b64_grid)
                if not res and err not in errors_log:
                    errors_log.append(err)
        else:
            if "no_grid_img" not in errors_log:
                errors_log.append("no_grid_img")

        if res:
            stats["ai_vision"] += len(res)

        missing = [it for it in batch_items if it["idx"] not in res or len(res[it["idx"]]) < 1]
        if missing:
            miss_lines = [line for line in desc_lines if any(line.startswith("#" + str(m["idx"]) + ":") for m in missing)]
            text_prompt = (
                f"Набор стикеров Telegram: «{pack_title}».\n"
                "Подбери 1 или 2 самых точных стандартных Unicode-эмодзи по смыслу каждого пункта (учитывай исходный эмодзи и название набора).\n"
                "Отвечай СТРОГО списком формата: #N: 😂 ❤️\n\n" + "\n".join(miss_lines)
            )
            txt_res = await query_groq_text(session, text_prompt)
            if not txt_res and OPENROUTER_API_KEY:
                txt_res = await query_openrouter_text(session, text_prompt)
            for k, v in txt_res.items():
                if len(v) >= 1:
                    res[k] = v[:2]
                    stats["ai_text"] += 1

        for it in batch_items:
            idx = it["idx"]
            if idx not in res or len(res[idx]) < 1:
                res[idx] = smart_local_fallback(it["orig"], it["meta"], idx)
                stats["fallback"] += 1
            else:
                res[idx] = res[idx][:2]

        await asyncio.sleep(ASSIGN_INTERVAL_SEC)
        return res


async def download_file_safe(bot: Bot, file_id: str, sem: asyncio.Semaphore) -> bytes:
    async with sem:
        for attempt in range(4):
            try:
                f_info = await asyncio.wait_for(bot.get_file(file_id), timeout=12.0)
                buf = io.BytesIO()
                await asyncio.wait_for(bot.download_file(f_info.file_path, buf), timeout=18.0)
                await asyncio.sleep(0.25)
                return buf.getvalue()
            except TelegramRetryAfter as e:
                await asyncio.sleep(int(e.retry_after) + 2.0)
            except Exception:
                await asyncio.sleep(0.5 * (attempt + 1))
        return b""


class StatusUpdater:
    def __init__(self, msg: Message):
        self.msg = msg
        self.last_text = ""
        self.last_ts = 0.0

    async def update(self, text: str, force: bool = False):
        if text == self.last_text:
            return
        now = time.monotonic()
        if not force and (now - self.last_ts) < 6.0:
            return
        try:
            await self.msg.edit_text(text, parse_mode="Markdown")
            self.last_text = text
            self.last_ts = now
        except TelegramRetryAfter as e:
            self.last_ts = now + int(e.retry_after) + 2.0
        except Exception:
            pass


class FloodAbort(Exception):
    def __init__(self, wait_sec: int, stage: str):
        self.wait_sec = wait_sec
        self.stage = stage
        super().__init__(f"FloodWait {wait_sec}s on {stage}")


async def sleep_with_countdown(status: StatusUpdater, total_sec: int, stage_text: str):
    remaining = max(1, int(total_sec))
    while remaining > 0:
        await status.update(
            f"⏳ Пауза из-за лимита Telegram: осталось **{remaining} сек.** ({stage_text}).\n"
            f"Жду таймер... (отмена: /stop)",
            force=True,
        )
        step = min(15, remaining)
        await asyncio.sleep(step)
        remaining -= step


async def call_telegram_smart(
    coro_factory,
    status: StatusUpdater,
    stage_text: str,
    timeout_sec: float = 35.0,
    max_flood_waits: int = 2,
    max_network_attempts: int = 5,
):
    flood_count = 0
    net_attempt = 0
    while True:
        try:
            return await asyncio.wait_for(coro_factory(), timeout=timeout_sec)
        except TelegramRetryAfter as e:
            flood_count += 1
            raw_wait = int(e.retry_after)
            if flood_count > max_flood_waits:
                raise FloodAbort(raw_wait, stage_text)
            await sleep_with_countdown(status, raw_wait + 20, stage_text)
        except TelegramBadRequest:
            raise
        except asyncio.TimeoutError:
            net_attempt += 1
            if net_attempt >= max_network_attempts:
                raise
            await asyncio.sleep(2.5)
        except Exception as e:
            err_str = str(e)
            m = re.search(r"retry after (\d+)", err_str, re.IGNORECASE)
            if m:
                flood_count += 1
                raw_wait = int(m.group(1))
                if flood_count > max_flood_waits:
                    raise FloodAbort(raw_wait, stage_text)
                await sleep_with_countdown(status, raw_wait + 20, stage_text)
                continue
            net_attempt += 1
            if net_attempt >= max_network_attempts:
                raise
            await asyncio.sleep(2.5)


dp = Dispatcher()


def is_allowed(user_id: int) -> bool:
    return user_id in ALLOWED_USER_IDS


@dp.message(CommandStart())
async def cmd_start(message: Message):
    if not is_allowed(message.from_user.id):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    keys_status = []
    if GROQ_API_KEY:
        keys_status.append("Groq ✅")
    if GEMINI_API_KEY:
        keys_status.append("Gemini ✅")
    if OPENROUTER_API_KEY:
        keys_status.append("OpenRouter ✅")
    keys_str = ", ".join(keys_status) if keys_status else "❌ нет API-ключей нейросетей!"
    await message.answer(
        f"Привет! Пришли ссылку на набор (`t.me/addemoji/...` или `t.me/addstickers/...`).\n"
        f"Подключённые нейросети: **{keys_str}**\n"
        f"Интервал назначения: **{ASSIGN_INTERVAL_SEC:.0f} сек.** на эмодзи\n"
        f"Отмена текущей сборки: /stop",
        parse_mode="Markdown",
    )


@dp.message(Command("stop"))
async def cmd_stop(message: Message):
    user_id = message.from_user.id
    if not is_allowed(user_id):
        return
    task = ACTIVE_TASKS.get(user_id)
    if task and not task.done():
        task.cancel()
        await message.answer("🛑 Текущая сборка отменена.")
    else:
        await message.answer("Сейчас нет активной сборки.")


@dp.message(F.text)
async def handle_link(message: Message, bot: Bot):
    user_id = message.from_user.id
    if not is_allowed(user_id):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return

    text = (message.text or "").strip()
    m = re.search(r"t\.me/(addemoji|addstickers)/([A-Za-z0-9_]+)", text)
    if not m:
        await message.answer(
            "Пришли ссылку вида `https://t.me/addemoji/...` или `https://t.me/addstickers/...`",
            parse_mode="Markdown",
        )
        return

    now = time.monotonic()
    cd_until = USER_COOLDOWN_UNTIL.get(user_id, 0.0)
    if now < cd_until:
        left = int(cd_until - now)
        await message.answer(
            f"⛔️ Охлаждение лимита Telegram: подожди **{left} сек.** и отправь ссылку снова.",
            parse_mode="Markdown",
        )
        return

    existing = ACTIVE_TASKS.get(user_id)
    if existing and not existing.done():
        await message.answer("⏳ Предыдущий набор ещё собирается. Дождись завершения или нажми /stop.")
        return

    task = asyncio.create_task(run_pack_job(message, bot, m.group(1), m.group(2)))
    ACTIVE_TASKS[user_id] = task


async def run_pack_job(message: Message, bot: Bot, pack_kind: str, pack_name: str):
    user_id = message.from_user.id
    try:
        await process_sticker_pack(message, bot, pack_kind, pack_name)
    except asyncio.CancelledError:
        logger.info(f"Job cancelled for user {user_id}")
    except Exception as e:
        logger.exception("Unhandled error in process_sticker_pack")
        try:
            await message.answer(f"❌ Ошибка при сборке: `{e}`", parse_mode="Markdown")
        except Exception:
            pass
    finally:
        ACTIVE_TASKS.pop(user_id, None)
        gc.collect()


async def process_sticker_pack(message: Message, bot: Bot, pack_kind: str, pack_name: str):
    user_id = message.from_user.id
    raw_status = await message.answer("⏳ Получаю информацию о наборе...")
    status = StatusUpdater(raw_status)

    try:
        sticker_set = await call_telegram_smart(
            lambda: bot.get_sticker_set(pack_name),
            status=status,
            stage_text="загрузка информации о наборе",
            timeout_sec=25.0,
            max_flood_waits=2,
        )
    except FloodAbort as fa:
        USER_COOLDOWN_UNTIL[user_id] = time.monotonic() + fa.wait_sec + 30
        await status.update(
            f"⛔️ Лимит Telegram на **{fa.wait_sec} сек.** Попробуй через **{fa.wait_sec + 30} сек.**",
            force=True,
        )
        return
    except Exception as e:
        await status.update(f"❌ Не удалось получить набор: `{e}`", force=True)
        return

    stickers = sticker_set.stickers
    if not stickers:
        await status.update("❌ В наборе нет элементов.", force=True)
        return

    total = len(stickers)
    me = await bot.get_me()
    bot_username = me.username

    await status.update(f"📥 Загружаю и рендерю превью ({total} шт.)...", force=True)

    dl_sem = asyncio.Semaphore(2)
    done_count = 0

    async def prepare_item(idx: int, st) -> Dict:
        nonlocal done_count
        raw_bytes = b""
        thumb_bytes = b""

        if st.thumbnail:
            thumb_bytes = await download_file_safe(bot, st.thumbnail.file_id, dl_sem)

        if st.is_animated:
            raw_bytes = await download_file_safe(bot, st.file_id, dl_sem)
        elif not thumb_bytes:
            raw_bytes = await download_file_safe(bot, st.file_id, dl_sem)

        tgs_meta = (
            await asyncio.to_thread(parse_tgs_metadata, raw_bytes)
            if st.is_animated and raw_bytes
            else {"texts": [], "fonts": [], "names": [], "is_icon_font": False, "is_tgs": False}
        )

        strict = classify_strict_category(st.emoji or "", tgs_meta)
        preview_img = None
        if strict is None:
            preview_img = await render_preview_async(raw_bytes, thumb_bytes, st.is_animated, st.is_video)
            if preview_img is None and not raw_bytes:
                raw_bytes = await download_file_safe(bot, st.file_id, dl_sem)
                if raw_bytes:
                    preview_img = await render_preview_async(raw_bytes, b"", st.is_animated, st.is_video)

        done_count += 1
        if done_count % 15 == 0 or done_count == total:
            await status.update(f"📥 Подготовлено превью: **{done_count} / {total}**...")

        return {
            "idx": idx,
            "sticker": st,
            "raw_bytes": raw_bytes,
            "orig": st.emoji or "",
            "meta": tgs_meta,
            "preview": preview_img,
            "strict": strict,
        }

    items_data: List[Dict] = []
    chunk_size = 15
    for start in range(0, total, chunk_size):
        chunk = stickers[start:start + chunk_size]
        chunk_tasks = [
            prepare_item(start + offset + 1, st)
            for offset, st in enumerate(chunk)
        ]
        chunk_results = await asyncio.gather(*chunk_tasks)
        items_data.extend(chunk_results)
        gc.collect()

    assigned: Dict[int, List[str]] = {}
    need_ai: List[Dict] = []

    for item in items_data:
        if item["strict"]:
            assigned[item["idx"]] = item["strict"][:2]
        else:
            need_ai.append(item)

    ai_stats = {"ai_vision": 0, "ai_text": 0, "fallback": 0}
    errors_log: List[str] = []
    if need_ai:
        rendered_ok = sum(1 for x in need_ai if x["preview"] is not None)
        await status.update(
            f"🧠 Нейросеть анализирует картинки ({rendered_ok}/{len(need_ai)} превью)...",
            force=True,
        )
        ai_sem = asyncio.Semaphore(1)
        batch_size = 6
        batches = [need_ai[start:start + batch_size] for start in range(0, len(need_ai), batch_size)]

        async with aiohttp.ClientSession() as session:
            ai_tasks = [analyze_batch(session, b, sticker_set.title, ai_sem, ai_stats, errors_log) for b in batches]
            results = await asyncio.gather(*ai_tasks)
            for r in results:
                assigned.update(r)

    for it in items_data:
        it["preview"] = None
    gc.collect()

    est_sec = int(total * ASSIGN_INTERVAL_SEC)
    err_note = f" | Причина резерва: `{', '.join(errors_log[:3])}`" if errors_log and ai_stats["ai_vision"] == 0 else ""
    await status.update(
        f"📦 Выпускаю клон набора ({total} шт., ~{est_sec} сек. с интервалом {ASSIGN_INTERVAL_SEC:.0f}с)...\n"
        f"_(Распознано по картинкам: {ai_stats['ai_vision']}, по тексту: {ai_stats['ai_text']}, резерв: {ai_stats['fallback']}{err_note})_",
        force=True,
    )

    suffix = f"_by_{bot_username}"
    clean_base = re.sub(r"_by_[A-Za-z0-9_]+$", "", pack_name)
    ts_tag = str(int(time.time()))[-5:]
    max_base_len = 64 - len(suffix) - len(ts_tag) - 2
    new_short_name = f"{clean_base[:max_base_len]}_{ts_tag}{suffix}"
    new_title = sticker_set.title

    sticker_type = (
        "custom_emoji"
        if (pack_kind == "addemoji" or sticker_set.sticker_type == "custom_emoji")
        else "regular"
    )

    def make_input_sticker(it: Dict, force_upload: bool = False) -> InputSticker:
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

        emojis = assigned.get(it["idx"], random.choice(DIVERSE_FALLBACK_POOLS))[:2]
        if force_upload and it["raw_bytes"]:
            sticker_source = BufferedInputFile(it["raw_bytes"], filename=f"item_{it['idx']}.{ext}")
        else:
            sticker_source = st.file_id

        return InputSticker(
            sticker=sticker_source,
            format=fmt,
            emoji_list=emojis,
        )

    async def ensure_raw_bytes(it: Dict):
        if not it["raw_bytes"]:
            it["raw_bytes"] = await download_file_safe(bot, it["sticker"].file_id, dl_sem)

    first_item = items_data[0]
    try:
        try:
            await call_telegram_smart(
                lambda: bot.create_new_sticker_set(
                    user_id=user_id,
                    name=new_short_name,
                    title=new_title,
                    stickers=[make_input_sticker(first_item, force_upload=False)],
                    sticker_type=sticker_type,
                ),
                status=status,
                stage_text="создание набора",
                timeout_sec=35.0,
                max_flood_waits=1,
            )
        except TelegramBadRequest:
            await ensure_raw_bytes(first_item)
            await call_telegram_smart(
                lambda: bot.create_new_sticker_set(
                    user_id=user_id,
                    name=new_short_name,
                    title=new_title,
                    stickers=[make_input_sticker(first_item, force_upload=True)],
                    sticker_type=sticker_type,
                ),
                status=status,
                stage_text="создание набора (файлом)",
                timeout_sec=35.0,
                max_flood_waits=1,
            )
    except FloodAbort as fa:
        cooldown = max(fa.wait_sec + 60, 360)
        USER_COOLDOWN_UNTIL[user_id] = time.monotonic() + cooldown
        await status.update(
            f"⛔️ Лимит Telegram (`RetryAfter {fa.wait_sec}s`). Остановил попытки. Подожди **{cooldown // 60} мин.**",
            force=True,
        )
        return
    except Exception as e:
        await status.update(f"❌ Не удалось создать набор: `{e}`", force=True)
        return

    first_item["raw_bytes"] = b""
    added_total = 1
    link_prefix = "addemoji" if sticker_type == "custom_emoji" else "addstickers"
    final_url = f"https://t.me/{link_prefix}/{new_short_name}"

    if total > 1:
        await asyncio.sleep(ASSIGN_INTERVAL_SEC)

    for idx in range(1, total):
        it = items_data[idx]
        try:
            try:
                await call_telegram_smart(
                    lambda s=make_input_sticker(it, force_upload=False): bot.add_sticker_to_set(
                        user_id=user_id,
                        name=new_short_name,
                        sticker=s,
                    ),
                    status=status,
                    stage_text=f"добавление {idx + 1}/{total}",
                    timeout_sec=30.0,
                    max_flood_waits=2,
                )
            except TelegramBadRequest:
                await ensure_raw_bytes(it)
                await call_telegram_smart(
                    lambda s=make_input_sticker(it, force_upload=True): bot.add_sticker_to_set(
                        user_id=user_id,
                        name=new_short_name,
                        sticker=s,
                    ),
                    status=status,
                    stage_text=f"добавление {idx + 1}/{total} (файлом)",
                    timeout_sec=30.0,
                    max_flood_waits=2,
                )
            added_total += 1
        except FloodAbort as fa:
            cooldown = max(fa.wait_sec + 60, 360)
            USER_COOLDOWN_UNTIL[user_id] = time.monotonic() + cooldown
            await status.update(
                f"⚠️ Лимит Telegram ({added_total}/{total} шт.). Остановил сборку, чтобы не зацикливаться:\n"
                f"{final_url}\n\nПопробуй снова через **{cooldown // 60} мин.**",
                force=True,
            )
            return
        except TelegramBadRequest as e:
            logger.warning(f"Skip item #{idx + 1} due to BadRequest: {e}")
        except Exception as e:
            logger.error(f"Failed item #{idx + 1}: {e}")

        it["raw_bytes"] = b""
        if idx < total - 1:
            await asyncio.sleep(ASSIGN_INTERVAL_SEC)
        if (idx + 1) % 5 == 0 or (idx + 1) == total:
            await status.update(f"📦 Добавлено в набор: **{added_total} / {total}**...")
            gc.collect()

    await status.update(
        f"✅ Готово! Набор **«{new_title}»** ({added_total} шт.) собран:\n{final_url}\n"
        f"_(Vision: {ai_stats['ai_vision']} | Текст: {ai_stats['ai_text']} | Резерв: {ai_stats['fallback']}{err_note})_",
        force=True,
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
            await asyncio.sleep(300)


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")

    app = web.Application()
    app.router.add_get("/", handle_health)
    app.router.add_get("/health", handle_health)
    app.router.add_route("HEAD", "/", handle_health)
    app.router.add_route("HEAD", "/health", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    session = AiohttpSession(timeout=60)
    bot = Bot(token=BOT_TOKEN, session=session)
    await bot.delete_webhook(drop_pending_updates=True)
    asyncio.create_task(self_ping_loop())
    logger.info("Podbor4ik started successfully!")
    await dp.start_polling(bot, handle_signals=False)


if __name__ == "__main__":
    asyncio.run(main())
