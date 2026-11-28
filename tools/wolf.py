"""Графика в духе Wolfenstein 3D: стены из крупных пикселей и одноцветные полы.

Каждая стена рисуется 64x64 и увеличивается вдвое до 128x128 (клетка карты —
128 единиц), поэтому пиксели крупные. Полы и потолки — сплошной цвет.
"""
import struct

import numpy as np
from PIL import Image

from wad import encode_patch

RNG_SEED = 1992


def _rng(name):
    return np.random.default_rng(RNG_SEED + sum(map(ord, name)))


def _clip(a):
    return np.clip(a, 0, 255).astype(np.uint8)


def stones(name, base, spread=28, mortar=(20, 20, 40), rows=(7, 11), widths=(10, 20)):
    """Неровная каменная кладка: блоки разного оттенка, светлый верх-лево, тёмный низ-право."""
    r = _rng(name)
    img = np.zeros((64, 64, 3))
    img[:] = mortar
    y = 0
    while y < 64:
        h = int(r.integers(*rows))
        x = -int(r.integers(0, widths[1]))
        while x < 64:
            w = int(r.integers(*widths))
            shade = np.array(base) + r.normal(0, spread, 1)[0] * np.array([1, 1, 1]) * 0.6 + r.normal(0, spread / 3, 3)
            x0, x1, y0, y1 = max(0, x + 1), min(64, x + w - 1), y + 1, min(64, y + h - 1)
            if x1 > x0 and y1 > y0:
                img[y0:y1, x0:x1] = shade
                img[y0, x0:x1] = shade * 1.25
                img[y0:y1, x0] = shade * 1.15
                img[y1 - 1, x0:x1] = shade * 0.7
                img[y0:y1, x1 - 1] = shade * 0.78
                noise = r.normal(0, spread / 4, (y1 - y0, x1 - x0, 1))
                img[y0:y1, x0:x1] += noise
            x += w
        y += h
    return _clip(img)


def bricks(name, base, mortar=(150, 150, 140)):
    r = _rng(name)
    img = np.zeros((64, 64, 3))
    img[:] = mortar
    for row in range(8):
        off = 8 if row % 2 else 0
        for col in range(-1, 4):
            x0, y0 = col * 16 + off + 1, row * 8 + 1
            shade = np.array(base) + r.normal(0, 14, 3)
            xs, xe = max(0, x0), min(64, x0 + 15)
            if xe <= xs:
                continue
            img[y0:y0 + 6, xs:xe] = shade
            img[y0, xs:xe] = shade * 1.2
            img[y0 + 5, xs:xe] = shade * 0.75
    img += r.normal(0, 6, (64, 64, 1))
    return _clip(img)


def wood(name, base=(120, 70, 30)):
    r = _rng(name)
    img = np.zeros((64, 64, 3))
    for p in range(8):
        shade = np.array(base) * (0.85 + 0.3 * r.random())
        img[:, p * 8:p * 8 + 8] = shade
        for _ in range(6):  # волокна
            y = int(r.integers(0, 64))
            img[y:y + int(r.integers(1, 3)), p * 8 + 1:p * 8 + 7] *= 0.8
        img[:, p * 8] = shade * 0.5
        img[:, p * 8 + 1] = shade * 1.15
    img[0:2] *= 0.6
    img[31:33] *= 0.6
    return _clip(img)


def steel(name, base=(110, 120, 135), rivets=True):
    r = _rng(name)
    img = np.zeros((64, 64, 3))
    img[:] = base
    img += r.normal(0, 5, (64, 64, 1))
    for k in (0, 32):
        img[k:k + 1] *= 1.35
        img[k + 31:k + 32] *= 0.6
        img[:, k:k + 1] *= 1.3
        img[:, k + 31:k + 32] *= 0.65
    if rivets:
        for y in (4, 27, 36, 59):
            for x in (4, 27, 36, 59):
                img[y:y + 2, x:x + 2] = np.array(base) * 1.6
                img[y + 2, x:x + 2] = np.array(base) * 0.5
    return _clip(img)


