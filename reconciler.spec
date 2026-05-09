# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for reconciler — one-file Windows (and Linux) executable.
# Build with: uv run pyinstaller reconciler.spec

from PyInstaller.utils.hooks import collect_all

# ── Collect all hidden imports, datas, and binaries for heavy dependencies ──
pandas_datas,       pandas_binaries,       pandas_hiddenimports       = collect_all("pandas")
openpyxl_datas,     openpyxl_binaries,     openpyxl_hiddenimports     = collect_all("openpyxl")
pyarrow_datas,      pyarrow_binaries,      pyarrow_hiddenimports      = collect_all("pyarrow")
rfuzz_datas,        rfuzz_binaries,        rfuzz_hiddenimports        = collect_all("rapidfuzz")
reconciler_datas,   reconciler_binaries,   reconciler_hiddenimports   = collect_all("reconciler")
typer_datas,        typer_binaries,        typer_hiddenimports        = collect_all("typer")
rich_datas,         rich_binaries,         rich_hiddenimports         = collect_all("rich")

all_datas    = (
    pandas_datas
    + openpyxl_datas
    + pyarrow_datas
    + rfuzz_datas
    + reconciler_datas
    + typer_datas
    + rich_datas
)
all_binaries = (
    pandas_binaries
    + openpyxl_binaries
    + pyarrow_binaries
    + rfuzz_binaries
    + reconciler_binaries
    + typer_binaries
    + rich_binaries
)
all_hidden   = (
    pandas_hiddenimports
    + openpyxl_hiddenimports
    + pyarrow_hiddenimports
    + rfuzz_hiddenimports
    + reconciler_hiddenimports
    + typer_hiddenimports
    + rich_hiddenimports
)

a = Analysis(
    ["src/reconciler/__main__.py"],
    pathex=["src"],
    binaries=all_binaries,
    datas=all_datas,
    hiddenimports=all_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="reconciler",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
