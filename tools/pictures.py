"""Redraw the pictures that hold Japanese text (all 24-bit TIMs, same size as the originals).
  python -X utf8 tools/pictures.py      work/disc1 + script/pictures.json -> work/en/disc1, disc2; previews work/en_png
"""
import json, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
ROOT = paths.ROOT
T = json.load(open(os.path.join(ROOT, "script", "pictures.json"), encoding="utf8"))
CABIN = os.path.join(ROOT, "tools", "fonts", "CabinCondensed-Bold.ttf")
DEJAVU = os.path.join(ROOT, "tools", "fonts", "DejaVuSans-Bold.ttf")
D1 = paths.files(1)

def load(rel):
    d = open(os.path.join(D1, rel), "rb").read()
    n, x, y, w, h = struct.unpack_from("<IHHHH", d, 8)
    assert struct.unpack_from("<I", d, 4)[0] == 3
    a = np.frombuffer(d, np.uint8, w * 2 * h, 20).reshape(h, w * 2)
    W = w * 2 // 3
    return a[:, :W * 3].reshape(h, W, 3).copy()

def save(rel, img, discs=(1,)):
    d = bytearray(open(os.path.join(D1, rel), "rb").read())
    n, x, y, w, h = struct.unpack_from("<IHHHH", d, 8)
    a = np.frombuffer(bytes(d), np.uint8, w * 2 * h, 20).reshape(h, w * 2).copy()
    a[:, :w * 2 // 3 * 3] = np.asarray(img, np.uint8).reshape(h, -1)
    d[20:20 + w * 2 * h] = a.tobytes()
    for n in discs:
        p = os.path.join(ROOT, "work", "en", f"disc{n}", rel)
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d)
    q = os.path.join(ROOT, "work", "en_png"); os.makedirs(q, exist_ok=True)
    Image.fromarray(np.asarray(img, np.uint8)).save(os.path.join(q, os.path.basename(rel)[:-4] + ".png"))

def text(a, x, y, s, size, col, font=CABIN, thr=None, shadow=True, sharpen=1.25):
    """Draw s with its cap top at y; soft edges as in the original; returns its width."""
    f = ImageFont.truetype(font, size * 4)
    asc = f.getbbox("H")[1]
    w = int(f.getlength(s) / 4 + 0.99)
    m = Image.new("L", ((w + 4) * 4, (size + 8) * 4), 0)
    ImageDraw.Draw(m).text((8, 8 - asc), s, font=f, fill=255)
    m = np.asarray(m.resize((w + 4, size + 8), Image.BOX), float) / 255
    m = np.clip(m * sharpen, 0, 1)
    if shadow:
        blit(a, x - 1, y - 1, m, (0, 0, 0), 0.8)
    blit(a, x - 2, y - 2, m, col, 1)
    return w

def blit(a, x, y, m, col, k):
    H, W = a.shape[:2]
    for yy in range(m.shape[0]):
        for xx in range(m.shape[1]):
            v = m[yy, xx] * k
            if v > 0.02 and 0 <= y + yy < H and 0 <= x + xx < W:
                a[y + yy, x + xx] = np.round(a[y + yy, x + xx] * (1 - v) + np.array(col) * v)

def width(s, size, font=CABIN):
    return ImageFont.truetype(font, size * 4).getlength(s) / 4

def wrap(s, size, maxw):
    out, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if cur and width(t, size) > maxw: out.append(cur); cur = w
        else: cur = t
    return out + [cur]

def clean(imgs, bright=70, grow=5):
    """Common background of same-size pictures: average of those with no text near the pixel."""
    s = np.stack(imgs).astype(float)
    masks = []
    for im in imgs:
        t = (im[:, :, 0] > bright).astype(np.uint8) * 255        # white text: the panel has almost no red
        masks.append(np.asarray(Image.fromarray(t).filter(ImageFilter.MaxFilter(grow))) > 0)
    k = ~np.stack(masks)
    n = k.sum(0)
    mean = (s * k[..., None]).sum(0) / np.maximum(n, 1)[..., None]
    return np.where((n > 0)[..., None], mean, s.min(0)).round().astype(np.uint8), n

