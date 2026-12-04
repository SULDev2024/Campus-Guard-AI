"""Exercise the running isolated server and save actual REST/WS evidence."""
import asyncio
import json
from pathlib import Path
from urllib.request import Request, urlopen
from websockets.asyncio.client import connect

ROOT = Path(__file__).resolve().parents[1]
BASE = 'http://127.0.0.1:8016'


def post(path, payload=None):
    request = Request(BASE + '/api/' + path, data=json.dumps(payload or {}).encode(), headers={'Content-Type':'application/json'})
    with urlopen(request, timeout=30) as response: return json.load(response)


async def main():
    post('simulation/reset')
    post('emergency/overrides/reset')
    post('emergency/overrides/post-shaking-clearance')
    evidence = {}
    evidence['route'] = post('emergency/route', {'source':'room-306'})
    session = post('emergency/sessions', {'source':'room-306'})
    used = session['route']['staircasesUsed'][0]
    async with connect(f"ws://127.0.0.1:8016/ws/emergency?session_id={session['sessionId']}") as ws:
        evidence['snapshot'] = json.loads(await ws.recv())
        post('emergency/overrides', {'element_id':used})
        messages = []
        while len(messages) < 2:
            event = json.loads(await asyncio.wait_for(ws.recv(), 20))
            if event['type'] in {'route_invalidated','route_update'}: messages.append(event)
        evidence['recalculationMessages'] = messages
    post('emergency/overrides', {'element_id':'stair-east' if used == 'stair-west' else 'stair-west'})
    evidence['noRoute'] = post('emergency/route', {'source':'room-306'})
    evidence['accessibility'] = post('emergency/route', {'source':'room-306','accessibility_profile':'step_free'})
    evidence['assistance'] = post('emergency/assistance', {'location_id':'room-306','requirement':'Step-free evacuation assistance'})
    for exit_id in ['exit-west','exit-east']:
        post('emergency/overrides/reset')
        post('emergency/overrides/post-shaking-clearance')
        post('emergency/overrides', {'element_id':exit_id})
        result = post('emergency/route', {'source':'room-306'})
        assert result['selectedExit'] != exit_id
        evidence[exit_id+'Closure'] = result['selectedExit']
    post('emergency/overrides/reset')
    post(f"emergency/sessions/{session['sessionId']}/end")
    (ROOT/'data/stage6-api-examples.json').write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    print(json.dumps({'route': evidence['route']['selectedExit'], 'rerouteVersion':messages[-1]['routeVersion'],
                      'noRoute':evidence['noRoute']['status'], 'accessibility':evidence['accessibility']['status'],
                      'assistance':evidence['assistance']['requestId'], 'exitClosures':'passed'},indent=2))


if __name__ == '__main__': asyncio.run(main())
