"""Make the xdelta patches (one per disc, for Track 1; Track 2 is unchanged) and check each by applying it to the original.
  python -X utf8 tools/release.py VERSION        -> work/release/   (nothing is published)"""
import hashlib, os, shutil, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_disc, paths, vcdiff
TITLE = "Gundam.0079.-.The.War.for.Earth.Japan.Disc.%d.Track.1"
REDUMP = {1: (450368016, "35544323", "c243764650a156e870c12d07c6dc3450"), 2: (385657440, "518A161E", "a246b8fd2257447aa5922b50eb99123e")}
def sums(b): return len(b), "%08X" % zlib.crc32(b), hashlib.md5(b).hexdigest()
def main():
    v = sys.argv[1]; assert not os.environ.get("WFE_SUBS"), "test subtitles are set"
    out = os.path.join(paths.ROOT, "work", "release"); os.makedirs(out, exist_ok=True); lines = []
    for n in (1, 2):
        src = open(paths.track(n), "rb").read(); assert sums(src) == REDUMP[n], "not the Redump dump"
        cue = build_disc.build("release", n, log=lambda s: None)
        tgt = open(cue[:-4] + " (Track 1).bin", "rb").read(); W = vcdiff.WIN
        patch = b"\xd6\xc3\xc4\x00\x00" + b"".join(vcdiff.window(src[o:o + W], tgt[o:o + W], o) for o in range(0, len(tgt), W))
        assert vcdiff.apply(src, patch) == tgt, "the patch does not reproduce the disc"
        name = (TITLE % n) + f".English.{v}.xdelta"; open(os.path.join(out, name), "wb").write(patch)
        print(f"{name}: {len(patch) / 1e6:.2f} MB; applied to the original it gives the translated disc")
        for t, b in (("Original", src), ("Patched", tgt)): lines.append("%s, disc %d, track 1: size %d, CRC32 %s, MD5 %s" % ((t, n) + sums(b)))
    open(os.path.join(out, "checksums.txt"), "w").write("\n".join(lines) + "\n")
    shutil.rmtree(os.path.join(paths.ROOT, "test_release"))
main()
