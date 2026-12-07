import asyncio
import logging
import os
import re
import time
from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
API_KEY = (
    os.environ.get("GROQ_API_KEY", "").strip()
    or os.environ.get("OPENROUTER_API_KEY", "").strip()
)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

EMOJI_GROUPS = [
    ["😀", "😃", "😄", "😁", "😆", "😊", "🙂", "☺️", "😇"],
    ["😂", "🤣", "😹", "😆", "😄"],
    ["🥰", "😍", "🤩", "😘", "😗", "😙", "😚", "❤️", "💕", "💖"],
    ["😋", "😛", "😝", "😜", "🤪"],
    ["😏", "😒", "🙄", "😬", "🤥", "😑", "😐"],
    ["😔", "😞", "😟", "😕", "🙁", "☹️", "😣", "😖", "😫", "😩"],
    ["🥺", "😢", "😭", "😿", "💔"],
    ["😤", "😠", "😡", "🤬", "👿", "💢"],
    ["😱", "😨", "😰", "😥", "😓", "😳", "🤯"],
    ["🤔", "🤨", "🧐", "🤓", "😎"],
    ["😴", "😪", "🥱", "🤤", "😵"],
    ["🤢", "🤮", "🤧", "🥵", "🥶", "🤒", "🤕"],
    ["🥳", "🎉", "🎊", "🎈", "🍾", "🥂"],
    ["👍", "👌", "✌️", "🤞", "🤟", "🤘", "🤙", "👏", "🙌", "🤝"],
    ["👎", "👊", "✊", "🤛", "🤜", "🖕"],
    ["❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "❣️"],
    ["💕", "💞", "💓", "💗", "💖", "💘", "💝", "💟"],
    ["🔥", "✨", "⭐", "🌟", "💫", "⚡", "💥"],
    ["🐱", "😺", "😸", "😹", "😻", "😼", "😽", "🙀", "😿", "😾"],
    ["🐶", "🐕", "🐩", "🐺", "🦊"],
]

def find_local_synonyms(base_emoji: str) -> list[str]:
    if not base_emoji:
        return []
    clean = base_emoji.replace("\ufe0f", "")
    for group in EMOJI_GROUPS:
        for item in group:
            if item.replace("\ufe0f", "") == clean:
                res = [base_emoji]
                for g in group:
                    if g not in res:
                        res.append(g)
                return res[:10]
    return []

def extract_emojis(text: str) -> list[str]:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    seen = set()
    res = []
    for ch in text:
        cp = ord(ch)
        if cp >= 0x2600 and cp not in (0xFE0F, 0x200D) and ch not in seen:
            seen.add(ch)
            res.append(ch)
    return res

async def pick_text_model(session: ClientSession) -> str:
    url = "https://" + "api.groq.com" + "/openai/v1/models"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                ids = [m["id"] for m in data.get("data", [])]
                preferred = [
                    "openai/gpt-oss-120b",
                    "openai/gpt-oss-20b",
                    "qwen/qwen3.8-27b",
                ]
                for p in preferred:
                    if p in ids:
                        return p
                for mid in ids:
                    low = mid.lower()
                    if "whisper" not in low and "guard" not in low and "orpheus" not in low:
                        return mid
    except Exception as e:
        logging.warning(f"Model list error: {e}")
    return "openai/gpt-oss-20b"

async def get_related_emojis(
    session: ClientSession,
    model_id: str,
    base_emoji: str,
    pack_title: str,
    cache: dict
) -> list[str]:
    key = base_emoji or "😀"
    if key in cache:
        return cache[key]

    local_hit = find_local_synonyms(key)
    if local_hit:
        cache[key] = local_hit
        return local_hit

    if not API_KEY:
        cache[key] = [key]
        return [key]

    url = "https://" + "api.groq.com" + "/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }
    prompt = (
        f"Base emoji: {key}. Sticker pack: {pack_title}. "
        f"Reply with 6 to 9 standard Unicode emojis with the exact same emotion or meaning as {key}. "
        f"Output ONLY emojis in one line, no text."
    )
    payload = {
        "model": model_id,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 120,
    }
    try:
        async with session.post(url, json=payload, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                raw = data["choices"][0]["message"]["content"]
                found = extract_emojis(raw)
                result = [key]
                for e in found:
                    if e not in result:
                        result.append(e)
                cache[key] = result[:10]
                return cache[key]
    except Exception as e:
        logging.warning(f"AI error for {key}: {e}")

    cache[key] = [key]
    return [key]

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    text = (
        "Привет! Пришлите ссылку на набор эмодзи или стикеров "
        "(t.me/addemoji/... или t.me/addstickers/...)."
        + "\n\n"
        + "Я сделаю копию без обрезок и подберу подходящие стандартные эмодзи по смыслу!"
    )
    await message.answer(text)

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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подбираю эмодзи по смыслу...")

    input_stickers = []
    cache = {}

    async with ClientSession() as session:
        model_id = await pick_text_model(session)
        for item in sticker_set.stickers:
            base = item.emoji if item.emoji else "😀"
            matched = await get_related_emojis(session, model_id, base, sticker_set.title, cache)
            input_stickers.append(
                InputSticker(
                    sticker=item.file_id,
                    format=detect_format(item),
                    emoji_list=matched,
                )
            )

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
                    try:
                        await status_msg.edit_text(
                            f"Пауза Telegram {e.retry_after} сек. на элементе {extra_idx} из {total}..."
                        )
                    except Exception:
                        pass
                    await asyncio.sleep(e.retry_after + 1)

            await asyncio.sleep(1.2)
            if extra_idx % 10 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в пак: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        done_text = (
            f"Готово! Клон пака создан ({total} шт.):\n"
            + f"https://t.me/{prefix}/{new_pack_name}"
        )
        await status_msg.edit_text(done_text)

    except Exception as e:
        await status_msg.edit_text(f"Ошибка при сборке пака:\n{e}")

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
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
