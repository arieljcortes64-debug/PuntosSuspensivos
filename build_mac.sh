#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

PYTHON="${PYTHON:-.venv/bin/python}"
if [ ! -x "$PYTHON" ]; then
  PYTHON="python3"
fi

echo "==> Verificando dependencias..."
"$PYTHON" -m pip install --upgrade pip >/dev/null
"$PYTHON" -m pip install -r requirements.txt pyinstaller >/dev/null

echo "==> Generando ícono de la aplicación..."
"$PYTHON" packaging/make_icon.py

echo "==> Compilando Puntos Suspensivos.app para macOS..."
rm -rf dist "build/PuntosSuspensivos" release/PuntosSuspensivos-macOS*.zip release/PuntosSuspensivos-macOS*.dmg
"$PYTHON" -m PyInstaller --noconfirm --clean PuntosSuspensivos.spec

APP_PATH="dist/Puntos Suspensivos.app"
if [ ! -d "$APP_PATH" ]; then
  echo "Error: no se generó $APP_PATH" >&2
  exit 1
fi

echo "==> Firmando aplicación (ad-hoc) para macOS..."
codesign --force --deep --sign - "$APP_PATH"

ARCH="$(uname -m)"
mkdir -p release
ZIP_PATH="release/PuntosSuspensivos-macOS-${ARCH}.zip"
DMG_PATH="release/PuntosSuspensivos-macOS-${ARCH}.dmg"

echo "==> Empaquetando ZIP y DMG para compartir..."
ditto -c -k --sequesterRsrc --keepParent "$APP_PATH" "$ZIP_PATH"

DMG_STAGING="build/dmg_staging"
rm -rf "$DMG_STAGING"
mkdir -p "$DMG_STAGING"
cp -R "$APP_PATH" "$DMG_STAGING/"
ln -s /Applications "$DMG_STAGING/Applications"
hdiutil create -volname "Puntos Suspensivos" -srcfolder "$DMG_STAGING" -ov -format UDZO "$DMG_PATH" >/dev/null
rm -rf "$DMG_STAGING"

echo ""
echo "Listo! Archivos generados en release/:"
ls -lh "$ZIP_PATH" "$DMG_PATH"
