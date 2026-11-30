"""
Mapa de cobertura WiFi por cuarto.

Caminas con la laptop por la casa: en cada cuarto escribes su nombre y pulsas «medir aquí». Se guarda la
señal y el ruido del WiFi, la banda, el canal y la velocidad de enlace, el ping a tu router (latencia,
variación y pérdida), una descarga corta de prueba y, en modo ASUS, a qué nodo de la malla quedó conectada
la computadora. Con eso el panel muestra qué cuartos tienen mala cobertura y si conviene mover un nodo.
"""
from __future__ import annotations

import json
import random
import re
from datetime import datetime

from . import datos, plataforma
from .datos import tr

ARCHIVO = datos.CARPETA / "cobertura.json"


def nodo_de(router, mac):
    """Nombre del nodo AiMesh y banda a la que está conectada esa MAC (según el router)."""
    out = router.run("cat /tmp/allwclientlist.json; echo; echo ALIAS; for f in /tmp/??:??:??:??:??:??.json; do "
                     "echo \"$f $(grep -o '\"cfg_alias\":\"[^\"]*\"' $f)\"; done; echo NODOS $(nvram get cfg_device_list)", timeout=30)
    try:
        j = json.loads(out.split("ALIAS")[0].strip() or "{}")
    except ValueError:
        j = {}
    alias = {m.group(1).upper(): m.group(2) for m in re.finditer(r"/tmp/([0-9A-Fa-f:]{17})\.json \"cfg_alias\":\"([^\"]*)\"", out)}
    modelos = {}
    nd = re.search(r"NODOS (.*)", out)
    for parte in (nd.group(1) if nd else "").split("<"):
        p = parte.split(">")
        if len(p) >= 3:
            modelos[p[2].upper()] = (p[0].replace("_", " "), len(p) > 3 and p[3] == "1")
    for nodo, bandas in j.items():
        for banda, clientes in bandas.items():
            if isinstance(clientes, dict) and mac in {k.upper() for k in clientes}:
                modelo, principal = modelos.get(nodo.upper(), ("", False))
                nombre = tr("Router principal", "Main router") if principal else alias.get(nodo.upper()) or modelo or nodo
                return (f"{nombre} ({modelo})" if modelo and nombre != modelo else nombre,
                        {"2G": "2.4 GHz", "5G": "5 GHz", "5G1": "5 GHz-2", "6G": "6 GHz"}.get(banda, banda))
    return None, None


def medir(cuarto, cfg, router=None, simulado=False):
    cuarto = (cuarto or "").strip()[:40]
    if not cuarto:
        raise ValueError(tr("Escribe el nombre del cuarto.", "Type the room's name."))
    if simulado:
        s = random.randint(-80, -44)
        m = {"senal": s, "ruido": -92, "banda": "5 GHz", "canal": 44, "tasa": max(40, 1200 + (s + 45) * 30),
             "nodo": random.choice(["RT-AX88U PRO", "RT-AX58U"]), "ping_ms": round(3 + (-s - 44) / 4, 1),
             "jitter_ms": round(1 + (-s - 44) / 9, 1), "perdida": 0.0, "descarga_mbps": max(15.0, 620.0 + (s + 44) * 17)}
    else:
        w = plataforma.info_wifi()
        if not w.get("senal"):
            raise RuntimeError(tr("Esta computadora no está conectada por WiFi (o el WiFi está apagado).",
                                  "This computer isn't on Wi-Fi (or Wi-Fi is off)."))
        nodo, banda = (None, None)
        if router is not None:
            try:
                nodo, banda = nodo_de(router, plataforma.mac_wifi())
            except Exception:
                pass
        p = plataforma.latencia_router(cfg["router_ip"], n=15)
        m = {"senal": w.get("senal"), "ruido": w.get("ruido"), "banda": banda or w.get("banda"), "canal": w.get("canal"),
             "tasa": w.get("tasa"), "nodo": nodo or (w.get("bssid") or ""), "ping_ms": p.get("prom"), "jitter_ms": p.get("jitter"),
             "perdida": p.get("perdida"), "descarga_mbps": plataforma.descarga_rapida()}
    m["fecha"] = datetime.now().isoformat(timespec="minutes")
    m["calidad"] = calificar(m)
    d = leer()
    d[cuarto] = m
    datos.CARPETA.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return {"cuarto": cuarto, **m}


def calificar(m):
    s, j, p = m.get("senal") or -100, m.get("jitter_ms") or 0, m.get("perdida") or 0
    if s >= -60 and j < 15 and p == 0:
        return "excelente"
    if s >= -67 and p < 2:
        return "buena"
    if s >= -74 and p < 5:
        return "regular"
    return "mala"


def leer():
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8")) if ARCHIVO.exists() else {}
    except ValueError:
        return {}


def borrar(cuarto):
    d = leer()
    d.pop(cuarto, None)
    datos.CARPETA.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return d


def _cal(c):
    return {"excelente": tr("excelente", "excellent"), "buena": tr("buena", "good"),
            "regular": tr("regular", "fair"), "mala": tr("mala", "poor")}.get(c, c)


def consejos(d=None):
    d = d if d is not None else leer()
    out = []
    malos = [c for c, m in d.items() if m["calidad"] in ("mala", "regular")]
    for c in malos:
        m = d[c]
        via = f" ({m['nodo']})" if m.get("nodo") else ""
        txt = tr(f"{c}: señal {m['senal']} dBm ({_cal(m['calidad'])}){via}.", f"{c}: signal {m['senal']} dBm ({_cal(m['calidad'])}){via}.")
        if m["senal"] < -72:
            txt += tr(" Acerca el router o un nodo mesh/repetidor a este cuarto, a medio camino y sin muros gruesos en medio.",
                      " Move the router or a mesh node/extender closer to this room, halfway and without thick walls in between.")
        elif (m.get("jitter_ms") or 0) >= 15:
            txt += tr(" La señal llega, pero la latencia brinca: puede haber interferencia (microondas, teléfono inalámbrico) o el router está saturado.",
                      " The signal arrives but latency jumps: there may be interference (microwave, cordless phone) or the router is overloaded.")
        else:
            txt += tr(" Señal justa: si aquí juegas o haces videollamadas, acerca un nodo/repetidor o usa cable.",
                      " Borderline signal: if you game or video-call here, move a node/extender closer or use a cable.")
        out.append(txt)
    por_nodo = {}
    for c, m in d.items():
        if m.get("nodo"):
            por_nodo.setdefault(m["nodo"], []).append(m["senal"])
    for nodo, senales in por_nodo.items():
        if len(senales) >= 3 and max(senales) < -65:
            out.append(tr(f"{nodo} da señal floja en todos los cuartos que atiende: revisa que no esté encerrado o detrás de la TV.",
                          f"{nodo} gives weak signal in every room it serves: check it isn't enclosed or behind the TV."))
    if d and not malos:
        out.append(tr("Cobertura sana en todos los cuartos medidos ✅", "Healthy coverage in every room measured ✅"))
    return out
