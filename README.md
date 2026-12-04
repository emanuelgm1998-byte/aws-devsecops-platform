![AWS DevSecOps Platform with a gold griffin on a navy background.](assets/banner.png)

# AWS DevSecOps Platform

**Secure Software Delivery. Reproducible Infrastructure.**

Version 1.0.0 · AWS Architecture Series 02/07 · [Español](README.es.md)

A reusable DevSecOps platform for teams that need to validate, package and deliver applications into their own AWS accounts. One YAML configuration drives a Python CLI, reusable GitHub Actions and modular Terraform. Local validation starts without AWS credentials. Cloud delivery is a separate, reviewed operation.

[Quick start](#quick-start) · [Architecture](#architecture) · [Validation evidence](FINAL-ENGINEERING-REPORT.md) · [Release assets](https://github.com/emanuelgm1998-byte/aws-devsecops-platform/releases/tag/v1.0.0)

## Business use

SaaS and platform teams often adopt CI, scanners, image signing and AWS deployment separately. The resulting handoffs make it harder to establish which image passed security checks, which infrastructure plan was approved and which identity executed it. This platform gives those handoffs a shared configuration and verifiable artifacts. Teams can start with repository security checks and add AWS delivery when account ownership, cost controls and approval policies are in place.

## Architecture

The workspace validates configuration, executes local checks and creates the distribution ZIP. GitHub Actions runs reusable CI and security checks and coordinates future approval. In the buyer’s AWS account, a bootstrap stack owns S3 state and OIDC federation. A separate workload stack owns the optional registry, network, ECS service and logging resources.

![High-level architecture across the local workspace, GitHub Actions, and the buyer’s AWS account](architecture/diagrams/high-level.png)

Follow the [delivery pipeline](architecture/diagrams/devsecops-pipeline.svg), [identity and OIDC](architecture/diagrams/identity-oidc.svg), or [AWS infrastructure](architecture/diagrams/aws-infrastructure.svg) through the [architecture guide and editable sources](architecture/diagrams/README.md).

## Capabilities

- **Developer workflow.** Windows and Linux launchers, a strict YAML schema, deterministic Terraform inputs and credential-isolated preflight and validation.
- **Security gates.** Reusable GitHub Actions for tests and source, dependency, secret, infrastructure and container checks. Enterprise adds OPA policy validation.
- **Supply chain.** SHA-256 package integrity, Syft SPDX inventory and a future workflow for Cosign signatures, SBOM and provenance attestations on immutable ECR image digests.
- **Controlled AWS delivery.** Separate OIDC roles for planning, deployment and publication. An approved saved-plan digest gates apply. Optional private ECS Fargate uses an image digest, CloudWatch logging and the deployment circuit breaker.
- **Operational evidence.** JSON and HTML check reports, an exception register and documented application rollback and infrastructure recovery.

The core stack uses Python, Terraform, GitHub Actions and Docker. The [version inventory](versions.lock) records the tool versions, action commit SHAs and container base digest.

## Profiles

| Profile | Included | Intended use |
| --- | --- | --- |
| Starter | Local installer, reusable CI, security checks and JSON reporting | Establish a repository baseline without AWS. |
| Professional | Starter plus HTML reporting, Terraform delivery, optional ECR/ECS and signed-image workflows | Standardize delivery into a buyer-operated AWS account. |
| Enterprise | Professional plus required OPA checks, per-environment configuration and approval guidance | Apply repeatable policy and review controls across environments. |

Choose standalone, existing repository, existing AWS infrastructure or optional [AWS Secure Cloud Foundation](https://github.com/emanuelgm1998-byte/aws-secure-cloud-foundation) integration. Each profile starts in Development Mode with cloud resources disabled. [Configuration contract](docs/CONFIGURATION.md) · [Cost model](COST-ESTIMATION.md)

## Quick start

Use Python 3.10–3.14. From the extracted ZIP or repository root, choose the instructions for your environment.

**Windows PowerShell**

```powershell
.\scripts\install.ps1
.\.venv\Scripts\python.exe -m devsecops configure --profile professional
.\.venv\Scripts\python.exe -m devsecops validate
```

**Linux Bash**

```bash
bash scripts/install.sh
.venv/bin/python -m devsecops configure --profile professional
.venv/bin/python -m devsecops validate
```

To preview changes to an existing Python/Docker worktree, use `python -m devsecops install --into PATH --dry-run` with the virtual environment active. For tooling and checks see the [full quick start](QUICKSTART.md). Future AWS use follows the separate [authorized deployment guide](docs/DEPLOYMENT.md).

## Security and assurance

Development Mode blocks AWS operations. Terraform local validation initializes without a backend and uses mock providers in the test plans. The future cloud path checks the assumed role and account, restricts OIDC trust, protects state and encrypts the saved plan for the approved apply job. Plans with deletions or replacements require a separate, authorized recovery process.

The local release passed **26 checks**, including **11 Python tests** and **six Terraform mock plans** inside those checks. Checkov recorded **131 passes, zero failures and zero skips**. Trivy found **zero high or critical vulnerabilities or secrets** in a locally assembled archive of the reference image. Two ZIP builds produced the same SHA-256, and the extracted CLI passed its smoke test.

The Windows installer was exercised locally. Linux-native installation, Docker-engine build and startup, GitHub-hosted workflow execution, keyless signing and real AWS deployment remain pending. [Engineering report](FINAL-ENGINEERING-REPORT.md) · [Threat model](docs/THREAT-MODEL.md) · [AWS Well-Architected alignment](docs/WELL-ARCHITECTED.md)

## Repository map

| Location | Contents |
| --- | --- |
| [devsecops/](devsecops/) | CLI, configuration, installation, security and packaging |
| [terraform/](terraform/) | Bootstrap, workload and reusable AWS modules |
| [.github/workflows/](.github/workflows/) | Reusable CI, security and controlled release and delivery workflows |
| [architecture/](architecture/) | Architecture decisions, SVGs and editable diagrams |
| [examples/](examples/) | Reference HTTP application and Dockerfile |
| [docs/](docs/) | Configuration, deployment, operations and commercial guidance |

## Commercial use

The v1.0.0 distribution candidate includes the complete source, an SPDX inventory and per-file checksums. Obtain the ZIP and outer checksum from the [release assets](https://github.com/emanuelgm1998-byte/aws-devsecops-platform/releases/tag/v1.0.0). The buyer operates the infrastructure in their own account. Final commercial licensing and redistribution terms remain subject to the owner’s decision. [Commercial scope](docs/COMMERCIAL.md) · [License status](LICENSE)

## Author and credentials

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Select a badge to verify the credential on Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate" title="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification" title="CompTIA Security+ ce Certification"></a>
