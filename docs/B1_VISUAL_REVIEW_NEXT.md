# B1 Visual Review — Partial Checkpoint (2026-12-11)

**Status: PARTIAL — NOT FINAL. Review B is not completed. Diagnosis only; no implementation changes.**

## Repository state and preflight

- Repository: `kannaryukkei/amplop-undangan-dina-yovi`
- Branch: `b1/scene-static-reconstruction`
- Live branch HEAD was reported by the reviewing Claude session as `e5e5ae7b4897f0e7affa10b3bb1428ac23ebab78`.
- Latest documented CI run at review time: [48683163550](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48683163550), recorded as failed on the existing `card-exposure-centerline-matches-06` check. The review session read repository records; it did not independently query the Actions API.
- Task 8 CI validation was not independently verified in that session. Existing repository records report seal gates passing, but this checkpoint does not certify the latest Task 8 implementation.
- `CONTINUATION.md` was stale relative to the reported live HEAD. Do not rely on its older status block without reconciliation.
- The reviewer regenerated assets locally. `dz-seal-coin.webp` was uncommitted in that local sandbox; no evidence indicates it was pushed. This checkpoint does not include generated assets.

## Review A — intermediate flap pose at t=1.90

### Reference mapping

- `reference/03.webp`: closed flap with lifted seal; valid target for the seal pose, not the engine's intermediate open-flap geometry.
- `reference/04.webp`: fully open flap with the seal already on the tabletop and only a narrow card glimpse.
- `reference/05.webp`: open flap with a later card-reveal pose; existing QA associates this with t=2.40.
- No approved keyframe directly represents the engine's reported intermediate flap angle of approximately 28.9° at t=1.90. The acceptance criterion for this intermediate pose remains unresolved. Do not treat Ref03 as a direct flap-geometry target merely because it is the seal target.

### Preliminary visual findings

- **Seal:** repository QA records and reviewer observations should be considered separately. The reviewer reported the seal position/size as matching Ref03 within existing gates, but noticed a burgundy backing disc around the gold rim. The asset alpha channel was not inspected. Verdict: **CORRECTION REQUIRED — visual backing difference observed; root cause not confirmed**.
- **Flap:** comparison against the fully open pose in Ref04/05 indicated a geometry difference. Preliminary measurements reported:
  - Reference apex y≈453; engine apex y≈474–479.
  - At y=700, reference width x≈158–776; engine x≈205–725.
  - Approximate measured area: reference 132k px vs engine 162k px.
  - Reference has rounded shoulders and a visible rim; engine appears more triangular with a sharper edge.
  - These measurements are preliminary and are not acceptance-grade until the crop, mask, and measurement method are attached/reproduced.
- **Card pop-in:** the reviewer reported `_drawCard()` starts at t=1.92 at full opacity, with approximate cream-pixel counts of 330 at t=1.90, 16.5k at t=1.94, and 81k at t=2.14. These are threshold-based estimates, not a validated QA gate. Potential discontinuity: **CORRECTION REQUIRED for further investigation**.
- **Flap acceptance:** no keyframe directly represents the intermediate t=1.90 pose. Whether this should be evaluated as an interpolation between Ref03 and Ref04 remains an open decision.

## Review B — pale cream strips at t=7.2 and t=10.8

**Status: PARTIAL — SOURCE-LEVEL DIAGNOSIS ONLY. PIXEL-LEVEL EVIDENCE BLOCKED.**

Previous status (earlier 2026-12-11 checkpoint, preserved): *"NOT REVIEWED. The reviewer reported rendering t=7.15, t=7.20, and t=10.80, but did not inspect those frames. No verified coordinates, root cause, or verdict are available."*

### B.0 Preflight (verified)

- Remote branch HEAD fetched through the GitHub API at the start of this session: `ed92306a321f7a63bb28797eb0414e125bd3cb6f` ("docs(b1): checkpoint partial visual review"). It matches the stated checkpoint. Previous commit: `e5e5ae7b` (docs, Phase 1B record).
- Read: `docs/B1_VISUAL_REVIEW_NEXT.md` (this file), `docs/B1_CHECKPOINT_LOG.md`, `src/engine.js` (blob `d89d9a97`), `reference/README.md`.
- Not read in this session: `docs/B1_RESULTS.md`, `qa/b1_checks.py`, `prepare_assets_b1.py`, and the asset alpha channels. Anything below about them is NOT verified.
- No file other than this Markdown report was modified. No `src/`, `assets/`, `qa/`, `.github/` change.

### B.1 Blockers (stated, not worked around)

