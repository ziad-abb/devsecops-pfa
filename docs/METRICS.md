# DevSecOps Metrics — Before / After

"Before" = tag `v1-baseline` (CI with lint, tests and build only).
"After" = current pipeline on `main`. Values come from GitHub Actions run history and
Security → Code scanning.

## 1. Security controls

| | Before (v1-baseline) | After |
|---|---|---|
| Automated security controls | 0 | 11 (Gitleaks, Semgrep, Bandit, Trivy SCA, Hadolint, Trivy image, Trivy config, SBOM, Cosign sign/verify, ZAP, manual approval) |
| Blocking quality gates | 0 | 3 (code, image, DAST) + production approval |
| Supply-chain guarantees | none | signed images, signed SBOM, SHA-pinned actions, Dependabot |

## 2. Vulnerabilities detected and fixed

| # | Detected by | Finding | Severity | Detected (run) | Fixed (run) | Time to fix |
|---|---|---|---|---|---|---|
| 1 | Trivy SCA + Dependabot | Outdated Flask, psycopg2, gunicorn (Flask session caching CVE + 3 Dependabot alerts) | Low → High | CI #2 | CI #3 | ≈ 7 min |
| 2 | Trivy image | 5 fixable HIGH/CRITICAL CVEs in the image (base image packages / pip) | High / Critical | CI #4 (blocked) | CI #5 | ≈ 9 min |
| 3 | OWASP ZAP | Missing CSP, anti-clickjacking, X-Content-Type-Options, Permissions-Policy, COOP/COEP/CORP headers | 2 Medium + 5 Low | CI #6 | CI #7 | ≈ 11 min |
| 4 | OWASP ZAP | Absence of anti-CSRF tokens | Medium | CI #6 | accepted risk (documented) | — |

- Mean time to remediate (MTTR) on detected issues: **≈ 9 minutes**
- Vulnerabilities that reached production after the gates were enabled: **0**
- Before: none of these issues would have been detected; all would have shipped.

## 3. False positives and exceptions

| Metric | Value |
|---|---|
| Distinct findings reported | ≈ 20 |
| Exceptions granted | 1 (ZAP 10202, documented in SECURITY-POLICY.md) |
| False-positive / accepted-risk rate | ≈ 5 % |

## 4. Pipeline duration

| Stage | Before | After |
|---|---|---|
| Lint + unit tests | 10 s | 10 s |
| Code security (parallel) | — | ≈ 1 min 10 s |
| Build + image scan + SBOM + sign | 32 s (build only) | ≈ 1 min 15 s |
| Staging deploy + ZAP + destroy | — | ≈ 1 min 35 s |
| **Total automated time to "ready for production"** | **57 s** | **≈ 4 min** |
| Production deploy (after approval) | — | ≈ 1–2 min |

The security stages add about 3 minutes, mostly ZAP and image scanning. Code security runs in
parallel with tests to keep developers' feedback fast.

## 5. Repository posture

| Metric | Value |
|---|---|
| OpenSSF Scorecard score (first scan, 24 Dec 2026) | **5.9 / 10** — Dangerous-Workflow 10, Binary-Artifacts 10, Branch-Protection 3, Code-Review 0 (solo developer), Maintained 0 (repository younger than 90 days) |
| Dependabot update PRs merged after passing the pipeline | 5 (all Actions major updates, incl. Cosign v4) |
| Open code scanning alerts on `main` | 0 |
