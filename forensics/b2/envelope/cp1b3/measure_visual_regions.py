#!/usr/bin/env python3
"""B2-CP1B3 read-only pixel measurements of the UNMODIFIED engine composite vs reference/07.webp (and 04/05 for the flap tip).
No engine hooks, no layer disabling, no source changes: the page is only driven through the public seek(t) and canvas readback; the flap tip position is read with
the engine's own _flapPoint/sample (pure reads).
Run from repo root: PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 -I forensics/b2/envelope/cp1b3/measure_visual_regions.py
Outputs: visual_region_measurements.json (committed text), output/vr_*.png crops (NOT committed).
Every number here is a NEW measurement made by this script; the boxes are chosen by the CP1B3 visual questions, not tuned to pass anything."""
import base64, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / 'qa'))
from _browser import launch, serve
from playwright.sync_api import sync_playwright
HERE = Path(__file__).parent; OUT = HERE / 'output'; OUT.mkdir(exist_ok=True)
TIMES = [1.90, 1.92, 1.96, 2.00, 2.04, 2.10, 2.166, 2.40, 2.72, 3.55, 4.40, 6.38, 6.80, 7.14, 7.15, 7.20]


def png(url): return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')).astype(np.int16)
def luma(a): return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def box_stats(eng, ref, x0, y0, x1, y1):
    d = np.abs(eng[y0:y1, x0:x1] - ref[y0:y1, x0:x1]).max(axis=2)
    return dict(box_xyxy=[x0, y0, x1, y1], px=int(d.size), mean_abs=round(float(d.mean()), 2), p95=round(float(np.percentile(d, 95)), 1), max=int(d.max()),
                frac_gt30=round(float((d > 30).mean()), 4), frac_gt60=round(float((d > 60).mean()), 4),
                eng_mean_rgb=[round(float(v), 1) for v in eng[y0:y1, x0:x1].reshape(-1, 3).mean(0)], ref_mean_rgb=[round(float(v), 1) for v in ref[y0:y1, x0:x1].reshape(-1, 3).mean(0)])


def step_x(img, y, xa, xb):
    l = luma(img[y, xa - 2:xb + 3]); g = np.abs(np.convolve(l, [-1, 0, 1], 'same'))[2:-2]
    i = int(np.argmax(g)); return xa + i, round(float(g[i]), 1)


def step_y(img, x, ya, yb):
    l = luma(img[ya - 2:yb + 3, x]); g = np.abs(np.convolve(l, [-1, 0, 1], 'same'))[2:-2]
    i = int(np.argmax(g)); return ya + i, round(float(g[i]), 1)


def crop(a, box, s, name):
    Image.fromarray(a[box[1]:box[3], box[0]:box[2]].astype(np.uint8)).resize(((box[2] - box[0]) * s, (box[3] - box[1]) * s), Image.NEAREST).save(OUT / name)


srv, base = serve(); fr = {}; tips = {}
with sync_playwright() as pw:
    b = launch(pw); page = b.new_context(viewport={'width': 941, 'height': 1672}, device_scale_factor=1).new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e))); page.goto(base + '/index.html')
    page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine.state==='ready'", timeout=30000)
    page.add_style_tag(content=(".controls,.replay-button,.debug-panel{display:none!important}#envelope-canvas{position:fixed!important;left:0!important;top:0!important;right:auto!important;bottom:auto!important;"
        "width:941px!important;height:1672px!important;max-width:none!important;max-height:none!important;min-width:0!important;min-height:0!important;margin:0!important;transform:none!important;inset:0 auto auto 0!important}"))
    page.evaluate("window.envelopeDemo.engine.resize()")
    assert page.evaluate("(()=>{const c=window.envelopeDemo.engine.canvas;return c.width+'x'+c.height})()") == '941x1672'
    for t in TIMES:
        url, tip, ang = page.evaluate("t=>{const e=window.envelopeDemo.engine;e.seek(t);const a=e.sample(t).flapAngle;const p=e._flapPoint(941/2,a);return [e.canvas.toDataURL('image/png'),p?[p.x,p.y]:null,a]}", t)
        fr[t] = png(url); tips[t] = dict(flap_angle=round(ang, 4), tip_xy=[round(tip[0], 2), round(tip[1], 2)] if tip else None)
    b.close()
