# Milestone B1 — Capability Check, Layer Ownership, Reconstruction Spec

Branch: `b1/scene-static-reconstruction` (from `r5/milestone-a-baseline-audit` @ `eafd04e`). Date: 2026-12-09.
**Status: PREPARED, NOT IMPLEMENTED.** No image asset was changed. Reason and the exact blocker are in section 2.

> **Note added 2026-12-10:** the line above records the state on 2026-12-09 and is kept as history. B1 was implemented afterwards
> (blocker removed by the `b1-asset-build` workflow). It is implemented but **not yet visually approved**. Current state:
> `CONTINUATION.md` and `docs/B1_RESULTS.md`.

## 1. Asset inventory (exact paths; measured from the branch, bytes read from a real clone)

All assets live in `assets/`, all references in `reference/`. There are **no separate mask files**: every mask is either the
alpha channel of a layer or a polygon hard-coded in `prepare_assets_r5.py`.

| Path | Size px | Mode | Bytes | Role |
|---|---|---|---|---|
| `reference/01.webp` | 941x1672 | RGB | 92,726 | closed, rotated pose |
| `reference/02.webp` | 941x1672 | RGB | 94,560 | closed, straight pose (t=0 plate target) |
| `reference/master.webp` | 941x1671 | RGB | 119,500 | art direction (**1 px shorter** than keyframes: pad, never scale) |
| `assets/scene-static.webp` | 941x1672 | RGB | 192,784 | static plate (wrong composition, defect #4) |
| `assets/foreground-plants.webp` | 941x1672 | RGBA | 17,176 | static top overlay, opaque on 3.7% of frame |
| `assets/envelope-body-open.webp` | 783x646 | RGBA | 65,368 | moving, placed at (75,812) |
| `assets/front-pocket.webp` | 783x608 | RGBA | 49,130 | moving, placed at (75,850) |
| `assets/flap-front.webp` | 772x346 | RGBA | 30,292 | moving |
| `assets/flap-back.webp` | 772x370 | RGBA | 7,704 | moving |
| `assets/inner-mouth.webp` | 783x350 | RGBA | 1,740 | procedural, moving |

Reproduce with `python qa/analyze_b1_inputs.py` (full table incl. SHA-256 prefixes).

## 2. Capability matrix (what was actually tested)

| Capability | Result | Evidence |
|---|---|---|
| GitHub MCP: list/read text, directory metadata, commits | Works | used throughout |
| GitHub MCP: read a binary asset | Works **as a rendered image for viewing only**; no byte stream reaches code | `get_file_contents` on `inner-mouth.webp` returned an image |
| Exact binary bytes in sandbox | Works | unauthenticated `git clone` + `curl` of raw files succeeded; sizes/dims above come from this |
| Image processing / code execution | Works | Python, Pillow 13.0.0 (WebP read/write), NumPy 2.5.4, SciPy, Node |
| Real browser (needed for `qa/capture_frames.py`, PROJECT_RULES 13) | **Missing** | Playwright package present, no Chromium binary; `playwright install chromium` left none (cause not diagnosed) |
| Write **binary** files to the repo | **Missing** | MCP write tools take a UTF-8 `content` string (server does the encoding), which cannot carry WebP bytes; sandbox `git push` fails with no credentials. Concluded from tool schema + failed push, not from a test commit |
| Write **text** files to the repo | Works | this commit |

Consequence: assets can be computed here but cannot be committed, and the result cannot be validated in the real engine.
Per the B1 rules nothing was fabricated or re-encoded.

**Smallest additional capability to finish B1 (either one):**
1. A repo-scoped credential for the sandbox (contents:write on this repo, this branch) **plus** a Chromium binary; or
2. Permission to add a branch-scoped GitHub Actions workflow (`b1/**` only) that runs `prepare_assets_b1.py`, installs
   Playwright Chromium, runs `qa/capture_frames.py`, and commits the assets back to this branch with `GITHUB_TOKEN`
   (same pattern as `.github/workflows/import-r5-media.yml`). Needs a token that may write workflow files.

## 3. Measured findings (reproducible)

**Keyframes are registered but not photometrically consistent.** Over the envelope-free band y<300:
phase-correlation shift vs 02 is (0,0) for 01-06 and (-1,0) for 07, but brightness drifts steadily. Per-channel gain needed to
match 02: 01 = 1.043/1.040/0.986, 03 = 1.083/1.088/1.060, 04 = 1.107/1.096/1.045, 06 = 1.159/1.145/1.097.
Mean abs luma diff vs 02: 5.7 (01) to 13.2 (06). Edge-map correlation vs 02: 0.56-0.80, so fine texture is regenerated per frame.
Implication: compositing 01 and 02 pixels into one plate needs per-channel gain matching and feathered seams, and
strict pixel-equality tests against 02 are wrong.

**Current plate is unrelated to the target.** `scene-static.webp` vs 02, band y<300: edge correlation **0.053**, mean abs
luma diff 41.6 (a keyframe-to-keyframe comparison gives 0.56-0.80 and 5.7-13.2). Quantifies defect #4.

**Mask hole (defect #6) root cause found.** `envelope-body-open.webp` has one interior transparent region of 19,116 px at
x 40-748, y 27-54 = 27x708. It is not a compositing accident: `prepare_assets_r5.py` zeroes it on purpose
(`body_alpha_arr[27:54,40:748]=0`). `front-pocket.webp` has no interior holes, so the stray triangles are edge notches and
are **not yet located**; locate by XOR of layer alpha vs the keyframe silhouette near the top-right corner and card/pocket right edge.

**Foliage ownership root causes (defect #5), from reading the generator:**
- `body_mask` (plant polygons zeroed) is computed but **never applied** to `body_rgba`; body keeps all foliage pixels. Dead code.
- Pocket and flap-front do apply the plant mask, but that mask is **three hand-drawn polygons dilated by `MaxFilter(21)`**, not
  a foliage segmentation, so foliage outside the polygons stays baked into moving layers.
- `foreground-plants.webp` RGB is a straight crop of keyframe 04, so inside the polygons it also carries envelope pixels.
- Running `prepare_assets_r5.py` **re-encodes `scene-static.webp` lossy (q95)**: do not run it for B1.

### Measurement caveats (do not reuse these numbers)
A colour-threshold segmentation of envelope and foliage was tried and **rejected**: the open-pose envelope mask came out as a
thin V band (interior and pocket have different colour), and dark calla blooms were not detected as foliage. Any figure that
came out of it (an "always covered" area, a "plants layer covers X% of foliage") is unreliable and intentionally excluded.
Use layer alphas placed by the engine transform instead, and a proper foliage matte.

## 4. Target layer ownership

| Layer | Owns | Must NOT contain |
|---|---|---|
| `scene-static` | whole environment: walls, windows, ivy, curtain, table, light dapples, plus the static foliage (identical pixels to the overlay) | any envelope, flap, seal, card or envelope shadow pixel |
| `foreground-plants` | **all** foliage that overlaps the envelope footprint (left edge, roughly x 0-240, y 1050-1672), matte from foliage segmentation | envelope pixels |
| `envelope-body-open`, `front-pocket`, `flap-front` | velvet only; alpha = envelope silhouette (not cut by foliage) | any foliage pixel; RGB under foliage is extended velvet texture so a settle shift never reveals a hole |

Draw order stays plate -> envelope group -> plants overlay, so foliage keeps occluding the envelope during settle (rules 6, 7, 11).

## 5. Reconstruction spec for `scene-static.webp`

1. **Master exposure = 02** (t=0 state). Gain-match 01 to 02 using the per-channel gains above before use.
2. **Exposed pixels**: take from 02 outside the envelope silhouette; take pixels that 02 covers but 01 exposes from 01
   (rotated pose reveals the margin that settle sweeps). Feather seams >= 8 px.
3. **Always-covered interior**: fill with smooth low-detail table/wall continuing the local gradient. It is never visible
   during settle, so no detail is needed; it must not contain velvet, seal or shadow pixels.
4. **Second fill region, seal landing zone**: the resting seal sits on the table in front of the envelope (~x 360-580, y 1290-1510
   in the existing landing mask). No keyframe shows that table clean (02 shows envelope there, 04+ show the seal), so it also needs a synthesised clean-table patch.
5. **Foliage**: copy identical pixels into the plate and into `foreground-plants`; matte from a segmentation validated by eye on 02 and 04, not from polygons.
6. Do not re-encode the plate through `prepare_assets_r5.py`. Write a new `prepare_assets_b1.py`; save lossless or quality >= 98.
7. `reference/master.webp` is 941x1671: pad one row, never resize.

## 6. Validation plan (needs the browser)
- `python qa/capture_frames.py out 0,0.9` must show no ghosted leaves and no rectangular seams at t~0; 0 page/console errors.
- Add a **plate-only debug render** (envelope layers hidden). The `CONTINUATION.md` wording "pixel-diff of the empty-scene
  region against `reference/02.webp`" is only valid **outside the envelope silhouette**, and the threshold must be calibrated to the
  keyframe-to-keyframe baseline above (mean abs luma ~6 after gain matching, edge correlation >= ~0.6), not to zero.
- Re-run `python qa/check_flap_geometry.py` (must still PASS) and re-read alphas with `qa/analyze_b1_inputs.py`: the 19,116 px hole must be gone or deliberately justified.
- Remember `qa/run_baseline_checks.py` is arithmetic-only and is not visual validation.
