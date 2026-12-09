# Design

## 1. Problem

People in Singapore receive scam messages containing links that impersonate banks, government
services, delivery companies and marketplaces. A fast, explainable check of a single link helps
a person (or an upstream system) decide whether to trust it.

## 2. Goals and non-goals

**Goals**
- Given one URL, return a risk score (0–100), a verdict and the reasons behind it.
- Explainable: every point in the score traces to a named signal with a human-readable detail.
- Fast: p95 latency under 300 ms for cached results and under 3 s for fresh checks.
- Safe to run: the service must never become a tool to attack internal networks (SSRF) or others.
- Cheap: runs inside the AWS free tier at portfolio traffic levels.

**Non-goals (v1)**
- No machine learning model. Rules first; ML is a possible later extension.
- No browser rendering or screenshotting of pages. No page content analysis.
- No user accounts or front end. Callers use an API key.
- No bulk crawling of scam sites.

## 3. API contract

`POST /v1/check`

Request:
```json
{ "url": "https://dbs-sg-secure.example-login.xyz/verify?id=123" }
```

Response `200`:
```json
{
  "url_normalised": "https://dbs-sg-secure.example-login.xyz/verify",
  "registered_domain": "example-login.xyz",
  "verdict": "high",
  "score": 82,
  "signals": [
    { "id": "brand_in_subdomain", "severity": "high", "points": 35,
      "detail": "Subdomain contains the brand 'dbs' but the registered domain is not dbs.com.sg" },
    { "id": "suspicious_tld", "severity": "medium", "points": 15, "detail": "TLD '.xyz' is frequently abused" },
    { "id": "young_domain", "severity": "high", "points": 32, "detail": "Domain registered 6 days ago" }
  ],
  "checks_skipped": [],
  "cached": false,
  "checked_at": "2026-12-09T10:00:00Z"
}
```

- `url_normalised` drops the query string and fragment so tokens are not echoed or stored.
- `checks_skipped` lists network checks that timed out or were blocked, so a missing signal is
  never silently treated as "safe".
- Errors: `400` invalid URL or disallowed scheme, `401/403` missing or bad API key,
  `429` rate limited, `502` upstream failure. Error bodies never echo the full input URL.

`GET /healthz` returns `200 {"status": "ok"}`.

## 4. Signals

Each signal is a pure function `(ParsedUrl, Context) -> Signal | None` registered in one list.
Static signals need no network; network signals go through `safe_fetch` or a vetted client.

| Group | Signal id | What it checks | Network |
|---|---|---|---|
| Structure | `ip_literal_host` | Host is an IP address | No |
| Structure | `userinfo_in_url` | `user@host` trick (`https://dbs.com.sg@evil.xyz`) | No |
| Structure | `excessive_subdomains` | Many subdomain levels | No |
| Structure | `long_url` / `many_special_chars` | Length and obfuscation heuristics | No |
| Structure | `non_https` | Plain `http` | No |
| Structure | `url_shortener` | Known shortener domain | No |
| Structure | `suspicious_tld` | TLD on a configurable abused-TLD list | No |
| Lookalike | `punycode_homograph` | IDN / punycode host, mixed scripts, confusable characters | No |
| Lookalike | `brand_in_subdomain` | Protected brand appears outside the registered domain | No |
| Lookalike | `typosquat` | Registered domain within small edit distance of a protected brand domain | No |
| Domain | `young_domain` | Registration age via **RDAP** (not WHOIS) | Yes |
| TLS | `new_certificate` / `cert_mismatch` | Certificate age, issuer, hostname match | Yes |
| Redirects | `redirect_chain` | Number of hops, cross-domain hops, ends on a different registered domain | Yes |
| Reputation (stretch) | `known_bad` | Lookup against a public list such as URLhaus | Yes |

**Protected brands** live in `src/urlchecker/data/brands.yaml`: name, official registered domains,
keywords. Start with common Singapore impersonation targets (government services, major banks,
postal and logistics, telcos, marketplaces). Keep it data, not code.

**Domain parsing** uses the Public Suffix List with an **offline snapshot** (e.g. `tldextract`
configured not to fetch at runtime), so behaviour is deterministic and testable.

## 5. Scoring

- Score = sum of signal points, capped at 100. Points and severities live in config, not code.
- Verdict thresholds: `low` < 30 ≤ `medium` < 60 ≤ `high` (tunable via config).
- An allowlist of official brand domains short-circuits to `low` (with an `allowlisted` reason),
  so `dbs.com.sg` itself is never flagged for containing "dbs".
- Rules-based scoring is a deliberate choice (see ADR-003): explainable, testable, no training data.

## 6. Evaluation

`scripts/evaluate.py` measures precision and recall of the **static signals only** on:
- Positive set: a public phishing/scam URL list (for example an OpenPhish or URLhaus export),
  downloaded once as a file. URLs are parsed, **never visited**.
