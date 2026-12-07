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
from PIL import Image
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (
    os.environ.get("GROQ_API_KEY", "").strip()
    or os.environ.get("OPENROUTER_API_KEY", "").strip()
)
ALLOWED_USER_ID = 473133388
SELF_URL = "https://podbor4ik.onrender.com"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙🥲😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳🥸😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖"
    "😺😸😹😻😼😽🙀😿😾🙈🙉🙊💋💌💘💝💖💗💓💞💕💟💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳️💣💬🗨️🗯️💭💤"
    "👋🤚🖐️✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🪶🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔"
    "🌸💮🏵️🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃🍄🌰🦀🦞🦐🦑"
    "🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶️🫑🥒🥬🥦🧄🧅🥜🫘🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸️🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹️🎰🎲🧩🧸🪅🪩🪆♠️♥️♦️♣️♟️🃏🀄🎴🎭🖼️🎨🧵🪡🧶🪢"
    "🚗🚕🚙🚌🚎🏎️🚓🚑🚒🚐🛻🚚🚛🚜🦯🦽🦼🛴🚲🛵🏍️🛺🚨🚔🚍🚘🚖🚡🚠🚟🚃🚋🚞🚝🚄🚅🚈🚂🚆🚇🚊🚉✈️🛫🛬🛩️💺🛰️🚀🛸🚁🛶⛵🚤🛥️🛳️⛴️🚢⚓🪝⛽🚧🚦🚥🚏🗺️🗿🗽🗼🏰🏯🏟️🎡🎢🎠⛲⛱️🏖️🏝️🏜️🌋⛰️🏔️🗻🏕️⛺🏠🏡🏘️🏚️🏗️🏭🏢🏬🏣🏤🏥🏦🏨🏪🏫🏩💒🏛️⛪🕌🕍🛕🕋⛩️🛤️🛣️🗾🎑🏞️🌅🌄🌠🎇🎆🌇🌆🏙️🌃🌌🌉🌁"
    "⌚📱📲💻⌨️🖥️🖨️🖱️🖲️🕹️🗜️💽💾💿📀📼📷📸📹🎥📽️🎞️📞☎️📟📠📺📻🎙️🎚️🎛️🧭⏱️⏲️⏰🕰️⌛⏳📡🔋🔌💡🔦🕯️🪔🧯🛢️💸💵💴💶💷🪙💰💳💎⚖️🪜🧰🪛🔧🔨⚒️🛠️⛏️🪚🔩⚙️🪤🧱⛓️🧲🔫💣🧨🪓🔪🗡️⚔️🛡️🚬⚰️🪦⚱️🏺📿💈⚗️🔭🔬🕳️🩹🩺💊💉🩸🧬🦠🧫🧪🌡️🧹🪠🧺🧻🚽🚰🚿🛁🛀🧼🪥🪒🧽🪣🧴🛎️🔑🗝️🚪🪑🛋️🛏️🛌🧸🪆🖼️🪞🪟🛍️🛒🎁🎈🎏🎀🪄🪅🎊🎉🎎🏮🎐🧧✉️📩📨📧💌📥📤📦🏷️🪧📪📫📬📭📮📯📜📃📄📑🧾📊📈📉🗒️🗓️📆📅🗑️📇🗃️🗳️🗄️📋📁📂🗂️🗞️📰📓📔📒📕📗📘📙📚📖🔖🧷🔗📎🖇️📐📏🧮📌📍✂️🖊️🖋️✒️🖌️🖍️📝✏️🔍🔎🔏🔐🔒🔓"
    "❤️🧡💛💚💙💜🖤🤍🤎💔❣️💕💞💓💗💖💘💝💟☮️✝️☪️🕉️☸️✡️🔯🕎☯️☦️🛐⛎♈♉♊♋♌♍♎♏♐♑♒♓🆔⚛️🉑☢️☣️📴📳🈶🈚🈸🈺🈷️✴️🆚💮🉐㊙️㊗️🈴🈵🈹🈲🅰️🅱️🆎🆑🅾️🆘❌⭕🛑⛔📛🚫💯💢♨️🚷🚯🚳🚱🔞📵🚭❗❕❓❔‼️⁉️🔅🔆〽️⚠️🚸🔱⚜️🔰♻️✅🈯💹❇️✳️❎🌐💠Ⓜ️🌀💤🏧🚾♿🅿️🛗🈳🈂️🛂🛃🛄🛅🚹🚺🚼⚧️🚻🚮🎦📶🈁🔣ℹ️🔤🔡🔠🆖🆗🆙🆒🆕🆓0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔢#️⃣*️⃣⏏️▶️⏸️⏯️⏹️⏺️⏭️⏮️⏩⏪⏫⏬◀️🔼🔽➡️⬅️⬆️⬇️↗️↘️↙️↖️↕️↔️↪️↩️⤴️⤵️🔀🔁🔂🔄🔃🎵🎶➕➖➗✖️♾️💲💱™️©️®️👁️‍🗨️🔚🔙🔛🔝🔜〰️➰➿✔️☑️🔘🔴🟠🟡🟢🔵🟣⚫⚪🟤🔺🔻🔸🔹🔶🔷🔳🔲▪️▫️◾◽◼️◻️🟥🟧🟨🟩🟦🟪⬛⬜🟫🔈🔇🔉🔊🔔🔕📣📢💬💭🗯️♠️♣️♥️♦️🃏🎴🀄🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛🕜🕝🕞🕟🕠🕡🕢🕣🕤🕥🕦🕧"
    "☀️🌤️⛅🌥️☁️🌦️🌧️⛈️🌩️🌨️❄️☃️⛄🌬️💨🌪️🌫️🌊💧☔⚡🌈⭐🌟✨💫☄️🌍🌎🌏🪐🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌝🌞"
)

