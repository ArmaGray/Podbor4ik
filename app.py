import asyncio
import base64
import gzip
import json
import logging
import os
import re
import time
from io import BytesIO
from PIL import Image, ImageDraw
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

LETTER_EMOJIS = [
    "🔤", "🔠", "🔡", "🅰️", "🅱️", "🆎", "🅾️", "🆑", "🆒", "🆓",
    "🆔", "🆕", "🆖", "🆗", "🆘", "🆙", "🆚", "🈁", "🈂️", "🈷️",
    "🈶", "🈯", "🉐", "🈹", "🈚", "🈲", "🉑", "🈸", "🈴", "🈳",
    "㊗️", "㊙️", "🈺", "🈵"
]
STRICT_LETTER_TAGS = ["🔤", "🔠", "🔡", "🅰️", "🅱️", "🆎", "🅾️"]

DIGIT_MAP = {
    "0": ["0️⃣", "🔢", "💯", "🔟", "⭕", "🔵"],
    "1": ["1️⃣", "🔢", "🥇", "☝️", "🔟", "💯"],
    "2": ["2️⃣", "🔢", "🥈", "✌️", "🔟", "💯"],
    "3": ["3️⃣", "🔢", "🥉", "🔟", "💯", "#️⃣"],
    "4": ["4️⃣", "🔢", "🔟", "💯", "#️⃣", "*️⃣"],
    "5": ["5️⃣", "🔢", "🔟", "💯", "🖐️", "#️⃣"],
    "6": ["6️⃣", "🔢", "🔟", "💯", "#️⃣", "*️⃣"],
    "7": ["7️⃣", "🔢", "🔟", "💯", "#️⃣", "*️⃣"],
    "8": ["8️⃣", "🔢", "🔟", "💯", "🎱", "#️⃣"],
    "9": ["9️⃣", "🔢", "🔟", "💯", "#️⃣", "*️⃣"],
}
ALL_NUMBER_TAGS = ["0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟", "🔢", "💯", "#️⃣", "*️⃣"]

ARROW_GROUPS = {
    "up": ["⬆️", "🔼", "⏫", "🔝", "☝️", "📈"],
    "down": ["⬇️", "🔽", "⏬", "👇", "📉", "⤵️"],
    "left": ["⬅️", "◀️", "⏪", "👈", "↩️", "🔙"],
    "right": ["➡️", "▶️", "⏩", "👉", "↪️", "🔜"],
    "up_right": ["↗️", "⬆️", "➡️", "🔼", "▶️", "📈"],
    "down_right": ["↘️", "⬇️", "➡️", "🔽", "▶️", "📉"],
    "down_left": ["↙️", "⬇️", "⬅️", "🔽", "◀️", "↩️"],
    "up_left": ["↖️", "⬆️", "⬅️", "🔼", "◀️", "🔙"],
    "loop": ["🔄", "🔃", "🔁", "🔂", "↩️", "↪️"],
}

EMOTION_GROUPS = {
    "laugh": ["😂", "🤣", "😆", "😄", "😃", "😁", "😹", "😝"],
    "smile": ["😊", "🙂", "☺️", "😄", "😁", "🥰", "😌", "😉"],
    "love": ["😍", "🥰", "😘", "❤️", "💖", "💕", "💗", "💓"],
    "sad": ["😢", "😭", "🥺", "😞", "😔", "😿", "💔", "😥"],
    "angry": ["😡", "😠", "🤬", "💢", "😤", "👿", "🔥", "💥"],
    "shock": ["😱", "😨", "😰", "😲", "😮", "🤯", "😳", "😦"],
    "cool": ["😎", "🕶️", "🔥", "💯", "🤩", "😏", "🤙", "✨"],
    "shy": ["😳", "🤭", "🙈", "😊", "🥺", "👉", "👈", "✨"],
    "sick": ["🤢", "🤮", "🤧", "🤒", "🤕", "😵", "🥴", "💀"],
    "money": ["💲", "💵", "💰", "💸", "🤑", "💳", "🪙", "💎"],
    "check": ["✅", "☑️", "✔️", "👍", "🆗", "💯", "👌", "✨"],
    "cross": ["❌", "✖️", "❎", "🚫", "⛔", "👎", "🙅", "💢"],
    "fire": ["🔥", "⚡", "💥", "✨", "💯", "🌶️", "🚀", "☀️"],
    "plane": ["✈️", "🛫", "🛬", "🚀", "🛩️", "🌍", "☁️", "💨"],
    "heart": ["❤️", "💖", "💗", "💓", "💕", "❣️", "💘", "💝"],
    "question": ["❓", "❔", "🤔", "🧐", "⁉️", "💡", "🤷", "👀"],
    "exclaim": ["❗", "❕", "‼️", "⁉️", "⚠️", "⚡", "💥", "📢"],
}

