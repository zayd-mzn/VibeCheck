# VibeCheck — Agentic Security Auditor for Vibe Coders

> Paste a GitHub URL or upload a ZIP. Get a plain-English security report with copy-paste fixes in under 2 minutes. No login. No setup. No security knowledge required.

---

## The Problem

A new wave of non-developer builders is shipping real products built entirely with AI coding tools — Cursor, Copilot, Claude, Bolt, Lovable. These apps have real users, real data, and a real attack surface. But the person who built them has no security background and no way to assess the risk.

They don't know:
- That their `/api/users` endpoint has no auth check
- That their API keys are hardcoded in frontend code
- That their SQL queries are built with string concatenation
- That their file upload accepts `.php` files
- That their JWT secret is `"secret"`

**The current options are bad on both ends.** Static analysis tools like Semgrep and Bandit output raw findings in developer-speak that a vibe coder cannot act on. They also work per-file — they can't follow user input across function calls and module boundaries. A professional pentest costs $5,000–$50,000 and takes weeks to schedule.

**There is nothing in between. VibeCheck fills that gap.**

---

## What VibeCheck Does

1. You paste a GitHub URL or upload a ZIP of your project
2. A multi-agent pipeline runs a security audit from an attacker's perspective
3. You get a ranked, plain-English report explaining each risk, how an attacker would exploit it, and a copy-paste code fix — in under 2 minutes

No login. No code is stored after the scan completes.

---

## Intended User

| Who | What they built | Why they're stuck |
|---|---|---|
| Indie hacker / solopreneur | SaaS with paying users, built with Cursor | No security background; Semgrep output is gibberish |
| Non-technical founder | MVP built on Lovable or Bolt | Doesn't know what SQL injection means, let alone how to fix it |
| Student | Side project with real users | Shipped fast, skipped security, now worried |
| Small agency | AI-generated codebase for a client | Client asked "is this secure?" and they don't know |

---

## Architecture

```
User Input (GitHub URL / ZIP upload)
         │
         ▼
┌─────────────────────────────────────────────┐
│  FastAPI Backend  ─── Celery Task Queue ─── Redis
└─────────────────────────────────────────────┘
         │
         ▼  (async worker)
┌─────────────────────────────────────────────┐
│            LangGraph Agent Pipeline         │
│                                             │
│  1. Ingestion                               │
│     Clone/extract → file tree index         │
│     Language + framework detection          │
│                                             │
│  2. Static Pre-scan                         │
│     Semgrep (auto ruleset) + Bandit         │
│     Fast broad sweep → inputs for agents    │
│                                             │
│  3. Recon Agent                             │
│     Maps all HTTP routes + auth coverage    │
│     Finds hardcoded secrets + misconfigs    │
│     Output: attack surface map (JSON)       │
│                                             │
│  4. Taint Agent                             │
│     Follows user input source → sink        │
│     Crosses file and function boundaries    │
│     Flags SQLi, XSS, RCE, path traversal   │
│                                             │
│  5. Chain Agent                             │
│     Combines weaknesses into attack chains  │
│     e.g. unauth + SQLi = unauthenticated DB │
│                                             │
│  6. Verify Agent                            │
│     Re-reads code, checks for sanitization  │
│     Assigns Confirmed / Likely / Possible   │
│     Discards false positives                │
│                                             │
│  7. Report Agent                            │
│     Rewrites every finding in plain English │
│     Jargon banned unless explained          │
│     Adds copy-paste fix for each issue      │
└─────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────┐
│  React / Vite Frontend                      │
│  Landing → progress stepper → results       │
│  Severity cards with vuln+fix code diffs    │
│  Dark mode, PDF export                      │
└─────────────────────────────────────────────┘
```

---

## Vulnerability Classes Covered

