"""Звуки ХОЛОСа, синтезированные кодом (формат звуков Doom/DMX, 8 бит)."""
import struct

import numpy as np

RATE = 11025


def dmx(samples):
    """float -1..1 -> ламп звука Doom: заголовок, 16 байт отступа с двух сторон."""
    s = np.clip(samples, -1, 1)
    data = (s * 120 + 128).astype(np.uint8).tobytes()
    pad = 16
    body = bytes([data[0]]) * pad + data + bytes([data[-1]]) * pad
    return struct.pack("<HHI", 3, RATE, len(body)) + body


def whoosh(dur=0.22, seed=3):
    """Бросок снежка: шум, отфильтрованный скользящим резонатором, с атакой и затуханием."""
    rng = np.random.default_rng(seed)
    n = int(RATE * dur)
    noise = rng.normal(0, 1, n)
    out = np.zeros(n)
    y1 = y2 = 0.0
    for i in range(n):
        t = i / n
        f = 900 + 1800 * np.sin(np.pi * t)          # частота растёт и падает
        r = 0.93
        w = 2 * np.pi * f / RATE
        y = noise[i] * (1 - r) + 2 * r * np.cos(w) * y1 - r * r * y2
        y2, y1 = y1, y
        out[i] = y
    env = np.minimum(1, np.arange(n) / (0.02 * RATE)) * (1 - np.arange(n) / n) ** 1.5
    out *= env
    return out / (np.abs(out).max() + 1e-9) * 0.9


def build(wad):
    wad.set("DSPLASMA", dmx(whoosh()))
    print("звуки: бросок снежка")
