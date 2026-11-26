#!/bin/bash
# Sample the carve render into the hologram image-sequence used inside the
# Pepper's-ghost cabinet (Blender scene track: scene/build_full_scene.py).
#
# Exact pilot command (2026-11-25): take the debris-composited carve render,
# start at frame 1440 (t=60 s — after the sketch settles), keep every 7th frame
# (~392 frames out of the 2742 remaining), scale to 512x683 (panel aspect),
# write as h%03d.png starting at h001.
#
# ffmpeg here is a frame resampler/mux ONLY — no content generation.
#
# Usage: sample_holo_seq.sh            (all defaults below)
#        SRC_FRAMES=... OUT_DIR=... sample_holo_seq.sh
#
# Env overrides:
#   SRC_FRAMES   input PNG sequence dir (default: $OUT_DIR/carve_frames/vo_debris)
#   OUT_DIR      pipeline output root   (default: <repo>/build)
#   HOLO_SEQ_DIR output dir for h%03d   (default: /tmp/holo_seq)
#   START_FRAME  first input frame      (default: 1440)
#   STEP         keep every Nth frame   (default: 7)
#   W / H        output size            (default: 512 / 683)
#   FF_BIN       ffmpeg binary          (default: ffmpeg on PATH)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
PIPELINE_DIR="${PIPELINE_DIR:-$(dirname "$HERE")}"
REPO_DIR="${REPO_DIR:-$(dirname "$PIPELINE_DIR")}"
OUT_DIR="${OUT_DIR:-$REPO_DIR/build}"
SRC_FRAMES="${SRC_FRAMES:-$OUT_DIR/carve_frames/vo_debris}"
HOLO_SEQ_DIR="${HOLO_SEQ_DIR:-/tmp/holo_seq}"
START_FRAME="${START_FRAME:-1440}"
STEP="${STEP:-7}"
W="${W:-512}"
H="${H:-683}"
FF="${FF_BIN:-ffmpeg}"

mkdir -p "$HOLO_SEQ_DIR"
# clear only this script's own output pattern (h*.png) so stale files from a
# previous run can't be mistaken for fresh output
rm -f "$HOLO_SEQ_DIR"/h*.png
"$FF" -y -loglevel error \
  -start_number "$START_FRAME" -i "$SRC_FRAMES/c%04d.png" \
  -vf "select='not(mod(n\,$STEP))',scale=$W:$H" \
  -fps_mode vfr "$HOLO_SEQ_DIR/h%03d.png"

N=$(ls "$HOLO_SEQ_DIR" | wc -l | tr -d ' ')
echo "SAMPLED $N frames -> $HOLO_SEQ_DIR/h%03d.png"
