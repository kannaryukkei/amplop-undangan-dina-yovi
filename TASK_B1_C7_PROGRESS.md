# TASK B1-C7 — INITIAL PAPER SNIPPET: PROGRESS LOG

Repository: `kannaryukkei/amplop-undangan-dina-yovi`
Authorized branch: `b1/scene-static-reconstruction`
Production repo `kannaryukkei/undangan-dina-yovi`: not accessed, not modified.

## CP0 — Safety baseline (2026-12-12)

| Item | Verified value |
|---|---|
| Remote branch HEAD at start | `ae1979684af066d67ecca304366ba2b9d4870492` (matches task reference; read via GitHub connector `list_branches` + `get_commit`, and `git rev-parse HEAD` in a fresh read-only clone) |
| Working tree | clean (`git status --short` empty in fresh clone; HEAD tip is a docs-only human commit) |
| Baseline CI | run `48917925730`; `qa/evidence/b1-runs/48917925730-1/b1-results.json`: `all_pass=true`, 75 tests, 75 `PASS`, 0 other |
| `src/engine.js` blob | `8f2bd2b52f619c28952c5acb59462c3ceeee9898` (matches handover section 20) |
| Existing tags | none (`list_tags` returned `[]`) |
| Checkpoint ref | `refs/heads/checkpoint/b1-pre-initial-paper-snippet-20261212` -> `ae1979684af066d67ecca304366ba2b9d4870492` |
| CP0 record commit | `313e14aa3402e29c2beb662020339cbbd3d595de` (this file, first version) |

### Deviation from the task text (must be visible to the owner)
The task asked for an ANNOTATED GIT TAG `checkpoint/b1-pre-initial-paper-snippet-20261212`.
- The GitHub connector in this session exposes NO tag-creation tool (only `list_tags`, `get_tag`, `create_branch`, file writes).
- The sandbox shell has no push credentials (`git push --dry-run` -> `could not read Username for 'https://github.com'`).
- The only exposed reference-writing method is `create_branch`, so the checkpoint is a BRANCH ref with the requested name, created at the exact baseline commit. It is NOT an annotated tag. It must not receive commits. The owner may convert it to a real annotated tag locally:
  `git tag -a checkpoint/b1-pre-initial-paper-snippet-20261212 ae1979684af066d67ecca304366ba2b9d4870492 -m "CP0"` then `git push origin refs/tags/checkpoint/b1-pre-initial-paper-snippet-20261212` (a branch and tag of the same name are ambiguous; delete the branch ref first if converting).

### Session environment (verified by running it)
- GitHub connector: reads WORK; `create_or_update_file` available (one file per commit, text only: PNG/MP4 evidence CANNOT be committed through it); `create_branch` works.
- Sandbox: `git clone` of the public repo works; Python Playwright present; Chromium at `/opt/pw-browsers/chromium-1243`; ffmpeg and node present; no push credentials.
- No GitHub Actions run-inspection tool is exposed; CI results are read from bot-committed evidence files.

## CP1 — Forensic diagnosis (2026-12-12; engine NOT modified)

Method: real engine (`src/engine.js` blob `8f2bd2b…`), Chromium, exact 941x1672 canvas, `render(t)` per time, plus a pocket-off render and engine `sample(t)` state. No page errors. Script: `forensics/c7/cp1_vscan.py` (commit `e5274a617b061e044b999c1a50a5137c19efbcd2`). Frames inspected visually: t=1.90, 2.10, 2.40, 2.72, 2.82, 3.05 (contact sheet, delivered in chat; PNG evidence cannot be committed through the connector).

### Measured timeline (current engine)
`bottom@x` = lowest cream-paper row at that column. `V` = bottom@465 minus bottom@200 (px of inverted-triangle depth).

