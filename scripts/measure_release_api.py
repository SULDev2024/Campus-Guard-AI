from pathlib import Path
import asyncio,json,time,statistics,platform,subprocess
from urllib.request import Request,urlopen
import websockets
R=Path(__file__).resolve().parents[1]
def request(path,body=None):
    data=json.dumps(body).encode() if body is not None else None
    with urlopen(Request('http://127.0.0.1:8021/api/'+path,data=data,headers={'Content-Type':'application/json'}),timeout=20) as r:return json.load(r)
async def main():
    samples=[]
    for endpoint,body in [('navigation/route',{'source':'room-101','destination':'room-306','preference':'shortest'}),('emergency/route',{'source':'room-306','accessibility_profile':'standard'})]:
        for i in range(3):request(endpoint,body)
        for i in range(20):
            start=time.perf_counter();result=request(endpoint,body)
            samples.append({'endpoint':endpoint,'repetition':i,'latency_ms':1000*(time.perf_counter()-start),'status':result.get('status','route_returned')})
    intervals=[]
    async with websockets.connect('ws://127.0.0.1:8021/ws/sensors',max_size=2**22) as ws:
        await asyncio.wait_for(ws.recv(),10);previous=time.perf_counter()
        for i in range(5):
            payload=await asyncio.wait_for(ws.recv(),10);now=time.perf_counter();intervals.append({'interval_ms':(now-previous)*1000,'bytes':len(payload.encode()),'type':json.loads(payload).get('type')});previous=now
    obj={'os':platform.platform(),'python':platform.python_version(),'http_samples':samples,'sensor_ws':intervals,'method':'3 warmups then 20 sequential urllib loopback calls per endpoint; receipt-to-receipt WS intervals, n=5; one machine, no concurrency/scale inference'}
    (R/'data/stage8_4/api-performance.json').write_text(json.dumps(obj,indent=2))
    for endpoint in sorted(set(r['endpoint'] for r in samples)):print(endpoint,statistics.mean(r['latency_ms'] for r in samples if r['endpoint']==endpoint))
asyncio.run(main())
