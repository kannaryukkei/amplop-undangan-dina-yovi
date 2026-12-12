# B2-CP1B1 — Envelope & V-pocket asset/source inventory (inventory only)

Repo `kannaryukkei/amplop-undangan-dina-yovi`, branch `b2/card-envelope-geometry`, parent `625b37851ec351d2f51d6260fdc69c6641e577b4` (CP1A).
Nothing under `src/`, `assets/`, `reference/`, `qa/` was modified. Production repository `kannaryukkei/undangan-dina-yovi` not accessed.

## 0. Method, evidence classes and tooling limits (read first)

This session had the GitHub connector only (directory listings, file reads, binary reads rendered as images, commit lists). There was no local clone, no Chromium, and the sandbox has no network. Consequences:

- **No pixel statistics were computed in CP1B1.** Asset dimensions and alpha shapes below are tagged by how they were obtained:
  - `[code]` derived from the generator scripts (`prepare_assets_r5.py`, `prepare_assets_b1.py`), `qa/b1-generator-report.json`, or the engine's draw rectangles. Believed correct, **not re-measured on the committed bytes**.
  - `[viewed]` seen by eye in the connector's image rendering (alpha composited on white). Coordinates read off such renderings are estimates (about +-10 px) and are labelled `~`.
  - `[listed]` byte size and git blob SHA from the connector's directory listing (exact).
  - `[CP1A]` measured earlier by CP1A on the real asset/engine (see `forensics/b2/card_asset/`).
- Whatever is not `[CP1A]` or `[listed]` must be confirmed at pixel level in CP1B2 before anyone relies on it.
- Reference images were inspected by eye only. No contour was measured.
- Engine line numbers: only those CP1A already recorded are reused (BOX.card line 4, TIMELINE line 23, preload 99, card functions 137-139, `_drawEnvelopeLayers` 203-214). The file is dense and I did not re-count; everything else is located by identifier.
- Engine under inspection: `src/engine.js`, git blob `e00447af62917d26240904a1753a69fce1d756d4` (same blob recorded in CP0).

## 1. State verification

| Item | Verified value |
|---|---|
| Remote `b2/card-envelope-geometry` HEAD at start | `625b37851ec351d2f51d6260fdc69c6641e577b4` (CP1A), parent `f4c7cc59c0a96b7139dc82bd7f74038f86c84900` (CP0) |
| B1 `b1/scene-static-reconstruction` | `d50b28c31a523c0405f80e8ed0b8f5871aeb8aad`, unchanged |
| Working tree | no local clone in this session; state read from the remote only |
| CP1A files present | `CARD_ASSET_FORENSIC.md` + 6 JSON (`asset_measurements.json`, `asset_measurements_b.json`, `render_measurements.json`, `_b`, `_c`, `_d`) |
| CP1A `.py` scripts | **absent** (7 files in the directory, 0 scripts) — see correction appended to the CP1A report |

## 2. Asset inventory

Every runtime asset is loaded by `preload()` (files map: scene, body, innerMouth, pocket, plants, flapFront, flapBack, card, seal, sealCoin, lip). None of them is an original artwork file: all are crops/cleanups of the approved keyframes in `reference/` or procedural. The keyframes (`reference/01-08.webp`, 941x1672) are the only originals (source PNG hashes: `docs/IMPORT_MANIFEST.json`, not re-read here).

### 2.1 Envelope assets (directly define envelope boundaries)

