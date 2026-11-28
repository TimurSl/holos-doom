"""Спрайты персонажей из examples/: вырезка фона и кадры монстров.

Какие кадры нужны каждому спрайту, читается из engine/src/doom/info.c.
Кадр получает вид по типу состояния: ходьба — покачивание, атака — вспышка,
боль — красный оттенок, смерть — падение и лужа, разрыв — осколки.
Один ракурс (rot 0) на кадр.
"""
import math, os, re

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EX = os.path.join(ROOT, "examples")
INFO = os.path.join(ROOT, "engine", "src", "doom", "info.c")
CACHE = os.path.join(ROOT, "build", "cutouts")

# спрайт: (файл, высота, макс. ширина, способ вырезки, стреляет ли из оружия)
CHARS = {
    "POSS": ("linux.jpg",        54, 50,  "flood", True),
    "SPOS": ("redhat.png",       44, 62,  "alpha", True),
    "CPOS": ("windowschan.webp", 60, 64,  "flood", True),
    "TROO": ("poctikk.png",      50, 56,  "grabcut", False),
    "SARG": ("bearbo1.jpg",      54, 66,  "flood", False),
    "SKUL": ("heleg.jpg",        42, 46,  "flood", False),
    "HEAD": ("archevod.jpg",     60, 66,  "flood", False),
    "BOS2": ("ladni.webp",       74, 50,  "flood", False),
    "BOSS": ("mahito.webp",      78, 56,  "alpha", False),
    "SKEL": ("nikitayarosh.png", 68, 56,  "flood", False),
    "FATT": ("kiwi.webp",        68, 80,  "flood", False),
    "BSPI": ("mewo.webp",        64, 90,  "alpha", False),
    "PAIN": ("cocoa.webp",       64, 70,  "grabcut", False),
    "VILE": ("femme.png",        76, 70,  "flood", False),
    "CYBR": ("diablofat.webp",  112, 90,  "alpha", True),
    "SPID": ("systemd.png",     110, 230, "logo", True),
    "SSWV": ("themomer.jpg",     58, 50,  "flood", True),
    "CEYE": ("melvi.webp",       56, 50,  "alpha", False),
}

# заранее убрать лишнее с картинок: (x0, y0, x1, y1) в пикселях оригинала
PREP = {
    "femme.png": {"crop": (400, 215, 1170, 1675), "clear": [(955, 270, 1170, 380)]},
    "kiwi.webp": {"clear": [(440, 0, 750, 205), (628, 300, 750, 960)]},
}


# ------------------------------------------------------------------ вырезка
def _flood(img, thresh=40):
    rgb = img.convert("RGB")
    w, h = rgb.size
    sentinel = (255, 0, 254)
    seeds = [(x, 0) for x in range(0, w, 8)] + [(x, h - 1) for x in range(0, w, 8)] + \
            [(0, y) for y in range(0, h, 8)] + [(w - 1, y) for y in range(0, h, 8)]
    for s in seeds:
        if rgb.getpixel(s) != sentinel:
            ImageDraw.floodfill(rgb, s, sentinel, thresh=thresh)
    a = np.asarray(rgb)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 254)
    mask = Image.fromarray((~bg * 255).astype(np.uint8))
    # срезаем ореол фона на краях
    mask = mask.filter(ImageFilter.MinFilter(3))
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def _grabcut(img):
    import cv2
    rgb = np.asarray(img.convert("RGB"))[..., ::-1].copy()
    h, w = rgb.shape[:2]
    s = 600 / max(h, w)
    small = cv2.resize(rgb, (int(w * s), int(h * s)))
    mask = np.zeros(small.shape[:2], np.uint8)
    sh, sw = small.shape[:2]
    rect = (int(sw * 0.04), int(sh * 0.02), int(sw * 0.92), int(sh * 0.96))
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(small, mask, rect, bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    fg = np.where((mask == 1) | (mask == 3), 255, 0).astype(np.uint8)
    # самая большая связная область
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg)
    if n > 1:
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        fg = np.where(lab == big, 255, 0).astype(np.uint8)
    fg = cv2.resize(fg, (w, h), interpolation=cv2.INTER_LINEAR)
    out = img.convert("RGBA")
    out.putalpha(Image.fromarray(np.where(fg > 127, 255, 0).astype(np.uint8)))
    return out


