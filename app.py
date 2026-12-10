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
import aiohttp
from PIL import Image, ImageDraw, ImageFont
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import BufferedInputFile, InputSticker
from aiogram.exceptions import TelegramRetryAfter, TelegramBadRequest, TelegramConflictError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388").strip() or "473133388")
SELF_URL = (
    os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    or os.environ.get("SELF_URL", "").strip()
    or "https://podbor4ik.onrender.com"
)

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GROQ_BASE = "https://api.groq.com/openai/v1"

# Strict allowlist of single-codepoint Unicode emojis reliably accepted by Telegram InputSticker
KEYCAP_DIGITS = {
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

SAFE_SINGLE_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠💩🤡👹👺👻👽👾🤖"
    "😺😸😹😻😼😽🙀😿😾🙈🙉🙊💋💌💘💝💖💗💓💞💕💟❣💔❤🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳💣💬💭💤"
    "👋🤚🖐✋🖖👌🤌🤏✌🤞🤟🤘🤙👈👉👆🖕👇☝👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍💅🤳💪🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🦟🦗🕷🕸🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🐘🦛🦏🐪🐫🦒🦘🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐓🦃🦚🦜🦢🦩🕊🐇🦝🦨🦡🦦🦥🐁🐀🐿🦔"
    "🐾🐉🐲🌵🎄🌲🌳🌴🌱🌿☘🍀🎍🎋🍃🍂🍁🍄🐚🌾💐🌷🌹🥀🌺🌸🌼🌻🌞🌝🌛🌜🌚🌕🌖🌗🌘🌑🌒🌓🌔🌙🌎🌍🌏🪐💫⭐🌟✨⚡☄💥🔥🌪🌈☀🌤⛅🌥☁🌦🌧⛈🌩🌨❄☃⛄🌬💨💧💦☔☂🌊🌫"
    "🍏🍎🍐🍊🍋🍌🍉🍇🍓🫐🍈🍒🍑🥭🍍🥥🥝🍅🍆🥑🥦🥬🥒🌶🫑🌽🥕🫒🧄🧅🥔🍠🥐🥯🍞🥖🥨🧀🥚🍳🧈🥞🧇🥓🥩🍗🍖🦴🌭🍔🍟🍕🫓🥪🥙🧆🌮🌯🫔🥗🥘🫕🥫🍝🍜🍲🍛🍣🍱🥟🦪🍤🍙🍚🍘🍥🥠🥮🍢🍡🍧🍨🍦🥧🧁🍰🎂🍮🍭🍬🍫🍿🍩🍪🌰🥜🍯🥛🍼🫖☕🍵🧃🥤🧋🍶🍺🍻🥂🍷🥃🍸🍹🧉🍾🧊🥄🍴🍽🥣🥡🥢🧂"
    "⚽🏀🏈⚾🥎🎾🏐🏉🥏🎱🪀🏓🏸🏒🏑🥍🏏🪃🥅⛳🪁🏹🎣🤿🥊🥋🎽🛹🛼🛷⛸🥌🎿⛷🏂🪂🏋🤼🤸⛹🤺🤾🏌🏇🧘🏄🏊🤽🚣🧗🚵🚴🏆🥇🥈🥉🏅🎖🏵🎗🎫🎟🎪🤹🎭🩰🎨🎬🎤🎧🎼🎹🥁🪘🎷🎺🎸🪕🎻🎲♟🎯🎳🎮🎰🧩"
    "🚗🚕🚙🚌🚎🏎🚓🚑🚒🚐🛻🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈🛫🛬🛩💺🛰🚀🛸🚁🛶⛵🚤🛥🛳⛴🚢⚓🪝⛽🚧🚦🚥🚏🗺🗿🗽🗼🏰🏯🏟🎡🎢🎠⛲⛱🏖🏝🏜🌋⛰🏔🗻🏕⛺🏠🏡🏘🏚🏗🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛⛪🕌🕍🛕🕋⛩🛤🛣🗾🎑🏞🌅🌄🌠🎇🎆🌇🌆🏙🌃🌌🌉🌁"
    "⌚📱📲💻⌨🖥🖨🖱🖲🕹🗜💽💾💿📀📼📷📸📹🎥📽🎞📞☎📟📠📺📻🎙🎚🎛🧭⏱⏲⏰🕰⌛⏳📡🔋🔌💡🔦🕯🪔🧯🛢💸💵💴💶💷🪙💰💳💎⚖🧰🪜🔧🔨⚒🛠⛏🪚🔩⚙🗜🧱⛓🧲🔫💣🧨🪓🔪🗡⚔🛡🚬⚰🪦⚱🏺🔮📿🧿💈⚗🔭🔬🕳🩹🩺💊💉🩸🧬🦠🧫🧪🌡🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🪣🧴🛎🔑🗝🚪🪑🛋🛏🛌🧸🪆🖼🛍🛒🎁🎈🎏🎀🎊🎉🎎🏮🎐🧧✉📩📨📧💌📥📤📦🏷🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒🗓📆📅🗑📇🗃🗳🗄📋📁📂🗂🗞📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇📐📏🧮📌📍✂🖊🖋✒🖌🖍📝✏🔍🔎🔏🔐🔒🔓"
    "♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶⏩⏭⏯◀⏪⏮🔼⏫🔽⏬⏸⏹⏺⏏🎦🔅🔆📶📳📴♀♂⚧✖➕➖➗♾‼⁉❓❔❕❗〰💱💲⚕♻⚜🔱📛🔰⭕✅☑✔❌❎➰➿〽✳✴❇©®™"
    "⬆↗➡↘⬇↙⬅↖↕↔↩↪⤴⤵🔃🔄🔙🔚🔛🔜🔝"
    "🔠🔡🔢🔣🔤🅰🆎🅱🆑🆒🆓🆔🆕🆖🅾🆗🅿🆘🆙🆚🈁🈂🈷🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗㊙🈺🈵"
    "🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼◻◾◽▪▫🔶🔷🔸🔹🔺🔻💠🔘🔲🔳🏁🚩🎌🏴🏳"
)