def fill(a, hole, grow=0):
    """Fill the pixels of `hole` smoothly from the ones around them."""
    a = a.astype(float).copy(); hole = hole.copy()
    while hole.any():
        k = (~hole).astype(float)
        p = lambda m: sum(np.roll(np.roll(m, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        w = p(k); v = np.stack([p(a[:, :, c] * k) for c in range(3)], -1)
        new = hole & (w > 0)
        a[new] = (v[new] / w[new][:, None]); hole = hole & ~new
    return a.round().astype(np.uint8)

def locate(big, small, mask):
    """Offset where `small` matches `big` best (mask = usable pixels of small)."""
    best = None
    for y in range(big.shape[0] - small.shape[0] + 1):
        for x in range(big.shape[1] - small.shape[1] + 1):
            d = np.abs(big[y:y + small.shape[0], x:x + small.shape[1]].astype(int) - small)[mask].mean()
            if best is None or d < best[0]: best = (d, x, y)
    return best

def chapters(panel):
    a = load("HISTORY/CHAPHED.TIM")
    p = a[0:117, 116:316]                              # the white list on the panel
    ink = np.asarray(Image.fromarray((p[:, :, 0] > 50).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    p[:] = fill(p, ink)
    orig = load("HISTORY/CHAPHED.TIM")
    tops = lambda m: [y for y in range(1, len(m)) if m[y] and not m[y - 1]]
    wt = tops((orig[0:117, 167:174, 0] > 140).any(1))      # rows where the white numbers start
    g = a[0:104, 0:114]
    white = (g > 235).all(2)                           # the lines between the strips
    lines = white.mean(1) > 0.9
    ys = [y for y in range(104) if not lines[y]]
    strips = []
    for y in ys:
        if strips and y == strips[-1][1] + 1: strips[-1][1] = y
        else: strips.append([y, y])
    print("chapter strips", strips)
    assert len(strips) == 8 and len(wt) == 8, wt
    for i, (y0, y1) in enumerate(strips):
        s = g[y0:y1 + 1]
        gt = int(np.nonzero((orig[y0:y1 + 1, 7:14, 1] > 140).any(1))[0][0])
        ink = np.asarray(Image.fromarray((s[:, :, 1] > 45).astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        s[:] = fill(s, ink) if not ink.all() else 0
        top = 1                                        # cap top in the 12-row strip (room for the y's tail)
        row(s, 7, 107, top, i, T["CHAPHED"][i], (100, 255, 0))
        row(p, 51, 151, wt[i] + top - gt, i, T["CHAPHED"][i], (255, 255, 255))   # the strip lies exactly on it
    save("HISTORY/CHAPHED.TIM", a)

def row(a, x0, x1, y, i, t, col):
    """'1......Name' : number at x0, name ending at x1, dots between."""
    n = f"{i + 1}."
    w = round(width(t, 11)); wn = round(width(n, 11))
    text(a, x0, y, n, 11, col); text(a, x1 - w, y, t, 11, col)
    x = x1 - w - 5
    while x > x0 + wn + 1:
        text(a, x, y, ".", 11, col); x -= 5

def control():
    a = load("MENU/CONTROL.TIM")
    Y, G = (255, 204, 0), (153, 255, 0)
    def label(box, x, y, s, col, size=12):
        x0, y0, x1, y1 = box; a[y0:y1, x0:x1] = 0
        text(a, x, y, s, size, col, shadow=False)
    label((130, 14, 222, 32), 133, 19, "Action", Y)
    label((130, 38, 222, 55), 133, 41, "Weapon Select", Y)
    label((130, 57, 222, 74), 133, 60, "Attack", Y); text(a, 177, 60, "Shoot", 12, G, shadow=False)
    label((130, 76, 222, 93), 133, 79, "Defend", Y); text(a, 177, 79, "Shield", 12, G, shadow=False)
    label((22, 98, 84, 115), 24, 103, "Move", Y); text(a, 57, 103, "Pause", 12, Y, shadow=False)
    save("MENU/CONTROL.TIM", a)

def options():
    a = load("MENU/OPT_SPR2.TIM")
    for (x0, y0, x1, y1), s in zip([(0, 0, 109, 80), (118, 0, 229, 80), (0, 81, 109, 160)], T["OPT_SPR2"]):
        b = a[y0:y1, x0:x1]
        ink = b[:, :, 0] > 25                         # white letters; the blue frame line has no red
        b[np.asarray(Image.fromarray(ink.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0] = 0
        for i, l in enumerate(wrap(s, 12, 102)): text(a, x0 + 2, y0 + 4 + 13 * i, l, 12, (255, 255, 255), shadow=False)
    save("MENU/OPT_SPR2.TIM", a)

def deaths():
    for n in ("DEATH1", "DEATH2", "DEATH3"):
        a = load(n + ".TIM")
        r = a[18:72, 20:300].copy(); i = r.astype(int)
        ink = i[:, :, 2] - np.maximum(i[:, :, 0], i[:, :, 1]) > 6
        ink = np.asarray(Image.fromarray(ink.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
        a[18:72, 20:300] = fill(r, ink)
        for k, l in enumerate(T[n].split("\n")): text(a, 50, 27 + 14 * k, l, 13, (0, 0, 255), shadow=False)
        save(n + ".TIM", a, (1, 2))

PIX = {"T": "1111 0110 0110 0110 0110", "R": "1111 1001 1110 1010 1001", "A": "1111 1001 1111 1001 1001",
       "N": "1001 1101 1011 1001 1001", "S": "1111 1000 1111 0001 1111", "L": "1000 1000 1000 1000 1111",
       "I": "11 11 11 11 11", "O": "1111 1001 1001 1001 1111", "B": "1110 1001 1110 1001 1110",
       "Y": "1001 1001 1111 0110 0110", "H": "1001 1001 1111 1001 1001", "D": "1110 1001 1001 1001 1110",
       "W": "10001 10001 10101 10101 01010", "F": "1111 1000 1110 1000 1000", "-": "000 000 111 000 000"}

def title():
    """Copyright block of the main menu: a first line 'Translation by shadwolf-labs' (the block's font has capitals
    only); the four notices kept, moved closer together (7 rows apart instead of 9)."""
    a = load("MENU/MMENSPR1.TIM")
    b = a[120:159, 0:222]
    o = b.copy()
    ink = np.zeros(b.shape[:2], bool)
    for y0 in (3, 12, 21, 30): ink[y0:y0 + 8] = o[y0:y0 + 8, :, 1] > 70
    bg = fill(o, np.asarray(Image.fromarray(ink.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0)
    b[:] = bg
    for k, y0 in enumerate((3, 12, 21, 30)):             # lines 3-10, 12-19 ...: letters' pixels only
        dst = 10 + 7 * k - 1
        for y in range(8):
            if dst + y < 39: b[dst + y][ink[y0 + y]] = o[y0 + y][ink[y0 + y]]
    col = np.median(o[ink & (o[:, :, 1] > 120)], 0).astype(np.uint8)
    t = "TRANSLATION BY SHADWOLF-LABS"
    w = sum(3 if c == " " else len(PIX[c].split()[0]) + 2 for c in t) - 2
    x = (214 - w) // 2
    for c in t:
        if c == " ": x += 3; continue
        rows = PIX[c].split()
        for y, r in enumerate(rows):
            for xx, v in enumerate(r):
                if v == "1": b[3 + y, x + xx] = col
        x += len(rows[0]) + 2
    save("MENU/MMENSPR1.TIM", a)

def credits():
    """Character names in the credits as in the glossary, put together from the pictures' own letters."""
    c2, c3 = load("CREDITS/CREDTXT2.TIM"), load("CREDITS/CREDTXT3.TIM")
    o2, o3 = c2.copy(), c3.copy()
    def top(a, x0, x1, y0, y1):
        return y0 + int(np.nonzero((a[y0:y1, x0:x1].min(2) > 120).any(1))[0][0])
    def move(dst, src, x0, x1, ys, xd, yd, h=8):         # columns x0..x1, rows ys-1.. -> xd, yd-1
        dst[yd - 1:yd - 1 + h, xd:xd + x1 - x0] = src[ys - 1:ys - 1 + h, x0:x1]
    # Char Aznabull -> Char Aznable
    s2, s3 = top(o2, 3, 7, 8, 17), top(o3, 148, 152, 8, 17)
    move(c3, o2, 2, 59, s2, 147, s3, 7)
    move(c3, o3, 206, 296, s3, 204, s3, 7)
    # Duke Jose -> Ryu Jose
    r2, r3 = top(o2, 3, 7, 47, 53), top(o3, 148, 151, 31, 37)
    move(c3, o2, 2, 19, r2, 147, r3, 8)
    c3[r3 - 1:r3 + 6, 164:167] = o3[r3 - 1:r3 + 6, 168:171]
    move(c3, o3, 170, 293, r3, 166, r3, 7); c3[r3 - 1:r3 + 6, 289:293] = o3[r3 - 1:r3 + 6, 293:294]
    # Ryu Hosey -> Ryu Jose
    move(c2, o3, 170, 191, r3, 21, r2, 7)
    move(c2, o2, 47, 122, r2, 42, r2, 8); c2[r2 + 6, 21:42] = o2[r2 + 6, 118:119]
    # Zak Pilot -> Zaku Pilot
    z3 = top(o3, 3, 7, 18, 24)
    move(c3, o3, 19, 110, z3, 24, z3, 7)
    move(c3, o2, 14, 19, r2, 18, z3, 7)
    c3[z3 - 1:z3 + 6, 23:24] = o3[z3 - 1:z3 + 6, 19:20]
    save("CREDITS/CREDTXT2.TIM", c2); save("CREDITS/CREDTXT3.TIM", c3)

def history():
    short = [n for n in T if n.startswith("HIST") and n.endswith(("A", "B"))]
    long_ = [n for n in T if n.startswith("HIST") and n not in short]
    pics = {n: load(f"HISTORY/{n}.TIM") for n in short + long_}
    pool = [pics[n][:116] for n in short + long_]
    bs, n = clean(pool)
    bs = fill(bs, n < 1)
    bl = bs
    print("history: pixels without a clean source (interpolated):", int((n < 1).sum()))
    for n in short + long_:
        a = pics[n].copy()
        a[:116] = bs if n in short else bl
        x0, wmax = 12, 193               # inside the original text's area: the game redraws only that much when leaving
        size, pitch = 12, 12
        lines = wrap(T[n], size, wmax)
        if len(lines) > 8: pitch = 11
        if len(lines) > 9: size, pitch = 11, 10; lines = wrap(T[n], size, wmax)
        if len(lines) > 10: raise SystemExit(f"{n}: {len(lines)} lines")
        for i, l in enumerate(lines): text(a, x0, 12 + i * pitch, l, size, (255, 255, 255))
        save(f"HISTORY/{n}.TIM", a)
        print(n, len(lines), "lines at", size)
    return bs

if __name__ == "__main__":
    panel = history()
    chapters(panel); control(); options(); deaths(); title(); credits()
