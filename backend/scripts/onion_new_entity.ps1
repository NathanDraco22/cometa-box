<#
.SYNOPSIS
    Generate a new ONION entity (repository + optional router) for this repo.

.DESCRIPTION
    The business layers of this project do NOT live in backend/app. They live in
    the external Python package:

        <project-root>/packages/python/appointment_business/src/appointment_business

    Therefore the repository/collection is generated inside that package, while
    the API router (if requested) is generated inside backend/app.

    The wrapper runs the ONION CLI and then rewrites the flat imports emitted by
    the CLI (``from repos...``, ``from services...``, ``from core...``,
    ``from tools...``) to the ``appointment_business.*`` namespace via
    ``backend/scripts/onion_postprocess.py``.

.PARAMETER Name
    Entity name in singular, e.g. ``payment`` or ``payment_method``.

.PARAMETER Version
    API/package version, defaults to 1.

.PARAMETER NoRouter
    Skip ``onion router`` and only generate repository + Mongo collection.

.EXAMPLE
    ./scripts/onion_new_entity.ps1 -Name payment

.EXAMPLE
    ./scripts/onion_new_entity.ps1 -Name payment_method -Version 2 -NoRouter
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateNotNullOrEmpty()]
    [string]$Name,

    [ValidateRange(1, [int]::MaxValue)]
    [int]$Version = 1,

    [switch]$NoRouter
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptDir = $PSScriptRoot
$backendDir = Split-Path -Parent $scriptDir
$projectRoot = Split-Path -Parent $backendDir
$packageDir = Join-Path $projectRoot "packages/python/appointment_business/src/appointment_business"
$routerRelativePath = "app/api/v$Version/router.py"
$routerPath = Join-Path $backendDir $routerRelativePath

if (-not (Test-Path -LiteralPath $packageDir)) {
    throw "Business package not found: $packageDir"
}

function Invoke-Uv {
    param([string[]]$Arguments)

    & uv @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed (exit $LASTEXITCODE): uv $($Arguments -join ' ')"
    }
}

Push-Location $backendDir
$routerBackup = $null
$collapseScript = $null
try {
    Write-Host "Project root : $projectRoot"
    Write-Host "Package dir  : $packageDir"
    Write-Host "Generating repository + Mongo collection for '$Name' (v$Version)..."

    # IMPORTANT: repository, models, datasource and Mongo collection belong to
    # the external package, never to backend/app.
    Invoke-Uv @(
        "run", "onion", "repo-mongo", $Name,
        "--version", "$Version",
        "--output-dir", $packageDir
    )

    if (-not $NoRouter) {
        Write-Host "Generating API router for '$Name' (v$Version)..."

        # ONION appends imports/includes to router.py. Back it up so a malformed
        # insertion (e.g. a multi-line import block) can be rolled back safely.
        if (Test-Path -LiteralPath $routerPath) {
            $routerBackup = "$routerPath.onion-bak"
            Copy-Item -LiteralPath $routerPath -Destination $routerBackup -Force

            # ONION inserts new imports line by line and breaks multi-line import
            # blocks (`from x import (\n    y,\n)`). Temporarily collapse those
            # blocks so the insertion is safe; ruff restores the formatting later.
            $collapseScript = Join-Path ([System.IO.Path]::GetTempPath()) "onion_collapse_router_$PID.py"
            $collapseCode = @'
import pathlib
import re
import sys

path = pathlib.Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
collapsed = re.sub(
    r"from (?P<module>\.\S+) import \(\s*(?P<name>[A-Za-z_]\w*),?\s*\)",
    r"from \g<module> import \g<name>",
    source,
)
if collapsed != source:
    path.write_text(collapsed, encoding="utf-8")
'@
            Set-Content -LiteralPath $collapseScript -Value $collapseCode -Encoding utf8
            Invoke-Uv @("run", "python", $collapseScript, $routerRelativePath)
            Remove-Item -LiteralPath $collapseScript -Force
            $collapseScript = $null
        }

        try {
            Invoke-Uv @(
                "run", "onion", "router", $Name,
                "--version", "$Version",
                "--output-dir", "app"
            )

            $astCheck = "import ast, pathlib; ast.parse(pathlib.Path('$routerRelativePath').read_text(encoding='utf-8'))"
            Invoke-Uv @("run", "python", "-c", $astCheck)

            # Restore/keep isort-compliant formatting (expands long imports).
            Invoke-Uv @(
                "run", "ruff", "check", "--fix", "--select", "I",
                $routerRelativePath
            )
        }
        catch {
            if ($routerBackup -and (Test-Path -LiteralPath $routerBackup)) {
                Copy-Item -LiteralPath $routerBackup -Destination $routerPath -Force
                Write-Warning "router.py was restored because ONION produced invalid syntax."
            }
            throw
        }
        finally {
            if ($routerBackup -and (Test-Path -LiteralPath $routerBackup)) {
                Remove-Item -LiteralPath $routerBackup -Force
            }
        }
    }

    Write-Host "Rewriting ONION imports to the appointment_business namespace..."
    Invoke-Uv @("run", "python", "scripts/onion_postprocess.py")

    Write-Host ""
    Write-Host "Done. Next steps:" -ForegroundColor Green
    Write-Host "  1. Implement the generated repository/controller methods."
    Write-Host "  2. Add the new collection to MongoService.create_indexes() if it declares indexes."
    Write-Host "  3. Run: uv run pytest -q"
}
finally {
    if ($routerBackup -and (Test-Path -LiteralPath $routerBackup)) {
        Remove-Item -LiteralPath $routerBackup -Force
    }
    if ($collapseScript -and (Test-Path -LiteralPath $collapseScript)) {
        Remove-Item -LiteralPath $collapseScript -Force
    }
    Pop-Location
}
