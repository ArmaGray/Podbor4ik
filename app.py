import asyncio
import base64
import gzip
import json
import logging
import os
import re
import time
from io import BytesIO
from PIL import Image
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY", "").strip()
    or os.environ.get("OPENROUTER_API_KEY", "").strip()
)
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
SERVICE_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

if not BOT_TOKEN:
    raise RuntimeError("Не задана переменная BOT_TOKEN в настройках Render!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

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

ARROW_DIRS = {
    "up": "⬆",
    "down": "⬇",
    "left": "⬅",
    "right": "➡",
}

SAFE_BASE_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬😮‍💨🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠💩🤡👹👺👻👽👾🤖"
    "👋🤚🖐✋🖖👌🤌🤏✌🤞🤟🤘🤙👈👉👆🖕👇☝👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐻‍❄🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🪱🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷🕸🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🪶🐓🦃🦤🦚🦜🦢🦩🕊🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿🦔"
    "💐🌸💮🏵🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘🍀🍁🍂🍃🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶🫑🥒🥬🥦🧄🧅🍄🥜🫘🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "🌍🌎🌏🌐🗺🧭🏔⛰🌋🗻🏕🏖🏜🏝🏞🏟🏛🏗🧱🪨🪵🛖🏘🏚🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩🕋⛲⛺🌁🌃🏙🌄🌅🌆🌇🌉♨🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎🏍🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣🛤🛢⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳⛴🛥🚢✈🛩🛫🛬🪂💺🚁🚟🚠🚡🛰🚀🛸"
    "⌚📱📲💻⌨🖥🖨🖱🖲🕹🗜💽💾💿📀📼📷📸📹🎥📽🎞📞☎📟📠📺📻🎙🎚🎛🧭⏱⏲⏰🕰⌛⏳📡🔋🔌💡🔦🕯🪔🧯🛢💸💵💴💶💷🪙💰💳💎⚖🧰🪜🔧🔨⚒🛠⛏🪚🔩⚙🗜🦯🔗⛓🪝🧲🪜⚗🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏🛋🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰🪦⚱🗿🪧"
    "❤🧡💛💚💙💜🤎🖤🤍💔❣💕💞💓💗💖💘💝💟☮✝☪🕉☸✡🔯🕎☯☦🛐⛎♈♉♊♋♌♍♎♏♐♑♒♓🆔⚛🉑☢☣📴📳🈶🈚🈸🈺🈷✴🆚💮🉐㊙㊗🈴🈵🈹🈲🅰🅱🆎🆑🅾🆘❌⭕🛑⛔📛🚫💯💢♨🚷🚯🚳🚱🔞📵🚭❗❕❓❔‼⁉🔅🔆〽⚠🚸🔱⚜🔰♻✅🈯💹❇✳❎🌐💠Ⓜ🌀💤🏧🚾♿🅿🈳🈂🛂🛃🛄🛅🚹🚺🚼🚻🚮🎦📶🈁🔣ℹ🔤🔡🔠🆖🆗🆙🆒🆕🆓🔢▶⏸⏯⏹⏺⏏🎦🔅🔆📶📳📴♾💱💲⚕♻⚜🔱📛🔰⭕✅☑✔✖❌❎➕➖➗➰➿〽✳✴❇‼⁉❓❔❕❗©®™🔟"
    "🔴🟠🟡🟢🔵🟣⚫⚪🟤🔺🔻🔸🔹🔶🔷🔳🔲▪▫◾◽◼◻🟥🟧🟨🟩🟦🟪⬛⬜🟫🔈🔉🔊🔇📣📢🔔🔕🎼🎵🎶💹"
)

def sanitize_single_emoji(raw: str) -> str:
    if not raw:
        return ""
    s = raw.strip()
    if s in DIGIT_KEYCAPS.values() or s == "🔟":
        return s
    if s in ARROW_DIRS.values():
        return s
    s_clean = s.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u20e3", "")
    if s_clean in SAFE_BASE_EMOJIS:
        return s_clean
    for ch in s_clean:
        if ch in SAFE_BASE_EMOJIS:
            return ch
    return ""

def sanitize_emoji_list(candidates: list[str], fallback: str = "✨") -> list[str]:
    result = []
    seen = set()
    for item in candidates:
        clean = sanitize_single_emoji(item)
        if clean and clean not in seen:
            seen.add(clean)
            result.append(clean)
    if not result:
        fb = sanitize_single_emoji(fallback) or "✨"
        result.append(fb)
    return result

