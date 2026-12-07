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
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = 473133388
PUBLIC_URL = "https://podbor4ik.onrender.com"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

VALID_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦵🦿🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄💋🩸"
    "👶🧒👦👧🧑👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🐓🦃🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦦🦥🐁🐀🐿️🦔"
    "🍏🍎🍐🍊🍋🍌🍉🍇🍓🫐🍈🍒🍑🥭🍍🥥🥝🍅🍆🥑🥦🥬🥒🌶️🫑🌽🥕🫒🧄🧅🥔🍠🥐🥯🍞🥖🥨🧀🥚🍳🧈🥞🧇🥓🥩🍗🍖🦴🌭🍔🍟🍕🫓🥪🥙🧆🌮🌯🫔🥗🥘🫕🥫🍝🍜🍲🍛🍣🍱🥟🦪🍤🍙🍚🍘🍥🥠🥮🍢🍡🍧🍨🍦🥧🧁🍰🎂🍮🍭🍬🍫🍿🍩🍪🌰🥜🍯🥛🍼🫖☕🍵🧃🥤🧋🍶🍺🍻🥂🍷🥃🍸🍹🧉🍾🧊🥄🍴🍽️🥣🥡🥢🧂"
    "⚽🏀🏈⚾🥎🎾🏐🏉🥏🎱🪀🏓🏸🏒🏑🥍🏏🪃🥅⛳🪁🏹🎣🤿🥊🥋🎽🛹🛼🛷⛸️🥌🎿⛷️🏂🪂🏋️🤼🤸⛹️🤺🤾🏌️🏇🧘🏄🏊🤽🚣🧗🚵🚴🏆🥇🥈🥉🏅🎖️🏵️🎗️🎫🎟️🎪🤹🎭🩰🎨🎬🎤🎧🎼🎹🥁🪘🎷🎺🪗🎸🪕🎻🎲♟️🎯🎳🎮🎰🧩"
    "🚗🚕🚙🚌🚎🏎️🚓🚑🚒🚐🛻🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍️🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🛩️💺🛰️🚀🛸🚁🛶⛵🚤🛥️🛳️⛴️🚢⚓⛽🚧🚦🚥🚏🗺️🗿🗽🗼🏰🏯🏟️🎡🎢🎠⛲⛱️🏖️🏝️🏜️🌋⛰️🏔️🗻🏕️⛺🏠🏡🏘️🏚️🏗️🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛️⛪🕌🕍🛕🕋⛩️🛤️🛣️🗾🎑🏞️🌅🌄🌠🎇🎆🌇🌆🏙️🌃🌌🌉🌁"
    "⌚📱📲💻⌨️🖥️🖨️🖱️🖲️🕹️🗜️💽💾💿📀📼📷📸📹🎥📽️🎞️📞☎️📟📠📺📻🎙️🎚️🎛️🧭⏱️⏲️⏰🕰️⌛⏳📡🔋🔌💡🔦🕯️🪔🧯🛢️💸💵💴💶💷🪙💰💳💎⚖️🪜🧰🪛🔧🔨⚒️🛠️⛏️🪚🔩⚙️🪤🧱⛓️🧲🔫💣🧨🪓🔪🗡️⚔️🛡️🚬⚰️🪦⚱️🏺🔮📿🧿💈⚗️🔭🔬🕳️🩹🩺💊💉🩸🧬🦠🧫🧪🌡️🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🪣🧴🛎️🔑🗝️🚪🪑🛋️🛏️🛌🧸🪆🖼️🪞🪟🛍️🛒🎁🎈🎏🎀🪄🪅🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷️🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒️🗓️📆📅🗑️📇🗃️🗳️🗄️📋📁📂🗂️🗞️📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇️📐📏🧮📌📍✂️🖊️🖋️✒️🖌️🖍️📝✏️🔍🔎🔏🔐🔒🔓"
    "❤️🧡💛💚💙💜🖤🤍🤎💔❣️💕💞💓💗💖💘💝💟☮️✝️☪️🕉️☸️✡️🔯🕎☯️☦️🛐⛎♈♉♊♋♌♍♎♏♐♑♒♓🆔⚛️🉑☢️☣️📴📳🈶🈚🈸🈺🈷️✴️🆚💮🉐㊙️㊗️🈴🈵🈹🈲🅰️🅱️🆎🆑🅾️🆘❌⭕🛑⛔📛🚫💯💢♨️🚷🚯🚳🚱🔞📵🚭❗❕❓❔‼️⁉️🔅🔆〽️⚠️🚸🔱⚜️🔰♻️✅🈯💹❇️✳️❎🌐💠Ⓜ️🌀💤🏧🚾♿🅿️🈳🈂️🛂🛃🛄🛅🚹🚺🚼🚻🚮🎦📶🈁🔣ℹ️🔤🔡🔠🆖🆗🆙🆒🆕🆓0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔢#️⃣*️⃣⏏️▶️⏸️⏯️⏹️⏺️⏭️⏮️⏩⏪⏫⏬◀️🔼🔽➡️⬅️⬆️⬇️↗️↘️↙️↖️↕️↔️↪️↩️⤴️⤵️🔀🔁🔂🔄🔃🎵🎶➕➖➗✖️♾️💲💱™️©️®️👁️‍🗨️🔚🔙🔛🔝🔜〰️➰➿✔️☑️🔘🔴🟠🟡🟢🔵🟣⚫⚪🟤🔺🔻🔸🔹🔶🔷🔳🔲▪️▫️◾◽◼️◻️🟥🟧🟨🟩🟦🟪⬛⬜🟫🔈🔉🔊🔇📣📢🔔🔕🃏🀄🎴💭🗯️💬🗨️🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛🕜🕝🕞🕟🕠🕡🕢🕣🕤🕥🕦🕧"
    "🔥💥✨💫💦💨🌪️🌈☀️🌤️⛅🌥️☁️🌦️🌧️⛈️🌩️🌨️❄️☃️⛄🌬️🌊💧"
)

