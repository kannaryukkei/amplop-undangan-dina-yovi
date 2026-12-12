# B2-CP1B3 — Checkpoint 0/1 notes (recovery + evidence verification). NOT the final diagnosis.

Status: **Checkpoint 0 complete; Checkpoint 1 partially complete.** `CP1B3_CONSOLIDATED_GEOMETRY_DIAGNOSIS.md` and `CP1B3_CORRECTION_SPECIFICATION.md` are NOT yet written. No implementation. Nothing under `src/`, `assets/`, `reference/`, `qa/`, `.github/` was touched.

## 1. Recovery (directly verified in this session, fresh clone of the remote)
- Remote `b2/card-envelope-geometry` HEAD at start = `738e59eca9a8e79a015d7e16f6acfdf663f890b5` (expected). `d2a35d0`, `77e864c`, `13e8a8c` are in its history. Working tree clean. B1 = `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad` (unchanged), `main` = `adc7039` (unchanged).
- Extra remote ref not named in the task: `evidence/b2-cp1b2b-run-48978452684` = `d2a35d0` (historical run-2 evidence).
- `git diff d50b28c..738e59e` outside `forensics/`: only `.github/workflows/b2-cp1b2a-measure.yml`, `.github/workflows/b2-cp1b2b-runtime.yml`, `B2_PROGRESS.md`. **`src/`, `assets/`, `reference/`, `qa/` are unchanged since B1.**
- Hashes match the recorded baseline: `src/engine.js` blob `e00447af62917d26240904a1753a69fce1d756d4`, sha256 `c7a8de08…fe76`; card asset sha256 `5e3851bb…4214`. `RUN_STATUS.json`: exit 0, run `48994500052`, source `77e864c`. Probe `inputs_sha256` equal the local file hashes (engine, card, body, pocket, Ref07).

## 2. Evidence directly inspected vs inherited
Directly inspected now: all four reports; `positive_controls.json` (16/16, card-shift p95 0.0 / max 0.009 at t=4.40, clamped 0 both runs), `runtime_geometry_summary.json`, `probe_run.log`, `page_console_report.json` (0 events), per-time card/pocket gap arrays for all 14 timestamps in `card_pocket_alignment.json`, `src/engine.js` (`_drawPocket`, `_drawCard`, `_buildCardArtworkCache`, `_registeredCardArtwork`, `_drawEnvelopeLayers`), card asset alpha (re-measured), Ref07 paper boundary at the tip (re-measured), rendered images (below).
Inherited, NOT re-verified here: CP1A F3/F4/F5 numbers and the six card JSONs (not opened); CP1B2A notch traces / registration (`envelope_pixel_measurements.json`, `notch_reference_measurements.json` not opened, sizes only); `runtime_edge_measurements.json` (clip-vs-pixel p95 values); Actions run page and artifact; CP1B2A summary-level Ref04–06 numbers; the unreachable Ref06 branch (read from code only, not instrumented).

## 3. Independent re-measurements
- Card asset: 684x598 RGBA; alpha0 89,543 (21.891 %), alpha128 684, alpha255 318,805, no other values; edge row col0=317, col683=326; 48 columns (x 331–378) end flat at y=596 (scene 1156); hidden RGB under alpha0: 358 unique colours, mean (172.8,101.0,81.9). **Matches CP1A.**
- Ref07 lowest paper row by the generator's colour test (`r>150,g>125,b>90,g-b>10`), scene x=440/451/460/470/480/490/500: 1146/1156/1161/1163/1163/1160/1155. Consistent with the reported ~1163–1164 tip (±1 px, different threshold).
- Top rows of the card: mean luma 69.3 / 73.1 / 143.8 / 226.4 for rows 0–3 (CP1A: 65.9 / 69.8 / 142.2): same pattern (dark rows 0–1, transition row 2).

## 4. Corrections / discrepancies found in the inherited record
1. The task text names `CP1B2_RUNTIME_REVIEW.md`; the real file is `forensics/b2/envelope/runtime_geometry/CP1B2B_RUNTIME_REVIEW.md`.
2. The "complete rectangle" rule is `CLAUDE_START_HERE.md` item 5 ("remains a complete rectangular sheet… V created only by the pocket occluding the card"). CP1A also cited `PROJECT_RULES.md` item 8; no such wording exists in `PROJECT_RULES.md` (only item 9 on card extraction timing). Cite CLAUDE_START_HERE #5.
3. The value `1417.0` that the corrected run reports as the lowest card-bottom sample at t=1.92–2.40 is **the engine's own clip** `ctx.rect(…, 2000+ENV_BOTTOM)` with `ENV_BOTTOM=1417` in `_drawEnvelopeLayers` (the card at those times is positioned with `cardOffset≈284`, so its V apex would lie ≈1440), not a measured card edge. The probe's window clamp is fixed, but the measured bottom there is the engine clip; gaps for t=1.92–2.40 are therefore still lower bounds (sign valid). The progress log's "full-height / valid" wording for those frames overstates; t≥2.72 values (1387.6, 1368.4, 1313.4, 1270.1, 1199.1, 1156.5) are genuine card edges.
4. t=7.14, 7.15 and 7.20 card/pocket arrays are identical: the card/pocket geometry is static from t=7.14.

## 5. New read-only evidence: unmodified-engine composite (`capture_composite.py`, run locally with Chromium, canvas 941x1672, 0 page errors)
PNGs not committed (text-only push channel). Viewed directly:
- **t=7.15 tip (8x crops, engine vs Ref07):** the engine's card tip is a flat-bottomed trapezoid; below it a dark band, then the baked pocket rim as a separate bright arc ≈ 11 px lower. Ref07 shows a rounded card tip with the rim arc hugging it. So the F2 apex deficit **is visible in the normal composite** (≈8–9 px), and the clip apex / baked rim form two competing lines. Direct visual observation by this session; magnitude from inherited measurements.
- **t=7.15 left shoulder (x≈110–190, y≈850–930):** in the engine the area left of the card is a dark vertical block with a flat top near y≈877 and a small red tick at x≈120–125, y≈877–880; Ref07 shows the pocket diagonal continuing up-left. A few px, visible only at 8x. Not yet characterised or measured; classify as measured/observed deviation, visibility at 1x unconfirmed.
- **t=7.15 right shoulder (x≈740–820, y≈860–940):** V edge has a soft pink fringe resembling Ref07's own rim highlight; no exposed gap seen. The recorded x=784–796 gap (≤ about 1–3 px) is not visible as a defect at 8x.
- **t=1.90, 1.92, 1.96, 2.00, 2.04 composites:** closed envelope at 1.90/1.92 (the clip-apex step 1153→1128→1157 is not visible: the closed flap covers it), a thin paper sliver at 1.96, wider at 2.00, full V at 2.04. No discontinuity seen in these five frames. Sampled only at five instants (also 2.10, 2.166 were captured but not reviewed).

## 6. Limits
Image review is by eye at the stated zoom; no new numeric measurement was made on the composites. Only t=7.15 corners/tip were compared with Ref07. Nothing here changes the CP1B2B conclusions; items 4.2/4.3 are record corrections.

## 7. Next (not yet done)
Write the diagnosis, the correction specification, and the `B2_PROGRESS.md` CP1B3 section (Checkpoint 2), reconciling the above with CP1A/CP1B2A/CP1B2B findings.
