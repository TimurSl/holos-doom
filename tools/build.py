#!/usr/bin/env python3
"""Сборка docs/holos.wad из Freedoom 2.

    python3 tools/build.py            # всё
Freedoom 2 ищется в $FREEDOOM2, затем в /nix/store, затем через `nix build`.
"""
import glob, os, re, subprocess, sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
from wad import Wad, palette, encode_patch, decode_patch
import font

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXAMPLES = os.path.join(ROOT, "examples")
OUT = os.path.join(ROOT, "docs", "holos.wad")


def freedoom2():
    p = os.environ.get("FREEDOOM2")
    if p and os.path.exists(p):
        return p
    found = glob.glob("/nix/store/*-freedoom-*/share/games/doom/freedoom2.wad")
    if found:
        return sorted(found)[-1]
    out = subprocess.check_output(["nix", "build", "--no-link", "--print-out-paths", "nixpkgs#freedoom"], text=True)
    return os.path.join(out.strip(), "share/games/doom/freedoom2.wad")


# ------------------------------------------------------------------ палитра
class Pal:
    def __init__(self, wad):
        self.rgb = np.array(palette(wad), dtype=np.int32)
        # 0 — чёрный; 247 и 255 в Doom не стоит использовать для прозрачных мест
        self.usable = np.array([i for i in range(256) if i not in (247, 255)])

    def quantize(self, img):
        """RGB(A) -> (индексы HxW, маска непрозрачности)."""
        a = np.asarray(img.convert("RGBA"), dtype=np.int32)
        rgb, alpha = a[..., :3], a[..., 3]
        flat = rgb.reshape(-1, 3)
        pal = self.rgb[self.usable]
        # взвешенное расстояние (глаз чувствительнее к зелёному)
        wts = np.array([3, 4, 2])
        best = np.empty(len(flat), dtype=np.int64)
        for i in range(0, len(flat), 4096):
            d = (((flat[i:i + 4096, None, :] - pal[None]) ** 2) * wts).sum(-1)
            best[i:i + 4096] = d.argmin(1)
        idx = self.usable[best].reshape(rgb.shape[:2]).astype(np.uint8)
        return idx, alpha >= 128


def raw_picture(idx):
    """Индексы HxW -> патч без прозрачности."""
    h, w = idx.shape
    return encode_patch([[int(v) for v in row] for row in idx], w, h, 0, 0)


def patch_from(idx, mask, left=0, top=0):
    h, w = idx.shape
    px = [[int(idx[y, x]) if mask[y, x] else None for x in range(w)] for y in range(h)]
    return encode_patch(px, w, h, left, top)


def paste_text(canvas, text, x, y, color="red", scale=2, center=False, **kw):
    px, w, h = font.big_text(text, color, scale, **kw)
    if center:
        x = x - w // 2
    for yy in range(h):
        for xx in range(w):
            v = px[yy][xx]
            if v is not None and 0 <= y + yy < canvas.shape[0] and 0 <= x + xx < canvas.shape[1]:
                canvas[y + yy, x + xx] = v
    return w, h


# ------------------------------------------------------------------ шрифты
def add_small_font(w):
    for code, ch in font.cp1251_glyphs().items():
        w.set("STCFN%03d" % code, font.small_glyph(ch))
    for code, ch in ((171, "«"), (187, "»")):
        w.set("STCFN%03d" % code, font.small_glyph(ch))


MENU = {
    # главное меню
    "M_NGAME": ("Новая игра", "red"), "M_OPTION": ("Настройки", "red"),
    "M_LOADG": ("Загрузить", "red"), "M_SAVEG": ("Сохранить", "red"),
    "M_RDTHIS": ("Справка", "red"), "M_QUITG": ("Выход", "red"),
    # новая игра
    "M_NEWG": ("Новая игра", "red"), "M_SKILL": ("Сложность:", "blue"),
    "M_EPISOD": ("Выберите эпизод:", "blue"),
    "M_JKILL": ("Я только из Ubuntu", "red"), "M_ROUGH": ("Читаю man-страницы", "red"),
    "M_HURT": ("Собираю ядро сам", "red"), "M_ULTRA": ("Gentoo с -O3", "red"),
    "M_NMARE": ("LFS без интернета", "red"),
    # настройки
    "M_OPTTTL": ("Настройки", "red"), "M_ENDGAM": ("Конец игры", "red"),
    "M_MESSG": ("Логи:", "red"), "M_MSGON": ("вкл", "red"), "M_MSGOFF": ("выкл", "red"),
    "M_DETAIL": ("Детализация:", "red"), "M_GDHIGH": ("выс", "red"), "M_GDLOW": ("низ", "red"),
    "M_SCRNSZ": ("Размер экрана", "red"), "M_MSENS": ("Мышь", "red"),
    "M_SVOL": ("Громкость", "red"), "M_SFXVOL": ("Эффекты", "red"), "M_MUSVOL": ("Музыка", "red"),
    "M_SGTTL": ("Сохранение", "red"), "M_LGTTL": ("Загрузка", "red"),
    "M_PAUSE": ("Пауза", "red"),
    # межуровневый экран
    "WIF": ("пройден", "red"), "WIENTER": ("далее:", "red"),
    "WIOSTK": ("убито", "red"), "WIOSTI": ("предметы", "red"),
    "WIOSTS": ("тайники", "red"), "WISCRT2": ("тайники", "red"),
    "WITIME": ("время", "red"), "WIPAR": ("цель", "red"), "WISUCKS": ("вечность", "red"),
    "WIMSTT": ("всего", "red"), "WIKILRS": ("убил", "red"), "WIVCTMS": ("жертвы", "red"),
    "WIFRGS": ("фраги", "red"), "WIMSTAR": ("вы", "red"),
}

