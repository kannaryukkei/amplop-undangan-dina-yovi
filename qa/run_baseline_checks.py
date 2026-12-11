from pathlib import Path
import base64, contextlib, hashlib, json, os, subprocess, tempfile, time, traceback
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
import sys; sys.path.insert(0,str(Path(__file__).resolve().parent))
from _browser import launch
ROOT=Path(__file__).resolve().parents[1]; QA=ROOT/'qa'
# B1 output only. The Milestone A / R5 files (qa/baseline-results.json, qa/R5-baseline-playback.mp4) are never written.
OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/'dist'/'b1-evidence'; OUT.mkdir(parents=True,exist_ok=True)
RESULTS=OUT/'baseline-results.json'; mp4=OUT/'B1-current-playback.mp4'
for stale in (RESULTS,OUT/'B1-current-playback.webm',mp4): stale.unlink(missing_ok=True)
def git_head():
    try: return subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip()
    except (OSError,subprocess.CalledProcessError): return None
results={'milestone':'B1','runner':'qa/run_baseline_checks.py','source_sha':os.environ.get('SOURCE_SHA') or git_head(),'run_url':os.environ.get('RUN_URL','local'),'standalone_sha256':None,'tests':[],'viewports':[],'page_errors':[],'console_errors':[]}
def watch(pg):
    pg.on('pageerror',lambda error:results['page_errors'].append(str(error)))
    pg.on('console',lambda m:results['console_errors'].append(m.text) if m.type=='error' else None)
    return pg