| t | flap | card offset | pocket-profile progress | bottom@200 | bottom@465 | V | paper top@465 |
|---|---|---|---|---|---|---|---|
| 2.10 | .458 | 284.0 | 0 | 854 | (seal pollution) | - | hairline |
| 2.40 | .892 | 284.0 | 0 | 854 | 854 | 0 | 852 (hairline) |
| 2.50 | .952 | 274.1 | 0 | 861 | 861 | 0 | 841 |
| 2.60 | .984 | 246.3 | 0 | 882 | 882 | 0 | 813 |
| 2.72 | .999 | 235.2 | 0 | 889 | 889 | 0 | 802 (flat strip = Ref05) |
| 2.82 | 1.000 | 234.0 | .320 | 904 | 928 | 24 | 800 |
| 3.00 | 1.000 | 231.1 | .709 | 923 | 976 | 53 | 797 |
| 3.10 | 1.000 | 229.0 | .841 | 930 | 993 | 63 | 794 |
| 3.55 | 1.000 | 214.2 | 1.000 | 938 | 1012 | 74 | 777 |
| 4.40 / 6.38 | 1.000 | 158.7 / 116.0 | 1.000 | 938 | 1012 | 74 | 718 / 700 |

### Answers to the six forensic questions
1. **Opening exposed:** the flap crosses theta=pi/2 at t=2.12 (front/back switch 2.121, draw-order switch 2.129); it is 89% open at 2.40, 99.9% at 2.72, exactly open (1.0) from 2.82.
2. **Paper first visible:** a 3-4 px hairline (y=852-854) from t=2.10 to 2.40; a real strip starts at t=2.50 (top 841); the flat full-width strip (top 802, bottom 889, no V) is reached at 2.72; the inverted-V lower contour exists only after 2.72 and is not complete until 3.55 (0.73 s after the flap is open).
3. **Cause (functions/state):**
   - `C1` constants + `c1CardOffset(t,base)`: card held at offset 284 (paper top y=844) through t=2.40, released to the base curve by 2.70. Deliberate (Ref04 hairline).
   - `_pocketLip(t)` C1 branch: flat pocket lip y=855.3 through 2.40, rising to 890 by 2.72.
   - `_drawPocket` -> `yAt(x)` for t>2.4: `lerp(baseAt, directedMid, midExtractionProgress(t))`.
   - `midExtractionProgress = easeOut(segment(t, 2.72, 3.55))`: the V (the "inverted triangle") is time-gated to start at 2.72 and end at 3.55.
4. **Card state:** the card is NOT absent and NOT undrawn: `_drawCard` runs from t>=1.92 (draw order: card after the open flap, before `_drawPocket`). It is positioned too low (top y=844) and hidden behind the pocket polygon by design until t=2.40; after release it is a flat-bottomed strip because the pocket line is flat (y=890) until the V window opens at 2.72.
5. **Why only a thin line while the envelope is open:** C1 (Ref04 match) puts the card top 11 px above a flat pocket lip, so ~1-3 px of paper shows (hairline y=852-854). That is exactly what existing gates `ref04-hairline-matches-engine-t2.40` and `ref04-no-card-body-exposed-at-t2.40` require.
6. **Minimal correction candidate:** shorten the V window only, i.e. change the end of `midExtractionProgress` from 3.55 to about 3.20 (start stays 2.72). No change to `cardOffset`, C1, flap, seal, assets, masks or draw order.

### Frames that remain byte-identical under that candidate
t<=2.72 (progress is 0 at 2.72, so Ref04 @2.40 and Ref05 @2.72 are untouched), t>=3.55 (progress already 1.0: t=4.40, 6.38, 7.15, 10.8 unchanged). Only 2.72<t<3.55 changes.

### Constraints discovered (real conflicts with the requested behaviour)
- **C-A (hard, existing gate):** `mid-extraction-pocket-v-opens-progressively` (qa/b1_checks.py, lines ~503-519) requires `profile_progress[t=3.05] < profile_progress[t=4.40] = 1.0` strictly. A window that finishes at or before 3.05 breaks it, and the task forbids weakening gates. The window end must stay > 3.05 (3.10 or later).
- **C-B (approved reference):** Ref05 is a FLAT-bottomed strip (V=0) at the fully open flap (engine t=2.70-2.72: top 802, bottom 889; t=2.60 gives top 813, 11 px off the 6 px tolerance). The approved reference sequence is hairline (Ref04) -> flat strip (Ref05) -> V (Ref06). A V that is already deep when the flap becomes fully open conflicts with Ref05 unless Ref05 is retargeted by the owner. The measurements do not support retargeting Ref05 earlier than ~2.70.
- **C-C (owner input missing):** the annotated owner screenshots are not available in the repository or in this session, so the intended apex depth and shoulder geometry are UNMEASURED. Hypothesis (unverified): the intended silhouette is the existing 35%-profile V (V=74 px at x=465 vs 200; wide top edge, sides at about y=885-938, apex about y=1012), i.e. the state the engine already reaches at t=3.3-3.55 but too late.
- **C-D (tooling):** images/video cannot be committed through the connector; evidence frames are produced locally and delivered in chat, and CI regenerates its own evidence when a `src/**`/`qa/**` change is pushed.

