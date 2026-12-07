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
from PIL import Image, ImageDraw, ImageFont
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = 473133388
SELF_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾💋💌💘💝💖💗💓💞💕💟💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳️💣💬🗨️🗯️💭💤👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄👶🧒👦👧🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌👭👫👬💏💑👪🗣️👤👥🫂👣"
    "🐵🐒🦍🦧🐶🐕🦮🐕‍🦺🐩🐺🦊🦝🐱🐈🐈‍⬛🦁🐯🐅🐆🐴🐎🦄🦓🦌🦬🐮🐂🐃🐄🐷🐖🐗🐽🐏🐑🐐🐪🐫🦙🦒🐘🦣🦏🦛🐭🐁🐀🐹🐰🐇🐿️🦫🦔🦇🐻🐨🐼🦥🦦🦨🦘🦡🐾🦃🐔🐓🐣🐤🐥🐦🐧🕊️🦅🦆🦢🦉🦤🪶🦩🦚🦜🐸🐊🐢🦎🐍🐲🐉🦕🦖🐳🐋🐬🦭🐟🐠🐡🦈🐙🐚🐌🦋🐛🐜🐝🪲🐞🦗🪳🕷️🕸️🦂🦟🪰🪱🦠💐🌸💮🏵️🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃"
    "🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶️🫑🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊🥢🍽️🍴🥄🔪🏺"
    "🌍🌎🌏🌐🗺️🧭🏔️⛰️🌋🗻🏕️🏖️🏜️🏝️🏞️🏟️🏛️🏗️🧱🪨🪵🛖🏘️🏚️🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩️🕋⛲⛺🌁🌃🏙️🌄🌅🌆🌇🌉♨️🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎️🏍️🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣️🛤️🛢️⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳️⛴️🛥️🚢✈️🛩️🛫🛬🪂💺🚁🚟🚠🚡🛰️🚀🛸🛎️🧳⌛⏳⌚⏰⏱️⏲️🕰️🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡️☀️🌝🌞🪐⭐🌟🌠🌌☁️⛅⛈️🌤️🌥️🌦️🌧️🌨️🌩️🌪️🌫️🌬️🌀🌈🌂☂️☔⛱️⚡❄️☃️⛄☄️🔥💧🌊"
    "🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗️🎟️🎫🎖️🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸️🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹️🎰🎲🧩🧸🪅🪆♠️♥️♦️♣️♟️🃏🀄🎴🎭🖼️🎨🧵🪡🧶🪢👓🕶️🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍️🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖⛑️📿💄💍💎🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙️🎚️🎛️🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎️📞📟📠🔋🔌💻🖥️🖨️⌨️🖱️🖲️💽💾💿📀🧮🎥🎞️📽️🎬📺📷📸📹📼🔍🔎🕯️💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞️📑🔖🏷️💰🪙💴💵💶💷💸💳🧾💹✉️📧📨📩📤📥📦📫📪📬📭📮🗳️✏️✒️🖋️🖊️🖌️🖍️📝💼📁📂🗂️📅📆🗒️🗓️📇📈📉📊📋📌📍📎🖇️📏📐✂️🗃️🗄️🗑️🔒🔓🔏🔐🔑🗝️🔨🪓⛏️⚒️🛠️🗡️⚔️🔫🪃🏹🛡️🪚🔧🪛🔩⚙️🗜️⚖️🦯🔗⛓️🪝🧰🧲🪜⚗️🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏️🛋️🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰️🪦⚱️🗿🪧"
)

EMOJI_GROUPS = [
    ["😂", "🤣", "😆", "😹", "😄", "😁", "😅"],
    ["😊", "🙂", "☺️", "😇", "😌", "🥰", "🤗"],
    ["😍", "🥰", "😘", "💖", "💕", "💘", "😻"],
    ["😭", "😢", "🥺", "😥", "😿", "💔", "😞"],
    ["😡", "😠", "🤬", "💢", "😤", "👿", "🔥"],
    ["😱", "😨", "😰", "🙀", "😲", "😮", "🤯"],
    ["🤢", "🤮", "🤧", "🤒", "🤕", "😵", "🥴"],
    ["😎", "🤩", "🥳", "🤠", "😏", "🔥", "✨"],
    ["😳", "🤭", "🙈", "🫣", "😓", "😅", "😬"],
    ["🤔", "🧐", "🤨", "😐", "😑", "🙄", "😒"],
    ["😴", "🥱", "😪", "💤", "🛌", "😌", "🌙"],
    ["👍", "👏", "🙌", "🤝", "✌️", "👌", "💪"],
]

