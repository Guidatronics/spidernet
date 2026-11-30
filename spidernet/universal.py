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
from .datos import tr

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

# Las mismas rutas en inglés (los routers en inglés muestran estos nombres)
GENERICO_EN = {
    "wifi": "the WiFi / Wireless / WLAN menu → Advanced (channel and channel width are there)",
    "qos": "QoS / Bandwidth control / Traffic priority",
    "dns": "LAN → DHCP Server → primary and secondary DNS",
    "dmz": "NAT / Port forwarding / Security → DMZ",
    "upnp": "NAT / Advanced → UPnP",
    "reinicio": "System / Maintenance → Scheduled reboot",
    "wps": "WiFi / Wireless → WPS",
    "firmware": "System / Maintenance → Firmware upgrade",
}
AJUSTES_EN = {
    "asus": {"wifi": "Wireless → General", "qos": "Adaptive QoS (or Bandwidth → QoS)", "dns": "WAN → DNS Setting", "dmz": "WAN → DMZ",
             "upnp": "WAN → Enable UPnP", "reinicio": "Administration → System → Reboot scheduler", "wps": "Wireless → WPS",
             "firmware": "Administration → Firmware Upgrade"},
    "huawei": {"wifi": "WLAN → 2.4G / 5G Basic Network and Advanced Network (channel and width)",
               "dns": "LAN → LAN Host / DHCP Server Configuration (primary and secondary DNS)",
               "upnp": "Network Application → UPnP (or Forward Rules)", "firmware": "updated by your provider"},
    "zte": {"wifi": "Local Network → WLAN → Basic / Advanced", "dns": "Local Network → LAN → DHCP Server", "dmz": "Internet → Security / Port Forwarding → DMZ",
            "upnp": "Local Network → UPnP", "wps": "Local Network → WLAN → WPS", "firmware": "updated by your provider"},
    "tplink_deco": {"wifi": "Deco app → More → Wi-Fi (the app picks the channel automatically)", "qos": "Deco app → QoS",
                    "dns": "Deco app → More → Advanced → IPv4 → DNS", "dmz": "Deco app → More → Advanced → NAT Forwarding",
                    "upnp": "Deco app → More → Advanced → NAT Forwarding → UPnP", "reinicio": "Deco app → More → Reboot Schedule", "firmware": "Deco app → More → Update Deco"},
    "tplink": {"wifi": "Advanced → Wireless → Wireless Settings", "qos": "Advanced → QoS", "dns": "Advanced → Network → DHCP Server (or Internet → DNS)",
               "dmz": "Advanced → NAT Forwarding → DMZ", "upnp": "Advanced → NAT Forwarding → UPnP", "reinicio": "Advanced → System → Reboot Schedule",
               "wps": "Advanced → Wireless → WPS", "firmware": "Advanced → System → Firmware Update"},
    "netgear": {"wifi": "Advanced → Setup → Wireless Setup", "qos": "Advanced → Setup → QoS", "dns": "Basic → Internet → Domain Name Server (DNS) Address",
                "dmz": "Advanced → Setup → WAN Setup → Default DMZ Server"},
    "mikrotik": {"qos": "Queues → Simple Queues (use fq_codel/cake queue types to cut bufferbloat)"},
    "openwrt": {"wifi": "Network → Wireless → Edit", "qos": "Network → SQM QoS (package luci-app-sqm)",
                "dns": "Network → Interfaces → WAN → Advanced → Custom DNS", "reinicio": "System → Scheduled Tasks"},
    "ubiquiti": {"qos": "Settings → Internet → Smart Queues"},
    "google": {"wifi": "Google Home app → Wi-Fi → Network settings", "qos": "Google Home app → Wi-Fi → Device priority",
               "dns": "Google Home app → Wi-Fi → Settings → Advanced networking → DNS"},
    "eero": {"qos": "eero app → Settings → Optimize for conferencing and gaming", "dns": "eero app → Settings → Network settings → DNS"},
}
NOTAS_EN = {
    "asus": "Your router is ASUS! Switch to the full mode (Settings) so SPIDERNET can optimize it for you.",
    "tplink_deco": "Deco systems are managed from the Deco phone app.",
    "openwrt": "OpenWrt: automatic tuning is coming. Meanwhile, install the SQM package to fix bufferbloat.",
    "google": "Google/Nest WiFi is managed from the Google Home app and picks channels by itself.",
}
for _clave, _txt in NOTAS_EN.items():
    MARCAS[_clave]["nota_en"] = _txt


