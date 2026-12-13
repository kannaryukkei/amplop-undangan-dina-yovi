#!/usr/bin/env python3
"""Explore scene-static WebP encodings and low-resolution preview candidates.

Report-only: never replaces production assets or edits the runtime engine.
"""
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
preview_rows = []

def metrics(candidate: Image.Image) -> dict:
    candidate = candidate.convert("RGBA")
    if candidate.size != original.size:
        candidate = candidate.resize(original.size, Image.Resampling.LANCZOS)
    diff = ImageChops.difference(original, candidate)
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

# Test a separate, temporary low-resolution preview asset. The comparison
# upsamples it to the original scene dimensions to estimate visible blur.
for scale in (0.80, 0.70, 0.60, 0.50):
    width = max(1, round(original.width * scale))
    height = max(1, round(original.height * scale))
    reduced = original.resize((width, height), Image.Resampling.LANCZOS)
    name = f"preview-{int(scale * 100)}pct-q95"
    path = OUT / f"{name}.webp"
    reduced.save(path, format="WEBP", quality=95, method=6, exact=True)
    decoded = Image.open(path).convert("RGBA")
    preview_rows.append({
        "variant": name,
        "dimensions": [width, height],
        "bytes": path.stat().st_size,
        "saving_percent_vs_full_scene": round((1 - path.stat().st_size / source_bytes) * 100, 3),
        "estimated_transfer_ms_at_200_kib_s": round(path.stat().st_size / (200 * 1024) * 1000, 1),
        "display_scale_factor_to_original": round(1 / scale, 3),
        **metrics(decoded),
    })

report = {
    "source": str(SOURCE.relative_to(ROOT)),
    "source_bytes": source_bytes,
    "dimensions": list(original.size),
    "variants": rows,
    "low_resolution_preview_candidates": preview_rows,
    "policy": (
        "Exploration only. Preview candidates are separate files for a possible "
        "future staged-preview experiment; no production asset or engine is changed."
    ),
}
(OUT / "SCENE_STATIC_ENCODING_REPORT.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
lines = [
    "# scene-static.webp encoding exploration",
    "",
    f"Source: {source_bytes:,} bytes; {original.width}×{original.height}.",
    "",
    "## Full-resolution encoding candidates",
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
    "## Temporary low-resolution preview candidates",
    "",
    "| Variant | Dimensions | Bytes | Saving | Estimated transfer at 200 KiB/s | Upscale | Display MAE RGBA | Changed pixels |",
    "|---|---:|---:|---:|---:|---:|---|---:|",
]
for r in preview_rows:
    lines.append(
        f"| {r['variant']} | {r['dimensions'][0]}×{r['dimensions'][1]} | "
        f"{r['bytes']:,} | {r['saving_percent_vs_full_scene']}% | "
        f"{r['estimated_transfer_ms_at_200_kib_s']} ms | "
        f"{r['display_scale_factor_to_original']}× | {r['mae_rgba']} | "
        f"{r['changed_pixel_percent']}% |"
    )
lines += [
    "",
    "All preview candidates are report-only. No candidate replaces the production asset.",
]
(OUT / "SCENE_STATIC_ENCODING_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
