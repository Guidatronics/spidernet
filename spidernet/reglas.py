"""
Diagnóstico desde la computadora y motor de recomendaciones para el router.
Cada recomendación explica el porqué y el riesgo; nada se aplica sin confirmación,
siempre se guarda un respaldo y todo se puede deshacer.
"""
from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from . import datos, plataforma
from .datos import tr
from .router import banda_nombre, bandas, script_vigilante

DNS_PUBLICOS = {"Cloudflare": ["1.1.1.1", "1.0.0.1"], "Google": ["8.8.8.8", "8.8.4.4"],
                "Quad9": ["9.9.9.9", "149.112.112.112"], "OpenDNS": ["208.67.222.222", "208.67.220.220"]}
DOMINIOS = ["google.com", "youtube.com", "netflix.com", "whatsapp.net", "facebook.com",
            "amazon.com", "tiktok.com", "microsoft.com"]


# ───────────────────────── diagnóstico de esta computadora ─────────────────────────
def benchmark_dns(extra=None):
    candidatos = dict(DNS_PUBLICOS)
    candidatos.update(extra or {})
    res = {}
    for nombre, ips in candidatos.items():
        tiempos, fallos = [], 0
        for _ in range(2):
            for dom in DOMINIOS:
                t = plataforma.consulta_dns(ips[0], dom)
                if t is None:
                    fallos += 1
                else:
                    tiempos.append(t)
        res[nombre] = {"ips": ips, "mediana_ms": statistics.median(tiempos) if tiempos else None, "fallos": fallos}
    return res


def dns_por_router(ip):
    """Modo universal: el router reenvía el DNS al del proveedor, así que preguntarle a él sirve de comparación."""
    return {"Proveedor": [ip, ip]} if ip else {}