DIGIT_GROUPS = {
    "0": ["0️⃣", "🔢", "💯", "⭕", "🎱", "🔄"],
    "1": ["1️⃣", "🥇", "☝️", "🔢", "✨", "🎯"],
    "2": ["2️⃣", "🥈", "✌️", "🔢", "👯", "✨"],
    "3": ["3️⃣", "🥉", "🔢", "🤟", "☘️", "✨"],
    "4": ["4️⃣", "🔢", "🍀", "🐾", "🎲", "✨"],
    "5": ["5️⃣", "🖐️", "🔢", "⭐", "✋", "✨"],
    "6": ["6️⃣", "🔢", "🎲", "🕕", "✨", "🎯"],
    "7": ["7️⃣", "🎰", "🔢", "🌈", "🍀", "✨"],
    "8": ["8️⃣", "🎱", "♾️", "🔢", "🕗", "✨"],
    "9": ["9️⃣", "🔢", "🕘", "✨", "🎯", "💯"],
}

LETTER_EMOJIS = ["🔤", "🅰️", "🅱️", "🔠", "🔡", "💬", "💭"]

SEMANTIC_GROUPS = [
    (["😀", "😃", "😄", "😁", "😆", "😅", "🤣", "😂", "🙂", "😊", "😇", "😉", "😋", "😛", "😜", "🤪", "😝"], ["😄", "😁", "😆", "😂", "🤣", "😊", "😉", "🥳"]),
    (["🥰", "😍", "🤩", "😘", "😗", "😚", "😙", "❤️", "🧡", "💛", "💚", "💙", "💜", "💖", "💗", "💓", "💞", "💕", "💘", "💝"], ["🥰", "😍", "😘", "❤️", "💖", "💕", "💘", "✨"]),
    (["😢", "😭", "🥺", "😞", "😔", "😟", "😕", "🙁", "☹️", "😣", "😖", "😫", "😩", "💔", "😥", "😓"], ["😢", "😭", "🥺", "💔", "😞", "😔", "😥", "😿"]),
    (["😡", "😠", "🤬", "😤", "👿", "😈", "💢", "💥"], ["😡", "😠", "🤬", "😤", "💢", "👿", "🔥", "💥"]),
    (["😱", "😨", "😰", "😳", "🤯", "😮", "😯", "😲", "😵", "🥴"], ["😱", "😳", "🤯", "😲", "😨", "😰", "😮", "💫"]),
    (["🤔", "🤨", "🧐", "🙄", "😒", "😑", "😐", "😶", "🤫", "🤭", "🤐"], ["🤔", "🤨", "🧐", "🙄", "😒", "🤭", "🤫", "😐"]),
    (["😴", "😪", "🥱", "🤤", "💤"], ["😴", "😪", "🥱", "💤", "🛌", "🌙", "✨", "😌"]),
    (["🤢", "🤮", "🤧", "🤒", "🤕", "😷", "🥵", "🥶"], ["🤢", "🤮", "🤒", "🤕", "🤧", "😷", "🥵", "🥶"]),
    (["😎", "🤓", "🥳", "🤠", "🤑", "🤡", "👻", "💀", "👽", "🤖", "💩"], ["😎", "🥳", "🤩", "🔥", "✨", "💯", "🎉", "👑"]),
    (["👍", "👎", "👌", "✌️", "🤞", "🤟", "🤘", "🤙", "👏", "🙌", "🙏", "🤝", "💪"], ["👍", "👌", "✌️", "👏", "🙌", "🙏", "💪", "✨"]),
    (["🔥", "⚡", "💥", "✨", "🌟", "⭐", "💫", "💯", "🎉", "🎊"], ["🔥", "⚡", "💥", "✨", "🌟", "💯", "🚀", "🎉"]),
    (["💲", "💵", "💴", "💶", "💷", "💰", "💳", "🪙", "💸", "💎"], ["💲", "💵", "💰", "💸", "🪙", "💎", "🤑", "📈"]),
    (["✅", "✔️", "☑️", "🆗", "🟢"], ["✅", "✔️", "☑️", "👍", "🆗", "🟢", "💯", "✨"]),
    (["❌", "✖️", "🚫", "⛔", "🛑", "❗", "‼️", "❓", "⁉️"], ["❌", "🚫", "⛔", "🛑", "❗", "❓", "⚠️", "💢"]),
    (["➡️", "⬅️", "⬆️", "⬇️", "↗️", "↘️", "↙️", "↖️", "🔄", "🔃"], ["➡️", "⬅️", "⬆️", "⬇️", "🔄", "🎯", "📍", "⚡"]),
    (["✈️", "🛫", "🛬", "🚀", "🛸", "🚗", "🚕", "🏎️"], ["✈️", "🛫", "🚀", "🛸", "🌍", "💨", "⚡", "✨"]),
]

