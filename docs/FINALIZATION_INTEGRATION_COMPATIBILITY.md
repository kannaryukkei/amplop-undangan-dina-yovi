# Integration Compatibility Report — Main Wedding Invitation (M6)

**Inspected:** 2026-12-14 (Read-Only Inspection Only — No modifications made to production repository)  
**Target Repository:** `https://github.com/kannaryukkei/undangan-dina-yovi` (`main`)  
**Live Reference:** `https://kannaryukkei.github.io/undangan-dina-yovi/` (verified HTTP 200, `Last-Modified: Thu, 10 Dec 2026 23:24:19 GMT`)  
**Envelope Candidate Branch:** `finalization/release-candidate`

---

## 1. Current Production Implementation (`undangan-dina-yovi`)

From read-only inspection of `index.html` (22,535 B), `app.js` (4,778 lines), `styles.css` (56,869 B), `build-single-html.py`, and `assets/`:

- **Architecture:** Single-page Three.js dual-room architectural tour (`#gl-canvas`) gated behind Stage -1 (`#env-stage`).
- **Current Envelope Gate (Stage -1):**
  - Inline Canvas 2D renderer (`envDrawLace` / `envDraw` in `app.js` lines 232–504) using `assets/envelope.webp`, `assets/envelope_clean.webp`, `assets/invitation.jpg`, `assets/lace_bg_plate.jpg`, `assets/lace_bg_plate_fg.webp`, `assets/lace_flowers.webp`, and `assets/letter_frame.webp`.
  - DOM hooks: `#env-stage`, `#env-bg`, `#env-canvas` (`1080x1920`), `#env-letter-frame`, `#env-guest-name`, `#env-open-btn`, `#env-loader-line`, `#env-loader-text`.
- **Guest Personalization & Flows Preserved:**
  - Query parameter `?to=` / `?kepada=` populates `#env-guest-name` (default `'Nama'`) and prefills `#rsvp-name`.
  - `#env-open-btn` click unlocks audio (`ensureAmbience().play()`), hides `.env-controls` and `.env-to-top` (`#env-stage.opening`), and triggers envelope playback.
  - Only `#env-open-btn` triggers opening (`rev(r59) item 3`: full-screen canvas tap intentionally removed).
  - `#btn-skip.on-envelope` lets repeat visitors (`localStorage` `VISIT_KEY`) skip directly past Stage -1 (`envStage.style.display = 'none'`).
  - `isSceneReady()` gates `#env-open-btn` on both Three.js critical textures (`texCritLoaded >= texCritTotal`), `document.fonts.ready`, and envelope asset readiness (`envAssetsOk`).
  - `prefers-reduced-motion: reduce` skips envelope choreography and dissolves directly via `requestEnvelopeFinish()` once `isSceneReady()` is true.
  - End-of-envelope handoff: `playEnvCanvas()` -> `envCrossfadeToLetter()` (2.5s `#env-letter-frame` zoom + `tweenLetterToDoor` camera dolly) -> `finishEnvelope()` -> `IDLE` (`#door-ui`) + `pumpDeferredQueue()`.
  - RSVP (`#rsvp-form`, `#fb-rsvp-form`), WhatsApp RSVP (`#btn-wa-rsvp`), and localStorage wishes (`WISHES_KEY`) are downstream of Stage -1 and unaffected by the envelope renderer if Stage -1 lifecycle callbacks match.

---

## 2. Compatibility Analysis with `DZEnvelopeEngine` (`src/engine.js`)

