#!/bin/bash
# Encode the debris-composited carve frames to MP4 and mux the mixed narration on top
# -> carve_final_{EN,JP}.mp4 (the 174 s finale used as input 4 of ../assemble.sh).
#
# Exact pilot commands (2026-11-25/26, sapporo-installation/render). ffmpeg is
# mux/assembly ONLY — the frames come from Blender, the audio from the ElevenLabs mix
# (vo/mix_el.py). Note the JP track is padded (apad) because it is ~7 s shorter than
# the video; both are then trimmed to exactly 174.208333 s = 4181 frames @ 24 fps.
#
# Env overrides:
#   OUT_DIR   output root (default: <repo>/build); reads  $OUT_DIR/carve_frames/vo_debris
#             and         $OUT_DIR/vo_el_{EN,JP}.wav ; writes $OUT_DIR/carve_final_{EN,JP}.mp4
#   FF_BIN    ffmpeg binary (default: ffmpeg on PATH)
#   CRF       x264 quality  (default: 18 — the value used for the shipped films)
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PIPELINE_DIR="${PIPELINE_DIR:-$HERE}"
REPO_DIR="${REPO_DIR:-$(dirname "$PIPELINE_DIR")}"
OUT_DIR="${OUT_DIR:-$REPO_DIR/build}"
FF="${FF_BIN:-ffmpeg}"
CRF="${CRF:-18}"
VD="$OUT_DIR/carve_frames/vo_debris"
DUR="174.208333"

command -v "$FF" >/dev/null 2>&1 || { echo "ERROR: ffmpeg '$FF' not found — set FF_BIN to a ffmpeg binary" >&2; exit 3; }

for f in "$VD/c0001.png" "$OUT_DIR/vo_el_EN.wav" "$OUT_DIR/vo_el_JP.wav"; do
  [ -f "$f" ] || { echo "missing input: $f (run carve render + vo/mix_el.py first)" >&2; exit 1; }
done

"$FF" -y -loglevel error -framerate 24 -start_number 1 -i "$VD/c%04d.png" \
  -c:v libx264 -pix_fmt yuv420p -crf "$CRF" -preset medium "$OUT_DIR/carve_vo_debris.mp4"

"$FF" -y -loglevel error -i "$OUT_DIR/carve_vo_debris.mp4" -i "$OUT_DIR/vo_el_EN.wav" \
  -map 0:v -map 1:a -c:v copy -af "atrim=0:$DUR" -c:a aac -b:a 192k "$OUT_DIR/carve_final_EN.mp4"
"$FF" -y -loglevel error -i "$OUT_DIR/carve_vo_debris.mp4" -i "$OUT_DIR/vo_el_JP.wav" \
  -map 0:v -map 1:a -c:v copy -af "apad,atrim=0:$DUR" -c:a aac -b:a 192k "$OUT_DIR/carve_final_JP.mp4"

echo "DONE $OUT_DIR/carve_final_EN.mp4 $OUT_DIR/carve_final_JP.mp4"
