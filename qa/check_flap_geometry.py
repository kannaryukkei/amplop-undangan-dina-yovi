"""Regression test: the flap MUST actually paint pixels at known positions.
Guards against the affine() coefficient bug that made the flap invisible (milestone A finding).
Renders the flap alone onto a keyed scratch canvas via the real engine and asserts coverage."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _browser import launch, serve

JS = """() => {
  const e = window.envelopeDemo.engine, key = [0, 255, 0];
  const probe = (theta, pts) => {
    const c = document.createElement('canvas'); c.width = 941; c.height = 1672;
    const x = c.getContext('2d'); x.fillStyle = 'rgb(0,255,0)'; x.fillRect(0, 0, 941, 1672);
    e._drawFlap(x, theta);
    return pts.map(([px, py]) => { const d = x.getImageData(px, py, 1, 1).data; return !(d[0] === 0 && d[1] === 255 && d[2] === 0); });
  };
  return {
    closed: probe(0, [[465, 900], [465, 1100], [200, 830], [730, 830]]),      // flap-front covers upper pocket V
    open:   probe(Math.PI * .995, [[465, 520], [465, 700], [300, 790], [630, 790]]), // flap-back stands above the hinge
    outsideClosed: probe(0, [[100, 1100], [850, 1100]]),                       // must stay empty outside the V
    outsideOpen:   probe(Math.PI * .995, [[100, 600], [850, 600]])
  };
}"""

def main():
    srv, base = serve()
    with sync_playwright() as pw:
        b = launch(pw); p = b.new_page(viewport={'width': 470, 'height': 835})
        p.goto(base + '/index.html')
        p.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine.state === 'ready'", timeout=20000)
        r = p.evaluate(JS); b.close()
    srv.shutdown()
    ok = all(r['closed']) and all(r['open']) and not any(r['outsideClosed']) and not any(r['outsideOpen'])
    print(json.dumps({'name': 'flap-geometry', 'result': 'PASS' if ok else 'FAIL', **r}))
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
