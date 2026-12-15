#!/usr/bin/env bash
# StoryCutout Global Installer for macOS & Linux
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="$HOME/.storycutout"
VENV_DIR="$HOME_DIR/venv"
MODELS_DIR="$HOME_DIR/models"
RENDERER_DIR="$HOME_DIR/renderer"

echo "=== Installing StoryCutout to $HOME_DIR ==="
mkdir -p "$HOME_DIR" "$MODELS_DIR" "$RENDERER_DIR"

# 1. Python venv + dependencies
PY_EXE="$VENV_DIR/bin/python"
if [ ! -x "$PY_EXE" ]; then
  echo "[1/5] Creating Python virtual environment..."
  python3 -m venv "$VENV_DIR"
fi
echo "[2/5] Installing Python packages..."
"$PY_EXE" -m pip install --upgrade pip
"$PY_EXE" -m pip install -r "$REPO_DIR/requirements.txt"

# 2. Kokoro-ONNX models
BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
for file in voices-v1.0.bin kokoro-v1.0.onnx; do
  dest="$MODELS_DIR/$file"
  if [ ! -f "$dest" ]; then
    echo "[3/5] Downloading $file..."
    "$PY_EXE" -c "import urllib.request; urllib.request.urlretrieve('$BASE_URL/$file', '$dest')"
  else
    echo "[3/5] Found cached $file"
  fi
done

# 3. Scripts, Runtime Modules, Config, Remotion + Frame Editor UI
echo "[4/5] Setting up Scripts, Runtime Modules, Config, Remotion renderer & Frame Editor UI..."
rm -rf "$HOME_DIR/scripts"
mkdir -p "$HOME_DIR/scripts"
cp -R "$REPO_DIR/scripts/"* "$HOME_DIR/scripts/"
for mod in agents providers presets schemas; do
  rm -rf "$HOME_DIR/$mod"
  if [ -d "$REPO_DIR/$mod" ]; then
    cp -R "$REPO_DIR/$mod" "$HOME_DIR/$mod"
  fi
done
"$PY_EXE" "$REPO_DIR/scripts/runtime_sync.py" "$REPO_DIR/knowledge" "$HOME_DIR/knowledge"
if [ ! -f "$HOME_DIR/config.yaml" ] && [ -f "$REPO_DIR/config.yaml" ]; then
  cp "$REPO_DIR/config.yaml" "$HOME_DIR/config.yaml"
fi
cat > "$HOME_DIR/storycutout" <<EOF
#!/usr/bin/env bash
exec "$PY_EXE" "$HOME_DIR/scripts/studio.py" "\$@"
EOF
chmod +x "$HOME_DIR/storycutout"
rm -rf "$RENDERER_DIR/src" "$RENDERER_DIR/public"
cp -R "$REPO_DIR/renderer/package.json" "$REPO_DIR/renderer/tsconfig.json" "$REPO_DIR/renderer/remotion.config.ts" "$REPO_DIR/renderer/index.html" "$REPO_DIR/renderer/fast_stage.html" "$REPO_DIR/renderer/vite.config.ts" "$RENDERER_DIR/"
cp -R "$REPO_DIR/renderer/src" "$REPO_DIR/renderer/public" "$RENDERER_DIR/"

pushd "$RENDERER_DIR" >/dev/null
npm install
npx remotion browser ensure
npx vite build
popd >/dev/null

# 4. Probe Hardware & Register Plugin & Simple Command Skills across IDEs
echo "[5/5] Probing Hardware & Registering StoryCutout Plugin..."
"$PY_EXE" "$HOME_DIR/scripts/hardware.py" --write
PLUGIN_TARGET="$HOME/.gemini/config/plugins/storycutout"
mkdir -p "$(dirname "$PLUGIN_TARGET")"
rm -rf "$PLUGIN_TARGET"
mkdir -p "$PLUGIN_TARGET"
tar --exclude=".venv" --exclude="node_modules" --exclude="renders" --exclude="out" --exclude=".git" -cf - -C "$REPO_DIR" . | tar -xf - -C "$PLUGIN_TARGET"
echo "  -> Installed plugin at $PLUGIN_TARGET"

SKILL_ROOTS=(
  "$HOME/.gemini/config/skills"
  "$HOME/.codex/skills"
  "$HOME/.claude/skills"
  "$HOME/.cursor/skills"
)

for root in "${SKILL_ROOTS[@]}"; do
  mkdir -p "$root"
  for sub in "$REPO_DIR/skills/"*/; do
    name="$(basename "$sub")"
    rm -rf "$root/$name"
    cp -R "$sub" "$root/$name"
  done
  echo "  -> Registered commands in $root"
done

echo ""
echo "StoryCutout installed successfully!"
echo "Open any folder in your IDE and invoke /storycutout or @storycutout."
