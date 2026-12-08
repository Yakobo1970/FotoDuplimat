# -*- mode: python ; coding: utf-8 -*-
import os
import sys

from PyInstaller.utils.hooks import collect_all

# Versionsinformationen (Firma, Beschreibung, Version) in die EXE einbetten. Eine EXE ganz ohne
# diese Angaben ist ein klassischer Ausloeser fuer Heuristik-Fehlalarme von Virenscannern.
sys.path.insert(0, SPECPATH)
from version import APP_VERSION  # noqa: E402


def _write_version_file():
    nums = ([int(p) for p in APP_VERSION.split('.')] + [0, 0, 0, 0])[:4]
    text = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={tuple(nums)}, prodvers={tuple(nums)},
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040704B0', [
      StringStruct('CompanyName', 'yakobo1970'),
      StringStruct('FileDescription', 'FotoDuplimat - Finder fuer doppelte und aehnliche Fotos'),
      StringStruct('FileVersion', '{APP_VERSION}'),
      StringStruct('InternalName', 'FotoDuplimat'),
      StringStruct('LegalCopyright', 'Copyright (c) 2026 yakobo1970 - MIT-Lizenz'),
      StringStruct('OriginalFilename', 'FotoDuplimat.exe'),
      StringStruct('ProductName', 'FotoDuplimat'),
      StringStruct('ProductVersion', '{APP_VERSION}')])]),
    VarFileInfo([VarStruct('Translation', [0x0407, 1200])])
  ])
"""
    path = os.path.join(SPECPATH, 'build', 'version_info.txt')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    return path


datas = [('assets', 'assets')]
binaries = []
hiddenimports = []
tmp_ret = collect_all('pillow_heif')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('pillow_jxl')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    [],
    exclude_binaries=True,
    name='FotoDuplimat',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX-gepackte EXEs/DLLs loesen bei Virenscannern besonders oft Fehlalarme aus
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['assets/icon.ico'],
    version=_write_version_file(),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='FotoDuplimat',
)
