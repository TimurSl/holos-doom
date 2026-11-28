"""Схемы уровней ХОЛОСа. Легенда — в начале tools/maps.py.

Свободные символы для своих секторов: ; < > [ ] { } ( ) / " - и кириллица.
"""

class Canvas:
    """Сетка для уровней, которые удобнее собрать кодом, чем нарисовать."""

    def __init__(self, w, h):
        self.g = [["#"] * w for _ in range(h)]

    def fill(self, x, y, w, h, ch="."):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.g[yy][xx] = ch
        return self

    def at(self, x, y, text):
        """Пишет текст (несколько строк — вниз); пробел не меняет клетку."""
        for dy, line in enumerate(text.split("\n")):
            for dx, ch in enumerate(line):
                if ch != " ":
                    self.g[y + dy][x + dx] = ch
        return self

    def __str__(self):
        return "\n".join("".join(r) for r in self.g)


def topic_maze():
    """MAP02: сетка «топиков» 5x3, двери в общих стенах."""
    cols, rows, rw, rh = 5, 3, 7, 5
    c = Canvas(cols * (rw + 1) + 1, rows * (rh + 1) + 1 + 7)
    for j in range(rows):
        for i in range(cols):
            c.fill(1 + i * (rw + 1), 1 + j * (rh + 1), rw, rh, "." if (i + j) % 2 else ",")
    def h(i, j, ch="D"):   # дверь между (i,j) и (i+1,j)
        c.at((i + 1) * (rw + 1), 1 + j * (rh + 1) + 2, ch)
    def v(i, j, ch="D"):   # дверь между (i,j) и (i,j+1)
        c.at(1 + i * (rw + 1) + 3, (j + 1) * (rh + 1), ch)
    for i in range(4):
        h(i, 2)
    v(0, 1); v(0, 0); h(0, 0); v(1, 0); h(1, 1); v(2, 0); h(2, 0, "B")
    v(3, 0); h(3, 1); v(4, 0, "Y"); v(2, 1)
    def room(i, j, text):
        c.at(1 + i * (rw + 1), 1 + j * (rh + 1), text)
    room(0, 2, "       \n  @    \n       \n f   ' \n       ")
    room(1, 2, "   z   \n       \n i   s \n       \n   z   ")
    room(2, 2, " l     \n    i  \n   &   \n  i    \n     t ")
    room(3, 2, "  g    \n       \n     z \n   ?   \n i     ")
    room(4, 2, "      i\n  l    \n   b   \n       \n z    g")
    room(0, 1, " i     \n     z \n       \n  t    \n   l   ")
    room(0, 0, "+      \n   i   \n       \n  z    \n      &")
    room(1, 0, "  l    \n       \n   l   \n  T    \n      l")
    room(1, 1, "   i   \n z     \n     ' \n   i   \n       ")
    room(2, 1, "  g    \n     i \n       \n   *   \n  z    ")
    room(2, 0, "   l   \n i     \n     A \n  i    \n       ")
    room(3, 0, "  g  g \n       \n   i   \n       \n &   + ")
    room(3, 1, "i     i\n       \n   y   \n  g    \n   l   ")
    room(4, 1, "  z    \n     i \n  '    \n    g  \n i     ")
    room(4, 0, "       \n  EEE  \n  EEE  \n       \n ?   ? ")
    # подвал с бонусами под стартовой комнатой — тайник
    c.at(1, rows * (rh + 1), "###D###")
    c.fill(1, rows * (rh + 1) + 1, 7, 4, "$")
    c.at(1, rows * (rh + 1) + 1, " O     \n   k   \n       \n     U ")
    return str(c)


