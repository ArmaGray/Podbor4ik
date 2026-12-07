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
RENDER_EXTERNAL_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀💩🤡👹👺👻👽👾🤖😺😸😹😻😼😽🙀😿😾"
    "👋🤚🖐✋🖖👌🤌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦵🦿🦶👂🦻👃🧠🫀🫁🦷🦴👀👁👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴👯🧖🧗🤺🏇⛷🏂🏌🏄🚣🏊⛹🏋🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "💋💌💘💝💖💗💓💞💕💟❣️💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳💣💬👁️‍🗨️🗨🗯💭💤"
    "🐵🐒🦍🦧🐶🐕🦮🐕‍🦺🐩🐺🦊🦝🐱🐈🦁🐯🐅🐆🐴🐎🦄🦓🦌🦬🐮🐂🐃🐄🐷🐖🐗🐽🐏🐑🐐🐪🐫🦙🦒🐘🦣🦏🦛🐭🐁🐀🐹🐰🐇🐿🦫🦔🦇🐻🐨🐼🦥🦦🦨🦘🦡🐾🦃🐔🐓🐣🐤🐥🐦🐧🕊🦅🦆🦢🦉🦤🪶🦩🦚🦜🐸🐊🐢🦎🐍🐲🐉🦕🦖🐳🐋🐬🦭🐟🐠🐡🦈🐙🐚🐌🦋🐛🐜🐝🪲🐞🦗🪳🕷🕸🦂🦟🪰🪱🦠"
    "💐🌸💮🏵🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶🫑🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "🌍🌎🌏🌐🗺🧭🏔⛰🌋🗻🏕🏖🏜🏝🏞🏟🏛🏗🧱🪨🪵🛖🏘🏚🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩🕋⛲⛺🌁🌃🏙🌄🌅🌆🌇🌉♨️🎠🎡🎢💈🎪🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎🏍🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣🛤🛢⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳⛴🛥🚢✈️🛩🛫🛬🪂💺🚁🚟🚠🚡🛰🚀🛸"
    "🛎🧳⌛⏳⌚⏰⏱⏲🕰🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡☀️🌝🌞🪐⭐🌟🌠🌌☁️⛅⛈🌤🌥🌦🌧🌨🌩🌪🌫🌬🌀🌈🌂☂️☔⚡❄️☃️⛄☄️🔥💧🌊"
    "🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗🎟🎫🎖🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹🎰🎲🧩🧸🪅🪆♠️♥️♦️♣️♟🃏🀄🎴🎭🖼🎨🧵🪡🧶🪢"
    "👓🕶🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖⛑📿💄💍💎"
    "🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙🎚🎛🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎️📞📟📠🔋🔌💻🖥🖨⌨️🖱🖲💽💾💿📀🧮🎥🎞📽🎬📺📷📸📹📼🔍🔎🕯💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞📑🔖🏷💰🪙💴💵💶💷💸💳🧾💹✉️📧📨📩📤📥📦📫📪📬📭📮🗳✏️✒️🖋🖊🖌🖍📝💼📁📂🗂📅📆🗒🗓📇📈📉📊📋📌📍📎🖇📏📐✂️🗃🗄🗑🔒🔓🔏🔐🔑🗝🔨🪓⛏⚒🛠🗡⚔️🔫🪃🏹🛡🪚🔧🪛🔩⚙️🗜⚖️🦯🔗⛓🪝🧰🧲🪜⚗️🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏🛋🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰️🪦⚱️🗿🪧"
    "🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠️🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢️☣️⬆️↗️➡️↘️⬇️↙️⬅️↖️↕️↔️↩️↪️⤴️⤵️🔃🔄🔙🔚🔛🔜🔝🛐⚛️🕉✡️☸️☯️✝️☦️☪️☮️🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶️⏩⏭⏯◀️⏪⏮🔼⏫🔽⏬⏸⏹⏺⏏️🎦🔅🔆📶📳📴♀️♂️⚧✖️➕➖➗♾‼️⁉️❓❔❕❗〰️💱💲⚕️♻️⚜️🔱📛🔰⭕✅☑️✔️❌❎➰➿〽️✳️✴️❇️©️®️™️#️⃣*️⃣0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔠🔡🔢🔣🔤🅰️🆎🅱️🆑🆒🆓🆔🆕🆖🅾️🆗🅿️🆘🆙🆚🈁🈂️🈷️🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗️㊙️🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼️◻️◾◽▪️▫️🔶🔷🔸🔹🔺🔻💠🔘🔳🔲"
)

