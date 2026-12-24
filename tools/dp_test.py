"""Apply a release patch with the real Delta Patcher program to a temporary copy of the original track, compare with checksums.txt.
  dp_test.py DISC   (after Gatchaman PS2's deltapatcher_test.ps1)"""
import ctypes, glob, hashlib, os, shutil, subprocess, sys, time
from ctypes import wintypes as W
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
u = ctypes.windll.user32; CB = ctypes.WINFUNCTYPE(ctypes.c_bool, W.HWND, W.LPARAM)
u.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, ctypes.c_wchar_p]; u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
def text(h, cls=False):
    b = ctypes.create_unicode_buffer(300); (u.GetClassNameW if cls else u.GetWindowTextW)(h, b, 300); return b.value
def tops(pid):
    o = []
    def f(h, l):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h): o.append(h)
        return True
    u.EnumWindows(CB(f), 0); return o
def kids(h):
    o = []; u.EnumChildWindows(h, CB(lambda c, l: (o.append(c), True)[1]), 0); return o
n = int(sys.argv[1]); work = rf"D:\Claude\_warforearth_tmp\dp{n}"; os.makedirs(work, exist_ok=True)
copy = os.path.join(work, "copy.bin"); shutil.copyfile(paths.track(n), copy)
patch = glob.glob(glob.escape(os.path.join(paths.ROOT, "work", "release")) + f"/*Disc.{n}.*.xdelta")[0]
want = [l for l in open(os.path.join(paths.ROOT, "work", "release", "checksums.txt")) if l.startswith(f"Patched, disc {n},")][0].split("MD5 ")[1].strip()
p = subprocess.Popen([r"D:\Claude\Delta Patcher\DeltaPatcher.exe"], cwd=work)
try:
    for _ in range(40):
        time.sleep(0.5); k = [c for t in tops(p.pid) for c in kids(t)]
        ed = [c for c in k if text(c, True) == "Edit"]; ap = [c for c in k if text(c).replace("&", "") == "Apply patch"]
        vis = [c for c in ed if u.IsWindowVisible(c)]
        if len(vis) >= 2 and ap: break
    else: sys.exit("window not found: " + str([(text(c, True), text(c)) for c in k]))
    def rect(c): r = W.RECT(); u.GetWindowRect(c, ctypes.byref(r)); return r.top, r.left
    ed = sorted(vis, key=rect)      # upper box = original, lower = patch
    main = tops(p.pid); u.SendMessageW(ed[0], 0xC, 0, copy); u.SendMessageW(ed[1], 0xC, 0, patch); time.sleep(1)
    u.PostMessageW(ap[0], 0xF5, 0, 0)
    for _ in range(100):
        time.sleep(0.5); d = [t for t in tops(p.pid) if t not in main]; s = [text(c) for t in d for c in kids(t) if text(c, True) == "Static" and text(c)]
        if s: print("Delta Patcher says:", s); break
finally: p.kill(); p.wait()
got = hashlib.md5(open(copy, "rb").read()).hexdigest(); print("disc", n, "IDENTICAL" if got == want else "DIFFERENT", got, os.listdir(work)); shutil.rmtree(work)