def linuxoidalnya():
    """MAP04: двор резервного чата, окна, балкон с красным ключом."""
    c = Canvas(48, 34)
    c.fill(2, 26, 8, 6, ".")                       # старт
    c.at(3, 27, "  @   \n      \n f  ' \n      ")
    c.fill(5, 17, 2, 9, ".")                       # коридор
    c.at(5, 16, "DD")
    c.fill(2, 8, 8, 8, ",")                        # левая комната
    c.at(2, 8, " z    g\n       \n  y    \n       \n g   z \n       \n   z  +\n       ")
    c.fill(12, 8, 24, 18, ":")                     # двор
    c.fill(20, 14, 8, 6, "~")
    c.at(10, 10, "WW")
    c.at(10, 13, "DD")
    c.at(36, 10, "WW")
    c.at(36, 13, "YY")
    c.at(12, 8, "  h        h         h \n" + " " * 24 + "\n i    c         c    i \n\n"
               "   g              g     \n\n     i    h      i      \n\n"
               "  c                  g  \n\n   &   i       i    &   \n\n"
               "  t      g  g     t     \n\n ?                    ? ")
    c.fill(38, 8, 8, 8, ",")                       # правая комната
    c.at(38, 8, "22c     \n11      \n   i  K \n        \n c    i \n        \n  i   J \n    *   ")
    c.fill(12, 6, 32, 2, "=")                      # балкон
    c.at(13, 6, "r  g     g      g  h     A")
    c.at(24, 5, "R")
    c.fill(20, 1, 8, 4, ".")                       # выход
    c.at(20, 1, "  EEEE  \n  EEEE  \n        \n ?    ? ")
    return str(c)


def server_x230():
    """MAP05: блочный мир — террасы, вода, деревянные домики, крепость."""
    c = Canvas(56, 40)
    c.fill(1, 1, 54, 38, ":")                      # луг
    c.fill(1, 30, 54, 3, "~")                      # речка
    c.fill(10, 30, 4, 3, ":")                      # брод
    c.fill(40, 30, 4, 3, ":")
    c.at(4, 34, "@")
    c.at(2, 33, "    f    '  \n          s \n  t         \n     z      ")
    # террасы (блоки по 16)
    c.fill(18, 20, 20, 8, "1"); c.fill(20, 21, 16, 6, "2"); c.fill(22, 22, 12, 4, "3")
    c.at(27, 23, "u")
    # деревянные домики
    for x, y, inside in ((3, 4, " i\n  \n g"), (47, 4, " z\n  \n i"), (3, 18, " g\n  \n '"), (47, 18, "c \n  \n t")):
        c.fill(x, y, 6, 6, "#")
        c.fill(x + 1, y + 1, 4, 4, ",")
        c.at(x + 3, y + 5, "D")
        c.at(x + 1, y + 1, inside)
    # крепость с ключами
    c.fill(16, 2, 24, 14, "#")
    c.fill(17, 3, 22, 12, ".")
    c.at(27, 15, "DD")
    c.at(17, 3, " g      d      d    g \n\n   i     |  |     i   \n\n"
                "      b         h     \n\n  c                c  \n\n"
                "     i    O     i     \n\n   g              g   \n")
    c.fill(26, 6, 4, 2, "#")
    # двор за синей дверью и выход
    c.at(39, 8, "B")
    c.fill(40, 6, 6, 6, ".")
    c.at(40, 6, " i  i \n      \n  EE  \n  EE  \n      \n g  g ")
    # монстры на лугу
    c.at(1, 1, "\n  i         z             d               z      i\n\n"
               "\n\n\n\n\n\n\n\n            g                       g\n"
               "\n\n\n\n\n\n\n\n\n     z           i                 z         i\n")
    c.at(46, 35, "i  g\n  z ")
    return str(c)


