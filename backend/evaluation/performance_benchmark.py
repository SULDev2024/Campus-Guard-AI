"""Bounded loopback HTTP and real WebSocket measurements."""
import asyncio,json,platform,sys,os,subprocess,socket,time,urllib.request
from pathlib import Path
from contextlib import contextmanager
from time import perf_counter
from .metrics import statistics,save_rows

def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def request(base,path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    with urllib.request.urlopen(urllib.request.Request(base+path,data=data,headers={'Content-Type':'application/json'}),timeout=15) as r:return json.load(r)
@contextmanager
def application(config,directory):
    root=Path(__file__).resolve().parents[2];api_port=free_port();web_port=free_port();env=os.environ.copy()
    env.update(CAMPUSGUARD_SENSOR_DB=str(Path(directory)/'application.sqlite3'),CAMPUSGUARD_SENSOR_SEED='701',CAMPUSGUARD_OLLAMA_ENABLED='0',CAMPUSGUARD_API_TARGET=f'http://127.0.0.1:{api_port}')
    log=open(Path(config.output)/'raw/application.log','w',encoding='utf-8');processes=[]
    try:
      processes.append(subprocess.Popen([sys.executable,'-m','uvicorn','main:app','--host','127.0.0.1','--port',str(api_port)],cwd=root/'backend',env=env,stdout=log,stderr=log))
      processes.append(subprocess.Popen(['node','node_modules/vite/bin/vite.js','--host','127.0.0.1','--port',str(web_port),'--strictPort','--bypass-lock'],cwd=root/'frontend',env=env,stdout=log,stderr=log))
      base=f'http://127.0.0.1:{api_port}';web=f'http://127.0.0.1:{web_port}'
      for _ in range(120):
        try:request(base,'/api/health');urllib.request.urlopen(web,timeout=1).close();break
        except Exception:
          if any(p.poll() is not None for p in processes):raise RuntimeError('Evaluation application failed; see application.log')
          time.sleep(.25)
      else:raise TimeoutError('Application startup timeout')
      yield base,web
    finally:
      for p in processes:
        if p.poll() is None:p.terminate()
      for p in processes:
        try:p.wait(timeout=10)
        except subprocess.TimeoutExpired:p.kill();p.wait()
      log.close()

async def run(config,base):
    rows=[]
    endpoints=[('health','/api/health',None),('sensors','/api/sensors',None),('risk','/api/risk/building',None),('navigation','/api/navigation/route',dict(source='room-101',destination='room-306',preference='shortest')),('emergency','/api/emergency/route',dict(source='room-306')),('dashboard','/api/dashboard/overview',None),('assistant','/api/assistant/message',dict(message='Find room 203'))]
    for name,path,body in endpoints:
      for i in range(config.warmup+config.api_repetitions):
        t=perf_counter();result=await asyncio.to_thread(request,base,path,body);ms=(perf_counter()-t)*1000
        if i>=config.warmup:rows.append(dict(endpoint=name,path=path,repetition=i-config.warmup,latency_ms=ms,response_bytes=len(json.dumps(result).encode()),status=200))
    import websockets
    wsrows=[];wsbase=base.replace('http','ws')
    async with websockets.connect(wsbase+'/ws/sensors',max_size=2**22) as ws:
      await ws.recv();previous=None
      for i in range(8 if config.mode=='full' else 4):
        message=await asyncio.wait_for(ws.recv(),15);t=perf_counter();d=json.loads(message)
        wsrows.append(dict(kind='sensor_update',index=i,bytes=len(message.encode()),interval_ms=(t-previous)*1000 if previous else None));previous=t
    # Actual session-scoped route stream. Start event: HTTP override sent.
    session=await asyncio.to_thread(request,base,'/api/emergency/sessions',dict(source='room-306'));sid=session['sessionId']
    async with websockets.connect(wsbase+f'/ws/emergency?session_id={sid}',max_size=2**22) as ws:
      await ws.recv()
      stair=session['route']['staircasesUsed'][0];t=perf_counter()
      post=asyncio.create_task(asyncio.to_thread(request,base,'/api/emergency/overrides',dict(element_id=stair)))
      for _ in range(8):
        msg=await asyncio.wait_for(ws.recv(),15);received=perf_counter();d=json.loads(msg)
        if d['type'] in {'route_invalidated','route_update'}:wsrows.append(dict(kind=d['type'],latency_ms=(received-t)*1000,bytes=len(msg.encode()),version=d.get('routeVersion')))
        if d['type']=='route_update':break
      await post
    t=perf_counter()
    async with websockets.connect(wsbase+f'/ws/emergency?session_id={sid}',max_size=2**22) as ws:
      snapshot=json.loads(await asyncio.wait_for(ws.recv(),15));wsrows.append(dict(kind='reconnect_snapshot',latency_ms=(perf_counter()-t)*1000,version=(snapshot.get('session') or {}).get('routeVersion')))
    # Sensor-triggered incident stream latency includes simulator ramp/persistence/wait.
    await asyncio.to_thread(request,base,'/api/emergency/sessions/'+sid+'/end',{})
    await asyncio.to_thread(request,base,'/api/emergency/overrides/reset',{})
    async with websockets.connect(wsbase+'/ws/incidents',max_size=2**22) as ws:
      await ws.recv();t=perf_counter();await asyncio.to_thread(request,base,'/api/simulation/scenario',dict(scenario='earthquake'))
      while perf_counter()-t<35:
        msg=await asyncio.wait_for(ws.recv(),15);d=json.loads(msg)
        if d.get('type')=='incident_update' and d.get('incident',{}).get('incidentType')=='abnormal_shaking':
          wsrows.append(dict(kind='incident_delivery_from_scenario_start',latency_ms=(perf_counter()-t)*1000,bytes=len(msg.encode())))
          from datetime import datetime,timezone
          wsrows.append(dict(kind='incident_reading_timestamp_to_receive',latency_ms=(datetime.now(timezone.utc)-datetime.fromisoformat(d['timestamp'])).total_seconds()*1000,bytes=len(msg.encode())));break
    await asyncio.to_thread(request,base,'/api/simulation/reset',{})
    # Wait for real persistence recovery before frontend checks.
    for _ in range(35):
      state=await asyncio.to_thread(request,base,'/api/emergency/status')
      if not state['shakingActive']:break
      await asyncio.sleep(1)
    await asyncio.to_thread(request,base,'/api/emergency/overrides/post-shaking-clearance',{})
    save_rows(config.output,'performance_results',rows);save_rows(config.output,'websocket_results',wsrows)
    environment=dict(platform=platform.platform(),python=sys.version,processor=platform.processor(),logical_cpus=os.cpu_count(),node=subprocess.check_output(['node','--version'],text=True).strip(),network='loopback; one client, sequential HTTP; application telemetry active')
    try:environment['hardware']=subprocess.check_output(['powershell','-NoProfile','-Command','Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model,TotalPhysicalMemory | ConvertTo-Json; Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors | ConvertTo-Json'],text=True,timeout=15)
    except Exception as e:environment['hardware_unavailable']=str(e)
    return dict(environment=environment,api={name:statistics(x['latency_ms'] for x in rows if x['endpoint']==name) for name,_,_ in endpoints},websocket={kind:dict(count=len(r),latency_ms=statistics(x.get('latency_ms') for x in r),interval_ms=statistics(x.get('interval_ms') for x in r),bytes=statistics(x['bytes'] for x in r if 'bytes' in x)) for kind in sorted({x['kind'] for x in wsrows}) for r in [[x for x in wsrows if x['kind']==kind]]})
