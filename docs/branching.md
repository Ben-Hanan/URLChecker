# Branching, environments and GitHub setup

Decisions: ADR-008 (branching strategy) and ADR-009 (test and production in one AWS account).

## Branches

| Branch | Purpose | Created from | Merges into | Deploys to |
|---|---|---|---|---|
| `main` | Production. Default branch. Only ever receives merges from `develop`. | — | — | `production` |
| `develop` | Integration branch. Always deployable to test. | `main` (once) | `main` (PR, at release time) | `test` |
| `feature/<short-name>` | All day-to-day work, e.g. `feature/m0-scaffolding`, `feature/safe-fetch`. | `develop` | `develop` (PR) | — (CI only) |

Rules:
- **No direct commits to `main` or `develop`.** Both only change through pull requests.
- PRs into `develop` must come from `feature/*`; PRs into `main` must come from `develop`.
  A required CI check (`branch-policy`) enforces this, because GitHub rulesets cannot restrict
  the source branch of a PR.
- `feature/*` → `develop`: **squash merge** (one commit per feature).
- `develop` → `main`: **merge commit, never squash.** Squashing would give `main` commits that
  `develop` does not have, and every later release PR would show old changes again or conflict.
- A milestone may take one or several feature branches. Releasing is decoupled from milestones:
  release when `develop` is green and tested, normally at the end of each milestone.
- Fixes go through `feature/*` → `develop` → `main` too. There are no hotfix branches; with one
  developer and a fast pipeline, they would add process without benefit.

## Releasing and tags

1. `develop` is green and the `test` deployment has been checked (from M3).
2. Open PR `develop` → `main`. CI and `branch-policy` must pass. Merge with a merge commit.
3. The push to `main` triggers the production deploy, which waits for Ben's approval (from M3).
4. Tag the **merge commit on `main`** (that is the exact code in production), with an annotated
   semantic-version tag whose message names the milestone(s) included.
   **Tagging starts with the first real release**, i.e. the first `develop` → `main` merge that
   deploys to production (expected in M3). Earlier merges into `main` (M0–M2) are not tagged:
   nothing is deployed, so there is no release to name.
   ```powershell
   git switch main ; git pull
   git tag -a v0.1.0 -m "First production release: M0-M3"
   git push origin v0.1.0
   ```
   Optionally create a GitHub Release from the tag. Tags are protected (see ruleset 6 below).

Day-to-day flow:
```powershell
git switch develop ; git pull
git switch -c feature/m1-static-signals
# ...work, commit...
git push -u origin feature/m1-static-signals   # open PR into develop (change the base from main!)
# after the PR is merged:
git switch develop ; git pull ; git branch -d feature/m1-static-signals
```

## CI/CD triggers

| Event | Workflow | What runs |
|---|---|---|
| PR into `develop` or `main` | `ci.yml` | quality (ruff, mypy, pytest) and `branch-policy`; from M4 also security scan and `terraform plan` |
| Push to `develop` (a merged feature) | `ci.yml`, then `deploy.yml` (from M3/M4) | quality, then package + `terraform apply` to **test** |
| Push to `main` (a merged release) | `deploy.yml` (from M3/M4) | package + `terraform apply` to **production**, after Ben approves the environment |

Deploy jobs use `concurrency` groups (`deploy-test`, `deploy-production`) so two runs never apply
the same Terraform state at once.

## Environments in one AWS account (ADR-009)

Test and production share one AWS account (free tier). They are separated by naming, state and IAM,
not by an account boundary:

- **Terraform roots:** `infra/envs/test` and `infra/envs/prod`, both built from the same modules.
  One state bucket, separate keys (`urlchecker/test.tfstate`, `urlchecker/prod.tfstate`).
- **Naming and tags:** every resource is named `urlchecker-<env>-*` and tagged `env=<env>`.
  Separate Lambda, REST API, API key + usage plan, DynamoDB table, log group and alarms per environment.
- **Deploy roles (created in `infra/bootstrap`):**
  - `urlchecker-deploy-test`: trusted only for `repo:Ben-Hanan/URLChecker:environment:test`;
    permissions limited to `urlchecker-test-*` resources and the test state key.
  - `urlchecker-deploy-prod`: trusted only for `repo:Ben-Hanan/URLChecker:environment:production`;
    limited to `urlchecker-prod-*` and the prod state key.
  - `urlchecker-plan`: read-only role for `terraform plan` on pull requests, trusted only for
    `repo:Ben-Hanan/URLChecker:pull_request`. Can read state and describe resources, cannot change anything.
  - IAM roles that the deploy roles create (for example the Lambda execution role) must carry a
    **permissions boundary**, enforced with an `iam:PermissionsBoundary` condition, so a deploy
    role cannot create a role more powerful than itself.
