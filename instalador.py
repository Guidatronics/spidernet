#!/usr/bin/env python3
"""
Instalador de SPIDERNET (macOS y Windows). Lo llaman instalar_mac.command / instalar_windows.bat.

  1. Copia el programa a una carpeta fija (no Descargas/Escritorio: macOS no deja que las tareas
     automáticas lean esas carpetas).
  2. Crea el acceso directo "SPIDERNET" en el escritorio (y en el menú Inicio en Windows).
  3. Abre el panel con el asistente de configuración.

    python3 instalador.py               instalar / actualizar
    python3 instalador.py desinstalar   quitar programa, acceso y tarea automática (tus datos en ~/.spidernet se quedan)
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ORIGEN = Path(__file__).resolve().parent
sys.path.insert(0, str(ORIGEN))
from spidernet import VERSION, plataforma  # noqa: E402

COPIAR = ["spidernet", "spidernet.py", "instalador.py", "assets", "LICENSE", "README.md", "README.es.md"]


def destino() -> Path:
    if plataforma.ES_MAC:
        return Path.home() / "Library" / "Application Support" / "SPIDERNET" / "app"
    if plataforma.ES_WIN:
        return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "SPIDERNET" / "app"
    return Path.home() / ".local" / "share" / "spidernet" / "app"


def escritorio() -> Path:
    if plataforma.ES_WIN:
        _, out, _ = plataforma.powershell("[Environment]::GetFolderPath('Desktop')")
        if out.strip():
            return Path(out.strip())
    return Path.home() / "Desktop"


def python_gui() -> str:
    exe = Path(sys.executable)
    if plataforma.ES_WIN and exe.with_name("pythonw.exe").exists():
        return str(exe.with_name("pythonw.exe"))
    return str(exe)


def crear_acceso(base: Path = ORIGEN) -> str:
    script = base / "spidernet.py"
    if plataforma.ES_MAC:
        app = escritorio() / "SPIDERNET.app"
        shutil.rmtree(app, ignore_errors=True)
        (app / "Contents" / "MacOS").mkdir(parents=True)
        (app / "Contents" / "Resources").mkdir(parents=True)
        (app / "Contents" / "Info.plist").write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>SPIDERNET</string>
  <key>CFBundleDisplayName</key><string>SPIDERNET</string>
  <key>CFBundleIdentifier</key><string>com.guidatronics.spidernet.app</string>
  <key>CFBundleVersion</key><string>{VERSION}</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleExecutable</key><string>lanzador</string>
  <key>CFBundleIconFile</key><string>spidernet</string>
  <key>LSUIElement</key><true/>
</dict></plist>
""")
        lanzador = app / "Contents" / "MacOS" / "lanzador"
        lanzador.write_text(f"""#!/bin/bash
# SPIDERNET by Guidatronics: abre el panel (lo arranca si no está corriendo).
URL="http://127.0.0.1:8877"
if ! curl -s -m 1 "$URL/api/ping" | grep -q spidernet; then
  nohup "{sys.executable}" "{script}" --sin-navegador >/dev/null 2>&1 &
  for i in $(seq 1 40); do curl -s -m 1 "$URL/api/ping" >/dev/null && break; sleep 0.25; done
fi
open "$URL"
""")
        lanzador.chmod(0o755)
        icono = base / "assets" / "spidernet.icns"
        if icono.exists():
            shutil.copy(icono, app / "Contents" / "Resources" / "spidernet.icns")
        os.utime(app)
        return f"Acceso creado: {app}"
    if plataforma.ES_WIN:
        icono = base / "assets" / "spidernet.ico"
        destinos = [escritorio() / "SPIDERNET.lnk",
                    Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "SPIDERNET.lnk"]
        for lnk in destinos:
            ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:SN_LNK);"
                  "$s.TargetPath=$env:SN_PY;$s.Arguments=('\"'+$env:SN_SCRIPT+'\"');"
                  "$s.WorkingDirectory=$env:SN_BASE;$s.IconLocation=$env:SN_ICO;$s.Description='SPIDERNET by Guidatronics';$s.Save()")
            plataforma.powershell(ps, env={"SN_LNK": str(lnk), "SN_PY": python_gui(), "SN_SCRIPT": str(script),
                                           "SN_BASE": str(base), "SN_ICO": str(icono)})
        return "Acceso creado en el escritorio y en el menú Inicio: SPIDERNET"
    return f"Abre el panel con: {sys.executable} {script}"


def instalar():
    print(f"\n  SPIDERNET {VERSION} · by Guidatronics\n  Instalando…")
    dst = destino()
    if dst.resolve() != ORIGEN:
        dst.mkdir(parents=True, exist_ok=True)
        for nombre in COPIAR:
            src = ORIGEN / nombre
            if src.is_dir():
                shutil.copytree(src, dst / nombre, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            elif src.exists():
                shutil.copy2(src, dst / nombre)
    print("  ✔ Programa en:", dst)
    print("  ✔", crear_acceso(dst))
    activa = plataforma.revision_programada()
    if activa:   # actualización: volver a registrar la tarea con la ruta nueva
        plataforma.programar_revision(True, dst / "spidernet.py")
    print("  ✔ Abriendo el panel: sigue los 5 pasos de Configuración.\n")
    opciones = {"creationflags": 0x00000008 | plataforma.SIN_VENTANA} if plataforma.ES_WIN else {"start_new_session": True}
    subprocess.Popen([python_gui() if plataforma.ES_WIN else sys.executable, str(dst / "spidernet.py")],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(dst), **opciones)


def desinstalar():
    plataforma.programar_revision(False, ORIGEN / "spidernet.py")
    try:
        from spidernet import microcortes
        microcortes.detener_local()
    except Exception:
        pass
    if plataforma.ES_MAC:
        shutil.rmtree(escritorio() / "SPIDERNET.app", ignore_errors=True)
    if plataforma.ES_WIN:
        for lnk in (escritorio() / "SPIDERNET.lnk",
                    Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "SPIDERNET.lnk"):
            lnk.unlink(missing_ok=True)
    shutil.rmtree(destino(), ignore_errors=True)
    print("SPIDERNET desinstalado. Tus datos siguen en ~/.spidernet (bórralos a mano si ya no los quieres).")
    print("Recuerda: si activaste SSH en el router, puedes desactivarlo en Administración → Sistema.")


if __name__ == "__main__":
    desinstalar() if "desinstalar" in sys.argv else instalar()
