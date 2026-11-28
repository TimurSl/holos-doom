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
  & бочка  ! факел  | техно-колонна  ? лампа
"""
import glob, math, os, shutil, struct, subprocess, sys, tempfile
from collections import deque

sys.path.insert(0, os.path.dirname(__file__))
from wad import Wad

CELL = 64

BASE = {
    ".": dict(floor=0, ceil=128, ff="FLOOR4_8", cf="CEIL3_5", light=176, wall="STARTAN3"),
    ",": dict(floor=0, ceil=104, ff="FLOOR0_1", cf="CEIL5_1", light=120, wall="BROWN1"),
    ":": dict(floor=0, ceil=256, ff="RROCK19", cf="F_SKY1", light=208, wall="ROCK2"),
    "~": dict(floor=-16, ceil=128, ff="NUKAGE1", cf="CEIL3_5", light=192, wall="BROWNGRN", special=5),
    "^": dict(floor=-16, ceil=160, ff="LAVA1", cf="FLOOR6_1", light=224, wall="ROCK4", special=16),
    "_": dict(floor=-32, ceil=128, ff="FLOOR0_1", cf="CEIL3_5", light=144, wall="SUPPORT3"),
    "=": dict(floor=48, ceil=160, ff="FLOOR7_1", cf="CEIL3_5", light=176, wall="METAL"),
    "D": dict(door=1, face="DOOR3", track="DOORTRAK"),
    "B": dict(door=26, face="DOORBLU", track="DOORTRAK", key="b"),
    "Y": dict(door=27, face="DOORYEL", track="DOORTRAK", key="y"),
    "R": dict(door=28, face="DOORRED", track="DOORTRAK", key="r"),
    "E": dict(floor=0, ceil=128, ff="GATE3", cf="TLITE6_5", light=255, wall="EXITDOOR", exit=52),
    "S": dict(floor=0, ceil=128, ff="GATE1", cf="TLITE6_5", light=255, wall="EXITDOOR", exit=124),
    "$": dict(floor=0, ceil=128, ff="FLOOR4_8", cf="CEIL3_5", light=200, wall="STARTAN3", special=9),
    "W": dict(floor=40, ceil=96, ff="FLAT5_4", cf="FLAT5_4", light=176, wall="METAL"),
    "%": dict(floor=0, ceil=128, ff="FLOOR4_8", cf="CEIL3_5", light=176, wall="STARTAN3", special=1),
    "L": dict(floor=128, ceil=256, ff="FLAT5_4", cf="F_SKY1", light=192, wall="SUPPORT3", tag=666),
}
for n in range(10):
    BASE[str(n)] = dict(floor=16 * n, ceil=16 * n + 128, ff="FLOOR5_1", cf="CEIL3_5", light=176, wall="STARTAN3", stair=True)

THINGS = {
    "@": 1,
    "z": 3004, "g": 9, "c": 65, "i": 3001, "d": 3002, "p": 58, "l": 3006, "h": 3005,
    "n": 69, "o": 3003, "v": 66, "m": 67, "a": 68, "e": 71, "q": 64, "X": 16, "Z": 7,
    "w": 84, "M": 41,
    "b": 5, "y": 6, "r": 13, "+": 2012, "*": 2011, "'": 2014, "A": 2018, "U": 2019,
    "`": 2015, "O": 2013, "H": 83, "I": 2022, "k": 8, "V": 2023,
    "s": 2001, "u": 82, "C": 2002, "K": 2003, "P": 2004, "G": 2006, "x": 2005,
    "f": 2007, "F": 2048, "t": 2008, "T": 2049, "j": 2010, "J": 2046, "Q": 2047, "N": 17,
    "&": 2035, "!": 46, "|": 48, "?": 2028,
}
MONSTERS = set("zgcidplhnovmaeqXZw")
KEYS = {"b", "y", "r"}


def sector_def(level, ch):
    d = dict(BASE.get(ch, {}))
    theme = level.get("theme", {})
    # тема: подменяет стены/полы базовых символов
    for k, v in theme.get(ch, {}).items():
        d[k] = v
    for k, v in level.get("sectors", {}).get(ch, {}).items():
        d[k] = v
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
def compile_level(level):
    sect, things, W, H = parse(level)
    reg, chars = regions(sect, W, H)
    defs = [sector_def(level, c) for c in chars]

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
    for y in range(H + 1):
        for x in range(W):
            a, b = cell(x, y - 1), cell(x, y)  # сверху и снизу от горизонтали y
            if a == b:
                continue
            # точка (x, y) в клетках -> мир (x*CELL, -y*CELL)
            if b >= 0 and (a < 0 or front_pref(defs, b, a)):
                edges.append(((x, y), (x + 1, y), b, a))      # направление +x, справа — низ
            else:
                edges.append(((x + 1, y), (x, y), a, b))      # -x, справа — верх
    for x in range(W + 1):
        for y in range(H):
            a, b = cell(x - 1, y), cell(x, y)  # слева и справа от вертикали x
            if a == b:
                continue
            if a >= 0 and (b < 0 or front_pref(defs, a, b)):
                edges.append(((x, y), (x, y + 1), a, b))      # вниз по экрану (-y мира), справа — левая клетка
            else:
                edges.append(((x, y + 1), (x, y), b, a))

    # степень вершин — чтобы не сливать через T-образные стыки
    deg = {}
    for p1, p2, f, b in edges:
        deg[p1] = deg.get(p1, 0) + 1
        deg[p2] = deg.get(p2, 0) + 1
    start, end = {}, {}
    for e in edges:
        start.setdefault((e[0], e[2], e[3]), []).append(e)
        end.setdefault((e[1], e[2], e[3]), []).append(e)

    def direction(e):
        return (e[1][0] - e[0][0], e[1][1] - e[0][1])

    def has_prev(e):
        if deg.get(e[0], 0) != 2:
            return False
        return any(direction(n) == direction(e) for n in end.get((e[0], e[2], e[3]), []))

    lines = []
    for e in edges:
        if has_prev(e):
            continue
        p1, p2, f, b = e
        dvec = direction(e)
        while deg.get(p2, 0) == 2:
            nxt = [n for n in start.get((p2, f, b), []) if direction(n) == dvec]
            if not nxt:
                break
            p2 = nxt[0][1]
        lines.append((p1, p2, f, b))

    # вершины
    vidx = {}
    verts = []
    def v(p):
        if p not in vidx:
            vidx[p] = len(verts)
            verts.append((p[0] * CELL, -p[1] * CELL))
        return vidx[p]

    sides = []
    def side(tex_up, tex_low, tex_mid, sec, xoff=0):
        sides.append((xoff, 0, tex_up, tex_low, tex_mid, sec))
        return len(sides) - 1

    linedefs = []
    for p1, p2, f, b in lines:
        fd = defs[f]
        flags, special, tag = 0, 0, 0
        length = (abs(p2[0] - p1[0]) + abs(p2[1] - p1[1])) * CELL
        if b < 0:
            tex = fd["wall"]
            if fd.get("door"):
                flags |= 16  # направляющие двери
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
    return lumps, stats, (sect, things, W, H, level)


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
