# How Claude Code was used

This log is the evidence for the README section "How I used Claude Code". It records what was
delegated to Claude Code, what Ben reviewed, changed or rejected, and how the result was verified.

**Rules for Claude:** append one entry per milestone (or per significant task). Fill in "Delegated"
and "Verification" factually. Leave "Ben's review" as `TODO (Ben)` for Ben to complete; never
invent his feedback.

## Working approach
- Ben writes or approves the design and threat model; Claude Code proposes plans and code.
- Nothing is merged without Ben reading the diff. AI-generated code meets the same bar as
  hand-written code: tests, types, lint, security scan.
- Security-critical code (`safe_fetch`, IAM policies, CI OIDC) gets a line-by-line human review,
  recorded below.

## Log

| Date | Milestone / task | Delegated to Claude Code | Ben's review (kept / changed / rejected, and why) | Verification |
|---|---|---|---|---|
| 2026-12-09 | Project docs | Drafted design, threat model, plan and ADRs from Ben's chosen direction (projects #1 + #6). | Nothing much to say here, claude followed the prompt, did research into the threat model and set up the project. | Reviewed by Ben before M0. |
| 2026-12-09 | Pre-M0 setup | Improved CLAUDE.md; moved custom commands into `.claude/commands/` (renamed `security-review` → `threat-review`); converted docs from GitLab to GitHub Actions (ADR-001); proposed and documented branching and environments (ADR-008, ADR-009) and the GitHub settings checklist. Raised 8 inconsistencies in the docs (still open, see HANDOVER). | Ben chose GitHub over GitLab and no custom domain; rejected the first branching proposal (release branch per milestone) in favour of `feature/*` → `develop` → `main`; chose to tag `main`. I felt that a cleaner way to do releases was to have a good branch strategy. Explored different branching options and this works for someone solo | Docs grep-checked for leftover GitLab / `release/` references. |
| 2026-12-09 | M0 scaffolding | Plan proposed, then implemented on `feature/m0-scaffolding`: uv project (Python 3.12, `uv_build`), FastAPI `/healthz` + Mangum handler, strict mypy and ruff config, pre-commit, `.gitattributes`, network-guard fixture with its own tests (ADR-010), reusable `python-quality` workflow (SHA-pinned actions, read-only permissions, inputs via env), `ci.yml` with `branch-policy` (refuses fork heads). Switched test client dependency from `httpx` to `httpx2` after a Starlette deprecation warning. | Read through the code and tests and I'm not fully convinced, will try things locally myself | Locally: 9 tests pass, 100% coverage; ruff, ruff format, mypy (strict, src + tests) and all pre-commit hooks pass. `branch-policy` script exercised in Bash against 8 branch combinations (2 allowed, 6 refused), all as expected. GitHub Actions run not yet seen. |
| 2026-12-09 | M0 follow-up: pyright | Ben noticed a Pylance error that mypy and CI missed (`SimpleNamespace` passed as mangum's `LambdaContext`). Claude explained the checker difference, replaced the fake with a complete `FakeLambdaContext` dataclass, then at Ben's request added pyright strict to dev deps, pre-commit and CI (ADR-011). Pyright strict found one more `Any` leak in the network guard, which was fixed. | Ben spotted the original issue in the editor and asked for pyright in CI. May need to do some research into how to avoid such gotchas | pyright (0 errors), mypy, ruff, ruff format and 9 tests pass locally. |
