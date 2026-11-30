"""
Ping múltiple: hace ping a varios hosts (nombres o IPs) cada N segundos, en paralelo, y lleva la cuenta
de intentos exitosos y fallidos y de los tiempos de respuesta. Exporta a TXT, CSV y Excel (.xlsx real,
hecho con la biblioteca estándar: sin dependencias).

Formato de cada host (uno por renglón, o separados por comas):
    8.8.8.8                 ping normal (ICMP)
    google.com              se resuelve el nombre y se hace ping a la IP
    192.168.1.10:554        "ping" por TCP al puerto 554 (para equipos que bloquean ICMP)
    Cámara patio = 192.168.1.20    con nombre opcional antes de "="

Archivo autocontenido: lo usan tanto SPIDERNET público como la versión personal.
"""
from __future__ import annotations

import csv
import io
import re
import socket
import statistics
import subprocess
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from xml.sax.saxutils import escape

ES_WIN = sys.platform.startswith("win")
ES_MAC = sys.platform == "darwin"
MAX_HOSTS = 100
MAX_DETALLE = 20000            # intentos guardados para exportar (los más recientes)
HISTORIA = 60                  # últimos resultados por host para la mini gráfica


# ───────────────────────── un ping ─────────────────────────
def _icmp(ip, timeout_ms):
    if ES_WIN:
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    elif ES_MAC:
        cmd = ["ping", "-c", "1", "-W", str(timeout_ms), ip]
    else:
        cmd = ["ping", "-c", "1", "-W", str(max(1, round(timeout_ms / 1000))), ip]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_ms / 1000 + 3,
                           encoding="oem" if ES_WIN else "utf-8", errors="replace",
                           creationflags=0x08000000 if ES_WIN else 0)
        out = p.stdout or ""
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not re.search(r"ttl[=:]", out, re.I):        # "host inaccesible" en Windows sale con código 0
        return None
    m = re.search(r"[=<]\s*([\d.,]+)\s*ms", out)    # time=12.3 ms · tiempo=15ms · tiempo<1m
    if m:
        try:
            return max(0.1, round(float(m.group(1).replace(",", ".")), 1))
        except ValueError:
            pass
    return round((time.perf_counter() - t0) * 1000, 1)


def _tcp(ip, puerto, timeout_ms):
    t0 = time.perf_counter()
    try:
        with socket.create_connection((ip, puerto), timeout=timeout_ms / 1000):
            return round((time.perf_counter() - t0) * 1000, 1)
    except OSError:
        return None


def interpretar(linea):
    """'Nombre = host:puerto' → dict(etiqueta, host, puerto). None si el renglón está vacío o es comentario."""
    linea = linea.strip()
    if not linea or linea.startswith("#"):
        return None
    etiqueta = ""
    if "=" in linea:
        etiqueta, linea = (x.strip() for x in linea.split("=", 1))
    puerto = None
    m = re.fullmatch(r"\[?([^\[\]]+?)\]?:(\d{1,5})", linea)
    if m and not re.fullmatch(r"[0-9a-fA-F:]+", linea):     # no confundir con IPv6
        linea, puerto = m.group(1), int(m.group(2))
    if not re.fullmatch(r"[A-Za-z0-9._:-]{1,253}", linea):
        raise ValueError(linea)
    return {"etiqueta": etiqueta[:40], "host": linea, "puerto": puerto}


def separar(texto):
    """Texto del usuario → lista de hosts válidos y lista de renglones inválidos."""
    hosts, malos, vistos = [], [], set()
    for parte in re.split(r"[\n,;]+", texto or ""):
        try:
            h = interpretar(parte)
        except ValueError:
            malos.append(parte.strip())
            continue
        if h and (h["host"], h["puerto"]) not in vistos:
            vistos.add((h["host"], h["puerto"]))
            hosts.append(h)
    return hosts[:MAX_HOSTS], malos


