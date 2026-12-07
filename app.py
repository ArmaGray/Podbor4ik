import asyncio
import gzip
import json
import logging
import os
import re
import time
from io import BytesIO

from aiohttp import web, ClientSession
from aiogram import Bot, Dispatcher, F
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import Message, InputSticker

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
GROQ_API_KEY = (os.environ.get("GROQ_API_KEY") or os.environ.get("OPENROUTER_API_KEY") or "").strip()
ALLOWED_USER_ID = int(os.environ.get("ALLOWED_USER_ID", "473133388"))
SELF_PING_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://podbor4ik.onrender.com").strip()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

SAFE_TELEGRAM_EMOJIS = set(
    "😀😃😄😁😆😅🤣😂🙂🙃😉😊😇🥰😍🤩😘😗😚😙😋😛😜🤪😝🤑🤗🤭🤫🤔🤐🤨😐😑😶😏😒🙄😬🤥😌😔😪🤤😴😷🤒🤕🤢🤮🤧🥵🥶🥴😵🤯🤠🥳😎🤓🧐😕😟🙁😮😯😲😳🥺😦😧😨😰😥😢😭😱😖😣😞😓😩😫🥱😤😡😠🤬😈👿💀☠️💩🤡👹👺👻👽👾🤖"
    "😺😸😹😻😼😽🙀😿😾💋💌💘💝💖💗💓💞💕💟💔❤️🧡💛💚💙💜🤎🖤🤍💯💢💥💫💦💨🕳️💣💬🗨️🗯️💭💤"
    "👋🤚🖐️✋🖖👌🤏✌️🤞🤟🤘🤙👈👉👆🖕👇☝️👍👎✊👊🤛🤜👏🙌👐🤲🤝🙏✍️💅🤳💪🦾🦿🦵🦶👂🦻👃🧠🫀🫁🦷🦴👀👁️👅👄"
    "👶🧒🧑👱👨🧔👩🧓👴👵🙍🙎🙅🙆💁🙋🧏🙇🤦🤷👮🕵️💂🥷👷🤴👸👳👲🧕🤵👰🤰🤱👼🎅🤶🦸🦹🧙🧚🧛🧜🧝🧞🧟💆💇🚶🧍🧎🏃💃🕺🕴️👯🧖🧗🤺🏇⛷️🏂🏌️🏄🚣🏊⛹️🏋️🚴🚵🤸🤼🤽🤾🤹🧘🛀🛌"
    "🐶🐱🐭🐹🐰🦊🐻🐼🐨🐯🦁🐮🐷🐽🐸🐵🙈🙉🙊🐒🐔🐧🐦🐤🐣🐥🦆🦅🦉🦇🐺🐗🐴🦄🐝🐛🦋🐌🐞🐜🪰🪲🪳🦟🦗🕷️🕸️🦂🐢🐍🦎🦖🦕🐙🦑🦐🦞🦀🐡🐠🐟🐬🐳🐋🦈🐊🐅🐆🦓🦍🦧🦣🐘🦛🦏🐪🐫🦒🦘🦬🐃🐂🐄🐎🐖🐏🐑🦙🐐🦌🐕🐩🦮🐕‍🦺🐈🐈‍⬛🪶🐓🦃🦤🦚🦜🦢🦩🕊️🐇🦝🦨🦡🦫🦦🦥🐁🐀🐿️🦔"
    "💐🌸💮🏵️🌹🥀🌺🌻🌼🌷🌱🪴🌲🌳🌴🌵🌾🌿☘️🍀🍁🍂🍃"
    "🍇🍈🍉🍊🍋🍌🍍🥭🍎🍏🍐🍑🍒🍓🫐🥝🍅🫒🥥🥑🍆🥔🥕🌽🌶️🫑🥒🥬🥦🧄🧅🍄🥜🌰🍞🥐🥖🫓🥨🥯🥞🧇🧀🍖🍗🥩🥓🍔🍟🍕🌭🥪🌮🌯🫔🥙🧆🥚🍳🥘🍲🫕🥣🥗🍿🧈🧂🥫🍱🍘🍙🍚🍛🍜🍝🍠🍢🍣🍤🍥🥮🍡🥟🥠🥡🦀🦞🦐🦑🦪🍦🍧🍨🍩🍪🎂🍰🧁🥧🍫🍬🍭🍮🍯🍼🥛☕🫖🍵🍶🍾🍷🍸🍹🍺🍻🥂🥃🥤🧋🧃🧉🧊"
    "🌍🌎🌏🌐🗺️🧭🏔️⛰️🌋🗻🏕️🏖️🏜️🏝️🏞️🏟️🏛️🏗️🧱🪨🪵🛖🏘️🏚️🏠🏡🏢🏣🏤🏥🏦🏨🏩🏪🏫🏬🏭🏯🏰💒🗼🗽⛪🕌🛕🕍⛩️🕋⛲⛺🌁🌃🏙️🌄🌅🌆🌇🌉♨️🎠🎡🎢💈🎪"
    "🚂🚃🚄🚅🚆🚇🚈🚉🚊🚝🚞🚋🚌🚍🚎🚐🚑🚒🚓🚔🚕🚖🚗🚘🚙🛻🚚🚛🚜🏎️🏍️🛵🦽🦼🛺🚲🛴🛹🛼🚏🛣️🛤️🛢️⛽🚨🚥🚦🛑🚧⚓⛵🛶🚤🛳️⛴️🛥️🚢✈️🛩️🛫🛬🪂💺🚁🚟🚠🚡🛰️🚀🛸"
    "🛎️🧳⌛⏳⌚⏰⏱️⏲️🕰️🕛🕧🕐🕜🕑🕝🕒🕞🕓🕟🕔🕠🕕🕡🕖🕢🕗🕣🕘🕤🕙🕥🕚🕦🌑🌒🌓🌔🌕🌖🌗🌘🌙🌚🌛🌜🌡️☀️🌝🌞🪐⭐🌟🌠🌌☁️⛅⛈️🌤️🌥️🌦️🌧️🌨️🌩️🌪️🌫️🌬️🌀🌈🌂☂️☔⛱️⚡❄️☃️⛄☄️🔥💧🌊"
    "🎃🎄🎆🎇🧨✨🎈🎉🎊🎋🎍🎎🎏🎐🎑🧧🎀🎁🎗️🎟️🎫🎖️🏆🏅🥇🥈🥉⚽⚾🥎🏀🏐🏈🏉🎾🥏🎳🏏🏑🏒🥍🏓🏸🥊🥋🥅⛳⛸️🎣🤿🎽🎿🛷🥌🎯🪀🪁🎱🔮🪄🧿🎮🕹️🎰🎲🧩🧸🪅🪆♠️♥️♦️♣️♟️🃏🀄🎴🎭🖼️🎨🧵🪡🧶🪢"
    "👓🕶️🥽🥼🦺👔👕👖🧣🧤🧥🧦👗👘🥻🩱🩲🩳👙👚👛👜👝🛍️🎒🩴👞👟🥾🥿👠👡🩰👢👑👒🎩🎓🧢🪖⛑️📿💄💍💎"
    "🔇🔈🔉🔊📢📣📯🔔🔕🎼🎵🎶🎙️🎚️🎛️🎤🎧📻🎷🪗🎸🎹🎺🎻🪕🥁🪘📱📲☎️📞📟📠🔋🔌💻🖥️🖨️⌨️🖱️🖲️💽💾💿📀🧮🎥🎞️📽️🎬📺📷📸📹📼🔍🔎🕯️💡🔦🏮🪔📔📕📖📗📘📙📚📓📒📃📜📄📰🗞️📑🔖🏷️💰🪙💴💵💶💷💸💳🧾💹✉️📧📨📩📤📥📦📫📪📬📭📮🗳️✏️✒️🖋️🖊️🖌️🖍️📝💼📁📂🗂️📅📆🗒️🗓️📇📈📉📊📋📌📍📎🖇️📏📐✂️🗃️🗄️🗑️🔒🔓🔏🔐🔑🗝️🔨🪓⛏️⚒️🛠️🗡️⚔️🔫🪃🏹🛡️🪚🔧🪛🔩⚙️🗜️⚖️🦯🔗⛓️🪝🧰🧲🪜⚗️🧪🧫🧬🔬🔭📡💉🩸💊🩹🩺🚪🛗🪞🪟🛏️🛋️🪑🚽🪠🚿🛁🪤🪒🧴🧷🧹🧺🧻🪣🧼🪥🧽🧯🛒🚬⚰️🪦⚱️🗿🪧"
    "🏧🚮🚰♿🚹🚺🚻🚼🚾🛂🛃🛄🛅⚠️🚸⛔🚫🚳🚭🚯🚱🚷📵🔞☢️☣️⬆️↗️➡️↘️⬇️↙️⬅️↖️↕️↔️↩️↪️⤴️⤵️🔃🔄🔙🔚🔛🔜🔝🛐⚛️🕉️✡️☸️☯️✝️☦️☪️☮️🕎🔯♈♉♊♋♌♍♎♏♐♑♒♓⛎🔀🔁🔂▶️⏩⏭️⏯️◀️⏪⏮️🔼⏫🔽⏬⏸️⏹️⏺️⏏️🎦🔅🔆📶📳📴♀️♂️⚧️✖️➕➖➗♾️‼️⁉️❓❔❕❗〰️💱💲⚕️♻️⚜️🔱📛🔰⭕✅☑️✔️❌❎➰➿〽️✳️✴️❇️©️®️™️#️⃣*️⃣0️⃣1️⃣2️⃣3️⃣4️⃣5️⃣6️⃣7️⃣8️⃣9️⃣🔟🔠🔡🔢🔣🔤🅰️🆎🅱️🆑🆒🆓ℹ️🆔Ⓜ️🆕🆖🅾️🆗🅿️🆘🆙🆚🈁🈂️🈷️🈶🈯🉐🈹🈚🈲🉑🈸🈴🈳㊗️㊙️🈺🈵🔴🟠🟡🟢🔵🟣🟤⚫⚪🟥🟧🟨🟩🟦🟪🟫⬛⬜◼️◻️◾◽▪️▫️🔶🔷🔸🔹🔺🔻💠🔘🔳🔲"
)