1. **No engine frame was rendered or opened.** The analysis sandbox returned "Container rate limit reached for this organization" on every attempt (3 tries: clone, clone retry, raw download). No headless render, crop, or pixel measurement was possible.
2. **Committed frames exist but could not be viewed.** `qa/evidence/b1/engine_t7.15.png` (1,461,556 B) and `qa/evidence/b1/engine_t10.80.png` (1,320,973 B) are in the repo, but the contents API refused to display them (too large) and the sandbox download was rate-limited. Their provenance (which commit/run produced them, and whether they predate the Task 7 pocket changes or the Task 8 seal changes) is also unverified. There is no `engine_t7.20.png`.
3. Consequently there are **no verified strip coordinates, widths, or alpha-trace results**. Every statement in B.4–B.6 is either a source-code fact or a labelled hypothesis.

### B.2 Reference mapping (what was actually checked)

I opened `reference/07.webp` and `reference/08.webp` (both displayed at ~819 px wide; coordinates below are by-eye estimates scaled back to 941×1672, accuracy about ±5 px, NOT acceptance-grade).

| Engine time | Reference | Rationale |
|---|---|---|
| t=7.15 and t=7.20 | **`07.webp`** | Existing QA already maps Ref07 to t=7.15 (`card-exposure-centerline-matches-07`: ref y=563–1162, engine y=560–1157, per the Task 7 log). In `engine.js` the card offset, tilt, scale and pocket morph all finish by t=7.15 (see B.3), so 7.20 is the same pose. |
| t=10.80 | **`08.webp`** | Ref08 is a zoomed-in end state (camera push-in): card runs edge to edge, envelope V at the bottom, seal at the bottom edge. `TIMELINE.pushIn=[8.05,10.8]` ends at t=10.80. `08.webp` has no existing QA gate that I saw; this mapping is by composition, not by a gate. |

Observations from the references themselves:
- **Ref07 (t=7.15):** card approx x 123–804, y 563–1162. On both sides of the card, at y≈730–850, the envelope shows burgundy shoulders (interior/back wall). Above y≈730 the right side of the card borders the pale background wall (this is legitimately pale in the reference). The card is slightly wider than 670 px in my by-eye estimate (~680).
- **Ref08 (t=10.80):** no cream strip anywhere. The card spans the full 941 px width and is cropped by both frame edges; card top at y≈320. By-eye text-width ratios between Ref07 and Ref08 (title ≈1.65×, date line ≈1.68×) suggest an effective zoom of roughly 1.6–1.7× relative to Ref07. This is NOT a measurement; vertical offsets I tried to fit were inconsistent (≈1.5×), so treat the zoom as 1.5–1.7×.

### B.3 Verified source facts (read from `src/engine.js`; not pixel-verified)

All values from `sample(t)`, `_drawCard`, `_pocketLip`, `_drawPocket`, `_sceneTransform`. QA canvas is 941×1672 per the Task 4b manifest, so scene scale=1 and ox=oy=0.

**t=7.15 and t=7.20 are the same scene state.**
- `cardOffset = lerp(116,0,easeInOut(segment(t,6.38,7.15)))` = 0 for t≥7.15.
- `cardScale` reaches 1 at t=6.8; `cardTilt` reaches 0 at t=6.2; `cardShadow` reaches 0.34 at t=6.38.
- `_drawPocket` morph `blend=easeInOut(segment(t,6.38,7.15))` = 1 for t≥7.15.
- `flapOpen` ends at 2.82; `pushIn` starts at 8.05 (camera is identity until then).
- So between t=7.15 and t=8.05 the render is static. If t=7.15 and t=7.20 differ in the real render, that is itself a determinism bug and must be reported. Expected: identical.

**Card at t≥7.15:** `BOX.card` = x 120..790 (w 670), y 560..1158, no tilt, scale 1. Card centre x = 455; body spans x 75..867 (centre 471); `CX`=465. Gap card→body: left 45 px, right 77 px.

**Layers beside the card at t=7.15 (draw order in `_drawEnvelopeLayers`):** scene plate → body (`envelope-body-open.webp`, 75,812) → inner mouth (clipped to `MOUTH_CLIP`, y 812..1162) → flap back (flap≥0.52 so it is drawn before the card) → card (clipped at y≤1417) → pocket (clipped to the morphed V contour, drawn 75,850,792×608). Beside the card the only visible sources are the scene plate (y<812), body + inner-mouth + flap-back (y≥812), and the pocket below the V contour.

**t=10.80 camera (arithmetic from `_sceneTransform` + `sample`):** `camScale=1.4`, `camY=-20`, `camX=0`, fixed point `(465, 835)`.
- Screen x = 465 + 1.4·(x−465). Visible scene x range = 132.9 .. 805.0. Visible scene y range = 253 .. 1447.
- Card scene x 120..790 → screen x −18 .. 920. **The card overflows the left edge by about 18 px but stops about 21 px short of the right edge** (screen x 920..941 = scene x 790..805).
- Card top scene y 560 → screen y ≈ 430; card bottom y 1158 → screen y ≈ 1267.
- Ref08 shows the card top at about y 320 and the card cropped on both sides. The engine end state therefore also differs in vertical framing (~110 px lower card top), and zoom (1.4 vs about 1.5–1.7 by eye).

