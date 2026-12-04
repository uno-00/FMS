# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['AppLauncher.py'],
    pathex=[],
    binaries=[],
    datas=[('FMS.png', '.'), ('NMP Logo.png', '.'), ('announcer.png', '.'), ('config.ini', '.'), ('remember_me.txt', '.'), ('version_info.py', '.'), ('C:\\Users\\Accounting\\AppData\\Local\\Programs\\Python\\Python313\\Lib\\site-packages\\cv2\\data\\haarcascade_frontalface_default.xml', 'cv2/data')],
    hiddenimports=[],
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
    name='FundApp.exe',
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