def extract_tgs_metadata(tgs_bytes: bytes) -> dict:
    info = {
        "texts": [],
        "names": [],
        "rotations": [],
    }
    try:
        raw_json = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw_json)
    except Exception:
        return info

    def walk(obj):
        if isinstance(obj, dict):
            if "t" in obj and isinstance(obj["t"], dict):
                d = obj["t"].get("d", {})
                if isinstance(d, dict) and isinstance(d.get("k"), list):
                    for kf in d["k"]:
                        if isinstance(kf, dict) and isinstance(kf.get("s"), dict):
                            txt = str(kf["s"].get("t", "")).strip()
                            if txt and txt not in info["texts"]:
                                info["texts"].append(txt)
            nm = obj.get("nm")
            if isinstance(nm, str) and nm.strip():
                clean_nm = nm.strip()
                if len(clean_nm) <= 40 and clean_nm not in info["names"]:
                    info["names"].append(clean_nm)
            ks = obj.get("ks")
            if isinstance(ks, dict) and isinstance(ks.get("r"), dict):
                rk = ks["r"].get("k")
                if isinstance(rk, (int, float)):
                    info["rotations"].append(float(rk))
                elif isinstance(rk, list) and rk and isinstance(rk[0], dict):
                    sv = rk[0].get("s")
                    if isinstance(sv, list) and sv and isinstance(sv[0], (int, float)):
                        info["rotations"].append(float(sv[0]))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)

    walk(data)
    return info

def detect_arrow_direction_from_image(img: Image.Image) -> str:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    pixels = rgba.load()
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            if pixels[x, y][3] > 60:
                xs.append(x)
                ys.append(y)
    if len(xs) < 10:
        return ""
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    bw = max_x - min_x + 1
    bh = max_y - min_y + 1
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    mid_x = (min_x + max_x) / 2.0
    mid_y = (min_y + max_y) / 2.0
    if bw >= bh * 1.15:
        return "right" if cx > mid_x else "left"
    if bh >= bw * 1.15:
        return "down" if cy > mid_y else "up"
    return ""

def classify_deterministic(source_emojis: list[str], tgs_meta: dict, thumb_img: Image.Image | None) -> list[str] | None:
    joined_src = "".join(source_emojis)
    texts = [t.strip() for t in tgs_meta.get("texts", []) if t.strip()]
    names_low = " ".join(tgs_meta.get("names", [])).lower()

    if len(texts) == 1:
        t = texts[0]
        if t == "10":
            return ["🔟"]
        if t in DIGIT_KEYCAPS:
            return [DIGIT_KEYCAPS[t]]
        if len(t) == 1 and t.isalpha():
            return ["🔤"]
        if t in ("?", "??"):
            return ["❓"]
        if t in ("!", "!!"):
            return ["❗"]

    for d, keycap in DIGIT_KEYCAPS.items():
        if f"{d}\ufe0f\u20e3" in joined_src or f"{d}\u20e3" in joined_src:
            return [keycap]
    if "🔟" in joined_src:
        return ["🔟"]

    for k, v in [("0️⃣", "0"), ("1️⃣", "1"), ("2️⃣", "2"), ("3️⃣", "3"), ("4️⃣", "4"),
                 ("5️⃣", "5"), ("6️⃣", "6"), ("7️⃣", "7"), ("8️⃣", "8"), ("9️⃣", "9")]:
        if k in joined_src:
            return [DIGIT_KEYCAPS[v]]

    m_digit = re.search(r"(?:^|[^a-z0-9])(?:digit|num|number)[_\-\s]*([0-9])(?:[^0-9]|$)", names_low)
    if m_digit:
        return [DIGIT_KEYCAPS[m_digit.group(1)]]

    if any(ch in joined_src for ch in ["🔤", "🔠", "🔡", "🅰", "🅱", "🆎", "🅾"]):
        if not any(d in names_low for d in ["digit", "number", "arrow", "heart", "star"]):
            return ["🔤"]

    if "❓" in joined_src or "❔" in joined_src:
        return ["❓"]
    if "❗" in joined_src or "❕" in joined_src:
        return ["❗"]

    is_arrow = any(a in joined_src for a in ["⬆", "⬇", "⬅", "➡", "↗", "↘", "↙", "↖", "🔼", "🔽", "◀", "▶"]) or "arrow" in names_low
    if is_arrow:
        if "up" in names_low or "⬆" in joined_src or "🔼" in joined_src:
            return ["⬆"]
        if "down" in names_low or "⬇" in joined_src or "🔽" in joined_src:
            return ["⬇"]
        if "left" in names_low or "⬅" in joined_src or "◀" in joined_src:
            return ["⬅"]
        if "right" in names_low or "➡" in joined_src or "▶" in joined_src:
            return ["➡"]
        rots = tgs_meta.get("rotations", [])
        if rots:
            deg = int(round(rots[0])) % 360
            if 45 <= deg < 135:
                return ["⬇"]
            if 135 <= deg < 225:
                return ["⬅"]
            if 225 <= deg < 315:
                return ["⬆"]
            return ["➡"]
        if thumb_img is not None:
            d = detect_arrow_direction_from_image(thumb_img)
            if d in ARROW_DIRS:
                return [ARROW_DIRS[d]]
        return ["➡"]

    return None

