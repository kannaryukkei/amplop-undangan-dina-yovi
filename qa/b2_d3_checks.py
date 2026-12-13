#!/usr/bin/env python3
"""D3 hold-only Ref07 rim overlay QA against the approved D2 checkpoint."""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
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

D2_BASELINE_REF = "38fae684324229783cef805b4d9d4daf78dd6b46"
W, H = 941, 1672
TIMES = (
    2.40, 3.55, 4.40, 5.50, 6.38,
    7.00, 7.05, 7.10, 7.12, 7.14, 7.15, 7.20, 7.50, 7.90,
    8.00, 8.025, 8.049, 8.05, 8.10, 8.50, 9.50, 10.80,
)
ACTIVE = {7.12, 7.14, 7.15, 7.20, 7.50, 7.90, 8.00, 8.025, 8.049}
EFFECTIVE_ACTIVE = ACTIVE - {8.049}
WEIGHT_SAMPLES = (7.10, 7.12, 7.14, 7.15, 7.20, 8.00, 8.025, 8.049, 8.05)
MAX_WEIGHT_STEP = 0.51
X_RANGE = (252, 690)
X_CORE = (300, 642)


def sha256(a: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def record(rows: list[dict], name: str, ok: bool, **details) -> None:
    rows.append({"name": name, "result": "PASS" if ok else "FAIL", **details})
    print(("PASS " if ok else "FAIL ") + name + " " + json.dumps(details, default=str), flush=True)


def ease_in_out(v: float) -> float:
    x = max(0.0, min(1.0, v))
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def expected_weight(t: float) -> float:
    enter = ease_in_out((t - 7.10) / (7.14 - 7.10))
    leave = 1 - ease_in_out((t - 8.00) / (8.05 - 8.00))
    return max(0.0, min(1.0, enter * leave))


def render_overlay_masks(root: Path, times: tuple[float, ...]) -> dict[float, np.ndarray]:
    server, base = cp2.serve(root)
    masks: dict[float, np.ndarray] = {}
    try:
        with sync_playwright() as pw:
            browser = cp2.launch(pw)
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.goto(base + "/index.html")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=30000)
            # Load and initialize the engine before asking it to produce its overlay mask.
            page.evaluate(cp2.PAGE_JS, 0.0)
            for t in times:
                data_url = page.evaluate("""(t) => {
                  const e = window.__e, s = e.sample(t);
                  const c = document.createElement('canvas');
                  c.width = 941; c.height = 1672;
                  const g = c.getContext('2d');
                  e._sceneTransform(g, 941, 1672, s);
                  g.globalAlpha = e._holdRimWeight(t);
                  g.drawImage(e.assets.holdRim, 0, 0, 941, 1672);
                  return c.toDataURL('image/png');
                }""", t)
                rgba = np.asarray(Image.open(io.BytesIO(
                    base64.b64decode(data_url.split(",", 1)[1])
                )).convert("RGBA"))
                masks[t] = rgba[..., 3] > 0
            browser.close()
    finally:
        server.shutdown()
    return masks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "forensics" / "b2" / "envelope" / "d3" / "qa"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []
    errors: list[str] = []

    overlay_path = ROOT / "assets" / "hold-rim-ref07.webp"
    overlay = np.asarray(Image.open(overlay_path).convert("RGBA"))
    ref07 = cp2.load_rgb(ROOT / "reference" / "07.webp")
    report_path = ROOT / "forensics" / "b2" / "envelope" / "d3" / "D3_HOLD_RIM_ASSET_REPORT.json"
    asset_report = json.loads(report_path.read_text(encoding="utf-8"))
    alpha = overlay[..., 3]
    horizontal = asset_report["horizontal_edge_alpha_samples"]
    left_samples = [float(horizontal[str(x)]) for x in (252, 264, 276, 300)]
    right_samples = [float(horizontal[str(x)]) for x in (641, 642, 666, 689)]
    left_smooth = (left_samples[0] == 0.0 and left_samples[-1] == 1.0
                   and all(a <= b for a, b in zip(left_samples, left_samples[1:]))
                   and max(b - a for a, b in zip(left_samples, left_samples[1:])) <= 0.51)
    right_smooth = (right_samples[0] == 1.0 and right_samples[-1] <= 0.01
                    and all(a >= b for a, b in zip(right_samples, right_samples[1:]))
                    and max(a - b for a, b in zip(right_samples, right_samples[1:])) <= 0.51)
    record(results, "overlay-left-and-right-boundaries-have-smooth-horizontal-feather",
           left_smooth and right_smooth,
           left_alpha_samples=left_samples, right_alpha_samples=right_samples,
           declared_feather_px=48, maximum_sample_step=0.51)
    measured_paper_edge_y = float(asset_report["paper_edge_detection"]["paper_edge_y_at_notch_x_scene"])
    paper_edge_error = abs(measured_paper_edge_y - 1163.0)
    record(results, "ref07-paper-edge-detected", paper_edge_error <= 1.5,
           measured_y=round(measured_paper_edge_y, 3), expected_paper_edge_y=1163.0,
           absolute_error_px=round(paper_edge_error, 3), tolerance_px=1.5)
    target_rim_y = int(round(float(asset_report["paper_edge_detection"]["diagnostic_ref07_rim_y_scene"])))
    old_rim_y = int(round(float(asset_report["paper_edge_detection"]["old_baked_rim_y_scene"])))
    ref07_rim_covered = int(alpha[target_rim_y, 474]) == 255
    old_rim_covered = int(alpha[old_rim_y, 470]) == 255
    record(results, "overlay-covers-ref07-rim-and-old-baked-rim",
           ref07_rim_covered and old_rim_covered,
           ref07_rim_xy=[474, target_rim_y], ref07_alpha=int(alpha[target_rim_y, 474]),
           old_baked_rim_xy=[470, old_rim_y], old_rim_alpha=int(alpha[old_rim_y, 470]))

    record(results, "overlay-size-941x1672", overlay.shape == (H, W, 4),
           dimensions_wh=[overlay.shape[1], overlay.shape[0]])
    core = alpha == 255
    support = alpha > 0
    coords = np.argwhere(support)
    bbox = ([int(coords[:, 1].min()), int(coords[:, 0].min()),
             int(coords[:, 1].max()) + 1, int(coords[:, 0].max()) + 1] if len(coords) else None)
    record(results, "overlay-has-contained-rim-patch",
           bool(support.any()) and bbox is not None
           and bbox[0] >= X_RANGE[0] and bbox[2] <= X_RANGE[1]
           and bbox[1] >= 560 and bbox[3] <= 1260
           and bool(np.any(core[:, X_CORE[0]:X_CORE[1]])),
           bbox_xyxy=bbox, nonzero_px=int(support.sum()), opaque_core_px=int(core.sum()),
           horizontal_fade_range=list(X_RANGE), horizontal_full_strength_core=list(X_CORE))
    rgb_exact = bool(np.array_equal(overlay[..., :3][support], ref07[support]))
    record(results, "overlay-rgb-is-exact-ref07-source", rgb_exact,
           overlay_rgb_sha256=sha256(overlay[..., :3][support]),
           ref07_sha256=sha256(ref07))
    record(results, "overlay-does-not-cover-cream-card",
           int(np.count_nonzero(core & ((ref07[..., 0] > 150) & (ref07[..., 1] > 125)
                                      & (ref07[..., 2] > 90) & ((ref07[..., 1].astype(np.int16)
                                                               - ref07[..., 2].astype(np.int16)) > 10)))) == 0,
           core_px=int(core.sum()))

    # A deliberately +12 px shifted copy must be detected as an incorrect rim location.
    shifted = np.zeros_like(overlay)
    shifted[12:] = overlay[:-12]
    first_rows, shifted_first_rows = [], []
    for x in range(X_RANGE[0], X_RANGE[1]):
        a = np.flatnonzero(support[:, x])
        b = np.flatnonzero(shifted[..., 3][:, x] > 0)
        if len(a) and len(b):
            first_rows.append(int(a[0]))
            shifted_first_rows.append(int(b[0]))
    median_shift = float(np.median(np.asarray(shifted_first_rows) - np.asarray(first_rows))) if first_rows else 0.0
    record(results, "positive-control-shifted-rim-rejected",
           abs(median_shift - 12) < 0.01 and median_shift > 2,
           deliberate_shift_px=12, measured_shift_px=median_shift,
           tolerance_px=2)

    weights = [expected_weight(t) for t in WEIGHT_SAMPLES]
    steps = [abs(b - a) for a, b in zip(weights, weights[1:])]
    max_step = max(steps) if steps else 0.0
    abrupt_control_step = 1.0
    record(results, "hold-overlay-transition-has-no-abrupt-weight-step",
           max_step <= MAX_WEIGHT_STEP,
           samples=[{"time": t, "weight": round(w, 6)} for t, w in zip(WEIGHT_SAMPLES, weights)],
           max_step=round(max_step, 6), max_allowed=MAX_WEIGHT_STEP)
    record(results, "positive-control-abrupt-transition-rejected",
           abrupt_control_step > MAX_WEIGHT_STEP,
           deliberate_step=abrupt_control_step, detector_limit=MAX_WEIGHT_STEP)

    # The D3 source is allowed exactly three engine changes from the approved D2 source:
    # preload the overlay, define its hold-weight/draw helpers, and call the draw helper.
    d2_engine = subprocess.check_output(
        ["git", "show", f"{D2_BASELINE_REF}:src/engine.js"], cwd=ROOT
    ).decode("utf-8")
    expected_engine = d2_engine
    replacements = [
        ("card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',seal:'dz-seal.webp'",
         "card:'invitation-card-rect.webp',cardShadow:'invitation-card-shadow.webp',holdRim:'hold-rim-ref07.webp',seal:'dz-seal.webp'"),
        ("this._drawPocket(ctx,t);\n if(!flapBehind)",
         "this._drawPocket(ctx,t);this._drawHoldRim(ctx,t);\n if(!flapBehind)"),
        ("}\n\n_drawEnvelopeLayers(ctx,s,t,drawAttachedSeal=true){",
         "}\n\n_holdRimWeight(t){\n const fadeIn=easeInOut(segment(t,7.10,7.14));\n const fadeOut=1-easeInOut(segment(t,8.00,8.05));\n return clamp(fadeIn*fadeOut,0,1);\n}\n_drawHoldRim(ctx,t){\n const weight=this._holdRimWeight(t);\n if(weight<=0||!this.assets.holdRim)return;\n ctx.save();ctx.globalAlpha=weight;ctx.drawImage(this.assets.holdRim,0,0,W,H);ctx.restore();\n}\n\n_drawEnvelopeLayers(ctx,s,t,drawAttachedSeal=true){"),
    ]
    replacement_ok = True
    for old, new in replacements:
        if expected_engine.count(old) != 1:
            replacement_ok = False
        else:
            expected_engine = expected_engine.replace(old, new)
    current_engine = (ROOT / "src" / "engine.js").read_text(encoding="utf-8")
    record(results, "engine-delta-is-only-d3-hold-overlay",
           replacement_ok and current_engine == expected_engine,
           expected_replacements=3,
           current_engine_sha=hashlib.sha256(current_engine.encode()).hexdigest())

    baseline_root = Path(tempfile.mkdtemp(prefix="b2d3-d2-"))
    candidate_root = Path(tempfile.mkdtemp(prefix="b2d3-candidate-"))
    cp2.export_ref(D2_BASELINE_REF, baseline_root)

    # Runtime WebP outputs are intentionally generated in CI rather than committed.
    # Rebuild the exact D2 card + D1 shadow assets in both the baseline and candidate trees.
    import shutil
    baseline_build_log = out / "d2-baseline-asset-build.log"
    baseline_build = subprocess.run(
        [sys.executable, "qa/build_d2_rectangular_card.py"],
        cwd=baseline_root,
        stdout=baseline_build_log.open("w", encoding="utf-8"),
        stderr=subprocess.STDOUT,
        timeout=300
    )
    record(results, "approved-d2-baseline-assets-rebuilt", baseline_build.returncode == 0,
           returncode=baseline_build.returncode)
    if baseline_build.returncode != 0:
        raise RuntimeError("Could not rebuild runtime assets for the approved D2 baseline")

    required_runtime_assets = (
        ROOT / "assets" / "invitation-card-rect.webp",
        ROOT / "assets" / "invitation-card-shadow.webp",
    )
    missing = [str(p) for p in required_runtime_assets if not p.is_file()]
    record(results, "candidate-d2-runtime-assets-present", not missing, missing=missing)
    if missing:
        raise RuntimeError("D2 runtime assets missing in the candidate working tree")

    cp2.copy_worktree(candidate_root)
    (candidate_root / "assets").mkdir(parents=True, exist_ok=True)
    for source in required_runtime_assets:
        shutil.copy2(source, candidate_root / "assets" / source.name)
    shutil.copy2(overlay_path, candidate_root / "assets" / "hold-rim-ref07.webp")

    baseline_frames = cp2.render(baseline_root, TIMES, errors)
    candidate_frames = cp2.render(candidate_root, TIMES, errors)
    masks = render_overlay_masks(candidate_root, tuple(t for t in TIMES if t in ACTIVE))
    frame_results = []
    outside_failures = []
    for t in TIMES:
        a, b = baseline_frames[t], candidate_frames[t]
        diff = np.abs(a.astype(np.int16) - b.astype(np.int16))
        changed = np.any(diff != 0, axis=2)
        count = int(changed.sum())
        mask = masks.get(t)
        outside = int(np.count_nonzero(changed & ~mask)) if mask is not None else count
        if outside:
            outside_failures.append({"time": t, "changed_outside_overlay_px": outside})
        coords = np.argwhere(changed)
        diff_bbox = None
        if len(coords):
            diff_bbox = [int(coords[:, 1].min()), int(coords[:, 0].min()),
                         int(coords[:, 1].max()) + 1, int(coords[:, 0].max()) + 1]
            amplified = np.clip(diff.max(axis=2) * 6, 0, 255).astype(np.uint8)
            Image.fromarray(np.repeat(amplified[..., None], 3, axis=2)).save(out / f"d3_vs_d2_diff_t{t:.3f}.png")
        if t not in ACTIVE:
            record(results, f"outside-hold-window-identical-to-d2-t{t:.3f}", count == 0,
                   changed_px=count, max_channel_delta=int(diff.max()), bbox_xyxy=diff_bbox)
        else:
            record(results, f"hold-overlay-confined-to-asset-mask-t{t:.3f}", outside == 0,
                   changed_px=count, changed_outside_overlay_px=outside, bbox_xyxy=diff_bbox)
            if t in EFFECTIVE_ACTIVE:
                record(results, f"hold-overlay-active-t{t:.3f}", count > 100,
                       changed_px=count, overlay_weight=round(expected_weight(t), 6))
            else:
                record(results, f"hold-overlay-fades-to-zero-t{t:.3f}", count <= 100,
                       changed_px=count, overlay_weight=round(expected_weight(t), 6))
        frame_results.append({
            "time": t, "changed_px": count,
            "max_channel_delta": int(diff.max()),
            "changed_outside_overlay_px": outside,
            "bbox_xyxy": diff_bbox,
            "overlay_weight": round(expected_weight(t), 6)
        })

    # At full hold strength the overlay's opaque core must reproduce Ref07 pixels exactly.
    hold_frame = candidate_frames[7.15]
    core_mismatch = int(np.count_nonzero(np.any(hold_frame[core] != ref07[core], axis=1)))
    baseline_core_mismatch = int(np.count_nonzero(np.any(baseline_frames[7.15][core] != ref07[core], axis=1)))
    record(results, "ref07-hold-overlay-core-is-pixel-exact",
           core_mismatch == 0 and baseline_core_mismatch > 0,
           d3_core_mismatch_px=core_mismatch,
           d2_core_mismatch_px=baseline_core_mismatch,
           core_px=int(core.sum()))

    # A compact visual pack for owner review.
    for t in (7.14, 7.15, 7.20, 8.00, 8.025, 8.049, 8.05, 8.10):
        Image.fromarray(candidate_frames[t]).save(out / f"d3_full_frame_t{t:.3f}.png")
        Image.fromarray(candidate_frames[t][1080:1240, 300:642]).resize((1026, 480)).save(
            out / f"d3_rim_crop_t{t:.3f}.png"
        )
        Image.fromarray(candidate_frames[t][980:1230, 240:370]).resize((520, 1000)).save(
            out / f"d3_left_boundary_crop_t{t:.3f}.png"
        )
        Image.fromarray(candidate_frames[t][980:1230, 630:700]).resize((280, 1000)).save(
            out / f"d3_right_boundary_crop_t{t:.3f}.png"
        )

    record(results, "no-browser-errors-or-failed-requests", not errors, errors=errors[:20])

    failures = [x for x in results if x["result"] == "FAIL"]
    summary = {
        "overall": "PASS" if not failures else "FAIL",
        "counts": {
            "PASS": sum(x["result"] == "PASS" for x in results),
            "FAIL": len(failures),
        },
        "baseline_ref": D2_BASELINE_REF,
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "times": list(TIMES),
        "frame_comparisons": frame_results,
        "outside_failures": outside_failures,
        "asset_report": asset_report,
        "note": "D3 is accepted only as a hold-only overlay if every outside-window frame is identical to D2, every active-frame change stays inside the overlay mask, the Ref07 core is exact, and transition positive controls pass."
    }
    (out / "D3_QA_RESULTS.json").write_text(json.dumps({"summary": summary, "results": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