def diagnostico(cfg, dns_extra=None, progreso=print):
    d = {"fecha": datos.ahora(), "sistema": "Windows" if plataforma.ES_WIN else "macOS" if plataforma.ES_MAC else "otro"}
    progreso("Revisando el WiFi de este equipo…")
    d["wifi"] = plataforma.info_wifi()
    progreso("Midiendo latencia al router y a internet…")
    d["ping_router"] = plataforma.latencia_router(cfg["router_ip"])
    d["ping_internet"] = plataforma.latencia("1.1.1.1", 443)
    progreso("Midiendo velocidad y latencia bajo carga (≈30 s)…")
    d["calidad"] = plataforma.prueba_velocidad(cfg.get("router_ip"))
    progreso("Comparando servidores DNS…")
    d["dns"] = benchmark_dns(dns_extra)
    d["dispositivos_vistos"] = plataforma.contar_dispositivos()
    progreso("Revisando la ruta a internet (CGNAT)…")
    try:
        ruta = plataforma.ruta_internet()
        d["ruta"] = {"saltos": ruta, "cgnat": plataforma.es_cgnat(ruta, cfg.get("router_ip"))}
    except Exception:
        d["ruta"] = {"saltos": [], "cgnat": None}
    datos.REPORTES.mkdir(parents=True, exist_ok=True)
    (datos.REPORTES / f"diagnostico_{d['fecha']}.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    return d


def ultimo_diagnostico():
    archivos = sorted(datos.REPORTES.glob("diagnostico_*.json")) if datos.REPORTES.exists() else []
    return json.loads(archivos[-1].read_text(encoding="utf-8")) if archivos else None


def historial_diagnosticos(n=12):
    salida = []
    for a in (sorted(datos.REPORTES.glob("diagnostico_*.json"))[-n:] if datos.REPORTES.exists() else []):
        try:
            d = json.loads(a.read_text(encoding="utf-8"))
        except ValueError:
            continue
        q, w = d.get("calidad") or {}, d.get("wifi") or {}
        salida.append({"fecha": d.get("fecha"), "bajada": q.get("bajada_mbps"), "subida": q.get("subida_mbps"),
                       "bufferbloat": q.get("bufferbloat_ms"), "lag_wifi": q.get("gw_lag_ms"), "internet_ms": (d.get("ping_internet") or {}).get("prom"),
                       "banda": w.get("banda"), "senal": w.get("senal"), "metodo": q.get("metodo")})
    return salida


# ───────────────────────── recomendaciones ─────────────────────────
@dataclass
class Rec:
    titulo: str
    porque: str
    cambios: dict
    accion: str          # wireless | wan | dhcp | tiempo | reboot
    riesgo: str = "bajo"
    actuales: dict = field(default_factory=dict)


def ip_privada(ip):
    return bool(re.match(r"(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.)", ip or ""))


def recomendar(nv, diag, cfg, escaneo=None, clientes=None):
    recs, notas = [], []
    clientes = clientes or []

    def rec(titulo, porque, cambios, accion, riesgo="bajo"):
        cambios = {k: v for k, v in cambios.items() if k in nv and nv[k] != v}
        if cambios:
            recs.append(Rec(titulo, porque, cambios, accion, riesgo, {k: nv[k] for k in cambios}))

    en_24 = sum(1 for c in clientes if c["banda"].startswith("2.4") and not c["es_nodo"])
    enlace = (cfg.get("enlace_mesh") or {}).get("banda")
    for i in bandas(nv):
        b, tipo = banda_nombre(nv, i), nv.get(f"wl{i}_nband")
        if i == enlace or nv.get(f"wl{i}_closed") == "1":
            continue                                     # el enlace entre nodos no se toca
        if tipo == "2":
            rec(tr(f"{b}: ancho de canal a 20 MHz", f"{b}: channel width to 20 MHz"),
                tr("En 2.4 GHz solo caben 3 canales sin encimarse; a 40 MHz chocas con casi todos los vecinos. "
                   f"20 MHz da conexiones más estables{f' a tus {en_24} equipos en esta banda' if en_24 else ''}.",
                   "Only 3 channels fit on 2.4 GHz without overlapping; at 40 MHz you clash with almost every neighbour. "
                   f"20 MHz gives steadier connections{f' to your {en_24} devices on this band' if en_24 else ''}."),
                {f"wl{i}_bw": "1"}, "wireless")
            rec(tr(f"{b}: beamforming universal", f"{b}: universal beamforming"),
                tr("Enfoca la señal hacia equipos antiguos (802.11n).", "Focuses the signal towards older devices (802.11n)."),
                {f"wl{i}_itxbf": "1"}, "wireless")
            if escaneo:
                rec(tr(f"{b}: canal fijo {escaneo['mejor']}", f"{b}: fixed channel {escaneo['mejor']}"),
                    tr(f"El escaneo de vecinos da menos interferencia en el canal {escaneo['mejor']} "
                       f"(puntajes 1/6/11: {escaneo['puntaje']}). Fijarlo evita que el router cambie de canal solo "
                       "y obligue a reconectarse a cámaras y enchufes.",
                       f"The neighbour scan shows the least interference on channel {escaneo['mejor']} "
                       f"(scores 1/6/11: {escaneo['puntaje']}). Fixing it stops the router from changing channel by itself "
                       "and forcing cameras and plugs to reconnect."),
                    {f"wl{i}_chanspec": str(escaneo["mejor"])}, "wireless")
            rssi = nv.get(f"wl{i}_user_rssi", "0")
            debiles = [c for c in clientes if c["banda"].startswith("2.4") and not c["es_nodo"]
                       and c["rssi"] is not None and re.fullmatch(r"-\d+", rssi) and c["rssi"] < int(rssi)]
            if re.fullmatch(r"-\d+", rssi) and int(rssi) > -75 and debiles:
                rec(tr(f"{b}: asistente de roaming a -80 dBm", f"{b}: roaming assistant at -80 dBm"),
                    tr(f"Está en {rssi} dBm y {len(debiles)} equipo(s) están por debajo. El router los expulsa para que "
                       "busquen otro nodo; si no hay uno mejor, se reconectan al mismo: microcortes en cámaras e IoT.",
                       f"It's at {rssi} dBm and {len(debiles)} device(s) are below it. The router kicks them so they "
                       "look for another node; if there's no better one they rejoin the same: micro-dropouts on cameras and IoT."),
                    {f"wl{i}_user_rssi": "-80"}, "wireless", "medio")
        else:
            if nv.get(f"wl{i}_bw") in ("1", "2"):
                rec(tr(f"{b}: ancho de canal automático", f"{b}: automatic channel width"),
                    tr("Está limitado a 20/40 MHz y desperdicia velocidad.", "It's capped at 20/40 MHz and wastes speed."),
                    {f"wl{i}_bw": "0"}, "wireless")
            rec(tr(f"{b}: habilitar 160 MHz", f"{b}: enable 160 MHz"),
                tr("Duplica la velocidad máxima de equipos WiFi 6. Usa canales DFS: si hay un radar cerca, el router "
                   "puede cambiar de canal unos segundos.",
                   "Doubles the top speed of Wi-Fi 6 devices. It uses DFS channels: if there's a radar nearby the router "
                   "may switch channel for a few seconds."), {f"wl{i}_bw_160": "1"}, "wireless", "medio")
            rec(tr(f"{b}: beamforming", f"{b}: beamforming"), tr("Enfoca la señal hacia cada equipo.", "Focuses the signal towards each device."),
                {f"wl{i}_txbf": "1", f"wl{i}_itxbf": "1"}, "wireless")
            if nv.get(f"wl{i}_user_rssi", "0") == "0":
                rec(tr(f"{b}: asistente de roaming a -72 dBm", f"{b}: roaming assistant at -72 dBm"),
                    tr("Empuja a los equipos con mala señal al nodo más cercano en vez de quedarse pegados a uno lejano.",
                       "Nudges devices with poor signal to the nearest node instead of sticking to a far one."),
                    {f"wl{i}_user_rssi": "-72"}, "wireless", "medio")
            if tipo == "1" and nv.get(f"wl{i}_auth_mode_x") == "psk2":
                rec(tr(f"{b}: seguridad WPA2/WPA3 (modo mixto)", f"{b}: WPA2/WPA3 security (mixed mode)"),
                    tr("Más seguridad para celulares y computadoras; los equipos viejos siguen entrando con WPA2. "
                       "Raro, pero alguna TV o bocina antigua podría no reconectarse: se deshace con un clic.",
                       "More security for phones and computers; older devices still join with WPA2. "
                       "Rare, but an old TV or speaker might not reconnect: one click undoes it."),
                    {f"wl{i}_auth_mode_x": "psk2sae", f"wl{i}_mfp": "1"}, "wireless", "medio")
        rec(tr(f"{b}: WiFi 6 (802.11ax)", f"{b}: Wi-Fi 6 (802.11ax)"), tr("Necesario para OFDMA, TWT y velocidades altas.", "Needed for OFDMA, TWT and high speeds."),
            {f"wl{i}_11ax": "1"}, "wireless")
        rec(tr(f"{b}: WMM", f"{b}: WMM"), tr("Prioriza voz y video en el aire.", "Prioritizes voice and video over the air."), {f"wl{i}_wme": "on"}, "wireless")
        if nv.get(f"wl{i}_ofdma") == "0":
            rec(tr(f"{b}: OFDMA (bajada)", f"{b}: OFDMA (downlink)"),
                tr("Atiende varios equipos al mismo tiempo: menos latencia con muchos dispositivos.", "Serves several devices at once: lower latency with many devices."),
                {f"wl{i}_ofdma": "1"}, "wireless", "medio")

    rec(tr("Desactivar WPS", "Turn off WPS"),
        tr("WPS es un agujero de seguridad conocido y no aporta nada si ya tienes todo conectado.", "WPS is a well-known security hole and adds nothing if everything is already connected."),
        {"wps_enable": "0"}, "wireless")
    rec(tr("Aceleración por hardware (NAT)", "Hardware acceleration (NAT)"), tr("Sin ella el procesador limita la velocidad de internet.", "Without it the CPU limits internet speed."),
        {"runner_disable": "0", "fc_disable": "0"}, "reboot", "medio")
    if "reboot_schedule_enable" in nv:
        rec(tr("Reinicio automático semanal (lunes 4:00 am)", "Automatic weekly reboot (Monday 4:00 am)"),
            tr("Mantiene estable el router y la malla. Son ~3 minutos sin internet de madrugada.", "Keeps the router and mesh stable. About 3 minutes without internet in the early morning."),
            {"reboot_schedule_enable": "1", "reboot_schedule": "01000000400", "reboot_schedule_type": "0"}, "tiempo")

    q = (diag or {}).get("calidad") or {}
    bajada, subida, bloat = cfg.get("plan_bajada_mbps") or 0, cfg.get("plan_subida_mbps") or 0, q.get("bufferbloat_ms", 0)
    if bloat >= 40 and plataforma.origen_lag(q) == "wifi":
        notas.append(tr(f"El lag bajo carga (+{bloat} ms) viene del WiFi de esta computadora (el ping a tu router subió +{q.get('gw_lag_ms')} ms), "
                        "no de tu proveedor: el QoS no lo arregla. Acércate al router, usa 5 GHz o cable.",
                        f"The lag under load (+{bloat} ms) comes from this computer's Wi-Fi (ping to your router rose +{q.get('gw_lag_ms')} ms), "
                        "not your provider: QoS won't fix it. Move closer to the router, use 5 GHz or a cable."))
    elif bajada and subida and bloat >= 60 and nv.get("qos_enable") != "1":
        rec(tr("QoS adaptativo al 90% de tu plan", "Adaptive QoS at 90% of your plan"),
            tr(f"Bajo carga tu latencia sube +{bloat} ms (bufferbloat). Limitar al 90% de {bajada:.0f}/{subida:.0f} Mbps "
               "evita la cola en el módem: juegos y videollamadas fluidos aunque alguien descargue. Puede bajar un poco "
               "la velocidad máxima.",
               f"Under load your latency rises +{bloat} ms (bufferbloat). Capping at 90% of {bajada:.0f}/{subida:.0f} Mbps "
               "avoids the queue in the modem: smooth games and video calls even while someone downloads. Top speed may "
               "drop a little."),
            {"qos_enable": "1", "qos_ibw": str(int(bajada * 900)), "qos_obw": str(int(subida * 900))}, "reboot", "medio")
    elif bloat >= 60 and not (bajada and subida):
        notas.append(tr("Hay bufferbloat, pero falta tu plan contratado (Configuración) para calcular el QoS.",
                        "There's bufferbloat, but your plan speed is missing (Settings) to size the QoS."))

    dns = (diag or {}).get("dns") or {}
    validos = {n: r for n, r in dns.items() if r["mediana_ms"] is not None and r["fallos"] <= 2}
    isp = validos.get("Proveedor")
    if validos and isp:
        mejor = min(validos, key=lambda n: validos[n]["mediana_ms"])
        pref = "wan0_" if "wan0_dnsenable_x" in nv else "wan_"
        if mejor not in ("Proveedor", "Router") and validos[mejor]["mediana_ms"] + 5 < isp["mediana_ms"]:
            ms_m, ms_i = f"{validos[mejor]['mediana_ms']:.0f}", f"{isp['mediana_ms']:.0f}"
            rec(tr(f"DNS de {mejor}", f"{mejor} DNS"),
                tr(f"Responde en {ms_m} ms vs {ms_i} ms de tu proveedor: las páginas empiezan a cargar antes. "
                   "Protegido: si internet no responde en 2 min, se revierte solo.",
                   f"Answers in {ms_m} ms vs {ms_i} ms for your provider: pages start loading sooner. "
                   "Protected: if the internet doesn't answer within 2 min, it rolls back by itself."),
                {f"{pref}dnsenable_x": "0", f"{pref}dns1_x": validos[mejor]["ips"][0], f"{pref}dns2_x": validos[mejor]["ips"][1]},
                "wan", "medio")
    elif dns and not isp:
        notas.append(tr("Para evaluar el DNS haz un diagnóstico con el router conectado (así se compara con el de tu proveedor).",
                        "To evaluate DNS run a diagnosis with the router connected (so it's compared with your provider's)."))

    wan_ip = nv.get("wan0_ipaddr", "")
    if ip_privada(wan_ip) and cfg.get("wan_ip_esperada") != wan_ip:
        notas.append(tr(f"DOBLE NAT: tu router recibe la IP privada {wan_ip} del módem de tu proveedor. Afecta juegos en línea "
                        "(NAT estricto/moderado) y llamadas. Solución: pide el módem en modo puente (bridge) o activa en el "
                        f"módem el DMZ hacia {wan_ip} (y escribe esa IP en Configuración → paso 5). NO pongas IP fija en la WAN del router: muchos módems solo dan internet "
                        "a las IPs que ellos reparten.",
                        f"DOUBLE NAT: your router gets the private IP {wan_ip} from your provider's modem. It affects online games "
                        "(strict/moderate NAT) and calls. Fix: ask for the modem in bridge mode or enable on the modem "
                        f"the DMZ towards {wan_ip} (and type that IP in Settings → step 5). DON'T set a static IP on the router's WAN: many modems only give internet "
                        "to the IPs they hand out."))
    if ((diag or {}).get("ruta") or {}).get("cgnat"):
        notas.append(tr("CGNAT: tu proveedor comparte tu IP pública con otros clientes. Desde fuera no se puede entrar a tu casa "
                        "(VPN, abrir puertos, cámaras sin nube) y algunas consolas quedan en NAT estricto. Pide a tu proveedor una "
                        "IP pública (suele ser gratis): después funciona la VPN del router ASUS.",
                        "CGNAT: your provider shares your public IP with other customers. Nothing from outside can reach your home "
                        "(VPN, port forwarding, cameras without a cloud) and some consoles get strict NAT. Ask your provider for a "
                        "public IP (often free): then the ASUS router's VPN works."))
    for c in clientes:
        if c["es_nodo"] and c["rssi"] is not None and c["rssi"] < -75:
            notas.append(tr(f"Un nodo AiMesh se enlaza con solo {c['rssi']} dBm: acércalo al router, o en la app ASUS elige "
                            "otro nodo como su enlace ascendente (Preferencia de enlace ascendente).",
                            f"An AiMesh node links at only {c['rssi']} dBm: move it closer to the router, or in the ASUS app pick "
                            "another node as its uplink (Uplink AP preference)."))
    if nv.get("smart_connect_x", "0") != "0":
        notas.append(tr("Smart Connect decide la banda por ti; si un equipo rápido se queda en 2.4 GHz, separar las bandas lo soluciona.",
                        "Smart Connect picks the band for you; if a fast device stays on 2.4 GHz, splitting the bands fixes it."))
    if plataforma.ES_MAC:
        notas.append(tr("En Mac, AirDrop/Handoff (AWDL) causan picos de latencia de ~80 ms cada medio segundo: "
                        "Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado.",
                        "On a Mac, AirDrop/Handoff (AWDL) cause ~80 ms latency spikes every half second: "
                        "Settings → General → AirDrop & Handoff → 'Contacts Only' and Handoff off."))
    notas.append(tr("Mantén el firmware al día en la app ASUS (Ajustes → Firmware) para el router y todos los nodos.",
                    "Keep the firmware up to date in the ASUS app (Settings → Firmware) for the router and every node."))
    return recs, notas


# ───────────────────────── aplicar / deshacer ─────────────────────────
def aplicar(router, nv, elegidas):
    """Respaldo completo + aplicar + verificar. Los cambios de internet (WAN) se aplican protegidos
    por el vigilante del router. Devuelve (claves_fallidas, acciones_pendientes)."""
    cambios = {}
    for r in elegidas:
        cambios.update(r.cambios)
    datos.privada()
    marca = datos.ahora()
    # el respaldo completo es solo de referencia: va sin contraseñas (WiFi, router, VPN…)
    datos.escribir_privado(datos.RESPALDOS / f"nvram_completo_{marca}.json", json.dumps(datos.sin_secretos(nv), indent=1, ensure_ascii=False))
    anteriores = {k: nv.get(k, "") for k in cambios}
    acciones = sorted({r.accion for r in elegidas})
    datos.escribir_privado(datos.RESPALDOS / f"cambios_{marca}.json", json.dumps(
        {"fecha": marca, "anteriores": anteriores, "nuevos": cambios, "acciones": acciones,
         "recomendaciones": [r.titulo for r in elegidas]}, indent=2, ensure_ascii=False))
    router.nvram_set(cambios)
    verif = router.nvram_get(list(cambios))
    fallidos = [k for k, v in cambios.items() if verif.get(k) != str(v)]
    if "wan" in acciones and not fallidos:
        router.en_segundo_plano(script_vigilante(anteriores))
        acciones = [a for a in acciones if a != "wan"]
    return fallidos, acciones


def historial_cambios():
    archivos = sorted(datos.RESPALDOS.glob("cambios_*.json")) if datos.RESPALDOS.exists() else []
    return [(a, json.loads(a.read_text(encoding="utf-8"))) for a in reversed(archivos)]


def deshacer(router, ruta: Path):
    d = json.loads(ruta.read_text(encoding="utf-8"))
    router.nvram_set(d["anteriores"])
    return d["acciones"]          # volver a lo anterior (que sí funcionaba): reinicio normal


def dns_proveedor(nv):
    isp = nv.get("wan0_dns", "").split()
    extra = {"Router": [nv.get("lan_ipaddr", "192.168.50.1")] * 2}
    if isp:
        extra["Proveedor"] = (isp + isp)[:2]
    return extra
