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
