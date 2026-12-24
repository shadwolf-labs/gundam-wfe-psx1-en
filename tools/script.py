"""The master script: script/movies/NAME.txt, one line per subtitle:   start | end | who | Japanese | English
(seconds in the movie file; "#" = comment; English may start with [box], \\n = line break; empty English = not subtitled, for the record)
  python -X utf8 tools/script.py          check everything, write script/movies.json and script/WarForEarth_script.xlsx
Pictures: script/pictures.json (English) + script/pictures_ja.json (Japanese)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, subfont, moviesubs
ORDER = ["OPENING", "PART1", "PART2", "PART3", "PART4", "PART5", "PART6", "PART7", "VEGAS"]
S = os.path.join(paths.ROOT, "script")

def load(n):
    p = os.path.join(S, "movies", n + ".txt"); out = []
    if not os.path.exists(p): return out
    for k, l in enumerate(open(p, encoding="utf8"), 1):
        l = l.rstrip("\n")
        if not l.strip() or l.startswith("#"): continue
        f = [x.strip() for x in l.split("|")]
        if len(f) != 5: raise SystemExit(f"{n} line {k}: {len(f)} fields: {l}")
        out.append([float(f[0]), float(f[1]), f[2], f[3], f[4]])
    return out

def main():
    subs, bad = {}, 0
    for n in ORDER:
        r = load(n); e0 = 0
        for s, e, who, ja, en in r:
            if not en: continue
            t = en.replace("[box]", "").replace("\\n", " ")
            cps = len(t) / (e - s)
            if s < e0 - 0.001: print(n, s, "overlaps the one before"); bad += 1
            if any(ord(c) > 126 for c in t): print(n, s, "not plain ASCII:", t); bad += 1
            if cps > 19: print(f"  {n} {s}: fast, {cps:.0f} letters/s: {t}")
            if e - s < 0.9: print(f"  {n} {s}: short, {e - s:.1f} s: {t}")
            e0 = e
        subs[n] = [[s, e, en.replace("\\n", "\n")] for s, e, _, _, en in r if en]
    if bad: raise SystemExit(f"{bad} errors")
    json.dump({k: v for k, v in subs.items() if v}, open(moviesubs.SUBS, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    wb = Workbook(); ws = wb.active; ws.title = "Movies"
    ws.append(["Movie", "Start (s)", "End (s)", "Speaker", "Japanese", "English"])
    for n in ORDER:
        for s, e, who, ja, en in load(n): ws.append([n, s, e, who, ja, en.replace("[box]", "").replace("\\n", "\n") or "(not subtitled)"])
    w2 = wb.create_sheet("Pictures"); w2.append(["Picture file", "Where", "Japanese", "English"])
    T = json.load(open(os.path.join(S, "pictures.json"), encoding="utf8"))
    pj = os.path.join(S, "pictures_ja.json"); J = json.load(open(pj, encoding="utf8")) if os.path.exists(pj) else {}
    where = lambda k: "Main menu > History" if k.startswith(("HIST", "CHAP")) else "Main menu > Options" if k.startswith("OPT") else "Game over screen" if k.startswith("DEATH") else ""
    for k, v in T.items():
        j = J.get(k, "")
        if isinstance(v, list):
            for i, x in enumerate(v): w2.append([k, where(k), j[i] if i < len(j) else "", x])
        else: w2.append([k, where(k), j, v.replace("\\n", "\n")])
    for w, ww in ((ws, (10, 9, 9, 18, 60, 60)), (w2, (14, 22, 60, 60))):
        for c, x in zip("ABCDEF", ww): w.column_dimensions[c].width = x
        for c in w[1]: c.font = Font(bold=True)
        for r in w.iter_rows(min_row=2):
            for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
        w.freeze_panes = "A2"
    wb.save(os.path.join(S, "WarForEarth_script.xlsx"))
    d = moviesubs.block()[0]
    print({k: len(v) for k, v in subs.items() if v}, "block", len(d), "bytes")
if __name__ == "__main__": main()
