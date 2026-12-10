param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

$BackendDir = Split-Path -Parent $PSScriptRoot
$RepoRoot = Split-Path -Parent $BackendDir
$VendorDir = Join-Path $BackendDir "vendor"

if (Test-Path $VendorDir) {
    Remove-Item -Path $VendorDir -Recurse -Force
    Write-Host "Removed existing vendor directory: $VendorDir"
}

if ($Clean) {
    Write-Host "Clean completed."
    exit 0
}

$Packages = @(
    @{
        Name   = "appointment_business"
        Source = Join-Path $RepoRoot "packages\python\appointment_business"
        Target = Join-Path $VendorDir "packages\python\appointment_business"
    },
    @{
        Name   = "onion-auth"
        Source = Join-Path $RepoRoot "okf-style-imp\packages\python\onion-auth"
        Target = Join-Path $VendorDir "okf-style-imp\packages\python\onion-auth"
    }
)

$ExcludedDirs = @(".venv", "__pycache__", ".pytest_cache", ".ruff_cache", ".git")
$ExcludedFiles = @("*.pyc")

foreach ($Pkg in $Packages) {
    if (-not (Test-Path $Pkg.Source)) {
        Write-Error "Source package not found: $($Pkg.Source)"
        exit 1
    }

    New-Item -ItemType Directory -Path $Pkg.Target -Force | Out-Null

    $RobocopyArgs = @(
        $Pkg.Source,
        $Pkg.Target,
        "/E",
        "/NFL",
        "/NDL",
        "/NJH",
        "/NJS",
        "/NC",
        "/NS",
        "/NP",
        "/XD"
    ) + $ExcludedDirs + @("/XF") + $ExcludedFiles

    & robocopy @RobocopyArgs | Out-Null
    $ExitCode = $LASTEXITCODE
    if ($ExitCode -ge 8) {
        Write-Error "robocopy failed for $($Pkg.Name) with exit code $ExitCode"
        exit $ExitCode
    }

    Write-Host "Synced $($Pkg.Name): $($Pkg.Source) -> $($Pkg.Target)"
}

Write-Host "Vendor sync completed successfully."
