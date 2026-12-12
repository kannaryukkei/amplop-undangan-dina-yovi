# B2 — Card & Envelope Geometry: progress log

Repository: `kannaryukkei/amplop-undangan-dina-yovi` (experiment lab).
Branch: `b2/card-envelope-geometry`.
Production repository `kannaryukkei/undangan-dina-yovi`: not accessed, not modified.

## B2-CP0 — Safe branch setup (2026-12-12)

| Item | Verified value |
|---|---|
| **Starting SHA (B1 HEAD)** | `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad` |
| B1 branch | `b1/scene-static-reconstruction` (read via `git ls-remote`) |
| `main` | `adc7039d3d6f19e739a72e45c438b408f4f5b7fc` (merge-base of `main` and B1) |
| Other remote refs | `checkpoint/b1-pre-initial-paper-snippet-20261212` = `ae197968`, `r5/milestone-a-baseline-audit` = `eafd04e6` |
| `b2/card-envelope-geometry` before this task | did not exist on the remote |
| Working tree | fresh clone, `git status --short` empty |
| B1 CI | run `48965364051`: success (checked with `gh run view`), source `86829e9d9d8de5ed516d871ddb60e0189abeab91` |
| B1 QA evidence | `qa/b1-results.json`: `all_pass=true`, 89 tests, 89 `result=PASS`; artifacts in `qa/evidence/b1-runs/48965364051-1/` |
| `d50b28c` vs `86829e9` | bot commit of assets + evidence only; no change under `src/`; `src/engine.js` blob `e00447af62917d26240904a1753a69fce1d756d4` |

Notes
- All B1 workflows are scoped to `b1/scene-static-reconstruction` (or `main`), so pushes to B2 start no CI. B2 needs its own
  workflow before CP4.
- The Claude Project doc `document (1).md` (Phase 1 seal motion, HEAD `4bc6905`) is older than this state and was not followed.


B2-CP0 changes: this file only.

## B2-CP1A — Card asset forensic investigation (2026-12-12) — DIAGNOSIS ONLY

Full report: `forensics/b2/card_asset/CARD_ASSET_FORENSIC.md`. Measurements: `forensics/b2/card_asset/*.json`. Scripts: `forensics/b2/card_asset/*.py` (read-only).
Commit SHA: the commit that introduces this section (`git log -1 -- forensics/b2/card_asset`); recorded in the session handover after remote verification.

State verified before work: remote `b2/card-envelope-geometry` = `f4c7cc5` (CP0), no CP1 content existed, no prior local working copy survived (fresh anonymous clone; clean tree).
Not modified: `src/engine.js` (sha256 `c7a8de08…fe76`), `assets/*` (card sha256 `5e3851bb…4214`), `reference/*`, `qa/*`.

| # | Finding | Class | Confidence |
|---|---|---|---|
| F1 | Card alpha has a baked V cutout (21.9 % of the 684x598 bitmap transparent; edge y=317 left shoulder / 326 right shoulder to a flat apex at y=596). Contradicts PROJECT_RULES #8 / CLAUDE_START_HERE #5 (card stays a complete rectangle). Intentional in B1 (`prepare_assets_b1.py`, two B1 QA gates). No paper pixels exist below the V. | VERIFIED DEFECT (rule conflict, known B1 design) | high |
| F2 | V apex is truncated by the ref07 crop: 48 columns (crop x 331-378, scene x 451-498) end in a flat cut at scene y=1156; ref07 paper continues to a rounded notch at y~1163 (max 7 px deep at x=470). At t=7.15 the engine paper bottom is 3-8 px above ref07 over x=451-490. This is the card-side part of the reported "gap to the rounded notch". | VERIFIED DEFECT (asset crop clip) | high (asset side); pocket-side share = CP1B |
| F3 | Engine artwork canvas holds opaque BLACK under every alpha=0 pixel (89,543 px) because canvas premultiplication discards the hidden RGB; registration shift dy up to -8.08 px (t=6.38) drags up to 9 px of black into the V edge band (3,501 black px at t=6.38). Counterfactual (in-memory edge replication) removes it. 0 px visible in the composite at t=4.4-6.8 (pocket covers them). | VERIFIED DEFECT, LATENT | high (mechanism), medium (visibility coverage: 9 sampled times) |
| F4 | 2-5 px baked non-paper fringe inside alpha=255: top rows 0-1 (mean luma 66/70 vs paper >190), left wedge 1-5 px wide (ref07 left edge leans 0.754 deg, ~1,085 px). Top 2 rows are visible at t=7.15 (43 near-black px). Right edge: darkening over cols 680-683 matches ref07's own edge line. | VERIFIED DEFECT (minor) left/top; REQUIRES MORE EVIDENCE right | medium-high |
| F5 | Shadow pass draws the card image itself, translucent (alpha .12-.34), at (+2,+3) before the main card. At t=7.15 it changes 1,206 composite px (718 by >8 levels, max 59); 2-px right strip x=804-805 brightened ~8 levels. Asset itself has no duplicate/ghost contour. | POSSIBLE DEFECT (low magnitude); asset-level ghost = NO DEFECT FOUND | medium |
| F6 | Burgundy/envelope pixels baked inside the opaque region near the V edge: 131 of 4,104 band px (3.2 %) fail a paper-colour test. | NO DEFECT FOUND | medium-high |
| F7 | RGB stored under alpha=0 (358 unique colours, mean (172.8,101.0,81.9), 54 % pass a paper-colour test) is written with `exact=False`; its content/preservation is unexplained and unusable by the engine anyway. | REQUIRES MORE EVIDENCE | low |

