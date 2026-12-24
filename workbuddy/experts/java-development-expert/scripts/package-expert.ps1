[CmdletBinding()]
param(
    [string]$ExpertRoot = (Split-Path -Parent $PSScriptRoot),
    [string]$Destination = "$((Split-Path -Parent (Split-Path -Parent $PSScriptRoot)))\java-development-expert.zip",
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$ExpertRoot = (Resolve-Path -LiteralPath $ExpertRoot).Path
$Destination = [IO.Path]::GetFullPath($Destination)

$validator = Join-Path $ExpertRoot 'scripts\validate-expert.ps1'
& (Join-Path $PSHOME 'pwsh.exe') -NoProfile -File $validator -ExpertRoot $ExpertRoot
if ($LASTEXITCODE -ne 0) { throw 'Validation failed; package was not created.' }

if (Test-Path -LiteralPath $Destination) {
    if (-not $Force) { throw "Destination exists. Use -Force to replace it: $Destination" }
    Remove-Item -LiteralPath $Destination -Force
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory(
    $ExpertRoot,
    $Destination,
    [System.IO.Compression.CompressionLevel]::Optimal,
    $false
)

$zip = [System.IO.Compression.ZipFile]::OpenRead($Destination)
try {
    $requiredEntry = $zip.Entries | Where-Object { $_.FullName -eq '.codebuddy-plugin/plugin.json' }
    if ($null -eq $requiredEntry) { throw 'ZIP is missing .codebuddy-plugin/plugin.json at its root.' }
    Write-Host "PACKAGE=PASS"
    Write-Host "ZIP=$Destination"
    Write-Host "ENTRIES=$($zip.Entries.Count)"
} finally {
    $zip.Dispose()
}
