import asyncio
import logging
import os
import re
import time
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import InputSticker, Message
from aiohttp import ClientSession, web

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip() or os.environ.get("OPENROUTER_API_KEY", "").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Расширенная локальная база синонимов для эмоций, жестов, сердец, животных и предметов
EMOJI_MAP = {
    "😀": "😀😃😄😁😆😊☺️🙂😉😍🥰",
    "😃": "😃😄😁😆😀😊☺️🙂😉🥳🎉",
    "😄": "😄😁😆😀😃😊☺️🙂😂🤣",
    "😁": "😁😆😄😃😀😊😉😎🥳✨",
    "😆": "😆😂🤣😁😄😃😜😝🤪😹",
    "😂": "😂🤣😆😹😭😅😄😁😜🤪",
    "🤣": "🤣😂😆😹😭😅🤪😝😜💀",
    "😊": "😊☺️🙂🥰😍🤗😌💖✨🌸",
    "😇": "😇😊☺️🥰🙏✨🕊️💫🤍💖",
    "🙂": "🙂😊☺️😉😌🙃😐😶✨👍",
    "🙃": "🙃🙂😉😜🤪😝😏🤡🥴🤷",
    "😉": "😉😏😜😘🥰😊🙂😎✨💫",
    "😌": "😌😊☺️😴💤🧘🌿☕✨🤍",
    "😍": "😍🥰😘❤️💖💕💘💓💗💞",
    "🥰": "🥰😍😘❤️💖💕🤗🌸✨💓",
    "😘": "😘😗😙😚🥰😍❤️💋💖💕",
    "😋": "😋😛😝😜🤤🍔🍕🍰🍓🍩",
    "😛": "😛😜😝🤪😋😂🤣😹🤡🎉",
    "😜": "😜🤪😝😛😉😂🤣🥳🎉✨",
    "🤪": "🤪😜😝😛😂🤣🤡🥴🎉🔥",
    "😝": "😝😜🤪😛😆😂🤣😹🙈💥",
    "🤑": "🤑💰💵💸💎💳🏦📈👑✨",
    "🤗": "🤗🥰😊☺️❤️💖💕🤝✨🌸",
    "🤭": "🤭🤫🫢😊😉😂🙊🙈✨💖",
    "🤫": "🤫🤭🤐😶😶‍🌫️🕵️👀👀✨🌙",
    "🤔": "🤔🧐🤨💭💡❓🤷👀🧠📚",
    "🤐": "🤐🤫😶😐😑🔒🙊🙅‍♂️🚫",
    "🤨": "🤨🧐🤔😒🙄😒👀❓🤷‍♂️😏",
    "😐": "😐😑😶🙄😒😕🤷‍♂️🤷‍♀️💤",
    "😑": "😑😐😶🙄😒😴🥱😩🤷‍♂️",
    "😶": "😶😐😑😶‍🌫️🤫🤐👀👻💨",
    "😏": "😏😉😎😒😌😈🔥✨💋💅",
    "😒": "😒🙄😑😐😔😞😤🤦‍♂️🤦‍♀️",
    "🙄": "🙄😒😑😐🤦‍♀️🤦‍♂️😩😤🤷",
    "😬": "😬😅😰😨😱🫣😖😣💦",
    "😮‍💨": "😮‍💨😩😫😪😔😓💨🌬️😤",
    "🤥": "🤥🤡🤥🙄😒🤭🤥🤥🤥",
    "😔": "😔😞😟😢😭💔🥺🙁☹️",
    "😪": "😪😴🥱💤🛌🌙✨😩😫",
    "🤤": "🤤😋😍🍔🍕🍣🍰🍫🍩",
    "😴": "😴💤😪🥱🛌🌙⭐🌃🧸",
    "😷": "😷🤒🤕🤢🤮🤧🥵🥶🏥💊",
    "🤒": "🤒😷🤕🥵🥶🤢🤧🏥💊🛏️",
    "🤕": "🤕🤒😷😵‍💫💥🩹🏥😢😣",
    "🤢": "🤢🤮🤒😷😵‍💫🥴💩🗑️🦠",
    "🤮": "🤮🤢🤒😷😵‍💫🥴💩🗑️🦠",
    "🤧": "🤧😷🤒🥶🤧🤧🤧🧻🤧",
    "🥵": "🥵🔥☀️🌡️💦😓😫🌞🌶️",
    "🥶": "🥶❄️☃️⛄🧊🌡️💨😱😨",
    "🥴": "🥴😵‍💫🤪😵🍺🍷🍸🍹🥂",
    "😵": "😵😵‍💫🤯😱😨💥⚡💫",
    "🤯": "🤯😱😲😮💥🔥⚡🧠💫",
    "🤠": "🤠🐴🐎🌵🏜️👢🎸🔥😎",
    "🥳": "🥳🎉🎊🎈🎂🎁🥂🍾✨💃",
    "🥸": "🥸🕵️🕶️🥸🧐🤔👀🤭",
    "😎": "😎🔥✨🕶️💯👑💪🚀⚡",
    "🤓": "🤓🧐📚💻🧠✏️🔬🎓💡",
    "🧐": "🧐🤔🤨🤓🔍👀📚💡❓",
    "😕": "😕😟🙁☹️😔🥺🤔🤷‍♂️🤷‍♀️",
    "😟": "😟😕🙁☹️😔😢🥺😰😨",
    "🙁": "🙁☹️😕😟😔🥺😢💔😞",
    "☹️": "☹️🙁😕😟😔😢😭💔🥺",
    "😮": "😮😲😯😲😱🤯👀❗❓",
    "😯": "😯😮😲😳👀❗❓🤔",
    "😲": "😲😮😯😱🤯😳👀❗💥",
    "😳": "😳🫣🙈😱😲😍🥰💓😳",
    "🥺": "🥺😢😭💔🙏❤️💕🥹😞",
    "🥹": "🥹🥺😭😢❤️💖🙏✨🥰",
    "😦": "😦😧😨😰😱😮😯😟",
    "😧": "😧😦😨😰😱😮😲😟",
    "😨": "😨😰😱😧😦😭😱💦⚡",
    "😰": "😰😨😱😓💦😬😖😣",
    "😥": "😥😢😓😔😟🥺😭💔",
    "😢": "😢😭🥺🥹💔😔😞😿💧",
    "😭": "😭😢🥺🥹💔😫😩😿💦",
    "😱": "😱😨😰🤯😲🙀💥⚡💀",
    "😖": "😖😣😫😩😤😠😡💢💦",
    "😣": "😣😖😫😩😤😠😡💢💦",
    "😞": "😞😔😟😢😭💔🥺🙁",
    "😓": "😓😥😰💦😅😩😫😔",
    "😩": "😩😫😭😢😤😡😠💢💤",
    "😫": "😫😩😭😢😤😡😠💢💤",
    "🥱": "🥱😴😪💤🛌🌙😩😫",
    "😤": "😤😡😠🤬💢🔥💥👊⚡",
    "😡": "😡😠🤬😤💢🔥💥👿💀",
    "😠": "😠😡🤬😤💢🔥💥👿",
    "🤬": "🤬😡😠😤💢🔥💥👿💀",
    "😈": "😈👿😏🔥💜🖤⚡💥👑",
    "👿": "👿😈😡😠🤬🔥🖤💜💥",
    "💀": "💀☠️👻😂🤣😭😱🔥🖤",
    "💩": "💩🤢🤮🤡😂🤣🗑️💨",
    "🤡": "🤡😂🤣🤪😜🙃🎭🎪",
    "👻": "👻💀🎃😱😨👽👾✨",
    "👽": "👽🛸👾🚀🌌✨👻🤖",
    "🤖": "🤖👾💻⚙️⚡🔋🚀🧠",
    "😺": "😺😸😹😻😼😽🙀😿😾",
    "😸": "😸😺😹😻😄😁😆😊",
    "😹": "😹😂🤣😆😸😺😭😜",
    "😻": "😻😍🥰❤️💖💕😺😽",
    "😼": "😼😏😉😎😈😺🔥✨",
    "😽": "😽😘😗😙😚🥰😻❤️",
    "🙀": "🙀😱😨😰🤯😲👻💥",
    "😿": "😿😢😭🥺💔😔😺💧",
    "😾": "😾😡😠😤💢👿😺🔥",
    "❤️": "❤️💖💕💘💓💗💞💝🧡💛",
    "🧡": "🧡❤️💛💖💕🔥✨🥰😍",
    "💛": "💛❤️🧡💚💙💜✨🌟🥰",
    "💚": "💚❤️💛💙💜🌿🍀✨🥰",
    "💙": "💙❤️💛💚💜🩵❄️🌊✨",
    "💜": "💜❤️💙💖💕😈✨🔮🦄",
    "🖤": "🖤🤍🩶❤️💔💀🔥⚡✨",
    "🤍": "🤍🖤🩶❤️💖🕊️✨❄️🌸",
    "💔": "💔😭😢🥺😔😞❤️🖤🥀",
    "🔥": "🔥💥⚡💯🚀😎👑✨💪",
    "✨": "✨🌟💫⭐💖🔥🎉👑💎",
    "👍": "👍👌✌️🤞👏🙌💪🔥💯",
    "👎": "👎🙅‍♂️🙅‍♀️❌🚫😒😡💢",
    "👏": "👏🙌🥳🎉👍✨🔥💯",
    "🙌": "🙌👏🥳🎉✨🔥💪❤️",
    "🙏": "🙏🥺❤️✨😇🤝💖🌸",
    "💪": "💪🔥💯⚡👊🏆👑😎",
    "🎉": "🎉🥳🎊🎈🎂🎁✨🥂🍾",
    "💯": "💯🔥⚡💪😎👑✨👍🚀",
}

