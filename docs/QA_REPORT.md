# R5 Baseline QA

Run `python build_standalone.py` then `python qa/run_baseline_checks.py`. The runner launches Chromium, captures a real Canvas playback using MediaRecorder (not a screenshot slideshow), tests engine invariants, checks reduced motion, and verifies five responsive viewport sizes.

Actual results are stored in `qa/baseline-results.json`; the baseline recording is `qa/R5-baseline-playback.mp4`. Re-run after every source change and do not rely on old results after modifying the engine.

Important invariants checked: rectangular 670×598 card; monotonic extraction from 1.92s to 6.38s; envelope-only initial settle with unchanged camera scale; reduced-motion completion; zero page errors; no document overflow at 320×640, 390×844, 430×932, 768×1365 and 1440×900.