EMOJI_CLUSTERS = [
    ["😀", "😃", "😄", "😁", "😆", "😊", "🙂", "🤗"],
    ["😂", "🤣", "😆", "😹", "😝", "😜", "🤪", "🥳"],
    ["🥰", "😍", "😘", "💖", "💗", "💓", "💕", "❤️"],
    ["😢", "😭", "🥺", "😞", "😔", "😟", "💔", "😿"],
    ["😡", "😠", "🤬", "😤", "💢", "👿", "🔥", "💥"],
    ["😱", "😨", "😰", "😥", "😳", "🤯", "😵", "😮"],
    ["😎", "🤩", "🥳", "🔥", "✨", "💯", "👑", "🚀"],
    ["🤔", "🧐", "🤨", "🙄", "😒", "😑", "😐", "🤷"],
    ["😴", "🥱", "😪", "🤤", "😌", "💤", "🌙", "🛏"],
    ["🤢", "🤮", "🤧", "🤒", "🤕", "🥴", "😵", "💀"],
    ["👍", "👌", "✌️", "🤞", "👏", "🙌", "💪", "🤝"],
    ["👎", "🤦", "🤷", "🙅", "🚫", "❌", "💢", "😒"],
    ["🎉", "🎊", "🎈", "🎁", "🎂", "🥂", "🍾", "✨"],
    ["🐱", "🐶", "🐰", "🐻", "🐼", "🦊", "🦁", "🐾"],
    ["🔤", "🔠", "🔡", "📝", "✍️", "💬", "✨", "📌"],
]

SYMBOL_HINTS = {
    "$": ["💰", "💵", "💸", "🤑", "🪙", "💎", "📈", "💳"],
    "usd": ["💰", "💵", "💸", "🤑", "🪙", "💎", "📈", "💳"],
    "money": ["💰", "💵", "💸", "🤑", "🪙", "💎", "📈", "💳"],
    "check": ["✅", "✔️", "☑️", "👍", "👌", "💯", "🎯", "✨"],
    "ok": ["👌", "✅", "👍", "💯", "✔️", "😊", "🙌", "✨"],
    "new": ["🆕", "✨", "🔥", "🚀", "⭐", "💥", "🎉", "⚡"],
    "fire": ["🔥", "💥", "⚡", "✨", "💯", "🌶", "🚀", "😎"],
    "heart": ["❤️", "💖", "💗", "💕", "🥰", "😍", "💓", "❣️"],
    "love": ["❤️", "💖", "🥰", "😍", "😘", "💕", "💘", "💓"],
    "plane": ["✈️", "🛫", "🚀", "🌍", "🗺", "🧳", "☁️", "💨"],
    "arrow": ["⬇️", "➡️", "⬆️", "⬅️", "🔄", "🎯", "📍", "⚡"],
    "star": ["⭐", "🌟", "✨", "💫", "🏆", "🥇", "👑", "🎉"],
    "crown": ["👑", "🏆", "🥇", "💎", "✨", "😎", "🔥", "⭐"],
    "warning": ["⚠️", "🚨", "❗", "‼️", "🚫", "⛔", "🔥", "💥"],
    "cross": ["❌", "🚫", "⛔", "✖️", "👎", "💢", "❗", "🛑"],
    "music": ["🎵", "🎶", "🎧", "🎤", "🎸", "🎹", "🔥", "💃"],
    "time": ["⏰", "⌚", "⏳", "⌛", "⚡", "🔔", "📅", "🚀"],
    "search": ["🔍", "🔎", "🧐", "🤔", "💡", "👀", "📌", "📋"],
    "idea": ["💡", "✨", "🧠", "⚡", "🔥", "🚀", "🌟", "🎯"],
}

