$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$failures = @()
Get-ChildItem -LiteralPath $root -Filter '*.ps1' -File -Recurse | Where-Object {
    $_.FullName -notmatch '[\\/](\.venv|\.terraform|\.platform|\.tools)[\\/]'
} | ForEach-Object {
    $tokens = $null
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($_.FullName, [ref]$tokens, [ref]$errors)
    $failures += $errors
}
$failures | ForEach-Object { Write-Host $_ }
if ($failures.Count) { exit 1 }