def build_gray_preview_bytes(raw_bytes: bytes) -> tuple[bytes | None, Image.Image | None]:
    try:
        im = Image.open(BytesIO(raw_bytes)).convert("RGBA")
        bg = Image.new("RGBA", im.size, (160, 160, 160, 255))
        merged = Image.alpha_composite(bg, im).convert("RGB")
        merged.thumbnail((160, 160))
        out = BytesIO()
        merged.save(out, format="JPEG", quality=85)
        return out.getvalue(), im
    except Exception:
        return None, None

def build_grid_jpeg(images_jpeg: list[bytes]) -> bytes:
    cols = 3
    rows = (len(images_jpeg) + cols - 1) // cols
    cell_w, cell_h = 180, 180
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (140, 140, 140))
    for idx, jb in enumerate(images_jpeg):
        tile = Image.open(BytesIO(jb)).convert("RGB")
        tile.thumbnail((156, 156))
        r = idx // cols
        c = idx % cols
        x = c * cell_w + (cell_w - tile.width) // 2
        y = r * cell_h + (cell_h - tile.height) // 2
        canvas.paste(tile, (x, y))
    out = BytesIO()
    canvas.save(out, format="JPEG", quality=88)
    return out.getvalue()

async def fetch_groq_models(session: ClientSession) -> list[str]:
    if not GROQ_API_KEY:
        return []
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                return []
            data = await resp.json()
            ids = [m["id"] for m in data.get("data", []) if "id" in m]
            blocked = ("whisper", "guard", "safeguard", "orpheus", "tts", "embed")
            return [m for m in ids if not any(b in m.lower() for b in blocked)]
    except Exception:
        return []

def pick_best_models(available: list[str]) -> tuple[list[str], list[str]]:
    vision_prefs = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "qwen/qwen3.8-27b",
        "qwen/qwen2.5-vl-32b-instruct",
    ]
    text_prefs = [
        "qwen/qwen3.8-27b",
        "llama-3.3-70b-versatile",
        "openai/gpt-oss-120b",
        "llama-3.1-8b-instant",
    ]
    vision_models = [m for m in vision_prefs if m in available]
    for m in available:
        if any(k in m.lower() for k in ("vision", "vl", "scout", "maverick", "qwen3.8")) and m not in vision_models:
            vision_models.append(m)
    text_models = [m for m in text_prefs if m in available]
    for m in available:
        if m not in text_models:
            text_models.append(m)
    return vision_models, text_models

