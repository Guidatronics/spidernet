"""
Revisión automática de la red (cada 10 min, con launchd en macOS o el Programador de tareas en Windows).

Revisa internet, el enlace entre nodos AiMesh, que los nodos respondan, la IP del router (si usas
DMZ) y que sigan conectados los equipos con IP fija (cámaras, enchufes…). Avisa una vez por
problema y cuando se resuelve (Telegram y/o notificación del sistema). Cada noche mide la
velocidad real desde el router y los lunes manda un reporte semanal.
"""
from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime

from . import datos, plataforma
from .router import Router, ancho, nodos_mesh, speedtest_router, VELOCIDAD

ESTADO = datos.REPORTES / "salud_estado.json"
SALUD = datos.REPORTES / "salud.json"
INCIDENTES = datos.REPORTES / "incidentes.jsonl"


def avisar(cfg, texto, prueba=False):
    if prueba:
        print("AVISO →", texto)
        return
    if cfg.get("telegram_token") and cfg.get("telegram_chat"):
        plataforma.telegram(cfg["telegram_token"], "sendMessage", chat_id=cfg["telegram_chat"], text="🕸️ SPIDERNET\n" + texto)
    if cfg.get("avisos_escritorio", True):
        plataforma.notificar_escritorio("SPIDERNET", texto)


def leer_router(r):
    script = r'''
echo "UPTIME $(cut -d. -f1 /proc/uptime)"
echo "WANIP $(nvram get wan0_ipaddr)"
echo "WANSTATE $(nvram get wan0_state_t)"
ping -c2 -W2 1.1.1.1 >/dev/null 2>&1 || ping -c2 -W2 8.8.8.8 >/dev/null 2>&1 && echo "NET ok" || echo "NET falla"
echo "STATIC $(nvram get dhcp_staticlist)"
echo "NODOS $(nvram get cfg_device_list)"
for ip in $(nvram get cfg_device_list | tr '<' '\n' | cut -d'>' -f2 | grep -v '^$'); do
  ping -c2 -W2 $ip >/dev/null 2>&1 && echo "NODO $ip ok" || echo "NODO $ip falla"
done
for ip in $(nvram get dhcp_staticlist | tr '<' '\n' | cut -d'>' -f2 | grep -v '^$'); do
  ping -c2 -W1 $ip >/dev/null 2>&1 && echo "VIVO $ip"
done
for i in 0 1 2 3; do f=$(nvram get wl${i}_ifname); [ -n "$f" ] && echo "CS $i $(wl -i $f chanspec 2>/dev/null)"; done
echo "CLIENTES"; cat /tmp/allwclientlist.json 2>/dev/null; echo
'''
    out = r.run(script, timeout=90)
    d = {"nodos_ok": {}, "clientes": set(), "vivos": set(), "cs": {}}
    for linea in out.splitlines():
        p = linea.split(" ", 1)
        k, v = p[0], (p[1] if len(p) > 1 else "")
        if k == "UPTIME":
            d["uptime"] = int(v or 0)
        elif k in ("WANIP", "WANSTATE", "NET", "STATIC", "NODOS"):
            d[k.lower()] = v.strip()
        elif k == "NODO":
            ip, st = v.split()
            d["nodos_ok"][ip] = st == "ok"
        elif k == "VIVO":
            d["vivos"].add(v.strip())
        elif k == "CS":
            i, _, cs = v.partition(" ")
            d["cs"][int(i)] = cs.strip()
        elif linea.startswith("{"):
            try:
                d["clientes"].update(m.upper() for m in re.findall(r'"([0-9A-Fa-f:]{17})"', linea))
            except ValueError:
                pass
    d["nombres_nodo"] = {n["ip"]: n["nombre"] for n in nodos_mesh({"cfg_device_list": d.get("nodos", "")}).values()}
    d["reservas"] = [(m.upper(), ip, n or ip) for m, ip, _, n in
                     re.findall(r"<([0-9A-Fa-f:]{17})>([\d.]+)>([^>]*)>([^<]*)", d.get("static", ""))]
    return d


def registrar_incidente(texto, prueba):
    if not prueba:
        datos.agregar_linea(INCIDENTES, {"fecha": datetime.now().isoformat(timespec="seconds"), "texto": texto})


