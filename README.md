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

## 🚀 QUICKSTART — what to run first

| I want to… | Do this |
|---|---|
| **Watch the film** | Open [`assets/videos/full_scene_EN.mp4`](assets/videos/full_scene_EN.mp4) (3:29 final cut — izakaya scene → hologram → carve finale) or [`carve_final_EN.mp4`](assets/videos/carve_final_EN.mp4) (2:54 carve finale alone). |
| **Run the website** | `cd site && npm install && npm run dev` → http://localhost:4321 — see [`site/README.md`](site/README.md). |
| **Re-run the pipeline** | Follow [`pipeline/README.md`](pipeline/README.md): Blender 5.x headless + ffmpeg + Python 3; every scripted stage re-runs offline from committed inputs. |

No API keys needed for any of the three — the AI-service outputs (Rodin GLBs, ElevenLabs VO, PixVerse shots) are committed; only *regenerating* them needs credentials.

---

## ✨ WHAT

**Rediscover Ainu** turns an ordinary restaurant table into a stage for one of Hokkaido's oldest art forms.

- **Pepper's ghost projection** — a floating, translucent kappa *materializes* above the table and carves a wooden bear right in front of diners. No headset. No screen. Just optics.
- **AI-driven pipeline** — the 3D kappa, the carve animation, the smoke, and the bilingual narration are all machine-assisted: generative 3D (Rodin) → Blender simulation → render → ElevenLabs voice.
- **QR multilingual storytelling** — scan the coaster, pick your language (日本語 / English / …), and the same tabletop apparition speaks *your* language.
- **Collect-to-earn Hokkaido perks** — visit different restaurants, scan, collect the carved legends (kappa, bears, kamuy …), and unlock real Hokkaido rewards. The table experience becomes a prefecture-wide scavenger hunt.

> One table. One legend. Every table in Hokkaido.

## 🗻 WHY

Ainu wood carving is dying faster than it can be taught. Master carvers are aging, apprentices are rare, and tourists walk past the craft without ever knowing what they're missing.

The numbers behind that (full citations in [`docs/research-ainu-carving.md`](docs/research-ainu-carving.md)):