Expected (not defects): ref07 perspective baked into the crop (left edge 0.754 deg lean, top edge level -0.046 deg, V shoulders 9 px asymmetric 317/326); 1-px antialias (alpha 128) on the V edge only; ref07 right-hand flat beige strip x~805-821 is wall, not card.

Measurement limits recorded: ghost-copy hook is valid only for identity card transform (t=7.15; t=6.38 excluded); `edge_px_visible_in_composite` under-counts the AA row (caveat stored in the JSON).

B2-CP1A changes: `B2_PROGRESS.md` and `forensics/b2/card_asset/` only (text files; PNG crops are regenerated by `make_crops.py`, not committed).
Next: B2-CP1B — Envelope & V-Pocket Geometry Forensics.

### Correction to B2-CP1A (appended in CP1B1, 2026-12-12) — analysis scripts are not in the remote checkpoint

The CP1A entry above ("Scripts: `forensics/b2/card_asset/*.py` (read-only)" and the `make_crops.py` remark) and the CP1A report refer to Python scripts. Verified independently at remote `625b37851ec351d2f51d6260fdc69c6641e577b4` by listing `forensics/b2/card_asset/`: the directory holds exactly 7 files — `CARD_ASSET_FORENSIC.md` and six measurement JSON files (`asset_measurements.json`, `asset_measurements_b.json`, `render_measurements.json`, `render_measurements_b.json`, `render_measurements_c.json`, `render_measurements_d.json`). **No `.py` file is present.** The scripts named in the report (`analyze_card_asset.py`, `analyze_card_asset_b.py`, `render_card_probe.py`, `render_card_probe_b.py`, `_c.py`, `_d.py`, `make_crops.py`) are therefore not reproducible from the remote branch, and the "Run from repo root" command in the report cannot be executed from it. The CP1A measurements and findings above are unchanged; the JSON files and the report are the only durable CP1A record. No replacement script contents have been written. CP1B2 must commit its scripts with its outputs.

## B2-CP1B1 — Envelope & V-pocket asset/source inventory (2026-12-12) — INVENTORY ONLY

Deliverable: `forensics/b2/envelope/ENVELOPE_ASSET_SOURCE_INVENTORY.md`.
Commit SHA: the commit that introduces this section (`git log -1 -- forensics/b2/envelope`); recorded in the session handover after remote verification.

State verified before work: remote `b2/card-envelope-geometry` = `625b37851ec351d2f51d6260fdc69c6641e577b4` (CP1A); B1 `b1/scene-static-reconstruction` = `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad` (unchanged). Session had the GitHub connector only (no local clone, no Chromium, no sandbox network): the inventory is built from code, generator scripts, listings, and visual inspection of assets and references. **No pixel statistics were computed**; every value is tagged by evidence class in the report and must be re-measured in CP1B2.

Not modified: `src/`, `assets/`, `reference/`, `qa/`, `forensics/b2/card_asset/` measurement files.

