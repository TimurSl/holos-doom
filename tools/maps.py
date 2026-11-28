"""Карты ХОЛОСа из ASCII-схем (tools/levels.py) -> MAP01..MAP13 с узлами zdbsp.

Клетка схемы — 64x64 единицы. Связные области одного символа сектора
становятся секторами, на границах ставятся стены и двусторонние линии
(соседние отрезки сливаются). Буквы предметов и монстров ставят вещь в центр
клетки, а сектор под ней берётся у соседей.

Сектора (базовые, карта может переопределить или добавить свои):
  #  пустота (стена)          .  пол              ,  тёмный пол
  :  улица (небо)             ~  кислота -16      ^  лава -16
  _  яма -32                  =  помост +48       0-9  ступени (16 на ступень)
  D  дверь   B Y R  двери с синим/жёлтым/красным ключом
  E  выход   S  секретный выход   $  тайник   W  окно   %  мигающий свет
  L  стена, которая опускается после смерти босса (тег 666)
Вещи:
  @ старт игрока
  z Пингвин(зомби)  g Красная Шляпа(сержант)  c Виндоус-тян(пулемётчик)
  i Ростик(имп)     d Бёрбо(демон)  p Бёрбо-невидимка(спектр)  l Хелег(душа)
  h Арчевод(како)   n Ладни(рыцарь) o Махито(барон)  v Никита Ярош(ревенант)
  m Киви(манкубус)  a Мево(арахнотрон) e Кокоа(элементаль) q Фемме(архвиль)
  X ДиаблоФат(кибердемон)  Z СИСТЕМД(паук)  w Момер(эсэсовец)  M Мелви
  b y r ключи   + аптечка  * стимулятор  ' бонус здоровья  A броня  U мегаброня
  ` бонус брони  O сфера души  H мегасфера  I неуязвимость  k рюкзак  V берсерк
  s дробовик  u двустволка  C пулемёт  K ракетомёт  P плазмаган  G BFG  x бензопила
  f обойма  F ящик патронов  t патроны дроби  T ящик дроби  j ракета  J ящик ракет
  Q батарея  N блок батарей
  & бочка  ! факел  | техно-колонна  ? лампа  " жёсткий диск с роликом
"""
import glob, math, os, shutil, struct, subprocess, sys, tempfile
from collections import deque

sys.path.insert(0, os.path.dirname(__file__))
from wad import Wad

CELL = 128    # клетка схемы: как в Wolfenstein, высота стены равна ширине клетки
SUB = 8       # клетка делится на 8x8 частей — для тонких дверей в проёмах

BASE = {
    ".": dict(floor=0, ceil=128, ff="WFLR", cf="WCEIL", light=255, wall="WGRAY"),
    ",": dict(floor=0, ceil=128, ff="WFLRB", cf="WCEIL", light=255, wall="WWOOD"),
    ":": dict(floor=0, ceil=256, ff="WFLR", cf="F_SKY1", light=255, wall="WGRAY"),
    "~": dict(floor=-16, ceil=128, ff="WSLIME", cf="WCEIL", light=255, wall="WSTEEL", special=5),
    "^": dict(floor=-16, ceil=160, ff="WLAVA", cf="WCEIL", light=255, wall="WBLOOD", special=16),
    "_": dict(floor=-32, ceil=128, ff="WFLR", cf="WCEIL", light=255, wall="WGRAY"),
    "=": dict(floor=48, ceil=176, ff="WSTEELF", cf="WCEIL", light=255, wall="WSTEEL"),
    "D": dict(door=1, face="WDOOR", track="WJAMB"),
    "B": dict(door=26, face="WDOORB", track="WJAMB", key="b"),
    "Y": dict(door=27, face="WDOORY", track="WJAMB", key="y"),
    "R": dict(door=28, face="WDOORR", track="WJAMB", key="r"),
    "E": dict(floor=0, ceil=128, ff="WEXITF", cf="WCEIL", light=255, wall="WELEV", exit=52),
    "S": dict(floor=0, ceil=128, ff="WEXITF", cf="WCEIL", light=255, wall="WELEV", exit=124),
    "$": dict(floor=0, ceil=128, ff="WFLR", cf="WCEIL", light=255, wall="WGRAY", special=9),
    "W": dict(floor=40, ceil=96, ff="WSTEELF", cf="WSTEELF", light=255, wall="WSTEEL"),
    "%": dict(floor=0, ceil=128, ff="WFLR", cf="WCEIL", light=255, wall="WRACK", special=1),
    "L": dict(floor=128, ceil=256, ff="WSTEELF", cf="F_SKY1", light=255, wall="WSTEEL", tag=666),
}
for n in range(10):
    BASE[str(n)] = dict(floor=16 * n, ceil=16 * n + 128, ff="WFLR", cf="WCEIL", light=255, wall="WGRAY", stair=True)

