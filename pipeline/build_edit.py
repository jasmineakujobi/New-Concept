"""FFmpeg edit: jump cuts + reframe to 9:16 + alternating punch-ins + emphasis zooms + grade + voice chain.
usage: build_edit.py <job_dir> <preset.json>
writes job/build/edit.mov (frame-exact, 30fps) and job/build/timing.json (caption timing in output time)
"""
import json, math, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, t_of

job, preset_path = sys.argv[1], sys.argv[2]
B = os.path.join(job, "build")
E = load(os.path.join(B, "edl.json"))
plan = load(os.path.join(job, "plan.json"), {})
P = load(preset_path)
ed = plan.get("edit", {})
FPS = 30
words_src = [w for s in load(os.path.join(job, "transcript.json")) for w in s["words"]]
segs = E["segments"]


def src2out(x):
    """map a source time to output time, snapping times inside a cut to the nearest edge"""
    t, best = 0.0, None
    for s in segs:
        a, b = s["a"], s["b"]
        if a <= x <= b:
            return t + x - a
        for edge, val in ((a, t), (b, t + b - a)):
            if best is None or abs(x - edge) < best[0]:
                best = (abs(x - edge), val)
        t += b - a
    return best[1]


wo = [{"w": w["w"], "s": src2out(w["s"]), "e": src2out(w["e"])} for w in words_src]

# ---- emphasis windows (output time) ----
EMPH = []
for em in ed.get("emphasis", []):
    a = t_of(wo, em["from"]) - 0.12
    b = t_of(wo, em["to"], after=a, edge="end") + 0.1
    EMPH.append((a, b))
splits = sorted({x for w in EMPH for x in w})

# ---- shots: segments split at emphasis edges ----
shots, t = [], 0.0
for s in segs:
    a, b = s["a"], s["b"]
    t0, t1 = t, t + b - a
    pts = [t0] + [x for x in splits if t0 + 0.05 < x < t1 - 0.05] + [t1]
    for j in range(len(pts) - 1):
        shots.append({"a": a + pts[j] - t0, "b": a + pts[j + 1] - t0, "t0": pts[j]})
    t = t1

# ---- cut rhythm: break long takes into ~N-second shots at word gaps (one-camera stand-in for fast B-roll cutting) ----
MAXS = ed.get("max_shot", P.get("max_shot"))
if MAXS:
    gaps = sorted((words_src[i]["e"] + words_src[i + 1]["s"]) / 2 for i in range(len(words_src) - 1))
    out = []
    for sh in shots:
        a, b, t0 = sh["a"], sh["b"], sh["t0"]
        while b - a > MAXS * 1.5:
            cand = [g for g in gaps if a + MAXS * 0.7 <= g <= min(b - 0.6, a + MAXS * 1.4)]
            if not cand:
                break
            g = min(cand, key=lambda x: abs(x - (a + MAXS)))
            out.append({"a": a, "b": g, "t0": t0}); t0 += g - a; a = g
        out.append({"a": a, "b": b, "t0": t0})
    shots = out

Z = ed.get("zoom", P.get("zoom", [1.0, 1.10, 1.20]))   # [wide, tight, emphasis]
alt = 1 if ed.get("open_tight", True) else 0
for sh in shots:
    mid = sh["t0"] + (sh["b"] - sh["a"]) / 2
    if any(w0 <= mid <= w1 for w0, w1 in EMPH):
        sh["z"] = Z[2]
    else:
        sh["z"] = Z[1] if alt else Z[0]
        alt ^= 1
for k in range(1, len(shots)):            # no zoom flashes on slivers
    if shots[k]["b"] - shots[k]["a"] < 0.35:
        shots[k]["z"] = shots[k - 1]["z"]

# ---- reframe geometry ----
A, F = E["active"], E["face"]
if A["w"] / A["h"] > 9 / 16:
    CH = A["h"]; CW = int(CH * 9 / 16) // 2 * 2
else:
    CW = A["w"]; CH = int(CW * 16 / 9) // 2 * 2
bx = min(max(F["cx"] - CW / 2, A["x"]), A["x"] + A["w"] - CW)
head_r = ed.get("face_y", 0.40)            # face centre at 40% of frame height: tight, little headroom
by = min(max(F["cy"] - CH * head_r, A["y"]), A["y"] + A["h"] - CH)
rel = (F["cy"] - by) / CH