- Carvers of Hokkaido's famous souvenir bears "are said to number 600 or even 1,000 at the peak … now less than a tenth of that — thought to be only a few dozen across Hokkaido" — [Hokkaido Museum of Northern Peoples, newsletter No. 38 (PDF)](https://www.hoppohm.org/book/dayori/dayori37-48/dayori_038.pdf).
- Hokkaido's official Ainu Living Conditions Survey: **13,118 people in 2017 — down 3,668 from 2013 — with a 65+ share of 25.7%**; the 2023 survey counts 11,450 with the 65+ share up another ~8.6 points — [Hokkaido Government survey](https://www.pref.hokkaido.lg.jp/ks/ass/271570.html).
- Hokkaido's own policy strategy names the transmission gap: *"there are few who can teach 'Ainu language' or 'wood carving'"* — [2nd Ainu Policy Promotion Strategy (PDF)](https://www.pref.hokkaido.lg.jp/fs/1/3/1/0/7/4/2/4/_/%E7%AC%AC2%E6%AC%A1%E5%8C%97%E6%B5%B7%E9%81%93%E3%82%A2%E3%82%A4%E3%83%8C%E6%94%BF%E7%AD%96%E6%8E%A8%E9%80%B2%E6%96%B9%E7%AD%96.pdf).
- The craft's best-known form, the **Nibutani ita**, is literally a carved serving tray — tableware by origin — and a METI-designated Traditional Craft since 2013 (one of only two in Hokkaido) — [KOGEI JAPAN](https://kogeijapan.com/locale/en_US/nibutaniita/).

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
| 3 | **Carve simulation** | ![Blender](https://img.shields.io/badge/Blender-5.x-F5792A?logo=blender&logoColor=white) | Signed-distance carve driven by an invisible chisel path: contour level-sets, baseline opening, then tool-timed deepening passes (`carve_fields.npz`). |
| 4 | **Render & debris** | ![Blender](https://img.shields.io/badge/Blender-EEVEE-F5792A?logo=blender&logoColor=white) | EEVEE render of the relief; splinters & curls are composited at the exact tool-tip positions per frame. |
| 5 | **Voiceover & SFX** | ![ElevenLabs](https://img.shields.io/badge/ElevenLabs-VO-black?logo=elevenlabs) | Bilingual narration (JP/EN) + chisel / splash / shimmer SFX mixed per a timeline JSON. |
| 6 | **Mux & delivery** | ![ffmpeg](https://img.shields.io/badge/ffmpeg-mux_assembly-007808?logo=ffmpeg) | ffmpeg only muxes/cuts/edits ready-made video and audio — all 3D, simulation and rendering happen in Rodin + Blender. |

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
- Not committed here: the pilot's original `.blend` scenes (`carve_scene.blend`, `installation_env.blend`) and stage OBJ exports (`kappa_stage1–3.obj`) live in the author's local source project. The carve scene is regenerated by [`pipeline/carve/build_carve.py`](pipeline/carve/build_carve.py), and the full VO kit (14 EN + 14 JP narration clips, mixed timeline, SFX bank) is committed under [`pipeline/assets_input/`](pipeline/assets_input/).

## 🔁 Reproducible pipeline

The scripts that produced the final films live in the repo. [`pipeline/`](pipeline/README.md) contains the actual carve simulation, debris compositor, VO mix, hologram keying, 3D scene render and the two film-assembly scripts (env-var parameterized, deterministic — the carve field file re-generates byte-identical to the pilot), plus the shipped pilot inputs under `pipeline/assets_input/` and an honest per-stage table of what is SCRIPTED vs what needs an external AI service (Hyper3D Rodin / PixVerse / ElevenLabs — with tool names, parameters and pilot prompts documented so calls are replayable). The films the pipeline regenerates end-to-end are `carve_final_{EN,JP}.mp4` (carve finale) and `full_scene_{EN,JP}.mp4` (final cut); the earlier `animatic_{en,jp}.mp4` and `carver_workshop.mp4` in `assets/videos/` are pilot-era AI assets made before these scripts. Start at **[`pipeline/README.md`](pipeline/README.md)**.

## 🎬 DEMO

**Website** — [`site/`](site/) is a one-page Astro + Three.js demo: the scroll-told story, a scrub-controlled WebGL carve viewer (committed GLBs + Draco), and every film embedded, with EN / JA / SK copy. `npm install && npm run dev` — see [`site/README.md`](site/README.md); everything it serves is committed under `site/public/`.

**Films** — [`assets/videos/`](assets/videos/):
- `full_scene_EN.mp4` / `full_scene_JP.mp4` — the 3:29 final cut (izakaya scene → hologram reveal → carve finale), assembled by `pipeline/assemble_scene.sh`
- `carve_final_EN.mp4` / `carve_final_JP.mp4` — the 2:54 carve finale with narration
- `animatic_{en,jp}.mp4` — earlier narrated animatics · `carver_workshop.mp4` — 5 s PixVerse B-roll of a carver at work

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
- [ ] **MVP** — hire a product engineer; take the site demo to production + QR collect loop
- [ ] **Pilot restaurant** — one real table in Sapporo, real diners, real feedback
- [ ] **Hokkaido-wide** — legend packs for every onsen town; collect-to-earn perk network

## 👥 TEAM / HANDOFF

| Area | Status | Notes |
|------|--------|-------|
| 3D / film pipeline | done, in this repo | `assets/`, [`pipeline/`](pipeline/README.md) |
| `site/` (Astro + Three.js demo site) | built | see [`site/README.md`](site/README.md) |
| `docs/` (research, cited facts) | done | [`docs/research-ainu-carving.md`](docs/research-ainu-carving.md) |
| Hardware (Pepper's ghost rig) | design only | film, 45° angle, hidden display, blackout box — [`docs/PIPELINE.md`](docs/PIPELINE.md) §Stage 4 |

**Handoff notes:**
- All media referenced in this README is committed under `assets/` — no external drive needed.
- The original working project (blend files, raw render trees, VO session) is the author's local copy and is **not** part of this repo; [`pipeline/`](pipeline/README.md) re-creates everything the films need.
- Videos are 11–23 MB each (141 MB in `assets/videos/`); if a host's limits bite, move them to release assets and keep the links.

## 📄 LICENSE

Code: **MIT** — see [`LICENSE`](LICENSE).
Note: Ainu cultural material deserves respectful, community-aligned handling; voiceover assets are licensed for demo use only.

---

<div align="center">

**Legend source:** 📖 [Jozankei Onsen — Kappa legend](https://jozankei.jp/spot/1038/) · *Jozankei Onsen Tourism Association*

*Vanishing art. Digital hands. Every table in Hokkaido.* 🦝🪵

</div>