# ───────────────────────── motor ─────────────────────────
class Sesion:
    def __init__(self):
        self.lock = threading.Lock()
        self.activo = False
        self.intervalo = 5.0
        self.timeout_ms = 1000
        self.hosts = []            # dicts con estadísticas
        self.detalle = []          # cada intento: (fecha, host, ip, ok, ms)
        self.inicio = None
        self.ronda = 0
        self._hilo = None

    # configuración
    def configurar(self, texto, intervalo=None, timeout_ms=None):
        lista, malos = separar(texto)
        with self.lock:
            previos = {(h["host"], h["puerto"]): h for h in self.hosts}
            nuevos = []
            for h in lista:
                viejo = previos.get((h["host"], h["puerto"]))
                if viejo:
                    viejo["etiqueta"] = h["etiqueta"]
                    nuevos.append(viejo)
                else:
                    nuevos.append(self._vacio(h))
            self.hosts = nuevos
            if intervalo:
                self.intervalo = min(3600.0, max(1.0, float(intervalo)))
            if timeout_ms:
                self.timeout_ms = int(min(5000, max(200, int(timeout_ms))))
        return malos

    @staticmethod
    def _vacio(h):
        return {**h, "ip": "", "enviados": 0, "ok": 0, "fallos": 0, "suma": 0.0, "minimo": None, "maximo": None,
                "ultimo": None, "ultimo_ok": None, "racha_fallos": 0, "historia": [], "tiempos": [], "error": ""}

    def reiniciar(self):
        with self.lock:
            self.hosts = [self._vacio({k: h[k] for k in ("etiqueta", "host", "puerto")}) for h in self.hosts]
            self.detalle = []
            self.ronda = 0
            self.inicio = datetime.now() if self.activo else None

    def iniciar(self):
        with self.lock:
            if self.activo:
                return
            self.activo = True
            self.inicio = self.inicio or datetime.now()
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()

    def detener(self):
        self.activo = False

    # un intento a un host
    def _ping(self, h):
        ip = h["ip"]
        try:
            if not ip or self.ronda % 20 == 0:          # vuelve a resolver el nombre de vez en cuando
                ip = socket.getaddrinfo(h["host"], None, socket.AF_INET)[0][4][0]
            error = ""
        except OSError:
            return h, h["ip"], None, "dns"   # código: la interfaz lo traduce
        ms = _tcp(ip, h["puerto"], self.timeout_ms) if h["puerto"] else _icmp(ip, self.timeout_ms)
        return h, ip, ms, error

    def ronda_de_pings(self):
        with self.lock:
            hosts = list(self.hosts)
        if not hosts:
            return
        with ThreadPoolExecutor(min(32, len(hosts))) as ex:
            resultados = list(ex.map(self._ping, hosts))
        ahora = datetime.now()
        with self.lock:
            self.ronda += 1
            for h, ip, ms, error in resultados:
                h["ip"], h["error"] = ip or h["ip"], error
                h["enviados"] += 1
                h["ultimo"] = ms
                if ms is None:
                    h["fallos"] += 1
                    h["racha_fallos"] += 1
                else:
                    h["ok"] += 1
                    h["racha_fallos"] = 0
                    h["suma"] += ms
                    h["minimo"] = ms if h["minimo"] is None else min(h["minimo"], ms)
                    h["maximo"] = ms if h["maximo"] is None else max(h["maximo"], ms)
                    h["ultimo_ok"] = ahora.strftime("%H:%M:%S")
                    h["tiempos"] = (h["tiempos"] + [ms])[-200:]
                h["historia"] = (h["historia"] + [ms])[-HISTORIA:]
                self.detalle.append((ahora.strftime("%Y-%m-%d %H:%M:%S"), h["etiqueta"] or h["host"], ip or "", ms is not None, ms))
            if len(self.detalle) > MAX_DETALLE:
                self.detalle = self.detalle[-MAX_DETALLE:]

    def _bucle(self):
        while self.activo:
            t0 = time.time()
            try:
                self.ronda_de_pings()
            except Exception as e:                      # nunca tumbar el panel por un ping
                print("multiping:", e)
            while self.activo and time.time() - t0 < self.intervalo:
                time.sleep(0.2)

    # lectura
    def filas(self):
        with self.lock:
            out = []
            for h in self.hosts:
                env = h["enviados"]
                out.append({
                    "etiqueta": h["etiqueta"], "host": h["host"] + (f":{h['puerto']}" if h["puerto"] else ""), "ip": h["ip"],
                    "metodo": f"TCP {h['puerto']}" if h["puerto"] else "ICMP",
                    "enviados": env, "ok": h["ok"], "fallos": h["fallos"],
                    "perdida": round(h["fallos"] / env * 100, 1) if env else None,
                    "promedio": round(h["suma"] / h["ok"], 1) if h["ok"] else None,
                    "minimo": h["minimo"], "maximo": h["maximo"], "ultimo": h["ultimo"],
                    "jitter": round(statistics.pstdev(h["tiempos"]), 1) if len(h["tiempos"]) > 1 else None,
                    "estado": "esperando" if not env else ("ok" if h["ultimo"] is not None else ("caido" if h["racha_fallos"] >= 3 else "falla")),
                    "ultimo_ok": h["ultimo_ok"], "historia": h["historia"], "error": h["error"]})
            return out

    def estado(self):
        return {"activo": self.activo, "intervalo": self.intervalo, "timeout_ms": self.timeout_ms, "ronda": self.ronda,
                "inicio": self.inicio.isoformat(timespec="seconds") if self.inicio else None,
                "texto": "\n".join((f"{h['etiqueta']} = " if h["etiqueta"] else "") + h["host"] + (f":{h['puerto']}" if h["puerto"] else "")
                                   for h in self.hosts),
                "filas": self.filas()}


