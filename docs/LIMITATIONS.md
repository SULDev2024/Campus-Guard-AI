# Current limitations

- Fictional three-floor demonstration building; no real university floor-plan deployment.
- Ninety simulated sensors and synthetic evaluation data; no verified field detection accuracy.
- Manually selected indoor location; no verified real indoor positioning, GPS or outdoor city map.
- No production-grade authentication/authorization, emergency dispatch integration or safety certification.
- Upper-floor step-free emergency escape is not independently established; ordinary elevators are not an emergency fallback.
- Offline assistant supports bounded deterministic English intents, not unrestricted language understanding. Optional live Ollama is unverified.
- Single-machine loopback and software-GPU measurements do not establish scalability or hardware performance.
- Automated browser suites can be timing-sensitive; failures and reruns must be reported explicitly.
- Dependency installation initially needs package access. Local app/API servers must remain reachable.

Do not use this prototype for real emergency decisions. Potential social impact is not a measured reduction in injuries, confusion or evacuation time. [Scientific methodology and failures](../EVALUATION_REPORT.md) are preserved.