def _logo(img):
    """systemd: логотип перерисован крупно — значок [●◀] сверху, надпись снизу.
    В исходной картинке он слишком мелкий для увеличения."""
    from PIL import ImageFont
    W, H = 480, 300
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    light, green = (232, 232, 236, 255), (48, 214, 118, 255)
    # скобки
    for x0, sgn in ((20, 1), (W - 20, -1)):
        d.rectangle((min(x0, x0 + sgn * 22), 20, max(x0, x0 + sgn * 22), 180), fill=light)
        d.rectangle((min(x0, x0 + sgn * 60), 20, max(x0, x0 + sgn * 60), 42), fill=light)
        d.rectangle((min(x0, x0 + sgn * 60), 158, max(x0, x0 + sgn * 60), 180), fill=light)
    d.ellipse((130, 52, 226, 148), fill=green)
    d.polygon([(350, 52), (350, 148), (262, 100)], fill=green)
    try:
        f = ImageFont.load_default(size=96)
    except TypeError:
        f = ImageFont.load_default()
    bb = d.textbbox((0, 0), "systemd", font=f)
    d.text(((W - (bb[2] - bb[0])) // 2 - bb[0], 196 - bb[1]), "systemd", font=f, fill=light)
    return out


def _main_parts(img):
    """Оставляет крупные связные куски (убирает остатки фона и подписей)."""
    import cv2
    a = np.asarray(img).copy()
    fg = (a[..., 3] > 127).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, connectivity=8)
    if n <= 2:
        return img
    areas = stats[1:, cv2.CC_STAT_AREA]
    keep = 1 + np.where(areas >= areas.max() * 0.05)[0]
    a[~np.isin(lab, keep), 3] = 0
    return Image.fromarray(a)


def cutout(fname, method):
    os.makedirs(CACHE, exist_ok=True)
    cached = os.path.join(CACHE, os.path.splitext(fname)[0] + ".png")
    src = os.path.join(EX, fname)
    if os.path.exists(cached) and os.path.getmtime(cached) > max(os.path.getmtime(src), os.path.getmtime(__file__)):
        return Image.open(cached).convert("RGBA")
    img = Image.open(src)
    img.load()
    img = img.convert("RGBA")
    prep = PREP.get(fname, {})
    if "clear" in prep:
        d = ImageDraw.Draw(img)
        for r in prep["clear"]:
            d.rectangle(r, fill=(255, 255, 255, 255))
    if "crop" in prep:
        img = img.crop(prep["crop"])
    if method == "alpha":
        out = img
    elif method == "flood":
        out = _main_parts(_flood(img))
    elif method == "grabcut":
        out = _grabcut(img)
    elif method == "logo":
        out = _logo(img)
    else:
        raise ValueError(method)
    out = out.crop(out.getchannel("A").point(lambda v: 255 if v > 127 else 0).getbbox())
    out.save(cached)
    return out


def fit(img, height, max_w):
    s = min(height / img.height, max_w / img.width)
    return img.resize((max(1, round(img.width * s)), max(1, round(img.height * s))), Image.LANCZOS)


# --------------------------------------------------------------- состояния
def frames_from_info():
    """{спрайт: {кадр: вид}}, вид — 'walk', 'atk', 'pain', ('die', k, n), ('xdie', k, n)."""
    rx = re.compile(r"\{SPR_(\w+),(\d+),[^}]*\}[^/]*\}[^/]*//\s*S_(\w+)")
    seq = {}
    for line in open(INFO):
        m = rx.search(line)
        if not m:
            continue
        spr, frame, state = m.group(1), int(m.group(2)) & 0x7FFF, m.group(3)
        seq.setdefault(spr, []).append((frame, state))
    out = {}
    for spr, lst in seq.items():
        kinds = {}
        die = [f for f, s in lst if re.search(r"_DIE\d*$|_DIE$", s) and "XDIE" not in s]
        xdie = [f for f, s in lst if "XDIE" in s]
        die = sorted(set(die), key=die.index)
        xdie = sorted(set(xdie), key=xdie.index)
        for f, s in lst:
            if f in kinds:
                continue
            if f in die:
                kinds[f] = ("die", die.index(f), len(die))
            elif f in xdie:
                kinds[f] = ("xdie", xdie.index(f), len(xdie))
            elif "PAIN" in s:
                kinds[f] = "pain"
            elif re.search(r"ATK|MISS|FIRE|FIST|ATTACK|SHOOT|HEAL", s):
                kinds[f] = "atk"
            else:
                kinds[f] = "walk"
        out[spr] = kinds
    return out


# ------------------------------------------------------------------ кадры
def tint(img, color, amount):
    over = Image.new("RGBA", img.size, color + (255,))
    mixed = Image.blend(img, over, amount)
    mixed.putalpha(img.getchannel("A"))
    return mixed


def pad(img, l, t, r, b):
    out = Image.new("RGBA", (img.width + l + r, img.height + t + b), (0, 0, 0, 0))
    out.alpha_composite(img, (l, t))
    return out


def blood_pool(w, h):
    pool = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(pool).ellipse((0, 0, w - 1, h - 1), fill=(120, 0, 0, 255))
    ImageDraw.Draw(pool).ellipse((w // 5, h // 4, w - w // 5, h - h // 4), fill=(80, 0, 0, 255))
    return pool


def walk_frame(base, f):
    k = f % 4
    if k == 1:
        return base.rotate(4, Image.BICUBIC, expand=True), 2
    if k == 3:
        return base.rotate(-4, Image.BICUBIC, expand=True), 2
    if k == 2:
        return base, 1
    return base, 0


def atk_frame(base, gun, n):
    img = ImageEnhance.Brightness(base).enhance(1.35 if n % 2 else 1.15)
    if gun and n % 2:
        w, h = img.size
        r = max(4, w // 7)
        img = pad(img, 0, 0, r, 0)
        fl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(fl)
        cx, cy = w - r // 2, int(h * 0.45)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 200, 40, 255))
        d.ellipse((cx - r // 2, cy - r // 2, cx + r // 2, cy + r // 2), fill=(255, 255, 200, 255))
        img.alpha_composite(fl)
    elif not gun:
        img = img.resize((int(img.width * 1.06), int(img.height * 1.06)), Image.LANCZOS)
    return img


def die_frame(base, k, n):
    t = (k + 1) / n
    if k == n - 1:
        # труп: лежит на боку, под ним лужа
        body = base.rotate(90, Image.BICUBIC, expand=True)
        body = body.resize((body.width, max(4, int(body.height * 0.45))), Image.LANCZOS)
        body = ImageEnhance.Brightness(tint(body, (90, 0, 0), 0.35)).enhance(0.75)
        pw = int(body.width * 1.2)
        ph = max(5, body.height // 2)
        out = Image.new("RGBA", (pw, body.height + ph // 2), (0, 0, 0, 0))
        out.alpha_composite(blood_pool(pw, ph), (0, out.height - ph))
        out.alpha_composite(body, ((pw - body.width) // 2, 0))
        return out
    ang = 80 * t
    img = tint(base, (160, 0, 0), 0.25 + 0.3 * t)
    img = img.rotate(ang, Image.BICUBIC, expand=True)
    img = img.resize((img.width, max(4, int(img.height * (1 - 0.35 * t)))), Image.LANCZOS)
    return img


def xdie_frame(base, k, n, seed):
    t = (k + 1) / n
    rng = np.random.default_rng(seed + k)
    w, h = base.size
    gx, gy = 3, 4
    pieces = []
    for j in range(gy):
        for i in range(gx):
            box = (i * w // gx, j * h // gy, (i + 1) * w // gx, (j + 1) * h // gy)
            p = base.crop(box)
            if p.getbbox() is None:
                continue
            pieces.append((p, box))
    final = k == n - 1
    W, H = int(w * (1 + 1.2 * t)) + 8, h + 8
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if t > 0.3:
        pw = int(W * 0.9 * min(1, t + 0.2))
        ph = max(5, h // 7)
        out.alpha_composite(blood_pool(pw, ph), ((W - pw) // 2, H - ph))
    for idx, (p, (x0, y0, x1, y1)) in enumerate(pieces):
        p = tint(p, (170, 0, 0), 0.35 + 0.4 * t)
        p = p.rotate(float(rng.uniform(-180, 180) * t), Image.BICUBIC, expand=True)
        cx = (x0 + x1) / 2 - w / 2
        dx = cx * 1.2 * t + rng.uniform(-6, 6) * t
        if final:
            y = H - p.height - int(rng.uniform(0, h // 8))
        else:
            fall = (y0 + p.height) + (h - y0 - p.height) * t * t
            y = int(min(H - p.height, fall - p.height + 4))
        x = int(W / 2 + dx - p.width / 2)
        out.alpha_composite(p, (max(0, min(W - p.width, x)), max(0, y)))
    return out


# ------------------------------------------------------------- в палитру
def to_patch(img, pal, outline=True, bottom=0):
    """RGBA -> патч Doom с обводкой; точка опоры — низ по центру."""
    from wolf import pixelate
    img = pixelate(pad(img, 2, 2, 2, 2))   # крупные пиксели, как в Wolfenstein
    idx, mask = pal.quantize(img)
    if outline:
        m = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
        ring = (np.asarray(m) > 0) & ~mask
        idx = idx.copy()
        idx[ring] = 0
        mask = mask | ring
    ys, xs = np.where(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    idx, mask = idx[y0:y1, x0:x1], mask[y0:y1, x0:x1]
    h, w = idx.shape
    px = [[int(idx[y, x]) if mask[y, x] else None for x in range(w)] for y in range(h)]
    from wad import encode_patch
    return encode_patch(px, w, h, w // 2, h - 1 + bottom)


def make_frames(spr, kinds, pal):
    fname, height, max_w, method, gun = CHARS[spr]
    base = fit(cutout(fname, method), height, max_w)
    out = {}
    seed = sum(map(ord, spr))
    for f, kind in sorted(kinds.items()):
        bottom = 0
        if kind == "walk":
            img, bob = walk_frame(base, f)
            bottom = bob
        elif kind == "atk":
            img = atk_frame(base, gun, f)
        elif kind == "pain":
            img = tint(base, (255, 0, 0), 0.45)
        elif kind[0] == "die":
            img = die_frame(base, kind[1], kind[2])
        else:
            img = xdie_frame(base, kind[1], kind[2], seed)
        if spr == "CEYE":  # Мелви мерцает, как маяк связи
            img = ImageEnhance.Brightness(base).enhance(1.0 + 0.15 * f)
        out[spr + chr(ord("A") + f) + "0"] = to_patch(img, pal, bottom=bottom)
    return out


def build(wad, pal):
    kinds = frames_from_info()
    s, e = wad.find("S_START"), wad.find("S_END")
    if s < 0:
        s, e = wad.find("SS_START"), wad.find("SS_END")
    assert 0 <= s < e
    end_name = wad.lumps[e][0]
    prefixes = set(CHARS)
    wad.lumps = [l for i, l in enumerate(wad.lumps)
                 if not (s < i < e and l[0][:4] in prefixes)]
    e = wad.find(end_name)
    new = []
    for spr in CHARS:
        new += list(make_frames(spr, kinds[spr], pal).items())
    wad.lumps[e:e] = [[n, d] for n, d in new]
    print("спрайты:", len(new), "кадров для", len(CHARS), "персонажей")
