"""
Todo lo que depende del sistema operativo (macOS / Windows) vive aquí, para que el resto
del programa sea igual en ambos. Solo usa la biblioteca estándar de Python y herramientas
que ya trae el sistema (ssh, curl, ping del sistema no: medimos latencia con TCP).
"""
from __future__ import annotations

import json
import os
import random
import re
import shutil
import socket
import statistics
import struct
import subprocess
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ES_WIN = sys.platform.startswith("win")
EMPAQUETADO = getattr(sys, "frozen", False)          # ejecutable hecho con PyInstaller (no necesita Python)
ES_MAC = sys.platform == "darwin"
SIN_VENTANA = 0x08000000 if ES_WIN else 0          # CREATE_NO_WINDOW: que no parpadeen consolas en Windows
CODIFICACION = "oem" if ES_WIN else "utf-8"         # netsh/powershell escriben en la página de códigos OEM


def run(cmd, timeout=60, entrada=None, env=None):
    """Ejecuta un comando sin shell. Devuelve (código, salida, error); nunca lanza excepción."""
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=entrada,
                           encoding=CODIFICACION, errors="replace", creationflags=SIN_VENTANA,
                           env={**os.environ, **(env or {})})
        return p.returncode, p.stdout or "", p.stderr or ""
    except FileNotFoundError:
        return 127, "", f"no se encontró el programa: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", "tiempo agotado"


def powershell(script, timeout=60, env=None):
    return run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                "-Command", script], timeout=timeout, env=env)


def _tr(es, en):
    """Idioma del panel (plataforma no importa datos para evitar un ciclo)."""
    datos = sys.modules.get(__package__ + ".datos") if __package__ else None
    return en if datos is not None and getattr(datos, "IDIOMA", "es") == "en" else es


