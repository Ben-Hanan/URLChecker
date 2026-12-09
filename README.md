# URLChecker

A scam link checker API: send a URL, get back a risk score, a verdict and the reasons behind it.
Built in Python on AWS with Terraform and reusable GitHub Actions workflows.

> **Status:** design stage. See [`docs/design.md`](docs/design.md) and [`docs/plan.md`](docs/plan.md).

## Why
Scam messages in Singapore often carry links that impersonate banks, government services and
delivery companies. This service gives a fast, explainable first check of a single link,
and is designed so that it can't itself be abused (see [`docs/threat-model.md`](docs/threat-model.md)).

## Highlights (planned)
- Explainable, rules-based risk signals: lookalike domains, punycode homographs, young domains, redirect chains, TLS details.
- SSRF-safe fetching with DNS-rebinding protection and per-hop redirect checks.
- AWS Lambda + API Gateway (API keys, throttling) + DynamoDB cache, all in Terraform with least-privilege IAM.
- Reusable GitHub Actions workflows: Python quality, security scanning, Terraform plan/apply, AWS OIDC (no stored keys).

## Results
_To be filled in: evaluation precision/recall and latency numbers._

## How I used Claude Code
_To be filled in from [`docs/ai-usage.md`](docs/ai-usage.md)._

## Licence
MIT
