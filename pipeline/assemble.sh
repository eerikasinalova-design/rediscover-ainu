#!/bin/bash
# Full-scene film assembly: title -> toast -> box place -> hologram reveal -> carve finale.
# Copied verbatim from the pilot (scratch/assemble.sh, 2026-11-26); paths + durations are
# parameterised with the pilot values as defaults.
#
# ffmpeg here is MUX/ASSEMBLY ONLY: it cuts, cross-fades, scales and mixes ready-made
# videos (PixVerse shots, keyed hologram comp, Blender carve render) and audio.
# It generates no visual content itself.
#
# Usage: assemble.sh <holo_source.mp4> <out.mp4> [lang EN|JP]
#
# NOTE ON drawtext: the title lower-third needs an ffmpeg build with --enable-libfreetype.
# The pilot used a standalone ffmpeg 9.0.1 build for this. Set FF_DRAW_BIN to such a
# build; if unset, we try the known pilot path, then PATH `ffmpeg` (and drawtext will
# fail with a clear error if the build lacks it).
#
# Env overrides:
#   SHOT_TOAST        toast shot mp4          (default: $PIPELINE_DIR/assets_input/pixverse/shot_toast.mp4)
#   SHOT_BOX          box-placement shot mp4  (default: $PIPELINE_DIR/assets_input/pixverse/shot_box.mp4)
#   CARVE_FINAL_EN/JP finished carve films    (default: $OUT_DIR/carve_final_{LANG}.mp4)
#   TOWN_SFX          town ambience mp3       (default: $PIPELINE_DIR/assets_input/vo_sfx_el/town.mp3)
#   OUT_DIR           output root             (default: <repo>/build)
#   FF_DRAW_BIN       ffmpeg with drawtext    (default: auto-detect, see above)
#   TITLE_FONT        .ttf for the title      (default: macOS Georgia; override elsewhere)
#   D_TOAST/D_BOX/D_HOLO/XF1/XF2      shot durations / cross-fade lengths (pilot: 5.0/6.0/8.6/0.8/0.8)
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
PIPELINE_DIR="${PIPELINE_DIR:-$HERE}"
REPO_DIR="${REPO_DIR:-$(dirname "$PIPELINE_DIR")}"
OUT_DIR="${OUT_DIR:-$REPO_DIR/build}"

if [ "$#" -lt 2 ]; then
  echo "usage: assemble.sh <holo_source.mp4> <out.mp4> [lang EN|JP]" >&2
  exit 2
fi

SHOT_TOAST="${SHOT_TOAST:-$PIPELINE_DIR/assets_input/pixverse/shot_toast.mp4}"
SHOT_BOX="${SHOT_BOX:-$PIPELINE_DIR/assets_input/pixverse/shot_box.mp4}"
TOWN="${TOWN_SFX:-$PIPELINE_DIR/assets_input/vo_sfx_el/town.mp3}"

HOLO="$1"; OUT="$2"; LANG_="${3:-EN}"
if [ "$LANG_" = "JP" ]; then
  FIN="${CARVE_FINAL_JP:-$OUT_DIR/carve_final_JP.mp4}"
else
  FIN="${CARVE_FINAL_EN:-$OUT_DIR/carve_final_EN.mp4}"
fi
TONE="$TOWN"

for f in "$SHOT_TOAST" "$SHOT_BOX" "$HOLO" "$FIN" "$TONE"; do
  if [ ! -f "$f" ]; then
    echo "MISSING $f — check the stage that produces it or set its env var" \
         "(SHOT_TOAST / SHOT_BOX / CARVE_FINAL_EN / CARVE_FINAL_JP / TOWN_SFX)" >&2
    exit 1
  fi
done

if [ -z "${FF_DRAW_BIN:-}" ]; then
  if [ -x "$HOME/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg" ]; then
    FF="$HOME/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg"
  else
    FF="$(command -v ffmpeg || true)"
    if [ -z "$FF" ]; then
      echo "ERROR: no ffmpeg on PATH and FF_DRAW_BIN unset — install ffmpeg or set FF_DRAW_BIN to a build with drawtext" >&2
      exit 3
    fi
  fi