# The MP4 is encoded from a deterministic PNG sequence, so source timestamps do
# not depend on MediaRecorder or browser frame-delivery timing.
VIDEO_FPS=24; VIDEO_MIN_S=10.5; VIDEO_MAX_S=15.0
VIDEO_DURATION_S=10.8; VIDEO_SOURCE_FRAME_COUNT=260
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
PLAYBACK_CLOCK_JS="""() => {
 const e=window.envelopeDemo.engine;
 const clock=window.__baselinePlaybackClock={startPerfMs:null,startWallMs:null,finishPerfMs:null,finishWallMs:null};
 const play=e.play,finish=e.finish;
 e.play=function(...args){if(clock.startPerfMs===null){clock.startPerfMs=performance.now();clock.startWallMs=Date.now();}return play.apply(this,args);};
 e.finish=function(...args){if(clock.finishPerfMs===null){clock.finishPerfMs=performance.now();clock.finishWallMs=Date.now();}return finish.apply(this,args);};
}"""
with report(), sync_playwright() as pw:
    html_bytes=(ROOT/'dist'/'standalone.html').read_bytes(); html=html_bytes.decode('utf-8'); results['standalone_sha256']=hashlib.sha256(html_bytes).hexdigest()
    browser=launch(pw)
    page=watch(browser.new_page(viewport={'width':390,'height':844},device_scale_factor=2))
    page.set_content(html,wait_until='load'); wait_ready(page,'playback 390x844')
    page.evaluate(PLAYBACK_CLOCK_JS)
    playback_wait_start=time.perf_counter(); playback_wait_error=None
    page.locator('#open-button').click()
    try:
        page.wait_for_function("window.envelopeDemo.engine.state === 'complete'",timeout=30000)
    except PlaywrightTimeoutError as exc:
        playback_wait_error=str(exc)
    playback_observed_elapsed=time.perf_counter()-playback_wait_start
    state=page.evaluate('window.envelopeDemo.engine.state')
    playback_clock=page.evaluate('window.__baselinePlaybackClock')
    engine_playback_elapsed=(playback_clock['finishPerfMs']-playback_clock['startPerfMs'])/1000 if playback_clock['startPerfMs'] is not None and playback_clock['finishPerfMs'] is not None else None
    engine_playback_wall_elapsed=(playback_clock['finishWallMs']-playback_clock['startWallMs'])/1000 if playback_clock['startWallMs'] is not None and playback_clock['finishWallMs'] is not None else None
    results['actual_playback']={'completion_state':state,'engine_elapsed_s':round(engine_playback_elapsed,4) if engine_playback_elapsed is not None else None,
                                'engine_wall_elapsed_s':round(engine_playback_wall_elapsed,4) if engine_playback_wall_elapsed is not None else None,
                                'observed_wall_elapsed_s':round(playback_observed_elapsed,4),'wait_error':playback_wait_error}
    playback_ok=(state=='complete' and engine_playback_elapsed is not None and engine_playback_wall_elapsed is not None and playback_wait_error is None)
    results['tests'].append({'name':'full-playback','result':'PASS' if playback_ok else 'FAIL','state':state,
                             'engine_elapsed_s':round(engine_playback_elapsed,4) if engine_playback_elapsed is not None else None,
                             'observed_wall_elapsed_s':round(playback_observed_elapsed,4),'wait_error':playback_wait_error})

    # Generate evidence independently from real playback on a fresh page. Every
    # PNG corresponds to a fixed engine timeline sample, including both endpoints.
    video_page=watch(browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1))
    video_page.set_content(html,wait_until='load'); wait_ready(video_page,'deterministic video capture 390x844')
    source_canvas_size=video_page.evaluate("() => {const c=document.querySelector('#envelope-canvas');return[c.width,c.height];}")
    sample_timestamps=[VIDEO_DURATION_S*i/(VIDEO_SOURCE_FRAME_COUNT-1) for i in range(VIDEO_SOURCE_FRAME_COUNT)]
    sampling_hash=hashlib.sha256('\n'.join(f'{t:.12f}' for t in sample_timestamps).encode('ascii')).hexdigest()
    with tempfile.TemporaryDirectory(prefix='B1-frame-sequence-',dir=str(OUT)) as frames_tmp:
        frames_dir=Path(frames_tmp)
        for index,t in enumerate(sample_timestamps):
            data_url=video_page.evaluate("""t=>{const e=window.envelopeDemo.engine;e.render(t);return e.canvas.toDataURL('image/png');}""",t)
            header,payload=data_url.split(',',1)
            if not header.startswith('data:image/png;base64'):
                raise RuntimeError(f'Frame {index} was not exported as a PNG data URL.')
            (frames_dir/f'frame_{index:04d}.png').write_bytes(base64.b64decode(payload))
        source_frames=sorted(frames_dir.glob('frame_*.png'))
        source_frames_ok=len(source_frames)==VIDEO_SOURCE_FRAME_COUNT and all(path.stat().st_size>0 for path in source_frames)
        ffmpeg_command=['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(VIDEO_FPS),'-start_number','0',
                        '-i',(frames_dir/'frame_%04d.png').as_posix(),'-frames:v',str(VIDEO_SOURCE_FRAME_COUNT),
                        '-c:v','libx264','-preset','medium','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart',str(mp4)]
        ffmpeg_result=subprocess.run(ffmpeg_command,capture_output=True,text=True)
        if ffmpeg_result.returncode:
            raise RuntimeError(f'FFmpeg deterministic image-sequence encode failed: {ffmpeg_result.stderr.strip()}')
    video_page.close()
    info=probe(mp4); stream=info['streams'][0]; duration=float(info['format']['duration']); rate=f'{VIDEO_FPS}/1'; mp4_frame_count=int(stream['nb_read_packets'])
    decode_result=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-i',str(mp4),'-f','null','-'],capture_output=True,text=True)
    video_decodes=decode_result.returncode==0
    results['playback']={'file':mp4.name,'capture_method':'deterministic engine.render(t) PNG image sequence',
                         'bytes':mp4.stat().st_size,'source_frame_count':len(source_frames),'source_timestamps_sha256':sampling_hash,
                         'source_canvas_size':source_canvas_size,
                         'source_sampling_rule':'10.8 * frame_index / (frame_count - 1)',
                         'source_start_timestamp_s':sample_timestamps[0],'source_end_timestamp_s':sample_timestamps[-1],
                         'output_frame_rate_fps':VIDEO_FPS,'duration_s':duration,'output_duration_s':duration,
                         'r_frame_rate':stream['r_frame_rate'],'avg_frame_rate':stream['avg_frame_rate'],
                         'mp4_frame_count':mp4_frame_count,'actual_playback_elapsed_s':results['actual_playback']['engine_elapsed_s'],
                         'actual_playback_wall_elapsed_s':results['actual_playback']['engine_wall_elapsed_s'],
                         'actual_playback_completion_state':state,'ffmpeg_decode_ok':video_decodes}
    video_ok=(source_frames_ok and len(sample_timestamps)==VIDEO_SOURCE_FRAME_COUNT
              and sample_timestamps[0]==0.0 and sample_timestamps[-1]==VIDEO_DURATION_S
              and stream['r_frame_rate']==rate and stream['avg_frame_rate']==rate
              and VIDEO_MIN_S<=duration<=VIDEO_MAX_S and mp4_frame_count==VIDEO_SOURCE_FRAME_COUNT)
    results['tests'].append({'name':'playback-video-valid','result':'PASS' if video_ok else 'FAIL'})
    results['tests'].append({'name':'playback-video-decodes','result':'PASS' if video_decodes else 'FAIL',
                             'stderr':decode_result.stderr[-1000:] if not video_decodes else ''})
    invariant=page.evaluate("""()=>{const e=window.envelopeDemo.engine;return{card:[e.assets.card.width,e.assets.card.height],extraction:[e.sample(1.92).cardOffset,e.sample(4.4).cardOffset,e.sample(6.38).cardOffset]};}""")
    settle=page.evaluate(SETTLE_JS); invariant.update(settle)
    results['invariants']=invariant
    sv=settle['settle']
    settle_ok=(abs(sv[0])<1e-9 and abs(sv[2]-1)<1e-9 and 0<sv[1]<1
               and settle['camera'][0]==settle['camera'][1] and settle['cameraPos'][0]==settle['cameraPos'][1]
               and settle['homographyIdentityErrorSettled']<1e-6 and settle['homographyDeltaAtStart']>1e-3
               and settle['renderMeanAbsDiff']['envelope']>SETTLE_ENVELOPE_MIN and settle['renderMeanAbsDiff']['wallTop']<SETTLE_WALL_MAX)
    results['tests'] += [{'name':'rectangular-card','result':'PASS' if invariant['card']==[684,598] else 'FAIL'},{'name':'continuous-card-extraction','result':'PASS' if invariant['extraction'][0]>invariant['extraction'][1]>invariant['extraction'][2] else 'FAIL'},{'name':'object-only-settle','result':'PASS' if settle_ok else 'FAIL'}]
    page.close()
    for w,h in [(320,640),(390,844),(430,932),(768,1365),(1440,900)]:
        q=watch(browser.new_page(viewport={'width':w,'height':h})); q.set_content(html,wait_until='load'); wait_ready(q,f'viewport {w}x{h}')
        overflow=q.evaluate('document.documentElement.scrollWidth>innerWidth || document.documentElement.scrollHeight>innerHeight')
        results['viewports'].append({'size':f'{w}x{h}','result':'FAIL' if overflow else 'PASS','overflow':overflow}); q.close()
    reduced=watch(browser.new_page(viewport={'width':390,'height':844},reduced_motion='reduce')); reduced.set_content(html,wait_until='load'); wait_ready(reduced,'reduced-motion 390x844')
    reduced.locator('#open-button').click(); reduced.wait_for_timeout(100); state=reduced.evaluate('window.envelopeDemo.engine.state')
    results['tests'].append({'name':'reduced-motion','result':'PASS' if state=='complete' else 'FAIL','state':state}); reduced.close(); browser.close()
    errors_ok=not results['page_errors'] and not results['console_errors']
    results['tests'].append({'name':'browser-console-errors','result':'PASS' if errors_ok else 'FAIL',
                             'page_errors':results['page_errors'],'console_errors':results['console_errors']})
# report() has already written the evidence; the exit code makes the CI step fail for real.
sys.exit(0 if results['all_pass'] else 1)
