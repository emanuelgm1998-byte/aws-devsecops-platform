# Quick start

1. Check the ZIP SHA-256 against the independently obtained `checksums.sha256`. Windows can use `Get-FileHash -Algorithm SHA256`. Linux can use `sha256sum -c checksums.sha256` in the distribution directory.
2. Extract the archive in a new directory. Start a terminal there. The application commands work from that root.
3. Run `bash scripts/install.sh` on Linux or `.\scripts\install.ps1` on Windows. The Python packages install into `.venv`. The same command preserves customer YAML on repeat runs.
4. Use `.venv/bin/python` on Linux or `.\.venv\Scripts\python.exe` on Windows in place of `python` for the rest of this guide. Activate the virtual environment if you want short commands.
5. Run `python -m devsecops configure --profile professional` for a predictable initial configuration or `python -m devsecops configure --interactive` to choose the profile in the terminal.
6. Run `python -m devsecops validate` and `python -m devsecops report`. Add `--full --strict` after installing Terraform, Git Bash or Bash, PowerShell 7, and the validation tools.
7. Run `python scripts/install_tools.py actionlint conftest gitleaks tflint trivy syft cosign` and `python scripts/install_scanners.py ruff checkov pip-audit semgrep`. Native tools go under `.tools/bin`. Python scanner packages install into the active virtual environment.
8. Build the local reference image with `docker build --platform linux/amd64 -t platform-reference:test examples/sample-api`. Run `python -m devsecops scan --strict --image platform-reference:test`. Use `--image-archive PATH` with a saved Docker archive when the scanning host does not have a running daemon. Scans may download public vulnerability data.
9. Read the [deployment guide](docs/DEPLOYMENT.md) when an AWS account owner has authorized future deployment.

The [compatibility matrix](docs/COMPATIBILITY.md) lists system prerequisites and what the local evidence covers. Use `python -m devsecops COMMAND --help` for arguments.
