# PyInstaller spec for Alimator
# Build: pyinstaller alimator.spec

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files

block_cipher = None
project_dir = Path(SPECPATH)

app_datas = [
    (str(project_dir / "app.py"), "."),
    (str(project_dir / "paths.py"), "."),
    (str(project_dir / "database"), "database"),
    (str(project_dir / "models"), "models"),
    (str(project_dir / "utils"), "utils"),
    (str(project_dir / "templates"), "templates"),
]

hiddenimports = [
    "streamlit.web.cli",
    "streamlit.runtime.scriptrunner.magic_funcs",
    "pandas",
    "openpyxl",
    "sqlite3",
    "altair",
    "pyarrow",
    "tornado",
    "watchdog",
    "click",
    "PIL",
    "database.db",
    "models.project",
    "models.category",
    "models.item",
    "utils.search",
    "utils.inflation",
    "utils.import_excel",
    "utils.database_manager",
]

# Bundle Streamlit static files (required for the web UI)
streamlit_datas, streamlit_binaries, streamlit_hiddenimports = collect_all("streamlit")
altair_datas, altair_binaries, altair_hiddenimports = collect_all("altair")

a = Analysis(
    ["run_alimator.py"],
    pathex=[str(project_dir)],
    binaries=streamlit_binaries + altair_binaries,
    datas=app_datas + streamlit_datas + altair_datas + collect_data_files("pyarrow"),
    hiddenimports=hiddenimports + streamlit_hiddenimports + altair_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "langchain"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Alimator",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Alimator",
)
