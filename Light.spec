# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['thoughts.py'],
    pathex=[],
    binaries=[],
    datas=[('hotdog.ico', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['lxml.objectify','PIL.ImageQt'],
    noarchive=False,
    optimize=0,
)
a.binaries = [x for x in a.binaries if not x[0].lower().endswith(('opengl32sw.dll','qdirect2d.dll','qoffscreen.dll','qminimal.dll'))]
a.datas = [x for x in a.datas if not x[0].lower().endswith('.qm')]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Thoughts',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['hotdog.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Thoughts',
)
