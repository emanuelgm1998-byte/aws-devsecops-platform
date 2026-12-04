param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root
try {
    $argsForPython = @('-m', 'devsecops', 'install')
    if ($DryRun) { $argsForPython += '--dry-run' }
    & python @argsForPython
    exit $LASTEXITCODE
} finally { Pop-Location }
