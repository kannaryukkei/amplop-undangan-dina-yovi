from pathlib import Path
import base64, contextlib, hashlib, json, os, subprocess, traceback
from playwright.sync_api import sync_playwright
import sys; sys.path.insert(0,str(Path(__file__).resolve().parent))
from _browser import launch
ROOT=Path(__file__).resolve().parents[1]; QA=ROOT/'qa'
# B1 output only. The Milestone A / R5 files (qa/baseline-results.json, qa/R5-baseline-playback.mp4) are never written.
OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'dist'/'b1-evidence'; OUT.mkdir(parents=True,exist_ok=True)
RESULTS=OUT/'baseline-results.json'; webm=OUT/'B1-current-playback.webm'; mp4=OUT/'B1-current-playback.mp4'
for stale in (RESULTS,webm,mp4): stale.unlink(missing_ok=True)
def git_head():
    try: return subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError): return None
results={'milestone':'B1','runner':'qa/run_baseline_checks.py','source_sha':os.environ.get('SOURCE_SHA') or git_head(),'run_url':os.environ.get('RUN_URL','local'),'standalone_sha256':None,'tests':[],'viewports':[],'page_errors':[],'console_errors':[]}
def watch(pg):
    pg.on('pageerror',lambda error:results['page_errors'].append(str(error)))
    pg.on('console',lambda m:results['console_errors'].append(m.text) if m.type=='error' else None)
    return pg
# captureStream timestamps are irregular, so the MP4 is resampled to a constant rate; without it ffmpeg muxed it at 1000 fps.
# Duration must cover the 10.8 s timeline (0.3 s slack); 15 s rejects a runaway recording.
VIDEO_FPS=24; VIDEO_MIN_S=10.5; VIDEO_MAX_S=15.0
def probe(path):
    out=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-count_packets','-show_entries','stream=r_frame_rate,avg_frame_rate,nb_read_packets:format=duration','-of','json',str(path)],capture_output=True,text=True,check=True).stdout
    return json.loads(out)
# The report is written even when the run crashes, so a crash is recorded as a failure of THIS run.
@contextlib.contextmanager
def report():
    try: yield
    except Exception as exc:
        results['error']=f'{type(exc).__name__}: {exc}'; traceback.print_exc()
    finally:
        results['all_pass']='error' not in results and not results['page_errors'] and all(x['result']=='PASS' for x in results['tests']+results['viewports'])
        RESULTS.write_text(json.dumps(results,indent=2),encoding='utf-8'); print(json.dumps(results,indent=2))

# The engine starts in state 'idle' and only becomes 'ready' once preload() has resolved; index.html then enables #open-button.
# Waiting for `state !== 'loading'` is satisfied immediately by 'idle' (the engine never uses 'loading'), so the page is waited on
# for the real ready state AND the enabled button. The button is never force-clicked.
READY_TIMEOUT_MS=60000
READY_JS="""() => {const d=window.envelopeDemo,b=document.getElementById('open-button');return !!(d&&d.engine&&d.engine.state==='ready'&&b&&!b.disabled);}"""
DIAG_JS="""() => {const d=window.envelopeDemo,b=document.getElementById('open-button'),h=document.getElementById('hint');return{demo:!!d,state:d&&d.engine?d.engine.state:null,buttonDisabled:b?b.disabled:null,hint:h?h.textContent:null};}"""
def wait_ready(pg,label):
    try:
        pg.wait_for_function(READY_JS,timeout=READY_TIMEOUT_MS)
    except Exception as exc:
        try: info=json.dumps(pg.evaluate(DIAG_JS))
        except Exception as inner: info='diagnostics unavailable: '+str(inner)
        info+=f"; console errors: {results['console_errors'][-3:]}"
        raise RuntimeError(f'[{label}] engine did not reach ready (preload resolved and open button enabled) within {READY_TIMEOUT_MS} ms; {info}') from exc

