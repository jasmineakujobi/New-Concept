#!/usr/bin/env bash
# Study a reference video for a NEW style.   tools/analyze_reference.sh <instagram/tiktok/youtube url> <out_dir>
# Produces: reference.mp4, contact sheet (1 frame/sec), detail frames, scene-cut times, transcript.
set -euo pipefail
URL="$1"; OUT="$2"; HERE="$(cd "$(dirname "$0")/.." && pwd)"; mkdir -p "$OUT/frames"
yt-dlp -q -o "$OUT/reference.%(ext)s" -f "bv*+ba/b" --merge-output-format mp4 --write-info-json "$URL"
R="$OUT/reference.mp4"
ffmpeg -v error -y -i "$R" -vf "fps=1,scale=216:-1,tile=10x12" -frames:v 1 "$OUT/contact_sheet.jpg"
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$R")
for f in 0.08 0.2 0.35 0.5 0.65 0.8 0.92; do t=$(python3 -c "print(round($D*$f,2))"); ffmpeg -v error -y -ss $t -i "$R" -frames:v 1 -vf scale=540:-1 "$OUT/frames/at_$t.png"; done
ffmpeg -i "$R" -vf "select='gt(scene,0.25)',showinfo" -f null - 2>&1 | grep -o "pts_time:[0-9.]*" | cut -d: -f2 > "$OUT/scene_cuts.txt" || true
python3 "$HERE/pipeline/transcribe.py" "$R" "$OUT/transcript.json" > "$OUT/transcript.txt"
echo "cuts: $(wc -l < "$OUT/scene_cuts.txt") in ${D}s -> look at $OUT/contact_sheet.jpg and $OUT/frames/"
