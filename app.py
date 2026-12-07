import asyncio
import base64
import gzip
import json
import logging
import os
import re
import time
from io import BytesIO
from aiohttp import web, ClientSession
from PIL import Image, ImageDraw
from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_KEY = (
    os.environ.get("GROQ_API_KEY", "").strip()
    or os.environ.get("OPENROUTER_API_KEY", "").strip()
)
ALLOWED_USER_ID = 473133388
RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐✋🖖👌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🦷🦴👀👁👅👄"
    "💋💘💝💖💗💓💞💕💌💟❣️💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳💣💬👁️‍🗨️🗨🗯💭💤"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🦟🦗🕷🕸🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🐘🦛🦏🐪🐫🦒🦘🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐓🦃🦚🦜🦢🦩🕊🐇🦝🦨🦡🦦🦥🐁🐀🐿🦔"
    "🍏🍎🍐🍊🍋🍌🍉🍇🍓🍈🍒🍑🥭🍍🥥🥝🍅🍆🥑🥦🥬🥒🌶🌽🥕🧄🧅🥔🍠🥐🥯🍞🥖🥨🧀🥚🍳🧈🥞🧇🥓🥩🍗🍖🦴🌭🍔🍟🍕🥪🥙🧆🌮🌯🥗🥘🥫🍝🍜🍲🍛🍣🍱🥟🦪🍤🍙🍚🍘🍥🥠🥮🍢🍡🍧🍨🍦🥧🧁🍰🎂🍮🍭🍬🍫🍿🍩🍪🌰🥜🍯🥛🍼☕️🍵🧃🥤🍶🍺🍻🥂🍷🥃🍸🍹🧉🍾🧊"
    "⚽️🏀🏈⚾️🥎🎾🏐🏉🥏🎱🪀🏓🏸🏒🏑🥍🏏🥅⛳️🪁🏹🎣🤿🥊🥋🎽🛹🛷⛸🥌🎿⛷🏂🏋️‍♀️🏋️‍♂️🤼‍♀️🤼‍♂️🤸‍♀️🤸‍♂️⛹️‍♀️⛹️‍♂️🤺🤾‍♀️🤾‍♂️🏌️‍♀️🏌️‍♂️🏇🧘‍♀️🧘‍♂️🏄‍♀️🏄‍♂️🏊‍♀️🏊‍♂️🤽‍♀️🤽‍♂️🚣‍♀️🚣‍♂️🧗‍♀️🧗‍♂️🚵‍♀️🚵‍♂️🚴‍♀️🚴‍♂️🏆🥇🥈🥉🏅🎖🏵🎗🎫🎟🎪🤹‍♀️🤹‍♂️🎭🩰🎨🎬🎤🎧🎼🎹🥁🎷🎺🎸🪕🎻🎲♟🎯🎳🎮🎰🧩"
    "🚗🚕🚙🚌🚎🏎🚓🚑🚒🚐🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🛩💺🛰🚀🛸🚁🛶⛵️🚤🛥🛳⛴🚢⚓️⛽️🚧🚦🚥🚏🗺🗿🗽🗼🏰🏯🏟🎡🎢🎠⛲️⛱🏖🏝🏜🌋⛰🏔🗻🏕⛺️🏠🏡🏘🏚🏗🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛⛪️🕌🕍🛕🕋⛩🛤🛣🗾🎑🏞🌅🌄🌠🎇🎆🌇🌆🏙🌃🌌🌉🌁"
    "⌚️📱📲💻⌨️🖥🖨🖱🖲🕹🗜💽💾💿📀📼📷📸📹🎥📽🎞📞☎️📟📠📺📻🎙🎚🎛🧭⏱⏲⏰🕰⌛️⏳📡🔋🔌💡🔦🕯🪔🧯🛢💸💵💴💶💷💰💳💎⚖️🧰🔧🔨⚒🛠⛏🔩⚙️🧱⛓🧲🔫💣🧨🪓🔪🗡⚔️🛡🚬⚰️⚱️🏺🔮📿🧿💈⚗️🔭🔬🕳🩹🩺💊💉🧬🦠🧫🧪🌡🧹🧺🧻🚽🚰🚿🛁🛀🧼🪒🧽🧴🛎🔑🗝🚪🪑🛋🛏🛌🧸🖼🛍🛒🎁🎈🎏🎀🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒🗓📆📅🗑📇🗃🗳🗄📋📁📂🗂🗞📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇📐📏🧮📌📍✂️🖊🖋✒️🖌🖍📝✏️🔍🔎🔏🔐🔒🔓"
    "☀️🌤⛅️🌥☁️🌦🌧⛈🌩🌨❄️☃️⛄️🌬💨💧💦☔️☂️🌊🌫"
    "🍏🔥✨🌟💫⭐️🌈☀️🌙🌎🌍🌏🪐⚡️❄️💧🌊🍀🌸🌺🌻🌹🌷🌱🌲🌳🌴🌵🌾🌿🍁🍂🍃"
    "🎵🎶➕➖➗✖️💲💱™️©️®️〰️➰➿🔚🔙🔛🔝🔜✔️☑️🔘🔴🟠🟡🟢🔵🟣⚫️⚪️🟤🔺🔻🔸🔹🔶🔷🔳🔲▪️▫️◾️◽️◼️◻️🟥🟧🟨🟩🟦🟪⬛️⬜️🟫🔈🔇🔉🔊🔔🔕📣📢👁️‍🗨️♠️♣️♥️♦️🃏🎴🀄️🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛"
)