# ───────────────────────── exportar ─────────────────────────
COLUMNAS = {
    "es": ["Nombre", "Host", "IP", "Método", "Enviados", "Exitosos", "Fallidos", "Pérdida %", "Promedio ms", "Mínimo ms",
           "Máximo ms", "Último ms", "Jitter ms", "Estado", "Último éxito"],
    "en": ["Name", "Host", "IP", "Method", "Sent", "Succeeded", "Failed", "Loss %", "Average ms", "Min ms",
           "Max ms", "Last ms", "Jitter ms", "Status", "Last success"],
}
ESTADOS = {"es": {"esperando": "esperando", "ok": "ok", "falla": "falla", "caido": "caído"},
           "en": {"esperando": "waiting", "ok": "ok", "falla": "failing", "caido": "down"}}
DETALLE = {"es": ["Fecha y hora", "Host", "IP", "Resultado", "Tiempo ms"], "en": ["Date and time", "Host", "IP", "Result", "Time ms"]}


def tabla(sesion, idioma="es"):
    idioma = idioma if idioma in COLUMNAS else "es"
    filas = []
    for f in sesion.filas():
        filas.append([f["etiqueta"], f["host"], f["ip"], f["metodo"], f["enviados"], f["ok"], f["fallos"], f["perdida"],
                      f["promedio"], f["minimo"], f["maximo"], f["ultimo"], f["jitter"], ESTADOS[idioma][f["estado"]], f["ultimo_ok"] or ""])
    return COLUMNAS[idioma], filas


def _celda_txt(v):
    return "—" if v is None or v == "" else str(v)


def exportar_txt(sesion, idioma="es", titulo="SPIDERNET"):
    cab, filas = tabla(sesion, idioma)
    e = sesion.estado()
    anchos = [max(len(cab[i]), *(len(_celda_txt(f[i])) for f in filas)) if filas else len(cab[i]) for i in range(len(cab))]
    linea = lambda vals: "  ".join(_celda_txt(v).ljust(anchos[i]) if i < 4 or i >= 13 else _celda_txt(v).rjust(anchos[i])
                                   for i, v in enumerate(vals))
    enc = (f"{titulo} — {'ping múltiple' if idioma == 'es' else 'multi-ping'}\n"
           f"{'Generado' if idioma == 'es' else 'Generated'}: {datetime.now():%Y-%m-%d %H:%M:%S}"
           f" · {'inicio' if idioma == 'es' else 'started'}: {(e['inicio'] or '—').replace('T', ' ')}"
           f" · {'intervalo' if idioma == 'es' else 'interval'}: {e['intervalo']:g} s · {'rondas' if idioma == 'es' else 'rounds'}: {e['ronda']}\n\n")
    return enc + linea(cab) + "\n" + "  ".join("-" * a for a in anchos) + "\n" + "\n".join(linea(f) for f in filas) + "\n"


def exportar_csv(sesion, idioma="es"):
    cab, filas = tabla(sesion, idioma)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="," if idioma == "en" else ";")       # Excel en español espera ';'
    w.writerow(cab)
    for f in filas:
        w.writerow(["" if v is None else (str(v).replace(".", ",") if idioma == "es" and isinstance(v, float) else v) for v in f])
    return "﻿" + buf.getvalue()                                    # BOM: Excel abre bien los acentos


