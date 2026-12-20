# -*- coding: utf-8 -*-
"""Supermarket promo bot: SAS, Yerevan City -> Telegram channel.

Այս տարբերակում ուղղված է.
 1. Բոտը կարդում է ցուցակի ԲՈԼՈՐ էջերը, ոչ միայն առաջինը.
 2. Հերթը 200 դիրք է ու գործում է «մեկը գնաց, մեկը եկավ» կանոնով.
 3. «Տեսած» է համարվում ՄԻԱՅՆ այն, ինչ մտել է հերթ։
 4. Yerevan City-ն կարդացվում է բաց API-ից (GetDiscounted)՝ 94 էջ 30-ական։
 5. Ծաղիկների բաժինը (SAS Flowers by Villani, Milani) չի հրապարակվում։
 6. Լուսանկարը գնում է ՈՐՊԵՍ ՆԿԱՐ (JPEG), չափսով ընտրված։
 7. Մեկ հատի գինը չի մտնում որպես նոր գին։
 8. SAS-ի քարտը ճանաչվում է ցուցակի մարկերով։
 9. Ամեն էջի համար 3 փորձ՝ աճող դադարով։
10. Ակցիայի ժամկետը՝ City-ի ապրանքի էջից, SAS-ինը՝ ցուցակից։
11. Ժամկետը լրացած ակցիան չի հրապարակվում՝ դեն է նետվում հերթից։
12. Մակագրությունը HTML է՝ հին գինը ջնջված, նորը՝ իր կողքին։
13. Թափանցիկ PNG-ն սպիտակ ֆոնի վրա է դրվում, որ սև չերևա։
14. Սոսնձված կետադրությունը բացատով բաժանվում է։
15. City-ի նկարը գալիս է API-ից՝ համարով, որ 18+ էջի արգելքն ու էջի
    քմահաճույքը նկարի վրա չազդեն (խմիչքների դեպքը)։
16. Կշռով ապրանքները (կգ) հրապարակվում են. գինը 1 կգ-ի համար է
    ու մակագրության մեջ գրվում է «/ 1 կգ»։
17. Մեկ հրապարակումը՝ 10 ապրանք (խանութի հերթից, տեսակը կարևոր չէ).
    նախ 10 նկար ալբոմով (ամեն նկարի անկյունում համար), դրա տակ՝ հաջորդ
    գրառումը՝ ցուցակով. համար, անուն, հին ու նոր գին, % և ժամկետ,
    «Աջակցել ալիքին» կոճակով։ Ժամկետանց ապրանքը բաց է թողնվում։
23. SAS-ի նկարները. ապրանքի էջը նախ բացվում է ուղիղ, իսկ եթե SAS-ը
    արգելափակի («We are temporarily closed»)՝ r.jina.ai-ով։ Վերցվում է էջի
    հիմնական նկարը (og:image / iblock), վերցվում է առաջին բավարար մեծը
    (կողմը ≥ 400 px), ոչ թե ամենամեծը, որ ուրիշ ապրանքի նկար չընտրվի։
    Փոքր պատկերը (ցուցակի մանրապատկերը) վերջին տարբերակն է։
24. Գրաֆիկ՝ ամեն 15 րոպեն մեկ հրապարակում. :00 և :30-ին Yerevan City,
    :15 և :45-ին SAS։ Մեկ քառորդ ժամում՝ միայն մեկ հրապարակում։ Եթե այդ
    խանութի հերթը դատարկ է՝ գնում է մյուսինը։
26. Վազքի ժամանակը սահմանափակ է (ժամկետների համար 90 վրկ, նկարների համար
    150 վրկ, էջերի համար՝ 25 վրկ), որ վազքը 15 րոպեից չերկարի ու հաջորդ
    վազքի հետ չհատվի։
25. Ապրանքի էջերը (SAS-ի նկարի համար, City-ի ժամկետի համար) բացվում են
    ՀԵՐԹԱԿԱՆՈՒԹՅԱՄԲ՝ դադարով, զննարկչի վերնագրերով, արգելափակվելու դեպքում՝
    կրկնակի փորձով. 10 էջ միանգամից բացելը կայքը արգելափակում էր։
22. SAS-ի կայքը կարդացվում է միայն երբ հերթում ազատ տեղ կա (առնվազն 50)։
    Նախկինում ամեն 15 րոպեն մեկ կարդում էր 45 էջ, ինչը շատ է, ու r.jina.ai-ը
    կարող էր արգելափակել (401)։ Եթե ունես Jina-ի բանալի, գրիր այն GitHub-ի
    secret-ում JINA_API_KEY անունով, բոտը կօգտագործի այն։
21. Մեկանգամյա մաքրում. SAS-ի հին հերթը զրոյանում է և նորից լցվում է
    նոր կանոններով (կշռով ու կրկնակների կանոնը հերթի վրա էլ է գործում)։
"""
import io
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from html import escape

import requests
from concurrent.futures import ThreadPoolExecutor

try:
    from PIL import Image
except ImportError:
    Image = None

TOKEN = os.environ.get("BOT_TOKEN", "")
CHANNEL = os.environ.get("CHANNEL", "")
DRY = os.environ.get("DRY_RUN", "0") == "1"

STATE = "state-promo.json"
YE = timezone(timedelta(hours=4))
PUB_ORDER = ["Yerevan City", "SAS"]
BATCH_SIZE = 10
SAS_PHOTO_PAUSE = 1.2
CITY_DATE_PAUSE = 0.6
PUB_FROM, PUB_TO = 0, 24
QUEUE_CAP = 200
SAS_MIN_ROOM = 50
PHOTO_GOOD_SIDE = 400
JINA_KEY = os.environ.get("JINA_API_KEY", "")
SEEN_KEEP = 20000
MEMORY_DAYS = 60
MEMORY_MAX_DAYS = 370
GRACE_DAYS = 3
PAGE_LIMIT = 1100
PAGE_PAGES = 45
PAGE_BUDGET = 420
DATE_BUDGET = 90
PHOTO_BUDGET = 150
DEADLINE = 0.0
PAGE_PAUSE = 1.5
PAGE_TRIES = 3
SAS_STEP = 24
API = "https://api.telegram.org/bot%s/" % TOKEN
JINA = "https://r.jina.ai/"
JPEG_QUALITY = 92
PHOTO_MAX_BYTES = 9 * 1024 * 1024
PHOTO_MAX_SIDE = 10000

