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

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388").strip() or "473133388")
SELF_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

OR_BASE = "https://openrouter.ai" + "/api/v1"
GROQ_BASE = "https://api.groq.com" + "/openai/v1"

# Strict allowlist of single-codepoint Unicode emojis reliably accepted by Telegram InputSticker
# Keycap digits 0-9 are handled separately with exact \ufe0f\u20e3 sequence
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
        # Check keycap digits 0-9 first
        for digit, keycap in KEYCAP_DIGITS.items():
            if s.startswith(digit) and ("\u20e3" in s or len(s) <= 3):
                if keycap not in seen:
                    seen.add(keycap)
                    result.append(keycap)
                break
        # Scan individual codepoints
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
                    if not re.match(r"^(Layer|Shape|Group|Trim|Fill|Stroke|Transform|Pre-comp|Null|Comp|Слой|Фигура)\s*\d*$", clean_nm, re.I):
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
        # If animated webp/gif, pick middle frame
        n_frames = getattr(im, "n_frames", 1)
        if n_frames > 1:
            im.seek(n_frames // 2)
            im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (150, 150, 150, 255))
        composed = Image.alpha_composite(bg, im).convert("RGB")
        return composed.resize((128, 128), Image.Resampling.LANCZOS)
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
                if abs(px[x, y] - 150) > 35:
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
    cols = 4
    rows = math.ceil(len(cards) / cols)
    cell_w, cell_h = 160, 175
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (125, 125, 125))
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
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(210, 210, 210), width=1)
        label = f"#{idx}"
        if hint:
            label += f" [{hint[:14]}]"
        draw.text((x0 + 8, y0 + 6), label, fill=(255, 255, 255), font=font)
        if img is not None:
            canvas.paste(img, (x0 + 16, y0 + 30))
        else:
            draw.text((x0 + 24, y0 + 80), "NO_PREVIEW", fill=(230, 230, 230), font=font)

    buf = io.BytesIO()
    canvas.save(buf, format="JPEG", quality=85)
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
        # Check if meta actually says digit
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

async def fetch_openrouter_vision_models(session: aiohttp.ClientSession) -> list[str]:
    preferred = [
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
        "nvidia/nemotron-3.5-super-vl:free",
        "nvidia/nemotron-nano-12b-v2-vl:free",
        "qwen/qwen2.5-vl-72b-instruct:free",
        "qwen/qwen2.5-vl-32b-instruct:free",
        "meta-llama/llama-3.2-11b-vision-instruct:free",
        "openrouter/free",
    ]
    if not OPENROUTER_API_KEY:
        return []
    try:
        headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
        async with session.get(f"{OR_BASE}/models", headers=headers, timeout=12) as resp:
            if resp.status == 200:
                payload = await resp.json()
                all_models = payload.get("data", [])
                free_vl = []
                for m in all_models:
                    mid = m.get("id", "")
                    if not mid.endswith(":free"):
                        continue
                    arch = m.get("architecture", {}) or {}
                    mods = arch.get("input_modalities", []) or []
                    if "image" in mods or any(k in mid.lower() for k in ("vl", "vision", "gemma-4", "gemini", "pixtral")):
                        free_vl.append(mid)
                ordered = [m for m in preferred if m in free_vl]
                for m in free_vl:
                    if m not in ordered:
                        ordered.append(m)
                if "openrouter/free" not in ordered:
                    ordered.append("openrouter/free")
                return ordered[:10]
    except Exception as e:
        logger.warning(f"Failed to fetch OpenRouter models: {e}")
    return preferred

