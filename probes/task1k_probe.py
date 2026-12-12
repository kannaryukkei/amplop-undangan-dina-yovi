#!/usr/bin/env python3
"""Task 1K probe (read-only; never modifies the engine). Renders the REAL engine in Chromium over a time sweep and measures
Ref04/Ref05 targets with the same metrics as qa/b1_checks.py.
  python probes/task1k_probe.py run OUTDIR      -> OUTDIR/probe.json + compact.json + small JPEG panels (Ref | engine | 50% blend)
  python probes/task1k_probe.py publish OUTDIR  -> commits OUTDIR to the branch from a clean worktree (no force, retry on reject)
Environment for publish: BRANCH, GITHUB_RUN_ID."""
import base64, datetime, io, json, os, shutil, subprocess, sys, tempfile, time, traceback
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'qa'))

SWEEP = [round(1.90 + 0.02 * i, 2) for i in range(56)]            # 1.90 .. 3.00
POCKET_OFF_TIMES = [t for t in SWEEP if round(t * 100) % 10 == 0]  # every 0.10 (lip occlusion onset)
COLS = (140, 200, 300, 465, 600, 700, 790)
CREST_COLS = (300, 465, 640)
REGIONS = {'card_band': (250, 780, 680, 920), 'flap': (150, 400, 800, 600), 'pocket': (100, 860, 830, 1100)}
PANELS = [('04', 2.40), ('04', 2.50), ('05', 2.40), ('05', 2.60), ('05', 2.70), ('05', 2.76), ('05', 2.82)]
PANEL_BOX = (100, 380, 850, 1000)

PAGE_JS = """async (t) => {
  if (!window.__e) {
    const c = document.createElement('canvas'); c.id = 'b1c'; c.style.cssText = 'position:fixed;left:0;top:0;width:941px;height:1672px';
    document.body.appendChild(c); window.__e = new window.DZEnvelopeEngine(c, {assetBase: 'assets/'}); await window.__e.preload();
  }
  window.__e.render(t); return window.__e.canvas.toDataURL('image/png');
}"""
POCKET_OFF_JS = """(t) => { const e = window.__e, d = e._drawPocket; e._drawPocket = () => {}; e.render(t);
  const u = e.canvas.toDataURL('image/png'); e._drawPocket = d; e.render(t); return u; }"""
STATE_JS = """(t) => { const e = window.__e, out = {};
  try { const s = e.sample(t); for (const [k, v] of Object.entries(s)) {
      if (typeof v === 'number') out[k] = v;
      else if (v && typeof v === 'object' && !Array.isArray(v)) for (const [k2, v2] of Object.entries(v)) if (typeof v2 === 'number') out[k + '.' + k2] = v2;
    } } catch (err) { out.__sample_error = String(err); }
  try { const q = e._sealPose(t); out.seal = {x: q.x, y: q.y, sx: q.sx, sy: q.sy, attached: q.attached}; } catch (err) { out.__seal_error = String(err); }
  try { out.pocketLip = JSON.parse(JSON.stringify(e._pocketLip(t))); } catch (err) { out.__lip_error = String(err); }
  return out; }"""

