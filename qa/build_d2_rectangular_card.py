#!/usr/bin/env python3
"""Build the D2 full-rectangle card asset from Ref07 without running the full B1 generator."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import prepare_assets_b1 as P  # noqa: E402


def sha256(data: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(data).tobytes()).hexdigest()


def main() -> None:
    asset_path = P.AS / "invitation-card-rect.webp"
    report_dir = ROOT / "forensics" / "b2" / "envelope" / "d2"
    report_dir.mkdir(parents=True, exist_ok=True)

    # Recreate the known D1 asset first. Do not invoke P.main(): that rebuilds unrelated assets.
    k07 = P.load_rgb(P.REF / "07.webp")
    generator_report: dict = {}
    P.rebuild_card_from_ref07(k07, generator_report)
    d1 = np.asarray(Image.open(asset_path).convert("RGBA")).copy()
    if d1.shape != (612, 684, 4):
        raise RuntimeError(f"Expected D1 card asset 684x612 RGBA, got {d1.shape[1]}x{d1.shape[0]}")

    # Use the same approved Ref07 crop and the same cream-paper component detector as D1.
    crop = k07[560:560 + 612, 120:120 + 684].copy()
    r, g, b = (crop[..., i].astype(np.int16) for i in range(3))
    paper = (r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)
    closed = ndi.binary_closing(paper, structure=np.ones((3, 3), dtype=bool))
    labels, count = ndi.label(closed)
    if count == 0:
        raise RuntimeError("D2 could not detect the Ref07 invitation-card paper component")
    sizes = ndi.sum(closed, labels, range(1, count + 1))
    body = labels == (1 + int(np.argmax(sizes)))

    # Locate the last real-paper row in every column. A missing column is interpolated
    # from its neighbours, matching D1's handling of sparse contour columns.
    last = np.full(684, np.nan, dtype=np.float64)
    for x in range(684):
        ys = np.flatnonzero(body[:, x])
        if len(ys):
            last[x] = int(ys[-1])
    valid = np.isfinite(last)
    if int(valid.sum()) < int(684 * 0.98):
        raise RuntimeError(f"D2 paper edge incomplete: {int(valid.sum())}/684 valid columns")
    last = np.interp(np.arange(684), np.flatnonzero(valid), last[valid]).round().astype(int)

    candidate = d1.copy()
    visible_mask = d1[..., 3] > 0
    original_visible_rgb = d1[..., :3][visible_mask].copy()

    # Extend only hidden backing RGB. Retain every existing D1 pixel where it was visible.
    for x in range(684):
        y = int(last[x])
        old_visible_rows = np.flatnonzero(d1[:, x, 3] > 0)
        stop = max(y, int(old_visible_rows[-1]) if len(old_visible_rows) else y)
        if stop + 1 < 612:
            candidate[stop + 1:, x, :3] = candidate[stop, x, :3]

    # Physical stationery is a complete rectangle. Its lower extension must be occluded
    # by the existing front-pocket path; the render QA compares the complete composite to D1.
    candidate[..., 3] = 255
    if not np.array_equal(candidate[..., :3][visible_mask], original_visible_rgb):
        raise AssertionError("D2 changed RGB in the pre-existing D1 visible-card region")

    Image.fromarray(candidate, "RGBA").save(asset_path, "WEBP", lossless=True, method=6, exact=True)
    reloaded = np.asarray(Image.open(asset_path).convert("RGBA"))
    if reloaded.shape != (612, 684, 4) or not np.all(reloaded[..., 3] == 255):
        raise AssertionError("Encoded D2 asset is not a fully opaque 684x612 rectangle")

    Image.fromarray(reloaded, "RGBA").save(report_dir / "D2_CARD_PREVIEW.png")
    report = {
        "status": "BUILT",
        "source_reference": "reference/07.webp",
        "generator": "prepare_assets_b1.rebuild_card_from_ref07 + D2 opaque rectangular backing",
        "size_wh": [684, 612],
        "alpha_opaque_px": int(np.count_nonzero(reloaded[..., 3] == 255)),
        "alpha_nonopaque_px": int(np.count_nonzero(reloaded[..., 3] != 255)),
        "newly_backed_px": int(np.count_nonzero(~visible_mask)),
        "d1_visible_rgb_preserved": True,
        "d1_visible_rgb_sha256": sha256(original_visible_rgb),
        "d2_rgb_sha256": sha256(reloaded[..., :3]),
        "d2_rgba_sha256": sha256(reloaded),
        "paper_edge_valid_columns": int(valid.sum()),
        "paper_last_row_min_max": [int(last.min()), int(last.max())],
        "black_rgb_px_in_new_backing": int(np.count_nonzero(
            (reloaded[..., :3].max(axis=2) <= 10) & ~visible_mask
        )),
        "generator_report": generator_report,
        "note": "The D2 lower backing is intentionally hidden by the unchanged foreground pocket. Composite identity is a required separate QA gate."
    }
    (report_dir / "D2_ASSET_REPORT.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
