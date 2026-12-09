# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Read this first in every session. Then read `docs/HANDOVER.md` for current status and next steps.

## What this project is

URLChecker is a scam link checker API. A caller sends a URL; the service returns a risk score, a verdict
(`low` / `medium` / `high`) and a list of human-readable reasons (signals).

It is a **portfolio project** it must demonstrate, in this order of importance:

1. **Thoughtful design decisions**, written down with trade-offs (`docs/decisions.md`).
2. **Security built in from the start** (`docs/threat-model.md`), especially SSRF protection.
3. **Effective use of Claude Code**, with human review recorded (`docs/ai-usage.md`).
4. **AWS + Terraform**, least-privilege IAM, observability.
5. **Reusable CI/CD workflows** for different use cases: GitHub Actions reusable workflows
   in `.github/workflows/reusable-*.yml` (ADR-001).
6. Python quality: typed, tested, readable.

Small and finished beats large and half-done. Do not add scope beyond `docs/plan.md` without asking.

## Owner context

- Owner: Ben. Experienced Java/AWS/Terraform engineer; Python is the language being showcased.
- Dev machine: **Windows**, VS Code, Claude Code in the VS Code terminal. Prefer commands that work
  in PowerShell. Use `uv` for Python.
- Repo and CI: GitHub + GitHub Actions. No custom domain; the API uses the API Gateway URL.
- AWS region: `ap-southeast-1` (Singapore). Keep everything inside the free tier where possible.

## Key documents

| File | Purpose |
|---|---|
| `docs/HANDOVER.md` | Current status, next steps, open decisions. **Update at the end of each session.** |
| `docs/plan.md` | Milestones with acceptance criteria. Work one milestone at a time. |
| `docs/design.md` | Architecture, API contract, signals, scoring, infrastructure. |
| `docs/threat-model.md` | Threats T1–T11 and mitigations. Every security control references a threat id in a comment or test name. |
| `docs/decisions.md` | Architecture decision records (ADRs). Add one for any non-trivial choice. |
| `docs/ai-usage.md` | Log of how Claude Code was used and what the human reviewed or changed. |
| `docs/branching.md` | Branch rules, CI/CD triggers, test/prod environments, GitHub repo settings. |

## Architecture in brief

Request flow for `POST /v1/check` (details in `docs/design.md`):

1. `normalise` parses the URL, lower-cases and IDNA-encodes the host, and strips the query and fragment.
   From here on only the normalised form is logged, cached or echoed.
2. **Allowlist short-circuit:** if the *registered domain* (Public Suffix List, offline snapshot) is an
   official brand domain, return `low` with an `allowlisted` reason. Never match on substrings (T11).
3. **Static signals:** pure functions `(ParsedUrl, Context) -> Signal | None`, all registered in
   one list. No network.
4. **Network signals** (redirects, TLS, RDAP domain age) go only through `net/safe_fetch` or
   `net/rdap`. A check that fails or times out is listed in `checks_skipped`; it is never treated as "safe" (T10).
5. `scoring` sums the points (capped at 100) and maps the total to a verdict. Points, severities and
   thresholds are config; brands are data (`data/brands.yaml`). Neither is hard-coded in logic.
6. Results are cached in DynamoDB (TTL 24h), keyed by a hash of the normalised URL. `cache.py` has an
   in-memory fake for tests.

Infra: Terraform with `infra/bootstrap` (one-time setup: state bucket, GitHub OIDC provider, per-environment
deploy roles and a read-only plan role), `infra/modules`, and `infra/envs/test` + `infra/envs/prod` in one AWS
account (ADR-009). The Lambda is deliberately **not in a VPC** (ADR-004), so SSRF protection
lives entirely in application code. That is why the SSRF tests are mandatory.

## Branching (ADR-008, details in `docs/branching.md`)