| Role (as the engine uses it) | Path | Bytes / git blob `[listed]` | Size `[code]` | Alpha (what the generator writes) `[code]` + what was seen `[viewed]` | Origin |
|---|---|---|---|---|---|
| **Envelope body / front panel** (`assets.body`) | `assets/envelope-body-open.webp` | 231,666 / `2148b802…` | 792x646 (`BOX.body`) | Silhouette alpha = fitted quad04 (scene (81.9,812) (853.8,812) (864.8,1414.6) (88.5,1416.7); asset-local (6.9,0) (778.8,0) (789.8,602.6) (13.5,604.7)), soft edge; plus a generated contact shadow below the bottom edge (black, alpha max 0.844, 12 rows + blur); RGB forced to 8 outside the quad. `[viewed]`: opaque velvet with the front V (side wings + lower flap with a rounded notch at asset ~(390,350)) baked in, crease highlights, dark blob left-centre, shadow smear along the bottom on white. | **Generated** (B1 `prepare_assets_b1.py`): ref04 with seal, foliage and the baked card-top band (y836-870) replaced; bottom velvet from ref02; no card pixels. Lossless WebP, written with `exact=False`. |
| **Front pocket** (`assets.pocket`) | `assets/front-pocket.webp` | 215,388 / `d1347a07…` | 792x608 (`BOX.pocket`) | Same RGB as the body (`body_rgb` cropped from y=850) with alpha = the full silhouette quad04 (no shadow, no V cut). Asset-local silhouette bottom about y=565-567, so rows ~567-607 are transparent `[code]`. `[viewed]`: it is the lower 608 rows of the same image as the body, i.e. it also carries the **baked V crease lines and the baked rounded notch** (asset ~(365-440, 310-330), scene ~(440-515, 1160-1180)). The V seen at runtime is NOT in this asset's alpha; it comes from the runtime clip polygon in `_drawPocket`. | **Generated** (B1). Blob `d1347a07` equals the one recorded in `CONTINUATION.md` before C7, so the generator output is stable. |
| **Envelope back / inner mouth** (`assets.innerMouth`) | `assets/inner-mouth.webp` | 1,740 / `8e8b5818…` | 783x350 | Downward triangle alpha: asset-local (0,0) (782,0) (391,349), i.e. scene (75,812) (857,812) apex (466,1161). RGB = vertical gradient (43,6,13)->(61,10,19) + gaussian noise sigma 1.0 (seed 48). A per-row ramp in the script is a no-op for rows >=18. `[viewed]` confirms the triangle (dark burgundy on white). | **Generated procedurally** (R5 `prepare_assets_r5.py`); not derived from any keyframe. Unchanged since import `adc7039`. |
| **Flap, closed/front phase** (`assets.flapFront`, theta < pi/2) | `assets/flap-front.webp` | 30,292 / `9cb17690…` | 772x346 | Triangle polygon (6,4) (766,4) (386,342), blur 0.35; plus a zero-alpha polygon (0,220) (100,220) (148,346) (0,346) intended to remove a plant (likely outside the triangle and so a no-op — unconfirmed); plant pixels zeroed. `[viewed]`: full triangle, apex down, fine paper texture, no visible hole. | **Derived** (R5): ref02 crop (80,812)-(852,1158) with the seal area patched from a brightened ref02 patch pasted at (369,1049). Unchanged since import `adc7039`. |
| **Flap, open/back phase** (`assets.flapBack`, theta >= pi/2) | `assets/flap-back.webp` | 7,704 / `c1e69856…` | 772x370 | Triangle polygon (386,0) (772,370) (0,370), blur 0.3. `[viewed]`: dark maroon triangle apex up; **a small tan/orange sliver at the apex** (not burgundy). | **Derived** (R5): crop (80,442)-(852,812) of ref04 with a seal-landing area replaced from ref02. Unchanged since import `adc7039`. |
| **Top lip** (`assets.lip`) | `assets/top-lip.webp` | 14,710 / `f21f4160…` | 788x24 (`LIP`) | alpha = quad02 silhouette x vertical fade over the last 4 rows. `[viewed]`: thin red rim strip. | **Derived** (B1): ref02 rim strip above the hinge, foreshortened by cos(theta) at runtime. |

Decorative overlays/masks that directly affect envelope boundaries (not envelope textures themselves):

| Item | Path | Bytes / blob `[listed]` | Size | Effect on boundaries |
|---|---|---|---|---|
| Static plate | `assets/scene-static.webp` | 729,644 / `fa6ef4fa…` | 941x1672 `[code]`, RGB | Wall/table around and under the envelope; the region the envelope silhouette covers was **synthesised** by B1 (gain-matched 01+02 composite, push-pull fill, reflected rows at top lip and bottom). Defines what shows at the envelope's outer rim when layers move. |
| Foreground plants | `assets/foreground-plants.webp` | 68,016 / `adaba3da…` | 941x1672, RGBA | ref02 foliage matte over the envelope footprint (matte from `b1_geometry.foliage_matte`); drawn last, hides the lower-left envelope corner. |
| Card (for context) | `assets/invitation-card-rect.webp` | 302,272 / `3198bac0…` | 684x598 | **See CP1A** (alpha V cutout, flat apex at y=596, 21.9 % transparent). Not re-audited. |
| Seal, seal coin | `assets/dz-seal.webp`, `assets/dz-seal-coin.webp` | 6,538 / 20,064 | 156x156 | Not an envelope boundary; drawn over the flap tip / on the table. Excluded. |