ARROW_MAP = {
    "up": "⬆",
    "down": "⬇",
    "left": "⬅",
    "right": "➡",
    "up_right": "↗",
    "down_right": "↘",
    "down_left": "↙",
    "up_left": "↖",
    "⬆": "⬆",
    "⬇": "⬇",
    "⬅": "⬅",
    "➡": "➡",
    "↗": "↗",
    "↘": "↘",
    "↙": "↙",
    "↖": "↖",
    "↑": "⬆",
    "↓": "⬇",
    "←": "⬅",
    "→": "➡",
}

def angle_to_arrow(deg: float) -> str:
    d = deg % 360
    if d >= 337.5 or d < 22.5:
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

def clean_telegram_emojis(raw_list, min_count=3, max_count=4, allow_single=False):
    result = []
    seen = set()
    for item in raw_list:
        if not item:
            continue
        s = str(item).strip()
        for digit, keycap in KEYCAP_DIGITS.items():
            if s.startswith(digit) and ("\u20e3" in s or len(s) <= 3):
                if keycap not in seen:
                    seen.add(keycap)
                    result.append(keycap)
                break
        for ch in s:
            if ch in ("\ufe0f", "\ufe0e", "\u200d", "\u20e3"):
                continue
            if ch in SAFE_SINGLE_EMOJIS and ch not in seen:
                seen.add(ch)
                result.append(ch)
            if len(result) >= max_count:
                break
        if len(result) >= max_count:
            break
    if allow_single and result:
        return [result[0]]
    return result[:max_count]

def extract_tgs_metadata(raw_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None, "is_tgs": False}
    try:
        if raw_bytes[:2] == b"\x1f\x8b":
            data = json.loads(gzip.decompress(raw_bytes).decode("utf-8", errors="ignore"))
            info["is_tgs"] = True
        elif raw_bytes[:1] == b"{":
            data = json.loads(raw_bytes.decode("utf-8", errors="ignore"))
            info["is_tgs"] = True
        else:
            return info

        def walk(obj):
            if isinstance(obj, dict):
                nm = obj.get("nm")
                if isinstance(nm, str) and nm.strip():
                    clean_nm = nm.strip()
                    if not re.match(r"^(Layer|Shape|Group|Trim|Fill|Stroke|Transform|Pre-comp|Null|Comp|Слой|Фигура|Обводка|Заливка)\s*\d*$", clean_nm, re.I):
                        info["names"].append(clean_nm)
                t_obj = obj.get("t")
                if isinstance(t_obj, dict) and isinstance(t_obj.get("d"), dict):
                    k_list = t_obj["d"].get("k")
                    if isinstance(k_list, list):
                        for kf in k_list:
                            if isinstance(kf, dict) and isinstance(kf.get("s"), dict):
                                txt = kf["s"].get("t")
                                if isinstance(txt, str) and txt.strip():
                                    info["texts"].append(txt.strip())
                ks = obj.get("ks")
                if isinstance(ks, dict) and isinstance(ks.get("r"), dict):
                    rk = ks["r"].get("k")
                    if isinstance(rk, (int, float)) and abs(rk) > 0.1:
                        info["rotation"] = float(rk)
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)

        walk(data)
    except Exception:
        pass
    info["texts"] = list(dict.fromkeys(info["texts"]))[:5]
    info["names"] = list(dict.fromkeys(info["names"]))[:8]
    return info

