"""Test plan that starts the game at any scene (from captures/menu1/menu.sstate):
  mkjump.py MOVIE SCENE FRAME INJECT.lua NSHOTS STEP [button@frame ...] > plan.lua
MOVIE: index in the movie table (5-6 need disc 1 in the drive, 8-11 disc 2). SCENE/FRAME: scene number and its last frame."""
import sys
mv, sc, fr = map(int, sys.argv[1:4]); inj = sys.argv[4]; ns, st = int(sys.argv[5]), int(sys.argv[6])
n, a = (1, (0x800481B4, 0x800481C4, 0x800481D0)) if mv < 8 else (3, (0x80048200, 0x8004820C, 0x80048218))
print(f'local t = dofile("{inj}")')
print(f"t[#t+1]={{frame=20, poke=0x80081B03, value={n}, size=1}}")
for x, v in zip(a, (mv, sc, fr)): print(f"t[#t+1]={{frame=20, poke={x}, value={v}, size=2}}")
print('t[#t+1]={frame=60, press="CIRCLE", hold=25}')
for b in sys.argv[7:]: k, f = b.split("@"); print(f't[#t+1]={{frame={f}, press="{k}", hold=10}}')
for i in range(1, ns + 1): print(f't[#t+1]={{frame={150 + i * st}, shot="s{i:02d}"}}')
print(f"t[#t+1]={{frame={160 + ns * st}, quit=true}}\nreturn t")
