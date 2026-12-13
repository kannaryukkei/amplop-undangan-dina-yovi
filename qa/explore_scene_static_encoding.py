#!/usr/bin/env python3
"""Explore scene-static WebP encodings without replacing the production asset."""
# Triggered by the isolated mobile-optimization experiment workflow.
from __future__ import annotations
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "scene-static.webp"
OUT = ROOT / "mobile-optimization-output" / "scene-static-encoding"
OUT.mkdir(parents=True, exist_ok=True)
original = Image.open(SOURCE).convert("RGBA")
source_bytes = SOURCE.stat().st_size
rows = []

def metrics(candidate: Image.Image) -> dict:
    diff = ImageChops.difference(original, candidate.convert("RGBA"))
    stat = ImageStat.Stat(diff)
    extrema = diff.getextrema()
    changed = sum(1 for px in diff.getdata() if px != (0, 0, 0, 0))
    total = original.width * original.height
    return {
        "changed_pixels": changed,
        "changed_pixel_percent": round(changed / total * 100, 6),
        "mae_rgba": [round(v, 6) for v in stat.mean],
        "max_channel_delta": max(v[1] for v in extrema),
        "pixel_identical": changed == 0,
    }

def save_variant(name: str, **options) -> None:
    path = OUT / f"{name}.webp"
    original.save(path, format="WEBP", **options)
    decoded = Image.open(path).convert("RGBA")
    rows.append({
        "variant": name,
        "bytes": path.stat().st_size,
        "saving_percent": round((1 - path.stat().st_size / source_bytes) * 100, 3),
        **metrics(decoded),
    })

save_variant("lossless-method6", lossless=True, method=6, exact=True)
for quality in (98, 95, 92, 90, 88, 85):
    save_variant(f"lossy-q{quality}", quality=quality, method=6, exact=True)

report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "source_bytes": source_bytes,
    "dimensions": list(original.size),
    "variants": rows,
    "policy": "Exploration only. No production asset is replaced by this script.",
}
(OUT / "SCENE_STATIC_ENCODING_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
lines = [
    "# scene-static.webp encoding exploration",
    "",
    f"Source: {source_bytes:,} bytes; {original.width}×{original.height}.",
    "",
    "| Variant | Bytes | Saving | Changed pixels | MAE RGBA | Max delta | Pixel identical |",
    "|---|---:|---:|---:|---|---:|:---:|",
]
for r in rows:
    lines.append(
        f"| {r['variant']} | {r['bytes']:,} | {r['saving_percent']}% | "
        f"{r['changed_pixels']:,} ({r['changed_pixel_percent']}%) | "
        f"{r['mae_rgba']} | {r['max_channel_delta']} | {'yes' if r['pixel_identical'] else 'no'} |"
    )
lines += [
    "",
    "No candidate replaces the production asset. Lossless output is the only candidate eligible for an exact-visual trial.",
]
(OUT / "SCENE_STATIC_ENCODING_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

# Report-only experiment: preserve source asset and engine byte-for-byte.
