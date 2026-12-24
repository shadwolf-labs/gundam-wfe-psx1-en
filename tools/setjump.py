"""TEST DISCS ONLY: make PLAY on the main menu start at any scene (patches our test copy in place).
  setjump.py TEST_disc1_track1.bin MOVIE SCENE FRAME     (MOVIE 5-6: disc 1; 8-11: the game asks for disc 2)"""
import struct, sys
p = sys.argv[1]; mv, sc, fr = map(int, sys.argv[2:5]); assert "test_" in p
f = open(p, "r+b"); lba = None
f.seek(0); d = None
sys.path.insert(0, "tools")
import disc
for e in disc.Disc(p).walk():
    if e[0].startswith("/SLPS_008"): lba = e[1]
def put(a, w):
    o = a - 0x80040000 + 0x800; f.seek((lba + o // 2048) * 2352 + 24 + o % 2048); f.write(struct.pack("<I", w))
n = 1 if mv < 8 else 3
put(0x80051AB4, 0x24080000 | n)                                   # addiu t0, zero, n (was lbu t0, $47(gp))
for a, v in zip((0x800481B4, 0x800481C4, 0x800481D0) if n == 1 else (0x80048200, 0x8004820C, 0x80048218), (mv, sc, fr)):
    put(a, 0x34020000 | v)
f.close(); print("start at movie", mv, "scene", sc)
