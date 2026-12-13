# Mobile performance audit

## Scope

Measure the B2 envelope prototype in `b2/cp2-rounded-apex` without changing the animation engine, visual geometry, artwork, main branch, or production invitation.

The audit records runtime image weight, startup readiness, first canvas draw, main-thread long tasks, real-time engine frame intervals, `render()` duration, retained canvas backing-store estimates, Chromium JS heap, and browser errors.

## Reproduction

The workflow builds the generated D2 and D3 runtime images, then runs:

```bash
python -m pip install -r requirements-b1.txt
python -m playwright install --with-deps chromium
python qa/build_d2_rectangular_card.py
python qa/build_d3_hold_rim.py
python qa/mobile_performance_audit.py --out mobile-performance-output
```

It executes two browser-emulated scenarios at a 412×915 CSS-pixel viewport, touch mode, DPR 2.625:
1. Normal browser CPU and network.
2. 4× CPU throttling plus a constrained 4G profile (150 ms latency, 1.6 Mbps down, 750 Kbps up).

Frame intervals are sampled directly from the engine `_tick()` loop. `render()` duration is measured separately from total tick work.

## Latest measured baseline — 2026-12-13

Repository: `kannaryukkei/amplop-undangan-dina-yovi`  
Source branch: `b2/cp2-rounded-apex`  
Audit branch: `audit/mobile-performance-baseline`  
Tested audit commit: `637f552a9bcfcfa2b6c9ef05a32ac85e3653a0bb`  
GitHub Actions run: [#3 / 49061454968](https://github.com/kannaryukkei/amplop-undangan-dina-yovi/actions/runs/49061454968) — success.  
Browser errors and failed requests: 0 in both scenarios.

### Runtime assets

- 13 WebP images.
- Encoded asset total: 1,955,276 bytes (1,909.4 KiB).
- Resource transfer total: 1,959,176 bytes including request overhead.
- Largest assets:
  - `scene-static.webp`: 729,644 bytes (941×1672).
  - `invitation-card-rect.webp`: 303,676 bytes (684×612).
  - `invitation-card-shadow.webp`: 302,738 bytes (684×612).
  - `envelope-body-open.webp`: 231,666 bytes (792×646).
  - `front-pocket.webp`: 215,388 bytes (792×608).

### Scenario results

| Metric | Mobile standard | Mobile constrained |
|---|---:|---:|
| Engine ready | 183.2 ms | 10,926.2 ms |
| First canvas draw | 159.4 ms | 10,822.4 ms |
| First contentful paint | 52 ms | 376 ms |
| Work after last image response until ready | 113.8 ms | 406.0 ms |
| Startup long tasks | 1 (max 108 ms) | 2 (max 403 ms) |
| Engine frame intervals captured | 208 | 45 |
| Median engine frame interval | 50.0 ms | 266.7 ms |
| p95 engine frame interval | 66.7 ms | 316.6 ms |
| Average observed FPS | 19.23 | 4.13 |
| p95 `render()` work | 4.40 ms | 20.47 ms |
| p95 total engine tick work | 4.46 ms | 20.63 ms |
| Estimated retained canvas backing stores | 24.02 MiB | 24.02 MiB |
| Browser errors | 0 | 0 |

The constrained scenario is marked `LOW_SAMPLE_COUNT` (45 frame intervals). Its FPS and percentile estimates are directional, not a stable handset benchmark.

### Initial interpretation

1. **Asset gating dominates weak-network startup.** The page paints its initial stage quickly, but the interactive canvas is not ready until all 13 images have loaded. In the constrained scenario, the 1.91 MiB asset set takes readiness to about 10.9 seconds.
2. **The scene and two card-related images dominate image bytes.** The scene alone is about 730 KB. Card artwork and the separate D1 shadow image add about 606 KB together.
3. **Startup also includes nontrivial post-download work.** The measured gap between the last asset response and engine-ready state is about 114 ms normally and 406 ms under 4× CPU throttling. The engine builds artwork, flap, blur, and settle caches before marking itself ready.
4. **Canvas backing stores are material.** The retained surfaces have an estimated raw RGBA footprint of 24.02 MiB. This is a backing-store estimate, not a measurement of total browser/GPU memory.
5. **The constrained profile is far below smooth playback.** The measured render p95 rises to about 20.47 ms and the engine frame interval p95 to about 316.6 ms. The Linux headless runner may be software-rendered, so this is evidence of a stressed-path risk, not a claim about an actual phone.

### Optimization candidates (not implemented)

- Rework loading priority so the scene/initial frame can appear promptly while noncritical layers and expensive derived caches are prepared. Preserve an explicit loading state and do not start an incomplete animation.
- Test lower-byte variants for the large scene and card assets with image-difference and visual review gates.
- Evaluate whether the full RGBA shadow image can be represented more compactly as a mask, while preserving the exact D1 shadow silhouette and rendered output.
- Reduce or conditionally build offscreen canvases that are not needed until later timeline phases.
- Profile and cache expensive blur/shadow work; avoid changing geometry or animation timing.

Every optimization must run the existing B2/D2/D3 visual regression gates and receive a separate visual review. No B2 source, engine, geometry, source artwork, `main`, or production files were changed during this audit.

## Interpretation limits

This is a repeatable CI proxy, not a physical Android benchmark. GitHub-hosted Linux Chromium does not reproduce a handset GPU, thermal behaviour, browser implementation, or real radio conditions. Absolute FPS, load times, and backing-store estimates are therefore informational. Confirm conclusions on actual Android phones before making release claims.

No geometry or artwork change is justified by a slow metric alone.
