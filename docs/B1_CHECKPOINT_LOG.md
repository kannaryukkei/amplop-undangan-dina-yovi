# B1 checkpoint log (continuation of B1_IMPLEMENTATION_NOTES.md)

Each checkpoint is its own commit on `b1/scene-static-reconstruction`.

| # | Commit | What |
|---|---|---|
| 1 | bd34877 | Measured corrections to the spec (docs only) |
| 2 | 66b4f6d | `b1_geometry.py`: velvet-rule silhouettes with straight-edge fits, foliage matte (hue rule + seeded GrabCut), `requirements-b1.txt` |
| 3 | 33f561b | `prepare_assets_b1.py` first working version |
| 4 | 927c3fe | Generator final: velvet-only fill with real grain, top-lip reflection, exact static foliage |
| 5 | a06da88 | `qa/b1_checks.py` |
| 6 | a6d8f01 | `qa/b1_finalize.py` |
| W | 05a791d | Workflow (committed last; this proved OAuth may write `.github/workflows/`) |
| 7 | f395b8e, fadcc00 | Engine card clip + `card-tail-hidden-below-envelope` test |
| 8 | this commit | Workflow builds the branch tip instead of the triggering SHA |

## Defects found by eye that numbers alone did not show
1. Foliage replacement in the 04 body layer leaked a yellow-green haze at the leaf edge (fill sampled the cream wall and leaf fringe). Fixed: fill only from velvet inside the silhouette; leaf fringe removal by a loose hue rule; real velvet grain tiled from a clean patch.
2. A smooth fill above the envelope top read as a blur band against the sharp wall. Fixed by reflecting the wall rows into the 36 px zone.
3. Fixing the silhouette alpha exposed a latent card defect: the card box ends ~22 px below the true envelope bottom, which the old fake 40 px table strip had been hiding. Fixed with a one-line clip in `src/engine.js` and a regression test (pale px below the envelope at t=2.0..2.6: old assets 31, true-alpha without clip ~4000, with clip 30).

## Process finding
With a queued run, the workflow built the triggering SHA and then `git rebase`d onto the earlier bot commit; both commits add the same result files, so the rebase would conflict and the commit step would fail without leaving any commit. Fix: check out the current branch tip.

## Tests that were weak and were replaced
- Gold-pixel seal test: matched tan fill (30k false px). Template matching with a positive control scored only 0.52 vs 0.37, too weak. Final test measures detail energy inside the seal disc (plate 0.36 vs 02 22.4).
- Notch test counted 1 px raster slivers and the soft contact shadow. Now measures the opaque silhouette only, after a 3x3 opening.

## Session 2026-12-10 (Asia/Bangkok), resumed after usage limit

Recon: branch at 1e47916 matched the last checkpoint; run 48541910059 green; no PRs; R5 branch untouched. Local rebuild
reproduced the four assets pixel-identically. The table above had no row for checkpoint 9 (e2957b5, workflow starts each run
with clean logs). Whether the earlier session held unpushed local work cannot be determined from the repository.
By eye, the "ALL PASS" frames still had large defects.

### B1-10: blur band and ghost rim around the envelope
- Problem: `dil_down()` grew the mask up by 14..28 px, not down, so visible wall was replaced with synthetic fill.
- Files: `prepare_assets_b1.py`, `qa/b1_checks.py`
- Fix: correct anchor; rim margin 4 -> 7 px; table strip under the envelope mirrored from real 02 rows.
- Tests: new `plate-wall-above-envelope-matches-02` (old p99 69.1 FAIL, new 8.0); full B1 suite PASS.
- Visual: t=0, t=0.78, plate-only inspected against 02. Band gone; very faint trace left at upper right.
- Commit 52b13f3; CI https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48546634625 success.

### B1-11: dark steps along the envelope bottom
- Problem: 04 velvet ends at y 1402..1409 but the silhouette runs to 1418; the documented row extension did not exist.
- Files: `prepare_assets_b1.py`, `qa/b1_checks.py`
- Fix: bottom strip taken from 02, exposure-matched per column.
- Tests: new `body-bottom-edge-is-velvet` (old 29.7% near-black FAIL, new 0%); suite PASS.
- Visual: bottom edge at t=0, 0.78, 7.2 matches 02. Contact shadow still greyer than 02.
- Commit 2d72200; CI https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48547423948 success.