SKIP_IMG = ("logo", "18-plus", "flags/", "icon", "banner", "banniere", "svg",
            "sprite", "placeholder", "no-photo", "nophoto", "markup-images")

FLOWER_URL = re.compile(r"/catalog/(?:sasexclusiveflowers|flowers|milaniroses|"
                        r"milani|milancomp|milanbalon|mona|monaflowers|myrose|"
                        r"my_rose|ballo+n|tsvety|flowersas|"
                        r"cataleya|cataleyabuyser|villaniflowers|milancompos|"
                        r"milanpuchik|cataleyaflowers|milanirose7)", re.I)
FLOWER_TITLE = re.compile(r"Flowers by Villani|Milani|Ծաղկեփունջ|ծաղկային "
                          r"կոմպոզիցիա|փուչիկ", re.I)

HDRS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    "Accept-Language": "hy,ru;q=0.9,en;q=0.8",
}

# Ապրանքի էջերի համար (HDRS-ում նկարի Accept-ն է, էջի համար սխալ է)։
PAGE_HDRS = dict(HDRS, **{
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Upgrade-Insecure-Requests": "1",
})

BOOST = "https://t.me/boost/sale_promos"
BUTTON = json.dumps(
    {"inline_keyboard": [[{"text": "😊 Աջակցել ալիքին", "url": BOOST}]]},
    ensure_ascii=False,
)

# Պատիչները հավաքվում են կտորներից, որ պատճենող որևէ ծրագիր չկլանի դրանք։
S_OPEN = "<" + "s>"
S_CLOSE = "</" + "s>"

STORES = {
    "SAS": "https://www.sas.am/catalog/discount/",
    "Yerevan City": "https://yerevan-city.am/shop/best-offers",
}
PRICE = re.compile(r"([\d][\d\s,\.]{1,12}?)\s*(?:֏|դր\.?|\bnull\b)(?!\.?\s*/)")
# 1 կգ-ի գինը՝ «10 500 դր./1կգ»
PER_KG = re.compile(r"(\d[\d\s,]{0,9}?)\s*դր\.?\s*/\s*1\s*կգ")
DATE = re.compile(r"\b(\d{2}\.\d{2}\.\d{4})\b")
SAS_CARD = re.compile(r"\[\]\((https://www\.sas\.am/(?!upload/)[^)\s]*/\d{3,}/?)\)")
SAS_ALT = re.compile(r"!\[(?:Image\s+\d+\s*:\s*)?([^\]]{4,160})\]\(([^)]*)\)")
SAS_LINK = re.compile(
    r"\[(?:!\[([^\]]{4,160})\]\(([^)]*)\)|([^\]\n]{4,160}))\]"
    r"\((https://www\.sas\.am/(?!upload/)[^)\s]+)\)")
CITY_LINK = re.compile(
    r"\[([^\]]{10,400}?)\]\((https://yerevan-city\.am/shop/product-details/(\d+))\)", re.S)
CITY_PRICE = re.compile(
    r"~~\s*([\d][\d\s,\.]{0,14}?)\s*(?:֏|\bnull\b)?\s*~~\s*([\d][\d\s,\.]{0,14})", re.S)
NAME = re.compile(r"[Ա-Ֆա-ֆև]|[А-Яа-яЁё]")
LETTER = "[Ա-Ֆա-ֆևA-Za-zА-Яа-яЁё]"
RU_LABEL = re.compile(r"^\s*(Скидка|Эксклюзив|Акция|Суперцена|Sale)\s*[:.\-]?\s*", re.I)
PCT_HEAD = re.compile(r"^\s*[-–—+%]*\s*\d{1,3}\s*%?\s*")
ARTIC = re.compile(r"\s+\d{4,}$")
IMG_PREFIX = re.compile(r"^!?\[?\s*(?:Image\s+\d+\s*:?\s*)?", re.I)
OG = re.compile(
    r"""<meta[^>]+(?:property|name)=['"]og:image['"][^>]+content=['"]([^'"]+)['"]""", re.I)
OG2 = re.compile(
    r"""<meta[^>]+content=['"]([^'"]+)['"][^>]+(?:property|name)=['"]og:image['"]""", re.I)
IMG_SRC = re.compile(r"""<img[^>]+src=['"]([^'"]+\.(?:webp|jpe?g|png)[^'"]*)['"]""", re.I)
IMG_MD = re.compile(r"!\[[^\]]*\]\((https?://[^)\s]+)\)")
MONTHS = {"հունվար": 1, "փետրվար": 2, "մարտ": 3, "ապրիլ": 4, "մայիս": 5,
          "հունիս": 6, "հուլիս": 7, "օգոստոս": 8, "սեպտեմբեր": 9,
          "հոկտեմբեր": 10, "նոյեմբեր": 11, "դեկտեմբեր": 12}
CARD_DATE = re.compile(r"(\d{1,2})\s+([Ա-Ֆա-ֆև]{3,12})\s+(\d{4})")
SAS_IMG = re.compile(
    r"""(?:https?://(?:www\.)?sas\.am)?/upload/[^\s)\]"'<>]*?iblock/[^\s)\]"'<>]+?\.(?:png|jpe?g|webp)""",
    re.I)
TAGS = re.compile(r"<[^>]+>")
SPACES = re.compile(r"\s+")

def fetch(url, timeout=120):
    h = {"User-Agent": HDRS["User-Agent"],
         "Accept-Language": HDRS["Accept-Language"]}
    if JINA_KEY:
        h["Authorization"] = "Bearer " + JINA_KEY
    r = requests.get(JINA + url, timeout=timeout, headers=h)
    r.raise_for_status()
    return r.text