def _sin_acentos(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


# ───────────────────────── red local ─────────────────────────
def puerta_de_enlace():
    """IP del router (puerta de enlace predeterminada) o None."""
    if ES_MAC:
        _, out, _ = run(["route", "-n", "get", "default"])
        m = re.search(r"gateway:\s*([\d.]+)", out)
        return m.group(1) if m else None
    if ES_WIN:
        _, out, _ = powershell("(Get-NetRoute -DestinationPrefix '0.0.0.0/0' | Sort-Object RouteMetric | "
                               "Select-Object -First 1).NextHop")
        m = re.search(r"\d+\.\d+\.\d+\.\d+", out)
        return m.group(0) if m else None
    _, out, _ = run(["ip", "route", "show", "default"])
    m = re.search(r"via ([\d.]+)", out)
    return m.group(1) if m else None


def info_wifi():
    """Banda, canal, señal (dBm) y tasa de enlace del WiFi de ESTE equipo. {} si va por cable."""
    if ES_MAC:
        _, out, _ = run(["system_profiler", "SPAirPortDataType"], timeout=40)
        return parsear_wifi_mac(out)
    if ES_WIN:
        _, out, _ = run(["netsh", "wlan", "show", "interfaces"], timeout=20)
        return parsear_wifi_windows(out)
    return {}


def parsear_wifi_mac(out):
    blk = out.split("Current Network Information:", 1)
    if len(blk) < 2:
        return {}
    b = blk[1].split("Other Local Wi-Fi Networks", 1)[0]
    d = {}
    for k, rx in {"phy": r"PHY Mode:\s*(\S+)", "canal": r"Channel:\s*(\d+)",
                  "banda": r"Channel:\s*\d+\s*\((\d)", "ancho": r"Channel:.*?,\s*(\d+)MHz",
                  "senal": r"Signal / Noise:\s*(-?\d+)", "tasa": r"Transmit Rate:\s*(\d+)",
                  "seguridad": r"Security:\s*(.+)", "ruido": r"Signal / Noise:.*?/\s*(-?\d+)"}.items():
        m = re.search(rx, b)
        if m:
            d[k] = int(m.group(1)) if re.fullmatch(r"-?\d+", m.group(1)) else m.group(1)
    if "banda" in d:
        d["banda"] = {2: "2.4 GHz", 5: "5 GHz", 6: "6 GHz"}.get(d["banda"], str(d["banda"]))
    return d


def parsear_wifi_windows(out):
    """netsh wlan show interfaces, en inglés o español (las etiquetas cambian con el idioma)."""
    campos = {}
    for linea in out.splitlines():
        m = re.match(r"^\s*([^:]+?)\s*:\s*(.+?)\s*$", linea)
        if m:
            campos[_sin_acentos(m.group(1))] = m.group(2)
    if not campos:
        return {}
    estado = next((v for k, v in campos.items() if k in ("state", "estado")), "")
    if estado and _sin_acentos(estado) not in ("connected", "conectado"):
        return {}
    d = {}
    for k, v in campos.items():
        if k in ("channel", "canal"):
            d["canal"] = int(re.sub(r"\D", "", v) or 0)
        elif k in ("signal", "senal"):
            pct = int(re.sub(r"\D", "", v) or 0)
            d["senal"] = round(pct / 2 - 100)            # aproximación estándar % → dBm
            d["senal_pct"] = pct
        elif k in ("radio type", "tipo de radio"):
            d["phy"] = v
        elif k.startswith(("receive rate", "velocidad de recepcion")):
            d["tasa"] = int(float(re.sub(r"[^\d.]", "", v) or 0))
        elif k in ("band", "banda"):
            d["banda"] = v.replace(",", ".")
        elif k in ("authentication", "autenticacion"):
            d["seguridad"] = v
        elif k in ("ssid",):
            d["ssid"] = v
        elif k in ("bssid",):
            d["bssid"] = v.lower()
        elif k in ("physical address", "direccion fisica"):
            d["mac"] = v.lower()
    if "banda" not in d and d.get("canal"):
        d["banda"] = "2.4 GHz" if d["canal"] <= 14 else "5 GHz"
    return d


def mac_wifi():
    """MAC con la que ESTE equipo está conectado al WiFi (en macOS puede ser la «dirección privada» de esa red)."""
    if ES_MAC:
        _, out, _ = run(["networksetup", "-listallhardwareports"])
        m = re.search(r"Hardware Port: Wi-Fi\s*\nDevice: (\S+)", out)
        _, out, _ = run(["ifconfig", m.group(1) if m else "en0"])
        m = re.search(r"ether\s+([0-9a-f:]{17})", out)
        return m.group(1).upper() if m else ""
    if ES_WIN:
        return (info_wifi().get("mac") or "").replace("-", ":").upper()
    return ""


def descarga_rapida(segundos=6, flujos=4):
    """Descarga corta en paralelo desde Cloudflare (pedazos de 25 MB): lo que da la conexión en este lugar."""
    curl = curl_bin()
    if not curl or cloudflare_limitado(curl):
        return None
    fin = time.time() + segundos

    def uno(_):
        total = 0
        while time.time() < fin - 0.3:
            resta = max(1, int(fin - time.time()))
            _, out, _ = run([curl, "-s", "-o", os.devnull, "-m", str(resta), "-w", "%{size_download}",
                             "https://speed.cloudflare.com/__down?bytes=25000000"], timeout=resta + 5)
            try:
                n = int(float(out.strip() or 0))
            except ValueError:
                n = 0
            if n <= 1:
                break
            total += n
        return total
    t0 = time.time()
    with ThreadPoolExecutor(flujos) as ex:
        total = sum(ex.map(uno, range(flujos)))
    return round(total * 8 / max(time.time() - t0, 1) / 1e6, 1) if total else None


def latencia(host, puerto=443, n=10, timeout=2.0, pausa=0.15):
    """Latencia por conexión TCP (no necesita permisos de administrador ni depende del idioma)."""
    tiempos, fallos = [], 0
    for _ in range(n):
        t = time.perf_counter()
        try:
            with socket.create_connection((host, puerto), timeout=timeout):
                tiempos.append((time.perf_counter() - t) * 1000)
        except OSError:
            fallos += 1
        time.sleep(pausa)
    if not tiempos:
        return {"host": host, "perdida": 100.0}
    return {"host": host, "perdida": round(fallos / n * 100, 1), "min": round(min(tiempos), 1),
            "prom": round(statistics.mean(tiempos), 1), "max": round(max(tiempos), 1),
            "jitter": round(statistics.pstdev(tiempos), 1)}


def latencia_router(ip, n=10):
    """Prueba los puertos típicos del router (SSH y web)."""
    for puerto in (22, 80, 443, 8443):
        r = latencia(ip, puerto, n=2, timeout=1.0, pausa=0)
        if r.get("perdida", 100) < 100:
            return latencia(ip, puerto, n=n)
    return {"host": ip, "perdida": 100.0}


def consulta_dns(servidor, dominio, timeout=2.0):
    """Tiempo (ms) de una consulta DNS tipo A por UDP, armada a mano (sin dig/nslookup)."""
    ident = random.randint(0, 65535)
    pregunta = b"".join(bytes([len(p)]) + p.encode() for p in dominio.split(".")) + b"\x00"
    paquete = struct.pack(">HHHHHH", ident, 0x0100, 1, 0, 0, 0) + pregunta + struct.pack(">HH", 1, 1)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        t = time.perf_counter()
        try:
            s.sendto(paquete, (servidor, 53))
            while True:
                datos, _ = s.recvfrom(2048)
                if len(datos) >= 2 and struct.unpack(">H", datos[:2])[0] == ident:
                    return round((time.perf_counter() - t) * 1000, 1)
        except OSError:
            return None


def contar_dispositivos():
    """Equipos con dirección MAC en la tabla ARP (sin vacíos, broadcast ni multicast)."""
    _, out, _ = run(["arp", "-a"], timeout=20)
    ips = set()
    for linea in out.splitlines():
        ip = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", linea)
        mac = re.search(r"\b([0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}\b", linea)
        if ip and mac and not mac.group(0).lower().replace("-", ":").startswith(("ff:ff:ff", "01:00:5e", "33:33")):
            ips.add(ip.group(1))
    return len(ips)


# ───────────────────────── redes WiFi vecinas (escaneo desde ESTE equipo) ─────────────────────────
def escanear_redes():
    """Redes WiFi que ve esta computadora. Devuelve (redes, aviso). Cada red: ssid, canal, banda, ancho, senal, seguridad.
    macOS oculta los nombres (<redacted>) pero da canal y a veces señal; Windows da todo."""
    if ES_MAC:
        # macOS devuelve solo lo que tiene en caché, distinto cada vez: dos pasadas y se combinan
        pasadas = []
        for _ in range(2):
            _, out, _ = run(["system_profiler", "SPAirPortDataType"], timeout=40)
            pasadas.append(parsear_redes_mac(out))
        redes = unir_escaneos(pasadas)
        return redes, "" if redes else _tr("macOS no devolvió redes vecinas (¿WiFi apagado?).", "macOS returned no neighbour networks (Wi-Fi off?).")
    if ES_WIN:
        _, out, err = run(["netsh", "wlan", "show", "networks", "mode=bssid"], timeout=30)
        redes = parsear_redes_windows(out)
        if not redes and re.search(r"ubicaci|location", _sin_acentos(out + err)):
            return [], _tr("Windows pide permiso de Ubicación para ver redes WiFi: Configuración → Privacidad → Ubicación → actívala.",
                           "Windows needs Location permission to see Wi-Fi networks: Settings → Privacy → Location → turn it on.")
        return redes, "" if redes else _tr("Windows no devolvió redes vecinas (¿WiFi apagado o equipo por cable?).", "Windows returned no neighbour networks (Wi-Fi off or wired?).")
    return [], _tr("El escaneo de redes solo está disponible en macOS y Windows.", "Network scanning is only available on macOS and Windows.")


def unir_escaneos(pasadas):
    """Combina varios escaneos sin duplicar: por cada tipo de red (canal, banda, ancho, seguridad, nombre)
    se queda con la pasada que vio más, y con la señal más fuerte conocida."""
    mejor = {}
    for lista in pasadas:
        grupos = {}
        for r in lista:
            grupos.setdefault((r.get("canal"), r.get("banda"), r.get("ancho"), r.get("seguridad"), r.get("ssid")), []).append(dict(r))
        for k, g in grupos.items():
            previo = mejor.get(k, [])
            senales = sorted((x["senal"] for x in previo + g if x.get("senal") is not None), reverse=True)
            elegido = g if len(g) > len(previo) else previo
            for i, x in enumerate(elegido):
                x["senal"] = senales[i] if i < len(senales) else None
            mejor[k] = elegido
    return [r for g in mejor.values() for r in g]


def _banda_por_canal(canal, texto=""):
    if "6" in texto and "GHz" in texto and not texto.startswith("2"):
        return "6 GHz"
    return "2.4 GHz" if canal <= 14 else "5 GHz"


def parsear_redes_mac(out):
    lineas = out.splitlines()
    try:
        i = next(n for n, l in enumerate(lineas) if l.strip() == "Other Local Wi-Fi Networks:")
    except StopIteration:
        return []
    base = len(lineas[i]) - len(lineas[i].lstrip())
    redes, actual = [], None
    for l in lineas[i + 1:]:
        if not l.strip():
            continue
        sangria = len(l) - len(l.lstrip())
        if sangria <= base:
            break
        t = l.strip()
        if sangria == base + 2 and t.endswith(":"):
            actual = {"ssid": "" if t[:-1] == "<redacted>" else t[:-1], "senal": None}
            redes.append(actual)
            continue
        if actual is None:
            continue
        m = re.match(r"Channel:\s*(\d+)\s*\(([^,)]*)(?:,\s*(\d+)MHz)?", t)
        if m:
            actual["canal"] = int(m.group(1))
            actual["banda"] = {"2GHz": "2.4 GHz", "5GHz": "5 GHz", "6GHz": "6 GHz"}.get(m.group(2).strip(), _banda_por_canal(int(m.group(1))))
            actual["ancho"] = int(m.group(3)) if m.group(3) else None
        m = re.match(r"Signal / Noise:\s*(-?\d+)", t)
        if m:
            actual["senal"] = int(m.group(1))
        m = re.match(r"Security:\s*(.+)", t)
        if m:
            actual["seguridad"] = m.group(1)
    return [r for r in redes if r.get("canal")]


def parsear_redes_windows(out):
    """netsh wlan show networks mode=bssid (inglés o español): una entrada por cada punto de acceso (BSSID)."""
    redes, ssid, seg, actual = [], "", "", None
    for linea in out.splitlines():
        m = re.match(r"^SSID\s+\d+\s*:\s*(.*)$", linea.strip())
        if m:
            ssid, seg, actual = m.group(1).strip(), "", None
            continue
        m = re.match(r"^\s*([^:]+?)\s*:\s*(.+?)\s*$", linea)
        if not m:
            continue
        k, v = _sin_acentos(m.group(1)), m.group(2)
        if k.startswith("bssid"):
            actual = {"ssid": ssid, "seguridad": seg, "senal": None}
            redes.append(actual)
        elif k in ("authentication", "autenticacion"):
            seg = v
        elif actual is None:
            continue
        elif k in ("signal", "senal"):
            actual["senal"] = round(int(re.sub(r"\D", "", v) or 0) / 2 - 100)
        elif k in ("channel", "canal"):
            actual["canal"] = int(re.sub(r"\D", "", v) or 0)
        elif k in ("band", "banda"):
            actual["banda"] = v.replace(",", ".")
    for r in redes:
        if r.get("canal") and "banda" not in r:
            r["banda"] = _banda_por_canal(r["canal"])
    return [r for r in redes if r.get("canal")]


# ───────────────────────── equipos de la red local (sin entrar al router) ─────────────────────────
def ip_local():
    """IP de esta computadora en la red de casa (sin enviar nada: un socket UDP no transmite al 'conectar')."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("1.1.1.1", 53))
            return s.getsockname()[0]
    except OSError:
        return None


def normalizar_mac(mac):
    partes = re.split(r"[:-]", mac.strip().lower())
    return ":".join(p.zfill(2) for p in partes) if len(partes) == 6 else ""


def tabla_arp():
    """{ip: {"mac", "nombre"}} de la tabla ARP (macOS incluye el nombre del equipo si lo conoce)."""
    _, out, _ = run(["arp", "-a"], timeout=20)
    return parsear_arp(out)


def parsear_arp(out):
    tabla = {}
    for linea in out.splitlines():
        ip = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", linea)
        mac = re.search(r"\b([0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}\b", linea)
        if not (ip and mac):
            continue
        m = normalizar_mac(mac.group(0))
        if not m or m.startswith(("ff:ff:ff", "01:00:5e", "33:33")):
            continue
        nombre = re.match(r"^\s*([^\s?(][^\s(]*)\s+\(", linea)
        tabla[ip.group(1)] = {"mac": m, "nombre": nombre.group(1) if nombre else ""}
    return tabla


def despertar_subred(ip_base):
    """Manda un paquete UDP vacío a cada IP de la red /24: obliga al sistema a preguntar (ARP) quién
    está en cada dirección, así aparecen en la tabla ARP aunque no hayan hablado con esta computadora."""
    prefijo = ".".join(ip_base.split(".")[:3])
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setblocking(False)
        for vuelta in range(2):
            for i in range(1, 255):
                try:
                    s.sendto(b"", (f"{prefijo}.{i}", 9))      # puerto 9 = "discard": nadie responde nada
                except OSError:
                    pass
                if i % 32 == 0:
                    time.sleep(0.02)
            time.sleep(0.8)


def nombres_dns(ips, limite=3.0):
    """Nombre de cada IP por DNS inverso (el router suele conocer el nombre de sus equipos)."""
    res = {}

    def uno(ip):
        try:
            return ip, socket.gethostbyaddr(ip)[0]
        except OSError:
            return ip, ""
    ex = ThreadPoolExecutor(16)
    futuros = [ex.submit(uno, ip) for ip in ips]
    fin = time.time() + limite
    for f in futuros:
        try:
            ip, n = f.result(timeout=max(0.05, fin - time.time()))
            if n and not re.fullmatch(r"[\d.]+", n):
                res[ip] = n
        except Exception:
            pass
    ex.shutdown(wait=False, cancel_futures=True)
    return res


def ping(ip, timeout_ms=1000):
    """Ping del sistema (ICMP). Se considera vivo solo si hay respuesta real (TTL=), porque en Windows
    'host inaccesible' también sale con código 0."""
    if ES_WIN:
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    elif ES_MAC:
        cmd = ["ping", "-c", "1", "-W", str(timeout_ms), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, timeout_ms // 1000)), ip]
    _, out, _ = run(cmd, timeout=timeout_ms / 1000 + 4)
    return bool(re.search(r"ttl[=:]", out, re.I))


def mac_privada(mac):
    """MAC aleatoria/privada (celulares y computadoras modernas): segundo dígito 2, 6, A o E."""
    try:
        return bool(int(mac[1], 16) & 2)
    except (ValueError, IndexError):
        return False



# ───────────────────────── ruta a internet (CGNAT) ─────────────────────────
def ruta_internet(destino="1.1.1.1", saltos=6):
    """IPs de los primeros saltos hacia internet (None donde no hubo respuesta)."""
    if ES_WIN:
        _, out, _ = run(["tracert", "-d", "-h", str(saltos), "-w", "800", destino], timeout=60)
    elif shutil.which("traceroute"):
        _, out, _ = run(["traceroute", "-n", "-q", "1", "-w", "1", "-m", str(saltos), destino], timeout=60)
    else:
        return []
    return parsear_ruta(out)


def parsear_ruta(out):
    """Salida de traceroute (macOS/Linux) o tracert (Windows, cualquier idioma) → lista de IPs por salto."""
    ruta = []
    for linea in out.splitlines():
        if not re.match(r"^\s*\d+\s", linea):
            continue
        ips = re.findall(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])", linea)
        ruta.append(ips[-1] if ips else None)
    return ruta


def es_cgnat(ruta, puerta=None):
    """True si el primer salto del proveedor (después de tu router y del módem de casa) es una dirección
    privada o 100.64/10: tu proveedor comparte tu IP pública con otros clientes. None si no se sabe."""
    import ipaddress
    casa = True
    for ip in ruta:
        if ip is None:
            if not casa:
                return None
            continue
        if casa and (ip == puerta or ip.startswith("192.168.")):
            continue
        casa = False
        a = ipaddress.ip_address(ip)
        return a.is_private or a in ipaddress.ip_network("100.64.0.0/10")
    return None


# ───────────────────────── prueba de velocidad del equipo ─────────────────────────
def curl_bin():
    return shutil.which("curl.exe" if ES_WIN else "curl") or shutil.which("curl")


def latencia_icmp(ip, timeout_ms=1000):
    """Un ping del sistema con su tiempo en ms (None si no respondió)."""
    from .multiping import _icmp
    return _icmp(ip, timeout_ms)


def prueba_velocidad(puerta=None, internet="1.1.1.1"):
    """Velocidad y latencia bajo carga desde ESTE equipo. Mientras la línea está llena hace ping (como los juegos
    y las llamadas) a internet y al router de casa: si el ping al router también sube, el lag está en el WiFi o
    la red de casa; si solo sube el de internet, está en la línea del proveedor."""
    import threading
    destinos = {"inet": internet, **({"gw": puerta} if puerta else {})}
    base = {k: [] for k in destinos}
    carga = {k: [] for k in destinos}
    alto = threading.Event()
    for _ in range(5):
        for k, ip in destinos.items():
            ms = latencia_icmp(ip)
            if ms is not None:
                base[k].append(ms)
        time.sleep(0.2)

    def muestrear(k, ip):
        time.sleep(2)                                         # que la línea ya esté llena
        while not alto.is_set():
            ms = latencia_icmp(ip, 1500)
            if ms is not None:
                carga[k].append(ms)
            alto.wait(0.5)
    for k, ip in destinos.items():
        threading.Thread(target=muestrear, args=(k, ip), daemon=True).start()
    try:
        r = _prueba_equipo()
    finally:
        alto.set()
    if not r:
        return r
    for k in destinos:
        if base[k] and len(carga[k]) >= 3:
            b, c = statistics.median(base[k]), statistics.median(carga[k])
            r[f"{k}_base_ms"], r[f"{k}_carga_ms"], r[f"{k}_lag_ms"] = round(b, 1), round(c, 1), round(max(0, c - b))
    if "inet_lag_ms" in r and r.get("metodo", "").startswith("networkQuality"):
        # networkQuality mide también las colas de su propia prueba (RPM): para el lag "que se siente" usamos el ping
        r["bufferbloat_prueba_ms"] = r.get("bufferbloat_ms")
        r.update(rtt_base_ms=r["inet_base_ms"], latencia_cargada_ms=round(r["inet_carga_ms"]), bufferbloat_ms=r["inet_lag_ms"])
    return r


def origen_lag(calidad):
    """'wifi' si el lag bajo carga viene del WiFi o la red de casa, 'linea' si viene de la línea del proveedor,
    None si no hay lag que explicar o no se pudo medir."""
    q = calidad or {}
    bloat, gw = q.get("bufferbloat_ms"), q.get("gw_lag_ms")
    if bloat is None or gw is None or bloat < 30:
        return None
    return "wifi" if gw >= max(15, bloat * 0.5) else "linea"


def _prueba_equipo():
    if ES_MAC and shutil.which("networkQuality"):
        _, out, _ = run(["networkQuality", "-c"], timeout=120)
        try:
            d = json.loads(out)
            rpm = d.get("responsiveness") or 0
            base = d.get("base_rtt") or 0
            cargada = 60000 / rpm if rpm else 0
            return {"bajada_mbps": round(d.get("dl_throughput", 0) / 1e6, 1),
                    "subida_mbps": round(d.get("ul_throughput", 0) / 1e6, 1),
                    "rtt_base_ms": round(base, 1), "latencia_cargada_ms": round(cargada),
                    "bufferbloat_ms": round(max(0, cargada - base)), "metodo": "networkQuality (Apple)"}
        except ValueError:
            pass
    return _prueba_cloudflare()


def cloudflare_limitado(curl=None):
    """True si Cloudflare está limitando las pruebas desde esta conexión (error 429 tras muchas seguidas)."""
    curl = curl or curl_bin()
    if not curl:
        return False
    _, out, _ = run([curl, "-s", "-o", os.devnull, "-m", "6", "-w", "%{http_code}", "https://speed.cloudflare.com/__down?bytes=1000"], timeout=10)
    return out.strip() == "429"


def _prueba_cloudflare(flujos=6, segundos=10):
    curl = curl_bin()
    if not curl:
        return {}
    if cloudflare_limitado(curl):
        return {"limitado": True, "metodo": "Cloudflare (curl)"}
    base = latencia("speed.cloudflare.com", 443, n=6)
    if base.get("perdida", 100) == 100:
        return {}

    def fase(subida):
        bytes_tot, fin = [0], time.time() + segundos
        cargadas = []

        def un_flujo(_):
            # pedazos de 25 MB repetidos hasta agotar el tiempo (Cloudflare limita descargas muy grandes)
            while time.time() < fin - 0.5:
                restante = max(1, int(fin - time.time()))
                if subida:
                    cmd = [curl, "-s", "-o", os.devnull, "-m", str(restante + 2), "-w", "%{size_upload}",
                           "-X", "POST", "--data-binary", "@-", "https://speed.cloudflare.com/__up"]
                    _, out, _ = run(cmd, timeout=restante + 6, entrada="0" * 25_000_000)
                else:
                    cmd = [curl, "-s", "-o", os.devnull, "-m", str(restante), "-w", "%{size_download}",
                           "https://speed.cloudflare.com/__down?bytes=25000000"]
                    _, out, _ = run(cmd, timeout=restante + 4)
                try:
                    n = int(float(out.strip() or 0))
                except ValueError:
                    n = 0
                if n <= 1:                     # 0 = sin respuesta · 1 = Cloudflare limitó (429)
                    break
                bytes_tot[0] += n

        def medir_carga():
            time.sleep(1.5)
            while time.time() < fin - 1:
                r = latencia("1.1.1.1", 443, n=1, pausa=0)
                if r.get("prom"):
                    cargadas.append(r["prom"])
                time.sleep(0.4)

        t0 = time.time()
        with ThreadPoolExecutor(flujos + 1) as ex:
            ex.submit(medir_carga)
            list(ex.map(un_flujo, range(flujos)))
        dur = max(time.time() - t0, 1)
        return round(bytes_tot[0] * 8 / dur / 1e6, 1), cargadas

    bajada, carga1 = fase(False)
    subida, carga2 = fase(True)
    cargas = carga1 + carga2
    cargada = statistics.median(cargas) if cargas else base["prom"]
    return {"bajada_mbps": bajada, "subida_mbps": subida, "rtt_base_ms": base["prom"],
            "latencia_cargada_ms": round(cargada), "bufferbloat_ms": round(max(0, cargada - base["prom"])),
            "metodo": "Cloudflare (curl)"}


# ───────────────────────── notificaciones ─────────────────────────
def notificar_escritorio(titulo, texto):
    """Notificación del sistema (sin dependencias)."""
    if ES_MAC:
        run(["osascript", "-e", f"display notification {json.dumps(texto[:220])} with title {json.dumps(titulo)}"])
    elif ES_WIN:
        script = r"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
$t = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$x = $t.GetElementsByTagName('text')
$x.Item(0).AppendChild($t.CreateTextNode($env:SN_TITULO)) > $null
$x.Item(1).AppendChild($t.CreateTextNode($env:SN_TEXTO)) > $null
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($t))
"""
        powershell(script, env={"SN_TITULO": titulo, "SN_TEXTO": texto[:220]})


def telegram(token, metodo, **datos):
    """Llama a la API de Telegram con curl (evita problemas de certificados de algunas instalaciones de Python)."""
    curl = curl_bin()
    if not (curl and token):
        return None
    cmd = [curl, "-s", "-m", "20", "-K", "-"]                 # la URL (con el token) va por stdin: no aparece en la lista de procesos
    for k, v in datos.items():
        cmd += ["--data-urlencode", f"{k}={v}"]
    _, out, _ = run(cmd, timeout=30, entrada=f'url = "https://api.telegram.org/bot{token}/{metodo}"\n')
    try:
        return json.loads(out)
    except ValueError:
        return None


# ───────────────────────── secretos cifrados ─────────────────────────
# El token de Telegram no se guarda en texto plano: en macOS va al Llavero (Keychain) y en Windows se
# cifra con DPAPI (solo tu usuario de Windows, en esta computadora, puede descifrarlo). En config.json
# queda solo una marca ("llavero:") o el texto cifrado ("dpapi:…").
LLAVERO_SERVICIO = "SPIDERNET"


def _dpapi(dato: bytes, cifrar: bool) -> bytes:
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    buf = ctypes.create_string_buffer(dato, len(dato))
    ent, sal = BLOB(len(dato), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), BLOB()
    crypt32 = ctypes.windll.crypt32
    f = crypt32.CryptProtectData if cifrar else crypt32.CryptUnprotectData
    if not f(ctypes.byref(ent), None, None, None, None, 0x01, ctypes.byref(sal)):     # 0x01 = sin ventanas
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(sal.pbData, sal.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(sal.pbData, ctypes.c_void_p))


def sellar_secreto(cuenta: str, valor: str) -> str:
    """Guarda `valor` cifrado y devuelve lo que se escribe en config.json. Si el sistema no tiene dónde
    cifrarlo (Linux sin llavero), devuelve el valor tal cual (el archivo queda solo para tu usuario)."""
    if not valor:
        if ES_MAC:
            run(["security", "delete-generic-password", "-s", LLAVERO_SERVICIO, "-a", cuenta], timeout=15)
        return ""
    if ES_WIN:
        try:
            import base64
            return "dpapi:" + base64.b64encode(_dpapi(valor.encode(), True)).decode()
        except Exception:
            return valor
    if ES_MAC and not re.search(r'["\\\n]', valor + cuenta):
        # por stdin (`security -i`), para que el secreto no aparezca en la lista de procesos
        rc, _, _ = run(["security", "-i"], timeout=15,
                       entrada=f'add-generic-password -U -s {LLAVERO_SERVICIO} -a "{cuenta}" -w "{valor}"\n')
        if rc == 0 and abrir_secreto("llavero:", cuenta) == valor:
            return "llavero:"
    return valor


def abrir_secreto(sellado: str, cuenta: str) -> str:
    """Lo contrario de sellar_secreto. Un valor sin prefijo es texto plano (configuraciones viejas)."""
    if not sellado:
        return ""
    if sellado == "llavero:":
        rc, out, _ = run(["security", "find-generic-password", "-s", LLAVERO_SERVICIO, "-a", cuenta, "-w"], timeout=15)
        return out.strip() if rc == 0 else ""
    if sellado.startswith("dpapi:"):
        try:
            import base64
            return _dpapi(base64.b64decode(sellado[6:]), False).decode()
        except Exception:
            return ""
    return sellado


def esta_sellado(valor: str) -> bool:
    return valor == "llavero:" or (valor or "").startswith("dpapi:")


# ───────────────────────── tarea automática (cada 10 min) ─────────────────────────
ETIQUETA = "com.guidatronics.spidernet"
TAREA_WIN = "SPIDERNET"


def _python_sin_ventana():
    exe = Path(sys.executable)
    if ES_WIN:
        w = exe.with_name("pythonw.exe")
        return str(w if w.exists() else exe)
    return str(exe)


def comando_salud(script):
    """Cómo se lanza una revisión: con el ejecutable empaquetado, o con Python + spidernet.py."""
    if EMPAQUETADO:
        return [sys.executable, "salud"]
    return [_python_sin_ventana(), str(Path(script).resolve()), "salud"]


def programar_revision(activar, script, minutos=10):
    """Activa/desactiva la revisión automática: launchd en macOS, Programador de tareas en Windows."""
    script = str(Path(script).resolve())
    if ES_MAC:
        plist = Path.home() / "Library" / "LaunchAgents" / f"{ETIQUETA}.plist"
        uid = str(os.getuid())
        run(["launchctl", "bootout", f"gui/{uid}/{ETIQUETA}"])
        if not activar:
            plist.unlink(missing_ok=True)
            return True, _tr("Revisión automática desactivada.", "Automatic check turned off.")
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>{ETIQUETA}</string>
  <key>ProgramArguments</key><array>{"".join(f"<string>{x}</string>" for x in comando_salud(script))}</array>
  <key>StartInterval</key><integer>{minutos * 60}</integer>
  <key>RunAtLoad</key><true/>
</dict></plist>
""")
        rc, _, err = run(["launchctl", "bootstrap", f"gui/{uid}", str(plist)])
        return rc == 0, _tr("Revisión automática activada (cada %d min).", "Automatic check turned on (every %d min).") % minutos if rc == 0 else err
    if ES_WIN:
        if not activar:
            run(["schtasks", "/Delete", "/F", "/TN", TAREA_WIN])
            return True, _tr("Revisión automática desactivada.", "Automatic check turned off.")
        tr = " ".join(f'"{x}"' if " " in x or "\\" in x else x for x in comando_salud(script))
        rc, out, err = run(["schtasks", "/Create", "/F", "/SC", "MINUTE", "/MO", str(minutos),
                            "/TN", TAREA_WIN, "/TR", tr])
        return rc == 0, _tr("Revisión automática activada (cada %d min).", "Automatic check turned on (every %d min).") % minutos if rc == 0 else (err or out)
    return False, _tr("La revisión automática solo está disponible en macOS y Windows.", "The automatic check is only available on macOS and Windows.")


def revision_programada():
    if ES_MAC:
        rc, _, _ = run(["launchctl", "print", f"gui/{os.getuid()}/{ETIQUETA}"])
        return rc == 0
    if ES_WIN:
        rc, _, _ = run(["schtasks", "/Query", "/TN", TAREA_WIN])
        return rc == 0
    return False


def copiar_al_portapapeles(texto):
    if ES_MAC:
        run(["pbcopy"], entrada=texto)
    elif ES_WIN:
        run(["clip"], entrada=texto)
