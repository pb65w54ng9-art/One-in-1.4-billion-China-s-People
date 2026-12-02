# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['E:/AI产出/十四亿分之一/tools/launcher.py'],
    pathex=[],
    binaries=[],
    datas=[('E:/AI产出/十四亿分之一/index.html', 'payload')],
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
    name='cn14',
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
    icon=['E:/AI产出/十四亿分之一/build/app.ico'],
)
