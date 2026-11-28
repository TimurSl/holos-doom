"""Работа с WAD-файлами Doom: чтение, запись, патчи, палитра."""
import struct


class Wad:
    def __init__(self, kind=b"IWAD"):
        self.kind = kind
        self.lumps = []  # список [имя, данные]

    @classmethod
    def load(cls, path):
        data = open(path, "rb").read()
        kind, n, off = struct.unpack_from("<4sii", data, 0)
        w = cls(kind)
        for i in range(n):
            pos, size, name = struct.unpack_from("<ii8s", data, off + 16 * i)
            name = name.rstrip(b"\0").decode("ascii", "replace").upper()
            w.lumps.append([name, data[pos:pos + size]])
        return w

    def save(self, path):
        out = bytearray(struct.pack("<4sii", self.kind, len(self.lumps), 0))
        dirent = []
        for name, data in self.lumps:
            dirent.append((len(out), len(data), name))
            out += data
        diroff = len(out)
        for pos, size, name in dirent:
            out += struct.pack("<ii8s", pos, size, name.encode("ascii"))
        struct.pack_into("<i", out, 8, diroff)
        open(path, "wb").write(out)

    def names(self):
        return [n for n, _ in self.lumps]

    def find(self, name, start=0):
        for i in range(start, len(self.lumps)):
            if self.lumps[i][0] == name:
                return i
        return -1

    def get(self, name):
        i = self.find(name)
        return self.lumps[i][1] if i >= 0 else None

    def set(self, name, data, before=None):
        """Заменяет ламп или добавляет новый (перед маркером before, иначе в конец)."""
        i = self.find(name)
        if i >= 0:
            self.lumps[i][1] = data
            return
        if before:
            j = self.find(before)
            if j >= 0:
                self.lumps.insert(j, [name, data])
                return
        self.lumps.append([name, data])

    def remove(self, pred):
        self.lumps = [l for l in self.lumps if not pred(l[0])]

    def namespace(self, start, end):
        s, e = self.find(start), self.find(end)
        return s, e


def palette(wad):
    p = wad.get("PLAYPAL")[:768]
    return [tuple(p[i * 3:i * 3 + 3]) for i in range(256)]


def encode_patch(pixels, w, h, left, top):
    """pixels: список строк (h) из индексов палитры или None (прозрачно)."""
    cols = []
    for x in range(w):
        col = bytearray()
        y = 0
        while y < h:
            if pixels[y][x] is None:
                y += 1
                continue
            start = y
            run = []
            while y < h and pixels[y][x] is not None and len(run) < 128:
                run.append(pixels[y][x])
                y += 1
            # Высоты больше 254 vanilla не умеет; у нас спрайты меньше
            col += bytes([start if start < 255 else 254, len(run), run[0]]) + bytes(run) + bytes([run[-1]])
        col += b"\xff"
        cols.append(bytes(col))
    head = struct.pack("<hhhh", w, h, left, top)
    offs = []
    pos = 8 + 4 * w
    for c in cols:
        offs.append(pos)
        pos += len(c)
    return head + b"".join(struct.pack("<I", o) for o in offs) + b"".join(cols)


def decode_patch(data):
    w, h, left, top = struct.unpack_from("<hhhh", data, 0)
    px = [[None] * w for _ in range(h)]
    for x in range(w):
        off = struct.unpack_from("<I", data, 8 + 4 * x)[0]
        while data[off] != 0xFF:
            ys, n = data[off], data[off + 1]
            for i in range(n):
                if ys + i < h:
                    px[ys + i][x] = data[off + 3 + i]
            off += n + 4
    return px, w, h, left, top
