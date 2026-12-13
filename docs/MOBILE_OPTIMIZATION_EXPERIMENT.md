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
