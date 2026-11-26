# Rediscover Ainu — reproducible generation pipeline

Everything that produced the films in `assets/videos/` lives here. Two kinds of stage
exist, and the distinction is honest and strict:

- **SCRIPTED** — a command you can run from a shell. Deterministic given its inputs.
- **MCP-SERVICE** — an AI service call (Hyper3D Rodin, PixVerse, ElevenLabs). These
  cannot be scripted from bash; for each one this README documents the tool name and
  the exact parameters used in the pilot, so the call can be replayed from an MCP
  client (or the shipped pilot outputs reused instead).

Content-generation honesty rule used throughout this project:
**ffmpeg is mux/assembly only.** All 3D, simulation and rendering happens in Blender
(headless). ffmpeg never generates picture content — it cuts, scales, cross-fades,
keys-free composites ready-made frames/videos and mixes audio.

## Layout

```
pipeline/
├── env.sh                      shared env vars (BLENDER_BIN, FF_BIN, OUT_DIR, ...)
├── carve/build_carve.py        SCRIPTED  Blender: carve sim build + frame render + tips JSON
├── debris/overlay_debris.py    SCRIPTED  PIL: wood-chip sprites composited at tool tips (seed 42)
├── vo/build_el.py              MCP-SERVICE  ElevenLabs narration clips + SFX (pilot outputs shipped)
├── vo/mix_el.py                SCRIPTED  ffmpeg: mix clips + SFX -> vo_el_{EN,JP}.wav + timeline_el.json
├── holo/sample_holo_seq.sh     SCRIPTED  ffmpeg: carve frames -> /tmp/holo_seq/h%03d.png (512x683)
├── holo/holo_keying.py         SCRIPTED  PIL+ffmpeg: edge-key the carve into a cyan ghost -> holoG_test.mp4
├── scene/build_full_scene.py   SCRIPTED  Blender: 3D restaurant scene w/ hologram plane (shipped final-cut track)
├── mux_carve_final.sh          SCRIPTED  ffmpeg: debris frames -> MP4, mux narration -> carve_final_{EN,JP}.mp4
├── finish_render.sh            SCRIPTED  watcher: after the carve render, run debris + encodes
├── assemble.sh                 SCRIPTED  ffmpeg: title + toast + box + hologram + carve finale (PixVerse-shot chain)
├── assemble_scene.sh           SCRIPTED  ffmpeg: 3D-scene clip x carve finale -> full_scene_{EN,JP}.mp4 (the shipped final cut)
└── assets_input/               pilot input assets (see "Input assets" below), ~103 MB
```

Generated artefacts land in `OUT_DIR` (default `<repo>/build`, git-ignored).

## Prerequisites

- **Blender 5.x headless** — pilot used `/Applications/Blender.app/Contents/MacOS/Blender` (5.3.0). Set `BLENDER_BIN` if elsewhere.
- **ffmpeg** — any recent build for encode/mux (`FF_BIN`). `assemble.sh` additionally needs a build **with drawtext** (`FF_DRAW_BIN`); Homebrew ffmpeg 8.0.1 lacked it in the pilot, which is why a standalone 9.0.1 build was used.
- **Python 3** with `numpy` + `Pillow` (`PY_BIN`, default `python3`).
- **awk** (used by the assemblers for xfade offsets) — POSIX, present everywhere.
- MCP services only if you regenerate AI assets: Hyper3D Rodin, PixVerse, ElevenLabs.

## Environment variables

