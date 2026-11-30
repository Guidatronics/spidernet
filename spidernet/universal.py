"""
Modo universal: para CUALQUIER router o módem (Telmex, Totalplay, Izzi, Megacable, TP-Link, Deco,
Huawei, ZTE…). No entra al router ni cambia nada: todo se mide desde esta computadora y SPIDERNET
te dice, paso a paso y según la marca de tu equipo, qué cambiar tú mismo.

  · detecta la marca del router por su página de inicio de sesión
  · descubre los equipos conectados a tu red (tabla ARP) y recuerda cuáles son nuevos
  · escanea las redes WiFi vecinas y busca el canal menos saturado
  · arma consejos priorizados a partir del diagnóstico
"""
from __future__ import annotations

import json
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

from . import datos, plataforma

EQUIPOS = datos.CARPETA / "equipos.json"

# ───────────────────────── marcas ─────────────────────────
# Rutas de menú "típicas": cambian entre modelos y versiones, por eso se dan como guía ("suele estar en").
GENERICO = {
    "wifi": "el menú WiFi / Wireless / WLAN → Avanzado (ahí están canal y ancho de canal)",
    "qos": "QoS / Control de ancho de banda / Prioridad de tráfico",
    "dns": "LAN → Servidor DHCP → DNS primario y secundario",
    "dmz": "NAT / Reenvío de puertos / Seguridad → DMZ",
    "upnp": "NAT / Avanzado → UPnP",
    "reinicio": "Sistema / Mantenimiento → Reinicio programado",
    "wps": "WiFi / Wireless → WPS",
    "firmware": "Sistema / Mantenimiento → Actualizar firmware",
}
MARCAS = {
    "asus": {"nombre": "ASUS", "patrones": [r"asuswrt", r"Main_Login\.asp", r"\bASUS\b", r"\bRT-[A-Z]{2}\d", r"\bGT-[A-Z]{2}\d", r"ZenWiFi"],
             "tipo": "router", "nota": "¡Tu router es ASUS! Cambia al modo completo (Configuración) para que SPIDERNET lo optimice por ti.",
             "ajustes": {"wifi": "Inalámbrico → General", "qos": "QoS adaptativo (o Ancho de banda → QoS)", "dns": "WAN → Configuración DNS",
                         "dmz": "WAN → DMZ", "upnp": "WAN → Habilitar UPnP", "reinicio": "Administración → Sistema → Reinicio programado",
                         "wps": "Inalámbrico → WPS", "firmware": "Administración → Actualización de firmware"}},
    "huawei": {"nombre": "Huawei", "patrones": [r"huawei", r"\b[EH]G8\d{3}", r"\bHG8\d", r"\bEchoLife"], "tipo": "proveedor",
               "ajustes": {"wifi": "WLAN → 2.4G / 5G Basic Network y Advanced Network (canal y ancho)", "qos": None,
                           "dns": "LAN → LAN Host / DHCP Server Configuration (DNS primario y secundario)",
                           "dmz": "Forward Rules → DMZ Function", "upnp": "Network Application → UPnP (o Forward Rules)",
                           "reinicio": None, "wps": "WLAN → 2.4G Basic Network → WPS", "firmware": "lo actualiza tu proveedor"}},
    "zte": {"nombre": "ZTE", "patrones": [r"\bZTE\b", r"ZXHN", r"\bF6[0-9]{2}\b", r"\bH\d{3}[A-Z]?\b.*zte"], "tipo": "proveedor",
            "ajustes": {"wifi": "Red local (Local Network) → WLAN → Configuración básica / avanzada", "qos": None,
                        "dns": "Red local → LAN → Servidor DHCP", "dmz": "Internet → Seguridad / Reenvío de puertos → DMZ",
                        "upnp": "Red local → UPnP", "reinicio": None, "wps": "Red local → WLAN → WPS", "firmware": "lo actualiza tu proveedor"}},
    "tplink_deco": {"nombre": "TP-Link Deco", "patrones": [r"\bdeco\b"], "tipo": "app",
                    "nota": "Los Deco se configuran desde la app Deco del celular.",
                    "ajustes": {"wifi": "app Deco → Más → WiFi (la app elige el canal automáticamente)", "qos": "app Deco → QoS",
                                "dns": "app Deco → Más → Avanzado → IPv4 → DNS", "dmz": "app Deco → Más → Avanzado → NAT Forwarding",
                                "upnp": "app Deco → Más → Avanzado → NAT Forwarding → UPnP", "reinicio": "app Deco → Más → Programación de reinicio",
                                "wps": None, "firmware": "app Deco → Más → Actualizar Deco"}},
    "tplink": {"nombre": "TP-Link", "patrones": [r"tp-?link", r"tplinkwifi", r"\bArcher\b"], "tipo": "router",
               "ajustes": {"wifi": "Avanzado → Inalámbrico → Configuración inalámbrica", "qos": "Avanzado → QoS",
                           "dns": "Avanzado → Red → Servidor DHCP (o Internet → DNS)", "dmz": "Avanzado → NAT Forwarding → DMZ",
                           "upnp": "Avanzado → NAT Forwarding → UPnP", "reinicio": "Avanzado → Sistema → Programación de reinicio",
                           "wps": "Avanzado → Inalámbrico → WPS", "firmware": "Avanzado → Sistema → Actualización de firmware"}},
    "mercusys": {"nombre": "Mercusys", "patrones": [r"mercusys"], "tipo": "router", "ajustes": {}},
    "tenda": {"nombre": "Tenda", "patrones": [r"\btenda\b"], "tipo": "router", "ajustes": {}},
    "netgear": {"nombre": "Netgear", "patrones": [r"netgear", r"nighthawk", r"\borbi\b"], "tipo": "router",
                "ajustes": {"wifi": "Avanzado → Configuración → Configuración inalámbrica", "qos": "Avanzado → Configuración → QoS",
                            "dns": "Básico → Internet → Dirección DNS", "dmz": "Avanzado → Configuración → Configuración WAN → Servidor DMZ"}},
    "linksys": {"nombre": "Linksys", "patrones": [r"linksys", r"\bvelop\b"], "tipo": "router", "ajustes": {}},
    "xiaomi": {"nombre": "Xiaomi", "patrones": [r"xiaomi", r"miwifi", r"\bmi router\b"], "tipo": "router", "ajustes": {}},
    "mikrotik": {"nombre": "MikroTik", "patrones": [r"mikrotik", r"routeros"], "tipo": "router",
                 "ajustes": {"qos": "Queues → Simple Queues (usa tipo fq_codel/cake para bajar el bufferbloat)"}},
    "openwrt": {"nombre": "OpenWrt", "patrones": [r"openwrt", r"\bluci\b"], "tipo": "router",
                "nota": "OpenWrt: el soporte automático está en camino. Mientras, instala el paquete SQM para el bufferbloat.",
                "ajustes": {"wifi": "Red → Inalámbrico → Editar", "qos": "Red → SQM QoS (paquete luci-app-sqm)",
                            "dns": "Red → Interfaces → WAN → Avanzado → DNS personalizado", "reinicio": "Sistema → Tareas programadas"}},
    "ubiquiti": {"nombre": "Ubiquiti UniFi", "patrones": [r"ubiquiti", r"unifi", r"\bubnt\b"], "tipo": "app",
                 "ajustes": {"qos": "Ajustes → Internet → Smart Queues"}},
    "google": {"nombre": "Google / Nest WiFi", "patrones": [r"google wifi", r"nest wifi", r"onhub"], "tipo": "app",
               "nota": "Google/Nest WiFi se configura desde la app Google Home y elige canales solo.",
               "ajustes": {"wifi": "app Google Home → WiFi → Ajustes de red", "qos": "app Google Home → WiFi → Prioridad de dispositivo",
                           "dns": "app Google Home → WiFi → Ajustes → Red avanzada → DNS"}},
    "eero": {"nombre": "eero", "patrones": [r"\beero\b"], "tipo": "app",
             "ajustes": {"qos": "app eero → Ajustes → Optimizar para conferencias y juegos", "dns": "app eero → Ajustes → Red → DNS"}},
    "fritz": {"nombre": "FRITZ!Box", "patrones": [r"fritz!?box", r"\bavm\b"], "tipo": "router", "ajustes": {}},
    "arris": {"nombre": "ARRIS", "patrones": [r"\barris\b", r"\bsurfboard\b", r"\bcommscope\b"], "tipo": "proveedor", "ajustes": {}},
    "technicolor": {"nombre": "Technicolor", "patrones": [r"technicolor", r"\bvantiva\b"], "tipo": "proveedor", "ajustes": {}},
    "sagemcom": {"nombre": "Sagemcom", "patrones": [r"sagemcom", r"\bf@st\b"], "tipo": "proveedor", "ajustes": {}},
    "nokia": {"nombre": "Nokia", "patrones": [r"\bnokia\b", r"alcatel-lucent", r"\bG-\d{4}[A-Z]?-[A-Z]"], "tipo": "proveedor", "ajustes": {}},
    "fiberhome": {"nombre": "FiberHome", "patrones": [r"fiberhome", r"\bAN5506"], "tipo": "proveedor", "ajustes": {}},
    "sercomm": {"nombre": "Sercomm", "patrones": [r"sercomm"], "tipo": "proveedor", "ajustes": {}},
}
DESCONOCIDA = {"nombre": "desconocida", "tipo": "desconocido", "ajustes": {}}