def render_preview_on_gray(raw_bytes: bytes) -> Image.Image | None:
    try:
        im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
        n_frames = getattr(im, "n_frames", 1)
        if n_frames > 1:
            im.seek(n_frames // 2)
            im = im.convert("RGBA")
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
        bg = Image.new("RGBA", im.size, (145, 145, 145, 255))
        composed = Image.alpha_composite(bg, im).convert("RGB")
        composed.thumbnail((176, 176), Image.Resampling.LANCZOS)
        square = Image.new("RGB", (180, 180), (145, 145, 145))
        ox = (180 - composed.width) // 2
        oy = (180 - composed.height) // 2
        square.paste(composed, (ox, oy))
        return square
    except Exception:
        return None

def detect_arrow_from_image(im: Image.Image) -> str | None:
    try:
        gray = im.convert("L")
        w, h = gray.size
        px = gray.load()
        xs, ys = [], []
        for y in range(h):
            for x in range(w):
                if abs(px[x, y] - 145) > 35:
                    xs.append(x)
                    ys.append(y)
        if len(xs) < 20:
            return None
        cx = sum(xs) / len(xs) - w / 2.0
        cy = sum(ys) / len(ys) - h / 2.0
        if math.hypot(cx, cy) < 3.0:
            return None
        deg = math.degrees(math.atan2(cy, cx))
        return angle_to_arrow(deg)
    except Exception:
        return None

def build_numbered_sheet(cards: list[tuple[int, Image.Image | None, str]]) -> str:
    cols = min(3, max(1, len(cards)))
    rows = math.ceil(len(cards) / cols)
    cell_w, cell_h = 216, 224
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (120, 120, 120))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    for i, (idx, img, hint) in enumerate(cards):
        r = i // cols
        c = i % cols
        x0 = c * cell_w
        y0 = r * cell_h
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(235, 235, 235), width=2)
        label = f"ITEM #{idx}"
        if hint:
            label += f" ({hint[:16]})"
        draw.text((x0 + 10, y0 + 8), label, fill=(255, 255, 255), font=font)
        if img is not None:
            canvas.paste(img, (x0 + 18, y0 + 32))
        else:
            draw.text((x0 + 40, y0 + 100), "NO_IMAGE", fill=(230, 230, 230), font=font)

    buf = io.BytesIO()
    canvas.save(buf, format="JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode("ascii")

def preclassify_item(orig_emoji: str, meta: dict, img: Image.Image | None) -> list[str] | None:
    texts = [t.strip() for t in meta.get("texts", []) if t.strip()]
    names = " ".join(meta.get("names", [])).lower()
    joined_text = "".join(texts).strip()

    # 1. Single digit 0-9
    if len(joined_text) == 1 and joined_text in KEYCAP_DIGITS:
        return [KEYCAP_DIGITS[joined_text]]
    for d in KEYCAP_DIGITS:
        if orig_emoji and orig_emoji.startswith(d) and ("\u20e3" in orig_emoji or len(orig_emoji) <= 3):
            return [KEYCAP_DIGITS[d]]
        if re.search(rf"(^|[^0-9]){d}([^0-9]|$)", names) and ("digit" in names or "num" in names or "цифр" in names):
            return [KEYCAP_DIGITS[d]]

    # 2. Single letter (Cyrillic or Latin)
    if len(joined_text) == 1 and joined_text.isalpha():
        return ["🔤"]
    if orig_emoji in ("🔤", "🔠", "🔡", "🅰", "🅰️", "🅱", "🅱️", "🆎", "🅾", "🅾️"):
        for d in KEYCAP_DIGITS:
            if d in texts:
                return [KEYCAP_DIGITS[d]]
        return ["🔤"]

    # 3. Punctuation
    if joined_text == "?":
        return ["❓"]
    if joined_text == "!":
        return ["❗"]

    # 4. Arrows
    is_arrow_hint = (
        orig_emoji in ("⬆", "⬆️", "⬇", "⬇️", "⬅", "⬅️", "➡", "➡️", "↗", "↗️", "↘", "↘️", "↙", "↙️", "↖", "↖️")
        or "arrow" in names
        or "стрел" in names
    )
    if is_arrow_hint:
        for k, v in ARROW_MAP.items():
            if k in names and len(k) > 1:
                return [v]
        if meta.get("rotation") is not None:
            return [angle_to_arrow(meta["rotation"])]
        if img is not None:
            arr = detect_arrow_from_image(img)
            if arr:
                return [arr]
        if orig_emoji:
            for ch in orig_emoji:
                if ch in ARROW_MAP:
                    return [ARROW_MAP[ch]]
        return ["➡"]

    return None

async def discover_groq_models(session: aiohttp.ClientSession) -> tuple[list[str], list[str]]:
    vision_preferred = [
        "qwen/qwen3.8-27b",
        "meta-models/muse-spark-open",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "meta-llama/llama-4-scout-17b-16e-instruct",
    ]
    text_preferred = [
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "openai/gpt-oss-120b",
        "qwen/qwen3-32b",
        "llama-3.1-8b-instant",
    ]
    if not GROQ_API_KEY:
        return [], []
    try:
        headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
        async with session.get(f"{GROQ_BASE}/models", headers=headers, timeout=12) as resp:
            if resp.status == 200:
                payload = await resp.json()
                active_ids = {m.get("id", "") for m in payload.get("data", []) if m.get("id")}
                v_models = [m for m in vision_preferred if m in active_ids]
                for mid in sorted(active_ids):
                    low = mid.lower()
                    if any(k in low for k in ("vision", "vl", "scout", "maverick", "qwen3.8", "muse-spark")) and mid not in v_models:
                        v_models.append(mid)
                t_models = [m for m in text_preferred if m in active_ids]
                for mid in sorted(active_ids):
                    low = mid.lower()
                    if not any(k in low for k in ("whisper", "guard", "orpheus", "tts")) and mid not in t_models:
                        t_models.append(mid)
                return (v_models or vision_preferred[:2]), (t_models or text_preferred)
    except Exception as e:
        logger.warning(f"Failed to list Groq models: {e}")
    return vision_preferred[:2], text_preferred

def parse_ai_json(raw_text: str, batch_items: list[dict]) -> dict[int, list[str]]:
    if not raw_text:
        return {}
    cleaned = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.S).strip()
    m = re.search(r"\{.*\}", cleaned, flags=re.S)
    if not m:
        return {}
    try:
        obj = json.loads(m.group(0))
    except Exception:
        return {}

    out = {}
    for it in batch_items:
        idx = it["idx"]
        entry = obj.get(str(idx))
        if isinstance(entry, dict):
            val = entry.get("emojis") or entry.get("emoji") or []
        elif isinstance(entry, str):
            val = list(entry)
        elif isinstance(entry, list):
            val = entry
        else:
            continue

        if isinstance(val, str):
            val = list(val)
        if not isinstance(val, list):
            continue

        joined = "".join(str(x) for x in val)
        keycap_found = None
        for d, kc in KEYCAP_DIGITS.items():
            if f"{d}\ufe0f\u20e3" in joined or f"{d}\u20e3" in joined:
                keycap_found = kc
                break
        if keycap_found:
            out[idx] = [keycap_found]
            continue

        emojis = clean_telegram_emojis(val, min_count=3, max_count=4, allow_single=False)
        if len(emojis) == 1 and emojis[0] in ("🔤", "❓", "❗", "⬆", "⬇", "⬅", "➡", "↗", "↘", "↙", "↖"):
            out[idx] = emojis
        elif len(emojis) >= 2:
            out[idx] = emojis[:4]
    return out