KEYWORD_MAP = {
    "house": ["🏠", "🏡", "🏘️", "🏢", "🚪", "🪟"],
    "home": ["🏠", "🏡", "🏘️", "🚪", "🔑", "🛋️"],
    "butterfly": ["🦋", "🐛", "🌸", "🌺", "✨", "🌿"],
    "spider": ["🕷️", "🕸️", "🦂", "🐜", "🐞", "👻"],
    "web": ["🕸️", "🕷️", "🌐", "🔗", "📡", "💻"],
    "camera": ["📷", "📸", "📹", "🎥", "🎞️", "🖼️"],
    "photo": ["📸", "📷", "🖼️", "🎞️", "✨", "👀"],
    "rocket": ["🚀", "🛸", "🛰️", "☄️", "🌌", "🔥"],
    "plane": ["✈️", "🛫", "🛬", "🛩️", "🚁", "🌍"],
    "airplane": ["✈️", "🛫", "🛬", "🛩️", "🌍", "☁️"],
    "wallet": ["👛", "💰", "💵", "💳", "🪙", "💸"],
    "money": ["💰", "💵", "💸", "💲", "🪙", "💳"],
    "dollar": ["💲", "💵", "💰", "💸", "🪙", "💹"],
    "bell": ["🔔", "🔕", "🛎️", "📢", "📣", "⏰"],
    "notify": ["🔔", "📢", "📣", "💬", "📩", "✨"],
    "phone": ["📱", "☎️", "📞", "📲", "💬", "🔔"],
    "call": ["📞", "☎️", "📱", "📲", "🗣️", "💬"],
    "cat": ["🐱", "😺", "😸", "😻", "🐾", "🐈"],
    "star": ["⭐", "🌟", "✨", "💫", "🌠", "🏆"],
    "medal": ["🏅", "🥇", "🥈", "🥉", "🏆", "🎖️"],
    "trophy": ["🏆", "🥇", "🏅", "🎖️", "👑", "🎉"],
    "gift": ["🎁", "🎀", "🎉", "🎊", "🎈", "✨"],
    "cube": ["🧊", "📦", "🎲", "🧩", "🔷", "🟦"],
    "box": ["📦", "🎁", "🗃️", "📫", "🧊", "📥"],
    "puzzle": ["🧩", "🎲", "🎮", "🕹️", "🧠", "💡"],
    "screw": ["🔩", "🪛", "🔧", "⚙️", "🛠️", "🔨"],
    "bolt": ["🔩", "⚡", "🔧", "⚙️", "🛠️", "🔌"],
    "flag": ["🚩", "🏁", "🏳️", "🏴", "📍", "📌"],
    "search": ["🔍", "🔎", "👀", "🕵️", "📄", "💡"],
    "magnifier": ["🔍", "🔎", "👀", "🕵️", "💡", "📄"],
    "lock": ["🔒", "🔐", "🔑", "🗝️", "🛡️", "🚫"],
    "vpn": ["🛡️", "🔒", "🌐", "🔑", "🛰️", "📡"],
    "shield": ["🛡️", "🔒", "⚔️", "🔰", "🚨", "✅"],
    "pro": ["👑", "💎", "⭐", "🔥", "🚀", "🏆"],
    "vip": ["👑", "💎", "⭐", "✨", "🏆", "🥂"],
    "sold": ["🏷️", "💰", "💵", "✅", "🤝", "🛍️"],
    "404": ["🚫", "❌", "⚠️", "❓", "💻", "🔧"],
    "error": ["❌", "⚠️", "🚫", "❗", "💥", "🆘"],
    "exit": ["🚪", "🚶", "🏃", "➡️", "🔙", "🛑"],
    "door": ["🚪", "🏠", "🔑", "🔒", "🚶", "🪟"],
    "check": ["✅", "✔️", "☑️", "👍", "🆗", "💯"],
    "ok": ["🆗", "✅", "👍", "👌", "✔️", "💯"],
    "like": ["👍", "❤️", "💖", "👏", "🔥", "🤩"],
    "chat": ["💬", "🗨️", "💭", "📩", "📱", "🗣️"],
    "message": ["💬", "📩", "✉️", "📨", "📱", "🔔"],
    "telegram": ["✈️", "📨", "💬", "📩", "🚀", "🔵"],
    "heart": ["❤️", "💖", "💕", "💗", "💓", "🤍", "🖤"],
    "love": ["❤️", "😍", "🥰", "💖", "💕", "💘"],
    "fire": ["🔥", "💥", "⚡", "✨", "💯", "🚀"],
    "flame": ["🔥", "💥", "⚡", "🌶️", "✨", "💯"],
    "spiral": ["🌀", "💫", "🔄", "🔃", "🌪️", "🌌"],
    "swirl": ["🌀", "💫", "🔄", "🌪️", "✨", "🌊"],
    "wheel": ["🎡", "⚙️", "🔄", "🌀", "🎯", "⭕"],
    "sock": ["🧦", "👟", "🧤", "🧣", "👕", "🎁"],
    "bottle": ["🍾", "🥂", "🍷", "🥤", "🧪", "💧"],
    "censor": ["🤬", "💢", "😤", "😡", "💥", "🤐"],
    "cool": ["😎", "🕶️", "🔥", "💯", "🤙", "✨"],
    "glasses": ["🕶️", "😎", "👓", "🥽", "👀", "🧐"],
    "film": ["🎞️", "🎬", "🎥", "📹", "📺", "🍿"],
    "video": ["📹", "🎥", "🎬", "🎞️", "📺", "▶️"],
    "record": ["⏺️", "🔴", "🎥", "🎙️", "📹", "⭕"],
    "circle": ["⭕", "🔴", "🔵", "⚪", "⚫", "🔘"],
}