EMOJI_GROUPS = [
    ["😂", "🤣", "😆", "😹", "😅", "😄"],
    ["😊", "🙂", "☺️", "😇", "😌", "🥰"],
    ["😍", "🥰", "😘", "💖", "💕", "❤️", "😻"],
    ["😭", "😢", "😥", "🥺", "😿", "💔", "😞"],
    ["😡", "😠", "🤬", "💢", "😤", "👿"],
    ["😱", "😨", "😰", "🤯", "😲", "😮", "😳"],
    ["😎", "🤩", "🔥", "✨", "💯", "🥳", "💪"],
    ["🤔", "🤨", "🧐", "😕", "🙄", "😒"],
    ["😴", "😪", "🥱", "🤤", "🛌"],
    ["🤢", "🤮", "🤧", "🤒", "🤕", "😷"],
    ["👍", "👌", "✌️", "🤞", "👏", "🙌", "🙏"],
    ["🎉", "🎊", "🥳", "🎈", "🎁", "🥂"],
    ["🐱", "🐶", "🐰", "🦊", "🐻", "🐼", "🐨"],
    ["🌸", "🌺", "🌻", "🌹", "🌷", "🍀", "✨"],
    ["✈️", "🚀", "🚗", "🌍", "🏖", "☀️", "🌈"],
    ["💲", "💰", "💸", "💎", "📈", "💳"],
    ["🌀", "💫", "⚡️", "🔥", "💧", "❄️", "🌟"],
    ["🔤", "🔠", "🔡", "🅰️", "🅱️", "🅾️", "ℹ️", "💬", "📝", "✏️"],
]

FALLBACK_POOL = ["✨", "🔥", "💫", "🌟", "💯", "🎉", "❤️", "👍"]

def extract_safe_emojis(text: str) -> list[str]:
    clean = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    clean = clean.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    seen = set()
    res = []
    for ch in clean:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            res.append(ch)
    return res

def pad_emojis(emojis: list[str], seed_idx: int = 0) -> list[str]:
    res = list(dict.fromkeys(emojis))
    if len(res) >= 5:
        return res[:8]
    anchor = res[0] if res else None
    chosen_group = None
    if anchor:
        for grp in EMOJI_GROUPS:
            if anchor in grp:
                chosen_group = grp
                break
    if not chosen_group:
        chosen_group = EMOJI_GROUPS[seed_idx % len(EMOJI_GROUPS)]
    for candidate in chosen_group:
        if candidate not in res and candidate in SAFE_TELEGRAM_EMOJIS:
            res.append(candidate)
        if len(res) >= 6:
            break
    for candidate in FALLBACK_POOL:
        if candidate not in res and candidate in SAFE_TELEGRAM_EMOJIS:
            res.append(candidate)
        if len(res) >= 5:
            break
    return res[:8]

