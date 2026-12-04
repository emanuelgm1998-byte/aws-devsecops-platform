# Final engineering report

AWS DevSecOps Platform · v1.0.0 · 4 December 2026

**Commercial distribution candidate · Locally validated · Live AWS deployment not tested**

## Delivery scope

The repository provides a Python CLI and installer, strict YAML configuration for three profiles, credential-isolated validation, reusable GitHub Actions, Terraform and AWS delivery workflows, signed-image controls, operational reporting and deterministic packaging. The user’s AWS credentials and account resources were not accessed. Terraform Apply, Destroy and real AWS Plan were not run. No AWS or GitHub resources were changed or published.

| Component | Implementation and verification |
|---|---|
| Installation and configuration | Windows PowerShell, Linux Bash, workspace virtual environment, separate scanner environments, three profile overlays, deterministic output and existing-worktree onboarding. Windows installation and repetition exercised. |
| DevSecOps and policy | Reusable CI/security and manual plan, protected deployment, supply-chain publication, rollback, release and optional Scorecard. Ten workflow files and the two onboarding templates checked with actionlint. GitHub service execution remains pending. |
| Supply chain | Provider and Python runtime hashes, commit-pinned actions, digest-pinned base, Syft SPDX and verification of the ZIP. Future ECR signing and verification uses exact workflow identity, SPDX and SLSA predicates. No external signatures or provenance were issued during local development. |
| Infrastructure | Bootstrapped state and IAM plus independent ECR, networking, monitoring and ECS modules. Local provider schemas and all mock scenarios passed. |
| Deployment | Development blocks plan, apply, publish, status and rollback before subprocess launch. Future AWS path checks the temporary role and account, verifies the exact saved plan and expected image, and rejects deletes and replacements. |
| Reporting and maintenance | JSON and HTML, exception records, version manifest, release notes and upgrade guidance. |
| Product integration | Standalone, existing Git worktree, existing AWS references and optional AWS Secure Cloud Foundation mappings. No dependency on the developer's infrastructure. |

## Validation results

| Check | Observed outcome |
|---|---|
| Python unit and loopback HTTP | 11 passed, including profile validation, credential filtering, prohibited operations, plan integrity, installer conflicts and ZIP extraction. |
| Python CLI and installers | Windows virtual environment installed and repeated successfully. PowerShell and Bash scripts parsed successfully. |
| JSON Schema, YAML, workflow pins and docs | Passed. Repository workflow references and documentation links checked. |
| Terraform | Format, backend-disabled initialization and validation passed in both roots. Six AWS mock plans passed, including private ECS and the existing-VPC TLS/WAF path. |
| Semgrep, Gitleaks and pip-audit | Passed using the included rules and dependency audit. |
| Checkov and TFLint | Passed. Independent Checkov JSON recorded 131 passes, zero failures and zero skipped across 53 Terraform resources, with the scanner version recorded in the lock. |
| OPA/Conftest | Four policy tests passed and Enterprise rendered configuration passed. |
| Trivy | Dockerfile configuration and reference image archive checked. Trivy found zero high or critical vulnerabilities and zero high or critical secret findings in the assembled image archive. |
| SBOM | Syft generated genuine SPDX 2.3 source inventory, including the seven hash-locked Python packages. |
| Deterministic artifact | Two builds used the same source and captured SPDX input. Independent SHA-256 comparison and extracted CLI smoke test are recorded beside the archive. |

### Checks outside local evidence

The Docker Linux engine was unavailable. For the image scan, a temporary Docker-format archive was assembled from the digest-verified Chainguard base layers, the actual application file and the Dockerfile startup configuration. The Docker engine build and container start were not exercised. Linux-native installation, hosted GitHub execution, Sigstore keyless operations, ECR/ECS deployment, AWS permissions and AWS rollback remain pending real acceptance. No production readiness or certification is asserted.

## Sequential engineering reviews

1. **Architecture and reliability.** Corrected Windows Git Bash discovery, the Terraform mock role assertion and the invalid-runtime test. Ran both mock suites again. Verified the ECS registry-first path and external ownership boundaries. Tightened flow logs and default security group controls on a managed VPC.
2. **Security and reproducibility.** Corrected an incorrectly transcribed Action SHA, isolated conflicting Python scanner dependencies, and rejected plan replacements and altered plan approvals. Checkov findings drove state audit logging, event notifications and lifecycle, optional replication, CloudWatch KMS, ECS Insights and ALB access logging/WAF. The initial Debian image had 33 high and 2 critical findings. Scanned alternatives, switched to the digest-pinned public Chainguard base and rescanned the complete reference filesystem archive. Security gates retain their configured severities.
3. **Commercial and installation.** Checked a repeated installation, checked conflicts without overwrites, added component selection for existing repositories, rendered the infrastructure SVG and corrected text encoding, and documented the distinction between image archive scanning and live Docker acceptance. Verified package manifest requirements and extraction.

## Reproducibility and dependency inventory

The runtime `requirements.txt`, tool and Action `versions.lock`, two Terraform provider lock files and Docker digest are shipped with source. Scanner Python entry points are pinned and isolated. Their transitive Python package resolution can differ across installations and is not fully hash-locked. Syft creation metadata and vulnerability databases can vary between generations. Given the same source bytes and same supplied SBOM file, ZIP order and metadata are deterministic.

The final ZIP excludes state, plans, customer YAML, caches, dependency installations, git metadata and the distribution directory. Validate `checksums.sha256` obtained through a trusted channel. The internal `CONTENTS.sha256` can then verify individual files.

## Acceptance score

The score below is an engineering self-assessment based on the observed checks and the remaining acceptance gaps.

| Category | Score | Basis |
|---|---:|---|
| AWS architecture | 13 / 15 | Modular bootstrap, external ownership and optional private runtime. Live behavior remains unobserved. |
| Terraform engineering | 14 / 15 | Typed modules, reviewed provider hashes and six mock tests. No provider-backed deployment. |
| DevSecOps engineering | 13 / 15 | Ten workflow definitions validated, local checks passed. No hosted workflow run. |
| Cloud security | 13 / 15 | Checkov clean, exact OIDC trust and layered gates. Buyer policy boundaries and environment protection require acceptance. |
| Software supply chain | 8 / 10 | Verified image digest, package hashes, SBOM and scans. Keyless operations need an authorized GitHub run. |
| Reproducibility | 9 / 10 | Binary/action/provider/runtime pins and repeat ZIP test. Scanner transitive resolution is a limitation. |
| Installation experience | 8 / 10 | Repeat Windows install and conflict handling tested. Linux-native execution remains pending. |
| Documentation and presentation | 9 / 10 | Bilingual onboarding, diagrams and commercial documentation. Owner licensing and live acceptance remain pending. |
| **Total** | **87 / 100** | |

## Buyer hand-off and pending decisions

Start with the [quick start](QUICKSTART.md) or [Spanish operations guide](docs/GUIA-OPERATIVA.es.md). The [cost model](COST-ESTIMATION.md) describes opt-in cost assumptions. Read the [deployment guide](docs/DEPLOYMENT.md) for protected environments, customer policy boundaries and account bootstrap. The owner must approve final distribution terms, and the buyer must authorize and validate future account integration.