def sanitize_to_single_safe_emojis(raw_text: str) -> list[str]:
    cleaned = raw_text.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
    result = []
    seen = set()
    for ch in cleaned:
        if ch in SAFE_TELEGRAM_EMOJIS and ch not in seen:
            seen.add(ch)
            result.append(ch)
    return result

def expand_emojis(base_list: list[str], fallback_emoji: str, hint_text: str = "", target_min: int = 6, target_max: int = 8) -> list[str]:
    result = []
    seen = set()

    def add_item(e: str):
        e_clean = e.replace("\ufe0f", "").replace("\u200d", "").replace("\u20e3", "")
        if e_clean in SAFE_TELEGRAM_EMOJIS and e_clean not in seen and len(result) < target_max:
            seen.add(e_clean)
            result.append(e_clean)

    for e in base_list:
        add_item(e)

    hint_lower = hint_text.lower()
    for kw, kw_emojis in SYMBOL_HINTS.items():
        if kw in hint_lower:
            for e in kw_emojis:
                add_item(e)

    if not result:
        add_item(fallback_emoji)
    if not result:
        add_item("😀")

    anchor = result[0]
    for cluster in EMOJI_CLUSTERS:
        if anchor in cluster:
            for c in cluster:
                if len(result) >= target_min:
                    break
                add_item(c)
            break

    if len(result) < target_min:
        for c in EMOJI_CLUSTERS[0]:
            if len(result) >= target_min:
                break
            add_item(c)

    return result[:target_max]

def extract_tgs_hints(tgs_bytes: bytes) -> str:
    try:
        raw_json = gzip.decompress(tgs_bytes).decode("utf-8", errors="ignore")
        data = json.loads(raw_json)
        words = []
        if isinstance(data, dict):
            nm = str(data.get("nm", "")).strip()
            if nm and not nm.lower().startswith("comp"):
                words.append(nm)
            for layer in data.get("layers", []):
                if isinstance(layer, dict):
                    lnm = str(layer.get("nm", "")).strip()
                    if lnm and len(lnm) > 1 and not lnm.lower().startswith(("shape", "layer", "null", "pre-comp")):
                        words.append(lnm)
                    txt = layer.get("t", {}).get("d", {}).get("k", [])
                    if isinstance(txt, list):
                        for item in txt:
                            t_val = item.get("s", {}).get("t", "") if isinstance(item, dict) else ""
                            if t_val:
                                words.append(str(t_val))
        unique_words = []
        seen = set()
        for w in words:
            w_clean = re.sub(r"[^a-zA-Zа-яА-Я0-9$!?%+-]", " ", w).strip()
            if w_clean and w_clean.lower() not in seen:
                seen.add(w_clean.lower())
                unique_words.append(w_clean)
        return ", ".join(unique_words[:6])
    except Exception:
        return ""