def kkk_cult():
    """MAP06: храм Культа Крутых Клопов — шпионы (спектры), секретный выход."""
    c = Canvas(52, 40)
    c.fill(22, 32, 8, 6, ".")                      # вход
    c.at(22, 32, "  ?  ? \n   @   \n       \n t   f \n       \n   '   ")
    c.at(25, 31, "DD")
    c.fill(18, 18, 16, 13, ",")                    # неф
    c.at(18, 18, " p          p \n\n    |    |    \n\n  g        g  \n\n"
                 "     p  p      \n\n  |        |  \n\n   i      i   \n\n  n  !  !  n  ")
    c.at(25, 17, "DD")
    c.fill(20, 6, 12, 11, ".")                     # алтарный зал
    c.at(20, 6, "  !  '   !  \n\n   g    g   \n\n !  n  n  ! \n\n    p  p    \n\n  i      i  \n\n   C    u   ")
    # кельи по бокам нефа
    for x, side in ((8, 1), (36, 0)):
        c.fill(x, 20, 8, 9, ".")
        c.at(x + (8 if side else -2), 24, "DD")
        c.at(x, 20, " p    p\n\n  g    \n\n  i  i \n\n    '  \n\n z    *")
    c.at(40, 24, "y")
    # жёлтая дверь — в библиотеку, там выход
    c.at(32, 10, "YY")
    c.fill(34, 6, 14, 10, ",")
    c.at(34, 6, " g    n    g \n\n   i      i  \n\n      EE     \n      EE     \n\n  p      p   \n\n !   +    ! ")
    # секрет: за алтарём фальшивая стена-тайник и секретный выход
    c.at(25, 5, "-")                               # дверь под мрамор
    c.fill(22, 1, 8, 4, "$")
    c.at(22, 1, "  SS    \n  SS  O \n        \n w    w ")
    return str(c)


def bbb_war():
    """MAP07: война с БББ — лава, огонь, бароны."""
    c = Canvas(56, 42)
    c.fill(1, 1, 54, 40, "^")                      # озеро лавы
    c.fill(3, 33, 10, 7, ":")                      # плацдарм
    c.at(3, 33, "  @       \n\n  t   f   \n          \n   +   s  \n\n K        ")
    # мосты и острова
    c.fill(12, 35, 14, 2, ":")
    c.fill(24, 26, 12, 12, ":")
    c.at(24, 26, "  i      i \n\n    o       \n\n  &    &    \n\n   v    v   \n\n i   *    i \n\n   J    T   ")
    c.fill(29, 14, 2, 12, ":")
    c.fill(22, 4, 16, 10, ".")                     # бункер БББ
    c.fill(21, 3, 18, 1, "#"); c.fill(21, 14, 18, 1, "#")
    c.fill(21, 3, 1, 12, "#"); c.fill(38, 3, 1, 12, "#")
    c.at(29, 14, "RR")
    c.at(22, 4, "  m          m  \n\n    o      o    \n\n      EEEE      \n      EEEE      \n\n  v          v  \n\n !     ++     ! ")
    # восточный остров с красным ключом
    c.fill(36, 31, 8, 2, ":")
    c.fill(42, 20, 11, 14, ":")
    c.at(42, 20, "  i    i   \n\n    r      \n\n  n     n  \n\n   a       \n\n  i    i   \n\n &   O   & \n\n  v     v  ")
    # западный остров с ракетами
    c.fill(4, 8, 12, 12, ":")
    c.fill(8, 20, 2, 13, ":")
    c.at(4, 8, " i     i    \n\n   m        \n\n  J  N  P   \n\n    o       \n\n i     i    \n\n  &     &   ")
    return str(c)


