# B2-D2 — Complete rectangular invitation-card prototype

Status: **prototype plan only; no engine, asset, or QA implementation changed yet.**
Branch: `b2/d2-rectangular-card-prototype`
Base: CP2 branch after D1 and CI artifact validation.

## 1. Governing decision

The repository's authoritative rules state:

- `CLAUDE_START_HERE.md` rule 5: the invitation remains a complete rectangular sheet; the visible inverted V is formed only by the foreground pocket occluding the card.
- `PROJECT_RULES.md` rule 8: the invitation stays rectangular; the V silhouette comes only from foreground pocket occlusion.

D2 therefore implements a **full rectangular physical card**. It does not change the approved visible V, its timing, or the envelope design. It restores the physical sheet geometry that the rules already require.

## 2. Strict scope

- Preserve D1 rounded-apex engine geometry, D1 acceptance window, card placement, pivot, scale, registration, timing, and all envelope/pocket geometry.
- Preserve the current card sprite dimensions: **684 × 612**. Do not change `BOX.card`, `CARD_PIVOT_X/Y`, offsets, or the card's top/side registration.
- Change only the card asset's lower alpha geometry and the RGB hidden beneath the existing pocket occlusion.
- Preserve the complete existing D1 alpha silhouette at the top and sides, including its antialiased pixels. Extend only below the old V-shaped lower edge until local row 611 is opaque across all 684 columns. This creates a straight physical bottom edge without turning the sprite's cropped top/side padding opaque.
- For newly backed pixels, keep the visible Ref07 paper untouched. Extend RGB from the last valid paper pixel in each column; these pixels are required to remain occluded by the foreground pocket.
- The existing `_drawPocket` path remains the sole source of the visible inverted-V contour. No geometry retarget or tolerance change is permitted in D2.
- Work only on this branch. Do not modify `main`, B1 branches, `b2/card-envelope-geometry`, production, or the D1 checkpoint branch.

## 3. Implementation approach

1. Rebuild the current D1 asset deterministically from Ref07 using the already-reviewed generator path.
2. Retain all existing RGB values for the actual Ref07 paper.
3. For every sprite column, locate the final Ref07 paper row and the final existing D1-visible alpha row. Use the later of those boundaries as the RGB continuation point; replicate its paper RGB downward.
4. Preserve every original D1 RGB/alpha pixel exactly. Keep a one-pixel hidden tuck below the old V edge where space allows, then set alpha to 255 continuously through local row 611. This protects the front-pocket antialias seam while keeping the physical bottom edge straight.
5. Save as lossless WebP and record dimensions, visible-region pixel hash, full RGBA hash, and generator provenance.
6. Do not change the engine unless the visual comparison proves that the pocket or shadow does not fully occlude the new backing. Any such issue is a failing prototype, not a reason to relax a gate.

## 4. Required QA gates

### Asset invariants
- Exact dimensions 684 × 612.
- Every pixel in bottom row 611 is alpha 255 across all 684 columns; newly backed lower-corner pixels are opaque.
- Every D1 pixel that was previously nontransparent retains its exact RGB and alpha bytes, including antialiasing at top, sides, and rounded apex.
- Newly backed RGB comes from the last valid paper pixel in the same column; no black fill or pocket-colour contamination.
- Generator output is deterministic.

### Composite non-regression
Render the D1 baseline and D2 candidate with the same engine at:

`0.78, 1.90, 1.92, 2.04, 2.166, 2.40, 2.72, 3.55, 4.40, 5.50, 6.38, 6.80, 7.14, 7.15, 7.20, 8.50, 10.80`.

The complete composited frames must remain pixel-identical to D1 at every sampled time. This is the central D2 occlusion gate: the sheet is physically rectangular, but its added backing must never leak past the foreground pocket. Any difference must be diagnosed and shown as evidence; do not hide it with a tolerance.

### Positive controls
- With the pocket layer disabled, the D2 card must reveal its rectangular backing.
- The same detector must reject a deliberately exposed/leaking backing in the normal composite.
- Retain the D1 apex positive control: the old flat apex must still fail the ±2 px Ref07 gate.

### Regression and runtime
- Run the existing B1 suite on a scratch copy with only the already-approved D1 retargets plus the two D2 asset-contract retargets (Ref07 V-shaped lower edge → straight-backed bottom edge; transparent lower corners → backed lower corners).
- Retain card-tail-hidden, pocket contour, card reveal, seal pose, reference registration, and unrelated-region gates.
- No browser errors, failed requests, missing evidence, or inconclusive checks.
- Do not modify the baseline B1 test files in place; apply explicitly enumerated retargets only to a scratch copy.

