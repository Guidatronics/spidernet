"""
¿Hay una versión nueva de SPIDERNET? Pregunta a GitHub por el último release (como mucho cada 6 horas)
y el panel muestra un aviso con el enlace de descarga. No descarga ni instala nada por su cuenta.
Se puede apagar en Configuración (buscar_actualizaciones).
"""
from __future__ import annotations

import json
import re
import time

from . import datos, plataforma

REPO = "Guidatronics/spidernet"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
_cache = {"ts": 0.0, "dato": None}


def version_tupla(v):
    return tuple(int(x) for x in re.findall(r"\d+", v or "")[:3]) or (0,)


def es_nueva(remota, local=datos.VERSION):
    return version_tupla(remota) > version_tupla(local)


def ultima_version(forzar=False):
    """{"version", "url", "fecha", "notas"} del último release, o None si no se pudo saber (sin internet, repo privado…)."""
    if not forzar and time.time() - _cache["ts"] < 6 * 3600:
        return _cache["dato"]
    dato = None
    curl = plataforma.curl_bin()
    if curl:
        _, out, _ = plataforma.run([curl, "-s", "-m", "8", "-H", "Accept: application/vnd.github+json",
                                    "-H", f"User-Agent: SPIDERNET/{datos.VERSION}", API], timeout=15)
        try:
            j = json.loads(out)
            if j.get("tag_name"):
                dato = {"version": j["tag_name"].lstrip("v"), "url": j.get("html_url", f"https://github.com/{REPO}/releases/latest"),
                        "fecha": (j.get("published_at") or "")[:10], "notas": (j.get("body") or "")[:600]}
        except ValueError:
            dato = None
    _cache.update(ts=time.time(), dato=dato)
    return dato


def revisar(cfg, forzar=False):
    if not cfg.get("buscar_actualizaciones", True):
        return {"activo": False, "actual": datos.VERSION}
    u = ultima_version(forzar)
    return {"activo": True, "actual": datos.VERSION, "consultado": u is not None,
            "nueva": bool(u and es_nueva(u["version"])), **({"version": u["version"], "url": u["url"], "fecha": u["fecha"]} if u else {})}
