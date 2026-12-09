# Handover

_Last updated: 2026-12-09 (pre-M0; decisions resolved, no code yet)._

## Status

- Repo contains `README.md`, `LICENSE` (MIT), `.gitignore`, `CLAUDE.md`, docs and `.claude/commands/`.
- Design, threat model, plan and decisions are drafted. **No code yet.**
- Custom commands installed in `.claude/commands/`: `/next-milestone`, `/threat-review`
  (renamed from `security-review` to avoid clashing with the built-in command), `/wrap-up`.
- Next milestone: **M0, scaffolding** (see `docs/plan.md`). The M0 plan is proposed and waiting for Ben's approval.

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

1. Create `develop` from `main`, commit the current docs on it as a one-off bootstrap commit and push
   (all work so far is uncommitted on `main`).
2. Ben applies the GitHub settings in `docs/branching.md` (steps 1–7; required status checks after the first CI run).
3. Ben approves (or amends) the M0 plan; implement M0 on `feature/m0-scaffolding`.
4. At the end of M0, fill in the first entry of `docs/ai-usage.md`; PR into `develop`, then release
   `develop` → `main` and tag `v0.1.0`.

## Session log

| Date | Milestone | What happened | Next |
|---|---|---|---|
| 2026-12-09 | — | Docs drafted (design, threat model, plan, ADRs). | Resolve repo hosting; start M0. |
| 2026-12-09 | — | CLAUDE.md improved; commands moved to `.claude/commands/`; ADR-001 accepted (GitHub Actions), ADR-007 added (no custom domain); docs updated from GitLab to GitHub. | Approve M0 plan; implement M0. |
| 2026-12-09 | — | Branching strategy and environments documented (`docs/branching.md`, ADR-008, ADR-009); plan, design and threat model updated. | Create `release/M0`; GitHub settings; implement M0. |
| 2026-12-09 | — | Branching changed to `feature/*` → `develop` → `main` with tags (ADR-008 revised); `docs/branching.md` rewritten. | Create `develop`; GitHub settings; implement M0. |
