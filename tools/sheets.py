"""Picture sheets of a movie, straight from the original disc image (read only): one frame every STEP seconds, with its time.
  python -X utf8 tools/sheets.py NAME DISC [step] [cols]  -> work/sheets/NAME_k.png"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, disc
from PIL import Image, ImageDraw
n, dn = sys.argv[1], int(sys.argv[2]); step = float(sys.argv[3]) if len(sys.argv) > 3 else 2
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 8
W, H = 200, 100
out = os.path.join(paths.ROOT, "work", "sheets"); os.makedirs(out, exist_ok=True)
tmp = os.path.join(out, n + ".raw")
if not os.path.exists(tmp):
    d = disc.Disc(paths.track(dn, 1)); lba, size = None, None
    for f in d.walk():
        if f[0].upper().split(";")[0].endswith("/" + n + ".STR"): lba, size = f[1], f[2]
    k = (size + 2047) // 2048
    with open(paths.track(dn, 1), "rb") as f:
        f.seek(lba * 2352)
        cmd = [paths.FFMPEG, "-v", "error", "-f", "psxstr", "-i", "-", "-an", "-vf", f"fps={1/step},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", tmp]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for _ in range(0, k, 512): p.stdin.write(f.read(2352 * min(512, k - _)))
            p.stdin.close()
        except (BrokenPipeError, OSError): pass
        p.wait()
r = open(tmp, "rb").read(); fs = W * H * 3; N = len(r) // fs; per = cols * 9
for s in range(0, N, per):
    m = min(per, N - s); S = Image.new("RGB", (W * cols, (H + 11) * ((m + cols - 1) // cols)))
    g = ImageDraw.Draw(S)
    for i in range(m):
        x, y = W * (i % cols), (H + 11) * (i // cols)
        S.paste(Image.frombytes("RGB", (W, H), r[(s + i) * fs:(s + i + 1) * fs]), (x, y + 11)); g.text((x + 2, y), f"{(s+i)*step:.0f}s", fill=(255, 255, 0))
    S.save(os.path.join(out, f"{n}_{s//per}.png"))
print(n, N, "frames")
os.remove(tmp)
