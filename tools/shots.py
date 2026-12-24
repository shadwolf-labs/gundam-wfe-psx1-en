"""Contact sheet of a run's screenshots: shots.py DIR [cols] [prefix] -> DIR/sheet.png"""
import sys, glob, os
from PIL import Image
d = sys.argv[1]; c = int(sys.argv[2]) if len(sys.argv) > 2 else 6; pre = sys.argv[3] if len(sys.argv) > 3 else ""
f = [x for x in sorted(glob.glob(f"{d}/{pre}*.png")) if os.path.basename(x) != "sheet.png"]
W = Image.new("RGB", (320 * c, 240 * ((len(f) + c - 1) // c)))
for i, x in enumerate(f): W.paste(Image.open(x).convert("RGB").crop((0, 0, 320, 240)), (320 * (i % c), 240 * (i // c)))
W.save(d + "/sheet.png"); print(len(f))