THINGS = {
    "@": 1,
    "z": 3004, "g": 9, "c": 65, "i": 3001, "d": 3002, "p": 58, "l": 3006, "h": 3005,
    "n": 69, "o": 3003, "v": 66, "m": 67, "a": 68, "e": 71, "q": 64, "X": 16, "Z": 7,
    "w": 84, "M": 41,
    "b": 5, "y": 6, "r": 13, "+": 2012, "*": 2011, "'": 2014, "A": 2018, "U": 2019,
    "`": 2015, "O": 2013, "H": 83, "I": 2022, "k": 8, "V": 2023,
    "s": 2001, "u": 82, "C": 2002, "K": 2003, "P": 2004, "G": 2006, "x": 2005,
    "f": 2007, "F": 2048, "t": 2008, "T": 2049, "j": 2010, "J": 2046, "Q": 2047, "N": 17,
    "&": 2035, "!": 46, "|": 48, "?": 2028, '"': 86,
}
MONSTERS = set("zgcidplhnovmaeqXZw")
# (радиус, рост) монстров из info.c
SIZES = {"z": (20, 56), "g": (20, 56), "c": (20, 56), "i": (20, 56), "d": (30, 56), "p": (30, 56),
         "l": (16, 56), "h": (31, 56), "n": (24, 64), "o": (24, 64), "v": (20, 56), "m": (48, 64),
         "a": (64, 64), "e": (31, 56), "q": (20, 56), "X": (40, 110), "Z": (128, 100), "w": (20, 56)}
KEYS = {"b", "y", "r"}


# Старые имена текстур Doom в схемах -> стены и полы в духе Wolfenstein (tools/wolf.py)
WOLFMAP = {
    "STARTAN3": "WGRAY", "BROWN96": "WWOOD", "BROWN1": "WWOOD", "BROWNGRN": "WMOSS",
    "COMPTALL": "WRACK", "COMPSPAN": "WRACK", "CRATE1": "WCRATE", "CRATE2": "WCRATE",
    "STONE2": "WGRAY", "WOOD1": "WWOOD", "WOOD5": "WWOOD", "ROCK4": "WMOSS", "ROCK2": "WGRAY",
    "MARBLE1": "WBLUE", "MARBLE2": "WBLUE", "GSTONE1": "WGRAY", "SKIN2": "WRED",
    "ASHWALL2": "WBLOOD", "METAL2": "WSTEEL", "SILVER3": "WRACK", "SPACEW3": "WSTEEL",
    "ZZWOLF1": "WBLUE", "ZZWOLF9": "WWOOD", "SUPPORT3": "WSTEEL", "METAL": "WSTEEL",
    "EXITDOOR": "WELEV", "DOOR3": "WDOOR", "DOORTRAK": "WJAMB", "DOORBLU": "WDOORB",
    "DOORYEL": "WDOORY", "DOORRED": "WDOORR",
    "FLOOR4_8": "WFLR", "CEIL3_5": "WCEIL", "FLOOR0_1": "WFLRB", "CEIL5_1": "WCEIL",
    "RROCK19": "WFLR", "NUKAGE1": "WSLIME", "LAVA1": "WLAVA", "FLOOR6_1": "WREDF",
    "FLOOR7_1": "WFLR", "FLAT5_4": "WSTEELF", "GATE3": "WEXITF", "GATE1": "WEXITF",
    "TLITE6_5": "WCEIL", "TLITE6_4": "WFLR", "FLOOR5_1": "WFLR", "CRATOP1": "WWOODF",
    "CEIL1_1": "WCEIL", "GRASS1": "WGRASS", "GRASS2": "WGRASS", "FWATER1": "WWATER",
    "RROCK17": "WFLR", "RROCK03": "WREDF", "RROCK05": "WREDF", "RROCK09": "WREDF",
    "FLAT22": "WSTEELF", "FLOOR1_6": "WFLR", "CEIL4_1": "WCEILB", "FLAT14": "WSTEELF",
    "FLAT2": "WFLR", "FLAT20": "WSTEELF",
}