| Var | Meaning | Default |
|---|---|---|
| `BLENDER_BIN` | Blender executable | `/Applications/Blender.app/Contents/MacOS/Blender` |
| `FF_BIN` | ffmpeg for encode/mux | `ffmpeg` on PATH |
| `FF_DRAW_BIN` | ffmpeg **with drawtext** (film title) | auto-detected in `assemble.sh` |
| `OUT_DIR` | output root for everything generated | `<repo>/build` |
| `SRC_FRAMES` | carve frame dir consumed by a stage | stage-specific (`$OUT_DIR/carve_frames/vo` or `/vo_debris`) |
| `RODIN_GLB` | carve source relief | `pipeline/assets_input/rodin/base_basic_pbr.glb` |
| `MODELS_DIR` | character/cabinet GLBs (scene track) | `<repo>/assets/models` |
| `HOLO_SEQ_DIR` | sampled hologram frames for the 3D scene | `/tmp/holo_seq` |
| `ORNAMENT` | cabinet ornament mask (scene track) | `pipeline/assets_input/ornament_pattern1.png` |
| `RANGE_DIR` | scene-render frame output dir | `$OUT_DIR/scene_frames` |
| `CLIPS_DIR` / `SFX_DIR` | ElevenLabs clips / SFX beds | `pipeline/assets_input/vo_clips_el` / `vo_sfx_el` |
| `PLATE` / `SPILL` | hologram comp base still / light-spill PNG | `pipeline/assets_input/pixverse/…` |
| `FFPROBE_BIN` | ffprobe binary (duration probing) | `ffprobe` on PATH |
| `PY_BIN` | python for the PIL/numpy stages | `python3` |
| `CRF` | carve-final x264 quality | `18` |
| `SHOT_TOAST` / `SHOT_BOX` | PixVerse shots for `assemble.sh` | `pipeline/assets_input/pixverse/…` |
| `CARVE_FINAL_EN` / `CARVE_FINAL_JP` | finished carve films for the assemblers | `$OUT_DIR/carve_final_{LANG}.mp4` |
| `TOWN_SFX` | town ambience bed for both assemblers | `pipeline/assets_input/vo_sfx_el/town.mp3` |
| `TITLE_FONT` | title `.ttf` for `assemble.sh` | macOS Georgia (override on other OSes) |

Every script also understands `PIPELINE_DIR` / `REPO_DIR` (both auto-derived from the
script location) and exposes a handful of stage-specific knobs (seeds, durations,
keying constants) — see the header comment of each script. All defaults equal the
pilot values, so plain invocations reproduce the pilot.

## Stage-by-stage

### 0. Legend & scripts (MCP-SERVICE, already done — texts shipped)
Legend research and the bilingual script are human/AI-authored content, committed in
`pipeline/vo/build_el.py` (the exact 14-segment EN/JP narration with gaps) and
documented in `docs/research-ainu-carving.md`. No tool call needed to re-run the pipeline.

### 1. 3D assets — Hyper3D Rodin (MCP-SERVICE, outputs shipped)
The kappa relief board that the carve sim sculpts, the Pepper's-ghost cabinet and the
five rigged characters were generated with Rodin and exported as GLB.

- **Tool:** `mcp__hyper3d_rodin__rodin_generate` (image-to-3D), then
  `mcp__hyper3d_rodin__rodin_get_result` to fetch GLBs; characters/cabinet were re-processed
  with `mcp__hyper3d_rodin__rodin_generate_rigging` (`bone_template: "human_ActorCore"`,
  `geometry_file_format: "glb"`, optional `animation_preset` list from
  `rodin_list_animation_catalog(category: "human")`).
- Pilot references: relief workspace `https://hyper3d.ai/workspace/rodin/3b9a2586-975d-4b0e-89b1-ee2e74d5870b`.
- **Shipped:** the exact carve input `assets_input/rodin/base_basic_pbr.glb` (34 MB) and,
  in `assets/models/`, `cabinet_wood.glb` + `character_guest_*.glb` + `character_waitress.glb`.

You do NOT need Rodin to re-run anything below — those GLBs are committed.

### 2. Carve simulation — Blender (SCRIPTED)
```bash
cd pipeline
$BLENDER_BIN -b -P carve/build_carve.py -- build          # ~2 min -> $OUT_DIR/carve/carve_scene.blend + carve_fields.npz
$BLENDER_BIN -b -P carve/build_carve.py -- smoke 1,1200,3900   # optional 3-frame sanity render
$BLENDER_BIN -b -P carve/build_carve.py -- render 1 4181 vo    # ~2 h at ~35 frames/min (1080x1440 PNGs)
```
- `build` imports the Rodin relief, flattens it into a wood board, and precomputes the
  whole subtractive carve (contour level-set grooves t=12–56 s, baseline opening
  t=56–84 s, invisible-tool serpentine deepening t=84–162 s, margin trim t=150–160 s)
  into `carve_fields.npz`. All timings derive from the EN voiceover length
  (TOTAL = 174.24 s @ 24 fps = 4181 frames).
