#!/usr/bin/env python3
"""Validate and import the one-time R5 media bundle into the experiment repo."""
from pathlib import Path
import hashlib, json, shutil, tempfile, zipfile
ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT/"R5_REPOSITORY_MEDIA.zip"
REQUIRED=[
"assets/scene-static.webp","assets/envelope-body-open.webp","assets/front-pocket.webp",
"assets/inner-mouth.webp","assets/foreground-plants.webp","assets/flap-front.webp","assets/flap-back.webp",
"assets/invitation-card-rect.webp","assets/dz-seal.webp","reference/master.webp",
*[f"reference/{i:02d}.webp" for i in range(1,9)],
"reference/motion-inspiration.mp4","qa/R5-current-playback.mp4"]
def sha256(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
 return h.hexdigest()
def main():
 if not ARCHIVE.is_file(): raise SystemExit("Upload R5_REPOSITORY_MEDIA.zip to the repository root on main.")
 with tempfile.TemporaryDirectory(prefix="r5-media-") as td:
  tmp=Path(td)
  with zipfile.ZipFile(ARCHIVE) as z:
   bad=z.testzip()
   if bad: raise SystemExit(f"Corrupt ZIP member: {bad}")
   names=set(z.namelist()); expected=set(REQUIRED)|{"IMPORT_MANIFEST.json"}
   missing=sorted(expected-names)
   if missing: raise SystemExit("Incomplete bundle:\n"+"\n".join(missing))
   z.extractall(tmp)
  for folder in ("assets","reference","qa"):
   for src in (tmp/folder).rglob("*"):
    if src.is_file():
     dst=ROOT/folder/src.relative_to(tmp/folder)
     dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst)
  (ROOT/"docs").mkdir(exist_ok=True)
  shutil.copy2(tmp/"IMPORT_MANIFEST.json",ROOT/"docs/IMPORT_MANIFEST.json")
 missing=[p for p in REQUIRED if not (ROOT/p).is_file()]
 if missing: raise SystemExit("Import verification failed:\n"+"\n".join(missing))
 manifest=json.loads((ROOT/"docs/IMPORT_MANIFEST.json").read_text(encoding="utf-8"))
 report={"status":"PASS","bundle":"R5_REPOSITORY_MEDIA.zip","manifest_entries":len(manifest),
         "required_files_verified":len(REQUIRED),"sha256":{p:sha256(ROOT/p) for p in REQUIRED}}
 (ROOT/"docs/MEDIA_IMPORT_VERIFICATION.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
 ARCHIVE.unlink()
 print(json.dumps({"status":"PASS","manifest_entries":len(manifest),"required_files_verified":len(REQUIRED),"temporary_archive_removed":True},indent=2))
if __name__=="__main__": main()
