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
| 2026-12-09 | Project docs | Drafted design, threat model, plan and ADRs from Ben's chosen direction (projects #1 + #6). | TODO (Ben) | Reviewed by Ben before M0. |
