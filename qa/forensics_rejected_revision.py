#!/usr/bin/env python3
"""Strict diagnosis-only forensics for the rejected fix/owner-visual-acceptance revision."""
from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import socketserver
import subprocess
import tempfile
import threading
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa" / "evidence" / "rejected-revision-forensics"
W, H = 941, 1672


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory: Path):
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def to_rgb(data_url: str) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1]))).convert("RGB"))


def make_plot(series_list: list[tuple[str, list[float], list[float], tuple[int, int, int]]], title: str, width: int = 1100, height: int = 300) -> Image.Image:
    im = Image.new("RGB", (width, height), (20, 16, 13))
    d = ImageDraw.Draw(im)
    d.text((14, 8), title, fill=(244, 232, 212))
    pad_l, pad_r, pad_t, pad_b = 60, 20, 36, 36
    pw, ph = width - pad_l - pad_r, height - pad_t - pad_b
    d.rectangle([pad_l, pad_t, pad_l + pw, pad_t + ph], outline=(70, 58, 46))

    all_y = [y for _, _, ys, _ in series_list for y in ys]
    ymin, ymax = min(all_y), max(all_y)
    if abs(ymax - ymin) < 1e-6:
        ymax = ymin + 1.0
    # Zero line if within range
    if ymin < 0 < ymax:
        zy = pad_t + ph - int((0 - ymin) / (ymax - ymin) * ph)
        d.line([(pad_l, zy), (pad_l + pw, zy)], fill=(80, 70, 60), width=1)
    # Time grid every 1s
    for sec in range(11):
        gx = pad_l + int((sec / 10.8) * pw)
        d.line([(gx, pad_t), (gx, pad_t + ph)], fill=(38, 30, 24), width=1)
        d.text((gx - 6, pad_t + ph + 6), f"{sec}s", fill=(180, 165, 145))
    d.text((6, pad_t), f"{ymax:.1f}", fill=(180, 165, 145))
    d.text((6, pad_t + ph - 12), f"{ymin:.1f}", fill=(180, 165, 145))

    lx = 360
    for label, xs, ys, col in series_list:
        pts = [
            (pad_l + int((x / 10.8) * pw), pad_t + ph - int((y - ymin) / (ymax - ymin) * ph))
            for x, y in zip(xs, ys)
        ]
        if len(pts) > 1:
            d.line(pts, fill=col, width=2)
        d.text((lx, 8), f"■ {label}", fill=col)
        lx += 200
    return im


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    srv, base = serve(ROOT)
    # Also prepare RC (186e0d3) in temp dir for before/after comparison
    rc_dir = Path(tempfile.mkdtemp(prefix="rc-186e0d3-"))
    for sub in ("assets", "src"):
        subprocess.run(["git", "archive", "186e0d3", sub], cwd=ROOT, check=True, stdout=subprocess.PIPE)
    subprocess.run(f'git archive 186e0d3 | tar -x -C "{rc_dir}"', cwd=ROOT, shell=True, check=True)
    srv_rc, base_rc = serve(rc_dir)

    report = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
            page.evaluate("""async () => {
              const c = document.createElement('canvas');
              c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px;z-index:9999';
              document.body.appendChild(c);
              window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
              await window.__e.preload();
            }""")

            # ------------------------------------------------------------
            # FORENSIC A: Seal contamination isolation
            # ------------------------------------------------------------
            t_seal = [1.80, 1.90, 1.94, 1.98, 2.02, 2.06, 2.10, 2.166, 2.25, 2.40]
            seal_crops_normal, seal_crops_noseal, seal_crops_oncream = [], [], []
            seal_stats = []
            for t in t_seal:
                normal_url = page.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                noseal_url = page.evaluate("""(t) => {
                  const e = window.__e, orig = e._drawSeal;
                  e._drawSeal = () => {};
                  e.render(t);
                  const u = e.canvas.toDataURL('image/png');
                  e._drawSeal = orig;
                  return u;
                }""", t)
                oncream_url = page.evaluate("""(t) => {
                  const e = window.__e;
                  const c = document.createElement('canvas'); c.width = 941; c.height = 1672;
                  const g = c.getContext('2d');
                  g.fillStyle = '#e8d9c3'; g.fillRect(0, 0, 941, 1672);
                  e._drawSeal(g, t);
                  return c.toDataURL('image/png');
                }""", t)
                im_n = Image.fromarray(to_rgb(normal_url)).crop((370, 1050, 570, 1490))
                im_ns = Image.fromarray(to_rgb(noseal_url)).crop((370, 1050, 570, 1490))
                im_oc = Image.fromarray(to_rgb(oncream_url)).crop((370, 1050, 570, 1490))
                seal_crops_normal.append((t, im_n))
                seal_crops_noseal.append((t, im_ns))
                seal_crops_oncream.append((t, im_oc))

                # Measure red-dominant pixels in the isolated seal-on-cream render around the seal ring!
                oc_arr = np.asarray(im_oc, dtype=np.int16)
                # Background is (232, 217, 195). Any pixel with R-G > 25 is reddish!
                red_ring = ((oc_arr[..., 0] - oc_arr[..., 1]) > 25) & (oc_arr[..., 1] < 90)
                seal_stats.append({"t": t, "red_px_on_cream": int(red_ring.sum())})

            # Save 3-row seal isolation strip (Normal | No Seal | Seal Isolated on Cream)
            cw, ch = 200, 440
            strip_a = Image.new("RGB", (cw * len(t_seal), ch * 3 + 90), (18, 13, 10))
            da = ImageDraw.Draw(strip_a)
            da.text((10, 6), "ROW 1: Normal Render | ROW 2: Without _drawSeal | ROW 3: _drawSeal Isolated on Cream", fill=(244, 232, 212))
            for i, t in enumerate(t_seal):
                da.text((i * cw + 8, 28), f"t={t:.3f}s", fill=(220, 200, 170))
                strip_a.paste(seal_crops_normal[i][1], (i * cw, 50))
                strip_a.paste(seal_crops_noseal[i][1], (i * cw, 50 + ch + 15))
                strip_a.paste(seal_crops_oncream[i][1], (i * cw, 50 + (ch + 15) * 2))
            strip_a.resize((strip_a.width // 2, strip_a.height // 2), Image.Resampling.LANCZOS).save(OUT / "forensic_A_seal_isolation.png")

            # Also inspect dz-seal.webp & dz-seal-coin.webp outer ring pixel colors directly
            asset_ring = {}
            for name in ("dz-seal.webp", "dz-seal-coin.webp"):
                im = np.asarray(Image.open(ROOT / "assets" / name).convert("RGBA"))
                a = im[..., 3]
                r, g, b = im[..., 0].astype(np.int16), im[..., 1].astype(np.int16), im[..., 2].astype(np.int16)
                # Check pixels where R - G > 20 and G < 80 (dark reddish-brown)
                dark_red_opaque = ((a == 255) & ((r - g) > 20) & (g < 80))
                dark_red_semi = ((a > 0) & (a < 255) & ((r - g) > 20) & (g < 80))
                asset_ring[name] = {
                    "opaque_dark_red_px": int(dark_red_opaque.sum()),
                    "semi_dark_red_px": int(dark_red_semi.sum()),
                    "opaque_dark_red_mean_rgb": [round(float(im[..., i][dark_red_opaque].mean()), 1) for i in range(3)] if dark_red_opaque.any() else None,
                }
            report["forensic_A"] = {"seal_on_cream_red_px": seal_stats, "asset_dark_red_ring": asset_ring}

            # ------------------------------------------------------------
            # FORENSIC B & C: Full timeline sampling (0.00 to 10.80 at 0.05s)
            # ------------------------------------------------------------
            ts = [round(i * 0.05, 2) for i in range(217)]
            traj = page.evaluate("""(ts) => {
              const e = window.__e;
              return ts.map(t => {
                const s = e.sample(t);
                const cam = s.camScale;
                const cy = s.camY;
                // Screen-space card bounds (x=120..804, y=560+cardOffset)
                const cardTopScene = 560 + s.cardOffset;
                const cardPivotY = cardTopScene + 299;
                const cardTopAfterFraming = cardPivotY + (cardTopScene - cardPivotY) * s.cardScale * s.cardFraming.scaleY + s.cardFraming.dy;
                const cardTopScreen = 835 + (cardTopAfterFraming - 835) * cam + cy;
                const cardLeftAfterFraming = (120 + 335) + (120 - (120 + 335)) * s.cardScale * s.cardFraming.scaleX + s.cardFraming.dx;
                const cardRightAfterFraming = (120 + 335) + (804 - (120 + 335)) * s.cardScale * s.cardFraming.scaleX + s.cardFraming.dx;
                const cardLeftScreen = 465 + (cardLeftAfterFraming - 465) * cam;
                const cardRightScreen = 465 + (cardRightAfterFraming - 465) * cam;
                // Screen-space envelope left/right wall (x=80..852) and pocket top (y=850)
                const envLeftScreen = 465 + (80 - 465) * cam;
                const envRightScreen = 465 + (852 - 465) * cam;
                const envPocketTopScreen = 835 + (850 - 835) * cam + cy;
                return {
                  t,
                  settle: s.settle,
                  flapDeg: s.flapAngle * 180 / Math.PI,
                  cardOffset: s.cardOffset,
                  camScale: cam,
                  camY: cy,
                  cardFramingScaleX: s.cardFraming.scaleX,
                  cardFramingScaleY: s.cardFraming.scaleY,
                  cardFramingDy: s.cardFraming.dy,
                  cardTopScreen,
                  cardWidthScreen: cardRightScreen - cardLeftScreen,
                  envWidthScreen: envRightScreen - envLeftScreen,
                  envLeftScreen,
                  cardLeftScreen,
                  envPocketTopScreen,
                  push: s.push
                };
              });
            }""", ts)

            # Compute velocities (dt = 0.05)
            v_card_top = [0.0] + [(traj[i]["cardTopScreen"] - traj[i - 1]["cardTopScreen"]) / 0.05 for i in range(1, len(traj))]
            v_card_offset = [0.0] + [(traj[i]["cardOffset"] - traj[i - 1]["cardOffset"]) / 0.05 for i in range(1, len(traj))]
            v_cam_scale = [0.0] + [(traj[i]["camScale"] - traj[i - 1]["camScale"]) / 0.05 for i in range(1, len(traj))]
            v_flap = [0.0] + [(traj[i]["flapDeg"] - traj[i - 1]["flapDeg"]) / 0.05 for i in range(1, len(traj))]
            card_vs_env_scale = [r["cardFramingScaleY"] for r in traj]

            # Save trajectory plots
            p1 = make_plot([
                ("Card Top Screen Y (px)", ts, [r["cardTopScreen"] for r in traj], (244, 210, 140)),
                ("Pocket Top Screen Y (px)", ts, [r["envPocketTopScreen"] for r in traj], (180, 90, 100)),
            ], "Card vs Envelope Pocket Screen Y (0.00-10.80s)")
            p2 = make_plot([
                ("Card Top Velocity (px/s)", ts, v_card_top, (120, 220, 255)),
                ("Card Offset Velocity (px/s)", ts, v_card_offset, (255, 160, 120)),
            ], "Card Screen Velocity vs Extraction Velocity (px/s)")
            p3 = make_plot([
                ("Flap Angular Vel (deg/s)", ts, v_flap, (200, 160, 255)),
                ("Cam Scale Vel * 100", ts, [v * 100 for v in v_cam_scale], (140, 240, 160)),
                ("Card/Env Diff Scale * 100", ts, [(s - 1) * 1000 for s in card_vs_env_scale], (255, 110, 110)),
            ], "Flap Velocity, Camera Zoom Velocity, and Card-vs-Envelope Differential Scale")

            plots = Image.new("RGB", (1100, 900), (18, 13, 10))
            plots.paste(p1, (0, 0))
            plots.paste(p2, (0, 300))
            plots.paste(p3, (0, 600))
            plots.save(OUT / "forensic_BC_motion_and_continuity_plots.png")

            # Annotated Continuity Strip (6.38 .. 10.80) showing card box vs envelope wall
            t_cont = [6.38, 7.15, 7.60, 8.05, 8.50, 9.00, 9.50, 10.00, 10.80]
            cw_c, ch_c = 314, 557
            cont_strip = Image.new("RGB", (cw_c * len(t_cont), ch_c + 34), (18, 13, 10))
            cd = ImageDraw.Draw(cont_strip)
            for idx, t in enumerate(t_cont):
                u = page.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                im = Image.fromarray(to_rgb(u))
                # Draw subtle cyan ticks for cardTopScreen and red ticks for envLeftScreen
                row = min(traj, key=lambda r: abs(r["t"] - t))
                d_im = ImageDraw.Draw(im)
                yt = int(round(row["cardTopScreen"]))
                xl = int(round(row["cardLeftScreen"]))
                el = int(round(row["envLeftScreen"]))
                d_im.line([(0, yt), (941, yt)], fill=(0, 220, 255), width=2)
                if xl > 0:
                    d_im.line([(xl, 200), (xl, 1200)], fill=(0, 220, 255), width=2)
                if el > 0:
                    d_im.line([(el, 700), (el, 1500)], fill=(255, 80, 80), width=2)
                cont_strip.paste(im.resize((cw_c, ch_c), Image.Resampling.LANCZOS), (idx * cw_c, 34))
                cd.text((idx * cw_c + 6, 8), f"t={t:.2f}s dS={row['cardFramingScaleY']:.3f}", fill=(244, 232, 212))
            cont_strip.save(OUT / "forensic_B_continuity_annotated.png")

            # Check real-time frame pacing on desktop 941x1672 and mobile 412x915
            pacing = {}
            for label, vp, dpr in [("desktop-941x1672", {"width": 941, "height": 1672}, 1), ("mobile-412x915", {"width": 412, "height": 915}, 2.625)]:
                ctx = browser.new_context(viewport=vp, device_scale_factor=dpr)
                p2_page = ctx.new_page()
                p2_page.goto(base + "/index.html", wait_until="load")
                p2_page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'ready'", timeout=20000)
                p2_page.evaluate("""() => {
                  const e = window.envelopeDemo.engine;
                  window.__fp = { ts: [], times: [], renders: [] };
                  const origR = e.render.bind(e);
                  e.render = (t) => { const s = performance.now(); try { return origR(t); } finally { window.__fp.renders.push(performance.now() - s); window.__fp.times.push(e.time); } };
                  const origT = e._tick.bind(e);
                  e._tick = (now) => { window.__fp.ts.push(now); return origT(now); };
                }""")
                p2_page.locator("#open-button").click()
                p2_page.wait_for_function("document.querySelector('.stage')?.dataset.state === 'complete'", timeout=30000)
                fp = p2_page.evaluate("window.__fp")
                intervals = [fp["ts"][i] - fp["ts"][i - 1] for i in range(1, len(fp["ts"]))]
                pacing[label] = {
                    "frames": len(fp["ts"]),
                    "median_interval_ms": round(float(np.median(intervals)), 2) if intervals else None,
                    "p95_interval_ms": round(float(np.percentile(intervals, 95)), 2) if intervals else None,
                    "max_interval_ms": round(float(max(intervals)), 2) if intervals else None,
                    "median_render_ms": round(float(np.median(fp["renders"])), 2) if fp["renders"] else None,
                    "p95_render_ms": round(float(np.percentile(fp["renders"], 95)), 2) if fp["renders"] else None,
                }
                ctx.close()
            report["forensic_C_pacing"] = pacing

            # Compare RC (186e0d3) vs Rejected (226a52b) at key timestamps
            p_rc = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
            p_rc.goto(base_rc + "/index.html", wait_until="load")
            p_rc.wait_for_function("!!window.DZEnvelopeEngine", timeout=20000)
            p_rc.evaluate("""async () => {
              const c = document.createElement('canvas');
              c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px;z-index:9999';
              document.body.appendChild(c);
              window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'});
              await window.__e.preload();
            }""")
            cmp_ts = [2.02, 2.10, 6.38, 6.80, 7.15, 8.05, 8.50, 9.50, 10.80]
            rc_vs_rej = []
            for t in cmp_ts:
                u_rc = p_rc.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                u_rj = page.evaluate("(t) => { window.__e.render(t); return window.__e.canvas.toDataURL('image/png'); }", t)
                a, rj = to_rgb(u_rc).astype(np.int16), to_rgb(u_rj).astype(np.int16)
                d = np.abs(a - rj)
                rc_vs_rej.append({"t": t, "changed_px": int(np.any(d != 0, axis=2).sum()), "mean_abs": round(float(d.mean()), 3), "max_ch": int(d.max())})
            report["rc_vs_rejected"] = rc_vs_rej
            browser.close()
    finally:
        srv.shutdown()
        srv_rc.shutdown()
        import shutil
        shutil.rmtree(rc_dir, ignore_errors=True)

    (OUT / "forensics_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
