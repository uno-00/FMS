# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['AppLauncher.py'],
    pathex=[],
    binaries=[],
    datas=[('FMS.png', '.'), ('NMP Logo.png', '.'), ('announcer.png', '.'), ('config.ini', '.'), ('version_info.py', '.'), ('local_videos', 'local_videos')],
    hiddenimports=['cv2', 'PIL.ImageTk'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='FundApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['FMS.ico'],
)
