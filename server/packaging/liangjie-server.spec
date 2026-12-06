# PyInstaller recipe for the bundled server. Build from the server folder:
#   pyinstaller packaging/liangjie-server.spec --noconfirm
# Output: dist/liangjie-server/ (a folder with liangjie-server.exe on Windows).
from PyInstaller.utils.hooks import copy_metadata, collect_data_files, collect_submodules

datas = collect_data_files("liangjie_server", include_py_files=True)  # migrations are loaded as files
datas += collect_data_files("edge_tts")
datas += collect_data_files("certifi")
datas += copy_metadata("keyring")
hiddenimports = (
    collect_submodules("liangjie_server")
    + collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + collect_submodules("keyring")
    + ["edge_tts", "bcrypt", "jwt", "win32ctypes.core"]
)

a = Analysis(
    ["run_server.py"],
    pathex=[".."],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="liangjie-server",
    console=False,  # no console window; the desktop app starts and stops it
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="liangjie-server", upx=False)