### B1-12: top velvet lip
- Problem: moving layers start at y=812, 02 reaches y~800; flap-front's transparent top rows showed a dark line.
- Files: `prepare_assets_b1.py`, `src/engine.js`, `build_standalone.py`, `qa/b1_checks.py`, workflow, `assets/top-lip.webp`
- Dependency on shared engine geometry: 04 (open) sits lower at the top than 02, so the body layer could not simply be raised.
  A separate strip on the hinge, scaled by cos(theta), leaves the open pose unchanged.
- Tests: new `settled-top-edge-matches-02` (median 1 px, p95 2 px); suite and flap geometry PASS.
- Visual: closed top edge matches 02; strip folds away on opening; eight moments re-inspected.
- Commit dec43e9; CI https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48547918362 success.

Remaining issues: see `CONTINUATION.md`.

### Reconciliation before B1-13 (2026-12-10)
- Docs checkpoint 0de96f6 (status reconciliation, finalize text) had no entry here. Its run
  https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48548394585 passed (31 checks); bot HEAD 57affb4.
- Live remote HEAD, `qa/b1-run-status.json` and the Actions API agree. `main` adc7039 and R5 eafd04e unchanged.

### B1-13: stray dark triangles at both top corners (2026-12-10)
- Problem: `inner-mouth.webp` drawn x 75..858; closed outline at the hinge is x~84..854.
- Files: `src/engine.js`, `qa/b1_checks.py`, `qa/b1_finalize.py`
- Fix: clip that draw to the closed outline (`MOUTH_CLIP`). First attempt (rect 82..858) left a 3-4 px nub on the right and was
  rejected by eye. Hinge and timeline unchanged.
- Tests: new `inner-mouth-inside-silhouette` (original 36 px FAIL, rect attempt 10 px FAIL, final 0); suite + flap geometry PASS.
- Visual: t=0, 0.78, 1.9, 2.4 against refs 01, 02, 03, 04; triangles gone at both corners.
- Doubled crease steps: **B2**. The straight flap triangle does not reach the pocket V; below it show the inner mouth and the
  open-pose fold lines baked into the body layer from 04. Isolated layer renders confirm it.
- Commit 487ad04; CI https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48550251269 success; bot HEAD 3f49f81.
### B1-14 recovery audit (2026-12-10) — geometry committed, regression acceptance still open
- Remote geometry commits are present: `80f3016` (generator derives the body right edge from reference 02; body/pocket crops 792 px) and `62937c1` (engine body/pocket boxes 792 px).
- GitHub Actions run [48552205795](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48552205795) completed successfully. It rebuilt the assets and passed the 32 existing B1 checks. Its actual log contains no `settled-right-edge-matches-02` test.
- The generated report `qa/b1-generator-report.json` records the rightmost bottom vertex of `quad02` and `quad04_body` at x=864.8; generated body/pocket assets are 792 px wide. This supports the geometry change but does not replace a dedicated regression test or visual acceptance.
- `qa/b1_checks.py` still has no `settled-right-edge-matches-02` test. The claim in commit `62937c1` that it added this check is not supported by the committed file or CI log.
- `CONTINUATION.md`, `docs/B1_RESULTS.md`, and the report text in `qa/b1_finalize.py` still contain stale right-edge/next-task wording. Do not treat B1-14 as complete.
- Visual status: this audit verified GitHub files, generated report, and CI logs; it did not independently inspect new rendered image crops. Visual reinspection remains required.
- **Next single task:** implement the missing right-edge regression test, prove old geometry fails and current geometry passes, inspect the relevant rendered frames, update the generated report text, and checkpoint. No other defect is authorized in that task.