def pad_emojis(emojis: list[str], target_min: int = 5) -> list[str]:
    clean = [e for e in emojis if e in SAFE_TELEGRAM_EMOJIS]
    seen = set()
    res = []
    for e in clean:
        if e not in seen:
            seen.add(e)
            res.append(e)
    if not res:
        res = ["😊"]
        seen.add("😊")

    if len(res) < target_min:
        anchor = res[0]
        matched_group = None
        for grp in EMOJI_GROUPS:
            if anchor in grp:
                matched_group = grp
                break
        if matched_group:
            for cand in matched_group:
                if cand not in seen and cand in SAFE_TELEGRAM_EMOJIS:
                    seen.add(cand)
                    res.append(cand)
                if len(res) >= target_min:
                    break
    return res[:8]

def sanitize_emojis(raw_text: str) -> list[str]:
    cleaned = raw_text.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    seen = set()
    res = []
    for ch in cleaned:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            res.append(ch)
    return res[:8]

def extract_tgs_hints(raw_bytes: bytes) -> str:
    try:
        decompressed = gzip.decompress(raw_bytes).decode("utf-8", errors="ignore")
        data = json.loads(decompressed)
        names = []
        if isinstance(data, dict):
            if data.get("nm"):
                names.append(str(data["nm"]))
            for layer in data.get("layers", []):
                if isinstance(layer, dict) and layer.get("nm"):
                    nm = str(layer["nm"])
                    if not nm.lower().startswith(("layer", "shape", "group", "comp", "null")):
                        names.append(nm)
        return ", ".join(dict.fromkeys(names))[:120]
    except Exception:
        return ""

def render_item_preview(raw_bytes: bytes, is_tgs: bool = False) -> Image.Image:
    if is_tgs:
        hints = extract_tgs_hints(raw_bytes)
        canvas = Image.new("RGB", (180, 180), (245, 245, 245))
        draw = ImageDraw.Draw(canvas)
        label = hints if hints else "TGS ANIMATION"
        draw.text((10, 75), label[:24], fill=(30, 30, 30))
        return canvas

    img = Image.open(BytesIO(raw_bytes))
    n_frames = getattr(img, "n_frames", 1)
    if n_frames > 1:
        indices = [0, n_frames // 2, n_frames - 1]
        strip = Image.new("RGB", (360, 120), (255, 255, 255))
        for pos, frame_idx in enumerate(indices):
            img.seek(frame_idx)
            frame = img.convert("RGBA")
            bg = Image.new("RGBA", frame.size, (255, 255, 255, 255))
            comp = Image.alpha_composite(bg, frame).convert("RGB")
            comp.thumbnail((116, 116))
            strip.paste(comp, (pos * 120 + 2, 2))
        return strip

    img = img.convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))
    return Image.alpha_composite(bg, img).convert("RGB")

def build_grid_image(previews: list[Image.Image], start_num: int) -> bytes:
    cols = 2
    rows = (len(previews) + cols - 1) // cols
    cell_w, cell_h = 260, 175
    grid = Image.new("RGB", (cols * cell_w, rows * cell_h), (255, 255, 255))
    draw = ImageDraw.Draw(grid)
    try:
        font = ImageFont.load_default()
    except Exception:
        font = None

    for idx, im in enumerate(previews):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = r * cell_h
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(180, 180, 180), width=2)
        im_copy = im.copy()
        im_copy.thumbnail((cell_w - 20, cell_h - 36))
        px = x0 + (cell_w - im_copy.width) // 2
        py = y0 + 28 + (cell_h - 36 - im_copy.height) // 2
        grid.paste(im_copy, (px, py))
        draw.rectangle([x0 + 6, y0 + 5, x0 + 64, y0 + 24], fill=(20, 20, 20))
        draw.text((x0 + 12, y0 + 8), f"ITEM {start_num + idx}", fill=(255, 255, 255), font=font)

    out = BytesIO()
    grid.save(out, format="JPEG", quality=90)
    return out.getvalue()

async def get_vision_models(session: ClientSession) -> list[str]:
    preferred = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "llama-3.2-90b-vision-preview",
        "llama-3.2-11b-vision-preview",
    ]
    try:
        url = "https://api.groq.com/openai/v1/models"
        headers = {"Authorization": f"Bearer {API_KEY}"}
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                available = [m["id"] for m in data.get("data", []) if "id" in m]
                found = [m for m in preferred if m in available]
                for m in available:
                    if ("vision" in m or "llama-4" in m) and m not in found:
                        found.append(m)
                if found:
                    return found
    except Exception as e:
        logging.warning(f"Failed to fetch models: {e}")
    return preferred

