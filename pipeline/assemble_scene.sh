#!/usr/bin/env bash
# Assemble the full 3D-scene experience film:
#   3D izakaya scene (toast -> cabinet -> hologram)  xfade  carve_final (174 s story)
# Usage: assemble_scene.sh <scene.mp4> <carve_final.mp4> <ambience.mp3> <out.mp4> [EN|JP|SK]
# Env: FF_DRAW_BIN (ffmpeg with drawtext), XF (crossfade s, default 0.8)
set -euo pipefail
SCENE="$1"; CARVE="$2"; AMB="$3"; OUT="$4"; LANG_T="${5:-EN}"
XF="${XF:-0.8}"
FF="${FF_DRAW_BIN:-$(command -v ffmpeg)}"

scene_dur=$("$FF" -i "$SCENE" 2>&1 | awk -F': ' '/Duration/{split($2,a,","); gsub(/,|\r/,"",a[1]); print a[1]; exit}' || true)
scene_dur=$(awk -F: -v t="$scene_dur" '{printf "%.2f", $1*3600 + $2*60 + $3}')
scene_dur=${scene_dur:-36}
echo "scene duration: $scene_dur"

TITLE_COLOR="0xF5EBDD"
if [ "$LANG_T" = "JP" ]; then
  TITLE="アイヌの伝説 ー 江渡貝のカッパ"
else
  TITLE="Rediscover Ainu - The Kappa of Jozankei"
fi

"$FF" -y -loglevel error \
  -i "$SCENE" -i "$CARVE" -i "$AMB" \
  -filter_complex "
  [0:v]drawtext=text='$TITLE':fontcolor=$TITLE_COLOR:fontsize=40:box=1:boxcolor=black@0.35:boxborderw=18:x=(w-text_w)/2:y=h-110:enable='lt(t,5)',format=yuv420p[v0];
  [1:v]scale=1280:720,format=yuv420p[v1];
  [v0][v1]xfade=transition=fade:duration=$XF:offset=$(echo "$scene_dur - $XF" | bc)[vx];
  [2:a]atrim=0:$(echo "$scene_dur + 2" | bc),volume=0.9,afade=t=out:st=$(echo "$scene_dur - 1" | bc):d=2[amb];
  [1:a][amb]amix=inputs=2:duration=first:dropout_transition=0,volume=1.4[a]
  " \
  -map "[vx]" -map "[a]" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "WROTE $OUT"
