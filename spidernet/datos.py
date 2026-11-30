"""
Datos de cada usuario: SIEMPRE fuera de la carpeta del programa, en ~/.spidernet
(config, respaldos del router, reportes). Así nunca se suben a GitHub por accidente.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from . import plataforma

VERSION = "1.2.1"
CARPETA = Path.home() / ".spidernet"
CONFIG = CARPETA / "config.json"
RESPALDOS = CARPETA / "respaldos"
REPORTES = CARPETA / "reportes"
MONITOR = CARPETA / "monitor"
KNOWN_HOSTS = CARPETA / "known_hosts"
LLAVE = Path.home() / ".ssh" / "spidernet_router"

POR_DEFECTO = {
    "modo": "",                      # "asus" (completo, por SSH) o "universal" (cualquier router, sin tocarlo)
    "marca": "",                     # marca detectada del router (modo universal)
    "router_ip": "",                 # se detecta solo (puerta de enlace)
    "ssh_user": "",                  # usuario administrador del router
    "ssh_port": 22,
    "ssh_key": str(LLAVE),
    "plan_bajada_mbps": 0,           # lo contratado con tu proveedor
    "plan_subida_mbps": 0,
    "telegram_token": "",            # opcional: avisos al celular
    "telegram_chat": "",
    "avisos_escritorio": True,
    "wan_ip_esperada": "",           # opcional: si tienes DMZ en el módem, la IP del router que debe mantenerse
    "enlace_mesh": {},               # se aprende al conectar: banda y canal del enlace entre nodos AiMesh
    "ignorar": [],                   # MACs que desconectas a propósito (no avisar)
    "avisar_nuevos": False,          # modo universal: avisar cuando se conecte un equipo nunca visto
    "idioma": "es",                  # es | en (panel, consejos y avisos)
    "ping_hosts": "",                # pestaña ping múltiple
    "ping_intervalo": 5,
    "ping_timeout_ms": 1000,
    "buscar_actualizaciones": True,  # preguntar a GitHub si hay versión nueva (solo avisa, no instala)
}
IDIOMA = "es"


def tr(es, en):
    """Texto en el idioma elegido en el panel (se actualiza cada vez que se lee la configuración)."""
    return en if IDIOMA == "en" else es


def ahora():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def cargar():
    cfg = dict(POR_DEFECTO)
    if CONFIG.exists():
        try:
            cfg.update(json.loads(CONFIG.read_text(encoding="utf-8")))
        except ValueError:
            pass
    if not cfg["router_ip"]:
        cfg["router_ip"] = plataforma.puerta_de_enlace() or "192.168.50.1"
    global IDIOMA
    IDIOMA = "en" if cfg.get("idioma") == "en" else "es"
    return cfg


def guardar(cfg):
    CARPETA.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def configurado(cfg):
    """Llave SSH lista para entrar al router ASUS."""
    return bool(cfg.get("ssh_user")) and Path(cfg["ssh_key"]).exists()


def modo(cfg):
    """'asus', 'universal' o '' (aún no elegido). Configuraciones viejas con SSH cuentan como asus."""
    return cfg.get("modo") or ("asus" if configurado(cfg) else "")


def listo(cfg):
    return modo(cfg) == "universal" or (modo(cfg) == "asus" and configurado(cfg))


def agregar_linea(ruta: Path, dato: dict):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(dato, ensure_ascii=False) + "\n")


def leer_lineas(ruta: Path, n=None):
    if not ruta.exists():
        return []
    filas = []
    for l in ruta.read_text(encoding="utf-8").splitlines():
        try:
            filas.append(json.loads(l))
        except ValueError:
            pass
    return filas[-n:] if n else filas
