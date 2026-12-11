#!/usr/bin/env python3
"""Task 1K F2 probe (read-only; never modifies the engine). Adds the two metrics the C1/C2 work still lacks:
  * Ref04-capable card hairline metric (cream rows near the pocket edge + luma profiles; the card_column_bounds 10 px rule is NOT used).
  * Valid flap OUTER contour metric: per row, left/right edge of the longest burgundy run (background is never burgundy), crest row,
    for Ref04/05/06/07 and the engine at the matching times. Replaces the contaminated x=300/x=640 crest columns.
  python probes/task1k_f2.py OUTDIR  -> OUTDIR/f2.json, OUTDIR/f2_compact.json, OUTDIR/f2_*.jpg
Same environment as task1k_probe.py (assets/ and workspace must already be built)."""
import io, json, sys, traceback
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task1k_probe as P  # sets sys.path for qa/ helpers; reuses PAGE_JS, decode, luma, save_panel

HAIR_T = [round(2.30 + 0.02 * i, 2) for i in range(11)]      # 2.30 .. 2.50
WEDGE_T = [1.96, 2.04, 2.12]
CONTOUR_PAIRS = {2.40: ['04', '05'], 2.70: ['05'], 3.00: ['05'], 6.38: ['06'], 7.15: ['07']}
ALL_T = sorted(set(HAIR_T) | set(WEDGE_T) | set(CONTOUR_PAIRS))
CONTOUR_YS = list(range(430, 812, 6))
HAIR_Y = (832, 872)
HAIR_COLS = (200, 465, 700)

def flap_mask(img):
    r, g, b = (img[..., i].astype(np.int16) for i in range(3))
    return (r > 35) & (r < 150) & (g < 95) & (r > g * 1.35) & (r > b * 1.15)

def longest_run(row):
    d = np.diff(np.r_[0, row.astype(np.int8), 0]); s = np.flatnonzero(d == 1); e = np.flatnonzero(d == -1)
    if not len(s): return None
    k = int((e - s).argmax())
    return (int(s[k]), int(e[k] - 1)) if e[k] - s[k] >= 6 else None

def contour(img):
    m = flap_mask(img); rows = []
    for y in CONTOUR_YS:
        run = longest_run(m[y, 40:900])
        rows.append([y, run[0] + 40, run[1] + 40] if run else [y, None, None])
    crest = None
    for y in range(400, 812):
        run = longest_run(m[y, 40:900])
        if run: crest = [y, (run[0] + run[1]) // 2 + 40, run[1] - run[0] + 1]; break
    return {'crest': crest, 'rows': rows}

def compare_contour(eng, ref):
    diffs = []
    for e, r in zip(eng['rows'], ref['rows']):
        if None in e[1:] or None in r[1:]: diffs.append([e[0], None, None]); continue
        diffs.append([e[0], e[1] - r[1], r[2] - e[2]])   # + = engine narrower than ref on that side
    ok = [d for d in diffs if d[1] is not None]
    summ = {'rows_compared': len(ok), 'crest_dy': (eng['crest'][0] - ref['crest'][0]) if eng['crest'] and ref['crest'] else None}
    if ok:
        dl, dr = [d[1] for d in ok], [d[2] for d in ok]
        summ.update({'mean_left': round(float(np.mean(dl)), 2), 'mean_right': round(float(np.mean(dr)), 2),
                     'max_abs': int(max(max(map(abs, dl)), max(map(abs, dr)))),
                     'mean_abs': round(float(np.mean(np.abs(dl + dr))), 2)})
    return diffs, summ

def hair(img):
    y0, y1 = HAIR_Y; sub = img[y0:y1, 100:850].astype(np.int16); r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    cream = (r > 140) & (g > 105) & (b > 75) & (r - g < 70); rows = []
    for i in range(y1 - y0):
        xs = np.flatnonzero(cream[i])
        if len(xs) >= 20:
            rows.append([y0 + i, int(len(xs)), int(xs[0] + 100), int(xs[-1] + 100), [int(sub[i][cream[i]][:, c].mean()) for c in range(3)]])
    prof = {str(x): [int(v) for v in P.luma(img[y0:y1, x - 1:x + 2]).mean(1)] for x in HAIR_COLS}
    return {'cream_rows': rows, 'luma_cols': prof, 'rows_y0': y0}

def jpeg(out, name, arr, q=80):
    im = Image.fromarray(arr); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q, optimize=True)
    (out / name).write_bytes(buf.getvalue()); return {'file': name, 'bytes': buf.tell(), 'size': list(im.size)}

