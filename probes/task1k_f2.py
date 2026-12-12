#!/usr/bin/env python3
"""Task 1K F2 probe (read-only; never modifies the engine). Metrics the C1/C2 work needs:
  * Ref04-capable card hairline metric (cream rows near the pocket edge + luma profiles; the card_column_bounds 10 px rule is NOT used).
  * Flap SILHOUETTE contour (v2): seeded connected component of the burgundy mask (probes/task1k_contour.py), replacing the v1 detector
    that reported a false crest at y=400. Validated by overlays plus an independent luma-gradient edge cross-check.
  python probes/task1k_f2.py OUTDIR  -> OUTDIR/f2.json, OUTDIR/f2_compact.json, OUTDIR/f2_*.jpg
Same environment as task1k_probe.py (assets/ and workspace must already be built)."""
import io, json, sys, traceback
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import task1k_probe as P  # sets sys.path for qa/ helpers; reuses PAGE_JS, decode, luma, save_panel
import task1k_contour as C

HAIR_T = [round(2.30 + 0.02 * i, 2) for i in range(11)]      # 2.30 .. 2.50
WEDGE_T = [1.96, 2.04, 2.12]
# Ref06/07 are exploratory compatibility checks: the same detector/seed is used,
# but seed_in_mask + visual overlays must be reviewed before trusting their rows.
CONTOUR_PAIRS = {2.40: ['04', '05'], 2.44: ['04'], 2.70: ['05'], 3.00: ['05'], 6.38: ['06'], 7.15: ['07']}
ALL_T = sorted(set(HAIR_T) | set(WEDGE_T) | set(CONTOUR_PAIRS))
HAIR_Y = (832, 872)
HAIR_COLS = (200, 465, 700)
GREEN, RED, YELLOW = (0, 255, 0), (255, 0, 0), (255, 255, 0)

def compare_contour(eng, ref):
    diffs = []
    for e, r in zip(eng['rows'], ref['rows']):
        if e[1] is None or r[1] is None: diffs.append([e[0], None, None]); continue
        diffs.append([e[0], e[1] - r[1], r[2] - e[2]])   # + = engine narrower than ref on that side
    ok = [d for d in diffs if d[1] is not None]
    summ = {'rows_compared': len(ok), 'rows_total': len(diffs),
            'crest_dy': (eng['crest'][0] - ref['crest'][0]) if eng['crest'] and ref['crest'] else None,
            'apex40_dy': (eng['apex40'][0] - ref['apex40'][0]) if eng['apex40'] and ref['apex40'] else None}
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

def jpeg(out, name, arr, q=78):
    im = Image.fromarray(arr); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q, optimize=True)
    (out / name).write_bytes(buf.getvalue()); return {'file': name, 'bytes': buf.tell(), 'size': list(im.size)}

def shrink(a, f):
    im = Image.fromarray(a); return np.asarray(im.resize((int(im.width * f), int(im.height * f)), Image.LANCZOS))