### 2.2 Runtime masks and clips (code, not assets)

| Name | What it bounds |
|---|---|
| `MOUTH_CLIP` = (84,812) (854,812) (860.4,1162) (84.2,1162) | Region in which `inner-mouth.webp` is drawn (static quad). |
| `_drawPocket` clip polygon | The ONLY definition of the pocket's upper edge / V at runtime; see 4.3. |
| `ctx.rect(-2000,-2000,5000,2000+ENV_BOTTOM)` with `ENV_BOTTOM=1417` | Clips the card at y=1417 (cannot clip anything the V exposes; relevant only if the card falls below the body). |
| `flapOutline` / `tipSliver` / `drawTriangle` clips | Open-flap silhouette (scaled triangle with rounded tip and filleted shoulders, `OPEN_FLAP`) and the push-in sliver mask. |
| Settle mesh (`drawPerspectiveMesh`, 12x12 cells, 0.9 px triangle bleed) | Closed-envelope pose for t<0.78; wraps the whole composite built at `sample(0)`. |

### 2.3 Original vs generated — summary

Generated/derived from keyframes: body, pocket, top-lip, plate, plants, card, seal coin (B1 generator); flap-front, flap-back, seal (R5 generator, unchanged since the `adc7039` import). Procedural: inner-mouth. No asset is a hand-authored original. Keyframes are the sole originals. Consequence: any defect that is baked into ref04 (e.g. the rounded notch geometry, crease highlights) is inherited by body and pocket.

## 3. Rendering code locations (`src/engine.js`)

| Concern | Identifier | Notes |
|---|---|---|
| Coordinate system | `W=941,H=1672,CX=465,HINGE_Y=812,FLAP_DEPTH=346,FLAP_FOCAL=2200` | Scene space is 941x1672; `_sceneTransform` maps it to the canvas and applies the push camera (`camScale` 1->1.514 about (CX,835), `camY` 0->-123). |
| Boxes | `BOX.body` (75,812,792,646), `BOX.pocket` (75,850,792,608), `BOX.card` (120,560,684,598); `LIP`; `ENV_BOTTOM=1417`; `CARD_PIVOT_X/Y=335/299` | Body and pocket share the same x origin; pocket starts 38 px lower. |
| Timeline | `TIMELINE` (line 23): objectSettle 0-.78, flapOpen 1.42-2.82, cardExtract 1.92-6.38, fullReveal 6.1-7.15, pushIn 8.05-10.8 | |
| Pocket upper-edge data | `target` (inline in `_drawPocket`, the Ref07 V), `REF06_POCKET_PROFILE`, `REF08_POCKET_PROFILE`, `_pocketLip`, constants `C1` | See 4.3. |
| Draw functions | `_drawBackground`, `_drawEnvelopeLayers` (203-214), `_drawFlap`, `_drawLip`, `_drawCard` (139) with `_registeredCardArtwork` (138) and `_buildCardArtworkCache` (137), `_drawPocket`, `_drawSeal`, `_drawSealOnSettlingPlane`, `_drawSettlingPose`, `_buildSettleComposite`, `_buildRef08FlapCache`, `_drawCurvedBackFlap`, `render` | |
| Flap geometry | `_flapPoint(x,theta)` (perspective), `OPEN_FLAP` (scale 1.125, tipRadius 88, shoulder 100, xl 80, xr 852, from pi/2 to .85 pi), `REF08_FLAP_BEND` | |
| Flap-to-pocket coupling | `C1.seam=1.5`: before t=2.04 the pocket edge is clamped to the front-flap edge line `812+(tip.y-812)*frac - seam`; draw-order switch at flap>=.52 (~t=2.129) | |

## 4. Rendering architecture

