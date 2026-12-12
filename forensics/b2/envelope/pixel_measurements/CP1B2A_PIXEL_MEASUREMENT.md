# B2-CP1B2A — Envelope asset and reference pixel measurements

Status: **MEASUREMENTS GENERATED AND COMMITTED**. This is a forensic measurement record, not an implementation approval.

Repository: `kannaryukkei/amplop-undangan-dina-yovi`  
Branch: `b2/card-envelope-geometry`

## 1. Reproducibility and remote evidence

| Item | Verified value |
|---|---|
| Workflow infrastructure | `.github/workflows/b2-cp1b2a-measure.yml`, commit `7ed6df59db7a8d93e045499a338f561de2610eb0` |
| Measurement script commit | `9a37fd9036cd5baf7b83fe184c2c0b2bc800023d` |
| Script | `forensics/b2/envelope/pixel_measurements/measure_envelope_pixels.py` |
| Workflow run | `48975285142` — **success** |
| Workflow job | `measure` — success; script, artifact upload, and output commit steps succeeded |
| Output commit | `1a236b473601446c71181d0255af7a95e5aa17aa` |
| Diagnostic artifact | `b2-cp1b2a-measurements-48975285142`, 3,938,915 bytes, not expired at verification |
| Inputs | 6 envelope assets + Ref04–Ref07; SHA-256 values recorded in the JSON |

The script and generated JSON/PNG diagnostics are present on the remote branch. Unlike CP1A, the CP1B2A measurement script is committed alongside the outputs.

## 2. Asset metadata

All dimensions/modes below were measured from the committed binary inputs:

| Asset | Dimensions | Mode | Alpha 0 | Partial alpha | Alpha 255 |
|---|---:|---|---:|---:|---:|
| `envelope-body-open.webp` | 792×646 | RGBA | 5.85% | 2.69% | 91.46% |
| `front-pocket.webp` | 792×608 | RGBA | 8.31% | 0.60% | 91.09% |
| `inner-mouth.webp` | 783×350 | RGBA | 49.94% | 0.00% | 50.06% |
| `flap-front.webp` | 772×346 | RGBA | 51.08% | 1.14% | 47.78% |
| `flap-back.webp` | 772×370 | RGBA | 49.74% | 0.54% | 49.72% |
| `top-lip.webp` | 788×24 | RGBA | 26.44% | 18.60% | 54.97% |

A warm-colour detector flagged 134 pixels near the apex of `flap-back.webp` (bbox x=373..397, y=0..12). This is a colour flag only; it does not by itself prove a visual defect. The diagnostic crop requires visual review.

## 3. Body and pocket comparison

The comparison aligns the pocket with body rows 38..645:

- RGB is identical at every pixel where the pocket alpha is greater than zero.
- RGB is identical across all pixels where both assets are fully opaque.
- The whole rectangular comparison reports 34,286 RGB-different pixels because it also includes transparent regions.
- Alpha differs at 11,186 pixels, with the differing bbox in pocket-local coordinates x=0..791, y=563..584.
- The detected baked notch trace is identical across 142 measured columns; maximum trace delta is 0 px, and the notch-window RGB is identical.

Interpretation: the overlapping visible texture is shared exactly; the differences are concentrated in transparency/edge coverage. Do not interpret the all-pixel RGB difference as a visible texture mismatch.

## 4. Rounded notch measurements

The script reports these traces in scene coordinates (941×1672 grid). Coordinates are pixel indices; the trace uses a seeded bright-rim detector.

| Reference | Left shoulder | Right shoulder | Lowest point | Depth below mean shoulders | Circle radius | Fit RMS |
|---|---:|---:|---:|---:|---:|---:|
| Ref04 | (417.5, 1157.53) | (521, 1157.88) | (468.5, 1177.48) | 19.78 px | 57.77 px | 0.09 px |
| Ref05 | (416.5, 1155.91) | (521, 1156.00) | (470, 1176.56) | 20.61 px | 56.91 px | 0.11 px |
| Ref06 | (418, 1154.07) | (520, 1153.78) | (469.5, 1175.72) | 21.80 px | 53.95 px | 0.25 px |
| Ref07 | (423.5, 1148.01) | (519, 1148.10) | (473.5, 1166.08) | 18.03 px | 45.78 px | 0.30 px |

The measured Ref07 paper/card lower boundary is rounded at the centre (lowest run x=465..483, y≈1164), distinct from the detected notch-rim trace. Do not merge the two features.

The Ref07 notch measurement was initialized using a separate eye-read seed because Ref07's notch differs from Ref04–06. Although the local trace fit is tight, its registration against Ref04 has low NCC (0.5531); treat cross-reference translation estimates for Ref07 as low confidence. Use the Ref07 trace in its own coordinates and inspect the committed overlay before treating small offsets as defects.

## 5. Reference registration summary

- Ref05 vs Ref04 notch patch: NCC 0.9209, dx +0.49 px, dy −1.00 px (usable).
- Ref06 vs Ref04 notch patch: NCC 0.8360, dx −0.47 px, dy −2.47 px (usable with care).
- Ref07 vs Ref04 notch patch: NCC 0.5531, dx +6.15 px, dy −12.00 px (low confidence; excluded from reliable registration summaries).

The lower-crease patches have mixed constraints and some low-confidence matches. Do not use a single patch along a straight crease as a complete 2D registration result.

## 6. Implications for CP1B2B — not yet defect verdicts

The CP1B1 inventory records the runtime C7 `target` apex as a near-flat three-point segment around x=460..500, y=1155..1157. The independently measured Ref07 rounded notch bottom is around y=1166, and the visible card lower boundary reaches around y=1164.

This suggests a candidate vertical discrepancy between:
1. runtime pocket clip edge,
2. pocket texture notch,
3. card alpha boundary,
4. Ref07's rounded card/notch contour.

The asset/reference measurements alone do not prove which edge should own the final occlusion. CP1B2B must measure the actual runtime clip and rendered compositing before classifying this as a defect or proposing a correction.

## 7. Limitations and cautions

- The notch detector uses explicit spatial priors and a bright-rim response. Retain the diagnostic crops and manually inspect ambiguous traces.
- Outer silhouette detection can select shadow/background edges; low-confidence bands are not suitable for hard tolerances.
- Card/dark pocket regions are not treated as background.
- Reference regions occluded by the card are not extrapolated.
- The alpha histogram uses direct pixel values; silhouette calculations use alpha >=128.
- The workflow artifact is retained for 14 days; the committed PNG diagnostics and JSON are the durable record.

## 8. Durable outputs

- Script: `forensics/b2/envelope/pixel_measurements/measure_envelope_pixels.py`
- Asset measurements: `output/envelope_pixel_measurements.json`
- Reference/notch measurements: `output/notch_reference_measurements.json`
- Diagnostic crops and overlays: `output/diagnostics/`

No source code, runtime assets, references, existing QA, B1 branch, or production repository was modified for CP1B2A.
