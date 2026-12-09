# Handover

_Last updated: 2026-12-09 (M0 merged into `develop` and `main`)._

## Status

- **M0 is done.** `feature/m0-scaffolding` was squash-merged into `develop` (PR #3, `6ef6ac9`) and
  `develop` merged into `main` (PR #4, `2a525bf`). Contents: uv project, FastAPI `/healthz` + Mangum
  handler, tests incl. network guard (ADR-010), ruff + mypy + pyright strict (ADR-011), pre-commit,
  `reusable-python-quality.yml`, `ci.yml` with `branch-policy`.
- No tag on `main`: tagging starts with the first production release (expected M3).
- Custom commands in `.claude/commands/`: `/next-milestone`, `/threat-review`, `/wrap-up`.
- Known noise: Mangum emits a `DeprecationWarning` (`asyncio.get_event_loop`) in tests; upstream, harmless.

## Why this project exists

Portfolio piece to showcase design decisions, security, problem solving and effective use of coding agents
like Claude Code, plus AWS and CI/CD. See `CLAUDE.md`.

## Resolved decisions

1. **Repo and CI:** GitHub + GitHub Actions for now (ADR-001). Reusable CI is built as GitHub reusable
   workflows; AWS access uses GitHub OIDC. GitLab may be revisited later.
2. **Domain:** no custom domain; use the API Gateway URL (ADR-007).
3. **Repo is public.** Default coverage threshold in the quality workflow: 80 (may change later).
4. **Branching:** `feature/*` → `develop` → `main`; production releases tagged `vX.Y.Z` on `main`,
   starting with the first production deploy, not before (ADR-008).
   `develop` deploys to `test`, `main` to `production`, both in one AWS account (ADR-009). See `docs/branching.md`.

## Open decisions

- M3: DynamoDB on-demand vs small provisioned capacity (free-tier fit). See `docs/branching.md`.
- Inconsistencies raised before M0 (T4 cooldown vs cache key, which URL to fetch, `502` vs T10,
  unsalted URL hash in logs, allowlist skipping redirect checks) are still to be resolved, at the latest in M1/M2.

## Next steps

1. If not done yet: add required checks `quality / python-quality` and `branch-policy` to both
   rulesets, and turn on "Automatically delete head branches" (`feature/m0-scaffolding` was not
   deleted on GitHub after merge). See `docs/branching.md`.
2. Ben is trying the M0 code locally himself ("not fully convinced", see `docs/ai-usage.md`); act
   on anything he finds before building on it.
3. Next: M1 (static signals). First resolve the open inconsistencies that affect M1 (cache key vs
   per-host cooldown, allowlist vs redirect checks), then `/next-milestone M1`.

## Session log

| Date | Milestone | What happened | Next |
|---|---|---|---|
| 2026-12-09 | — | Docs drafted (design, threat model, plan, ADRs). | Resolve repo hosting; start M0. |
| 2026-12-09 | — | CLAUDE.md improved; commands moved to `.claude/commands/`; ADR-001 accepted (GitHub Actions), ADR-007 added (no custom domain); docs updated from GitLab to GitHub. | Approve M0 plan; implement M0. |
| 2026-12-09 | — | Branching strategy and environments documented (`docs/branching.md`, ADR-008, ADR-009); plan, design and threat model updated. | Create `release/M0`; GitHub settings; implement M0. |
| 2026-12-09 | — | Branching changed to `feature/*` → `develop` → `main` with tags (ADR-008 revised); `docs/branching.md` rewritten. | Create `develop`; GitHub settings; implement M0. |
| 2026-12-09 | M0 | `develop` pushed. M0 implemented on `feature/m0-scaffolding`; all local checks green; ADR-010 added. | Commit, PR, first CI run, required checks, release `v0.1.0`. |
| 2026-12-09 | M0 | Pyright strict added (ADR-011). M0 merged into `develop` and `main`. Ben decided: no tags until real production releases. Ben added his review notes to `ai-usage.md`. | Required checks; Ben's local trial; plan M1. |