Key inventory facts
- Envelope assets: `envelope-body-open.webp` (792x646), `front-pocket.webp` (792x608), `inner-mouth.webp` (783x350, procedural), `flap-front.webp` (772x346), `flap-back.webp` (772x370), `top-lip.webp` (788x24). All are derived from approved keyframes (or procedural); none is an original source. flap-front, flap-back, inner-mouth unchanged since import `adc7039`.
- The pocket asset has **no V cut in its alpha**; the V is a runtime clip polygon in `_drawPocket`. Body and pocket share the same RGB, which contains the keyframe's own V crease lines and a rounded notch.
- Layer order (back to front): plate, body, inner mouth, open flap (flap>=.52), card (t>=1.92), pocket, closed flap + lip (flap<.52), attached seal, plants, detached seal.
- Pocket edge for 1.92<=t<7.15 is the Ref07 `target` polyline held from t=2.04; its apex is a near-flat 3-point segment (x 460-500, y 1155-1157). The Ref06 pocket branch is unreachable code after C7 (read from code; not yet confirmed by instrumented render).

Hypotheses (unverified, H1-H8 in the report): pocket edge does not follow the rounded notch; texture notch vs clip apex offset; card-alpha V vs clip V drift; `flap-back` apex tan sliver; stale Ref06 code; rim strip.

B2-CP1B1 changes: `B2_PROGRESS.md`, `forensics/b2/card_asset/CARD_ASSET_FORENSIC.md` (correction appended), `forensics/b2/envelope/ENVELOPE_ASSET_SOURCE_INVENTORY.md` (new).
Next: B2-CP1B2 — Envelope & V-Pocket Pixel Geometry Measurement.


## B2-CP1B2A — Envelope asset and reference pixel measurements (2026-12-12)

**Status: measurement run and evidence COMPLETE; CP1B2A documented in remote.**

| Item | Verified value |
|---|---|
| Workflow infrastructure commit | `7ed6df59db7a8d93e045499a338f561de2610eb0` |
| Measurement script commit | `9a37fd9036cd5baf7b83fe184c2c0b2bc800023d` |
| Workflow run | `48975285142` — success |
| Workflow job | `measure` — success, including measurement, artifact upload and output commit |
| Measurement output commit | `1a236b473601446c71181d0255af7a95e5aa17aa` |
| CP1B2A summary report | `forensics/b2/envelope/pixel_measurements/CP1B2A_PIXEL_MEASUREMENT.md` |
| Summary report commit | `abd64eccc7447d0d863e9459d05cf797a19f14c9` |

The diagnostic artifact `b2-cp1b2a-measurements-48975285142` (3,938,915 bytes) was created and was not expired at verification. The script, two measurement JSON files, and 31 diagnostic PNGs are committed remotely.

### Key measurements

- Six envelope assets were measured from committed bytes; dimensions, mode, alpha histograms and source SHA-256 values are recorded in `output/envelope_pixel_measurements.json`.
- Body and pocket RGB are identical at every pixel where pocket alpha > 0, and at every pixel where both assets are fully opaque. Whole-rectangle RGB differences (34,286 px) include transparent regions and must not be interpreted as visible texture differences.
- Body/pocket alpha differs at 11,186 px (pocket-local bbox x=0..791, y=563..584).
- Baked notch trace in body and pocket is identical across 142 measured columns (maximum trace delta 0 px; notch-window RGB identical).
- Measured notch bottom in scene coordinates: Ref04 (468.5,1177.48), Ref05 (470,1176.56), Ref06 (469.5,1175.72), Ref07 (473.5,1166.08). Ref07's rounded tip/card boundary is a distinct feature; do not merge the two.
- Ref07-to-Ref04 notch registration NCC is only 0.5531 and its estimated dx/dy hit the low-confidence condition. Use Ref07's own measured coordinates; do not rely on that cross-reference offset.
- The flap-back apex colour detector flags 134 warm-coloured pixels (bbox x=373..397,y=0..12). This is a candidate for visual inspection, not a verified defect.

### Important CP1B2B dependency

The CP1B1 source inventory records the runtime C7 target apex around x=460..500, y=1155..1157. The measured Ref07 rounded notch bottom is around y=1166, and the visible card lower boundary reaches around y=1164. This is a candidate offset among runtime clip, baked texture notch, and card alpha boundary—not yet a defect verdict. CP1B2B must measure the actual runtime clip and compositing before proposing a correction.

### Limitations

- The notch detector uses explicit spatial priors and bright-rim response; inspect the committed diagnostic overlays before relying on small differences.
- Some outer-silhouette and Ref07 registration measurements have low confidence.
- The script and outputs are committed together. This avoids the CP1A missing-script issue.
- No `src/`, runtime asset, reference, or QA files were modified. B1 and production were untouched.

Evidence paths:
- `forensics/b2/envelope/pixel_measurements/measure_envelope_pixels.py`
- `forensics/b2/envelope/pixel_measurements/output/envelope_pixel_measurements.json`
- `forensics/b2/envelope/pixel_measurements/output/notch_reference_measurements.json`
- `forensics/b2/envelope/pixel_measurements/output/diagnostics/`
- `forensics/b2/envelope/pixel_measurements/CP1B2A_PIXEL_MEASUREMENT.md`

