# PyInstaller: SPIDERNET como programa que NO necesita Python instalado.
#   macOS:   pyinstaller spidernet.spec   → dist/SPIDERNET.app
#   Windows: pyinstaller spidernet.spec   → dist/SPIDERNET.exe
# Los ejecutables oficiales los arma GitHub Actions (.github/workflows/ejecutables.yml) en cada versión.
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(SPECPATH)))
from spidernet.datos import VERSION  # noqa: E402

ES_MAC = sys.platform == "darwin"
ES_WIN = sys.platform.startswith("win")

a = Analysis(
    ["spidernet.py"],
    pathex=[SPECPATH],
    datas=[("spidernet/web", "spidernet/web"), ("LICENSE", ".")],
    hiddenimports=["spidernet.actualizar", "spidernet.multiping", "spidernet.universal", "spidernet.microcortes",
                   "spidernet.asus_extra", "spidernet.cobertura"],
    excludes=["tkinter", "unittest", "pydoc", "test"],
    noarchive=False,
)
pyz = PYZ(a.pure)

if ES_MAC:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="SPIDERNET", console=False,
              icon="assets/spidernet.icns",
              # universal2 = un solo .app para Mac con Apple Silicon e Intel (requiere un Python universal2 de python.org)
              target_arch=os.environ.get("SPIDERNET_ARCH") or None)
    coll = COLLECT(exe, a.binaries, a.datas, name="SPIDERNET")
    app = BUNDLE(coll, name="SPIDERNET.app", icon="assets/spidernet.icns", bundle_identifier="com.guidatronics.spidernet",
                 info_plist={"CFBundleShortVersionString": VERSION, "CFBundleVersion": VERSION,
                             "LSUIElement": True,                       # sin ícono en el Dock: el panel vive en el navegador
                             "NSHumanReadableCopyright": "© 2026 Francisco Guida (Guidatronics) · MIT"})
else:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name="SPIDERNET", console=False,
              icon="assets/spidernet.ico" if ES_WIN else None, upx=False)
