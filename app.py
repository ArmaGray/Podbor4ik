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
API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾🙈🙉🙊💋💌💘💝💖💗💓💞💕💟❣💔❤🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳💣💬👁🗨🗯💭💤👋🤚🖐✋🖖👌🤏✌🤞🤟🤘🤙👈👉👆🖕👇☝👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🦷🦴👀👁👅👄👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌👭👫👬💏💑👪🗣👤👥👣🦰🦱🦳🦲🐵🐒🦍🦧🐶🐕🦮🐕‍🦺🐩🐺🦊🦝🐱🐈🦁🐯🐅🐆🐴🐎🦄🦓🦌🐮🐂🐃🐄🐷🐖🐗🐽🐏🐑🐐🐪🐫🦙🦒🐘🦏🦛🐭🐁🐀🐹🐰🐇🐿🦔🦇🐻🐨🐼🦥🦦🦨🦘🦡🐾🦃🐔🐓🐣🐤🐥🐦🐧🕊🦅🦆🦢🦉🦩🦚🦜🐸🐊🐢🦎🐍🐲🐉🦕🦖🐳🐋🐬🐟🐠🐡🦈🐙🐚🐌🦋🐛🐜🐝🐞🦗🕷🕸🦂🦟🦠💐🌸💮🏵🌹🥀🌺🌻🌼🌷🌱🌲🌳🌴🌵🌾🌿☘🍀🍁🍂🍃🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🥝🍅🥥🥑🍆🥔🥕🌽🌶🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🥙🧆🥚🍳🥘🍲🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧃🧉🧊🥢🍽🍴🥄🔪🏺🌍🌎🌏🌐🗺🗾🧭🏔⛰🌋🗻🏕🏖🏜🏝🏞🏟🏛🏗🧱🏘🏚🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩🕋⛲⛺🌁🌃🏙🌄🌅🌆🌇🌉♨🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🚚🚛🚜🏎🏍🛵🦽🦼🛺🚲🛴🛹🚏🛣🛤🛢⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳⛴🛥🚢✈🛩🛫🛬🪂💺🚁🚟🚠🚡🛰🚀🛸🛎🧳⌛⏳⌚⏰⏱⏲🕰🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡☀🌝🌞🪐⭐🌟🌠🌌☁⛅⛈🌤🌥🌦🌧🌨🌩🌪🌫🌬🌀🌈🌂☂☔⛱⚡❄☃⛄☄🔥💧🌊🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗🎟🎫🎖🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🧿🎮🕹🎰🎲🧩🧸♠♥♦♣♟🃏🀄🎴🎭🖼🎨🧵🧶👓🕶🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍🎒👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢⛑📿💄💍💎🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙🎚🎛🎤🎧📻🎷🎸🎹🎺🎻🪕🥁📱📲☎📞📟📠🔋🔌💻🖥🖨⌨🖱🖲💽💾💿📀🧮🎥🎞📽🎬📺📷📸📹📼🔍🔎🕯💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞📑🔖🏷💰💴💵💶💷💸💳🧾💹✉📧📨📩📤📥📦📫📪📬📭📮🗳✏✒🖋🖊🖌🖍📝💼📁📂🗂📅📆🗒🗓📇📈📉📊📋📌📍📎🖇📏📐✂🗃🗄🗑🔒🔓🔏🔐🔑🗝🔨🪓⛏⚒🛠🗡⚔🔫🏹🛡🔧🔩⚙🗜⚖🦯🔗⛓🧰🧲⚗🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛏🛋🪑🚽🚿🛁🪒🧴🧷🧹🧺🧻🧼🧽🧯🛒🚬⚰⚱🗿🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢☣⬆↗➡↘⬇↙⬅↖↕↔↩↪⤴⤵🔃🔄🔙🔚🔛🔜🔝🛐⚛🕉✡☸☯✝☦☪☮🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶⏩⏭⏯◀⏪⏮🔼⏫🔽⏬⏸⏹⏺⏏🎦🔅🔆📶📳📴♀♂⚧✖➕➖➗♾‼⁉❓❔❕❗〰💱💲⚕♻⚜🔱📛🔰⭕✅☑✔❌❎➰➿〽✳✴❇©®™🔟🔠🔡🔢🔣🔤🅰🆎🅱🆑🆒🆓ℹ🆔Ⓜ🆕🆖🅾🆗🅿🆘🆙🆚🈁🈂🈷🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗㊙🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼◻◾◽▪▫🔶🔷🔸🔹🔺🔻💠🔘🔲🔳🏁🚩🏴🏳🏳️‍🌈🏴‍☠️"
)

