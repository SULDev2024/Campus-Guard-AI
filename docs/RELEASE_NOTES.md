# Restored Stage 9.1

Indoor-only CampusGuard AI research prototype: Three.js digital twin, normal/accessibility-aware Dijkstra routing, virtual IoT monitoring, hybrid rules/Isolation Forest detection, dynamic hazard-aware emergency sessions, deterministic offline assistant and Administrator Control Center.

This repository preparation adds installation/API/demo/research guides, seven Mermaid diagrams with SVG exports, fourteen actual restoration screenshots, CI and maintenance templates. It does not introduce application features or restore outdoor maps/GPS. The existing API metadata remains 0.6.0.

Install with Python 3.12 and Node.js 22 following [the installation guide](INSTALLATION.md). Windows launcher: `scripts/start_demo.ps1`; application: `http://127.0.0.1:5182`.

Local verification: 133 backend tests passed; Python compilation and frontend production build passed; all ten browser regression suites passed after an unchanged recovery-suite rerun; additional external-request-blocked restoration checks passed with zero geolocation calls. Lifecycle checks passed after an initial process-exit race. An isolated dependency installation, frontend build and 133-test backend run also passed. All 72 scientific artifact hashes and the original local submission archive remain unchanged. CI status is reported separately rather than assumed.

The official narrated/captioned MP4 is four minutes, 1920×1080 and 20,256,121 bytes. Release attachments include the official video, clean silent version, subtitles and existing production documentation. Large videos are outside Git history. The release remains a draft for maintainer review/publication.

Limitations: fictional building, simulated sensors, synthetic experiments, manually selected indoor location, no production authentication, no emergency dispatch, no verified field accuracy, no safety certification and no established independent upper-floor step-free evacuation. No project software license has been selected.