### B1-14 Task 2: old/current regression proof (2026-12-10)
- Temporary read-only comparison workflow added in commit `f9a2042`: `.github/workflows/b1-old-vs-current.yml`. It ran on GitHub Actions run [48567585265](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48567585265) and completed **SUCCESS**.
- The workflow used separate runner jobs and rebuilt assets independently from each checkout. Both sides overlaid the exact same `qa/b1_checks.py` from `feace52`; SHA-256 on both sides: `bc5eadcf6db0`.
- Old geometry `eefc2f4`: `settled-right-edge-matches-02` **FAIL**; 10 measured bands, max absolute deviation **6.65 px**, median **-4.45 px**, tolerance 3 px. The other 32 B1 checks passed; B1 suite exit code 1 due to the right-edge check.
- Current geometry `6901ca6`: the same check **PASS**; 10 bands, max absolute deviation **0.89 px**, median **-0.56 px**, tolerance 3 px. The deliberate 7 px shift positive control measured **7.93 px**; full B1 suite **33/33 PASS**, exit code 0.
- Comparison job explicitly reported identical test files and **Acceptance (old FAIL and current PASS, same test): MET**. Both measurement jobs and the comparison job completed successfully.
- This proves the regression test detects the previous right-edge shortfall and accepts the current geometry. It does **not** constitute visual approval of B1.
- Visual inspection of the relevant current renders remains outstanding. The generated `docs/B1_RESULTS.md` and `qa/b1_finalize.py` still contain the obsolete “right edge stops ~7 px inside 02” statement; reconcile in Task 3.


### B1-14 Task 3: stale right-edge finalizer status corrected (2026-12-10)
- Source commit `9a9db911b6cee457d7dcb40db68f39ca77f079a9` changes only `qa/b1_finalize.py`. It removes the obsolete right-edge defect from the `remaining` list and derives the report wording from the live `settled-right-edge-matches-02` result.
- The finalizer now asserts that the check exists and is PASS before producing a report, preventing a missing/failed regression check from being reported as fixed.
- It writes the automated measurement and the old/current comparison evidence into a dedicated Right edge section, explicitly stating that visual verification has NOT been completed and B1 is NOT visually approved.
- GitHub Actions run [48570723835](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48570723835) built source `9a9db911` and completed **SUCCESS**. The `b1_checks` stage passed all 33 checks, the finalizer ran, and the bot-generated report was committed.
- Generated report `docs/B1_RESULTS.md` no longer lists the former ~7 px right-edge shortfall as an outstanding defect. It reports current max deviation 0.89 px, median -0.56 px, tolerance 3 px, and the old/current proof (old 6.65 px FAIL; current 0.89 px PASS).
- Bot commit: `947f3e758f61ffc214aaba6febc2dae440473130`. The generated report and run-status file identify run 48570723835 as passed.
- **Task 3 complete.** Automated right-edge status is reconciled. B1 remains NOT visually approved; visual verification is the next task.


### B1 Task 4: visual verification of current renders (2026-12-10) — PARTIAL, NOT APPROVED
Docs-only checkpoint. No source, assets, engine geometry, finalizer or generated reports were changed. B2 not started.

**What was inspected, and how.** The Actions artifact `b1-evidence-48570723835` (ID 16416569965) could not be downloaded: the sandbox has no network and no Actions/artifact tool was available. Instead the committed copies in `qa/evidence/b1/` at remote HEAD `bb2192451f64e9427e1a1337da8b2d5dbe1beb55` were read through the GitHub contents API; their provenance relative to the artifact was not verified. Images opened and actually seen (displayed ~470 px wide, full frame only, no cropping or zoom possible): `qa/evidence/b1/frames/t_00.00.png`, `qa/evidence/b1/frames/t_00.90.png`, `reference/01.webp`, `reference/02.webp`. The measurements below are by-eye estimates from those downscaled frames, not pixel measurements.

