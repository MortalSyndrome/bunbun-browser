#!/bin/sh
# Remove a per-user BunbunGo installation created by ./install-user.sh.
# User settings and browsing data in ~/.config/bunbungo are preserved.
set -eu

if [ "$(id -u)" -eq 0 ]; then
    echo "Do not run as root; this removes the current user's ~/.local installation." >&2
    exit 1
fi

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
APP_DIR="$DATA_HOME/bunbungo"
BIN="$HOME/.local/bin/bunbungo"
APPS_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor"
DESK_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"

rm -rf "$APP_DIR"
rm -f "$BIN" "$APPS_DIR/bunbungo.desktop"

for sizedir in "$ICON_DIR"/*x*/apps; do
    [ -d "$sizedir" ] || continue
    if [ -f "$sizedir/bunbungo.png" ]; then
        rm -f "$sizedir/bunbungo.png"
    fi
done

if [ -f "$DESK_DIR/BunbunGo.desktop" ]; then
    rm -f "$DESK_DIR/BunbunGo.desktop"
fi

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t -q "$ICON_DIR" >/dev/null 2>&1 || true
fi

echo "Removed the per-user BunbunGo installation."
echo "User data in $CONFIG_HOME/bunbungo was preserved."