def fetch_page(store, page_url):
    for t in range(PAGE_TRIES):
        try:
            md = fetch(page_url)
            if md and len(md) > 2000:
                return md
            print("%s: էջը կարճ եկավ (%d նշան), փորձ %d/%d"
                  % (store, len(md or ""), t + 1, PAGE_TRIES))
        except Exception as e:
            print("%s: բեռնելու սխալ (%d/%d): %s" % (store, t + 1, PAGE_TRIES, e))
        time.sleep(4 * (t + 1))
    return ""

def num(s):
    s = (s or "").replace(" ", "").replace(",", "")
    s = s.split(".")[0]
    s = re.sub(r"\D", "", s)
    return int(s) if s else 0

def money(n):
    return "{:,}".format(n).replace(",", " ")

def is_flower(url, title):
    return bool(FLOWER_URL.search(url or "") or FLOWER_TITLE.search(title or ""))

def is_flower_item(it):
    return is_flower(it.get("url") or "", it.get("title") or "")

def img_dims(data):
    if len(data) > 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"))
    if len(data) > 4 and data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker == 0xD8 or marker == 0x01 or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = int.from_bytes(data[i + 2:i + 4], "big")
            if seg < 2:
                break
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h = int.from_bytes(data[i + 5:i + 7], "big")
                w = int.from_bytes(data[i + 7:i + 9], "big")
                return (w, h)
            i += 2 + seg
        return (0, 0)
    if len(data) > 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        four = data[12:16]
        if four == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return (w, h)
        if four == b"VP8L":
            n = int.from_bytes(data[21:25], "little")
            return ((n & 0x3FFF) + 1, ((n >> 14) & 0x3FFF) + 1)
        if four == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
            w = int.from_bytes(data[26:28], "little") & 0x3FFF
            h = int.from_bytes(data[28:30], "little") & 0x3FFF
            return (w, h)
        return (0, 0)
    return (0, 0)

def has_name(s):
    return bool(NAME.search(s or ""))

def img_in(chunk):
    for u in IMG_MD.findall(chunk):
        if not any(s in u.lower() for s in SKIP_IMG):
            return u
    return ""

def space_punct(t):
    """Սոսնձված կետադրությունը բացատով բաժանում է.
    «հատիկավոր«Տ.Լամբորգինի»Էսպրեսո,կարմիր 1կգ» -> «հատիկավոր «Տ.Լամբորգինի» Էսպրեսո, կարմիր 1կգ»։
    «Տ.Լամբորգինի» ու «0.5լ» ձեռք չեն տրվում. կետերի շուրջ բացատ չի դրվում։
    """
    t = re.sub(r"\s*«", " «", t)
    t = re.sub(r"»\s*", "» ", t)
    t = re.sub(r",(?=" + LETTER + ")", ", ", t)
    t = SPACES.sub(" ", t)
    return t.strip(" -|,")

def clean_title(t):
    t = re.sub(r"~~.*$", "", t or "", flags=re.S)
    t = SPACES.sub(" ", t.replace("\\", " ")).strip(" -|")
    for _ in range(3):
        before = t
        t = IMG_PREFIX.sub("", t).strip(" -|")
        t = PCT_HEAD.sub("", t).strip(" -|%")
        t = RU_LABEL.sub("", t).strip(" -|")
        if t == before:
            break
    return space_punct(ARTIC.sub("", t).strip(" -|"))

def make(store, title, old, new, until, img, url="", unit=""):
    title = clean_title(title)
    if len(title) < 4 or new <= 0 or old <= new:
        return None
    if not has_name(title):
        return None
    pct = round((old - new) * 100 / old)
    if pct < 5:
        return None
    return {"store": store, "title": title, "old": old, "new": new,
            "pct": pct, "until": until or "", "img": img or "", "url": url or "",
            "unit": unit or ""}

def card_title(chunk):
    """Քարտի անունը։ Անունը գալիս է կա՛մ նկարի alt-ով, կա՛մ ուղղակի տողով։
    Ակցիայի տողերը, գները, չափի տողը և զամբյուղի հղումը բաց են թողնվում։
    """
    for line in chunk.split("\n"):
        t = line.strip(" -*|")
        if not t or "Ակցիան գործում է" in t or "Զամբյուղում" in t:
            continue
        if t.startswith("[") or t.startswith("!") or t.startswith("Կտրատել"):
            continue
        if len(t) < 4 or t[0].isdigit():
            continue
        if has_name(t):
            return t
    return ""

def split_cart(chunk):
    """Քարտի տեքստը բաժանում է երկու մասի՝ «Զամբյուղում»-ից առաջ (անուն,
    գներ, ամսաթիվ) և նրանից հետո (այնտեղ գրված է ապրանքի չափը՝ հատ կամ կգ)։
    """
    cut = chunk.find("Զամբյուղում")
    if cut == -1:
        return chunk, ""
    return chunk[:cut], chunk[cut:cut + 120]

def sas_prices(body, tail):
    """Վերադարձնում է (հին գին, նոր գին, չափ)։

    Սովորական ապրանք՝ երկու գին կա, չափը դատարկ է։
    Կշռով ապրանք (կգ)՝ քարտում միայն հին գինն է գրված սովորական ձևով,
    նորը՝ «10 500 դր./1կգ» ձևով։ Այդ դեպքում երկու գինն էլ 1 կգ-ի համար են։
    """
    prices = [p for p in (num(x) for x in PRICE.findall(body)) if p > 0]
    if len(prices) >= 2:
        return prices[0], prices[-1], ""
    if len(prices) == 1 and "կգ" in tail:
        kg = [p for p in (num(x) for x in PER_KG.findall(body)) if p > 0]
        if kg:
            return prices[0], kg[-1], "1 կգ"
    return 0, 0, ""

