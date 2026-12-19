<#
.SYNOPSIS
    One-click complete installer for solidworks-modeling Agent Skill.
.DESCRIPTION
    Installs the full solidworks-modeling skill package (SKILL.md, scripts/sw_kit.py,
    references/pitfalls.md) into Antigravity, Claude Code, Codex, Cursor, or all detected
    agent skill directories. Works both remotely (irm ... | iex) and offline from an
    extracted archive. Optionally verifies Python + pywin32 + SolidWorks COM readiness.
.EXAMPLE
    irm https://raw.githubusercontent.com/Bireo/solidworks-modeling-skill/main/install.ps1 | iex
.EXAMPLE
    .\install.ps1 -Target all
#>
[CmdletBinding()]
param(
    [ValidateSet("antigravity", "claude", "codex", "cursor", "workspace", "all")]
    [string]$Target = "antigravity",
    [string]$Repo = "Bireo/solidworks-modeling-skill",
    [string]$Branch = "main",
    [switch]$SkipPythonCheck
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  SolidWorks Modeling Skill  |  Complete One-Click Installer" -ForegroundColor Cyan
Write-Host "  6 Mandatory Gates · sw_kit.py · GB/T 4458 & 10609.2       " -ForegroundColor DarkCyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Resolve source skill directory (local repo/zip or remote GitHub download)
$tempRoot = $null
$localSkillDir = $null
if ($PSScriptRoot) {
    $candidate = Join-Path $PSScriptRoot "skills\solidworks-modeling"
    if (Test-Path (Join-Path $candidate "SKILL.md")) {
        $localSkillDir = $candidate
    }
}

if (-not $localSkillDir) {
    $tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("sw_skill_" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
    $zipFile = Join-Path $tempRoot "repo.zip"
    $zipUrl = "https://github.com/$Repo/archive/refs/heads/$Branch.zip"
    Write-Host "[1/4] Downloading complete skill package from $zipUrl ..." -ForegroundColor Yellow
    Invoke-WebRequest -Uri $zipUrl -OutFile $zipFile -UseBasicParsing
    Expand-Archive -Path $zipFile -DestinationPath $tempRoot -Force
    $extracted = Get-ChildItem -Path $tempRoot -Directory | Select-Object -First 1
    $localSkillDir = Join-Path $extracted.FullName "skills\solidworks-modeling"
    if (-not (Test-Path (Join-Path $localSkillDir "SKILL.md"))) {
        throw "Failed to locate skills/solidworks-modeling/SKILL.md inside downloaded archive."
    }
} else {
    Write-Host "[1/4] Using local complete skill package: $localSkillDir" -ForegroundColor Green
}

# 2. Resolve destination directories
$homeDir = $env:USERPROFILE
$destMap = @{
    "antigravity" = Join-Path $homeDir ".gemini\config\skills\solidworks-modeling"
    "claude"      = Join-Path $homeDir ".claude\skills\solidworks-modeling"
    "codex"       = Join-Path $homeDir ".codex\skills\solidworks-modeling"
    "cursor"      = Join-Path $homeDir ".cursor\skills\solidworks-modeling"
    "workspace"   = Join-Path (Get-Location).Path ".agents\skills\solidworks-modeling"
}

$targetsToInstall = @()
if ($Target -eq "all") {
    $targetsToInstall = @("antigravity", "claude", "codex", "cursor")
} else {
    $targetsToInstall = @($Target)
}

Write-Host "[2/4] Installing complete skill files..." -ForegroundColor Yellow
$installedPaths = @()
foreach ($t in $targetsToInstall) {
    $dest = $destMap[$t]
    if (Test-Path $dest) {
        Remove-Item -Path $dest -Recurse -Force
    }
    New-Item -ItemType Directory -Path $dest -Force | Out-Null
    Copy-Item -Path (Join-Path $localSkillDir "*") -Destination $dest -Recurse -Force
    $installedPaths += $dest
    Write-Host "  [OK] ($t) -> $dest" -ForegroundColor Green
}

# Cleanup temp download
if ($tempRoot -and (Test-Path $tempRoot)) {
    Remove-Item -Path $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}

# 3. Verify Python + pywin32 + sw_kit.py compilation
if (-not $SkipPythonCheck) {
    Write-Host "[3/4] Verifying Python, pywin32, and sw_kit.py..." -ForegroundColor Yellow
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) {
        Write-Host "  [WARN] Python 3.10+ not found in PATH. Install Python and run: pip install pywin32" -ForegroundColor DarkYellow
    } else {
        $hasPywin32 = $true
        try {
            & python -c "import win32com.client, pythoncom" 2>$null
            if ($LASTEXITCODE -ne 0) { $hasPywin32 = $false }
        } catch {
            $hasPywin32 = $false
        }
        if (-not $hasPywin32) {
            Write-Host "  Installing pywin32..." -ForegroundColor Yellow
            & python -m pip install --quiet pywin32
        }
        $primaryScripts = Join-Path $installedPaths[0] "scripts"
        & python -c "import py_compile, sys; py_compile.compile(r'$primaryScripts\sw_kit.py', doraise=True); sys.path.insert(0, r'$primaryScripts'); import sw_kit; print('  [OK] sw_kit.py compiled & imported. Default archive dir:', sw_kit.DEFAULT_ARCHIVE_DIR)"
    }
} else {
    Write-Host "[3/4] Skipped Python verification (--SkipPythonCheck)." -ForegroundColor DarkGray
}

# 4. Check SolidWorks COM registration
Write-Host "[4/4] Checking SolidWorks COM registration..." -ForegroundColor Yellow
$swReg = Get-ChildItem "Registry::HKEY_CLASSES_ROOT\SldWorks.Application*" -ErrorAction SilentlyContinue
if ($swReg) {
    Write-Host "  [OK] SolidWorks COM ProgID detected: $(($swReg | Select-Object -ExpandProperty PSChildName) -join ', ')" -ForegroundColor Green
} else {
    Write-Host "  [WARN] SldWorks.Application COM ProgID not detected on this host." -ForegroundColor DarkYellow
}

Write-Host ""
Write-Host "Installation complete! Start a new chat session and ask your AI agent to model any SolidWorks part/assembly/drawing." -ForegroundColor Cyan
Write-Host ""