def sector_def(level, ch):
    d = dict(BASE.get(ch, {}))
    theme = level.get("theme", {})
    # тема: подменяет стены/полы базовых символов
    for k, v in theme.get(ch, {}).items():
        d[k] = v
    for k, v in level.get("sectors", {}).get(ch, {}).items():
        d[k] = v
    for k in ("wall", "face", "track", "lower", "ff", "cf"):
        if k in d:
            d[k] = WOLFMAP.get(d[k], d[k])
    d["light"] = 255
    return d


# ----------------------------------------------------------- разбор схемы
def parse(level):
    rows = level["map"].strip("\n").split("\n")
    W = max(len(r) for r in rows)
    grid = [list(r.ljust(W, "#")) for r in rows]
    H = len(grid)
    things = []
    sect = [[None] * W for _ in range(H)]
    for y in range(H):
        for x in range(W):
            ch = grid[y][x]
            if ch in THINGS and not (ch in level.get("sectors", {})):
                things.append((ch, x, y))
            elif ch != "#" and ch != " ":
                if not sector_def(level, ch):
                    raise SystemExit("%s: неизвестный символ %r в (%d,%d)" % (level["name"], ch, x, y))
                sect[y][x] = ch
    # сектор под вещью — от соседей (повторяем, пока всё не заполнится)
    pending = [(x, y) for _, x, y in things]
    for _ in range(50):
        rest = []
        for x, y in pending:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and sect[ny][nx] and not sector_def(level, sect[ny][nx]).get("door") \
                        and sect[ny][nx] not in "ESWL":
                    sect[y][x] = sect[ny][nx]
                    break
            else:
                rest.append((x, y))
        pending = rest
        if not pending:
            break
    for x, y in pending:
        sect[y][x] = "."
    return sect, things, W, H


def regions(sect, W, H):
    reg = [[-1] * W for _ in range(H)]
    chars = []
    for y in range(H):
        for x in range(W):
            if sect[y][x] and reg[y][x] < 0:
                n = len(chars)
                chars.append(sect[y][x])
                q = deque([(x, y)])
                reg[y][x] = n
                while q:
                    cx, cy = q.popleft()
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < W and 0 <= ny < H and reg[ny][nx] < 0 and sect[ny][nx] == sect[y][x]:
                            reg[ny][nx] = n
                            q.append((nx, ny))
    return reg, chars