EMOJI_GROUPS = {
    "😂": ["😂", "🤣", "😆", "😹", "😄", "😁", "😅"],
    "🤣": ["🤣", "😂", "😆", "😹", "😄", "😁", "😅"],
    "😆": ["😆", "😂", "🤣", "😄", "😁", "😀", "😃"],
    "😊": ["😊", "☺️", "🙂", "😄", "😁", "🥰", "🤗"],
    "🥰": ["🥰", "😍", "😘", "💖", "💕", "💗", "💓"],
    "😍": ["😍", "🥰", "🤩", "😘", "💖", "💕", "❤️"],
    "😘": ["😘", "🥰", "😍", "😗", "😙", "💋", "💕"],
    "😭": ["😭", "😢", "😥", "🥺", "😿", "💔", "😞"],
    "😢": ["😢", "😭", "😥", "🥺", "😔", "😟", "💔"],
    "🥺": ["🥺", "😢", "😭", "🥹", "😟", "😔", "💕"],
    "😡": ["😡", "😠", "🤬", "💢", "😤", "👿", "🔥"],
    "😠": ["😠", "😡", "🤬", "😤", "💢", "😒", "🙄"],
    "😱": ["😱", "😨", "😰", "🤯", "😲", "😮", "😳"],
    "😳": ["😳", "🤭", "🙈", "😮", "😲", "🥺", "😊"],
    "🤔": ["🤔", "🧐", "🤨", "🙄", "😐", "💭", "❓"],
    "😎": ["😎", "🤩", "🔥", "😏", "👌", "🤘", "✨"],
    "🥳": ["🥳", "🎉", "🎊", "🎈", "🤩", "😄", "🥂"],
    "😴": ["😴", "😪", "🥱", "💤", "😌", "🌙", "🛏️"],
    "🤢": ["🤢", "🤮", "😵", "🥴", "🤒", "😷", "💀"],
    "🤮": ["🤮", "🤢", "😵", "🥴", "🤒", "💀", "💩"],
    "❤️": ["❤️", "💖", "💕", "💗", "💓", "💞", "🥰"],
    "👍": ["👍", "👌", "👏", "🙌", "🤝", "💪", "🔥"],
    "🔥": ["🔥", "💥", "✨", "⚡", "🤩", "😎", "💯"],
}

DEFAULT_FALLBACK_POOL = ["😊", "😄", "😁", "🙂", "✨", "👍", "💫"]

def filter_safe_emojis(text: str) -> list[str]:
    clean = text.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    seen = set()
    res = []
    for ch in clean:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            res.append(ch)
    return res

def pad_emojis(emojis: list[str], fallback_base: str = "😊", target_min: int = 5) -> list[str]:
    result = list(dict.fromkeys(emojis))
    if not result:
        base_clean = filter_safe_emojis(fallback_base)
        result = base_clean if base_clean else ["😊"]

    seed = result[0]
    related = EMOJI_GROUPS.get(seed, [])
    for candidate in related + DEFAULT_FALLBACK_POOL:
        if len(result) >= target_min:
            break
        clean_cand = filter_safe_emojis(candidate)
        for c in clean_cand:
            if c not in result:
                result.append(c)
                if len(result) >= target_min:
                    break
    return result[:8]

