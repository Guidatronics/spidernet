"""
Extras del modo ASUS (solo lectura, no cambia nada en el router):

  · Salud del router: temperatura del procesador y de cada radio, carga, memoria y tiempo encendido.
  · Firmware: una vez al día le pide al router que pregunte a ASUS si hay versión nueva (lo mismo que el
    botón «Buscar» de la app).
  · AiProtection (Trend Micro): lee los bloqueos del router (sitios maliciosos, ataques a vulnerabilidades,
    equipos infectados) y le pone nombre a cada equipo.
"""
from __future__ import annotations

import base64
import json
import re
import sqlite3
import time
from collections import Counter
from datetime import datetime

from . import datos
from .datos import tr

HIST_ROUTER = datos.REPORTES / "router_salud.jsonl"
AIP_REMOTO = "/jffs/.sys/AiProtectionMonitor/AiProtectionMonitor.db"
AIP_LOCAL = datos.REPORTES / "aiprotection.db"


# ───────────────────────── salud del router ─────────────────────────
def leer_salud(router):
    out = router.run(r'''
echo "CPU $(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null)"
for i in 0 1 2 3; do f=$(nvram get wl${i}_ifname); [ -n "$f" ] && echo "RADIO $i $(nvram get wl${i}_nband) $(wl -i $f phy_tempsense 2>/dev/null | cut -d' ' -f1)"; done
echo "CARGA $(cut -d' ' -f1-3 /proc/loadavg)"
echo "MEM $(grep MemTotal /proc/meminfo | tr -s ' ' | cut -d' ' -f2) $(grep MemAvailable /proc/meminfo | tr -s ' ' | cut -d' ' -f2)"
echo "UP $(cut -d. -f1 /proc/uptime)"
''', timeout=25)
    d = {"fecha": datetime.now().isoformat(timespec="seconds"), "radios": {}}
    vistos = Counter()
    for linea in out.splitlines():
        p = linea.split()
        if not p:
            continue
        if p[0] == "CPU" and len(p) > 1 and p[1].isdigit():
            v = int(p[1])
            d["cpu_c"] = round(v / 1000, 1) if v > 1000 else v
        elif p[0] == "RADIO" and len(p) > 3 and p[3].isdigit():
            banda = {"2": "2.4 GHz", "1": "5 GHz", "4": "6 GHz"}.get(p[2], f"radio {p[1]}")
            vistos[banda] += 1
            d["radios"][banda if vistos[banda] == 1 else f"{banda}-{vistos[banda]}"] = int(p[3])
        elif p[0] == "CARGA" and len(p) > 1:
            d["carga"] = float(p[1])
        elif p[0] == "MEM" and len(p) > 2 and p[1].isdigit() and p[2].isdigit():
            d["mem_pct"] = round((1 - int(p[2]) / int(p[1])) * 100)
        elif p[0] == "UP" and len(p) > 1 and p[1].isdigit():
            d["uptime_h"] = round(int(p[1]) / 3600, 1)
    datos.agregar_linea(HIST_ROUTER, d)
    return d


def problemas_salud(d):
    """Umbrales conservadores: los routers ASUS trabajan normal entre 45 y 80 °C."""
    p = {}
    if d.get("cpu_c", 0) >= 90:
        p["router_temp"] = tr(f"El procesador del router está a {d['cpu_c']} °C: revisa que tenga ventilación y no esté encerrado.",
                              f"The router's CPU is at {d['cpu_c']} °C: make sure it has airflow and isn't enclosed.")
    for nombre, t in d.get("radios", {}).items():
        if t >= 100:
            p[f"radio_temp_{nombre}"] = tr(f"El radio {nombre} del router está a {t} °C: revisa la ventilación.",
                                           f"The router's {nombre} radio is at {t} °C: check the airflow.")
    if d.get("mem_pct", 0) >= 92:
        p["router_mem"] = tr(f"El router está usando {d['mem_pct']} % de su memoria: un reinicio lo resuelve.",
                             f"The router is using {d['mem_pct']} % of its memory: a reboot fixes it.")
    return p


