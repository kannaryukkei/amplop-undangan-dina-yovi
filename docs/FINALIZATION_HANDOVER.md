# Finalization Handover — Dina & Zulfan Envelope Engine

**Repository:** `kannaryukkei/amplop-undangan-dina-yovi`  
**Working Branch:** `fix/owner-visual-acceptance`  
**Final Status:** `READY_FOR_OWNER_FINAL_REVIEW`  
**Protected Branches/Repos:** `main`, `finalization/release-candidate`, and `kannaryukkei/undangan-dina-yovi` remain **untouched**. No merge or deployment performed.

---

## 1. Stage Commit History (`fix/owner-visual-acceptance`)

| Stage | Commit SHA | Summary |
|---|---|---|
| Stage A | `9b8aa8cd68358f74da2a30ae5cd7be56caf34332` | `fix(stage-a): remove baked burgundy velvet ring from seal assets` |
| Stage B | `e95c5c2868210af1a1294ab6c5c0c66e1ce4451a` | `fix(stage-b): unify card, envelope, and camera transform during push-in` |
| Stage C | `c3e37994206cd98bbe37644191eb38bd1eed1835` | `fix(stage-c): reconstruct continuous C2 card extraction and overlapping push-in` |
| Stage D | `3d5fc61d1cca8823e164e83818d97b8aa9402d88` | `perf(stage-d): pre-bake card shadow, seal shadow, and plants blur caches` |
| Stage E | `7a8805ed2b5badedc3b4e997bf183a6b5feee694` | `feat(stage-e): add deterministic multi-zone ambient environment animation` |

*(Final QA/handover commit follows immediately after this document.)*

---

## 2. Final Defect Register Resolution

| Defect ID | Description | Resolution | Status |
|---|---|---|---|
| **DEF-013** | Red/burgundy halo around wax seal (`1.80–2.40s`) | Cleaned `dz-seal.webp` / `dz-seal-coin.webp` via `qa/clean_seal_assets.py`; `0` burgundy px outside coin radius | **VERIFIED (Engine/QA)** |
| **DEF-014** | Card appears detached/floating during final zoom | Removed `cardFraming` differential scale/slip; unified `1.649x` camera zoom (`camX=3.5, camY=-59`) | **VERIFIED (Engine/QA)** |
| **DEF-015** | Shading flicker around `6–7s` | Unified continuous curve + pre-baked card shadow (`_cardBlurredShadow`) | **VERIFIED (Engine/QA)** |
| **DEF-016** | Upper-left envelope corner glitch | Verified clean silhouette across full timeline (`0` mask islands/notches) | **VERIFIED (Engine/QA)** |
| **DEF-017** | Jerky / crawl-then-surge motion & dead stop | Single `C²` extraction `[2.25, 7.35]` (`Ref 06` at `5.05s`) overlapping `pushIn` `[6.95, 10.8]` | **VERIFIED (Engine/QA)** |
| **NEW-AMBIENT** | Living environment animation (flowers, vines, drapery, light) | Added deterministic `ambientTime` sub-grid warps (`148` triangles/frame) + `scene-ambient-plate.webp` | **VERIFIED (Engine/QA)** |

---

## 3. Architecture & Runtime Notes for Integration

- **Decoupled Time:** `engine.render(choreographyTime, ambientTime)` and `engine.seek(t, ambientTime)` keep ambient motion independent of choreography retiming.
- **Asset Integrity:** Original `assets/scene-static.webp` and `assets/foreground-plants.webp` are untouched; ambient motion uses derivative `assets/scene-ambient-plate.webp`, `assets/ambient-vines.webp`, and `assets/ambient-drapery.webp`.
- **Accessibility:** `prefers-reduced-motion: reduce` disables the ambient loop and completes opening immediately.
- **Remaining Owner Gates:**
  1. Visual review of `playback_final_30fps.mp4`, `final_8_keyframes_vs_refs.png`, and `stage_e_ambient_comparison.png`.
  2. Physical Android/iOS device check before merging into `finalization/release-candidate` or integrating into `kannaryukkei/undangan-dina-yovi`.
