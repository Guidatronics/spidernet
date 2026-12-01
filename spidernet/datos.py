"""
Datos de cada usuario: SIEMPRE fuera de la carpeta del programa, en ~/.spidernet
(config, respaldos del router, reportes). Así nunca se suben a GitHub por accidente.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path

from . import plataforma

VERSION = "1.4.0"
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
SECRETOS = ("telegram_token",)           # se guardan cifrados (Llavero de macOS / DPAPI de Windows)
_cache_secretos = {}
# claves del router que nunca se copian a los respaldos (contraseñas del WiFi, del router, VPN, DDNS…)
NVRAM_SECRETA = re.compile(r"(pass|psk|secret|token|crypt|priv|_key\d*$|^key\d*$|_pin$|cert|crt$|_ca$|_tls)", re.I)


def tr(es, en):
    """Texto en el idioma elegido en el panel (se actualiza cada vez que se lee la configuración)."""
    return en if IDIOMA == "en" else es


def ahora():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def cargar():
    cfg = dict(POR_DEFECTO)
    if CONFIG.exists():
        privada()                                          # carpetas creadas por versiones anteriores
        try:
            cfg.update(json.loads(CONFIG.read_text(encoding="utf-8")))
        except ValueError:
            pass
    migrar = False
    for k in SECRETOS:
        sellado = cfg.get(k) or ""
        if sellado and not plataforma.esta_sellado(sellado):
            migrar = True                                  # versión anterior: estaba en texto plano
        elif sellado:
            if sellado not in _cache_secretos:
                abierto = plataforma.abrir_secreto(sellado, _cuenta(k))
                if not abierto:
                    continue                               # llavero no disponible ahora: se conserva tal cual
                _cache_secretos[sellado] = abierto
            cfg[k] = _cache_secretos[sellado]
    if migrar:
        guardar(cfg)
    if not cfg["router_ip"]:
        cfg["router_ip"] = plataforma.puerta_de_enlace() or "192.168.50.1"
    global IDIOMA
    IDIOMA = "en" if cfg.get("idioma") == "en" else "es"
    return cfg


def _cuenta(k):
    return f"{k}@{CARPETA}"


def privada():
    """Carpeta de datos solo para tu usuario (en Windows ya lo es por estar en tu perfil)."""
    CARPETA.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        os.chmod(CARPETA, 0o700)


def escribir_privado(ruta: Path, texto: str):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    if os.name != "nt":
        os.chmod(ruta, 0o600)


def guardar(cfg):
    privada()
    disco = dict(cfg)
    for k in SECRETOS:
        valor = cfg.get(k) or ""
        if plataforma.esta_sellado(valor):                 # no se pudo abrir al cargar: no tocarlo
            disco[k] = valor
            continue
        sellado = next((s for s, v in _cache_secretos.items() if v == valor and valor), None)
        if sellado is None:
            sellado = plataforma.sellar_secreto(_cuenta(k), valor)
            if plataforma.esta_sellado(sellado):
                _cache_secretos.clear()
                _cache_secretos[sellado] = valor
        disco[k] = sellado
    escribir_privado(CONFIG, json.dumps(disco, indent=2, ensure_ascii=False))


def sin_secretos(nv: dict) -> dict:
    """Copia del nvram del router sin contraseñas ni llaves, para guardarla como respaldo."""
    return {k: ("«oculto»" if NVRAM_SECRETA.search(k) and v else v) for k, v in nv.items()}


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
