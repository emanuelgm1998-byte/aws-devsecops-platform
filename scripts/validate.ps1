$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    & python -m devsecops validate @args
    exit $LASTEXITCODE
} finally { Pop-Location }
