# Rediscover Ainu — Production Pipeline

> Productized pipeline for turning a local legend into a playable, carve-along
> restaurant installation. Everything below marked **PROVEN** was exercised end-to-end
> on the Sapporo/Jozankei kappa pilot. Items marked **CONCEPT** are designed but not
> yet built.

**Proven reference run (pilot):**
- Legend: kappa of Jozankei / Toyohira River, researched and source-cited
- 3D model: wood-relief kappa via Hyper3D Rodin —
  workspace `https://hyper3d.ai/workspace/rodin/3b9a2586-975d-4b0e-89b1-ee2e74d5870b`, GLB 25–34 MB
- Carve system: Blender 5.3 headless, `build_carve.py`; debris compositor
  (developed in the author's local pilot repo `sapporo-installation` — not part of
  this repo; the parameterized copy is [`pipeline/debris/overlay_debris.py`](../pipeline/debris/overlay_debris.py))
- Voiceover: ElevenLabs CLI v1.13.0 (`eleven_v3`), 2:47–2:54 bilingual, EN/JP (+SK script) with town-noise choreography
- Stage: Pepper's ghost cabinet + corner projector, Sapporo/Jozankei context

## Reference implementation (this repo)

The pilot's actual generation scripts are committed under [`pipeline/`](../pipeline/README.md).
Every stage is either **SCRIPTED** (a real command, deterministic from its inputs) or
**MCP-SERVICE** (an AI service call, documented with tool name + exact parameters;
pilot outputs shipped so downstream stages run without it). ffmpeg is used for
mux/assembly only — all 3D, simulation and rendering is Blender headless.

| Pipeline stage | Kind | Script | Verified |
|---|---|---|---|
| 3D assets (relief board, cabinet, characters) | MCP-SERVICE (Hyper3D Rodin) | `rodin_generate` / `rodin_generate_rigging` calls; GLBs committed | outputs committed |
| Carve sim + frame render (4181 @ 24 fps) | SCRIPTED (Blender 5.3 headless) | `pipeline/carve/build_carve.py` build/smoke/render | ✅ build + smoke re-run; `carve_fields.npz` byte-identical to pilot |
| Wood-chip debris overlay (seed 42) | SCRIPTED (PIL) | `pipeline/debris/overlay_debris.py` | ✅ 240-frame subset pixel-identical to pilot |
| VO clips EN/JP + SFX | MCP-SERVICE (ElevenLabs) | `pipeline/vo/build_el.py` (+ tool/voice/params documented); key missing locally | pilot clips shipped |
| VO + ambience mix → `timeline_el.json` | SCRIPTED (ffmpeg) | `pipeline/vo/mix_el.py` | ✅ re-mixed both languages; `timeline_el.json` byte-identical to pilot |
| Carve finale MP4s (mux narration) | SCRIPTED (ffmpeg) | `pipeline/mux_carve_final.sh` | ✅ subset run; output duration matches shipped 174.2083 s |
| Hologram element keying (holoG recipe) | SCRIPTED (PIL + ffmpeg) | `pipeline/holo/holo_keying.py` | ✅ full re-run; `posG.mp4` + `holoG_test.mp4` byte-identical to pilot |
| Hologram frame sampling for the 3D scene | SCRIPTED (ffmpeg) | `pipeline/holo/sample_holo_seq.sh` | ✅ 392 frames @ 512×683 re-sampled |
| Full 3D scene (all-Blender track) | SCRIPTED (Blender headless) | `pipeline/scene/build_full_scene.py` | ✅ full 864-frame render re-run; produced the final cut's scene footage (ornaments + projector + hologram) |
| Film assembly — alternate PixVerse-shot chain (title → toast → box → hologram → carve) | SCRIPTED (ffmpeg, drawtext build) | `pipeline/assemble.sh` | ✅ filtergraph smoke-tested on shortened inputs |
| Final-cut assembly (3D scene × carve finale) | SCRIPTED (ffmpeg) | `pipeline/assemble_scene.sh` | ✅ produced the shipped `full_scene_{EN,JP}.mp4` (209.42 s = 36 s scene + 174.21 s carve − 0.8 s cross-fade) |
| PixVerse shots (toast / box / plate) | MCP-SERVICE (PixVerse) | `mcp__pixverse__create_image` / `create_video` calls + prompts documented | outputs committed in `pipeline/assets_input/pixverse/` |

Details, exact commands and environment variables: **[`pipeline/README.md`](../pipeline/README.md)**.

---

## Architecture