def sticker_to_jpeg(raw_bytes: bytes, is_animated: bool = False) -> bytes:
    if is_animated:
        try:
            decompressed = gzip.decompress(raw_bytes).decode("utf-8", errors="ignore")
            data = json.loads(decompressed)
            title = data.get("nm", "")
            layers = [l.get("nm", "") for l in data.get("layers", []) if isinstance(l, dict)]
            hint = f"{title} {' '.join(layers[:6])}".strip()
            img = Image.new("RGB", (256, 256), (255, 255, 255))
            draw = ImageDraw.Draw(img)
            draw.text((15, 90), f"TGS ANIMATION:\n{hint[:90] or 'animated sticker'}", fill=(0, 0, 0))
            out = BytesIO()
            img.save(out, format="JPEG", quality=85)
            return out.getvalue()
        except Exception:
            pass

    try:
        im = Image.open(BytesIO(raw_bytes))
        n_frames = getattr(im, "n_frames", 1)
        if n_frames > 1:
            frames = []
            indices = [0, n_frames // 2, n_frames - 1]
            for idx in indices:
                im.seek(idx)
                f = im.convert("RGBA")
                bg = Image.new("RGBA", f.size, (255, 255, 255, 255))
                bg.paste(f, mask=f.split()[3])
                frames.append(bg.convert("RGB").resize((128, 128), Image.Resampling.LANCZOS))
            strip = Image.new("RGB", (128 * len(frames), 128), (255, 255, 255))
            for i, f in enumerate(frames):
                strip.paste(f, (i * 128, 0))
            out = BytesIO()
            strip.save(out, format="JPEG", quality=85)
            return out.getvalue()
        else:
            f = im.convert("RGBA")
            bg = Image.new("RGBA", f.size, (255, 255, 255, 255))
            bg.paste(f, mask=f.split()[3])
            out = BytesIO()
            bg.convert("RGB").resize((160, 160), Image.Resampling.LANCZOS).save(out, format="JPEG", quality=85)
            return out.getvalue()
    except Exception:
        img = Image.new("RGB", (160, 160), (255, 255, 255))
        out = BytesIO()
        img.save(out, format="JPEG", quality=80)
        return out.getvalue()

def build_grid_image(jpeg_list: list[bytes]) -> bytes:
    cols = 4
    rows = (len(jpeg_list) + cols - 1) // cols
    cell_w, cell_h = 180, 195
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (245, 245, 245))
    draw = ImageDraw.Draw(canvas)

    for idx, jb in enumerate(jpeg_list):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = r * cell_h
        draw.rectangle([x0 + 2, y0 + 2, x0 + cell_w - 3, y0 + cell_h - 3], outline=(180, 180, 180), width=1)
        draw.text((x0 + 8, y0 + 5), f"#{idx + 1}", fill=(20, 20, 20))
        try:
            tile = Image.open(BytesIO(jb))
            tile.thumbnail((cell_w - 16, cell_h - 32), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - tile.width) // 2
            py = y0 + 24 + (cell_h - 30 - tile.height) // 2
            canvas.paste(tile, (px, py))
        except Exception:
            pass

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=88)
    return out.getvalue()