def parse_sas(md):
    cards = list(SAS_CARD.finditer(md))
    if not cards and DRY:
        print("SAS debug: %s" % md[:300].replace("\n", " | "))
    if not cards:
        return parse_sas_links(md)
    out, flowers = [], 0
    for i, m in enumerate(cards):
        url = m.group(1)
        end = cards[i + 1].start() if i + 1 < len(cards) else min(len(md), m.end() + 1200)
        chunk, tail = split_cart(md[m.end():end])
        alt = SAS_ALT.search(chunk)
        title = alt.group(1) if alt else card_title(chunk)
        if not title:
            continue
        if is_flower(url, title):
            flowers += 1
            continue
        old, new, unit = sas_prices(chunk, tail)
        if not old:
            continue
        dates = DATE.findall(chunk)
        out.append(make("SAS", title, old, new,
                        dates[-1] if dates else "",
                        alt.group(2) if alt else img_in(chunk), url, unit))
    if flowers:
        print("SAS: ծաղիկների բաժինը դուրս մնաց՝ %d դիրք" % flowers)
    return [x for x in out if x]

def parse_sas_links(md):
    out, links = [], list(SAS_LINK.finditer(md))
    skip = ("հավելին", "ցույց", "ցուցադրել", "ֆիլտր", "փակել", "շուտով",
            "купить", "в корзину", "подробнее", "все акции",
            "ամբողջ բաժինը", "զամբյուղ", "զամբյուղում", "ներբեռնել")
    for i, m in enumerate(links):
        text = (m.group(1) or m.group(3) or "").strip()
        url = m.group(4)
        if not text or any(s in text.lower() for s in skip):
            continue
        if is_flower(url, text):
            continue
        end = links[i + 1].start() if i + 1 < len(links) else min(len(md), m.end() + 900)
        chunk, tail = split_cart(md[m.end():end])
        if not re.search(r"/\d{3,}/?$", url) and "գործում է" not in chunk:
            continue
        old, new, unit = sas_prices(chunk, tail)
        if not old:
            continue
        dates = DATE.findall(chunk)
        out.append(make("SAS", text, old, new,
                        dates[-1] if dates else "",
                        m.group(2) or img_in(chunk), url, unit))
    return [x for x in out if x]

def parse_city(md):
    out = []
    for m in CITY_LINK.finditer(md):
        inner = m.group(1)
        pr = CITY_PRICE.search(inner)
        if not pr:
            continue
        title = re.sub(r"~~.*$", "", inner, flags=re.S)
        out.append(make("Yerevan City", title, num(pr.group(1)), num(pr.group(2)),
                        "", "", m.group(2)))
    return [x for x in out if x]

# ==== Yerevan City. բաց API՝ ակցիաների ամբողջ ցուցակը ====
CITY_API = "https://apishopv2.yerevan-city.am/api/Product/GetDiscounted"
CITY_ONE = "https://apishopv2.yerevan-city.am/api/Product/Get/%s"
CITY_HDRS = dict(HDRS, **{
    "Content-Type": "application/json",
    "Accept": "application/json, text/plain, */*",
    "Origin": "https://yerevan-city.am",
    "Referer": "https://yerevan-city.am/",
})
CITY_BODY = {"count": 30, "page": 1, "brands": [], "categories": [],
             "countries": [], "tags": [], "isDiscounted": False,
             "priceFrom": None, "priceTo": None, "search": None,
             "sortBy": 0, "type": 1}

def city_page(page):
    for t in range(PAGE_TRIES):
        try:
            r = requests.post(CITY_API, json=dict(CITY_BODY, page=page),
                              headers=CITY_HDRS, timeout=60)
            r.raise_for_status()
            d = (r.json() or {}).get("data") or {}
            if d.get("list"):
                return d
            print("City: էջ %d դատարկ եկավ" % page)
        except Exception as e:
            print("City: էջ %d սխալ (%d/%d): %s" % (page, t + 1, PAGE_TRIES, e))
        time.sleep(3 * (t + 1))
    return {}

def city_photo(pid):
    """City-ի նկարը API-ից՝ ապրանքի համարով։

    Պետք է հատկապես խմիչքների համար. 18+ ապրանքի էջն առանց տարիքի
    հաստատման ամբողջությամբ չի բացվում, ու էջից նկար չի գալիս։ API-ն
    այդ դարպասից կախված չէ։
    """
    if not pid:
        return ""
    try:
        r = requests.get(CITY_ONE % pid, headers=CITY_HDRS, timeout=45)
        r.raise_for_status()
        d = r.json() or {}
    except Exception as e:
        print("նկար API-ից (%s): %s" % (pid, e))
        return ""
    data = d.get("data") or d
    if isinstance(data, list):
        data = data[0] if data else {}
    if not isinstance(data, dict):
        return ""
    return str(data.get("photo") or data.get("image") or "")

def city_prices(it):
    def val(k):
        v = it.get(k)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return 0
        return int(round(v))
    old, new = val("price"), val("discountedPrice")
    return (old, new) if new > 0 and old > new else (0, 0)

def iso_day(s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(s or ""))
    return "%s.%s.%s" % (m.group(3), m.group(2), m.group(1)) if m else ""

def parse_city_api(d):
    out = []
    for it in (d.get("list") or []):
        old, new = city_prices(it)
        if not old or not new or old <= new:
            continue
        pct = round((old - new) * 100.0 / old)
        if pct < 5:
            continue
        name = clean_title(str(it.get("name") or it.get("title") or ""))
        if len(name) < 4:
            continue
        pid = it.get("id") or it.get("productId") or ""
        out.append({"store": "Yerevan City", "title": name, "old": old,
                    "new": new, "pct": pct,
                    "until": iso_day(it.get("dateTo") or it.get("endDate")),
                    "img": str(it.get("photo") or it.get("image") or ""),
                    "url": "https://yerevan-city.am/shop/product-details/%s" % pid})
    return out

PARSERS = {"SAS": parse_sas, "Yerevan City": parse_city}

def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"seen": {}, "queues": {}, "seeded": False, "rr": 0, "last_publish": ""}

def save_state(st):
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)