VALID_BASE_RANGES = [
    (0x1F300, 0x1F5FF),
    (0x1F600, 0x1F64F),
    (0x1F680, 0x1F6FF),
    (0x1F900, 0x1F9FF),
    (0x1FA70, 0x1FAFF),
    (0x2600, 0x26FF),
    (0x2700, 0x27BF),
]

SAFE_EXTRA_SET = set(
    STRICT_LETTER_TAGS + ALL_NUMBER_TAGS +
    [e for g in ARROW_GROUPS.values() for e in g] +
    [e for g in EMOTION_GROUPS.values() for e in g] +
    ["🌀", "🌪️", "🆕", "🆒", "🆓", "🆗", "🆙", "🆘", "🆔", "🆚", "👀", "👁️", "👑", "⭐", "🌟", "✨", "💫", "🎉", "🎊", "🎵", "🎶", "💬", "💭"]
)

def is_valid_tg_emoji(em: str) -> bool:
    if not em:
        return False
    if em in SAFE_EXTRA_SET:
        return True
    clean = em.replace("\ufe0f", "")
    if len(clean) == 1:
        cp = ord(clean)
        for lo, hi in VALID_BASE_RANGES:
            if lo <= cp <= hi:
                return True
    return False

def sanitize_emoji_list(emojis: list[str], fallback_pool: list[str]) -> list[str]:
    result = []
    seen = set()
    for e in emojis:
        e_clean = e.strip()
        if not e_clean:
            continue
        if e_clean in SAFE_EXTRA_SET:
            cand = e_clean
        else:
            cand = e_clean.replace("\ufe0f", "")
        if is_valid_tg_emoji(cand) and cand not in seen:
            seen.add(cand)
            result.append(cand)
        if len(result) >= 8:
            break
    for fb in fallback_pool:
        if len(result) >= 6:
            break
        if fb not in seen and is_valid_tg_emoji(fb):
            seen.add(fb)
            result.append(fb)
    return result[:8] if result else ["😊", "🙂", "☺️", "😄", "😁", "✨"]

def extract_tgs_hints(raw_bytes: bytes) -> str:
    try:
        decompressed = gzip.decompress(raw_bytes).decode("utf-8", errors="ignore")
        data = json.loads(decompressed)
        names = []
        def walk(obj):
            if isinstance(obj, dict):
                nm = obj.get("nm")
                if isinstance(nm, str) and nm.strip():
                    cleaned = nm.strip()
                    if not cleaned.lower().startswith(("shape", "layer", "group", "fill", "stroke", "transform", "path", "trim", "ellipse", "rect")):
                        names.append(cleaned)
                txt = obj.get("t")
                if isinstance(txt, str) and txt.strip():
                    names.append(txt.strip())
                for v in obj.values():
                    walk(v)
            elif isinstance(obj, list):
                for item in obj:
                    walk(item)
        walk(data)
        unique_names = list(dict.fromkeys(names))[:8]
        return ", ".join(unique_names)
    except Exception:
        return ""