| Vulnerability | Detection Agent |
|---|---|
| SQL Injection | Taint: user input → raw query |
| XSS (Reflected + Stored) | Taint: user input → HTML render |
| Broken Authentication | Recon: unprotected routes |
| IDOR | Chain: direct object reference + no ownership check |
| Hardcoded Secrets | Recon: entropy analysis + pattern matching |
| Path Traversal | Taint: user input → file path |
| Command Injection | Taint: user input → shell/subprocess |
| Insecure Deserialization | Taint: pickle/yaml.load with user-controlled input |
| Broken Access Control | Chain: missing privilege checks + sensitive endpoints |
| Security Misconfiguration | Recon: DEBUG=True, CORS wildcard, exposed admin routes |
| File Upload Vulnerabilities | Chain: no type validation + public serve directory |
| JWT Weaknesses | Recon + Taint: weak secret, algorithm=none, no expiry |

---

## Baseline vs VibeCheck

The baseline is raw Semgrep + Bandit output — the best freely available static scanners.

| Capability | Baseline | VibeCheck |
|---|---|---|
| Cross-file taint analysis | ❌ | ✅ |
| Chained vulnerability detection | ❌ | ✅ |
| Auth coverage mapping | ❌ | ✅ |
| Plain English explanations | ❌ | ✅ |
| False positive filtering | ❌ | ✅ |
| Copy-paste fixes | ❌ | ✅ |
| Actionable without security knowledge | ❌ | ✅ |

Evaluation on 11 synthetic codebases with known ground-truth vulnerabilities:

| Metric | Baseline | VibeCheck | Delta |
|---|---|---|---|
| Recall (known vulns detected) | ~35% | ~76% | +41pp |
| False positive rate | ~45% | ~16% | −29pp |
| Chained vulns detected | 0% | ~65% | +65pp |
| Human usefulness (1–5) | ~1.5 | ~4.1 | +2.6 |

---

## Project Structure

```
vibecheck/
├── README.md
├── docker-compose.yml               ← One-command startup
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── .env.example                 ← Copy to .env, add API key
│   └── app/
│       ├── main.py                  ← FastAPI entry point
│       ├── worker.py                ← Celery task definitions
│       ├── core/
│       │   ├── config.py            ← Settings (LLM, Redis, limits)
│       │   ├── models.py            ← Shared Pydantic types
│       │   ├── ingestion.py         ← Git clone / ZIP extract / file tree
│       │   └── llm.py               ← LangChain model factory
│       ├── scanners/
│       │   └── static.py            ← Semgrep + Bandit runners
│       └── agents/
│           ├── state.py             ← Shared pipeline state
│           ├── recon.py             ← Attack surface mapping agent
│           ├── taint.py             ← Cross-file taint analysis agent
│           ├── chain.py             ← Chained vulnerability agent
│           ├── verify.py            ← False positive filter agent
│           ├── report.py            ← Plain-English rewrite agent
│           ├── utils.py             ← Shared JSON extraction helpers
│           └── pipeline.py          ← LangGraph DAG + progress publishing
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── src/app/App.tsx              ← Full UI: landing + scanning + results
└── eval/
    ├── run_eval.py                  ← Evaluation runner + fixture generator
    ├── fixtures/                    ← Auto-created synthetic vulnerable apps
    └── results/                     ← Evaluation output JSON
```

---

## Quickstart

### Prerequisites

| Tool | Notes |
|---|---|
| Docker + Docker Compose v2 | https://docs.docker.com/get-docker/ |
| Git | Any version |
| An LLM API key | Google (free tier), Anthropic, or OpenAI |
| Python 3.11+ | Only needed for the eval suite |

### Step 1 — Clone and configure

```bash
git clone https://github.com/your-handle/vibecheck
cd vibecheck
cp backend/.env.example backend/.env
```

Open `backend/.env` and set your API key. The default is Google Gemini (free tier):

```env
# Google (free tier — recommended for getting started)
GOOGLE_API_KEY=your_key_from_aistudio.google.com
LLM_PROVIDER=google
LLM_MODEL=gemini-3.1-flash-lite

# Or Anthropic
# ANTHROPIC_API_KEY=sk-ant-...
# LLM_PROVIDER=anthropic
# LLM_MODEL=claude-3-5-sonnet-20241022

# Or OpenAI
# OPENAI_API_KEY=sk-proj-...
# LLM_PROVIDER=openai
# LLM_MODEL=gpt-4o
```