# Current B1 settle invariant: camera static, only the envelope moves. Detection gates, not fidelity gates (mean abs RGBA diff, t=0 vs .78).
# Measured with Chromium at 390x844@2x and 1440x900@1x, intact engine vs deliberately broken ones:
#  wallTop : intact 0.0000; background drifting 1 scene px 1.59-1.63; 0.5% zoom 3.2-3.5          -> must be < 0.5
#  envelope: intact 4.48-5.55; mesh not moving (seal path still run) 0.99-1.28; frozen 0.16      -> must be > 2.0
SETTLE_WALL_MAX=0.5; SETTLE_ENVELOPE_MIN=2.0
SETTLE_JS="""()=>{
 const e=window.envelopeDemo.engine,s0=e.sample(0),sm=e.sample(.4),s1=e.sample(.78),id=[1,0,0,0,1,0,0,0,1],h1=e._settleHomography(1),h0=e._settleHomography(0);
 const hd=(a,b)=>Math.max(...a.map((v,i)=>Math.abs(v-b[i]))),c=e.canvas,g=c.getContext('2d');
 const grab=(t,y0,y1)=>{e.render(t);const top=Math.floor(c.height*y0),n=Math.floor(c.height*y1)-top;return g.getImageData(0,top,c.width,n).data;};
 const mad=(a,b)=>{let s=0;for(let i=0;i<a.length;i++)s+=Math.abs(a[i]-b[i]);return s/a.length;};
 const wallA=grab(0,0,.35),wallB=grab(.78,0,.35),envA=grab(0,.5,.85),envB=grab(.78,.5,.85);
 return{settle:[s0.settle,sm.settle,s1.settle],camera:[s0.camScale,s1.camScale],cameraPos:[[s0.camX,s0.camY],[s1.camX,s1.camY]],
  homographyIdentityErrorSettled:hd(h1,id),homographyDeltaAtStart:hd(h0,h1),renderMeanAbsDiff:{wallTop:mad(wallA,wallB),envelope:mad(envA,envB)}};
}"""
with report(), sync_playwright() as pw:
    html_bytes=(ROOT/'dist'/'standalone.html').read_bytes(); html=html_bytes.decode('utf-8'); results['standalone_sha256']=hashlib.sha256(html_bytes).hexdigest()
    browser=launch(pw)
    page=watch(browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2))
    page.set_content(html,wait_until='load'); wait_ready(page,'playback 390x844')
    page.evaluate("""() => {const stream=document.querySelector('#envelope-canvas').captureStream(24);const mime=MediaRecorder.isTypeSupported('video/webm;codecs=vp9')?'video/webm;codecs=vp9':'video/webm';const recorder=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:1600000});const chunks=[];recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};window.__r5Recorder=recorder;window.__r5Chunks=chunks;recorder.start(400);}""")
    page.locator('#open-button').click(); page.wait_for_timeout(11000); state=page.evaluate('window.envelopeDemo.engine.state')
    results['tests'].append({'name':'full-playback','result':'PASS' if state=='complete' else 'FAIL','state':state})
    page.evaluate('window.__r5Recorder.stop()'); page.wait_for_function("window.__r5Recorder.state === 'inactive'")
    encoded=page.evaluate("""async()=>{const blob=new Blob(window.__r5Chunks,{type:'video/webm'});const bytes=new Uint8Array(await blob.arrayBuffer());let v='';for(let i=0;i<bytes.length;i+=0x8000)v+=String.fromCharCode(...bytes.subarray(i,i+0x8000));return btoa(v);}""")
    webm.write_bytes(base64.b64decode(encoded))
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(webm),'-vf',f'fps={VIDEO_FPS}','-c:v','libx264','-preset','medium','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)],check=True)
    captured=int(probe(webm)['streams'][0]['nb_read_packets']); webm.unlink(missing_ok=True)
    info=probe(mp4); stream=info['streams'][0]; duration=float(info['format']['duration']); rate=f'{VIDEO_FPS}/1'
    results['playback']={'file':mp4.name,'capture':'Canvas captureStream + MediaRecorder','bytes':mp4.stat().st_size,'duration_s':duration,'r_frame_rate':stream['r_frame_rate'],'avg_frame_rate':stream['avg_frame_rate'],'frames':int(stream['nb_read_packets']),'captured_frames':captured}
    video_ok=stream['r_frame_rate']==rate and stream['avg_frame_rate']==rate and VIDEO_MIN_S<=duration<=VIDEO_MAX_S
    results['tests'].append({'name':'playback-video-valid','result':'PASS' if video_ok else 'FAIL'})
    invariant=page.evaluate("""()=>{const e=window.envelopeDemo.engine;return{card:[e.assets.card.width,e.assets.card.height],extraction:[e.sample(1.92).cardOffset,e.sample(4.4).cardOffset,e.sample(6.38).cardOffset]};}""")
    settle=page.evaluate(SETTLE_JS); invariant.update(settle)
    results['invariants']=invariant
    sv=settle['settle']
    settle_ok=(abs(sv[0])<1e-9 and abs(sv[2]-1)<1e-9 and 0<sv[1]<1
               and settle['camera'][0]==settle['camera'][1] and settle['cameraPos'][0]==settle['cameraPos'][1]
               and settle['homographyIdentityErrorSettled']<1e-6 and settle['homographyDeltaAtStart']>1e-3
               and settle['renderMeanAbsDiff']['envelope']>SETTLE_ENVELOPE_MIN and settle['renderMeanAbsDiff']['wallTop']<SETTLE_WALL_MAX)
    results['tests'] += [{'name':'rectangular-card','result':'PASS' if invariant['card']==[670,598] else 'FAIL'},{'name':'continuous-card-extraction','result':'PASS' if invariant['extraction'][0]>invariant['extraction'][1]>invariant['extraction'][2] else 'FAIL'},{'name':'object-only-settle','result':'PASS' if settle_ok else 'FAIL'}]
    page.close()
    for w,h in [(320,640),(390,844),(430,932),(768,1365),(1440,900)]:
        q=watch(browser.new_page(viewport={'width':w,'height':h})); q.set_content(html,wait_until='load'); wait_ready(q,f'viewport {w}x{h}')
        overflow=q.evaluate('document.documentElement.scrollWidth>innerWidth || document.documentElement.scrollHeight>innerHeight')
        results['viewports'].append({'size':f'{w}x{h}','result':'FAIL' if overflow else 'PASS','overflow':overflow}); q.close()
    reduced=watch(browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')); reduced.set_content(html,wait_until='load'); wait_ready(reduced,'reduced-motion 390x844')
    reduced.locator('#open-button').click(); reduced.wait_for_timeout(100); state=reduced.evaluate('window.envelopeDemo.engine.state')
    results['tests'].append({'name':'reduced-motion','result':'PASS' if state=='complete' else 'FAIL','state':state}); reduced.close(); browser.close()
# report() has already written the evidence; the exit code makes the CI step fail for real.
sys.exit(0 if results['all_pass'] else 1)
