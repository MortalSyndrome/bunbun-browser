#!/bin/sh
# Install BunbunGo in the current user's home directory — no root / sudo required.
# Files go to ~/.local/share/bunbungo, launcher to ~/.local/bin/bunbungo,
# desktop entry to ~/.local/share/applications and icons to ~/.local/share/icons/hicolor.
set -eu

if [ "$(id -u)" -eq 0 ]; then
    echo "Do not run as root; BunbunGo installs into the current user's ~/.local." >&2
    exit 1
fi

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
if [ -f "$HERE/files/bunbungo.py" ]; then
    SRC="$HERE/files"
elif [ -f "$HERE/bunbungo.py" ]; then
    SRC="$HERE"
else
    echo "ERROR: cannot find BunbunGo source files next to $0" >&2
    exit 1
fi

DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APP_DIR="$DATA_HOME/bunbungo"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$DATA_HOME/applications"
ICON_DIR="$DATA_HOME/icons/hicolor"

echo "==> Installing BunbunGo into $APP_DIR"
mkdir -p "$APP_DIR" "$BIN_DIR" "$APPS_DIR" "$ICON_DIR"

for f in bunbungo.py bunbungo_import.py bunbungo_theme.py bunbungo_icons.py \
         bunbungo_store.py bunbungo_downloads.py bunbungo_widgets.py bunbungo_pages.py; do
    install -m 644 "$SRC/$f" "$APP_DIR/$f"
done
rm -rf "$APP_DIR/assets" "$APP_DIR/__pycache__"
mkdir -p "$APP_DIR/assets"
for f in "$SRC"/assets/*; do
    [ -f "$f" ] && install -m 644 "$f" "$APP_DIR/assets/"
done
for f in "$APP_DIR"/*.py; do
    python3 -m py_compile "$f" 2>/dev/null || true
done

echo "==> Installing launcher $BIN_DIR/bunbungo"
install -m 755 "$SRC/bunbungo" "$BIN_DIR/bunbungo"

echo "==> Installing icons"
for sizedir in "$SRC"/icons/*x*/; do
    [ -d "$sizedir" ] || continue
    name="$(basename "$sizedir")"
    mkdir -p "$ICON_DIR/$name/apps"
    install -m 644 "$sizedir/apps/bunbungo.png" "$ICON_DIR/$name/apps/bunbungo.png"
done

echo "==> Installing desktop entry"
mkdir -p "$APPS_DIR"
sed "s|^Exec=bunbungo |Exec=$BIN_DIR/bunbungo |" "$SRC/bunbungo.desktop" > "$APPS_DIR/bunbungo.desktop"
chmod 644 "$APPS_DIR/bunbungo.desktop"

# Refresh desktop/icon caches when the helpers are available.
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t -q "$ICON_DIR" >/dev/null 2>&1 || true
fi

# XFCE desktop shortcut (optional, mirrors the old install script).
DESK_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESK_DIR" ]; then
    sed "s|^Exec=bunbungo |Exec=$BIN_DIR/bunbungo |" "$SRC/bunbungo.desktop" > "$DESK_DIR/BunbunGo.desktop"
    chmod 755 "$DESK_DIR/BunbunGo.desktop"
    gio set "$DESK_DIR/BunbunGo.desktop" metadata::trusted true >/dev/null 2>&1 || true
fi

echo "==> Done!"
echo "    Run: bunbungo"
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) echo "    NOTE: $BIN_DIR is not in your PATH; add it or run $BIN_DIR/bunbungo" ;;
esac
if [ -x /usr/bin/bunbungo ]; then
    echo "    Note: a system package bunbungo exists in /usr/bin; ~/.local/bin takes priority in PATH."
fi