DEFAULT_FALLBACK = ["😀", "😄", "✨", "🔥", "👍", "💫", "🎉"]


def clean_single_emoji(raw: str) -> str:
    if not raw:
        return ""
    if raw in SAFE_TELEGRAM_EMOJIS:
        return raw
    stripped = raw.replace("\ufe0f", "").replace("\u200d", "")
    if stripped in SAFE_TELEGRAM_EMOJIS:
        return stripped
    for ch in raw:
        if ch in SAFE_TELEGRAM_EMOJIS:
            return ch
        if (ch + "\ufe0f") in SAFE_TELEGRAM_EMOJIS:
            return ch + "\ufe0f"
    return ""


def extract_valid_emojis(text: str) -> list[str]:
    if not text:
        return []
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    result = []
    seen = set()
    i = 0
    while i < len(text):
        found = ""
        for length in (3, 2, 1):
            chunk = text[i : i + length]
            cleaned = clean_single_emoji(chunk)
            if cleaned and cleaned in SAFE_TELEGRAM_EMOJIS:
                found = cleaned
                i += length
                break
        if found:
            if found not in seen:
                seen.add(found)
                result.append(found)
        else:
            i += 1
    return result


def pad_emojis(emojis: list[str], base_emoji: str, hint: str = "", target_min: int = 6, target_max: int = 8) -> list[str]:
    clean_hint = (hint or "").strip()
    if len(clean_hint) == 1 and clean_hint in DIGIT_GROUPS:
        return list(DIGIT_GROUPS[clean_hint])

    if re.fullmatch(r"[A-Za-zА-Яа-яЁё]", clean_hint):
        return list(LETTER_EMOJIS)

    valid = []
    seen = set()
    for e in emojis:
        c = clean_single_emoji(e)
        if c and c not in seen:
            seen.add(c)
            valid.append(c)

    base_clean = clean_single_emoji(base_emoji)
    if base_clean and base_clean not in seen and len(valid) < target_max:
        seen.add(base_clean)
        valid.append(base_clean)

    if len(valid) < target_min:
        seed = valid[0] if valid else base_clean
        pool = DEFAULT_FALLBACK
        for triggers, group in SEMANTIC_GROUPS:
            if seed in triggers or seed in group:
                pool = group
                break
        for candidate in pool:
            c = clean_single_emoji(candidate)
            if c and c not in seen:
                seen.add(c)
                valid.append(c)
            if len(valid) >= target_min:
                break

    for candidate in DEFAULT_FALLBACK:
        if len(valid) >= target_min:
            break
        c = clean_single_emoji(candidate)
        if c and c not in seen:
            seen.add(c)
            valid.append(c)

    return valid[:target_max] if valid else ["😀", "😄", "✨", "👍", "🔥", "💫"]