**Could not be inspected (blockers).**
- `engine_t0.00.png` was refused by the tool (1,321,347 bytes, too large to display). The other large evidence images (`engine_t0.45.png`, `engine_t0.78.png`, `engine_t0.90.png`, `engine_plate_only.png`, `compare_02_t0.78_t0.00.png`, `diff_t0.78_vs_02_x4.png`) were not opened. `engine_t0.78.png` and `engine_t0.90.png` have the identical git blob SHA `80548788`, so the settled pose is the same file, but `engine_t0.78.png` itself was never viewed.
- **t=1.9 and t=2.4 renders are not in the repository** (the `frames/` folder has only t=0.00 and t=0.90). References 03, 04 and 05 were not opened. The open-envelope/card-reveal moments therefore have NO visual verdict.
- Detailed right-edge crops could not be produced (no way to crop remote images in this session).

**Findings per moment.**
- t=0 vs ref 01 — *correction required (probable, unconfirmed at full resolution).* Tilt direction and overall composition (plate, curtain, foliage, light) agree. But the render's right edge and bottom-right corner appear to stop roughly 14 px (at the 470 px view, about 25 px full-res) inside the corner of reference 01; the wax seal appears a few px up-left of 01. The 33-check suite only measures the settled right edge (t=0.78), so this is not covered by any automated test.
- t=0.78 (viewed as `frames/t_00.90.png`) vs ref 02 — *visually acceptable at coarse scale.* Body outline, right edge (top right ~x 425, bottom right ~x 432 at the 470 px view, as in 02), top and bottom edges, seal position and the lower-left foliage match 02; no blur band, ghost rim, corner triangles or notches visible. *Owner review required* for the contact shadow (known greyer/softer than 02; not judgeable at this scale) and the faint upper-right wall trace (not visible at this scale, so neither confirmed nor cleared).
- t=1.9 (flap opening) — **NOT INSPECTED** (no image available).
- t=2.4 (open envelope/card reveal, refs 04/05) — **NOT INSPECTED** (no image available).

**Classification.**
- Visually acceptable (coarse, full-frame): settled envelope silhouette and seal vs 02.
- Correction required (provisional): t=0 right edge / bottom-right corner (and slight seal offset) vs 01.
- Owner review required: contact shadow; upper-right wall trace; interior shading; Bloom 1 lower-right matte; everything at t=1.9 and t=2.4.

**Recommendation: CORRECTION REQUIRED (provisional, inspection incomplete). ACCEPT VISUALS is not supported by the evidence.** B1 remains **NOT VISUALLY APPROVED**; owner has not accepted anything.

**Next task (4b):** obtain the exact artifact (or commit small, viewable full-res crops plus t=1.9 and t=2.4 frames) and finish the inspection; confirm or reject the t=0 right-edge shortfall with a full-resolution crop before any fix is scoped.


### B1 Task 4b: full-resolution visual evidence captured and inspected (2026-12-10) — CORRECTION REQUIRED

This addendum supersedes the earlier Task 4 note above where it says the capture artifact could not be downloaded, t=1.9/t=2.4 were unavailable, or no crops could be inspected. Those statements accurately describe the earlier partial session only; Task 4b resolved the evidence-access blocker.

**Evidence provenance**
- Temporary read-only capture workflow: commit `c42bb5f5f9b8a22c681f571841eddb58f5116e90`, `.github/workflows/b1-visual-review.yml`.
- GitHub Actions run [48581181071](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48581181071): **SUCCESS**. Capture job and upload steps completed.
- Artifact: `b1-visual-review-48581181071`, ID `16423130536`, 10.9 MB; available until 2027-01-09.
- Artifact manifest identifies source commit `c42bb5f` and method: real engine rendered to a 941×1672 canvas via `canvas.toDataURL`, the same engine/canvas basis used by `qa/b1_checks.py`. It contains four full frames (t=0.00, 0.78, 1.90, 2.40) and twelve comparison/full-frame crops.
- The ZIP was downloaded and extracted. The frames and all comparison crops listed in the manifest were opened and visually inspected. This review is direct visual inspection, not an inference from numeric QA.
- No source, asset, engine, test, finalizer, or generated report was changed in this task.