def key(it):
    """Ապրանքի համարը + գնային զույգը. նույն ակցիան երկու անգամ չի գա,
    իսկ նույն ապրանքը նոր գնով նորից կգա։"""
    m = re.search(r"/(\d{3,})/?$", it.get("url") or "")
    base = ("%s|id:%s" % (it["store"], m.group(1)) if m
            else "%s|t:%s" % (it["store"], it["title"].lower()))
    return "%s|%s|%s" % (base, it["old"], it["new"])

def legacy_key(it):
    return "%s|%s|%s|%s|%s" % (it["store"], it["title"].lower(), it["old"], it["new"], it["until"])

# ==== Հիշողություն. ամեն «տեսած» բանալի ունի ժամկետ, որից հետո մոռացվում է ====
def until_dt(s):
    """«DD.MM.YYYY» -> datetime, կամ None։"""
    try:
        dd, mm, yy = [int(x) for x in (s or "").split(".")]
        return datetime(yy, mm, dd, tzinfo=YE)
    except Exception:
        return None

def expiry_for(it, now=None):
    """Մինչև ե՞րբ հիշել ապրանքը (տեքստ՝ YYYY-MM-DD)։
    Ակցիայի ավարտը հայտնի է՝ ավարտ + 3 օր։ Հայտնի չէ՝ 60 օր։"""
    now = now or datetime.now(YE)
    u = until_dt(it.get("until"))
    exp = (u + timedelta(days=GRACE_DAYS)) if u else now + timedelta(days=MEMORY_DAYS)
    lo = now + timedelta(days=GRACE_DAYS)
    hi = now + timedelta(days=MEMORY_MAX_DAYS)
    return max(lo, min(hi, exp)).strftime("%Y-%m-%d")

def remember(mem, it, now=None):
    exp = expiry_for(it, now)
    k = it.get("key") or key(it)
    if mem.get(k, "") < exp:
        mem[k] = exp

def forget(mem, it):
    k = it.get("key")
    if k:
        mem.pop(k, None)

def migrate_seen(st, now=None):
    """Հին ցուցակը (list) դարձնում է բառարան՝ ամեն բանալու ժամկետով։"""
    now = now or datetime.now(YE)
    default = (now + timedelta(days=MEMORY_DAYS)).strftime("%Y-%m-%d")
    seen = st.setdefault("seen", {})
    for s in STORES:
        v = seen.get(s)
        if v is None:
            seen[s] = {}
        elif isinstance(v, list):
            seen[s] = {k: default for k in v}

def prune_seen(st, now=None):
    """Մոռանում է ժամկետանց բանալիները. սահմանը լցվելու դեպքում՝ ամենահինները։"""
    today = (now or datetime.now(YE)).strftime("%Y-%m-%d")
    dropped = 0
    for s, mem in st.get("seen", {}).items():
        if not isinstance(mem, dict):
            continue
        old = [k for k, v in mem.items() if v < today]
        for k in old:
            del mem[k]
        dropped += len(old)
        if len(mem) > SEEN_KEEP:
            extra = sorted(mem, key=mem.get)[:len(mem) - SEEN_KEEP]
            for k in extra:
                del mem[k]
            dropped += len(extra)
    if dropped:
        print("Հիշողություն. մոռացվեց %d հին բանալի" % dropped)

def fetch_all(store, url):
    items, seen_ids, t0 = [], set(), time.time()
    for p in range(PAGE_PAGES):
        if time.time() - t0 > PAGE_BUDGET:
            print("%s: ժամանակի բյուջեն լրացավ էջ %d-ի վրա" % (store, p + 1))
            break
        page_url = url if p == 0 else "%s?offset=%d" % (url, p * SAS_STEP)
        md = fetch_page(store, page_url)
        if not md:
            print("%s: էջ %d չբեռնվեց, կանգ" % (store, p + 1))
            break
        got = PARSERS[store](md)
        fresh = 0
        for it in got:
            k = key(it)
            if k in seen_ids:
                continue
            seen_ids.add(k)
            items.append(it)
            fresh += 1
        print("%s: էջ %d՝ %d դիրք, այս վազքում նոր՝ %d"
              % (store, p + 1, len(got), fresh))
        if fresh == 0:
            break
        if len(items) >= PAGE_LIMIT:
            break
        time.sleep(PAGE_PAUSE)
    print("%s: ցուցակը կարդացվեց՝ %d դիրք" % (store, len(items)))
    return items[:PAGE_LIMIT]

def sas_urls(text):
    """SAS-ի էջի հիմնական նկարները՝ og:image, ապա iblock-ի նկարները (էջի կարգով)։"""
    text = text or ""
    out = []
    m = OG.search(text) or OG2.search(text)
    if m:
        out.append(m.group(1))
    for u in SAS_IMG.findall(text):
        if u not in out:
            out.append(u)
    return out[:4]

def sas_page_images(page):
    """SAS-ի ապրանքի էջի նկարները։ Նախ ուղիղ, ապա (եթե չստացվեց) r.jina.ai-ով։"""
    html = ""
    for t in range(2):
        try:
            r = requests.get(page, timeout=45, headers=PAGE_HDRS)
            html = r.text if r.ok else ""
        except Exception as e:
            print("SAS քարտ: %s" % e)
            html = ""
        if html and "temporarily closed" not in html:
            break
        time.sleep(3)
    urls = sas_urls(html)
    if urls:
        return urls
    why = "արգելափակված" if "temporarily closed" in (html or "") else "նկար չկա"
    print("SAS քարտ: ուղիղ էջից նկար չգտնվեց (%s), փորձ՝ r.jina.ai-ով" % why)
    try:
        urls = sas_urls(fetch(page, 25))
    except Exception as e:
        print("SAS քարտ (ընթերցիչ): %s" % e)
        urls = []
    if not urls:
        print("SAS քարտ: էջից նկար չգտնվեց, կմնա ցուցակի նկարը (եթե կա)")
    return urls

