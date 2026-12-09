# One-time R5 media import

The source and Claude handover are already in this repository. The remaining media is bundled in `R5_REPOSITORY_MEDIA.zip` (approximately 2.2 MB).

1. Download the media bundle from the ChatGPT handover.
2. Open this repository on GitHub and select the `main` branch.
3. Select **Add file → Upload files**.
4. Upload `R5_REPOSITORY_MEDIA.zip` to the repository root (not inside a folder).
5. Commit the upload to `main`.

The GitHub Action **Import R5 media bundle** will validate and extract the nine runtime layers, master + eight keyframes, motion reference, current R5 playback and QA stills. It writes a SHA-256 import manifest, commits the extracted files to their permanent folders, and removes the temporary ZIP.

Verify the Action is green under **Actions**. Then run `python setup_workspace.py` from a fresh clone; it must pass.

After that, Claude needs only this repository URL and `CLAUDE_START_HERE.md`. No large attachments or manual import are needed for Claude.

If the Action cannot push its import commit, enable **Settings → Actions → General → Workflow permissions → Read and write permissions**, then rerun the workflow.