async def call_groq_with_backoff(
    session: aiohttp.ClientSession,
    model_id: str,
    messages: list[dict],
    max_tokens: int = 900,
) -> tuple[str | None, bool]:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_id,
        "temperature": 0.15,
        "max_tokens": max_tokens,
        "messages": messages,
    }
    for attempt in range(4):
        try:
            async with session.post(f"{GROQ_BASE}/chat/completions", headers=headers, json=payload, timeout=35) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    return content, False
                err_text = await resp.text()
                if resp.status == 429:
                    retry_after = resp.headers.get("Retry-After")
                    if retry_after and retry_after.replace(".", "", 1).isdigit():
                        wait_s = float(retry_after) + 1.0
                    else:
                        m = re.search(r"try again in ([0-9.]+)s", err_text, re.I)
                        wait_s = (float(m.group(1)) + 1.0) if m else (3.0 * (attempt + 1))
                    wait_s = min(wait_s, 35.0)
                    logger.warning(f"Groq 429 on {model_id}, waiting {wait_s:.1f}s...")
                    await asyncio.sleep(wait_s)
                    continue
                if resp.status == 400 and any(k in err_text.lower() for k in ("image", "vision", "multimodal", "content", "model_not_found", "decommissioned")):
                    return None, True
                logger.warning(f"Groq HTTP {resp.status} on {model_id}: {err_text[:180]}")
                return None, False
        except asyncio.TimeoutError:
            await asyncio.sleep(2.0 * (attempt + 1))
        except Exception as e:
            logger.warning(f"Groq request error on {model_id}: {e}")
            await asyncio.sleep(1.5)
    return None, False

