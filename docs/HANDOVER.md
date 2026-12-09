# Handover

_Last updated: 2026-12-09 (M0 implemented on `feature/m0-scaffolding`, not yet committed)._

## Status

- `develop` exists on GitHub (docs bootstrap commit `82622a0`). `main` still has only the initial commit.
- **M0 code is written and passing locally** on `feature/m0-scaffolding` (staged, not committed):
  uv project, FastAPI `/healthz` + Mangum handler, tests incl. network guard (ADR-010), ruff/mypy
  strict, pre-commit, `reusable-python-quality.yml`, `ci.yml` with `branch-policy`.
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
4. **Branching:** `feature/*` → `develop` → `main`, releases tagged `vX.Y.Z` on `main` (ADR-008).
   `develop` deploys to `test`, `main` to `production`, both in one AWS account (ADR-009). See `docs/branching.md`.

## Open decisions

- M3: DynamoDB on-demand vs small provisioned capacity (free-tier fit). See `docs/branching.md`.
- Inconsistencies raised before M0 (T4 cooldown vs cache key, which URL to fetch, `502` vs T10,
  unsalted URL hash in logs, allowlist skipping redirect checks) are still to be resolved, at the latest in M1/M2.

## Next steps

1. Ben reviews the M0 diff; commit and push `feature/m0-scaffolding`; open PR into `develop`.
2. Ben applies the GitHub settings in `docs/branching.md` (steps 1–7) if not done yet.
3. Confirm the first Actions run is green, then add required checks `quality / python-quality` and
   `branch-policy` to both rulesets (step 8 / checklist).
4. Merge into `develop` (squash); PR `develop` → `main` (merge commit); tag `v0.1.0` on `main`. M0 done.
5. Ben fills in "Ben's review" for the pre-M0 and M0 rows in `docs/ai-usage.md`.
6. Next: M1 (static signals). Resolve the open inconsistencies relevant to M1 first.

## Session log

| Date | Milestone | What happened | Next |
|---|---|---|---|
| 2026-12-09 | — | Docs drafted (design, threat model, plan, ADRs). | Resolve repo hosting; start M0. |
| 2026-12-09 | — | CLAUDE.md improved; commands moved to `.claude/commands/`; ADR-001 accepted (GitHub Actions), ADR-007 added (no custom domain); docs updated from GitLab to GitHub. | Approve M0 plan; implement M0. |
| 2026-12-09 | — | Branching strategy and environments documented (`docs/branching.md`, ADR-008, ADR-009); plan, design and threat model updated. | Create `release/M0`; GitHub settings; implement M0. |
| 2026-12-09 | — | Branching changed to `feature/*` → `develop` → `main` with tags (ADR-008 revised); `docs/branching.md` rewritten. | Create `develop`; GitHub settings; implement M0. |
| 2026-12-09 | M0 | `develop` pushed. M0 implemented on `feature/m0-scaffolding`; all local checks green; ADR-010 added. | Commit, PR, first CI run, required checks, release `v0.1.0`. |
