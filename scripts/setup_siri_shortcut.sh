#!/bin/bash
# ============================================================
# AURA — Siri Shortcut & Hands-Free macOS Voice Launch Setup
# ============================================================

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAUNCH_SCRIPT="$PROJECT_DIR/launch_aura.sh"

echo "============================================================"
echo "  AURA — Siri & macOS Voice Shortcut Setup"
echo "============================================================"

echo "Configuring hands-free launch for: $LAUNCH_SCRIPT"

# 1. Create an AppleScript wrapper application
APP_DIR="$HOME/Applications/Open AURA.app"
mkdir -p "$HOME/Applications"

echo "Creating macOS application wrapper at: $APP_DIR..."

cat <<EOF > /tmp/aura_shortcut.applescript
tell application "Terminal"
    activate
    do script "cd '$PROJECT_DIR' && ./launch_aura.sh"
end tell
EOF

osacompile -o "$APP_DIR" /tmp/aura_shortcut.applescript
rm -f /tmp/aura_shortcut.applescript

echo "[SUCCESS] 'Open AURA.app' created in $HOME/Applications."

# 2. Print Siri & Shortcuts Instructions
echo ""
echo "============================================================"
echo "  HOW TO ACTIVATE WITH 'HEY SIRI, OPEN AURA':"
echo "============================================================"
echo "1. Because 'Open AURA.app' is in your Applications folder, Siri"
echo "   recognizes it natively!"
echo "   Simply say:"
echo "     'Hey Siri, open Open AURA' or 'Hey Siri, open AURA'"
echo ""
echo "2. Alternatively, create a Custom Shortcut in the macOS Shortcuts App:"
echo "   - Open the 'Shortcuts' app on your Mac."
echo "   - Click '+' to create a new Shortcut."
echo "   - Name the shortcut: 'Open AURA'."
echo "   - Add action: 'Run Shell Script'."
echo "   - Paste this command:"
echo "       $LAUNCH_SCRIPT"
echo "   - Now you can say:"
echo "       'Hey Siri, Open AURA'"
echo "     to start the backend, frontend, and open your Voice Navigation portal!"
echo "============================================================"