def ajuste(marca, clave):
    """Dónde está un ajuste en el router de esa marca. None si esa marca no lo tiene."""
    info = MARCAS.get(marca, DESCONOCIDA)
    a = info.get("ajustes", {})
    if clave in a:
        return a[clave]
    return GENERICO.get(clave)


def _leer(url, timeout=4):
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE        # los routers usan certificados propios
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SPIDERNET"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return str(r.headers), r.read(60000).decode("utf-8", "replace"), r.geturl()
    except urllib.error.HTTPError as e:            # 401 de routers con login básico: el realm dice la marca
        return str(e.headers), e.read(20000).decode("utf-8", "replace") if e.fp else "", url
    except (OSError, ValueError):
        return "", "", url


def identificar(texto):
    """Marca a partir del texto de la página del router (cabeceras + HTML)."""
    for clave, info in MARCAS.items():
        if any(re.search(p, texto, re.I) for p in info["patrones"]):
            return clave
    return ""


def detectar_router(ip, simulado=False):
    """Abre la página de inicio del router (solo lectura, sin iniciar sesión) y deduce la marca y el modelo."""
    if simulado:
        return {"ip": ip, "marca": "huawei", "nombre": "Huawei", "modelo": "HG8145V5", "tipo": "proveedor",
                "url": f"http://{ip}", "ssh": False, "nota": "", "titulo": "HG8145V5"}
    texto, url_ok = "", f"http://{ip}"
    for url in (f"http://{ip}/", f"https://{ip}/"):
        cab, cuerpo, final = _leer(url)
        if not (cab or cuerpo):
            continue
        texto, url_ok = cab + "\n" + cuerpo, final
        salto = re.search(r"""location(?:\.href)?\s*=\s*['"]([^'"]+)['"]""", cuerpo, re.I) \
            or re.search(r"""http-equiv=["']?refresh["']?[^>]*url=([^"'>]+)""", cuerpo, re.I)
        if salto and len(cuerpo) < 3000:              # páginas que solo redirigen al login (ASUS, Huawei…)
            destino = urllib.parse.urljoin(final, salto.group(1).strip())
            cab2, cuerpo2, final2 = _leer(destino)
            texto += "\n" + cab2 + "\n" + cuerpo2
            url_ok = final2 or url_ok
        break
    titulo = re.search(r"<title[^>]*>\s*([^<]{1,80})", texto, re.I)
    titulo = titulo.group(1).strip() if titulo else ""
    marca = identificar(texto)
    modelo = ""
    for rx in (r"\b([EH]G8\d{3}[A-Z0-9-]*)", r"\b(ZXHN\s*[A-Z]\d{3,4}[A-Z]?)", r"\b(F6\d{2}[A-Z]?)\b",
               r"\b((?:RT|GT|TUF|RP)-[A-Z]{2}\d{2,5}[A-Za-z_]*)", r"\b(Archer\s*[A-Z]{1,2}\d{1,4}[A-Za-z]*)", r"\b(Deco\s*[A-Z]{1,2}\d{1,3})"):
        m = re.search(rx, texto)
        if m:
            modelo = m.group(1).replace("_", " ")
            break
    info = MARCAS.get(marca, DESCONOCIDA)
    ssh = plataforma.latencia(ip, 22, n=1, timeout=1.0, pausa=0).get("perdida", 100) < 100
    return {"ip": ip, "marca": marca, "nombre": info["nombre"], "modelo": modelo, "tipo": info["tipo"], "url": url_ok,
            "ssh": ssh, "nota": info.get("nota", ""), "titulo": titulo}