### B.4 Findings per frame

#### t=7.15 / t=7.20 — vs Ref07

- **Strips located: NONE VERIFIED.** No pixel evidence. I cannot give coordinates.
- Source-derived candidates (all UNCONFIRMED):
  - **H1 (card narrower than Ref07):** `BOX.card.w=670` vs an approximate Ref07 card width of ~680 (x≈123–804 by eye). If real, a strip of roughly 10–14 px on the right side would show scene plate (pale wall) or interior instead of card. Needs a pixel measurement of the card's left/right edge columns in `reference/07.webp` versus the engine frame. Existing QA for Ref07 checks vertical bounds only, as far as the log shows, so it would not catch this.
  - **H2 (asset content beside the card):** the body (`envelope-body-open.webp`, derived from Ref04) or `inner-mouth.webp` may carry pale card pixels where the card was visible in the source keyframes, which would show as cream next to the card where Ref07 shows burgundy shoulders. Requires an alpha/colour inspection of those two assets and an isolated-layer render.
  - **H3 (pocket morph / clip):** the pocket clip polygon at blend=1 starts at (80,850) and descends along the 29-point `target` contour. Pale pixels outside the card between the body edge and card edge would indicate the contour or body layer failing to cover the interior there. Requires isolated-layer render.
  - Not supported by the source: card shadow (alpha 0.34, dark), card tilt (0 at this time), pocket V reveal at card bottom (card bottom 1158 ≈ V bottom 1157).
- **Inside or outside the intended silhouette:** undetermined.
- **Verdict t=7.20: INCONCLUSIVE — BLOCKED (no pixel evidence).**

#### t=10.80 — vs Ref08

- **Predicted strip (source arithmetic, NOT pixel-verified):** one strip on the **right side only**, screen x ≈ 920..941 (about 21 px wide), starting at the card top (screen y ≈ 430) and running down the right edge of the card. For scene y 560..812 (screen y ≈ 430..783) the content at scene x 790..805 is the scene plate, which is pale wall in this region (compare the Ref07 right side above the shoulder). Below that the envelope interior/body layers show instead. On the left side, no strip is predicted (card overflows).
- **Inside or outside the card silhouette:** outside; it is background visible past the card edge because the end-state framing is too wide.
- **Likely cause (source fact + arithmetic, high confidence but unrendered):** `TIMELINE.pushIn` ends at `camScale=1.4` with `camX=0`. Covering the 941 px width with the 670 px card needs `camScale ≥ 941/670 = 1.405` if the card were centred, and more because the card centre (x=455) is 10 px left of the zoom fixed point (CX=465). At scale 1.4 the view spans 672 scene px (133..805) against a card spanning 120..790. Ref08 needs a larger zoom (by-eye 1.5–1.7×) and a different vertical focus.
- This is the same root cause class as the 10.80 strip reported earlier, but the earlier report had no coordinates.
- **Verdict t=10.80: CORRECTION REQUIRED (provisional) — cause is camera framing (`sample()` push parameters), not an asset alpha defect; confirm with one real render of `engine_t10.80.png` before authorizing.**

### B.5 Root-cause summary

| Frame | Cause | Status |
|---|---|---|
| t=10.80 | Push-in end framing: `camScale` 1.4, `camX` 0, focus (465,835) leaves ~15 scene px (≈21 screen px) of non-card pixels on the right, and card top ≈110 px below Ref08. Function: `sample()` (`camScale`, `camX`, `camY`) and `_sceneTransform()` in `src/engine.js`. | Source-derived; unrendered |
| t=7.15/7.20 | Unknown. Candidates H1 (card width), H2 (body/inner-mouth asset alpha), H3 (pocket clip). | UNCONFIRMED; blocked |

### B.6 Minimum recommended correction scope (not implemented)

- **t=10.80:** change only the push-in end state in `sample()` (`camScale`, `camX`, `camY` at t=10.8, with the same eased interpolation), calibrated against measured Ref08 geometry (card text/frame positions, card top y, edge-to-edge coverage), with a new QA check for Ref08 (card covers the full frame width at t=10.80; zoom/offset tolerance from measurement). No asset change expected.
- **t=7.15/7.20:** do not scope until the strip is located. After measurement, the minimal change is one of: card width/x calibration in `BOX.card` (H1), body/inner-mouth asset alpha repair in `prepare_assets_b1.py` (H2), or pocket-contour adjustment in `_drawPocket` (H3). Add a Ref07 horizontal-extent check beside the existing vertical centreline check.
- Do not combine the t=7.2 and t=10.8 fixes; do not touch the known Ref06 failure.

### B.7 Next action to unblock (exact)

