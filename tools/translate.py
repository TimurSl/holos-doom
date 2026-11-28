"""Заменяет строки в engine/src/doom/d_englsh.h и dstrings.c русскими (UTF-8).

Движок перекодирует UTF-8 в CP1251 в DEH_String. Ширина экрана 320 пикселей:
строки финальных текстов — не длиннее ~36 символов.
Запуск: python3 tools/translate.py (идемпотентно).
"""
import re, os, sys

sys.path.insert(0, os.path.dirname(__file__))

ROOT = os.path.join(os.path.dirname(__file__), "..", "engine", "src", "doom")

def c(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'

def text(lines):
    """Многострочный текст -> макрос с переносами."""
    out = " \\\n".join(c(l + "\n") for l in lines[:-1]) + " \\\n" + c(lines[-1])
    return "\\\n" + out

S = {
 "PRESSKEY": c("нажмите клавишу."),
 "PRESSYN": c("нажмите Y или N."),
 "QUITMSG": c("точно выйти из этой\nвеликолепной игры?"),
 "LOADNET": c("нельзя загружаться в сетевой игре!\n\n") + "PRESSKEY",
 "QLOADNET": c("в сетевой игре нет быстрой загрузки!\n\n") + "PRESSKEY",
 "QSAVESPOT": c("сначала выберите слот\nдля быстрого сохранения!\n\n") + "PRESSKEY",
 "SAVEDEAD": c("сохраняться можно только в игре!\n\n") + "PRESSKEY",
 "QSPROMPT": c("перезаписать сохранение\n\n'%s'?\n\n") + "PRESSYN",
 "QLPROMPT": c("загрузить сохранение\n\n'%s'?\n\n") + "PRESSYN",
 "NEWGAME": c("нельзя начать новую игру\nво время сетевой.\n\n") + "PRESSKEY",
 "NIGHTMARE": c("точно? на этой сложности\nсистемд не прощает ошибок.\n\n") + "PRESSYN",
 "SWSTRING": c("это демо-версия.\n\nполная версия лежит в репозитории.\n\n") + "PRESSKEY",
 "MSGOFF": c("Сообщения ВЫКЛ"),
 "MSGON": c("Сообщения ВКЛ"),
 "NETEND": c("нельзя завершить сетевую игру!\n\n") + "PRESSKEY",
 "ENDGAME": c("точно завершить игру?\n\n") + "PRESSYN",
 "DOSY": c("(нажмите Y, чтобы выйти.)"),
 "DETAILHI": c("Высокая детализация"),
 "DETAILLO": c("Низкая детализация"),
 "GAMMALVL0": c("Гамма-коррекция ВЫКЛ"),
 "GAMMALVL1": c("Гамма-коррекция: 1"),
 "GAMMALVL2": c("Гамма-коррекция: 2"),
 "GAMMALVL3": c("Гамма-коррекция: 3"),
 "GAMMALVL4": c("Гамма-коррекция: 4"),
 "EMPTYSTRING": c("пустой слот"),

 "GOTARMOR": c("Подобран бронежилет."),
 "GOTMEGA": c("Мегаброня! Почти root."),
 "GOTHTHBONUS": c("Бонус здоровья."),
 "GOTARMBONUS": c("Бонус брони."),
 "GOTSTIM": c("Подобран стимулятор."),
 "GOTMEDINEED": c("Аптечка, которая ОЧЕНЬ нужна!"),
 "GOTMEDIKIT": c("Подобрана аптечка."),
 "GOTSUPER": c("Суперзаряд!"),
 "GOTBLUECARD": c("Подобран синий SSH-ключ."),
 "GOTYELWCARD": c("Подобран жёлтый SSH-ключ."),
 "GOTREDCARD": c("Подобран красный SSH-ключ."),
 "GOTBLUESKUL": c("Подобран синий GPG-ключ."),
 "GOTYELWSKUL": c("Подобран жёлтый GPG-ключ."),
 "GOTREDSKULL": c("Подобран красный GPG-ключ."),
 "GOTINVUL": c("Неуязвимость! chattr +i"),
 "GOTBERSERK": c("Берсерк!"),
 "GOTINVIS": c("Частичная невидимость"),
 "GOTSUIT": c("Защитный костюм"),
 "GOTMAP": c("Карта уровня: tree /"),
 "GOTVISOR": c("Прибор ночного видения"),
 "GOTMSPHERE": c("Мегасфера!"),
 "GOTCLIP": c("Горсть снежков дынекса."),
 "GOTCLIPBOX": c("Сугроб снежков дынекса!"),
 "GOTROCKET": c("Подобрана ракета."),
 "GOTROCKBOX": c("Подобран ящик ракет."),
 "GOTCELL": c("Подобрана батарея."),
 "GOTCELLBOX": c("Подобран блок батарей."),
 "GOTSHELLS": c("Подобраны 4 патрона для дробовика."),
 "GOTSHELLBOX": c("Подобран ящик патронов к дробовику."),
 "GOTBACKPACK": c("Рюкзак, полный патронов!"),
 "GOTBFG9000": c("BFG9000! Наконец-то sudo."),
 "GOTCHAINGUN": c("Пулемёт!"),
 "GOTCHAINSAW": c("Бензопила! Пора резать мясо!"),
 "GOTLAUNCHER": c("Ракетомёт!"),
 "GOTPLASMA": c("Снегомёт дынекса! Метель!"),
 "GOTSHOTGUN": c("Дробовик!"),
 "GOTSHOTGUN2": c("Двустволка!"),

 "PD_BLUEO": c("Нужен синий ключ, чтобы это включить"),
 "PD_REDO": c("Нужен красный ключ, чтобы это включить"),
 "PD_YELLOWO": c("Нужен жёлтый ключ, чтобы это включить"),
 "PD_BLUEK": c("Permission denied: нужен синий ключ"),
 "PD_REDK": c("Permission denied: нужен красный ключ"),
 "PD_YELLOWK": c("Permission denied: нужен жёлтый ключ"),
 "GGSAVED": c("игра сохранена."),
 "HUSTR_MSGU": c("[Сообщение не отправлено]"),
 "HUSTR_MESSAGESENT": c("[Сообщение отправлено]"),

 "AMSTR_FOLLOWON": c("Следование ВКЛ"),
 "AMSTR_FOLLOWOFF": c("Следование ВЫКЛ"),
 "AMSTR_GRIDON": c("Сетка ВКЛ"),
 "AMSTR_GRIDOFF": c("Сетка ВЫКЛ"),
 "AMSTR_MARKEDSPOT": c("Отметка"),
 "AMSTR_MARKSCLEARED": c("Отметки стёрты"),

 "STSTR_MUS": c("Смена музыки"),
 "STSTR_NOMUS": c("НЕВОЗМОЖНЫЙ ВЫБОР"),
 "STSTR_DQDON": c("Режим бога ВКЛ"),
 "STSTR_DQDOFF": c("Режим бога ВЫКЛ"),
 "STSTR_KFAADDED": c("Всё оружие и ключи"),
 "STSTR_FAADDED": c("Всё оружие (без ключей)"),
 "STSTR_NCON": c("Сквозь стены ВКЛ"),
 "STSTR_NCOFF": c("Сквозь стены ВЫКЛ"),
 "STSTR_BEHOLD": c("V-неуяз S-сила I-невид R-кост A-карта L-свет"),
 "STSTR_BEHOLDX": c("Бонус переключён"),
 "STSTR_CHOPPERS": c("... не отстой - GM"),
 "STSTR_CLEV": c("Смена уровня..."),

}

from lore import LEVEL_NAMES, CHAPTERS, CAST, QUIT_MESSAGES as ENDMSG

for k, v in CAST.items():
    S[k] = c(v)
for i, name in enumerate(LEVEL_NAMES, 1):
    S["HUSTR_%d" % i] = c("уровень %d: %s" % (i, name.lower() if name != "PID 1" else name))
S["C3TEXT"] = c("")
for k, lines in CHAPTERS.items():
    S[k] = text(lines)
for k in ("C1TEXT", "C2TEXT", "C4TEXT", "C5TEXT", "C6TEXT"):
    S.setdefault(k, c(""))


def replace_defines(src):
    for name, val in S.items():
        pat = re.compile(r"^#define[ \t]+%s\b(?:[^\n]*\\\n)*[^\n]*$" % re.escape(name), re.M)
        if not pat.search(src):
            raise SystemExit("нет макроса " + name)
        src = pat.sub(lambda m: "#define %s\t%s" % (name, val), src, count=1)
    return src

p = os.path.join(ROOT, "d_englsh.h")
s = open(p, encoding="utf-8").read()
s2 = replace_defines(s)
if s2 != s:
    open(p, "w", encoding="utf-8").write(s2)

p = os.path.join(ROOT, "dstrings.c")
s = open(p, encoding="utf-8").read()
body = "\n".join("  %s," % c(m) for m in ENDMSG)
s2 = re.sub(r"(const char \*doom2_endmsg\[\] =\n\{\n)(.*?)(\n\};)",
            lambda m: m.group(1) + "  // ХОЛОС\n" + body + m.group(3), s, count=1, flags=re.S)
if s2 != s:
    open(p, "w", encoding="utf-8").write(s2)
print("строки переведены")