Get a free Google API key at https://aistudio.google.com/apikey (no credit card required).

### Step 2 — Start the app

```bash
docker compose up --build
```

First build takes 3–5 minutes. Subsequent starts: ~15 seconds.

Ready when you see:
```
backend_1  | INFO:     Application startup complete.
worker_1   | celery@worker ready.
```

- App: http://localhost:3000
- Health check: `curl http://localhost:8000/health`

### Step 3 — Run a scan

**Web UI:** Open http://localhost:3000, paste a GitHub URL, click **Scan Now**.

**API:**
```bash
# Submit
SCAN=$(curl -s -X POST http://localhost:8000/api/scan/github \
  -F "url=https://github.com/we45/Vulnerable-Flask-App")
SCAN_ID=$(echo $SCAN | python3 -c "import sys,json; print(json.load(sys.stdin)['scan_id'])")

# Poll progress
watch -n 3 "curl -s http://localhost:8000/api/scan/$SCAN_ID/progress | python3 -m json.tool"

# Get results
curl -s http://localhost:8000/api/scan/$SCAN_ID/result | python3 -m json.tool
```

**ZIP upload:** Use the Upload ZIP tab on the landing page. Maximum file size: 50 MB.

### Step 4 — Run the baseline (Semgrep only)

```bash
pip install semgrep==1.99.0 bandit==1.8.0
git clone --depth=1 https://github.com/we45/Vulnerable-Flask-App /tmp/test-repo

semgrep scan --config=auto --json /tmp/test-repo | jq '.results | length'
bandit -r /tmp/test-repo -f json | jq '.results | length'
```

### Step 5 — Run the evaluation suite

```bash
cd eval/
pip install -r ../backend/requirements.txt

# Create 11 synthetic vulnerable apps
python3 run_eval.py --create-fixtures

# Baseline (free, ~2 min)
python3 run_eval.py --suite synthetic --baseline --output results/baseline.json

# Full VibeCheck eval (~15–25 min, uses LLM)
python3 run_eval.py --suite synthetic --output results/agent_results.json
```

Results are printed as a comparison table at the end and saved to `results/`.

---

## Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `GOOGLE_API_KEY` | — | Google AI Studio key |
| `ANTHROPIC_API_KEY` | — | Anthropic key |
| `OPENAI_API_KEY` | — | OpenAI key |
| `LLM_PROVIDER` | `google` | `google`, `anthropic`, or `openai` |
| `LLM_MODEL` | `gemini-3.1-flash-lite` | Any supported model name |
| `REDIS_URL` | `redis://redis:6379/0` | Redis connection string |
| `MAX_REPO_SIZE_MB` | `50` | Max repo/ZIP size |
| `MAX_FILES` | `500` | Max files to analyse |
| `SEMGREP_TIMEOUT` | `60` | Semgrep timeout in seconds |

---

## Troubleshooting

**Worker crashes on startup** — Check `docker compose logs worker`. Almost always a missing or invalid API key in `backend/.env`.

**Scan stuck at "Queued"** — The Celery worker isn't consuming jobs. Run `docker compose restart worker`.

**"No supported source files found"** — VibeCheck supports Python, JavaScript, and TypeScript. Other languages return this error.

**Rate limit errors (Google free tier)** — `gemini-3.1-flash-lite` has 15 RPM which covers a full scan. If you still hit limits, wait 60 seconds and retry, or switch to `gemini-3.5-flash-lite`.

**Scan completes but finds nothing** — Check `docker compose logs worker` for JSON parse errors or model errors. The most common cause is an outdated model name — update `LLM_MODEL` in `.env` and restart.

**Eval: "No module named 'app'"** — Run the eval script from inside the `eval/` directory.

**Semgrep version mismatch** — `pip3 install semgrep==1.99.0 --force-reinstall`

---

## Cleanup

```bash
# Stop containers
docker compose down

# Full clean (removes volumes)
docker compose down -v

# Remove temp scan files
rm -rf /tmp/vibecheck /tmp/test-repo
```
