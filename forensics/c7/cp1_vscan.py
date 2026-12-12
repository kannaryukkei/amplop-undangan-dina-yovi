"""Task B1-C7 CP1 forensic scan (READ-ONLY, renders the real engine at native 941x1672).
Usage (repo root):  python3 forensics/c7/cp1_vscan.py
Prints, per time t: flap progress, flap angle/pi, card offset, pocket-profile progress, and the cream-paper
lower edge (bottom y) at seven columns plus the paper top at x=465. Rows t<=2.12 at x=465 are polluted by the
attached/falling gold seal (cream-ish pixels) and must be ignored for x=465.
Cream metric = qa/b1_checks.py::card_column_bounds colour rule (r>150,g>125,b>90,g-b>10)."""
import sys, json, io, base64
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'qa'))
from _browser import launch, serve
PAGE = """async (t)=>{if(!window.__e){const c=document.createElement('canvas');c.style.cssText='position:fixed;left:0;top:0;width:941px;height:1672px';document.body.appendChild(c);window.__e=new window.DZEnvelopeEngine(c,{assetBase:'assets/'});await window.__e.preload();}
window.__e.render(t);const e=window.__e,s=e.sample(t);return [e.canvas.toDataURL('image/png'),{flap:s.flap,theta:s.flapAngle,cardOffset:s.cardOffset,prog:s.pocketProfileProgress,lipC:e._pocketLip(t).center}];}"""
dec = lambda u: np.asarray(Image.open(io.BytesIO(base64.b64decode(u.split(',')[1]))).convert('RGB')).astype(int)
COLS = [140, 200, 300, 465, 640, 730, 790]
TIMES = [1.9, 2.0, 2.1, 2.12, 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.72, 2.76, 2.82, 2.9, 3.0, 3.1, 3.3, 3.55, 4.0, 4.4, 5.0, 6.38]

def col_bounds(a, x):
    c = a[700:1100, x]
    m = (c[:, 0] > 150) & (c[:, 1] > 125) & (c[:, 2] > 90) & ((c[:, 1] - c[:, 2]) > 10)
    ys = np.flatnonzero(m)
    return None if not len(ys) else (int(700 + ys.min()), int(700 + ys.max()))

def main():
    srv, base = serve(ROOT); rows = []
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 941, 'height': 1672}, device_scale_factor=1)
        p.goto(base + '/index.html'); p.wait_for_function("() => !!window.DZEnvelopeEngine")
        for t in TIMES:
            u, st = p.evaluate(PAGE, t); a = dec(u)
            bots = {x: col_bounds(a, x) for x in COLS}
            vd = bots[465][1] - bots[200][1] if bots[465] and bots[200] else None
            rows.append((t, st, bots, vd))
        b.close()
    srv.shutdown()
    print('t flap theta/pi cardOff prog | bottom@' + ','.join(map(str, COLS)) + ' | top@465 | V(465-200)')
    for t, st, bots, vd in rows:
        print(f"{t:.2f} {st['flap']:.3f} {st['theta']/3.14159265:.3f} {st['cardOffset']:.1f} {st['prog']:.3f} | "
              + ' '.join(str(bots[x][1] if bots[x] else '-') for x in COLS) + f" | {bots[465][0] if bots[465] else '-'} | {vd}")

if __name__ == '__main__':
    main()