SIMILAR_GROUPS = [
    ["😂", "🤣", "😆", "😹", "😄", "😁", "🤭"],
    ["😊", "🙂", "☺️", "😌", "😄", "🥰", "🤗"],
    ["😍", "🥰", "😘", "💖", "💕", "💗", "💓", "❤️"],
    ["😢", "😭", "🥺", "😿", "💔", "😞", "😔"],
    ["😡", "😠", "🤬", "💢", "😤", "👿", "🔥"],
    ["😱", "😨", "😰", "🤯", "😳", "😲", "😮"],
    ["🤔", "🧐", "🤨", "🙄", "😐", "😑", "😏"],
    ["😎", "🤩", "🥳", "🔥", "✨", "💯", "👑"],
    ["👍", "👌", "👏", "🙌", "🤝", "💪", "✅"],
    ["👎", "🙅", "❌", "🚫", "💢", "😒", "🙄"],
    ["😴", "😪", "🥱", "💤", "🛌", "😌", "🌙"],
    ["🤢", "🤮", "🤧", "🤒", "🤕", "😷", "😵"],
    ["🎉", "🥳", "🎊", "✨", "🎈", "🎁", "🥂"],
    ["🔥", "💥", "⚡", "✨", "💫", "🌟", "💯"],
    ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍"],
]

def clean_emoji_list(raw_text: str) -> list[str]:
    result = []
    seen = set()
    i = 0
    while i < len(raw_text):
        ch = raw_text[i]
        pair = raw_text[i:i+2] if i + 1 < len(raw_text) else ""
        if pair in VALID_EMOJIS and pair not in seen:
            seen.add(pair)
            result.append(pair)
            i += 2
            continue
        if ch in VALID_EMOJIS and ch not in seen:
            seen.add(ch)
            result.append(ch)
        i += 1
    return result

