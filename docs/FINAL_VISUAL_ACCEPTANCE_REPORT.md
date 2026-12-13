# Final Visual Acceptance Report — Dina & Zulfan Wedding Envelope

**Branch:** `fix/owner-visual-acceptance`  
**Status:** `READY_FOR_OWNER_FINAL_REVIEW` (Visual acceptance belongs exclusively to the owner)  
**Scope:** Integrated execution of Stages A–E (`dz-seal` cleanup, unified card-envelope-camera transform, continuous `C²` motion reconstruction, mobile rendering optimization, and multi-zone ambient environment animation).

---

## 1. Visual Acceptance Checklist (14 Criteria)

| # | Criterion | Stage | Status | Evidence |
|---|---|---|---|---|
| 1 | Wax seal clean, zero burgundy halo during attach/peel/fall | Stage A (`9b8aa8c`) | Implemented & Verified | `0` burgundy pixels outside `r > 64.5 px` across `1.80–2.40s` (down from `3,799–3,803 px`); see `qa/evidence/owner-visual-correction/stage-a/stage_a_seal_strip.png` |
| 2 | Flap opening natural | Baseline + Stage B | Implemented & Verified | `OPEN_FLAP` + `REF08_FLAP_BEND` smooth perspective curve |
| 3 | Upper-left envelope geometry clean | Baseline | Verified | Clean silhouette, `0` mask islands/notches |
| 4 | Card extraction physically connected to envelope | Stage B (`e95c5c2`) | Implemented & Verified | Removed `cardFraming` differential scale/slip; `scaleX=1, scaleY=1, dx=0, dy=0`; see `qa/evidence/owner-visual-correction/stage-b/stage_b_continuity_strip.png` |
| 5 | Shading stable during 6–7s transition | Stage C/D | Implemented & Verified | Continuous extraction + pre-baked shadow; see `qa/evidence/owner-visual-correction/final/final_6_7s_shading_strip.png` |
| 6 | Card movement natural velocity & acceleration | Stage C (`c3e3799`) | Implemented & Verified | Single `smoothStep5` curve `[2.25, 7.35]`, peak `104.41 px/s`, `max |a| = 63.04 px/s²` (eliminated `-278 px/s` snap & `6x` surge); `qa/evidence/owner-visual-correction/stage-c/stage_c_velocity_plot.png` |
| 7 | Final zoom physically coherent | Stage B + Stage C | Implemented & Verified | Unified `1.649x` camera zoom (`camX=3.5, camY=-59`) overlapping extraction tail `[6.95, 10.8]` |
| 8 | Ref 08 framing matches approved reference | Stage B | Implemented & Verified | `qa/evidence/owner-visual-correction/final/final_ref08_comparison.png` |
| 9 | All 8 keyframes preserve individual visual identities | Stages A–E | Implemented & Verified | `qa/evidence/owner-visual-correction/final/final_8_keyframes_vs_refs.png` (`Ref 06` pose preserved at retimed `t = 5.05s`) |
| 10 | Flowers, vines, leaves, drapery, light subtly animated | Stage E (`7a8805e`) | Implemented & Verified | Independent multi-harmonic mesh warps (`148` triangles/frame); `qa/evidence/owner-visual-correction/stage-e/stage_e_ambient_comparison.png` |
| 11 | Ambient animation does not interfere with envelope/card | Stage E | Implemented & Verified | Shimmer restricted to left wall `(0..500, 0..540)`; `0` diff on envelope/seal; inpainted derivative `scene-ambient-plate.webp` |
| 12 | No visible compositing seams, ghosting, or layer defects | Stage E | Implemented & Verified | `bleed=0.9` triangle expansion + inpainted `scene-ambient-plate.webp`; `ambientTime=0` equals static `max_diff=0` |
| 13 | `prefers-reduced-motion` works correctly | Stage E + M4 | Verified | `reduceMotion=true` disables ambient loop and completes playback immediately (`M4 PASS`) |
| 14 | Mobile rendering remains efficient | Stage D + Stage E | Verified (Emulated) | Pre-baked card/seal shadows & plants blur; `+0.8 ms` median render overhead for ambient (`18.6 -> 19.4 ms` under `4x` CPU throttle) |

---

## 2. Ref 06 Retiming Decision (Stage C)

- **Original timestamp:** `6.38s`
- **Revised timestamp:** `5.05s` (`REF06_TIME = 5.05`)
- **Reason:** Pinning `cardOffset(6.38) = 116 px` forced a `~30 px/s` crawl over `3.68s` followed by a `6×` faster `-180 px/s` surge over `0.77s`. Placing `cardOffset` on one continuous `C²` curve `[2.25, 7.35]` puts `cardOffset = 116.06 px` naturally at `t = 5.05s`.
- **Visual pose fidelity:** `REF06_CARD_POSE` (`scaleX=674/685`, rotation, `dx=-1.1, dy=-2.39`), `cardArtwork` registration (`+1.75, -8.08`), and lighting/shading at `poseWeight = 1.0` are preserved identically at `t = 5.05s`.

---

## 3. Evidence Package Index

- Full 30 FPS playback: `qa/evidence/owner-visual-correction/final/playback_final_30fps.mp4`
- 8-keyframe comparison sheet: `qa/evidence/owner-visual-correction/final/final_8_keyframes_vs_refs.png`
- Stage A seal strip: `qa/evidence/owner-visual-correction/stage-a/stage_a_seal_strip.png`
- Stage B continuity strip: `qa/evidence/owner-visual-correction/stage-b/stage_b_continuity_strip.png`
- Stage C velocity/accel plot: `qa/evidence/owner-visual-correction/stage-c/stage_c_velocity_plot.png`
- Stage D mobile perf JSON: `qa/evidence/owner-visual-correction/stage-d/before.json` vs `after.json`
- Stage E ambient comparison & playback: `qa/evidence/owner-visual-correction/stage-e/stage_e_ambient_comparison.png`, `playback_stage_e_30fps.mp4`
- 6–7s shading strip: `qa/evidence/owner-visual-correction/final/final_6_7s_shading_strip.png`
- Ref 08 comparison: `qa/evidence/owner-visual-correction/final/final_ref08_comparison.png`
