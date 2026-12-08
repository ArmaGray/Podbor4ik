import asyncio
import base64
import gzip
import json
import logging
import math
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
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
SERVICE_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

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
    "10": "\U0001f51f",
}

ARROW_MAP = {
    "up": "\u2b06\ufe0f",
    "down": "\u2b07\ufe0f",
    "left": "\u2b05\ufe0f",
    "right": "\u27a1\ufe0f",
    "up_right": "\u2197\ufe0f",
    "down_right": "\u2198\ufe0f",
    "down_left": "\u2199\ufe0f",
    "up_left": "\u2196\ufe0f",
}

LETTERS_SET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя")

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
    "🤏", "✌️", "🤞", "🤟", "🤘", "🤙", "👈", "👉", "👆", "👇", "👍", "👎", "✊",
    "👊", "🤛", "🤜", "👏", "🙌", "👐", "🤲", "🤝", "🙏", "💪", "🧠", "👀", "👁",
    "👄", "💋", "💘", "💝", "💖", "💗", "💓", "💞", "💕", "💟", "💔", "❤️", "🧡",
    "💛", "💚", "💙", "💜", "🤎", "🖤", "🤍", "💯", "💢", "💥", "💫", "💦", "💨",
    "🕳", "💣", "💬", "💭", "💤", "🔥", "✨", "🌟", "⭐", "🌈", "⚡", "❄️", "☀️",
    "🌙", "💧", "🌊", "🌸", "🌹", "🌺", "🌻", "🌼", "🌷", "🍀", "🍁", "🍂", "🍃",
    "🦋", "🕷", "🕸", "🐝", "🐞", "🐱", "🐶", "🐭", "🐹", "🐰", "🦊", "🐻", "🐼",
    "🐨", "🐯", "🦁", "🐮", "🐷", "🐸", "🐵", "🦄", "👑", "💎", "💍", "💄", "🎒",
    "👓", "🕶", "🏠", "🏡", "🏢", "🚀", "✈️", "🛫", "🛬", "🛸", "🚗", "🚕", "🚨",
    "🎉", "🎊", "🎈", "🎁", "🏆", "🥇", "🥈", "🥉", "🏅", "🎖", "🎯", "🎲", "🎰",
    "🎱", "🎮", "🕹", "🎨", "🎬", "🎤", "🎧", "🎵", "🎶", "📱", "💻", "🖥", "⌨️",
    "📷", "📸", "📹", "🎥", "📞", "☎️", "📺", "📻", "⏰", "⏳", "🔋", "🔌", "💡",
    "🔦", "🕯", "💸", "💵", "💴", "💶", "💷", "💰", "💳", "🧾", "📈", "📉", "📊",
    "📌", "📍", "📎", "✂️", "🔒", "🔓", "🔑", "🔨", "🛠", "⚙️", "🔗", "🧲", "🧪",
    "🧬", "🔭", "🔬", "💊", "💉", "🩹", "🩺", "🚪", "🛏", "🛋", "🪑", "🚽", "🚿",
    "🛁", "🧹", "🧺", "🧻", "🧼", "🧽", "🧯", "🛒", "🚬", "⚰️", "🪦", "🧿", "🔮",
    "📿", "💈", "⚗️", "🛡", "⚔️", "🗡", "🏹", "🚩", "🏴", "🏳️", "✅", "☑️", "✔️",
    "❌", "❎", "➕", "➖", "➗", "✖️", "♾", "💲", "💱", "™️", "©️", "®️", "〰️",
    "➰", "➿", "🔚", "🔙", "🔛", "🔝", "🔜", "🆗", "🆕", "🆙", "🆒", "🆓", "🆖",
    "📶", "🎦", "🔣", "🔤", "🔡", "🔠", "🔢", "🔟", "⏺", "⏸", "⏹", "⏯", "🔀",
    "🔁", "🔂", "▶️", "⏩", "⏭", "◀️", "⏪", "⏮", "🔼", "⏫", "🔽", "⏬", "🔔",
    "🔕", "📢", "📣", "💬", "🗨", "🗯", "💭", "🕐", "🌀", "♠️", "♣️", "♥️", "♦️"
}