async def query_ai_batch(
    session: aiohttp.ClientSession,
    batch_items: list[dict],
    or_models: list[str],
) -> dict[int, list[str]]:
    """
    batch_items: list of dicts with keys:
      idx (1..N within batch), orig_emoji, hint, img (PIL.Image or None)
    Returns mapping idx -> list of 3..4 cleaned emojis (or 1 if letter/digit/arrow).
    """
    cards = [(it["idx"], it["img"], it["hint"]) for it in batch_items]
    sheet_b64 = build_numbered_sheet(cards)

    lines = []
    for it in batch_items:
        desc = f"#{it['idx']}: orig={it['orig_emoji'] or 'none'}"
        if it["hint"]:
            desc += f", info={it['hint']}"
        lines.append(desc)
    items_block = "\n".join(lines)

    prompt = (
        "You are an expert Telegram sticker & emoji tagger. Look carefully at the numbered grid image (#1..#"
        f"{len(batch_items)}) and item metadata below.\n"
        "For EACH item #1..#"
        f"{len(batch_items)}, assign relevant standard Unicode emojis:\n"
        "- If the item is a SINGLE LETTER (A-Z, А-Я): output ONLY 1 emoji: 🔤\n"
        "- If the item is a SINGLE DIGIT (0-9): output ONLY 1 keycap digit emoji matching that exact digit (e.g. 3 -> 3️⃣)\n"
        "- If the item is an ARROW: output ONLY 1 arrow emoji pointing in the exact direction shown (⬆, ⬇, ⬅, ➡, ↗, ↘, ↙, ↖)\n"
        "- For ALL OTHER icons, objects, animals, signs, text badges (VPN, PRO, 404, SOLD), or characters: output 3 to 4 DISTINCT relevant emojis describing what is actually depicted! Do NOT repeat the same generic smiley set across different icons.\n\n"
        "Items:\n"
        f"{items_block}\n\n"
        "Return ONLY valid JSON object mapping string index to array of emojis, e.g. "
        '{"1": ["🏠", "🏡", "🔑"], "2": ["🦋", "🌸", "✨"]}. No markdown, no explanations.'
    )

    # 1. Try OpenRouter Vision models with automatic silent retry & rotation
    if OPENROUTER_API_KEY and or_models:
        headers = {
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
            "HTTP-Referer": SELF_URL,
            "X-Title": "Podbor4ik",
        }
        for model_id in or_models:
            payload = {
                "model": model_id,
                "temperature": 0.2,
                "max_tokens": 700,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{sheet_b64}"},
                            },
                        ],
                    }
                ],
            }
            for attempt in range(2):
                try:
                    async with session.post(f"{OR_BASE}/chat/completions", headers=headers, json=payload, timeout=35) as resp:
                        if resp.status == 429:
                            await asyncio.sleep(2.5 * (attempt + 1))
                            continue
                        if resp.status != 200:
                            break
                        data = await resp.json()
                        content = (
                            data.get("choices", [{}])[0]
                            .get("message", {})
                            .get("content", "")
                        )
                        parsed = parse_ai_json(content, batch_items)
                        if len(parsed) >= max(1, len(batch_items) // 2):
                            return parsed
                        break
                except Exception:
                    await asyncio.sleep(1.0)

    # 2. Silent fallback to Groq text/reasoning model using extracted TGS/original metadata
    if GROQ_API_KEY:
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }
        text_prompt = (
            "Assign standard Unicode emojis for each Telegram sticker item based on its metadata.\n"
            "- Single letter -> [\"🔤\"]\n"
            "- Single digit 0-9 -> exact keycap digit [\"0️⃣\"]..[\"9️⃣\"]\n"
            "- Arrow -> exact direction [\"⬆\"], [\"⬇\"], [\"⬅\"], [\"➡\"]\n"
            "- Other icons/objects -> 3 to 4 distinct relevant emojis (never repeat the same set across unrelated items).\n\n"
            f"Items:\n{items_block}\n\n"
            'Return ONLY valid JSON like {"1": ["🏠", "🏡", "🔑"]}.'
        )
        for groq_model in ("qwen/qwen3.8-27b", "llama-3.3-70b-versatile", "openai/gpt-oss-120b"):
            payload = {
                "model": groq_model,
                "temperature": 0.2,
                "max_tokens": 700,
                "messages": [{"role": "user", "content": text_prompt}],
            }
            try:
                async with session.post(f"{GROQ_BASE}/chat/completions", headers=headers, json=payload, timeout=25) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(2.0)
                        continue
                    if resp.status != 200:
                        continue
                    data = await resp.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    parsed = parse_ai_json(content, batch_items)
                    if parsed:
                        return parsed
            except Exception:
                continue

    return {}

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
        val = obj.get(str(idx))
        if isinstance(val, str):
            val = list(val)
        if not isinstance(val, list):
            continue
        # Check if AI returned a keycap digit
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