def rack(name):
    """Серверная стойка: тёмные юниты и огоньки."""
    r = _rng(name)
    img = np.zeros((64, 64, 3))
    img[:] = (35, 38, 45)
    for y in range(2, 62, 6):
        img[y:y + 5, 4:60] = (55, 60, 70)
        img[y, 4:60] = (85, 90, 100)
        for x in range(8, 56, 6):
            if r.random() < 0.55:
                img[y + 2, x:x + 2] = [(40, 220, 90), (240, 200, 40), (230, 50, 40), (60, 140, 255)][int(r.integers(0, 4))]
        img[y + 1:y + 4, 50:56] = (20, 22, 26)
    img[:, 0:3] = (70, 74, 82)
    img[:, 61:64] = (70, 74, 82)
    return _clip(img)


def crate(name):
    img = wood(name, (150, 105, 55)).astype(float)
    img[0:4] *= 0.55; img[60:64] *= 0.55; img[:, 0:4] *= 0.55; img[:, 60:64] *= 0.55
    for i in range(56):  # диагональная планка
        img[4 + i, 4 + i:8 + i] = (110, 70, 35)
    return _clip(img)


def door(name, stripe=None):
    """Дверь: сине-стальная, с рёбрами и ручкой; у ключевых — цветная полоса."""
    img = np.zeros((64, 64, 3))
    img[:] = (70, 110, 120)
    for y in range(0, 64, 8):
        img[y] = (110, 160, 170)
        img[y + 7] = (40, 70, 80)
    img[:, 0:2] = (40, 60, 70)
    img[:, 62:64] = (40, 60, 70)
    img[28:36, 50:56] = (50, 50, 55)
    img[30:34, 52:54] = (200, 200, 190)
    if stripe:
        img[12:20, 6:58] = stripe
        img[12, 6:58] = np.array(stripe) * 1.3
        img[19, 6:58] = np.array(stripe) * 0.6
    img += _rng(name).normal(0, 4, (64, 64, 1))
    return _clip(img)


def jamb(name):
    img = np.zeros((64, 64, 3))
    img[:] = (95, 100, 110)
    img[:, 0:4] = (60, 64, 72)
    img[:, 60:64] = (60, 64, 72)
    for x in (12, 28, 44):
        img[:, x:x + 3] = (130, 136, 148)
        img[:, x + 3] = (50, 54, 60)
    img += _rng(name).normal(0, 4, (64, 64, 1))
    return _clip(img)


def elevator(name):
    """Выход: панели лифта, как в Wolfenstein."""
    img = np.zeros((64, 64, 3))
    img[:] = (150, 120, 60)
    for x in range(0, 64, 8):
        img[:, x] = (90, 70, 30)
        img[:, x + 1] = (200, 170, 100)
    img[26:38, 26:38] = (60, 60, 60)
    img[28:36, 28:36] = (40, 200, 60)
    img[30:34, 30:34] = (180, 255, 180)
    return _clip(img)


def banner(name, base):
    """Синяя стена со знаменем ХОЛОСа: снежинка дынекса на красном."""
    img = stones(name, base).astype(float)
    img[6:58, 18:46] = (170, 20, 25)
    img[6:58, 18] = (110, 10, 15); img[6:58, 45] = (110, 10, 15)
    img[6, 18:46] = (230, 200, 60); img[57, 18:46] = (230, 200, 60)
    cy, cx = 30, 31
    for d in range(-10, 11):
        img[cy + d, cx] = (240, 240, 250)
        img[cy, cx + d] = (240, 240, 250)
        if abs(d) <= 7:
            img[cy + d, cx + d] = (240, 240, 250)
            img[cy + d, cx - d] = (240, 240, 250)
    return _clip(img)


WALLS = {
    "WBLUE":  lambda n: stones(n, (20, 20, 175), spread=40, mortar=(0, 0, 60)),
    "WGRAY":  lambda n: stones(n, (120, 120, 120), mortar=(45, 45, 45)),
    "WMOSS":  lambda n: stones(n, (80, 110, 70), mortar=(30, 40, 25)),
    "WBLOOD": lambda n: stones(n, (120, 50, 45), mortar=(40, 10, 10)),
    "WPURP":  lambda n: stones(n, (100, 40, 120), mortar=(30, 10, 40)),
    "WRED":   lambda n: bricks(n, (140, 45, 35)),
    "WWOOD":  lambda n: wood(n),
    "WSTEEL": lambda n: steel(n),
    "WRACK":  lambda n: rack(n),
    "WCRATE": lambda n: crate(n),
    "WDOOR":  lambda n: door(n),
    "WDOORB": lambda n: door(n, (40, 60, 220)),
    "WDOORY": lambda n: door(n, (230, 200, 40)),
    "WDOORR": lambda n: door(n, (210, 30, 30)),
    "WJAMB":  lambda n: jamb(n),
    "WELEV":  lambda n: elevator(n),
    "WBANNER": lambda n: banner(n, (20, 20, 175)),
}

