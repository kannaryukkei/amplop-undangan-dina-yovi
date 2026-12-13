# Mobile optimization experiment

## Scope and branch boundary

Experiment branch: `experiment/mobile-staged-loading-cache`  
Base: `audit/mobile-performance-baseline`  
Visual authority: the existing D1/B2 references and exact B2 QA gates.

This experiment changes only loading/cache lifecycle code in the isolated envelope lab. It does not change card/envelope geometry, motion curves, durations, textures, or the production invitation. Neither `main` nor `b2/cp2-rounded-apex` is a target for these commits.

## Implementation

### Staged asset loading

The engine loads the eight assets required for the initial closed-envelope composition first:
- Scene, open envelope body, inner mouth, front pocket and foreground plants.
- Front flap, attached seal, and top lip.

The three largest assets needed for the first frame (scene, envelope body and front pocket) load first at high priority. Once those are available, the five remaining first-frame assets (inner mouth, plants, front flap, attached seal and top lip) load at high priority while the five later-phase assets (back flap, card, D1 shadow mask, Ref07 hold rim and dropped-seal artwork) begin loading at low priority. The engine waits for the remaining first-frame assets, builds the initial settle composite, renders time zero, emits a `preview` state and yields two animation frames so the preview can actually paint. It then waits for the deferred group and builds the card registration cache. The open button remains disabled until all runtime assets and the required caches are ready.

The intended UX improvement is earlier visibility of the composed envelope while secondary animation assets continue loading. It does not claim that animation can safely start before all required assets are ready.

### Cache lifecycle

- The settle composite is released once the 0.78-second initial settle phase is complete. It is recreated on seek/replay if the early phase is revisited.
- Card registration canvases are released at the end of the 7.15-second full-reveal transition. They are recreated if an earlier extraction pose is revisited.
- Ref08 scene-blur and flap caches are prepared through `requestIdleCallback` after the engine becomes ready. Playback awaits them if the user taps before idle preparation completes.
- Late-phase caches are released after the final frame. Replay prepares them again before playback starts.
- The engine's animation timestamps and geometry are unchanged.

## QA

The experiment workflow:
1. Rebuilds the generated D2 and D3 runtime assets.
2. Runs the existing B2 D2+D3 and retargeted B1 regression suite against the approved D1 baseline, with an exact pinned engine source hash for this optimization candidate.
3. Runs the mobile benchmark in standard and CPU/network-constrained Chromium mobile emulation.
4. Uploads full regression evidence, preview/final screenshots and structured performance results.

Acceptance requirements:
- Every existing full-composite pixel identity check remains unchanged and passes.
- D3 changes remain confined to the exact approved overlay mask and hold interval.
- No browser errors, failed requests, missing assets, or failed B1/D2 checks.
- The benchmark reports preview time, engine-ready time, engine frame intervals, render/tick cost, and Canvas backing-store estimates before/after playback.
- No claim of physical-device FPS is made from GitHub-hosted Linux Chromium.

A green result is a prototype QA result only. It does not authorize promotion into B2, `main`, or production. Actual Android-device validation remains required.

## Verified CI result — two-wave loading (2026-12-13)

- Workflow run [#14 / 49065542667](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49065542667) — **success**.
- Tested source SHA: `2322dcddb0d533cfb2a2dc684ace6c4008406918`.
- The workflow ran the full D2+D3 pixel regression and the retargeted B1 suite before running the performance benchmark.
- D2/D3 QA summary: `PASS_WITH_ACCEPTED_DEVIATION`; 34 PASS, 0 FAIL, 0 open owner decisions, 1 `ACCEPTED_DEVIATION` (OD-1).
- B1 retargeted regression: 88 PASS and the same 1 accepted OD-1 deviation.
- Composite frames outside D3's 7.10–8.05 s hold/fade interval remain pixel-identical to D1; changes inside that interval remain confined to the approved overlay alpha mask.
- Browser errors and failed requests: 0 in both performance scenarios.

### Measured results

Playwright Chromium mobile emulation, viewport 412×915 CSS px, DPR 2.625. The constrained profile uses 4× CPU throttling and a limited 4G connection. This is not a physical Android benchmark.

| Metric | Standard | Constrained |
|---|---:|---:|
| First canvas preview | 85.4 ms | 8,462.2 ms |
| Engine ready / open button enabled | 234.6 ms | 10,742.7 ms |
| Preview → ready | 115.3 ms | 2,174.4 ms |
| First contentful paint | 44 ms | 380 ms |
| Startup long tasks | 1 (max 100 ms) | 2 (max 131 ms) |
| Engine frame intervals captured | 197 | 43 |
| Median engine frame interval | 50.1 ms | 283.3 ms |
| p95 engine frame interval | 66.8 ms | 333.4 ms |
| Average observed FPS | 18.21 | 3.92 |
| p95 `render()` work | 4.71 ms | 23.38 ms |
| Estimated Canvas backing stores at ready | 24.02 MiB | 24.02 MiB |
| Estimated Canvas backing stores after playback | 5.75 MiB | 5.75 MiB |

The constrained scenario has only 43 frame intervals and is marked `LOW_SAMPLE_COUNT`; its FPS and timing percentiles are directional only. Standard and constrained FPS are not better than the prior baseline run, so this experiment does **not** claim an animation-smoothness improvement from CI data.

### Comparison with the original B2 baseline

Reference baseline: mobile audit [run #3 / 49061454968](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49061454968).

- Constrained first canvas preview moved from about 10.82 s to 8.46 s (about 2.36 s earlier).
- Constrained engine-ready time moved from about 10.93 s to 10.74 s (about 0.18 s earlier). Treat that small difference as directional, not a statistically established gain.
- Retained Canvas backing-store estimate after playback moved from 24.02 MiB to 5.75 MiB (about 76% lower).
- The total runtime asset transfer remains about 1.96 MB; all 13 assets still load before the open button is enabled.
- Frame-rate measurements did not improve reliably and must be rechecked on real Android devices.

### Scene encoding exploration

The report-only experiment measured `scene-static.webp` (729,644 bytes):
- Lossless WebP re-encoding saved 0% and was pixel-identical.
- Lossy quality 98 saved about 78.5% bytes, but changed about 62.65% of image pixels (maximum channel delta 16).
- Lower quality levels saved more bytes but increased changed-pixel counts and maximum error.

No candidate replaces the existing source asset. The current strict frame identity gates make lossy replacement ineligible without an explicit visual review and a separately approved baseline update.

### Current disposition

The two-wave staged-loading and phase-based cache-release implementation is **CI-verified as an isolated experiment**. It improves how early the first composition appears under a constrained network and materially reduces retained Canvas backing stores after the animation. It does not establish a device-level FPS improvement.

Keep the implementation on `experiment/mobile-staged-loading-cache`. Do not promote it into `b2/cp2-rounded-apex`, `main`, or production yet. The remaining release validation is a real-device Android check of startup, memory, first preview, playback stability, replay and the final push-in.