def extract_tgs_hints(tgs_bytes: bytes) -> str:
    try:
        raw_json = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw_json)
        tokens = []
        pack_name = str(data.get("nm", "")).strip()
        if pack_name and not pack_name.lower().startswith("comp"):
            tokens.append(pack_name)

        def walk_layers(layers):
            if not isinstance(layers, list):
                return
            for layer in layers:
                if not isinstance(layer, dict):
                    continue
                nm = str(layer.get("nm", "")).strip()
                if nm and not re.match(r"^(Shape|Layer|Null|Mask|Group|Path|Fill|Stroke|Transform|Pre-comp|Comp)\s*\d*$", nm, re.I):
                    tokens.append(nm)
                txt_data = layer.get("t", {}).get("d", {}).get("k", [])
                if isinstance(txt_data, list):
                    for item in txt_data:
                        s_val = item.get("s", {}).get("t", "") if isinstance(item, dict) else ""
                        if s_val:
                            tokens.append(str(s_val).strip())

        walk_layers(data.get("layers", []))
        for asset in data.get("assets", []):
            if isinstance(asset, dict):
                walk_layers(asset.get("layers", []))

        unique = []
        seen = set()
        for t in tokens:
            t_clean = re.sub(r"\s+", " ", t).strip()
            if t_clean and t_clean.lower() not in seen:
                seen.add(t_clean.lower())
                unique.append(t_clean)
        return ", ".join(unique)[:80]
    except Exception:
        return ""


def render_preview_tile(img_bytes: bytes) -> Image.Image:
    tile_size = 160
    canvas = Image.new("RGBA", (tile_size, tile_size), (160, 160, 160, 255))
    try:
        im = Image.open(BytesIO(img_bytes))
        n_frames = getattr(im, "n_frames", 1)
        frame_idx = n_frames // 2 if n_frames > 1 else 0
        im.seek(frame_idx)
        frame = im.convert("RGBA")
        frame.thumbnail((140, 140), Image.Resampling.LANCZOS)
        offset = ((tile_size - frame.width) // 2, (tile_size - frame.height) // 2)
        canvas.paste(frame, offset, frame)
    except Exception:
        pass
    return canvas.convert("RGB")


def build_grid_image(tiles: list[Image.Image]) -> bytes:
    cols = 3
    rows = (len(tiles) + cols - 1) // cols
    cell_w, cell_h = 170, 190
    grid = Image.new("RGB", (cols * cell_w, rows * cell_h), (140, 140, 140))
    for idx, tile in enumerate(tiles):
        r = idx // cols
        c = idx % cols
        x = c * cell_w + 5
        y = r * cell_h + 25
        grid.paste(tile, (x, y))
    out = BytesIO()
    grid.save(out, format="JPEG", quality=85)
    return out.getvalue()


async def get_available_groq_models(session: ClientSession) -> tuple[list[str], list[str]]:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    vision_models = []
    text_models = []
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                for m in data.get("data", []):
                    mid = m.get("id", "")
                    low = mid.lower()
                    if any(skip in low for skip in ("whisper", "guard", "orpheus", "tts", "muse", "compound")):
                        continue
                    if "vision" in low or "llama-4" in low:
                        vision_models.append(mid)
                    else:
                        text_models.append(mid)
    except Exception as e:
        logging.warning(f"Failed to list Groq models: {e}")

    preferred_text = [
        "llama-3.3-70b-versatile",
        "qwen/qwen3.8-27b",
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "llama-3.1-8b-instant",
    ]
    ordered_text = [m for m in preferred_text if m in text_models] + [m for m in text_models if m not in preferred_text]
    if not ordered_text:
        ordered_text = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
    return vision_models, ordered_text


async def analyze_batch_with_groq(
    session: ClientSession,
    batch_items: list[dict],
    vision_models: list[str],
    text_models: list[str],
) -> dict[int, list[str]]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    lines = []
    for local_idx, item in enumerate(batch_items, 1):
        hint_part = f" | hint: '{item['hint']}'" if item["hint"] else ""
        base_part = f" | orig_emoji: {item['base']}" if item["base"] else ""
        lines.append(f"{local_idx}.{base_part}{hint_part}")

    prompt_text = (
        "You are an emoji tagging assistant for Telegram sticker/emoji packs.\n"
        "For each numbered item below, output 6 to 8 relevant standard Unicode emojis.\n"
        "Rules:\n"
        "- If an item is a single digit 0-9, output digit/number emojis (e.g. 1️⃣🥇☝️🔢).\n"
        "- If an item is a single alphabet letter (A-Z or А-Я), output ONLY text/letter emojis: 🔤🅰️🅱️🔠🔡💬💭 (no pencils or folders).\n"
        "- If an item is a symbol, gesture, face, or object, match its exact meaning and emotion.\n"
        "- Format strictly one line per item: `1: 😀😄😆...`\n"
        "- No words, no explanations.\n\n"
        "Items:\n" + "\n".join(lines)
    )

    models_to_try = (vision_models[:1] if vision_models else []) + text_models[:3]

    for model_name in models_to_try:
        use_image = model_name in vision_models
        if use_image:
            grid_bytes = build_grid_image([it["tile"] for it in batch_items])
            b64_img = base64.b64encode(grid_bytes).decode("utf-8")
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt_text + "\nLook at the 3x2 image grid ordered left-to-right, top-to-bottom."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                    ],
                }
            ]
        else:
            messages = [{"role": "user", "content": prompt_text}]

        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 500,
        }

        for attempt in range(3):
            try:
                async with session.post(url, json=payload, headers=headers, timeout=25) as resp:
                    if resp.status == 429:
                        wait_sec = 4.0 + attempt * 3.0
                        await asyncio.sleep(wait_sec)
                        continue
                    if resp.status != 200:
                        break
                    data = await resp.json()
                    content = data["choices"][0]["message"]["content"]
                    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
                    parsed: dict[int, list[str]] = {}
                    for line in content.splitlines():
                        m = re.match(r"^\s*(\d+)\s*[:.\-\)]\s*(.+)$", line)
                        if m:
                            num = int(m.group(1))
                            ems = extract_valid_emojis(m.group(2))
                            if ems:
                                parsed[num] = ems
                    if parsed:
                        return parsed
                    break
            except Exception:
                await asyncio.sleep(1.5)

    return {}