async def analyze_batch_with_groq(session: ClientSession, jpeg_list: list[bytes], models: list[str]) -> dict[int, list[str]]:
    if not API_KEY or not models:
        return {}

    grid_bytes = build_grid_image(jpeg_list)
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    count = len(jpeg_list)

    prompt = (
        f"This image shows a numbered grid of {count} stickers/emojis (#1 to #{count}). "
        "Some cells show 3 sequential animation frames side-by-side. "
        "For EACH numbered cell from 1 to " + str(count) + ", look closely at the facial expression, action, or object "
        "and output a line in exact format:\n"
        "1: 😀😁😂🤣😄\n"
        "2: 😢😭😥🥺💔\n"
        "Rules:\n"
        "- Give 5 to 7 distinct standard Unicode emojis per item that match its specific emotion/meaning.\n"
        "- No explanations, no thinking text, ONLY lines `number: emojis`."
    )

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    for model_name in models[:3]:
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
            "max_tokens": 900
        }

        for attempt in range(3):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=45) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(4 * (attempt + 1))
                        continue
                    if resp.status != 200:
                        break
                    data = await resp.json()
                    raw_text = data["choices"][0]["message"]["content"]
                    raw_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)

                    parsed = {}
                    for line in raw_text.splitlines():
                        m = re.match(r"^\s*#?(\d+)\s*[:\-\.\)]\s*(.+)$", line)
                        if m:
                            num = int(m.group(1))
                            ems = filter_safe_emojis(m.group(2))
                            if 1 <= num <= count and ems:
                                parsed[num - 1] = ems
                    if len(parsed) >= max(1, count // 3):
                        return parsed
            except Exception as e:
                logging.warning(f"Groq batch error ({model_name}): {e}")
                await asyncio.sleep(2)

    return {}

async def get_vision_models(session: ClientSession) -> list[str]:
    preferred = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "llama-3.2-11b-vision-preview",
        "llama-3.2-90b-vision-preview",
    ]
    if not API_KEY:
        return preferred
    try:
        headers = {"Authorization": f"Bearer {API_KEY}"}
        async with session.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                available = [m["id"] for m in data.get("data", [])]
                blocked_words = ("whisper", "guard", "orpheus", "muse", "tts", "prompt-guard")
                filtered = [m for m in available if not any(b in m.lower() for b in blocked_words)]
                ordered = [m for m in preferred if m in filtered]
                others = [m for m in filtered if m not in ordered and ("vision" in m.lower() or "llama-4" in m.lower() or "qwen" in m.lower())]
                return ordered + others if (ordered + others) else preferred
    except Exception:
        pass
    return preferred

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
        "Я проанализирую статику, видео и анимацию, подберу от 5 до 8 смайликов к каждому элементу и соберу чистый пак!"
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
    await status_msg.edit_text(f"Загружаю {total} элементов (учитывая анимацию и видео)...")

    jpeg_items = []
    for item in sticker_set.stickers:
        file_io = BytesIO()
        try:
            target = item.thumbnail if (item.is_video and item.thumbnail) else item
            await bot.download(target, destination=file_io)
            jb = sticker_to_jpeg(
                file_io.getvalue(),
                is_animated=(item.is_animated and target == item)
            )
        except Exception:
            if item.thumbnail:
                file_io = BytesIO()
                await bot.download(item.thumbnail, destination=file_io)
                jb = sticker_to_jpeg(file_io.getvalue())
            else:
                jb = sticker_to_jpeg(b"")
        jpeg_items.append(jb)

    await status_msg.edit_text(f"Анализирую картинки нейросетью ({total} шт.)...")

    batch_size = 12
    all_matched: list[list[str]] = [[] for _ in range(total)]

    async with ClientSession() as session:
        models = await get_vision_models(session)
        for start in range(0, total, batch_size):
            chunk = jpeg_items[start:start + batch_size]
            batch_res = await analyze_batch_with_groq(session, chunk, models)
            for local_i in range(len(chunk)):
                global_i = start + local_i
                base_em = sticker_set.stickers[global_i].emoji or "😊"
                raw_ems = batch_res.get(local_i, [])
                all_matched[global_i] = pad_emojis(raw_ems, fallback_base=base_em, target_min=5)

            done = min(start + batch_size, total)
            if done < total:
                try:
                    await status_msg.edit_text(f"Обработано: {done} из {total}...")
                except Exception:
                    pass
                await asyncio.sleep(1.5)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers):
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=all_matched[idx]
            )
        )

    bot_info = await bot.get_me()
    new_pack_name = f"pack_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = sticker_set.title[:64]

    try:
        await status_msg.edit_text("Собираю готовый пак в Telegram...")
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
            if extra_idx % 15 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        await status_msg.edit_text(
            f"✅ Готово! Набор собран ({total} шт., по 5–8 эмодзи на каждый):\n"
            f"https://t.me/{prefix}/{new_pack_name}"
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
    await asyncio.sleep(60)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get("https://podbor4ik.onrender.com", timeout=15) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
            except Exception as e:
                logging.warning(f"Self-ping error: {e}")
            await asyncio.sleep(600)

async def main():
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Podbor4ik started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