def reporte_semanal(cfg):
    desde = time.time() - 7 * 86400
    ts = lambda x: datetime.fromisoformat(x["fecha"]).timestamp()
    vel = [v for v in datos.leer_lineas(VELOCIDAD) if ts(v) >= desde]
    inc = [i for i in datos.leer_lineas(INCIDENTES) if ts(i) >= desde]
    pb, ps = cfg.get("plan_bajada_mbps") or 0, cfg.get("plan_subida_mbps") or 0
    pct = lambda v, plan: f" ({v / plan * 100:.0f}% del plan)" if plan else ""
    lineas = [f"📊 Reporte semanal ({datetime.fromtimestamp(desde):%d/%m} – {datetime.now():%d/%m})"]
    if vel:
        b = [v["bajada_mbps"] for v in vel]; s = [v["subida_mbps"] for v in vel]; p = [v["ping_ms"] for v in vel]
        mb, ms = sum(b) / len(b), sum(s) / len(s)
        lineas += [f"• Velocidad real (router, {len(vel)} mediciones):",
                   f"   ↓ promedio {mb:.0f} Mbps{pct(mb, pb)} · mínima {min(b):.0f}",
                   f"   ↑ promedio {ms:.0f} Mbps{pct(ms, ps)} · mínima {min(s):.0f}",
                   f"   ping promedio {sum(p) / len(p):.1f} ms · peor {max(p):.1f} ms"]
        if pb and min(b) < pb * 0.5:
            lineas.append("   ⚠️ Hubo noches con menos de la mitad de tu plan: si se repite, repórtalo a tu proveedor.")
    else:
        lineas.append("• Sin mediciones de velocidad esta semana.")
    if inc:
        lineas.append(f"• Incidentes: {len(inc)}")
        lineas += [f"   – {datetime.fromisoformat(i['fecha']):%d/%m %H:%M}: {i['texto'][:90]}" for i in inc[-5:]]
    else:
        lineas.append("• Incidentes: ninguno ✅")
    return "\n".join(lineas)


