import asyncio
import base64
import logging
import os
import re
import time
from io import BytesIO
from PIL import Image
from aiohttp import web, ClientSession, ClientTimeout
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥"
    "😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱"
    "😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄"
    "💋💘💝💖💗💓💞💕💌💟❣️💔❤️🧡💛💚💙💜🤎🖤🤍"
    "💯💢💥💫💦💨🕳️💣💬🗨️🗯️💭💤"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐻‍❄️🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🪱🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🪶🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔"
    "💐🌸💮🏵️🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃"
    "🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶️🫑🥒🥬🥦🧄🧅🍄🥜🫘🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸️🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🎮🕹️🎰🎲🧩🧸🪅🪩♠️♥️♦️♣️♟️🃏🀄🎴🎭🖼️🎨🧵🪡🧶🪢"
    "🚗🚕🚙🚌🚎🏎️🚓🚑🚒🚐🛻🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍️🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🛩️💺🛰️🚀🛸🚁🛶⛵🚤🛥️🛳️⛴️🚢⚓🪝⛽🚧🚦🚥🚏🗺️🗿🗽🗼🏰🏯🏟️🎡🎢🎠⛲⛱️🏖️🏝️🏜️🌋⛰️🏔️🗻🏕️⛺🏠🏡🏘️🏚️🏗️🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛️⛪🕌🕍🛕🕋⛩️🛤️🛣️🗾🎑🏞️🌅🌄🌠🎇🎆🌇🌆🏙️🌃🌌🌉🌁"
    "⌚📱📲💻⌨️🖥️🖨️🖱️🖲️🕹️🗜️💽💾💿📀📼📷📸📹🎥📽️🎞️📞☎️📟📠📺📻🎙️🎚️🎛️🧭⏱️⏲️⏰🕰️⌛⏳📡🔋🔌💡🔦🕯️🪔🧯🛢️💸💵💴💶💷🪙💰💳💎⚖️🪜🧰🪛🔧🔨⚒️🛠️⛏️🪚🔩⚙️🪤🧱⛓️🧲🔫💣🧨🪓🔪🗡️⚔️🛡️🚬⚰️🪦⚱️🏺🔮📿🧿💈⚗️🔭🔬🕳️🩹🩺💊💉🩸🧬🦠🧫🧪🌡️🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🪣🧴🛎️🔑🗝️🚪🪑🛋️🛏️🛌🧸🪆🖼️🪞🪟🛍️🛒🎁🎈🎏🎀🪄🪅🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷️🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒️🗓️📆📅🗑️📇🗃️🗳️🗄️📋📁📂🗂️🗞️📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇️📐📏🧮📌📍✂️🖊️🖋️✒️🖌️🖍️📝✏️🔍🔎🔏🔐🔒🔓"
    "🔥✨🌟⭐🌈☀️🌤️⛅🌥️☁️🌦️🌧️⛈️🌩️🌨️❄️☃️⛄🌬️💨🌪️🌫️🌊💧☔⚡"
)

def sanitize_emojis(raw_text: str, fallback: str = "😊") -> list[str]:
    clean = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
    clean = clean.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    result = []
    seen = set()
    for ch in clean:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            result.append(ch)
        if len(result) >= 8:
            break
    if not result:
        fb = fallback.replace("\ufe0f", "").replace("\u200d", "")
        result = [fb[0]] if fb and fb[0] in SAFE_TELEGRAM_EMOJIS else ["😊"]
    return result

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

def build_grid_image(images_bytes: list[bytes]) -> str:
    cols = 4
    rows = (len(images_bytes) + cols - 1) // cols
    cell_size = 160
    canvas = Image.new("RGB", (cols * cell_size, rows * cell_size), (255, 255, 255))

    for idx, b in enumerate(images_bytes):
        try:
            im = Image.open(BytesIO(b)).convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.paste(im, (0, 0), im)
            rgb_im = bg.convert("RGB")
            rgb_im.thumbnail((cell_size - 16, cell_size - 16), Image.Resampling.LANCZOS)
            r = idx // cols
            c = idx % cols
            x = c * cell_size + (cell_size - rgb_im.width) // 2
            y = r * cell_size + (cell_size - rgb_im.height) // 2
            canvas.paste(rgb_im, (x, y))
        except Exception:
            pass

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=85)
    return base64.b64encode(out.getvalue()).decode("utf-8")

async def pick_vision_model(session: ClientSession) -> str:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    preferred = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "meta-llama/llama-4-maverick-17b-128e-instruct",
        "qwen/qwen3.8-27b",
        "llama-3.2-90b-vision-preview",
        "llama-3.2-11b-vision-preview",
    ]
    try:
        async with session.get(url, headers=headers, timeout=ClientTimeout(total=15)) as resp:
            if resp.status == 200:
                data = await resp.json()
                available = [m["id"] for m in data.get("data", [])]
                for p in preferred:
                    if p in available:
                        return p
                for m_id in available:
                    low = m_id.lower()
                    if any(k in low for k in ("scout", "vision", "qwen3.8", "vl")):
                        if not any(bad in low for bad in ("guard", "whisper", "orpheus", "muse")):
                            return m_id
    except Exception as e:
        logging.warning(f"Failed to fetch models: {e}")
    return "meta-llama/llama-4-scout-17b-16e-instruct"

