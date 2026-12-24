# Developer Guide

How to work on this repository without breaking the security pipeline.

## 1. Setup

```bash
git clone https://github.com/ziad-abb/devsecops-pfa.git
cd devsecops-pfa
pip install -r requirements-dev.txt pre-commit
pre-commit install          # enables the Gitleaks secret check before every commit
cp .env.example .env        # local secrets only, never committed
docker compose up --build   # http://localhost:5000
```

## 2. Workflow

1. Create a branch, make your change, run `ruff check app tests` and `pytest` locally.
2. Commit: the pre-commit hook scans your changes for secrets and refuses the commit if it finds one.
3. Open a pull request to `main`. The pipeline runs lint, tests, code security and image scans.
4. Merge only when all checks are green. Merging to `main` deploys to staging, runs ZAP,
   then waits for approval before production.

## 3. When the pipeline fails

| Failing step | Meaning | What to do |
|---|---|---|
| Lint / tests | code style or test failure | fix locally, rerun `ruff` and `pytest` |
| Quality gate (code security) | secret, HIGH SAST finding or vulnerable dependency | open the run log: the gate lists each blocking finding; see Security → Code scanning for details |
| Image quality gate | fixable HIGH/CRITICAL CVE in the image | update the dependency or base image |
| DAST quality gate | ZAP found a Medium/High issue in the running app | fix the issue (often a missing security header or input handling) |
| Verify image signature | the image was not signed by this pipeline | never deploy images built elsewhere |

## 4. Golden rules

- Never commit secrets, even for a test: they stay in Git history. If it happens, rotate the secret immediately.
- Do not disable a scanner or lower a threshold to make a pipeline pass.
- If a finding is a false positive, follow the exception process in [SECURITY-POLICY.md](../SECURITY-POLICY.md).
- Keep user input parameterized (SQL) and escaped (templates); the app already does both.
