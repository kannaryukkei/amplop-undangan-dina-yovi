# CP1B2B — Runtime geometry review (B2-CP1B2B2B)

Date: 2026-12-12 · Branch `b2/card-envelope-geometry` · Reviewed output commit `08e7e5fe9638cbd50d30a62412705b2903f40f65`
Scope: diagnosis and probe validation only. No change to `src/engine.js`, runtime assets, references, existing QA, B1 or production.

## 1. Actual run status

| Item | Verified value |
|---|---|
| Remote B2 HEAD when review started | `08e7e5fe9638cbd50d30a62412705b2903f40f65` (bot commit `forensics(b2): CP1B2B runtime pocket probe outputs (exit 2)`, parent `ff6063690f13798acd9969a324c3de59408cb83c`) |
| Run | `48978452684`, finished (not in progress); no new workflow was launched |
| Source SHA of the run | `8c4caae8854d86f6ee5c1b33c2bac4fa1cdba483` (`RUN_STATUS.json`) |
| Probe exit code | 2 (`RUN_STATUS.json`); `ok=false`, `page_errors=0`, 214 captures, 14 timestamps, 36.2 s |
| Job conclusion | failed. The annotation "Process completed with exit code 1" is the workflow's deliberate final step `Fail job if the probe failed` (`b2-cp1b2b-runtime.yml`), not a second error. Read from the public run page because the REST API was rate-limited; `RUN_STATUS.json` is authoritative for the probe exit. |
| Output commit contents | 48 files: 44 new PNGs (14 × overlay_full, 14 × overlay_notch, 14 × before_after, 2 contact sheets) and 4 modified (`RUN_STATUS.json`, `positive_controls.json`, `probe_run.log`, `runtime_geometry_summary.json`) |
| Reproducibility | `runtime_edge_measurements.json`, `card_pocket_alignment.json` and `page_console_report.json` have the **same git blob IDs in run 1 (`1f8f3dd`) and run 2 (`08e7e5f`)**: two independent CI runs produced byte-identical measurements. Determinism controls also report max diff 0.0 px. |

## 2. Positive controls

15 of 16 pass. Passing: determinism (2), pocket shift 6.0 px and 0.5 px for pixel edge and instrumented clip (8, p95 error 0.0 and 0.037 px), missing-boundary negatives for pocket and card (4), card shift at t=7.15 (median 5.0, p95 error 0.0, max error 0.0, 684 columns).

Failing: `card_shift_5px_edge_follows` at t=4.40 — 678 columns, median delta 5.0, **p95 absolute error 5.0, max absolute error 5.0** (threshold p95 < 0.6; unchanged).

### Diagnosis of the failure

Cause: the card-bottom detector `lowest_half_row(O, x, y0=600, y1=1300)` only searches rows 600–1299. At t=4.40 the card alpha is still ≥0.5 at row 1299 across a contiguous block of columns, so both the unshifted and the 5 px-shifted measurement return the window limit (1300.00). Their difference is 0, and |0 − 5| = 5.0 in every such column.

Evidence:
- Stored `card_bottom_y` at t=4.40 (4-px column sampling, 304 valid columns): 80 columns (26.3 %, x=437..516) sit at exactly 1300.00; maximum is 1300.00. A +5 px shift would push 92 columns (30.3 %) past the window. Both fractions exceed the 5 % that makes p95 equal the maximum error.
- Offline reproduction using the script's own `lowest_half_row`, fed the stored bottoms (clamped columns assumed to have a true bottom beyond 1300): median 5.000, p95 error 5.000, max error 5.000, 29.6 % of columns in error. This is the exact signature the CI run reported. Widening the window to y1=1672 gives p95 = max = 0.000.
- Same mechanism, other frames: clamped fraction is 0.73–0.74 at t=1.92–2.40, 0.65 at 2.72, 0.61 at 3.55, 0.26 at 4.40 and **0.00 from t=6.38**. This is why the control passes at t=7.15.
- The pocket-shift controls at the same t=4.40 pass with p95 error 0.0/0.037 px, so the extraction, sub-pixel rasterisation and boundary logic work; the fault is specific to the card search window.

Classification of the candidate causes:

| Candidate | Verdict |
|---|---|
| Edge extraction instability | No. Pocket controls and card control at t=7.15 are exact. |
| Sub-pixel rasterisation | No. Errors are exactly 5.0, not fractional. |
| Multiple boundary components | No evidence. |
| Incorrect positive-control assumption | **Yes.** The control assumes the card bottom lies inside rows 600–1299 at the test time. At t=4.40 it does not. |
| Genuine measurement defect | **Yes, limited to the card-bottom window** (probe defect, not a tolerance problem). |