def fallback_icon_emojis(hint: str, idx: int) -> list[str]:
    h = hint.lower()
    if any(k in h for k in ("heart", "love", "❤", "💖", "💕", "🤍", "🖤")):
        return sanitize_emoji_list(["❤", "💖", "💕", "🤍"])
    if any(k in h for k in ("dollar", "money", "sold", "wallet", "cash", "💲", "💰", "💵")):
        return sanitize_emoji_list(["💰", "💵", "💸", "💳"])
    if any(k in h for k in ("check", "ok", "yes", "done", "✅", "✔")):
        return sanitize_emoji_list(["✅", "👍", "🆗", "🎯"])
    if any(k in h for k in ("fire", "hot", "flame", "🔥")):
        return sanitize_emoji_list(["🔥", "💥", "⚡", "✨"])
    if any(k in h for k in ("rocket", "plane", "fly", "✈", "🚀")):
        return sanitize_emoji_list(["🚀", "✈", "🛫", "💫"])
    if any(k in h for k in ("star", "award", "medal", "pro", "⭐", "🌟", "🏆")):
        return sanitize_emoji_list(["⭐", "🌟", "🏆", "✨"])
    if any(k in h for k in ("home", "house", "🏠", "🏡")):
        return sanitize_emoji_list(["🏠", "🏡", "🔑", "✨"])
    if any(k in h for k in ("butterfly", "🦋")):
        return sanitize_emoji_list(["🦋", "🌸", "✨", "🌿"])
    if any(k in h for k in ("spider", "web", "🕷", "🕸")):
        return sanitize_emoji_list(["🕷", "🕸", "🖤", "⚡"])
    if any(k in h for k in ("camera", "photo", "📷", "📸")):
        return sanitize_emoji_list(["📷", "📸", "🎞", "✨"])
    if any(k in h for k in ("bell", "notif", "🔔")):
        return sanitize_emoji_list(["🔔", "📢", "💬", "⚡"])
    if any(k in h for k in ("lock", "vpn", "shield", "sec", "🔒", "🛡")):
        return sanitize_emoji_list(["🛡", "🔒", "🔑", "🌐"])
    if any(k in h for k in ("404", "error", "warn", "exit", "⚠", "🚫")):
        return sanitize_emoji_list(["⚠", "🚫", "💥", "❗"])
    if any(k in h for k in ("chat", "msg", "💬", "💭")):
        return sanitize_emoji_list(["💬", "💭", "📢", "✨"])
    if any(k in h for k in ("cat", "kitty", "🐱", "😺")):
        return sanitize_emoji_list(["🐱", "😺", "🐾", "💖"])
    if any(k in h for k in ("umbrella", "rain", "autumn", "☂", "☔")):
        return sanitize_emoji_list(["☔", "🍁", "🍂", "🌧"])
    if any(k in h for k in ("spiral", "cyclone", "🌀")):
        return sanitize_emoji_list(["🌀", "💫", "🌊", "✨"])
    pools = [
        ["✨", "🌟", "💫", "🎯"],
        ["🔥", "⚡", "💥", "🚀"],
        ["💎", "🔮", "✨", "👑"],
        ["🎨", "🎭", "🎪", "🎉"],
        ["🌈", "🍀", "🌸", "🦋"],
        ["💡", "🔑", "🧭", "📌"],
    ]
    return sanitize_emoji_list(pools[idx % len(pools)])