def clean_emoji_token(tok: str) -> str:
    if not tok:
        return ""
    tok = tok.strip()
    if tok in KEYCAP_DIGITS.values():
        return tok
    if tok in ARROW_MAP.values():
        return tok
    base = tok.replace("\ufe0f", "").replace("\ufe0e", "")
    if tok in SAFE_SINGLE_EMOJIS:
        return tok
    if base in SAFE_SINGLE_EMOJIS:
        return base
    for ch in tok:
        if ch in SAFE_SINGLE_EMOJIS:
            return ch
    return ""

def parse_emoji_list(raw_text: str) -> list[str]:
    if not raw_text:
        return []
    raw_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
    tokens = re.findall(r"[0-9]\ufe0f?\u20e3|[\U0001F1E6-\U0001F1FF]{2}|[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B05-\u2B07\u2196-\u2199]\ufe0f?", raw_text)
    res = []
    seen = set()
    for t in tokens:
        c = clean_emoji_token(t)
        if c and c not in seen:
            seen.add(c)
            res.append(c)
    return res

def extract_tgs_info(tgs_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None}
    try:
        raw = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw)
    except Exception:
        return info

    def walk(obj):
        if isinstance(obj, dict):
            if "nm" in obj and isinstance(obj["nm"], str):
                nm = obj["nm"].strip()
                if nm and not nm.lower().startswith(("shape", "group", "fill", "stroke", "transform", "path", "trim", "merge", "pre-comp")):
                    info["names"].append(nm)
            if "t" in obj and isinstance(obj["t"], dict):
                d = obj["t"].get("d", {})
                if isinstance(d, dict) and isinstance(d.get("k"), list):
                    for kf in d["k"]:
                        s = kf.get("s", {})
                        if isinstance(s, dict) and isinstance(s.get("t"), str):
                            txt = s["t"].strip()
                            if txt:
                                info["texts"].append(txt)
            if "ks" in obj and isinstance(obj["ks"], dict):
                r = obj["ks"].get("r", {})
                if isinstance(r, dict) and isinstance(r.get("k"), (int, float)):
                    val = float(r["k"])
                    if abs(val) > 1:
                        info["rotation"] = val
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for it in obj:
                walk(it)

    walk(data)
    info["texts"] = list(dict.fromkeys(info["texts"]))[:5]
    info["names"] = list(dict.fromkeys(info["names"]))[:6]
    return info

def angle_to_arrow(deg: float) -> str:
    a = deg % 360
    if 337.5 <= a or a < 22.5:
        return ARROW_MAP["right"]
    elif 22.5 <= a < 67.5:
        return ARROW_MAP["down_right"]
    elif 67.5 <= a < 112.5:
        return ARROW_MAP["down"]
    elif 112.5 <= a < 157.5:
        return ARROW_MAP["down_left"]
    elif 157.5 <= a < 202.5:
        return ARROW_MAP["left"]
    elif 202.5 <= a < 247.5:
        return ARROW_MAP["up_left"]
    elif 247.5 <= a < 292.5:
        return ARROW_MAP["up"]
    else:
        return ARROW_MAP["up_right"]

