![AWS DevSecOps Platform with a gold griffin on a navy background.](assets/banner.png)

# AWS DevSecOps Platform

**Give every release a reproducible package and an audit trail.**

Engineering candidate 1.0.0 · AWS Architecture Series 02/07 · [Español](README.es.md)

A reusable DevSecOps platform for teams that need to validate, package and deliver applications into their own AWS accounts. One YAML configuration drives a Python CLI, reusable GitHub Actions and modular Terraform. Local validation starts without AWS credentials. Cloud delivery is a separate, reviewed operation.

**Delivery status:** locally validated implementation and distribution candidate. Hosted workflows, signing and live AWS deployment await acceptance. [Engineering evidence](FINAL-ENGINEERING-REPORT.md)

[Architecture](#architecture) · [Quick start](#quick-start) · [Validation](#security-and-assurance) · [Commercial enquiries](#delivery-and-commercial-enquiries)

## Business value

For engineering leads, platform teams and consultants standardizing how software moves from a repository to a buyer-operated AWS account. One configuration connects local validation, reusable checks, release artifacts and infrastructure review.

| Team need | Delivered mechanism | Practical value |
| --- | --- | --- |
| Consistent repository onboarding | Schema-driven CLI, installers and reusable workflow templates | Apply a repeatable delivery contract to new and existing repositories. |
| Traceable release decisions | Security reports, checksums, SBOM and digest-based workflow definitions | Inspect the evidence associated with a proposed release. |
| Controlled infrastructure changes | Separate OIDC roles and an approved saved-plan handoff | Define who reviews, publishes and deploys each change. |

Local evaluation is available today. Hosted workflows, keyless signing and AWS delivery require customer integration and live acceptance. The repository supplies source and automation; the buyer operates the delivery service.

### Can another team reproduce the release?

The distribution test builds two ZIP files, compares their SHA-256 hashes and verifies the extracted CLI. It checks that both commercial briefs and the dependency files referenced by the workflows ship with the code. Signing remains a separate acceptance step.

**Run locally** · Python 3.10–3.14 with [requirements.txt](requirements.txt) · [Implementation](devsecops/packaging.py) · [Tests](tests/test_platform.py)

```sh
python -m unittest discover -s tests -p test_platform.py -k distribution -v
```

To check a received ZIP before extraction, use an independent digest from the release owner. Replace both placeholders. The digest checks file integrity. Publisher authentication still requires a trusted source.

~~~sh
python -m devsecops package --verify RELEASE.zip --expected-sha256 SHA256_HEX
~~~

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

## Delivery and commercial enquiries

[Commercial brief and proposed pilot](COMMERCIAL-BRIEF.md) · [Compare the AWS solutions](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.md)

The v1.0.0 distribution candidate provides a configurable starting point for delivery standardization and implementation engagements.

| Included in this edition | To agree and validate for production |
| --- | --- |
| Python CLI, installers, configuration and repository onboarding | Supported application stacks and team onboarding scope |
| Reusable CI/security, policy and supply-chain workflow definitions | Hosted execution, signing identity and repository protections |
| Bootstrap/workload Terraform and reviewed delivery path | Customer IAM, account integration and real deployment/rollback |
| Source archive, SPDX inventory, per-file checksums and runbooks | License, acceptance criteria and support responsibilities |

**Evaluation path:** run local validation → preview onboarding with `--dry-run` → review the evidence and configuration → scope a controlled AWS integration.

[Download the distribution candidate](https://github.com/emanuelgm1998-byte/aws-devsecops-platform/releases/tag/v1.0.0) · [Commercial scope](docs/COMMERCIAL.md) · [License status](LICENSE)

Release assets are versioned snapshots; the default branch may contain newer documentation. Commercial distribution rights require a separate owner-approved license.

To scope the pilot, [contact Emanuel Gonzalez Michea](https://www.linkedin.com/in/emanuel-gonzalez-michea/) with the application stack, repository protections, artifact registry, release approvers and target environment. Licensing, implementation, pricing and support are agreed separately; this repository includes no managed service or SLA.

## Author and credentials

**Emanuel Gonzalez Michea** · [GitHub](https://github.com/emanuelgm1998-byte) · [LinkedIn](https://www.linkedin.com/in/emanuel-gonzalez-michea/)

Select a badge to verify the credential on Credly.

<a href="https://www.credly.com/badges/c7b45e88-75bf-41cf-9637-da95e00c4543"><img src="assets/aws-developer.png" width="126" height="126" alt="AWS Certified Developer – Associate" title="AWS Certified Developer – Associate"></a>
<a href="https://www.credly.com/badges/896d0fff-96f8-4eb8-8428-bc3d9430b7ce"><img src="assets/security-plus.png" width="126" height="126" alt="CompTIA Security+ ce Certification" title="CompTIA Security+ ce Certification"></a>