def historial(horas=48):
    desde = time.time() - horas * 3600
    out = []
    for d in datos.leer_lineas(HIST_ROUTER, 2000):
        try:
            if datetime.fromisoformat(d["fecha"]).timestamp() >= desde:
                out.append(d)
        except (KeyError, ValueError):
            pass
    return out


# ───────────────────────── firmware ─────────────────────────
def revisar_firmware(router, preguntar_a_asus=True):
    if preguntar_a_asus:
        router.run("[ -x /usr/sbin/webs_update.sh ] && /usr/sbin/webs_update.sh >/dev/null 2>&1", timeout=90)
    out = router.run("echo FLAG $(nvram get webs_state_flag); echo NUEVO $(nvram get webs_state_info); "
                     "echo ACTUAL $(nvram get firmver).$(nvram get buildno)_$(nvram get extendno); echo MODELO $(nvram get productid)", timeout=20)
    g = lambda k: (re.search(rf"^{k} (.*)$", out, re.M) or [None, ""])[1].strip()
    nuevo = g("NUEVO")
    m = re.match(r"(\d)(\d)(\d)(\d)_(\d+)_(.+)", nuevo)
    legible = f"{m.group(1)}.{m.group(2)}.{m.group(3)}.{m.group(4)}.{m.group(5)}_{m.group(6)}" if m else nuevo
    return {"hay_nuevo": g("FLAG") in ("1", "2"), "actual": g("ACTUAL"), "disponible": legible,
            "modelo": g("MODELO").replace("_", " "), "fecha": datetime.now().isoformat(timespec="seconds")}


def texto_firmware(fw):
    return tr(f"🆕 Hay firmware nuevo para tu {fw['modelo']}: {fw['disponible']} (tienes {fw['actual']}). "
              "Actualízalo desde la app ASUS (Ajustes → Firmware): también actualiza los nodos AiMesh. "
              "Hazlo en un momento sin uso: la red se reinicia unos minutos.",
              f"🆕 New firmware for your {fw['modelo']}: {fw['disponible']} (you have {fw['actual']}). "
              "Update it from the ASUS app (Settings → Firmware): it updates the AiMesh nodes too. "
              "Do it when nobody is online: the network restarts for a few minutes.")


# ───────────────────────── AiProtection ─────────────────────────
def nombres_equipos(router):
    """MAC → nombre, con lo que sabe el router (nombres puestos en la app, reservas DHCP y nombres DHCP)."""
    out = router.run("echo CUSTOM $(nvram get custom_clientlist); echo STATIC $(nvram get dhcp_staticlist); "
                     "echo LEASES; cat /var/lib/misc/dnsmasq.leases 2>/dev/null", timeout=30)
    nombres = {}
    if "LEASES" in out:
        for linea in out.split("LEASES", 1)[1].splitlines():
            p = linea.split()
            if len(p) >= 4 and p[3] != "*":
                nombres[p[1].upper()] = p[3]
    st = re.search(r"STATIC (.*)", out)
    for mac, _ip, _dns, n in re.findall(r"<([0-9A-Fa-f:]{17})>([\d.]+)>([^>]*)>([^<]*)", st.group(1) if st else ""):
        if n:
            nombres[mac.upper()] = n
    cu = re.search(r"CUSTOM (.*)", out)
    for n, mac in re.findall(r"<([^>]*)>([0-9A-Fa-f:]{17})", cu.group(1) if cu else ""):
        if n:
            nombres[mac.upper()] = n
    return nombres