def render_sticker_frame(raw_bytes: bytes, is_tgs: bool = False) -> tuple[Image.Image, str]:
    hint = ""
    if is_tgs:
        try:
            decompressed = gzip.decompress(raw_bytes)
            lottie = json.loads(decompressed.decode("utf-8", errors="ignore"))
            names = []
            if isinstance(lottie, dict):
                if lottie.get("nm"):
                    names.append(str(lottie["nm"]))
                for layer in lottie.get("layers", [])[:12]:
                    nm = str(layer.get("nm", "")).strip()
                    if nm and not nm.lower().startswith(("layer", "shape", "null", "comp", "precomp", "solid", "group")):
                        names.append(nm)
            if names:
                hint = ", ".join(dict.fromkeys(names))[:120]
        except Exception:
            pass
        img = Image.new("RGBA", (160, 160), (160, 160, 160, 255))
        return img, hint

    try:
        im = Image.open(BytesIO(raw_bytes))
        n_frames = getattr(im, "n_frames", 1)
        if n_frames > 1:
            indices = sorted(list({0, n_frames // 2, n_frames - 1}))
            frames = []
            for fi in indices:
                im.seek(fi)
                fr = im.convert("RGBA").resize((120, 120), Image.Resampling.LANCZOS)
                bg = Image.new("RGBA", (120, 120), (160, 160, 160, 255))
                bg.paste(fr, (0, 0), fr)
                frames.append(bg)
            strip = Image.new("RGBA", (120 * len(frames), 120), (160, 160, 160, 255))
            for idx_f, fr in enumerate(frames):
                strip.paste(fr, (idx_f * 120, 0))
            return strip.resize((160, 160), Image.Resampling.LANCZOS), hint
        else:
            fr = im.convert("RGBA").resize((160, 160), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (160, 160), (160, 160, 160, 255))
            bg.paste(fr, (0, 0), fr)
            return bg, hint
    except Exception:
        return Image.new("RGBA", (160, 160), (160, 160, 160, 255)), hint

def build_collage(items_data: list[tuple[int, Image.Image, str]]) -> tuple[bytes, str]:
    cols = 3
    rows = (len(items_data) + cols - 1) // cols
    cell_w, cell_h = 180, 205
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (160, 160, 160))
    draw = ImageDraw.Draw(canvas)
    hints_lines = []

    for idx_in_grid, (num, img, hint) in enumerate(items_data):
        r = idx_in_grid // cols
        c = idx_in_grid % cols
        x0 = c * cell_w
        y0 = r * cell_h
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(90, 90, 90), width=2)
        draw.rectangle([x0 + 4, y0 + 4, x0 + 54, y0 + 28], fill=(20, 20, 20))
        draw.text((x0 + 10, y0 + 8), f"#{num}", fill=(255, 255, 255))
        canvas.paste(img.convert("RGB"), (x0 + 10, y0 + 34))
        if hint:
            hints_lines.append(f"#{num}: {hint}")

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return out.getvalue(), "\n".join(hints_lines)

async def get_vision_models(session: ClientSession) -> list[str]:
    if not API_KEY:
        return []
    url = "https://api.groq.com" + "/openai/v1/models"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                all_ids = [m["id"] for m in data.get("data", []) if "id" in m]
                preferred_exact = [
                    "meta-llama/llama-4-scout-17b-16e-instruct",
                    "meta-llama/llama-4-maverick-17b-128e-instruct",
                ]
                chosen = [m for m in preferred_exact if m in all_ids]
                if not chosen:
                    for mid in all_ids:
                        low = mid.lower()
                        if "llama-4" in low and ("scout" in low or "maverick" in low):
                            chosen.append(mid)
                if chosen:
                    logging.info(f"Selected Groq vision models: {chosen}")
                    return chosen
    except Exception as e:
        logging.error(f"Models list error: {e}")
    return ["meta-llama/llama-4-scout-17b-16e-instruct"]

async def analyze_grid_batch(
    session: ClientSession,
    models: list[str],
    batch: list[tuple[int, Image.Image, str]]
) -> tuple[dict[int, list[str]], str]:
    if not API_KEY:
        return {}, "Не задан GROQ_API_KEY в Render!"

    grid_bytes, hints_text = await asyncio.to_thread(build_collage, batch)
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    nums = [num for num, _, _ in batch]
    nums_str = ", ".join(str(n) for n in nums)

    url = "https://api.groq.com" + "/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    extra_hints = f"\nAnimation layer names:\n{hints_text}\n" if hints_text else ""
    prompt = (
        f"This image shows {len(nums)} numbered stickers/icons labeled #{nums_str} on a gray background. "
        f"Look closely at EACH icon's exact symbol, letter, object, or facial expression.{extra_hints}\n"
        f"For EVERY single number ({nums_str}), output a line in format:\n"
        f"NUMBER: 6_MATCHING_UNICODE_EMOJIS\n"
        f"Rules:\n"
        f"- Match the exact meaning of each icon (e.g. airplane -> ✈️🛫🚀🌍, dollar -> 💲💰💸💎, checkmark -> ✔️☑️👍💯, heart -> ❤️💕💖🥰, letter A -> 🅰️🔤📝✏️, cyclone/swirl -> 🌀💫🌪🌊, flame -> 🔥💥⚡️✨).\n"
        f"- Give DIFFERENT emojis for DIFFERENT icons! Never repeat the same line for all icons.\n"
        f"- Output ONLY lines like '1: 😀😄😁😆😂🤣' with NO words or explanations."
    )

    last_err = ""
    for attempt in range(4):
        for model_name in models:
            payload = {
                "model": model_name,
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
                        ]
                    }
                ],
                "temperature": 0.3,
                "max_tokens": 500
            }
            try:
                async with session.post(url, json=payload, headers=headers, timeout=35) as resp:
                    if resp.status == 429:
                        last_err = f"{model_name}: HTTP 429 (Rate Limit)"
                        await asyncio.sleep(5 + attempt * 3)
                        continue
                    if resp.status != 200:
                        err_text = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {err_text[:100]}"
                        continue
                    data = await resp.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed: dict[int, list[str]] = {}
                    for line in content.splitlines():
                        m = re.match(r"^\s*#?(\d+)\s*[:\-\)\.]\s*(.+)$", line.strip())
                        if m:
                            item_num = int(m.group(1))
                            ems = extract_safe_emojis(m.group(2))
                            if ems:
                                parsed[item_num] = pad_emojis(ems, item_num)
                    if len(parsed) >= max(1, len(nums) // 2):
                        return parsed, ""
                    last_err = f"Неполный разбор: {len(parsed)}/{len(nums)}"
            except Exception as e:
                last_err = str(e)
        await asyncio.sleep(3)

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
    if text == "/start":
        await message.answer(
            "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
            "Я рассмотрю каждый элемент (включая анимации, буквы и иконки) и подберу по 5–8 точных смайликов!"
        )
        return

    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", text)
    if not match:
        await message.reply("Пришлите ссылку вида t.me/addemoji/... или t.me/addstickers/...")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Читаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"Не удалось загрузить пак. Ошибка: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Загружаю {total} элементов для распознавания...")

    items_for_ai: list[tuple[int, Image.Image, str]] = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        try:
            file_io = BytesIO()
            use_tgs = False
            if item.is_video and item.thumbnail:
                await bot.download(item.thumbnail, destination=file_io)
            elif item.is_animated:
                if item.thumbnail:
                    await bot.download(item.thumbnail, destination=file_io)
                else:
                    await bot.download(item, destination=file_io)
                    use_tgs = True
            else:
                target = item.thumbnail if item.thumbnail else item
                await bot.download(target, destination=file_io)

            img_obj, hint = await asyncio.to_thread(render_sticker_frame, file_io.getvalue(), use_tgs)
            items_for_ai.append((idx, img_obj, hint))
        except Exception:
            items_for_ai.append((idx, Image.new("RGBA", (160, 160), (160, 160, 160, 255)), ""))

    batch_size = 6
    batches = [items_for_ai[i:i + batch_size] for i in range(0, total, batch_size)]
    await status_msg.edit_text(f"Анализирую картинки ({len(batches)} групп по {batch_size} шт.)...")

    all_matched: dict[int, list[str]] = {}
    first_err = ""

    async with ClientSession() as session:
        models = await get_vision_models(session)
        for b_idx, batch in enumerate(batches, 1):
            parsed, err = await analyze_grid_batch(session, models, batch)
            all_matched.update(parsed)
            if err and not first_err:
                first_err = err
            if b_idx < len(batches):
                await asyncio.sleep(2.5)
            if b_idx % 2 == 0 or b_idx == len(batches):
                try:
                    await status_msg.edit_text(
                        f"Распознано ИИ: {min(b_idx * batch_size, total)} из {total}..."
                    )
                except Exception:
                    pass

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        if idx in all_matched and all_matched[idx]:
            emojis = all_matched[idx]
        else:
            base = extract_safe_emojis(item.emoji or "")
            emojis = pad_emojis(base, idx)
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=emojis
            )
        )

    await status_msg.edit_text("Собираю готовый набор в Telegram...")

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
            await asyncio.sleep(1.0)

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n⚠️ {first_err[:120]}" if first_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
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
                async with session.get(RENDER_URL, timeout=10) as resp:
                    logging.info(f"Self-ping {RENDER_URL}: {resp.status}")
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