def global_ban():
    """MAP08: арена Защитника — кольцо, колонны, архвиль в центре."""
    c = Canvas(52, 52)
    c.fill(4, 4, 44, 44, ":")
    for x, y in ((12, 12), (36, 12), (12, 36), (36, 36)):
        c.fill(x, y, 4, 4, "#")
    c.fill(20, 20, 12, 12, "1"); c.fill(22, 22, 8, 8, "2"); c.fill(24, 24, 4, 4, "3")
    c.at(25, 25, "q")
    c.fill(22, 48, 8, 3, ".")
    c.at(22, 48, "  @     \n f  t ' \n        ")
    c.fill(25, 47, 2, 1, "D")
    c.at(4, 4, " a                    e                   a \n\n\n"
               "     h                                  h   \n\n\n\n"
               "        v           u           v           \n\n\n\n\n"
               "   c                                    c   \n\n\n\n\n\n\n"
               "     o                                o     \n\n\n\n\n\n"
               "   c       H                      N     c   \n\n\n\n\n"
               "        v                       v           \n\n\n"
               "     h            P                     h   \n\n\n\n"
               " a                    e                   a ")
    c.fill(24, 1, 4, 2, ".")
    c.at(24, 1, "EEEE\nEEEE")
    c.fill(25, 3, 2, 1, "D")
    return str(c)


def rsl_vs_all():
    """MAP09: перекрёсток — площадь и четыре крыла, три ключа."""
    c = Canvas(60, 60)
    c.fill(18, 18, 24, 24, ":")                     # площадь
    c.fill(26, 26, 8, 8, "=")
    c.fill(26, 34, 8, 1, "2"); c.fill(26, 35, 8, 1, "1")
    c.at(29, 29, "O")
    c.at(18, 18, " c          c          c\n\n   i    h       h    i  \n\n"
                 "     g              g    \n\n  v                  v   \n\n\n"
                 " i                     i \n\n\n\n\n   n                 n   \n\n"
                 "  g                   g  \n\n\n     i     T  J    i    \n\n  c        +         c   ")
    # юг — старт
    c.fill(26, 48, 8, 8, ".")
    c.at(26, 48, "  ?  ?  \n\n   @    \n\n f  t ' \n\n   s    \n  *   A ")
    c.fill(29, 42, 2, 6, ".")
    c.at(29, 44, "DD")
    # запад — синий ключ
    c.fill(2, 22, 14, 16, ",")
    c.at(16, 29, "DD")
    c.at(2, 22, "  i     g     \n\n    m         \n\n i      v     \n\n"
                "     b        \n\n  g       i   \n\n    a         \n\n  i   h   '   \n\n  J    N      ")
    # восток — жёлтый ключ за синей дверью
    c.fill(44, 22, 14, 16, ",")
    c.at(42, 29, "BB")
    c.at(44, 22, "   g     i    \n\n  e           \n\n   v     m    \n\n"
                 "        y     \n\n  c       c   \n\n    o         \n\n i    i    +  \n\n  P     N     ")
    # север — красный ключ за жёлтой, выход за красной
    c.fill(18, 6, 24, 10, ".")
    c.at(29, 16, "YY\nYY")
    c.at(18, 6, "  r        v      v    \n\n   n     o       n    \n\n"
                "  i   a       a    i  \n\n     g    q     g     \n\n  c    i      i    c  ")
    c.at(29, 5, "RR")
    c.fill(25, 1, 10, 4, ".")
    c.at(25, 1, "  ?    ?  \n   EEEE   \n   EEEE   \n          ")
    return str(c)