DIGIT_EMOJIS = {
    "0": ["0️⃣", "🔢", "⭕", "💯", "⚪", "⚫"],
    "1": ["1️⃣", "🔢", "🥇", "☝️", "💯", "🔵"],
    "2": ["2️⃣", "🔢", "🥈", "✌️", "💯", "🔵"],
    "3": ["3️⃣", "🔢", "🥉", "🤟", "💯", "🔵"],
    "4": ["4️⃣", "🔢", "🍀", "💯", "🔵", "🟦"],
    "5": ["5️⃣", "🔢", "🖐️", "⭐", "💯", "🔵"],
    "6": ["6️⃣", "🔢", "🎲", "💯", "🔵", "🟦"],
    "7": ["7️⃣", "🔢", "🎰", "🍀", "💯", "🔵"],
    "8": ["8️⃣", "🔢", "🎱", "♾️", "💯", "🔵"],
    "9": ["9️⃣", "🔢", "💯", "🔵", "🟦", "⭐"],
}

LETTER_EMOJIS = ["🔤", "🔠", "🔡", "🅰️", "🅱️", "🆎", "🅾️"]

ARROW_DIRS = {
    "up": ["⬆️", "🔼", "⏫", "🔝", "⤴️", "☝️"],
    "down": ["⬇️", "🔽", "⏬", "⤵️", "👇", "📥"],
    "left": ["⬅️", "◀️", "⏪", "🔙", "↩️", "👈"],
    "right": ["➡️", "▶️", "⏩", "🔜", "↪️", "👉"],
    "up_right": ["↗️", "⬆️", "➡️", "📈", "🔝", "🚀"],
    "down_right": ["↘️", "⬇️", "➡️", "📉", "⤵️", "👇"],
    "down_left": ["↙️", "⬇️", "⬅️", "↩️", "👇", "◀️"],
    "up_left": ["↖️", "⬆️", "⬅️", "🔙", "☝️", "◀️"],
}

