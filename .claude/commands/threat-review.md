Do a security review of the current uncommitted changes (`git diff` and new files).

Check them against every threat in docs/threat-model.md and the hard rules in CLAUDE.md. In particular:
- Any outbound request not going through `urlchecker.net.safe_fetch`.
- Full URLs or query strings reaching logs, cache keys, errors or responses.
- Secrets, keys or tokens in code, tests, Terraform or CI files.
- IAM statements with `*` actions or resources, or broader than needed.
- Missing tests for a security control.

Report findings as a list: file and line, threat id, what could go wrong, suggested fix.
Do not change any files.