# ───────────────────────── redes WiFi vecinas ─────────────────────────
CANALES_5 = {"36–48": [36, 40, 44, 48], "52–64 (DFS)": [52, 56, 60, 64], "100–144 (DFS)": list(range(100, 145, 4)), "149–161": [149, 153, 157, 161, 165]}


def _peso(senal):
    return max(5, (senal if senal is not None else -78) + 100)       # macOS no siempre da la señal: se asume lejana


def analizar_redes(redes, mi_wifi=None):
    """Puntaje de interferencia: 2.4 GHz entre 1/6/11 (los únicos que no se enciman) y grupos de 5 GHz."""
    mi_wifi = mi_wifi or {}
    propia = mi_wifi.get("ssid") or ""
    vecinas = [r for r in redes if not (propia and r.get("ssid") == propia)]
    en24 = [r for r in vecinas if r["banda"] == "2.4 GHz"]
    en5 = [r for r in vecinas if r["banda"] == "5 GHz"]
    p24 = {c: round(sum(_peso(r["senal"]) * (1 - abs(r["canal"] - c) / 5) for r in en24 if abs(r["canal"] - c) < 5)) for c in (1, 6, 11)}
    p5 = {g: round(sum(_peso(r["senal"]) for r in en5 if r["canal"] in chs)) for g, chs in CANALES_5.items()}
    mejor5 = min(("36–48", "149–161"), key=lambda g: p5[g])           # los DFS se evitan: el router puede saltar de canal
    grupo_actual = next((g for g, chs in CANALES_5.items() if mi_wifi.get("canal") in chs), None) if mi_wifi.get("banda") == "5 GHz" else None
    mismo_canal = [r for r in vecinas if mi_wifi.get("canal") and r["canal"] == mi_wifi["canal"] and r["banda"] == mi_wifi.get("banda")]
    return {"total": len(vecinas), "en_24": len(en24), "en_5": len(en5), "en_6": sum(1 for r in vecinas if r["banda"] == "6 GHz"),
            "puntaje_24": p24, "mejor_24": min(p24, key=p24.get), "puntaje_5": p5, "mejor_5": mejor5,
            "grupo_actual": grupo_actual, "mismo_canal": len(mismo_canal),
            "mismo_canal_fuertes": sum(1 for r in mismo_canal if (r["senal"] or -90) > -70),
            "propias_excluidas": len(redes) - len(vecinas), "nombres_ocultos": all(not r.get("ssid") for r in redes) if redes else False,
            "abiertas": sum(1 for r in vecinas if re.search(r"^(none|open|abierta|ninguna)", r.get("seguridad") or "", re.I))}


