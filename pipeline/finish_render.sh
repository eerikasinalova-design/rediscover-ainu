#!/bin/bash
# Watcher: wait for the Blender carve render to finish (4181 PNGs + tips_vo.json),
# then run the debris compositor and encode the two carve MP4s.
#
# Copied from the pilot (scratch/finish_render.sh). This is orchestration only:
# the frames are rendered by Blender (carve/build_carve.py), the debris by PIL
# (debris/overlay_debris.py); ffmpeg here only encodes frame sequences to MP4.
#
# Run it in a separate terminal AFTER starting `carve/build_carve.py -- render 1 4181 vo`,
# or skip the watcher and run the debris + encode steps manually once the render is done.
#
# Env overrides:
#   OUT_DIR    pipeline output root (default: <repo>/build)
#   FF_BIN     ffmpeg binary        (default: ffmpeg on PATH)
#   PY_BIN     python for the debris compositor (default: python3)
#   POLL_S     poll interval        (default: 60)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
PIPELINE_DIR="${PIPELINE_DIR:-$HERE}"
REPO_DIR="${REPO_DIR:-$(dirname "$PIPELINE_DIR")}"
OUT_DIR="${OUT_DIR:-$REPO_DIR/build}"
FF="${FF_BIN:-ffmpeg}"
PY="${PY_BIN:-python3}"
POLL_S="${POLL_S:-60}"

# fail BEFORE polling if the tools are missing (otherwise the watcher would sit
# through the whole render only to die at the encode step)
command -v "$FF" >/dev/null 2>&1 || { echo "ERROR: ffmpeg '$FF' not found — set FF_BIN to an ffmpeg binary" >&2; exit 3; }
command -v "$PY" >/dev/null 2>&1 || { echo "ERROR: python '$PY' not found — set PY_BIN (needs numpy + Pillow)" >&2; exit 3; }

BASE="$OUT_DIR/carve_frames"
VO="$BASE/vo"
VD="$BASE/vo_debris"
LOG="$BASE/finish_render.log"
echo "$(date '+%H:%M:%S') watcher started" >> "$LOG"

while true; do
  N=$(ls "$VO"/c*.png 2>/dev/null | wc -l | tr -d ' ')
  if [[ "$N" -ge 4181 && -f "$BASE/tips_vo.json" ]]; then
    # also make sure blender is no longer writing (tips_vo.json is written last)
    echo "$(date '+%H:%M:%S') render complete: $N frames + tips_vo.json" >> "$LOG"
    break
  fi
  sleep "$POLL_S"
done

sleep 5
echo "$(date '+%H:%M:%S') running overlay_debris.py" >> "$LOG"
"$PY" "$PIPELINE_DIR/debris/overlay_debris.py" >> "$LOG" 2>&1
OVRC=$?
echo "$(date '+%H:%M:%S') overlay exit=$OVRC frames=$(ls "$VD"/c*.png 2>/dev/null | wc -l | tr -d ' ')" >> "$LOG"

if [[ "$OVRC" -eq 0 ]]; then
  R="$OUT_DIR"
  echo "$(date '+%H:%M:%S') encoding clean" >> "$LOG"
  "$FF" -y -framerate 24 -i "$VO/c%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 17 -preset medium "$R/carve_vo_clean.mp4" >> "$LOG" 2>&1
  echo "$(date '+%H:%M:%S') clean exit=$?" >> "$LOG"
  echo "$(date '+%H:%M:%S') encoding debris" >> "$LOG"
  "$FF" -y -framerate 24 -i "$VD/c%04d.png" -c:v libx264 -pix_fmt yuv420p -crf 17 -preset medium "$R/carve_vo_debris.mp4" >> "$LOG" 2>&1
  echo "$(date '+%H:%M:%S') debris exit=$?" >> "$LOG"
  echo "$(date '+%H:%M:%S') ALL DONE" >> "$LOG"
else
  echo "$(date '+%H:%M:%S') OVERLAY FAILED - mp4 encode skipped" >> "$LOG"
fi