def luma(a): return a[..., :3].astype(np.float32) @ np.array([.299, .587, .114], np.float32)
def decode(url): return np.asarray(Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB'))

def card_column_bounds(image, y0, y1, x=465):
    """Verbatim metric of qa/b1_checks.py: [first, last, count] of cream rows along column x."""
    col = image[y0:y1, x].astype(np.int16)
    cream = (col[:, 0] > 150) & (col[:, 1] > 125) & (col[:, 2] > 90) & ((col[:, 1] - col[:, 2]) > 10)
    pixels = np.flatnonzero(cream)
    if not len(pixels): return None
    cuts = np.flatnonzero(np.diff(pixels) > 1); spans = []; start = 0
    for end in np.r_[cuts, len(pixels) - 1]:
        spans.append((int(pixels[start]), int(pixels[end]), int(end - start + 1))); start = int(end + 1)
    groups = []
    for span in spans:
        if groups and span[0] - groups[-1][-1][1] - 1 <= 6 and span[2] >= 6 and groups[-1][-1][2] >= 6: groups[-1].append(span)
        else: groups.append([span])
    keep = [g for g in groups if sum(s[2] for s in g) >= 10]
    if not keep: return None
    return [int(y0 + min(s[0] for g in keep for s in g)), int(y0 + max(s[1] for g in keep for s in g)), int(sum(s[2] for g in keep for s in g))]

def crest(image, x, y0=380, y1=600):
    """Diagnostic flap crest: first burgundy row (Ref08 colour rule) and the row of the strongest luma step, same rule for refs and engine."""
    col = image[y0:y1, x].astype(np.int16); r, g, b = col.T
    hit = np.flatnonzero((r < 130) & (g < 80) & (b < 95) & (r > g * 1.15) & (r > b * .6))
    step = np.abs(np.diff(luma(image[y0:y1, x - 1:x + 2]).mean(1)))
    return {'burgundy_first_y': int(y0 + hit[0]) if len(hit) else None, 'max_step_y': int(y0 + step.argmax()), 'max_step': round(float(step.max()), 1)}

def measure(image):
    return {'card_cols': {str(x): card_column_bounds(image, 760, 1001, x) for x in COLS},
            'crest': {str(x): crest(image, x) for x in CREST_COLS}}

def region_err(a, b, box):
    x0, y0, x1, y1 = box
    return round(float(np.abs(luma(a[y0:y1, x0:x1]) - luma(b[y0:y1, x0:x1])).mean()), 3)

def pocket_onsets(on, off):
    d = np.abs(on.astype(np.int16) - off.astype(np.int16)).max(axis=2) > 8
    out = {}
    for x in COLS:
        hit = np.flatnonzero(d[700:1150, x]); out[str(x)] = int(700 + hit[0]) if len(hit) else None
    return out

def save_panel(out, name, ref, eng):
    x0, y0, x1, y1 = PANEL_BOX
    r, e = ref[y0:y1, x0:x1], eng[y0:y1, x0:x1]
    blend = ((r.astype(np.uint16) + e.astype(np.uint16)) // 2).astype(np.uint8)
    im = Image.fromarray(np.hstack([r, e, blend])); im = im.resize((im.width // 2, im.height // 2), Image.LANCZOS)
    for q in (72, 60, 48, 36, 28):
        buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q, optimize=True)
        if buf.tell() <= 150_000: break
    (out / name).write_bytes(buf.getvalue()); return {'file': name, 'bytes': buf.tell(), 'quality': q, 'size': list(im.size)}

def run(outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    result = {'status': 'started', 'generated_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
              'source_sha': os.environ.get('SOURCE_SHA') or subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
              'run_url': os.environ.get('RUN_URL', 'local'), 'sweep': SWEEP, 'columns': list(COLS), 'regions': REGIONS,
              'note': 'card_cols = [first_cream_y, last_cream_y, count] along each column over rows 760-1001 (1-D metric of qa/b1_checks.py). '
                      'Ref05 gate uses x=465. pocket_onset = first row changed by drawing the pocket (render with/without pocket).'}
    try:
        from b1_geometry import REF, load_rgb
        from _browser import launch, serve
        from playwright.sync_api import sync_playwright
        refs = {k: load_rgb(REF / f'{k}.webp') for k in ('04', '05')}
        result['refs'] = {k: measure(v) for k, v in refs.items()}
        (out / 'probe.json').write_text(json.dumps(result, indent=1))
        rows, panels, keep = [], [], {t for _, t in PANELS}; frames = {}
        srv, base = serve()
        with sync_playwright() as pw:
            b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
            errs = []; p.on('pageerror', lambda e: errs.append(str(e))); p.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            p.goto(base + '/index.html'); p.wait_for_function('!!window.DZEnvelopeEngine', timeout=20000)
            p.evaluate(PAGE_JS, 0)
            for t in SWEEP:
                img = decode(p.evaluate(PAGE_JS, t)); row = {'t': t}
                try:
                    row.update(measure(img)); row['state'] = p.evaluate(STATE_JS, t)
                    row['region_err_vs'] = {k: {n: region_err(img, refs[k], box) for n, box in REGIONS.items()} for k in refs}
                    if t in POCKET_OFF_TIMES: row['pocket_onset'] = pocket_onsets(img, decode(p.evaluate(POCKET_OFF_JS, t)))
                except Exception as exc:
                    row['error'] = f'{type(exc).__name__}: {exc}'
                rows.append(row)
                if t in keep: frames[t] = img
            b.close()
        srv.shutdown()
        result['page_errors'] = errs[:5]; result['rows'] = rows
        for k, t in PANELS:
            if t in frames: panels.append(dict(save_panel(out, f'ref{k}_vs_engine_t{t:.2f}.jpg', refs[k], frames[t]), ref=k, t=t))
        panels.append(dict(save_panel(out, 'ref04_vs_ref05.jpg', refs['04'], refs['05']), ref='04|05', t=None))
        result['panels'] = panels
        # Numeric summary only; the decision (Ref05 timestamp, t5) is made by the reader from rows + panels.
        def err(row, ref, x=465, idx=0):
            e, r = row['card_cols'].get(str(x)), result['refs'][ref]['card_cols'].get(str(x))
            return abs(e[idx] - r[idx]) if e and r else None
        summ = {}
        for k in refs:
            cand = [(err(r, k, 465, 0), r['t']) for r in rows if 'error' not in r and err(r, k, 465, 0) is not None]
            reg = [(r['region_err_vs'][k]['card_band'], r['t']) for r in rows if 'error' not in r]
            summ[f'ref{k}'] = {'best_t_by_card_top_x465': sorted(cand)[:4], 'best_t_by_card_band_region_err': sorted(reg)[:4]}
        result['summary'] = summ

        # Small, decision-ready view of the sweep; keep the full probe.json as the source evidence.
        compact_rows = []
        for row in rows:
            state = row.get('state') or {}
            card = (row.get('card_cols') or {}).get('465')
            compact_rows.append({
                't': row.get('t'),
                'card_x465': {'top': card[0], 'bottom': card[1], 'count': card[2]} if card else None,
                'crest_x465': (row.get('crest') or {}).get('465'),
                'cardOffset': state.get('cardOffset'),
                'extraction': state.get('extraction'),
                'flap': state.get('flap'),
                'lip_center': (state.get('pocketLip') or {}).get('center'),
                'pocket_onset_x465': (row.get('pocket_onset') or {}).get('465'),
            })
        compact = {
            'status': 'ok',
            'source_sha': result['source_sha'],
            'run_url': result['run_url'],
            'references': {
                k: {
                    'card_x465': result['refs'][k]['card_cols'].get('465'),
                    'crest_x465': result['refs'][k]['crest'].get('465'),
                }
                for k in refs
            },
            'rows': compact_rows,
            'summary': summ,
            'page_errors': result.get('page_errors', []),
        }
        (out / 'compact.json').write_text(json.dumps(compact, indent=1))
        result['status'] = 'ok'
    except Exception:
        result['status'] = 'error'; result['traceback'] = traceback.format_exc()
        print(result['traceback'], file=sys.stderr)
    (out / 'probe.json').write_text(json.dumps(result, indent=1))
    print('probe status:', result['status'])
    # Task 1K F2 (hairline + flap contour). Isolated: a failure here never changes the sweep status or exit code.
    try:
        import task1k_f2
        task1k_f2.main(outdir)
    except Exception:
        print('f2 hook failed:', traceback.format_exc(), file=sys.stderr)
    # B1-C7 prototype render (browser-only override). Isolated like F2: a failure never changes the status or exit code.
    try:
        subprocess.run([sys.executable, str(ROOT / 'forensics' / 'c7' / 'c7_proto.py'), str(out / 'c7')], cwd=ROOT, check=True)
    except Exception:
        print('c7 hook failed:', traceback.format_exc(), file=sys.stderr)
    return 0 if result['status'] == 'ok' else 1

def git(*args, cwd=ROOT, check=True):
    return subprocess.run(['git', *args], cwd=cwd, check=check, text=True, capture_output=True)

def publish(outdir):
    env = os.environ; branch = env['BRANCH']; run_id = env.get('GITHUB_RUN_ID', 'local')
    src = Path(outdir).resolve(); rel = src.relative_to(ROOT)
    for attempt in range(1, 6):
        git('fetch', 'origin', branch); tip = git('rev-parse', 'FETCH_HEAD').stdout.strip()
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / 'publish'; git('worktree', 'add', '--detach', str(tree), tip)
            try:
                shutil.copytree(src, tree / rel, dirs_exist_ok=True)
                git('add', '-f', '--', str(rel), cwd=tree)
                if git('diff', '--cached', '--quiet', cwd=tree, check=False).returncode == 0: print('nothing to publish'); return 0
                git('-c', 'user.name=github-actions[bot]', '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com',
                    'commit', '-m', f'evidence(task1k): probe run {run_id} [skip ci]', cwd=tree)
                sha = git('rev-parse', 'HEAD', cwd=tree).stdout.strip()
                push = git('push', 'origin', f'HEAD:refs/heads/{branch}', cwd=tree, check=False)
            finally:
                git('worktree', 'remove', '--force', str(tree), check=False)
        if push.returncode == 0: print(f'Published probe evidence as {sha} (attempt {attempt})'); return 0
        print(f'push attempt {attempt}/5 rejected:\n{push.stderr}', file=sys.stderr); time.sleep(2 * attempt)
    print('could not publish probe evidence', file=sys.stderr); return 1

if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('run', 'publish'): raise SystemExit(__doc__)
    sys.exit(run(sys.argv[2]) if sys.argv[1] == 'run' else publish(sys.argv[2]))
