#!/usr/bin/env bash
# StoryCutout Updater for macOS & Linux
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOME_DIR="$HOME/.storycutout"
VENV_DIR="$HOME_DIR/venv"
RENDERER_DIR="$HOME_DIR/renderer"
SCRIPTS_DIR="$HOME_DIR/scripts"
PY_EXE="$VENV_DIR/bin/python"

echo "=== Updating StoryCutout ==="

if [ -d "$REPO_DIR/.git" ]; then
  echo "[1/4] Pulling latest updates from git..."
  git -C "$REPO_DIR" pull --ff-only origin main
fi

if [ -x "$PY_EXE" ]; then
  echo "[2/4] Updating Python dependencies..."
  "$PY_EXE" -m pip install -q -r "$REPO_DIR/requirements.txt"
fi

echo "[3/4] Syncing runtime modules and rebuilding NLE Frame Editor..."
rm -rf "$SCRIPTS_DIR"
mkdir -p "$SCRIPTS_DIR" "$RENDERER_DIR"
cp -R "$REPO_DIR/scripts/"* "$SCRIPTS_DIR/"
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
exec "$PY_EXE" "$SCRIPTS_DIR/studio.py" "\$@"
EOF
chmod +x "$HOME_DIR/storycutout"
rm -rf "$RENDERER_DIR/src" "$RENDERER_DIR/public"
cp -R "$REPO_DIR/renderer/package.json" "$REPO_DIR/renderer/tsconfig.json" "$REPO_DIR/renderer/remotion.config.ts" "$REPO_DIR/renderer/index.html" "$REPO_DIR/renderer/fast_stage.html" "$REPO_DIR/renderer/vite.config.ts" "$RENDERER_DIR/"
cp -R "$REPO_DIR/renderer/src" "$REPO_DIR/renderer/public" "$RENDERER_DIR/"

pushd "$RENDERER_DIR" >/dev/null
npm install --no-audit --no-fund
npx vite build
popd >/dev/null

echo "[4/4] Syncing plugin and slash commands across IDEs..."
PLUGIN_TARGET="$HOME/.gemini/config/plugins/storycutout"
mkdir -p "$(dirname "$PLUGIN_TARGET")"
rm -rf "$PLUGIN_TARGET"
mkdir -p "$PLUGIN_TARGET"
tar --exclude=".venv" --exclude="node_modules" --exclude="renders" --exclude="out" --exclude=".git" -cf - -C "$REPO_DIR" . | tar -xf - -C "$PLUGIN_TARGET"

for root in \
  "$HOME/.gemini/config/skills" \
  "$HOME/.codex/skills" \
  "$HOME/.claude/skills" \
  "$HOME/.cursor/skills"
do
  mkdir -p "$root"
  for sub in "$REPO_DIR/skills/"*/; do
    name="$(basename "$sub")"
    rm -rf "$root/$name"
    cp -R "$sub" "$root/$name"
  done
done

echo ""
echo "StoryCutout updated successfully!"
