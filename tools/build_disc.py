"""Build test discs: NEW copies of the originals with the translation in. The originals are only read.
  python -X utf8 tools/build_disc.py NAME [1|2 ...]     -> test_NAME/WarForEarth_NAME_disc1.cue ...
Changed files (work/en/disc1, disc2: same paths as on the disc) are written in place and must keep their size.
The subtitle block goes into the blank sectors at the very end of track 1 (150 of them; not in the directory).
"""
import os, shutil, struct, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, moviesubs
from disc import Disc
from cdsector import fix_form1
SECTOR = 2352
BLOCK = {1: 191333, 2: 163820}
SPARE = 140
EXE = {1: "SLPS_008.15", 2: "SLPS_008.16"}

def msf(lba):
    a = lba + 150
    bcd = lambda v: (v // 10) << 4 | v % 10
    return bytes((bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2))

def build(name, n, log=print):
    out = os.path.join(paths.ROOT, "test_" + name)
    os.makedirs(out, exist_ok=True)
    stem = f"WarForEarth_{name}_disc{n}"
    t1, t2 = (os.path.join(out, f"{stem} (Track {t}).bin") for t in (1, 2))
    shutil.copyfile(paths.track(n), t1); shutil.copyfile(paths.track(n, 2), t2)
    for t in (t1, t2): os.chmod(t, 0o644)
    cue = open(paths.cue(n)).read()
    for t, p in ((1, t1), (2, t2)):
        cue = cue.replace(os.path.basename(paths.track(n, t)), os.path.basename(p))
    cp = os.path.join(out, stem + ".cue"); open(cp, "w").write(cue)
    where = {p.lstrip("/").split(";")[0]: (lba, size) for p, lba, size, d, _ in Disc(paths.track(n)).walk() if not d}
    files = {}
    base = os.path.join(paths.ROOT, "work", "en", f"disc{n}")
    for p in glob.glob(os.path.join(base, "**", "*.*"), recursive=True):
        files[os.path.relpath(p, base).replace("\\", "/")] = open(p, "rb").read()
    blk, _ = moviesubs.block()
    ns = len(blk) // 2048
    if ns > SPARE: raise SystemExit("subtitle block too big for the spare sectors")
    exe = bytearray(files.get(EXE[n]) or open(os.path.join(paths.files(n), EXE[n]), "rb").read())
    files[EXE[n]] = bytes(moviesubs.patch_exe(exe, BLOCK[n], ns))
    total = 0
    with open(t1, "r+b") as f:
        for p, data in sorted(files.items()):
            lba, size = where[p]
            if len(data) != size: raise SystemExit(f"{p}: size changed {size} -> {len(data)}")
            c = 0
            for k in range((size + 2047) // 2048):
                f.seek((lba + k) * SECTOR); s = bytearray(f.read(SECTOR)); new = data[k * 2048:(k + 1) * 2048]
                if s[24:24 + len(new)] != new:
                    s[24:24 + len(new)] = new; f.seek((lba + k) * SECTOR); f.write(fix_form1(s)); c += 1
            total += c; log(f"disc {n} {p}: {c} sectors")
        for k in range(ns):
            lba = BLOCK[n] + k
            f.seek(lba * SECTOR); s = bytearray(f.read(SECTOR)); assert not any(s[16:])
            s[12:16] = msf(lba); s[16:24] = bytes((0, 0, 0x89 if k == ns - 1 else 8, 0)) * 2
            s[24:2072] = blk[k * 2048:(k + 1) * 2048]
            f.seek(lba * SECTOR); f.write(fix_form1(s))
    log(f"disc {n}: subtitle block {ns} sectors; {total + ns} sectors changed")
    return cp

if __name__ == "__main__":
    for n in map(int, sys.argv[2:] or ["1", "2"]): print(build(sys.argv[1], n))