async def analyze_batch_with_groq(
    session: ClientSession,
    batch_items: list[dict],
    vision_models: list[str],
    text_models: list[str],
) -> dict[int, list[str]]:
    results: dict[int, list[str]] = {}
    if not batch_items:
        return results

    descriptions = []
    valid_jpegs = []
    for pos, item in enumerate(batch_items, 1):
        meta_parts = []
        if item["texts"]:
            meta_parts.append(f"text={','.join(item['texts'][:3])}")
        if item["names"]:
            meta_parts.append(f"layers={','.join(item['names'][:4])}")
        if item["source_emojis"]:
            meta_parts.append(f"tag={''.join(item['source_emojis'][:2])}")
        desc = "; ".join(meta_parts) if meta_parts else "icon"
        descriptions.append(f"#{pos}: {desc}")
        if item["jpeg"]:
            valid_jpegs.append(item["jpeg"])

    prompt = (
        f"Analyze these {len(batch_items)} sticker/emoji icons (left-to-right, top-to-bottom in grid #1..#{len(batch_items)}).\n"
        "Metadata hints:\n" + "\n".join(descriptions) + "\n\n"
        "For EACH item #1..#" + str(len(batch_items)) + ", output 3 to 4 distinct, accurate standard Unicode emojis matching its visual meaning.\n"
        "Rules:\n"
        "- Format strictly one line per item: `1: 🔥⚡💥✨`\n"
        "- NEVER use keycap digits (0-9) or letters for icons.\n"
        "- Do NOT repeat the exact same emoji sequence on neighboring items.\n"
        "- No explanations, no <think> tags, only numbered lines."
    )

    parsed_map: dict[int, list[str]] = {}

    if valid_jpegs and len(valid_jpegs) == len(batch_items) and vision_models:
        grid_bytes = build_grid_jpeg(valid_jpegs)
        b64 = base64.b64encode(grid_bytes).decode("utf-8")
        for model in vision_models[:2]:
            payload = {
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                        ],
                    }
                ],
            }
            parsed_map = await call_groq_chat(session, payload)
            if len(parsed_map) >= max(1, len(batch_items) // 2):
                break

    if len(parsed_map) < max(1, len(batch_items) // 2) and text_models:
        for model in text_models[:2]:
            payload = {
                "model": model,
                "temperature": 0.3,
                "max_tokens": 500,
                "messages": [{"role": "user", "content": prompt}],
            }
            parsed_map = await call_groq_chat(session, payload)
            if parsed_map:
                break

    for pos, item in enumerate(batch_items, 1):
        raw_list = parsed_map.get(pos, [])
        clean_list = sanitize_emoji_list(raw_list, fallback="")
        clean_list = [e for e in clean_list if e not in DIGIT_KEYCAPS.values() and e != "🔟"]
        if len(clean_list) >= 2:
            results[item["index"]] = clean_list[:4]
        else:
            hint = " ".join(item["texts"] + item["names"] + item["source_emojis"])
            results[item["index"]] = fallback_icon_emojis(hint, item["index"])

    return results

async def call_groq_chat(session: ClientSession, payload: dict) -> dict[int, list[str]]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    for attempt in range(3):
        try:
            async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                if resp.status == 429:
                    await asyncio.sleep(3 + attempt * 2)
                    continue
                if resp.status != 200:
                    return {}
                data = await resp.json()
                text = data["choices"][0]["message"]["content"]
                text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
                out: dict[int, list[str]] = {}
                for line in text.splitlines():
                    m = re.match(r"^\s*#?(\d+)\s*[:\-\)\.]\s*(.+)$", line)
                    if m:
                        idx = int(m.group(1))
                        emojis_raw = list(m.group(2).strip())
                        out[idx] = emojis_raw
                return out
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
        "Правила подбора:\n"
        "• Цифры 0–9 → 0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣\n"
        "• Буквы → 🔤, стрелки → по направлению\n"
        "• Остальные значки → 3–4 точных смайлика"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", message.text)
    if not match:
        await message.reply("Не удалось распознать ссылку на набор.")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Загружаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"Не удалось загрузить пак. Ошибка: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Найдено элементов: {total}. Разбираю файлы и определяю категории...")

    final_emojis: dict[int, list[str]] = {}
    ai_queue: list[dict] = []

    for idx, item in enumerate(sticker_set.stickers):
        src_emojis = [item.emoji] if item.emoji else []
        tgs_meta = {"texts": [], "names": [], "rotations": []}
        thumb_img = None
        jpeg_bytes = None

        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                tgs_meta = extract_tgs_metadata(tgs_io.getvalue())
            except Exception:
                pass

        thumb_obj = item.thumbnail if item.thumbnail else (item if not item.is_animated and not item.is_video else None)
        if thumb_obj:
            try:
                th_io = BytesIO()
                await bot.download(thumb_obj, destination=th_io)
                jpeg_bytes, thumb_img = build_gray_preview_bytes(th_io.getvalue())
            except Exception:
                pass

        det = classify_deterministic(src_emojis, tgs_meta, thumb_img)
        if det is not None:
            final_emojis[idx] = det
        else:
            ai_queue.append({
                "index": idx,
                "source_emojis": src_emojis,
                "texts": tgs_meta["texts"],
                "names": tgs_meta["names"],
                "jpeg": jpeg_bytes,
            })

    if ai_queue:
        await status_msg.edit_text(
            f"Цифры, буквы и стрелки определены ({total - len(ai_queue)} шт.). "
            f"Анализирую значки ИИ ({len(ai_queue)} шт.)..."
        )
        async with ClientSession() as session:
            avail = await fetch_groq_models(session)
            v_models, t_models = pick_best_models(avail)
            batch_size = 9
            for b_start in range(0, len(ai_queue), batch_size):
                batch = ai_queue[b_start : b_start + batch_size]
                batch_res = await analyze_batch_with_groq(session, batch, v_models, t_models)
                final_emojis.update(batch_res)
                await asyncio.sleep(1.2)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers):
        em_list = final_emojis.get(idx) or ["✨"]
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=em_list,
            )
        )

    await status_msg.edit_text(f"Собираю готовый набор ({total} шт.)...")

    bot_info = await bot.get_me()
    new_pack_name = f"pack_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = f"{sticker_set.title}"[:64]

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

            await asyncio.sleep(1.1)
            if extra_idx % 25 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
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
    while True:
        try:
            async with ClientSession() as session:
                async with session.get(SERVICE_URL, timeout=15) as resp:
                    await resp.text()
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