def newcal():
    """MAP10: Ньюкал — каналы с ядовитой жижей, мостки, архвили."""
    c = Canvas(64, 44)
    c.fill(2, 2, 60, 40, "~")
    # мостки
    c.fill(4, 36, 10, 5, ".")
    c.at(4, 36, "  @       \n f   t    \n    V   ' \n  s   u   \n          ")
    c.fill(13, 38, 40, 2, ",")
    c.fill(50, 4, 2, 36, ",")
    c.fill(4, 4, 46, 2, ",")
    c.fill(4, 4, 2, 32, ",")
    c.fill(16, 14, 30, 2, ",")
    c.fill(30, 16, 2, 22, ",")
    # цеха на островах
    for x, y, txt in ((8, 8, " i  g \n      \n  q   \n      \n c  i \n  T   "),
                      (36, 20, " v  v \n      \n  b   \n      \n i  i \n  J   "),
                      (18, 20, " g  c \n      \n  e   \n      \n z  z \n  +   "),
                      (54, 8, " m    \n      \n   y  \n      \n  i   \n O    ")):
        c.fill(x, y, 6, 6, ".")
        c.at(x, y, txt)
    c.at(40, 26, "#")
    c.fill(26, 6, 8, 6, ".")
    c.at(26, 6, " a    a \n\n  q  N  \n\n i    i ")
    c.fill(38, 6, 1, 1, ",")
    # выход за двумя дверями
    c.fill(55, 30, 6, 10, "#")
    c.fill(56, 34, 4, 5, ".")
    c.at(56, 34, " EE \n EE \n\n i  \n    ")
    c.at(56, 33, "YY")
    c.fill(56, 31, 2, 2, ",")
    c.fill(52, 30, 4, 3, "#")
    c.at(52, 31, "BB,,")
    c.at(2, 2, "\n\n" + "\n".join(" " * 60 for _ in range(10)))
    c.at(10, 38, "  c     i     g      i    c   ")
    c.at(6, 4, "   i       g        i       c     ")
    c.at(50, 10, "g\n\n\n\ni\n\n\n\nc\n\n\n\nv")
    return str(c)


def fat_throne():
    """MAP12: Трон толстяка — ДиаблоФат, финальный босс; его смерть завершает игру."""
    c = Canvas(56, 52)
    c.fill(22, 42, 12, 8, ".")
    c.at(22, 42, "  ?      ?  \n\n     @      \n\n  K  J  J   \n\n  P  N  N   \n  U     O   ")
    c.at(27, 41, "DD")
    c.fill(26, 36, 4, 5, ",")
    c.at(27, 35, "DD")
    c.fill(8, 8, 40, 27, ":")                         # тронный зал
    c.fill(20, 8, 16, 6, "1"); c.fill(22, 8, 12, 4, "2"); c.fill(24, 8, 8, 2, "3")
    for x in (12, 20, 34, 42):
        for y in (16, 26):
            c.fill(x, y, 2, 2, "#")
    c.at(27, 12, "X")
    c.at(8, 8, " h                                    h \n\n\n\n\n"
               "   c                                c   \n\n\n"
               "        J        N        J             \n\n\n\n"
               "   i       +              +        i    \n\n\n"
               "        h         O           h         \n\n\n\n"
               "   c        J          J            c   \n\n\n"
               "  N                                  N  ")
    return str(c)


def pid1():
    """MAP11: PID 1 — арена СИСТЕМДа. После его смерти опускается стена (тег 666)."""
    c = Canvas(64, 64)
    c.fill(6, 6, 52, 46, ":")
    # срезанные углы — восьмиугольник
    for k in range(8):
        c.fill(6, 6 + k, 8 - k, 1, "#"); c.fill(50 + k, 6 + k, 8 - k, 1, "#")
        c.fill(6, 51 - k, 8 - k, 1, "#"); c.fill(50 + k, 51 - k, 8 - k, 1, "#")
    for x, y in ((18, 18), (42, 18), (18, 38), (42, 38)):
        c.fill(x, y, 3, 3, "#")
    c.fill(28, 12, 8, 6, "=")
    c.fill(28, 18, 8, 1, "2"); c.fill(28, 19, 8, 1, "1")
    c.fill(30, 4, 4, 2, "L")
    c.fill(28, 1, 8, 3, ".")
    c.at(28, 1, " ?    ? \n  EEEE  \n  EEEE  ")
    c.at(31, 30, "Z")
    c.at(6, 6, "\n\n\n\n\n\n\n                  N              N             \n\n\n\n\n\n"
               "         a                              a      \n\n\n\n\n\n\n"
               "     c                                     c   \n\n\n\n\n\n"
               "        N        G              G       N      \n\n\n\n"
               "            H                       H          ")
    c.at(31, 13, "O")
    c.fill(26, 54, 12, 8, ".")
    c.at(26, 54, "  M      M  \n\n     @      \n\n  N  N  N   \n  P  P      \n  U     H   \n            ")
    c.at(31, 52, "DD"); c.fill(31, 53, 2, 1, ".")
    return str(c)


