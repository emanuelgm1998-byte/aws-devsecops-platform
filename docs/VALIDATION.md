# Validation procedure

Run `python -m devsecops validate --config profiles/enterprise.yaml --full --strict` with Terraform, Ruff, actionlint, Git Bash or Bash, Conftest and PowerShell 7 installed. This coverage includes the common features and policy checks. Terraform receives a scratch environment and runs init with backend disabled. Each test uses a mock AWS provider and a plan-only test run. Scanner gates are independent and strict mode fails on unavailable or failed gates.

Run `python -m devsecops scan --config profiles/enterprise.yaml --image platform-reference:test --strict` after building the example Docker image. For a cross-host check, use `--image-archive PATH` with a Docker-format archive of the candidate image. Run `python -m devsecops report --config profiles/enterprise.yaml` to create consolidated evidence. The exception register records dated decisions. It does not disable findings or change exit codes.

See [implementation status](../IMPLEMENTATION-STATUS.md) for current execution and [engineering report](../FINAL-ENGINEERING-REPORT.md) for the verified release outcome.