- **GitHub environment branch rules** make the role trust meaningful: only `main` can run jobs in
  `production`, only `develop` can run jobs in `test`.

Free-tier notes (check the account's own Free Tier page in the Billing console; AWS changed the
free-tier model for accounts created from July 2025):
- Idle serverless resources cost about nothing, so a second environment costs about the same as one.
  Lambda's 1M requests/month free allowance is shared by both environments.
- CloudWatch limits are account-wide: about 10 alarms, 10 custom metrics and 3 dashboards free.
  Budget per environment: ≤ 4 alarms, ≤ 5 custom metrics, 1 dashboard.
- DynamoDB: decide in M3 between on-demand (pay per request, tiny at this scale) and provisioned
  capacity at 1–2 RCU/WCU per table, which fits in the always-free 25 units.
- One AWS Budget alarm (account-wide) covers both environments.
- The test environment can be destroyed between milestones (`terraform destroy` in `infra/envs/test`)
  if anything starts to cost money.

Limit (recorded in ADR-009): one account is not a hard isolation boundary. A mistake in a deploy
role's policy could let test touch prod. In a real production setting, use separate accounts under
AWS Organizations, with the same Terraform modules.

## GitHub repository setup (checklist)

Done once, by Ben, in the GitHub web UI. Steps marked *(after first CI run)* need a check name
that only exists once `ci.yml` has run.

0. **Create `develop`** from `main` and push it, *before* enabling the rulesets. The initial docs
   commit can go straight onto `develop` as a one-off bootstrap; everything after uses feature branches.
1. **Settings → General**
   - Default branch: keep `main` (what visitors see is the released code). Remember to set the PR
     base to `develop` for feature PRs; `branch-policy` fails a feature PR aimed at `main`.
   - Pull requests: allow merge commits and squash merging; disable rebase merging.
   - Turn on "Automatically delete head branches" (cleans up merged feature branches). `develop`
     is not deleted after a release PR because ruleset 5 restricts its deletion; check this after the first release.
2. **Settings → Actions → General**
   - Actions permissions: allow GitHub-owned actions, verified creators, and these named actions:
     `astral-sh/setup-uv@*`, `aws-actions/configure-aws-credentials@*`, `hashicorp/setup-terraform@*`
     (extend as workflows need). If offered, tick "Require actions to be pinned to a full-length commit SHA" (T8).
   - Fork pull request workflows: require approval for all outside contributors.
   - Workflow permissions: **Read repository contents**; untick "Allow GitHub Actions to create and approve pull requests".
3. **Settings → Code security**: turn on Dependabot alerts, secret scanning and push protection,
   and private vulnerability reporting. Leave Dependabot *security updates* off for now: they open
   PRs against `main`, which `branch-policy` would reject. Revisit in M4 with `target-branch: develop`.
4. **Settings → Rules → Rulesets → New branch ruleset: `protect-main`**
   - Enforcement: Active. Bypass list: empty. Target: default branch (`main`).
   - Rules: restrict deletions; block force pushes; require a pull request (required approvals: 0,
     because a solo author cannot approve their own PR; allowed merge method: **merge commit only**);
     *(after first CI run)* require status checks `quality / python-quality` and `branch-policy`.
   - Leave "require branches to be up to date" **off** for `main`: after each release `main` has a
     merge commit that `develop` lacks, so this setting would force a back-merge before every release.
     It adds nothing here because `develop` is the only source.
5. **Ruleset: `protect-develop`**
   - Enforcement: Active. Bypass list: empty. Target: `develop`.
   - Rules: restrict deletions; block force pushes; require a pull request (approvals: 0; allowed
     merge method: **squash only**); *(after first CI run)* require status checks
     `quality / python-quality` and `branch-policy`, and require branches to be up to date.
6. **Tag ruleset: `protect-release-tags`**
   - Target: tags matching `v*`. Rules: restrict updates, restrict deletions, block force pushes.
     Tags can be created but never moved or removed, so a version always means the same code.
7. **Settings → Environments** (create now; add variables in M3 after `infra/bootstrap` runs)
   - `test`: deployment branches and tags → selected branches → `develop`.
     Variables: `AWS_ROLE_ARN` (test deploy role), `AWS_REGION=ap-southeast-1`.
   - `production`: deployment branches → `main` only. Required reviewers: Ben; leave
     "Prevent self-review" **off** (solo project); untick "Allow administrators to bypass configured
     protection rules" so the approval applies to Ben too. Variables: `AWS_ROLE_ARN` (prod deploy role), `AWS_REGION`.
   - Role ARNs are not secrets, so they are variables, not secrets. There are no AWS secrets at all.
