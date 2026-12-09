"""Validate R5 binary inputs imported by Claude Task 0."""
from pathlib import Path
root=Path(__file__).resolve().parent
required=[
 "assets/scene-static.webp","assets/foreground-plants.webp","assets/envelope-body-open.webp",
 "assets/front-pocket.webp","assets/flap-front.webp","assets/flap-back.webp","assets/inner-mouth.webp",
 "assets/invitation-card-rect.webp","assets/dz-seal.webp",
 "reference/master.png",*[f"reference/{i:02d}.png" for i in range(1,9)],
 "reference/motion-inspiration.mp4","qa/R5-current-playback.mp4"
]
missing=[p for p in required if not (root/p).is_file()]
if missing:
 print("Binary inputs not imported. Complete Task 0 in CLAUDE_START_HERE.md using the attached R5 package, New Envelope Dina ZIP, motion reference, and latest R5 screen recording.")
 print("\n".join(" - "+p for p in missing))
 raise SystemExit(2)
print("R5 experiment inputs verified.")
