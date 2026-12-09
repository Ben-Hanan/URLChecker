# Threat model

A URL checker takes untrusted input and, for some checks, **makes outbound requests to it**. That
makes it an attractive tool for attackers. This document lists what could go wrong and how the
design prevents it. Every security control in code should reference a threat id below in a
comment or test name.

## Assets
- The AWS account and anything reachable from the Lambda (instance metadata, other AWS APIs).
- The API's availability and its reputation (it must not be used to attack third parties).
- Callers' URLs, which may contain tokens or personal data in query strings.
- CI/CD credentials and the Terraform state.

## Threats and mitigations

| Id | Threat | Mitigation | Test |
|---|---|---|---|
| T1 | **SSRF**: attacker submits `http://169.254.169.254/...`, `http://localhost`, a private IP, or a public hostname that resolves to a private IP, to reach internal services or credentials. | `safe_fetch` only allows `http`/`https`; resolves DNS itself and rejects private, loopback, link-local, multicast, reserved and IPv6 equivalents (including IPv4-mapped IPv6); connects to the **vetted IP** (no second lookup); re-checks **every redirect hop**; ignores proxy environment variables. Lambda is outside a VPC and its role has no sensitive permissions (defence in depth). | `tests/security/test_ssrf.py` with a case per address class, decimal/octal/hex IP encodings, IPv6, and redirect-to-private. |
| T2 | **DNS rebinding**: hostname resolves to a public IP at check time and a private IP at connect time. | Resolve once, validate, then connect to that IP with the original `Host` header / SNI. | Mock resolver returning different answers on each call. |
| T3 | **Resource exhaustion**: slow servers, huge responses, infinite redirects, decompression bombs. | Connect/read timeouts, overall deadline per check, max redirects (5), max bytes read (e.g. 64 KB, headers only where possible), no automatic decompression of bodies, `HEAD` first. | Tests with mock slow/huge/looping servers. |
| T4 | **Abuse as an attack amplifier**: using the API to make many requests to one victim site. | API keys + usage plan throttling and quota; per-host cooldown via the cache (same registered domain checked at most once per TTL); identifiable `User-Agent` with a contact URL. | Unit test of cache-based cooldown; Terraform plan shows usage plan limits. |
| T5 | **Sensitive data in logs or cache**: query strings with tokens, emails, phone numbers. | Normalise away query and fragment before logging, caching or echoing; log host + SHA-256 of full URL only; error responses never echo input. | Log-capture test asserting no query string appears. |
| T6 | **Malicious input to the parser**: very long URLs, odd Unicode, control characters, header injection via URL. | Pydantic length limit (e.g. 2,048 chars); reject control characters; IDNA encoding with errors handled; never build headers from raw input. | Property-based tests (`hypothesis`) on the normaliser. |
| T7 | **Leaked or over-privileged credentials**: static AWS keys in CI, broad IAM roles. | GitHub Actions OIDC to one deploy role per environment whose trust policy pins `repo:Ben-Hanan/URLChecker:environment:<env>` (`sub` claim); GitHub environment branch rules allow only `main` into `production` and only `develop` into `test`; each role scoped to its own `urlchecker-<env>-*` resources and state key; roles it creates must carry a permissions boundary; pull requests get only a read-only plan role; `main` and `develop` protected by rulesets (no direct pushes, no force pushes; PRs into `main` only from `develop`, into `develop` only from `feature/*`); release tags `v*` immutable; Lambda role limited to its table and log group; no `*` without an ADR. | `checkov`/`trivy` IaC scan in CI; manual IAM review recorded in `docs/ai-usage.md`. |
| T8 | **Supply-chain risk**: malicious or vulnerable dependencies, poisoned CI workflows or actions. | Locked dependencies (`uv.lock`), `pip-audit` in CI, minimal dependency set, reusable workflows called from this repo, third-party actions pinned to a commit SHA, minimal workflow `permissions:`. | CI security job must pass. |
| T9 | **Terraform state exposure**: state contains resource details. | Private S3 bucket, encryption, versioning, public access block, lock file. | Bootstrap module review. |
| T10 | **Misleading verdicts**: false "low" because a network check failed silently. | Failed or skipped checks appear in `checks_skipped`; verdict wording never says "safe", only "low risk". | Test that a timeout produces a skipped entry, not a missing one. |
| T11 | **Allowlist bypass**: `dbs.com.sg.evil.xyz` or `dbs.com.sg@evil.xyz` treated as official. | Allowlist compares the **registered domain** from the Public Suffix List, never substring matches; `userinfo` is stripped and flagged. | Explicit tests for each bypass pattern. |

## Out of scope (v1)
- Attacks on callers' own systems after they act on a verdict.
- Adversarial evasion of the scoring rules by sophisticated attackers (documented as a known limit).
