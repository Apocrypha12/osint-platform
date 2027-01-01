# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec file for OSINT.exe (tracker entry point)"""

block_cipher = None

a = Analysis(
    ['tracker.py'],
    pathex=[],
    binaries=[],
    datas=[('schema.sql', '.'), ('sessions', 'sessions'), ('adapters', 'adapters')],
    hiddenimports=[
        'scrapling',
        'scrapling_client',
        'cloak_cdp',
        'instaloader',
        'praw',
        'telegram',
        'yt_dlp',
        'apscheduler',
        'bs4',
        'PIL',
        'registry',
        'models',
        'adapter',
        'cloakbrowser',
        'adapters',
        'adapters.instagram',
        'adapters.reddit',
        'adapters.facebook',
        'adapters.tiktok',
        'adapters.threads',
        'adapters.snapchat',
        'adapters.saas',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='OSINT',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