SIM_REDES = [{"ssid": n, "canal": c, "banda": "2.4 GHz" if c < 15 else "5 GHz", "senal": s, "seguridad": "WPA2 Personal"}
             for n, c, s in [("INFINITUM5A2F", 1, -58), ("Totalplay-81C3", 1, -71), ("IZZI-55D1", 6, -49), ("MEGACABLE-2.4G-9A1", 6, -66),
                             ("Casa_Lopez", 6, -80), ("TP-Link_77C0", 11, -83), ("INFINITUM5A2F_5", 36, -63), ("IZZI-55D1-5G", 44, -60),
                             ("Totalplay-5G-81C3", 149, -82), ("DIRECT-roku-880", 157, -77)]]


# ───────────────────────── equipos de la red ─────────────────────────
def _cargar_equipos():
    try:
        return json.loads(EQUIPOS.read_text(encoding="utf-8")) if EQUIPOS.exists() else {}
    except ValueError:
        return {}


def _guardar_equipos(reg):
    datos.CARPETA.mkdir(parents=True, exist_ok=True)
    EQUIPOS.write_text(json.dumps(reg, indent=1, ensure_ascii=False), encoding="utf-8")


SIM_EQUIPOS = [("192.168.100.1", "e0:24:7f:11:22:01", "router"), ("192.168.100.5", "3c:84:6a:10:20:30", "Camara-Patio"),
               ("192.168.100.19", "5c:96:56:aa:bb:01", "PS5"), ("192.168.100.12", "a8:23:fe:44:55:66", "LG-webOS-TV"),
               ("192.168.100.14", "f0:27:2d:01:02:03", "Echo-Dot"), ("192.168.100.20", "b8:27:eb:12:34:56", "impresora-hp"),
               ("192.168.100.23", "d6:11:9a:77:88:99", "iPhone"), ("192.168.100.31", "7a:3b:22:10:aa:bc", ""),
               ("192.168.100.35", "50:02:91:de:ad:01", "enchufe-sala")]


