# Plan

Work one milestone at a time. Each milestone ends with: tests passing, docs updated
(`HANDOVER.md`, any new ADRs), and an entry in `ai-usage.md`. Target: M0–M5 in about two weeks
of part-time work.

## M0 — Scaffolding and CI skeleton (½–1 day)
- `uv` project, Python 3.12, `src/` layout, `ruff`, `mypy`, `pytest`, `pytest-cov`, `pre-commit`.
- `.gitignore` (Python, Terraform, `.env`, editor files).
- FastAPI app with `GET /healthz` and a test.
- Repo hosting resolved: GitHub + GitHub Actions (ADR-001). `develop` created; M0 work on
  `feature/m0-scaffolding` (ADR-008).
- First version of `.github/workflows/reusable-python-quality.yml` and a `ci.yml` that calls it,
  plus the `branch-policy` job (PRs into `develop` only from `feature/*`, into `main` only from `develop`).
- GitHub repo settings, rulesets and environments configured per `docs/branching.md`.

**Done when:** `uv run pytest` passes locally, the GitHub Actions run of lint + tests is green, and
the feature branch is merged into `develop` and `develop` into `main` through PRs with the required
checks. (No tag: tagging starts with the first production release, see `docs/branching.md`.)

## M1 — Static signals and scoring (2–3 days)
- `normalise.py`: parse, lower-case host, IDNA/punycode handling, strip query/fragment, reject
  bad schemes and control characters (T6, T11).
- All static signals from `docs/design.md` §4, plus `brands.yaml` and the allowlist.
- `scoring.py` with config-driven points and thresholds.
- `POST /v1/check` returning static results only (network checks listed in `checks_skipped`).
- `scripts/evaluate.py` with a small committed sample dataset; README gets first numbers.

**Done when:** every signal has positive and negative tests; allowlist bypass tests pass; coverage ≥ 90% on `signals/` and `scoring.py`.

## M2 — Safe network checks (3 days)
- `net/safe_fetch.py` implementing all T1–T3 controls. **Write `tests/security/test_ssrf.py` first.**
- Redirect-chain signal, TLS certificate signal, RDAP domain-age signal.
- Overall per-check deadline; failures become `checks_skipped` (T10).

**Done when:** all SSRF tests pass; no unit test touches the real network; a manual check of a few
known-good URLs behaves sensibly.

## M3 — AWS deployment (2–3 days)
- `infra/bootstrap`: state bucket (encrypted, versioned, private), GitHub Actions OIDC provider,
  `urlchecker-deploy-test`, `urlchecker-deploy-prod` and read-only `urlchecker-plan` roles (ADR-009).
- `infra/envs/test` and `infra/envs/prod` over the same modules; resources prefixed `urlchecker-<env>-`.
- `infra/modules`: `lambda_api` (Lambda + REST API Gateway + API key + usage plan),
  `dynamodb_cache` (on-demand, TTL), `observability` (log retention, alarms, dashboard).
- `cache.py` backed by DynamoDB, with an in-memory fake for tests.
- Budget alarm on the account.

**Done when:** `terraform apply` in `envs/test` and `envs/prod` each produce a working endpoint; the test
deploy role is shown to be unable to modify prod resources; IAM reviewed for least privilege and the
review noted in `ai-usage.md`; `terraform destroy` cleans up fully.

## M4 — Reusable GitHub Actions workflows (2 days)
- `reusable-security-scan.yml`, `reusable-terraform.yml`, `reusable-lambda-package.yml`, the
  `.github/actions/aws-oidc` composite action; finish `reusable-python-quality.yml`.
- All workflows use `workflow_call` inputs with sensible defaults, minimal `permissions:`, and
  SHA-pinned third-party actions; `docs/ci.md` with usage examples.
- Pipeline (see `docs/branching.md`): PR → quality + security + `terraform plan` (read-only role);
  push to `develop` → package + `apply` to `test`; push to `main` → package + `apply` to `production`
  after environment approval.

**Done when:** a pull request shows all checks green, and deploy runs with no stored AWS keys.

## M5 — Polish and evidence (1–2 days)
- Load test (e.g. `locust` or `k6`) against the deployed API; record p50/p95 for cached and fresh checks.
- README: problem, architecture diagram, how to run, evaluation results, latency numbers,
  security summary, **"How I used Claude Code"** section drawn from `ai-usage.md`.
- `scripts/teardown` instructions; confirm the AWS bill is ~zero.

**Done when:** a stranger could clone, read the README in five minutes, and understand the design and results.

## Stretch (only after M5)
- M6: async batch checks via SQS → Lambda with a dead-letter queue (event-driven, matches the job description).
- M7: `known_bad` signal from a public reputation feed, refreshed on a schedule (EventBridge).

## Resume bullet target
Fill in the real numbers at the end:
> Built a scam link checker API in Python on AWS (Lambda, API Gateway, DynamoDB) with Terraform and
> reusable GitHub Actions CI/CD workflows using OIDC. Designed SSRF-safe URL fetching and explainable risk
> signals; achieved X% precision / Y% recall on public phishing data at p95 Z ms. Built with
> Claude Code, with design decisions and AI-generated code reviewed and documented.
