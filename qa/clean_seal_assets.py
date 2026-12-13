#!/usr/bin/env python3
"""Decontaminate burgundy velvet edge bleed from dz-seal.webp and dz-seal-coin.webp."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]


def clean_seal(path: Path) -> dict:
    im = np.asarray(Image.open(path).convert("RGBA")).copy()
    alpha = im[..., 3]
    rgb = im[..., :3].astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]

    # Identify burgundy-contaminated pixels near the exterior rim:
    # Gold wax has warm yellow/amber (g > 45, r/g < 2.2), whereas burgundy velvet has (r - g > 22) and g < 55.
    burgundy = ((r - g) > 20) & (g < 55)
    opaque = alpha >= 240
    # Distance from transparent exterior
    dist_from_trans = ndi.distance_transform_edt(alpha > 0)
    # Clean interior gold pixels: opaque, not burgundy, and at least 2.5 px inside the edge
    clean_gold = opaque & (~burgundy) & (dist_from_trans >= 2.5)
    if not clean_gold.any():
        clean_gold = opaque & (~burgundy)

    # Nearest clean gold pixel for every pixel
    _, indices = ndi.distance_transform_edt(~clean_gold, return_indices=True)
    nearest_rgb = rgb[indices[0], indices[1]]

    # 1. Replace ALL transparent/semi-transparent exterior pixels (dist < 2.5) that are burgundy or alpha == 0
    replace_mask = (alpha == 0) | ((dist_from_trans < 3.0) & burgundy) | ((alpha < 220) & (r - g > 14))
    rgb[replace_mask] = nearest_rgb[replace_mask]

    # 2. Trim faint alpha < 32 outer fringe so no sub-visible halo remains
    alpha_out = alpha.copy()
    alpha_out[alpha_out < 32] = 0

    out = np.dstack([np.clip(np.round(rgb), 0, 255).astype(np.uint8), alpha_out])
    Image.fromarray(out, "RGBA").save(path, "WEBP", lossless=True, method=6, exact=True)

    # Verify post-clean stats
    im2 = np.asarray(Image.open(path).convert("RGBA"))
    a2 = im2[..., 3]
    r2, g2 = im2[..., 0].astype(np.int16), im2[..., 1].astype(np.int16)
    red2 = (r2 - g2 > 20) & (r2 > 35)
    return {
        "file": path.name,
        "replaced_px": int(replace_mask.sum()),
        "semi_red_dom_after": int(((a2 > 0) & (a2 < 255) & red2).sum()),
        "trans_red_dom_after": int(((a2 == 0) & red2).sum()),
    }


def main() -> None:
    results = [clean_seal(ROOT / "assets" / n) for n in ("dz-seal.webp", "dz-seal-coin.webp")]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
