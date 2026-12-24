"""Run a disc in OUR OWN copy of DuckStation (D:\\Claude\\_warforearth_tmp\\duckstation), following a list of steps.
  python -X utf8 -I tools/ds.py DISC.cue OUTDIR [--speed N] [--state FILE.sav] [--log] STEP...
Steps: at:SECONDS | wait:SECONDS | key:NAME[:HOLDMS] | shot:NAME | save  (names: cross circle square triangle start select up down
left right). --speed N: CD reads and seeks N times faster. Keys go to that window only (posted messages).
"""
import ctypes, ctypes.wintypes as W, glob, os, shutil, subprocess, sys, time
DS = r"D:\Claude\_warforearth_tmp\duckstation"
EXE = os.path.join(DS, "duckstation-qt-x64-ReleaseLTCG.exe")
KEYS = dict(cross=0x4B, circle=0x4C, square=0x4A, triangle=0x49, start=0x0D, select=0x08, up=0x57, down=0x53, left=0x41, right=0x44,
            f12=0x7B, swap=0x77)
u = ctypes.windll.user32
PROC = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)

def windows(pid):
    out = []
    def child(h, l): out.append(h); return True
    cb2 = PROC(child)
    def top(h, l):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h): out.append(h); u.EnumChildWindows(h, cb2, 0)
        return True
    u.EnumWindows(PROC(top), 0); return out

def key(pid, name, ms=350):
    vk = KEYS[name]; sc = u.MapVirtualKeyW(vk, 0); hs = windows(pid)
    for h in hs: u.PostMessageW(W.HWND(h), 0x100, W.WPARAM(vk), W.LPARAM(1 | sc << 16))
    time.sleep(ms / 1000)
    for h in hs: u.PostMessageW(W.HWND(h), 0x101, W.WPARAM(vk), W.LPARAM(1 | sc << 16 | 3 << 30))

def main():
    a = sys.argv[1:]; disc, out = os.path.abspath(a[0]), os.path.abspath(a[1]); a = a[2:]
    speed = state = None; log = False; steps = []
    while a:
        x = a.pop(0)
        if x == "--speed": speed = int(a.pop(0))
        elif x == "--state": state = os.path.abspath(a.pop(0))
        elif x == "--log": log = True
        else: steps.append(x)
    os.makedirs(out, exist_ok=True)
    import msvcrt                               # one run at a time: all runs share DuckStation's screenshots folder
    lock = open(os.path.join(DS, "run.lock"), "w")
    while True:
        try: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1); break
        except OSError: time.sleep(0.5)
    ini = os.path.join(DS, "settings.ini"); base = ini + ".base"
    if not os.path.exists(base): shutil.copy(ini, base)
    t = open(base, encoding="utf8").read()
    if speed: t += f"\n[CDROM]\nReadSpeedup = {speed}\nSeekSpeedup = {speed}\n"
    if log: t += "\n[Logging]\nLogLevel = Dev\nLogToFile = true\n"
    open(ini, "w", encoding="utf8").write(t)
    cmd = [EXE, "-batch"] + (["-statefile", state] if state else []) + ["--", disc]
    p = subprocess.Popen(cmd, cwd=DS); t0 = time.time()
    try:
        for s in steps:
            f = s.split(":")
            if p.poll() is not None: print("DuckStation ended early"); break
            if f[0] == "at": time.sleep(max(0, t0 + float(f[1]) - time.time()))
            elif f[0] == "wait": time.sleep(float(f[1]))
            elif f[0] == "key": key(p.pid, f[1], int(f[2]) if len(f) > 2 else 350)
            elif f[0] == "shot":
                d = os.path.join(DS, "screenshots"); had = set(glob.glob(d + "/**/*.png", recursive=True))
                key(p.pid, "f12", 60); new = None
                for _ in range(20):
                    time.sleep(0.1); new = set(glob.glob(d + "/**/*.png", recursive=True)) - had
                    if new: break
                if new: time.sleep(0.25); shutil.move(new.pop(), os.path.join(out, f[1] + ".png"))
                else: print("no screenshot for", f[1])
            else: sys.exit("unknown step " + s)
    finally:
        for h in windows(p.pid): u.PostMessageW(W.HWND(h), 0x10, 0, 0)
        try: p.wait(15)
        except subprocess.TimeoutExpired: p.kill(); print("had to stop it")
    for f in glob.glob(os.path.join(DS, "savestates", "*resume*.sav")): shutil.move(f, os.path.join(out, "final.sav"))
    print("done", round(time.time() - t0, 1), "s")
main()
