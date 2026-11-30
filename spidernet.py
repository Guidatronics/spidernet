#!/usr/bin/env python3
"""
SPIDERNET — optimizador y vigía para redes de casa (cualquier router; modo completo para ASUS AiMesh) · by Guidatronics (MIT)

    python3 spidernet.py               abre el panel en tu navegador
    python3 spidernet.py --simulado    prueba con datos falsos (no toca nada real; el modo se elige en Configuración)
    python3 spidernet.py salud         una revisión de la red (la usa la tarea automática)
    python3 spidernet.py microcortes   vigilante de microcortes (lo lanza la revisión automática en modo universal)
    python3 spidernet.py acceso        crea el acceso directo en el escritorio
    python3 spidernet.py --version

En Windows usa "py" en lugar de "python3".
"""
import sys

if sys.version_info < (3, 9):
    sys.exit("SPIDERNET necesita Python 3.9 o más nuevo: https://www.python.org/downloads/")

from spidernet import VERSION, panel, salud  # noqa: E402


def main():
    args = sys.argv[1:]
    if "--version" in args:
        print(f"SPIDERNET {VERSION}")
    elif "microcortes" in args:
        from spidernet import microcortes
        microcortes.detector_local()
    elif "salud" in args:
        salud.revisar(prueba="--prueba" in args, forzar_nocturna="--nocturna" in args, forzar_semanal="--semanal" in args)
    elif "acceso" in args:
        from instalador import crear_acceso
        print(crear_acceso())
    else:
        panel.iniciar(simulado="--simulado" in args, abrir="--sin-navegador" not in args)


if __name__ == "__main__":
    main()