def render_preview_tile(img_bytes: bytes, idx_label: str) -> Image.Image:
    tile = Image.new("RGB", (180, 200), (155, 155, 155))
    draw = ImageDraw.Draw(tile)
    try:
        im = Image.open(BytesIO(img_bytes)).convert("RGBA")
        im.thumbnail((148, 148), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", im.size, (155, 155, 155, 255))
        comp = Image.alpha_composite(bg, im).convert("RGB")
        x = (180 - comp.width) // 2
        y = 36 + (152 - comp.height) // 2
        tile.paste(comp, (x, y))
    except Exception:
        pass
    draw.rectangle([0, 0, 180, 28], fill=(45, 45, 45))
    draw.text((10, 8), f"#{idx_label}", fill=(255, 255, 255))
    return tile

def build_grid_jpeg(tiles: list[Image.Image]) -> bytes:
    cols = 4
    rows = math.ceil(len(tiles) / cols)
    canvas = Image.new("RGB", (cols * 180, rows * 200), (120, 120, 120))
    for i, t in enumerate(tiles):
        r = i // cols
        c = i % cols
        canvas.paste(t, (c * 180, r * 200))
    out = BytesIO()
    canvas.save(out, format="JPEG", quality=88)
    return out.getvalue()

def classify_strict_rule(base_emoji: str, tgs_info: dict) -> list[str] | None:
    clean_base = (base_emoji or "").replace("\ufe0f", "").replace("\u20e3", "").strip()
    texts = [t.strip() for t in tgs_info.get("texts", []) if t.strip()]
    names = " ".join(tgs_info.get("names", [])).lower()

    for t in texts:
        if t in KEYCAP_DIGITS:
            return [KEYCAP_DIGITS[t]]
        if len(t) == 1 and t in LETTERS_SET:
            return ["🔤"]
        if t == "?":
            return ["❓"]
        if t == "!":
            return ["❗"]

    if clean_base in KEYCAP_DIGITS:
        return [KEYCAP_DIGITS[clean_base]]
    if clean_base in LETTERS_SET or clean_base in {"🔤", "🅰", "🅱", "🆎", "🅾", "🔠", "🔡"}:
        return ["🔤"]
    if clean_base in {"❓", "❔"}:
        return ["❓"]
    if clean_base in {"❗", "❕"}:
        return ["❗"]

    arrow_tokens = {
        "⬆": "up", "⬇": "down", "⬅": "left", "➡": "right",
        "↗": "up_right", "↘": "down_right", "↙": "down_left", "↖": "up_left",
        "👆": "up", "👇": "down", "👈": "left", "👉": "right",
    }
    if clean_base in arrow_tokens:
        rot = tgs_info.get("rotation")
        if rot is not None and "arrow" in names:
            return [angle_to_arrow(rot)]
        return [ARROW_MAP[arrow_tokens[clean_base]]]

    if "arrow" in names:
        for d_key in ("up_right", "down_right", "down_left", "up_left", "up", "down", "left", "right"):
            if d_key.replace("_", " ") in names or d_key in names:
                return [ARROW_MAP[d_key]]
        if tgs_info.get("rotation") is not None:
            return [angle_to_arrow(tgs_info["rotation"])]

    return None

async def get_free_vision_models(session: ClientSession) -> list[str]:
    preferred = [
        "openrouter/free",
        "nvidia/nemotron-3.5-super-vl:free",
        "google/gemma-4-26b-a4b-it:free",
        "google/gemini-2.0-flash-lite-preview-02-05:free",
        "qwen/qwen2.5-vl-72b-instruct:free",
    ]
    if not OPENROUTER_API_KEY:
        return preferred
    url = "https://openrouter.ai/api/v1/models"
    headers = {"Authorization": f"Bearer {OPENROUTER_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                found = []
                for m in data.get("data", []):
                    mid = m.get("id", "")
                    arch = m.get("architecture", {})
                    inp = arch.get("input_modalities", [])
                    pricing = m.get("pricing", {})
                    is_free = mid.endswith(":free") or mid == "openrouter/free" or str(pricing.get("prompt", "1")) == "0"
                    if is_free and "image" in inp:
                        found.append(mid)
                merged = ["openrouter/free"]
                for p in preferred:
                    if p in found and p not in merged:
                        merged.append(p)
                for f in found:
                    if f not in merged:
                        merged.append(f)
                return merged[:8]
    except Exception as e:
        logging.warning(f"Failed to fetch models: {e}")
    return preferred

async def analyze_batch_vision(
    session: ClientSession,
    models: list[str],
    batch_items: list[dict],
) -> tuple[dict[int, list[str]], str]:
    tiles = [render_preview_tile(it["thumb_bytes"], str(it["local_idx"])) for it in batch_items]
    grid_bytes = build_grid_jpeg(tiles)
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")

    hints_lines = []
    for it in batch_items:
        meta_parts = []
        if it["tgs_info"]["texts"]:
            meta_parts.append("text=" + ",".join(it["tgs_info"]["texts"]))
        if it["tgs_info"]["names"]:
            meta_parts.append("layers=" + ",".join(it["tgs_info"]["names"]))
        if it["base_emoji"]:
            meta_parts.append("hint=" + it["base_emoji"])
        meta_str = f" ({'; '.join(meta_parts)})" if meta_parts else ""
        hints_lines.append(f"#{it['local_idx']}{meta_str}")

    prompt = (
        "You are looking at a numbered grid of sticker/emoji icons (#1 to #"
        + str(len(batch_items))
        + "). Look carefully at EACH icon image and its metadata.\n"
        "For EACH item #N, output a JSON object mapping string index to a string of emojis:\n"
        "- If the image shows a single letter (Latin or Cyrillic A-Z, А-Я): output ONLY '🔤'.\n"
        "- If the image shows a single digit 0-9: output ONLY its keycap emoji ('0️⃣'..'9️⃣').\n"
        "- If the image shows an arrow: output ONLY 1 arrow pointing in the exact visual direction ('⬆️','⬇️','⬅️','➡️','↗️','↘️','↙️','↖️').\n"
        "- For ANY OTHER icon, object, text badge (VPN, PRO, 404, SOLD), animal, heart, house, rocket, etc.: output 3 to 4 DIFFERENT standard Unicode emojis that accurately match what is drawn in THAT specific cell.\n"
        "NEVER repeat the exact same emoji sequence across unrelated icons. Output ONLY valid JSON like {\"1\": \"🏠🏡🔑\", \"2\": \"🦋🌸✨\"}.\n\n"
        "Items:\n" + "\n".join(hints_lines)
    )

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": SERVICE_URL,
        "X-Title": "Podbor4ikBot",
    }

    last_err = ""
    for model_id in models:
        payload = {
            "model": model_id,
            "temperature": 0.2,
            "max_tokens": 700,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                    ],
                }
            ],
        }
        for attempt in range(2):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=35) as resp:
                    if resp.status == 429:
                        last_err = f"{model_id}: HTTP 429"
                        await asyncio.sleep(3.0)
                        continue
                    if resp.status != 200:
                        txt = await resp.text()
                        last_err = f"{model_id}: HTTP {resp.status} {txt[:90]}"
                        break
                    data = await resp.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
                    m_json = re.search(r"\{.*\}", content, flags=re.DOTALL)
                    if not m_json:
                        last_err = f"{model_id}: no JSON"
                        break
                    parsed = json.loads(m_json.group(0))
                    result_map: dict[int, list[str]] = {}
                    for k, v in parsed.items():
                        try:
                            idx_num = int(re.sub(r"\D", "", str(k)))
                        except Exception:
                            continue
                        em_list = parse_emoji_list(str(v))
                        if em_list:
                            result_map[idx_num] = em_list[:4]
                    if len(result_map) >= max(1, len(batch_items) // 2):
                        return result_map, ""
                    last_err = f"{model_id}: incomplete JSON ({len(result_map)}/{len(batch_items)})"
            except Exception as e:
                last_err = f"{model_id}: {str(e)[:90]}"
                await asyncio.sleep(1.5)

    return {}, last_err

def fallback_diverse_emojis(base_emoji: str, index_seed: int) -> list[str]:
    clean = clean_emoji_token(base_emoji)
    pools = [
        ["✨", "🌟", "💫", "⭐"],
        ["🔥", "⚡", "💥", "💯"],
        ["🎨", "🎯", "🔮", "💎"],
        ["🌈", "☀️", "🌸", "🍀"],
    ]
    chosen = list(pools[index_seed % len(pools)])
    if clean and clean not in chosen:
        chosen = [clean] + chosen[:3]
    return chosen[:4]

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.from_user.id != ALLOWED_USER_ID)
async def deny_unauthorized(message: Message):
    await message.answer("⛔️ Доступ запрещён, это частный бот.")

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 1 точной иконке для букв, цифр и стрелок, и по 3–4 подходящих смайлика для остальных значков!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю превью и анализирую...")

    items_data = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        tgs_info = {"texts": [], "names": [], "rotation": None}
        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                tgs_info = extract_tgs_info(tgs_io.getvalue())
            except Exception:
                pass

        thumb = item.thumbnail if item.thumbnail else item
        thumb_io = BytesIO()
        try:
            await bot.download(thumb, destination=thumb_io)
            thumb_bytes = thumb_io.getvalue()
        except Exception:
            thumb_bytes = b""

        strict_em = classify_strict_rule(item.emoji or "", tgs_info)
        items_data.append({
            "global_idx": idx,
            "sticker": item,
            "base_emoji": item.emoji or "",
            "tgs_info": tgs_info,
            "thumb_bytes": thumb_bytes,
            "final_emojis": strict_em,
        })

    need_ai = [it for it in items_data if it["final_emojis"] is None]
    ai_warning = ""

    if need_ai:
        async with ClientSession() as session:
            vision_models = await get_free_vision_models(session)
            batch_size = 8
            for start in range(0, len(need_ai), batch_size):
                chunk = need_ai[start : start + batch_size]
                for local_i, it in enumerate(chunk, 1):
                    it["local_idx"] = local_i

                ai_map, err = await analyze_batch_vision(session, vision_models, chunk)
                if err and not ai_warning:
                    ai_warning = err

                for it in chunk:
                    matched = ai_map.get(it["local_idx"])
                    if matched:
                        if len(matched) == 1 and (matched[0] in KEYCAP_DIGITS.values() or matched[0] in ARROW_MAP.values() or matched[0] in {"🔤", "❓", "❗"}):
                            it["final_emojis"] = matched
                        else:
                            if len(matched) < 3:
                                extra = fallback_diverse_emojis(it["base_emoji"], it["global_idx"])
                                for e in extra:
                                    if e not in matched and len(matched) < 4:
                                        matched.append(e)
                            it["final_emojis"] = matched[:4]
                    else:
                        it["final_emojis"] = fallback_diverse_emojis(it["base_emoji"], it["global_idx"])

                done_cnt = min(start + batch_size, len(need_ai))
                try:
                    await status_msg.edit_text(f"Распознано нейросетью: {done_cnt} из {len(need_ai)}...")
                except Exception:
                    pass
                await asyncio.sleep(1.2)

    input_stickers = []
    for it in items_data:
        em_list = it["final_emojis"] or ["✨"]
        safe_list = []
        for e in em_list:
            c = clean_emoji_token(e)
            if c and c not in safe_list:
                safe_list.append(c)
        if not safe_list:
            safe_list = ["✨"]
        input_stickers.append(
            InputSticker(
                sticker=it["sticker"].file_id,
                format=detect_format(it["sticker"]),
                emoji_list=safe_list[:4],
            )
        )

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

            await asyncio.sleep(1.1)
            if extra_idx % 20 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_str = f"\n\n⚠️ Примечание: {ai_warning}" if ai_warning else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_str}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(SERVICE_URL, timeout=15) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
            except Exception as e:
                logging.warning(f"Self-ping failed: {e}")
            await asyncio.sleep(600)

async def main():
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
