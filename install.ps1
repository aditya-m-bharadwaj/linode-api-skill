<#
.SYNOPSIS
    linode-api-skill installer for Windows (PowerShell 5+).

.DESCRIPTION
    Two ways to run:

    1. From inside a cloned checkout:
         .\install.ps1

    2. One-liner (replace REPO_URL before publishing):
         iwr -useb https://raw.githubusercontent.com/aditya-m-bharadwaj/linode-api-skill/main/install.ps1 | iex

.PARAMETER Prefix
    Directory the launcher script is installed into. Default: $env:USERPROFILE\.local\bin

.PARAMETER Home
    Where the repo is cloned. Default: $env:USERPROFILE\.local\share\linode-api-skill

.PARAMETER Repo
    Git URL to clone. Default: REPO_URL placeholder (override via env or arg).

.PARAMETER Ref
    Branch/tag/SHA to check out. Default: main.

.PARAMETER InstallSkill
    Pass to also install the Claude skill into $env:USERPROFILE\.claude\skills\linode-api-skill\.

.PARAMETER RunSetup
    Pass to immediately run `linode-api-skill setup` after install (token entry is hidden).

.PARAMETER NoSetup
    Pass to skip the post-install prompt entirely.
#>

[CmdletBinding()]
param(
    [string]$Prefix = (Join-Path $env:USERPROFILE ".local\bin"),
    [string]$LinodeCtlHome = (Join-Path $env:USERPROFILE ".local\share\linode-api-skill"),
    [string]$Repo = "https://github.com/aditya-m-bharadwaj/linode-api-skill.git",
    [string]$Ref = "main",
    [switch]$InstallSkill,
    [switch]$RunSetup,
    [switch]$NoSetup
)

$ErrorActionPreference = "Stop"

function Write-Say  { param($Msg) Write-Host "[install] $Msg" -ForegroundColor Cyan }
function Write-Warn { param($Msg) Write-Host "[warn] $Msg"    -ForegroundColor Yellow }
function Die        { param($Msg) Write-Host "[error] $Msg"   -ForegroundColor Red; exit 1 }

# 1. Locate or clone -----------------------------------------------------------
$ScriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
if (Test-Path (Join-Path $ScriptDir "bin\linode-api-skill")) {
    $Src = $ScriptDir
    Write-Say "Using current checkout: $Src"
} else {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Die "git is required but not installed." }
    if (Test-Path (Join-Path $LinodeCtlHome ".git")) {
        Write-Say "Updating existing checkout at $LinodeCtlHome"
        git -C $LinodeCtlHome fetch --quiet --tags | Out-Null
        git -C $LinodeCtlHome checkout --quiet $Ref | Out-Null
        try { git -C $LinodeCtlHome pull --quiet --ff-only | Out-Null } catch { Write-Warn "could not fast-forward; continuing on $Ref" }
    } else {
        Write-Say "Cloning $Repo -> $LinodeCtlHome (ref=$Ref)"
        New-Item -ItemType Directory -Force -Path (Split-Path $LinodeCtlHome) | Out-Null
        git clone --quiet --branch $Ref $Repo $LinodeCtlHome
        if ($LASTEXITCODE -ne 0) { Die "git clone failed. Use -Repo to override if you forked." }
    }
    $Src = $LinodeCtlHome
}
$Bin = Join-Path $Src "bin\linode-api-skill"
if (-not (Test-Path $Bin)) { Die "bin\linode-api-skill not found in $Src" }

# 2. Verify Python 3.8+ --------------------------------------------------------
$Py = $null
foreach ($cand in @("python", "python3", "py")) {
    $cmd = Get-Command $cand -ErrorAction SilentlyContinue
    if (-not $cmd) { continue }
    $v = & $cmd -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
    if ($v -match "^3\.(8|9|1[0-9]|[2-9][0-9])$") { $Py = $cmd.Source; break }
}
if (-not $Py) { Die "Python 3.8+ is required. Install from https://python.org or `winget install Python.Python.3.12`." }
Write-Say "Python: $Py ($(& $Py --version 2>&1))"

# 3. Create launcher (.cmd shim that runs the script via Python) --------------
New-Item -ItemType Directory -Force -Path $Prefix | Out-Null
$Launcher = Join-Path $Prefix "linode-api-skill.cmd"
@"
@echo off
"$Py" "$Bin" %*
"@ | Set-Content -Path $Launcher -Encoding ASCII
Write-Say "Launcher: $Launcher"

# 4. PATH check ---------------------------------------------------------------
$onPath = ($env:Path -split ';') -contains $Prefix
if (-not $onPath) {
    Write-Warn "$Prefix is not on PATH for the current session."
    Write-Warn "To add permanently for the current user:"
    Write-Warn "    [Environment]::SetEnvironmentVariable('Path', `"`$env:Path;$Prefix`", 'User')"
    Write-Warn "Then restart your shell."
}

# 5. Optional: Claude skill ---------------------------------------------------
$SkillSrc = Join-Path $Src ".claude\skills\linode-api-skill\SKILL.md"
$SkillDstDir = Join-Path $env:USERPROFILE ".claude\skills\linode"
if (Test-Path $SkillSrc) {
    $do = $InstallSkill
    if (-not $do) {
        $ans = Read-Host "Install the Claude skill to $SkillDstDir ? [y/N]"
        if ($ans -match '^(y|yes)$') { $do = $true }
    }
    if ($do) {
        New-Item -ItemType Directory -Force -Path $SkillDstDir | Out-Null
        Copy-Item -Path $SkillSrc -Destination (Join-Path $SkillDstDir "SKILL.md") -Force
        Write-Say "Skill installed: $(Join-Path $SkillDstDir 'SKILL.md')"
    }
}

# 6. Optional: run `linode-api-skill setup` so the user can paste their token now ---
#
# Token entry happens inside Python (getpass), so input is hidden and the token
# never appears in this script's variables, history, or argv.
$doSetup = $false
if ($NoSetup) {
    $doSetup = $false
} elseif ($RunSetup) {
    $doSetup = $true
} else {
    $ans = Read-Host "Run ``linode-api-skill setup`` now to add your API token? [Y/n]"
    if ([string]::IsNullOrWhiteSpace($ans) -or $ans -match '^(y|yes)$') {
        $doSetup = $true
    }
}

if ($doSetup) {
    Write-Say "Launching: linode-api-skill setup"
    & $Launcher setup
}

# 7. Done ---------------------------------------------------------------------
Write-Host ""
Write-Say "Installed. Next steps:"
if (-not $doSetup) {
    Write-Say "  1. Run:  linode-api-skill setup           # paste your API token (input is hidden)"
    Write-Say "  2. Run:  linode-api-skill whoami          # verify auth"
} else {
    Write-Say "  1. Run:  linode-api-skill whoami          # verify auth"
}
Write-Say "  - To change the token later:  linode-api-skill setup        (or 'rotate-token')"
Write-Say "  - To remove the token:        linode-api-skill uninstall-token --yes"
Write-Say "  - Read: $Src\README.md"