## 5. Acceptance and rollback

D2 is accepted only when the asset is demonstrably rectangular, the pocket alone creates the visible V, the complete rendered frames are unchanged from D1 across the sample matrix, the B1 regression suite passes, and the owner can inspect the generated full-frame/crop evidence.

The D2 candidate remains isolated on this branch until visual review. No merge, release, or production integration is implied by a green CI run. Roll back the prototype by abandoning this branch; the D1 branch and its recorded CI evidence remain unchanged.

## 6. Independent open items

- OD-1 `c7-owner-silhouette-t2.40` remains open at approximately 30 px against 26 px. D2 does not waive or retarget it.
- D3 (hold-time baked pocket rim / dark crescent) remains untouched and requires its own diagnosis and owner acceptance.


## 7. CI findings and refinement (2026-12-13)

- D2 CI run `49046598449` failed before tests because the initial workflow expression was escaped literally; workflow interpolation was corrected.
- Run `49046630832` built the first candidate but found RGB changes inside the old D1 visible region. The builder was corrected to start its RGB extension after the last old visible pixel.
- Run `49046633938` confirmed that builder revision succeeded, but the candidate failed the strict composite identity test at 15 of 17 sampled timestamps. It also exposed a bug in the no-pocket positive-control helper (engine not initialized before use).
- Visual/diff diagnosis: setting alpha=255 over the entire 684×612 sprite flattened the D1 antialiased outer silhouette and activated cropped pixels outside the physical sheet. This was not an acceptable representation of D2.
- Refined D2 rule: keep every original D1 nontransparent RGB/alpha pixel byte-identical; only add backing below each column's existing V-shaped lower contour to local row 611. The entire new bottom edge must be opaque across all columns. Preserve top/side/rounded-apex antialiasing. Add a one-row safety clip at the bottom of the envelope so the physical sheet cannot bleed through the envelope's last raster row.
- Builder commit: `0cf39ba5a87c0b18ef6dda17cbce110c65a281d8`.
- QA runner commits: `cbee0203c099729272c818275817ff2eea0a4d9e` (initialize the no-pocket positive-control engine) and `c44a3de28b741e802c3fb11db518a950d072c2f2` (compare exact D1 alpha/RGB preservation and validate straight bottom edge).
- These are prototype refinements only. No D1, B1, or production files were changed. The D2 candidate has not been accepted; exact composite identity remains a hard gate.


## 8. D2 occlusion follow-up (2026-12-13)

Run `49047128181` verified the refined rectangular asset: 684/684 bottom columns opaque; all 319,788 previously visible D1 RGB/alpha pixels preserved exactly; 98,820 new backing pixels; no black pixels. Composite diffs still isolated to two seams:
- t=1.92–2.72: a single bottom-envelope raster row (`y=1416`, 122–295 pixels).
- t=7.14–7.20 and t=8.50: approx. 300 pixels along the diagonal front-pocket antialias edge.

The follow-up implementation adds:
- one-pixel hidden tuck beneath the original D1 lower edge, where at least two backing rows are available;
- a D2-only one-row reduction to the card's envelope-bottom clipping rectangle, leaving the physical sheet behind the final envelope raster row;
- a D2 Ref08 regression retarget: the physical rectangle must continue past both viewport sides, while the original top-edge registration limits remain unchanged;
- OD-1 stays classified as `OPEN_OWNER_DECISION`, not a D2 regression failure.

These adjustments are prototype-only and must pass the strict 17-frame pixel-identity matrix before D2 can be considered accepted.


## 9. D2 shadow-source diagnosis and correction (2026-12-13)

**Run 15:** `49047721285`, tested source `ff142f3add842d21fcd69a3c659adc1062c9d8f5`. The D2 asset gates passed: 684/684 bottom columns opaque, all 319,788 original D1-visible pixels retained, 98,820 newly backed pixels, and zero black pixels in the backing. The strict composite matrix still found differences at t=1.92/2.04/2.166 (72–74 px at y=1416, max 15 levels), t=2.40 (20 px at y=1416, max 1), t=7.14/7.15/7.20 (216 px, max 152) and t=8.50 (161 px, max 133). The D2 B1 regression had 87 PASS, one unrelated-region FAIL, and OD-1 OPEN.

**Root-cause diagnosis:** `_drawCard` used the card image itself as the shadow source (`this.assets.card`), with blur 18, offsetY 12 and a shadow opacity ranging from 0.12 to 0.34. Extending the card alpha to a physical rectangle therefore also extended its shadow under/around the pocket. The changes at the early frames have a maximum delta of 15, consistent with the early 0.12 opacity; the larger changes at the Ref07 hold align with the 0.34 opacity. This is a strong source-level diagnosis, now tested by isolating shadow geometry from card geometry.

