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

Write-Host "[3/4] Syncing runtime modules and rebuilding NLE Frame Editor..."
if (Test-Path $ScriptsDir) { Remove-Item $ScriptsDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $ScriptsDir, $RendererDir | Out-Null
Copy-Item (Join-Path $RepoDir "scripts\*") $ScriptsDir -Recurse -Force
foreach ($mod in @("agents", "providers", "presets", "schemas")) {
    $srcMod = Join-Path $RepoDir $mod
    $dstMod = Join-Path $HomeDir $mod
    if (Test-Path $dstMod) { Remove-Item $dstMod -Recurse -Force }
    if (Test-Path $srcMod) { Copy-Item $srcMod $dstMod -Recurse -Force }
}
& $PyExe (Join-Path $RepoDir "scripts/runtime_sync.py") (Join-Path $RepoDir "knowledge") (Join-Path $HomeDir "knowledge")
if ($LASTEXITCODE -ne 0) { throw "Knowledge defaults sync failed" }
$CfgDst = Join-Path $HomeDir "config.yaml"
if (-not (Test-Path $CfgDst)) { Copy-Item (Join-Path $RepoDir "config.yaml") $CfgDst -Force }
Set-Content -Path (Join-Path $HomeDir "storycutout.cmd") -Value "@echo off`r`n`"$PyExe`" `"$(Join-Path $ScriptsDir 'studio.py')`" %*" -Encoding Ascii
foreach ($sub in @("src", "public")) {
    $stale = Join-Path $RendererDir $sub
    if (Test-Path $stale) { Remove-Item $stale -Recurse -Force }
}
Copy-Item (Join-Path $RepoDir "renderer\package.json"),(Join-Path $RepoDir "renderer\tsconfig.json"),(Join-Path $RepoDir "renderer\remotion.config.ts"),(Join-Path $RepoDir "renderer\index.html"),(Join-Path $RepoDir "renderer\fast_stage.html"),(Join-Path $RepoDir "renderer\vite.config.ts") $RendererDir -Force
Copy-Item (Join-Path $RepoDir "renderer\src") (Join-Path $RendererDir "src") -Recurse -Force
Copy-Item (Join-Path $RepoDir "renderer\public") (Join-Path $RendererDir "public") -Recurse -Force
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
