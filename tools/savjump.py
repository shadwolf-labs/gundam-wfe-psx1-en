"""Test helper: copy a DuckStation save made at the main menu so that PLAY starts at a given scene.
  savjump.py IN.sav OUT.sav MOVIE SCENE FRAME"""
import struct, sys
d = bytearray(open(sys.argv[1], "rb").read()); mv, sc, fr = map(int, sys.argv[3:6])
exe = open("work/disc1/SLPS_008.15", "rb").read()
k = exe[0x800 + 0x8150:0x800 + 0x81B0]; i = d.find(k); assert i >= 0 and d.find(k, i + 1) < 0
base = i - 0x48150
def put(a, w): struct.pack_into("<I", d, base + (a & 0x1FFFFF), w)
n = 1 if mv < 8 else 3
put(0x80051AB4, 0x24080000 | n)
for a, v in zip((0x800481B4, 0x800481C4, 0x800481D0) if n == 1 else (0x80048200, 0x8004820C, 0x80048218), (mv, sc, fr)): put(a, 0x34020000 | v)
open(sys.argv[2], "wb").write(d)
