#!/bin/sh
# Build release artifacts into dist/:
#   1. bunbungo-browser-<version>.tar.gz  - source snapshot from git (when available)
#   2. bunbungo-browser-void.tar.gz       - Void Linux xbps-src template bundle
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"

VERSION="$(sed -n 's/^version=//p' files/template | head -n1)"
if [ -z "$VERSION" ]; then
    echo "ERROR: could not read version from files/template" >&2
    exit 1
fi

PKG="bunbungo-browser"
DIST="$ROOT/dist"
mkdir -p "$DIST"

# Source archive: only files tracked by git.
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git archive --format=tar.gz --prefix="${PKG}-${VERSION}/" \
        -o "$DIST/${PKG}-${VERSION}.tar.gz" HEAD
fi

# Void Linux bundle: srcpkgs/bunbungo-browser/{template,files}
STAGE="$(mktemp -d "${TMPDIR:-/tmp}/bunbungo-pkg.XXXXXX")"
trap 'rm -rf "$STAGE"' EXIT HUP INT TERM
DEST="$STAGE/srcpkgs/$PKG"
mkdir -p "$DEST"
cp -R "$ROOT/files" "$DEST/files"
rm -rf "$DEST/files/__pycache__" "$DEST/files/template"
find "$DEST/files" -type f -name '*.py[co]' -delete
cp "$ROOT/files/template" "$DEST/template"
tar -czf "$DIST/${PKG}-void.tar.gz" -C "$STAGE" "srcpkgs"

echo "Built:"
ls -lh "$DIST/${PKG}-void.tar.gz"
if [ -f "$DIST/${PKG}-${VERSION}.tar.gz" ]; then
    ls -lh "$DIST/${PKG}-${VERSION}.tar.gz"
fi
