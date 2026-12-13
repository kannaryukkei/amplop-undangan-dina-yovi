"""Generate final integrated visual review package: 8-keyframe sheet, 6-7s strip, Ref08 comparison, and 30 FPS playback."""
import base64
import shutil
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa._browser import launch, serve

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "qa/evidence/owner-visual-correction/final"
OUT.mkdir(parents=True, exist_ok=True)
ART = Path(r"C:\Users\Aman Nauli\.gemini\antigravity\brain\b3630790-d724-4f2e-ba8a-681874dd4c60")

KEYFRAMES = [
    ("01", 0.00, "01.webp"),
    ("02", 0.78, "02.webp"),
    ("03", 1.90, "03.webp"),
    ("04", 2.10, "04.webp"),
    ("05", 2.40, "05.webp"),
    ("06 (retimed)", 5.05, "06.webp"),
    ("07", 7.15, "07.webp"),
    ("08", 10.80, "08.webp"),
]
SHADING_TS = [5.70, 6.00, 6.38, 6.75, 7.00, 7.30]


def dec(b64):
    return cv2.cvtColor(cv2.imdecode(np.frombuffer(base64.b64decode(b64), np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)


def main():
    srv, url = serve(ROOT)
    try:
        with sync_playwright() as p:
            browser = launch(p)
            page = browser.new_page(viewport={"width": 941, "height": 1672}, device_scale_factor=1)
            page.goto(f"{url}/index.html", wait_until="networkidle")
            page.evaluate(
                """async () => {
                const c = document.createElement('canvas');
                c.width = 941; c.height = 1672;
                c.style.cssText = 'position:fixed;inset:0;width:941px;height:1672px;z-index:99999';
                document.body.innerHTML = '';
                document.body.appendChild(c);
                window.__c = c;
                window.__e = new DZEnvelopeEngine(c);
                await window.__e.preload();
                await window.__e._deferredAssetsPromise;
                cancelAnimationFrame(window.__e._ambientRaf); window.__e._ambientRaf = 0;
            }"""
            )

            # 1. 8-keyframe sheet (at ambientTime=0 for clean keyframe fidelity)
            tw, th = 220, 391
            sheet = Image.new("RGB", (tw * 8, th * 2 + 64), (24, 18, 16))
            dr = ImageDraw.Draw(sheet)
            eng08 = None
            for idx, (lbl, t, ref_name) in enumerate(KEYFRAMES):
                ref_rgb = cv2.cvtColor(cv2.imread(str(ROOT / "reference" / ref_name)), cv2.COLOR_BGR2RGB)
                b64 = page.evaluate(
                    "(t) => { cancelAnimationFrame(window.__e._ambientRaf); window.__e._ambientRaf=0; window.__e.seek(t, 0); return window.__c.toDataURL('image/png').split(',')[1]; }",
                    t,
                )
                eng_rgb = dec(b64)
                if ref_name == "08.webp":
                    eng08 = eng_rgb
                sheet.paste(Image.fromarray(ref_rgb).resize((tw, th), Image.Resampling.LANCZOS), (idx * tw, 32))
                sheet.paste(Image.fromarray(eng_rgb).resize((tw, th), Image.Resampling.LANCZOS), (idx * tw, 32 + th + 32))
                dr.text((idx * tw + 8, 8), f"Ref {lbl}", fill=(235, 200, 140))
                dr.text((idx * tw + 8, 32 + th + 8), f"Engine t={t:.2f}s", fill=(230, 240, 230))
            sheet.save(OUT / "final_8_keyframes_vs_refs.png")

            # 2. Ref08 comparison
            ref08 = cv2.cvtColor(cv2.imread(str(ROOT / "reference/08.webp")), cv2.COLOR_BGR2RGB)
            diff08 = np.clip(np.abs(eng08.astype(np.int16) - ref08.astype(np.int16)) * 4, 0, 255).astype(np.uint8)
            r8w, r8h = 360, 640
            r8img = Image.new("RGB", (r8w * 3, r8h + 36), (24, 18, 16))
            r8d = ImageDraw.Draw(r8img)
            for i, (lbl, im) in enumerate([("Reference 08", ref08), ("Final Engine (t=10.80s)", eng08), ("Diff x4", diff08)]):
                r8img.paste(Image.fromarray(im).resize((r8w, r8h), Image.Resampling.LANCZOS), (i * r8w, 36))
                r8d.text((i * r8w + 10, 10), lbl, fill=(245, 232, 210))
            r8img.save(OUT / "final_ref08_comparison.png")

            # 3. 6-7s shading strip
            sw, sh = 240, 426
            sstrip = Image.new("RGB", (sw * len(SHADING_TS), sh + 36), (24, 18, 16))
            sd = ImageDraw.Draw(sstrip)
            for idx, t in enumerate(SHADING_TS):
                b64 = page.evaluate(
                    "(t) => { cancelAnimationFrame(window.__e._ambientRaf); window.__e._ambientRaf=0; window.__e.seek(t, t+0.5); return window.__c.toDataURL('image/png').split(',')[1]; }",
                    t,
                )
                sstrip.paste(Image.fromarray(dec(b64)).resize((sw, sh), Image.Resampling.LANCZOS), (idx * sw, 36))
                sd.text((idx * sw + 8, 10), f"t={t:.2f}s", fill=(245, 232, 210))
            sstrip.save(OUT / "final_6_7s_shading_strip.png")

            # 4. Copy Stage E 30fps playback as final playback
            shutil.copy2(ROOT / "qa/evidence/owner-visual-correction/stage-e/playback_stage_e_30fps.mp4", OUT / "playback_final_30fps.mp4")
            shutil.copy2(OUT / "playback_final_30fps.mp4", ART / "playback_final_30fps.mp4")
            shutil.copy2(OUT / "final_8_keyframes_vs_refs.png", ART / "final_8_keyframes_vs_refs.png")
            shutil.copy2(ROOT / "qa/evidence/owner-visual-correction/stage-e/stage_e_ambient_comparison.png", ART / "stage_e_ambient_comparison.png")
            browser.close()
    finally:
        srv.shutdown()
    print("Final visual review package generated.")


if __name__ == "__main__":
    main()