async def analyze_batch_grid(session: ClientSession, model: str, images_bytes: list[bytes], fallbacks: list[str]) -> tuple[list[list[str]], str]:
    count = len(images_bytes)
    grid_b64 = await asyncio.to_thread(build_grid_image, images_bytes)

    prompt = (
        f"This image is a 4-column grid containing {count} stickers numbered 1 to {count} "
        f"(left-to-right, top-to-bottom). For EACH sticker from 1 to {count}, return 5 to 8 "
        f"standard single Unicode emojis matching its exact facial expression, emotion, gesture, or object. "
        f"Reply strictly as lines in format:\n"
        f"1: 😂🤣😆😄😁\n"
        f"2: 😢😭💔🥺😞\n"
        f"Do not write words or explanations."
    )

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.3,
        "max_tokens": 600,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{grid_b64}"}},
                ],
            }
        ],
    }

    last_err = ""
    for attempt in range(4):
        try:
            async with session.post(url, json=payload, headers=headers, timeout=ClientTimeout(total=45)) as resp:
                if resp.status == 429:
                    wait_sec = 4 + attempt * 3
                    await asyncio.sleep(wait_sec)
                    last_err = "Rate limit (429)"
                    continue
                if resp.status != 200:
                    txt = await resp.text()
                    last_err = f"HTTP {resp.status}: {txt[:120]}"
                    await asyncio.sleep(2)
                    continue

                data = await resp.json()
                content = data["choices"][0]["message"]["content"]
                parsed: dict[int, list[str]] = {}
                for line in content.splitlines():
                    m = re.match(r"^\s*(\d+)\s*[:.\-)]\s*(.+)$", line)
                    if m:
                        idx = int(m.group(1))
                        if 1 <= idx <= count:
                            parsed[idx] = sanitize_emojis(m.group(2), fallbacks[idx - 1])

                results = []
                for i in range(1, count + 1):
                    if i in parsed:
                        results.append(parsed[i])
                    else:
                        results.append(sanitize_emojis("", fallbacks[i - 1]))
                return results, ""
        except Exception as e:
            last_err = str(e)
            await asyncio.sleep(2)

    fallback_results = [sanitize_emojis("", fb) for fb in fallbacks]
    return fallback_results, last_err

def is_authorized(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id == ALLOWED_USER_ID)

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу подходящие смайлики для каждого элемента."
    )

@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Скачиваю превью...")

    raw_images: list[bytes] = []
    fallbacks: list[str] = []

    for idx, item in enumerate(sticker_set.stickers, 1):
        thumb = item.thumbnail if item.thumbnail else item
        file_io = BytesIO()
        await bot.download(thumb, destination=file_io)
        raw_images.append(file_io.getvalue())
        fallbacks.append(item.emoji or "😊")

        if idx % 20 == 0:
            try:
                await status_msg.edit_text(f"Скачано превью: {idx} из {total}...")
            except Exception:
                pass

    all_emoji_lists: list[list[str]] = []
    warn_err = ""
    batch_size = 12

    async with ClientSession() as session:
        model_name = await pick_vision_model(session)
        total_batches = (total + batch_size - 1) // batch_size

        for b_idx in range(total_batches):
            start = b_idx * batch_size
            end = min(start + batch_size, total)
            try:
                await status_msg.edit_text(
                    f"Нейросеть анализирует картинки: блок {b_idx + 1} из {total_batches} ({end}/{total})..."
                )
            except Exception:
                pass

            batch_emojis, err = await analyze_batch_grid(
                session,
                model_name,
                raw_images[start:end],
                fallbacks[start:end],
            )
            all_emoji_lists.extend(batch_emojis)
            if err and not warn_err:
                warn_err = err

            if b_idx + 1 < total_batches:
                await asyncio.sleep(2.2)

    input_stickers = []
    for item, emojis in zip(sticker_set.stickers, all_emoji_lists):
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=emojis,
            )
        )

    await status_msg.edit_text("Собираю готовый набор в Telegram...")

    bot_info = await bot.get_me()
    new_pack_name = f"p_{int(time.time())}_by_{bot_info.username}"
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
            if extra_idx % 15 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n⚠️ Примечание ИИ: {warn_err[:120]}" if warn_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор «{new_pack_title}» создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
        )
    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

@dp.message()
async def fallback_handler(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer("Отправьте ссылку вида t.me/addemoji/... или t.me/addstickers/...")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_EXTERNAL_URL, timeout=ClientTimeout(total=10)) as resp:
                    logging.info(f"Self-ping {RENDER_EXTERNAL_URL}: {resp.status}")
            except Exception as e:
                logging.warning(f"Self-ping error: {e}")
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
