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

    # The D2 card sheet is rectangular, but its shadow must retain the original
    # D1 visible V silhouette: hidden backing is physically present yet occluded by
    # the pocket, so it must not cast a new visible shadow through the pocket seam.
    shadow_path = P.AS / "invitation-card-shadow.webp"
    Image.fromarray(d1, "RGBA").save(shadow_path, "WEBP", lossless=True, method=6, exact=True)
    shadow_reloaded = np.asarray(Image.open(shadow_path).convert("RGBA"))
    if not np.array_equal(shadow_reloaded, d1):
        raise RuntimeError("D2 shadow mask failed lossless D1 silhouette round-trip")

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
    original_visible_alpha = d1[..., 3][visible_mask].copy()
    extension_px = 0
    tuck_columns = 0
    D2_TUCK_PX = 1

    # Preserve the entire D1 silhouette and all antialiased top/side/apex pixels.
    # Extend ONLY below each column's existing lower card edge so the physical sheet
    # has one straight bottom edge at local row 611. The foreground pocket must hide
    # this added backing in every normal composite frame.
    for x in range(684):
        paper_stop = int(last[x])
        old_visible_rows = np.flatnonzero(d1[:, x, 3] > 0)
        if not len(old_visible_rows):
            raise RuntimeError(f"D2: D1 card has no visible alpha in column {x}")
        old_visible_last = int(old_visible_rows[-1])
        available = 611 - old_visible_last
        tuck_px = D2_TUCK_PX if available >= (D2_TUCK_PX + 1) else 0
        if tuck_px:
            tuck_columns += 1
        alpha_start = old_visible_last + 1 + tuck_px
        if alpha_start < 612:
            # Preserve true Ref07 paper RGB between the old D1 edge and its last paper
            # row. Below the real paper, replicate that last paper pixel; never copy
            # pocket/background pixels into the hidden card backing.
            if alpha_start <= paper_stop:
                candidate[alpha_start:paper_stop + 1, x, :3] = crop[alpha_start:paper_stop + 1, x, :3]
                fill_from = paper_stop
            else:
                fill_from = paper_stop
            candidate[max(alpha_start, fill_from + 1):, x, :3] = crop[fill_from, x, :3]
            candidate[alpha_start:, x, 3] = 255
            extension_px += 612 - alpha_start
        elif int(d1[-1, x, 3]) != 255:
            raise RuntimeError(f"D2: existing bottom pixel is not opaque in column {x}")

    # The existing D1 card pixels (including their alpha fringe) must remain byte-identical.
    if not np.array_equal(candidate[..., :3][visible_mask], original_visible_rgb):
        raise AssertionError("D2 changed RGB in the pre-existing D1 visible-card region")
    if not np.array_equal(candidate[..., 3][visible_mask], original_visible_alpha):
        raise AssertionError("D2 changed alpha in the pre-existing D1 visible-card region")

    Image.fromarray(candidate, "RGBA").save(asset_path, "WEBP", lossless=True, method=6, exact=True)
    reloaded = np.asarray(Image.open(asset_path).convert("RGBA"))
    if reloaded.shape != (612, 684, 4) or not np.all(reloaded[-1, :, 3] == 255):
        raise AssertionError("Encoded D2 asset does not have a fully backed straight bottom edge across 684 columns")
    if not np.array_equal(reloaded[..., 3][visible_mask], original_visible_alpha):
        raise AssertionError("WebP encoding changed the original D1 alpha silhouette")

    Image.fromarray(reloaded, "RGBA").save(report_dir / "D2_CARD_PREVIEW.png")
    report = {
        "status": "BUILT",
        "source_reference": "reference/07.webp",
        "generator": "prepare_assets_b1.rebuild_card_from_ref07 + D2 opaque rectangular backing",
        "size_wh": [684, 612],
        "alpha_opaque_px": int(np.count_nonzero(reloaded[..., 3] == 255)),
        "alpha_nonopaque_px": int(np.count_nonzero(reloaded[..., 3] != 255)),
        "newly_backed_px": int(np.count_nonzero(~visible_mask)),
        "bottom_edge_opaque_columns": int(np.count_nonzero(reloaded[-1, :, 3] == 255)),
        "bottom_edge_is_straight": bool(np.all(reloaded[-1, :, 3] == 255)),
        "original_d1_alpha_preserved": bool(np.array_equal(reloaded[..., 3][visible_mask], original_visible_alpha)),
        "newly_filled_pixels": extension_px,
        "pocket_occlusion_tuck_px": D2_TUCK_PX,
        "columns_with_tuck": tuck_columns,
        "d1_visible_rgb_preserved": True,
        "shadow_mask_file": "assets/invitation-card-shadow.webp",
        "shadow_mask_matches_d1_rgba_exactly": bool(np.array_equal(shadow_reloaded, d1)),
        "shadow_mask_rgba_sha256": sha256(shadow_reloaded),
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