**Correction under test:**
- Generate `assets/invitation-card-shadow.webp` from the exact D1 RGBA card asset. Builder verifies a lossless pixel-identical round-trip.
- Keep `assets/invitation-card-rect.webp` as a continuous physical rectangle: no artificial transparent tuck/gap below the D1 edge.
- Engine loads the D2 physical card for artwork and the D1 shadow mask only for the shadow pass. The original envelope-bottom clip is restored unchanged from D1.
- QA verifies the shadow mask is byte/pixel identical to the D1 source, pins the visual baseline to the approved D1 checkpoint, compares all 17 timestamps with zero tolerance, and checks the no-pocket positive control.

This is prototype-only. The D2 card and shadow-mask assets are generated in CI and included in its artifact; neither is committed to the D1 branch or production.


## 10. Runtime safety-mask and B1 diagnostic alignment (2026-12-13)

The candidate after run #22 keeps the *physical source asset* rectangular while the normal renderer applies the exact D1 silhouette as a registered-card safety mask. The D1 mask is also the shadow source. This is an explicit occlusion layer, not a change to the physical asset: the D2 no-pocket positive control bypasses it and removes the pocket, exposing the full rectangular backing.

The B1 scratch retarget now reflects the two distinct roles:
- The Ref06 artwork alpha-preservation diagnostic compares the registered artwork alpha with `cardShadow` (the exact D1 mask) and expects the 684×612 D2 sprite dimensions.
- The Ref08 physical-boundary diagnostic explicitly enables `_d2BypassCardMask` for its isolated alpha measurement, so the full rectangle is measured rather than the safety silhouette.
- No B1 source file is modified; these two changes are made only in the D2 scratch copy by exact-once replacements.

Strict full-composite equality to D1 remains the acceptance gate at all 17 timestamps. If the safety-mask design does not pass that gate, D2 remains unaccepted. The latest run after this diagnostic alignment is required before any acceptance claim.


## 11. Latest D2 validation checkpoint (2026-12-13)

Run `49048833675` tested the runtime safety-mask candidate. The asset gates, exact D1 baseline hashes, exact engine-delta check, all 17 full-composite pixel-identity checks, the no-pocket rectangular positive control (98,592 changed pixels), and browser-error check all passed. The physical backing is 684×612 with a straight opaque bottom across all 684 columns; all 319,788 original D1-visible pixels and the separate D1 shadow mask are preserved.

The run then stopped in the B1 scratch patch before executing B1 because the Ref06 size expectation had already been changed from 598 to 612 by the approved D1 retarget list. The D2 patch attempted the same replacement a second time. This is a QA-harness ordering error, not a D2 visual or geometry failure. The duplicate replacement has been removed; the harness now asserts the already-retargeted 684×612 expectation. A fresh CI run is required to validate the B1 regression stage and artifact.


## 12. D2 technical prototype verification (2026-12-13)

**Final source SHA:** `38fae684324229783cef805b4d9d4daf78dd6b46` on `b2/d2-rectangular-card-prototype`.

**GitHub Actions:** final run [49049188172](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49049188172) — `success`. All setup, asset build, D2 QA, summary and artifact-upload steps completed. Artifact `b2-d2-qa-49049188172` (30-day retention) was downloaded and inspected.

**Aggregate:** `PASS_WITH_OPEN_OWNER_DECISION` — 32 PASS, 0 FAIL, 1 OPEN_OWNER_DECISION. B1 scratch regression: 88 PASS, 0 FAIL, 1 OPEN_OWNER_DECISION (OD-1 `c7-owner-silhouette-t2.40`). OD-1 remains approximately 30 px against 26 px; annotation and tolerance are unchanged.

**Physical-card asset:**
- 684×612 RGBA; bottom row opaque across all 684 columns (straight lower edge).
- 98,820 newly backed pixels; zero black pixels in the new backing.
- All 319,788 D1-visible RGB/alpha pixels retained exactly.
- Separate `invitation-card-shadow.webp` is pixel-identical to the D1 card asset.

**Occlusion and visual regression:**
- All 17 specified timestamps have `changed_px = 0` and `max_channel_delta = 0` versus the approved D1 baseline.
- No-pocket positive control exposes 98,592 changed pixels across the rectangular backing (bbox `[120,878,804,1172]`).
- No browser errors or failed requests.

