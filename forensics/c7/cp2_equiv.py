#!/usr/bin/env python3
"""B1-C7 CP2 equivalence check.
  python forensics/c7/cp2_equiv.py ORIG_ROOT OUTDIR
ORIG_ROOT = checkout of the pre-C7 engine (e.g. `git archive bec7ae5 | tar -x`). The working tree under test is this repo.
A = original engine, B = V2 prototype injected into the ORIGINAL engine, C = modified source engine (no injection).
Pass criteria: C == B at every timestamp; C == A at t=1.90, 7.15, 10.80 (and any t outside 1.92..7.15)."""
import base64, io, json, sys
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'qa')); sys.path.insert(0, str(HERE))
import _browser, c7_proto
from playwright.sync_api import sync_playwright

TIMES = [1.90, 2.00, 2.10, 2.166, 2.40, 2.72, 4.40, 6.38, 7.15, 10.80]
EXTRA = [1.92, 1.96, 2.04, 2.82, 3.05, 5.00, 6.50, 7.00, 7.149, 7.20, 8.50]  # 7.149 is inside the window by design (V held to <7.15)

def render(root, inject, times):
    srv, base = _browser.serve(root); out, errs = {}, []
    with sync_playwright() as pw:
        b = _browser.launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        if inject: p.add_init_script(c7_proto.PATCH.replace('__END__', '2.04'))
        p.goto(base + '/index.html'); p.wait_for_function('!!window.DZEnvelopeEngine', timeout=20000)
        for t in times:
            u = p.evaluate(c7_proto.RENDER, t)
            out[t] = np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGBA'))
        b.close()
    srv.shutdown(); return out, errs

def main(orig_root, outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True); times = TIMES + EXTRA
    A, ea = render(Path(orig_root), False, times); B, eb = render(Path(orig_root), True, times); C, ec = render(ROOT, False, times)
    rows = []
    for t in times:
        d_cb = int((A[t].shape != C[t].shape) or (C[t] != B[t]).any(axis=2).sum()); d_ca = int((C[t] != A[t]).any(axis=2).sum())
        rows.append({'t': t, 'required': t in TIMES, 'px_diff_source_vs_v2proto': d_cb, 'px_diff_source_vs_original': d_ca,
                     'px_diff_v2proto_vs_original': int((B[t] != A[t]).any(axis=2).sum())})
    ok_equiv = all(r['px_diff_source_vs_v2proto'] == 0 for r in rows)
    ok_keep = all(r['px_diff_source_vs_original'] == 0 for r in rows if r['t'] in (1.90, 7.15, 7.20, 8.50, 10.80))
    ok_move = any(r['px_diff_source_vs_original'] > 0 for r in rows if 2.0 <= r['t'] <= 6.5)  # positive control: patch actually changes frames
    res = {'rows': rows, 'errors': {'original': ea, 'v2proto': eb, 'source': ec}, 'source_equals_v2_all': ok_equiv,
           'unchanged_outside_window': ok_keep, 'positive_control_patch_changes_frames': ok_move}
    (out / 'cp2_equiv.json').write_text(json.dumps(res, indent=1))
    for t in (2.00, 2.10, 2.166, 2.40, 2.72, 4.40, 6.38, 7.15, 10.80): Image.fromarray(C[t]).convert('RGB').save(out / f'source_t{t:.3f}.jpg', quality=90)
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))
    for r in rows: print(r)
    sys.exit(0 if (ok_equiv and ok_keep and ok_move and not (ea or eb or ec)) else 1)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