Confidence: high for the mechanism (exact signature, stored data and offline reproduction agree). Limitations: the reproduction is offline, not a browser re-run (no Chromium available in the review sandbox); the true card bottom in clamped columns is unknown (only ≥1300 is established); the control's own column set at t=4.40 is not stored, so the 26 %/30 % figures come from the stored 4-px sampling.

### What the clamp invalidates, and what it does not

- Affected: `card_bottom_y`, `gap_px_vertical` magnitudes and `apex_card_bottom_in_notch_window` for t = 1.92 – 4.40. Values of exactly 1300.0 are window limits, not measurements; tuck depths in those frames (e.g. median −156 px at t=4.40, −305 px at t=1.92) are lower bounds. The sign (card tucked under the pocket, gap < 0) remains valid because a clamped bottom can only understate how far the card extends.
- Not affected: pocket clip/pixel results (separate probe), all frames at t ≥ 6.38 (no clamping), and therefore the t=7.14/7.15/7.20 card-to-pocket and Ref07 findings below.
- Thresholds were not changed. Recommended correction (not applied, needs a new run): search to the canvas height (y1 = 1672) or mark clamped columns invalid, record the clamped count, add "no clamped columns" as an explicit control precondition, keep p95 < 0.6 px.

## 3. Runtime clip versus pixel edge

| t | columns | p95 abs deviation | note |
|---|---|---|---|
| 1.90 | 731 | 0.114 px | 29-vertex clip |
| 1.92 | 731 | 7.333 px (max 22.5) | see below — measurement-domain artefact |
| 2.04 – 7.20 (12 frames) | 731 | **0.026 px** (every frame) | all 772 columns flagged `ok` |

t=1.92 explained: all deviation sits in 24 of 328 sampled columns where the clip rises above the pocket bitmap top (clip y down to 810.9, bitmap top ≈ 850.0; deviations up to 39 px). The other 304 columns agree to p95 0.106 px (max 0.149). This is the documented "pocket edge above y=850 is not paintable" limitation, not a clip/pixel disagreement.

Preserved finding re-checked: 0.026 px for t ≥ 2.04 — **confirmed**.

## 4. Visual evidence review

Reviewed images and whether they agree with the JSON:
- `overlay_notch_t4.400.png`: cyan clip and yellow pixel edge coincide along the whole V; magenta card-alpha bottom is not in the crop (card extends below it) — consistent with a card tucked ~156+ px under the pocket and clamped at 1300. Agrees.
- `overlay_full_t4.400.png`: magenta traces the card's own lower boundary as a V descending toward the centre and leaving the frame around the apex — consistent with the clamped block x=437..516. Agrees.
- `overlay_notch_t7.150.png` / `overlay_full_t7.150.png`: cyan, yellow, magenta and the white Ref07 card boundary are superimposed along both diagonals. They diverge only at the tip: engine card bottom is **flat** (magenta, 1156.5), the Ref07 boundary is **rounded** and reaches 1164. The orange Ref07 notch lies above the green baked notch across the notch window. Agrees with JSON (~4× scale: ~35 px in the crop ≈ 9 px in the scene).
- `before_after_pocket_t7.150.png`: with the pocket off, the card's own lower boundary is already a flat-bottomed V; with the pocket on, the visible card silhouette is essentially the same, followed by a dark band and then the baked pocket rim well below the tip.
- `before_after_pocket_t6.800.png`: pocket-OFF frame shows a thin dark outline along the card's own V edges (softer brown fringe at t=7.14–7.15, from the contact sheet). Hidden with the pocket on while the card is tucked under. Consistent with CP1A F3 (opaque black stored under alpha=0, dragged into the V edge band by the registration shift; latent, 0 visible px at t=4.4–6.8) and, for the softer fringe, CP1A F5 (translucent shadow pass at +2,+3). This probe does not isolate which mechanism produces each fringe.
- `contact_sheet_before_after_pocket.png`: all 14 pocket-off/on pairs render; no empty or broken frame.

Not reviewed visually: card lower corners (x≈124–156 and 784–800) at t≥7.14 (see §5).

## 5. Card-to-pocket alignment at the Ref07 hold (t=7.14, 7.15, 7.20 — identical)

Sign convention: gap = pocket_edge_y − card_alpha_bottom_y; > 0 exposed, < 0 tucked.
- All 684 columns: median −0.391 px, min −4.178, max +3.640, p95 abs 2.344.
- Notch window x=440..510 (n=71): median **−0.878**, max **+0.496**, min −4.178 — matches the CP1B2B1 numbers; **reproduced**.
- Apex: card alpha bottom 1156.504 vs pocket edge 1157.000 (0.5 px).
- Card alpha / pocket edge are therefore close in the notch window. Outside it, 33 columns (4.8 %) have an exposed gap > 1 px (area 122.3 px², 35 pixels, max 3.64 px at x=127; sampled columns x=124–156 and 784–796). Mean colour of those pixels (93.8, 44.3, 37.4); none covered by seal, plants, flap or lip. 158 columns (412.8 px²) are tucked > 1 px.
- Shadow/ghost pass reaches a median 1.0 px (p95 3.5, max 4.5) below the card alpha edge.

