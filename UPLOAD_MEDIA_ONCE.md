# One-time R5 media import

The source and Claude handover are already in this repository. The remaining media is bundled in a single archive of approximately 2.2 MB.

## Do this once

1. Download `R5_REPOSITORY_MEDIA.zip` from the ChatGPT handover.
2. Open this repository on GitHub and make sure the selected branch is `main`.
3. Choose **Add file → Upload files**.
4. Upload `R5_REPOSITORY_MEDIA.zip` to the repository root (not inside a subfolder).
5. Commit the upload to `main`.

The GitHub Action **Import R5 media bundle** runs automatically. It validates the ZIP, extracts the active R5 runtime assets, approved master + eight keyframes, motion-reference video, current R5 playback and QA stills, writes a SHA-256 import manifest, commits the extracted files, and removes the temporary ZIP.

## Verify completion

Open **Actions → Import R5 media bundle** and confirm the run is green.

Then confirm the root contains:
- `assets/scene-static.webp` and the other eight active runtime layers;
- `reference/master.webp` and `reference/01.webp` through `08.webp`;
- `reference/motion-inspiration.mp4`;
- `qa/R5-current-playback.mp4`;
- `docs/IMPORT_MANIFEST.json`;
- `docs/MEDIA_IMPORT_VERIFICATION.json`.

Run `python setup_workspace.py` from a fresh clone. It must pass.

## After this one-time import

Claude needs only:
- repository URL: `https://github.com/kannaryukkei/amplop-undangan-dina-yovi`;
- `CLAUDE_START_HERE.md`.

Do not upload the large R5 ZIP, keyframe ZIP, or videos to Claude. No further attachments are needed once the action has completed successfully.

If the Action fails due to GitHub permissions, enable **Settings → Actions → General → Workflow permissions → Read and write permissions**, then rerun the failed workflow.
