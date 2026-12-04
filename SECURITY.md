# Security

Credential-free validation is the default. Terraform initializes with the backend disabled and tests with an AWS mock provider. The process environment discards inherited AWS credentials, CLI arguments, Terraform workspace settings and remote profiles. GitHub pull-request jobs have read-only repository permission and use ephemeral hosted runners.

AWS delivery requires explicit configuration, short-lived assumed-role credentials and the expected account. Plan and deploy use separate roles. State uses S3 versioning, private bucket settings, server-side encryption, HTTPS enforcement and S3 locking. Registry images are encrypted and tags are immutable. ECS deploys digest references, verifies the Sigstore workflow identity, and runs as a non-root user with a read-only root filesystem.

Scan exceptions are recorded as dated evidence. The record has no power to suppress a security job. Do not include state, binary plans, credentials, raw scanner output or unredacted issue reproductions in reports. Store the encryption secret in the GitHub secret store and keep it out of YAML.

Report a vulnerability to the distribution owner using a private channel established for your copy. Include the affected version, severity, prerequisites and a reproduction using synthetic data. [Threat model and residual risks](docs/THREAT-MODEL.md)