def main(outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    res = {'status': 'started', 'hair_rows_y': list(HAIR_Y), 'contour_ys': [CONTOUR_YS[0], CONTOUR_YS[-1], 6]}
    try:
        from b1_geometry import REF, load_rgb
        from _browser import launch, serve
        from playwright.sync_api import sync_playwright
        refs = {}
        for k in ('04', '05', '06', '07'):
            try: refs[k] = load_rgb(REF / f'{k}.webp')
            except Exception as exc: res.setdefault('ref_errors', {})[k] = str(exc)
        res['ref_shapes'] = {k: list(v.shape) for k, v in refs.items()}
        frames = {}; srv, base = serve()
        with sync_playwright() as pw:
            b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
            errs = []; p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            p.goto(base + '/index.html'); p.wait_for_function('!!window.DZEnvelopeEngine', timeout=20000); p.evaluate(P.PAGE_JS, 0)
            for t in ALL_T: frames[t] = P.decode(p.evaluate(P.PAGE_JS, t))
            b.close()
        srv.shutdown(); res['page_errors'] = errs[:5]

        # --- hairline ---
        res['hair'] = {'ref04': hair(refs['04']), 'ref05': hair(refs['05']), 'engine': {f'{t:.2f}': hair(frames[t]) for t in HAIR_T}}
        # --- contours ---
        res['contour'] = {'refs': {}, 'engine': {}, 'diff': {}, 'summary': {}}
        for k, img in refs.items(): res['contour']['refs'][k] = contour(img)
        for t in CONTOUR_PAIRS:
            res['contour']['engine'][f'{t:.2f}'] = contour(frames[t])
            for k in CONTOUR_PAIRS[t]:
                if k in refs:
                    d, s = compare_contour(res['contour']['engine'][f'{t:.2f}'], res['contour']['refs'][k])
                    res['contour']['diff'][f'{t:.2f}_vs_ref{k}'] = d; res['contour']['summary'][f'{t:.2f}_vs_ref{k}'] = s
        # --- panels ---
        panels = []
        x0, y0, x1, y1 = 380, 826, 560, 876
        stack = [refs['04'][y0:y1, x0:x1], frames[2.40][y0:y1, x0:x1], frames[2.44][y0:y1, x0:x1], frames[2.50][y0:y1, x0:x1]]
        zoom = np.vstack([np.kron(s, np.ones((4, 4, 1), np.uint8)) for s in stack])
        panels.append(jpeg(out, 'f2_hairline_zoom_ref04_e2.40_e2.44_e2.50.jpg', zoom))
        wedge = np.hstack([frames[t][780:1020, 60:880] for t in WEDGE_T])
        panels.append(jpeg(out, 'f2_wedge_e1.96_e2.04_e2.12.jpg', np.asarray(Image.fromarray(wedge).resize((wedge.shape[1] // 2, wedge.shape[0] // 2), Image.LANCZOS))))
        for k, t in (('06', 6.38), ('07', 7.15)):
            if k in refs and refs[k].shape == frames[t].shape:
                panels.append(P.save_panel(out, f'f2_ref{k}_vs_engine_t{t:.2f}.jpg', refs[k], frames[t]))
        res['panels'] = panels

        # --- compact summary ---
        def tidy(h): return {'cream_rows': [[r[0], r[1], r[2], r[3]] for r in h['cream_rows']], 'luma_x465': h['luma_cols']['465']}
        compact = {'status': 'ok', 'hair_y0': HAIR_Y[0], 'hair': {'ref04': tidy(res['hair']['ref04']), 'ref05_rows': len(res['hair']['ref05']['cream_rows']),
                   'engine': {k: tidy(v) for k, v in res['hair']['engine'].items()}},
                   'crest': {'refs': {k: v['crest'] for k, v in res['contour']['refs'].items()}, 'engine': {k: v['crest'] for k, v in res['contour']['engine'].items()}},
                   'contour_summary': res['contour']['summary'],
                   'contour_rows_every_24': {k: [r for r in v['rows'] if (r[0] - 430) % 24 == 0] for k, v in {**{'ref' + a: b for a, b in res['contour']['refs'].items()},
                                              **{'e' + a: b for a, b in res['contour']['engine'].items()}}.items()},
                   'page_errors': res['page_errors'], 'panels': panels, 'ref_shapes': res['ref_shapes']}
        (out / 'f2_compact.json').write_text(json.dumps(compact, indent=1))
        res['status'] = 'ok'
    except Exception:
        res['status'] = 'error'; res['traceback'] = traceback.format_exc(); print(res['traceback'], file=sys.stderr)
    (out / 'f2.json').write_text(json.dumps(res))
    print('f2 status:', res['status']); return 0 if res['status'] == 'ok' else 1

if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1]))