def pad_emojis(emojis: list[str], base_emoji: str = "✨", target_min: int = 6) -> list[str]:
    res = list(emojis)
    if not res:
        clean_base = clean_emoji_list(base_emoji)
        res = clean_base if clean_base else ["✨"]
    first = res[0]
    chosen_group = None
    for grp in SIMILAR_GROUPS:
        if first in grp:
            chosen_group = grp
            break
    if not chosen_group:
        chosen_group = ["✨", "💫", "🔥", "⭐", "💎", "🎯", "⚡"]
    for item in chosen_group:
        if len(res) >= target_min:
            break
        if item not in res and item in VALID_EMOJIS:
            res.append(item)
    return res[:8]

def extract_tgs_metadata(tgs_bytes: bytes) -> str:
    try:
        raw_json = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw_json)
        names = []
        pack_nm = str(data.get("nm", "")).strip()
        if pack_nm and len(pack_nm) > 2:
            names.append(pack_nm)
        for layer in data.get("layers", []):
            nm = str(layer.get("nm", "")).strip()
            if nm and not nm.lower().startswith(("shape", "layer", "null", "comp", "pre-comp", "mask", "solid")):
                names.append(nm)
            t_data = layer.get("t", {}).get("d", {}).get("k", [])
            for kf in t_data:
                txt = str(kf.get("s", {}).get("t", "")).strip()
                if txt:
                    names.append(txt)
        unique_names = list(dict.fromkeys(names))
        return ", ".join(unique_names[:8])
    except Exception:
        return ""