**Findings**
- **t=0.00 vs reference 01 — CORRECTION REQUIRED.** Full frame and dedicated right-edge, bottom-right-corner and seal comparisons show visible registration differences. The envelope's initial pose/tilt and right/bottom-right boundary do not line up with reference 01; the seal is also slightly displaced. This is a visual finding, not a measured pixel-offset claim. The settled-pose right-edge test does not cover this initial pose.
- **t=0.78 vs reference 02 — broadly aligned.** Main envelope silhouette and right edge look close at the inspected scale. Dedicated contact-shadow crops show a remaining difference in shadow appearance/softness; do not mark the shadow accepted.
- **t=1.90 — FRAME INSPECTED, NO MATCHED-KEYFRAME VERDICT.** The render and flap-region crop were opened. Reference 03 is not established as a time-matched comparison for t=1.90, so this inspection does not prove a defect or acceptance at that timestamp.
- **t=2.40 vs reference 05 — VISIBLE COMPOSITION MISMATCH.** The current render exposes substantially more of the invitation card than reference 05. The card/envelope/front-pocket boundary relationship also differs. This is a visual discrepancy; its root cause (timeline, transforms, draw order, clipping, or layer geometry) has **not** been diagnosed. Do not change code based on an assumed cause.
- The previous concerns about the faint upper-right wall trace and interior shading are not cleared by this evidence set; they remain owner-review items.

**Disposition**
- Overall recommendation: **CORRECTION REQUIRED**.
- B1 remains **NOT VISUALLY APPROVED**. Owner acceptance has not been given.
- Do not begin B2. The doubled crease steps remain B2/out of scope.
- **Next single task: diagnosis only for the t=0 initial-pose mismatch.** Trace reference-01 registration, initial object transform/tilt, envelope silhouette boundaries and seal placement. Report the exact responsible parameters/layers and a proposed minimal fix, but do not edit source/assets until the owner authorizes the fix.
- After that diagnosis is reviewed, separately diagnose the t=2.40 card-exposure/front-pocket mismatch. Do not combine both fixes into one task.


### B1 Task 5: t=0 initial-pose diagnosis (2026-12-10) — DIAGNOSIS ONLY

Scope was limited to explaining the t=0 mismatch. No source, asset, test, workflow or generated report was changed.

**Source-level cause**
- In `src/engine.js`, `sample(0)` sets `objectAngle = -3.6°`. `_stationeryTransform()` applies only a 2D rotation around `(CX=465, PIVOT_Y=1149)`. There is no initial-pose x/y translation, scale, or perspective/keystone transform for the stationery group. The rotation eases to zero by t=0.78.
- The generated geometry report provides the source body quad (`quad04_body`): TL (81.9,812.0), TR (853.8,812.0), BR (864.8,1414.6), BL (88.5,1416.7); and the reference-01 target (`quad01`): TL (71.5,857.0), TR (830.7,793.6), BR (909.5,1386.7), BL (111.3,1453.2).
- Applying the current -3.6° rotation about (465,1149) to `quad04_body` predicts TL (61.5,836.7), TR (831.9,788.3), BR (880.7,1389.0), BL (106.1,1439.8). Target-minus-current corner residuals are respectively (+10.0,+20.3), (-1.2,+5.3), (+28.8,-2.3), (+5.2,+13.4) px. This agrees with the visual finding: the lower-right boundary is materially too far inward, while the top-left is too high.
- A best-fit similarity transform from `quad04_body` to `quad01` is approximately scale 1.002, canvas rotation -4.75° (about 1.15° more negative than current), and translation that moves the current pivot to approximately (476.4,1158.4), i.e. +11.4 px x and +9.4 px y. Even this best-fit rigid similarity has 7.0 px RMS coordinate residual and a 12.3 px maximum corner residual.
- The reference target is not a translated/rotated copy of the source quad: its left and right edges have substantially different slopes (keystone), while the source body quad is close to a parallelogram. A single global 2D rotation—and likely a rotation-only tweak—cannot align all four corners. The initial envelope needs a perspective-capable quad transform or equivalent corner-aware deformation, interpolated back to the settled geometry by t=0.78. These fitted numbers are diagnostic estimates, not approved animation parameters.