def main(outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    res = {'status': 'started', 'hair_rows_y': list(HAIR_Y), 'contour_window': [C.X0, C.X1, C.Y_MIN, C.Y_MAX], 'contour_seed': list(C.SEED)}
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
        # --- contours v2 ---
        res['contour'] = {'refs': {}, 'engine': {}, 'diff': {}, 'summary': {}}
        comps = {}
        for k in ('04', '05', '06', '07'):
            if k in refs:
                c, comp = C.contour(refs[k]); res['contour']['refs'][k] = c; comps['ref' + k] = comp
        for t in CONTOUR_PAIRS:
            c, comp = C.contour(frames[t]); res['contour']['engine'][f'{t:.2f}'] = c; comps[f'e{t:.2f}'] = comp
            for k in CONTOUR_PAIRS[t]:
                if k in res['contour']['refs']:
                    d, s = compare_contour(c, res['contour']['refs'][k])
                    res['contour']['diff'][f'{t:.2f}_vs_ref{k}'] = d; res['contour']['summary'][f'{t:.2f}_vs_ref{k}'] = s
        # --- panels ---
        panels = []
        x0, y0, x1, y1 = 380, 826, 560, 876
        stack = [refs['04'][y0:y1, x0:x1], frames[2.40][y0:y1, x0:x1], frames[2.44][y0:y1, x0:x1], frames[2.50][y0:y1, x0:x1]]
        zoom = np.vstack([np.kron(s, np.ones((4, 4, 1), np.uint8)) for s in stack])
        panels.append(jpeg(out, 'f2_hairline_zoom_ref04_e2.40_e2.44_e2.50.jpg', zoom))
        wedge = np.hstack([frames[t][780:1020, 60:880] for t in WEDGE_T])
        panels.append(jpeg(out, 'f2_wedge_e1.96_e2.04_e2.12.jpg', shrink(wedge, 0.5)))
        # contour validation overlays: own contour in green on each image (2x2: Ref04, Ref05, engine 2.40, engine 2.70)
        tiles = [shrink(C.overlay(img, [comps[n]], [GREEN]), 0.5) for img, n in
                 ((refs['04'], 'ref04'), (refs['05'], 'ref05'), (frames[2.40], 'e2.40'), (frames[2.70], 'e2.70')) if comps.get(n) is not None]
        if len(tiles) == 4:
            panels.append(jpeg(out, 'f2c_overlay_own_ref04_ref05_e2.40_e2.70.jpg', np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])))
        # ref contour (green) vs engine contour (red) on the ENGINE frame
        for tag, t, k in (('ref05_green_vs_e2.70_red', 2.70, '05'), ('ref04_green_vs_e2.40_red', 2.40, '04')):
            if comps.get('ref' + k) is not None and comps.get(f'e{t:.2f}') is not None:
                panels.append(jpeg(out, f'f2c_{tag}.jpg', shrink(C.overlay(frames[t], [comps['ref' + k], comps[f'e{t:.2f}']], [GREEN, RED]), 0.75)))
        for k, t in (('06', 6.38), ('07', 7.15)):
            if k in refs and t in frames and refs[k].shape == frames[t].shape:
                panels.append(P.save_panel(out, f'f2_ref{k}_vs_engine_t{t:.2f}.jpg', refs[k], frames[t]))
                ref_comp, eng_comp = comps.get('ref' + k), comps.get(f'e{t:.2f}')
                # Explicit own-contour overlays: these reveal false seed/component matches.
                if ref_comp is not None:
                    panels.append(jpeg(out, f'f2c_ref{k}_own_contour.jpg', shrink(C.overlay(refs[k], [ref_comp], [GREEN]), 0.75)))
                if eng_comp is not None:
                    panels.append(jpeg(out, f'f2c_engine_t{t:.2f}_own_contour.jpg', shrink(C.overlay(frames[t], [eng_comp], [RED]), 0.75)))
                if ref_comp is not None and eng_comp is not None:
                    panels.append(jpeg(out, f'f2c_ref{k}_green_vs_e{t:.2f}_red.jpg', shrink(C.overlay(frames[t], [ref_comp, eng_comp], [GREEN, RED]), 0.75)))
        res['panels'] = panels

        # --- compact summary ---
        def tidy(h): return {'cream_rows': [[r[0], r[1], r[2], r[3]] for r in h['cream_rows']], 'luma_x465': h['luma_cols']['465']}
        meta = lambda c: {'info': c['info'], 'crest': c['crest'], 'apex40': c['apex40'], 'grad_agree': c['grad_agree']}
        frame_diagnostics = {}
        for label, collection in (('refs', res['contour']['refs']), ('engine', res['contour']['engine'])):
            for key, value in collection.items():
                info = value.get('info') or {}
                if label == 'refs' and key in ('06', '07'):
                    frame_diagnostics[f'ref{key}'] = {'seed_in_mask': info.get('seed_in_mask'), 'components': info.get('components'), 'area': info.get('area'), 'crest': value.get('crest'), 'apex40': value.get('apex40')}
                if label == 'engine' and key in ('6.38', '7.15'):
                    frame_diagnostics[f'engine_t{key}'] = {'seed_in_mask': info.get('seed_in_mask'), 'components': info.get('components'), 'area': info.get('area'), 'crest': value.get('crest'), 'apex40': value.get('apex40')}
        compact = {'status': 'ok', 'detector': 'v2 seeded component', 'hair_y0': HAIR_Y[0],
                   'ref06_ref07_detector_diagnostics': frame_diagnostics,
                   'hair': {'ref04': tidy(res['hair']['ref04']), 'ref05_rows': len(res['hair']['ref05']['cream_rows']),
                            'engine': {k: tidy(v) for k, v in res['hair']['engine'].items()}},
                   'contour_meta': {'refs': {k: meta(v) for k, v in res['contour']['refs'].items()}, 'engine': {k: meta(v) for k, v in res['contour']['engine'].items()}},
                   'contour_summary': res['contour']['summary'],
                   'contour_rows': {**{'ref' + a: b['rows'] for a, b in res['contour']['refs'].items()}, **{'e' + a: b['rows'] for a, b in res['contour']['engine'].items()}},
                   'page_errors': res['page_errors'], 'panels': panels, 'ref_shapes': res['ref_shapes']}
        (out / 'f2_compact.json').write_text(json.dumps(compact, separators=(',', ':')))
        res['status'] = 'ok'
    except Exception:
        res['status'] = 'error'; res['traceback'] = traceback.format_exc(); print(res['traceback'], file=sys.stderr)
    (out / 'f2.json').write_text(json.dumps(res))
    print('f2 status:', res['status']); return 0 if res['status'] == 'ok' else 1

if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1]))
