# Pipeline Security Policy

This policy defines which findings block a release, how exceptions are handled and how
fast vulnerabilities must be fixed. It is enforced automatically by `.github/workflows/ci.yml`.

## 1. Quality gates (blocking thresholds)

| Control | Tool | Blocking threshold | Non-blocking (reported only) |
|---|---|---|---|
| Secrets | Gitleaks | any finding | — |
| SAST | Semgrep | severity ERROR | WARNING, INFO |
| SAST | Bandit | severity HIGH | MEDIUM, LOW |
| Dependencies (SCA) | Trivy fs | HIGH, CRITICAL | MEDIUM, LOW |
| Dockerfile | Hadolint | error | warning, info |
| Container image | Trivy image | HIGH, CRITICAL **with a fix available** | unfixed CVEs, MEDIUM, LOW |
| IaC / config | Trivy config | HIGH, CRITICAL | MEDIUM, LOW |
| DAST | OWASP ZAP baseline | Medium, High | Low, Informational |
| Unit tests / lint | pytest, Ruff | any failure | — |

Gates read the SARIF / JSON reports; a gate failure stops the pipeline before the image is
pushed or deployed. Reports are always uploaded first, so a blocked run can be analysed.

## 2. Rollout approach

New controls start in **audit mode** (report only) and switch to **blocking mode** once the
baseline is clean. This was applied to the SAST/SCA scanners (audit → blocking) and to DAST
(High only → Medium and above).

## 3. Vulnerability remediation deadlines

| Severity | Deadline on `main` |
|---|---|
| Critical | 24 hours |
| High | 7 days |
| Medium | 30 days |
| Low / Informational | best effort, reviewed monthly |

Dependabot opens update pull requests weekly; they must pass the full pipeline before merge.

## 4. Exceptions and false positives

An exception is allowed only when a finding is a false positive or a documented accepted risk.

1. Open a pull request adding the exception to the tool's suppression file:
   - ZAP: `.zap/rules.tsv` (`<rule id>	IGNORE	(justification)`)
   - Trivy: `.trivyignore` (CVE ID + comment)
   - Semgrep: `# nosemgrep: <rule-id>` with a comment on the same line
   - Bandit: `# nosec <test-id>` with a comment on the same line
2. The justification must state why the finding does not apply and what mitigates it.
3. The pull request must be approved by the code owner (CODEOWNERS).
4. Exceptions are reviewed when the related code changes, and at least each semester.

### Current accepted risks

| Rule | Tool | Justification |
|---|---|---|
| 10202 Absence of Anti-CSRF Tokens | ZAP | The application has no authentication and no session: there is no user privilege for a CSRF attack to abuse. To revisit if authentication is added. |

### Accepted by design

- Unfixed OS CVEs in the base image are reported but do not block, since no patched package
  exists yet. The image applies all available Debian security updates at build time.

## 5. Supply chain and deployment rules

- Only images **signed by this repository's pipeline on `main`** (Cosign keyless, verified
  by certificate identity and OIDC issuer) can be deployed to staging or production.
- Each image ships with a CycloneDX SBOM attached as a signed attestation.
- Production deployment requires manual approval in the `production` environment.
- Secrets are never committed: they come from GitHub environment secrets or are generated per run.
- GitHub Actions are pinned by commit SHA; third-party tool images are pinned by version.