def ajuste(marca, clave):
    """Dónde está un ajuste en el router de esa marca (en el idioma del panel). None si esa marca no lo tiene."""
    info = MARCAS.get(marca, DESCONOCIDA)
    a = info.get("ajustes", {})
    if datos.IDIOMA == "en":
        en = AJUSTES_EN.get(marca, {})
        if clave in en:
            return en[clave]
        if clave in a:
            return None if a[clave] is None else a[clave]      # rutas que ya están en inglés (Huawei)
        return GENERICO_EN.get(clave)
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
    """Lista de consejos priorizados (no se aplica nada: son pasos para que tú los hagas). En el idioma del panel."""
    out, notas = [], []
    info = MARCAS.get(marca, DESCONOCIDA)
    nombre_marca = info["nombre"] if marca else tr("tu router", "your router")
    url = "http://" + cfg.get("router_ip", "")
    entra = tr(f"Entra a tu router ({url}) con el usuario y contraseña de la etiqueta del equipo (o los que tú pusiste).",
               f"Log into your router ({url}) with the username and password on the device's label (or the ones you set).")

    def c(prioridad, titulo, porque, pasos, cat):
        out.append({"prioridad": prioridad, "titulo": titulo, "porque": porque, "pasos": [p for p in pasos if p], "cat": cat})

    def donde(clave):
        a = ajuste(marca, clave)
        return tr(f"En {nombre_marca}: {a}.", f"On {nombre_marca}: {a}.") if a else None

    if info.get("nota"):
        notas.append(tr(info["nota"], info.get("nota_en", info["nota"])))
    if not diag:
        notas.append(tr("Ejecuta un diagnóstico (inicio) para recibir consejos sobre velocidad, latencia, WiFi y DNS.",
                        "Run a diagnosis (home) to get advice on speed, latency, Wi-Fi and DNS."))
    d = diag or {}
    w, q = d.get("wifi") or {}, d.get("calidad") or {}
    pr, pi = d.get("ping_router") or {}, d.get("ping_internet") or {}
    plan_b, plan_s = cfg.get("plan_bajada_mbps") or 0, cfg.get("plan_subida_mbps") or 0
    bajada, subida = q.get("bajada_mbps"), q.get("subida_mbps")
    senal, banda, tasa = w.get("senal"), w.get("banda"), w.get("tasa")
    bloat = q.get("bufferbloat_ms")

    # 1) pérdida y estabilidad
    if pr.get("perdida", 0) >= 3:
        c("alta", tr("Se pierden paquetes entre esta computadora y el router", "Packets are lost between this computer and the router"),
          tr(f"{pr['perdida']}% de pérdida hacia el router: el problema está en tu WiFi (o el cable), no en el proveedor.",
             f"{pr['perdida']}% loss to the router: the problem is your Wi-Fi (or the cable), not your provider."),
          [tr("Acércate al router o conecta esta computadora por cable para confirmar.", "Move closer to the router or plug this computer in by cable to confirm."),
           tr("Reinicia el router desenchufándolo 30 segundos.", "Restart the router by unplugging it for 30 seconds."),
           tr("Aleja el router de microondas, teléfonos inalámbricos, espejos y metal.", "Keep the router away from microwaves, cordless phones, mirrors and metal.")], "wifi")
    elif pi.get("perdida", 0) >= 3:
        c("alta", tr("Se pierden paquetes hacia internet", "Packets are lost on the way to the internet"),
          tr(f"{pi['perdida']}% de pérdida hacia internet pero el router responde bien: suele ser la línea del proveedor.",
             f"{pi['perdida']}% loss to the internet while the router answers fine: usually your provider's line."),
          [tr("Reinicia el módem del proveedor (desenchufa 30 s).", "Restart your provider's modem (unplug it for 30 s)."),
           tr("Si es fibra: revisa que el cable de fibra no esté doblado ni pisado.", "If it's fiber: check the fiber cable isn't bent or crushed."),
           tr("Si se repite, repórtalo a tu proveedor con el reporte semanal de SPIDERNET como evidencia.",
              "If it keeps happening, report it to your provider using SPIDERNET's weekly report as evidence.")], "proveedor")
    if pr.get("jitter") is not None and pr["jitter"] > 30 and pr.get("max", 0) > 100:
        c("media", tr("Picos de latencia en tu WiFi", "Latency spikes on your Wi-Fi"),
          tr(f"El ping a tu propio router llega hasta {pr['max']:.0f} ms (varía ±{pr['jitter']} ms); por WiFi sano debería quedarse bajo 10 ms. "
             "En juegos y llamadas se siente como tirones.",
             f"Ping to your own router reaches {pr['max']:.0f} ms (varies ±{pr['jitter']} ms); on healthy Wi-Fi it should stay under 10 ms. "
             "In games and calls it feels like stutters."),
          [tr("En Mac, la causa más común es AirDrop/Handoff (AWDL): Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado.",
              "On a Mac the usual cause is AirDrop/Handoff (AWDL): Settings → General → AirDrop & Handoff → 'Contacts Only' and Handoff off.") if plataforma.ES_MAC else
           tr("Actualiza el controlador WiFi de esta computadora y desactiva el ahorro de energía del adaptador (Administrador de dispositivos → adaptador WiFi → Administración de energía).",
              "Update this computer's Wi-Fi driver and turn off the adapter's power saving (Device Manager → Wi-Fi adapter → Power Management)."),
           tr("Acércate al router o usa la banda de 5 GHz.", "Move closer to the router or use the 5 GHz band."),
           tr("Repite el diagnóstico para confirmar.", "Run the diagnosis again to confirm.")], "latencia")
    if pi.get("jitter") is not None and pi["jitter"] > 25:
        c("media", tr("Latencia inestable (jitter alto)", "Unstable latency (high jitter)"),
          tr(f"La latencia varía ±{pi['jitter']} ms: en juegos y videollamadas se nota como saltos.",
             f"Latency varies ±{pi['jitter']} ms: in games and video calls it shows as jumps."),
          [tr("Usa cable en la consola o la computadora de juego.", "Use a cable for the console or gaming computer."),
           tr("Revisa que nadie esté descargando o subiendo archivos grandes (nube, actualizaciones).", "Check nobody is downloading or uploading big files (cloud, updates)."),
           tr("Activa QoS si tu router lo tiene (siguiente consejo).", "Turn on QoS if your router has it (next tip).")], "latencia")

    # 2) velocidad vs plan
    por_wifi = bool(banda)
    if plan_b and bajada is not None and bajada < plan_b * 0.6:
        wifi_limita = por_wifi and ((senal is not None and senal < -67) or banda == "2.4 GHz" or (tasa and tasa < plan_b * 1.3))
        if wifi_limita:
            c("alta", tr("Tu WiFi limita la velocidad de esta computadora", "Your Wi-Fi limits this computer's speed"),
              tr(f"Mediste {bajada:.0f} Mbps de {plan_b:.0f} contratados, conectado por WiFi {banda} a {senal} dBm"
                 f"{f' con enlace de {tasa} Mbps' if tasa else ''}. Por cable o más cerca del router deberías ver más.",
                 f"You measured {bajada:.0f} Mbps of the {plan_b:.0f} you pay for, on {banda} Wi-Fi at {senal} dBm"
                 f"{f' with a {tasa} Mbps link' if tasa else ''}. By cable or closer to the router you should see more."),
              [tr("Conéctate a la red de 5 GHz (o 6 GHz) en vez de la de 2.4 GHz.", "Join the 5 GHz (or 6 GHz) network instead of 2.4 GHz.") if banda == "2.4 GHz" else "",
               tr("Acércate al router y repite el diagnóstico: si sube mucho, el problema es la cobertura.", "Move closer to the router and run the diagnosis again: if it jumps a lot, coverage is the problem."),
               tr("Para cubrir toda la casa: sistema mesh o un repetidor a medio camino (no junto al equipo lejano).", "To cover the whole home: a mesh system or an extender halfway (not next to the far device)."),
               tr("Prueba por cable: si por cable llega al plan, tu internet está bien y solo hay que mejorar el WiFi.", "Test by cable: if the cable reaches your plan, your internet is fine and only the Wi-Fi needs work.")], "wifi")
        else:
            c("alta", tr("Tu internet llega por debajo de lo contratado", "Your internet is below what you pay for"),
              tr(f"Mediste {bajada:.0f} Mbps de {plan_b:.0f} contratados{' por cable' if not por_wifi else ' con buena señal WiFi'}.",
                 f"You measured {bajada:.0f} Mbps of the {plan_b:.0f} you pay for{' over cable' if not por_wifi else ' with good Wi-Fi signal'}."),
              [tr("Repite la prueba a otra hora (de noche hay menos saturación).", "Repeat the test at another time (there's less congestion at night)."),
               tr("Reinicia el módem/router desenchufándolo 30 segundos.", "Restart the modem/router by unplugging it for 30 seconds."),
               tr("Si sigue bajo, llama a tu proveedor: SPIDERNET guarda las mediciones nocturnas como evidencia.", "If it stays low, call your provider: SPIDERNET keeps the nightly measurements as evidence.")], "proveedor")
    elif plan_s and subida is not None and subida < plan_s * 0.5:
        c("media", tr("La subida está muy por debajo de tu plan", "Upload is far below your plan"),
          tr(f"Mediste {subida:.0f} Mbps de subida de {plan_s:.0f} contratados: afecta videollamadas, streaming y la nube.",
             f"You measured {subida:.0f} Mbps upload of the {plan_s:.0f} you pay for: it hurts video calls, streaming and cloud backups."),
          [tr("Repite la prueba por cable.", "Repeat the test over cable."), tr("Si por cable sigue baja, repórtalo a tu proveedor.", "If it's still low over cable, report it to your provider.")], "proveedor")

    # 3) bufferbloat: ¿viene del WiFi o de la línea?
    origen = plataforma.origen_lag(q)
    if origen == "wifi" and bloat >= 40:
        gw = q.get("gw_lag_ms")
        c("alta" if bloat >= 100 else "media", tr(f"El lag (+{bloat} ms) viene de tu WiFi, no de tu proveedor", f"The lag (+{bloat} ms) comes from your Wi-Fi, not your provider"),
          tr(f"Mientras la línea estaba llena, el ping a tu propio router subió +{gw} ms: la fila se forma en el WiFi o en esta computadora. "
             "El QoS del router no arregla esto.",
             f"While the line was full, ping to your own router rose +{gw} ms: the queue forms on the Wi-Fi or this computer. "
             "Router QoS doesn't fix this."),
          [tr("Acércate al router o usa la red de 5 GHz.", "Move closer to the router or use the 5 GHz network."),
           tr("Para juegos y videollamadas, mejor por cable.", "For gaming and video calls, cable is best."),
           tr("Si la casa es grande, un nodo mesh cerca de donde más usas internet.", "If the home is big, a mesh node near where you use the internet most.")], "wifi")
    elif bloat is not None and bloat >= 60:
        qos = ajuste(marca, "qos")
        pasos = [entra]
        if qos:
            pasos.append(tr(f"Busca {qos}.", f"Find {qos}."))
            if plan_b and plan_s:
                pasos.append(tr(f"Pon como límite el 90% de tu plan: bajada {plan_b * 0.9:.0f} Mbps y subida {plan_s * 0.9:.0f} Mbps.",
                                f"Set the limit to 90% of your plan: download {plan_b * 0.9:.0f} Mbps and upload {plan_s * 0.9:.0f} Mbps."))
            pasos.append(tr("Si tiene opción de prioridad, pon juegos y videollamadas arriba.", "If it has a priority option, put gaming and video calls on top."))
        else:
            pasos.append(tr(f"Los módems de proveedor ({nombre_marca}) normalmente no traen QoS. La solución es un router propio "
                            "con QoS adaptativo o SQM (por ejemplo ASUS u OpenWrt) conectado al módem.",
                            f"ISP modems ({nombre_marca}) usually have no QoS. The fix is your own router "
                            "with adaptive QoS or SQM (for example ASUS or OpenWrt) connected to the modem."))
        pasos.append(tr("Vuelve a correr el diagnóstico: la nota de LATENCIA_CARGA debería subir a A o B.", "Run the diagnosis again: the LOADED_LATENCY grade should go up to A or B."))
        if origen == "linea":
            pasos.insert(1, tr(f"Medido: el ping a tu router casi no sube (+{q.get('gw_lag_ms')} ms), así que la fila está en la línea o el módem del proveedor: aquí el QoS sí ayuda.",
                               f"Measured: ping to your router barely rises (+{q.get('gw_lag_ms')} ms), so the queue is on the provider's line or modem: QoS does help here."))
        c("alta" if bloat >= 150 else "media", tr(f"Bufferbloat: la latencia sube +{bloat} ms cuando la línea está ocupada", f"Bufferbloat: latency rises +{bloat} ms when the line is busy"),
          tr("Cuando alguien descarga o sube algo, se forma una fila en el módem y todo lo demás espera: lag en juegos, "
             "videollamadas que se congelan. Se arregla limitando un poco la velocidad para que la fila nunca se forme (QoS).",
             "When someone downloads or uploads, a queue builds up in the modem and everything else waits: lag in games, "
             "frozen video calls. It's fixed by capping the speed slightly so the queue never forms (QoS)."), pasos, "latencia")

    # 4) WiFi de este equipo
    if banda == "2.4 GHz" and senal is not None and senal > -67:
        c("media", tr("Esta computadora está en 2.4 GHz teniendo buena señal", "This computer is on 2.4 GHz despite good signal"),
          tr("La banda de 2.4 GHz es más lenta y saturada. Con buena señal, la de 5 GHz da varias veces más velocidad.",
             "The 2.4 GHz band is slower and crowded. With good signal, 5 GHz gives several times the speed."),
          [tr("Conéctate a la red que termina en 5G / 5GHz.", "Join the network ending in 5G / 5GHz."),
           tr(f"Si tu router usa un solo nombre para ambas bandas y te deja en 2.4, puedes separarlas en {ajuste(marca, 'wifi')}.",
              f"If your router uses one name for both bands and keeps you on 2.4, you can split them in {ajuste(marca, 'wifi')}.")], "wifi")
    if senal is not None and senal < -72:
        c("alta" if senal < -78 else "media", tr(f"Señal WiFi débil aquí ({senal} dBm)", f"Weak Wi-Fi signal here ({senal} dBm)"),
          tr("Con menos de -70 dBm la velocidad cae mucho y aparecen microcortes.", "Below -70 dBm speed drops a lot and micro-dropouts appear."),
          [tr("Coloca el router en un lugar central y alto, fuera de muebles y lejos de metal o espejos.", "Put the router in a central, high spot, out of cabinets and away from metal or mirrors."),
           tr("Si la casa es grande o de varios pisos, un sistema mesh o un repetidor bien ubicado resuelve las zonas muertas.", "If the home is big or has several floors, a mesh system or a well-placed extender fixes dead zones."),
           tr("Los equipos fijos (TV, consola, computadora de escritorio) van mejor por cable.", "Fixed devices (TV, console, desktop) work better over cable.")], "wifi")
    seg = (w.get("seguridad") or "").lower()
    if seg and (re.search(r"\bwep\b|none|open|abierta|ninguna", seg) or ("wpa" in seg and "wpa2" not in seg and "wpa3" not in seg)):
        c("alta", tr("Tu WiFi tiene seguridad débil", "Your Wi-Fi has weak security"),
          tr(f"Tu red usa “{w.get('seguridad')}”: cualquiera cerca podría entrar o ver tu tráfico.", f"Your network uses “{w.get('seguridad')}”: anyone nearby could join or see your traffic."),
          [entra, tr(f"Busca la seguridad en {ajuste(marca, 'wifi')} y elige WPA2-PSK (AES) o WPA2/WPA3.", f"Find security in {ajuste(marca, 'wifi')} and choose WPA2-PSK (AES) or WPA2/WPA3."),
           tr("Pon una contraseña larga (12+ caracteres). Tus equipos tendrán que volver a conectarse.", "Use a long password (12+ characters). Your devices will need to reconnect.")], "seguridad")

    # 5) canales
    a = redes_analisis or {}
    if a.get("total"):
        p24, mejor24 = a["puntaje_24"], a["mejor_24"]
        otros = sorted(p24.values())
        if otros[-1] > 0 and p24[mejor24] < otros[-1] * 0.6:
            puntajes = " · ".join(f"{k}: {v}" for k, v in p24.items())
            c("media", tr(f"Canal menos saturado en 2.4 GHz: {mejor24}", f"Least crowded 2.4 GHz channel: {mejor24}"),
              tr(f"Hay {a['en_24']} redes vecinas en 2.4 GHz. Interferencia por canal (menos es mejor) → {puntajes}. Cámaras, enchufes y focos inteligentes usan esta banda.",
                 f"There are {a['en_24']} neighbour networks on 2.4 GHz. Interference per channel (lower is better) → {puntajes}. Cameras, smart plugs and bulbs use this band."),
              [entra, tr(f"Ve a {ajuste(marca, 'wifi')} de la red 2.4 GHz.", f"Go to {ajuste(marca, 'wifi')} for the 2.4 GHz network."),
               tr(f"Cambia el canal de «Automático» a {mejor24} y el ancho de canal a 20 MHz.", f"Change the channel from “Auto” to {mejor24} and the channel width to 20 MHz."),
               tr("Usa solo 1, 6 u 11: son los únicos que no se enciman entre sí.", "Use only 1, 6 or 11: they're the only ones that don't overlap.")], "wifi")
        if banda == "5 GHz" and a.get("mismo_canal_fuertes", 0) >= 2 and a.get("grupo_actual") != a.get("mejor_5"):
            c("baja", tr(f"Tu canal de 5 GHz se comparte con {a['mismo_canal_fuertes']} redes fuertes", f"Your 5 GHz channel is shared with {a['mismo_canal_fuertes']} strong networks"),
              tr(f"Estás en el canal {w.get('canal')}. El grupo de canales {a['mejor_5']} tiene menos vecinos.", f"You're on channel {w.get('canal')}. Channel group {a['mejor_5']} has fewer neighbours."),
              [entra, tr(f"En {ajuste(marca, 'wifi')} (red 5 GHz) elige un canal del grupo {a['mejor_5']}.", f"In {ajuste(marca, 'wifi')} (5 GHz network) pick a channel in group {a['mejor_5']}."),
               tr("Si tienes mesh o repetidores, ojo: algunas de esas redes fuertes pueden ser tus propios nodos.", "If you have mesh or extenders, careful: some of those strong networks may be your own nodes.")], "wifi")
        if a.get("nombres_ocultos"):
            notas.append(tr("macOS oculta los nombres de las redes vecinas, así que el conteo puede incluir tus propias redes (otra banda, invitados o nodos).",
                            "macOS hides neighbour network names, so the count may include your own networks (other band, guest or nodes)."))

    # 6) DNS
    dns = d.get("dns") or {}
    validos = {n: r for n, r in dns.items() if r.get("mediana_ms") is not None and r.get("fallos", 9) <= 2}
    isp = validos.get("Proveedor")
    if validos and isp:
        mejor = min(validos, key=lambda n: validos[n]["mediana_ms"])
        if mejor != "Proveedor" and validos[mejor]["mediana_ms"] + 8 < isp["mediana_ms"]:
            ips = validos[mejor]["ips"]
            dnsr = ajuste(marca, "dns")
            ms_m, ms_i = f"{validos[mejor]['mediana_ms']:.0f}", f"{isp['mediana_ms']:.0f}"
            c("baja", tr(f"DNS más rápido: {mejor} ({ms_m} ms vs {ms_i} ms)", f"Faster DNS: {mejor} ({ms_m} ms vs {ms_i} ms)"),
              tr("El DNS traduce los nombres de las páginas. Uno más rápido hace que todo empiece a cargar antes.",
                 "DNS turns site names into addresses. A faster one makes everything start loading sooner."),
              [tr(f"Para toda la casa: {dnsr} → pon {ips[0]} y {ips[1]}.", f"For the whole home: {dnsr} → set {ips[0]} and {ips[1]}.") if dnsr else "",
               tr("Si tu módem no te deja cambiarlo, cámbialo en cada equipo:", "If your modem won't let you change it, change it on each device:"),
               tr(f"   macOS: Ajustes del Sistema → Red → WiFi → Detalles → DNS → + {ips[0]} y {ips[1]}.", f"   macOS: System Settings → Network → Wi-Fi → Details → DNS → + {ips[0]} and {ips[1]}."),
               tr(f"   Windows: Configuración → Red e Internet → WiFi → Propiedades del hardware → Asignación de servidor DNS → Editar → {ips[0]} / {ips[1]}.",
                  f"   Windows: Settings → Network & internet → Wi-Fi → Hardware properties → DNS server assignment → Edit → {ips[0]} / {ips[1]}."),
               tr("   Consolas: Ajustes de red → configuración manual / avanzada → DNS.", "   Consoles: Network settings → manual / advanced setup → DNS.")], "dns")

    # 6b) CGNAT
    ruta = d.get("ruta") or {}
    if ruta.get("cgnat"):
        c("media", tr("Tu proveedor comparte tu IP (CGNAT)", "Your provider shares your IP (CGNAT)"),
          tr("El primer salto después de tu módem es una dirección privada: tu IP de internet la usan también otros clientes. "
             "Navegar funciona igual, pero desde fuera nadie puede entrar a tu casa: no funcionan una VPN propia, abrir puertos "
             "ni ver cámaras sin la nube del fabricante, y algunas consolas quedan en NAT estricto.",
             "The first hop after your modem is a private address: your internet IP is shared with other customers. "
             "Browsing works the same, but nothing from outside can reach your home: your own VPN, port forwarding and "
             "cameras without the maker's cloud won't work, and some consoles get strict NAT."),
          [tr("Llama o escribe a tu proveedor y pide una «IP pública» (sin CGNAT). Suele ser gratis; di que la necesitas para acceso remoto a cámaras o una VPN.",
              "Call or chat with your provider and ask for a “public IP” (no CGNAT). It's often free; say you need it for remote camera access or a VPN."),
           tr("No necesitas IP fija: con un DDNS (por ejemplo el gratuito de ASUS) basta.", "You don't need a static IP: a DDNS name (for example ASUS's free one) is enough."),
           tr("Mientras tanto, para entrar a tu red desde fuera usa algo que no dependa de abrir puertos, como Tailscale o la nube de tus cámaras.",
              "Meanwhile, to reach your network from outside use something that doesn't need open ports, like Tailscale or your cameras' cloud.")],
          "proveedor")
    elif ruta.get("cgnat") is False:
        notas.append(tr("Tienes IP pública (sin CGNAT): puedes usar una VPN en tu router o abrir puertos si algún día lo necesitas.",
                        "You have a public IP (no CGNAT): you can run a VPN on your router or open ports if you ever need to."))

    # 7) equipos
    eq = [e for e in (equipos or []) if not e.get("ausente")]
    if len(eq) >= 30 and info["tipo"] == "proveedor":
        c("media", tr(f"{len(eq)} equipos para un módem de proveedor", f"{len(eq)} devices on an ISP modem"),
          tr("Los módems que da el proveedor tienen WiFi básico; con tantos equipos se saturan.", "ISP-supplied modems have basic Wi-Fi; with that many devices they get overloaded."),
          [tr("Considera un router propio o sistema mesh conectado al módem.", "Consider your own router or mesh system connected to the modem."),
           tr(f"Después activa en el módem el DMZ (o modo puente) hacia tu router: {ajuste(marca, 'dmz')}. Así evitas el doble NAT.",
              f"Then enable DMZ (or bridge mode) on the modem towards your router: {ajuste(marca, 'dmz')}. That avoids double NAT.")], "equipos")
    sin_vigilar = [e for e in eq if not e.get("vigilar") and not e.get("es_router") and not e.get("privada")]
    if eq and not any(e.get("vigilar") for e in (equipos or [])) and sin_vigilar:
        notas.append(tr("Marca con 👁 en «Red y equipos» tus cámaras, enchufes o la consola: la vigilancia 24/7 te avisará si se desconectan.",
                        "Mark your cameras, plugs or console with 👁 in “Network and devices”: the 24/7 watchdog will alert you if they disconnect."))

    # 8) buenas prácticas (siempre)
    if plataforma.ES_MAC and pi.get("jitter", 0) > 15 and not (pr.get("jitter", 0) > 30 and pr.get("max", 0) > 100):
        notas.append(tr("En Mac, AirDrop/Handoff (AWDL) causan picos de latencia: Ajustes → General → AirDrop y Handoff → 'Solo contactos' y Handoff apagado.",
                        "On a Mac, AirDrop/Handoff (AWDL) cause latency spikes: Settings → General → AirDrop & Handoff → 'Contacts Only' and Handoff off."))
    practicas = [(tr("Cambia la contraseña de administrador del router", "Change the router's admin password"),
                  tr("Si sigue siendo la de la etiqueta, cualquiera en tu WiFi podría entrar a cambiar cosas.", "If it's still the one on the label, anyone on your Wi-Fi could log in and change things."), "seguridad"),
                 (tr("Desactiva WPS", "Turn off WPS"), (tr("Es un agujero de seguridad conocido.", "It's a well-known security hole.") + " " + (donde("wps") or "")).strip(), "seguridad"),
                 (tr("Red de invitados para visitas y aparatos inteligentes", "Guest network for visitors and smart gadgets"),
                  tr("Separa cámaras, focos y visitas de tus computadoras y celulares.", "Keeps cameras, bulbs and visitors apart from your computers and phones."), "seguridad"),
                 (tr("Mantén el firmware al día", "Keep the firmware up to date"), donde("firmware") or tr("Busca «Actualizar firmware» en el router.", "Look for “Firmware update” on the router."), "seguridad")]
    if ajuste(marca, "reinicio"):
        practicas.append((tr("Reinicio semanal programado", "Scheduled weekly reboot"), tr("Mantiene estable el router (de madrugada).", "Keeps the router stable (in the early morning).") + " " + donde("reinicio"), "estabilidad"))
    for t, p, cat in practicas:
        c("baja", t, p, [], cat)
    orden = {"alta": 0, "media": 1, "baja": 2}
    out.sort(key=lambda x: orden[x["prioridad"]])
    return out, notas