def descubrir(cfg, simulado=False, guardar=True):
    """Equipos conectados ahora mismo. Devuelve (lista, nuevos). Recuerda cada MAC en ~/.spidernet/equipos.json."""
    reg = _cargar_equipos()
    primera_vez = not reg
    gw = cfg.get("router_ip")
    yo = plataforma.ip_local()
    if simulado:
        tabla = {ip: {"mac": mac, "nombre": n} for ip, mac, n in SIM_EQUIPOS}
        yo = "192.168.100.30"
    else:
        if yo:
            plataforma.despertar_subred(yo)
        tabla = plataforma.tabla_arp()
        sin_nombre = [ip for ip, v in tabla.items() if not v["nombre"]]
        for ip, n in plataforma.nombres_dns(sin_nombre).items():
            tabla[ip]["nombre"] = n
        prefijo = ".".join((yo or gw or "").split(".")[:3]) + "."
        tabla = {ip: v for ip, v in tabla.items() if ip.startswith(prefijo)}
    ahora = datetime.now().isoformat(timespec="seconds")
    lista, nuevos = [], []
    repetidas = {m for m in (v["mac"] for v in tabla.values()) if sum(1 for x in tabla.values() if x["mac"] == m) > 1}
    for ip, v in sorted(tabla.items(), key=lambda x: tuple(int(p) for p in x[0].split("."))):
        mac = v["mac"]
        # la misma MAC en varias IPs = equipos detrás de un repetidor/puente: cada IP se guarda aparte
        clave = f"{mac}@{ip}" if mac in repetidas else mac
        previo = reg.get(clave)
        host = re.sub(r"\.(local|lan|home|localdomain)$", "", v["nombre"] or "", flags=re.I)
        e = previo or {"primera": ahora, "alias": "", "vigilar": False}
        e.update({"ip": ip, "host": host or e.get("host", ""), "ultima": ahora})
        reg[clave] = e
        if not previo and not primera_vez and ip != gw:
            nuevos.append(clave)
        lista.append({"clave": clave, "mac": mac, "ip": ip, "repetidor": mac in repetidas, "nombre": e["alias"] or e["host"], "host": e["host"], "alias": e["alias"],
                      "vigilar": e.get("vigilar", False), "primera": e["primera"], "ultima": ahora,
                      "privada": plataforma.mac_privada(mac), "es_router": ip == gw, "es_este": ip == yo,
                      "nuevo": datetime.fromisoformat(e["primera"]) > datetime.now() - timedelta(hours=24) and not primera_vez})
    # equipos vigilados que hoy no aparecieron (se muestran como desconectados)
    vistos = {x["clave"] for x in lista}
    for clave, e in reg.items():
        if clave not in vistos and e.get("vigilar"):
            mac = clave.split("@")[0]
            lista.append({"clave": clave, "mac": mac, "ip": e.get("ip", ""), "repetidor": "@" in clave, "nombre": e.get("alias") or e.get("host", ""), "host": e.get("host", ""),
                          "alias": e.get("alias", ""), "vigilar": True, "primera": e.get("primera"), "ultima": e.get("ultima"),
                          "privada": plataforma.mac_privada(mac), "es_router": False, "es_este": False, "nuevo": False, "ausente": True})
    if guardar:
        _guardar_equipos(reg)
    return lista, nuevos


def editar_equipo(clave, alias=None, vigilar=None):
    reg = _cargar_equipos()
    mac, _, ip = clave.partition("@")
    clave = (plataforma.normalizar_mac(mac) or mac.lower()) + (f"@{ip}" if ip else "")
    e = reg.setdefault(clave, {"primera": datetime.now().isoformat(timespec="seconds"), "alias": "", "vigilar": False, "ip": "", "host": ""})
    if alias is not None:
        e["alias"] = str(alias).strip()[:40]
    if vigilar is not None:
        e["vigilar"] = bool(vigilar)
    _guardar_equipos(reg)
    return e


def vigilados():
    return {mac: e for mac, e in _cargar_equipos().items() if e.get("vigilar")}


