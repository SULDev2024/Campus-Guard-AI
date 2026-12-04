# Judge demonstration: approximately 3–5 minutes

Use the [installation guide](INSTALLATION.md) first. The sequence follows the actual `frontend/rehearse-stage8-4.mjs` browser rehearsal. Delays depend on the computer and detector persistence. This is a fictional simulation, not emergency guidance.

| Time | Action | Expected result |
|---|---|---|
| 0:00–0:35 | Open Student Navigation; orbit the building; search for Room 306. | The three-floor indoor twin and room detail appear. |
| 0:35–1:05 | Select Room 101 as start and Room 306 as destination; calculate a route. | Instructions and a multi-floor route appear; floors separate automatically. Inspect Full Route and floor spacing under Route view settings. |
| 1:05–1:25 | Select step-free preference and calculate again. | Normal navigation uses the ordinary elevator; this does not establish emergency elevator eligibility. |
| 1:25–1:55 | Open Control Center → Sensor Monitoring, then Simulation Lab; select Room 203 and Run fire. | Virtual readings rise; persistent corroborated evidence creates a potential-fire incident. Open Incidents and Hazard View. |
| 1:55–2:30 | Return to Student Navigation; open the emergency panel; select Room 306 and standard mobility; start emergency guidance. | An actual modeled evacuation route and its used staircase are shown. |
| 2:30–3:00 | In Control Center → Simulation Lab, select the staircase actually used by that route and close it. Return to Student Navigation. | Route version increases and the remaining eligible staircase is used. Closing both stairs produces explicit no-route with no green guidance. |
| 3:00–3:25 | End the session; reset emergency overrides. Open Campus Assistant and ask “Navigate from room 101 to room 306”. | The offline deterministic assistant invokes normal routing and shows supported visualization. Try a room sensor query. |
| 3:25–3:50 | Open Control Center and Scientific Evaluation. | Saved synthetic charts and the 111-request assistant evaluation load. |
| 3:50–4:15 | End active sessions; reset simulation and overrides; wait for incident recovery; resolve local assistance requests if created. | Normal simulation returns without deleting history. |

Optional accessibility check: an upper-floor step-free emergency request can show assistance-required; create the local simulated request and inspect Assistance Center. No responder is contacted. Persistent assistant actions need the explicit confirmation button; administrator assistant mode is read-only.

If an incident has not appeared, wait for simulator ramp and rule persistence rather than claiming instantaneous detection. If rerouting does not change the path, confirm that the closed staircase is the one named in the current route. If neither stair is eligible, no route is the expected result. A stale sensor response means unavailable evidence, not a zero reading. For a clean reset, stop/start the tracked demo and reload the page; prior databases are preserved.
