"""Writes the one-reel slot example's own pictures and sound into <folder> (no game art: plain shapes made here). Python's standard library only.
  python -I make_pngs.py <folder>      ->  bg.png frame.png symbols.png win.wav
"""
import math, os, struct, sys, wave, zlib


def png(path, w, h, pix):
    raw = b''.join(b'\x00' + bytes(sum((pix(x, y) for x in range(w)), ())) for y in range(h))
    def chunk(t, d):
        c = struct.pack('>I', len(d)) + t + d
        return c + struct.pack('>I', zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def bg(x, y):
    t = y / 480.0
    stripe = 12 if (x // 40 + y // 40) % 2 == 0 else 0
    return (int(16 + 40 * t) + stripe, int(24 + 30 * t) + stripe, int(48 + 70 * t) + stripe, 255)


def frame(x, y):
    w, h, b = 240, 300, 10
    if x < b or y < b or x >= w - b or y >= h - b:
        return (232, 190, 70, 255) if (x + y) % 16 < 12 else (180, 130, 40, 255)
    if 72 <= x < 168 and 70 <= y < 166:
        return (250, 250, 240, 255)
    return (70, 20, 30, 255)


def symbols(x, y):
    cell, cx, cy = x // 64, x % 64 - 32, y - 32
    r = math.hypot(cx, cy)
    if cell == 0:
        for ox in (-10, 10):
            if math.hypot(cx - ox, cy - 10) < 12:
                return (210, 30, 40, 255)
        if abs(cx - (cy * -0.4)) < 1.5 and -24 < cy < 0:
            return (40, 120, 40, 255)
    elif cell == 1:
        if abs(cx) < 26 and abs(cy) < 11:
            return (230, 190, 60, 255) if (abs(cx) > 22 or abs(cy) > 8) else (20, 20, 20, 255)
    else:
        if (-14 < cx < 16 and -22 < cy < -12) or (abs(cx - (cy * -0.5) - 4) < 5 and -12 <= cy < 24):
            return (220, 20, 20, 255)
    return (0, 0, 0, 0)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    png(os.path.join(out, 'bg.png'), 640, 480, bg)
    png(os.path.join(out, 'frame.png'), 240, 300, frame)
    png(os.path.join(out, 'symbols.png'), 192, 64, symbols)
    with wave.open(os.path.join(out, 'win.wav'), 'wb') as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(22050)
        data = bytearray()
        for i in range(int(22050 * 0.4)):
            freq = 880 if i < 22050 * 0.2 else 1320
            env = 1.0 - (i % int(22050 * 0.2)) / (22050 * 0.2)
            data += struct.pack('<h', int(9000 * env * math.sin(2 * math.pi * freq * i / 22050)))
        f.writeframes(bytes(data))


main()
