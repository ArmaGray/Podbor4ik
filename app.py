import asyncio
import base64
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
API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or ""
).strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾💋💌💘💝💖💗💓💞💕💟❣️💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳️💣💬👁️‍🗨️🗨️🗯️💭💤👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌👭👫👬💏💑👪🗣️👤👥🫂👣🐵🐒🦍🦧🐶🐕🦮🐕‍🦺🐩🐺🦊🦝🐱🐈🦁🐯🐅🐆🐴🐎🦄🦓🦌🦬🐮🐂🐃🐄🐷🐖🐗🐽🐏🐑🐐🐪🐫🦙🦒🐘🦣🦏🦛🐭🐁🐀🐹🐰🐇🐿️🦫🦔🦇🐻🐨🐼🦥🦦🦨🦘🦡🐾🦃🐔🐓🐣🐤🐥🐦🐧🕊️🦅🦆🦢🦉🦤🪶🦩🦚🦜🐸🐊🐢🦎🐍🐲🐉🦕🦖🐳🐋🐬🦭🐟🐠🐡🦈🐙🐚🐌🦋🐛🐜🐝🪲🐞🦗🪳🕷️🕸️🦂🦟🪰🪱🦠💐🌸💮🏵️🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶️🫑🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊🥢🍽️🍴🥄🔪🏺🌍🌎🌏🌐🗺️🧭🏔️⛰️🌋🗻🏕️🏖️🏜️🏝️🏞️🏟️🏛️🏗️🧱🪨🪵🛖🏘️🏚️🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩️🕋⛲⛺🌁🌃🏙️🌄🌅🌆🌇🌉♨️🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎️🏍️🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣️🛤️🛢️⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳️⛴️🛥️🚢✈️🛩️🛫🛬🪂💺🚁🚟🚠🚡🛰️🚀🛸🛎️🧳⌛⏳⌚⏰⏱️⏲️🕰️🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡️☀️🌝🌞🪐⭐🌟🌠🌌☁️⛅⛈️🌤️🌥️🌦️🌧️🌨️🌩️🌪️🌫️🌬️🌀🌈🌂☂️☔⛱️⚡❄️☃️⛄☄️🔥💧🌊🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗️🎟️🎫🎖️🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸️🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹️🎰🎲🧩🧸🪅🪆♠️♥️♦️♣️♟️🃏🀄🎴🎭🖼️🎨🧵🪡🧶🪢👓🕶️🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍️🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖📿💄💍💎🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙️🎚️🎛️🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎️📞📟📠🔋🔌💻🖥️🖨️⌨️🖱️🖲️💽💾💿📀🧮🎥🎞️📽️🎬📺📷📸📹📼🔍🔎🕯️💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞️📑🔖🏷️💰🪙💴💵💶💷💸💳🧾💹✉️📧📨📩📤📥📦📫📪📬📭📮🗳️✏️✒️🖋️🖊️🖌️🖍️📝💼📁📂🗂️📅📆🗒️🗓️📇📈📉📊📋📌📍📎🖇️📏📐✂️🗃️🗄️🗑️🔒🔓🔏🔐🔑🗝️🔨🪓⛏️⚒️🛠️🗡️⚔️🔫🪃🏹🛡️🪚🔧🪛🔩⚙️🗜️⚖️🦯🔗⛓️🪝🧰🧲🪜⚗️🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏️🛋️🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰️🪦⚱️🗿🪧🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠️🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢️☣️⬆️↗️➡️↘️⬇️↙️⬅️↖️↕️↔️↩️↪️⤴️⤵️🔃🔄🔙🔚🔛🔝🔜🛐⚛️🕉️✡️☸️☯️✝️☦️☪️☮️🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶️⏩⏭️⏯️◀️⏪⏮️🔼⏫🔽⏬⏸️⏹️⏺️⏏️🎦🔅🔆📶📳📴♀️♂️⚧️✖️➕➖➗♾️‼️⁉️❓❔❕❗〰️💱💲⚕️♻️⚜️🔱📛🔰⭕✅☑️✔️❌❎➰➿〽️✳️✴️❇️©️®️™️🔟🔠🔡🔢🔣🔤🅰️🆎🅱️🆑🆒🆓ℹ️🆔Ⓜ️🆕🆖🅾️🆗🅿️🆘🆙🆚🈁🈂️🈷️🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗️㊙️🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼️◻️◾◽▪️▫️🔶🔷🔸🔹🔺🔻💠🔘🔳🔲🏁🚩🏴🏳️"
)

def filter_valid_emojis(raw_text: str, fallback: str = "😀") -> list[str]:
    clean = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
    clean = clean.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    seen = set()
    result = []
    for ch in clean:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            result.append(ch)
    if not result:
        fb = fallback.replace("\ufe0f", "")
        if fb in SAFE_TELEGRAM_EMOJIS:
            return [fb]
        return ["😀"]
    return result[:8]

