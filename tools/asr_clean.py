"""Cleaned variants of the doubtful places for the voice models: work/asr/clean/<movie>_<start>_<end><variant>.wav
variants: a = noise reduced + voice band, b = a slowed to 85 %, c = only slowed, d = untouched"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths, asr
FF = os.path.join(os.path.dirname(asr.EXE), "ffmpeg.exe"); C = os.path.join(paths.ROOT, "work", "asr", "clean"); os.makedirs(C, exist_ok=True)
P = [("PART1", 55.0, 57.6), ("PART1", 70.0, 73.0), ("PART1", 200.9, 203.6), ("PART1", 205.4, 209.3), ("PART3", 190.7, 192.9), ("PART5", 131.6, 136.2),
     ("PART5", 226.5, 228.6), ("PART5", 302.7, 307.1), ("PART6", 165.2, 168.2), ("PART6", 165.2, 171.8)]
N = "highpass=f=120,lowpass=f=6000,afftdn=nr=18:nf=-30,dynaudnorm=f=150:g=7"
V = {"a": N, "b": N + ",atempo=0.85", "c": "atempo=0.85", "d": "anull"}
for m, s, e in P:
    for v, f in V.items():
        subprocess.run([FF, "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", os.path.join(paths.ROOT, "work", "audio", "wav", m + ".wav"),
                        "-af", f + ",adelay=300:all=1,apad=pad_dur=0.4", "-ar", "16000", "-ac", "1", os.path.join(C, f"{m}_{s:06.2f}_{e:06.2f}{v}.wav")], check=True)
print(len(os.listdir(C)))