FLATS = {  # сплошные цвета
    "WFLR":   (112, 112, 112),
    "WFLRB":  (96, 80, 64),
    "WCEIL":  (56, 56, 56),
    "WCEILB": (40, 40, 70),
    "WGRASS": (60, 120, 40),
    "WWATER": (40, 70, 170),
    "WSLIME": (70, 190, 40),
    "WLAVA":  (230, 90, 20),
    "WWOODF": (130, 90, 50),
    "WREDF":  (90, 30, 25),
    "WEXITF": (200, 170, 60),
    "WSTEELF": (90, 100, 115),
}

SKIES = {  # (верх, низ)
    "RSKY1": ((10, 10, 40), (60, 60, 110)),
    "RSKY2": ((20, 30, 20), (90, 110, 80)),
    "RSKY3": ((40, 0, 0), (150, 40, 20)),
}


def _patch(pal, rgb):
    idx, _ = pal.quantize(Image.fromarray(rgb, "RGB"))
    h, w = idx.shape
    return encode_patch([[int(v) for v in row] for row in idx], w, h, 0, 0)


def _texture_entry(name, w, h, patch_index):
    return struct.pack("<8sIhhIh", name.encode(), 0, w, h, 0, 1) + struct.pack("<hhhhh", 0, 0, patch_index, 1, 0)


def build(wad, pal):
    # стены: патчи + PNAMES + TEXTURE1
    pnames = wad.get("PNAMES")
    n = struct.unpack_from("<i", pnames, 0)[0]
    names = [pnames[4 + 8 * i:12 + 8 * i] for i in range(n)]
    tex = wad.get("TEXTURE1")
    tn = struct.unpack_from("<i", tex, 0)[0]
    offs = list(struct.unpack_from("<%di" % tn, tex, 4))
    entries = []
    for i in range(tn):
        end = offs[i + 1] if i + 1 < tn else len(tex)
        entries.append(tex[offs[i]:end])
    pend = wad.find("P_END") if wad.find("P_END") >= 0 else wad.find("PP_END")
    for name, fn in WALLS.items():
        rgb = fn(name)
        big = np.asarray(Image.fromarray(rgb).resize((128, 128), Image.NEAREST))
        wad.lumps.insert(pend, [name, _patch(pal, big)])
        pend += 1
        names.append(name.encode().ljust(8, b"\0"))
        entries.append(_texture_entry(name, 128, 128, len(names) - 1))
    wad.set("PNAMES", struct.pack("<i", len(names)) + b"".join(names))
    head = 4 + 4 * len(entries)
    pos, offs = head, []
    for e in entries:
        offs.append(pos)
        pos += len(e)
    wad.set("TEXTURE1", struct.pack("<i", len(entries)) + struct.pack("<%di" % len(entries), *offs) + b"".join(entries))

    # полы
    fend = wad.find("F_END") if wad.find("F_END") >= 0 else wad.find("FF_END")
    for name, rgb in FLATS.items():
        img = np.zeros((64, 64, 3), np.uint8)
        img[:] = rgb
        idx, _ = pal.quantize(Image.fromarray(img, "RGB"))
        wad.lumps.insert(fend, [name, idx.tobytes()])
        fend += 1

    # небо: простой градиент полосами
    for name, (top, bot) in SKIES.items():
        if wad.get(name) is None:
            continue
        img = np.zeros((128, 256, 3))
        for y in range(128):
            t = (y // 8) / 15
            img[y] = np.array(top) * (1 - t) + np.array(bot) * t
        wad.set(name, _patch(pal, _clip(img)))
    print("wolf: стен", len(WALLS), "полов", len(FLATS))


def pixelate(img, factor=2):
    """Крупные пиксели для спрайтов: уменьшить и увеличить без сглаживания."""
    w, h = img.size
    small = img.resize((max(1, w // factor), max(1, h // factor)), Image.BOX)
    return small.resize((small.width * factor, small.height * factor), Image.NEAREST)
