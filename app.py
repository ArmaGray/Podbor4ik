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
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY")
    or os.environ.get("OPENROUTER_API_KEY")
    or ""
).strip()

ALLOWED_USER_ID = 473133388
RENDER_PUBLIC_URL = "https://podbor4ik.onrender.com"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁☹️😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "❤️🧡💛💚💙💜🖤🤍🤎💔❣️💕💞💓💗💖💘💝💟☮️✝️☪️🕉️☸️✡️🔯🕎☯️☦️🛐⛎♈♉♊♋♌♍♎♏♐♑♒♓🆔⚛️🉑☢️☣️📴📳🈶🈚🈸🈺🈷️✴️🆚💮🉐㊙️㊗️🈴🈵🈹🈲🅰️🅱️🆎🆑🅾️🆘❌⭕🛑⛔📛🚫💯💢♨️🚷🚯🚳🚱🔞📵🚭❗❕❓❔‼️⁉️🔅🔆〽️⚠️🚸🔱⚜️🔰♻️✅🈯💹❇️✳️❎🌐💠Ⓜ️🌀💤🏧🚾♿🅿️🈳🈂️🛂🛃🛄🛅🚹🚺🚼🚻🚮🎦📶🈁🔣ℹ️🔤🔡🔠🆖🆗🆙🆒🆕🆓0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔢#️⃣*️⃣⏏️▶️⏸️⏯️⏹️⏺️⏭️⏮️⏩⏪⏫⏬◀️🔼🔽➡️⬅️⬆️⬇️↗️↘️↙️↖️↕️↔️↪️↩️⤴️⤵️🔀🔁🔂🔄🔃🎵🎶➕➖➗✖️♾️💲💱™️©️®️👁️‍🗨️🔚🔙🔛🔝🔜〰️➰➿✔️☑️🔘🔴🟠🟡🟢🔵🟣⚫⚪🟤🔺🔻🔸🔹🔶🔷🔳🔲▪️▫️◾◽◼️◻️🟥🟧🟨🟩🟦🟪⬛⬜🟫🔈🔇🔉🔊🔔🔕📣📢💬💭🗯️♠️♣️♥️♦️🃏🎴🀄"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐻‍❄️🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🪱🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🪶🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔🐾🐉🐲🌵🎄🌲🌳🌴🌱🌿☘️🍀🎍🪴🎋🍃🍂🍁🍄🐚🪨🌾💐🌷🌹🥀🌺🌸🌼🌻🌞🌝🌛🌜🌚🌕🌖🌗🌘🌑🌒🌓🌔🌙🌎🌍🌏🪐💫⭐🌟✨⚡☄️💥🔥🌪️🌈☀️🌤️⛅🌥️☁️🌦️🌧️⛈️🌩️🌨️❄️☃️⛄🌬️💨💧💦☔☂️🌊🌫️"
    "🍏🍎🍐🍊🍋🍌🍉🍇🍓🫐🍈🍒🍑🥭🍍🥥🥝🍅🍆🥑🥦🥬🥒🌶️🫑🌽🥕🫒🧄🧅🥔🍠🥐🥯🍞🥖🥨🧀🥚🍳🧈🥞🧇🥓🥩🍗🍖🦴🌭🍔🍟🍕🫓🥪🥙🧆🌮🌯🫔🥗🥘🫕🥫🍝🍜🍲🍛🍣🍱🥟🦪🍤🍙🍚🍘🍥🥠🥮🍢🍡🍧🍨🍦🥧🧁🍰🎂🍮🍭🍬🍫🍿🍩🍪🌰🥜🍯🥛🍼🫖☕🍵🧃🥤🧋🍶🍺🍻🥂🍷🥃🍸🍹🧉🍾🧊🥄🍴🍽️🥣🥡🥢🧂"
    "⚽🏀🏈⚾🥎🎾🏐🏉🥏🎱🪀🏓🏸🏒🏑🥍🏏🪃🥅⛳🪁🏹🎣🤿🥊🥋🎽🛹🛼🛷⛸️🥌🎿⛷️🏂🪂🏋️🤼🤸⛹️🤺🤾🏌️🏇🧘🏄🏊🤽🚣🧗🚵🚴🏆🥇🥈🥉🏅🎖️🏵️🎗️🎫🎟️🎪🤹🎭🩰🎨🎬🎤🎧🎼🎹🥁🪘🎷🎺🪗🎸🎻🎲♟️🎯🎳🎮🎰🧩"
    "🚗🚕🚙🚌🚎🏎️🚓🚑🚒🚐🛻🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍️🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🛩️💺🛰️🚀🛸🚁🛶⛵🚤🛥️🛳️⛴️🚢⚓🪝⛽🚧🚦🚥🚏🗺️🗿🗽🗼🏰🏯🏟️🎡🎢🎠⛲⛱️🏖️🏝️🏜️🌋⛰️🏔️🗻🏕️⛺🏠🏡🏘️🏚️🏗️🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛️⛪🕌🕍🛕🕋⛩️🛤️🛣️🗾🎑🏞️🌅🌄🌠🎇🎆🌇🌆🏙️🌃🌌🌉🌁"
    "⌚📱📲💻⌨️🖥️🖨️🖱️🖲️🕹️🗜️💽💾💿📀📼📷📸📹🎥📽️🎞️📞☎️📟📠📺📻🎙️🎚️🎛️🧭⏱️⏲️⏰🕰️⌛⏳📡🔋🔌💡🔦🕯️🪔🧯🛢️💸💵💴💶💷🪙💰💳💎⚖️🪜🧰🪛🔧🔨⚒️🛠️⛏️🪚🔩⚙️🪤🧱⛓️🧲🔫💣🧨🪓🔪🗡️⚔️🛡️🚬⚰️🪦⚱️🏺🔮📿🧿💈⚗️🔭🔬🕳️🩹🩺💊💉🩸🧬🦠🧫🧪🌡️🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🪣🧴🛎️🔑🗝️🚪🪑🛋️🛏️🛌🧸🪆🖼️🪞🪟🛍️🛒🎁🎈🎏🎀🪄🪅🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷️🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒️🗓️📆📅🗑️📇🗃️🗳️🗄️📋📁📂🗂️🗞️📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇️📐📏🧮📌📍✂️🖊️🖋️✒️🖌️🖍️📝✏️🔍🔎🔏🔐🔒🔓"
)

