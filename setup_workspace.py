from pathlib import Path
import base64
import zipfile

root = Path(__file__).resolve().parent
payload = root / "artifacts" / "payload"
archives = ["R5-runtime-assets", "R5-reference-pack", "R5-qa-evidence"]

for stem in archives:
    parts = sorted(payload.glob(f"{stem}.part*.b64"))
    if not parts:
        raise SystemExit(f"Missing media payload parts for {stem}")
    encoded = "".join(p.read_text(encoding="ascii").strip() for p in parts)
    data = base64.b64decode(encoded, validate=True)
    archive = root / "artifacts" / f"{stem}.zip"
    archive.write_bytes(data)
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise SystemExit(f"Corrupt {stem} entry: {bad}")
        z.extractall(root)
    print(f"Decoded and extracted {stem}.zip ({len(data):,} bytes)")

print("R5 runtime assets, references, and QA evidence are ready.")