srv.shutdown()
R = {k: np.asarray(Image.open(ROOT / f'reference/{k}.webp').convert('RGB')).astype(np.int16) for k in ('04', '05', '07')}
res = dict(page_errors=errs, times=TIMES, flap_tip_by_t=tips)
e7, r7 = fr[7.15], R['07']
# 0. noise floor / control: a region whose content is the same artwork in engine and Ref07 at t=7.15 (card face) and the pocket face.
res['control_boxes_t7.15'] = {'card_face_x300_500_y700_800': box_stats(e7, r7, 300, 700, 500, 800), 'pocket_face_x300_500_y1180_1260': box_stats(e7, r7, 300, 1180, 500, 1260)}
# 1. shoulders (t=7.15)
res['left_shoulder_t7.15'] = {'dark_block_x105_125_y850_885': box_stats(e7, r7, 105, 850, 125, 885), 'wider_x84_140_y850_900': box_stats(e7, r7, 84, 850, 140, 900)}
res['right_shoulder_t7.15'] = {'x790_820_y860_900': box_stats(e7, r7, 790, 860, 820, 900), 'wider_x740_830_y850_940': box_stats(e7, r7, 740, 850, 830, 940)}
# rim colour below the card edge on the right V edge: first row (from top) per column where luma drops below 140 inside y 870..960, then mean RGB of the 2 rows below
def edge_rows(img, xs, y0, y1, thr=140):
    out = {}
    for x in xs:
        l = luma(img[y0:y1, x]); i = np.flatnonzero(l < thr); out[x] = int(y0 + i[0]) if len(i) else None
    return out
xs = list(range(745, 800, 5)); er, rr = edge_rows(e7, xs, 860, 990), edge_rows(r7, xs, 860, 990)
res['right_v_edge_t7.15'] = {'luma_lt140_first_row_engine': er, 'ref07': rr,
    'delta_engine_minus_ref': {x: (er[x] - rr[x]) if er[x] is not None and rr[x] is not None else None for x in xs},
    'rim_rgb_2rows_below_edge_engine': {x: [int(v) for v in e7[er[x]:er[x] + 2, x].mean(0)] for x in xs if er[x]},
    'rim_rgb_2rows_below_edge_ref07': {x: [int(v) for v in r7[rr[x]:rr[x] + 2, x].mean(0)] for x in xs if rr[x]}}
xl = list(range(84, 135, 5)); el, rl = edge_rows(e7, xl, 850, 930, 100), edge_rows(r7, xl, 850, 930, 100)
res['left_pocket_top_t7.15'] = {'note': 'first row with luma>100 (card/paper) in y850..930 is not meaningful left of x~125 (dark); recorded for completeness', 'engine': el, 'ref07': rl}
# 2. tip / apex (t=7.15) rows of the lowest paper-coloured pixel per column
def paper_bottom(img, x, y0=1100, y1=1200):
    r, g, b = img[y0:y1, x, 0], img[y0:y1, x, 1], img[y0:y1, x, 2]; i = np.flatnonzero((r > 150) & (g > 125) & (b > 90) & ((g - b) > 10)); return int(y0 + i[-1]) if len(i) else None
txs = [440, 451, 460, 465, 470, 475, 480, 490, 500]
res['card_tip_lowest_paper_row_t7.15'] = {'engine': {x: paper_bottom(e7, x) for x in txs}, 'ref07': {x: paper_bottom(r7, x) for x in txs}}
res['card_tip_lowest_paper_row_t7.15']['engine_minus_ref'] = {x: (v - res['card_tip_lowest_paper_row_t7.15']['ref07'][x]) if v is not None and res['card_tip_lowest_paper_row_t7.15']['ref07'][x] is not None else None for x, v in res['card_tip_lowest_paper_row_t7.15']['engine'].items()}
# 3. outer rims (t=7.15 vs Ref07): strongest horizontal luma step per row, left x70..105, right x850..880
rows = list(range(860, 1100, 20))
res['outer_rim_x_step_t7.15'] = {'left_x70_105': {y: [step_x(e7, y, 70, 105), step_x(r7, y, 70, 105)] for y in rows}, 'right_x850_880': {y: [step_x(e7, y, 850, 880), step_x(r7, y, 850, 880)] for y in rows}, 'format': 'y: [[x_engine, grad], [x_ref07, grad]]'}
dl = [v[0][0] - v[1][0] for v in res['outer_rim_x_step_t7.15']['left_x70_105'].values()]; dr = [v[0][0] - v[1][0] for v in res['outer_rim_x_step_t7.15']['right_x850_880'].values()]
res['outer_rim_x_step_t7.15']['engine_minus_ref07_px'] = dict(left_median=float(np.median(dl)), left_range=[int(min(dl)), int(max(dl))], right_median=float(np.median(dr)), right_range=[int(min(dr)), int(max(dr))])
# 4. body bottom edge / contact shadow (t=7.15). The landed seal covers x~415..535 and the foreground foliage covers x<~345 at this row range, so only x>=570 is a clean
# envelope-bottom edge. Strongest vertical luma step in y1395..1445 per column (engine vs Ref07), plus a box difference over the clean span.
cols = list(range(570, 850, 30))
res['body_bottom_t7.15'] = {'valid_span': 'x570..840 only (seal x~415-535 and foliage x<~345 excluded; measured columns outside this span are NOT reported)',
    'y_step_x': {x: [step_y(e7, x, 1395, 1445), step_y(r7, x, 1395, 1445)] for x in cols}, 'format': 'x: [[y_engine, grad], [y_ref07, grad]]',
    'luma_profile_y1400_1440_step4_x650': {'engine': [int(luma(e7[y, 650])) for y in range(1400, 1441, 4)], 'ref07': [int(luma(r7[y, 650])) for y in range(1400, 1441, 4)]},
    'box_x570_840_y1395_1440': box_stats(e7, r7, 570, 1395, 840, 1440)}