## 6. Ref07 tip deviation

- Tip window x=465..483 (n=5): engine lowest visible card row 1155 vs Ref07 1164; engine − ref min −9, max −8, mean −8.4, median −8. **Reproduced** (≈ 8–9 px).
- Notch window x=440..510 (n=18): median −6, mean −5.6, min −9, max −2.
- Whole card x=130..798 (n=168): median −2, mean −2.4, p95 6, min −9, max +4.
- Ref07 rounded tip: circle fit centre (474.15, 1118.59), radius 45.16, rms 0.32 px.
- Deviation grows toward the tip (−2 → −6 → −8.4) instead of being uniform, which favours a tip-local truncation over a global vertical offset. Together with a flat engine alpha bottom coincident with the pocket apex (1156.5 vs 1157.0), measured with the pocket disabled and the shadow pass zeroed, this **corroborates the CP1A card-alpha truncation hypothesis**. It does not exclude a small global offset on the diagonals (−2 px median is within ~±1 px antialias convention plus a possible small shift) and does not authorise any asset change.
- Independent cross-check with CP1A F2 (asset-level): CP1A found the V apex flat-cut at scene y=1156 in the card asset with the reference paper reaching ~1163, and engine paper 3–8 px above Ref07 over x=451–490. The runtime probe measures the same deficit through the full render (−9..−2 px over x=440..510, −9..−8 at x=465..483). Asset-level and runtime-level evidence agree.
- Baked pocket rim: lowest point (470, 1177.58); 19.8 px below the apex clip at the apex column and about 11.5 px below the Ref07 notch bottom (473.5, 1166.08; ±1 px coordinate convention). Reference rim contrast −24.85 on the Ref07 notch trace vs −2.46 on the baked trace: the reference shows its rim on the Ref07 notch, not on the baked one.

## 7. Preserved findings — status after run 2

| Finding | Run 1 | Run 2 | Status |
|---|---|---|---|
| Clip vs pixel p95, t ≥ 2.04 | 0.026 px | 0.026 px | confirmed |
| Ref07 tip deviation | ≈ 8–9 px | −8.4 mean, −9..−8 | confirmed |
| Notch-window gap (t=7.15) | median −0.878, max +0.496 | same | confirmed |
| 15/16 controls | failing card shift at t=4.40 | same failure, now explained | cause identified |
| Measurement JSONs | — | byte-identical to run 1 | reproducible |

## 8. Additional observations (not in the CP1B2B1 handover; not acted on)

1. Apex step at the C7 hand-over: clip apex y is 1153.05 at t=1.90, **1128.47 at t=1.92** (195-vertex polygon, apex x 465) and 1156.98 at t=2.04 (29 vertices). The engine has a dedicated branch for t=1.92..2.04 ("B1-C7 … silhouette recedes from the flap edge to the Ref07 V"). Probe frames disable flap/lip, so whether the ~25 px step is visible in the full composite was not examined. B1 visual acceptance is recorded as approved; no B2 dependency is established.
2. Corner exposed gaps (§5) and the dark card-edge outline (§4) are small and localised. They were not inspected at corner scale. Candidate mechanisms already recorded in CP1A: F3 (black under alpha=0), F4 (baked 2–5 px non-paper fringe), F5 (shadow pass).
3. The card's own lower boundary is already a V at t=4.40. This matches CP1A F1 (V cutout baked into the card asset alpha, 21.9 % transparent), which measured the asset directly; this runtime probe does not separately prove the origin, but nothing in it contradicts CP1A.

## 9. Confidence and remaining uncertainties

- High: run status; reproducibility; clip-vs-pixel agreement; root cause of the failed control; t≥6.38 card/pocket numbers.
- Medium: Ref07 tip figure (five columns, ±1 px integer-row convention); the "tip-local vs global" reading.
- Low / open: card geometry magnitudes at t ≤ 4.40 (clamped); whether corner exposed gaps and the edge fringe are visible in the final composite at t ≥ 7.14 and which CP1A mechanism (F3/F4/F5) drives them; visibility of the 1.90→1.92 apex step.
- Limitations inherited from the probe: probe frames disable seal, plants, flap and lip; opacity maps assume source-over compositing; card bottom uses the O=0.5 crossing (~0.1–0.5 px on slanted edges).

## 10. Next

CP1B2B is reviewed; the failing control is understood and is a probe-window defect, not a geometry result. Before CP1B3 relies on card geometry at t ≤ 4.40, the probe window should be corrected and re-run once (probe-only change, thresholds untouched). CP1B3 for the t≥6.38 / Ref07 hold can proceed on the present evidence. No geometry correction has been implemented.