async def query_groq_batch(
    session: aiohttp.ClientSession,
    batch_items: list[dict],
    pack_title: str,
    vision_models: list[str],
    text_models: list[str],
) -> dict[int, list[str]]:
    has_images = any(it["img"] is not None for it in batch_items)
    cards = [(it["idx"], it["img"], it["hint"]) for it in batch_items]
    sheet_b64 = build_numbered_sheet(cards) if has_images else ""

    lines = []
    for it in batch_items:
        desc = f"ITEM #{it['idx']}"
        if it["hint"]:
            desc += f" | metadata: {it['hint']}"
        if it["orig_emoji"]:
            desc += f" | original_tag: {it['orig_emoji']}"
        lines.append(desc)
    items_block = "\n".join(lines)

    vision_prompt = (
        f"You are an expert visual tagger for Telegram stickers and custom emojis. Pack theme: '{pack_title}'.\n"
        f"Examine each cell labeled ITEM #1 through ITEM #{len(batch_items)} in the attached grid image.\n"
        "Step 1: Look closely at what is drawn in each cell (object, character, emotion, gesture, animal, symbol, food, text badge, action).\n"
        "Step 2: Output 3 to 4 DISTINCT standard Unicode emojis that strictly match the visual meaning:\n"
        "- Single letter (A-Z or А-Я) -> ONLY [\"🔤\"]\n"
        "- Single digit (0-9) -> ONLY exact keycap digit (e.g. [\"5️⃣\"])\n"
        "- Arrow -> ONLY exact arrow direction (\"⬆\", \"⬇\", \"⬅\", \"➡\", \"↗\", \"↘\", \"↙\", \"↖\")\n"
        "- All other items -> 3 to 4 distinct Unicode emojis describing the exact subject and emotion. Do NOT use generic sparkles/stars unless stars are actually drawn.\n\n"
        f"Items:\n{items_block}\n\n"
        'Return ONLY valid JSON: {"1": {"what": "short visual description", "emojis": ["❤", "💖", "💕"]}, "2": {"what": "...", "emojis": [...]}}. No markdown, no extra text.'
    )

    if GROQ_API_KEY and has_images and vision_models:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": vision_prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{sheet_b64}"},
                    },
                ],
            }
        ]
        for v_model in list(vision_models):
            content, unsupported = await call_groq_with_backoff(session, v_model, messages, max_tokens=900)
            if unsupported and v_model in vision_models:
                vision_models.remove(v_model)
                continue
            if content:
                parsed = parse_ai_json(content, batch_items)
                if len(parsed) >= max(1, len(batch_items) // 2):
                    logger.info(f"Groq Vision ({v_model}) matched {len(parsed)}/{len(batch_items)}")
                    return parsed

    if GROQ_API_KEY and text_models:
        text_prompt = (
            f"You are tagging Telegram stickers/emojis from pack '{pack_title}'.\n"
            "Based on each item's metadata (layer names, text inside sticker, original tag) and pack theme, assign standard Unicode emojis:\n"
            "- Single letter -> [\"🔤\"]\n"
            "- Single digit 0-9 -> exact keycap digit\n"
            "- Arrow -> exact direction\n"
            "- All other items -> 3 to 4 distinct relevant Unicode emojis matching the exact meaning.\n\n"
            f"Items:\n{items_block}\n\n"
            'Return ONLY valid JSON: {"1": {"what": "meaning", "emojis": ["🏠", "🏡", "🔑"]}}.'
        )
        messages = [{"role": "user", "content": text_prompt}]
        for t_model in list(text_models):
            content, _ = await call_groq_with_backoff(session, t_model, messages, max_tokens=800)
            if content:
                parsed = parse_ai_json(content, batch_items)
                if parsed:
                    logger.info(f"Groq Text ({t_model}) matched {len(parsed)}/{len(batch_items)}")
                    return parsed

    return {}

def smart_semantic_backup(orig_emoji: str, hint: str, seed: int) -> list[str]:
    h = f"{orig_emoji} {hint}".lower()
    pools = [
        (("heart", "love", "серд", "❤", "💕", "💖", "💗", "💓", "💘", "💙", "🖤", "🤍"), ["❤", "💖", "💕", "💗"]),
        (("house", "home", "дом", "🏠", "🏡"), ["🏠", "🏡", "🏘", "🔑"]),
        (("butterfly", "бабоч", "🦋"), ["🦋", "🌸", "🌿", "🌺"]),
        (("spider", "паук", "🕷"), ["🕷", "🕸", "🖤", "⚠"]),
        (("camera", "photo", "камер", "фото", "📷", "📸"), ["📷", "📸", "🎬", "🖼"]),
        (("wallet", "money", "dollar", "cash", "sold", "кошел", "деньг", "доллар", "$", "💰", "💵", "💳"), ["💰", "💵", "💳", "💲"]),
        (("rocket", "plane", "fly", "ракет", "самол", "🚀", "✈"), ["🚀", "✈", "🛫", "🌍"]),
        (("bell", "ring", "колокол", "уведом", "🔔"), ["🔔", "📢", "⏰", "📩"]),
        (("check", "ok", "yes", "done", "галоч", "✅", "✔", "☑"), ["✅", "✔", "👍", "💯"]),
        (("vpn", "lock", "shield", "sec", "замок", "безопас", "🔒", "🛡"), ["🔒", "🛡", "🔑", "🌐"]),
        (("404", "error", "exit", "warn", "ошиб", "выход", "🚫", "⚠"), ["⚠", "🚫", "❗", "🔍"]),
        (("pro", "star", "award", "medal", "звезд", "наград", "⭐", "🏆", "🥇"), ["⭐", "🏆", "👑", "🥇"]),
        (("fire", "hot", "огон", "плам", "🔥"), ["🔥", "💥", "🌡", "⚡"]),
        (("phone", "call", "телеф", "звон", "📞", "📱"), ["📞", "📱", "💬", "🔔"]),
        (("chat", "msg", "сообщ", "чат", "💬"), ["💬", "💭", "📩", "🗨"]),
        (("cat", "кот", "🐱", "😺"), ["🐱", "😺", "🐾", "🐟"]),
        (("dog", "собак", "пес", "🐶", "🐕"), ["🐶", "🐕", "🦴", "🐾"]),
        (("laugh", "lol", "смех", "хах", "😂", "🤣"), ["😂", "🤣", "😆", "😄"]),
        (("sad", "cry", "груст", "плач", "😢", "😭"), ["😢", "😭", "💔", "😔"]),
        (("angry", "mad", "злой", "бес", "😡", "🤬"), ["😡", "🤬", "💢", "😤"]),
    ]
    for keys, emojis in pools:
        if any(k in h for k in keys):
            return emojis
    cleaned_orig = clean_telegram_emojis([orig_emoji], min_count=1, max_count=1, allow_single=True)
    if cleaned_orig:
        return cleaned_orig
    fallback_singles = ["👍", "🔥", "❤", "😂", "🎉", "💡", "👀", "🙌"]
    return [fallback_singles[seed % len(fallback_singles)]]

def extract_pack_name(text: str) -> str | None:
    if not text:
        return None
    m = re.search(r"t\.me/(?:addemoji|addstickers)/([A-Za-z0-9_]+)", text)
    if m:
        return m.group(1)
    token = text.strip().split()[0]
    if re.match(r"^[A-Za-z][A-Za-z0-9_]{2,63}$", token):
        return token
    return None

async def safe_edit_status(msg: types.Message, text: str):
    try:
        await msg.edit_text(text)
    except TelegramRetryAfter as e:
        await asyncio.sleep(e.retry_after + 0.5)
    except Exception:
        pass

async def tg_api_with_flood_guard(
    coro_factory,
    status_msg: types.Message | None = None,
    stage_label: str = "операция Telegram",
    base_delay: float = 0.2,
):
    """Executes a Telegram Bot API call with visible FloodWait countdown in chat."""
    for attempt in range(8):
        try:
            res = await coro_factory()
            if base_delay > 0:
                await asyncio.sleep(base_delay)
            return res
        except TelegramRetryAfter as e:
            wait_sec = int(math.ceil(float(e.retry_after))) + 2
            logger.warning(f"Telegram FloodWait ({stage_label}): sleeping {wait_sec}s")
            if status_msg is not None:
                await safe_edit_status(
                    status_msg,
                    f"⏳ Telegram попросил паузу {wait_sec} сек. ({stage_label}).\nЖду автоматически и продолжаю..."
                )
            await asyncio.sleep(wait_sec)
        except Exception as e:
            err_str = str(e)
            m = re.search(r"Retry after (\d+)", err_str, re.I)
            if m or "Too Many Requests" in err_str or "429" in err_str:
                wait_sec = (int(m.group(1)) + 2) if m else (5 * (attempt + 1))
                logger.warning(f"Telegram 429 ({stage_label}): sleeping {wait_sec}s")
                if status_msg is not None:
                    await safe_edit_status(
                        status_msg,
                        f"⏳ Telegram попросил паузу {wait_sec} сек. ({stage_label}).\nЖду автоматически и продолжаю..."
                    )
                await asyncio.sleep(wait_sec)
            else:
                raise
    raise RuntimeError("Превышено число попыток из-за лимитов Telegram API.")

PACK_PROCESSING_LOCK = asyncio.Lock()

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    if message.from_user.id != ALLOWED_USER_ID:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришли ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "• Если набор уже создан этим ботом (`_by_...`), я обновлю эмодзи прямо в нём за несколько секунд без лимитов.\n"
        "• Если набор сторонний, я один раз перенесу его в бота пачкой и расставлю точные эмодзи через Groq AI."
    )