def revisar(prueba=False, forzar_nocturna=False, forzar_semanal=False):
    cfg = datos.cargar()
    if not datos.configurado(cfg):
        print("SPIDERNET aún no está configurado: abre el panel y sigue el asistente.")
        return {}
    estado = json.loads(ESTADO.read_text(encoding="utf-8")) if ESTADO.exists() else {}
    abiertos, faltas = estado.get("abiertos", {}), estado.get("faltas", {})
    ignorar = {m.upper() for m in cfg.get("ignorar", [])}
    problemas, arreglos = {}, []
    en_casa = plataforma.puerta_de_enlace() == cfg["router_ip"]
    r = Router(cfg)
    try:
        d = leer_router(r)
    except ConnectionError as e:
        d = None
        if en_casa:
            problemas["router"] = f"El router no responde por SSH ({e})."

    if d:
        up = d.get("uptime", 0)
        if up < 600:                      # recién reiniciado: esperar a que la malla se acomode
            estado.update({"reinicio_pendiente": True, "ultimo_uptime": up})
            datos.REPORTES.mkdir(parents=True, exist_ok=True)
            ESTADO.write_text(json.dumps(estado, indent=1, ensure_ascii=False), encoding="utf-8")
            return {}
        if up < estado.get("ultimo_uptime", 0):
            estado["reinicio_pendiente"] = True
        estado["ultimo_uptime"] = up
        if d.get("net") != "ok":
            problemas["internet"] = "El router no tiene salida a internet."
        if d.get("wanstate") not in ("2", ""):
            problemas["wan"] = "La conexión del router con el módem/proveedor está caída."
        esperada = cfg.get("wan_ip_esperada")
        if esperada and d.get("wanip") and d["wanip"] != esperada:
            problemas["dmz"] = (f"El módem le cambió la IP al router: ahora es {d['wanip']} y el DMZ apunta a {esperada}. "
                                "Actualiza el DMZ del módem (o la IP esperada en SPIDERNET).")
        enlace = cfg.get("enlace_mesh") or {}
        if enlace.get("banda") is not None and enlace.get("ancho"):
            actual = d["cs"].get(int(enlace["banda"]), "")
            if actual and ancho(actual) < enlace["ancho"]:
                problemas["enlace"] = (f"El enlace entre nodos ({enlace.get('nombre')}) bajó a {actual.split()[0]} "
                                       f"(era {enlace.get('chanspec')}): los nodos van más lentos. Reiniciar el WiFi suele arreglarlo.")
        for ip, ok in d["nodos_ok"].items():
            if not ok:
                problemas[f"nodo-{ip}"] = f"El nodo {d['nombres_nodo'].get(ip, ip)} ({ip}) no responde."
        for mac, ip, nombre in d["reservas"]:
            if mac in ignorar:
                continue
            if mac in d["clientes"] or ip in d["vivos"]:
                faltas.pop(mac, None)
            else:
                faltas[mac] = faltas.get(mac, 0) + 1
                if faltas[mac] >= 2:
                    problemas[f"equipo-{mac}"] = f"{nombre} ({ip}) no está conectado."

    ahora = datetime.now()
    if d and d.get("net") == "ok" and (ahora.hour == 3 or forzar_nocturna) and estado.get("nocturna") != ahora.date().isoformat():
        try:
            v = speedtest_router(r, "prueba" if prueba else "nocturna")
            estado["nocturna"] = ahora.date().isoformat()
            plan = cfg.get("plan_bajada_mbps") or 0
            if plan and v["bajada_mbps"] < plan * 0.5:
                problemas["velocidad"] = (f"La medición nocturna dio {v['bajada_mbps']:.0f}/{v['subida_mbps']:.0f} Mbps "
                                          f"(tu plan es {plan:.0f}). Si se repite, repórtalo a tu proveedor.")
        except Exception as e:
            print("medición nocturna:", e)

    for k, txt in problemas.items():
        if k not in abiertos:
            avisar(cfg, "⚠️ " + txt, prueba)
            registrar_incidente(txt, prueba)
    for k, txt in abiertos.items():
        if k not in problemas:
            avisar(cfg, "✅ Resuelto: " + txt, prueba)
    for txt in arreglos:
        avisar(cfg, "🔧 " + txt, prueba)

    if d and estado.pop("reinicio_pendiente", False):
        conectados = sum(1 for m, i, _ in d["reservas"] if m in d["clientes"] or i in d["vivos"])
        avisar(cfg, "\n".join([f"Reporte después del reinicio del router ({ahora:%d/%m %H:%M}):",
                               f"• Internet: {'OK' if d.get('net') == 'ok' else 'FALLA'}",
                               f"• Nodos: {sum(d['nodos_ok'].values())}/{len(d['nodos_ok'])} responden",
                               f"• Equipos con IP fija conectados: {conectados}/{len(d['reservas'])}",
                               f"• Equipos en la red: {len(d['clientes'])}",
                               ("Problemas: " + "; ".join(problemas.values())) if problemas else "Todo en orden ✅"]), prueba)

    semana = f"{ahora.isocalendar()[0]}-S{ahora.isocalendar()[1]}"
    if (ahora.weekday() == 0 and ahora.hour >= 8 or forzar_semanal) and estado.get("semanal") != semana:
        avisar(cfg, reporte_semanal(cfg), prueba)
        if not prueba:
            estado["semanal"] = semana

    estado.update({"abiertos": problemas, "faltas": faltas})
    if prueba:
        estado.pop("nocturna", None) if forzar_nocturna else None
    datos.REPORTES.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(estado, indent=1, ensure_ascii=False), encoding="utf-8")
    resumen = {"fecha": ahora.isoformat(timespec="seconds"), "problemas": list(problemas.values()),
               "arreglos": arreglos, "en_casa": en_casa}
    if d:
        resumen.update({"wan_ip": d.get("wanip"), "internet": d.get("net"),
                        "enlace": d["cs"].get(int((cfg.get("enlace_mesh") or {}).get("banda", -1)), "") if cfg.get("enlace_mesh") else "",
                        "nodos": f"{sum(d['nodos_ok'].values())}/{len(d['nodos_ok'])}",
                        "reservas": f"{sum(1 for m, i, _ in d['reservas'] if m in d['clientes'] or i in d['vivos'] or m in ignorar)}/{len(d['reservas'])}",
                        "equipos": len(d["clientes"]), "uptime_h": round(d.get("uptime", 0) / 3600, 1)})
    SALUD.write_text(json.dumps(resumen, indent=1, ensure_ascii=False), encoding="utf-8")
    return resumen


if __name__ == "__main__":
    print(json.dumps(revisar("--prueba" in sys.argv, "--nocturna" in sys.argv, "--semanal" in sys.argv),
                     indent=1, ensure_ascii=False))
