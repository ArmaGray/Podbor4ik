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
from aiohttp import web, ClientSession, ClientTimeout
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
APP_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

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

def normalize_tg_emoji(ch: str) -> str:
    if not ch:
        return ""
    if ch in DIGIT_KEYCAPS.values() or ch in ARROW_MAP.values():
        return ch
    if len(ch) == 1 and ch in DIGIT_KEYCAPS:
        return DIGIT_KEYCAPS[ch]
    clean = ch.replace("\ufe0f", "").replace("\ufe0e", "").replace("\u20e3", "")
    if not clean:
        return ""
    first = clean[0]
    if first in DIGIT_KEYCAPS:
        return DIGIT_KEYCAPS[first]
    cp = ord(first)
    if (
        0x1F300 <= cp <= 0x1FAFF
        or 0x2600 <= cp <= 0x27BF
        or 0x2300 <= cp <= 0x23FF
        or 0x2B00 <= cp <= 0x2BFF
        or 0x2190 <= cp <= 0x21FF
    ):
        if first in ("\u2b06", "\u2b07", "\u2b05", "\u27a1", "\u2197", "\u2198", "\u2199", "\u2196", "\u2764", "\u2705", "\u2753", "\u2757", "\u2728", "\u2b50", "\u26a1", "\u2708"):
            return first + "\ufe0f"
        return first
    return ""

def extract_emoji_tokens(text: str) -> list[str]:
    tokens = []
    i = 0
    while i < len(text):
        if i + 2 < len(text) and text[i] in DIGIT_KEYCAPS and text[i+1:i+3] == "\ufe0f\u20e3":
            tokens.append(text[i:i+3])
            i += 3
            continue
        if i + 1 < len(text) and text[i] in DIGIT_KEYCAPS and text[i+1] == "\u20e3":
            tokens.append(text[i] + "\ufe0f\u20e3")
            i += 2
            continue
        norm = normalize_tg_emoji(text[i])
        if norm and norm not in tokens:
            tokens.append(norm)
        i += 1
    return tokens

