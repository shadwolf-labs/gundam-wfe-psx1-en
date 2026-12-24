"""Subtitles that cross a scene boundary of the game's scene table (a branch may jump there). scenecheck.py"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script
SC = {"PART1": (0, 28, 26270), "PART2": (28, 35, 76861), "PART3": (35, 63, 119020), "PART4": (66, 70, 32), "PART5": (70, 91, 24551),
      "PART6": (91, 109, 73510), "PART7": (109, 127, 108781)}
r = open("captures/play1/p1.ram", "rb").read()
for n, (a, b, base) in SC.items():
    cut = {}
    for i in range(a, b):
        lba, end = struct.unpack_from("<IH", r, 0xF3D20 + 20 * i)
        cut.setdefault((lba - base) / 150, []).append(f"start of {i}"); cut.setdefault(end / 15, []).append(f"end of {i}")
    for s, e, who, ja, en in script.load(n):
        if not en: continue
        for c, w in sorted(cut.items()):
            if s + 0.07 < c < e - 0.07: print(f"{n} {s}-{e} crosses {c:.2f} ({', '.join(w)}): {en}")