def prepare_tile_image(raw_bytes: bytes, size: int = 160) -> Image.Image:
    canvas = Image.new("RGB", (size, size), (160, 160, 160))
    try:
        im = Image.open(BytesIO(raw_bytes))
        n_frames = getattr(im, "n_frames", 1)
        if n_frames > 1:
            im.seek(n_frames // 2)
        im = im.convert("RGBA")
        im.thumbnail((size - 16, size - 16), Image.Resampling.LANCZOS)
        offset = ((size - im.width) // 2, (size - im.height) // 2)
        canvas.paste(im, offset, im)
    except Exception:
        pass
    return canvas

def build_grid_image(tiles: list[Image.Image], start_num: int) -> bytes:
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    cell_w, cell_h = 180, 195
    grid = Image.new("RGB", (cols * cell_w, rows * cell_h), (120, 120, 120))
    draw = ImageDraw.Draw(grid)
    for idx, tile in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w + 10
        y0 = r * cell_h + 25
        grid.paste(tile, (x0, y0))
        label = f"#{start_num + idx}"
        draw.rectangle([x0, r * cell_h + 2, x0 + 55, r * cell_h + 23], fill=(30, 30, 30))
        draw.text((x0 + 6, r * cell_h + 6), label, fill=(255, 255, 0))
    out = BytesIO()
    grid.save(out, format="JPEG", quality=88)
    return out.getvalue()

async def analyze_batch_groq(session: ClientSession, grid_bytes: bytes, batch_items: list[dict], start_num: int) -> tuple[dict[int, list[str]], str]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    hints_lines = []
    for i, item in enumerate(batch_items):
        num = start_num + i
        meta = item.get("tgs_meta", "")
        if meta:
            hints_lines.append(f"#{num}: animation hint = {meta}")
        else:
            hints_lines.append(f"#{num}: look at cell #{num}")
    end_num = start_num + len(batch_items) - 1
    prompt = (
        "You are an expert Telegram sticker and emoji tagger. "
        "Look at the numbered grid image on grey background. "
        "For EACH cell, identify the object, letter, symbol, gesture, or emotion shown and output 6 to 8 standard Unicode emojis. "
        "Hints: " + "; ".join(hints_lines) + ". "
        "STRICT FORMAT (one line per item, no other words): "
        "#1: 🔥💥⚡✨💫🌟 | "
        f"Provide all numbers from #{start_num} to #{end_num}."
    )
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    payload = {
        "model": "meta-llama/llama-4-scout-17b-16e-instruct",
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}
            ]
        }],
        "temperature": 0.3,
        "max_tokens": 700
    }
    last_err = ""
    for attempt in range(4):
        try:
            async with session.post(url, json=payload, headers=headers, timeout=35) as resp:
                if resp.status == 429:
                    await asyncio.sleep(4 + attempt * 3)
                    last_err = "Rate limit 429"
                    continue
                if resp.status != 200:
                    txt = await resp.text()
                    last_err = f"HTTP {resp.status}: {txt[:140]}"
                    await asyncio.sleep(2)
                    continue
                data = await resp.json()
                content = data["choices"][0]["message"]["content"]
                parsed = {}
                for line in content.splitlines():
                    m = re.search(r"#?(\d+)\s*[:\-\)]\s*(.+)", line.strip())
                    if m:
                        idx_num = int(m.group(1))
                        emojis = clean_emoji_list(m.group(2))
                        if emojis:
                            parsed[idx_num] = emojis
                return parsed, ""
        except Exception as e:
            last_err = str(e)[:140]
            await asyncio.sleep(2)
    return {}, last_err

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.from_user.id != ALLOWED_USER_ID)
async def block_strangers(message: Message):
    await message.answer("⛔️ Доступ запрещён, это частный бот.")

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer("Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).")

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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю превью и метаданные...")
    items_data = []
    for item in sticker_set.stickers:
        tgs_meta = ""
        if item.is_animated:
            tgs_io = BytesIO()
            try:
                await bot.download(item, destination=tgs_io)
                tgs_meta = extract_tgs_metadata(tgs_io.getvalue())
            except Exception:
                pass
        visual_source = item.thumbnail if item.thumbnail else (None if item.is_animated or item.is_video else item)
        if visual_source:
            img_io = BytesIO()
            try:
                await bot.download(visual_source, destination=img_io)
                tile = prepare_tile_image(img_io.getvalue())
            except Exception:
                tile = Image.new("RGB", (160, 160), (160, 160, 160))
        else:
            tile = Image.new("RGB", (160, 160), (160, 160, 160))
        items_data.append({"sticker": item, "tile": tile, "tgs_meta": tgs_meta, "base_emoji": item.emoji or "✨"})
    batch_size = 6
    all_matched = []
    last_ai_error = ""
    async with ClientSession() as session:
        for start_idx in range(0, total, batch_size):
            batch = items_data[start_idx:start_idx + batch_size]
            grid_bytes = build_grid_image([b["tile"] for b in batch], start_idx + 1)
            parsed_map, err = await analyze_batch_groq(session, grid_bytes, batch, start_idx + 1)
            if err and not last_ai_error:
                last_ai_error = err
            for offset, b_item in enumerate(batch):
                num = start_idx + offset + 1
                raw_emojis = parsed_map.get(num, [])
                final_emojis = pad_emojis(raw_emojis, base_emoji=b_item["base_emoji"], target_min=6)
                all_matched.append(final_emojis)
            done = min(start_idx + batch_size, total)
            try:
                await status_msg.edit_text(f"Анализирую картинки и анимации: {done} из {total}...")
            except Exception:
                pass
            await asyncio.sleep(1.2)
    input_stickers = []
    for idx, b_item in enumerate(items_data):
        st = b_item["sticker"]
        input_stickers.append(InputSticker(sticker=st.file_id, format=detect_format(st), emoji_list=all_matched[idx]))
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
        warn_text = f"\n⚠️ Предупреждение ИИ: {last_ai_error}" if last_ai_error else ""
        await status_msg.edit_text(f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}")
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(PUBLIC_URL, timeout=10) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
            except Exception as e:
                logging.warning(f"Self-ping failed: {e}")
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
    logging.info("Podbor4ik started!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
