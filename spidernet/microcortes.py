"""
Detector de microcortes: cortes de internet de unos segundos que los speedtests no ven pero que tiran
partidas y videollamadas. Cada corte se guarda con hora, duración y DÓNDE fue:

  · Modo ASUS: un script mínimo corre EN EL ROUTER (en RAM) y hace ping a internet cada 2 s. Si falla,
    revisa si el módem del proveedor responde: así sabe si el corte fue de la línea o del módem/cable.
  · Modo universal: un vigilante ligero corre en esta computadora (un intento de conexión cada 2 s, sin
    programas extra). Si falla, revisa si tu router responde: corte del proveedor o de tu WiFi/router.
    Solo mide en tu red de casa y no cuenta como corte cuando la computadora se duerme.

La revisión automática (cada 10 min) recoge los cortes, avisa de los de 30 s o más y si hay 3 en una hora.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import datos, plataforma
from .datos import tr

CORTES = datos.REPORTES / "microcortes.jsonl"
VIVO = datos.REPORTES / "microcortes.vivo"
PENDIENTES = datos.REPORTES / "microcortes_pendientes.log"
ALTO = datos.REPORTES / "microcortes.alto"
SCRIPT = Path(__file__).resolve().parent.parent / "spidernet.py"

SCRIPT_ROUTER = r'''#!/bin/sh
# SPIDERNET · detector de microcortes. Corre en RAM: se borra solo si el router se reinicia.
LOG=/tmp/spidernet_cortes.log
VIVO=/tmp/spidernet_mc.vivo
GW=$(nvram get wan0_gateway)
caido=""; extremo=""
while true; do
  date +%s > $VIVO
  if ping -c1 -W1 1.1.1.1 >/dev/null 2>&1 || ping -c1 -W1 8.8.8.8 >/dev/null 2>&1; then
    if [ -n "$caido" ]; then echo "$caido $(date +%s) $extremo" >> $LOG; caido=""; extremo=""; fi
  else
    if [ -z "$caido" ]; then
      caido=$(date +%s)
      ping -c1 -W1 "$GW" >/dev/null 2>&1 && extremo=vecino_ok || extremo=vecino_falla
    fi
  fi
  sleep 2
done
'''


# ───────────────────────── modo ASUS: en el router ─────────────────────────
def asegurar_router(router):
    """Lanza el detector en el router si no está vivo (por ejemplo, después de un reinicio). True si ya corría."""
    import re
    out = router.run("v=$(cat /tmp/spidernet_mc.vivo 2>/dev/null); echo AHORA $(date +%s) VIVO ${v:-0}; "
                     "ps | grep -c '[s]pidernet_mc.sh'", timeout=20)
    m = re.search(r"AHORA (\d+) VIVO (\d+)\s+(\d+)", out)
    if m and int(m.group(1)) - int(m.group(2)) < 30 and int(m.group(3)) >= 1:
        return True
    router.run("pkill -f spidernet_mc.sh 2>/dev/null; cat > /tmp/spidernet_mc.sh <<'FIN'\n" + SCRIPT_ROUTER + "FIN\n"
               "chmod +x /tmp/spidernet_mc.sh; nohup sh /tmp/spidernet_mc.sh >/dev/null 2>&1 &", timeout=20)
    return False


def detener_router(router):
    try:
        router.run("pkill -f spidernet_mc.sh 2>/dev/null; rm -f /tmp/spidernet_mc.sh /tmp/spidernet_mc.vivo", timeout=15)
    except Exception:
        pass


def recoger_router(router):
    out = router.run("L=/tmp/spidernet_cortes.log; [ -s $L ] && mv $L $L.r && cat $L.r && rm -f $L.r", timeout=20)
    return _guardar(_parsear(out), "router")


# ───────────────────────── modo universal: en esta computadora ─────────────────────────
def _conecta(ip, puerto=443, timeout=1.5):
    try:
        with socket.create_connection((ip, puerto), timeout=timeout):
            return True
    except OSError:
        return False


def detector_local():
    """Bucle del vigilante (lo lanza la revisión automática como proceso aparte: `spidernet microcortes`)."""
    datos.REPORTES.mkdir(parents=True, exist_ok=True)
    ALTO.unlink(missing_ok=True)
    cfg, cfg_ts, en_casa, casa_ts = datos.cargar(), time.time(), False, 0.0
    caido, extremo, ultimo = None, "", time.time()
    while not ALTO.exists():
        ahora = time.time()
        VIVO.write_text(str(int(ahora)))
        if ahora - ultimo > 10:                     # la computadora estuvo dormida: no es un corte
            caido = None
        ultimo = ahora
        if ahora - cfg_ts > 300:
            cfg, cfg_ts = datos.cargar(), ahora
        if ahora - casa_ts > 30:
            en_casa, casa_ts = plataforma.puerta_de_enlace() == cfg.get("router_ip"), ahora
        if not en_casa:                             # laptop fuera de casa o sin red: no se mide
            caido = None
            time.sleep(10)
            continue
        if _conecta("1.1.1.1") or _conecta("8.8.8.8"):
            if caido:
                with PENDIENTES.open("a") as f:
                    f.write(f"{int(caido)} {int(ahora)} {extremo}\n")
                caido = None
        elif caido is None:
            caido = ahora
            extremo = "vecino_ok" if plataforma.latencia_icmp(cfg.get("router_ip") or "", 1000) is not None else "vecino_falla"
        time.sleep(2)
    VIVO.unlink(missing_ok=True)


def comando_detector():
    if plataforma.EMPAQUETADO:
        return [sys.executable, "microcortes"]
    return [plataforma._python_sin_ventana(), str(SCRIPT.resolve()), "microcortes"]


def asegurar_local():
    """Arranca el vigilante si no está vivo. True si ya corría."""
    try:
        if VIVO.exists() and time.time() - int(VIVO.read_text().strip() or 0) < 30:
            return True
    except ValueError:
        pass
    ALTO.unlink(missing_ok=True)
    datos.REPORTES.mkdir(parents=True, exist_ok=True)
    opciones = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "close_fds": True}
    if plataforma.ES_WIN:
        opciones["creationflags"] = 0x00000008 | 0x08000000 | 0x00000200    # DETACHED | NO_WINDOW | NEW_PROCESS_GROUP
    else:
        opciones["start_new_session"] = True
    subprocess.Popen(comando_detector(), **opciones)
    return False


def detener_local():
    """Le pide al vigilante que termine (lo revisa cada 2 s)."""
    if VIVO.exists():
        datos.REPORTES.mkdir(parents=True, exist_ok=True)
        ALTO.write_text("1")


def recoger_local():
    if not PENDIENTES.exists():
        return []
    tmp = PENDIENTES.with_suffix(".leyendo")
    os.replace(PENDIENTES, tmp)
    out = tmp.read_text()
    tmp.unlink(missing_ok=True)
    return _guardar(_parsear(out), "equipo")


# ───────────────────────── común ─────────────────────────
def _parsear(out):
    cortes = []
    for linea in out.splitlines():
        p = linea.split()
        if len(p) >= 2 and p[0].isdigit() and p[1].isdigit():
            ini, fin = int(p[0]), int(p[1])
            cortes.append({"inicio": datetime.fromtimestamp(ini).isoformat(timespec="seconds"),
                           "fin": datetime.fromtimestamp(fin).isoformat(timespec="seconds"),
                           "seg": max(2, fin - ini), "vecino_ok": (p[2] if len(p) > 2 else "") == "vecino_ok", "ts": ini})
    return cortes


def _guardar(cortes, desde):
    if cortes:
        datos.REPORTES.mkdir(parents=True, exist_ok=True)
        with CORTES.open("a", encoding="utf-8") as f:
            for c in cortes:
                f.write(json.dumps({**c, "desde": desde}, ensure_ascii=False) + "\n")
    return [{**c, "desde": desde} for c in cortes]


def cortes(dias=30):
    if not CORTES.exists():
        return []
    desde = time.time() - dias * 86400
    out = []
    for linea in CORTES.read_text(encoding="utf-8").splitlines():
        try:
            c = json.loads(linea)
        except ValueError:
            continue
        if c.get("ts", 0) >= desde:
            out.append(c)
    return out


def resumen():
    def r(dias):
        cs = cortes(dias)
        return {"n": len(cs), "seg": sum(c["seg"] for c in cs), "mayor": max((c["seg"] for c in cs), default=0)}
    ult = cortes(30)
    return {"dia": r(1), "semana": r(7), "mes": r(30), "ultimos": [{**c, "donde": donde(c)} for c in reversed(ult[-15:])]}


def donde(c):
    if c.get("desde") == "router":
        return (tr("línea del proveedor (el módem respondía)", "provider's line (the modem answered)") if c.get("vecino_ok")
                else tr("módem o cable entre módem y router", "modem or modem-router cable"))
    return (tr("proveedor o módem (tu router respondía)", "provider or modem (your router answered)") if c.get("vecino_ok")
            else tr("tu WiFi o tu router", "your Wi-Fi or router"))


def texto_corte(c):
    return tr(f"📉 Corte de internet de {c['seg']} s ({c['inicio'][11:16]}): {donde(c)}.",
              f"📉 Internet outage of {c['seg']} s ({c['inicio'][11:16]}): {donde(c)}.")


def avisos_nuevos(nuevos, estado):
    """Textos a avisar: cortes de 30 s o más, y si hubo 3 o más en la última hora (máximo cada 3 h)."""
    textos = [texto_corte(c) for c in nuevos if c["seg"] >= 30]
    hora = [c for c in cortes(1) if c["ts"] >= time.time() - 3600]
    if len(hora) >= 3 and time.time() - estado.get("mc_aviso_ts", 0) > 3 * 3600:
        textos.append(tr(f"📉 {len(hora)} microcortes de internet en la última hora (en total {sum(c['seg'] for c in hora)} s). "
                         "Si sigue así, repórtalo a tu proveedor: el detalle está en el panel (MICROCORTES).",
                         f"📉 {len(hora)} internet micro-outages in the last hour ({sum(c['seg'] for c in hora)} s in total). "
                         "If it continues, report it to your provider: details are in the panel (MICRO_OUTAGES)."))
        estado["mc_aviso_ts"] = time.time()
    return textos


def linea_semanal():
    s = resumen()["semana"]
    if not s["n"]:
        return tr("• Microcortes: ninguno ✅", "• Micro-outages: none ✅")
    return tr(f"• Microcortes: {s['n']} (en total {s['seg']} s sin internet; el más largo {s['mayor']} s)",
              f"• Micro-outages: {s['n']} ({s['seg']} s without internet in total; longest {s['mayor']} s)")