FALLBACK_GROUPS = [
    ["😀", "😃", "😄", "😁", "😆", "😊", "🙂", "😉"],
    ["😂", "🤣", "😆", "😹", "😄", "😁", "😜", "🤪"],
    ["🥰", "😍", "🤩", "😘", "💖", "💕", "❤️", "😊"],
    ["😢", "😭", "🥺", "😥", "😰", "💔", "😞", "😔"],
    ["😡", "😠", "🤬", "😤", "💢", "👿", "💥", "🔥"],
    ["😱", "😨", "😰", "😲", "😳", "🤯", "😯", "😮"],
    ["😎", "🕶️", "🔥", "💯", "🤙", "😏", "✨", "⚡"],
    ["❤️", "💖", "💕", "💗", "💓", "🤍", "🖤", "💘"],
    ["👍", "👌", "🙌", "👏", "🤝", "✅", "💯", "🔥"],
]


def clean_emojis(raw_list: list[str]) -> list[str]:
    result = []
    seen = set()
    for item in raw_list:
        for ch in item:
            if ch in ("\ufe0f", "\u200d", "\u20e3"):
                continue
            cand_keycap = ch + "\ufe0f\u20e3"
            cand_fe0f = ch + "\ufe0f"
            chosen = None
            if cand_keycap in SAFE_TELEGRAM_EMOJIS:
                chosen = cand_keycap
            elif cand_fe0f in SAFE_TELEGRAM_EMOJIS:
                chosen = cand_fe0f
            elif ch in SAFE_TELEGRAM_EMOJIS:
                chosen = ch
            if chosen and chosen not in seen:
                seen.add(chosen)
                result.append(chosen)
    return result


