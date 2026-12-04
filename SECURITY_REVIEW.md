# Basic MVP security and privacy review

Scope: local source inspection, existing validation/security regressions and curated-package scanning. This is not a penetration test, professional audit, dependency vulnerability certification or production approval. No internet vulnerability lookup is needed to state observed local properties; package vulnerabilities are not claimed absent.

| Area | Observed implementation | Remaining boundary |
|---|---|---|
| Inputs | Pydantic bounds/enums; strict assistant models forbid extra fields; canonical location validation; bounded history/pagination | No general public abuse/rate-limit protection or authenticated roles |
| Assistant | Fixed typed tools; frontend action allowlist; no shell/eval/SQL/URL tools; transcript uses textContent | Deterministic parser has documented failed/misclassified utterances |
| Confirmation | Conversation/action-bound expiring single-use token, explicit button before assistant persistence | Native management APIs remain directly callable locally |
| Session context | Opaque bounded assistant IDs; scoped emergency WS; generation/version guards; isolation regressions | IDs are capability-like context identifiers, not identity/access authorization; APIs are unauthenticated |
| SQLite | Values use parameterized queries; fixed/validated filter construction; bounded retained histories | Local DB files are not encrypted; file permissions/backups need production policy |
| Privacy | Synthetic telemetry; manual room selection, no positioning; no required names/accounts | Free-text assistance/transcript could contain volunteered personal data; use fictional text only |
| Network | New scripts bind 127.0.0.1; same-origin Vite REST/WS proxy; deterministic default requires no external call | Vite preview and Uvicorn are local demo servers; no production TLS/auth/CSRF/origin-hardening guarantee |
| Configuration | Project-local database and pinned Python requirements; lockfile frontend installation; no model downloads | Optional Ollama is not live-verified; disable for default demonstration |
| Submission | Explicit source allowlist and curated documentation/screenshots/charts/JSON; no environment files, keys, databases, venv or node_modules | Scan results cover this package, not all machine files or all possible secret formats |

Inspected: backend/assistant/{models,service,tools,providers}.py; frontend/src/modules/assistant{,Actions}.js; backend/{sensors,detection,emergency}/storage.py; backend/emergency/service.py; dashboard.py; scripts/*.ps1. Existing tests exercise malformed inputs, unsupported tools/actions, confirmation replay and cross-session protection. Optional provider restricts loopback, redirects/proxies and output schemas; no live model claim is made.

Production authentication and authorization are outside the MVP. Before shared/public deployment add real user/role controls, WS authorization, TLS, origin/CSRF and abuse protections, secret management, logging/retention governance, dependency review, backups and independent assessment. Do not expose the demo ports publicly. No actual emergency-service integration exists.