def analyze_arrow_direction(img: Image.Image) -> str | None:
    try:
        gray = img.convert("L").resize((64, 64))
        pixels = gray.load()
        bg = pixels[0, 0]
        pts = []
        for y in range(64):
            for x in range(64):
                if abs(int(pixels[x, y]) - int(bg)) > 35:
                    pts.append((x, y))
        if len(pts) < 25 or len(pts) > 2500:
            return None
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        w = max_x - min_x + 1
        h = max_y - min_y + 1
        if w < 10 or h < 10:
            return None
        cx = sum(xs) / len(xs)
        cy = sum(ys) / len(ys)
        mid_x = (min_x + max_x) / 2.0
        mid_y = (min_y + max_y) / 2.0
        dx = cx - mid_x
        dy = cy - mid_y
        if abs(dx) < 1.2 and abs(dy) < 1.2:
            return None
        if abs(dx) > abs(dy) * 1.4:
            return "right" if dx > 0 else "left"
        if abs(dy) > abs(dx) * 1.4:
            return "down" if dy > 0 else "up"
        if dx > 0 and dy < 0:
            return "up_right"
        if dx > 0 and dy > 0:
            return "down_right"
        if dx < 0 and dy > 0:
            return "down_left"
        return "up_left"
    except Exception:
        return None

def prepare_preview_image(raw_bytes: bytes) -> Image.Image | None:
    try:
        im = Image.open(BytesIO(raw_bytes)).convert("RGBA")
        bg = Image.new("RGBA", im.size, (160, 160, 160, 255))
        composed = Image.alpha_composite(bg, im).convert("RGB")
        return composed.resize((128, 128), Image.Resampling.LANCZOS)
    except Exception:
        return None

def build_grid_image(images: list[Image.Image]) -> bytes:
    cols = 3
    rows = (len(images) + cols - 1) // cols
    cell_w, cell_h = 140, 156
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (160, 160, 160))
    draw = ImageDraw.Draw(canvas)
    for i, img in enumerate(images):
        r = i // cols
        c = i % cols
        x0 = c * cell_w + 6
        y0 = r * cell_h + 22
        canvas.paste(img, (x0, y0))
        draw.rectangle([c * cell_w, r * cell_h, (c + 1) * cell_w - 1, (r + 1) * cell_h - 1], outline=(90, 90, 90), width=1)
        draw.text((c * cell_w + 8, r * cell_h + 4), f"#{i+1}", fill=(20, 20, 20))
    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return out.getvalue()

