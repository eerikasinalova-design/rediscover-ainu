#!/usr/bin/env bash
# Assemble the full 3D-scene experience film:
#   3D izakaya scene (toast -> cabinet -> hologram)  xfade  carve_final (174 s story)
# Usage: assemble_scene.sh <scene.mp4> <carve_final.mp4> [ambience.mp3] <out.mp4> [EN|JP|SK]
#   (ambience defaults to $TOWN_SFX, then $PIPELINE_DIR/assets_input/vo_sfx_el/town.mp3)
# Env: FF_DRAW_BIN (ffmpeg with drawtext), XF (crossfade s, default 0.8),
#      TITLE_COLOR / TITLE (title text overrides)
set -euo pipefail
if [ "$#" -lt 3 ]; then
  echo "usage: assemble_scene.sh <scene.mp4> <carve_final.mp4> [ambience.mp3] <out.mp4> [EN|JP|SK]" >&2
  exit 2
fi
HERE="$(cd "$(dirname "$0")" && pwd)"
PIPELINE_DIR="${PIPELINE_DIR:-$HERE}"
SCENE="$1"; CARVE="$2"
if [ "$#" -ge 4 ]; then
  AMB="$3"; OUT="$4"; LANG_T="${5:-EN}"
else
  AMB="${TOWN_SFX:-$PIPELINE_DIR/assets_input/vo_sfx_el/town.mp3}"; OUT="$3"; LANG_T="${4:-EN}"
fi
XF="${XF:-0.8}"
FF="${FF_DRAW_BIN:-$(command -v ffmpeg || true)}"
if [ -z "$FF" ]; then
  echo "ERROR: no ffmpeg on PATH and FF_DRAW_BIN unset — install ffmpeg or set FF_DRAW_BIN" >&2
  exit 3
fi
# drawtext capability check (the title lower-third needs it)
if ! "$FF" -hide_banner -filters 2>/dev/null | grep -q drawtext; then
  echo "ERROR: ffmpeg at $FF lacks drawtext; set FF_DRAW_BIN to a build with libfreetype" >&2
  exit 3
fi

for f in "$SCENE" "$CARVE" "$AMB"; do
  if [ ! -f "$f" ]; then
    echo "MISSING $f — build the 3D scene first (scene/build_full_scene.py range mode) / run mux_carve_final.sh / set TOWN_SFX" >&2
    exit 1
  fi
done

scene_dur=$("$FF" -i "$SCENE" 2>&1 | awk -F': ' '/Duration/{split($2,a,","); gsub(/,|\r/,"",a[1]); print a[1]; exit}' || true)
# parse "HH:MM:SS.xx" in a BEGIN block — without one, awk would block on stdin
# and print nothing (the original script silently fell back to 36 every run)
scene_dur=$(awk -v t="$scene_dur" 'BEGIN{split(t, p, ":"); printf "%.2f", p[1]*3600 + p[2]*60 + p[3]}')
if [ -z "$scene_dur" ] || awk -v d="$scene_dur" 'BEGIN{exit !(d <= 0)}'; then
  echo "ERROR: could not read a duration from $SCENE (got '$scene_dur') — is it a valid video?" >&2
  exit 1
fi
echo "scene duration: $scene_dur"

TITLE_COLOR="${TITLE_COLOR:-0xF5EBDD}"
if [ "$LANG_T" = "JP" ]; then
  TITLE="アイヌの伝説 ー 江渡貝のカッパ"
else
  TITLE="Rediscover Ainu - The Kappa of Jozankei"
fi

# arithmetic via awk (bc is absent on many Linux distros; a failed $(...|bc)
# substitution silently kills this script under set -e)
off=$(awk -v d="$scene_dur" -v x="$XF" 'BEGIN{printf "%.2f", d-x}')
amb_len=$(awk -v d="$scene_dur" 'BEGIN{printf "%.2f", d+2}')
fade_st=$(awk -v d="$scene_dur" 'BEGIN{printf "%.2f", d-1}')

"$FF" -y -loglevel error \
  -i "$SCENE" -i "$CARVE" -i "$AMB" \
  -filter_complex "
  [0:v]drawtext=text='$TITLE':fontcolor=$TITLE_COLOR:fontsize=40:box=1:boxcolor=black@0.35:boxborderw=18:x=(w-text_w)/2:y=h-110:enable='lt(t,5)',format=yuv420p[v0];
  [1:v]scale=1280:720,format=yuv420p[v1];
  [v0][v1]xfade=transition=fade:duration=$XF:offset=$off[vx];
  [2:a]atrim=0:$amb_len,volume=0.9,afade=t=out:st=$fade_st:d=2[amb];
  [1:a][amb]amix=inputs=2:duration=first:dropout_transition=0,volume=1.4[a]
  " \
  -map "[vx]" -map "[a]" -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p \
  -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "WROTE $OUT"