| Integration Point | Current `undangan-dina-yovi` Contract | `DZEnvelopeEngine` Status | Required Adapter / Action at Promotion |
|---|---|---|---|
| **Asset Paths & Naming** | Uses `assets/envelope.webp`, `assets/invitation.jpg`, etc. at root `assets/` | Expects 13 `.webp` files via `assetBase` (`assets/`). Note `assets/` in main repo already has `envelope.webp`. | Store the 13 envelope assets under **`assets/envelope/`** in `undangan-dina-yovi` and instantiate with `assetBase: 'assets/envelope/'` so zero existing assets collide. |
| **Canvas Sizing & DPR** | `<canvas id="env-canvas" width="1080" height="1920">` | `DZEnvelopeEngine.resize()` reads `getBoundingClientRect()` and caps DPR at `min(2, dpr)`. | Ensure `#env-canvas` keeps `position:absolute; inset:0; width:100%; height:100%` (already true in `styles.css` lines 198–208). |
| **Open Button & Controls** | Only `#env-open-btn` starts opening; `#env-loader` displays loading/ready text. | Engine manages its own `state` (`preview` -> `loading-secondary` -> `ready` -> `playing` -> `complete`); `index.html` wires its own `#open-button`. | Wire `onStateChange` to `envAssetsOk = (state === 'ready')` -> `checkSceneReady()`. Keep `#env-open-btn` gated by `isSceneReady() && envAssetsOk`. |
| **Guest Line (`.env-to-top`)** | Sits above the envelope; hides via `#env-stage.opening`. | Not part of `src/engine.js` (rendered by host DOM). | Keep `.env-to-top` and `#env-guest-name` in host DOM; verify top margin does not overlap the open flap crest (`y≈453` in 941×1672) before `.opening` hides it. |
| **Letter-Frame / Door Handoff** | `playEnvCanvas()` ends -> `envCrossfadeToLetter()` shows `#env-letter-frame` over 3D door. | `DZEnvelopeEngine` ends at `t=10.80s` (`onComplete`) with full-bleed cream card `Dina & Zulfan` zoomed in (`Ref 08`). | In `onComplete`, call `envCrossfadeToLetter()` (or direct `.env-fade` dissolve into `#door-ui` if owner prefers skipping `#env-letter-frame` since `Ref 08` already presents the full card). Call `engine.destroy()` inside `finishEnvelope()` to free all offscreen canvases before 3D tour. |
| **Skip & Reduced Motion** | `#btn-skip.on-envelope` sets `appState !== 'ENVELOPE'`; reduced motion calls `requestEnvelopeFinish()`. | `engine.skip()` jumps to `t=10.80`; `engine.destroy()` stops RAF and resize listener. | On `#btn-skip` click or `prefersReducedMotion`, call `engine.destroy()` and hide `#env-stage` cleanly without waiting for `10.80s`. |
| **Network Failure Fallback** | If envelope assets fail, `envAssetsOk = false`, `#env-open-btn` still allows entering (`openEnvelope()` skips straight to `requestEnvelopeFinish()`). | `engine.preload()` rejects and sets `state = 'error'`. | Catch `engine.preload().catch(...)`, set `envAssetsFailed = true`, and allow `isSceneReady()` to proceed to the 3D door gracefully so a broken envelope asset never locks out the wedding invitation. |
| **Single-HTML Bundler (`build-single-html.py`)** | Loops over top-level files in `assets/` only (`assets_dir.iterdir()`). | Subdirectory `assets/envelope/*.webp` would be skipped by `.iterdir()` unless updated. | Update `build-single-html.py` (when approved) to walk `assets_dir.rglob('*')` so `assets/envelope/*` is inlined if standalone HTML is built. |

---

## 3. Proposed Integration Patch Plan (UNAPPLIED — Pending Owner Approval)

> [!IMPORTANT]
> Per strict project boundaries, **no files in `kannaryukkei/undangan-dina-yovi` have been modified**. The changes below are a proposed integration blueprint to apply only after the envelope candidate achieves owner visual approval.

1. Copy the 13 verified envelope WebPs into `undangan-dina-yovi/assets/envelope/` (including `invitation-card-shadow.webp` and `hold-rim-ref07.webp`, plus `scene-preview-80.webp` if staged loading is enabled).
2. Add `vendor/envelope-engine.js` (copy of verified `src/engine.js`) and load `<script src="vendor/envelope-engine.js"></script>` before `app.js` in `undangan-dina-yovi/index.html`.
3. Replace inline `envDrawLace` / `envDraw` / `playEnvCanvas` in `app.js` with `DZEnvelopeEngine.create(envCanvas, { assetBase: 'assets/envelope/', ... })`:
   - `onStateChange`: update `envAssetsOk` and call `checkSceneReady()`.
   - `onComplete`: trigger `envCrossfadeToLetter()` (or direct `requestEnvelopeFinish()` per owner preference).
   - `openEnvelope()`: call `envEngine.play()`.
   - `finishEnvelope()` & `#btn-skip`: call `envEngine.destroy()` so GPU/2D canvas backing stores (`~5.75–24 MiB`) are released before the 3D tour.
   - `preload().catch(...)`: set `envAssetsFailed = true; checkSceneReady();` so the invitation remains accessible even on partial asset failure.
4. Verify guest flow (`?to=Bapak%20Ahmad`), `#rsvp-form`, `#btn-wa-rsvp`, audio unlock, `#btn-skip`, and `prefers-reduced-motion` end-to-end on mobile and desktop.
