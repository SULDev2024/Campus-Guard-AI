# Publication verification

Local verification on 2026-12-04 uses the restored indoor-only source.

- Backend: **133 tests passed** in 10.336 seconds.
- Python compilation: passed.
- Frontend production build: passed; existing large-chunk advisory retained.
- Startup and loopback health: passed at `http://127.0.0.1:5182` with 90 virtual sensors.
- Browser regressions: **10/10 passed** after an unchanged recovery-suite rerun. The initial run was 9/10; recovery hit a null DOM startup race. The initial failure and rerun remain in local publication evidence. Additional restoration/offline browser checks passed with zero external HTTP requests and zero geolocation calls.
- All 72 original scientific artifact SHA-256 values match. Original submission ZIP and Stage 9.2 backup remain local and preserved.
- Gitleaks v8.30.1 initially flagged three SHA-256 manifest values. These are verified file digests, not credentials; a narrowly scoped manifest-line allowlist is committed. Reviewed candidate scan found no secrets.

New browser output goes to ignored publication directories and uses separate screenshot names, preserving historical captures. The project had no existing Git history to audit or rewrite. CI results will be reported only after the remote workflow runs.

- All seven Mermaid sources successfully parsed and rendered to SVG with Mermaid CLI 12.x and installed Chrome.
- Isolated frontend dependency installation (`npm ci --offline`) and production build passed.
- Curated documentation links, screenshot paths and SVG XML pass `scripts/verify_repository.py`. Historical stage reports retain local-only evidence paths and are not claimed as portable guides.

- Isolated Python dependency installation and a fresh **133-test** backend run passed (9.956 seconds).
- Lifecycle checks passed on rerun. The initial run encountered an existing `Stop-Process` race after a tracked process exited; this was not an unrelated-process termination.
- Publication portability changes are confined to browser-helper lookup and lifecycle test working directory; application source and policies are unchanged.

## Remote packaging corrections

The first CI run exposed an overly broad ignore pattern which excluded the canonical building JSON. The root runtime-data exclusion was anchored and the unchanged building was added. A later Linux CI run exposed Git newline conversion of the frozen assistant dataset; its original bytes are now protected by `.gitattributes`. Neither dataset values nor the original checksum was changed. The verifier now checks both required building presence and the frozen dataset hash.

The corrected GitHub clone builds, passes all 133 backend tests (8.992 seconds), verifies all 72 scientific hashes and starts the indoor application on isolated loopback ports. A browser smoke check confirmed the initial Student Navigation interface, actual indoor canvas and live backend connection. Those clone-owned servers were stopped; the original demo remains at port 5182.

GitHub-rendered README HTML and public banner, thumbnail, selected screenshots, scientific chart and architecture SVG were retrieved successfully. Mermaid syntax was locally rendered; GitHub?s interactive Mermaid display was not independently inspected in a signed-in browser. Historical root-report links to deliberately excluded local evidence are displayed as code instead of broken public links; their original documents remain in the local checkpoint. The Actions page and live badge show authoritative CI status.