def pad_to_range(emojis: list[str], fallback_seed: str = "😀", min_count: int = 6, max_count: int = 8) -> list[str]:
    cleaned = clean_emojis(emojis)
    if cleaned and all(e in LETTER_EMOJIS for e in cleaned):
        for le in LETTER_EMOJIS:
            if le not in cleaned:
                cleaned.append(le)
        return cleaned[:max_count]

    if cleaned and any(e in ("0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣") for e in cleaned):
        for d, lst in DIGIT_EMOJIS.items():
            if lst[0] in cleaned:
                for extra in lst:
                    if extra not in cleaned:
                        cleaned.append(extra)
                return cleaned[:max_count]

    if len(cleaned) < min_count:
        seed_clean = clean_emojis([fallback_seed])
        anchor = cleaned[0] if cleaned else (seed_clean[0] if seed_clean else "😀")
        chosen_group = FALLBACK_GROUPS[0]
        for grp in FALLBACK_GROUPS:
            if anchor in grp:
                chosen_group = grp
                break
        if anchor not in cleaned:
            cleaned.insert(0, anchor)
        for item in chosen_group:
            if item not in cleaned:
                cleaned.append(item)
            if len(cleaned) >= min_count:
                break
    return cleaned[:max_count]


def angle_to_arrow_dir(deg: float) -> str:
    d = deg % 360
    if d >= 337.5 or d < 22.5:
        return "right"
    if 22.5 <= d < 67.5:
        return "down_right"
    if 67.5 <= d < 112.5:
        return "down"
    if 112.5 <= d < 157.5:
        return "down_left"
    if 157.5 <= d < 202.5:
        return "left"
    if 202.5 <= d < 247.5:
        return "up_left"
    if 247.5 <= d < 292.5:
        return "up"
    return "up_right"


