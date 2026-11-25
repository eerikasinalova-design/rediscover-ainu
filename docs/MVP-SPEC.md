# Rediscover Ainu — MVP Spec (Product-Engineer Handoff)

> Scope of the MVP: **one pilot restaurant, one story, EN + JP + SK**.
> The production pipeline itself is documented in `PIPELINE.md` and is
> operator-driven for the MVP — the engineer builds the product shell around
> it (QR flow, collection mechanic, minimal admin), not the render pipeline.

## Proven vs concept context

- PROVEN (content production): Linkup-cited legend research → Hyper3D Rodin
  GLB (25–34 MB) → Blender 5.3 headless carve render with debris-at-tool →
  ElevenLabs v3 bilingual VO (≤3 min) → Pepper's ghost playback design.
- CONCEPT (this MVP's job to make real): the software layer — QR playback,
  fragment collection, admin triggering the pipeline, redemption of perks.

---

## MVP Scope

**In:**
- One venue, one story (kappa / Jozankei pilot content pack: render loop,
  3 VO tracks EN/JP/SK, legend card, 1 approved debris library — already built).
- Guest flow: table QR → language select → playback.
- Collect-the-carving: fragments scanned across visits; complete set unlocks
  Hokkaido perks (discount stamps, free dessert, museum-discount partner).
- Minimal admin: upload GLB + VO + legend text → pipeline runs → QR codes
  generated (admin may drive the proven local pipeline scripts; the MVP wraps
  them, it does not reimplement them).

**Out (non-goals):** see §Non-goals.

---

## User Stories & Acceptance Criteria

### US1 — Scan and play
**As a** guest at the table, **I want to** scan the QR card and watch the
carving story in my language, **so that** I experience the local legend while I wait.

- AC1: QR resolves to a mobile page (no app install) in < 2 s on 4G.
- AC2: Language selector shows EN / JP / SK; choice persists via localStorage
  for return visits.
- AC3: Playback starts muted-optional with a visible play button (venue is
  not silent); video + chosen VO track are synchronized within ±100 ms.
- AC4: Page works on iOS Safari and Android Chrome, portrait, no layout
  overflow at 360 px width.
- AC5: If offline/unreachable, page shows a graceful retry message, not a
  browser error.

### US2 — Collect fragments
**As a** repeat guest, **I want to** collect carving fragments across visits,
**so that** completing the carving rewards me.

- AC1: After playback (or at any time via the page), the guest can scan a
  **fragment QR** (per-fragment, distributed at tables/counter/receipt) to add
  one fragment to their collection.
- AC2: A fragment cannot be double-counted: re-scanning the same fragment is
  a no-op with clear "already collected" feedback.
- AC3: Collection state is tied to a lightweight identity (no account
  creation): passkey-free — a signed device token or "save this link"
  bookmark; MVP accepts device-local storage + a recovery link.
- AC4: Collection screen shows the carving silhouette filling in as fragments
  land (N fragments total = one per visit-worthy story beat; pilot suggests
  4–6 fragments: sketch, opening, deepening, final hold, ...).
- AC5: When the set is complete, the unlock screen shows available perks
  (US3) and the carving's final approved image.

### US3 — Redeem perks
**As a** guest who completed the collection, **I want to** claim my Hokkaido
perks, **so that** the story pays off in the real world.

- AC1: Completed set generates a one-time **redemption code** shown on screen.
- AC2: Venue staff can validate a code on a simple staff page (enter code →
  valid/already-used/invalid) without logging into the admin.
- AC3: Perk set for MVP: venue discount stamp (e.g. one stamp = ¥ off or a
  free dessert), and a museum-discount partner voucher (partner confirmed at
  deployment; code carries the partner id).
- AC4: A code is redeemable exactly once; second redemption attempt is
  rejected with a reason.
- AC5: Redemption event is logged (venue, story, code, timestamp, perk).

### US4 — Admin: new story onboarding
**As the** operator, **I want to** upload a story pack and get venue QR codes,
**so that** adding a legend is a content task, not a dev task.

- AC1: Admin form accepts: GLB (≤ 64 MB), VO files per language (EN/JP/SK,
  each ≤ 3 min — validated, error if over), legend text + source URLs,
  fragment count and labels.
- AC2: Submit runs the proven pipeline stages (carve render, debris
  compositing, mix) as a background job with per-stage status and a preview
  of the final frame (must equal the approved model — pipeline guarantee).
- AC3: On completion, the system generates: table QR (playback page), one
  fragment QR per fragment, and a staff redemption page link — as printable
  PDFs.
- AC4: Cultural review checklist must be marked complete (checkboxes +
  reviewer name) before QR codes are downloadable.
- AC5: Nothing is guest-visible until the operator clicks "publish" for the
  venue.

### US5 — Venue visibility
**As the** venue owner, **I want to** see scans, completions and redemptions,
**so that** I know the installation earns its table space.

- AC1: Per-venue dashboard: scans, plays per language, fragments collected,
  sets completed, redemptions — daily, last 30 days.
- AC2: No personal data beyond anonymous device tokens; no PII stored.

---

## Data Model Sketch

```
venues        id · name · address · lang_default · qr_base_url · created_at
stories       id · venue_id · slug · title_en/jp/sk · legend_text_en/jp/sk
              · sources_json (fact → URL list) · glb_url · render_loop_url
              · vo_{en,jp,sk}_url · duration_s · fragment_count
              · cultural_review (json: checks, reviewer, signed_at)
              · status (draft | review | rendering | ready | published)
fragments     id · story_id · idx · label_{en,jp,sk} · qr_token · phase
              (sketch | opening | deepening | final_hold)
collections   id · device_token · story_id · started_at
collection_fragments  collection_id · fragment_id · scanned_at
              UNIQUE(collection_id, fragment_id)
redemptions   id · collection_id · code (unique) · perk_type
              (discount_stamp | free_dessert | museum_discount) · partner_id
              · redeemed_at (nullable) · redeemed_by_venue_id
languages     code (en, jp, sk, ...) · label · active
```

Notes:
- `collections` keyed on anonymous `device_token` (signed, rotatable via
  recovery link) — no PII in MVP.
- `fragments.phase` ties each fragment to the carve phase it represents,
  keeping the mechanic consistent with the film's choreography.
- Perk vouchers are venue-config records, not code; partner discounts carry a
  `partner_id` so the museum partner can honor/audit them.

## Non-goals (MVP)

- Multi-venue/multi-story fleet management (schema supports it; UI doesn't).
- Native apps, accounts, social login, leaderboards.
- Real-time or user-generated content; AR; on-device 3D rendering.
- Automating the render pipeline in-cloud (admin invokes the proven local
  scripts; cloudization is post-MVP).
- New story content production (pilot pack is the MVP's content).
- Payments / POS integration — redemption is human-validated.

## 2-Week Build Plan

**Week 1**
- D1–2: Scaffold service (any batteries-included stack; SQLite/Postgres), data
  model above, admin upload form with validations (file sizes, ≤3 min VO).
- D3–4: Playback page: QR → language select → synced video+VO; offline
  fallback; localStorage language persistence.
- D5: Fragment QR generation + scan flow + collection screen with silhouette
  fill animation.
- D6–7: Redemption codes + staff validation page; integration-test the full
  guest loop with the pilot content pack on a staging URL.

**Week 2**
- D8–9: Pipeline runner — background job wrapping the proven local stages
  (carve render → debris composite → mix), stage-status UI, final-frame
  preview check.
- D10: QR PDF generator (table card, fragment cards, staff page link).
- D11: Venue dashboard (counts only); analytics events instrumented.
- D12: Cultural-review gate enforced in admin; publish toggle.
- D13: Load sanity (single venue scale: hundreds of scans/week — trivial),
  security pass on token signing and code redemption.
- D14: Deploy pilot content, print QR cards, dry-run at the venue with staff.

## Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| Cultural sensitivity | Ainu and local folklore content can harm if handled casually; reputational and community risk | Hard gate in admin (US4-AC4); Ainu-sourced review for any Ainu content; native-speaker localization review per language before publish |
| Asset licenses | Rodin GLB, debris assets, VO and SFX have generation-service terms; restaurant use is commercial | Record license per asset at upload; use paid/commercial tiers for pilot; keep an assets manifest with provenance |
| Offline venue internet | Sapporo venues may have poor Wi-Fi; QR flow dies without connectivity | Serve playback page + media from a local player or venue-hosted copy; PWA caching; QR cards can carry a fallback "ask staff" path |
| Device-token loss | Guests switching phones lose collections; support burden | Recovery link saved/printable; collection QR re-scan idempotent; accept that MVP tolerates some loss |
| Redundant redemptions | Staff validation is human; errors cost the venue money | One-time codes, server-side redemption log, staff page shows used/invalid reasons clearly |
| Pipeline runtime | Carve render is batch, not instant; operator may expect fast turnaround | Explicit stage status + "ready in ~X hours" messaging in admin; render runs offline of guest flow |

## Hardware BOM (Stage 5, cheap parts, price ranges — JPY/approx USD)

| Item | Spec | Price range |
|---|---|---|
| Pepper's ghost glass/acrylic | ~40–50 cm pane, high-transmission | ¥6,000–15,000 ($40–100) |
| Cabinet frame | Plywood/MDF + matte black interior | ¥5,000–12,000 ($35–80) |
| Projector (hidden) | 1,000–2,000 lm mini LED, HDMI | ¥25,000–60,000 ($170–400) |
| Media player | Android TV stick / Raspberry Pi + HDMI | ¥4,000–10,000 ($25–70) |
| Corner projector (optional 2nd surface) | same class as above | ¥25,000–60,000 ($170–400) |
| Audio | Compact speaker or venue's existing system, 3.5 mm/HDMI audio | ¥2,000–8,000 ($15–55) |
| QR table cards | Laminated A6 prints, per table + fragment cards | ¥1,000–3,000 ($7–20) |
| **Total per venue** | | **≈ ¥68,000–158,000 (~$460–1,070)** |

One-page install guide ships with the kit: cabinet placement, glass angle
(45°), projector focus/keystone on the glass, media loop + VO selection,
staff one-pager.