def descargar_aiprotection(router, mtime_previo=None):
    """Copia la base de eventos solo si cambió. Devuelve su fecha de modificación (None si el router no tiene AiProtection)."""
    mt = router.run(f"[ -f {AIP_REMOTO} ] && date -r {AIP_REMOTO} +%s", timeout=20).strip()
    if not mt:
        return None
    if mt != mtime_previo or not AIP_LOCAL.exists():
        b64 = router.run(f"base64 {AIP_REMOTO} 2>/dev/null || openssl base64 -in {AIP_REMOTO}", timeout=120)
        crudo = base64.b64decode("".join(b64.split()) or b"")
        if crudo[:16] == b"SQLite format 3\x00":
            datos.REPORTES.mkdir(parents=True, exist_ok=True)
            AIP_LOCAL.write_bytes(crudo)
    return mt


def eventos(desde=0):
    if not AIP_LOCAL.exists():
        return []
    try:
        con = sqlite3.connect(f"file:{AIP_LOCAL.as_posix()}?mode=ro", uri=True)
        filas = con.execute("select timestamp, type, mac, dst, cat_id, severity from monitor where timestamp > ? order by timestamp",
                            (int(desde),)).fetchall()
        con.close()
    except sqlite3.Error:
        return []
    return [{"ts": int(t), "tipo": str(ty), "mac": (m or "").upper(), "destino": d or "", "gravedad": s or ""}
            for t, ty, m, d, _c, s in filas]


def resumen_aiprotection(nombres=None, n_ultimos=12):
    nombres = nombres or {}
    todos = eventos()
    ahora = time.time()
    rango = lambda dias: [e for e in todos if e["ts"] >= ahora - dias * 86400]
    cuenta = lambda lista: {t: sum(1 for e in lista if e["tipo"] == t) for t in ("1", "2", "3")}
    nombre = lambda mac: nombres.get(mac) or mac
    mes = rango(30)
    return {"hay_datos": bool(todos), "total": len(todos),
            "desde": datetime.fromtimestamp(todos[0]["ts"]).isoformat(timespec="seconds") if todos else None,
            "dia": cuenta(rango(1)), "semana": cuenta(rango(7)), "mes": cuenta(mes), "siempre": cuenta(todos),
            "equipos_mes": [{"mac": m, "nombre": nombre(m), "eventos": n} for m, n in Counter(e["mac"] for e in mes).most_common(6)],
            "ultimos": [{**e, "fecha": datetime.fromtimestamp(e["ts"]).isoformat(timespec="minutes"), "nombre": nombre(e["mac"])}
                        for e in reversed(todos[-n_ultimos:])],
            "copia": datetime.fromtimestamp(AIP_LOCAL.stat().st_mtime).isoformat(timespec="minutes") if AIP_LOCAL.exists() else None}


def texto_evento(e, nombres):
    quien = nombres.get(e["mac"]) or e["mac"]
    if e["tipo"] == "3":
        return tr(f"☣️ AiProtection bloqueó a {quien}: intentó conectarse a un servidor de equipos infectados ({e['destino']}). "
                  "Actualiza ese equipo y revisa sus apps; si se repite, desconéctalo.",
                  f"☣️ AiProtection blocked {quien}: it tried to reach an infected-device server ({e['destino']}). "
                  "Update that device and check its apps; if it repeats, disconnect it.")
    return tr(f"🛑 AiProtection frenó un ataque a una vulnerabilidad en {quien} ({e['destino']}).",
              f"🛑 AiProtection stopped a vulnerability attack on {quien} ({e['destino']}).")


def linea_semanal():
    if not AIP_LOCAL.exists():
        return None
    sem = resumen_aiprotection()["semana"]
    if not any(sem.values()):
        return tr("• AiProtection: sin amenazas esta semana ✅", "• AiProtection: no threats this week ✅")
    return tr(f"• AiProtection: {sem['2']} sitios maliciosos, {sem['1']} ataques y {sem['3']} equipos infectados bloqueados",
              f"• AiProtection: {sem['2']} malicious sites, {sem['1']} attacks and {sem['3']} infected-device connections blocked")
