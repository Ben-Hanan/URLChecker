# Architecture decision records

Add a new record for every choice between real alternatives. Keep each one short.
Status is one of: Proposed, Accepted, Superseded.

Template:
```
## ADR-NNN: Title
Status: Proposed | Accepted | Superseded by ADR-MMM
Date:
Context: what problem or constraint forces a choice.
Options: the realistic alternatives.
Decision: what we chose.
Consequences: what gets better, what gets worse, what we must watch.
```

---

## ADR-001: Repository hosting and CI platform
Status: Accepted
Date: 2026-12-09
Context: The repo is on GitHub. The original plan called for reusable GitLab CI/CD templates, which
would mean GitLab as primary or a paid GitLab tier to run CI for an external repo.
Options: (a) GitLab primary with push mirror to GitHub; (b) GitHub primary, GitLab mirror running CI
(external-repo CI needs a paid GitLab tier); (c) GitHub only with GitHub Actions.
Decision: (c) GitHub + GitHub Actions, for now. Reusable CI is built as GitHub reusable workflows
(`on: workflow_call` with typed `inputs`) plus composite actions where step-level reuse fits better.
AWS access from CI uses GitHub's OIDC provider.
Consequences: One remote and one platform; no mirroring. The reusable-workflow design (parameterised,
pinned, least-privilege `permissions:`) carries over to GitLab `spec: inputs`, but the job description
names GitLab specifically, so the README should explain the mapping. Revisit if a GitLab version is wanted later.

## ADR-002: Python stack
Status: Accepted
Date: 2026-12-09
Context: Need a typed, testable HTTP API that runs locally and on Lambda.
Options: FastAPI + Mangum; plain Lambda handlers; Flask.
Decision: FastAPI + Pydantic + Mangum, managed with `uv`.
Consequences: Same app runs locally and on Lambda; automatic OpenAPI docs. Slightly larger package; cold start to be measured in M5.

## ADR-003: Rules-based scoring instead of ML for v1
Status: Accepted
Date: 2026-12-09
Context: Verdicts must be explainable, and there is no labelled, licensable training set of Singapore scam URLs.
Options: Weighted rules; a trained classifier; an LLM judgment.
Decision: Weighted, config-driven rules with named signals.
Consequences: Every verdict is explainable and unit-testable. Lower ceiling on accuracy and easier for attackers to evade; ML can be added later as one more signal.

## ADR-004: Lambda outside a VPC; SSRF handled in application code
Status: Accepted
Date: 2026-12-09
Context: Network checks need outbound internet. Inside a VPC that requires a NAT gateway (roughly USD 30+/month), which breaks the near-zero-cost goal.
Options: Lambda in VPC + NAT + egress controls; Lambda outside VPC with application-level SSRF guard.
Decision: Outside a VPC. `safe_fetch` enforces the T1–T3 controls, and the Lambda role grants nothing sensitive.
Consequences: Near-zero cost. Security relies on application code being correct, so SSRF tests are mandatory and run in CI. In a production setting, revisit with VPC egress filtering as a second layer.

## ADR-005: REST API Gateway instead of HTTP API
Status: Accepted
Date: 2026-12-09
Context: Need per-client keys, throttling and quotas without writing an authoriser.
Options: REST API with API keys + usage plans; HTTP API with a Lambda authoriser.
Decision: REST API.
Consequences: Throttling and quotas are configuration, not code. Slightly higher per-request cost than HTTP API (negligible at this scale).

## ADR-006: RDAP instead of WHOIS for domain age
Status: Accepted
Date: 2026-12-09
Context: Need registration dates reliably.
Options: WHOIS text parsing; RDAP JSON.
Decision: RDAP.
Consequences: Structured JSON, standard format. Some TLDs lack RDAP; those become `checks_skipped`.

## ADR-007: No custom domain for the API
Status: Accepted
Date: 2026-12-09
Context: The API needs a public endpoint for the demo and load test.
Options: The default API Gateway URL; a custom domain with Route 53 + ACM.
Decision: Use the default API Gateway URL.
Consequences: No hosted-zone cost, no certificate or DNS to manage. The URL is less tidy and changes if the API is recreated; the README must give the endpoint from `terraform output`.

