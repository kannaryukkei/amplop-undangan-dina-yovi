# Experiment Boundary

This repository is a clean, isolated laboratory for the Dina & Zulfan envelope-opening engine.

- All coding, assets, tests, branches, commits, pull requests and release artefacts for this phase belong here.
- The production invitation repository is strictly out of scope. Do not inspect, clone, branch, modify, or integrate with it.
- One-time media setup is handled by uploading `R5_REPOSITORY_MEDIA.zip` to this repository's root on `main`. A GitHub Action validates and extracts the runtime layers, master/keyframes, motion reference, current playback and QA evidence, commits the files and deletes the temporary ZIP.
- After that action passes, all Claude inputs are persistent in this repo; no further attachments are required.
- The deliverable is an independently improved and validated envelope engine, reproducible source/build, QA evidence, and future integration handoff.
- Integration into the production invitation requires separate explicit authorization after the envelope experience is approved.