def classify_item_strictly(base_emoji: str, hint_text: str, img: Image.Image | None) -> tuple[str, list[str]]:
    combined = f"{base_emoji} {hint_text}".strip()
    low = combined.lower()

    for d_char, d_list in DIGIT_MAP.items():
        if d_char in combined or f"{d_char}\ufe0f\u20e3" in combined:
            return "digit", d_list
    if any(k in low for k in ["digit", "number", "цифр", "числ", "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]):
        return "digit", ALL_NUMBER_TAGS[:7]

    arrow_tokens = {
        "⬆️": "up", "🔼": "up", "⏫": "up", "up": "up", "вверх": "up",
        "⬇️": "down", "🔽": "down", "⏬": "down", "down": "down", "вниз": "down",
        "⬅️": "left", "◀️": "left", "⏪": "left", "left": "left", "влево": "left",
        "➡️": "right", "▶️": "right", "⏩": "right", "right": "right", "вправо": "right",
        "↗️": "up_right", "↘️": "down_right", "↙️": "down_left", "↖️": "up_left",
        "🔄": "loop", "🔃": "loop", "🔁": "loop",
    }
    for tok, direction in arrow_tokens.items():
        if tok in low:
            if img is not None:
                detected_dir = analyze_arrow_direction(img)
                if detected_dir in ARROW_GROUPS:
                    return "arrow", ARROW_GROUPS[detected_dir]
            return "arrow", ARROW_GROUPS[direction]

    if "arrow" in low or "стрел" in low:
        if img is not None:
            detected_dir = analyze_arrow_direction(img)
            if detected_dir in ARROW_GROUPS:
                return "arrow", ARROW_GROUPS[detected_dir]
        return "arrow", ARROW_GROUPS["right"]

    if any(le in base_emoji for le in LETTER_EMOJIS) or any(k in low for k in ["letter", "alphabet", "букв", "алфавит", "abc"]):
        return "letter", STRICT_LETTER_TAGS

    if re.fullmatch(r"[A-Za-zА-Яа-яЁё]", hint_text.strip()):
        return "letter", STRICT_LETTER_TAGS

    return "general", []

async def fetch_available_groq_models(session: ClientSession) -> tuple[list[str], list[str]]:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                return [], ["qwen/qwen3.8-27b"]
            data = await resp.json()
            ids = [m["id"] for m in data.get("data", []) if "id" in m]
            bad = ("whisper", "guard", "orpheus", "muse", "tts", "embed")
            clean = [m for m in ids if not any(b in m.lower() for b in bad)]
            vision = [m for m in clean if any(v in m.lower() for v in ("vision", "scout", "maverick", "qwen3.8", "vl"))]
            text = [m for m in clean if any(t in m.lower() for t in ("qwen", "llama-3.3", "gpt-oss", "llama"))]
            return vision, (text if text else ["qwen/qwen3.8-27b"])
    except Exception:
        return [], ["qwen/qwen3.8-27b"]

async def call_groq_batch(
    session: ClientSession,
    batch_items: list[dict],
    vision_models: list[str],
    text_models: list[str],
) -> tuple[dict[int, list[str]], str]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    lines = []
    for idx, it in enumerate(batch_items, 1):
        lines.append(
            f"#{idx}: base_emoji='{it['base']}', tgs_hint='{it['hint']}', category='{it['cat']}'"
        )
    items_desc = "\n".join(lines)

    prompt = (
        "You assign 6 to 8 standard Telegram Unicode emojis to each sticker/emoji item.\n"
        "STRICT RULES:\n"
        "1. If category='letter' or the item is a letter of alphabet: return ONLY letter/text emojis from [🔤, 🔠, 🔡, 🅰️, 🅱️, 🆎, 🅾️]. NO pencils, NO folders, NO objects.\n"
        "2. If category='digit' or the item is a digit 0-9: return ONLY number emojis (0️⃣-9️⃣ matching the digit, 🔢, 💯, 🔟, 🥇, 🥈, 🥉). NO letters.\n"
        "3. If category='arrow' or the item is an arrow: match the EXACT direction the arrow points on the image (⬆️ up, ⬇️ down, ⬅️ left, ➡️ right, ↗️ up-right, ↘️ down-right, ↙️ down-left, ↖️ up-left).\n"
        "4. Otherwise match the exact visual icon, emotion, or symbol.\n"
        "Output ONLY lines in format:\n"
        "#1: emoji1 emoji2 emoji3 emoji4 emoji5 emoji6\n"
        "No explanations, no <think> tags.\n\n"
        f"Items:\n{items_desc}"
    )

    valid_imgs = [it["img"] for it in batch_items if it["img"] is not None]
    grid_bytes = build_grid_image(valid_imgs) if valid_imgs else None
    b64_grid = base64.b64encode(grid_bytes).decode("utf-8") if grid_bytes else None

    models_to_try = []
    if b64_grid and vision_models:
        models_to_try.extend([(m, True) for m in vision_models[:2]])
    models_to_try.extend([(m, False) for m in text_models[:3]])

    last_err = ""
    for model_name, use_img in models_to_try:
        for attempt in range(3):
            if use_img and b64_grid:
                content = [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_grid}"}},
                ]
            else:
                content = prompt

            payload = {
                "model": model_name,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0.2,
                "max_tokens": 550,
            }

            try:
                async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                    if resp.status == 429:
                        last_err = f"{model_name} HTTP 429"
                        await asyncio.sleep(3.0 * (attempt + 1))
                        continue
                    if resp.status != 200:
                        txt = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {txt[:80]}"
                        break
                    data = await resp.json()
                    raw_out = data["choices"][0]["message"]["content"]
                    raw_out = re.sub(r"<think>.*?</think>", "", raw_out, flags=re.DOTALL).strip()

                    parsed: dict[int, list[str]] = {}
                    for line in raw_out.splitlines():
                        m = re.match(r"^#?(\d+)\s*[:\-]\s*(.+)$", line.strip())
                        if m:
                            num = int(m.group(1))
                            rest = m.group(2)
                            tokens = re.findall(r"[\U0001F000-\U0001FAFF\u2600-\u27BF0-9#\*][\ufe0f\u20e3]*", rest)
                            if tokens:
                                parsed[num] = tokens
                    if parsed:
                        return parsed, ""
                    last_err = "Empty parse"
                    break
            except Exception as e:
                last_err = str(e)
                await asyncio.sleep(1.5)

    return {}, last_err

def fallback_for_item(base_emoji: str, hint: str, cat: str, img: Image.Image | None) -> list[str]:
    _, strict_list = classify_item_strictly(base_emoji, hint, img)
    if strict_list:
        return strict_list
    if "😂" in base_emoji or "🤣" in base_emoji or "😆" in base_emoji:
        return EMOTION_GROUPS["laugh"]
    if "😍" in base_emoji or "🥰" in base_emoji or "😘" in base_emoji:
        return EMOTION_GROUPS["love"]
    if "😢" in base_emoji or "😭" in base_emoji:
        return EMOTION_GROUPS["sad"]
    if "😡" in base_emoji or "😠" in base_emoji or "🤬" in base_emoji:
        return EMOTION_GROUPS["angry"]
    if "😱" in base_emoji or "😨" in base_emoji:
        return EMOTION_GROUPS["shock"]
    if "😎" in base_emoji:
        return EMOTION_GROUPS["cool"]
    if "💲" in base_emoji or "💵" in base_emoji or "💰" in base_emoji:
        return EMOTION_GROUPS["money"]
    if "✅" in base_emoji or "✔️" in base_emoji:
        return EMOTION_GROUPS["check"]
    if "🔥" in base_emoji or "⚡" in base_emoji:
        return EMOTION_GROUPS["fire"]
    if "✈️" in base_emoji:
        return EMOTION_GROUPS["plane"]
    if "❤" in base_emoji or "💖" in base_emoji:
        return EMOTION_GROUPS["heart"]
    if "❓" in base_emoji or "?" in base_emoji:
        return EMOTION_GROUPS["question"]
    if "❗" in base_emoji or "!" in base_emoji:
        return EMOTION_GROUPS["exclaim"]
    return EMOTION_GROUPS["smile"]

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
        "Я сделаю копию с чистым названием и подберу по 6–8 точных смайликов для каждого элемента!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подготавливаю превью и слои...")

    prepared = []
    for item in sticker_set.stickers:
        base_em = item.emoji if item.emoji else "😊"
        tgs_hint = ""
        if item.is_animated:
            tgs_io = BytesIO()
            await bot.download(item, destination=tgs_io)
            tgs_hint = extract_tgs_hints(tgs_io.getvalue())

        thumb_obj = item.thumbnail if item.thumbnail else (None if (item.is_animated or item.is_video) else item)
        prev_img = None
        if thumb_obj is not None:
            th_io = BytesIO()
            await bot.download(thumb_obj, destination=th_io)
            prev_img = prepare_preview_image(th_io.getvalue())

        cat, _ = classify_item_strictly(base_em, tgs_hint, prev_img)
        prepared.append({
            "item": item,
            "base": base_em,
            "hint": tgs_hint,
            "img": prev_img,
            "cat": cat,
        })

    input_stickers = []
    batch_size = 6

    async with ClientSession() as session:
        vision_models, text_models = await fetch_available_groq_models(session)

        for start_idx in range(0, total, batch_size):
            chunk = prepared[start_idx:start_idx + batch_size]
            ai_map, _ = await call_groq_batch(session, chunk, vision_models, text_models)

            for local_i, entry in enumerate(chunk, 1):
                cat = entry["cat"]
                fb_pool = fallback_for_item(entry["base"], entry["hint"], cat, entry["img"])

                if cat in ("letter", "digit", "arrow"):
                    raw_candidates = fb_pool
                else:
                    raw_candidates = ai_map.get(local_i, [])

                final_emojis = sanitize_emoji_list(raw_candidates, fb_pool)

                input_stickers.append(
                    InputSticker(
                        sticker=entry["item"].file_id,
                        format=detect_format(entry["item"]),
                        emoji_list=final_emojis,
                    )
                )

            done_cnt = min(start_idx + batch_size, total)
            try:
                await status_msg.edit_text(f"Обработано: {done_cnt} из {total}...")
            except Exception:
                pass
            await asyncio.sleep(1.2)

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
                async with session.get(RENDER_URL, timeout=15):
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
