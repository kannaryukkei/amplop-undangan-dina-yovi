# Continuation State

- Repository: `kannaryukkei/amplop-undangan-dina-yovi`
- Baseline: R5 source and engineering documentation are seeded on `main`.
- Scope: isolated envelope experiment only. Production invitation project is strictly out of scope.
- One-time media setup: upload `R5_REPOSITORY_MEDIA.zip` to the repository root on `main`. The **Import R5 media bundle** GitHub Action validates, extracts and commits all runtime assets/references/current playback, then removes the temporary ZIP.
- After the Action passes, run `python setup_workspace.py`. Claude then needs only this repository URL and `CLAUDE_START_HERE.md`; no separate user attachments or manual import are required.
- After setup, improve R5 in small milestones and update this file after each checkpoint.
