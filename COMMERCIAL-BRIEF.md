# AWS DevSecOps Platform — commercial brief

[Español](COMMERCIAL-BRIEF.es.md) · [Technical documentation](README.md) · [Compare solutions](https://github.com/emanuelgm1998-byte/emanuelgm1998-byte/blob/main/SOLUTIONS.md)

## Business decision

**Establish one delivery contract across repositories, security checks and release evidence.**

Engineering leads onboarding Python/Docker repositories into a repeatable, buyer-operated delivery process.

## Proposed pilot

Select one repository and one target environment. Preview onboarding with `install --into PATH --dry-run`, run the local checks, then scope hosted CI and AWS delivery as explicit acceptance stages.

The buyer supplies the application stack, repository protections, artifact registry, release approvers and target environment. Agree scope and deliverables before changing the buyer's environment.

| Pilot deliverable | Content to agree |
| --- | --- |
| Repository onboarding | Reviewed configuration and a dry-run diff for one application repository |
| Release evidence | Test/security reports, package hashes and dependency inventory tied to the reviewed source |
| Delivery handover | Role ownership, protected environments, signing/deployment acceptance and recovery procedures |

## Available evidence and remaining acceptance

The local candidate includes a CLI, installers, reusable workflows and Terraform. Its recorded validation passed 26 checks, including 11 Python tests and six Terraform mock plans. Hosted workflow execution, keyless signing, Docker-engine startup and live AWS delivery remain pending. [Review the technical record](README.md#security-and-assurance).

**Proposed criteria for the buyer's environment:** Onboarding changes are reviewed; local checks pass; source-to-artifact evidence can be reproduced; hosted identities and repository protections are tested; an authorized release demonstrates signing, deployment and rollback.

## Scope boundaries

The buyer operates the delivery service. Application compatibility, hosted execution and cloud identity must be validated for the selected repository; local checks do not demonstrate those paths.

The buyer controls accounts, data, credentials and authorizations. Agree operational ownership, AWS and third-party costs, recovery and defect handling. The repository's existing license governs current rights; professional services, hosting and support require separate terms. This brief sets no price or SLA and guarantees no savings or compliance outcome.

## Next step

[Discuss the pilot](https://www.linkedin.com/in/emanuel-gonzalez-michea/) with the application stack, repository protections, artifact registry, release approvers and target environment. Start by defining one scenario and the evidence needed to accept it.