# ───────────────────────── consejos ─────────────────────────
def consejos(diag, cfg, marca, redes_analisis=None, equipos=None):
    """Lista de consejos priorizados (no se aplica nada: son pasos para que tú los hagas)."""
    out, notas = [], []
    info = MARCAS.get(marca, DESCONOCIDA)
    nombre_marca = info["nombre"] if marca else "tu router"
    entra = f"Entra a tu router ({'http://' + cfg.get('router_ip', '')}) con el usuario y contraseña de la etiqueta del equipo (o los que tú pusiste)."

    def c(prioridad, titulo, porque, pasos, cat):
        out.append({"prioridad": prioridad, "titulo": titulo, "porque": porque, "pasos": [p for p in pasos if p], "cat": cat})

    def donde(clave):
        a = ajuste(marca, clave)
        return f"En {nombre_marca}: {a}." if a else None

    if info.get("nota"):
        notas.append(info["nota"])
    if not diag:
        notas.append("Ejecuta un diagnóstico (inicio) para recibir consejos sobre velocidad, latencia, WiFi y DNS.")
    d = diag or {}
    w, q = d.get("wifi") or {}, d.get("calidad") or {}
    pr, pi = d.get("ping_router") or {}, d.get("ping_internet") or {}
    plan_b, plan_s = cfg.get("plan_bajada_mbps") or 0, cfg.get("plan_subida_mbps") or 0
    bajada, subida = q.get("bajada_mbps"), q.get("subida_mbps")
    senal, banda, tasa = w.get("senal"), w.get("banda"), w.get("tasa")
    bloat = q.get("bufferbloat_ms")

    # 1) pérdida y estabilidad
    if pr.get("perdida", 0) >= 3:
        c("alta", "Se pierden paquetes entre esta computadora y el router",
          f"{pr['perdida']}% de pérdida hacia el router: el problema está en tu WiFi (o el cable), no en el proveedor.",
          ["Acércate al router o conecta esta computadora por cable para confirmar.",
           "Reinicia el router desenchufándolo 30 segundos.",
           "Aleja el router de microondas, teléfonos inalámbricos, espejos y metal."], "wifi")
    elif pi.get("perdida", 0) >= 3:
        c("alta", "Se pierden paquetes hacia internet",
          f"{pi['perdida']}% de pérdida hacia internet pero el router responde bien: suele ser la línea del proveedor.",
          ["Reinicia el módem del proveedor (desenchufa 30 s).",
           "Si es fibra: revisa que el cable de fibra no esté doblado ni pisado.",
           "Si se repite, repórtalo a tu proveedor con el reporte semanal de SPIDERNET como evidencia."], "proveedor")
    if pr.get("jitter") is not None and pr["jitter"] > 30 and pr.get("max", 0) > 100:
        c("media", "Picos de latencia en tu WiFi",
          f"El ping a tu propio router llega hasta {pr['max']:.0f} ms (varía ±{pr['jitter']} ms); por WiFi sano debería quedarse bajo 10 ms. "
          "En juegos y llamadas se siente como tirones.",
          ["En Mac, la causa más común es AirDrop/Handoff (AWDL): Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado." if plataforma.ES_MAC else
           "Actualiza el controlador WiFi de esta computadora y desactiva el ahorro de energía del adaptador (Administrador de dispositivos → adaptador WiFi → Administración de energía).",
           "Acércate al router o usa la banda de 5 GHz.",
           "Repite el diagnóstico para confirmar."], "latencia")
    if pi.get("jitter") is not None and pi["jitter"] > 25:
        c("media", "Latencia inestable (jitter alto)",
          f"La latencia varía ±{pi['jitter']} ms: en juegos y videollamadas se nota como saltos.",
          ["Usa cable en la consola o la computadora de juego.",
           "Revisa que nadie esté descargando o subiendo archivos grandes (nube, actualizaciones).",
           "Activa QoS si tu router lo tiene (siguiente consejo)."], "latencia")

    # 2) velocidad vs plan
    por_wifi = bool(banda)
    if plan_b and bajada is not None and bajada < plan_b * 0.6:
        wifi_limita = por_wifi and ((senal is not None and senal < -67) or banda == "2.4 GHz" or (tasa and tasa < plan_b * 1.3))
        if wifi_limita:
            c("alta", "Tu WiFi limita la velocidad de esta computadora",
              f"Mediste {bajada:.0f} Mbps de {plan_b:.0f} contratados, conectado por WiFi {banda} a {senal} dBm"
              f"{f' con enlace de {tasa} Mbps' if tasa else ''}. Por cable o más cerca del router deberías ver más.",
              ["Conéctate a la red de 5 GHz (o 6 GHz) en vez de la de 2.4 GHz." if banda == "2.4 GHz" else "",
               "Acércate al router y repite el diagnóstico: si sube mucho, el problema es la cobertura.",
               "Para cubrir toda la casa: sistema mesh o un repetidor a medio camino (no junto al equipo lejano).",
               "Prueba por cable: si por cable llega al plan, tu internet está bien y solo hay que mejorar el WiFi."], "wifi")
        else:
            c("alta", "Tu internet llega por debajo de lo contratado",
              f"Mediste {bajada:.0f} Mbps de {plan_b:.0f} contratados{' por cable' if not por_wifi else ' con buena señal WiFi'}.",
              ["Repite la prueba a otra hora (de noche hay menos saturación).",
               "Reinicia el módem/router desenchufándolo 30 segundos.",
               "Si sigue bajo, llama a tu proveedor: SPIDERNET guarda las mediciones nocturnas como evidencia."], "proveedor")
    elif plan_s and subida is not None and subida < plan_s * 0.5:
        c("media", "La subida está muy por debajo de tu plan",
          f"Mediste {subida:.0f} Mbps de subida de {plan_s:.0f} contratados: afecta videollamadas, streaming y la nube.",
          ["Repite la prueba por cable.", "Si por cable sigue baja, repórtalo a tu proveedor."], "proveedor")

    # 3) bufferbloat
    if bloat is not None and bloat >= 60:
        qos = ajuste(marca, "qos")
        pasos = [entra]
        if qos:
            pasos.append(f"Busca {qos}.")
            if plan_b and plan_s:
                pasos.append(f"Pon como límite el 90% de tu plan: bajada {plan_b * 0.9:.0f} Mbps y subida {plan_s * 0.9:.0f} Mbps.")
            pasos.append("Si tiene opción de prioridad, pon juegos y videollamadas arriba.")
        else:
            pasos.append(f"Los módems de proveedor ({nombre_marca}) normalmente no traen QoS. La solución es un router propio "
                         "con QoS adaptativo o SQM (por ejemplo ASUS u OpenWrt) conectado al módem.")
        pasos.append("Vuelve a correr el diagnóstico: la nota de LATENCIA_CARGA debería subir a A o B.")
        c("alta" if bloat >= 150 else "media", f"Bufferbloat: la latencia sube +{bloat} ms cuando la línea está ocupada",
          "Cuando alguien descarga o sube algo, se forma una fila en el módem y todo lo demás espera: lag en juegos, "
          "videollamadas que se congelan. Se arregla limitando un poco la velocidad para que la fila nunca se forme (QoS).", pasos, "latencia")

    # 4) WiFi de este equipo
    if banda == "2.4 GHz" and senal is not None and senal > -67:
        c("media", "Esta computadora está en 2.4 GHz teniendo buena señal",
          "La banda de 2.4 GHz es más lenta y saturada. Con buena señal, la de 5 GHz da varias veces más velocidad.",
          ["Conéctate a la red que termina en 5G / 5GHz.",
           f"Si tu router usa un solo nombre para ambas bandas y te deja en 2.4, puedes separarlas en {ajuste(marca, 'wifi')}."], "wifi")
    if senal is not None and senal < -72:
        c("alta" if senal < -78 else "media", f"Señal WiFi débil aquí ({senal} dBm)",
          "Con menos de -70 dBm la velocidad cae mucho y aparecen microcortes.",
          ["Coloca el router en un lugar central y alto, fuera de muebles y lejos de metal o espejos.",
           "Si la casa es grande o de varios pisos, un sistema mesh o un repetidor bien ubicado resuelve las zonas muertas.",
           "Los equipos fijos (TV, consola, computadora de escritorio) van mejor por cable."], "wifi")
    seg = (w.get("seguridad") or "").lower()
    if seg and (re.search(r"\bwep\b|none|open|abierta|ninguna", seg) or ("wpa" in seg and "wpa2" not in seg and "wpa3" not in seg)):
        c("alta", "Tu WiFi tiene seguridad débil",
          f"Tu red usa “{w.get('seguridad')}”: cualquiera cerca podría entrar o ver tu tráfico.",
          [entra, f"Busca la seguridad en {ajuste(marca, 'wifi')} y elige WPA2-PSK (AES) o WPA2/WPA3.",
           "Pon una contraseña larga (12+ caracteres). Tus equipos tendrán que volver a conectarse."], "seguridad")

    # 5) canales
    a = redes_analisis or {}
    if a.get("total"):
        p24, mejor24 = a["puntaje_24"], a["mejor_24"]
        otros = sorted(p24.values())
        if otros[-1] > 0 and p24[mejor24] < otros[-1] * 0.6:
            c("media", f"Canal menos saturado en 2.4 GHz: {mejor24}",
              f"Hay {a['en_24']} redes vecinas en 2.4 GHz. Interferencia por canal (menos es mejor) → "
              + " · ".join(f"{k}: {v}" for k, v in p24.items()) + ". Cámaras, enchufes y focos inteligentes usan esta banda.",
              [entra, f"Ve a {ajuste(marca, 'wifi')} de la red 2.4 GHz.",
               f"Cambia el canal de «Automático» a {mejor24} y el ancho de canal a 20 MHz.",
               "Usa solo 1, 6 u 11: son los únicos que no se enciman entre sí."], "wifi")
        if banda == "5 GHz" and a.get("mismo_canal_fuertes", 0) >= 2 and a.get("grupo_actual") != a.get("mejor_5"):
            c("baja", f"Tu canal de 5 GHz se comparte con {a['mismo_canal_fuertes']} redes fuertes",
              f"Estás en el canal {w.get('canal')}. El grupo de canales {a['mejor_5']} tiene menos vecinos.",
              [entra, f"En {ajuste(marca, 'wifi')} (red 5 GHz) elige un canal del grupo {a['mejor_5']}.",
               "Si tienes mesh o repetidores, ojo: algunas de esas redes fuertes pueden ser tus propios nodos."], "wifi")
        if a.get("nombres_ocultos"):
            notas.append("macOS oculta los nombres de las redes vecinas, así que el conteo puede incluir tus propias redes (otra banda, invitados o nodos).")

    # 6) DNS
    dns = d.get("dns") or {}
    validos = {n: r for n, r in dns.items() if r.get("mediana_ms") is not None and r.get("fallos", 9) <= 2}
    isp = validos.get("Proveedor")
    if validos and isp:
        mejor = min(validos, key=lambda n: validos[n]["mediana_ms"])
        if mejor != "Proveedor" and validos[mejor]["mediana_ms"] + 8 < isp["mediana_ms"]:
            ips = validos[mejor]["ips"]
            dnsr = ajuste(marca, "dns")
            c("baja", f"DNS más rápido: {mejor} ({validos[mejor]['mediana_ms']:.0f} ms vs {isp['mediana_ms']:.0f} ms)",
              "El DNS traduce los nombres de las páginas. Uno más rápido hace que todo empiece a cargar antes.",
              [f"Para toda la casa: {dnsr} → pon {ips[0]} y {ips[1]}." if dnsr else "",
               "Si tu módem no te deja cambiarlo, cámbialo en cada equipo:",
               f"   macOS: Ajustes del Sistema → Red → WiFi → Detalles → DNS → + {ips[0]} y {ips[1]}.",
               f"   Windows: Configuración → Red e Internet → WiFi → Propiedades del hardware → Asignación de servidor DNS → Editar → {ips[0]} / {ips[1]}.",
               "   Consolas: Ajustes de red → configuración manual / avanzada → DNS."], "dns")

    # 7) equipos
    eq = [e for e in (equipos or []) if not e.get("ausente")]
    if len(eq) >= 30 and info["tipo"] == "proveedor":
        c("media", f"{len(eq)} equipos para un módem de proveedor",
          "Los módems que da el proveedor tienen WiFi básico; con tantos equipos se saturan.",
          ["Considera un router propio o sistema mesh conectado al módem.",
           f"Después activa en el módem el DMZ (o modo puente) hacia tu router: {ajuste(marca, 'dmz')}. Así evitas el doble NAT."], "equipos")
    sin_vigilar = [e for e in eq if not e.get("vigilar") and not e.get("es_router") and not e.get("privada")]
    if eq and not any(e.get("vigilar") for e in (equipos or [])) and sin_vigilar:
        notas.append("Marca con 👁 en «Red y equipos» tus cámaras, enchufes o la consola: la vigilancia 24/7 te avisará si se desconectan.")

    # 8) buenas prácticas (siempre)
    if plataforma.ES_MAC and pi.get("jitter", 0) > 15 and not (pr.get("jitter", 0) > 30 and pr.get("max", 0) > 100):
        notas.append("En Mac, AirDrop/Handoff (AWDL) causan picos de latencia: Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado.")
    practicas = [("Cambia la contraseña de administrador del router", "Si sigue siendo la de la etiqueta, cualquiera en tu WiFi podría entrar a cambiar cosas.", "seguridad"),
                 ("Desactiva WPS", f"Es un agujero de seguridad conocido. {donde('wps') or ''}".strip(), "seguridad"),
                 ("Red de invitados para visitas y aparatos inteligentes", "Separa cámaras, focos y visitas de tus computadoras y celulares.", "seguridad"),
                 ("Mantén el firmware al día", donde("firmware") or "Busca «Actualizar firmware» en el router.", "seguridad")]
    if ajuste(marca, "reinicio"):
        practicas.append(("Reinicio semanal programado", f"Mantiene estable el router (de madrugada). {donde('reinicio')}", "estabilidad"))
    for t, p, cat in practicas:
        c("baja", t, p, [], cat)
    orden = {"alta": 0, "media": 1, "baja": 2}
    out.sort(key=lambda x: orden[x["prioridad"]])
    return out, notas
