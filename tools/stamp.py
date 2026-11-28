"""Ставит версию сборки (хэш движка и WAD) в docs/holos.js и docs/index.html."""
import hashlib, os, re

DOCS = os.path.join(os.path.dirname(__file__), "..", "docs")


def stamp():
    h = hashlib.sha1()
    for name in ("holos-doom.js", "holos-doom.wasm", "holos.wad"):
        with open(os.path.join(DOCS, name), "rb") as f:
            h.update(f.read())
    v = h.hexdigest()[:10]
    p = os.path.join(DOCS, "holos.js")
    s = open(p, encoding="utf-8").read()
    h2 = hashlib.sha1(re.sub(r'var VERSION = "[^"]*";', "", s).encode()).hexdigest()[:6]
    s = re.sub(r'var VERSION = "[^"]*";', 'var VERSION = "%s";' % v, s)
    open(p, "w", encoding="utf-8").write(s)
    p = os.path.join(DOCS, "index.html")
    s = open(p, encoding="utf-8").read()
    s = re.sub(r'holos\.js\?v=[^"]*"', 'holos.js?v=%s-%s"' % (v, h2), s)
    open(p, "w", encoding="utf-8").write(s)
    print("версия сборки:", v)


if __name__ == "__main__":
    stamp()