def pens():
    """MAP13: резиденция Паши Дурова — охрана во главе с Момером, кабинет с жёстким диском."""
    c = Canvas(48, 40)
    cells = [(2, 2), (14, 2), (26, 2), (38, 2), (2, 14), (14, 14), (26, 14), (38, 14), (2, 26), (14, 26), (26, 26), (38, 26)]
    for i, (x, y) in enumerate(cells):
        c.fill(x, y, 8, 8, "." if i % 2 == 0 else ",")
    def link_h(x, y):
        c.fill(x + 8, y + 3, 4, 2, ".")
        c.at(x + 8, y + 3, "D\nD")
    def link_v(x, y):
        c.fill(x + 3, y + 8, 2, 4, ".")
        c.at(x + 3, y + 8, "DD")
    for x, y in ((2, 2), (14, 2), (26, 2), (2, 14), (26, 14), (14, 26), (26, 26)):
        link_h(x, y)
    for x, y in ((2, 2), (38, 2), (14, 14), (38, 14), (2, 14)):
        link_v(x, y)
    fill = [" w   w  \n\n   &    \n\n w    w \n\n  '  +  \n        ",
            "  w  w  \n\n w    w \n\n   t    \n\n  w  F  \n        "]
    for i, (x, y) in enumerate(cells):
        c.at(x, y, fill[i % 2])
    c.fill(2, 26, 8, 8, ".")
    c.fill(38, 26, 8, 8, ".")
    c.at(2, 26, "        \n   @    \n        \n f   s  \n        \n  u     \n   T  ' \n        ")
    # кабинет Дурова: стол с жёстким диском перед лифтом-выходом
    c.at(38, 26, "  w  w  \n\n  EEEE  \n  EEEE  \n   \"    \n w    w \n\n  ?  ?  ")
    c.at(2, 2, " O  w   \n\n  k     \n")
    return str(c)


# ---------------------------------------------------------------- темы глав
TECH = {
    ".": dict(wall="STARTAN3", ff="FLOOR4_8", cf="CEIL3_5"),
    ",": dict(wall="BROWN96", ff="FLOOR0_1", cf="CEIL5_1"),
    ":": dict(wall="BROWNGRN", ff="RROCK19", cf="F_SKY1"),
    "$": dict(wall="STARTAN3"),
    "%": dict(wall="COMPTALL", ff="FLOOR4_8"),
}
CRATE = dict(floor=64, ceil=128, ff="CRATOP1", cf="CEIL3_5", light=160, wall="CRATE1")
COMP = dict(floor=0, ceil=128, ff="TLITE6_4", cf="TLITE6_5", light=224, wall="COMPSPAN")