def extract_unique_emojis(text: str, base_emoji: str) -> list[str]:
    # Удаляем служебные теги <think>...</think>, если модель рассуждает вслух
    clean_text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    seen = set()
    res = []
    if base_emoji and ord(base_emoji[0]) > 1000:
        seen.add(base_emoji[0])
        res.append(base_emoji[0])
    for ch in clean_text:
        if ord(ch) > 1000 and ch not in seen and ch not in ("️", "‍"):
            seen.add(ch)
            res.append(ch)
    return res[:10]

async def get_emojis_for_item(session: ClientSession, base_emoji: str, idx: int, cache: dict) -> list[str]:
    clean_base = base_emoji.strip() if base_emoji else "😀"
    first_char = clean_base[0] if clean_base else "😀"

    if first_char in cache:
        return cache[first_char]

    # Если базовый эмодзи есть в нашем точном словаре — берём проверенный набор сразу,
    # а через Groq дополняем только редкие эмодзи
    if first_char in EMOJI_MAP:
        mapped = list(EMOJI_MAP[first_char])[:10]
        cache[first_char] = mapped
        return mapped

    if GROQ_API_KEY:
        try:
            url = "https://" + "api.groq.com/openai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": "qwen/qwen3.8-27b",
                "temperature": 0.4,
                "messages": [
                    {
                        "role": "system",
                        "content": "You output ONLY 8 to 10 relevant standard Unicode emojis in one line without spaces, words, or thinking."
                    },
                    {
                        "role": "user",
                        "content": f"Give 9 standard Unicode emojis closely matching the emotion/meaning of: {clean_base}"
                    }
                ],
            }
            async with session.post(url, json=payload, headers=headers, timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    content = data["choices"][0]["message"]["content"]
                    parsed = extract_unique_emojis(content, clean_base)
                    if len(parsed) >= 3:
                        cache[first_char] = parsed
                        return parsed
        except Exception as e:
            logging.warning(f"Groq fallback on {clean_base}: {e}")

    fallback = [first_char, "✨", "🔥", "💖", "👍"]
    cache[first_char] = fallback
    return fallback

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).

"
        "Я сделаю копию без обрезок и подберу до 10 подходящих по смыслу эмодзи к каждому элементу!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Подбираю подходящие эмодзи...")

    input_stickers = []
    emoji_cache = {}

    async with ClientSession() as session:
        for idx, item in enumerate(sticker_set.stickers, 1):
            base_em = item.emoji or "😀"
            matched_emojis = await get_emojis_for_item(session, base_em, idx, emoji_cache)

            input_stickers.append(
                InputSticker(
                    sticker=item.file_id,
                    format=detect_format(item),
                    emoji_list=matched_emojis,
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
        await status_msg.edit_text(
            f"✅ Готово! Клон пака создан ({total} шт.):
https://t.me/{prefix}/{new_pack_name}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:
{e}")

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