else
  FF="$FF_DRAW_BIN"
fi
# drawtext capability check — also applies to an explicitly set FF_DRAW_BIN
if ! "$FF" -hide_banner -filters 2>/dev/null | grep -q drawtext; then
  echo "ERROR: ffmpeg at $FF lacks drawtext; set FF_DRAW_BIN to a build with libfreetype" >&2
  exit 3
fi

# title font (macOS default; override TITLE_FONT elsewhere)
TITLE_FONT="${TITLE_FONT:-/System/Library/Fonts/Supplemental/Georgia.ttf}"
if [ ! -f "$TITLE_FONT" ]; then
  echo "MISSING $TITLE_FONT — set TITLE_FONT to a .ttf on this system" >&2
  exit 1
fi

# durations
D_TOAST="${D_TOAST:-5.0}"; D_BOX="${D_BOX:-6.0}"; D_HOLO="${D_HOLO:-8.6}"; XF1="${XF1:-0.8}"; XF2="${XF2:-0.8}"
# cross-fade offsets via awk (bc is absent on many Linux distros and a failed
# $(...|bc) substitution would silently kill the script under set -e)
off1=$(awk -v a="$D_TOAST" -v b="$XF1" 'BEGIN{printf "%.3f", a-b}')
off2=$(awk -v a="$D_TOAST" -v b="$D_BOX" -v c="$XF1" -v d="$XF2" 'BEGIN{printf "%.3f", a+b-c-d}')
off3=$(awk -v a="$D_TOAST" -v b="$D_BOX" -v c="$D_HOLO" -v d="$XF1" -v e="$XF2" 'BEGIN{printf "%.3f", a+b+c-d-2*e}')
"$FF" -y -loglevel error \
  -i "$SHOT_TOAST" \
  -i "$SHOT_BOX" \
  -i "$HOLO" \
  -i "$FIN" \
  -i "$TONE" \
  -filter_complex "\
[0:v]trim=0:$D_TOAST,setpts=PTS-STARTPTS,fps=24,scale=1920:1080,setsar=1,\
drawtext=fontfile=$TITLE_FONT:text='Rediscover Ainu':fontsize=88:fontcolor=0xF5EBDD:shadowx=3:shadowy=3:shadowcolor=black@0.65:x=(w-text_w)/2:y=h*0.74:alpha='if(lt(t,0.6),0,if(lt(t,1.4),(t-0.6)/0.8,if(gt(t,$D_TOAST-0.8),max(0,($D_TOAST-t)/0.8),1)))',\
drawtext=fontfile=$TITLE_FONT:text='A kappa legend, carved live at your table':fontsize=32:fontcolor=0xE8C96A:shadowx=2:shadowy=2:shadowcolor=black@0.65:x=(w-text_w)/2:y=h*0.74+104:alpha='if(lt(t,1.0),0,if(lt(t,1.8),(t-1.0)/0.8,if(gt(t,$D_TOAST-0.8),max(0,($D_TOAST-t)/0.8),1)))'[t0];\
[1:v]trim=0:$D_BOX,setpts=PTS-STARTPTS,fps=24,scale=1920:1080,setsar=1[t1];\
[2:v]fps=24,scale=1920:1080,setsar=1[t2];\
[3:v]fps=24,scale=1920:1080,setsar=1[t3];\
[t0][t1]xfade=transition=fade:duration=$XF1:offset=$off1[x1];\
[x1][t2]xfade=transition=fade:duration=$XF2:offset=$off2[x2];\
[x2][t3]xfade=transition=fade:duration=$XF2:offset=$off3[v];\
[4:a]atrim=0:20,afade=t=out:st=18:d=2,volume=0.5,aloop=loop=-1:size=2e9[amb];\
[3:a]anull[fin];\
[amb][fin]acrossfade=d=1:c1=tri:c2=tri,atrim=0:200[a]" \
  -map "[v]" -map "[a]" \
  -c:v libx264 -preset medium -crf 19 -pix_fmt yuv420p \
  -c:a aac -b:a 192k \
  "$OUT"
echo "DONE $OUT"