def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"


@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    if message.from_user.id != ALLOWED_USER_ID:
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 6–8 подходящих смайликов для каждого элемента!"
    )


@dp.message(F.text.contains("t.me/addemoji/") | F.text.contains("t.me/addstickers/"))
async def clone_pack(message: Message):
    if message.from_user.id != ALLOWED_USER_ID:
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
    await status_msg.edit_text(f"Найдено элементов: {total}. Загружаю и анализирую...")

    items_data = []
    for item in sticker_set.stickers:
        hint = ""
        if item.is_animated:
            tgs_io = BytesIO()
            try:
                await bot.download(item, destination=tgs_io)
                hint = extract_tgs_hints(tgs_io.getvalue())
            except Exception:
                hint = ""

        thumb = item.thumbnail if item.thumbnail else item
        img_io = BytesIO()
        try:
            await bot.download(thumb, destination=img_io)
            tile = render_preview_tile(img_io.getvalue())
        except Exception:
            tile = Image.new("RGB", (160, 160), (160, 160, 160))

        base_em = item.emoji or ""
        if not hint and len(base_em.strip()) == 1 and base_em.strip() in DIGIT_GROUPS:
            hint = base_em.strip()

        items_data.append({
            "sticker": item,
            "base": base_em,
            "hint": hint,
            "tile": tile,
        })

    input_stickers = []
    batch_size = 6

    async with ClientSession() as session:
        vision_models, text_models = await get_available_groq_models(session)

        for start_idx in range(0, total, batch_size):
            batch = items_data[start_idx : start_idx + batch_size]
            parsed_map = await analyze_batch_with_groq(session, batch, vision_models, text_models)

            for local_i, b_item in enumerate(batch, 1):
                ai_emojis = parsed_map.get(local_i, [])
                final_emojis = pad_emojis(ai_emojis, b_item["base"], b_item["hint"], target_min=6, target_max=8)
                st = b_item["sticker"]
                input_stickers.append(
                    InputSticker(
                        sticker=st.file_id,
                        format=detect_format(st),
                        emoji_list=final_emojis,
                    )
                )

            done_cnt = min(start_idx + batch_size, total)
            if done_cnt % 18 == 0 or done_cnt == total:
                try:
                    await status_msg.edit_text(f"Обработано: {done_cnt} из {total}...")
                except Exception:
                    pass
            await asyncio.sleep(2.0)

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
            await asyncio.sleep(1.0)

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}"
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
                async with session.get(SELF_URL, timeout=10) as resp:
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
    logging.info("Podbor4ik started successfully!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