_d = [v[0][0] - v[1][0] for v in res['body_bottom_t7.15']['y_step_x'].values()]
res['body_bottom_t7.15']['engine_minus_ref07_step_row'] = dict(median=float(np.median(_d)), range=[int(min(_d)), int(max(_d))], note='strongest-gradient row is texture dependent; use as an order-of-magnitude indicator only')
# 5. flap tip region at the open-flap times vs Ref04 (t2.40) / Ref05 (t2.72): box 80x60 around the tip
res['flap_tip_vs_ref'] = {}
for t, k in ((2.40, '04'), (2.72, '05')):
    tp = tips[t]['tip_xy']
    if tp:
        cx, cy = int(round(tp[0])), int(round(tp[1])); bx = (cx - 40, cy - 30, cx + 40, cy + 30)
        res['flap_tip_vs_ref'][f't{t}_vs_ref{k}'] = dict(tip_xy=tp, **box_stats(fr[t], R[k], *bx))
        crop(fr[t], bx, 8, f'vr_fliptip_t{t:.2f}_engine.png'); crop(R[k], bx, 8, f'vr_fliptip_ref{k}.png')
# warm tan/orange sliver detector around the apex (same colour test class as CP1B2A: warm, low blue) per t, 60x40 box at the tip
warm = {}
for t in TIMES:
    tp = tips[t]['tip_xy']
    if not tp: continue
    cx, cy = int(round(tp[0])), int(round(tp[1])); a = fr[t][max(0, cy - 20):cy + 20, cx - 30:cx + 30]
    m = (a[..., 0] > 170) & (a[..., 1] > 100) & (a[..., 1] < 180) & (a[..., 2] < 110) & ((a[..., 0] - a[..., 2]) > 80); warm[t] = int(m.sum())
res['warm_orange_px_in_60x40_box_at_flap_tip'] = warm
# crops for visual review
crop(e7, (105, 850, 135, 890), 16, 'vr_left_shoulder_engine.png'); crop(r7, (105, 850, 135, 890), 16, 'vr_left_shoulder_ref07.png')
crop(e7, (600, 1380, 760, 1450), 5, 'vr_bodybottom_right_engine.png'); crop(r7, (600, 1380, 760, 1450), 5, 'vr_bodybottom_right_ref07.png')
crop(e7, (60, 900, 120, 1000), 8, 'vr_rim_left_engine.png'); crop(r7, (60, 900, 120, 1000), 8, 'vr_rim_left_ref07.png')
crop(e7, (840, 900, 900, 1000), 8, 'vr_rim_right_engine.png'); crop(r7, (840, 900, 900, 1000), 8, 'vr_rim_right_ref07.png')
for t in (2.40, 2.72, 3.55): fr_t = fr[t]; tp = tips[t]['tip_xy']; (tp and crop(fr_t, (int(tp[0]) - 60, int(tp[1]) - 40, int(tp[0]) + 60, int(tp[1]) + 40), 6, f'vr_flaptip_wide_t{t:.2f}.png'))
(HERE / 'visual_region_measurements.json').write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
print('errors', errs); print(json.dumps({k: res[k] for k in ('control_boxes_t7.15', 'left_shoulder_t7.15', 'right_shoulder_t7.15', 'outer_rim_x_step_t7.15', 'warm_orange_px_in_60x40_box_at_flap_tip', 'flap_tip_by_t')}, default=str)[:6000])
