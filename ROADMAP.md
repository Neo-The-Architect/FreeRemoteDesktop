# Ship gates and outstanding engineering

## Implemented / tested
- Local MCP STDIO server with capability-gated tools and bounded output.
- Claude Desktop MCP Bundle manifest and Python/UV package validated.
- Local Codex configuration installed on reference Windows computer.
- Offline deterministic recipes, SQLite durable tasks, approval-bound local agents, idempotent submissions, and restart recovery.
- Scoped text retrieval and bounded file search.
- Localhost Studio with Ollama tool-calling integration, explicit action queue,
  HTTP request Origin/Host/session checks, optional screen/browser panel.
- Multi-platform Python CI, tests and developer documentation.

## Remaining before claiming production-ready cross-platform remote control
- ChatGPT connector end-to-end test in an eligible paid workspace.
- Runtime tunnel credentials and registration in the user's Platform/ChatGPT workspace (the verified official binary is installed, but no tunnel ID/key is configured).
- Production OAuth remote gateway for Claude/web and other public MCP hosts,
  plus multi-tenant device identity, outbound pairing and revocation.
- Broader model/hardware inference evaluations: a 1.5B local coder model
  produced a verified simple response, but robust agent tool execution is not established.
- Actual Windows/macOS/Linux GUI end-to-end tests with real screenshots,
  headless browser Chromium on macOS/Linux, and input consent across multiple monitors.
- Strong process sandboxing, filesystem race/secret protection, local per-action
  approval for external MCP clients, screen redaction, trust-model review.
- Signed installers, auto-update validation, accessibility tests and UI review,
  external security audit, release provenance/SBOM.
- Cost/latency/quality benchmark compared with providers; claims must be factual.
- Further UX polish, public documentation site and maintainer security contact.

Do not publish the localhost endpoint as an internet-facing public service.

Windows example.com Playwright+Chrome navigation is live-tested. Browser auth,
forms, downloads, and multi-step hostile-content scenarios need broader testing.

## v0.4.0 verification
- Local Ollama durable task reached succeeded with one local model call and no paid API call.
- Local git_status durable recipe reached succeeded with zero model calls.
- Windows Playwright navigation to example.com and browser screenshot passed; a local desktop screenshot capture also passed (no screenshot shared or stored).
- Official OpenAI tunnel-client v0.0.21 Windows binary downloaded after release SHA-256 verification; CLI quickstart and version invoked.
- Full remote ChatGPT end-to-end test still blocked on runtime credentials and workspace entitlement; no unauthenticated public endpoint created.

- Durable queue side-effect write-ahead checkpoints and no automatic replay for ambiguous test execution.
- Local Studio launcher runs a localhost-only user-scope worker, not an OS-login service.
- Queue tool surface includes scoped read-only progress and opt-in write submission for eligible MCP clients.