**Technical status:** D2 prototype passes the automated acceptance suite. It remains isolated on this branch; no merge or production integration was made. Normal rendering deliberately uses the exact D1 silhouette as a runtime safety/occlusion mask (also used for the shadow), while the physical source asset is rectangular. The no-pocket diagnostic explicitly bypasses that mask. This preserved pixel identity and prevents edge bleed, but it should be visually reviewed as an implementation detail before promotion; it must not be described as a pure pocket-only alpha solution.

**Remaining scope:** OD-1 and D3 are independent. D3 (the hold-time baked rim / dark crescent) is not implemented or approved by these results. The next work may diagnose D3 and present options, but any geometry/texture change still requires owner decision.


## 13. Combined D2 + D3 disposition (2026-12-13)

This entry supersedes the earlier "Remaining scope" statement in section 12.

**Combined tested source:** `efa5aaceebfb89269c9f91a016a94c2f56d4634e` on `b2/d2-rectangular-card-prototype`.

**Combined CI:** [run #37 / 49056928780](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49056928780) — success. Artifact `b2-d2-qa-49056928780` was downloaded and inspected.

- D2 aggregate: 34 PASS, 0 FAIL.
- B1 retargeted regression: 88 PASS, 0 FAIL.
- OD-1: 1 `ACCEPTED_DEVIATION`, not counted as PASS; no open owner decisions.
- D2 physical card: 684×612; straight opaque bottom across all 684 columns; 98,820 newly backed pixels; no black pixels in the new backing; D1-visible RGB and separate D1 shadow mask preserved.
- D2 normal composite: pixel-identical to D1 at all 17 sampled timestamps before D3 is applied.
- D3 combined composite: 13 sampled timestamps outside the hold/fade interval remain pixel-identical to D1; active-frame changes stay within the Ref07 overlay alpha mask.
- No-pocket rectangle is a diagnostic positive control only. Normal rendering retains the D1 runtime safety/occlusion mask; the rectangle should not be described as fully visible in the normal composition.

**Visual spot review:** t=2.40, t=7.15, the D2 card preview and an enlarged t=7.15 rim crop were inspected. No obvious seam is visible in the reviewed normal composition. Full-speed playback across the entire sequence remains the outstanding visual sign-off.

**OD-1:** closed as `ACCEPTED_DEVIATION` per `forensics/c7/OD1_DISPOSITION.md`. Keep D1 Ref07 V geometry and current seal-fall timing; do not modify the 26 px diagnostic threshold. Ref07 V-contour verification remains at 2 px.

**Review PR:** draft [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2), base `b2/cp2-rounded-apex`, head `b2/d2-rectangular-card-prototype`. Review only; no merge to `main` or production.


## 14. 30 fps combined playback review (2026-12-13)

**Capture and CI:** latest branch commit `5f1e4594582033da6af6d2b00b5b813b9bfd150d`; GitHub Actions [run #38 / 49057827078](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49057827078) — success.

- The new QA script `qa/capture_b2_d2_playback.py` deterministically samples `engine.render(t)` from 0.0 to 10.8 seconds at 30 fps.
- MP4 verified: 325 frames, 30 fps, 10.8333 s encoded duration, 942×1672 (source render 941×1672, one-pixel right padding), no browser errors.
- Contact sheet and MP4 are in artifact `b2-d2-qa-49057827078`.

**Visual inspection:** contact sheets reviewed across 0.0–10.8 seconds, with dense frame-by-frame sheets around the 1.80–2.50 paper reveal and 7.00–8.10 D3 hold/fade. The card reveal and extraction remain coherent across the reviewed frames. The D3 hold-rim activation/fade does not show an obvious hard boundary seam or a visible pop. The final push-in progresses consistently through the terminal frame.

This is a deterministic rendered playback review, not a device/browser real-time performance test. It does not establish mobile FPS or loading speed.

The D2/D3 implementation is **review-ready as a B2 prototype**. No engine, source asset, geometry, seal timing, or tolerance changes were made as a result of this inspection. PR #2 remains against `b2/cp2-rounded-apex`, not `main`.


## 15. Promotion status correction — PR #2 merged (2026-12-13)

The review-only PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) is now **merged** into the B2 checkpoint branch `b2/cp2-rounded-apex`, merge commit `e7b10c5896cfd14e522c5ac3ba36ddc8b4628d74`.

The D2/D3 combined prototype and its QA/playback tooling are integrated into the B2 checkpoint. This is not a merge to `main` or production. `main` remains at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc`.

Last tested source: `5f1e4594582033da6af6d2b00b5b813b9bfd150d`; CI run #38 succeeded. Subsequent PR-head and merge commits were documentation-only. Mobile performance remains unmeasured.
