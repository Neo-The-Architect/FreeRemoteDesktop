# FreeRemoteDesktop v0.4.0 — Durable Local Engineering Preview

MIT-licensed, self-hosted MCP desktop tools with persistent, user-controlled
local engineering execution.

## Verified
- SQLite durable task queue with idempotent submission, task history, and recovery.
- One-time local approvals for model-requested writes; crash-safe checkpoints
  prevent ambiguous write replay.
- Local Ollama Qwen2.5-Coder 1.5B task completed and retained its result;
  zero paid cloud inference requests were used in this test.
- Zero-model-call Git status recipe completed from the durable task queue.
- Studio queue UI, local API endpoints and user-scope launch script.
- Windows Chromium/Chrome headless browser navigation and screenshot; desktop
  screenshot capability tested without distributing the image.
- Official OpenAI tunnel-client installed after SHA-256 verification;
  helper handles local setup, but no tunnel credentials are present.
- New scoped MCP read tools for task monitoring and disabled-by-default queue submission.
- Multi-platform CI covers queue recovery, crash safety, Studio endpoints, and
  tampered-release rejection.

## Scope and limitations
This remains a **developer preview**, not a secure publicly hosted remote-desktop
service. Full ChatGPT/Claude cloud connectivity requires user-owned credentials,
eligible chat platform permissions, and further security validation.
It does not bypass or erase hosted ChatGPT/Claude usage limits. Local models use
computational tokens and electricity despite no paid API inference charges.
Unattended end-to-end engineering quality is not equivalent to Codex and is not
claimed to be.

Use approved workspaces, keep dangerous capabilities disabled by default,
and install only from the official source.
