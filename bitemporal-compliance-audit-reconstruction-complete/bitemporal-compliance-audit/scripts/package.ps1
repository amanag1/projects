$ErrorActionPreference = "Stop"

$TaskRoot = Split-Path -Parent $PSScriptRoot
$PackageName = "bitemporal-compliance-audit"
$Dist = Join-Path $TaskRoot "dist"
$Stage = Join-Path ([System.IO.Path]::GetTempPath()) ("tb-package-" + [guid]::NewGuid().ToString("N"))
$PackageRoot = Join-Path $Stage $PackageName
$Archive = Join-Path $Dist ($PackageName + ".zip")

New-Item -ItemType Directory -Force -Path $PackageRoot, $Dist | Out-Null

$Excluded = @(".git", ".venv", "dist", "jobs", "reports", "__pycache__", ".pytest_cache", "output")
Get-ChildItem -LiteralPath $TaskRoot -Force |
    Where-Object { $_.Name -notin $Excluded } |
    ForEach-Object {
        Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $PackageRoot $_.Name) -Recurse -Force
    }

if (Test-Path -LiteralPath $Archive) {
    Remove-Item -LiteralPath $Archive -Force
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory(
    $PackageRoot,
    $Archive,
    [System.IO.Compression.CompressionLevel]::Optimal,
    $true
)
Remove-Item -LiteralPath $Stage -Recurse -Force

Write-Output "Created $Archive"
Write-Output "ZIP root folder: $PackageName/"
