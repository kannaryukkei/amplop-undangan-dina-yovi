"""Verify that the isolated R5 experiment repo is self-contained."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
REQUIRED=["assets/scene-static.webp","assets/envelope-body-open.webp","assets/front-pocket.webp",
"assets/inner-mouth.webp","assets/foreground-plants.webp","assets/flap-front.webp","assets/flap-back.webp",
"assets/invitation-card-rect.webp","assets/dz-seal.webp","reference/master.webp",
*[f"reference/{i:02d}.webp" for i in range(1,9)],"reference/motion-inspiration.mp4",
"qa/R5-current-playback.mp4","docs/IMPORT_MANIFEST.json","docs/MEDIA_IMPORT_VERIFICATION.json"]
missing=[p for p in REQUIRED if not (ROOT/p).is_file()]
if missing:
 print("R5 media import is incomplete. Upload R5_REPOSITORY_MEDIA.zip once to the repo root on main and wait for the 'Import R5 media bundle' Action.")
 print("\n".join(" - "+p for p in missing)); raise SystemExit(2)
manifest=json.loads((ROOT/"docs/IMPORT_MANIFEST.json").read_text(encoding="utf-8"))
verification=json.loads((ROOT/"docs/MEDIA_IMPORT_VERIFICATION.json").read_text(encoding="utf-8"))
print(f"R5 workspace verified: {len(REQUIRED)} required paths present; {len(manifest)} manifest entries; verification: {verification.get('status','unknown')}.")