FALLBACK_GROUPS = [
    ("😂🤣😆😹😄😁😃😀", ["😂", "🤣", "😆", "😄", "😁", "😀", "🥳"]),
    ("😊🙂☺️😇😌🥰😍😘💖💕❤️", ["😊", "🙂", "☺️", "🥰", "😍", "😘", "💖", "✨"]),
    ("😢😭😥😰🥺💔😞😔", ["😢", "😭", "😥", "🥺", "💔", "😞", "😔"]),
    ("😡😠🤬😤💢👿", ["😡", "😠", "🤬", "😤", "💢", "🔥"]),
    ("😱😨😳🤯😯😮😲", ["😱", "😨", "😳", "🤯", "😯", "😮", "😲"]),
    ("😎🤩🥳🔥💯✨", ["😎", "🤩", "🥳", "🔥", "💯", "✨", "⭐"]),
    ("🤔🤨🧐😐😑🙄", ["🤔", "🤨", "🧐", "😐", "😑", "🙄"]),
    ("👍👌✌️🤞👏🙌🙏💪", ["👍", "👌", "✌️", "👏", "🙌", "🙏", "💪"]),
]

SYMBOL_TO_EMOJIS = {
    "$": ["💵", "💰", "💸", "💲", "🤑", "💳", "🪙"],
    "€": ["💶", "💰", "💸", "🤑", "💳"],
    "₽": ["💰", "💸", "💵", "🤑", "💳"],
    "%": ["💯", "📊", "📈", "📉", "🔢"],
    "!": ["❗", "‼️", "⚠️", "💥", "⚡", "🔥"],
    "?": ["❓", "⁉️", "🤔", "🧐", "❔"],
    "✓": ["✅", "✔️", "☑️", "👍", "👌", "💯"],
    "✔": ["✅", "✔️", "☑️", "👍", "👌", "💯"],
    "✕": ["❌", "✖️", "🚫", "⛔", "🛑"],
    "✖": ["❌", "✖️", "🚫", "⛔", "🛑"],
    "♡": ["❤️", "🤍", "🖤", "💖", "💕", "🥰"],
    "♥": ["❤️", "💖", "💕", "💗", "💓", "😍"],
    "★": ["⭐", "🌟", "✨", "💫", "🏆"],
    "☆": ["⭐", "🌟", "✨", "💫", "🤍"],
    "new": ["🆕", "✨", "🔥", "⚡", "💥", "🎉"],
    "ok": ["🆗", "👌", "✅", "👍", "💯"],
    "on": ["🔛", "✅", "⚡", "🔥", "🟢"],
    "off": ["📴", "🛑", "⛔", "❌", "🔴"],
    "up": ["🆙", "⬆️", "📈", "🚀", "🔥"],
    "top": ["🔝", "🏆", "👑", "🔥", "💯"],
    "end": ["🔚", "🏁", "🛑", "👋"],
    "soon": ["🔜", "⏳", "⏰", "✨"],
    "back": ["🔙", "↩️", "⬅️", "🔄"],
    "free": ["🆓", "🎁", "🎉", "✨"],
    "sos": ["🆘", "🚨", "⚠️", "❗", "🔥"],
    "cool": ["🆒", "😎", "🔥", "💯", "✨"],
    "yes": ["✅", "👍", "👌", "💯", "🎉"],
    "no": ["❌", "🚫", "⛔", "👎", "🛑"],
    "love": ["❤️", "💖", "😍", "🥰", "💕"],
    "wow": ["🤩", "😮", "🤯", "✨", "🔥"],
    "fire": ["🔥", "💥", "⚡", "❤️‍🔥", "✨"],
    "plane": ["✈️", "🛫", "🛩️", "🌍", "🚀"],
    "arrow": ["⬇️", "⬆️", "➡️", "⬅️", "🔄"],
}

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

