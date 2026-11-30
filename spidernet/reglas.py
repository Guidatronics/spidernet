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
    d["calidad"] = plataforma.prueba_velocidad()
    progreso("Comparando servidores DNS…")
    d["dns"] = benchmark_dns(dns_extra)
    d["dispositivos_vistos"] = plataforma.contar_dispositivos()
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
                       "bufferbloat": q.get("bufferbloat_ms"), "internet_ms": (d.get("ping_internet") or {}).get("prom"),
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
            rec(f"{b}: ancho de canal a 20 MHz",
                f"En 2.4 GHz solo caben 3 canales sin encimarse; a 40 MHz chocas con casi todos los vecinos. "
                f"20 MHz da conexiones más estables{f' a tus {en_24} equipos en esta banda' if en_24 else ''}.",
                {f"wl{i}_bw": "1"}, "wireless")
            rec(f"{b}: beamforming universal", "Enfoca la señal hacia equipos antiguos (802.11n).",
                {f"wl{i}_itxbf": "1"}, "wireless")
            if escaneo:
                rec(f"{b}: canal fijo {escaneo['mejor']}",
                    f"El escaneo de vecinos da menos interferencia en el canal {escaneo['mejor']} "
                    f"(puntajes 1/6/11: {escaneo['puntaje']}). Fijarlo evita que el router cambie de canal solo "
                    "y obligue a reconectarse a cámaras y enchufes.",
                    {f"wl{i}_chanspec": str(escaneo["mejor"])}, "wireless")
            rssi = nv.get(f"wl{i}_user_rssi", "0")
            debiles = [c for c in clientes if c["banda"].startswith("2.4") and not c["es_nodo"]
                       and c["rssi"] is not None and re.fullmatch(r"-\d+", rssi) and c["rssi"] < int(rssi)]
            if re.fullmatch(r"-\d+", rssi) and int(rssi) > -75 and debiles:
                rec(f"{b}: asistente de roaming a -80 dBm",
                    f"Está en {rssi} dBm y {len(debiles)} equipo(s) están por debajo. El router los expulsa para que "
                    "busquen otro nodo; si no hay uno mejor, se reconectan al mismo: microcortes en cámaras e IoT.",
                    {f"wl{i}_user_rssi": "-80"}, "wireless", "medio")
        else:
            if nv.get(f"wl{i}_bw") in ("1", "2"):
                rec(f"{b}: ancho de canal automático", "Está limitado a 20/40 MHz y desperdicia velocidad.",
                    {f"wl{i}_bw": "0"}, "wireless")
            rec(f"{b}: habilitar 160 MHz",
                "Duplica la velocidad máxima de equipos WiFi 6. Usa canales DFS: si hay un radar cerca, el router "
                "puede cambiar de canal unos segundos.", {f"wl{i}_bw_160": "1"}, "wireless", "medio")
            rec(f"{b}: beamforming", "Enfoca la señal hacia cada equipo.", {f"wl{i}_txbf": "1", f"wl{i}_itxbf": "1"}, "wireless")
            if nv.get(f"wl{i}_user_rssi", "0") == "0":
                rec(f"{b}: asistente de roaming a -72 dBm",
                    "Empuja a los equipos con mala señal al nodo más cercano en vez de quedarse pegados a uno lejano.",
                    {f"wl{i}_user_rssi": "-72"}, "wireless", "medio")
            if tipo == "1" and nv.get(f"wl{i}_auth_mode_x") == "psk2":
                rec(f"{b}: seguridad WPA2/WPA3 (modo mixto)",
                    "Más seguridad para celulares y computadoras; los equipos viejos siguen entrando con WPA2. "
                    "Raro, pero alguna TV o bocina antigua podría no reconectarse: se deshace con un clic.",
                    {f"wl{i}_auth_mode_x": "psk2sae", f"wl{i}_mfp": "1"}, "wireless", "medio")
        rec(f"{b}: WiFi 6 (802.11ax)", "Necesario para OFDMA, TWT y velocidades altas.", {f"wl{i}_11ax": "1"}, "wireless")
        rec(f"{b}: WMM", "Prioriza voz y video en el aire.", {f"wl{i}_wme": "on"}, "wireless")
        if nv.get(f"wl{i}_ofdma") == "0":
            rec(f"{b}: OFDMA (bajada)", "Atiende varios equipos al mismo tiempo: menos latencia con muchos dispositivos.",
                {f"wl{i}_ofdma": "1"}, "wireless", "medio")

    rec("Desactivar WPS", "WPS es un agujero de seguridad conocido y no aporta nada si ya tienes todo conectado.",
        {"wps_enable": "0"}, "wireless")
    rec("Aceleración por hardware (NAT)", "Sin ella el procesador limita la velocidad de internet.",
        {"runner_disable": "0", "fc_disable": "0"}, "reboot", "medio")
    if "reboot_schedule_enable" in nv:
        rec("Reinicio automático semanal (lunes 4:00 am)",
            "Mantiene estable el router y la malla. Son ~3 minutos sin internet de madrugada.",
            {"reboot_schedule_enable": "1", "reboot_schedule": "01000000400", "reboot_schedule_type": "0"}, "tiempo")

    q = (diag or {}).get("calidad") or {}
    bajada, subida, bloat = cfg.get("plan_bajada_mbps") or 0, cfg.get("plan_subida_mbps") or 0, q.get("bufferbloat_ms", 0)
    if bajada and subida and bloat >= 60 and nv.get("qos_enable") != "1":
        rec("QoS adaptativo al 90% de tu plan",
            f"Bajo carga tu latencia sube +{bloat} ms (bufferbloat). Limitar al 90% de {bajada:.0f}/{subida:.0f} Mbps "
            "evita la cola en el módem: juegos y videollamadas fluidos aunque alguien descargue. Puede bajar un poco "
            "la velocidad máxima.", {"qos_enable": "1", "qos_ibw": str(int(bajada * 900)), "qos_obw": str(int(subida * 900))},
            "reboot", "medio")
    elif bloat >= 60 and not (bajada and subida):
        notas.append("Hay bufferbloat, pero falta tu plan contratado (Configuración) para calcular el QoS.")

    dns = (diag or {}).get("dns") or {}
    validos = {n: r for n, r in dns.items() if r["mediana_ms"] is not None and r["fallos"] <= 2}
    isp = validos.get("Proveedor")
    if validos and isp:
        mejor = min(validos, key=lambda n: validos[n]["mediana_ms"])
        pref = "wan0_" if "wan0_dnsenable_x" in nv else "wan_"
        if mejor not in ("Proveedor", "Router") and validos[mejor]["mediana_ms"] + 5 < isp["mediana_ms"]:
            rec(f"DNS de {mejor}", f"Responde en {validos[mejor]['mediana_ms']:.0f} ms vs {isp['mediana_ms']:.0f} ms "
                "de tu proveedor: las páginas empiezan a cargar antes. Protegido: si internet no responde en 2 min, se revierte solo.",
                {f"{pref}dnsenable_x": "0", f"{pref}dns1_x": validos[mejor]["ips"][0], f"{pref}dns2_x": validos[mejor]["ips"][1]},
                "wan", "medio")
    elif dns and not isp:
        notas.append("Para evaluar el DNS haz un diagnóstico con el router conectado (así se compara con el de tu proveedor).")

    wan_ip = nv.get("wan0_ipaddr", "")
    if ip_privada(wan_ip) and cfg.get("wan_ip_esperada") != wan_ip:
        notas.append(f"DOBLE NAT: tu router recibe la IP privada {wan_ip} del módem de tu proveedor. Afecta juegos en línea "
                     "(NAT estricto/moderado) y llamadas. Solución: pide el módem en modo puente (bridge) o activa en el "
                     f"módem el DMZ hacia {wan_ip} (y escribe esa IP en Configuración → paso 5). NO pongas IP fija en la WAN del router: muchos módems solo dan internet "
                     "a las IPs que ellos reparten.")
    for c in clientes:
        if c["es_nodo"] and c["rssi"] is not None and c["rssi"] < -75:
            notas.append(f"Un nodo AiMesh se enlaza con solo {c['rssi']} dBm: acércalo al router, o en la app ASUS elige "
                         "otro nodo como su enlace ascendente (Preferencia de enlace ascendente).")
    if nv.get("smart_connect_x", "0") != "0":
        notas.append("Smart Connect decide la banda por ti; si un equipo rápido se queda en 2.4 GHz, separar las bandas lo soluciona.")
    if plataforma.ES_MAC:
        notas.append("En Mac, AirDrop/Handoff (AWDL) causan picos de latencia de ~80 ms cada medio segundo: "
                     "Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado.")
    notas.append("Mantén el firmware al día en la app ASUS (Ajustes → Firmware) para el router y todos los nodos.")
    return recs, notas


# ───────────────────────── aplicar / deshacer ─────────────────────────
def aplicar(router, nv, elegidas):
    """Respaldo completo + aplicar + verificar. Los cambios de internet (WAN) se aplican protegidos
    por el vigilante del router. Devuelve (claves_fallidas, acciones_pendientes)."""
    cambios = {}
    for r in elegidas:
        cambios.update(r.cambios)
    datos.RESPALDOS.mkdir(parents=True, exist_ok=True)
    marca = datos.ahora()
    (datos.RESPALDOS / f"nvram_completo_{marca}.json").write_text(json.dumps(nv, indent=1, ensure_ascii=False), encoding="utf-8")
    anteriores = {k: nv.get(k, "") for k in cambios}
    acciones = sorted({r.accion for r in elegidas})
    (datos.RESPALDOS / f"cambios_{marca}.json").write_text(json.dumps(
        {"fecha": marca, "anteriores": anteriores, "nuevos": cambios, "acciones": acciones,
         "recomendaciones": [r.titulo for r in elegidas]}, indent=2, ensure_ascii=False), encoding="utf-8")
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