def card_images(it):
    urls = []
    page = it.get("url") or it.get("page") or ""
    if "/upload/" in page:
        urls.append(page)
        page = ""
    if page and it.get("store") == "SAS":
        urls.extend(sas_page_images(page))
        page = ""
    if page:
        html = ""
        try:
            r = requests.get(page, timeout=45, headers=HDRS)
            if r.ok:
                html = r.text
        except Exception as e:
            print("քարտ: %s" % e)
        m = OG.search(html) or OG2.search(html)
        if m:
            urls.append(m.group(1))
        urls.extend(IMG_SRC.findall(html))
    if it.get("img"):
        urls.append(it["img"])
    elif it.get("store") == "Yerevan City":
        m = re.search(r"/product-details/(\d+)", it.get("url") or "")
        u = city_photo(m.group(1) if m else "")
        if u:
            urls.append(u)
    out = []
    for u in urls:
        u = (u or "").replace("&amp;", "&").strip()
        if u.startswith("/"):
            u = "https://www.sas.am" + u
        if not u.startswith("http") or any(s in u.lower() for s in SKIP_IMG):
            continue
        if u not in out:
            out.append(u)
    return out

def photo_candidates(it):
    cands = card_images(it)[:6]
    out = []
    for u in cands:
        if "/Image/Resize/" in u:
            alt = u.replace("/Image/Resize/", "/Image/")
            if alt not in out:
                out.append(alt)
        if u not in out:
            out.append(u)
    return out

def card_until(it):
    """Ակցիայի ավարտի ամսաթիվը ապրանքի էջից։

    Էջում տողը՝ «Գինը գործում է 05 Հոկտեմբեր 2026 -ից 30 Նոյեմբեր 2026»,
    վերցվում է ԵՐԿՐՈՐԴ ամսաթիվը։ Ամսաթվի մասերը էջում առանձին բլոկներով են
    (05 | Հոկտեմբեր | 2026), այդ պատճառով նախ պատիչները հանվում են։
    """
    page = it.get("url") or it.get("page") or ""
    if not page or "product-details" not in page:
        return ""
    md = ""
    try:
        md = requests.get(page, timeout=45, headers=PAGE_HDRS).text
    except Exception as e:
        print("ամսաթիվ: %s" % e)
    if "գործում է" not in (md or ""):
        try:
            md = fetch(page, 25) or md
        except Exception as e:
            print("ամսաթիվ (ընթերցիչ): %s" % e)
    text = SPACES.sub(" ", TAGS.sub(" ", md or ""))
    i = text.find("գործում է")
    if i == -1:
        return ""
    window = text[i:i + 800]
    d = CARD_DATE.findall(window)
    if len(d) >= 2:
        day, mon, year = d[1]
    elif len(d) == 1:
        head = window[:window.find(d[0][0])]
        if "մինչև" not in head[-40:]:
            return ""
        day, mon, year = d[0]
    else:
        return ""
    m = MONTHS.get(mon.lower())
    if not m:
        for name, mm in MONTHS.items():
            if name.startswith(mon.lower()[:4]):
                m = mm
                break
    if not m:
        return ""
    return "%02d.%02d.%s" % (int(day), m, year)

def expired(it, now=None):
    """Ակցիան լրացա՞ծ է. ամսաթիվը DD.MM.YYYY ձևով։"""
    if not it.get("until"):
        return False
    now = now or datetime.now(YE)
    try:
        dd, mm, yy = [int(x) for x in it["until"].split(".")]
        return datetime(yy, mm, dd, tzinfo=YE) < now
    except Exception:
        return False

