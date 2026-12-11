# FieldFlow AI

**Local-first autonomous field operations assistant** — converts Hindi, Hinglish and English field instructions into tracked tasks, review requests and local reminder events.

Independent AI-assisted portfolio prototype inspired by a public field-operations use case; not affiliated with Anaxee. No real client data or external messaging.

![FieldFlow AI dashboard — controlled synthetic demo](screenshots/01-dashboard.png)

[![Tests and screenshots](https://github.com/Viishall31/FieldFlow-AI/actions/workflows/tests.yml/badge.svg)](https://github.com/Viishall31/FieldFlow-AI/actions/workflows/tests.yml)

## Browser demo deployment

A browser-only edition is available in [`docs/index.html`](docs/index.html). Enable GitHub Pages in **Settings → Pages → Deploy from a branch → main → /docs → Save**. The expected project URL is `https://viishall31.github.io/FieldFlow-AI/` after Pages successfully publishes.

Sample mode is rule-based and works without an AI model. Browser AI mode loads Qwen2.5 0.5B through WebLLM on supported WebGPU devices. Tasks, audit records, and reminder checks run in the visitor's browser, not on a cloud Python server. Live model quality and device compatibility are not yet verified. No API key is required.

## Features
- Ollama local LLM with structured JSON planning
- Autonomous polling worker, SQLite inbox and task persistence
- Schema validation, review routing, retries and duplicate prevention
- Deadline and overdue reminder events, audit trail and manual completion
- Local browser dashboard and seven unit tests

## Architecture

```mermaid
flowchart TD
 A[CLI or local dashboard] --> B[SQLite inbox]
 B --> C[Polling worker]
 C --> D[Ollama local LLM]
 D --> E[Validate structured output]
 E -->|Clear task| F[Open task]
 E -->|Ambiguous| G[Human review]
 E -->|Invalid or unavailable| B
 F --> H[Reminder events]
 F --> I[Manual completion]
 G --> J[Audit trail]
 H --> J
 I --> J
```

## Quick start: real model

Python 3.10+ and [Ollama](https://ollama.com/download). No third-party Python dependencies for the application.

```sh
ollama pull qwen2.5:3b
python agent.py seed
python agent.py watch --interval 5
```

In a separate terminal:

```sh
python dashboard.py
```

Open http://127.0.0.1:8080. Queue a request, refresh after processing, inspect tasks and audit events. Start Ollama separately if required. Use the same database path for worker and dashboard.

## Controlled demo (no LLM required)

```sh
python demo.py --db demo.db
python dashboard.py --db demo.db --fixture
```

The fixture uses four synthetic requests and predetermined planner outputs. It exercises real persistence, validation and reminders, but does not evaluate LLM quality or process new messages automatically.

## Screenshots

### Audit trail and reminder queue

![Audit trail captured from actual dashboard](screenshots/02-audit-trail.png)

### Task completion

![Dashboard after completing a task](screenshots/03-task-completed.png)


The screenshot workflow captures the actual browser dashboard, audit queue and completed-task screen using synthetic controlled data. See [Actions](../../actions) for the generation run and screenshots artifact. To reproduce locally:

```sh
python -m pip install playwright
python -m playwright install chromium
python capture_screenshots.py
```

Generated images are stored in `screenshots/`. Live Ollama inference is not yet verified.

## Tests

```sh
python -m unittest -v
```

Seven tests cover idempotency, human review, invalid dates, retry, overdue reminders, HTML escaping and controlled fixture behavior. Tests inject deterministic plans; they do not validate model extraction accuracy.

## Demonstration guide

1. Start Ollama, worker and dashboard.
2. Submit a clear Hinglish field request and show background processing.
3. Submit an ambiguous request and explain review routing.
4. Complete a task and inspect the audit trail.
5. Run tests and explain limitations.

## Limitations

Single-worker prototype; no production authentication, real WhatsApp integration, voice transcription, external sends or model quality benchmark. Reminder records are local only. Schema validation does not establish semantic correctness or defeat all prompt injections. Review the AI-assisted code and validate live inference before presenting it as your own tested project.
