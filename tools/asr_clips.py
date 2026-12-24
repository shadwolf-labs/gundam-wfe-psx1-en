"""Short clips of every scripted line and of the unclear stretches, run through several Whisper models (one job at a time).
  asr_clips.py cut | run MODEL... | table > work/asr/clips.txt"""
import glob, os, subprocess, sys, time, wave, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, asr, asr_queue, script
from asrmerge import srt
MODELS = os.path.expanduser(r"~\Downloads\claude\Patlabor PSX\work\asr\models")      # anime, kotoba: read only
C = os.path.join(paths.ROOT, "work", "asr", os.environ.get("CLIPS", "clips")); W = os.path.join(paths.ROOT, "work", "audio", "wav")
EXTRA = {"PART1": [(27, 60), (87, 103), (114, 123), (134, 143), (148, 201), (209, 221), (242, 316), (333, 337)],
         "PART2": [(0, 34), (38, 59), (240, 247), (271, 281)], "PART3": [(99, 123), (186, 196), (204, 261), (264, 273), (293, 299), (312, 317)],
         "PART4": [(0, 16), (26, 52), (110, 116), (127, 132)], "PART5": [(0, 32), (40, 51), (63, 171), (213, 222), (235, 244), (299, 326)],
         "PART6": [(0, 25), (39, 43), (56, 72), (77, 120), (189, 235)], "PART7": [(0, 9), (28, 54), (74, 140), (148, 153), (256, 267), (278, 288)],
         "VEGAS": [(0, 69)], "BANKS": [(0, 94)], "OPENING": [(0, 13), (107, 115)]}
def cut():
    os.makedirs(C, exist_ok=True)
    for f in glob.glob(C + "/*.wav"): os.remove(f)
    n = 0
    for m in script.ORDER + ["BANKS"]:
        a = wave.open(os.path.join(W, ("PART4_d2" if m == "PART4" else m) + ".wav")); r = a.getframerate(); T = a.getnframes() / r; g = []
        for s, e, *_ in script.load(m):
            if g and s - g[-1][1] < 0.7 and e - g[-1][0] < 13: g[-1][1] = e
            else: g.append([s, e])
        for s, e in EXTRA.get(m, []):
            while s < e: g.append([s, min(e, s + 12)]); s += 11
        for s, e in g:
            s, e = max(0, s - 0.35), min(T, e + 0.35); a.setpos(int(s * r)); d = a.readframes(int((e - s) * r))
            o = wave.open(os.path.join(C, f"{m}_{s:06.2f}_{e:06.2f}.wav"), "wb"); o.setparams(a.getparams()); o.writeframes(d); o.close(); n += 1
    print(n, "clips")
FOCUS = {"PART1": [(48, 53), (51, 56), (53, 60), (55.5, 60.5), (97.5, 102.5), (99, 103), (191, 197), (194, 201), (197.5, 203.5), (201, 205.8), (205.2, 209.5), (212, 217), (223, 226.5)],
         "PART3": [(76.9, 80.6), (187.5, 193), (190.5, 195.5), (293, 298.5), (269, 275)],
         "PART5": [(102, 106), (102.5, 111.5), (105, 111), (130.8, 136.5), (131.5, 134), (133, 136.5), (142, 145), (144.5, 149), (142.3, 149), (50.6, 53.7), (221, 224),
                   (226, 229), (246, 249), (300.5, 307), (301.5, 306), (310, 314), (311.5, 317), (310, 317)],
         "PART6": [(55, 60), (75.3, 78.3), (83, 87), (98, 104), (188.5, 192), (165, 171.8)], "PART7": [(93.5, 97), (97.5, 100.3), (108, 111), (125, 127.3), (227.8, 230.6)]}
def focus():
    global C
    os.makedirs(C, exist_ok=True)
    for m, g in FOCUS.items():
        a = wave.open(os.path.join(W, m + ".wav")); r = a.getframerate()
        for s, e in g:
            a.setpos(int(s * r)); d = a.readframes(int((e - s) * r)); o = wave.open(os.path.join(C, f"{m}_{s:06.2f}_{e:06.2f}.wav"), "wb"); o.setparams(a.getparams()); o.writeframes(d); o.close()
def run(models):
    clips = sorted(os.path.basename(x) for x in glob.glob(C + "/*.wav"))
    for m in models:
        out = os.path.join(C, m); os.makedirs(out, exist_ok=True)
        for _ in range(500):
            todo = [c for c in clips if not os.path.exists(os.path.join(out, c[:-4] + ".srt"))]
            if not todo: break
            asr_queue.wait_slot(); print(time.strftime("%H:%M:%S"), m, len(todo), "to do", flush=True)
            cmd = [asr.EXE, *todo[:60], "--model", m, "--language", "Japanese", "--vad_filter", "False", "--output_format", "srt", "--output_dir", out,
                   "--beep_off", "--compute_type", "float16", "--condition_on_previous_text", "False"]
            if m in ("anime", "kotoba"): cmd += ["--model_dir", MODELS]
            if m == "anime":          # made for one short line at a time and without the prompt the program adds by itself
                cmd += ["--word_timestamps", "False", "--without_timestamps", "True", "--initial_prompt", "None", "--reprompt", "False",
                        "--no_repeat_ngram_size", "5", "--temperature_increment_on_fallback", "None", "--max_new_tokens", "120"]
            log = open(os.path.join(out, "log.txt"), "a", encoding="utf8"); p = subprocess.Popen(cmd, cwd=C, stdout=log, stderr=log); away = False
            for _ in range(3):
                time.sleep(4); r = subprocess.run(["powershell", "-NoProfile", "-Command", asr_queue.NEWEST], capture_output=True, text=True).stdout.split()
                if str(p.pid) in r[1:] and p.poll() is None: p.kill(); p.wait(); away = True; break
            if away: print("   gave way", flush=True); time.sleep(random.uniform(5, 20)); continue
            rc = p.wait(); print(time.strftime("%H:%M:%S"), m, "ended", rc, flush=True)
            left = [c for c in clips if not os.path.exists(os.path.join(out, c[:-4] + ".srt"))]
            if len(left) == len(todo): print("no progress, stopping", m); break
def table():
    ms = [os.path.basename(x) for x in sorted(glob.glob(C + "/*")) if os.path.isdir(x)]
    for w in sorted(glob.glob(C + "/*.wav"), key=lambda w: (script.ORDER + ["BANKS"]).index(os.path.basename(w).split("_")[0]) * 1000 + float(os.path.basename(w).split("_")[1])):
        n = os.path.basename(w)[:-4]; p, s, e = n.split("_"); print(f"== {p} {float(s):.1f}-{float(e):.1f}")
        for m in ms:
            f = os.path.join(C, m, n + ".srt")
            if os.path.exists(f): print(f"  {m[:9]:9} " + " / ".join(x[2] for x in srt(f)))
if __name__ == "__main__": {"cut": cut, "focus": focus, "run": lambda: run(sys.argv[2:]), "table": table}[sys.argv[1]]()
