#!/bin/bash
# Shared environment for the Rediscover Ainu pipeline.
# Source it (`. pipeline/env.sh`) or let each script fall back to its own defaults.
# Every script in pipeline/ works standalone: these are conveniences, not requirements.

# Resolve layout regardless of where the repo is cloned (and whether this is
# sourced from bash (BASH_SOURCE) or zsh, macOS's default shell ($0)).
_SELF="${BASH_SOURCE[0]:-$0}"
HERE="$(cd "$(dirname "$_SELF")" && pwd)"
export PIPELINE_DIR="${PIPELINE_DIR:-$HERE}"
export REPO_DIR="${REPO_DIR:-$(dirname "$PIPELINE_DIR")}"
export OUT_DIR="${OUT_DIR:-$REPO_DIR/build}"          # all generated artefacts land here (git-ignored)

# Blender — ALL 3D / simulation / rendering happens here (headless).
export BLENDER_BIN="${BLENDER_BIN:-/Applications/Blender.app/Contents/MacOS/Blender}"

# ffmpeg — MUX/ASSEMBLY ONLY. Two builds matter on macOS:
#  * FF_BIN        general encode/mux (any ffmpeg works; Homebrew's is fine)
#  * FF_DRAW_BIN   the film title uses drawtext -> needs a build with libfreetype.
#    The pilot used a standalone ffmpeg 9.0.1 build because Homebrew's ffmpeg 8.0.1
#    was built without drawtext. assemble.sh auto-detects; override to pin.
export FF_BIN="${FF_BIN:-ffmpeg}"
if [ -z "${FF_DRAW_BIN:-}" ]; then
  for cand in "$HOME/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg" "$(command -v ffmpeg 2>/dev/null)"; do
    if [ -n "$cand" ] && [ -x "$cand" ] && "$cand" -hide_banner -filters 2>/dev/null | grep -q drawtext; then
      export FF_DRAW_BIN="$cand"; break
    fi
  done
  if [ -z "${FF_DRAW_BIN:-}" ]; then
    echo "note: no ffmpeg with drawtext found — assemble.sh needs one for the film title."
    echo "      set FF_DRAW_BIN to a build with libfreetype (plain ffmpeg is fine for FF_BIN)."
  fi
fi

# Python used by the PIL/numpy compositing stages (system python3 had these in the pilot).
export PY_BIN="${PY_BIN:-python3}"

echo "pipeline env: PIPELINE_DIR=$PIPELINE_DIR"
echo "              REPO_DIR=$REPO_DIR  OUT_DIR=$OUT_DIR"
echo "              BLENDER_BIN=$BLENDER_BIN"
echo "              FF_BIN=$FF_BIN  FF_DRAW_BIN=${FF_DRAW_BIN:-<unset — assemble.sh will auto-detect>}"