def build_collage(images_bytes: list[bytes]) -> bytes:
    cols = 4
    rows = (len(images_bytes) + cols - 1) // cols
    cell_w, cell_h = 160, 180
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)

    for idx, img_b in enumerate(images_bytes):
        r = idx // cols
        c = idx % cols
        x = c * cell_w
        y = r * cell_h
        try:
            im = Image.open(BytesIO(img_b)).convert("RGBA")
            im.thumbnail((130, 130))
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.paste(im, (0, 0), im)
            canvas.paste(bg.convert("RGB"), (x + (cell_w - im.width) // 2, y + 32))
        except Exception:
            pass
        draw.rectangle([x + 2, y + 2, x + cell_w - 3, y + cell_h - 3], outline=(210, 210, 210), width=1)
        draw.text((x + 8, y + 6), f"#{idx + 1}", fill=(0, 0, 0))

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return out.getvalue()

async def analyze_collage_groq(session: ClientSession, collage_bytes: bytes, count: int) -> tuple[dict[int, list[str]], str]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    b64_img = base64.b64encode(collage_bytes).decode("utf-8")
    prompt = (
        f"This grid image contains {count} numbered sticker cells labeled #1 to #{count}. "
        "Carefully look at the facial expression, action, and objects in EACH numbered cell. "
        "Return ONLY a valid JSON object mapping each number string to 5-8 matching standard Unicode emojis. "
        'Example: {"1": "😂🤣😆😹😄", "2": "😭😢💔🥺😿"}. No markdown, no explanations.'
    )
    models_to_try = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "qwen/qwen3.8-27b",
        "llama-3.2-11b-vision-preview"
    ]

    last_err = ""
    for model_name in models_to_try:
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
            "temperature": 0.2,
            "max_tokens": 1200
        }
        for attempt in range(3):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=35) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(4)
                        continue
                    if resp.status != 200:
                        txt = await resp.text()
                        last_err = f"{model_name} ({resp.status}): {txt[:120]}"
                        break
                    data = await resp.json()
                    content = data["choices"][0]["message"]["content"].strip()
                    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
                    json_match = re.search(r"\{.*\}", content, flags=re.DOTALL)
                    if json_match:
                        parsed = json.loads(json_match.group(0))
                        result_map = {}
                        for k, v in parsed.items():
                            num = int(re.sub(r"\D", "", str(k)))
                            if 1 <= num <= count:
                                result_map[num] = filter_valid_emojis(str(v))
                        if result_map:
                            return result_map, ""
                    last_err = f"{model_name}: не удалось разобрать JSON"
                    break
            except Exception as e:
                last_err = f"{model_name}: {str(e)[:100]}"
                await asyncio.sleep(1)

    return {}, last_err

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я соберу все картинки в коллажи и через нейросеть подберу уникальные смайлики для каждого элемента!"
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not API_KEY:
        await message.reply("❌ Не задан API-ключ в настройках Render.")
        return

    match = re.search(r"t\.me/(?:addemoji|addstickers)/([a-zA-Z0-9_]+)", message.text)
    if not match:
        await message.reply("Не удалось распознать ссылку на набор.")
        return

    source_pack_name = match.group(1)
    status_msg = await message.reply(f"Загружаю набор {source_pack_name}...")

    try:
        sticker_set = await bot.get_sticker_set(name=source_pack_name)
    except Exception as e:
        await status_msg.edit_text(f"❌ Не удалось загрузить пак: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Скачиваю превью ({total} шт.)...")

    raw_images = []
    for item in sticker_set.stickers:
        thumb = item.thumbnail if item.thumbnail else item
        file_io = BytesIO()
        await bot.download(thumb, destination=file_io)
        raw_images.append(file_io.getvalue())

    batch_size = 12
    all_emojis: list[list[str]] = []
    first_err = ""

    async with ClientSession() as session:
        for start_idx in range(0, total, batch_size):
            end_idx = min(start_idx + batch_size, total)
            chunk = raw_images[start_idx:end_idx]
            try:
                await status_msg.edit_text(
                    f"Нейросеть анализирует картинки {start_idx + 1}–{end_idx} из {total}..."
                )
            except Exception:
                pass

            collage_bytes = await asyncio.to_thread(build_collage, chunk)
            mapping, err = await analyze_collage_groq(session, collage_bytes, len(chunk))
            if err and not first_err:
                first_err = err

            for i in range(len(chunk)):
                orig_emoji = sticker_set.stickers[start_idx + i].emoji or "😀"
                matched = mapping.get(i + 1)
                if not matched:
                    matched = filter_valid_emojis(orig_emoji, "😀")
                all_emojis.append(matched)

            if end_idx < total:
                await asyncio.sleep(1.5)

    try:
        await status_msg.edit_text(f"Собираю готовый пак ({total} шт.) в Telegram...")
    except Exception:
        pass

    input_stickers = [
        InputSticker(
            sticker=sticker_set.stickers[i].file_id,
            format=detect_format(sticker_set.stickers[i]),
            emoji_list=all_emojis[i]
        )
        for i in range(total)
    ]

    bot_info = await bot.get_me()
    new_pack_name = f"ai_{int(time.time())}_by_{bot_info.username}"
    new_pack_title = f"{sticker_set.title} (AI)"[:64]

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
        warn = f"\n⚠️ Примечание ИИ: {first_err}" if first_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор ({total} шт.) собран:\nhttps://t.me/{prefix}/{new_pack_name}{warn}"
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

async def main():
    await start_web_server()
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Podbor4ik started!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