### Candidate effect (computed from the easeOut law, not yet rendered): window [2.72, 3.20]
progress at t=2.82 -> 0.50 (V about 37 px, was 24), t=3.00 -> 0.93, t=3.05 -> 0.97 (gate C-A still strict-passes), t=3.20 -> 1.0.

### Decisions needed from the owner before CP2
1. Provide the annotated screenshots (or the target V depth in px at t=2.82, and the apex y).
2. Choose the ramp: (a) window end 3.20 (candidate, keeps every existing gate), (b) a faster end such as 3.10, or (c) authorize a Ref05 retarget plus an earlier V start (needs owner confirmation; tolerances unchanged).

### Checkpoint record
| Checkpoint | Commit | Branch HEAD after | Status |
|---|---|---|---|
| CP0 | `313e14aa3402e29c2beb662020339cbbd3d595de` | (this file) | DONE |
| CP1 script | `e5274a617b061e044b999c1a50a5137c19efbcd2` | | DONE |
| CP1 report | this commit | | DONE, awaiting owner decisions above |
| CP2-CP5 | not started | | WAITING on CP1 decisions |

---

## CP1b-addendum — Owner decision (appended 2026-12-12; historical CP1/CP1b content above and in `forensics/c7/cp1b_owner_target.md` is preserved)
The owner selected **Option A — keep the V until Ref07** (final; not to be asked again) and stated the envelope lid visually starts opening at about t=2.0 s. Targets (owner-directed, to be verified by rendering): t=1.90 closed/paper concealed; t~2.00 exposure begins; t~2.10 cream paper clearly appearing; t~2.40 recognizable inverted-triangle snippet; t=2.72 paper visibly inserted; t=2.82 no delayed reveal; t>=3.05 natural extraction; t=7.15 exact Ref07; t=10.80 Ref08 protected. The white area in the owner screenshot marks the silhouette only; real cream artwork must be used. This supersedes the 'Decisions needed from the owner' list above; the C-A/C-B constraints are now treated as historical expectations to be retargeted in CP3 (no threshold weakening, no deleted tests).

## CP2-pre — V2 prototype verification (2026-12-12; engine NOT modified)
Run of `forensics/c7/c7_proto.py` @ `e8203db2aa443f35093b9bbb310c5cbbe9728b41`; results and visual review in `forensics/c7/v2_run/V2_VERIFICATION.md`, raw data in `forensics/c7/v2_run/metrics.json` and `gate_summary.json`.
Summary: no page errors; V2 frames at t=1.90, 7.15, 10.80 identical to the current engine; V2 == V1 from t=2.04; silhouette IoU vs owner annotation 0.881 at t=2.40; 7 of 75 B1 gates fail under V2 (same 7 as V1, to be retargeted in CP3). Remaining visual risk: paper fully exposed at t=2.00-2.10 while the flap is only partly lifted. `src/engine.js` still blob `8f2bd2b52f619c28952c5acb59462c3ceeee9898`. Status: V2 geometry/timing verified by execution and inspection; AWAITING go-ahead for CP2 engine implementation. Owner visual approval NOT given.

---

## CP2 + CP3 (appended 2026-12-12 by the continuing Claude session; the CP0/CP1/CP1b/CP2-pre records above are preserved unchanged)

### State found on takeover (verified)
- Remote `b1/scene-static-reconstruction` HEAD = `bec7ae5e23edc4b8f4e9629323454eb609ab11ef` (docs(c7): seal timing investigation). No CP2/CP3 file had been committed; `src/engine.js` and `qa/*` unchanged on the remote.
- The previous session's local working copy did NOT survive (the sandbox had no checkout). The CP2 patch was therefore rebuilt from `forensics/c7/c7_proto.py` and the live engine, not recreated blindly.

