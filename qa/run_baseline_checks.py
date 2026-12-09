from pathlib import Path
import base64, json, subprocess
from playwright.sync_api import sync_playwright
import sys; sys.path.insert(0,str(Path(__file__).resolve().parent))
from _browser import launch
ROOT=Path(__file__).resolve().parents[1]; QA=ROOT/'qa'
html=(ROOT/'dist'/'standalone.html').read_text(encoding='utf-8'); results={'baseline':'R5','tests':[],'viewports':[],'page_errors':[]}
with sync_playwright() as pw:
    browser=launch(pw)
    page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2)
    page.on('pageerror',lambda error:results['page_errors'].append(str(error)))
    page.set_content(html,wait_until='load'); page.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")
    page.evaluate("""() => {const stream=document.querySelector('#envelope-canvas').captureStream(24);const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm';const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:1600000});const chunks=[];recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};window.__r5Recorder=recorder;window.__r5Chunks=chunks;recorder.start(400);}""")
    page.locator('#open-button').click(); page.wait_for_timeout(11000); state=page.evaluate('window.envelopeDemo.engine.state')
    results['tests'].append({'name':'full-playback','result':'PASS' if state=='complete' else 'FAIL','state':state})
    page.evaluate('window.__r5Recorder.stop()'); page.wait_for_function("window.__r5Recorder.state === 'inactive'")
    encoded=page.evaluate("""async()=>{const blob=new Blob(window.__r5Chunks,{type:'video/webm'});const bytes=new Uint8Array(await blob.arrayBuffer());let v='';for(let i=0;i<bytes.length;i+=0x8000)v+=String.fromCharCode(...bytes.subarray(i,i+0x8000));return btoa(v);}""")
    webm=QA/'R5-baseline-playback.webm'; webm.write_bytes(base64.b64decode(encoded)); mp4=QA/'R5-baseline-playback.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(webm),'-c:v','libx264','-preset','medium','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)],check=True)
    webm.unlink(missing_ok=True); results['playback']={'file':'qa/R5-baseline-playback.mp4','capture':'Canvas captureStream + MediaRecorder','bytes':mp4.stat().st_size}
    invariant=page.evaluate("""()=>{const e=window.envelopeDemo.engine;return{card:[e.assets.card.width,e.assets.card.height],extraction:[e.sample(1.92).cardOffset,e.sample(4.4).cardOffset,e.sample(6.38).cardOffset],camera:[e.sample(0).camScale,e.sample(.8).camScale],objectAngle:[e.sample(0).objectAngle,e.sample(.8).objectAngle]};}""")
    results['invariants']=invariant
    results['tests'] += [{'name':'rectangular-card','result':'PASS' if invariant['card']==[670,598] else 'FAIL'},{'name':'continuous-card-extraction','result':'PASS' if invariant['extraction'][0]>invariant['extraction'][1]>invariant['extraction'][2] else 'FAIL'},{'name':'object-only-settle','result':'PASS' if invariant['objectAngle'][0]!=invariant['objectAngle'][1] and invariant['camera'][0]==invariant['camera'][1] else 'FAIL'}]
    page.close()
    for w,h in [(320,640),(390,844),(430,932),(768,1365),(1440,900)]:
        q=browser.new_page(viewport={'width':w,'height':h}); q.set_content(html,wait_until='load'); q.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")
        overflow=q.evaluate('document.documentElement.scrollWidth>innerWidth || document.documentElement.scrollHeight>innerHeight')
        results['viewports'].append({'size':f'{w}x{h}','result':'FAIL' if overflow else 'PASS','overflow':overflow}); q.close()
    reduced=browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce'); reduced.set_content(html,wait_until='load'); reduced.wait_for_function("window.envelopeDemo && window.envelopeDemo.engine && window.envelopeDemo.engine.state !== 'loading'")
    reduced.locator('#open-button').click(); reduced.wait_for_timeout(100); state=reduced.evaluate('window.envelopeDemo.engine.state')
    results['tests'].append({'name':'reduced-motion','result':'PASS' if state=='complete' else 'FAIL','state':state}); reduced.close(); browser.close()
results['all_pass']=not results['page_errors'] and all(x['result']=='PASS' for x in results['tests']) and all(x['result']=='PASS' for x in results['viewports'])
(QA/'baseline-results.json').write_text(json.dumps(results,indent=2),encoding='utf-8'); print(json.dumps(results,indent=2))