Next: **B2-CP1B2B — Runtime V-Pocket Contour and Card/Pocket Alignment Measurement**. Diagnosis only; no engine, asset, reference, or QA changes.


## B2-CP1B2B1 — Runtime V-pocket probe and workflow (2026-12-12)

**Status: setup committed and pushed; live runtime measurement is running in GitHub Actions.**

| Item | Verified value |
|---|---|
| Workflow commit | `5116d6ea0547123dca42f95e9accfd21fa05040b` |
| Workflow file | `.github/workflows/b2-cp1b2b-runtime.yml` |
| Probe script commit | `f7b7e653dd5e513032b509c1282667da1dbeffdb` |
| Probe script | `forensics/b2/envelope/runtime_geometry/measure_runtime_pocket.py` |
| Remote B2 HEAD at script push | `f7b7e653dd5e513032b509c1282667da1dbeffdb` |
| Runtime workflow run | `48978020642` |
| Last verified run state | Dependencies installed; runtime measurement step in progress |
| B1 branch | Still `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad` |

The workflow is branch- and path-scoped to B2. It runs the real engine in Chromium, uploads diagnostic output, records a run status/log, and commits output files. The push retry loop was hardened to fail the job if all three push attempts fail.

Local static validation:
- Python compilation of the 813-line script: PASS.
- YAML parser validation of the workflow: PASS.
- The script's end-to-end mock-engine exercise was reported in the Claude handover; it is not a substitute for the live engine run.

The runtime probe is diagnosis-only. It wraps engine instance methods and Canvas operations in the disposable browser page; it does not edit `src/engine.js`, runtime assets, references, or existing QA.

**Do not claim CP1B2B measurement success yet.** The live Actions run must finish, its positive controls must pass, and committed JSON/PNG evidence must be inspected. If it fails, inspect the run log and correct only the probe, not the engine.

Next: **B2-CP1B2B2 — verify live runtime probe results and inspect generated overlays/measurements**. Only after that, prepare CP1B2B3 consolidated diagnosis.


## B2-CP1B2B2 — First live runtime probe run (2026-12-12)

**Status: runtime frames and measurements generated; positive-control suite FAILED one check. Do not treat this as a passing checkpoint.**