@dp.message(F.text)
async def handle_pack(message: types.Message):
    if message.from_user.id != ALLOWED_USER_ID:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return

    pack_name = extract_pack_name(message.text)
    if not pack_name:
        await message.answer("Пришли корректную ссылку вида https://t.me/addemoji/...")
        return

    if PACK_PROCESSING_LOCK.locked():
        status_msg = await message.answer(f"🕒 Набор `{pack_name}` добавлен в очередь и начнётся сразу после текущего...")
    else:
        status_msg = await message.answer("⏳ Загружаю набор и подготавливаю превью элементов...")

    async with PACK_PROCESSING_LOCK:
        await process_single_pack(message, status_msg, pack_name)

async def process_single_pack(message: types.Message, status_msg: types.Message, pack_name: str):
    await safe_edit_status(status_msg, f"⏳ Загружаю набор `{pack_name}` и проверяю права доступа...")
    try:
        sticker_set = await bot.get_sticker_set(pack_name)
    except Exception as e:
        await safe_edit_status(status_msg, f"❌ Не удалось получить набор: {e}")
        return

    stickers = sticker_set.stickers
    total = len(stickers)
    if total == 0:
        await safe_edit_status(status_msg, "❌ Набор пуст.")
        return

    me = await bot.get_me()
    bot_suffix = f"_by_{me.username}".lower()
    is_owned_by_bot = pack_name.lower().endswith(bot_suffix)

    clean_title = re.sub(r"\s*\(AI\)\s*", " ", sticker_set.title, flags=re.I).strip()
    if not clean_title:
        clean_title = sticker_set.title

    items_data = []
    for i, st in enumerate(stickers):
        raw_bytes = b""
        thumb_bytes = b""

        if st.thumbnail:
            try:
                tbuf = io.BytesIO()
                await bot.download(st.thumbnail.file_id, destination=tbuf)
                thumb_bytes = tbuf.getvalue()
            except Exception:
                pass

        need_full_file = (not is_owned_by_bot) or (thumb_bytes == b"") or st.is_animated
        if need_full_file:
            try:
                buf = io.BytesIO()
                await bot.download(st.file_id, destination=buf)
                raw_bytes = buf.getvalue()
            except TelegramRetryAfter as e:
                await asyncio.sleep(e.retry_after + 1.0)
                try:
                    buf = io.BytesIO()
                    await bot.download(st.file_id, destination=buf)
                    raw_bytes = buf.getvalue()
                except Exception:
                    pass
            except Exception:
                pass

        if (i + 1) % 20 == 0:
            await asyncio.sleep(0.4)

        meta = extract_tgs_metadata(raw_bytes) if raw_bytes else {"texts": [], "names": [], "rotation": None, "is_tgs": False}
        img = render_preview_on_gray(thumb_bytes) if thumb_bytes else None
        if img is None and not meta.get("is_tgs") and raw_bytes:
            img = render_preview_on_gray(raw_bytes)

        hint_parts = []
        if meta["texts"]:
            hint_parts.append("text:" + "/".join(meta["texts"]))
        if meta["names"]:
            hint_parts.append("layer:" + ",".join(meta["names"][:3]))
        if meta["rotation"] is not None:
            hint_parts.append(f"rot:{int(meta['rotation'])}")
        hint = " ".join(hint_parts)

        orig_emoji = st.emoji or ""
        preset = preclassify_item(orig_emoji, meta, img)

        items_data.append({
            "global_idx": i,
            "sticker": st,
            "raw_bytes": raw_bytes,
            "orig_emoji": orig_emoji,
            "hint": hint,
            "img": img,
            "assigned": preset,
        })

    unresolved = [it for it in items_data if it["assigned"] is None]
    if unresolved:
        async with aiohttp.ClientSession() as session:
            vision_models, text_models = await discover_groq_models(session)
            batch_size = 6
            last_status_ts = 0.0
            for start in range(0, len(unresolved), batch_size):
                chunk = unresolved[start : start + batch_size]
                now = time.monotonic()
                if now - last_status_ts >= 4.0:
                    last_status_ts = now
                    await safe_edit_status(
                        status_msg,
                        f"🧠 Groq распознаёт по смыслу: {min(start + batch_size, len(unresolved))} из {len(unresolved)}..."
                    )

                batch_payload = []
                for local_i, it in enumerate(chunk, start=1):
                    batch_payload.append({
                        "idx": local_i,
                        "orig_emoji": it["orig_emoji"],
                        "hint": it["hint"],
                        "img": it["img"],
                    })

                ai_res = await query_groq_batch(
                    session,
                    batch_payload,
                    clean_title,
                    vision_models,
                    text_models,
                )
                for local_i, it in enumerate(chunk, start=1):
                    if local_i in ai_res and ai_res[local_i]:
                        it["assigned"] = ai_res[local_i]
                    else:
                        it["assigned"] = smart_semantic_backup(it["orig_emoji"], it["hint"], it["global_idx"])

                if start + batch_size < len(unresolved):
                    await asyncio.sleep(1.8)

    prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"

    # MODE A: Fast in-place update via setStickerEmojiList
    if is_owned_by_bot:
        await safe_edit_status(status_msg, f"⚡ Обновляю эмодзи прямо в существующем наборе ({total} шт.)...")
        updated_count = 0
        last_progress_ts = time.monotonic()
        try:
            for idx, it in enumerate(items_data):
                st = it["sticker"]
                emojis = it["assigned"] or ["👍"]
                await tg_api_with_flood_guard(
                    lambda fid=st.file_id, em=emojis: bot.set_sticker_emoji_list(
                        sticker=fid,
                        emoji_list=em,
                    ),
                    status_msg=status_msg,
                    stage_label="обновление эмодзи",
                    base_delay=0.18,
                )
                updated_count += 1
                now = time.monotonic()
                if now - last_progress_ts >= 5.0:
                    last_progress_ts = now
                    await safe_edit_status(
                        status_msg,
                        f"⚡ Обновлено эмодзи: {updated_count} из {total}..."
                    )

            await safe_edit_status(
                status_msg,
                f"✅ Готово! Эмодзи обновлены прямо в наборе «{clean_title}» ({updated_count} шт.):\n"
                f"https://t.me/{prefix}/{pack_name}"
            )
            return
        except TelegramBadRequest as e:
            logger.warning(f"In-place update failed ({e.message}), falling back to creating a managed copy...")

    # MODE B: Pack belongs to @Stickers or another bot -> create a managed copy once
    await safe_edit_status(
        status_msg,
        f"📦 Набор создан не этим ботом ({pack_name}). Создаю управляемую копию ({total} шт.)..."
    )

    new_short_name = f"pack_{int(time.time())}_by_{me.username}"
    input_stickers = []
    for it in items_data:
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

        emojis = it["assigned"] or ["👍"]
        file_obj = BufferedInputFile(it["raw_bytes"], filename=f"st_{it['global_idx']}.{ext}")
        input_stickers.append(
            InputSticker(
                sticker=file_obj,
                emoji_list=emojis,
                format=fmt,
            )
        )

    try:
        first_batch = input_stickers[:50]
        await tg_api_with_flood_guard(
            lambda: bot.create_new_sticker_set(
                user_id=message.from_user.id,
                name=new_short_name,
                title=clean_title,
                stickers=first_batch,
                sticker_type=sticker_set.sticker_type,
            ),
            status_msg=status_msg,
            stage_label="создание основы набора",
            base_delay=1.5,
        )

        last_progress_ts = time.monotonic()
        for idx in range(50, len(input_stickers)):
            sticker_item = input_stickers[idx]
            await tg_api_with_flood_guard(
                lambda s=sticker_item: bot.add_sticker_to_set(
                    user_id=message.from_user.id,
                    name=new_short_name,
                    sticker=s,
                ),
                status_msg=status_msg,
                stage_label=f"добавление {idx + 1}/{total}",
                base_delay=1.1,
            )
            now = time.monotonic()
            if now - last_progress_ts >= 5.5:
                last_progress_ts = now
                await safe_edit_status(
                    status_msg,
                    f"📤 Добавляю остаток стикеров: {idx + 1} из {total}..."
                )

        await safe_edit_status(
            status_msg,
            f"✅ Готово! Создана копия «{clean_title}» ({total} шт.):\n"
            f"https://t.me/{prefix}/{new_short_name}\n\n"
            f"💡 В дальнейшем при отправке ссылки на этот набор бот будет обновлять в нём эмодзи мгновенно без создания дубликатов."
        )
        await asyncio.sleep(2.0)
    except TelegramBadRequest as e:
        await safe_edit_status(status_msg, f"❌ Ошибка Telegram: {e.message}")
    except Exception as e:
        await safe_edit_status(status_msg, f"❌ Не удалось создать набор в Telegram: {e}")