```
                    ┌─────────────────────────────────────────────────┐
                    │                 ADMIN (operator)                │
                    │  legend text · GLB · VO files · language set    │
                    └───────────────────────┬─────────────────────────┘
                                            │ upload
                                            ▼
 STAGE 0            STAGE 1              STAGE 2              STAGE 3
 DISCOVERY          ASSET FORGE          CARVE DIRECTOR       VOICE
─────────          ────────────         ──────────────       ──────────
Linkup research    Rodin image→3D       Blender 5.3 headless ElevenLabs v3
verified sources   → GLB (25–34 MB)     level-set grooves    narrator + child cast
cultural review    debris assets        invisible tool       SFX (text-to-sound)
checklist          (11 chroma-keyed     → debris-at-tool     ffmpeg mix
                   PNGs)                VO-beat choreography     │
                        │                    │                  │
                        └────────┬───────────┴──────────────────┘
                                 ▼
                     RENDER: locked camera/lights
                     final frame == approved model
                                 │
                                 ▼
 STAGE 4                    STAGE 5
 STAGE (venue)              DEPLOYMENT KIT
──────────────             ───────────────
Pepper's ghost cabinet      hardware BOM (cheap parts)
  45° glass, hidden         one-page install guide
  projector, open front     QR codes per table
QR → EN / JP / SK playback
        │
        ▼
 collect-the-carving: guests scan fragments across visits →
 complete set unlocks Hokkaido perks (discount stamps, free dessert,
 museum-discount partner)  ← product layer, see MVP-SPEC.md
```

---

## Stage 0 — Discovery (PROVEN, Linkup as scraping layer)

**Goal:** a legend brief good enough to script, with every fact traceable.

1. Pick the legend tied to the venue's actual locale (pilot: kappa of
   Jozankei / Toyohira River, Sapporo).
2. Research via **Linkup** (web search + page extraction): municipal tourism
   pages, prefectural folklore collections, museum pages, academic/secondary
   sources. Cross-check each load-bearing fact against ≥2 independent sources.
3. Produce a **legend brief**: synopsis, characters, setting, moral/child-safe
   angle, and a fact table where **every story fact carries a source URL**.