def prepare_preview_image(image_bytes: bytes) -> Image.Image:
    try:
        img = Image.open(BytesIO(image_bytes))
        n_frames = getattr(img, "n_frames", 1)
        if n_frames > 1:
            indices = [0, n_frames // 2, n_frames - 1]
            strip = Image.new("RGB", (128 * 3, 128), (160, 160, 160))
            for pos, f_idx in enumerate(indices):
                img.seek(f_idx)
                frame = img.convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
                bg = Image.new("RGBA", (128, 128), (160, 160, 160, 255))
                bg.paste(frame, (0, 0), frame)
                strip.paste(bg.convert("RGB"), (pos * 128, 0))
            return strip
        else:
            frame = img.convert("RGBA").resize((160, 160), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (160, 160), (160, 160, 160, 255))
            bg.paste(frame, (0, 0), frame)
            return bg.convert("RGB")
    except Exception:
        return Image.new("RGB", (160, 160), (160, 160, 160))

def build_grid_image(images: list[Image.Image]) -> bytes:
    cols = 3
    rows = (len(images) + cols - 1) // cols
    cell_w, cell_h = 260, 190
    grid = Image.new("RGB", (cols * cell_w, rows * cell_h), (235, 235, 235))
    draw = ImageDraw.Draw(grid)
    for idx, im in enumerate(images):
        r = idx // cols
        c = idx % cols
        x0 = c * cell_w
        y0 = r * cell_h
        im_resized = im.copy()
        im_resized.thumbnail((cell_w - 20, cell_h - 36), Image.Resampling.LANCZOS)
        paste_x = x0 + (cell_w - im_resized.width) // 2
        paste_y = y0 + 28 + (cell_h - 34 - im_resized.height) // 2
        grid.paste(im_resized, (paste_x, paste_y))
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + cell_h - 1], outline=(120, 120, 120), width=2)
        draw.rectangle([x0 + 4, y0 + 4, x0 + 44, y0 + 26], fill=(30, 30, 30))
        draw.text((x0 + 12, y0 + 9), f"#{idx + 1}", fill=(255, 255, 255))
    buf = BytesIO()
    grid.save(buf, format="JPEG", quality=85)
    return buf.getvalue()

async def fetch_available_models(session: ClientSession) -> tuple[list[str], list[str]]:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {API_KEY}"}
    vision_models = []
    text_models = []
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                for m in data.get("data", []):
                    mid = m.get("id", "")
                    low = mid.lower()
                    if any(skip in low for skip in ["whisper", "guard", "orpheus", "muse", "tts"]):
                        continue
                    if "vision" in low or "llama-4" in low or "qwen" in low:
                        vision_models.append(mid)
                    else:
                        text_models.append(mid)
    except Exception as e:
        logging.warning(f"Failed to list models: {e}")

    vision_models.sort(key=lambda x: (0 if "llama-4" in x.lower() else (1 if "qwen" in x.lower() else 2)))
    text_models.sort(key=lambda x: (0 if "llama-3.3" in x.lower() else (1 if "qwen" in x.lower() else 2)))
    return vision_models, text_models

