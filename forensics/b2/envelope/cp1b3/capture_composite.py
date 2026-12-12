#!/usr/bin/env python3
"""B2-CP1B3 read-only capture of the UNMODIFIED engine composite (no probe hooks, no layer disabling).
Run from repo root: PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 forensics/b2/envelope/cp1b3/capture_composite.py
Outputs: output/composite_t*.png (full 941x1672), output/corner_*.png and output/tip_*.png (zoomed crops, NEAREST).
PNG outputs are NOT committed (push channel is text-only); this script regenerates them."""
import base64, io, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / 'qa'))
from _browser import launch, serve
from playwright.sync_api import sync_playwright
OUT = Path(__file__).parent / 'output'; OUT.mkdir(exist_ok=True)
TIMES = [1.90, 1.92, 1.96, 2.00, 2.04, 2.10, 2.166, 7.15]
def png(url): return Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')
srv, base = serve()
with sync_playwright() as pw:
    b = launch(pw); page = b.new_context(viewport={'width': 941, 'height': 1672}, device_scale_factor=1).new_page()
    errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(base + '/index.html')
    page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine.state==='ready'", timeout=30000)
    # Same canvas sizing as the CP1B2B probe (layout only; no engine hooks, no layer changes).
    page.add_style_tag(content=(".controls,.replay-button,.debug-panel{display:none!important}"
        "#envelope-canvas{position:fixed!important;left:0!important;top:0!important;right:auto!important;bottom:auto!important;"
        "width:941px!important;height:1672px!important;max-width:none!important;max-height:none!important;"
        "min-width:0!important;min-height:0!important;margin:0!important;transform:none!important;inset:0 auto auto 0!important}"))
    page.evaluate("window.envelopeDemo.engine.resize()")
    ci = page.evaluate("(()=>{const c=window.envelopeDemo.engine.canvas;return [c.width,c.height]})()"); print('canvas', ci)
    assert ci == [941, 1672], ci
    frames = {}
    for t in TIMES:
        url = page.evaluate("t=>{const e=window.envelopeDemo.engine;e.seek(t);return e.canvas.toDataURL('image/png')}", t)
        im = png(url); frames[t] = im; im.save(OUT / f'composite_t{t:.3f}.png')
    b.close()
srv.shutdown(); print('page errors:', errs)
def crop(im, box, s, name): im.crop(box).resize(((box[2]-box[0])*s, (box[3]-box[1])*s), Image.NEAREST).save(OUT / name)
f = frames[7.15]; ref = Image.open(ROOT / 'reference/07.webp').convert('RGB')
crop(f, (110, 850, 190, 930), 8, 'corner_left_t7.150_engine.png'); crop(ref, (110, 850, 190, 930), 8, 'corner_left_ref07.png')
crop(f, (740, 860, 820, 940), 8, 'corner_right_t7.150_engine.png'); crop(ref, (740, 860, 820, 940), 8, 'corner_right_ref07.png')
crop(f, (430, 1120, 520, 1190), 8, 'tip_t7.150_engine.png'); crop(ref, (430, 1120, 520, 1190), 8, 'tip_ref07.png')
for t in (1.90, 1.92, 1.96, 2.00, 2.04): crop(frames[t], (60, 780, 880, 1200), 1, f'transition_t{t:.3f}.png')
# NOTE: a whole-frame engine-vs-ref07 diff is not used as evidence (backdrop/seal/plant differences dominate).
