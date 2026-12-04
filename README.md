<p align="center"><img src="docs/assets/banner.svg" alt="CampusGuard AI — Intelligent Campus Safety and Indoor Navigation System" width="100%"></p>

[![CI](https://github.com/SULDev2024/Campus-Guard-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/SULDev2024/Campus-Guard-AI/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688)
![Three.js](https://img.shields.io/badge/3D-Three.js-222222)

**Safer Campuses. Smarter Navigation. Inclusive Education.**

[Quick start](#installation-and-quick-start) · [Demo](#demo-video) · [Judge guide](docs/DEMO_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md) · [Research](docs/SCIENTIFIC_EVALUATION.md) · [API](docs/API_REFERENCE.md)

## Project Overview

CampusGuard AI is an integrated campus safety and indoor navigation research prototype. Explore a 3D building, plan accessible indoor routes, monitor virtual sensors and observe hazard-aware evacuation routes adapt to changing simulated conditions. **Restored Stage 9.1 opens directly in Student Navigation.**

**Scope:** fictional building, simulated sensors, manually selected location and synthetic experiments. No certified emergency safety, real indoor positioning, emergency dispatch or production authentication is claimed. Outdoor city maps and GPS are removed.

| Modeled environment | Implemented systems | Evidence |
|---|---|---|
| 3 floors, 18 classrooms, 2 stairs, 1 elevator | 90 virtual sensors; 95 graph nodes, 98 edges | 72 preserved scientific artifacts; 14 restoration screenshots |

## Real-World Problem

Students and visitors can struggle to find unfamiliar classrooms. People with disabilities need routes compatible with their access requirements. Administrators need a coherent view of changing building conditions. Emergencies can make corridors and stairs unavailable, while static evacuation maps cannot update themselves. These problems motivate the prototype; no injury or lives-saved statistics are asserted.

## Our Solution

The Three.js digital twin shares a canonical building model with the navigation graph. Virtual IoT readings feed hybrid rule/anomaly detection. Incidents update emergency graph eligibility and versioned guidance. An offline assistant invokes the same supported tools, while Control Center exposes monitoring and simulation. The contribution is this implemented integration and adaptive behavior, rather than a claim that its individual algorithms are novel.

## Demo Video

[![Watch the official four-minute demonstration](docs/assets/demo-thumbnail.png)](docs/DEMO_VIDEO.md)

The existing official demo is 04:00, 1920×1080, with synthetic English narration and captions (20,256,121 bytes). The video is prepared as a release-draft asset, outside normal Git history. **Maintainer publication of the draft is pending**; until then judges can use the live demonstration guide. [Release page](https://github.com/SULDev2024/Campus-Guard-AI/releases/tag/stage9.1-restored).

## Application Screenshots

![Student Navigation and indoor twin](screenshots/restored-student-navigation.png)
![Separated floors and indoor route](screenshots/restored-route-306-101.png)
![Dynamic emergency rerouting](screenshots/restored-dynamic-rerouting.png)

These are actual restored application captures. [All 14 screenshots and captions](docs/SCREENSHOTS.md).

## Key Features

| Feature | Purpose |
|---|---|
| Interactive 3D digital twin and room search | Explore the fictional building and locate classrooms. |
| Same-floor and multi-floor routing | Follow graph-derived segments and step-by-step instructions. |
| Advanced Route View | Automatically separate floors, adjust spacing/cutaways and inspect route steps. |
| Smart / Minimal / All labels | Manage visual density with contextual room detail. |
| Accessibility preferences | Filter non-step-free transitions for normal navigation. |
| Virtual IoT monitoring | Inspect simulated temperature, smoke, CO2, occupancy and vibration. |
| Hybrid detection and Hazard View | Combine persistent corroborated rules with Isolation Forest outlier evidence. |
| Dynamic evacuation | Invalidate affected routes and recalculate eligible alternatives or explicit no-route states. |
| Local assistance and Campus Assistant | Exercise simulated requests and bounded deterministic natural-language tools. |
| Control Center and Emergency Simulation Lab | Inspect incidents, sessions, overrides and repeatable scenarios. |
| Scientific Evaluation | View preserved synthetic experiment charts and raw results. |

## Target Users and Social Impact

Students, new arrivals, visitors and teachers could benefit from clearer navigation. People with disabilities need validated access-aware paths. Administrators and campus security could benefit from centralized awareness and preparedness exercises. Future validated deployments might support emergency teams. These are potential benefits, not measured reductions in evacuation time or injury.

## System Architecture

```mermaid
flowchart LR
 Student[Student Navigation] --> UI[Vite and vanilla JavaScript]
 Admin[Administrator Control Center] --> UI
 UI <--> Three[Three.js digital twin]
 UI <-->|REST and three WebSocket streams| API[FastAPI monolith]
 API --> Nav[NetworkX navigation engine]
 API --> Assistant[Offline deterministic assistant]
 Assistant --> Nav
 Assistant --> Emergency[Emergency routing and sessions]
 Sensors[Virtual IoT simulator] --> Detection[Rules and Isolation Forest]
 Detection --> Emergency
 API --> Sensors
 API --> Detection
 API --> Emergency
 Sensors --> DB[(SQLite)]
 Detection --> DB
 Emergency --> DB
 API --> Saved[Read-only scientific results]
 Eval[Offline evaluation modules] --> Saved
 Eval --> Nav
 Eval --> Detection
 Eval --> Emergency
```

[Seven architecture/workflow/schema diagrams and their source](docs/ARCHITECTURE.md).

## How the System Works

Select your indoor location and destination. The API filters the geometry-derived graph and computes a route. Independently, simulated readings pass through quality checks, rolling features, detection and incident management. Hazard changes refresh active emergency sessions; the client removes invalid guidance before showing a current route. Control Center and the assistant use the same services.

## AI and Machine Learning

Seeded Isolation Forest models flag environmental/vibration outliers; persistence rules and sensor corroboration classify incident evidence. Missing/stale readings remain unavailable. Scores are not calibrated probabilities. The default campus assistant uses offline deterministic intent/entity recognition, with explicit confirmation for persistent actions. It is not presented as a verified LLM system. [Algorithms](docs/AI_AND_ALGORITHMS.md).

## Indoor Navigation Algorithm

NetworkX Dijkstra minimizes eligible edge cost. Preferences include shortest, stairs, elevator-preferred and step-free. Floor transitions, physical distances and instructions are returned to the 3D client. Display spacing does not alter graph distances. [Graph and cost details](docs/AI_AND_ALGORITHMS.md#graph-construction-and-normal-routing).

## Dynamic Emergency Evacuation

Unavailable and high/critical-risk edges are excluded. Relevant changes invalidate versioned sessions and trigger recalculation. Active shaking/assessment can pause guidance. No eligible path produces an explicit state rather than a guaranteed escape route; ordinary elevator use is separately restricted. [Emergency workflow](docs/ARCHITECTURE.md#dynamic-emergency-evacuation).

## Accessibility

Step-free normal routes avoid stairs. Upper-floor emergency requests may require assistance; local requests do not contact responders. Route instructions, floor focus, spacing and label modes support exploration, but no formal accessibility conformance or physical evacuation validation is claimed. [Policy and limitations](docs/ACCESSIBILITY.md).

## Technology Stack

| Layer | Actual technologies |
|---|---|
| Client | Vanilla JavaScript, Vite, Three.js, CSS |
| API and live updates | Python 3.12, FastAPI, Uvicorn, WebSockets |
| Routing and detection | NetworkX, NumPy, scikit-learn Isolation Forest, joblib |
| Persistence and research | SQLite, matplotlib, JSON/CSV artifacts |
| Verification | unittest, Playwright browser scripts, production build |

## Scientific Evaluation

Original configuration 8.2.1 uses synthetic fixtures, seeded telemetry and a frozen 111-request assistant dataset. Across 2,070 routing queries per method, dynamic routing returned 1,425 eligible paths, 645 correct no-route results and zero prohibited edge traversals; retained shortest/static baselines include stale or policy-ineligible answers. Availability is not a safety metric by itself.

![Preserved routing comparison](evaluation_results/charts/routing_comparison.png)

[Methodology, charts, timing definitions and limitations](docs/SCIENTIFIC_EVALUATION.md) · [Full original report](EVALUATION_REPORT.md). All 72 original artifacts are preserved byte-for-byte. Synthetic metrics do not establish real disaster accuracy.

## Project Structure

```text
backend/              FastAPI entry, dashboard and domain services
  navigation/         Geometry-derived graph and normal routing
  sensors/            Virtual telemetry and history
  detection/          Preprocessing, rules, models and incidents
  emergency/          Hazard policy, sessions and assistance
  assistant/          Deterministic intents, context and tools
  evaluation/         Isolated synthetic research runners
  tests/              Backend unittest suites
frontend/
  src/data/           Canonical fictional building
  src/modules/        Visualization, UI and interactions
  public/             Existing branding SVGs
  verify-*.mjs        Existing browser verification scripts
evaluation_results/   Preserved 72-file scientific record
screenshots/          Actual restored application captures
docs/                 Guides, diagrams, assets and evidence manifest
scripts/              Safe local lifecycle and repository verification
.github/              CI and maintenance templates
requirements.txt      Pinned application Python dependencies
```

Local databases, Stage 9.2 backup, original submission ZIP and production recordings remain excluded.

## Installation and Quick Start

Verified on Windows PowerShell with Python 3.12 and Node.js 22.19.0:

```powershell
git clone https://github.com/SULDev2024/Campus-Guard-AI.git
cd Campus-Guard-AI
py -3.12 -m venv backend/.venv
& backend/.venv/Scripts/python.exe -m pip install -r requirements.txt
Push-Location frontend
npm ci
Pop-Location
.\scripts\start_demo.ps1
```

[Full installation, configuration, manual startup and troubleshooting](docs/INSTALLATION.md).

## Running the Application

Open **http://127.0.0.1:5182**. API health: **http://127.0.0.1:8021/api/health**. Check with `.\scripts\check_demo.ps1`; stop with `.\scripts\stop_demo.ps1`. Startup builds source and creates a fresh local database while preserving prior databases. Dependencies need an initial installation; core deterministic operation uses local services.

## Demo Scenarios

Follow the [3–5 minute judge guide](docs/DEMO_GUIDE.md): multi-floor 101→306, normal step-free elevator navigation, Room 203 simulated fire, Room 306 emergency route, actual used-stair closure, automatic rerouting, optional both-stairs no-route, assistant, Control Center and scientific evaluation. Reset the simulation afterward. [User guide](docs/USER_GUIDE.md).

## API Documentation

Swagger UI: **http://127.0.0.1:8021/docs**; OpenAPI: **http://127.0.0.1:8021/openapi.json**. [Generated endpoint reference and schemas](docs/API_REFERENCE.md) cover navigation, sensors, incidents, emergency state, assistant, dashboard and read-only evaluation. Three streams serve sensors, incidents and emergency updates. No production authentication is implemented.

## Testing and Verification

```powershell
Push-Location backend
& ./.venv/Scripts/python.exe -m unittest discover -s tests -v
Pop-Location
Push-Location frontend
npm run build
Pop-Location
python scripts/verify_repository.py
```

Historical restoration recorded 133 passing backend tests and ten passing browser suites. Publication reruns and any failures are reported in [verification evidence](docs/evidence/VERIFICATION.md). The CI badge reflects the real workflow, not a hard-coded passing result. Browser suites require an isolated running demo and installed Chrome; [commands](docs/INSTALLATION.md#verification).

## Current Limitations

Fictional building, virtual sensors, synthetic data, manually selected indoor location, bounded offline language support, no production authentication, no emergency-service integration and no safety certification. Software-GPU and loopback timings do not establish deployment scalability. [Full limitations](docs/LIMITATIONS.md).

## Future Development

Real floor plans, calibrated physical sensors, indoor positioning, multi-building research, production security and accessibility/safety validation are proposed work. They are not included in this version. [Roadmap](docs/ROADMAP.md).

## Security and Safety Considerations

Use loopback and fictional data. Do not rely on this prototype during an emergency. Never commit credentials or student records. [Security reporting](SECURITY.md) · [Contribution guidelines](CONTRIBUTING.md).

## Contributors and Acknowledgments

Repository owner: [SULDev2024](https://github.com/SULDev2024). No additional team identities, institutional affiliations or endorsements have been verified. Acknowledgments and dependency declarations are documented in [third-party notices](docs/THIRD_PARTY_NOTICES.md).

## License Status

No project software license has been selected. Public GitHub visibility does not itself grant open-source reuse rights. The maintainer must authorize license terms. Third-party packages retain their own licenses. [License inventory and attribution](docs/THIRD_PARTY_NOTICES.md).