# --------------------------------------------------------------- геометрия
def refine(level, sect, W, H):
    """Клетки -> мелкая сетка SUBxSUB. Дверь — тонкая плита посередине проёма,
    остальная часть проёма — пол соседних комнат со стенами-косяками."""
    F = SUB
    fine = [[None] * (W * F) for _ in range(H * F)]
    jamb = [[False] * (W * F) for _ in range(H * F)]
    isdoor = lambda ch: bool(ch) and bool(sector_def(level, ch).get("door"))
    for y in range(H):
        for x in range(W):
            if sect[y][x] and not isdoor(sect[y][x]):
                for yy in range(y * F, y * F + F):
                    fine[yy][x * F:x * F + F] = [sect[y][x]] * F
    seen = set()
    for y in range(H):
        for x in range(W):
            if (x, y) in seen or not isdoor(sect[y][x]):
                continue
            ch = sect[y][x]
            comp, q = [], [(x, y)]
            seen.add((x, y))
            while q:
                cx, cy = q.pop()
                comp.append((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = cx + dx, cy + dy
                    if 0 <= nx < W and 0 <= ny < H and (nx, ny) not in seen and sect[ny][nx] == ch:
                        seen.add((nx, ny))
                        q.append((nx, ny))
            cs = set(comp)
            def room(nx, ny):
                if 0 <= nx < W and 0 <= ny < H and sect[ny][nx] and (nx, ny) not in cs and not isdoor(sect[ny][nx]):
                    return sect[ny][nx]
                return None
            horiz = any(room(cx - 1, cy) or room(cx + 1, cy) for cx, cy in comp)
            lines = {}
            for cx, cy in comp:
                lines.setdefault(cy if horiz else cx, []).append(cx if horiz else cy)
            for k, alongs in lines.items():
                a0, a1 = min(alongs), max(alongs)
                if horiz:
                    lo, hi = room(a0 - 1, k), room(a1 + 1, k)
                else:
                    lo, hi = room(k, a0 - 1), room(k, a1 + 1)
                lo, hi = lo or hi or ".", hi or lo or "."
                L = (a1 - a0 + 1) * F
                s0, s1 = L // 2 - 1, L // 2
                for i in range(L):
                    c = lo if i < s0 else ch if i <= s1 else hi
                    for j in range(F):
                        if horiz:
                            fx, fy = a0 * F + i, k * F + j
                        else:
                            fx, fy = k * F + j, a0 * F + i
                        fine[fy][fx] = c
                        jamb[fy][fx] = c != ch
    return fine, jamb, W * F, H * F


def compile_level(level):
    sect, things, CW, CH = parse(level)
    fine, jamb, W, H = refine(level, sect, CW, CH)
    reg, chars = regions(fine, W, H)
    defs = [sector_def(level, c) for c in chars]
    U = CELL // SUB

    # двери: пол и потолок по соседям
    for i, d in enumerate(defs):
        if d.get("door"):
            nb = set()
            for y in range(H):
                for x in range(W):
                    if reg[y][x] == i:
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = x + dx, y + dy
                            if 0 <= nx < W and 0 <= ny < H and reg[ny][nx] >= 0 and reg[ny][nx] != i:
                                nb.add(reg[ny][nx])
            floors = [defs[j]["floor"] for j in nb if not defs[j].get("door")] or [0]
            near = [defs[j] for j in nb if not defs[j].get("door")]
            d["floor"] = d["ceil"] = min(floors)
            d.setdefault("ff", near[0]["ff"] if near else "FLAT20")
            d.setdefault("cf", "FLAT20")
            d.setdefault("light", max([n["light"] for n in near] or [160]))
            d["wall"] = d["track"]

    # единичные рёбра: (x1,y1,x2,y2, front_reg, back_reg) в клетках; front — справа
    edges = []
    def cell(x, y):
        return reg[y][x] if 0 <= x < W and 0 <= y < H else -1
    def jm(x, y, other):
        # одностороннее ребро клетки проёма -> косяк
        return other < 0 and 0 <= x < W and 0 <= y < H and jamb[y][x]
    for y in range(H + 1):
        for x in range(W):
            a, b = cell(x, y - 1), cell(x, y)  # сверху и снизу от горизонтали y
            if a == b:
                continue
            # точка (x, y) в мелких клетках -> мир (x*U, -y*U)
            if b >= 0 and (a < 0 or front_pref(defs, b, a)):
                edges.append(((x, y), (x + 1, y), b, a, jm(x, y, a)))      # +x, справа — низ
            else:
                edges.append(((x + 1, y), (x, y), a, b, jm(x, y - 1, b)))  # -x, справа — верх
    for x in range(W + 1):
        for y in range(H):
            a, b = cell(x - 1, y), cell(x, y)  # слева и справа от вертикали x
            if a == b:
                continue
            if a >= 0 and (b < 0 or front_pref(defs, a, b)):
                edges.append(((x, y), (x, y + 1), a, b, jm(x - 1, y, b)))  # справа — левая клетка
            else:
                edges.append(((x, y + 1), (x, y), b, a, jm(x, y, a)))

    # степень вершин — чтобы не сливать через T-образные стыки
    deg = {}
    for e in edges:
        deg[e[0]] = deg.get(e[0], 0) + 1
        deg[e[1]] = deg.get(e[1], 0) + 1
    start, end = {}, {}
    for e in edges:
        start.setdefault((e[0], e[2], e[3], e[4]), []).append(e)
        end.setdefault((e[1], e[2], e[3], e[4]), []).append(e)

    def direction(e):
        return (e[1][0] - e[0][0], e[1][1] - e[0][1])

    def has_prev(e):
        if deg.get(e[0], 0) != 2:
            return False
        return any(direction(n) == direction(e) for n in end.get((e[0], e[2], e[3], e[4]), []))

    lines = []
    for e in edges:
        if has_prev(e):
            continue
        p1, p2, f, b, j = e
        dvec = direction(e)
        while deg.get(p2, 0) == 2:
            nxt = [n for n in start.get((p2, f, b, j), []) if direction(n) == dvec]
            if not nxt:
                break
            p2 = nxt[0][1]
        lines.append((p1, p2, f, b, j))

    # вершины
    vidx = {}
    verts = []
    def v(p):
        if p not in vidx:
            vidx[p] = len(verts)
            verts.append((p[0] * U, -p[1] * U))
        return vidx[p]

    sides = []
    def side(tex_up, tex_low, tex_mid, sec, xoff=0):
        sides.append((xoff, 0, tex_up, tex_low, tex_mid, sec))
        return len(sides) - 1

    linedefs = []
    for p1, p2, f, b, j in lines:
        fd = defs[f]
        flags, special, tag = 0, 0, 0
        if b < 0:
            tex = level.get("jamb", "WJAMB") if j else fd["wall"]
            if fd.get("door") or j:
                flags |= 16  # косяки и направляющие двери
            s1 = side("-", "-", tex, f)
            linedefs.append((v(p1), v(p2), flags | 1, 0, 0, s1, 0xFFFF))
            continue
        bd = defs[b]
        flags |= 4
        up_f = low_f = up_b = low_b = "-"
        if bd["floor"] > fd["floor"]:
            low_f = fd.get("lower", fd["wall"])
        if fd["floor"] > bd["floor"]:
            low_b = bd.get("lower", bd["wall"])
        sky = fd.get("cf") == "F_SKY1" and bd.get("cf") == "F_SKY1"
        if bd["ceil"] < fd["ceil"] and not sky:
            up_f = fd["wall"]
        if fd["ceil"] < bd["ceil"] and not sky:
            up_b = bd["wall"]
        if bd.get("door"):
            up_f = bd["face"]
            special = bd["door"]
        elif fd.get("door"):
            up_b = fd["face"]
            special = fd["door"]
        if bd.get("exit") or fd.get("exit"):
            special = (bd.get("exit") or fd.get("exit"))
        if fd.get("stair") or bd.get("stair"):
            flags |= 16 if not (bd.get("door") or fd.get("door")) else 0
        s1 = side(up_f, low_f, "-", f)
        s2 = side(up_b, low_b, "-", b)
        linedefs.append((v(p1), v(p2), flags, special, tag, s1, s2))

    sectors = []
    for d in defs:
        sectors.append((d["floor"], d["ceil"], d["ff"], d["cf"], d.get("light", 160),
                        d.get("special", 0), d.get("tag", 0)))

    # вещи
    tl = []
    start = next(((x, y) for ch, x, y in things if ch == "@"), (0, 0))
    for ch, x, y in things:
        t = THINGS[ch]
        px, py = x * CELL + CELL // 2, -(y * CELL + CELL // 2)
        if ch == "@":
            ang = level.get("angle", 90)
        else:
            sx, sy = start[0] * CELL + CELL // 2, -(start[1] * CELL + CELL // 2)
            ang = int(round(math.degrees(math.atan2(sy - py, sx - px)) / 45.0)) * 45 % 360
        flags = 7
        if ch in level.get("hard", ""):
            flags = 4
        tl.append((px, py, ang, t, flags))

    lumps = {
        "THINGS": b"".join(struct.pack("<hhhhh", *t) for t in tl),
        "LINEDEFS": b"".join(struct.pack("<HHhhhHH", *l) for l in linedefs),
        "SIDEDEFS": b"".join(struct.pack("<hh8s8s8sh", s[0], s[1], s[2].encode(), s[3].encode(),
                                         s[4].encode(), s[5]) for s in sides),
        "VERTEXES": b"".join(struct.pack("<hh", *p) for p in verts),
        "SECTORS": b"".join(struct.pack("<hh8s8shhh", s[0], s[1], s[2].encode(), s[3].encode(),
                                        s[4], s[5], s[6]) for s in sectors),
    }
    stats = dict(lines=len(linedefs), sectors=len(sectors), things=len(tl),
                 monsters=sum(1 for ch, _, _ in things if ch in MONSTERS))
    return lumps, stats, (sect, things, CW, CH, level)


def front_pref(defs, a, b):
    """Какая сторона двусторонней линии будет лицевой: комната перед дверью."""
    if defs[b].get("door") and not defs[a].get("door"):
        return True
    if defs[a].get("door") and not defs[b].get("door"):
        return False
    return a < b


# ------------------------------------------------------------- проверка
def validate(level, parsed):
    """Можно ли дойти от старта до выхода, собирая ключи. Возвращает список проблем."""
    sect, things, W, H, _ = parsed
    problems = []
    tmap = {(x, y): ch for ch, x, y in things}
    start = [(x, y) for ch, x, y in things if ch == "@"]
    if len(start) != 1:
        return ["стартов: %d" % len(start)]
    boss = level.get("boss_open", False)
    def d(ch):
        return sector_def(level, ch)
    # двери: проход только поперёк, с пустотой по бокам
    for y in range(H):
        for x in range(W):
            ch = sect[y][x]
            if ch and d(ch).get("door"):
                horiz = all(0 <= x + k < W and sect[y][x + k] and not d(sect[y][x + k]).get("door") or
                            (0 <= x + k < W and sect[y][x + k] == ch) for k in (-1, 1))
                vert = all(0 <= y + k < H and sect[y + k][x] and not d(sect[y + k][x]).get("door") or
                           (0 <= y + k < H and sect[y + k][x] == ch) for k in (-1, 1))
                if not (horiz or vert):
                    problems.append("дверь (%d,%d) не между двумя проходами" % (x, y))
    keys = set()
    reached = set()
    for _ in range(6):
        seen = {start[0]}
        q = deque([start[0]])
        while q:
            x, y = q.popleft()
            fx = d(sect[y][x])
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if not (0 <= nx < W and 0 <= ny < H) or (nx, ny) in seen:
                    continue
                ch = sect[ny][nx]
                if not ch:
                    continue
                nd = d(ch)
                if nd.get("door"):
                    if nd.get("key") and nd["key"] not in keys:
                        continue
                    nfloor = fx.get("floor", 0)
                else:
                    if ch == "L" and not boss:
                        continue
                    nfloor = nd["floor"] if ch != "L" else fx.get("floor", 0)
                    if nfloor - fx.get("floor", 0) > 24 and not fx.get("door"):
                        continue
                    if nd["ceil"] - nfloor < 56:
                        continue
                seen.add((nx, ny))
                q.append((nx, ny))
        reached = seen
        got = {tmap[p] for p in seen if tmap.get(p) in KEYS}
        if got <= keys:
            break
        keys |= got
    exits = [(x, y) for y in range(H) for x in range(W) if sect[y][x] == "E"]
    if exits and not any(p in reached for p in exits):
        problems.append("выход недостижим (ключи: %s)" % "".join(sorted(keys)))
    if not exits and not level.get("boss_exit"):
        problems.append("нет выхода")
    sec = [(x, y) for y in range(H) for x in range(W) if sect[y][x] == "S"]
    if sec and not any(p in reached for p in sec):
        problems.append("секретный выход недостижим")
    lost = [(ch, x, y) for ch, x, y in things if (x, y) not in reached and ch in KEYS]
    if lost:
        problems.append("недостижимые ключи: %s" % lost)
    # монстр должен помещаться: радиус и рост против соседних клеток
    for ch, x, y in things:
        if ch not in SIZES:
            continue
        r, height = SIZES[ch]
        k = (r - CELL // 2 + CELL - 1) // CELL if r > CELL // 2 else 0
        here = d(sect[y][x])
        for yy in range(y - k, y + k + 1):
            for xx in range(x - k, x + k + 1):
                ch2 = sect[yy][xx] if 0 <= xx < W and 0 <= yy < H else None
                nd = d(ch2) if ch2 else None
                if not nd or nd.get("door") or abs(nd["floor"] - here["floor"]) > 24 \
                        or nd["ceil"] - max(nd["floor"], here["floor"]) < height:
                    problems.append("%s в (%d,%d) не помещается (клетка %d,%d)" % (ch, x, y, xx, yy))
                    break
            else:
                continue
            break
    unreached = [(ch, x, y) for ch, x, y in things if (x, y) not in reached and ch in MONSTERS]
    if len(unreached) > 0 and not level.get("allow_unreached"):
        problems.append("недостижимые монстры: %d, напр. %s" % (len(unreached), unreached[:3]))
    return problems


# ----------------------------------------------------------------- сборка
def zdbsp():
    p = shutil.which("zdbsp")
    if p:
        return [p]
    found = glob.glob("/nix/store/*-zdbsp-*/bin/zdbsp")
    if found:
        return [sorted(found)[-1]]
    return ["nix", "shell", "nixpkgs#zdbsp", "-c", "zdbsp"]


MAP_LUMPS = ["THINGS", "LINEDEFS", "SIDEDEFS", "VERTEXES", "SEGS", "SSECTORS",
             "NODES", "SECTORS", "REJECT", "BLOCKMAP"]


def build(wad, only=None):
    from levels import LEVELS
    tmp = Wad(b"PWAD")
    report = []
    bad = False
    for num, level in enumerate(LEVELS, 1):
        name = "MAP%02d" % num
        if only and name not in only:
            continue
        lumps, stats, parsed = compile_level(level)
        probs = validate(level, parsed)
        report.append("%s %-20s линий %4d секторов %3d вещей %3d монстров %3d %s" % (
            name, level["name"], stats["lines"], stats["sectors"], stats["things"], stats["monsters"],
            ("ПРОБЛЕМЫ: " + "; ".join(probs)) if probs else "ок"))
        bad |= bool(probs)
        tmp.lumps.append([name, b""])
        for ln in ["THINGS", "LINEDEFS", "SIDEDEFS", "VERTEXES", "SECTORS"]:
            tmp.lumps.append([ln, lumps[ln]])
    print("\n".join(report))
    if bad and not os.environ.get("HOLOS_IGNORE_MAP_PROBLEMS"):
        raise SystemExit("в картах есть проблемы")
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, "in.wad"), os.path.join(d, "out.wad")
        tmp.save(src)
        subprocess.run(zdbsp() + ["-R", "-q", "-t", "-o", out, src], check=True, stdout=subprocess.DEVNULL)
        built = Wad.load(out)
    # убираем все карты Freedoom и вставляем свои на место MAP01
    first = wad.find("MAP01")
    names = wad.names()
    keep = []
    i = 0
    while i < len(wad.lumps):
        n = wad.lumps[i][0]
        if len(n) == 5 and n.startswith("MAP") and n[3:].isdigit():
            i += 1
            while i < len(wad.lumps) and wad.lumps[i][0] in MAP_LUMPS + ["BEHAVIOR", "SCRIPTS"]:
                i += 1
            continue
        keep.append(wad.lumps[i])
        i += 1
    wad.lumps = keep[:first] + [list(l) for l in built.lumps] + keep[first:]


if __name__ == "__main__":
    # проверка без сборки WAD: python3 tools/maps.py
    from levels import LEVELS
    for num, level in enumerate(LEVELS, 1):
        lumps, stats, parsed = compile_level(level)
        print("MAP%02d" % num, level["name"], stats, validate(level, parsed) or "ок")