def exportar_tsv(sesion, idioma="es"):
    """Para copiar y pegar directo en Excel / Google Sheets."""
    cab, filas = tabla(sesion, idioma)
    return "\n".join("\t".join("" if v is None else str(v) for v in f) for f in [cab] + filas)


def _col(n):
    s = ""
    while n >= 0:
        s = chr(65 + n % 26) + s
        n = n // 26 - 1
    return s


def _hoja(filas, anchos):
    xml = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
           '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
           '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
           "<cols>" + "".join(f'<col min="{i + 1}" max="{i + 1}" width="{w}" customWidth="1"/>' for i, w in enumerate(anchos)) + "</cols>",
           "<sheetData>"]
    for r, fila in enumerate(filas, 1):
        celdas = []
        for c, v in enumerate(fila):
            ref = f"{_col(c)}{r}"
            estilo = ' s="1"' if r == 1 else ""
            if v is None or v == "":
                continue
            if isinstance(v, bool):
                v = "OK" if v else "X"
            if isinstance(v, (int, float)) and r > 1:
                celdas.append(f'<c r="{ref}"{estilo}><v>{v}</v></c>')
            else:
                celdas.append(f'<c r="{ref}" t="inlineStr"{estilo}><is><t>{escape(str(v))}</t></is></c>')
        xml.append(f'<row r="{r}">{"".join(celdas)}</row>')
    xml.append("</sheetData>")
    if len(filas) > 1:
        xml.append(f'<autoFilter ref="A1:{_col(len(filas[0]) - 1)}{len(filas)}"/>')
    xml.append("</worksheet>")
    return "".join(xml)


def exportar_xlsx(sesion, idioma="es"):
    """Excel de verdad (.xlsx) con dos hojas: resumen por host y detalle de cada intento."""
    cab, filas = tabla(sesion, idioma)
    with sesion.lock:
        det = list(sesion.detalle)
    res_ok = {"es": ("OK", "falló"), "en": ("OK", "failed")}[idioma if idioma in COLUMNAS else "es"]
    detalle = [DETALLE.get(idioma, DETALLE["es"])] + [[d[0], d[1], d[2], res_ok[0] if d[3] else res_ok[1], d[4]] for d in det]
    hojas = [("Resumen" if idioma == "es" else "Summary", [cab] + filas, [16, 24, 15, 9, 9, 9, 9, 9, 11, 10, 10, 10, 9, 10, 12]),
             ("Detalle" if idioma == "es" else "Detail", detalle, [20, 24, 15, 10, 10])]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                             for i in range(1, len(hojas) + 1)) + "</Types>")
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _, _) in enumerate(hojas, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                             for i in range(1, len(hojas) + 1))
                   + f'<Relationship Id="rId{len(hojas) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
        z.writestr("xl/styles.xml", '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                   '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font></fonts>'
                   '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                   '<fill><patternFill patternType="solid"><fgColor rgb="FF0B6B32"/><bgColor indexed="64"/></patternFill></fill></fills>'
                   '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
                   '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                   '<cellXfs count="2"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
                   '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/></cellXfs>'
                   '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
        for i, (_, filas_h, anchos) in enumerate(hojas, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", _hoja(filas_h, anchos))
    return buf.getvalue()


def exportar(sesion, formato, idioma="es", titulo="SPIDERNET"):
    """→ (bytes, tipo MIME, nombre de archivo)"""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"{'ping_multiple' if idioma == 'es' else 'multi_ping'}_{marca}"
    if formato == "txt":
        return exportar_txt(sesion, idioma, titulo).encode("utf-8"), "text/plain; charset=utf-8", base + ".txt"
    if formato == "csv":
        return exportar_csv(sesion, idioma).encode("utf-8"), "text/csv; charset=utf-8", base + ".csv"
    if formato == "xlsx":
        return exportar_xlsx(sesion, idioma), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", base + ".xlsx"
    if formato == "tsv":
        return exportar_tsv(sesion, idioma).encode("utf-8"), "text/plain; charset=utf-8", base + ".tsv"
    raise ValueError(formato)
