# CP2 — Controlled rounded apex correction (D1 only)

Branch: `b2/cp2-rounded-apex`. Owner approval: D1 only. D2 (complete rectangular card) and D3 (hold-time pocket rim) are blocked.

## CP2-0 — Baseline verified (complete)

- Remote `b2/card-envelope-geometry` HEAD: `b956c0412edb450690e010c47f7bea626b4a9ea7` (CP1B3; not advanced).
- Remote `b1/scene-static-reconstruction` HEAD: `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad`, confirmed ancestor of the CP2 base.
- `main` at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc` (not touched).
- Working tree clean at branch creation.
- Read: CP1B3 diagnosis, CP1B3 correction specification, `B2_PROGRESS.md` (latest sections), `CLAUDE_START_HERE.md`, `PROJECT_RULES.md`.
- Tests executed: none yet.
- Noted tension: the specification lists A1 (black under alpha=0, finding C3) as a prerequisite of the tip change, while the CP2 task blocks fixing C3. CP2 will not fix C3; it will measure that the tip change adds no visible black pixels.

## CP2-1 — Implementation plan (complete)

- Plan: `forensics/b2/envelope/CP2_PLAN.md`. No rendering code modified yet.
- Tests on unmodified `00d5ca0` (scratch copy): `b1_checks.py` 89/89; `run_baseline_checks.py` 5/5 tests, 5/5 viewports.
- Card generator re-run reproduces the committed asset pixel for pixel.
- Next action: CP2-2 implement engine vertices, generator, asset.

## CP2-2 — First implementation (D1 only)

**Delivery (status: NOT yet applied on the branch).** The authoring session can commit text only and the connector token cannot write under `.github/workflows` (push rejected: missing permission). The change is therefore stored as the exact reviewed diff `forensics/b2/envelope/cp2/D1_engine_generator.patch` (`src/engine.js`, `prepare_assets_b1.py`; git blob ids after applying: engine `6d78612488a0a37a185c0b73365956869bc2e858`, generator `b7c329e1df22276c1ef70666fe5e116b709246ff`). The binary `assets/invitation-card-rect.webp` cannot be pushed as text; it must be regenerated. Recovery on a clone of this branch: `git apply forensics/b2/envelope/cp2/D1_engine_generator.patch`, then `python -c "import sys; sys.path[:0]=['.','qa']; import prepare_assets_b1 as P; P.rebuild_card_from_ref07(P.load_rgb(P.REF/'07.webp'), {})"` (do NOT run `main()`), then commit the three files. Expected: asset 684x612, git blob `fa7493229285fb1d0faac546d6e2ec9a22ddaca5`, visible-pixel sha256 (RGB zeroed where alpha=0) `77617ae17acc17c6ebd53acfd1084503492e884049d5543f146c138893b34b2c`. `b2-cp2-card-asset.yml.txt` is a tested-locally workflow that would automate this atomically; rename to `.github/workflows/b2-cp2-card-asset.yml` once a token with workflow scope is available.

**Source validation before editing.** Scene coordinates == Ref07 pixel coordinates (both 941x1672); `target` is a clip boundary (pocket drawn below it); last paper row = boundary - 1. At t=7.15, x=472..480: Ref07 1163, engine 1155 (8 px). The CP1B3 vertices fit Ref07 within 1.25 px for x=440..504 (polyline vs per-column paper bottom).

**Adjustments to the CP2-1 plan (evidence in this session):**
1. The rebuilt window is pixel columns 440..509 (polyline spans x=440..510), not "440..510" inclusive.
2. The old alpha edge sat 1-2 px above the new clip for x=440..450 as well (not only the flat run x=451..498), so alpha is raised across the whole window (`max(old, clip + 1 px tuck)`).
3. Height 612 kept: the apex needs rows up to scene y=1165 (>= 606 rows); 612 leaves 6 transparent spare rows. `CARD_PIVOT_Y` is a constant, rows 0..597 map identically.
4. The right shoulder (x>=505) is NOT changed (deferred "shoulder deviation"): the unchanged 500->540 segment is 1.4-4 px above Ref07 there (e.g. x=509: boundary 1147.4 vs Ref07 1149.5-1150). The plan's (510,1147) vertex is kept. A +-2 px gate therefore cannot honestly cover x=505..510; CP2-4 gates x=440..504 and reports 505..510 as informational.
5. Encoder: `lossless=True, exact=False` rewrites RGB under alpha=0 (not zeroed). Outside the window alpha and all visible pixels are identical; 61 invisible RGB values in columns 440..511 differ.
6. `C7_V_TOL` = 2.0 (`qa/b1_c3.py`), so the planned +-2 px gate is consistent with the existing tolerance.
7. First generator draft left the new rows black (real Ref07 RGB was not copied for rows 1158..last paper row). Found by visual inspection of the render, fixed before commit.

**Results (local Chromium 941x1672 DPR 1, scratch copies only; nothing under qa/evidence modified):**
- Paper bottom vs Ref07 at t=7.14/7.15/7.20, x=440..506 step 2: old max |err| 8 px; new |err| <= 1 for the apex (x=440..490) and <= 2 for x=440..504; -3 at x=506 (shoulder, see 4).
- Pixels changed vs old at t=7.15: 374, all inside x=440..509, y=1146..1163. Frames at t=0.78 identical. At t=2.7..6.8 an additional 3-73 pixels (<= 5/255 levels) change on the rotated card's left/right edges (raster noise from the taller image); t=8.5: 379 px in x=439..514, y=1145..1165.
- No new black pixels: darkest pixel in the tip box 20.8 (old 17.3). The dark band between tip and baked rim remains (mean min luma under the edge 27 vs Ref07 46): D3, not changed.
- Existing `qa/b1_checks.py` on the modified code (scratch copy): 80 PASS / 9 FAIL; the same invocation on the unmodified baseline: 89 PASS / 0 FAIL. The 9 failures: `card-alpha-matches-ref07-silhouette`, `ref06-artwork-alpha-mask-preserved` (card size 598 -> 612); `card-exposure-centerline-matches-05`, `c7-v-contour-held-2.04-7.15`, `mid-extraction-pocket-v-held-at-approved-depth` (apex constant 1156.75; engine edge is now ~1163 at x=465); `card-pocket-edge-matches-owner-directed-mid-extraction-profile` (V vertex list); `unrelated-regions-unchanged-vs-approved-baseline` (declared tip box not yet allowed); `mid-extraction-pocket-v-held-positive-control` (its faults are measured against the old apex); `c7-owner-silhouette-t2.40`.
- **Owner decision needed (OD-1):** `c7-owner-silhouette-t2.40` compares with a hand-drawn owner annotation (bottom 1131.6 at x=465) and a 26 px tolerance that was set to the old deviation (~24). A Ref07-faithful apex gives 30 px. Not widened; the gate's own note says the exact contour is gated by `c7-v-contour-held-2.04-7.15`.
- Build: `python build_standalone.py` OK (2214202 bytes, scratch copy).

**Next action:** apply the patch and regenerate the asset (see Delivery), verify blob ids, then CP2-3: capture t=7.14/7.15/7.20 and earlier frames from the committed state with enlarged crops (CI-generated evidence), compare with `reference/07.webp`.

## CP2-2 applied + CP2 QA + CP2-3 evidence (session of 2026-12-12/13; LOCAL commits, NOT pushed, NO CI run)

**Push status:** not pushed. The sandbox had no Git credentials and the GitHub connector is text-only (cannot carry the binary WebP). Recovery: `git fetch <bundle> b2/cp2-rounded-apex` from the delivered bundle(s), or `git am --binary` the patches. `CI: none run; parked workflow untouched.`

**CP2-2 (commit 0c3fd64).** Reviewed D1 patch applied (engine blob 6d786124..., verified). Asset regenerated with `rebuild_card_from_ref07` only (`main()` not run): 684x612, blob fa749322..., visible sha256 77617ae1... (all match). Alpha and visible RGB identical outside x=440..509; 0 black visible pixels; no other asset changed.
Deviation from the patch: `D1_GATE_X1` 507 -> 505 so the generator's +-2 px guard equals the formal acceptance window x=440..504 (505..509 recorded as informational). Asset byte-identical either way; generator blob is `8b2c7a3f...` (patch expected b7c329e1...).

**Environment control.** Unmodified B1 suite on 186c347: 89 PASS / 0 FAIL. On the D1 tree, unmodified suite: 80 PASS / 9 FAIL (the nine listed above). Matches the earlier session exactly.

**`qa/b2_cp2_checks.py` results (aggregate: PASS_WITH_OPEN_OWNER_DECISION; 127 PASS, 1 OPEN_OWNER_DECISION, 3 INFO, 0 FAIL, 0 INCONCLUSIVE).**
- Retargeted B1 on a scratch copy: 88 PASS + OD-1 open. 8 exact-once text retargets (card height 598->612 x4, apex constant 1156.75->1162.75 x2, V vertex run x2) plus one declared residual set: D1 tip box x=436..518,y=1138..1172 (all compared frames) and a t6.38-only residual (<=100 px, <=6 levels).
- Justification of the t6.38 residual: the strict identity gate flagged 2 px (x~112..117, y=839). Control `noise-origin-control...`: new engine with the OLD pixels padded to 612 rows reproduces the identical 56 px / <=5 levels, so the cause is resampling of the taller image, not the apex. **Needs owner acceptance; reversible by dropping that one snippet.**
- Apex gate x=440..504, +-2 px, t=7.14/7.15/7.20: PASS; max |err| 2 px (histogram new-Ref07: 0:20, -1:42, -2:3; columns at -2: 492, 494, 504). Systematic ~1 px high bias.
- Positive control: pre-change build FAILS the same gate (max 8 px at x=469..473) at all three times.
- Shoulder x=505..510 (informational): -2/-3/-2/-2/-3/-3 px at t=7.15. No corrective geometry.
- Integrity: no paper below clip, no gaps, no detached paper, 0 black px in tip box; dark px (<35 luma) in tip box 1076 old -> 802 new (Ref07 903); changes at t7.15 = 374 px, all inside the declared box; t0.78 bit-identical; no browser errors or failed requests (favicon excluded). Synthetic detector controls (black, confinement, clip) all reject their injected faults.

**CP2-3 evidence:** `forensics/b2/envelope/cp2/qa/evidence/` (full frames t6.38/7.14/7.15/7.20; 8x apex comparison sheets Ref07 | new | old | diffs; x4 diff images; earlier old-vs-new crops t0.78/2.40/6.38; `evidence_index.json`). Visually inspected t7.15: old apex is a flat shelf ~8 px high; new apex follows Ref07's rounded contour.

**Known/unchanged:** the dark crescent and baked rim under the tip remain (D3, not touched). OD-1 `c7-owner-silhouette-t2.40` unresolved (~30 px vs 26 px tolerance; tolerance and annotation untouched). D2/D3 not started.

**Next action:** push (see above), then run the parked workflow or CI on the pushed commit; owner to decide OD-1 and the t6.38 residual.

## CP2 reporting correction (2026-12-13; LOCAL, NOT pushed, NO CI run)

**Recovery.** The session-of-record commits `0c3fd64` and `c552bf8` were recovered from `cp2-full.bundle` (sha256 `48cf214a...`). The remote `b2/cp2-rounded-apex` HEAD was checked through the GitHub connector and equals the bundle prerequisite `186c347`. No Git clone was possible (sandbox network disabled).

**Fix.** `CP2_QA_RESULTS.json` had `phases.cp2 = null` because `phase_cp2.json` carries no `summary` key. `phase_aggregate` in `qa/b2_cp2_checks.py` now falls back to counting that phase's results.

**Regeneration.** Only the aggregate function was run, on the existing phase files. No rendering, asset generation or test phase was repeated. `results` is unchanged; `summary.head` still names the tested commit `0c3fd64`; only `phases.cp2` and `summary.generated_at` differ.

**Aggregate.** `PASS_WITH_OPEN_OWNER_DECISION`: 127 PASS, 3 INFO, 1 OPEN_OWNER_DECISION, 0 FAIL, 0 INCONCLUSIVE. Per phase: b1-baseline 89/89 (counted as one aggregate entry); b1 retargeted 88 PASS + 1 open; cp2 38 PASS + 3 INFO.

**Owner decisions (both unresolved).**
- t=6.38 resampling residual: **PENDING owner approval, not approved.** Proposed limits: t=6.38 only, at most 100 changed pixels, at most 6/255 channel difference, no global tolerance change. The QA runner already applies this proposed residual, so the PASS counts above depend on it.
- OD-1 `c7-owner-silhouette-t2.40`: **OPEN.** The 26 px tolerance and the owner annotation are unchanged.

**Next action:** owner publishes the bundle (fast-forward only), decides OD-1 and the t6.38 residual, then CI runs on the pushed commit.

## Publication and owner approval (2026-12-13; remote branch verified)

**Publication:** The owner imported and fast-forward-pushed the release bundle. Remote `b2/cp2-rounded-apex` is at `1840315a973026f1fc36f1f68010f21b45aae491`. The published commit chain is `0c3fd64` (D1 implementation), `c552bf8` (CP2 QA and CP2-3 evidence), and `1840315` (aggregate reporting correction). Engine blob `6d78612488a0a37a185c0b73365956869bc2e858`; generator blob `8b2c7a3fa5f74520e44939caf3a0358d0693ebdb`; card asset blob `fa7493229285fb1d0faac546d6e2ec9a22ddaca5`. Owner terminal verified bundle connectivity and the remote ref after push.

**Owner approval — bounded resampling noise (APPROVED, 2026-12-13):** The owner approves a maximum of 100 changed pixels and maximum 6/255 channel difference for the bounded resampling-noise allowances. Scope is explicitly split:
- The retargeted B1 identity residual is frame-specific to t=6.38 only (max 100 px / 6 levels).
- The CP2 confinement guard applies the same cap to the sampled `CONFINE_FRAMES` (t=0.78, 2.40, 6.38, 7.14, 7.15, 7.20, 8.50), outside the declared D1 tip box.
- t=0.78 has a separate strict exact-identity check and remains bit-identical (0 changed pixels / 0 levels).
- No global tolerance is widened, and no unrelated B1 checks are relaxed.

The noise-origin positive control remains the supporting evidence: the new engine with old card pixels padded to 612 rows reproduces the same 56 outside-box pixels with a maximum 5/255 channel difference.

**OD-1 remains OPEN:** `c7-owner-silhouette-t2.40`, approximately 30 px against 26 px. The owner annotation and tolerance remain unchanged.

**Publication state:** CP2-2, the CP2 QA runner, CP2-3 evidence, and the aggregate correction are now present on the remote branch. Historical notes above describing the work as local/not pushed were accurate when written and are superseded by this checkpoint.

**CI state at this checkpoint:** no CP2 GitHub Actions run has yet been verified. The parked `.yml.txt` file is the old apply/build workflow, not a QA workflow; do not activate it for this purpose. The next CI action is a dedicated read-only CP2 QA workflow that runs all QA phases on this published branch and uploads results/evidence as an artifact, without committing generated outputs.

## CP2 GitHub Actions activation (2026-12-13)

**Workflow:** `.github/workflows/b2-cp2-qa.yml` is now present and active on `b2/cp2-rounded-apex`. It runs the baseline B1 suite, retargeted B1 suite, CP2 gates, evidence capture, and aggregate in a read-only checkout. Results and generated visual evidence are uploaded as a 30-day Actions artifact; CI does not commit generated files or modify assets.

**Run 1:** `49044957406` on workflow-introduction commit `709688e2763293d4ede9843ee09a7984f2b957a2` failed before any job was created (0 jobs). This was a workflow configuration failure, not a QA/test failure.

**Workflow correction:** commit `4818187a8106cb5ef2bef10491d986077fc5f617` changed the job output directory expression to the supported `github.workspace` context.

**Run 2:** `49045015534` on `4818187a8106cb5ef2bef10491d986077fc5f617` successfully created the CP2 QA job. Checkout and Python setup completed; dependency/Chromium installation was in progress at this checkpoint. No QA result is claimed until the run completes.

**Owner approval:** bounded resampling-noise limits are approved and recorded in `CP2_QA_RESULTS.json` metadata and the section above. OD-1 remains open.

## CI verification and artifact preservation (2026-12-13)

**Run 2 — QA logic completed:** GitHub Actions run [49045015534](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49045015534), source commit `4818187a8106cb5ef2bef10491d986077fc5f617`, conclusion `success`. All baseline, retargeted B1, CP2, evidence and aggregate steps completed. Aggregate: `PASS_WITH_OPEN_OWNER_DECISION`, 127 PASS, 3 INFO, 1 OPEN_OWNER_DECISION, 0 FAIL, 0 INCONCLUSIVE. OD-1 `c7-owner-silhouette-t2.40` remains open (approx. 30 px vs 26 px); not waived.

**Artifact issue found after run 2:** the upload step warned that no files were found. The output path started with a dot (`.cp2-qa-output`), which Actions upload-artifact excludes by default. Thus run 2 is valid QA execution evidence, but it did not preserve a downloadable artifact.

**Workflow fix 1 (commit `a9f5783f896e6237a2d57cc660d6f35b7467282a`):** changed the output directory to the non-hidden `cp2-qa-output`. Run 3 `49045375735` was triggered on that commit; it passed setup, dependency installation and browser verification, and was running all QA phases at this checkpoint.

**Workflow fix 2 (commit `c88aacd157c7fc7dca95b8610e76685479e179ad`):** checkout now pins `ref: ${{ github.sha }}`, so the run tests the exact triggering commit rather than a moving branch name. Artifact upload now uses `if-no-files-found: error`, preventing a green run if the evidence directory is absent. Run 4 `49045436847` was queued behind run 3 at this checkpoint.

**Scope remains unchanged:** D1 is the only approved geometry correction. D2 (complete rectangle versus baked V) and D3 (hold-time pocket rim position) remain owner decisions; neither was implemented. The bounded resampling allowance remains approved in its previously recorded narrow scope.