### 4.1 Layer stack, back to front (`render` -> `_drawEnvelopeLayers`)

S = static asset boundary, D = dynamically drawn geometry.

| # | Layer | Asset / source | Class | Condition |
|---|---|---|---|---|
| 0 | Page background | blurred, dimmed scene + gradient, screen space | D | always |
| 1 | Plate | `scene-static.webp` at (0,0,941,1672) | S | always; blurred copy faded in by `push` |
| 2 | Envelope body | `envelope-body-open.webp` at (75,812,792,646+58*push) | S (rect + baked alpha) | always (bottom stretched during push) |
| 3 | Inner mouth | `inner-mouth.webp` at (75,812,783,350), clipped by `MOUTH_CLIP` | S asset, S clip | always |
| 4 | Open flap (back) | `flap-back.webp` through `flapOutline`/affine, drop shadow ellipse | D | only when `flap>=.52` |
| 5 | **Card** | `invitation-card-rect.webp`, shadow pass (+2,+3) then artwork; transform from pose/frame/registration; clipped to y<=1417 | D transform, S alpha (V baked) | t>=1.92 |
| 6 | **Pocket** | `front-pocket.webp` at (75,850,792,608) clipped by the `_drawPocket` polygon | S texture, **D clip edge** | always |
| 7 | Closed flap (front) + top lip | `flap-front.webp` via `drawTriangle`; `top-lip.webp` | D | only when `flap<.52` |
| 8 | Attached seal | `dz-seal.webp` | D | while `_sealPose.attached` |
| 9 | Foreground plants | `foreground-plants.webp` | S | always |
| 10 | Detached seal | `dz-seal-coin.webp` | D | after release |

For t<0.78 layers 2-8 are first composited offscreen at `sample(0)` (`_buildSettleComposite`) and then drawn through the settle mesh; the seal is drawn separately on the settling plane (`_drawSealOnSettlingPlane`).

Ordering consequence: card is **behind** the pocket and **in front of** the open flap, body, and mouth. The visible V is the intersection of the card's baked alpha edge (layer 5) with the pocket's runtime clip edge (layer 6).

### 4.2 Static vs dynamic boundaries

- Static: body silhouette (quad04 + shadow), pocket silhouette (same quad04), mouth triangle and its quad clip, flap triangle alphas, card alpha V (baked), lip strip.
- Dynamic: pocket upper edge (polygon built per frame), open-flap silhouette (scaled/rounded/filleted outline), card position/rotation/scale/registration, card shadow, all transitions listed in 4.3.
- Baked-in-texture (neither): the pocket and body RGB contain the keyframe's own V crease lines and notch (section 2.1). The runtime clip edge and these baked lines are independent.

### 4.3 Pocket boundary definition (`_drawPocket`)

Three regimes, selected by time:

1. `t < 1.92` (closed/settle, flap closing): polygon from `_pocketLip` — a straight V (80,850) -> (466,1158) -> (852,850) at t=0.
2. `1.92 <= t < 7.15` (C7 early branch, **returns before the rest**): smoothstep (1.92..2.04) from the front-flap edge line to the `target` polyline (Ref07 V), then held constant to 7.15. Polygon is `target` x-vertices (plus 194 dense x samples while blending), closed by (900,1500) (60,1500).
3. `t >= 7.15`: `target` blended toward `REF08_POCKET_PROFILE` (inverse-projected Ref08 edge) by the push easing.

`target` (scene px): shoulders (80,850) (120,877) (140,888); left diagonal (160,906) ... (440,1146); apex samples (460,1157) (480,1156) (500,1155); right diagonal (540,1123) ... (780,902); end (852,850). The apex is a 3-point near-flat segment (x 460-500, y 1155-1157), **not a rounded notch**.

Structural observation (verified by reading the code): because the C7 branch returns for 1.92<=t<7.15, the Ref06 branch (`REF06_POCKET_PROFILE`, `directedMid`, `midExtractionProgress`, `ref07Blend` for t<7.15) is **unreachable**; `REF06_POCKET_PROFILE` and the 35 % mid profile are dead code except for the `pathX` vertex-set expression that tests `t>2.4&&t<7.15`. This matches the owner's Option A (V held until Ref07) recorded in `TASK_B1_C7_PROGRESS.md`; the known Ref06 flat card-bottom is therefore intentionally not reproduced.