def best_photo(it, cands=None):
    cands = cands if cands is not None else photo_candidates(it)
    best, best_url, best_d = b"", "", (0, 0)
    prefer_first = it.get("store") == "SAS"
    done = False
    for group in (cands[:3], cands[3:]):
        for u in group:
            if DEADLINE and time.time() > DEADLINE:
                break
            try:
                r = requests.get(u, timeout=30, headers=HDRS)
            except Exception as e:
                print("նկար: %s — %s" % (u, e))
                continue
            if not r.ok or len(r.content) < 3000:
                continue
            d = img_dims(r.content)
            if d == (0, 0):
                print("նկար չէ՝ %s (%d ԿԲ)" % (u, len(r.content) // 1024))
                continue
            if d[0] * d[1] > best_d[0] * best_d[1]:
                best, best_url, best_d = r.content, u, d
            if prefer_first and min(d) >= PHOTO_GOOD_SIDE:
                # SAS. առաջին բավարար մեծ նկարը (էջի հիմնականը) ընտրվում է,
                # ամենամեծը չի փնտրվում՝ որ ուրիշ ապրանքի նկար չընտրվի։
                best, best_url, best_d = r.content, u, d
                done = True
                break
        if done or best:
            break
    if not best:
        print("հարմար լուսանկար չգտնվեց")
        return b"", "photo.jpg"
    name = best_url.split("?")[0].rsplit("/", 1)[-1] or "photo.jpg"
    print("նկար՝ %s (%dx%d, %d ԿԲ)" % (best_url, best_d[0], best_d[1],
                                       len(best) // 1024))
    return best, name

def to_jpeg(data):
    if Image is None or not data:
        return data
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as e:
        print("JPEG չդարձավ՝ %s" % e)
        return data
    # Թափանցիկ ֆոնը (City-ի նկարները PNG են) նախ դրվում է սպիտակի վրա,
    # այլապես Telegram-ի մութ թեմայում այն սև կերևա։
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    elif im.mode != "RGB":
        im = im.convert("RGB")
    w, h = im.size
    if w + h > PHOTO_MAX_SIDE:
        k = PHOTO_MAX_SIDE / float(w + h)
        im = im.resize((max(1, int(w * k)), max(1, int(h * k))), Image.LANCZOS)
    q = JPEG_QUALITY
    while True:
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=q, optimize=True)
        out = buf.getvalue()
        if len(out) <= PHOTO_MAX_BYTES or q <= 60:
            break
        q -= 8
    print("JPEG՝ %dx%d, %d ԿԲ (որակ %d)" % (im.size[0], im.size[1],
                                            len(out) // 1024, q))
    return out

def plain_text(text):
    return (text.replace("<b>", "").replace("</b>", "")
            .replace(S_OPEN, "").replace(S_CLOSE, ""))

def add_badge(data, n):
    """Նկարի վերին ձախ անկյունում դնում է համարը (կարմիր շրջան), որ նկարը
    համընկնի ցուցակի համարի հետ։ Եթե չստացվի՝ նկարը մնում է առանց համարի։"""
    if Image is None or not data:
        return data
    try:
        from PIL import ImageDraw, ImageFont
        im = Image.open(io.BytesIO(data)).convert("RGB")
        w, h = im.size
        r = max(26, int(min(w, h) * 0.06))
        d = ImageDraw.Draw(im)
        d.ellipse((14, 14, 14 + 2 * r, 14 + 2 * r), fill=(220, 30, 40),
                  outline=(255, 255, 255), width=3)
        try:
            font = ImageFont.load_default(size=int(r * 1.2))
        except TypeError:
            font = ImageFont.load_default()
        d.text((14 + r, 14 + r), str(n), fill=(255, 255, 255), font=font, anchor="mm")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90, optimize=True)
        return buf.getvalue()
    except Exception as e:
        print("համար նկարի վրա չդրվեց՝ %s" % e)
        return data

def batch_text(items):
    """Ցուցակը նկարների տակ՝ համար, անուն, հին ու նոր գին, % և ժամկետ։"""
    def build(limit):
        lines = ["<b>%s</b>" % escape(items[0]["store"])]
        for n, it in enumerate(items, 1):
            title = clean_title(it["title"])[:limit]
            unit = " / %s" % it["unit"] if it.get("unit") else ""
            row = "%s%s ֏%s %s ֏%s (-%s%%)" % (
                S_OPEN, money(it["old"]), S_CLOSE, money(it["new"]),
                escape(unit), it["pct"])
            if it.get("until"):
                row += " · Մինչև՝ %s" % it["until"]
            lines.append("\n<b>%d.</b> %s\n%s" % (n, escape(title), row))
        return "\n".join(lines)
    text = build(150)
    if len(text) > 4000:
        text = build(70)
    return text

def prepare_photo(it, n):
    if DEADLINE and time.time() > DEADLINE:
        print("նկարի ժամանակը սպառվեց, ապրանք %d՝ առանց նկարի" % n)
        return b""
    if it.get("store") == "SAS":
        time.sleep(SAS_PHOTO_PAUSE)
    try:
        data, _ = best_photo(it, photo_candidates(it))
    except Exception as e:
        print("լուսանկարի սխալ: %s" % e)
        data = b""
    if not data:
        return b""
    return add_badge(to_jpeg(data), n)

def post_ok(r):
    try:
        return r.ok and r.json().get("ok")
    except Exception:
        return False

def send_batch(items):
    """Մեկ հրապարակում՝ նկարների ալբոմ + ցուցակ (կոճակով)։ Telegram-ը
    ալբոմի տակ կոճակ չի թույլատրում, ուստի ցուցակը առանձին գրառում է։"""
    text = batch_text(items)
    global DEADLINE
    DEADLINE = time.time() + PHOTO_BUDGET
    workers = 1 if items[0].get("store") == "SAS" else 4
    with ThreadPoolExecutor(max_workers=workers) as ex:
        photos = list(ex.map(lambda p: prepare_photo(p[1], p[0]),
                             list(enumerate(items, 1))))
    have = [p for p in photos if p]
    if DRY:
        print("[DRY] %d ապրանք, նկար՝ %d/%d" % (len(items), len(have), len(items)))
        print(plain_text(text))
        return True
    if len(have) >= 2:
        media = [{"type": "photo", "media": "attach://p%d" % k}
                 for k in range(len(have))]
        files = {"p%d" % k: ("p%d.jpg" % k, d) for k, d in enumerate(have)}
        r = requests.post(API + "sendMediaGroup",
                          data={"chat_id": CHANNEL, "media": json.dumps(media)},
                          files=files, timeout=240)
        if not post_ok(r):
            print("Ալբոմը չգնաց: %s" % r.text[:200])
    elif len(have) == 1:
        r = requests.post(API + "sendPhoto", data={"chat_id": CHANNEL},
                          files={"photo": ("p.jpg", have[0])}, timeout=120)
        if not post_ok(r):
            print("Նկարը չգնաց: %s" % r.text[:200])
    for t in range(3):
        r = requests.post(API + "sendMessage",
                          data={"chat_id": CHANNEL, "text": text,
                                "parse_mode": "HTML",
                                "disable_web_page_preview": "true",
                                "reply_markup": BUTTON},
                          timeout=60)
        if post_ok(r):
            return True
        print("Ցուցակը չգնաց (%d/3): %s" % (t + 1, r.text[:300]))
        time.sleep(3 * (t + 1))
    return False

def take_batch(q, st, store, now):
    """Հերթից վերցնում է մինչև BATCH_SIZE ապրանք։ Ժամկետը (եթե հայտնի չէ)
    վերցվում է ապրանքի էջից՝ զուգահեռ. ժամկետանցը դեն է նետվում, տեղը
    լրացվում է հաջորդով։"""
    batch = []
    t0 = time.time()
    for _ in range(4):
        cand = []
        while q and len(batch) + len(cand) < BATCH_SIZE:
            cand.append(q.pop(0))
        if not cand:
            break
        need = [x for x in cand if not x.get("until")]
        missing = 0
        for x in need:
            if time.time() - t0 > DATE_BUDGET:
                missing += 1
                continue
            x["until"] = card_until(x) or ""
            if x["until"]:
                remember(st["seen"].setdefault(store, {}), x, now)
            else:
                missing += 1
            time.sleep(CITY_DATE_PAUSE)
        if need:
            print("%s. ժամկետ չգտնվեց %d/%d ապրանքի համար" % (store, missing, len(need)))
        for x in cand:
            if expired(x, now):
                print("Ակցիան վերջացել է՝ %s (%s)" % (x["title"][:40], x["until"]))
                continue
            batch.append(x)
        if len(batch) >= BATCH_SIZE:
            break
    return batch

def publish(st):
    now = datetime.now(YE)
    if not (PUB_FROM <= now.hour < PUB_TO):
        print("Հրապարակման պատուհանից դուրս (%s)" % now.strftime("%H:%M"))
        return
    quarter = now.minute // 15
    slot = "%s:%d" % (now.strftime("%Y-%m-%d %H"), quarter)
    if st.get("last_slot") == slot:
        print("Այս քառորդ ժամվա հրապարակումը արդեն եղել է (%s)" % slot)
        return
    # :00 և :30՝ առաջին խանութը (Yerevan City), :15 և :45՝ երկրորդը (SAS)։
    order = [n for n in PUB_ORDER if n in STORES]
    first = order[quarter % len(order)]
    names = [first] + [n for n in order if n != first]
    for name in names:
        q = st["queues"].get(name) or []
        if not q:
            continue
        batch = take_batch(q, st, name, now)
        st["queues"][name] = q
        if not batch:
            continue
        print("%s. հրապարակվում է %d ապրանք" % (name, len(batch)))
        try:
            ok = send_batch(batch)
        except Exception as e:
            print("ուղարկելու բացառություն: %s" % e)
            ok = False
        if ok:
            st["last_slot"] = slot
            st["last_publish"] = now.isoformat()
        else:
            q[0:0] = batch
            st["queues"][name] = q
        return
    print("Կայքերում նոր բան չկա. բոլոր հերթերը դատարկ են")

def main():
    now = datetime.now(YE)
    st = load_state()
    if not st.get("reset_done"):
        st["queues"] = {s: [] for s in STORES}
        st["seen"] = {s: [] for s in STORES}
        st["rr"] = 0
        st["reset_done"] = True
        print("Վերակայում. հերթը և տեսածը զրոյացան, նորը կգա կայքից")
    if not st.get("flowers_cleaned"):
        dropped = 0
        for name in STORES:
            q = st["queues"].get(name) or []
            keep = [x for x in q if not is_flower_item(x)]
            dropped += len(q) - len(keep)
            st["queues"][name] = keep
        if dropped:
            print("Մաքրում. ծաղիկների բաժնից հանվեց %d դիրք" % dropped)
        st["flowers_cleaned"] = True
    if not st.get("junk_cleaned"):
        q = st["queues"].get("SAS") or []
        good = [x for x in q if re.search(r"/(\d{3,})/?$", x.get("url") or "")]
        if len(good) != len(q): print("Մաքրում. SAS-ի հերթից հանվեց %d աղբ դիրք" % (len(q) - len(good)))
        st["queues"]["SAS"] = good
        st["junk_cleaned"] = True
    if not st.get("city_price_migrated"):
        st["queues"]["Yerevan City"] = []
        st["seen"]["Yerevan City"] = []
        st["city_page"] = 1
        st["city_price_migrated"] = True
        print("City: հերթն ու տեսածը զրոյացան՝ նոր բանալու անցնելու համար")
    # Հին «տեսած» ցուցակը դառնում է ժամկետով բառարան (մեկ անգամ)։
    migrate_seen(st, now)
    # Մեկանգամյա. SAS-ի հին հերթը զրոյանում է, ու նրա ապրանքները նորից
    # կմտնեն հերթ նոր կանոններով (կշռով, առանց կրկնակների)։ Արդեն
    # հրապարակվածները «տեսած» են մնում և նորից չեն գա։
    if not st.get("sas_queue_reset_v2"):
        q = st["queues"].get("SAS") or []
        mem = st["seen"].setdefault("SAS", {})
        for x in q:
            try:
                x.setdefault("key", key(x))
                forget(mem, x)
            except Exception:
                pass
        st["queues"]["SAS"] = []
        st["sas_queue_reset_v2"] = True
        print("SAS: հին հերթը զրոյացավ (%d դիրք), նորից կլցվի" % len(q))
    prune_seen(st, now)
    for store, url in STORES.items():
        pc = 0
        if store == "Yerevan City":
            p = int(st.get("city_page") or 1)
            d = city_page(p)
            items = parse_city_api(d)
            pc = int(d.get("pageCount") or 0)
            print("Yerevan City: API էջ %d/%s՝ %d դիրք" % (p, pc or "?", len(items)))
            if DRY and (d.get("list") or []):
                print("    [debug] դաշտերը՝ %s" % sorted(d["list"][0].keys()))
                print("    [debug] առաջինը՝ %s"
                      % json.dumps(d["list"][0], ensure_ascii=False)[:600])
        else:
            free = QUEUE_CAP - len(st["queues"].get(store, []))
            if free < SAS_MIN_ROOM:
                print("%s: հերթը գրեթե լիքն է (ազատ տեղ %d), կայքը չի կարդացվում"
                      % (store, free))
                continue
            items = fetch_all(store, url)
        if DRY:
            for it in items[:5]:
                print("    - %s | %s->%s ֏ (-%s%%) %s %s"
                      % (it["title"][:70], it["old"], it["new"], it["pct"],
                         it.get("unit", ""), it["until"]))
        mem = st["seen"].setdefault(store, {})
        in_queue = set(x.get("key") for x in st["queues"].get(store, []))
        fresh = []
        for it in items:
            k = key(it)
            it["key"] = k
            if k in mem or legacy_key(it) in mem or k in in_queue:
                continue
            if expired(it, now):
                continue
            fresh.append(it)
        q = st["queues"].setdefault(store, [])
        room = QUEUE_CAP - len(q)
        take = fresh[:room] if room > 0 else []
        for it in take:
            remember(mem, it, now)
        q.extend(take)
        if store == "Yerevan City" and pc and len(take) == len(fresh):
            st["city_page"] = p % pc + 1
        print("%s: ցուցակում %d, հերթ ընդունվեց %d, հերթում %d, ազատ տեղ %d"
              % (store, len(items), len(take), len(q), QUEUE_CAP - len(q)))
    st["seeded"] = True
    publish(st)
    if DRY:
        print("DRY RUN. վիճակը չպահվեց")
        return
    save_state(st)

if __name__ == "__main__":
    main()
