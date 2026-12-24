"""Test helper: write the current subtitle block to work/block.bin and print Lua plan steps that put it (and the two
hooks) into a state of an older build, without rebuilding the disc: python -X utf8 tools/inject.py > work/inject.lua"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moviesubs as m, paths
d, l = m.block()
p = os.path.join(paths.ROOT, "work", "block.bin"); open(p, "wb").write(d)
_, _, jf, slot, js = struct.unpack_from("<5I", b"\0\0\0\0" + d)
print("return {")
print(f'  {{frame=2, load="{p.replace(chr(92), "/")}", addr={m.RES}}},')
for a, v in ((m.HOOK_FRAME, jf), (m.HOOK_FRAME + 4, slot), (m.HOOK_STRIP, js)):
    print(f"  {{frame=2, poke={a}, value={v}, size=4}},")
print("}")