### CP2 - engine (src/engine.js, +11 / -0)
`_drawPocket` gets one early branch for `C1.start (1.92) <= t < 7.15`: smoothstep (1.92..2.04) from the flap-edge line (`flap = 812 + (tip.y-812)*..., minus C1.seam`) to the Ref07 `target` V, then the V is drawn and held. It reuses the engine's own `target`, `profileAt`, `lerp`, `clamp`, `C1.seam`, `CX`, `BOX.pocket`. Everything outside the window runs the original code path untouched. Seal, flap, card, assets, draw order, timeline constants: unchanged.
Verification (`forensics/c7/cp2_equiv.py`, Chromium, 941x1672): rendered A = original engine, B = V2 prototype injected into the original engine, C = patched source engine.
- C == B with **0 differing pixels** at all 21 timestamps (required 1.90, 2.00, 2.10, 2.166, 2.40, 2.72, 4.40, 6.38, 7.15, 10.80, plus 1.92, 1.96, 2.04, 2.82, 3.05, 5.00, 6.50, 7.00, 7.149, 7.20, 8.50).
- C == A with 0 differing pixels at t=1.90, 7.15, 7.20, 8.50, 10.80. C != A at 2.00..6.50 (patch is active; positive control). t=7.149 differs from A by 797 px in both B and C (inside the window by design).
- No page or console errors in any of the three runs. Raw data: `forensics/c7/cp2_cp3_run/cp2_equiv.json`.
- Rendered frames t=2.00, 2.10, 2.166, 2.40, 2.72, 4.40, 6.38, 7.15 were inspected: real cream invitation artwork inside the V, V held through 6.38, Ref07 state at 7.15.

### CP3 - QA retarget (qa/b1_checks.py +~30 lines, qa/b1_c3.py +~300 lines; no test deleted, names of the 7 kept)
Baseline before CP3 (original QA on patched engine): 68 PASS / 7 FAIL, the seven named in the task. After: **88 PASS / 0 FAIL** (75 original names all still present + 13 new).
Retargeted (each record carries `c7_retarget`): 
1. card-exposure-centerline-matches-05: top vs Ref05 (tol 6, unchanged); bottom vs the approved V apex 1156.75 (was Ref05 flat-strip bottom 884). Measured top err 0, apex err 0.25.
2. ...-owner-directed-mid-extraction: expected bottom = full V apex (was 35 % V); tol 8 unchanged; measured 0.75.
3. card-pocket-edge-...-profile: expected occlusion onset = Ref07 V contour (was 35 % profile); tolerance TIGHTENED 5 -> 2 px; measured max 1.5.
4. ref04-hairline-matches-engine-t2.40: paper top vs Ref04 hairline top (HAIR_TOL 3, unchanged, measured max 3) + paper body present; hairline thickness equality removed (superseded).
5. ref04-no-card-body-exposed-at-t2.40: reference still None at 7 columns; engine must show >= 30 px body at all 7 (measured 36..151).
6. card-reveal-monotonic-2.40-3.00: monotonic rise kept; "no card at 2.40" replaced by "exposed at 2.40"; V-spread tolerance 12 unchanged (measured <= 3).
7. unrelated-regions-unchanged-vs-approved-baseline: the only new allowed region is the approved V-paper polygon (x80..852, y840 down to the Ref07 contour + 4 px) at t2.40 and t6.38; strict identity elsewhere unchanged; floors prove the change is really present (60000 / 50000 px, measured 128245 / 124324). t7.15 / t7.20: 0 px in polygon, 0 unexplained.
Added: c7-paper-reveal-onset-sequence (+positive control), c7-v-contour-held-2.04-7.15 (+positive control; 13 columns x 26 times, tol 2 px, worst 1.5, drift <= 2), c7-owner-silhouette-t2.166 / t2.40 (+controls; owner hand-drawn tolerance 26 px, columns recorded in V2_VERIFICATION.md), c7-seal-identical-to-approved-baseline (+control; poses pinned from original engine to 1e-5, rendered gold centroid within 1 px), c7-unrelated-regions-polygon-positive-control, ref04-retargeted-gates-positive-control, c7-no-browser-errors-in-c7-series.
Discrimination test: the retargeted QA run against the ORIGINAL engine fails exactly the 7 retargeted + 4 core C7 gates (77 pass / 11 fail); log in `forensics/c7/cp2_cp3_run/`.
Other suites: `qa/test_ci_publish.py` 8 passed; `qa/run_baseline_checks.py` all_pass (5 tests + 5 viewports, no page/console errors) after `build_standalone.py`.

