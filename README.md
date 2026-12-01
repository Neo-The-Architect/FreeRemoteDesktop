# FreeRemoteDesktop

**Your computer. Your model. Your rules.**

A model-neutral, self-hosted Model Context Protocol (MCP) desktop bridge.
FreeRemoteDesktop does not operate an LLM, bypass model subscriptions, or promise free tokens.
It replaces metered third-party desktop execution with a local tool server. MIT licensed.

## One-click Claude Desktop install (MCP Bundle)

Build and install the `FreeRemoteDesktop-0.4.0.mcpb` bundle using `python pack_mcpb.py`.
Choose this bundle from Claude Desktop's Extensions > Install Extension.
Select your approved workspace when prompted. Requires an MCPB host supporting the
UV runtime. This package does **not** embed Python; the host UV runtime manages it.
The manifest is validated with `@anthropic-ai/mcpb`; actual Claude GUI installation
has not yet been tested.

## Engineering Studio and offline operations

- Zero-model-call engineering recipes: python frd.py recipes, then use
  python frd.py run git_status --workspace /your/project.
- Optional local-model Studio: python local_studio.py, then visit
  http://127.0.0.1:8899 on the computer. Ollama and a tool-capable model required.
- Live private screen preview and browser actions are disabled by default.
- Remote ChatGPT bridge uses the official Secure MCP Tunnel with user-supplied
  credentials and appropriate ChatGPT workspace entitlements.

Read CONNECTIVITY.md for setup and limitations and ROADMAP.md for ship gates.

## Quick start

Requirements: Python 3.10+; Windows, macOS or Linux (GUI capture is primarily tested on Windows).

```sh
python setup.py plan --client codex
python setup.py install --client codex
python test_product.py
```

For Claude Desktop:

```sh
python setup.py plan --client claude-desktop
python setup.py install --client claude-desktop
```

Restart the selected client. Invoke `desktop_status` to confirm.
Fresh installations start with zero approved roots; choose one project directory in the dashboard or edit the config. Configuration is created at `~/.freeremotedesktop/config.json`, and existing
Codex/Claude config is backed up before editing. The installer never silently
changes another agent's configuration.

## Tools

| Tool | Default |
| --- | --- |
| desktop_status | enabled |
| list_directory | enabled within roots |
| read_text_file | enabled within roots |
| search_text / read_lines | bounded and enabled within roots |
| list_job_recipes / job_history | enabled |
| run_job | requires local allow_jobs permission |
| write_text_file | disabled |
| run_command | disabled; exact command allowlist |
| capture_screen | disabled; requires Pillow |
| gui_click / gui_type / gui_hotkey | disabled; requires PyAutoGUI |
| browser_navigate / browser_snapshot / browser_screenshot / browser_click / browser_fill | disabled; Playwright + hostname allowlist; click also requires allow_gui |

Set the exact approved workspace paths and enable capabilities locally by editing
`~/.freeremotedesktop/config.json`. The user must explicitly opt in for every dangerous
capability. Avoid adding sensitive paths to `roots`. File-name checks are not a DLP solution.

Optional dependencies:
```sh
python -m pip install pillow pyautogui playwright
python -m playwright install chromium  # optional if Google Chrome is installed
```
The normal read-only installation has **zero third-party Python dependencies**.

## Offline mode — zero AI inference calls

The built-in `frd.py` CLI runs locally with Python and no model, API key or chatbot:

```sh
python frd.py recipes
python frd.py status
python frd.py run git_status --workspace /absolute/path/to/repository
python frd.py run python_compile --workspace /absolute/path/to/project
python frd.py history
```

Opt in with `allow_jobs: true` in your local permission configuration, and set the
approved root to the project. `python_tests` separately requires
`allow_test_execution: true` because tests execute project-defined code.

To run a deterministic recipe continuously without invoking any model:

```sh
python frd.py schedule git_status --workspace /absolute/path/to/repository --every-seconds 3600
```

This foreground scheduler runs until interrupted; it is *not* a persistent OS service.
No AI-generated changes or new instructions occur in offline mode. Workflow receipts
are stored in `~/.freeremotedesktop/jobs.jsonl`.

## Durable local engineering jobs (new in v0.4.0)

A SQLite queue survives Studio restarts and can resume local work without
reconstructing every step through a hosted chat. This is **not** background
inference in ChatGPT; a worker must run on your computer.