- `render` writes `carve_frames/vo/c0001..c4181.png` and `carve_frames/tips_vo.json`
  (per-frame tool-tip positions in camera-normalised coordinates + carve-activity
  fraction — the debris choreography's single source of truth).
- Deterministic: region seeds, noise fields and jitter use fixed RNG seeds
  (20261125 / 7 / 9 / 11), so a re-run reproduces the pilot's motion.

### 3. Wood-chip debris — PIL compositor (SCRIPTED)
```bash
python3 debris/overlay_debris.py        # vo/ + tips_vo.json -> vo_debris/ (deterministic, seed 42)
```
- Spawns/recolors/composites chips from the 11 approved sprites
  (`assets_input/wood_debris/`) exactly at the tool tips; no debris after t=163 s
  (the final hold stays clean). Physics (gravity/spin/fade) is simulated sequentially,
  so frames must be processed in order.
- Tip → pixel mapping: `x = vx*1080`, `y = (1-vy)*1440` (`PX_PER_M=560` sets sprite scale).

### 4. Voiceover — ElevenLabs (MCP-SERVICE; pilot clips shipped, mix is scripted)
Generation (only if you want new voices; requires ElevenLabs credentials):
```bash
python3 vo/build_el.py all        # needs the `elevenlabs` CLI (or equivalent MCP calls)
```
- **Tool (pilot):** ElevenLabs `text-to-speech` (`eleven_v3` model, voices
  George/Akashi narrators + Charlie/Akira for the son, stability 0.45, similarity 0.75,
  style 0.35, speed 1.02–1.08) and `text-to-sound-effects` (`eleven_text_to_sound_v2`)
  — see the exact prompts/voice IDs inside `vo/build_el.py`. Equivalent MCP calls are
  `mcp__elevenlabs__*` TTS/TTS-SFX tools with the same parameters.
- **Fallback (honesty note):** no ElevenLabs key was configured locally; the shipped
  `assets_input/vo_clips_el/*.mp3` (28 clips) + `vo_sfx_el/*.mp3` are the actual pilot
  outputs. A generic TTS (e.g. OpenAI) can synthesise placeholder narration from the
  same texts, but then re-run `mix_el.py` and expect different timings.

Mixing (fully offline):
```bash
python3 vo/mix_el.py              # -> $OUT_DIR/vo_el_{EN,JP}.wav + timeline_el.json (EN 174.24 s / JP 167.4 s)
```

### 5. Carve finale MP4s (SCRIPTED)
```bash
bash mux_carve_final.sh           # debris frames -> carve_vo_debris.mp4, mux narration -> carve_final_{EN,JP}.mp4
```
ffmpeg muxes the Blender render with the mixed VO (`-c:v copy`, audio aac 192k,
trimmed to exactly 174.208333 s = 4181 frames @ 24 fps; JP is padded first).

### 6. Hologram — Pepper's-ghost element keying (SCRIPTED)
Two independent consumers of the carve render, both scripted:

**(a) Film track — keyed ghost over a VFX plate** (this is what shipped in `full_scene_*.mp4`):
```bash
python3 holo/holo_keying.py
# reads  $OUT_DIR/carve_frames/vo (clean render, frames 1440..3913 every 16th)
# writes $OUT_DIR/holo/holoG/h*.png (cyan edge-keyed element)
#        $OUT_DIR/holo/posG_frames/p*.png (positioned on 1920x1080 canvas)
#        $OUT_DIR/holo/posG.mp4 (fade in/out + film grain, 8.6 s @24fps)
#        $OUT_DIR/holo/holoG_test.mp4 (screen-blend over plate_natural.png + spill3.png)
```
The key (`key_element` recipe): `edge = |luma − GaussianBlur(6)| / 0.11`, soft-edge
raised-cosine mask × vertical falloff, 4° tilt, glow bloom, cyan ramp
(10,20,30)→(80,225,255). The plate (`plate_natural.png`, a PixVerse still of the open
box) and the light-spill gradient (`spill3.png`, procedurally regenerated if missing)
come from `assets_input/pixverse/`.

**(b) 3D scene track — in-cabinet image sequence:**
```bash
bash holo/sample_holo_seq.sh      # vo_debris frames 1440.. -> /tmp/holo_seq/h%03d.png (392 frames, 512x683)
```

### 7. Full 3D scene (SCRIPTED — Blender; source of the shipped final cut)
```bash
bash holo/sample_holo_seq.sh      # prerequisite for the hologram plane
$BLENDER_BIN -b -P scene/build_full_scene.py -- /tmp/qa.png still 500 500 960 540 32
$BLENDER_BIN -b -P scene/build_full_scene.py -- x range 1 864 960 540 32   # 36 s @24 fps -> $OUT_DIR/scene_frames/f_XXXX.png
```
Builds the restaurant world with the five rigged characters + cabinet (from
`assets/models/`), animates toast/box/lean-in beats, applies the carved-ornament
mask (`ORNAMENT`, default `assets_input/ornament_pattern1.png`) plus a glowing
projector lens to the cabinet, and plays the sampled hologram sequence as an
emissive plane inside the cabinet from frame 336. `RA_LABELS=1` adds colored QA
cubes above each head. Frames land in `$OUT_DIR/scene_frames/f_%04d.png`
(`RANGE_DIR` to override); encode them into a clip before assembly (no script
for this glue step yet):

```bash
ffmpeg -framerate 24 -start_number 1 -i "$OUT_DIR/scene_frames/f_%04d.png" \
  -c:v libx264 -crf 18 -pix_fmt yuv420p "$OUT_DIR/scene.mp4"
```

The shipped `assets/videos/full_scene_{EN,JP}.mp4` was assembled from this track's
864-frame render (stage 8a). The PixVerse-shot chain (`assemble.sh`, stage 8b) is
the earlier, alternate assembly.

### 8. Film assembly (SCRIPTED — ffmpeg mux only)

**(a) Shipped final cut — 3D scene × carve finale (`assemble_scene.sh`):**
```bash
bash assemble_scene.sh "$OUT_DIR/scene.mp4" "$OUT_DIR/carve_final_EN.mp4" "$OUT_DIR/full_scene_EN.mp4" EN
bash assemble_scene.sh "$OUT_DIR/scene.mp4" "$OUT_DIR/carve_final_JP.mp4" "$OUT_DIR/full_scene_JP.mp4" JP
```
Cross-fades the 36 s 3D-scene clip (stage 7) into the 174.2 s carve finale
(scaled to 1280×720), mixes the finale's narration with the town-ambience bed
under the scene part, and draws a localized title lower-third (EN/JP/SK).
Env: `FF_DRAW_BIN` (drawtext build), `XF` cross-fade seconds (default 0.8),
`TOWN_SFX` ambience (defaults to the committed `assets_input/vo_sfx_el/town.mp3`),
`TITLE` / `TITLE_COLOR` overrides. This produced the committed
`assets/videos/full_scene_{EN,JP}.mp4` (209.42 s).

**(b) Alternate — PixVerse-shot chain (`assemble.sh`):**
```bash
bash assemble.sh "$OUT_DIR/holo/holoG_test.mp4" "$OUT_DIR/full_scene_EN.mp4" EN
bash assemble.sh "$OUT_DIR/holo/holoG_test.mp4" "$OUT_DIR/full_scene_JP.mp4" JP
```
Chain: title card over the toast shot (5.0 s) → xfade → box-placement shot (6.0 s) →
xfade → keyed hologram (8.6 s) → xfade → carve finale (174.24 s), with a looped town
ambience bed cross-faded under the finale. Cross-fade offsets are computed from the
cumulative durations (`D_TOAST D_BOX D_HOLO XF1 XF2`, overridable). Requires
`FF_DRAW_BIN` with drawtext (title lower-third). Smoke-tested on shortened inputs.
⚠️ Note both assemblers default to the same `full_scene_*.mp4` output names — keep
one assembler per language or rename the output to avoid clobbering.

`finish_render.sh` is the optional watcher that chains stages 3–5 automatically once
the Blender render writes its last frame + `tips_vo.json`.

## What is scripted vs. what needs a service

| Stage | Kind | Reproducible offline? |
|---|---|---|
| Legend research / scripts | authored content | yes (committed) |
| 3D assets (relief, cabinet, characters) | **MCP-SERVICE** (Rodin) | yes — GLBs committed |
| Carve sim + render | SCRIPTED (Blender) | yes |
| Debris compositor | SCRIPTED (PIL) | yes |
| VO clips | **MCP-SERVICE** (ElevenLabs) | no — but pilot clips committed; mix is offline |
| VO/SFX mix | SCRIPTED (ffmpeg) | yes |
| PixVerse shots (toast / box / plate) | **MCP-SERVICE** (PixVerse) | no — but pilot shots committed (see below) |
| Hologram keying / sampling | SCRIPTED (PIL + ffmpeg) | yes |
| Full 3D scene render (scene track) | SCRIPTED (Blender) | yes |
| Carve-final mux, film assembly | SCRIPTED (ffmpeg) | yes |

## PixVerse shots (MCP-SERVICE) — exact pilot calls

The three live-action-style shots and the comp plate were generated with PixVerse
image-to-video from a reference restaurant image. Tool:
`mcp__pixverse__create_image` (still) and `mcp__pixverse__create_video`
(i2v, `aspect_ratio: "16:9"`, `duration: 8`, `quality: "1080p"`, `image_path` = the
PixVerse-hosted origin still). The exact prompts:

- **Toast shot** (`shot_toast.mp4`): *"Handheld documentary feel, subtle camera sway:
  the four guests chat and laugh warmly around the restaurant table, the gray-blazer
  man raises his beer in a toast and clinks glasses with the woman beside him, others
  smile and gesture, warm pendant light, soft bokeh, dishes and beers on the table,
  natural ambient restaurant murmur"*
- **Box shot** (`shot_box.mp4`): *"The young waitress gently lowers the ornately carved
  wooden box onto the table with both hands and a small bow; the four guests fall
  silent and turn their heads toward the box; the waitress steps back; the camera
  slowly pushes in on the box as warm pendant light pools over its carved lid; quiet
  anticipation, no speech, only soft room tone and a distant clink"*
- **Hologram plate** (`shot_holo_plate.mp4`, from the `plate_natural.png` i2i still):
  *"Locked-off static camera, no camera movement: the hushed guests lean in slowly
  toward the glowing box, the server holds the open lid steady, the cyan glow inside
  the box breathes gently, natural warm candlelight tones preserved, no color shift,
  quiet anticipation"* — the plate still itself: *"Identical restaurant table scene,
  but the carved wooden box lid is now open and the box interior reveals a dark glass
  pane tilted at 45 degrees, with a very faint cold cyan glow rising from inside the
  box, guests still hushed around the table, camera perfectly static and centered on
  the box for a VFX plate, no motion, everything else identical"*

The generated MP4s/PNG are committed under `assets_input/pixverse/`, so the assembly
stage runs without PixVerse. PixVerse media URLs expire — keep the local copies.

## Input assets (provenance)

`pipeline/assets_input/` (~103 MB) carries every input the scripted stages need:

| Path | What | Source |
|---|---|---|
| `rodin/base_basic_pbr.glb` | un-carved kappa relief board (34 MB) | Hyper3D Rodin generation (ours) |
| `wood_debris/kappa_wood_debris_{02,04,05,06,07,08,09,10,11,17,19}.png` | the 11 approved chip sprites | PixVerse/Rodin-assisted sprite sheet crops (ours) |
| `vo_clips_el/` (28 mp3), `vo_sfx_el/` (6 mp3) | narration clips + SFX beds | ElevenLabs pilot outputs (licensed for demo use) |
| `pixverse/shot_toast.mp4`, `shot_box.mp4`, `shot_holo_plate.mp4` | the three PixVerse shots | PixVerse i2v (ours) |
| `pixverse/plate_natural.png`, `pixverse/spill3.png` | comp base still + light spill | PixVerse still / procedural numpy gradient |
| `vo_reference_timeline_el.json` | pilot mix timestamps for diffing | output of `vo/mix_el.py` |
| `ornament_pattern1.png` | black/white carved-ornament mask applied to the cabinet (scene track) | author-generated stylized motif — **not** an authentic Ainu pattern |

All AI-generated assets in this repo were produced for this project; VO/audio are
demo-licensed (see root README license note).

## End-to-end order (offline re-run)

```bash
. pipeline/env.sh
cd pipeline
$BLENDER_BIN -b -P carve/build_carve.py -- build
$BLENDER_BIN -b -P carve/build_carve.py -- render 1 4181 vo &
bash finish_render.sh                       # waits for the render, then debris + encodes
python3 vo/mix_el.py                        # (uses shipped clips; skip build_el.py)
bash mux_carve_final.sh
# --- the path that produced the shipped final cut (3D scene track) ---
bash holo/sample_holo_seq.sh
$BLENDER_BIN -b -P scene/build_full_scene.py -- x range 1 864 960 540 32
ffmpeg -framerate 24 -start_number 1 -i "$OUT_DIR/scene_frames/f_%04d.png" -c:v libx264 -crf 18 -pix_fmt yuv420p "$OUT_DIR/scene.mp4"
bash assemble_scene.sh "$OUT_DIR/scene.mp4" "$OUT_DIR/carve_final_EN.mp4" "$OUT_DIR/full_scene_EN.mp4" EN
bash assemble_scene.sh "$OUT_DIR/scene.mp4" "$OUT_DIR/carve_final_JP.mp4" "$OUT_DIR/full_scene_JP.mp4" JP
# --- alternate: PixVerse-shot chain (title -> toast -> box -> keyed ghost -> carve) ---
python3 holo/holo_keying.py
# bash assemble.sh "$OUT_DIR/holo/holoG_test.mp4" "$OUT_DIR/full_scene_EN.mp4" EN
```

## Verification status (2026-11-26)

Verified on the pilot machine (`python -m py_compile`, `bash -n`, and real runs where
cheap — see the table in `docs/PIPELINE.md` §Reference implementation):
py_compile all scripts; `sample_holo_seq.sh` re-sampled 392 frames into `/tmp`;
`holo_keying.py` re-generated the full holoG chain; `mix_el.py` re-mixed both languages
and reproduced `timeline_el.json` bit-for-bit; `overlay_debris.py` ran on a 240-frame
subset; `build_carve.py` build + smoke rendered;
`assemble.sh` filtergraph ran on shortened dummy inputs. `build_full_scene.py` was
later fully re-rendered (864 frames @ 960×540) — that render is the scene footage
inside the shipped `full_scene_{EN,JP}.mp4`, assembled with `assemble_scene.sh`
(209.42 s). The full 4181-frame carve render was intentionally NOT re-run; the
shipped carve frames/finals come from the pilot run.

Fresh-clone replication audit (2026-11-26, same machine): all `MISSING <path> — set
<ENV>` guards exercised (bad `MODELS_DIR` / `RODIN_GLB` / `SRC_FRAMES` / `TIPS_JSON`
/ missing assembler inputs); `build_full_scene.py` still-rendered from a foreign cwd
with zero env vars set (ornament + hologram plane resolve; holo-missing path warns and
continues); `build_carve.py` build + smoke + a 2-frame `render` probe written to the
downstream-expected `$OUT_DIR/carve_frames/vo` + `tips_vo.json`, then composited by
`overlay_debris.py`; `mix_el.py` re-mixed (EN 174.2 s / JP 167.4 s); both assemblers
ran end-to-end on dummy inputs (durations match the xfade arithmetic); `env.sh`
sourced under both bash and zsh from a foreign cwd.

## Known gaps

- The ElevenLabs API key is not configured locally — `vo/build_el.py` cannot regenerate
  voices here (documented fallback above).
- PixVerse/Rodin media URLs expire; the committed local copies are authoritative.
- The film title drawtext requires a non-Homebrew ffmpeg build on this machine
  (`FF_DRAW_BIN`).
- `assemble.sh` defaults its title font to macOS's Georgia; set `TITLE_FONT` to a
  `.ttf` on other platforms.