### 4.4 Card / envelope intersection points (from code)

- Card rect 120..804 x 560..1158 (offset-dependent); body 75..867; mouth clip x 84..854. The card is narrower than the body on both sides, so card side edges never meet the envelope sides.
- Card lower edge (baked alpha, ref07 silhouette, `[CP1A]`): left shoulder crop y=317 (scene 877), right 326 (scene 886), diagonals ~40.6 deg / ~42.6 deg, flat apex y=596 (scene 1156) over scene x 451-498.
- Pocket clip edge at the end state: `target`, apex 1155-1157 at x 460-500.
- The two edges are produced by unrelated procedures (colour-threshold edge + median filter vs a hand-tuned polyline) and nothing in the engine forces them to coincide; CP1A measured them coinciding along the diagonals (90 % of the 8 px band visible at t=7.15) and diverging at the apex.
- Where the card is transparent (below its V), what shows is whatever lies behind: inner mouth (dark triangle), body, then pocket; the pocket covers it by clip placement, not by physical occlusion.

## 5. Reference mapping

Times: Ref01 t=0, Ref02 t=0.78, Ref03 t=1.90, Ref04 t=2.40, Ref05 t=2.72, Ref06 t=6.38, Ref07 t=7.15, Ref08 t=10.8 (engine constants and `TASK_B1_C7_PROGRESS.md`). `CONTINUATION.md` (2026-12-11 block) still pairs Ref05 with t=2.40; the C7 record and the engine's C1 comments ("Ref04 ... t=2.40", "Ref05 flat strip t~2.72") are newer and are used here. Reference size 941x1672. Observations are by eye from the connector's scaled rendering (scene = display x ~1.149): **not measured**.

| Ref | Envelope geometry it shows `[viewed]` | Useful for |
|---|---|---|
| **04** (t=2.40) | Flap fully open (rounded tip, straight sides); card a thin cream hairline at scene y~853 above a flat pocket lip; pocket V crease lines visible as texture; **rounded notch at the lower flap's top centre, scene ~(460, 1160-1175)** with shoulder rims either side; no card in the V. | The clean, card-free envelope: shape and depth of the pocket's own rounded notch, crease lines, side-wing tops. Source of the body/pocket textures. |
| **05** (t=2.72) | Card a flat strip, x~136-801, y~802-890, deckled top edge, bottom edge level along the flat pocket lip; envelope V still visible below the lip as texture; same notch as Ref04 below. | Flat-lip pocket state; card overlap with the open flap at the top; deckle edge. |
| **06** (t=6.38) | Card x~123-796, y~676-940, bottom edge nearly level; side wings of the envelope rise either side of the card (left wing x~80-125, right x~795-850 near y 700-830); flap tip hidden behind the card; pocket V/notch unchanged below. | Card/side-wing overlap and the flat-bottom intermediate state (engine intentionally holds the V instead, owner Option A). |
| **07** (t=7.15) | Card x~123-805, top ~563 (deckle); bottom is the V with **a rounded apex at scene ~(483, 1160-1163)** (CP1A measured ~1163 at x~470) and shoulders at ~880-890; card covers the flap except the tip peak above it (x~310-620, y~450-563) and the side wings; the pocket's own rounded notch coincides with the card apex. | **Primary** target for the V contour, rounded apex/notch, card-over-flap occlusion, side-wing overlap. |
| 08 (t=10.8) | Push-in; pocket edge via `REF08_POCKET_PROFILE`. | Out of CP1B1 scope (protected). |

For each of Ref04-07 the pixel-level questions listed in section 7 are open; CP1B2 should measure them on the actual reference pixels, not by eye.

## 6. Uncertainties requiring pixel-level investigation (CP1B2)

