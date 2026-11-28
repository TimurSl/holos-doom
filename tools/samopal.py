"""Самопал Холоса и снежки дынекса: оружие в руке, снаряд, всплеск, патроны.

Всё рисуется крупными пикселями (1x) и увеличивается вдвое, как в Wolfenstein.
"""
import numpy as np
from PIL import Image, ImageDraw

from wad import encode_patch

SKIN, SKIN_D = (224, 172, 128), (170, 120, 85)
SLEEVE = (50, 55, 75)
METAL, METAL_L, METAL_D = (130, 135, 145), (190, 195, 205), (70, 72, 80)
TAPE, TAPE_D = (40, 80, 200), (25, 45, 120)
WOOD, WOOD_D = (130, 80, 40), (85, 50, 25)
BOTTLE, BOTTLE_D = (160, 205, 235), (110, 160, 200)
SNOW, SNOW_D = (245, 248, 255), (190, 205, 230)


def _gun(fire=False, recoil=0):
    im = Image.new("RGBA", (52, 62), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = recoil
    # рука и рукав снизу справа
    d.polygon([(24, 40 + y), (40, 36 + y), (50, 62), (22, 62)], fill=SKIN)
    d.polygon([(30, 50 + y), (40, 48 + y), (46, 62), (30, 62)], fill=SKIN_D)
    d.rectangle((34, 56, 52, 62), fill=SLEEVE)
    # деревянная рукоять
    d.polygon([(22, 32 + y), (31, 32 + y), (33, 48 + y), (24, 50 + y)], fill=WOOD)
    d.line([(24, 34 + y), (26, 48 + y)], fill=WOOD_D)
    # ствол-труба: уже кверху (перспектива)
    d.polygon([(22, 4 + y), (28, 4 + y), (31, 40 + y), (19, 40 + y)], fill=METAL)
    d.polygon([(22, 4 + y), (24, 4 + y), (22, 40 + y), (19, 40 + y)], fill=METAL_L)
    d.polygon([(27, 4 + y), (28, 4 + y), (31, 40 + y), (29, 40 + y)], fill=METAL_D)
    d.ellipse((21, 2 + y, 29, 7 + y), fill=(30, 30, 35))
    # синяя изолента
    for ty in (13, 25):
        d.polygon([(20, ty + y), (30, ty + y), (30, ty + 3 + y), (20, ty + 3 + y)], fill=TAPE)
        d.line([(20, ty + 3 + y), (30, ty + 3 + y)], fill=TAPE_D)
    # бутылка со снегом дынекса слева
    d.rounded_rectangle((7, 15 + y, 17, 36 + y), radius=3, fill=BOTTLE)
    d.rectangle((8, 26 + y, 16, 35 + y), fill=SNOW)
    d.rectangle((8, 26 + y, 9, 35 + y), fill=SNOW_D)
    d.rectangle((10, 11 + y, 14, 15 + y), fill=(200, 30, 30))          # крышка
    d.rectangle((7, 20 + y, 17, 23 + y), fill=(250, 250, 250))         # этикетка
    d.line([(9, 21 + y), (15, 21 + y)], fill=(200, 30, 30))
    d.line([(14, 13 + y), (21, 18 + y)], fill=(200, 30, 30))           # трубка к стволу
    if fire:
        d.ellipse((18, 0, 32, 10), fill=SNOW)
        d.ellipse((21, 2, 29, 8), fill=(255, 255, 255))
    return im


def _snowball(size, angle=0):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size - 1, size - 1), fill=SNOW_D)
    d.ellipse((1, 1, size - 3, size - 3), fill=SNOW)
    hx = 2 if angle == 0 else size // 2
    d.rectangle((hx, 2, hx + 1, 3), fill=(255, 255, 255))
    d.point((size // 2 + (1 if angle else -1), size - 3), fill=(160, 180, 220))
    return im


def _splash(k):
    """Всплеск снега: k = 0..4, разлетается и редеет."""
    r = np.random.default_rng(7 + k)
    size = 12 + 4 * k
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = 14 - 2 * k
    for _ in range(n):
        ang = r.uniform(0, 2 * np.pi)
        dist = r.uniform(0, size / 2 - 2) * (0.4 + 0.15 * k)
        cx, cy = size / 2 + np.cos(ang) * dist, size / 2 + np.sin(ang) * dist
        rr = max(1, 3 - k // 2)
        d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=SNOW if r.random() < 0.7 else SNOW_D)
    return im


def _pile(n, box=False):
    w, h = (14, 10) if not box else (22, 15)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if box:
        d.rectangle((1, 7, w - 2, h - 1), fill=WOOD)
        d.line([(1, 7), (w - 2, 7)], fill=WOOD_D)
        balls = [(3, 3), (8, 2), (13, 3), (5, 0), (11, 0), (16, 4)]
    else:
        balls = [(1, 4), (6, 4), (3, 0)]
    for x, y in balls[:n]:
        d.ellipse((x, y, x + 5, y + 5), fill=SNOW_D)
        d.ellipse((x + 1, y, x + 4, y + 4), fill=SNOW)
    return im


def _hdd(frame):
    """Жёсткий диск с резервной копией ролика: на столе, огонёк мигает."""
    im = Image.new("RGBA", (26, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 12, 25, 15), fill=WOOD)              # столешница
    d.line([(0, 12), (25, 12)], fill=(170, 110, 60))
    d.rectangle((2, 16, 4, 23), fill=WOOD_D)              # ножки
    d.rectangle((21, 16, 23, 23), fill=WOOD_D)
    d.rectangle((6, 3, 19, 11), fill=(35, 35, 40))        # корпус диска
    d.line([(6, 3), (19, 3)], fill=(80, 80, 90))
    d.rectangle((8, 6, 15, 8), fill=(220, 220, 220))      # наклейка
    d.line([(9, 7), (14, 7)], fill=(200, 30, 30))
    led = [(40, 120, 255), (120, 200, 255), (40, 120, 255), (10, 40, 90)][frame]
    d.rectangle((17, 9, 18, 10), fill=led)
    d.line([(19, 8), (24, 11)], fill=(30, 30, 30))       # кабель
    return im


def _patch(pal, img, left, top, scale=2):
    img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    idx, mask = pal.quantize(img)
    h, w = idx.shape
    px = [[int(idx[y, x]) if mask[y, x] else None for x in range(w)] for y in range(h)]
    return encode_patch(px, w, h, left, top)


def build(wad, pal):
    out = {}
    # оружие: экран 320x200, левый край X -> leftoffset = 1 - X; верх Y -> topoffset = 32 - Y
    for frame, img in (("A", _gun()), ("B", _gun(fire=True)), ("C", _gun(recoil=3))):
        w, h = img.width * 2, img.height * 2
        X, Y = 172 - w // 2, 200 - h + 18
        out["PISG%s0" % frame] = _patch(pal, img, 1 - X, 32 - Y)
    fl = _snowball(10)
    out["PISFA0"] = _patch(pal, fl, 1 - (172 - 10), 32 - 98)
    for frame, ang in (("A", 0), ("B", 1)):
        b = _snowball(9, ang)
        out["PLSS%s0" % frame] = _patch(pal, b, 9, 14)
    for k, frame in enumerate("ABCDE"):
        s = _splash(k)
        out["PLSE%s0" % frame] = _patch(pal, s, s.width, s.height + 4)
    c = _pile(3)
    out["CLIPA0"] = _patch(pal, c, c.width, c.height * 2)
    a = _pile(6, box=True)
    out["AMMOA0"] = _patch(pal, a, a.width, a.height * 2)
    for k, frame in enumerate("ABCD"):                   # TLP2 (вещь 86) -> жёсткий диск
        h = _hdd(k)
        out["TLP2%s0" % frame] = _patch(pal, h, h.width, h.height * 2)
    s, e = wad.find("S_START"), wad.find("S_END")
    wad.lumps = [l for i, l in enumerate(wad.lumps)
                 if not (s < i < e and l[0][:4] in ("PISG", "PISF", "PLSS", "PLSE", "CLIP", "AMMO", "TLP2"))]
    e = wad.find("S_END")
    wad.lumps[e:e] = [[n, d] for n, d in out.items()]
    print("самопал:", len(out), "кадров")