def pad_emojis(emojis: list[str], base_emoji: str, hint_text: str = "", min_count: int = 6) -> list[str]:
    seen = set(emojis)
    res = list(emojis)

    low_hint = hint_text.lower()
    for key, mapped in SYMBOL_TO_EMOJIS.items():
        if key in low_hint:
            for e in mapped:
                if e in SAFE_TELEGRAM_EMOJIS and e not in seen:
                    seen.add(e)
                    res.append(e)
                    if len(res) >= min_count:
                        return res[:8]

    clean_base = base_emoji.replace("\ufe0f", "").replace("\u200d", "")
    if clean_base in SAFE_TELEGRAM_EMOJIS and clean_base not in seen:
        seen.add(clean_base)
        res.append(clean_base)

    anchor = res[0] if res else (clean_base if clean_base in SAFE_TELEGRAM_EMOJIS else "✨")
    for keys, group in FALLBACK_GROUPS:
        if anchor in keys:
            for e in group:
                if e not in seen:
                    seen.add(e)
                    res.append(e)
                    if len(res) >= min_count:
                        return res[:8]

    for e in ["✨", "⭐", "💫", "🔥", "💯", "🎉", "🌟", "⚡"]:
        if e not in seen:
            seen.add(e)
            res.append(e)
            if len(res) >= min_count:
                break

    return res[:8]

def extract_tgs_hints(tgs_bytes: bytes) -> str:
    try:
        raw = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw)
        tokens = []
        pack_nm = str(data.get("nm", "")).strip()
        if pack_nm and len(pack_nm) < 40:
            tokens.append(pack_nm)
        for layer in data.get("layers", []):
            nm = str(layer.get("nm", "")).strip()
            if nm and not nm.lower().startswith(("shape", "layer", "comp", "null", "group", "fill", "stroke", "trim")):
                tokens.append(nm)
            t_data = layer.get("t", {}).get("d", {}).get("k", [])
            for item in t_data:
                txt = item.get("s", {}).get("t", "")
                if txt:
                    tokens.append(str(txt))
        unique = []
        seen = set()
        for t in tokens:
            t_clean = re.sub(r"[^\w\sа-яА-ЯёЁ$€₽%!?✓✔✕✖♡♥★☆+-]", "", t).strip()
            if t_clean and t_clean.lower() not in seen:
                seen.add(t_clean.lower())
                unique.append(t_clean)
        return " ".join(unique)[:100]
    except Exception:
        return ""

