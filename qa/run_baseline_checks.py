from pathlib import Path
import base64, json, subprocess
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "qa"
html = (ROOT / "dist" / "standalone.html").read_text(encoding="utf-8")
results = {"baseline": "R5", "tests": [], "viewports": [], "page_errors": []}

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    page.on("pageerror", lambda error: results["page_errors"].append(str(error)))
    page.set_content(html, wait_until="load")
    page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")

    page.evaluate("""() => {
      const stream = document.querySelector('#envelope-canvas').captureStream(24);
      const mime = MediaRecorder.isTypeSupported('video/webm;codecs=vp9') ? 'video/webm;codecs=vp9' : 'video/webm';
      const recorder = new MediaRecorder(stream, {mimeType:mime, videoBitsPerSecond:1600000});
      const chunks = [];
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      window.__r5Recorder = recorder; window.__r5Chunks = chunks; recorder.start(400);
    }""")
    page.locator("#open-button").click()
    page.wait_for_timeout(11000)
    state = page.evaluate("window.envelopeDemo.engine.state")
    results["tests"].append({"name":"full-playback", "result":"PASS" if state == "complete" else "FAIL", "state":state})

    page.evaluate("window.__r5Recorder.stop()")
    page.wait_for_function("window.__r5Recorder.state === 'inactive'")
    encoded = page.evaluate("""async () => {
      const blob = new Blob(window.__r5Chunks, {type:'video/webm'});
      const bytes = new Uint8Array(await blob.arrayBuffer());
      let value = '';
      for (let i = 0; i < bytes.length; i += 0x8000) value += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
      return btoa(value);
    }""")
    webm_path = QA / "R5-baseline-playback.webm"
    webm_path.write_bytes(base64.b64decode(encoded))
    mp4_path = QA / "R5-baseline-playback.mp4"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(webm_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(mp4_path)
    ], check=True)
    webm_path.unlink(missing_ok=True)
    results["playback"] = {"file":"qa/R5-baseline-playback.mp4", "capture":"Canvas captureStream + MediaRecorder", "bytes":mp4_path.stat().st_size}

    invariant = page.evaluate("""() => {
      const engine = window.envelopeDemo.engine;
      return {
        card:[engine.assets.card.width, engine.assets.card.height],
        extraction:[engine.sample(1.92).cardOffset, engine.sample(4.4).cardOffset, engine.sample(6.38).cardOffset],
        camera:[engine.sample(0).camScale, engine.sample(0.8).camScale],
        objectAngle:[engine.sample(0).objectAngle, engine.sample(0.8).objectAngle]
      };
    }""")
    results["invariants"] = invariant
    results["tests"] += [
        {"name":"rectangular-card", "result":"PASS" if invariant["card"] == [670,598] else "FAIL"},
        {"name":"continuous-card-extraction", "result":"PASS" if invariant["extraction"][0] > invariant["extraction"][1] > invariant["extraction"][2] else "FAIL"},
        {"name":"object-only-settle", "result":"PASS" if invariant["objectAngle"][0] != invariant["objectAngle"][1] and invariant["camera"][0] == invariant["camera"][1] else "FAIL"}
    ]
    page.close()

    for width, height in [(320,640),(390,844),(430,932),(768,1365),(1440,900)]:
        viewport_page = browser.new_page(viewport={"width":width,"height":height})
        viewport_page.set_content(html, wait_until="load")
        viewport_page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")
        overflow = viewport_page.evaluate("document.documentElement.scrollWidth > innerWidth || document.documentElement.scrollHeight > innerHeight")
        results["viewports"].append({"size":f"{width}x{height}","result":"FAIL" if overflow else "PASS","overflow":overflow})
        viewport_page.close()

    reduced = browser.new_page(viewport={"width":390,"height":844}, reduced_motion="reduce")
    reduced.set_content(html, wait_until="load")
    reduced.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")
    reduced.locator("#open-button").click()
    reduced.wait_for_timeout(100)
    reduced_state = reduced.evaluate("window.envelopeDemo.engine.state")
    results["tests"].append({"name":"reduced-motion", "result":"PASS" if reduced_state == "complete" else "FAIL", "state":reduced_state})
    reduced.close()
    browser.close()

results["all_pass"] = (
    not results["page_errors"]
    and all(test["result"] == "PASS" for test in results["tests"])
    and all(view["result"] == "PASS" for view in results["viewports"])
)
(QA / "baseline-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
print(json.dumps(results, indent=2))