def inspect_tgs_metadata(raw_bytes: bytes) -> dict:
    info = {"texts": [], "names": [], "rotations": []}
    try:
        unpacked = gzip.decompress(raw_bytes)
        data = json.loads(unpacked.decode("utf-8", errors="ignore"))
    except Exception:
        return info

    def walk(obj):
        if isinstance(obj, dict):
            if "nm" in obj and isinstance(obj["nm"], str):
                nm = obj["nm"].strip()
                if nm and not nm.lower().startswith(("layer", "shape", "group", "fill", "stroke", "transform", "path", "trim")):
                    info["names"].append(nm)
            if "t" in obj and isinstance(obj["t"], dict):
                d = obj["t"].get("d", {})
                if isinstance(d, dict) and isinstance(d.get("k"), list):
                    for kf in d["k"]:
                        if isinstance(kf, dict) and isinstance(kf.get("s"), dict):
                            txt = kf["s"].get("t")
                            if isinstance(txt, str) and txt.strip():
                                info["texts"].append(txt.strip())
            if "ks" in obj and isinstance(obj["ks"], dict):
                r_obj = obj["ks"].get("r")
                if isinstance(r_obj, dict):
                    k_val = r_obj.get("k")
                    if isinstance(k_val, (int, float)):
                        info["rotations"].append(float(k_val))
                    elif isinstance(k_val, list) and k_val and isinstance(k_val[0], dict):
                        s_val = k_val[0].get("s")
                        if isinstance(s_val, list) and s_val and isinstance(s_val[0], (int, float)):
                            info["rotations"].append(float(s_val[0]))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for it in obj:
                walk(it)

    walk(data)
    return info