**Seal is a separate alignment check**
- From the opened t=0 comparison crop, gold-pixel centroid estimates are approximately (488,1160) in ref01 and (469,1149) in the engine render: roughly +19 px right and +11 px down in the reference.
- Mapping the engine seal anchor through the fitted body homography predicts about (479,1151), leaving an additional approximate +9 px x/+9 px y residual. Therefore do not assume the body transform alone will align the seal; verify its attachment anchor independently.
- A gold-pixel threshold also suggests the reference seal may be around 4–5% larger in visible diameter. This is only a crop/JPEG threshold estimate and must be visually rechecked before changing scale.

**Diagnosis**
- Primary cause: the engine's t=0 pose model has insufficient degrees of freedom for ref01. It uses rotation-only where the measured reference silhouette exhibits keystone/perspective plus an overall offset.
- Secondary issue: seal anchor (and possibly visible scale) requires independent verification after the body transform is solved.
- Do not attempt to cure the whole mismatch by changing only `objectAngle`; this may align one edge while worsening another.
- Task 5 is **complete as diagnosis only**. No code or asset fix has been attempted. B1 remains **NOT VISUALLY APPROVED**.

**Next action:** owner review/authorization for a narrowly scoped t=0 pose correction. If authorized, implement only the initial body/pocket group perspective transform and independently align the attached seal; preserve the t=0.78 settled pose and all later timeline behavior. Add a regression comparison against ref01 and inspect the same t=0 crops. Keep the t=2.40 card-exposure mismatch and all B2 work separate.


### B1 Task 6: initial closed-pose correction and verification (2026-12-10) — IMPLEMENTED / CHECKS PASS

Owner explicitly authorized this isolated correction with “ACC, GAS”. Scope was limited to the initial closed pose and the attached seal during the settle interval. The separate t=2.40 card-exposure mismatch and B2 remain out of scope.

**Implementation**
- `1670cc6`: replaced the rotation-only initial pose with a perspective-capable transform for the closed-envelope composite. The transform maps the initial envelope quad toward ref01 and interpolates to the original identity/settled geometry by t=0.78.
- `ce22759`: removed hairline triangle seams from the projective mesh with a small destination-clip overlap. Geometry and timing were not changed by this seam fix.
- `c11697c`: calibrated the source quad against the actual rendered contour rather than relying only on the generator's body quad; independently adjusted the attached seal mapping.
- `2f9f26e`: added regression checks for initial envelope registration and seal registration in `qa/b1_checks.py`.
- The transition composite is generated from the closed envelope layers during preload. The transformed rendering is used only while the settle value is below 1; at the settled state, the original layered renderer resumes. Flap opening, card extraction, and the seal peel/fall timeline remain on their existing paths.

**Automated verification**
- Run [48590374750](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48590374750): SUCCESS.
- Run [48590386516](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48590386516): SUCCESS; this later run built the source containing both the geometry calibration and the regression-test commit.
- Latest result: **35/35 B1 checks PASS**, project pipeline PASS; see `docs/B1_RESULTS.md` and `qa/b1-results.json`.
- `initial-envelope-pose-matches-01`: max absolute corner-coordinate deviation from ref01 = **0.49 px** (tolerance 3.5 px).
- `initial-seal-matches-01`: seal center error = **0.21 px**; visible gold-area ratio = **1.029** (allowed 0.88–1.12).
- Existing settled-pose / right-edge, static-background, foliage, mask, flap, and card-tail guards remain PASS.

**Direct visual inspection**
- Latest artifact: `b1-evidence-48590386516`, ID `16424553870`, 13.45 MB, expires 2027-01-09. It was downloaded and extracted.
- Opened `engine_t0.00.png`, `engine_t0.45.png`, and `engine_t0.78.png` from the real 941×1672 engine render.
- t=0.00: initial envelope perspective and seal now visually align with ref01; prior right/bottom-right shortfall is no longer visible at the inspected scale.
- Mesh seam artefacts seen in the first implementation were removed by the seam-fix commit; no grid/hairline pattern is visible in the final frame.
- t=0.45: intermediate pose remains coherent while settling.
- t=0.78: returns to the original settled pose; existing settled-pose checks against ref02 remain PASS.
- This is a direct visual inspection of the three listed frames plus automated registration evidence. It is not an overall B1 visual acceptance.