LOGO_SCALE, LOGO_Y = 5, 4

from lore import LEVEL_NAMES as LEVELS, CREDITS, START_SCREEN


def add_menu(w):
    for lump, (text, color) in MENU.items():
        width = font.text_width(text)
        assert width < 300, (lump, width)
        w.set(lump, font.big_patch(text, color))
    for i, name in enumerate(LEVELS):
        w.set("CWILV%02d" % i, font.big_patch(name, "gray"))
    # логотип над главным меню: рисуется в (94, 2), центрируем по 160
    px, pw, ph = font.big_text("ХОЛОС", "red", LOGO_SCALE)
    w.set("M_DOOM", encode_patch(px, pw, ph, 94 - (160 - pw // 2), 2 - LOGO_Y))


# ------------------------------------------------------- подписи статус-бара
def relabel(data, labels, rows=(24, 29)):
    """labels: [(x0, x1, текст)] — стирает светлые буквы с тенью в строках rows
    на отрезке x0..x1 и пишет новый текст по центру."""
    px, w, h, l, t = decode_patch(data)
    y0, y1 = rows
    for a, b, text in labels:
        for y in range(y0, y1 + 1):
            for x in range(a, b + 2):
                v = px[y][x]
                if v is not None and (v <= 102 or v == 5):
                    px[y][x] = 107 if (x + y) % 3 else 108
        widths = [len(font.mask(ch)[0][0]) for ch in text]
        tw = sum(widths) + len(text) - 1
        x = (a + b) // 2 - tw // 2
        for ch, cw in zip(text, widths):
            body = font.mask(ch)[0]
            for r, row in enumerate(body):
                for c, v in enumerate(row):
                    if v == "#":
                        px[y0 + r][x + c] = [96, 97, 98, 99, 100][r]
                        if y0 + r + 1 <= y1 + 1 and (r + 1 >= 5 or body[r + 1][c] != "#"):
                            px[y0 + r + 1][x + c + (1 if c + 1 < cw and row[c + 1] != "#" else 0)] = 5
            x += cw + 1
    return encode_patch(px, w, h, l, t)


def wolf_blue(data):
    """Серый статус-бар -> синий, как HUD Wolfenstein 3D."""
    px, w, h, l, t = decode_patch(data)
    blues = [200, 200, 201, 202, 203, 204, 205, 206, 207, 240, 241, 242, 243, 244, 245, 246]
    for row in px:
        for x, v in enumerate(row):
            if v is not None and 101 <= v <= 111:   # фон; светлые буквы и кант остаются
                row[x] = blues[min(15, 4 + (v - 101))]
            elif v is not None and v in (3, 4, 5, 6, 7):
                row[x] = 247 if False else 0
    return encode_patch(px, w, h, l, t)


# ------------------------------------------------------------ экраны
def load_example(name):
    im = Image.open(os.path.join(EXAMPLES, name))
    im.load()
    return im.convert("RGBA")


def title_screen(pal):
    W, H = 320, 200
    # фон: синяя каменная кладка, как в Wolfenstein, с тёмной виньеткой
    import wolf
    tile = wolf.WALLS["WBLUE"]("WBLUE").astype(float)
    bg = np.tile(tile, (4, 5, 1))[:H, :W]
    y, x = np.mgrid[0:H, 0:W]
    r = np.hypot((x - 160) / 170, (y - 70) / 120)
    bg *= np.clip(0.75 - 0.45 * r, 0.2, 1)[..., None]
    img = Image.fromarray(bg.astype(np.uint8), "RGB").convert("RGBA")
    faces = ["linux.jpg", "redhat.png", "windowschan.webp", "poctikk.png", "bearbo1.jpg",
             "archevod.jpg", "mahito.webp", "kiwi.webp", "femme.png", "diablofat.webp"]
    faces = [f for f in faces if os.path.exists(os.path.join(EXAMPLES, f))]
    if faces:
        cw = W // len(faces)
        for i, f in enumerate(faces):
            im = load_example(f)
            s = max(cw / im.width, 52 / im.height)
            im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
            left = (im.width - cw) // 2
            im = im.crop((left, 0, left + cw, 52))
            im = Image.blend(im, Image.new("RGBA", im.size, (90, 0, 0, 255)), 0.35)
            img.alpha_composite(im, (i * cw, H - 52))
    idx, _ = pal.quantize(img)
    # логотип совпадает с M_DOOM, чтобы меню ложилось поверх без двоения
    paste_text(idx, "ХОЛОС", 160, LOGO_Y, "red", LOGO_SCALE, center=True)
    paste_text(idx, "ПАНИКА ЯДРА", 160, 46, "gold", 2, center=True)
    return raw_picture(idx)


def credit_screen(wad, pal):
    # фон — затемнённая плоская текстура Freedoom
    flat = np.frombuffer(wad.get("RROCK17") or wad.get("FLAT5_4"), dtype=np.uint8).reshape(64, 64)
    idx = np.tile(flat, (4, 5))[:200, :320].copy()
    rgb = pal.rgb[idx] * 0.25
    idx, _ = pal.quantize(Image.fromarray(rgb.astype(np.uint8), "RGB"))
    paste_text(idx, "ХОЛОС: ПАНИКА ЯДРА", 160, 10, "red", 2, center=True)
    lines = CREDITS
    y = 40
    for text, color in lines:
        if text:
            paste_text(idx, text, 160, y, color, 1, center=True, shadow=False)
        y += 12
    return raw_picture(idx)


def chunky_sprites(wad, ours):
    """Остальные спрайты Freedoom (оружие, предметы, снаряды) — крупными пикселями."""
    s, e = wad.find("S_START"), wad.find("S_END")
    n = 0
    for i in range(s + 1, e):
        name, data = wad.lumps[i]
        if name[:4] in ours or len(data) < 8:
            continue
        px, w, h, l, t = decode_patch(data)
        # блоки 2x2 привязаны к точке опоры спрайта, чтобы кадры не дрожали
        ox, oy = l % 2, t % 2
        out = [[px[min(h - 1, ((y + oy) // 2) * 2 - oy)][min(w - 1, max(0, ((x + ox) // 2) * 2 - ox))]
                if ((y + oy) // 2) * 2 - oy >= 0 else px[y][x] for x in range(w)] for y in range(h)]
        wad.lumps[i][1] = encode_patch(out, w, h, l, t)
        n += 1
    print("пиксельные спрайты Freedoom:", n)


def update_start_screen():
    """Предыстория из tools/lore.py -> стартовый экран docs/index.html."""
    import html
    p = os.path.join(ROOT, "docs", "index.html")
    page = open(p, encoding="utf-8").read()
    new = re.sub(r"(<!--LORE-->).*?(<!--/LORE-->)",
                 lambda m: m.group(1) + html.escape(START_SCREEN) + m.group(2), page, flags=re.S)
    if new != page:
        open(p, "w", encoding="utf-8").write(new)


# ------------------------------------------------------------------ сборка
def main():
    src = freedoom2()
    print("основа:", src)
    w = Wad.load(src)
    pal = Pal(w)
    w.remove(lambda n: n in ("DEHACKED", "FREEDOOM", "DEMO1", "DEMO2", "DEMO3", "DEMO4"))
    add_small_font(w)
    add_menu(w)
    w.set("STBAR", relabel(w.get("STBAR"), [(8, 37, "ПАТР"), (51, 93, "ЖИЗНЬ"),
                                                (108, 140, "ФРАГИ"), (186, 223, "БРОНЯ")]))
    w.set("STARMS", relabel(w.get("STARMS"), [(6, 33, "ОРУЖ")]))
    for name in ("STBAR", "STARMS"):
        w.set(name, wolf_blue(w.get(name)))
    w.set("TITLEPIC", title_screen(pal))
    w.set("CREDIT", credit_screen(w, pal))
    import wolf, samopal, sounds
    wolf.build(w, pal)
    samopal.build(w, pal)
    sounds.build(w)
    import sprites
    sprites.build(w, pal)
    chunky_sprites(w, ours=set(sprites.CHARS) | {"PISG", "PISF", "PLSS", "PLSE", "CLIP", "AMMO", "TLP2"})
    try:
        import maps
        maps.build(w)
    except ImportError:
        pass
    update_start_screen()
    w.save(OUT)
    print("готово:", OUT, os.path.getsize(OUT) // 1024, "КБ")
    import stamp
    stamp.stamp()


if __name__ == "__main__":
    main()