## ADR-008: Feature → develop → main branching with test and production environments
Status: Accepted (revised 2026-12-09, before any code: a release-branch-per-milestone model was
first chosen, then replaced by a long-lived `develop` branch)
Date: 2026-12-09
Context: `main` must be protected and represent what is in production. The project wants a test
deployment before production, and a clear release point that can be tagged.
Options: (a) trunk-based / GitHub flow: short feature branches into `main`, `main` deploys;
(b) a release branch per milestone (`release/M<n>`) as the working branch, merging into `main`;
(c) `feature/*` → long-lived `develop` → `main` (simplified Git Flow, without release or hotfix branches).
Decision: (c). `develop` deploys to `test`; `main` deploys to `production` after a manual
environment approval; each release is a `develop` → `main` PR merged with a merge commit and,
once production deploys exist (M3), tagged `vX.Y.Z` on `main`. A required `branch-policy` CI check enforces the allowed source branches,
because GitHub rulesets cannot. Details in `docs/branching.md`.
Consequences: One stable test environment matches one integration branch, so there is no "only one
release branch at a time" constraint as in (b). Releases are decoupled from milestones and are
visible as tags. Costs: two long-lived branches to keep in step (`develop` → `main` must never be
squashed); feature PRs must target `develop`, not the default branch; and more process than (a),
which a solo project would not strictly need. It is kept because it demonstrates a controlled
test → prod promotion.

## ADR-009: Test and production in one AWS account
Status: Accepted
Date: 2026-12-09
Context: Two environments are wanted (ADR-008), but the project runs on a single free-tier AWS account.
Options: (a) separate AWS accounts under AWS Organizations; (b) one account, environments
separated by naming, Terraform state and per-environment IAM roles; (c) one Terraform root with
API Gateway stages for test and prod.
Decision: (b). Separate Terraform roots (`infra/envs/test`, `infra/envs/prod`) over shared modules;
resources prefixed `urlchecker-<env>-`; one deploy role per environment, trusted only for the matching
GitHub environment and scoped to its own resource prefix and state key; a read-only plan role for
pull requests; permissions boundaries on any IAM role a deploy role creates.
Consequences: Stays free and simple; the same modules would work unchanged across accounts. Isolation
depends on IAM policy correctness rather than an account boundary, so a policy mistake could let test
affect prod; account-wide quotas (Lambda concurrency, CloudWatch free tier) are shared. Option (a) is
the production-grade answer and is noted in the README. Option (c) was rejected because stages share
one Lambda role and one state, which gives no IAM separation.

## ADR-010: Enforce "no real network in unit tests" with an in-repo fixture
Status: Accepted
Date: 2026-12-09
Context: CLAUDE.md requires that no unit test reaches the network. As a convention alone, one
unmocked call in M2 (`safe_fetch`, RDAP) could silently hit real hosts, or pass only when online.
Options: (a) convention and code review only; (b) the `pytest-socket` plugin; (c) a small autouse
fixture in `tests/conftest.py` that patches `socket.connect`/`connect_ex` and the DNS functions.
Decision: (c). Non-loopback connects and every DNS lookup raise `NetworkAccessError`. Loopback IP
literals are allowed because asyncio on Windows builds its internal socket pair over 127.0.0.1.
The guard has its own tests (`tests/test_network_guard.py`).
Consequences: No extra dependency, about 40 readable lines, and behaviour we fully understand. Less
battle-tested than `pytest-socket` (for example it does not cover raw `_socket` use by C
extensions). Integration tests that genuinely need the network, if ever added, must opt out
explicitly and must not run in the default suite.

## ADR-011: Run pyright (strict) alongside mypy
Status: Accepted
Date: 2026-12-09
Context: VS Code's Pylance (pyright) flagged a test passing a `SimpleNamespace` where mangum's
`LambdaContext` protocol was expected; mypy accepted it because typeshed types
`SimpleNamespace.__getattribute__` as returning `Any`. The two checkers disagree in practice, and
what the editor shows should match what CI enforces.
Options: (a) mypy only, accept editor/CI drift; (b) replace mypy with pyright; (c) run both;
(d) basedpyright instead of pyright.
Decision: (c). `pyright[nodejs]` as a dev dependency (Node ships as a wheel, so no runtime download),
`typeCheckingMode = "strict"` over `src` and `tests`, run locally, in pre-commit, and in CI through
the reusable workflow's optional `run-pyright` input.
Consequences: Editor and CI agree; pyright strict already caught an `Any` leak in the test network
guard. Costs: a ~45 MB dev dependency, a few seconds per run, and occasional duplicate or conflicting
reports between the two checkers. If they conflict persistently, drop mypy rather than add ignores.