SERVER = {  # «блочный мир»: трава, камень, дерево
    ".": dict(wall="STONE2", ff="FLAT5_4", cf="FLAT5_4", light=160),
    ",": dict(wall="WOOD1", ff="FLAT5_1" if False else "FLOOR7_1", cf="CEIL1_1", light=128),
    ":": dict(wall="ROCK4", ff="GRASS1", cf="F_SKY1", light=200),
    "$": dict(wall="WOOD5"),
    "~": dict(wall="ROCK4", ff="FWATER1", cf="F_SKY1", special=0, floor=-24),
}
CULT = {
    ".": dict(wall="MARBLE1", ff="FLOOR7_1", cf="CEIL1_1", light=144),
    ",": dict(wall="WOOD5", ff="FLAT5_3" if False else "FLOOR5_1", cf="CEIL1_1", light=96),
    ":": dict(wall="GSTONE1", ff="RROCK17", cf="F_SKY1", light=176),
    "$": dict(wall="MARBLE1"),
}
HELL = {
    ".": dict(wall="SKIN2", ff="FLOOR6_1", cf="FLOOR6_1", light=160),
    ",": dict(wall="ROCK4", ff="RROCK03", cf="RROCK03", light=112),
    ":": dict(wall="ASHWALL2", ff="RROCK05", cf="F_SKY1", light=192),
    "$": dict(wall="SKIN2"),
}
CORE = {
    ".": dict(wall="METAL2", ff="FLAT22", cf="CEIL5_1", light=160),
    ",": dict(wall="SILVER3", ff="FLOOR1_6", cf="CEIL4_1", light=112),
    ":": dict(wall="SPACEW3", ff="FLAT14", cf="F_SKY1", light=200),
    "$": dict(wall="METAL2"),
}
WOLF = {
    ".": dict(wall="ZZWOLF1", ff="FLAT2", cf="FLAT2", light=176),
    ",": dict(wall="ZZWOLF9", ff="FLAT2", cf="FLAT2", light=144),
    "$": dict(wall="ZZWOLF1"),
}