1. In a working sandbox, download `qa/evidence/b1/engine_t7.15.png` and `engine_t10.80.png` (blob SHAs `d5b03844…` for t=7.15; raw URL base `https://raw.githubusercontent.com/kannaryukkei/amplop-undangan-dina-yovi/<sha>/qa/evidence/b1/`) **and** render fresh frames at t=7.15, 7.20 and 10.80 from the live HEAD, since the committed frames' provenance is unverified.
2. Pixel-diff 7.15 vs 7.20 (expected identical).
3. Crop and measure the left/right card edges and the bottom edge against `reference/07.webp`; crop the right edge at t=10.80 against `reference/08.webp` (confirm the predicted ~21 px strip at screen x 920..941).
4. For t=7.2: render isolated layers (body, inner-mouth, flap-back, card, pocket) and inspect the alpha of `envelope-body-open.webp` and `inner-mouth.webp` to decide between H1/H2/H3.
5. Update this section with measured coordinates and final verdicts.

## Scope and handover

- This is a partial checkpoint of the findings already reported in the review conversation, plus the Review B source-level diagnosis above.
- No source code, assets, QA thresholds, or workflows were intentionally modified as part of the visual diagnosis.
- No visual approval of B1 is granted.
- Next: complete B.7 (pixel evidence for t=7.15/7.20/10.80), then reconcile the t=1.90 flap acceptance criterion.
- Do not implement corrections, start Phase 2/3, or begin B2 without explicit operator authorization.


### B.8 Independent visual inspection of the existing CI artifact (2026-12-11)

**Evidence source:** GitHub Actions run [48726394666](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48726394666), artifact `b1-evidence-48726394666` (ID `16492765603`). The artifact contains `engine_t7.15.png`, `engine_t10.80.png`, and `reference07.png`. It was built from branch head `ed92306a321f7a63bb28797eb0414e125bd3cb6f`. The two commits after that source through review commit `92b008b` changed documentation, generated run-status/results, and text logs only; no source or runtime asset changes were recorded in that comparison. This is an inspection of the existing CI artifact, not a fresh render.

#### t=7.15 / inferred t=7.20 — Ref07

- The engine frame and Ref07 both show a pale wall/background gap to the right of the card. In the engine frame it is wider.
- A vertical-edge scan over rows y=620–790 gives the card's right edge at approximately x=789 in `engine_t7.15.png` and x=804 in `reference07.png`. The left edge is approximately x=122 in both. This indicates the engine card is about **15 px narrower on its right side** at this pose; the visible pale band is consistent with the scene background exposed by that narrower card, rather than proving a pale-pixel leak from the body/pocket assets.
- This does **not** rule out an additional alpha/compositing defect; isolated-layer renders and alpha inspection have not been performed.
- No t=7.20 image exists in this artifact. Source inspection shows the card offset and pocket morph have both reached their final values by t=7.15, the flap is fully open, and camera push-in does not begin until t=8.05. The seal is also at its completed landing pose. Therefore t=7.15 and t=7.20 are expected to render identically under the current deterministic engine. This is source-derived, not pixel-diff verified.
- **Updated verdict: CORRECTION REQUIRED for the approximately 15 px right-edge card-width mismatch; root cause class is likely card geometry/width.** The broader question of whether any additional pale strip is caused by asset alpha remains **INSUFFICIENT EVIDENCE**.

#### t=10.80 — Ref08

- Direct visual comparison of `engine_t10.80.png` with `reference/08.webp` confirms the end-state framing mismatch.
- In the engine frame, the measured right card edge is approximately x=919/920, leaving about **21 px** to the 941 px canvas boundary. The card top edge is approximately y=433 in the actual frame.
- Ref08 presents the card essentially edge-to-edge horizontally, with its top edge around y≈320 by visual inspection. The engine card is therefore also roughly 110 px too low in the frame.
- Source arithmetic agrees with the render: at t=10.80, `camScale=1.4`, `camX=0`, `camY=-20`; with the card box x=120..790 and y=560, the transformed right edge is x=920 and top edge y=430.
- **Updated verdict: CORRECTION REQUIRED — visually confirmed end-camera framing mismatch.** The likely correction area remains the push-in end state in `sample()` and its transform in `_sceneTransform()`; no asset-alpha change is indicated by this evidence.

#### Limits and next action

- These frames are valid visual evidence from the cited CI artifact, but t=7.20 was not separately captured.
- The 15 px t=7.15 right-edge difference is a measured card-boundary difference, not proof of the exact original "cream strips" report's full cause.
- No code, asset, QA threshold, or workflow was modified during this independent inspection.
- Keep the task diagnosis-only. Before an implementation is authorized, decide whether to address (1) the Ref07 right-edge card-width mismatch and (2) Ref08 end-camera framing as separate corrections. Do not bundle them with Ref06 or B2.