def local_classify_tgs(meta: dict) -> list[str] | None:
    all_tokens = " ".join(meta["texts"] + meta["names"]).lower()
    raw_texts = [t.strip() for t in meta["texts"] if t.strip()]

    for txt in raw_texts:
        if len(txt) == 1 and txt in DIGIT_EMOJIS:
            return DIGIT_EMOJIS[txt]
        if len(txt) == 1 and txt.isalpha():
            return LETTER_EMOJIS

    clean_words = re.findall(r"[a-zа-яё0-9_]+", all_tokens)
    for w in clean_words:
        if w in DIGIT_EMOJIS and len(clean_words) <= 2:
            return DIGIT_EMOJIS[w]

    if "arrow" in all_tokens or "стрелк" in all_tokens:
        if "up" in all_tokens and "right" in all_tokens:
            return ARROW_DIRS["up_right"]
        if "down" in all_tokens and "right" in all_tokens:
            return ARROW_DIRS["down_right"]
        if "down" in all_tokens and "left" in all_tokens:
            return ARROW_DIRS["down_left"]
        if "up" in all_tokens and "left" in all_tokens:
            return ARROW_DIRS["up_left"]
        if "up" in all_tokens:
            return ARROW_DIRS["up"]
        if "down" in all_tokens:
            return ARROW_DIRS["down"]
        if "left" in all_tokens:
            return ARROW_DIRS["left"]
        if "right" in all_tokens:
            return ARROW_DIRS["right"]
        non_zero_rots = [r for r in meta["rotations"] if abs(r % 360) > 1]
        if non_zero_rots:
            return ARROW_DIRS[angle_to_arrow_dir(non_zero_rots[0])]
        return ARROW_DIRS["right"]

    for kw, emojis in KEYWORD_MAP.items():
        if re.search(rf"\b{re.escape(kw)}\b", all_tokens):
            return emojis

    return None


async def pick_groq_model(session: ClientSession) -> str:
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}"}
    try:
        async with session.get(url, headers=headers, timeout=15) as resp:
            if resp.status == 200:
                data = await resp.json()
                ids = [m["id"] for m in data.get("data", []) if isinstance(m.get("id"), str)]
                filtered = [
                    m for m in ids
                    if not any(bad in m.lower() for bad in ("whisper", "guard", "orpheus", "muse", "tts"))
                ]
                for pref in ("qwen/qwen3.8-27b", "qwen/qwen3-32b", "llama-3.3-70b-versatile", "openai/gpt-oss-120b"):
                    if pref in filtered:
                        return pref
                if filtered:
                    return filtered[0]
    except Exception:
        pass
    return "llama-3.3-70b-versatile"


async def batch_ai_classify(session: ClientSession, model: str, items_desc: list[dict]) -> dict[int, list[str]]:
    if not items_desc:
        return {}

    lines = []
    for it in items_desc:
        lines.append(f"{it['idx']}: base={it['base']} | clues={it['clues']}")
    prompt = (
        "You assign 6 to 8 relevant standard Unicode emojis for each Telegram sticker/icon item.\n"
        "Strict rules:\n"
        "- Look closely at 'clues' (extracted text/layer names/rotation from TGS animation) and 'base'.\n"
        "- NEVER assign digit emojis (0-9) to regular icons, houses, butterflies, spiders, cameras, rockets, etc.\n"
        "- Only assign digit emojis if the item is literally a number 0-9.\n"
        "- Only assign letter emojis (🔤🔠🔡🅰️🅱️🆎🅾️) if the item is a single alphabet letter.\n"
        "- For arrows, match the exact direction (⬆️⬇️⬅️➡️↗️↘️↙️↖️).\n"
        "- Output ONLY lines in exact format: NUMBER: emoji1 emoji2 emoji3 emoji4 emoji5 emoji6\n"
        "- No explanations, no <think> tags, no extra text.\n\n"
        "Items:\n" + "\n".join(lines)
    )

    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 900,
    }

    for attempt in range(4):
        try:
            async with session.post(url, json=payload, headers=headers, timeout=30) as resp:
                if resp.status == 429:
                    await asyncio.sleep(3 + attempt * 2)
                    continue
                if resp.status != 200:
                    await asyncio.sleep(1.5)
                    continue
                data = await resp.json()
                raw_text = data["choices"][0]["message"]["content"]
                raw_text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
                parsed: dict[int, list[str]] = {}
                for line in raw_text.splitlines():
                    m = re.match(r"^\s*(\d+)\s*[:\-]\s*(.+)$", line.strip())
                    if m:
                        idx_num = int(m.group(1))
                        emo_part = m.group(2)
                        chars = list(emo_part)
                        cleaned = clean_emojis(chars)
                        if cleaned:
                            parsed[idx_num] = cleaned
                if parsed:
                    return parsed
        except Exception:
            await asyncio.sleep(1.5)
    return {}


