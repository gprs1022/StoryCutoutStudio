# StoryCutout Updater for Windows
# Pulls latest changes from GitHub and syncs scripts, NLE editor UI, and IDE skills without re-downloading models.
$ErrorActionPreference = "Stop"
$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$HomeDir = Join-Path $env:USERPROFILE ".storycutout"
$VenvDir = Join-Path $HomeDir "venv"
$RendererDir = Join-Path $HomeDir "renderer"
$ScriptsDir = Join-Path $HomeDir "scripts"
$PyExe = Join-Path $VenvDir "Scripts\python.exe"

Write-Host "=== Updating StoryCutout ===" -ForegroundColor Cyan

if (Test-Path (Join-Path $RepoDir ".git")) {
    Write-Host "[1/4] Pulling latest updates from git..."
    Push-Location $RepoDir
    try {
        git pull --ff-only origin main
    } finally {
        Pop-Location
    }
}

if (Test-Path $PyExe) {
    Write-Host "[2/4] Updating Python dependencies..."
    & $PyExe -m pip install -q -r (Join-Path $RepoDir "requirements.txt")
}

Write-Host "[3/4] Syncing scripts and rebuilding NLE Frame Editor..."
New-Item -ItemType Directory -Force -Path $ScriptsDir, $RendererDir | Out-Null
Copy-Item (Join-Path $RepoDir "scripts\*") $ScriptsDir -Recurse -Force
Copy-Item (Join-Path $RepoDir "renderer\*") $RendererDir -Recurse -Force -Exclude "node_modules","dist-editor","out"
Push-Location $RendererDir
try {
    npm install --no-audit --no-fund
    npx vite build
} finally {
    Pop-Location
}

Write-Host "[4/4] Syncing plugin and slash commands across IDEs..."
$PluginTarget = Join-Path $env:USERPROFILE ".gemini\config\plugins\storycutout"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $PluginTarget) | Out-Null
if (Test-Path $PluginTarget) { Remove-Item $PluginTarget -Recurse -Force }
Copy-Item $RepoDir $PluginTarget -Recurse -Force -Exclude ".venv","node_modules","renders","out",".git"

foreach ($root in @(
    (Join-Path $env:USERPROFILE ".gemini\config\skills"),
    (Join-Path $env:USERPROFILE ".codex\skills"),
    (Join-Path $env:USERPROFILE ".claude\skills"),
    (Join-Path $env:USERPROFILE ".cursor\skills")
)) {
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    foreach ($sub in Get-ChildItem (Join-Path $RepoDir "skills") -Directory) {
        $dest = Join-Path $root $sub.Name
        if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
        Copy-Item $sub.FullName $dest -Recurse -Force
    }
}

Write-Host "`nStoryCutout updated successfully!" -ForegroundColor Green