| Item | Verified value |
|---|---|
| Runtime source SHA | `f7b7e653dd5e513032b509c1282667da1dbeffdb` |
| GitHub Actions run | `48978020642` — conclusion **failure** |
| Output commit | `1f8f3ddca1ce598972c8b1aedff43a0fd0e67fc7` |
| Progress commit (this record's predecessor) | `505a989f5237d7dc2906f47d338f60bb595184fb` |
| Latest output status | `RUN_STATUS.json`: exit_code 2 |
| Rendered captures | 214 across 14 requested timestamps |
| Browser errors | 0 page errors; 0 console/request errors |
| Positive controls | 15/16 passed; the 5 px card-shift pixel-edge control at t=4.40 failed |
| Artifact | `b2-cp1b2b-runtime-48978020642`, 8,854,977 bytes, not expired at verification |

The probe rendered all 14 timestamps (1.90 through 7.20). The output commit retains:
- `runtime_geometry_summary.json`
- `runtime_edge_measurements.json`
- `card_pocket_alignment.json`
- `positive_controls.json`
- `page_console_report.json`
- `probe_run.log`
- `RUN_STATUS.json`

The diagnostic PNGs were uploaded to the Actions artifact before the workflow removed the diagnostics folder from the repository after exit code 2. This is not ideal for review; the next workflow revision should preserve diagnostics in the committed output even when a positive control fails, while keeping the job red.

### Verified measurement signals (not implementation approval)

- Instrumented clip path and independently measured pixel clip edge agree closely: p95 absolute deviation is 0.114 px at t=1.90 and 0.026 px for the sampled times from t=2.04 onward (x=100..830).
- At t=7.15, rendered card lower edge in the Ref07 tip window x=465..483 reaches y≈1155, while the Ref07 lower card boundary reaches y≈1164. Engine-minus-reference mean is −8.4 px across the five measured tip columns (median −8 px). This corroborates the card-alpha crop/truncation issue already identified in CP1A; it is a measurement finding, not permission to edit the card asset.
- At t=7.15, the card-alpha/pocket-edge gap in x=440..510 has median −0.878 px and maximum +0.496 px under the script's sign convention. The two rendered boundaries are therefore close in this window; no broad central exposed gap is indicated by this measurement.
- The Ref07 notch/card boundary detector has medium confidence and uses integer-row reference measurements with approximately ±1 px antialias uncertainty. Interpret small differences accordingly.
- At t=4.40, the 5 px card-shift positive control reports median delta exactly 5.0 px but fails its p95-error threshold (<0.6 px). At t=7.15 the same control passes. The current JSON does not record the failing p95 value, so the reason is not yet quantified.

### Required follow-up before accepting CP1B2B

1. Update the probe output to record p95 and max error for the card-shift control; do not change its threshold before measuring the actual error distribution.
2. Preserve diagnostic PNGs in the repository/output artifact on non-zero probe exit; keep the job failure status intact.
3. Re-run and inspect t=7.15 notch overlays and the t=4.40 positive-control diagnostics.
4. Only after the control behavior is understood, consolidate CP1B2B measurements and classify the Ref07 card-tip difference against CP1A.

No application source, runtime assets, references, or existing QA were changed by this probe. B1 remains frozen at `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad`; production remains untouched.

Next: **B2-CP1B2B2A — Probe evidence retention and positive-control diagnostics** (diagnosis/probe hardening only; no geometry implementation).


### CP1B2B2A — Probe rerun diagnostics hardening (2026-12-12)

The first live run `48978020642` generated all 214 captures with zero browser errors, but exited 2 because one card-shift positive control failed at t=4.40. Its median shift was exactly 5.0 px; the JSON did not include p95/max error, so the failing criterion could not be diagnosed from that run alone.

Two narrow probe-only changes were pushed:
- Workflow commit: `ccd503009817ceb4dd272e175da3d7bb022ffbb8` — retain diagnostic PNGs in generated output even if the probe exits non-zero. The workflow still fails the job when the probe exit code is non-zero.
- Script commit: `8c4caae8854d86f6ee5c1b33c2bac4fa1cdba483` — record p95 and maximum absolute error for the 5 px card-shift positive control. The existing p95 threshold remains unchanged at 0.6 px; no tolerance was relaxed.

Rerun `48978452684` was triggered from source SHA `8c4caae8854d86f6ee5c1b33c2bac4fa1cdba483`. At this progress update it is still running in dependency installation; no new runtime result is claimed yet. The next reviewer must read the run state and use outputs committed by this rerun, not the previous run's measurements.

Next: verify run `48978452684`, inspect the retained PNGs and p95/max card-shift metrics, then append the definitive CP1B2B diagnosis. Do not modify geometry or assets.


## B2-CP1B2B2B — Runtime probe review (2026-12-12) — DIAGNOSIS ONLY

**Status: run `48978452684` finished; the failing positive control is explained as a probe search-window defect; evidence reviewed; report committed. No geometry change was made.**

Full report: `forensics/b2/envelope/runtime_geometry/CP1B2B_RUNTIME_REVIEW.md`.

| Item | Verified value |
|---|---|
| Remote B2 HEAD when review started | `08e7e5fe9638cbd50d30a62412705b2903f40f65` (bot output commit, exit 2), parent `ff6063690f13798acd9969a324c3de59408cb83c` |
| Run | `48978452684`, source `8c4caae8854d86f6ee5c1b33c2bac4fa1cdba483`, probe exit 2, 214 captures, 0 page errors |
| Job conclusion | failed by design: final step `Fail job if the probe failed` exits 1; probe exit code 2 is in `RUN_STATUS.json` (job state read from the public run page, REST API was rate-limited) |
| Output commit | 48 files: 44 new PNGs + `RUN_STATUS.json`, `positive_controls.json`, `probe_run.log`, `runtime_geometry_summary.json` modified |
| Reproducibility | `runtime_edge_measurements.json`, `card_pocket_alignment.json`, `page_console_report.json` are byte-identical (same git blob IDs) between run 1 `1f8f3dd` and run 2 `08e7e5f` |

### Positive control `card_shift_5px_edge_follows` at t=4.40

Run 2 records median 5.0, **p95 absolute error 5.0, max absolute error 5.0**, 678 columns. Cause: `lowest_half_row` searches rows 600–1299 only; at t=4.40 the card alpha still reaches row 1299 in a contiguous block (x=437..516; 80 of 304 stored sample columns = 26.3 %), so base and shifted measurements both return 1300.00 (delta 0, error 5.0). The script's own function applied to the stored bottoms reproduces median 5.0 / p95 5.0 / max 5.0 exactly; widening the window to 1672 gives 0.0. Clamp fraction by frame: 0.73–0.74 at t=1.92–2.40, 0.65 at 2.72, 0.61 at 3.55, 0.26 at 4.40, 0.00 from t=6.38. Edge extraction, sub-pixel rasterisation and multiple components are excluded (pocket controls p95 0.0/0.037 px; card control at t=7.15 error 0.0). Classification: incorrect control precondition + card-bottom window defect in the probe. Thresholds unchanged. Confidence high; limitation: offline reproduction, not a browser re-run.

Consequence: card-bottom and gap magnitudes for t=1.92–4.40 are lower bounds (values of exactly 1300.0 are window limits; sign "tucked under" remains valid). Everything at t≥6.38, including the Ref07 hold, is unaffected.

### Definitive measurement findings (reproduced in run 2)

- Instrumented clip vs pixel edge: p95 0.026 px for every frame t=2.04–7.20 (731 columns). The 7.33 px at t=1.92 comes from 24 columns where the clip lies above the pocket bitmap top (y<850); the other 304 columns agree to p95 0.106 px.
- t=7.14/7.15/7.20 (identical): card/pocket gap in x=440..510 median −0.878, max +0.496 (n=71); apex card alpha bottom 1156.504 vs pocket edge 1157.000.
- Ref07 tip window x=465..483: engine 1155 vs reference 1164, mean −8.4 (−9..−8); notch window x=440..510 median −6; whole card median −2. Deviation grows toward the tip. Corroborates CP1A F1/F2 (baked V cutout with flat apex truncation in the card asset) from the runtime side. Not an authorisation to edit the asset.
- Baked pocket rim bottom (470, 1177.58) is ~11.5 px below the Ref07 notch bottom (473.5, 1166.08); rim contrast −24.85 on the Ref07 trace vs −2.46 on the baked trace.

### Additional observations (open, not acted on)

- Clip apex y 1153.05 (t=1.90) → 1128.47 (t=1.92, 195-vertex C7 branch) → 1156.98 (t=2.04); visibility in the full composite not examined.
- At t≥7.14, 33 columns (122 px²) outside the notch window have an exposed gap >1 px (max 3.64 px at x=127; also x=784–796); not yet inspected at corner scale.
- Dark outline along the card's own V edge in pocket-OFF frames (t=6.80), softer fringe at t=7.14–7.15; consistent with CP1A F3/F5, not isolated.

### Corrections to earlier entries

- CP1B2B2: "the current JSON does not record the failing p95" — now recorded (5.0 / 5.0).
- CP1B2B2: diagnostics removed from the repo after exit 2 — fixed in run 2; 44 PNGs are committed.

Not modified: `src/engine.js`, `assets/`, `reference/`, `qa/`, `.github/workflows/`, the probe script, B1, production.

Next: probe-only correction (card search window to canvas height, report clamped-column count, add "no clamped columns" precondition; thresholds unchanged) and one re-run, **then** B2-CP1B3 — consolidated geometry diagnosis and correction specification. CP1B3 work limited to t≥6.38 / Ref07 may proceed on the present evidence.


## CP1B2B2B — Card-edge search correction and verified rerun

Date: 2026-12-12. Documentation only (task CP1B2B2C, Checkpoint 3). This records the probe correction recommended by the "B2-CP1B2B2B — Runtime probe review" entry above, and its rerun.

### A. Root cause

- The card-bottom measurement used `lowest_half_row`, whose search stopped at row 1299.
- Where the card extends below that row, the window limit was returned as if it were a card edge. Baseline and 5 px-shifted measurements then both read the limit, which produced a delta of 0 in those columns and failed the card-shift positive control at t=4.40 (p95 and max error 5.0 px).
- This was a probe defect, not an engine geometry finding: the artificial bottom came from the measurement window. No engine, asset or reference change follows from it.

### B. Correction (commit `77e864c81922ae3f6974e6265a59629c57950fa9`)

- The card-bottom search now spans rows 600–1671 (canvas height).
- Each column is reported as `ok`, `missing` (no row reaches O≥0.5) or `clamped` (O≥0.5 at the last searched row). Missing and clamped columns get no edge value.
- Diagnostics record sampled, found, clamped and missing column counts, clamped column coordinates, and the status of every sampled column.
- The card-shift control requires a valid, unclamped edge in both baseline and shifted measurements for every column where the card is present; otherwise it is invalid and no displacement is computed.
- Acceptance thresholds are unchanged: more than 300 columns, |median − shift| < 0.3 px, p95 error < 0.6 px.
- `vis_row` keeps the original 600–1299 window; columns reaching that limit are now listed.
- Files: `measure_runtime_pocket.py` and the new `test_measure_runtime_pocket.py`.

### C. Offline validation

- **Reported by the previous session:** 17 offline unit tests passed. This session did not run them; the workflow does not run them, and no remote record of a pass was checked.
- The committed test file defines 17 tests. They use synthetic card-alpha maps and a fake probe to reproduce the row-1299 failure signature, recover edges below row 1299, verify a 5 px shift, and check missing-edge and canvas-clamping handling.
- Offline tests do not prove browser runtime behaviour.

### D. Runtime verification

| Item | Value |
|---|---|
| Workflow run | `48994500052` — https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/48994500052 |
| Source SHA | `77e864c81922ae3f6974e6265a59629c57950fa9` |
| Output commit | `13e8a8c0dfbbb60cf390e415ea1bb732af859dcb` |
| Probe exit code | 0; `ok: true` |
| Coverage | 14 timestamps, 214 captures |
| Runtime | 34.6 s |
| Browser errors | 0 page errors; `page_console_report.json` records 0 events and 0 errors |
| Positive controls | 16/16 passed (`controls_all_pass: true`) |

Run success is supported by the committed `RUN_STATUS.json` and output files. The Actions run page was not independently verified, and neither was the workflow artifact's name or contents.

### E. Card-shift positive control (`card_shift_5px_edge_follows`)

| Metric | t=4.40 | t=7.15 |
|---|---|---|
| Valid / passed | yes / yes | yes / yes |
| Clamped columns (baseline / shifted) | 0 / 0 | 0 / 0 |
| Missing columns (baseline / shifted) | 94 / 94 | 88 / 88 |
| Found columns (baseline / shifted) | 678 / 678 | 684 / 684 |
| Columns compared | 678 | 684 |
| Median displacement | 5.0 px | 5.0 px |
| p95 absolute error | 0.0 px | 0.0 px |
| Maximum absolute error | 0.009 px | 0.0 px |
| Threshold (unchanged) | p95 < 0.6 px | p95 < 0.6 px |

The other 14 controls (determinism, pocket shifts of 6.0 px and 0.5 px for pixel edge and instrumented clip, pocket and card missing-boundary negatives, at both times) also passed.

### F. Diagnostics

Checked in `card_pocket_alignment.json` at `13e8a8c`:

- Zero clamped card-edge columns at all 14 timestamps, in both the card-alpha and shadow-pass measurements.
- `vis_row_columns_at_window_limit` is empty at all 14 timestamps.
- t=1.90 has no card edge in any of the 772 sampled columns. The other 13 timestamps have 667–684 card-alpha edge columns.
- The output directory holds 44 diagnostic PNGs. They are inherited from the previous output commit (`08e7e5f`): the run 3 output commit changed none of them. They were not newly committed by run 3 and were not visually inspected.

### G. Comparison with historical runs

- Run 1 (`48978020642`, output `1f8f3ddca1ce598972c8b1aedff43a0fd0e67fc7`) and run 2 (`48978452684`, output `08e7e5fe9638cbd50d30a62412705b2903f40f65`) remain in Git history as historical evidence. Both exited 2 with 15/16 controls.
- Run 2 card-bottom results at t=1.92–4.40 were affected by the row-1299 window. Run 3 provides full-height card-bottom measurements, validated by the controls at t=4.40 and t=7.15.
- A field-by-field comparison of `card_pocket_alignment.json` (run 2 vs run 3) shows changes to `card_bottom_y`, the two gap arrays and their derived summaries only at t=1.92–4.40. The changed stored samples are those previously at exactly 1300.0, plus a few neighbouring samples whose old value lay between 1299.5 and 1300.0.
- At t=1.90 and t≥6.38, no previously recorded field changed (the `card_edge_search` diagnostics are new). The Ref07 comparison at t=7.14–7.20 is unchanged.
- `visible_card_lowest_row` and the pocket edge samples are unchanged at all 14 timestamps. `runtime_edge_measurements.json` (clip and pocket edges) was not changed by the run 3 output commit.

Corrected values where run 2 was window-limited (scene px; gap < 0 means the card is tucked under the pocket):

| t | Lowest card-bottom sample | Median gap, x=440..510: run 2 → run 3 |
|---|---|---|
| 1.92 | 1417.0 | −185.651 → −302.651 |
| 2.04 | 1417.0 | −144.629 → −261.629 |
| 2.10 | 1417.0 | −144.629 → −261.629 |
| 2.166 | 1417.0 | −144.629 → −261.629 |
| 2.40 | 1417.0 | −144.629 → −261.629 |
| 2.72 | 1387.573 | −144.629 → −231.807 |
| 3.55 | 1368.434 | −144.629 → −212.674 |
| 4.40 | 1313.362 | −144.629 → −157.529 |

These are measurement corrections, not geometry defects or approval to change anything.

### H. Remaining limitations

- Probe frames disable the seal, plants and flap/lip for isolated geometry measurements.
- Opacity maps assume source-over compositing.
- The O=0.5 edge convention has about 0.1–0.5 px uncertainty.
- Diagnostic overlays do not show the corrected parts of the card bottom at t≤4.40: the previously clamped edges lie at y≥1300, below the overlay crops.
- The PNGs were counted, not individually inspected.
- The workflow artifact's name and contents were not verified.

### I. Checkpoint ledger (task CP1B2B2)

These labels belong to this task. "CP0" here is not the B2-CP0 branch-setup milestone at the top of this file.

| Checkpoint | Record |
|---|---|
| This task's baseline (runtime review commit) | `d2a35d0e0a98d17cc150461d967bf28bc803a7a8` |
| CP1 — probe correction | `77e864c81922ae3f6974e6265a59629c57950fa9` |
| CP2 — runtime rerun | run `48994500052`, source `77e864c81922ae3f6974e6265a59629c57950fa9`, output `13e8a8c0dfbbb60cf390e415ea1bb732af859dcb`, success (per committed outputs) |
| CP3 — documentation | the commit introducing this section; SHA recorded in the final handover |

Not modified by this checkpoint: the probe, tests, workflows, engine, assets, references, QA, B1 and production. CP1B3 has not started.


## B2-CP1B3 — Consolidated geometry diagnosis and correction specification

Date: 2026-12-13. Diagnosis and specification only; **no geometry or rendering correction was implemented**.

Reports:
- `forensics/b2/envelope/CP1B3_CONSOLIDATED_GEOMETRY_DIAGNOSIS.md`
- `forensics/b2/envelope/CP1B3_CORRECTION_SPECIFICATION.md`

Earlier CP1B3 checkpoints: `ac379bacd7389b49924f73fad30572fbbee2d83f` (notes, composite script) and `263e05860bd002b3c684860f5d21fecb231a7d6c` (region measurements). This entry was written on top of `263e058`.

### Checks made for this entry
- Remote B2 HEAD `263e058`, B1 `d50b28c` at start; `src/`, `assets/`, `reference/`, `qa/` identical between them.
- `measure_visual_regions.py` re-run on a scratch copy: output byte-identical to the committed JSON.
- Runtime run `48994500052`: 16/16 controls in the committed JSON; card/pocket gap statistics recomputed from the per-column arrays.

### Result
- Confirmed, visible at 1x: the Ref07 card tip is flat and 8–9 px short (card alpha 1156.5, pocket clip 1157, reference 1162–1164), with a dark crescent and second rim from the baked pocket notch (≈1177 vs Ref07 ≈1166).
- Rule conflict: the card asset has a baked V (`CLAUDE_START_HERE.md` item 5); B1 QA asserts it.
- Latent: black under alpha=0 in the artwork canvas.
- QA blind spot: the Ref07 contour gate samples no column between 420 and 500; centreline gates expect 1156.75.
- Ranking: P0 rounded clip apex + card extension (blocked on owner approval); P1 edge replication; P2 silhouette shadow; HOLD complete rectangle, notch retouch, edge matting, shoulders/wings, lip and flap highlights, outer rim, body bottom.

### Owner decisions open
D1 change the approved V contour at the apex and retarget the affected gates (tolerances unchanged). D2 complete rectangular card or baked V. D3 whether the pocket rim at the hold follows Ref07. The C7 decision (keep the V until Ref07) is unchanged.

### Correction to the "CP1B2B2B — Card-edge search correction" section above
Section G lists 1417.0 as the corrected lowest card-bottom at t=1.92–2.40 and section F reads as full-height measurement. 1417.0 is the engine's own `ENV_BOTTOM` clip, not a card edge (the card is near y≈1440 there), so gaps at those times remain lower bounds; their sign is valid. Values from t=2.72 are real card edges. The history above is left as written.

Not modified: `src/`, `assets/`, `reference/`, `qa/`, `.github/workflows/`, B1, production. Implementation (CP2 onwards) has not started.
