"""Deterministic frame capture of the REAL engine (seek + canvas screenshot) -- not a screenshot slideshow of
reference images. Usage:
  python qa/capture_frames.py OUT_DIR 0,0.9,2.4,6.5,10.8 [WIDTHxHEIGHT]
Writes OUT_DIR/t_SS.SS.png and prints page/console errors as JSON. Exit code 1 if any page error occurred."""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _browser import launch, serve

def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    times = [float(x) for x in sys.argv[2].split(',')]
    vw, vh = (int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '470x835').split('x'))
    srv, base = serve()
    errors = []
    with sync_playwright() as pw:
        browser = launch(pw)
        page = browser.new_page(viewport={'width': vw, 'height': vh}, device_scale_factor=1)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
        page.goto(base + '/index.html')
        page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine.state === 'ready'", timeout=20000)
        page.add_style_tag(content='.controls,.replay-button{display:none!important}')
        for t in times:
            page.evaluate(f'window.envelopeDemo.engine.seek({t})')
            page.wait_for_timeout(60)
            page.locator('#envelope-canvas').screenshot(path=str(out / f't_{t:05.2f}.png'))
        browser.close()
    srv.shutdown()
    print(json.dumps({'errors': errors, 'frames': len(times)}))
    sys.exit(1 if errors else 0)

if __name__ == '__main__':
    main()