async def self_ping_loop():
    """Фоновое пробуждение: пингует внешний URL Render каждые 7 минут, чтобы контейнер не уходил в сон."""
    await asyncio.sleep(20)
    timeout = aiohttp.ClientTimeout(total=15)
    headers = {"User-Agent": "RenderKeepAlive/1.0"}
    while True:
        target_url = (
            os.environ.get("RENDER_EXTERNAL_URL", "").strip()
            or os.environ.get("SELF_URL", "").strip()
            or SELF_URL
        )
        if target_url:
            try:
                async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
                    async with session.get(target_url) as resp:
                        await resp.read()
                        logger.info(f"[KeepAlive] Ping {target_url} -> {resp.status}")
            except Exception as e:
                logger.warning(f"[KeepAlive] Ping error ({target_url}): {e}")
        await asyncio.sleep(420)  # 7 минут (меньше 15-минутного таймера сна Render)

async def start_web_server():
    from aiohttp import web
    async def handle_root(request):
        return web.Response(text="Podbor4ik is running!")
    app = web.Application()
    app.router.add_get("/", handle_root)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def main():
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)

    # Устойчивый цикл поллинга с паузой при конфликте контейнеров HTTP 409 при деплое на Render
    while True:
        try:
            await dp.start_polling(bot, handle_signals=False)
            break
        except TelegramConflictError:
            logger.warning("[Polling] Обнаружен второй экземпляр бота (HTTP 409). Жду 10 сек...")
            await asyncio.sleep(10)
        except Exception as e:
            logger.error(f"[Polling] Ошибка поллинга: {e}. Перезапуск через 5 сек...")
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