async def detect_available_groq_models(session: ClientSession) -> tuple[str | None, str | None, str]:
    url = "https://api.groq.com" + "/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status != 200:
                txt = await resp.text()
                return None, None, f"HTTP {resp.status}: {txt[:120]}"
            data = await resp.json()
            models = [m.get("id", "") for m in data.get("data", [])]
            vision_m = None
            text_m = None
            for m in models:
                low = m.lower()
                if any(bad in low for bad in ("whisper", "guard", "orpheus", "muse", "tts")):
                    continue
                if any(v in low for v in ("vision", "llama-4", "qwen3", "qwen-2.5-vl", "pixtral", "gemma-3")):
                    if not vision_m:
                        vision_m = m
                if any(t in low for t in ("llama-3.3", "llama-3.1", "qwen", "gpt-oss", "gemma")):
                    if not text_m:
                        text_m = m
            if not text_m and models:
                for m in models:
                    if not any(bad in m.lower() for bad in ("whisper", "guard", "orpheus", "muse", "tts")):
                        text_m = m
                        break
            return vision_m, text_m, ""
    except Exception as e:
        return None, None, str(e)

def make_numbered_grid(images_bytes: list[bytes], start_num: int) -> bytes:
    cols = 3
    rows = (len(images_bytes) + cols - 1) // cols
    cell_w, cell_h = 220, 240
    canvas = Image.new("RGB", (cols * cell_w, rows * cell_h), (155, 155, 155))
    draw = ImageDraw.Draw(canvas)

    for i, b in enumerate(images_bytes):
        r = i // cols
        c = i % cols
        x0 = c * cell_w
        y0 = r * cell_h
        try:
            im = Image.open(BytesIO(b))
            if getattr(im, "n_frames", 1) > 1:
                im.seek(im.n_frames // 2)
            im = im.convert("RGBA")
            im.thumbnail((170, 170))
            bg = Image.new("RGBA", im.size, (155, 155, 155, 255))
            comp = Image.alpha_composite(bg, im).convert("RGB")
            px = x0 + (cell_w - comp.width) // 2
            py = y0 + 48 + (170 - comp.height) // 2
            canvas.paste(comp, (px, py))
        except Exception:
            pass
        draw.rectangle([x0 + 6, y0 + 6, x0 + 68, y0 + 38], fill=(25, 25, 25))
        draw.text((x0 + 16, y0 + 14), f"#{start_num + i}", fill=(255, 255, 255))

    out = BytesIO()
    canvas.save(out, format="JPEG", quality=88)
    return out.getvalue()

async def analyze_batch(
    session: ClientSession,
    batch_items: list[dict],
    start_num: int,
    vision_model: str | None,
    text_model: str | None,
) -> tuple[dict[int, list[str]], str]:
    url = "https://api.groq.com" + "/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    hints_lines = []
    for idx, item in enumerate(batch_items):
        num = start_num + idx
        h = item["hint"]
        b = item["base"]
        hints_lines.append(f"#{num}: base={b}" + (f", label='{h}'" if h else ""))
    hints_block = "\n".join(hints_lines)

    prompt = (
        f"You see {len(batch_items)} sticker/emoji icons numbered #{start_num} to #{start_num + len(batch_items) - 1} on a gray background.\n"
        f"Metadata hints:\n{hints_block}\n\n"
        "Look carefully at EVERY individual icon (letters, symbols, currency, arrows, checkmarks, objects, faces, gestures). "
        "For EACH number, output its number followed by 6 to 8 relevant standard Unicode emojis matching that specific icon or letter. "
        "Format strictly one per line, e.g.:\n"
        f"#{start_num}: 🔥💥⚡❤️‍🔥✨🌟\n"
        "Do NOT repeat the same emoji set for different icons. No extra words."
    )

    grid_bytes = make_numbered_grid([x["img"] for x in batch_items], start_num)
    b64_img = base64.b64encode(grid_bytes).decode("utf-8")

    models_to_try = []
    if vision_model:
        models_to_try.append((vision_model, True))
    if text_model and text_model != vision_model:
        models_to_try.append((text_model, False))

    last_err = ""
    for model_name, use_image in models_to_try:
        if use_image:
            content = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
            ]
        else:
            content = prompt

        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": content}],
            "temperature": 0.4,
            "max_tokens": 700,
        }

        for attempt in range(3):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=45) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(3 + attempt * 2)
                        last_err = f"{model_name} HTTP 429 (Rate limit)"
                        continue
                    if resp.status != 200:
                        txt = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {txt[:140]}"
                        break
                    data = await resp.json()
                    raw_text = data["choices"][0]["message"]["content"]
                    parsed: dict[int, list[str]] = {}
                    for line in raw_text.splitlines():
                        m = re.search(r"#?(\d+)\s*[:\-–=]\s*(.+)", line)
                        if m:
                            num = int(m.group(1))
                            ems = extract_safe_emojis(m.group(2))
                            if ems:
                                parsed[num] = ems
                    if parsed:
                        return parsed, ""
                    last_err = f"{model_name}: empty parse"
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
async def block_strangers(message: Message):
    await message.answer("⛔️ Доступ запрещён, это частный бот.")

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 6–8 подходящих смайликов для каждого элемента!"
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю превью...")

    items_data = []
    for idx, item in enumerate(sticker_set.stickers, 1):
        thumb = item.thumbnail if item.thumbnail else item
        file_io = BytesIO()
        await bot.download(thumb, destination=file_io)
        img_bytes = file_io.getvalue()

        hint = ""
        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                hint = extract_tgs_hints(tgs_io.getvalue())
            except Exception:
                pass

        base_em = item.emoji if item.emoji else "✨"
        items_data.append({
            "sticker": item,
            "img": img_bytes,
            "base": base_em,
            "hint": hint,
        })

        if idx % 15 == 0 or idx == total:
            try:
                await status_msg.edit_text(f"Загружено превью: {idx} из {total}...")
            except Exception:
                pass

    results_map: dict[int, list[str]] = {}
    first_warn = ""
    batch_size = 6

    async with ClientSession() as session:
        vision_m, text_m, model_err = await detect_available_groq_models(session)
        if model_err:
            first_warn = model_err

        for start_idx in range(0, total, batch_size):
            batch = items_data[start_idx : start_idx + batch_size]
            start_num = start_idx + 1
            end_num = start_idx + len(batch)
            try:
                await status_msg.edit_text(
                    f"Анализирую картинки: {start_num}–{end_num} из {total}..."
                )
            except Exception:
                pass

            parsed, err = await analyze_batch(session, batch, start_num, vision_m, text_m)
            results_map.update(parsed)
            if err and not first_warn:
                first_warn = err
            await asyncio.sleep(1.5)

    input_stickers = []
    for i, entry in enumerate(items_data, 1):
        raw_ems = results_map.get(i, [])
        final_ems = pad_emojis(raw_ems, entry["base"], entry["hint"], min_count=6)
        st = entry["sticker"]
        input_stickers.append(
            InputSticker(
                sticker=st.file_id,
                format=detect_format(st),
                emoji_list=final_ems,
            )
        )

    await status_msg.edit_text(f"Собираю готовый набор ({total} шт.)...")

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

            await asyncio.sleep(1.2)
            if extra_idx % 10 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в набор: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n\n⚠️ Заметка ИИ: {first_warn[:140]}" if first_warn else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def self_ping_loop():
    await asyncio.sleep(60)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_PUBLIC_URL, timeout=15) as resp:
                    logging.info(f"Self-ping status: {resp.status}")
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
