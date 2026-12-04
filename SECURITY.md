# Security

## Reporting a vulnerability

Please report security issues privately through
[GitHub's private vulnerability reporting](https://github.com/quicklearner404/research-compassAI/security/advisories/new)
rather than in a public issue.

## Threat model

| Asset | Threat | Mitigation | Where |
|---|---|---|---|
| A student's projects, library and notes | Another user reads or edits them | Firebase ID token verified on every request; every query filtered by owner uid; foreign ids answer 404, so they can't be probed | `backend/core/auth.py`, `backend/api/deps.py`, repositories |
| API access | Forged or replayed tokens | RS256 only, against Google's signing keys; `aud`/`iss` pinned to the project; `exp`/`iat`/`sub` required; tokens checked server-side | `backend/core/auth.py` |
| The answer a student reads | Prompt injection in paper titles/abstracts | Random-boundary isolation, angle brackets neutralized, a system prompt that marks paper text as data, and no tools | `backend/research/grounding.py` |
| The student's browser and data | Injected phishing links, image-URL exfiltration, XSS via model output | URLs, link targets, images and HTML stripped from the stream; the frontend renders no images or raw HTML and only `http(s)` links | `OutputFilter`, `AnswerView.jsx` |
| Integrity of references | Invented citations | The model cites `[Pn]` ids only; unknown ids are dropped; references are built from real search results | `OutputFilter`, `assign_refs` |
| The student's thesis build | LaTeX injection through paper metadata | Every BibTeX value LaTeX-escaped, including braces and backslashes | `backend/research/bibtex.py` |
| The server | Malicious API responses | `defusedxml` for arXiv; response size cap; timeouts; no redirects followed; text cleaned and links restricted to http(s) | `backend/research/sources/` |
| Search queries | Query-language injection into arXiv | User text reduced to plain terms before building the query | `backend/research/sources/arxiv.py` |
| Provider bill and quotas | Abuse by one account | Per-user sliding-window limits on LLM and search calls; 64 KB body cap; input length validation | `backend/core/security.py`, schemas |
| Stored data | Client-supplied junk or hostile paper fields | Server recomputes paper keys and re-cleans every field on save; libraries capped at 500 papers | `backend/schemas/library.py` |
| Deployment config | Dev conveniences reaching production | `AUTH_MODE=dev` refused when `APP_ENV=production`; API docs off and HSTS on in production | `config.py`, `backend/app.py` |
| Supply chain | Vulnerable dependencies | Pinned lock file, `pip-audit`, `npm audit`, CodeQL, Dependabot; CI tokens read-only | `.github/` |

## Known limitations

- Attacks that only change an answer's wording, such as "start with PWNED",
  can't be filtered by code. They depend on the model following its system
  prompt. Measure them with `python -m evals.injection --live`.
- Rate limits are per process. Behind several API instances they should
  move to a shared store such as Redis.
- A student's own notes and saved papers are their own input. They reach
  only that student's prompts, which pass through the same output filter.
