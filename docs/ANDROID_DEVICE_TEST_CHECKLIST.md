# Physical Android Device Test Checklist (M5)

Playwright Chromium mobile emulation (`412×915`, DPR `2.625`, 4× CPU throttling, Slow 4G) is a repeatable CI/desktop proxy, **not** a substitute for real Android GPU, thermal, and radio testing. Use this checklist on physical Android devices (mid-range and flagship Chrome for Android) before final release sign-off.

## Test Matrix
- **Devices:** 1× mid-range Android (e.g., Snapdragon 6xx/7xx, 4–6 GB RAM) + 1× high-DPR Android flagship (DPR ≥ 2.625).
- **Networks:** Wi-Fi / 5G + throttled Slow 4G (or real 3G/weak cellular).
- **Modes:** Standard `?stagedScene=1` and baseline `index.html`.

## Checklist
1. **First Preview & Perceived Load:**
   - [ ] Closed envelope preview (`scene-preview-80.webp`) paints promptly with no blank/black flash.
   - [ ] `"Menyiapkan animasi undangan..."` / `"Sentuh untuk membuka"` state transitions are legible and never flicker.
   - [ ] Full-resolution `scene-static.webp` upgrade completes without visible pop or geometry shift.
2. **Open Button & Early Interaction:**
   - [ ] Tapping `"Buka Undangan"` immediately when enabled works reliably; tapping disabled button before `ready` does nothing and logs 0 errors.
   - [ ] If tapped while `deferred` assets are still downloading (`preparing` state), animation starts smoothly once assets arrive with zero missing-layer frames.
3. **Playback Continuity (0.00s – 10.80s):**
   - [ ] Initial settle (`0.00–0.78s`) has smooth motion with no triangle seam lines or plant ghosting.
   - [ ] Seal peel/fall (`1.90–2.40s`) and flap opening (`1.42–2.82s`) run smoothly without stutter.
   - [ ] Card extraction (`2.04–7.15s`) and Ref07 hold (`7.15–8.05s`) show no flicker or clipping.
   - [ ] Final push-in (`8.05–10.80s`) stays smooth without noticeable frame drops.
4. **Memory & Replay Lifecycle:**
   - [ ] Complete playback, tap `↻` (Replay), and verify replay starts cleanly from `0.00s` with all phase caches recreated and zero crashes.
   - [ ] Repeat replay 3× consecutively on mid-range device; verify no tab reload or OOM crash.
5. **Accessibility & Edge Cases:**
   - [ ] With Android "Remove animations" (`prefers-reduced-motion: reduce`) enabled, tapping Open jumps cleanly to the completed reveal.
   - [ ] Airplane mode / offline mid-load shows `"Aset undangan gagal dimuat"` cleanly without freezing the tab.