**Disposition**
- Initial-pose subtask: **IMPLEMENTED; AUTOMATED CHECKS PASS; VISUALLY REVIEWED**.
- Overall B1: still **NOT VISUALLY APPROVED** because the t=2.40 card-exposure/front-pocket mismatch vs ref05 and other separate review items remain open.
- No changes were made to `main`, `r5/milestone-a-baseline-audit`, or the production invitation repository. No PR or merge was created.

**Next single task:** diagnose the t=2.40 card-exposure/front-pocket mismatch against ref05 only. Do not assume its root cause or edit code until separately authorized.


### B1-15 / Task 7: t=2.40 card exposure diagnosis (2026-12-11) — ROOT CAUSE IDENTIFIED

- **Scope:** diagnostic only. No engine, asset, generator, or QA source changed.
- **Evidence:** visual-review run [48581181071](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48581181071), artifact ID `16423130536`, comparison `compare/t2.40_card_and_envelope.jpg`.
- **Measured comparison:** exposed card span is approximately 95 px in ref05 versus 309 px in the engine t=2.40 crop (about 3.25×). This is an approximate cream-pixel threshold measurement on the same labeled JPEG crop.
- **Root cause:** `prepare_assets_b1.py` defines the front-pocket alpha polygon as `(80,850) → (466,1158) → (852,850)` before closing the lower body. The resulting V-shaped transparent mouth reveals the card down to y=1158. Ref05 has a shallow, nearly horizontal lip around y=890, so the alpha geometry—not merely card timing or z-order—is the primary mismatch.
- **Secondary registration:** at t=2.40, normalized extraction = 0.10762, eased extraction = 0.004986, current offset = 278.60 px, nominal card origin y = 838.60 px. The visible card top is about 45–55 px lower than ref05.
- **Layer order:** card is drawn before the front-pocket layer and clipped at the envelope bottom; this is the intended occlusion direction. The card extraction interval and relevant transforms are unchanged since the visual-review capture. `prepare_assets_b1.py`, `front-pocket.webp`, `invitation-card-rect.webp`, and `reference/05.webp` are byte-identical between the capture commit and current HEAD.
- **Proposed minimum correction (not implemented):** replace the V-shaped top alpha boundary with a horizontal card-retaining lip around y=890, keeping the V crease as surface detail; raise only the initial card pose by about 45–55 px (provisional start offset ~225 rather than 280) while preserving the final offset of 0. Validate t=2.40 and later extraction poses against ref06/full reveal before accepting.
- **Disposition:** root cause identified; **IMPLEMENTATION NOT AUTHORIZED**. B1 remains NOT VISUALLY APPROVED. B2 and the t=0 correction remain out of scope.
- Detailed evidence and calculations: `docs/B1_T2_40_CARD_DIAGNOSIS.md`.


### B1-16 / Task 7 implementation: dynamic pocket mouth + card-pose calibration (2026-12-11)

- **Scope:** completed Task 7 implementation on `b1/scene-static-reconstruction`; no production files, `main`, or R5 baseline changes.
- **Iteration 1** (`a872a143`): horizontal alpha lip at y=890 and initial card offset 238 px fixed ref05 but flattened the pocket mouth at later reveal poses. Visual review identified the later-pose mismatch, so this implementation was superseded.
- **Iteration 2** (`37033c81`): the generator now stores the full front-pocket silhouette alpha. `src/engine.js` applies a time-varying pocket clip: original V before reveal, horizontal at t=2.40 (ref05), shallow center dip at t=6.38 (ref06), and original V at t=7.15 (ref07). Card offset is staged 238 px initially, 116 px at t=6.38, and 0 px at t=7.15.
- **QA refinement** (`63b517d1`): card-column detection ignores isolated cream/background flecks smaller than 10 px so edge guards measure the connected physical card, not stray pixels.
- **Regression checks:** added pocket source coverage and actual-render centerline comparisons for refs 05, 06, and 07. Final results:
  - ref05: reference y=802–884; engine y=803–889; top/bottom error 1/5 px; visible pixel-count ratio 1.155 — PASS.
  - ref06: reference y=676–936; engine y=676–935; error 0/1 px; ratio 1.056 — PASS.
  - ref07: reference y=563–1162; engine y=560–1157; error 3/5 px; ratio 0.996 — PASS.
