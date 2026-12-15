# StoryCutout Global Installer for Windows
# Installs Python venv, Kokoro-ONNX models, Remotion + Frame Editor, and links the Agent Skill.
param(
    [switch]$SkipDownloads
)

$ErrorActionPreference = "Stop"
$RepoDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$HomeDir = Join-Path $env:USERPROFILE ".storycutout"
$VenvDir = Join-Path $HomeDir "venv"
$ModelsDir = Join-Path $HomeDir "models"
$RendererDir = Join-Path $HomeDir "renderer"

Write-Host "=== Installing StoryCutout to $HomeDir ===" -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $HomeDir, $ModelsDir, $RendererDir | Out-Null

# 1. Python venv + dependencies
$PyExe = Join-Path $VenvDir "Scripts\python.exe"
if (-not (Test-Path $PyExe)) {
    Write-Host "[1/5] Creating Python virtual environment..."
    python -m venv $VenvDir
}
Write-Host "[2/5] Installing Python packages..."
& $PyExe -m pip install --upgrade pip
& $PyExe -m pip install -r (Join-Path $RepoDir "requirements.txt")

# 2. Kokoro-ONNX models
if (-not $SkipDownloads) {
    $BaseUrl = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    foreach ($file in @("voices-v1.0.bin", "kokoro-v1.0.onnx")) {
        $dest = Join-Path $ModelsDir $file
        if (-not (Test-Path $dest)) {
            Write-Host "[3/5] Downloading $file..."
            & $PyExe -c "import urllib.request; urllib.request.urlretrieve('$BaseUrl$file', r'$dest')"
        } else {
            Write-Host "[3/5] Found cached $file"
        }
    }
}

# 3. Scripts, Agents, Providers, Presets, Config, Remotion & Frame Editor UI
Write-Host "[4/5] Setting up Scripts, Runtime Modules, Remotion renderer & Frame Editor UI..."
$ScriptsDir = Join-Path $HomeDir "scripts"
if (Test-Path $ScriptsDir) { Remove-Item $ScriptsDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $ScriptsDir | Out-Null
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
    npm install
    npx remotion browser ensure
    npx vite build
} finally {
    Pop-Location
}

# 4. Probe Hardware & Register Plugin & Sub-Command Skills across IDEs
Write-Host "[5/5] Probing Hardware & Registering StoryCutout Plugin..."
& $PyExe (Join-Path $ScriptsDir "hardware.py") --write
$PluginTarget = Join-Path $env:USERPROFILE ".gemini\config\plugins\storycutout"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $PluginTarget) | Out-Null
if (Test-Path $PluginTarget) { Remove-Item $PluginTarget -Recurse -Force }
Copy-Item $RepoDir $PluginTarget -Recurse -Force -Exclude ".venv","node_modules","renders","out",".git"
Write-Host "  -> Installed plugin at $PluginTarget"

$SkillRoots = @(
    (Join-Path $env:USERPROFILE ".gemini\config\skills"),
    (Join-Path $env:USERPROFILE ".codex\skills"),
    (Join-Path $env:USERPROFILE ".claude\skills"),
    (Join-Path $env:USERPROFILE ".cursor\skills")
)

foreach ($root in $SkillRoots) {
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    foreach ($sub in Get-ChildItem (Join-Path $RepoDir "skills") -Directory) {
        $dest = Join-Path $root $sub.Name
        if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
        Copy-Item $sub.FullName $dest -Recurse -Force
    }
    Write-Host "  -> Registered commands in $root"
}

Write-Host "`nStoryCutout installed successfully!" -ForegroundColor Green
Write-Host "Open any folder in your IDE and invoke /storycutout or @storycutout."
