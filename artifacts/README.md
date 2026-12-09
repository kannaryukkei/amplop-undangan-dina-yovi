# R5 media payloads

The compressed media archives are represented as ordered base64 transfer parts under `payload/` so they can be stored reliably in this experiment repository.

Run `python setup_workspace.py` from the repository root. The setup script joins each part set, decodes and integrity-checks the resulting ZIP, then extracts the active assets, references, motion reference and QA evidence into their expected directories.

Do not edit the `.b64` part files manually. Rebuild them only when replacing a media archive.