- `main` = production. It only receives PRs from `develop` (merge commit, never squash); production releases are tagged `vX.Y.Z` on `main` (none before the first deploy, expected in M3).
- `develop` = integration branch; pushes deploy to `test`. It only receives PRs from `feature/*` (squash).
- `feature/<short-name>` = all work, branched from an up-to-date `develop`, PR back into `develop`.
- Never commit directly to `main` or `develop`. Before writing code, check the current branch; if it
  is not a `feature/*` branch, say so and suggest `git switch develop ; git pull ; git switch -c feature/<name>`.

## How to work in this repo

1. **Plan before coding.** For each milestone, propose a short plan (files, tests, risks) and wait
   for Ben's approval before writing code.
2. **Tests first or alongside.** Every signal and every security control needs unit tests.
   Network calls are always mocked in unit tests; no test may reach the real internet. An autouse
   fixture in `tests/conftest.py` enforces this (ADR-010): non-loopback connects and all DNS lookups
   raise `NetworkAccessError`. Do not weaken it to make a test pass; mock the call instead.
3. **Small commits** with clear messages. Do not commit or push unless Ben asks.
4. **Record decisions.** If you choose between real alternatives, add an ADR to `docs/decisions.md`.
5. **Record AI usage.** At the end of a milestone, append an entry to `docs/ai-usage.md`
   (what was delegated, what Ben reviewed/changed/rejected, how it was verified). Leave the
   "Ben's review" column for Ben to fill or confirm; never invent his feedback.
6. **Update `docs/HANDOVER.md`** before ending a session.

## Commands

```powershell
uv sync                                         # install deps
uv run pre-commit install                       # once per clone: ruff, mypy, secret checks on commit
uv run pytest                                   # all tests
uv run pytest tests/path/test_x.py::test_name   # single test
uv run pytest tests/security                    # SSRF / security suite only
uv run pytest --cov=urlchecker                  # coverage
uv run ruff check . ; uv run ruff format .
uv run mypy                                     # strict; checks src and tests
uv run pyright                                  # strict; second checker, matches VS Code (ADR-011)
uv run uvicorn urlchecker.api:app --reload      # run API locally
uv run python scripts/evaluate.py               # offline precision/recall (from M1)
cd infra/envs/test ; terraform fmt -check ; terraform validate ; terraform plan   # or infra/envs/prod
```

## Custom commands (`.claude/commands/`)

- `/next-milestone [M#]`: propose the plan for the next milestone, then wait for approval.
- `/threat-review`: review uncommitted changes against the threat model; no edits.
  (Named this way to avoid clashing with the built-in `/security-review`.)
- `/wrap-up`: run checks, update HANDOVER, ADRs and ai-usage, suggest a commit message.

## Hard rules (security and ethics)

- **Never fetch a user-supplied URL except through `urlchecker.net.safe_fetch`.** It enforces the
  SSRF controls in `docs/threat-model.md` (scheme allowlist, DNS resolution + private/reserved IP
  blocking at every redirect hop, no proxies, timeouts, size limits, max redirects).
- **Never put secrets in code, tests, Terraform, or CI files.** AWS access in CI uses GitHub Actions
  OIDC with a short-lived role; no static AWS keys anywhere.
- **IAM is least privilege.** No `*` actions or resources unless an ADR justifies it.
- **Do not crawl scam or phishing sites.** Evaluation uses public URL *lists* and static
  signals only; live checks happen only when a user calls the API for one URL.
- **Logs must not contain full URLs with query strings** (they can carry tokens or personal data).
  Log the normalised host and a hash of the full URL.
- Use only public or synthetic data. No real personal data.

## Code style

- Python 3.12, type hints everywhere, `ruff` for lint and format, `mypy` and `pyright` (both strict)
  for types. Code must pass both; fix the cause rather than adding `type: ignore`.
- Pydantic models for API input/output. FastAPI for the HTTP layer; `mangum` adapts it for Lambda.
- Each risk signal is a small pure function with its own tests, registered in one place.
- Prefer the standard library and small, well-known dependencies. Justify new dependencies.
