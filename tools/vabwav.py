"""Decode every sample of a .VAB sound bank to WAV (to hear whether it holds speech). vabwav.py FILE.VAB OUTDIR [rate]"""
import struct, sys, os, wave
F = [(0, 0), (60, 0), (115, -52), (98, -55), (122, -60)]
def adpcm(d):
    o = []; a = b = 0
    for p in range(0, len(d) - 15, 16):
        s, f = d[p] & 15, min(d[p] >> 4, 4)
        for q in d[p + 2:p + 16]:
            for n in (q & 15, q >> 4):
                v = (n - 16 if n > 7 else n) << 12 >> min(s, 12)
                v += (a * F[f][0] + b * F[f][1] + 32) >> 6
                v = max(-32768, min(32767, v)); b, a = a, v; o.append(v)
        if d[p + 1] & 1: break
    return o
d = open(sys.argv[1], "rb").read(); out = sys.argv[2]; rate = int(sys.argv[3]) if len(sys.argv) > 3 else 22050
assert d[:4] == b"pBAV"
ps, ts, vs = struct.unpack_from("<HHH", d, 18)
t = 32 + 2048 + 512 * ps
sizes = [x * 8 for x in struct.unpack_from("<256H", d, t)]; p = t + 512
n = os.path.basename(sys.argv[1])[:-4]
print(n, "programs", ps, "tones", ts, "samples", vs, "header end", p, "data", sum(sizes), "file", len(d))
for i in range(1, vs + 1):
    s = adpcm(d[p:p + sizes[i]]); p += sizes[i]
    w = wave.open(os.path.join(out, f"{n}_{i:02d}.wav"), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(struct.pack(f"<{len(s)}h", *s)); w.close(); print(f"  {i:02d} {len(s)/rate:.2f}s", end="")
print()