1. Exact dimensions, mode and alpha histograms of the committed bytes for body, pocket, inner-mouth, flap-front, flap-back, top-lip (all `[code]`/`[viewed]` here). Transparent-region bounding boxes and the silhouette edge rows.
2. Position and shape of the **notch baked in the body/pocket texture** (apex x/y, radius, lip highlight rows) — measured in asset space and scene space, for both assets (are they identical rows?).
3. Position/shape of the **notch in Ref04, Ref05, Ref06, Ref07** (envelope-only pixels, not the card), to see whether the pocket's own notch moves between keyframes or is constant.
4. Offset between (a) pocket clip apex (1155-1157), (b) pocket texture notch, (c) card baked apex (flat at 1156), (d) Ref07 card apex (~1163).
5. Whether the baked crease lines in the pocket texture agree with the runtime clip diagonals in Ref07 geometry (parallel? offset? by how many px).
6. Side-wing tops (left x~80-125, right x~795-850 near y 700-830): body/pocket alpha vs reference wing silhouette, and card overlap with them at t=6.38/7.15.
7. The tan/orange sliver at the `flap-back.webp` apex: pixel colours, rows, and whether it is visible in any rendered frame (t=2.12-7.15).
8. Whether the `flap-front` lower-left zero-alpha polygon intersects the triangle at all.
9. Right-edge and bottom-edge silhouette of body/pocket vs Ref04/05/06/07 outer rim (quad04 right edge was taken from ref02, left from ref04 per the generator).
10. Contact shadow band under the body bottom edge: extent and whether it is needed after layer 9/plate changes.
11. Visibility of baked artefacts when the pocket clip is moved by 1-2 px (inner mouth, card transparent area, body) — the CP1A latent-black-bleed issue interacts here.
12. Reachability confirmation of the dead Ref06 pocket code by instrumented render (read from code only so far).

## 7. Potential geometry defects — HYPOTHESES (none verified)

| # | Hypothesis | Basis | How to test (CP1B2) |
|---|---|---|---|
| H1 | The pocket's visible V edge at the apex is a near-flat 3-point polyline (x 460-500, y 1155-1157) while the keyframes show a rounded notch reaching ~1160-1163; the pocket edge therefore does not follow the rounded notch. | `target` data vs Ref04/07 by eye; CP1A F2 (card side) | Fit the notch in Ref07 envelope pixels; compare with `target` and with the texture notch |
| H2 | The pocket/body textures contain their own rounded notch and crease highlights, at a position that differs from the runtime clip apex; this may leave a second line (baked lip) or a mismatch below/above the clip edge. | Asset viewed (notch at scene ~1160-1180) | Measure texture notch in asset space; render pocket with clip off |
| H3 | Card alpha V and pocket clip V can drift apart by 1-3 px along the diagonals, exposing either transparent card (dark mouth) or card artwork overlapping the pocket; the B1 gates only constrain each edge to its own tolerance (2 px). | Different generating procedures; CP1A band stats | Per-column offset between the two edges at t=7.15 and 6.38 |
| H4 | Flat apex of the card alpha (y=596) leaves a ~7 px gap against the rounded notch; closing it needs the card bitmap to extend below 598 rows or a notch-following alpha (CP1A options A-D). | CP1A F2 | Already measured on card side; pocket side open |
| H5 | `flap-back.webp` apex carries a tan/orange sliver (non-burgundy). It would show at the flap tip while the flap is open. | Viewed | Pixel read of top rows; render at t=2.4-7.15 |
| H6 | Dead Ref06 pocket code and unused constants hide a mismatch between Ref06's flat card-bottom and the held V; intentional (owner Option A) but undocumented in code. | Code reading | Instrumented render; nothing to fix unless owner re-opens it |
| H7 | Body/pocket silhouette (quad04: left from ref04, right/bottom from ref02) may differ from Ref05-07 outer rim by a few px on the right and bottom, producing a thin plate/shadow strip at the rim. | Generator comments ("04 sits ~15 px higher") | Rim distance maps vs Ref05-07 |
| H8 | Draw-order switch of the flap at flap>=.52 combined with the C7 pocket blend (1.92..2.04) may expose a sliver of card/mouth between flap edge and pocket for 1-2 frames. | C7 records (open point at t=2.00-2.10) | Out of CP1B scope unless B2 evidence ties it to geometry |

## 8. Recommended next task

**B2-CP1B2 — Envelope & V-Pocket Pixel Geometry Measurement.** Run in a session with a real clone and Chromium. Commit the analysis scripts together with their JSON outputs (the CP1A lesson). Measure items 1-12 of section 6 on committed bytes and reference pixels; no engine/asset/QA change.