### Known notes (not hidden)
- `mid-extraction-pocket-v-opens-progressively` still passes but now measures an internal progress variable (`pocketProfileProgress`) that no longer drives the pocket; its depth assertions remain valid. Left unchanged (out of the agreed scope); flag for owner.
- Owner-silhouette gate tolerance (26 px) is deliberately coarse (hand-drawn annotation; x=465 bottom error 24 because the blob stops above the seal). The exact contour is gated at 2 px by c7-v-contour-held.
- c7-v-contour max drift is 2 px = its tolerance (deterministic, not flaky).
- Open visual point from CP2-pre remains for owner review: at t=2.00..2.10 the paper is fully exposed while the flap is only partly lifted.
- Owner visual approval of the engine frames has NOT been given; automated 88/88 is not visual acceptance.

### Checkpoint record (this session)
| Checkpoint | Status |
|---|---|
| CP2 engine + equivalence | DONE locally, verified; NOT PUSHED |
| CP3 QA retarget | DONE locally, 88/88; NOT PUSHED |
| CP4 regression | DONE locally (QA 88/88, ci_publish 8/8, baseline all_pass) |
| Push | BLOCKED: git proxy returns 403 (repo not in the session's authorized set); attaching it with push access was denied by the session's permission classifier. |

---

## CP5 — Final handover (appended 2026-12-12; all earlier CP0–CP5 records above are preserved unchanged)

This section supersedes the push status in the preceding "CP2 + CP3" record: the "NOT PUSHED" and "Push BLOCKED" entries describe the state when that record was written. CP2 and CP3 are now on the remote.

### Verified state
| Item | Value |
|---|---|
| CP2 + CP3 implementation commit | `dbc5ca6c601e47d8c3073e005bc946e8d92ea2e7` (pushed) |
| CI run (B1 asset build) | `48963772578`: GitHub Actions `completed` / `success`, head SHA `dbc5ca6…` |
| B1 QA | 88/88 `PASS`, 0 failures, `all_pass=true` (`qa/b1-results.json`) |
| Baseline runner | `all_pass=true`; 8/8 test entries `PASS`, 5/5 viewports `PASS`, no page or console errors (`qa/evidence/b1-runs/48963772578-1/baseline-results.json`). The handover to this session said "5/5 tests"; the committed file has 8 entries. |
| CI evidence commit | `964794a4cb34d13000759d3aa2ef467f7f9cadc9` |
| Probe run (B1 Task1K probe) | **VERIFIED**: `48963772602` GitHub Actions `completed` / `success`, attempt 1, head SHA `dbc5ca6…` |
| Probe evidence commit | `801f9b1d7e0474eb63812e041a0f0d6edc6ce9dd`; `logs/probe.log` ends `probe status: ok`, `f2 status: ok`; `c7/gate_summary.json`: 88 total, 0 failed |
| Branch HEAD when this section was written | `964794a4cb34d13000759d3aa2ef467f7f9cadc9` |

Method: run status read from the GitHub Actions API; counts read from the committed evidence files. No tests were re-run and no frames were visually inspected for this documentation step.

### Remaining work
1. **Owner visual acceptance: PENDING.** CI and probe results are not visual acceptance. The open point from CP2-pre still needs the owner's eye: at t=2.00–2.10 the paper is fully exposed while the flap is only partly lifted.
2. **Replace the stale part of `mid-extraction-pocket-v-opens-progressively`.** It passes, but its progression test measures `pocketProfileProgress`, an internal variable that no longer drives the pocket between t=1.92 and 7.15. The rendered V depth it records is 129.5 px at t=3.05, 4.40 and 6.38 alike. A separate, meaningful replacement based on rendered visuals or geometry is required. Not changed here.

### Scope of this step
Documentation only (`TASK_B1_C7_PROGRESS.md`). No change to `src/`, `qa/`, assets, references or application code. Production repository not accessed.

---

## Correction — C7 paper-reveal visual acceptance: APPROVED (appended 2026-12-12; earlier entries preserved unchanged)

This supersedes every "owner visual acceptance PENDING / NOT given" statement above, including CP5 "Remaining work" item 1. Those entries were outdated.

Per the owner's task message of 2026-12-12 17:42 (Asia/Bangkok), the owner had already reviewed the V2 frames and explicitly approved this sequence:
- t=2.00: initial partial cream-paper reveal.
- t=2.10: recognizable invitation artwork.
- t=2.40: clear inverted-triangle silhouette.
- V contour held until Ref07 at t=7.15.

The engine matches the V2 prototype with 0 differing pixels at 21 timestamps (CP2 record above), so the approval applies to the implemented frames.

**Scope:** C7 paper reveal only. It is not approval of unrelated animation features or of the invitation project as a whole.

## QA cleanup — stale mid-extraction gate replaced (appended 2026-12-12; closes CP5 "Remaining work" item 2)

- `mid-extraction-pocket-v-opens-progressively` -> **`mid-extraction-pocket-v-held-at-approved-depth`** (moved from `qa/b1_checks.py` to `qa/b1_c3.py`). The `pocketProfileProgress` test is gone.
- Measures rendered frames: lowest visible cream-paper pixel around 14 columns at t=2.72, 2.82, 3.05, 3.55, 4.40, 5.50, 6.38, 6.80 (deepest contour-relative point within +/-10 px, so card print cannot shorten a column). Checks the contour against the approved Ref07 V (2 px), V depth at x=465 against shoulders 300/640 (approved 129.0 px, 2 px) and stability per column (2 px). Tolerances are the existing C7 ones.
- Measured locally: depth 129.00–129.29 px, worst contour error 1.5 px, max drift 0.33 px.
- Not a duplicate of `c7-v-contour-held-2.04-7.15`: that gate measures the pocket-occlusion edge (with/without `_drawPocket`); this one checks that paper is actually visible down to that edge, and also samples t=3.05.
- New `mid-extraction-pocket-v-held-positive-control`: five faults injected into the real engine are each rejected for the intended reason (progressive opening, 4 px late drift, 5 % shallower V, 5 px uniform shift, no card paper). The new gate also rejects the pre-C7 engine `bec7ae5` (depth -6.4..96.4 px).
- Local run of the CI pipeline steps: B1 89/89 PASS (was 88/88 before the change; no other gate's result changed), `qa/test_ci_publish.py` 8 passed, baseline runner `all_pass=true` with no page or console errors.
- No change to `src/engine.js`, assets or references; no engine defect was found. CI result for this commit: `qa/b1-run-status.json`.


## OD-1 owner disposition — ACCEPTED_DEVIATION (2026-12-13)

This decision supersedes the earlier CP2 notes that described OD-1 as awaiting owner review.

- **Decision:** retain the D1 Ref07 V geometry and the existing seal-fall timeline. Do not change the engine geometry, seal timing, or the 26 px diagnostic tolerance.
- **Reason:** the owner silhouette is a hand-drawn visible-state annotation, not a precise geometric contour. The D1 apex retarget at x=465 is approximately 1162.75 px, versus the annotation bottom at 1132 px; the discrepancy is about 30 px. This does not override the independently approved Ref07 V contour.
- **Authoritative geometry gate:** `c7-v-contour-held-2.04-7.15` remains active at 2 px. D1 apex/reference checks remain active at 2 px. No reference contour tolerance is loosened.
- **QA treatment:** only `c7-owner-silhouette-t2.40` is classified as `ACCEPTED_DEVIATION` in the D2 aggregate. The measured values remain in the B1 regression evidence; the result is not relabeled PASS.
- **Scope:** D2 prototype branch only. No changes to `src/engine.js`, assets, reference images, `main`, or production.

Detailed record: `forensics/c7/OD1_DISPOSITION.md`.


## OD-1 + B2 checkpoint closure — 2026-12-13

- OD-1 owner disposition: `ACCEPTED_DEVIATION`; preserve D1 Ref07 V geometry, the existing seal-fall timeline, and the unchanged 26 px diagnostic threshold. The exact Ref07 contour gates remain active at 2 px.
- B2 D2+D3 integration PR [#2](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/pull/2) merged into `b2/cp2-rounded-apex` at `e7b10c5896cfd14e522c5ac3ba36ddc8b4628d74`.
- CI run #38 / 49057827078 succeeded for the last tested source commit. D2 34 PASS / 0 FAIL; B1 88 PASS / 0 FAIL; D3 46 PASS / 0 FAIL; OD-1 separately classified as accepted deviation.
- The 30 fps deterministic full-timeline playback capture is included in artifact `b2-d2-qa-49057827078`. It does not measure real-device performance.
- `main` remains unchanged at `adc7039d3d6f19e739a72e45c438b408f4f5b7fc`. Production remains untouched.
