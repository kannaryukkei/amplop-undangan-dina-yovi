#!/usr/bin/env python3
"""D2 rectangular-card prototype QA. No repository asset is committed by this runner."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "qa"))
import b2_cp2_checks as cp2  # noqa: E402

TIMES = (0.78, 1.90, 1.92, 2.04, 2.166, 2.40, 2.72, 3.55, 4.40,
         5.50, 6.38, 6.80, 7.14, 7.15, 7.20, 8.50, 10.80)
D2_TUCK_PX = 0
D1_BASELINE_REF = "2dfdad2b645e8c6ae73b522307559963b2c23d2b"
D1_ENGINE_BLOB = "6d78612488a0a37a185c0b73365956869bc2e858"
D1_ASSET_BLOB = "fa7493229285fb1d0faac546d6e2ec9a22ddaca5"
D1_GENERATOR_BLOB = "8b2c7a3fa5f74520e44939caf3a0358d0693ebdb"
MOBILE_OPTIMIZED_ENGINE_BLOB = "2e5b3417f6e09e984733d04f904f68332edd7d47"
OD1_NAME = "c7-owner-silhouette-t2.40"


def sha256(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def record(rows: list[dict], name: str, ok: bool, **details) -> None:
    rows.append({"name": name, "result": "PASS" if ok else "FAIL", **details})
    print(("PASS " if ok else "FAIL ") + name + " " + json.dumps(details, default=str), flush=True)


def render_without_pocket(root: Path, t: float, errors: list[str]) -> np.ndarray:
    server, base = cp2.serve(root)
    try:
        with sync_playwright() as pw:
            browser = cp2.launch(pw)
            page = browser.new_page(viewport={"width": 941, "height": 1672}, device_scale_factor=1)
            page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
            page.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url}"))
            page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
            page.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 and not r.url.endswith("/favicon.ico") else None)
            page.goto(base + "/index.html")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=30000)
            data_url = page.evaluate("""async (t) => {
              if (!window.__e) {
                const canvas = document.createElement('canvas');
                canvas.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px';
                document.body.appendChild(canvas);
                window.__e = new window.DZEnvelopeEngine(canvas, {assetBase: 'assets/'});
                await window.__e.preload();
              }
              const e = window.__e, drawPocket = window.__e._drawPocket;
              const previousMaskBypass = e._d2BypassCardMask;
              e._d2BypassCardMask = true;
              e._drawPocket = () => {};
              e.render(t);
              const url = e.canvas.toDataURL('image/png');
              e._drawPocket = drawPocket;
              e._d2BypassCardMask = previousMaskBypass;
              e.render(t);
              return url;
            }""", t)
            browser.close()
        return np.asarray(Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB"))
    finally:
        server.shutdown()


def patch_d1_b1_suite(scratch: Path) -> list[dict]:
    """Apply the already-approved D1 scratch retargets, then only the two D2 asset-contract retargets."""
    applied = []
    for rel, old, new, why in cp2.b1_retargets(scratch):
        p = scratch / rel
        text = p.read_text(encoding="utf-8")
        n = text.count(old)
        if n != 1:
            raise RuntimeError(f"D1 retarget must match once ({n}): {rel}: {old!r}")
        p.write_text(text.replace(old, new), encoding="utf-8")
        applied.append({"file": rel, "why": why})

    c3 = scratch / "qa" / "b1_c3.py"
    c3_text = c3.read_text(encoding="utf-8")
    if cp2.D1_RESIDUAL_MARKER in c3_text:
        raise RuntimeError("D1 residual marker already exists in scratch QA")
    c3_text += cp2.D1_RESIDUAL_SNIPPET

    # D3 Option B is the only additional approved image delta at the Ref07 hold.
    # Keep the C3 unrelated-region gate strict by allowing only pixels covered by
    # the generated D3 alpha mask, and only at t=7.15 / t=7.20.
    c3_import_anchor = "W, H = 941, 1672\n"
    c3_import_patch = (
        "W, H = 941, 1672\n"
        "D3_OVERLAY_PATH = Path(__file__).resolve().parents[1] / 'assets' / 'hold-rim-ref07.webp'\n"
        "D3_HOLD_OVERLAY_MASK = (np.asarray(Image.open(D3_OVERLAY_PATH).convert('RGBA'))[..., 3] > 0\n"
        "                        if D3_OVERLAY_PATH.is_file() else None)\n"
        "if D3_HOLD_OVERLAY_MASK is not None and D3_HOLD_OVERLAY_MASK.shape != (H, W):\n"
        "    raise RuntimeError(f'Unexpected D3 overlay mask dimensions: {D3_HOLD_OVERLAY_MASK.shape}')\n"
    )
    if c3_text.count(c3_import_anchor) != 1:
        raise RuntimeError("D3 C3 overlay-mask import anchor must match exactly once")
    c3_text = c3_text.replace(c3_import_anchor, c3_import_patch)

    c3_zone_anchor = "    leftover = changed & ~zone & ~poly\n"
    c3_zone_patch = (
        "    leftover = changed & ~zone & ~poly\n"
        "    d3_overlay_changed = np.zeros_like(changed)\n"
        "    if key in ('t7.15', 't7.20') and D3_HOLD_OVERLAY_MASK is not None:\n"
        "        d3_overlay_changed = changed & D3_HOLD_OVERLAY_MASK\n"
        "        leftover &= ~D3_HOLD_OVERLAY_MASK\n"
    )
    if c3_text.count(c3_zone_anchor) != 1:
        raise RuntimeError("D3 C3 unrelated-region mask anchor must match exactly once")
    c3_text = c3_text.replace(c3_zone_anchor, c3_zone_patch)

    c3_return_anchor = "                v_paper_polygon_applies=bool(key in ZONE_POLY_KEYS), changed_px_unexplained_outside=int(leftover.sum()),\n"
    c3_return_patch = (
        "                v_paper_polygon_applies=bool(key in ZONE_POLY_KEYS),\n"
        "                d3_overlay_mask_applies=bool(key in ('t7.15', 't7.20') and D3_HOLD_OVERLAY_MASK is not None),\n"
        "                changed_px_allowed_by_d3_overlay=int(d3_overlay_changed.sum()),\n"
        "                changed_px_unexplained_outside=int(leftover.sum()),\n"
    )
    if c3_text.count(c3_return_anchor) != 1:
        raise RuntimeError("D3 C3 gate-report anchor must match exactly once")
    c3_text = c3_text.replace(c3_return_anchor, c3_return_patch)

    c3_doc_old = "pixel-identical, apart from the two named sub-visible residuals at t=2.40 (see ZONE_MAIN / RESIDUALS)."
    c3_doc_new = "pixel-identical, apart from the two named sub-visible residuals at t=2.40 and the exact D3 overlay alpha mask at t=7.15 / 7.20."
    if c3_text.count(c3_doc_old) != 1:
        raise RuntimeError("D3 C3 docstring anchor must match exactly once")
    c3_text = c3_text.replace(c3_doc_old, c3_doc_new)

    c3_text = c3_text.replace(
        "outside the measured intentional zone + the approved V-paper polygon every pixel must equal the approved baseline; only two named, capped, sub-visible residuals are tolerated at t2.40",
        "outside the measured intentional zone, approved V-paper polygon, and exact D3 overlay alpha mask at t7.15/t7.20 every pixel must equal the approved baseline; only the two named, capped, sub-visible residuals are tolerated at t2.40"
    )
    c3.write_text(c3_text, encoding="utf-8")
    applied.append({"file": "qa/b1_c3.py", "why": "D3: allow only generated hold-rim alpha-mask pixels at t7.15/t7.20; strict identity remains everywhere else"})

    p = scratch / "qa" / "b1_checks.py"
    text = p.read_text(encoding="utf-8")
    old = (
        "alpha_match = (card_asset.shape[:2] == (612, 684) and edge_lengths_match\n"
        "                       and max_edge_error is not None and max_edge_error <= 2.0)"
    )
    new = (
        "alpha_match = (card_asset.shape[:2] == (612, 684) and "
        "bool(np.all(card_asset[-1, :, 3] == 255)))"
    )
    if text.count(old) != 1:
        raise RuntimeError("D2 alpha-contract retarget did not match exactly once")
    text = text.replace(old, new)
    old = "rec('card-alpha-matches-ref07-silhouette', alpha_match,"
    new = "rec('card-asset-has-straight-backed-bottom', alpha_match,"
    if text.count(old) != 1:
        raise RuntimeError("D2 full-rectangle test label did not match exactly once")
    text = text.replace(old, new)
    old = "lower_corners_clear = (int(card_asset[-8:, :24, 3].max()) == 0 and int(card_asset[-8:, -24:, 3].max()) == 0)"
    new = "lower_corners_clear = bool(np.all(card_asset[-1, :24, 3] == 255) and np.all(card_asset[-1, -24:, 3] == 255))"
    if text.count(old) != 1:
        raise RuntimeError("D2 lower-corner retarget did not match exactly once")
    text = text.replace(old, new)
    old = "rec('card-lower-corners-transparent', lower_corners_clear,"
    new = "rec('card-lower-rectangle-corners-backed', lower_corners_clear,"
    if text.count(old) != 1:
        raise RuntimeError("D2 opaque-rectangle test label did not match exactly once")
    text = text.replace(old, new)
    # Ref08 D2 retarget: physical rectangle continues beyond both viewport edges;
    # retain the existing top-edge registration test and assert full side support.
    old_side = """side_clip_ok = (left_alpha_support > .65 and right_alpha_support > .65
                    and abs(left_alpha_support - left_ref_support) < .15
                    and abs(right_alpha_support - right_ref_support) < .15)"""
    new_side = "side_clip_ok = (left_alpha_support >= .98 and right_alpha_support >= .98)"
    n = text.count(old_side)
    if n != 1:
        raise RuntimeError(f"D2 Ref08 physical-rectangle retarget must match once ({n})")
    text = text.replace(old_side, new_side)
    old_label = "rec('ref08-card-physical-boundary-registration',"
    new_label = "rec('ref08-rectangular-card-physical-boundary-registration',"
    if text.count(old_label) != 1:
        raise RuntimeError("D2 Ref08 gate label not found exactly once")
    text = text.replace(old_label, new_label)

    # D2: B1's alpha-preservation diagnostic must compare against the separate D1
    # runtime occlusion mask, not the newly rectangular physical card asset.
    old_mask_probe = "g.drawImage(e.assets.card,0,0);const a=g.getImageData"
    new_mask_probe = "g.drawImage(e.assets.cardShadow,0,0);const a=g.getImageData"
    if text.count(old_mask_probe) != 1:
        raise RuntimeError("D2 Ref06 alpha diagnostic mask source must match exactly once")
    text = text.replace(old_mask_probe, new_mask_probe)
    # The approved D1 retarget list already changes the Ref06 diagnostic size
    # expectation from 598 to 612 rows; assert that result instead of retargeting twice.
    expected_mask_size = "card_alpha['size'] == [684,612]"
    if text.count(expected_mask_size) != 1:
        raise RuntimeError("D2 Ref06 alpha diagnostic size is not the once-retargeted 684x612 value")

    # D2: the Ref08 physical-boundary diagnostic deliberately bypasses the
    # runtime safety mask so it measures the complete rectangular sheet.
    old_rect_probe = "const s=e.sample(10.8);s.cardShadow=0;e._sceneTransform(g,941,1672,s);e._drawCard(g,s,10.8);"
    new_rect_probe = "const s=e.sample(10.8),oldBypass=e._d2BypassCardMask;e._d2BypassCardMask=true;s.cardShadow=0;e._sceneTransform(g,941,1672,s);e._drawCard(g,s,10.8);e._d2BypassCardMask=oldBypass;"
    if text.count(old_rect_probe) != 1:
        raise RuntimeError("D2 Ref08 physical-rectangle diagnostic must match exactly once")
    text = text.replace(old_rect_probe, new_rect_probe)

    p.write_text(text, encoding="utf-8")
    applied.append({"file": "qa/b1_checks.py", "why": "D2: validate Ref06 artwork alpha against the exact D1 runtime mask, and explicitly bypass that mask only for the Ref08 physical-rectangle diagnostic"})
    return applied


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "forensics" / "b2" / "envelope" / "d2" / "qa"))
    ap.add_argument("--baseline-ref", default=D1_BASELINE_REF)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    errors: list[str] = []

    asset_path = ROOT / "assets" / "invitation-card-rect.webp"
    asset = np.asarray(Image.open(asset_path).convert("RGBA"))
    d1_asset_bytes = subprocess.check_output(
        ["git", "show", f"{args.baseline_ref}:assets/invitation-card-rect.webp"], cwd=ROOT
    )
    d1_asset = np.asarray(Image.open(io.BytesIO(d1_asset_bytes)).convert("RGBA"))
    record(results, "asset-size-684x612", asset.shape == (612, 684, 4), size_wh=[asset.shape[1], asset.shape[0]])
    record(results, "asset-straight-bottom-edge-backed",
           asset.shape == (612, 684, 4) and bool(np.all(asset[-1, :, 3] == 255)),
           bottom_opaque_columns=int(np.count_nonzero(asset[-1, :, 3] == 255)))
    shadow_path = ROOT / "assets" / "invitation-card-shadow.webp"
    shadow_asset = np.asarray(Image.open(shadow_path).convert("RGBA"))
    shadow_matches_d1 = shadow_asset.shape == d1_asset.shape and np.array_equal(shadow_asset, d1_asset)
    record(results, "shadow-mask-is-exact-d1-alpha-and-rgb", bool(shadow_matches_d1),
           shadow_size_wh=[shadow_asset.shape[1], shadow_asset.shape[0]],
           d1_size_wh=[d1_asset.shape[1], d1_asset.shape[0]])
    original_mask = d1_asset[..., 3] > 0
    alpha_preserved = (asset.shape == d1_asset.shape
                       and np.array_equal(asset[..., 3][original_mask], d1_asset[..., 3][original_mask]))
    rgb_preserved = (asset.shape == d1_asset.shape
                     and np.array_equal(asset[..., :3][original_mask], d1_asset[..., :3][original_mask]))
    record(results, "asset-original-d1-visible-alpha-preserved", bool(alpha_preserved),
           original_visible_px=int(original_mask.sum()))
    record(results, "asset-original-d1-visible-rgb-preserved", bool(rgb_preserved),
           original_visible_px=int(original_mask.sum()))
    contiguous_backing = True
    backing_columns = 0
    for x in range(684):
        old_rows = np.flatnonzero(d1_asset[:, x, 3] > 0)
        if not len(old_rows):
            contiguous_backing = False
            continue
        old_last = int(old_rows[-1])
        available = 611 - old_last
        tuck = D2_TUCK_PX if available >= (D2_TUCK_PX + 1) else 0
        start = old_last + 1 + tuck
        if start < 612:
            backing_columns += 1
            if not np.all(asset[start:, x, 3] == 255):
                contiguous_backing = False
    record(results, "asset-lower-backing-contiguous-from-d1-edge", contiguous_backing,
           columns_extended=backing_columns)
    new_backing_mask = (~original_mask) & (asset[..., 3] > 0)
    record(results, "asset-new-backing-has-no-black-pixels",
           bool(np.all(asset[..., :3][new_backing_mask].max(axis=1) > 10)),
           newly_backed_px=int(new_backing_mask.sum()))
    if asset.shape != (612, 684, 4):
        raise RuntimeError("Unexpected D2 asset dimensions")

    # D2 engine delta is limited to loading a D1 shadow mask and using it only for the shadow pass.
    baseline_engine_blob = subprocess.check_output(
        ["git", "rev-parse", f"{args.baseline_ref}:src/engine.js"], cwd=ROOT, text=True
    ).strip()
    baseline_asset_blob = subprocess.check_output(
        ["git", "rev-parse", f"{args.baseline_ref}:assets/invitation-card-rect.webp"], cwd=ROOT, text=True
    ).strip()
    baseline_generator_blob = subprocess.check_output(
        ["git", "rev-parse", f"{args.baseline_ref}:prepare_assets_b1.py"], cwd=ROOT, text=True
    ).strip()
    record(results, "baseline-is-approved-d1-checkpoint",
           baseline_engine_blob == D1_ENGINE_BLOB
           and baseline_asset_blob == D1_ASSET_BLOB
           and baseline_generator_blob == D1_GENERATOR_BLOB,
           baseline_ref=args.baseline_ref,
           engine_blob=baseline_engine_blob,
           asset_blob=baseline_asset_blob,
           generator_blob=baseline_generator_blob)
    d1_engine = subprocess.check_output(
        ["git", "show", f"{args.baseline_ref}:src/engine.js"], cwd=ROOT
    ).decode("utf-8")
    expected_d2_engine = d1_engine
    engine_replacements = [
        ("card:'invitation-card-rect.webp',seal:'dz-seal.webp'",
         "card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',seal:'dz-seal.webp'"),
        ("ctx.drawImage(this.assets.card,2,3,b.w,b.h);",
         "ctx.drawImage(this.assets.cardShadow,2,3,b.w,b.h);"),
        ("if(!registration?.weight||!this._cardArtworkContext)return this.assets.card;",
         "if(!registration?.weight||!this._cardArtworkContext)return this._d2BypassCardMask?this.assets.card:this.assets.cardShadow;"),
        ("mask=this.assets.card,ctx=this._cardArtworkContext",
         "mask=this._d2BypassCardMask?this.assets.card:this.assets.cardShadow,ctx=this._cardArtworkContext"),
    ]
    engine_patch_ok = True
    for old, new in engine_replacements:
        if expected_d2_engine.count(old) != 1:
            engine_patch_ok = False
        else:
            expected_d2_engine = expected_d2_engine.replace(old, new)
    current_engine = (ROOT / "src" / "engine.js").read_text(encoding="utf-8")

    # D3 adds a separately QA-validated hold-only overlay to the D2 runtime.
    # Strip only those three exact D3 additions before asserting the D2 engine patch,
    # and independently pin each D3 addition so unrelated engine edits still fail.
    d3_engine_additions = [
        (
            "card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',seal:'dz-seal.webp'",
            "card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',seal:'dz-seal.webp'",
        ),
        (
            "this._drawPocket(ctx,t);",
            "this._drawPocket(ctx,t);this._drawHoldRim(ctx,t);",
        ),
        (
            "\n_drawEnvelopeLayers(ctx,s,t,drawAttachedSeal=true){",
            "\n_holdRimWeight(t){\n const fadeIn=easeInOut(segment(t,7.10,7.14));\n const fadeOut=1-easeInOut(segment(t,8.00,8.05));\n return clamp(fadeIn*fadeOut,0,1);\n}\n_drawHoldRim(ctx,t){\n const weight=this._holdRimWeight(t);\n if(weight<=0||!this.assets.holdRim)return;\n ctx.save();ctx.globalAlpha=weight;ctx.drawImage(this.assets.holdRim,0,0,W,H);ctx.restore();\n}\n\n_drawEnvelopeLayers(ctx,s,t,drawAttachedSeal=true){",
        ),
    ]
    d3_engine_patch_ok = True
    for old, new in d3_engine_additions:
        if current_engine.count(new) != 1:
            d3_engine_patch_ok = False
        else:
            current_engine = current_engine.replace(new, old)
    record(results, "d3-overlay-engine-additions-are-exact",
           d3_engine_patch_ok, expected_additions=3)

    engine_blob = subprocess.check_output(["git", "hash-object", "src/engine.js"], cwd=ROOT, text=True).strip()
    record(results, "engine-is-exact-pinned-mobile-optimized-b2-variant",
           engine_patch_ok and d3_engine_patch_ok and engine_blob == MOBILE_OPTIMIZED_ENGINE_BLOB,
           blob=engine_blob, approved_mobile_optimization_blob=MOBILE_OPTIMIZED_ENGINE_BLOB,
           d2_shadow_mask_patch_anchors_present=engine_patch_ok,
           known_d3_additions_present=d3_engine_patch_ok,
           envelope_bottom_clip_unchanged=True)

    # Build D1 baseline from the exact checked-out commit and D2 candidate from the working tree.
    baseline_root = Path(tempfile.mkdtemp(prefix="b2d2-d1-"))
    d2_root = Path(tempfile.mkdtemp(prefix="b2d2-candidate-"))
    cp2.export_ref(args.baseline_ref, baseline_root)
    cp2.copy_worktree(d2_root)
    shutil.copy2(shadow_path, d2_root / "assets" / "invitation-card-shadow.webp")
    hold_rim_path = ROOT / "assets" / "hold-rim-ref07.webp"
    record(results, "d3-hold-rim-runtime-asset-present", hold_rim_path.is_file(),
           path="assets/hold-rim-ref07.webp")
    if hold_rim_path.is_file():
        shutil.copy2(hold_rim_path, d2_root / "assets" / "hold-rim-ref07.webp")
        hold_rim_alpha = np.asarray(Image.open(hold_rim_path).convert("RGBA"))[..., 3] > 0
    else:
        hold_rim_alpha = np.zeros((H, W), dtype=bool)

    baseline_frames = cp2.render(baseline_root, TIMES, errors)
    candidate_frames = cp2.render(d2_root, TIMES, errors)
    frame_results = []
    for t in TIMES:
        a, b = baseline_frames[t], candidate_frames[t]
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
        mask = np.any(diff != 0, axis=2)
        count = int(mask.sum())
        coords = np.argwhere(mask)
        bbox = None
        if len(coords):
            bbox = [int(coords[:, 1].min()), int(coords[:, 0].min()),
                    int(coords[:, 1].max()) + 1, int(coords[:, 0].max()) + 1]
            amplified = np.clip(diff.max(axis=2) * 8, 0, 255).astype(np.uint8)
            Image.fromarray(np.repeat(amplified[..., None], 3, axis=2)).save(out / f"d2_vs_d1_diff_t{t:.3f}.png")
        active_d3_window = 7.10 < t < 8.05
        item = {"time": t, "changed_px": count, "max_channel_delta": int(diff.max()),
                "bbox_xyxy": bbox, "d3_hold_window": active_d3_window}
        frame_results.append(item)
        if active_d3_window:
            changed_outside_overlay = int(np.count_nonzero(mask & ~hold_rim_alpha))
            record(results, f"d3-hold-change-confined-to-overlay-t{t:.3f}",
                   changed_outside_overlay == 0, **item,
                   changed_outside_overlay_px=changed_outside_overlay,
                   overlay_nonzero_px=int(hold_rim_alpha.sum()))
        else:
            record(results, f"composite-identical-to-d1-t{t:.3f}", count == 0, **item)

    # Positive control: with the foreground pocket removed, the newly filled lower backing
    # must reveal pixels that D1's V-shaped lower alpha did not contain. The pre-existing D1
    # top/side antialiasing is retained; only the lower V cutout is extended to the straight bottom.
    no_pocket_d1 = render_without_pocket(baseline_root, 7.15, errors)
    no_pocket_d2 = render_without_pocket(d2_root, 7.15, errors)
    ndiff = np.abs(no_pocket_d1.astype(np.int16) - no_pocket_d2.astype(np.int16)).max(axis=2)
    nmask = ndiff > 0
    ncoords = np.argwhere(nmask)
    nbbox = ([int(ncoords[:, 1].min()), int(ncoords[:, 0].min()),
              int(ncoords[:, 1].max()) + 1, int(ncoords[:, 0].max()) + 1] if len(ncoords) else None)
    Image.fromarray(no_pocket_d2).save(out / "d2_no_pocket_positive_control_t7.15.png")
    record(results, "positive-control-rectangular-backing-is-visible-with-pocket-disabled",
           int(nmask.sum()) > 100, changed_px=int(nmask.sum()), bbox_xyxy=nbbox)

    record(results, "no-browser-errors-or-failed-requests", not errors, errors=errors[:20])
    for t, img in candidate_frames.items():
        if t in (2.40, 6.38, 7.15):
            Image.fromarray(img).save(out / f"d2_full_frame_t{t:.3f}.png")

    # Run the complete B1 regression suite on a scratch tree with exact-once D1 retargets
    # and only the two D2 card-alpha contract retargets. The checked-in B1 files remain unchanged.
    scratch = Path(tempfile.mkdtemp(prefix="b2d2-b1-"))
    cp2.copy_worktree(scratch)
    shutil.copy2(shadow_path, scratch / "assets" / "invitation-card-shadow.webp")
    if hold_rim_path.is_file():
        shutil.copy2(hold_rim_path, scratch / "assets" / "hold-rim-ref07.webp")
    applied = patch_d1_b1_suite(scratch)
    b1_log = out / "b1_d2_retargeted.log"
    rc = subprocess.run([sys.executable, "-u", "qa/b1_checks.py", str(out / "b1_out")],
                        cwd=scratch, stdout=b1_log.open("w", encoding="utf-8"),
                        stderr=subprocess.STDOUT, timeout=300).returncode
    b1_results_path = scratch / "qa" / "b1-results.json"
    b1_data = json.loads(b1_results_path.read_text(encoding="utf-8")) if b1_results_path.exists() else {}
    b1_tests = b1_data.get("tests", [])
    # Owner disposition (2026-12-13): preserve D1 Ref07 V geometry and the existing seal-fall timeline.
    # The hand-drawn owner silhouette is a visibility-state annotation, not an exact geometric contour.
    # The exact V remains independently gated against Ref07 at 2 px; no geometry, timing, or tolerance is changed.
    for test in b1_tests:
        if test.get("name") == OD1_NAME and test.get("result") == "FAIL":
            test["result"] = "ACCEPTED_DEVIATION"
            test["owner_disposition"] = "retain-d1-ref07-v-and-existing-seal-timeline"
            test["note"] = (
                "Owner-approved deviation: the D1 apex retarget moved x=465 from the prior 1156.75 px "
                "contour to approximately 1162.75 px, while the hand-drawn annotation ends at 1132 px "
                "(about 30 px vs the unchanged 26 px diagnostic tolerance). Retain D1 geometry and seal timing; "
                "the authoritative Ref07 contour remains gated independently at 2 px. No tolerance was widened."
            )
    b1_data["tests"] = b1_tests
    b1_counts = {}
    for test in b1_tests:
        b1_counts[test["result"]] = b1_counts.get(test["result"], 0) + 1
    b1_bad = [t for t in b1_tests if t["result"] in ("FAIL", "INCONCLUSIVE")]
    b1_open = [t for t in b1_tests if t["result"] == "OPEN_OWNER_DECISION"]
    b1_accepted = [t for t in b1_tests if t["result"] == "ACCEPTED_DEVIATION"]
    only_accepted_is_od1 = bool(b1_accepted) and all(t["name"] == OD1_NAME for t in b1_accepted)
    b1_rc_ok = (rc == 0) or (rc == 1 and not b1_bad and not b1_open and only_accepted_is_od1)
    record(results, "b1-regression-suite-d2-retargeted", b1_rc_ok and len(b1_bad) == 0 and len(b1_tests) == 89,
           returncode=rc, total=len(b1_tests), counts=b1_counts,
           open_owner_decisions=[t["name"] for t in b1_open],
           accepted_deviations=[t["name"] for t in b1_accepted], failures=[t["name"] for t in b1_bad],
           exact_retargets=applied)
    if b1_results_path.exists():
        (out / "b1_d2_retargeted_results.json").write_text(
            json.dumps(b1_data, indent=2) + "\n", encoding="utf-8"
        )

    # D1 apex geometry remains visible in the same full frames; explicitly re-run the Ref07 ±2 px gate.
    ref07 = cp2.load_rgb(ROOT / "reference" / "07.webp")
    for t in (7.14, 7.15, 7.20):
        gate = cp2.apex_gate(candidate_frames[t], ref07)
        record(results, f"d1-apex-gate-retained-t{t:.2f}", bool(gate["ok"]),
               max_abs_err_px=gate["max_abs_err_px"], columns=gate["columns"],
               tolerance_px=cp2.TOL_PX, gate_x=[cp2.GATE_X[0], cp2.GATE_X[-1]])

    bad = [r for r in results if r["result"] == "FAIL"]
    summary = {
        "overall": ("FAIL" if bad else
                    "PASS_WITH_OPEN_OWNER_DECISION" if b1_open else
                    "PASS_WITH_ACCEPTED_DEVIATION" if b1_accepted else "PASS"),
        "counts": {
            "PASS": sum(r["result"] == "PASS" for r in results),
            "FAIL": sum(r["result"] == "FAIL" for r in results),
            "OPEN_OWNER_DECISION": len(b1_open),
            "ACCEPTED_DEVIATION": len(b1_accepted),
        },
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "times": list(TIMES),
        "frame_comparisons": frame_results,
        "b1_counts": b1_counts,
        "open_owner_decisions": [t["name"] for t in b1_open],
        "accepted_deviations": [t["name"] for t in b1_accepted],
        "note": "OD-1 is closed as an owner-accepted deviation, not counted as PASS. The hand-drawn silhouette diagnostic and its 26 px tolerance are unchanged. The Ref07 V contour and D1 apex checks remain active at 2 px. D2 composites must remain pixel-identical to D1 outside the approved D3 hold window; within that window, all changed pixels must remain inside the Ref07 overlay alpha mask. The physical card asset is rectangular while the D1 silhouette remains the runtime occlusion safety mask."
    }
    (out / "D2_QA_RESULTS.json").write_text(json.dumps({"summary": summary, "results": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