LEVELS = [
# ------------------------------------------------------------------ MAP01
dict(name="Загрузчик", angle=0, theme=TECH,
     sectors={"к": CRATE, "п": COMP},
     map=r"""
##############################################
#.......#############,,,,,,,,,,,,,,,,,,,,,,,,#
#...@...D...........D,,z,,,,,,,,,,,,,,,,,i,,,#
#.......#############,,,,,,,ккк,,,,,,,,,,,,,,#
#...f...#           #,,,,,,,ккк,,,,,,,,,s,,,,#
####D####           #,,,i,,,,,,,,,,,,,,,,,,,,#
   #.#              #,,,,,,,,,,,,,,,t,,,,,z,,#
   #.#              ##########D###############
   #.#                       #.#
####.##########           ####.#######
#.............#           #..........#
#.пп...пп...пп#           #..z.......#
#.............#           #......&...#
#......~~~~...#           #####B######
#..z...~~~~...#               #.#
#......~~~~..i#               #.#
#......~~~~...#           #####.#####
#.пп.......пп.#           #.........#
#.......b.....#           #...EEE...#
#....'.....'..#           #...EEE...#
###############           ###########
"""),

# ------------------------------------------------------------------ MAP02
dict(name="Топикосвалка", angle=90, theme=TECH, hard="l", map=topic_maze()),

# ------------------------------------------------------------------ MAP03
dict(name="Некрокальный склад", angle=0, theme=TECH,
     sectors={"к": CRATE, "п": dict(CRATE, floor=32, wall="CRATE2")},
     map=r"""
############################################################
#.......########,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
#.@.....D......D,,кк,,,,кк,,,,кк,,,,,,кк,,,,,кк,,,,,кк,,,,,#
#.......########,,кк,,d,кк,,,,кк,,,,i,кк,,,,,кк,,,g,кк,,,,,#
#...f...#      #,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
#.......#      #,,пп,,,,,,,,,,,,,,,,,,,,,,,пп,,,,,,,,,,,,,,#
####D####      #,,ппкк,,,,~~~~~~~~~~~~~,,,,ппкк,,&,,,,,i,,,#
   #.#         #,,,,кк,,,,~~~~~~~~~~~~~,,,,,,кк,,,,,,,,,,,,#
   #.#         #,,,,,,,,,,~~~~~C~~~~~~~,,,,,,,,,,,,,,,,,,,,#
   #.#         #,,d,,,,,,,~~~~~~~~~~~~~,,,,,,,,,,d,,,,,,,,,#
   #.#         #,,,,,,,,,,~~~~~~~~~~~~~,,,,,,,,,,,,,,,,,,,,#
   #.#         #,,кк,,,,,,,,,,,,,,,,,,,,,,,,кк,,,,,,,,кк,,,#
   #.#         #,,кк,,,g,,,,,,&,,,,,,,,,,,,,кк,,,,i,,,кк,,,#
   #.#         #,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#
   #.#         ##################D########################D#
   #.#                          #.#                      #.#
####.#########################  #.#                      #.#
#............................#  #.#              #########.#
#..z...............z.........D....#              #.........#
#............................######              #...b.....#
#.........i..........'.......#    #              #.........#
###########################B##                   #...z.....#
                          #.#                    #.........#
                     ######.#######              ###########
                     #............#
                     #.....EE.....#
                     #.....EE.....#
                     ##############
"""),

# ------------------------------------------------------------------ MAP04
dict(name="Линуксоидальня", angle=90, theme=TECH, map=linuxoidalnya()),
# ------------------------------------------------------------------ MAP05
dict(name="Сервер на X230", angle=0, theme=SERVER,
     sectors={str(n): dict(wall="STONE2", ff="GRASS2", cf="F_SKY1", light=200) for n in range(1, 4)},
     map=server_x230()),
# ------------------------------------------------------------------ MAP06
dict(name="Культ Крутых Клопов", angle=90, theme=CULT,
     sectors={"-": dict(door=1, face="MARBLE1", track="MARBLE1")}, map=kkk_cult()),
# ------------------------------------------------------------------ MAP07
dict(name="Война с БББ", angle=0, theme=HELL,
     sectors={"^": dict(floor=-16, ceil=256, ff="LAVA1", cf="F_SKY1", light=224, wall="ROCK4", special=16)},
     map=bbb_war()),
# ------------------------------------------------------------------ MAP08
dict(name="Глобальный бан", angle=90, theme=HELL,
     sectors={**{str(n): dict(wall="ASHWALL2", ff="RROCK09", cf="F_SKY1", light=200) for n in range(1, 4)}},
     map=global_ban()),
# ------------------------------------------------------------------ MAP09
dict(name="РСЛ против всех", angle=90, theme=CULT,
     sectors={"1": dict(wall="GSTONE1", ff="RROCK17", cf="F_SKY1", light=176),
              "2": dict(wall="GSTONE1", ff="RROCK17", cf="F_SKY1", light=176),
              "=": dict(floor=48, ceil=256, ff="FLOOR7_1", cf="F_SKY1", light=200, wall="MARBLE2")},
     map=rsl_vs_all()),
# ------------------------------------------------------------------ MAP10
dict(name="Ньюкал", angle=0, theme=CORE, allow_unreached=False,
     sectors={"~": dict(floor=-16, ceil=160, ff="NUKAGE1", cf="CEIL5_1", light=176, wall="SILVER3", special=7)},
     map=newcal()),
# ------------------------------------------------------------------ MAP11
dict(name="PID 1", angle=90, theme=CORE, boss_open=True,
     sectors={"1": dict(wall="METAL2", ff="FLAT22", cf="F_SKY1", light=200),
              "2": dict(wall="METAL2", ff="FLAT22", cf="F_SKY1", light=200),
              "=": dict(floor=48, ceil=256, ff="FLAT22", cf="F_SKY1", light=224, wall="SILVER3")},
     map=pid1()),
# ------------------------------------------------------------------ MAP12
dict(name="Трон толстяка", angle=90, theme=HELL, boss_exit=True,
     sectors={str(n): dict(wall="SKIN2", ff="FLOOR6_1", cf="F_SKY1", light=200) for n in range(1, 4)},
     map=fat_throne()),
# ------------------------------------------------------------------ MAP13
dict(name="Резиденция Дурова", angle=90, theme=WOLF, map=pens()),
]

# названия уровней берутся из tools/lore.py
from lore import LEVEL_NAMES
assert len(LEVEL_NAMES) == len(LEVELS)
for _level, _name in zip(LEVELS, LEVEL_NAMES):
    _level["name"] = _name