1. Open the local permission dashboard with \`python dashboard.py\`, select a
   trusted project and opt in to **Offline local AI tasks** or **Deterministic jobs**.
   Write, GUI and browser control remain disabled unless separately enabled.
2. Start \`python start_studio.py start --open\` (or \`python local_studio.py\` for foreground mode). Open \`http://127.0.0.1:8899\` **on that computer**; mobile browsers cannot reach its localhost address.
3. In **Resumable Local Tasks**, submit a task using an installed local model.
   Studio starts a local worker while it is running; do not expose Studio publicly.
4. Any action that modifies the computer pauses for a one-time local approval.
   Rejected actions are reported to the model as denied.
5. Close and restart Studio as needed: queued, completed and pending tasks are
   stored in \`~/.freeremotedesktop/tasks.sqlite3\`.

CLI commands for headless control:

\`\`\`sh
python queue_cli.py list
python queue_cli.py submit-recipe git_status --workspace /your/project
python queue_cli.py submit-agent "Inspect this repository and suggest tests" --workspace /your/project --model qwen2.5-coder:1.5b
python queue_cli.py run-once
python queue_cli.py worker --poll 2
python queue_cli.py show TASK_ID
python queue_cli.py events TASK_ID
python queue_cli.py approve TASK_ID   # requires local APPROVE confirmation
python queue_cli.py deny TASK_ID
python queue_cli.py cancel TASK_ID
\`\`\`

MCP clients can call \`queue_list\` and \`queue_status\` as read-only tools.
\`queue_submit\` is a write tool **disabled by default**, additionally requiring
\`allow_remote_queue: true\` and the corresponding local task permissions.
Hosted chat platforms may forbid write tools; no plugin can bypass their policies.
Queue state is private to the local OS user and should be backed up or encrypted
as needed. Never schedule unreviewed code in a sensitive workspace.

## Official private ChatGPT tunnel

\`\`\`sh
python connect_chatgpt.py plan
python connect_chatgpt.py install   # downloads official binary and verifies SHA-256
\`\`\`

An eligible user must create an OpenAI Platform tunnel and runtime key locally,
then initialize, diagnose and run it with the documented commands. Do not paste
keys into chats or open a public desktop TCP port. ChatGPT Pro currently limits
custom MCP usage to read/fetch; secure private tunneling does not change that.

## Token-efficient MCP retrieval

Use `search_text` to return up to 50 relevant line previews rather than entire files,
and `read_lines` for exact 1–150-line windows. All use the approved root policy,
skipping known sensitive filename patterns. This reduces irrelevant context, not the
per-token rate charged by an AI provider.

## HTTP mode (local integration only)

```sh
# set FRD_BEARER_TOKEN to a strong, random secret using your OS secure environment settings
python server.py --transport http --port 8765
```

The HTTP listener binds **127.0.0.1 only**, requires bearer authentication, and is
not a production remote MCP deployment. Never publicly proxy it as-is. A remote
deployment needs OAuth, per-device user authentication, hardened host/origin and
network controls, token rotation, TLS, abuse prevention, and an audit review.

## Client/platform matrix

- **Codex and Claude Desktop:** supported via STDIO installer.
- **Other STDIO MCP agents:** configure command `python`, args `/absolute/path/server.py`.
- **Claude web/mobile:** needs an authenticated remote HTTPS MCP gateway; not supplied yet.
- **ChatGPT:** remote MCP connector availability and write tools depend on plan; not supplied yet.
- **@FreeRemoteDesktop:** availability depends on the host client's tool/plugin naming UI.
- **Computer vision:** `capture_screen` returns image bytes when enabled; host client must support rendering or consuming them.

## Security model

No privileged service, login auto-start, or public endpoint is installed. The optional local Studio launcher runs a user-scope background process.
Writes and control are opt-in. Protected filename/extension denylist, configured roots,
output/timeout caps, command exact-match allowlist, explicit overwrite flag, and JSONL
audit trail. These are protections, **not a sandbox**. Run under a low-privilege OS user.
Do not use on shared machines without additional OS account separation.
GUI and browser tools can expose confidential information; enable only with supervision.
No telemetry sent to Efficient Labs or any third party by this package.

## Architecture

```
MCP client -> STDIO transport -> policy-gated tools -> local computer
                           \-> optional authenticated loopback HTTP
```

## Current release status

**Developer preview v0.4.0; not ready for public production.** Remote authentication,
visual UI, full screen-streaming, per-action approvals,
machine-level integration tests, signed installers, packaging, cross-platform CI and
public vulnerability review remain to be implemented and verified.

## License

MIT. Copyright 2026 Efficient Labs contributors.

## Local no-paid-API engineering chat (experimental)

Install Ollama and a local tool-capable model, then run:

    ollama pull qwen2.5-coder:1.5b
    python local_agent.py --model qwen2.5-coder:1.5b

This uses local inference without paid API credentials. It does not bypass ChatGPT or Claude usage limits. Local models still process tokens on your CPU/GPU. The agent requires confirmation for every tool call and `--non-interactive` denies all tool actions. Small models are limited for complex engineering; production reliability is not established.

### Safety and recoverability

The queue maintains a write-ahead checkpoint for every explicitly approved
file-changing tool action. If the process crashes during that action, automatic
replay is **blocked** and manual reconciliation is required. Python tests are also
never automatically retried after an ambiguous crash, because tests can have
side effects. This favors safety over unattended retries. Local prompts and task
results are stored in SQLite without application-level encryption; use OS disk
protection and avoid sensitive inputs.

## Tunnel limitations

The official outbound-only OpenAI tunnel client is compatible with the private
MCP server, but user-managed Platform tunnel credentials and a supported ChatGPT
workspace are still required. No remote user authentication is provided by the
localhost Studio; do not proxy it. A service is not marketed as globally
browser-accessible until independent OAuth and per-device authorization exist.