def smart_semantic_backup(orig_emoji: str, hint: str, seed: int) -> list[str]:
    h = f"{orig_emoji} {hint}".lower()
    pools = [
        (("heart", "love", "серд", "❤", "💕", "💖", "💗", "💓", "💘", "💙", "🖤", "🤍"), ["❤", "💖", "💕", "💗"]),
        (("house", "home", "дом", "🏠", "🏡"), ["🏠", "🏡", "🏘", "🔑"]),
        (("butterfly", "бабоч", "🦋"), ["🦋", "🌸", "✨", "🌿"]),
        (("spider", "паук", "🕷"), ["🕷", "🕸", "🖤", "⚡"]),
        (("camera", "photo", "камер", "фото", "📷", "📸"), ["📷", "📸", "🎬", "✨"]),
        (("wallet", "money", "dollar", "cash", "sold", "кошел", "деньг", "доллар", "$", "💰", "💵", "💳"), ["💰", "💵", "💳", "💲"]),
        (("rocket", "plane", "fly", "ракет", "самол", "🚀", "✈"), ["🚀", "✈", "🛫", "💫"]),
        (("bell", "ring", "колокол", "уведом", "🔔"), ["🔔", "📢", "⚡", "✨"]),
        (("check", "ok", "yes", "done", "галоч", "✅", "✔", "☑"), ["✅", "✔", "👍", "💯"]),
        (("vpn", "lock", "shield", "sec", "замок", "безопас", "🔒", "🛡"), ["🔒", "🛡", "🔑", "🌐"]),
        (("404", "error", "exit", "warn", "ошиб", "выход", "🚫", "⚠"), ["⚠", "🚫", "❗", "🔍"]),
        (("pro", "star", "award", "medal", "звезд", "наград", "⭐", "🏆", "🥇"), ["⭐", "🏆", "👑", "✨"]),
        (("fire", "hot", "огон", "плам", "🔥"), ["🔥", "⚡", "💥", "✨"]),
        (("phone", "call", "телеф", "звон", "📞", "📱"), ["📞", "📱", "💬", "🔔"]),
        (("chat", "msg", "сообщ", "чат", "💬"), ["💬", "💭", "📩", "✨"]),
        (("cat", "кот", "🐱", "😺"), ["🐱", "😺", "🐾", "✨"]),
    ]
    for keys, emojis in pools:
        if any(k in h for k in keys):
            return emojis
    cleaned_orig = clean_telegram_emojis([orig_emoji], min_count=1, max_count=1, allow_single=True)
    base = cleaned_orig[0] if cleaned_orig else "✨"
    diverse_complements = [
        ["✨", "💫", "⭐"],
        ["🔥", "⚡", "💥"],
        ["💎", "🌟", "✨"],
        ["🎯", "💡", "⚡"],
        ["🌟", "💫", "🔥"],
    ]
    comp = diverse_complements[seed % len(diverse_complements)]
    res = [base] + [c for c in comp if c != base]
    return res[:4]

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

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    if message.from_user.id != ALLOWED_USER_ID:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришли ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу точные смайлики к каждому элементу!"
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

    status_msg = await message.answer("⏳ Загружаю набор и анализирую каждый элемент...")

    try:
        sticker_set = await bot.get_sticker_set(pack_name)
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось получить набор: {e}")
        return

    stickers = sticker_set.stickers
    total = len(stickers)
    if total == 0:
        await status_msg.edit_text("❌ Набор пуст.")
        return

    me = await bot.get_me()
    clean_title = re.sub(r"\s*\(AI\)\s*", " ", sticker_set.title, flags=re.I).strip()
    if not clean_title:
        clean_title = sticker_set.title
    new_short_name = f"pack_{int(time.time())}_by_{me.username}"

    # Step 1: Download & inspect each sticker
    items_data = []
    for i, st in enumerate(stickers):
        raw_bytes = b""
        thumb_bytes = b""
        try:
            buf = io.BytesIO()
            await bot.download(st.file_id, destination=buf)
            raw_bytes = buf.getvalue()
        except Exception:
            pass

        if st.thumbnail:
            try:
                tbuf = io.BytesIO()
                await bot.download(st.thumbnail.file_id, destination=tbuf)
                thumb_bytes = tbuf.getvalue()
            except Exception:
                pass

        meta = extract_tgs_metadata(raw_bytes)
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

    # Step 2: Query Vision AI in batches of 8 for items not preclassified
    unresolved = [it for it in items_data if it["assigned"] is None]
    if unresolved:
        async with aiohttp.ClientSession() as session:
            or_models = await fetch_openrouter_vision_models(session)
            batch_size = 8
            for start in range(0, len(unresolved), batch_size):
                chunk = unresolved[start : start + batch_size]
                if start % 24 == 0:
                    try:
                        await status_msg.edit_text(
                            f"🧠 Анализирую элементы: {min(start + batch_size, len(unresolved))} из {len(unresolved)}..."
                        )
                    except Exception:
                        pass

                batch_payload = []
                for local_i, it in enumerate(chunk, start=1):
                    batch_payload.append({
                        "idx": local_i,
                        "orig_emoji": it["orig_emoji"],
                        "hint": it["hint"],
                        "img": it["img"],
                    })

                ai_res = await query_ai_batch(session, batch_payload, or_models)
                for local_i, it in enumerate(chunk, start=1):
                    if local_i in ai_res and ai_res[local_i]:
                        it["assigned"] = ai_res[local_i]
                    else:
                        it["assigned"] = smart_semantic_backup(it["orig_emoji"], it["hint"], it["global_idx"])

    # Step 3: Build InputSticker list and create sticker set
    try:
        await status_msg.edit_text(f"📦 Собираю набор ({total} шт.)...")
    except Exception:
        pass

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

        emojis = it["assigned"] or ["✨", "💫", "⭐"]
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
        await bot.create_new_sticker_set(
            user_id=message.from_user.id,
            name=new_short_name,
            title=clean_title,
            stickers=first_batch,
            sticker_type=sticker_set.sticker_type,
        )

        for idx in range(50, len(input_stickers)):
            for retry in range(3):
                try:
                    await bot.add_sticker_to_set(
                        user_id=message.from_user.id,
                        name=new_short_name,
                        sticker=input_stickers[idx],
                    )
                    await asyncio.sleep(0.35)
                    break
                except Exception as add_err:
                    if "Too Many Requests" in str(add_err) or "429" in str(add_err):
                        await asyncio.sleep(3.0 * (retry + 1))
                    else:
                        await asyncio.sleep(0.5)
                        break

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        await status_msg.edit_text(
            f"✅ Готово! Набор «{clean_title}» ({total} шт.) создан:\n"
            f"https://t.me/{prefix}/{new_short_name}"
        )
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось создать набор в Telegram: {e}")

async def self_ping_loop():
    await asyncio.sleep(30)
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(SELF_URL, timeout=10):
                    pass
        except Exception:
            pass
        await asyncio.sleep(600)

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
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