4. Run the **cultural review checklist** before anything is rendered:
   - [ ] Is the tale public folklore (not a living author's copyrighted work)?
   - [ ] Ainu cultural content: is it sourced from Ainu-published or
         Ainu-endorsed material? Is the portrayal respectful, non-costume,
         non-caricature?
   - [ ] Sacred/sensitive elements identified and excluded or handled with
         advisor sign-off?
   - [ ] Localization plan reviewed by a native speaker per language?
   - [ ] Attribution line prepared (sources displayed at the venue / on QR page)?

**Output:** `legend.md` (fact table + source URLs) and a signed-off cultural
review. Nothing downstream starts without it.

## Stage 1 — Asset Forge (PROVEN: Rodin model + debris rules)

**3D hero asset — PROVEN:**
1. Gather reference imagery of the subject (photos of carvings, artifacts).
2. **Hyper3D Rodin image-to-3D** → watertight relief model, exported **GLB**.
3. Pilot result: finished wood-relief kappa, GLB 25–34 MB, workspace
   `hyper3d.ai/workspace/rodin/3b9a2586-975d-4b0e-89b1-ee2e74d5870b`.
4. Human review: silhouette, relief depth, "does it read as carved wood".

**Debris assets (shavings / sawdust) — PROVEN rules:**
- Transparent **PNG**, **≥ 2048 px** long edge.
- Generated from one **single light direction, perspective and scale** — the
  11 approved pilot assets were all lit/shot consistent so compositing never
  shows mixed light.
- **Chroma-key pipeline**: generate/shoot on a chroma background, key out,
  crop to alpha bbox, then **luma-preserving recolor** to the panel's wood tone
  (see `overlay_debris.py`: luma × target color + 12% original RGB — kills the
  orange cast and makes any debris read as the right wood).
- Keep a small approved library (pilot: 11 assets) rather than many mediocre ones.

**Concept (not yet built):** AI-generated background projection video
(e.g. an Ainu carver at work) for the Pepper's ghost backing — PixVerse is the
candidate. Same single-light/perspective discipline would apply.

## Stage 2 — Carve Director (PROVEN, Blender 5.3 headless)

Core file: `build_carve.py`. Principle: the board starts flat, the approved
GLB relief is the target, and **everything in between is subtractive**.

Pipeline order:
1. **Contour level-set grooves** — carve the outline/topographic grooves of the
   relief into the flat board first.
2. **Baseline opening** — open the background field down to the relief baseline.
3. **Invisible carving tool** — a tool that removes no material but whose
   **serpentine per-region path defines where wood shavings spawn**
   (`TOOL_SPEED 0.25 m/s` sets the pace the debris choreography follows).
4. **Debris compositing** — post-pass (`overlay_debris.py`): particles spawn at
   the tool's cut positions, deterministic (seed 42), physics-simulated
   (gravity, spin, fade), alpha-composited over the renders.
5. Camera and lights **locked** for the whole run.

**VO-beat choreography — story beats mapped to carve phases (PROVEN):**

| Story beat | Carve phase | On screen |
|---|---|---|
| Intro (setup the legend) | **Sketch** | shallow sketch flakes, tool traces the outline |
| Rising action | **Opening** | baseline opens, background field clears |
| Climax | **Deepening** | deep cuts, occasional hero curls, heaviest debris |
| Closing / moral | **Final hold** | tool exits, debris stops (`END_DEBRIS` cutoff), full relief revealed |

## Stage 3 — Voice (PROVEN, ElevenLabs)

- **ElevenLabs CLI v1.13.0**, model **`eleven_v3`**.
- **Casting**: narrator + child voices. Pilot cast: JP male narrator
  "Akashi", EN "George"; third child voice for the tale's young listener.
- **SFX** generated via text-to-sound-effects; **mixed with ffmpeg** over a
  town-noise bed (river, footsteps, chatter) choreographed to the story.
- Bilingual **audiobook-for-children** style. Pilot lengths 2:47–2:54 →
  hard rule: **VO ≤ 3 minutes** per language.
- One narration timeline JSON drives both the mix and the carve choreography
  (beat timestamps are the single source of truth).

## Stage 4 — Stage (venue presentation)

- **Pepper's ghost cabinet** (PROVEN design): 45° glass, hidden projector
  behind/below, **open front** so the ghost figure appears to float in the
  cabinet where a real carving sits.
- Because camera/lights are locked and the final frame equals the approved
  model, the ghost's end state is exactly the approved carving — no
  re-reconciliation needed at the venue.
- **QR-driven multilingual playback** (PROVEN pattern, venue wiring CONCEPT):
  table QR → language select (EN / JP / SK pilot) → plays the mixed VO over
  the carve video loop.
- Corner projector as secondary surface for larger rooms (PROVEN as a concept
  in the pilot context; cabinet is the proven unit).

## Stage 5 — Restaurant Deployment Kit

Deliverables shipped per venue:
1. **Hardware BOM** with cheap parts + price ranges (see MVP-SPEC.md §BOM).
2. **One-page install guide**: cabinet placement (dim light behind glass,
   sightline from tables), projector focus/keystone on the 45° glass, media
   player (any HDMI mini stick) loading the rendered loop + VO tracks, QR
   table cards, staff one-pager ("what guests will ask").
3. Content pack: final render loop, VO per language, legend card with source
   attributions, fragment-QR set for the collection mechanic.

---

## Validated Principles (do not violate)

1. **Subtractive-only carving, no morphs.** Every visible change removes
   material between flat board and final relief; no vertex morph animation.
2. **Tool path = debris source.** The invisible tool's path is the sole
   definition of where shavings spawn — never random or per-frame guessed.
3. **Final frame must equal the approved model.** Locked camera/lights; the
   render's last frame is bit-for-bit the approved GLB presentation.
4. **VO ≤ 3 min** per language (pilot landed 2:47–2:54).
5. **Every story fact carries a source URL.** No uncited lore in scripts.
6. **Debris assets share one light / perspective / scale**, are transparent
   PNG ≥ 2048 px, and pass the chroma-key + luma-recolor pipeline.
7. **Deterministic compositing** (fixed seed) — same inputs, same film.
8. **No debris during the final hold** — the reveal stays clean.
9. **Story beats map to carve phases** (sketch→intro, opening→rising,
   deepening→climax, final hold→closing); the VO timeline is the clock.
10. **Cultural review gates production** — checklist signed before rendering.
11. **One approved debris library per story** (pilot: 11 assets) — curate,
    don't hoard.
12. **Bilingual from day one** — EN + JP are first-class outputs, not ports;
    the SK script proved the template extends to more languages.

**Concept markers (not yet built):** PixVerse background projection video;
in-venue QR/playback hardware wiring (design only); the collect-the-carving
product layer (see MVP-SPEC.md).
