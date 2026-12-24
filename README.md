# DevSecOps CI/CD Pipeline — Secure Delivery of a Flask Application

End-of-year project (PFA, 5th year, Cybersecurity & Networks — EMSI Rabat, 2026-2027).

A complete CI/CD chain built with **GitHub Actions** that automatically detects vulnerabilities,
blocks non-compliant releases and protects itself, from the first commit to production.

## Architecture

```mermaid
flowchart LR
    A[Commit / PR] --> B[Lint + unit tests]
    A --> C[Code security<br/>Gitleaks · Semgrep · Bandit · Trivy SCA]
    B --> D[Build image]
    C --> D
    D --> E[Hadolint · Trivy image/config<br/>SBOM CycloneDX]
    E --> F{Gate}
    F -- KO --> X[Pipeline blocked]
    F -- OK --> G[Push to GHCR<br/>Cosign keyless signature]
    G --> H[Staging via Terraform<br/>signature verified]
    H --> I[OWASP ZAP DAST]
    I --> J{Gate}
    J -- KO --> X
    J -- OK --> K[Manual approval]
    K --> L[Production VM<br/>signature verified]
```

| Stage | Tools | Blocks on |
|---|---|---|
| Lint & tests | Ruff, pytest | any failure |
| Secrets | Gitleaks (pre-commit + CI) | any secret |
| SAST | Semgrep, Bandit | HIGH / ERROR |
| SCA | Trivy (filesystem) | HIGH / CRITICAL |
| Dockerfile | Hadolint | error level |
| Image & IaC | Trivy image + config | fixable HIGH / CRITICAL |
| SBOM | Trivy (CycloneDX), attested with Cosign | — |
| Signature | Cosign keyless (Sigstore, OIDC) | unsigned image cannot deploy |
| DAST | OWASP ZAP baseline | Medium and above (except accepted risks) |
| Production | GitHub environment with required reviewer | manual approval |

All findings are centralized in **Security → Code scanning** (SARIF).
Pipeline thresholds and exceptions are defined in [SECURITY-POLICY.md](SECURITY-POLICY.md).

## Repository structure

```
app/                 Flask application (web UI + REST API + PostgreSQL)
tests/               Unit tests (pytest)
terraform/           Infrastructure as code (Docker provider): staging and production
.github/workflows/   ci.yml (full pipeline), scorecard.yml (OpenSSF Scorecard)
.github/             dependabot.yml, CODEOWNERS
.zap/rules.tsv       Documented DAST exceptions (accepted risks)
docs/                Developer guide, metrics
Dockerfile           Multi-stage, non-root, no pip at runtime
docker-compose.yml   Local development
```

## Run locally

```bash
cp .env.example .env
docker compose up --build
# http://localhost:5000
```

Unit tests:

```bash
pip install -r requirements-dev.txt
pytest
```

## Deployment

- **Staging**: ephemeral, created by Terraform on the CI runner, attacked by ZAP, then destroyed.
- **Production**: Ubuntu Server VM with a self-hosted runner (label `production`).
  Requires manual approval in the `production` environment. The database password comes from
  the environment secret `PROD_DB_PASSWORD`; Terraform state is kept in `/opt/devsecops`.

Both environments verify the Cosign signature before deploying, and run the container hardened:
read-only filesystem, all Linux capabilities dropped, `no-new-privileges`, non-root user.

## Pipeline self-protection

- Actions pinned by commit SHA, scanner images pinned by version, updated weekly by Dependabot
- Minimal `GITHUB_TOKEN` permissions per job; keyless signing (no stored keys)
- Protected `main` branch (no force push, no deletion), CODEOWNERS
- Approval required for workflows from external contributors
- OpenSSF Scorecard published on every push to `main`

## Demo scenario

1. Commit a vulnerable change (hard-coded secret or vulnerable dependency) → pipeline **blocked**
2. Fix it → pipeline green → approve → new build version visible in the app footer

See [docs/DEVELOPER-GUIDE.md](docs/DEVELOPER-GUIDE.md) and [docs/METRICS.md](docs/METRICS.md).