def analyze_tgs_metadata(tgs_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotation": None}
    try:
        raw = gzip.decompress(tgs_bytes)
        data = json.loads(raw.decode("utf-8", errors="ignore"))
        def walk(node):
            if isinstance(node, dict):
                if "t" in node and isinstance(node["t"], dict):
                    d = node["t"].get("d", {})
                    if isinstance(d, dict) and isinstance(d.get("k"), list):
                        for kf in d["k"]:
                            txt = kf.get("s", {}).get("t", "")
                            if txt and txt.strip():
                                info["texts"].append(txt.strip())
                nm = node.get("nm")
                if isinstance(nm, str) and nm.strip():
                    low = nm.strip().lower()
                    if not re.match(r"^(layer|shape|group|path|stroke|fill|transform|comp|pre-comp|null|solid|mask|trim|merge)\s*\d*$", low):
                        info["names"].append(nm.strip())
                ks = node.get("ks")
                if isinstance(ks, dict) and "r" in ks:
                    r_val = ks["r"]
                    if isinstance(r_val, dict) and isinstance(r_val.get("k"), (int, float)):
                        info["rotation"] = float(r_val["k"])
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for item in node:
                    walk(item)
        walk(data)
    except Exception:
        pass
    return info

def render_gray_card(img_bytes: bytes, idx: int) -> Image.Image:
    card = Image.new("RGB", (180, 200), (160, 160, 160))
    draw = ImageDraw.Draw(card)
    draw.rectangle([0, 0, 179, 199], outline=(90, 90, 90), width=2)
    draw.text((8, 4), f"#{idx}", fill=(20, 20, 20))
    try:
        im = Image.open(BytesIO(img_bytes)).convert("RGBA")
        im.thumbnail((148, 148), Image.Resampling.LANCZOS)
        x = (180 - im.width) // 2
        y = 28 + (160 - im.height) // 2
        card.paste(im, (x, y), im)
    except Exception:
        draw.text((40, 90), "NO_IMG", fill=(50, 50, 50))
    return card

def build_grid_image(cards: list[Image.Image]) -> bytes:
    cols = 4
    rows = (len(cards) + cols - 1) // cols
    grid = Image.new("RGB", (cols * 180, rows * 200), (140, 140, 140))
    for i, c in enumerate(cards):
        r = i // cols
        col = i % cols
        grid.paste(c, (col * 180, r * 200))
    out = BytesIO()
    grid.save(out, format="JPEG", quality=88)
    return out.getvalue()

def classify_from_meta(meta: dict, base_emoji: str) -> list[str] | None:
    texts = [t.strip() for t in meta.get("texts", []) if t.strip()]
    names = " ".join(meta.get("names", [])).lower()
    rot = meta.get("rotation")

    for t in texts:
        if t in DIGIT_KEYCAPS:
            return [DIGIT_KEYCAPS[t]]
        if len(t) == 1 and t.isalpha():
            return ["\U0001f524"]
        if t == "?":
            return ["\u2753"]
        if t == "!":
            return ["\u2757"]

    if "arrow" in names or base_emoji in ("\u2b06\ufe0f", "\u2b07\ufe0f", "\u2b05\ufe0f", "\u27a1\ufe0f", "\u2b06", "\u2b07", "\u2b05", "\u27a1"):
        if "left" in names:
            return [ARROW_MAP["left"]]
        if "right" in names:
            return [ARROW_MAP["right"]]
        if "up" in names:
            return [ARROW_MAP["up"]]
        if "down" in names:
            return [ARROW_MAP["down"]]
        if rot is not None:
            deg = rot % 360
            if 45 <= deg < 135:
                return [ARROW_MAP["down"]]
            if 135 <= deg < 225:
                return [ARROW_MAP["left"]]
            if 225 <= deg < 315:
                return [ARROW_MAP["up"]]
            return [ARROW_MAP["right"]]

    return None

async def vision_batch_openrouter(session: ClientSession, grid_bytes: bytes, items_info: list[dict]) -> tuple[dict[int, list[str]], str]:
    api_url = "https://" + "openrouter.ai" + "/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": APP_URL,
        "X-Title": "Podbor4ikBot",
    }

    hints = []
    for it in items_info:
        h = f"#{it['num']}: base={it['base']}"
        if it["texts"]:
            h += f", text={','.join(it['texts'][:2])}"
        if it["names"]:
            h += f", layer={','.join(it['names'][:2])}"
        hints.append(h)

    prompt = (
        "You see a numbered grid of sticker/emoji icons (#1, #2, ...) on a gray background.\n"
        "Look closely at EACH numbered icon visually and use hints if helpful:\n"
        + "\n".join(hints) + "\n\n"
        "Strict rules for each item:\n"
        "1. If the icon is a single letter (A-Z, А-Я): output ONLY 🔤\n"
        "2. If the icon is a digit 0-9: output ONLY its keycap digit (0️⃣, 1️⃣, 2️⃣, 3️⃣, 4️⃣, 5️⃣, 6️⃣, 7️⃣, 8️⃣, 9️⃣) or 🔟 for 10.\n"
        "3. If the icon is an arrow: output ONLY 1 arrow pointing in the exact visual direction (⬆️, ⬇️, ⬅️, ➡️, ↗️, ↘️, ↙️, ↖️).\n"
        "4. If the icon is ? or !: output ONLY ❓ or ❗.\n"
        "5. For ANY other object, character, symbol, or emotion (house, butterfly, spider, camera, rocket, heart, VPN, PRO, 404, SOLD, face, animal, etc.): output 3 to 4 distinct relevant standard Unicode emojis that accurately match what is drawn.\n"
        "Format strictly one line per item:\n"
        "#1: emojis\n#2: emojis\nNo extra words or explanations."
    )

    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    models = [
        "google/gemini-2.0-flash-lite-preview-02-05:free",
        "google/gemini-2.0-flash-exp:free",
        "qwen/qwen2.5-vl-72b-instruct:free",
        "meta-llama/llama-3.2-11b-vision-instruct:free",
        "openrouter/free",
    ]

    last_err = ""
    for model_name in models:
        payload = {
            "model": model_name,
            "temperature": 0.2,
            "max_tokens": 500,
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
                async with session.post(api_url, json=payload, headers=headers, timeout=ClientTimeout(total=35)) as resp:
                    if resp.status == 429:
                        last_err = f"{model_name}: HTTP 429"
                        await asyncio.sleep(3)
                        continue
                    if resp.status != 200:
                        txt = await resp.text()
                        last_err = f"{model_name}: HTTP {resp.status} {txt[:80]}"
                        break
                    data = await resp.json()
                    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                    if not content:
                        last_err = f"{model_name}: empty response"
                        break
                    parsed = {}
                    for line in content.splitlines():
                        m = re.match(r"^\s*#?(\d+)\s*[:\-\)]\s*(.+)$", line.strip())
                        if m:
                            idx_num = int(m.group(1))
                            ems = extract_emoji_tokens(m.group(2))
                            if ems:
                                parsed[idx_num] = ems[:4]
                    if parsed:
                        return parsed, ""
                    last_err = f"{model_name}: unparsed output"
                    break
            except Exception as e:
                last_err = f"{model_name}: {str(e)[:60]}"
                await asyncio.sleep(1)

    return {}, last_err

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
            "Я сделаю копию с чистым названием, рассмотрю каждый элемент через Vision AI и подберу точные смайлики!"
        )
        return

    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", text)
    if not match:
        await message.answer("Пришлите ссылку на набор эмодзи или стикеров.")
        return

    if not OPENROUTER_API_KEY:
        await message.answer("❌ Не задан OPENROUTER_API_KEY в настройках Render.")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Читаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"Не удалось загрузить набор: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Загружаю и подготавливаю элементы: 0 из {total}...")

    items_data = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        meta = {"texts": [], "names": [], "rotation": None}
        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                meta = analyze_tgs_metadata(tgs_io.getvalue())
            except Exception:
                pass

        thumb = item.thumbnail if item.thumbnail else item
        img_io = BytesIO()
        try:
            await bot.download(thumb, destination=img_io)
            img_bytes = img_io.getvalue()
        except Exception:
            img_bytes = b""

        base_em = normalize_tg_emoji(item.emoji or "😀") or "😀"
        direct = classify_from_meta(meta, base_em)
        items_data.append({
            "idx": idx,
            "item": item,
            "base": base_em,
            "meta": meta,
            "img_bytes": img_bytes,
            "emojis": direct,
        })
        if idx % 25 == 0 or idx == total:
            try:
                await status_msg.edit_text(f"Подготовлено элементов: {idx} из {total}...")
            except Exception:
                pass

    to_vision = [it for it in items_data if not it["emojis"]]
    batch_size = 8
    warn_err = ""

    async with ClientSession() as session:
        for start in range(0, len(to_vision), batch_size):
            chunk = to_vision[start:start + batch_size]
            cards = []
            batch_meta = []
            for local_i, it in enumerate(chunk, 1):
                cards.append(render_gray_card(it["img_bytes"], local_i))
                batch_meta.append({
                    "num": local_i,
                    "base": it["base"],
                    "texts": it["meta"]["texts"],
                    "names": it["meta"]["names"],
                })
            grid_jpg = build_grid_image(cards)
            res_map, err = await vision_batch_openrouter(session, grid_jpg, batch_meta)
            if err and not warn_err:
                warn_err = err

            for local_i, it in enumerate(chunk, 1):
                if local_i in res_map and res_map[local_i]:
                    it["emojis"] = res_map[local_i]
                else:
                    it["emojis"] = [it["base"]]

            done_cnt = min(start + batch_size, len(to_vision))
            try:
                await status_msg.edit_text(f"Vision AI анализирует картинки: {done_cnt} из {len(to_vision)}...")
            except Exception:
                pass
            await asyncio.sleep(1.2)

    input_stickers = []
    for it in items_data:
        final_ems = [e for e in (it["emojis"] or [it["base"]]) if e]
        if not final_ems:
            final_ems = ["😀"]
        input_stickers.append(
            InputSticker(
                sticker=it["item"].file_id,
                format=detect_format(it["item"]),
                emoji_list=final_ems[:4],
            )
        )

    bot_info = await bot.get_me()
    new_pack_name = f"pack_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = sticker_set.title[:64]

    try:
        await status_msg.edit_text(f"Собираю готовый набор ({total} шт.)...")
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
            await asyncio.sleep(0.35)
            if extra_idx % 25 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в набор: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n⚠️ Примечание Vision: {warn_err}" if warn_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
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
                async with session.get(APP_URL, timeout=ClientTimeout(total=10)):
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