async def analyze_grid_batch(
    session: ClientSession,
    models: list[str],
    previews: list[Image.Image],
    start_num: int
) -> tuple[dict[int, list[str]], str]:
    grid_bytes = build_grid_image(previews, start_num)
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    end_num = start_num + len(previews) - 1
    prompt = (
        f"This image shows a 2-column grid of {len(previews)} distinct stickers labeled ITEM {start_num} to ITEM {end_num}. "
        f"Look carefully at EACH cell individually (face expression, tears, anger, hearts, sunglasses, vomiting, sleeping, gestures, etc.). "
        f"Do NOT copy the same emojis across different emotions! "
        f"Output strictly one line per item in exact format:\n"
        f"ITEM {start_num}: <5 to 7 matching standard Unicode emojis>\n"
        f"... up to ITEM {end_num}."
    )

    last_err = ""
    for model_name in models:
        for attempt in range(4):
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
                "temperature": 0.4,
                "max_tokens": 600
            }
            try:
                async with session.post(url, json=payload, headers=headers, timeout=45) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        text = data["choices"][0]["message"]["content"]
                        text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
                        parsed = {}
                        for line in text.splitlines():
                            m = re.search(r"(?:ITEM\s*)?(\d+)\s*[:\-\)\.]\s*(.+)", line, re.IGNORECASE)
                            if m:
                                idx_val = int(m.group(1))
                                ems = sanitize_emojis(m.group(2))
                                if ems:
                                    parsed[idx_val] = pad_emojis(ems, target_min=5)
                        if len(parsed) >= max(1, len(previews) // 2):
                            return parsed, ""
                        last_err = f"{model_name}: неполный разбор ({len(parsed)}/{len(previews)})"
                        break
                    elif resp.status == 429:
                        wait_sec = 4 + attempt * 3
                        await asyncio.sleep(wait_sec)
                        last_err = f"{model_name} HTTP 429"
                        continue
                    else:
                        err_body = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {err_body[:100]}"
                        break
            except Exception as e:
                last_err = f"{model_name}: {e}"
                await asyncio.sleep(2)
    return {}, last_err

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
        "Я детально разберу каждый элемент и подберу от 5 до 8 индивидуальных смайликов по смыслу!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not API_KEY:
        await message.reply("❌ Не задан GROQ_API_KEY в настройках Render.")
        return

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
    await status_msg.edit_text(f"Загружаю {total} превью для детального анализа...")

    previews = []
    for item in sticker_set.stickers:
        file_io = BytesIO()
        if item.thumbnail:
            await bot.download(item.thumbnail, destination=file_io)
            prev = render_item_preview(file_io.getvalue(), is_tgs=False)
        else:
            await bot.download(item, destination=file_io)
            prev = render_item_preview(file_io.getvalue(), is_tgs=item.is_animated)
        previews.append(prev)

    batch_size = 6
    results_map: dict[int, list[str]] = {}
    warn_err = ""

    async with ClientSession() as session:
        models = await get_vision_models(session)
        for start_idx in range(0, total, batch_size):
            chunk = previews[start_idx:start_idx + batch_size]
            parsed, err = await analyze_grid_batch(session, models, chunk, start_idx + 1)
            results_map.update(parsed)
            if err and not warn_err:
                warn_err = err

            done_count = min(start_idx + batch_size, total)
            try:
                await status_msg.edit_text(f"Распознано нейросетью: {done_count} из {total}...")
            except Exception:
                pass
            if done_count < total:
                await asyncio.sleep(2.2)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        ems = results_map.get(idx)
        if not ems:
            fallback_base = sanitize_emojis(item.emoji or "")
            ems = pad_emojis(fallback_base if fallback_base else ["😊"], target_min=5)
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=ems
            )
        )

    await status_msg.edit_text(f"Собираю готовый набор ({total} шт.) в Telegram...")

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
            await asyncio.sleep(1.2)

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_str = f"\n⚠️ {warn_err[:120]}" if warn_err else ""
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
    while True:
        await asyncio.sleep(600)
        try:
            async with ClientSession() as session:
                async with session.get(SELF_URL, timeout=15) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
        except Exception as e:
            logging.warning(f"Self-ping failed: {e}")

async def main():
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