- **Project pipeline:** [Actions run 48611928898](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48611928898) SUCCESS; **39/39 B1 checks PASS**. Source built: `63b517d151b541177d1c0d5930082bd9b90dc6d4`. Generated-assets/evidence commit: `76026d291fcdbecc70be7258897611ac622f5903`.
- **Visual evidence:** [run 48610528360](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48610528360), artifact `16435472455`, contains full/crop comparisons at t=2.40, 6.38 and 7.15 against refs 05, 06 and 07. [QA artifact](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48611928898) ID `16437551067` contains regenerated assets and B1 render frames.
- **Disposition:** Task 7 implementation and numeric QA are complete. The ref05/ref06/ref07 card-exposure mismatch is corrected within the measured centerline tolerances. This is **not an overall B1 visual approval**. The pale cream strips around the card seen near t=7.2/10.8 remain listed as a separate open visual defect, along with other B1 issues. B2 remains out of scope.


### B1-17 / Task 8: seal attachment and tabletop reconstruction (2026-12-11)

- **Forensic baseline:** diagnostic Actions run [48635997450](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48635997450), artifact ID `16451635181`. All seal pose measurements below use the same HSV gold segmentation on the reference and rendered frame.
- **Verified ref03 mismatch:** reference seal bbox `[402,1070,139,137]`, center `(471,1138)`; engine t=1.90 bbox `[392,1054,120,100]`, center `(451.5,1103.5)`. Engine was 19.5 px left, 34.5 px high, 19 px narrower and 37 px shorter. Source pose at t=1.90 was detached, with `sy=0.852`, despite the reference showing the seal still seated at the flap tip.
- **Asset defect identified:** `assets/dz-seal.webp` contains burgundy envelope texture outside the gold medallion. Reusing it after detachment creates a visible red backing/halo on the wooden tabletop.
- **Implementation on B1:** `_sealPose()` keeps the seal attached through t=1.90 and follows the flap-tip position with calibrated offsets. The seal scales uniformly toward the ref03 target. Detachment is staged from 1.90–2.02 s; the fall completes at 2.40 s. The landing pose remains circular/upright rather than vertically squashed or bouncing.
- **Separate landing asset:** `prepare_assets_b1.py` now generates `assets/dz-seal-coin.webp` from the original seal source with a circular antialiased alpha matte; the original source remains in use while the seal is attached. This removes the burgundy envelope plate from the tabletop pose.
- **Regression coverage:** QA now checks the t=1.90 seal bbox/center against ref03, verifies the detached asset alpha, and checks that the t=2.40 rendered coin is round. Reference and engine seal crops are exported for visual inspection.
- **Measurement caveat:** the first landing-reference HSV segmentation joined the coin to warm tabletop highlights, so its ref04–07 bounding boxes are diagnostic-only and are not used as an acceptance target. The rendered isolated-coin gate is independent of that unreliable reference segmentation.
- **Pipeline status:** pending a fresh Actions run against the corrected 156×156 source dimensions. An earlier attempt failed before QA because the generator initially assumed a 141×141 source; the source is actually 156×156 and that guard has been corrected. Do not treat the older failed run as validation of the latest implementation.
- **Separate open issue:** the pre-existing `card-exposure-centerline-matches-06` guard failed on the prior pocket-reveal change (ref06 bottom edge y=936 vs engine y=919; 17 px). It must be resolved independently; do not weaken this check merely to make the seal work pass.
- **Disposition:** seal implementation and evidence are on `b1/scene-static-reconstruction` only. Overall B1 remains **NOT VISUALLY APPROVED** pending the fresh render review and remaining card/pocket issue. No PR or merge.
