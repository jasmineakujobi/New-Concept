"""Jump-cut edit list from measured silences + auto-detected picture area and face position.
usage: make_edl.py <job_dir>
reads  job/source.*, job/transcript.json, job/plan.json (optional "edit" settings)
writes job/build/edl.json
"""
import json, os, re, subprocess, sys, glob
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from common import load

job = sys.argv[1]
src = sorted(glob.glob(os.path.join(job, "source.*")))[0]
plan = load(os.path.join(job, "plan.json"), {})
ed = plan.get("edit", {})
os.makedirs(os.path.join(job, "build"), exist_ok=True)

dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]).decode())
words = [w for s in load(os.path.join(job, "transcript.json")) for w in s["words"]]

# ---- silences (quiet speakers: use a low threshold) ----
thr = ed.get("silence_db", -46)
mind = ed.get("min_pause", 0.28)
log = subprocess.run(["ffmpeg", "-i", src, "-af", f"silencedetect=n={thr}dB:d={mind}", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
sil, st = [], None
for m in re.finditer(r"silence_(start|end): ([0-9.]+)", log):
    if m[1] == "start":
        st = float(m[2])
    elif st is not None:
        sil.append((st, float(m[2])))
if st is not None and (not sil or sil[-1][0] != st):
    sil.append((st, dur))

PI, PO = ed.get("pad_in", 0.07), ed.get("pad_out", 0.12)
sp, prev = [], 0.0
for a, b in sil:
    if a > prev:
        sp.append([prev, a])
    prev = b
if prev < dur:
    sp.append([prev, dur])
sp = [[max(0, a - PI), min(dur, b + PO)] for a, b in sp if b - a > 0.1]
merged = []
for a, b in sp:
    if merged and a - merged[-1][1] < 0.1:
        merged[-1][1] = b
    else:
        merged.append([a, b])
first = words[0]["s"] - 0.12          # start on the first spoken word
last = words[-1]["e"] + 0.35
merged = [[max(a, first), min(b, last)] for a, b in merged if b > first + 0.2 and a < last]
# explicit removals from the plan, e.g. a retake: [[12.0, 14.5]] in source seconds
for ca, cb in ed.get("remove", []):
    nxt = []
    for a, b in merged:
        if cb <= a or ca >= b:
            nxt.append([a, b])
        else:
            if ca > a: nxt.append([a, ca])
            if cb < b: nxt.append([cb, b])
    merged = nxt

# drop pieces with no speech in them (rustles, breaths, mic bumps between takes)
if ed.get("drop_wordless", True):
    merged = [[a, b] for a, b in merged if any(a - 0.05 <= (w["s"] + w["e"]) / 2 <= b + 0.05 for w in words)]

# intentional silences: keep `keep` seconds of the pause after a phrase, e.g. {"after": "finish well", "keep": 3.5}
from common import find_phrase
for bt in ed.get("beats", []):
    try:
        i, j = find_phrase(words, bt["after"], bt.get("min_t", 0.0))
    except KeyError as ex:
        raise SystemExit(f"beat: {ex}")
    t = words[j]["e"]
    for k, (a, b) in enumerate(merged):
        if a - 0.05 <= t <= b + 0.6:
            nxt_a = merged[k + 1][0] if k + 1 < len(merged) else dur
            merged[k][1] = max(b, min(t + bt["keep"], nxt_a, dur))
            break

# ---- active picture (baked-in black bars) ----
log = subprocess.run(["ffmpeg", "-ss", str(first), "-i", src, "-t", "20", "-vf", "cropdetect=24:2:0", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
crops = re.findall(r"crop=(\d+):(\d+):(\d+):(\d+)", log)
vw, vh = map(int, subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                                           "stream=width,height", "-of", "csv=p=0:s=x", src]).decode().strip().split("x"))
if crops:
    from collections import Counter
    aw, ah, ax, ay = map(int, Counter(crops).most_common(1)[0][0])
else:
    aw, ah, ax, ay = vw, vh, 0, 0

# ---- face position (median of detections across the clip) ----
import cv2
cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
fx, fy, fs = [], [], []
for t in np.linspace(first + 0.5, min(last, dur) - 0.5, 14):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-f", "image2pipe",
                          "-vcodec", "png", "-"], capture_output=True).stdout
    img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
    if img is None:
        continue
    faces = cas.detectMultiScale(img, 1.1, 6, minSize=(vw // 8, vw // 8))
    if len(faces):
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])
        fx.append(x + w / 2); fy.append(y + h / 2); fs.append(h)
face = {"cx": float(np.median(fx)) if fx else ax + aw / 2,
        "cy": float(np.median(fy)) if fy else ay + ah * 0.4,
        "h": float(np.median(fs)) if fs else ah * 0.2}

out = {"source": src, "duration": dur, "segments": [{"a": round(a, 3), "b": round(b, 3)} for a, b in merged],
       "src_size": [vw, vh], "active": {"w": aw, "h": ah, "x": ax, "y": ay}, "face": face}
json.dump(out, open(os.path.join(job, "build", "edl.json"), "w"), indent=1)
tot = sum(b - a for a, b in merged)
print(f"{len(merged)} segments, {dur:.1f}s -> {tot:.1f}s | active {aw}x{ah}+{ax}+{ay} | face {face['cx']:.0f},{face['cy']:.0f} ({len(fx)} hits)")
