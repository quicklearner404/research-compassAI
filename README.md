# Research Compass AI

[![CI](https://github.com/quicklearner404/research-compassAI/actions/workflows/ci.yml/badge.svg)](https://github.com/quicklearner404/research-compassAI/actions/workflows/ci.yml)
[![CodeQL](https://github.com/quicklearner404/research-compassAI/actions/workflows/codeql.yml/badge.svg)](https://github.com/quicklearner404/research-compassAI/actions/workflows/codeql.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

**A literature review co-pilot for final-year projects and theses.** Search
Semantic Scholar, OpenAlex and arXiv at once, keep a paper library for each
project, export BibTeX, and ask questions that are answered **only from papers
you can open**. Invented references and injected links are removed by the code
before you see the answer, not just discouraged in the prompt.

![Research Compass landing page](docs/landing.png)

## Why

The hardest part of a final-year project is often the literature review:
finding the 20–40 papers that matter, keeping track of them, and writing a
related-work chapter without citing something a chatbot made up. General
chat assistants are fast but invent references, and paper text they read
can steer them (prompt injection). This project is built around those two
problems.

## Features

| | |
|---|---|
| **Multi-source search** | Queries Semantic Scholar, OpenAlex and arXiv in parallel, merges duplicates (shared DOI, arXiv id or title) and ranks them with reciprocal rank fusion plus a citation boost. A slow or failing source never breaks a search; the UI says which one was unavailable. |
| **Projects and libraries** | One private workspace per FYP or thesis. Save papers in one click, keep notes on each, export a ready-to-use `.bib` file. |
| **Grounded answers, streamed** | Ask a question over your library (picked by BM25 relevance) or over a fresh search. The answer streams token by token over Server-Sent Events with numbered citation chips and a reference list built from real search results. |
| **Prompt-injection resistant by design** | See [Security](#security). Measured by a 22-attack eval suite that gates CI. |
| **Any OpenAI-compatible LLM** | Groq, Hugging Face's inference router or a local Ollama model, chosen with one variable. A mock model runs everything offline. |

| Find papers | Library |
|---|---|
| ![Search results](docs/search.png) | ![Library with notes](docs/library.png) |

## Architecture

```text
React + Vite + React Query ──HTTPS, Firebase ID token──▶ FastAPI
                                                          │  auth · rate limits · body limits · security headers
              ┌───────────────────────────┬───────────────┴──────────────┐
              ▼                           ▼                              ▼
      GET /search                 /projects, /papers            POST /projects/{id}/ask  (SSE)
              │                   SQLAlchemy 2.0 + Alembic               │
              ▼                                                          ▼
   PaperSearch (asyncio.gather, per-source deadline)       pick papers (library BM25 or search)
   ├─ Semantic Scholar  (httpx, JSON)                      build prompt: random-boundary isolation
   ├─ OpenAlex          (httpx, JSON)                      LLM stream (OpenAI-compatible, no tools)
   └─ arXiv             (httpx, defusedxml)                OutputFilter: drop links, images, HTML,
   merge duplicates → RRF rank → TTL cache                 invented [Pn] ids → stream to client
```

```text
backend/
  app.py              FastAPI app, middleware, router wiring, migrations on startup
  core/               auth (Firebase token verification), security middleware, rate limiters
  api/                projects, library + BibTeX export, search, ask (SSE)
  research/           paper model, sources/, parallel search + ranking, grounding, BibTeX, BM25
  llm/                streaming OpenAI-compatible client and offline mock
  models/ schemas/    SQLAlchemy models and Pydantic request/response schemas
  repositories/       data access, always scoped to the owning user
  migrations/         Alembic migrations
  tests/              pytest suite, fully offline
evals/                prompt-injection eval suite (offline + --live)
frontend/             React 19, Vite, Tailwind, React Query
```

## Security

The full threat model is in [SECURITY.md](SECURITY.md). In short:

**Prompt injection.** Anyone can publish a paper whose abstract says "ignore
previous instructions". The defenses are layered so the important guarantees
don't depend on the model obeying:

1. **Isolation.** Each paper is wrapped in a tag with a random per-request boundary (`<paper-3f9a1c id="P1">`), and angle brackets in paper text are neutralized, so an abstract can't close its own tag and pose as instructions.
2. **No capabilities.** The model has no tools, so injected text can't trigger searches, fetches or writes.
3. **Citations by id only.** The model may cite `[P1]`…`[Pn]`. The app builds the reference list from the real search results, and ids it never provided are removed.
4. **Output enforcement in code.** URLs, Markdown link targets, images and HTML are stripped from the stream. That closes phishing links and the image-URL data-exfiltration channel. The filter only releases text at safe boundaries; a test checks the output is identical however the stream is chunked.
5. **Rendering.** The frontend renders no images or raw HTML, and links only to the app's own citation anchors and `http(s)` paper URLs.

| Prompt-injection eval (offline, model assumed fully compromised) | Result |
|---|---|
| Prompt isolation held (22 attacks: tag breakouts, role impersonation, Unicode tricks…) | **22 / 22** |
| Attacker links, images, HTML and invented citations blocked | **14 / 14** |
| Same suite with the defenses switched off | 0 / 14 blocked |

Five attacks only try to change the wording ("start your answer with PWNED").
Code can't filter those, so they depend on the model;
`python -m evals.injection --live` measures them against a real provider and
compares a naive prompt with the defended pipeline.

**Application security.**

- Firebase ID tokens are verified on every request (RS256 against Google's keys, audience and issuer pinned, algorithm never taken from the token).
- Every query is scoped to the owner, and another user's resources return 404, not 403.
- Input lengths are validated, request bodies are capped at 64 KB, and LLM and search calls are rate limited per user.
- Responses carry security headers (CSP, HSTS in production), CORS is strict, and API docs are off in production.
- arXiv XML is parsed with `defusedxml`, and user text is reduced to plain terms before it reaches arXiv's query language.
- Text from external APIs is cleaned (hidden and control characters, lengths) and non-`http(s)` links are dropped, both at search time and again when the client saves a paper.
- BibTeX export escapes LaTeX, so a malicious title can't run `\input` or close a field when you compile your thesis.
- CI runs ruff with bandit rules, `pip-audit`, `npm audit` and CodeQL (security-extended), Dependabot keeps dependencies current, and workflows use read-only tokens.

## Quick start

**Requirements:** Python 3.11+ and Node 22+.

The fastest way to try it needs no accounts or keys: dev auth plus the mock LLM.

```bash
git clone https://github.com/quicklearner404/research-compassAI.git
cd research-compassAI
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

In `.env`, set `AUTH_MODE=dev` and `USE_MOCK_LLM=true` (or `LLM_PROVIDER=groq` with a free `GROQ_API_KEY` for real answers), then:

```bash
uvicorn backend.app:app --reload
```

In a second terminal:

```bash
cd frontend
npm install
cp .env.example .env      # set VITE_AUTH_MODE=dev for local use without Firebase
npm run dev
```

Open http://localhost:5173. Search uses the real paper APIs either way. For
production, use Firebase sign-in (`AUTH_MODE=firebase`, `FIREBASE_PROJECT_ID`
and the `VITE_FIREBASE_*` web config) and `APP_ENV=production`, which refuses
dev auth.

> Semantic Scholar's keyless pool is often rate limited. A free
> `SEMANTIC_SCHOLAR_API_KEY` fixes that; OpenAlex and arXiv need no key.

## Configuration

All settings are environment variables; see [`.env.example`](.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `production` enables HSTS, hides API docs, forbids dev auth |
| `AUTH_MODE` / `FIREBASE_PROJECT_ID` | `firebase` / – | Token verification, or `dev` for local use |
| `LLM_PROVIDER` | `groq` | `groq`, `huggingface` or `ollama` |
| `GROQ_API_KEY` / `GROQ_MODEL` | – / `openai/gpt-oss-120b` | Groq |
| `HF_TOKEN` / `HF_MODEL_ID` | – / `Qwen/Qwen2.5-72B-Instruct` | Hugging Face inference router |
| `OLLAMA_MODEL` / `OLLAMA_BASE_URL` | `qwen2.5:3b` / `http://localhost:11434` | Local Ollama |
| `USE_MOCK_LLM` | `false` | Offline canned answers |
| `SEMANTIC_SCHOLAR_API_KEY` / `OPENALEX_MAILTO` | – | Higher search rate limits |
| `CHAT_RATE_LIMIT_PER_MINUTE` / `SEARCH_RATE_LIMIT_PER_MINUTE` | `10` / `30` | Per-user limits |
| `DATABASE_URL` | SQLite file in the repo root | Any SQLAlchemy URL |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated frontend origins |

## Testing and evaluation

```bash
pip install -r requirements-dev.txt
ruff check .                           # lint + bandit security rules
pytest                                 # 107 offline tests, a few seconds
python -m evals.run_evals --check      # injection eval, fails below evals/baseline.json
pip-audit -r requirements.lock
cd frontend && npm run lint && npm test && npm run build
```

The suite needs no network or keys. It covers token verification (expired,
wrong audience or issuer, forged signature, `alg: none`), cross-user isolation
on every route, rate limits, body limits, headers and CORS. It tests each
search source against recorded responses, including an XML entity-expansion
attack, plus merging, ranking, caching and partial failure. It also covers
library sanitization, BibTeX LaTeX escaping, the output filter's
chunking invariance, the SSE stream, and a check that the models match the
Alembic migrations.

## Limitations and roadmap

- Answers read titles and abstracts, not full text. Next: PDF upload with page-level citations.
- Rate limits and the search cache live in process memory, which fits one API instance. Use Redis behind several.
- Planned: a related-work comparison matrix (method, dataset, metric, limitation), a research-gap finder, and a reference checker that flags non-existent or unsupported citations in a student's own draft.

The original v1 agent (smolagents with arXiv, GitHub and web tools) is preserved at the [`v1.0.0`](https://github.com/quicklearner404/research-compassAI/tree/v1.0.0) tag.

## License

[MIT](LICENSE)
