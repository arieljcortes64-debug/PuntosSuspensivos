# -*- mode: python ; coding: utf-8 -*-
import os
import sys

block_cipher = None

# Recolectar todos los recursos de Source/ excluyendo archivos de sistema (.DS_Store)
datas = []
for root, _dirs, files in os.walk("Source"):
    for fname in files:
        if fname == ".DS_Store" or fname.startswith("._"):
            continue
        full_path = os.path.join(root, fname)
        datas.append((full_path, root))

is_mac = sys.platform == "darwin"
is_win = sys.platform == "win32"

icon_path = None
if is_mac and os.path.exists("build/icon.icns"):
    icon_path = "build/icon.icns"
elif is_win and os.path.exists("build/icon.ico"):
    icon_path = "build/icon.ico"

a = Analysis(
    ["juego.py"],
    pathex=["."],
    binaries=[],
    datas=datas,
    hiddenimports=["pytmx", "pytmx.util_pygame"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

if is_mac:
    # En macOS, onedir + BUNDLE (.app) abre al instante y es el formato nativo estándar
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="PuntosSuspensivos",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=icon_path,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        upx_exclude=[],
        name="PuntosSuspensivos",
    )
    app = BUNDLE(
        coll,
        name="Puntos Suspensivos.app",
        icon=icon_path,
        bundle_identifier="ec.edu.uide.puntossuspensivos",
        info_plist={
            "CFBundleDisplayName": "Puntos Suspensivos",
            "CFBundleName": "Puntos Suspensivos",
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleVersion": "1.0.0",
            "NSHighResolutionCapable": True,
        },
    )
else:
    # En Windows (y Linux), onefile genera un único ejecutable fácil de compartir
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name="PuntosSuspensivos",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=False,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=icon_path,
    )