async def analyze_batch_vision(session: ClientSession, grid_bytes: bytes, items_meta: list[dict], vision_models: list[str]) -> tuple[dict[int, list[str]], str]:
    if not vision_models:
        return {}, "Нет vision-моделей"

    b64_img = base64.b64encode(grid_bytes).decode("utf-8")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    meta_lines = []
    for i, m in enumerate(items_meta, 1):
        hint = f" (tgs text/layer: {m['hint']})" if m["hint"] else ""
        meta_lines.append(f"{i}: original={m['orig']}{hint}")
    meta_block = "\n".join(meta_lines)

    prompt = (
        f"Look at this grid with {len(items_meta)} numbered stickers/icons (#1 to #{len(items_meta)}).\n"
        f"Metadata hints:\n{meta_block}\n\n"
        "For EACH item #1..#N, look closely at the symbol, letter, object, or facial expression and output 6 to 8 relevant standard Unicode emojis.\n"
        "Strict format (one line per item, no extra words):\n"
        "1: 😀😄😁😆😊🙂\n"
        "2: 😢😭🥺😞😔💔"
    )

    last_err = ""
    for model_name in vision_models:
        for attempt in range(3):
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
                "max_tokens": 700,
                "temperature": 0.4
            }
            try:
                async with session.post(url, json=payload, headers=headers, timeout=35) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(3 + attempt * 2)
                        last_err = f"{model_name} HTTP 429"
                        continue
                    if resp.status != 200:
                        err_t = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {err_t[:100]}"
                        break
                    data = await resp.json()
                    raw = data["choices"][0]["message"]["content"]
                    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
                    parsed = {}
                    for line in raw.splitlines():
                        m = re.match(r"^\s*#?(\d+)\s*[:\-\)\.]\s*(.+)$", line)
                        if m:
                            idx = int(m.group(1))
                            ems = sanitize_to_single_safe_emojis(m.group(2))
                            if ems:
                                parsed[idx] = ems
                    if len(parsed) >= max(1, len(items_meta) // 2):
                        return parsed, ""
                    last_err = f"{model_name}: неполный парсинг"
                    break
            except Exception as e:
                last_err = f"{model_name}: {str(e)[:80]}"
                await asyncio.sleep(1.5)
    return {}, last_err

async def analyze_batch_text(session: ClientSession, items_meta: list[dict], text_models: list[str]) -> tuple[dict[int, list[str]], str]:
    if not text_models:
        return {}, "Нет текстовых моделей"

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    lines = []
    for i, m in enumerate(items_meta, 1):
        lines.append(f"{i}: original_emoji={m['orig']}, hint={m['hint'] or 'none'}, pack={m['pack']}")
    items_str = "\n".join(lines)

    prompt = (
        "For each numbered sticker/emoji item below, generate 6 to 8 relevant standard Unicode emojis matching its meaning, symbol, or mood.\n"
        f"{items_str}\n\n"
        "Output ONLY numbered lines like:\n"
        "1: 😀😄😁😆😊🙂\n"
        "2: 💰💵💸🤑🪙💎"
    )

    last_err = ""
    for model_name in text_models[:2]:
        for attempt in range(3):
            payload = {
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 600,
                "temperature": 0.4
            }
            try:
                async with session.post(url, json=payload, headers=headers, timeout=25) as resp:
                    if resp.status == 429:
                        await asyncio.sleep(2.5 + attempt * 2)
                        last_err = f"{model_name} HTTP 429"
                        continue
                    if resp.status != 200:
                        err_t = await resp.text()
                        last_err = f"{model_name} HTTP {resp.status}: {err_t[:100]}"
                        break
                    data = await resp.json()
                    raw = data["choices"][0]["message"]["content"]
                    raw = re.sub(r"<think>.*?</think>", "", raw, flags=re.DOTALL).strip()
                    parsed = {}
                    for line in raw.splitlines():
                        m = re.match(r"^\s*#?(\d+)\s*[:\-\)\.]\s*(.+)$", line)
                        if m:
                            idx = int(m.group(1))
                            ems = sanitize_to_single_safe_emojis(m.group(2))
                            if ems:
                                parsed[idx] = ems
                    if parsed:
                        return parsed, ""
            except Exception as e:
                last_err = str(e)[:80]
    return {}, last_err

def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"

def is_authorized(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id == ALLOWED_USER_ID)

@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")
        return
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 6–8 подходящих смайликов для каждого элемента!"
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
    await status_msg.edit_text(f"Загружаю превью ({total} шт.)...")

    preview_images = []
    items_meta = []

    for idx, item in enumerate(sticker_set.stickers, 1):
        tgs_hint = ""
        if item.is_animated:
            try:
                tgs_io = BytesIO()
                await bot.download(item, destination=tgs_io)
                tgs_hint = extract_tgs_hints(tgs_io.getvalue())
            except Exception:
                pass

        thumb = item.thumbnail if item.thumbnail else (item if not item.is_animated and not item.is_video else None)
        if thumb:
            file_io = BytesIO()
            await bot.download(thumb, destination=file_io)
            im = await asyncio.to_thread(prepare_preview_image, file_io.getvalue())
        else:
            im = Image.new("RGB", (160, 160), (160, 160, 160))

        preview_images.append(im)
        orig_clean = sanitize_to_single_safe_emojis(item.emoji or "😀")
        items_meta.append({
            "orig": orig_clean[0] if orig_clean else "😀",
            "hint": tgs_hint,
            "pack": sticker_set.title
        })

        if idx % 20 == 0:
            try:
                await status_msg.edit_text(f"Подготовка элементов: {idx} из {total}...")
            except Exception:
                pass

    batch_size = 6
    all_matched: list[list[str]] = []
    warn_err = ""

    async with ClientSession() as session:
        vision_models, text_models = await fetch_available_models(session)
        vision_enabled = len(vision_models) > 0

        for start in range(0, total, batch_size):
            end = min(start + batch_size, total)
            batch_imgs = preview_images[start:end]
            batch_meta = items_meta[start:end]

            try:
                await status_msg.edit_text(f"Анализирую элементы: {end} из {total}...")
            except Exception:
                pass

            parsed = {}
            err = ""
            if vision_enabled:
                grid_bytes = await asyncio.to_thread(build_grid_image, batch_imgs)
                parsed, err = await analyze_batch_vision(session, grid_bytes, batch_meta, vision_models)
                if not parsed:
                    vision_enabled = False
                    warn_err = err

            if not parsed:
                parsed, text_err = await analyze_batch_text(session, batch_meta, text_models)
                if not warn_err and text_err:
                    warn_err = text_err

            for local_i, meta in enumerate(batch_meta, 1):
                ai_ems = parsed.get(local_i, [])
                final_ems = expand_emojis(ai_ems, meta["orig"], meta["hint"], target_min=6, target_max=8)
                all_matched.append(final_ems)

            if end < total:
                await asyncio.sleep(1.0)

    input_stickers = []
    for item, matched_emojis in zip(sticker_set.stickers, all_matched):
        safe_final = [e for e in matched_emojis if e in SAFE_TELEGRAM_EMOJIS]
        if not safe_final:
            safe_final = ["😀", "😄", "😁", "😆", "😊", "🙂"]
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=safe_final[:8]
            )
        )

    try:
        await status_msg.edit_text(f"Собираю итоговый набор ({total} шт.)...")
    except Exception:
        pass

    bot_info = await bot.get_me()
    new_pack_name = f"pack_{int(time.time())}_by_{bot_info.username}"
    clean_title = sticker_set.title.strip()[:64] or "Emoji Pack"

    try:
        first_batch = input_stickers[:50]
        while True:
            try:
                await bot.create_new_sticker_set(
                    user_id=message.from_user.id,
                    name=new_pack_name,
                    title=clean_title,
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
            if extra_idx % 15 == 0 or extra_idx == total:
                try:
                    await status_msg.edit_text(f"Добавлено в набор: {extra_idx} из {total}...")
                except Exception:
                    pass

        prefix = "addemoji" if sticker_set.sticker_type == "custom_emoji" else "addstickers"
        warn_text = f"\n⚠️ Примечание: {warn_err[:120]}" if warn_err else ""
        await status_msg.edit_text(
            f"✅ Готово! Набор создан ({total} шт.):\nhttps://t.me/{prefix}/{new_pack_name}{warn_text}"
        )

    except Exception as e:
        await status_msg.edit_text(f"❌ Ошибка при сборке пака:\n{e}")

@dp.message()
async def fallback_handler(message: Message):
    if not is_authorized(message):
        await message.answer("⛔️ Доступ запрещён, это частный бот.")

async def handle_ping(request):
    return web.Response(text="Podbor4ik is running!")

async def self_ping_loop():
    await asyncio.sleep(30)
    async with ClientSession() as session:
        while True:
            try:
                async with session.get(RENDER_EXTERNAL_URL, timeout=10) as resp:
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
    if not BOT_TOKEN:
        logging.error("BOT_TOKEN is missing!")
        return
    await start_web_server()
    asyncio.create_task(self_ping_loop())
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Bot started successfully!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
