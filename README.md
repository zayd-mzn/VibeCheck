# VibeCheck

**A security check for apps built with AI.** Paste a GitHub link or upload a ZIP. You get a graded
report in plain English, with a fix you can copy for each problem.

People ship real products with Cursor, Claude, Lovable and Bolt without a security background. Normal
scanners print findings only an expert can read, and a professional audit is slow and expensive.
VibeCheck combines standard scanners with AI agents that trace data between files, throw out false
alarms, and explain what is left.

## Quick start

You need Docker with Compose v2 and one AI API key. Google's has a
[free tier](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/zayd-mzn/VibeCheck.git
cd VibeCheck
cp backend/.env.example backend/.env    # then add your API key
docker compose up --build
```

Open <http://localhost:3001>.

## What you get

- **A grade from A to F**, and which problems to fix first
- **Plain-English findings:** what is wrong, how it could be used against you, the code, and the fix
- **A prompt for your AI tool** that covers one finding or all of them
- **Export** as PDF or Markdown, or share a link
- **Honest results:** if part of a scan fails, the report says so and gives no grade

## Languages

Python, JavaScript, TypeScript, PHP, Ruby, Go, Java, Kotlin, C#, Rust, C, C++, Swift, Scala, Shell,
Solidity, Dart, Elixir, Perl and Lua. Vue and Svelte files are included.

| Scanner | Covers |
|---|---|
| AI agents | Every language above |
| Secrets scanner | All source and configuration files |
| [Semgrep](https://semgrep.dev) | General rules for all, plus language packs for all but Shell, Solidity, Dart, Elixir, Perl and Lua |
| [Bandit](https://bandit.readthedocs.io) | Python |
| [Flawfinder](https://dwheeler.com/flawfinder/) | C and C++ |

**Adding a language** takes one entry in
[`backend/app/data/languages.toml`](backend/app/data/languages.toml): its extensions, where untrusted
input enters, and which operations are dangerous. The scanners, AI prompts and website pick it up.

## How it works

```
Browser ── nginx ── FastAPI ── Redis ── Celery worker
                                          │
          1. Fetch      clone or unzip, detect languages and framework
          2. Scan       secrets, Semgrep, Bandit, Flawfinder in parallel
          3. Map        entry points, logins, risky settings          (AI)
          4. Trace      untrusted input to dangerous operations       (AI)
          5. Combine    weaknesses that are worse together            (AI)
          6. Verify     re-read the code, drop false alarms           (AI)
          7. Report     rewrite in plain English                      (AI)
```

Scanner results go through the same verification as AI findings, so nothing depends on the AI
noticing it.

```
backend/app/
  api/         HTTP and WebSocket routes
  agents/      the five AI steps and the graph that runs them
  scanners/    secrets, Semgrep, Bandit, Flawfinder
  core/        settings, intake, Redis storage, AI client, grading
  data/        languages.toml
frontend/src/  see frontend/README.md
```

## Privacy

- Code is deleted when the scan ends. Reports expire after 1 hour, or 7 days once shared.
- Code is sent to the AI provider you configure. Passwords and keys that VibeCheck recognises are
  masked first, and in reports too. Pattern matching can miss unusual ones.
- A GitHub token is used once for the download. It is held in Redis until the worker picks it up, and
  is never written to the job queue, logs or disk by VibeCheck.
- Scanned code is only read, never run.

## Settings

Everything is set in `backend/.env`. [`.env.example`](backend/.env.example) lists the main options
with their defaults, and [`config.py`](backend/app/core/config.py) has them all.

| Setting | Default | |
|---|---|---|
| `LLM_PROVIDER` | `google` | `google`, `anthropic` or `openai` |
| `LLM_MODEL` | `gemini-3.1-flash-lite` | Any model from that provider |
| `LLM_BASE_URL` | | OpenAI-compatible servers such as Ollama |
| `MAX_REPO_SIZE_MB` | `50` | If you raise it, raise `MAX_UPLOAD` below too |
| `MAX_FILES` | `500` | Most relevant files are kept |
| `SCAN_RATE_LIMIT_PER_HOUR` | `10` | Per visitor, `0` turns it off |

These are read by Docker Compose, from your shell or a `.env` file next to `docker-compose.yml`:
`FRONTEND_PORT` (3001), `BACKEND_PORT` (8000), `WORKER_CONCURRENCY` (2), `MAX_UPLOAD` (60m).

## API

```bash
curl -F url=https://github.com/we45/Vulnerable-Flask-App http://localhost:3001/api/scan/github
curl -F file=@project.zip http://localhost:3001/api/scan/zip
curl http://localhost:3001/api/scan/$SCAN_ID/progress
curl http://localhost:3001/api/scan/$SCAN_ID/result
```

Interactive documentation: <http://localhost:8000/docs>.

## Development

```bash
# Backend (Python 3.12)
cd backend
pip install -r requirements.txt -r requirements-dev.txt
pytest && ruff check .

# Frontend (Node 22), using the backend from Docker
cd frontend
pnpm install && pnpm dev
```

## Troubleshooting

| Problem | Fix |
|---|---|
| "The AI provider rejected the API key" | Check the key and `LLM_PROVIDER` in `backend/.env`, then `docker compose up -d` |
| "The AI provider is rate limiting us" | Wait a minute, or use a model with a higher limit |
| Stuck on "Waiting for a free scanner" | `docker compose logs worker` |
| "Semgrep did not finish" | Semgrep downloads its rules, so the worker needs internet access |

VibeCheck finds common problems. It does not replace a professional audit for apps that handle
payments, health data or anything else critical.