def detect_format(sticker) -> str:
    if sticker.is_animated:
        return "animated"
    if sticker.is_video:
        return "video"
    return "static"


@dp.message(F.from_user.id != ALLOWED_USER_ID)
async def deny_strangers(message: Message):
    await message.answer("⛔️ Доступ запрещён, это частный бот.")


@dp.message(F.text == "/start")
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Пришлите ссылку на набор эмодзи или стикеров (t.me/addemoji/... или t.me/addstickers/...).\n\n"
        "Я сделаю копию с чистым названием и подберу по 6–8 точных смайликов к каждому элементу!"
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
        await status_msg.edit_text(f"Не удалось загрузить пак: {e}")
        return

    total = len(sticker_set.stickers)
    await status_msg.edit_text(f"Найдено элементов: {total}. Анализирую TGS и подбираю смайлики...")

    results_map: dict[int, list[str]] = {}
    ai_queue: list[dict] = []

    for idx, item in enumerate(sticker_set.stickers):
        base_emo = item.emoji or "😀"
        meta = {"texts": [], "names": [], "rotations": []}

        if item.is_animated:
            try:
                bio = BytesIO()
                await bot.download(item, destination=bio)
                meta = inspect_tgs_metadata(bio.getvalue())
            except Exception:
                pass

        local_hit = local_classify_tgs(meta)
        if local_hit:
            results_map[idx] = pad_to_range(local_hit, base_emo)
        else:
            clues_parts = []
            if meta["texts"]:
                clues_parts.append("text=" + ",".join(meta["texts"][:4]))
            if meta["names"]:
                clues_parts.append("layers=" + ",".join(meta["names"][:6]))
            if meta["rotations"]:
                non_z = [round(r % 360, 1) for r in meta["rotations"] if abs(r % 360) > 1]
                if non_z:
                    clues_parts.append(f"rot={non_z[0]}deg")
            clues_str = "; ".join(clues_parts) if clues_parts else "animated_icon"
            ai_queue.append({"idx": idx, "base": base_emo, "clues": clues_str})

    if ai_queue and GROQ_API_KEY:
        async with ClientSession() as session:
            model = await pick_groq_model(session)
            batch_size = 20
            for start in range(0, len(ai_queue), batch_size):
                chunk = ai_queue[start : start + batch_size]
                ai_res = await batch_ai_classify(session, model, chunk)
                for it in chunk:
                    i = it["idx"]
                    if i in ai_res:
                        results_map[i] = pad_to_range(ai_res[i], it["base"])
                    else:
                        results_map[i] = pad_to_range([it["base"]], it["base"])
                if len(ai_queue) > batch_size:
                    await asyncio.sleep(1.2)

    for idx, item in enumerate(sticker_set.stickers):
        if idx not in results_map:
            base_emo = item.emoji or "😀"
            results_map[idx] = pad_to_range([base_emo], base_emo)

    input_stickers = []
    for idx, item in enumerate(sticker_set.stickers):
        final_emojis = clean_emojis(results_map[idx])
        if not final_emojis:
            final_emojis = ["😀", "😃", "😄", "😁", "😆", "😊"]
        input_stickers.append(
            InputSticker(
                sticker=item.file_id,
                format=detect_format(item),
                emoji_list=final_emojis[:8],
            )
        )

    await status_msg.edit_text(f"Собираю набор в Telegram ({total} шт.)...")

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
            await asyncio.sleep(0.6)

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
                async with session.get(SELF_PING_URL, timeout=10):
                    pass
            except Exception:
                pass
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
