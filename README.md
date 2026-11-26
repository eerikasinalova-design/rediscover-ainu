<div align="center">

# 🦝 Rediscover Ainu

### *Vanishing art. Digital hands. Every table in Hokkaido.*

**A Pepper's-ghost hologram that carves an Ainu legend live on your restaurant table — narrated in your language, collectible as you travel.**

![Hackathon](https://img.shields.io/badge/event-hackathon-6f42c1?style=for-the-badge&logo=hackathon&logoColor=white)
![Made with AI](https://img.shields.io/badge/made_with-AI%20pipeline-ff6d00?style=for-the-badge&logo=blender&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-8D9100?style=for-the-badge)

`Blender` · `Hyper3D Rodin` · `ElevenLabs` · `PixVerse` · `Three.js` · `Python` · `ffmpeg`

**Powered by:** `Nous Hermes Agent` · `CarbonForge inference` · `PixVerse image generation`

</div>

---

## ✨ WHAT

**Rediscover Ainu** turns an ordinary restaurant table into a stage for one of Hokkaido's oldest art forms.

- **Pepper's ghost projection** — a floating, translucent kappa *materializes* above the table and carves a wooden bear right in front of diners. No headset. No screen. Just optics.
- **AI-driven pipeline** — the 3D kappa, the carve animation, the smoke, and the bilingual narration are all machine-assisted: generative 3D (Rodin) → Blender simulation → volumetric render → ElevenLabs voice.
- **QR multilingual storytelling** — scan the coaster, pick your language (日本語 / English / …), and the same tabletop apparition speaks *your* language.
- **Collect-to-earn Hokkaido perks** — visit different restaurants, scan, collect the carved legends (kappa, bears, kamuy …), and unlock real Hokkaido rewards. The table experience becomes a prefecture-wide scavenger hunt.

> One table. One legend. Every table in Hokkaido.

## 🗻 WHY

Ainu wood carving is dying faster than it can be taught. Master carvers are aging, apprentices are rare, and tourists walk past the craft without ever knowing what they're missing.

<!-- TODO(research): replace this placeholder block with cited facts/numbers from docs/research-ainu-carving.md (written by the research agent). Content to cover: number of active Ainu woodcarvers / decline stats, Ainu population in Hokkaido, Nibutani craft designation status, tourist engagement gap. Source list so far: https://jozankei.jp/spot/1038/ -->

> ⚠️ **TODO — facts pending.** Exact figures and citations live in [`docs/research-ainu-carving.md`](docs/research-ainu-carving.md). This section will be filled with verified numbers (carver counts, craft designation status, visitor data) once the research doc lands.

What we *can* verify today: the kappa legend of **Jozankei Onsen** — the hot-spring town's founding myth of a benevolent kappa — is publicly documented by the Jozankei tourism association ([jozankei.jp](https://jozankei.jp/spot/1038/)). That legend is our first story, because it's already anchored to a real place tourists actually visit.

## 🔧 HOW — the 6-stage pipeline

```mermaid
flowchart LR
    A["📜 1. Legend<br/>Research"] --> B["🧊 2. AI 3D<br/>Gen (Rodin)"]
    B --> C["🪓 3. Carve<br/>Sim (Blender)"]
    C --> D["💨 4. Render<br/>+ Debris Comp"]
    D --> E["🎙️ 5. VO + SFX<br/>(ElevenLabs)"]
    E --> F["🎬 6. Mux & Delivery<br/>(ffmpeg mux only)"]
    F --> G["🍽️ Table<br/>Pepper's Ghost"]
```

| # | Stage | Tool | What happens |
|---|-------|------|--------------|
| 1 | **Legend research** | docs / web | Pick a real Ainu legend tied to a real Hokkaido location; write JP/EN scripts from cited sources. |
| 2 | **AI 3D generation** | ![Rodin](https://img.shields.io/badge/Hyper3D-Rodin-E856EB?logo=hyper3d) | Generate the kappa base mesh + PBR textures (`base_basic_pbr.glb`) from prompts. |
| 3 | **Carve simulation** | ![Blender](https://img.shields.io/badge/Blender-4.x-F5792A?logo=blender&logoColor=white) | Signed-distance carve driven by an invisible chisel path: contour level-sets, baseline opening, then tool-timed deepening passes (`carve_fields.npz`). |
| 4 | **Render & debris** | ![Blender](https://img.shields.io/badge/Blender-Cycles-F5792A?logo=blender&logoColor=white) | Cycles render of the relief; splinters & curls are composited at the exact tool-tip positions per frame. |
| 5 | **Voiceover & SFX** | ![ElevenLabs](https://img.shields.io/badge/ElevenLabs-VO-black?logo=elevenlabs) | Bilingual narration (JP/EN) + chisel / splash / shimmer SFX mixed per a timeline JSON. |
| 6 | **Mux & delivery** | ![ffmpeg](https://img.shields.io/badge/ffmpeg-mux_only-007808?logo=ffmpeg) | ffmpeg only muxes audio onto rendered frames — all 3D, simulation and rendering happen in Rodin + Blender. |

## 🏗️ PROOF — built in 1 day at the Sapporo installation

We didn't stop at slides: a working kappa-carving installation was built **in a single day** for a Sapporo venue, based on the Jozankei kappa legend. Real artifacts from that build (now mirrored into this repo):

- **AI-generated hero model** — Rodin-generated kappa, front render: [`assets/images/rodin_front.png`](assets/images/rodin_front.png)
- **AI-generated display cabinet** — the Pepper's-ghost cabinet as a wooden, panel-clad 3D asset (PixVerse reference → Rodin n-gons reconstruction): [`assets/models/cabinet_wood.glb`](assets/models/cabinet_wood.glb), reference shot [`assets/images/cabinet_reference_v2.jpg`](assets/images/cabinet_reference_v2.jpg)
- **Restaurant scene reference** — the table-moment frame (four guests, waitress, carved wooden box) generated with PixVerse: [`assets/images/restaurant_reference.jpg`](assets/images/restaurant_reference.jpg)
- **5-stage progressive carve** — the kappa emerging from raw wood, frame by frame:

| Stage 1 | Stage 2 | Stage 3 |
|:---:|:---:|:---:|
| ![Stage 1](assets/images/stage_01.png) | ![Stage 2](assets/images/stage_02.png) | ![Stage 3](assets/images/stage_03.png) |

| Stage 4 | Stage 5 |
|:---:|:---:|
| ![Stage 4](assets/images/stage_04.png) | ![Stage 5](assets/images/stage_05.png) |

- **Physical debris contact pass** — wood-chip debris laid over the projection surface for realism: [`assets/images/debris_contact.png`](assets/images/debris_contact.png)
- **Bilingual animatics** — fully narrated demo videos with voiceover + SFX:
  - 🇯🇵 [`assets/videos/animatic_jp.mp4`](assets/videos/animatic_jp.mp4)
  - 🇬🇧 [`assets/videos/animatic_en.mp4`](assets/videos/animatic_en.mp4)
- Supporting builds in the source project: Blender carve scene (`carve_scene.blend`), stage OBJ exports (`kappa_stage1–3.obj`), environment build (`installation_env.blend`), and a full VO production kit (13 JP + 13 EN narration clips, mixed timelines, SFX bank).

## 🔁 Reproducible pipeline

Everything that produced the films above now lives in the repo. [`pipeline/`](pipeline/README.md) contains the actual carve simulation, debris compositor, VO mix, hologram keying and film-assembly scripts (env-var parameterized, deterministic — the carve field file re-generates byte-identical to the pilot), plus the shipped pilot inputs under `pipeline/assets_input/` and an honest per-stage table of what is SCRIPTED vs what needs an external AI service (Hyper3D Rodin / PixVerse / ElevenLabs — with tool names, parameters and pilot prompts documented so calls are replayable). Start at **[`pipeline/README.md`](pipeline/README.md)**.

## 🎬 DEMO

**Three.js viewer** — the interactive kappa + carve animation will ship from [`site/`](site/) (WebGL viewer playing the 5-stage carve sequence directly in the browser).

**QR collect flow (concept):**

```mermaid
flowchart TD
    A["🍽️ Dine at partner restaurant"] --> B["📱 Scan QR on the coaster"]
    B --> C["👁️ Pepper's ghost carve plays<br/>in your language"]
    C --> D["🦝 Legend added to your collection"]
    D --> E{"More spots visited?"}
    E -- "yes" --> F["🏆 Unlock Hokkaido perks:<br/>onsen passes, crafts, local treats"]
    E -- "not yet" --> A
```

**Tabletop layout (ASCII sketch):**

```
        ┌─────────────────────────────┐
        │      🦝 floating kappa      │  ← Pepper's ghost (45° film)
        │   carving a wooden bear     │
        ├─────────────────────────────┤
        │  hidden display + blackout  │  ← table surface
        └─────────────────────────────┘
                     ▲
              📱 QR coaster → menu/collect
```

## 🗺️ ROADMAP

- [x] **Concept** — Pepper's ghost + AI carve pipeline validated
- [x] **Discovery** — Jozankei kappa legend selected & verified ([source](https://jozankei.jp/spot/1038/))
- [ ] **MVP** — hire a product engineer; ship the Three.js site viewer + QR collect loop
- [ ] **Pilot restaurant** — one real table in Sapporo, real diners, real feedback
- [ ] **Hokkaido-wide** — legend packs for every onsen town; collect-to-earn perk network

## 👥 TEAM / HANDOFF

| Area | Owner | Notes |
|------|-------|-------|
| 3D / render pipeline | *(this repo's author)* | `assets/`, Blender builds |
| `site/` (Three.js viewer + carve demo) | site agent | populates `site/` — see [`site/`](site/) |
| `docs/` (research, cited facts) | research agent | fills the WHY section — see [`docs/`](docs/) |
| Hardware (Pepper's ghost rig) | TBD | film, 45° angle, hidden display, blackout box |

**Handoff notes for teammates:**
- All referenced binaries are committed under `assets/` — no external drive needed.
- Source-of-truth project (blend files, VO kit, 480 raw frames) lives at `~/Documents/sapporo-installation/`.
- The WHY section has one explicit `TODO(research)` block — replace it when `docs/research-ainu-carving.md` exists.
- Videos are ~20 MB each; if the repo exceeds host limits, move them to release assets and keep the links.

## 📄 LICENSE

Code: **MIT** — see [`LICENSE`](LICENSE).
Note: Ainu cultural material deserves respectful, community-aligned handling; voiceover assets are licensed for demo use only.

---

<div align="center">

**Legend source:** 📖 [Jozankei Onsen — Kappa legend](https://jozankei.jp/spot/1038/) · *Jozankei Onsen Tourism Association*

*Vanishing art. Digital hands. Every table in Hokkaido.* 🦝🪵

</div>