fc = [f"[0:v]fps={FPS},setpts=N/{FPS}/TB[src]", f"[src]split={len(shots)}" + "".join(f"[s{k}]" for k in range(len(shots)))]
cat = []
for k, sh in enumerate(shots):
    fa = math.ceil(sh["a"] * FPS - 1e-6); fb = math.ceil(sh["b"] * FPS - 1e-6)
    sh["fa"], sh["n"] = fa, fb - fa
    z = sh["z"]
    w = int(round(CW / z / 2) * 2); h = int(round(CH / z / 2) * 2)
    x = int(min(max(F["cx"] - w / 2, A["x"]), A["x"] + A["w"] - w))
    y = int(min(max(F["cy"] - h * rel, A["y"]), A["y"] + A["h"] - h))
    a, b = fa / FPS, fb / FPS
    fc.append(f"[s{k}]trim=start_frame={fa}:end_frame={fb},setpts=PTS-STARTPTS,crop={w}:{h}:{x}:{y},"
              f"scale=1080:1920:flags=lanczos,setsar=1[v{k}]")
    fc.append(f"[0:a]atrim={a:.5f}:{b:.5f},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,"
              f"afade=t=out:st={max(0, b - a - 0.015):.3f}:d=0.015[a{k}]")
    cat.append(f"[v{k}][a{k}]")
fc.append("".join(cat) + f"concat=n={len(shots)}:v=1:a=1[vc][ac]")
g = P.get("grade", "eq=contrast=1.06:saturation=1.12:gamma=0.98,colorbalance=rm=0.025:bm=-0.03")
fc.append(f"[vc]{g},format=yuv420p[vo]")
fc.append("[ac]highpass=f=80,afftdn=nf=-28,acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=2[ao]")
open(os.path.join(B, "edit_fc.txt"), "w").write(";\n".join(fc))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", E["source"], "-filter_complex_script", os.path.join(B, "edit_fc.txt"),
                "-map", "[vo]", "-map", "[ao]", "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-r", str(FPS),
                "-c:a", "pcm_s16le", os.path.join(B, "edit.mov")], check=True)

# ---- frame-exact caption timing ----
T = 0
for sh in shots:
    sh["T0"] = T / FPS; sh["A"] = sh["fa"] / FPS; T += sh["n"]
DUR = T / FPS


def mp(x):
    best = None
    for sh in shots:
        b = sh["A"] + sh["n"] / FPS
        if sh["A"] <= x <= b:
            return sh["T0"] + x - sh["A"]
        for edge, val in ((sh["A"], sh["T0"]), (b, sh["T0"] + sh["n"] / FPS)):
            if best is None or abs(x - edge) < best[0]:
                best = (abs(x - edge), val)
    return best[1]


fixes = plan.get("fixes", {})
ow = []
def kept(a, b):
    """True if the word [a, b] overlaps kept footage by >= 60 ms (whisper often stretches words over pauses)"""
    need = min(0.06, max(0.01, (b - a) * 0.5))
    return any(min(b, sh["A"] + sh["n"] / FPS) - max(a, sh["A"]) >= need for sh in shots)


for w in words_src:
    if not kept(w["s"], w["e"]):   # word was cut (edit.remove / retake): no caption for it
        continue
    a, b = mp(w["s"]), mp(w["e"])
    if b <= a + 0.05:
        b = a + 0.12
    txt = w["w"]
    core = txt.strip(".,?!")
    if core in fixes:
        txt = txt.replace(core, fixes[core])
    for fa in plan.get("fix_at", []):        # one-off fix for a single word: {"at": source_seconds, "to": "His"}
        if abs(w["s"] - fa["at"]) < 0.15:
            txt = fa["to"]
    if not txt.strip(".,?! "):          # a fix to "" drops a misheard word from the captions
        continue
    ow.append({"w": txt, "s": round(a, 3), "e": round(b, 3)})
for i in range(1, len(ow)):
    ow[i]["s"] = max(ow[i]["s"], ow[i - 1]["s"] + 0.02)
json.dump({"words": ow, "duration": DUR, "shots": [{"t": s["T0"], "z": s["z"]} for s in shots]},
          open(os.path.join(B, "timing.json"), "w"), indent=1)
print(f"{len(shots)} shots, {T} frames = {DUR:.2f}s | base crop {CW}x{CH}")
