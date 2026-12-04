#!/usr/bin/env bash
# One command per video.   ./reel.sh jobs/<name> [preset]
#   jobs/<name>/source.mov|mp4   your raw clip
#   jobs/<name>/plan.json        the storyboard (Claude writes it; see MASTER_PROMPT.md)
# Stage 1 (no plan yet): transcribes and stops.  Stage 2: edit -> graphics -> render -> final.mp4
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
JOB="$(cd "$1" && pwd)"; B="$JOB/build"; mkdir -p "$B"
PRESET="${2:-$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('preset','jfa-brand'))" "$JOB/plan.json" 2>/dev/null || echo jfa-brand)}"
PJ="$HERE/presets/$PRESET.json"; [ -f "$PJ" ] || { echo "no preset $PRESET"; exit 1; }
HF="npx --yes hyperframes@0.10.15"

[ -f "$JOB/transcript.json" ] || { echo "== transcribe"; python3 "$HERE/pipeline/transcribe.py" "$(ls "$JOB"/source.* | head -1)" "$JOB/transcript.json"; }
[ -f "$JOB/plan.json" ] || { echo "Transcript ready: $JOB/transcript.json. Now write plan.json (MASTER_PROMPT.md, step 3) and run again."; exit 0; }

echo "== cut list";   python3 "$HERE/pipeline/make_edl.py" "$JOB"
echo "== edit";       python3 "$HERE/pipeline/build_edit.py" "$JOB" "$PJ"
echo "== graphics";   python3 "$HERE/pipeline/build_overlay.py" "$JOB" "$PJ"
( cd "$B/overlay" && $HF lint 2>&1 | grep -E "error\(s\)" || true )
echo "== render overlay ($PRESET)"
( cd "$B/overlay" && $HF render --format mov -o "$B/overlay.mov" --quiet 2>&1 | grep -v -i -E "telemetry|non-blocking" | tail -2 )
echo "== composite + loudness"
MI=$(ffmpeg -hide_banner -i "$B/edit.mov" -af loudnorm=I=-14:TP=-1.0:LRA=9:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p' \
  | python3 -c "import json,sys;d=json.load(sys.stdin);print(f\"measured_I={d['input_i']}:measured_TP={d['input_tp']}:measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}:offset={d['target_offset']}\")")
ffmpeg -v error -y -i "$B/edit.mov" -i "$B/overlay.mov" -filter_complex \
  "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];[0:a]loudnorm=I=-14:TP=-1.0:LRA=9:$MI:linear=true,aresample=48000[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -r 30 -c:a aac -b:a 192k -movflags +faststart "$JOB/final.mp4"
ffmpeg -v error -y -i "$JOB/final.mp4" -vf "fps=1/2,scale=216:-1,tile=9x4" -frames:v 1 "$JOB/contact_sheet.jpg"
ffmpeg -hide_banner -i "$JOB/final.mp4" -af ebur128=peak=true -f null - 2>&1 | grep -E "^\s+(I:|Peak:)"
echo "DONE -> $JOB/final.mp4  (check $JOB/contact_sheet.jpg)"
