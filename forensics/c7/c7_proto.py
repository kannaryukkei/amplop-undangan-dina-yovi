#!/usr/bin/env python3
"""B1-C7 prototype (option A). The engine file is NOT modified: _drawPocket is overridden in the browser only.
  python forensics/c7/c7_proto.py OUTDIR
Writes before/after frames, a contact sheet, metrics.json, and the full B1 check results WITH the override."""
import base64, io, json, os, runpy, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'qa'))
import _browser
from playwright.sync_api import sync_playwright

PATCH = """(() => {
const V=[[80,850],[120,877],[140,888],[160,906],[180,923],[200,940],[220,957],[240,974],[260,991],[280,1008],[300,1025],[320,1042],[340,1059],[360,1076],[380,1094],[400,1111],[420,1129],[440,1146],[460,1157],[480,1156],[500,1155],[540,1123],[580,1086],[620,1049],[660,1012],[700,975],[740,939],[780,902],[852,850]];
let held;
Object.defineProperty(window,'DZEnvelopeEngine',{configurable:true,get(){return held;},set(C){
  const p=C.prototype, orig=p._drawPocket;
  p._drawPocket=function(ctx,t){
    if(t<1.92||t>=7.15) return orig.call(this,ctx,t);
    ctx.save(); ctx.beginPath(); ctx.moveTo(V[0][0],V[0][1]);
    for(const [x,y] of V.slice(1)) ctx.lineTo(x,y);
    ctx.lineTo(900,1500); ctx.lineTo(60,1500); ctx.closePath(); ctx.clip();
    ctx.drawImage(this.assets.pocket,75,850,792,608); ctx.restore();
  };
  held=C;
}});
})();"""
RENDER = """async (t) => {
  if (!window.__e) {
    const c=document.createElement('canvas'); c.style.cssText='position:fixed;left:0;top:0;width:941px;height:1672px';
    document.body.appendChild(c); window.__e=new window.DZEnvelopeEngine(c,{assetBase:'assets/'}); await window.__e.preload();
  }
  window.__e.render(t); return window.__e.canvas.toDataURL('image/png');
}"""
TIMES = [1.90, 1.95, 2.00, 2.10, 2.20, 2.40, 2.50, 2.60, 2.72, 2.82, 3.05, 3.55, 4.40, 6.38, 7.15, 10.80]
FULL = [2.00, 2.10, 2.40, 2.72, 2.82, 4.40, 6.38, 7.15]
SHEET = [1.90, 2.00, 2.10, 2.20, 2.40, 2.72, 2.82, 3.05]
original_launch = _browser.launch

def patched_launch(pw):
    b = original_launch(pw); new_page = b.new_page
    def make(*a, **k):
        p = new_page(*a, **k); p.add_init_script(PATCH); return p
    b.new_page = make; return b

def render(launch):
    srv, base = _browser.serve(); frames, errs = {}, []
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
        p.on('pageerror', lambda e: errs.append(str(e)))
        p.goto(base + '/index.html'); p.wait_for_function('!!window.DZEnvelopeEngine', timeout=20000)
        for t in TIMES:
            url = p.evaluate(RENDER, t)
            frames[t] = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')
        b.close()
    srv.shutdown(); return frames, errs

def cream(im):
    a = np.asarray(im).astype(np.int16)[830:1175, 100:830]; r, g, bl = a[..., 0], a[..., 1], a[..., 2]
    return (r > 150) & (g > 125) & (bl > 90) & ((g - bl) > 10)

def measure(im):
    m = cream(im); cols = {}
    for x in (200, 300, 465, 640, 730):
        ys = np.flatnonzero(m[:, x - 100])
        cols[x] = [int(830 + ys[0]), int(830 + ys[-1])] if len(ys) else None
    return {'cream_px': int(m.sum()), 'columns_first_last': cols}

def main(outdir):
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    before, e0 = render(original_launch); after, e1 = render(patched_launch)
    rows = [{'t': t, 'before': measure(before[t]), 'after': measure(after[t]),
             'identical': bool(np.array_equal(np.asarray(before[t]), np.asarray(after[t])))} for t in TIMES]
    (out / 'metrics.json').write_text(json.dumps({'source_sha': os.environ.get('SOURCE_SHA'), 'page_errors': e0 + e1, 'rows': rows}, indent=1))
    for t in FULL: after[t].save(out / f'after_t{t:.2f}.jpg', quality=92)
    box = (40, 380, 900, 1240); w, h = 430, 430
    sheet = Image.new('RGB', (w * len(SHEET), h * 2), 'black')
    for i, t in enumerate(SHEET):
        for j, (label, fr) in enumerate((('before', before), ('after', after))):
            tile = fr[t].crop(box).resize((w, h), Image.LANCZOS); d = ImageDraw.Draw(tile)
            d.rectangle((0, 0, 110, 20), fill='black'); d.text((5, 5), f'{label} t={t:.2f}', fill='white')
            sheet.paste(tile, (i * w, j * h))
    sheet.save(out / 'contact_before_after.jpg', quality=85)
    # Full B1 checks against the override, to list exactly which existing gates the new shape breaks.
    _browser.launch = patched_launch
    tmp = ROOT / 'qa' / '_c7_tmp'; sys.argv = ['b1_checks.py', str(tmp)]
    try:
        runpy.run_path(str(ROOT / 'qa' / 'b1_checks.py'), run_name='__main__')
    except SystemExit:
        pass
    shutil.copy(ROOT / 'qa' / 'b1-results.json', out / 'b1-results-with-prototype.json')
    res = json.loads((out / 'b1-results-with-prototype.json').read_text())
    (out / 'gate_summary.json').write_text(json.dumps({'total': len(res['tests']),
        'failed': [r['name'] for r in res['tests'] if r['result'] != 'PASS']}, indent=1))

if __name__ == '__main__':
    main(sys.argv[1])