- Negative set: top sites from a public ranking list (for example Tranco), plus the brand allowlist.

Report the confusion matrix and the top false positives. These numbers go in the README and
are the "result" for the resume bullet.

## 7. Architecture

```
Client ──HTTPS + API key──> API Gateway (REST, usage plan: throttle + quota)
                                  │
                                  ▼
                       Lambda (Python 3.12, FastAPI + Mangum)
                         │            │                 │
                         ▼            ▼                 ▼
                  DynamoDB cache   safe_fetch ──> target site (redirects, TLS)
                  (TTL 24h)        RDAP client ──> RDAP servers
                         │
                         ▼
                  CloudWatch logs (structured JSON, no query strings), metrics, alarms
```

Infrastructure is Terraform in `infra/`:
- `infra/modules/` — `lambda_api`, `dynamodb_cache`, `observability`.
- `infra/envs/test/`, `infra/envs/prod/` — wire the same modules together per environment; remote
  state in one S3 bucket with separate keys and the native lock file. Both live in one AWS account (ADR-009).
- `infra/bootstrap/` — one-time: state bucket, GitHub Actions OIDC provider, one deploy role per
  environment and a read-only plan role for pull requests. See `docs/branching.md`.

Key infrastructure choices (details in `docs/decisions.md`):
- **REST API Gateway** (not HTTP API) because it has native API keys and usage plans.
- **Lambda not in a VPC.** A VPC would need a NAT gateway (not free) for outbound calls.
  SSRF is mitigated in application code instead, and the Lambda's IAM role cannot reach
  anything sensitive anyway. Trade-off recorded in ADR-004.
- **DynamoDB on-demand** with TTL for the cache; key is a hash of the normalised URL.
- **Least-privilege IAM**: the Lambda role can only read/write the cache table and write its own logs.
- **Budget alarm** on the AWS account and **CloudWatch alarms** on 5xx rate and p95 latency.

## 8. Repository layout (target)

```
src/urlchecker/
  api.py             FastAPI app + Mangum handler
  models.py          Pydantic request/response models
  config.py          settings, points, thresholds
  normalise.py       parsing, normalisation, punycode handling
  scoring.py         combine signals into score + verdict
  cache.py           DynamoDB cache (interface + in-memory fake for tests)
  net/safe_fetch.py  SSRF-guarded HTTP client
  net/rdap.py        RDAP domain-age client
  signals/           one module per signal group
  data/brands.yaml   protected brands and official domains
tests/               unit tests mirror src/; tests/security/ for SSRF cases
scripts/evaluate.py  offline precision/recall evaluation
infra/               Terraform (bootstrap, modules, envs/test, envs/prod)
.github/workflows/   reusable-*.yml (reusable workflows) + ci.yml / deploy.yml (this project's pipelines)
.github/actions/     composite actions for step-level reuse
docs/                design, threat model, plan, decisions, AI usage, handover, ci.md
```

## 9. CI/CD: reusable GitHub Actions workflows

Platform choice is ADR-001. Reusable workflows live in `.github/workflows/` (GitHub requires that)
and use `on: workflow_call` with typed `inputs`, so other repos can call them as well as this one:

| Workflow / action | Use case | Jobs |
|---|---|---|
| `reusable-python-quality.yml` | Any Python project | ruff lint/format check, mypy, pytest with coverage report and threshold |
| `reusable-security-scan.yml` | Any repo | secret detection (e.g. `gitleaks`), dependency audit (`pip-audit`), SAST (e.g. `bandit` or CodeQL), IaC scan (e.g. `checkov` or `trivy config`) |
| `reusable-terraform.yml` | Any Terraform root | fmt, validate, tflint, `plan` on pull requests (plan uploaded as artifact), `apply` on main behind a GitHub Environment |
| `.github/actions/aws-oidc` (composite) | Any job needing AWS | GitHub OIDC token → `AssumeRoleWithWebIdentity` via `aws-actions/configure-aws-credentials`; no stored keys |
| `reusable-lambda-package.yml` | Python Lambda | build a deterministic zip from the uv lock file, upload as artifact |

Conventions: each workflow declares minimal `permissions:` (`id-token: write` only where OIDC is needed);
third-party actions are pinned to a commit SHA (T8). `ci.yml` (pull requests and pushes) and
`deploy.yml` (`develop` → test, `main` → production) are built from the reusable workflows;
branch and trigger rules are in `docs/branching.md`. `docs/ci.md` documents each workflow's
inputs with a usage example.

## 10. Observability

- Structured JSON logs: request id, normalised host, URL hash, verdict, score, latency, cache hit,
  skipped checks. Never the full URL.
- Custom metrics: checks per verdict, cache hit rate, signal fire counts, upstream timeouts.
- Alarms: 5xx rate, p95 latency, throttles. Simple dashboard in Terraform.
