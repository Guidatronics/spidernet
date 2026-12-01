"""
Panel web de SPIDERNET. Corre SOLO en tu computadora (127.0.0.1) y abre el navegador.
Cada inicio genera un token: otras páginas web no pueden mandarle órdenes.
"""
from __future__ import annotations

import json
import os
import secrets
import threading
import time
import webbrowser
from dataclasses import asdict
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import actualizar, asus_extra, cobertura, datos, microcortes, multiping, plataforma, reglas, router as rt, salud, universal

PUERTO = int(os.environ.get("SPIDERNET_PUERTO", "8877"))
HTML = Path(__file__).resolve().parent / "web" / "panel.html"
SCRIPT = Path(__file__).resolve().parent.parent / "spidernet.py"
TOKEN = secrets.token_urlsafe(24)


class Estado:
    simulado = False
    lock = threading.Lock()
    router_lock = threading.Lock()
    escaneo = None
    sim = None
    monitor_on = False
    muestras: list = []
    analisis_wifi = None
    equipos: list = []
    pings = multiping.Sesion()
    pings_cargado = False


def sesion_ping(cfg):
    """La lista de hosts se guarda en la configuración; la primera vez trae unos ejemplos útiles."""
    if not Estado.pings_cargado:
        Estado.pings_cargado = True
        texto = cfg.get("ping_hosts") or f"Router = {cfg['router_ip']}\nCloudflare = 1.1.1.1\nGoogle DNS = 8.8.8.8\ngoogle.com"
        Estado.pings.configurar(texto, cfg.get("ping_intervalo") or 5, cfg.get("ping_timeout_ms") or 1000)
    return Estado.pings


def modo_actual(cfg):
    return datos.modo(cfg) or ("asus" if Estado.simulado else "")


def listo(cfg):
    return Estado.simulado and bool(modo_actual(cfg)) or datos.listo(cfg)


def router():
    cfg = datos.cargar()
    if Estado.simulado:
        if Estado.sim is None:
            Estado.sim = rt.RouterSimulado(cfg)
        return Estado.sim
    if modo_actual(cfg) == "universal":
        raise ConnectionError(datos.tr("Estás en modo universal: esta función es solo para routers ASUS (cámbialo en Configuración).",
                                       "You're in universal mode: this feature is only for ASUS routers (change it in Settings)."))
    if not datos.configurado(cfg):
        raise ConnectionError(datos.tr("Primero conecta tu router en la pestaña Configuración.", "Connect your router first in the Settings tab."))
    return rt.Router(cfg)


def bucle_monitor():
    cfg = datos.cargar()
    datos.MONITOR.mkdir(parents=True, exist_ok=True)
    ruta = datos.MONITOR / f"monitor_{datos.ahora()}.csv"
    with ruta.open("w", encoding="utf-8") as f:
        f.write("hora,router_ms,internet_ms,internet_jitter,perdida_pct,dns_ms\n")
        while Estado.monitor_on:
            g = plataforma.latencia_router(cfg["router_ip"], n=4)
            i = plataforma.latencia("1.1.1.1", 443, n=4)
            dns = plataforma.consulta_dns("1.1.1.1", "google.com")
            m = {"t": datetime.now().strftime("%H:%M:%S"), "router": g.get("prom"), "internet": i.get("prom"),
                 "jitter": i.get("jitter"), "perdida": i.get("perdida", 100), "dns": dns}
            with Estado.lock:
                Estado.muestras = (Estado.muestras + [m])[-720:]
            f.write(f"{m['t']},{m['router'] or ''},{m['internet'] or ''},{m['jitter'] or ''},{m['perdida']},{dns or ''}\n")
            f.flush()
            for _ in range(4):
                if not Estado.monitor_on:
                    break
                time.sleep(1)


def _demo_monitoreo():
    """Datos de ejemplo para el modo simulado (capturas y pruebas)."""
    import time as _t
    ahora = int(_t.time())
    ej = [(ahora - 3600 * 5, 4, True), (ahora - 3600 * 29, 37, True), (ahora - 3600 * 50, 3, False)]
    cortes = [{"inicio": datetime.fromtimestamp(t).isoformat(timespec="seconds"), "seg": s, "vecino_ok": ok, "desde": "router", "ts": t}
              for t, s, ok in ej]
    res = {"dia": {"n": 1, "seg": 4, "mayor": 4}, "semana": {"n": 3, "seg": 44, "mayor": 37}, "mes": {"n": 9, "seg": 121, "mayor": 37},
           "ultimos": [{**c, "donde": microcortes.donde(c)} for c in cortes]}
    hist = [{"fecha": datetime.fromtimestamp(ahora - i * 1800).isoformat(timespec="seconds"), "cpu_c": round(54 + 2.5 * __import__("math").sin(i / 7.6), 1)} for i in range(96, 0, -1)]
    return {"cortes": res, "detector": True,
            "router": {"cpu_c": 56.2, "radios": {"2.4 GHz": 47, "5 GHz": 52}, "carga": 0.31, "mem_pct": 58, "uptime_h": 76.4},
            "historial": hist,
            "firmware": {"hay_nuevo": True, "actual": "3.0.0.6.102_34791", "disponible": "3.0.0.6.102_37526", "modelo": "RT-AX88U PRO",
                         "fecha": datetime.now().isoformat(timespec="seconds")},
            "aiprotection": {"hay_datos": True, "total": 212, "desde": "2025-03-02T10:00:00",
                             "dia": {"1": 0, "2": 2, "3": 0}, "semana": {"1": 0, "2": 11, "3": 0}, "mes": {"1": 1, "2": 47, "3": 0},
                             "siempre": {"1": 3, "2": 207, "3": 2},
                             "equipos_mes": [{"nombre": "TV-sala", "eventos": 29}, {"nombre": "Laptop", "eventos": 14}, {"nombre": "Tablet", "eventos": 5}],
                             "ultimos": [{"fecha": datetime.fromtimestamp(ahora - 3600 * h).isoformat(timespec="minutes"), "nombre": n, "tipo": t, "destino": dst}
                                         for h, n, t, dst in [(2, "TV-sala", "2", "ads-tracker.example"), (7, "Laptop", "2", "free-prize.example"),
                                                              (30, "TV-sala", "2", "popunder-net.example"), (61, "Tablet", "1", "203.0.113.7")]],
                             "copia": datetime.now().isoformat(timespec="minutes")}}


def monitoreo(cfg, d):
    """Microcortes (ambos modos) y, en modo ASUS, salud del router, firmware y AiProtection."""
    if Estado.simulado:
        return _demo_monitoreo()
    est = json.loads(salud.ESTADO.read_text(encoding="utf-8")) if salud.ESTADO.exists() else {}
    out = {"cortes": microcortes.resumen(), "router": est.get("router_salud"), "historial": asus_extra.historial(48),
           "firmware": est.get("fw"), "aiprotection": None}
    if modo_actual(cfg) == "universal":
        try:
            out["detector"] = microcortes.VIVO.exists() and time.time() - int(microcortes.VIVO.read_text() or 0) < 30
        except ValueError:
            out["detector"] = False
        return out
    out["detector"] = bool(est.get("router_salud"))
    if not datos.configurado(cfg):
        return out
    r = rt.Router(cfg)
    with Estado.router_lock:
        if d.get("vivo"):
            out["router"] = asus_extra.leer_salud(r)
            if d.get("firmware"):
                out["firmware"] = est["fw"] = asus_extra.revisar_firmware(r)
                est["fw_ts"] = time.time()
                salud.ESTADO.write_text(json.dumps(est, indent=1, ensure_ascii=False), encoding="utf-8")
        if d.get("aip") or d.get("vivo"):
            asus_extra.descargar_aiprotection(r, None if d.get("vivo") else est.get("aip_mtime"))
        if asus_extra.AIP_LOCAL.exists():
            out["aiprotection"] = asus_extra.resumen_aiprotection(asus_extra.nombres_equipos(r))
    return out


def api(ruta, d):
    cfg = datos.cargar()

    if ruta == "/api/estado":
        llave = Path(cfg["ssh_key"] + ".pub")
        marca = universal.MARCAS.get(cfg.get("marca") or "", universal.DESCONOCIDA)
        return {"version": datos.VERSION, "simulado": Estado.simulado, "sistema": "Windows" if plataforma.ES_WIN else "macOS" if plataforma.ES_MAC else "otro",
                "modo": modo_actual(cfg), "marca": cfg.get("marca", ""), "marca_nombre": marca["nombre"] if cfg.get("marca") else "",
                "avisar_nuevos": cfg.get("avisar_nuevos", False), "idioma": datos.IDIOMA,
                "buscar_actualizaciones": cfg.get("buscar_actualizaciones", True), "vigilados": len(universal.vigilados()),
                "configurado": listo(cfg),
                "router_ip": cfg["router_ip"], "ssh_user": cfg["ssh_user"], "ssh_port": cfg["ssh_port"],
                "plan_bajada_mbps": cfg["plan_bajada_mbps"], "plan_subida_mbps": cfg["plan_subida_mbps"],
                "llave_publica": llave.read_text().strip() if llave.exists() else "",
                "telegram": bool(cfg.get("telegram_token") and cfg.get("telegram_chat")),
                "telegram_token_guardado": bool(cfg.get("telegram_token")),
                "avisos_escritorio": cfg.get("avisos_escritorio", True), "wan_ip_esperada": cfg.get("wan_ip_esperada", ""),
                "enlace_mesh": cfg.get("enlace_mesh") or {}, "ignorar": cfg.get("ignorar", []),
                "revision_programada": plataforma.revision_programada(), "carpeta_datos": str(datos.CARPETA),
                "historial_diag": reglas.historial_diagnosticos(), "velocidad": datos.leer_lineas(rt.VELOCIDAD, 14),
                "salud": json.loads(salud.SALUD.read_text(encoding="utf-8")) if salud.SALUD.exists() else None,
                "monitor": Estado.monitor_on}

    if ruta == "/api/config":
        for k in ("router_ip", "ssh_user"):
            if d.get(k) is not None:
                cfg[k] = str(d[k]).strip()
        for k in ("ssh_port",):
            if d.get(k):
                cfg[k] = int(d[k])
        for k in ("plan_bajada_mbps", "plan_subida_mbps"):
            if d.get(k) is not None:
                cfg[k] = float(d[k] or 0)
        if "wan_ip_esperada" in d:
            cfg["wan_ip_esperada"] = str(d["wan_ip_esperada"]).strip()
        if "avisos_escritorio" in d:
            cfg["avisos_escritorio"] = bool(d["avisos_escritorio"])
        if "avisar_nuevos" in d:
            cfg["avisar_nuevos"] = bool(d["avisar_nuevos"])
        if "buscar_actualizaciones" in d:
            cfg["buscar_actualizaciones"] = bool(d["buscar_actualizaciones"])
            datos.guardar(cfg)
            return {"ok": True}
        if d.get("idioma") in ("es", "en"):
            cfg["idioma"] = d["idioma"]
            datos.guardar(cfg)
            return {"ok": True, "idioma": cfg["idioma"]}
        if modo_actual(cfg) == "universal" or d.get("sin_llave"):
            datos.guardar(cfg)
            return {"ok": True, "llave_publica": ""}
        llave = Path(cfg["ssh_key"])
        if not llave.exists():
            llave.parent.mkdir(parents=True, exist_ok=True)
            rc, _, err = plataforma.run(["ssh-keygen", "-t", "ed25519", "-f", str(llave), "-N", "", "-C", "spidernet"])
            if rc != 0:
                raise RuntimeError(datos.tr("No pude crear la llave SSH: ", "Couldn't create the SSH key: ") + err.strip()
                                   + (datos.tr(" · En Windows instala 'Cliente OpenSSH' (Configuración → Aplicaciones → Características opcionales).",
                                               " · On Windows install 'OpenSSH Client' (Settings → Apps → Optional features).") if plataforma.ES_WIN else ""))
        datos.guardar(cfg)
        pub = Path(str(llave) + ".pub").read_text().strip()
        plataforma.copiar_al_portapapeles(pub)
        return {"ok": True, "llave_publica": pub}

    if ruta == "/api/probar":
        r = router()
        nv = r.nvram()
        enlace = rt.detectar_enlace_mesh(r, nv) if not Estado.simulado else {}
        if not Estado.simulado:
            cfg["enlace_mesh"] = enlace
            datos.guardar(cfg)
        return {"ok": True, "modelo": nv.get("productid", "?").replace("_", " "), "nodos": [n["nombre"] for n in rt.nodos_mesh(nv).values()],
                "enlace": enlace, "speedtest": r.tiene_speedtest(), "wan_ip": nv.get("wan0_ipaddr", ""),
                "doble_nat": reglas.ip_privada(nv.get("wan0_ipaddr", ""))}

    if ruta == "/api/modo":
        m = d.get("modo")
        if m not in ("asus", "universal"):
            return {"ok": False, "error": datos.tr("Modo inválido.", "Invalid mode.")}
        cfg["modo"] = m
        det = universal.detectar_router(cfg["router_ip"], Estado.simulado)
        cfg["marca"] = det["marca"]
        datos.guardar(cfg)
        return {"ok": True, "modo": m, "router": det}

    if ruta == "/api/detectar":
        ip = str(d.get("ip") or cfg["router_ip"]).strip()
        det = universal.detectar_router(ip, Estado.simulado)
        if d.get("guardar", True):
            cfg["router_ip"], cfg["marca"] = ip, det["marca"]
            datos.guardar(cfg)
        return det

    if ruta == "/api/equipos":
        lista, nuevos = universal.descubrir(cfg, Estado.simulado)
        Estado.equipos = lista
        return {"equipos": lista, "nuevos": len(nuevos)}

    if ruta == "/api/equipo":
        e = universal.editar_equipo(str(d.get("clave") or d.get("mac", "")), d.get("alias"), d.get("vigilar"))
        return {"ok": True, "equipo": e}

    if ruta == "/api/wifi_vecinos":
        if Estado.simulado:
            redes, aviso = list(universal.SIM_REDES), ""
            mi = {"ssid": "MiCasa", "canal": 6, "banda": "2.4 GHz", "senal": -55}
        else:
            redes, aviso = plataforma.escanear_redes()
            mi = plataforma.info_wifi()
        Estado.analisis_wifi = universal.analizar_redes(redes, mi)
        return {"redes": redes, "analisis": Estado.analisis_wifi, "aviso": aviso, "mi_wifi": mi}

    if ruta == "/api/consejos":
        lista, notas = universal.consejos(reglas.ultimo_diagnostico(), cfg, cfg.get("marca", ""), Estado.analisis_wifi, Estado.equipos)
        return {"consejos": lista, "notas": notas, "hay_diagnostico": reglas.ultimo_diagnostico() is not None,
                "hay_escaneo": Estado.analisis_wifi is not None}

    if ruta == "/api/velocidad_equipo":
        res = salud.velocidad_equipo()
        return {"resultado": res, "historial": datos.leer_lineas(rt.VELOCIDAD, 14)}

    if ruta == "/api/diagnostico":
        extra = None
        if modo_actual(cfg) == "universal":
            extra = reglas.dns_por_router(cfg["router_ip"])
        elif datos.configurado(cfg) and not Estado.simulado:
            try:
                extra = reglas.dns_proveedor(router().nvram())
            except Exception:
                extra = None
        diag = reglas.diagnostico(cfg, extra, progreso=lambda *_: None)
        return {"diag": diag, "historial": reglas.historial_diagnosticos()}

    if ruta == "/api/router":
        r = router()
        with Estado.router_lock:
            nv = r.nvram()
            cl = r.clientes(nv)
        return {"resumen": rt.resumen(nv), "clientes": sorted(cl, key=lambda x: (x["es_nodo"], x["rssi"] if x["rssi"] is not None else -999))}

    if ruta == "/api/escanear":
        r = router()
        with Estado.router_lock:
            nv = r.nvram()
            Estado.escaneo = rt.analizar_canal_24(r.escanear_24(nv), rt.ssids_propios(nv))
        return Estado.escaneo

    if ruta in ("/api/recomendaciones", "/api/aplicar"):
        r = router()
        with Estado.router_lock:
            nv = r.nvram()
            cl = r.clientes(nv)
            recs, notas = reglas.recomendar(nv, reglas.ultimo_diagnostico(), cfg, Estado.escaneo, cl)
            if ruta == "/api/recomendaciones":
                return {"recs": [asdict(x) for x in recs], "notas": notas, "hay_diagnostico": reglas.ultimo_diagnostico() is not None}
            titulos = set(d.get("titulos") or [])
            elegidas = [x for x in recs if x.titulo in titulos]
            if not elegidas:
                return {"ok": False, "error": datos.tr("Las recomendaciones cambiaron; vuelve a analizar.", "The recommendations changed; analyze again.")}
            fallidos, acciones = reglas.aplicar(r, nv, elegidas)
        return {"ok": not fallidos, "fallidos": fallidos, "acciones": acciones, "aplicadas": [x.titulo for x in elegidas],
                "protegido": any(x.accion == "wan" for x in elegidas)}

    if ruta == "/api/reiniciar":
        return {"ok": True, "mensaje": rt.reiniciar_servicios(router(), d.get("acciones") or [])}

    if ruta == "/api/historial":
        return [{"archivo": a.name, **c} for a, c in reglas.historial_cambios()]

    if ruta == "/api/deshacer":
        nombre = Path(str(d.get("archivo", ""))).name
        archivo = datos.RESPALDOS / nombre
        if not nombre.startswith("cambios_") or not archivo.exists():
            return {"ok": False, "error": datos.tr("Respaldo no encontrado.", "Backup not found.")}
        with Estado.router_lock:
            acciones = reglas.deshacer(router(), archivo)
        return {"ok": True, "acciones": acciones}

    if ruta == "/api/velocidad_router":
        with Estado.router_lock:
            res = rt.speedtest_router(router())
        return {"resultado": res, "historial": datos.leer_lineas(rt.VELOCIDAD, 14)}

    if ruta == "/api/salud":
        return salud.revisar() or {"problemas": []}

    if ruta == "/api/revision":
        ok, msg = plataforma.programar_revision(bool(d.get("activar")), SCRIPT)
        if not d.get("activar"):
            microcortes.detener_local()
            if modo_actual(cfg) == "asus" and datos.configurado(cfg) and not Estado.simulado:
                microcortes.detener_router(rt.Router(cfg))
        return {"ok": ok, "mensaje": msg, "activa": plataforma.revision_programada()}

    if ruta == "/api/telegram":
        if d.get("token"):
            cfg["telegram_token"] = str(d["token"]).strip()
            cfg["telegram_chat"] = ""
            datos.guardar(cfg)
        tok = cfg.get("telegram_token")
        if not tok:
            return {"ok": False, "error": datos.tr("Pega primero el token de tu bot.", "Paste your bot's token first.")}
        if d.get("accion") == "vincular":
            r = plataforma.telegram(tok, "getUpdates") or {}
            chats = [u.get("message", {}).get("chat", {}) for u in r.get("result", []) if u.get("message")]
            if not r.get("ok"):
                return {"ok": False, "error": datos.tr("Telegram no aceptó el token. Revísalo.", "Telegram rejected the token. Check it.")}
            if not chats:
                return {"ok": False, "error": datos.tr("Aún no veo tu mensaje: abre tu bot en Telegram, mándale 'hola' y vuelve a intentar.",
                                                       "I don't see your message yet: open your bot in Telegram, send it 'hello' and try again.")}
            cfg["telegram_chat"] = str(chats[-1]["id"])
            datos.guardar(cfg)
            salud.avisar(cfg, datos.tr("✅ Avisos activados: aquí te avisaré si algo falla en tu red.", "✅ Alerts on: I'll tell you here if something fails on your network."))
            quien = chats[-1].get("first_name") or datos.tr("tu chat", "your chat")
            return {"ok": True, "mensaje": datos.tr(f"Vinculado con {quien}. Te mandé un mensaje de prueba.", f"Linked with {quien}. I sent you a test message.")}
        if d.get("accion") == "quitar":
            cfg["telegram_token"] = cfg["telegram_chat"] = ""
            datos.guardar(cfg)
            return {"ok": True, "mensaje": datos.tr("Avisos por Telegram desactivados.", "Telegram alerts turned off.")}
        return {"ok": True}

    if ruta == "/api/probar_aviso":
        salud.avisar(cfg, datos.tr("🔔 Aviso de prueba: si lees esto, los avisos funcionan.", "🔔 Test alert: if you can read this, alerts work."))
        return {"ok": True}

    if ruta == "/api/ignorar":
        mac = str(d.get("mac", "")).upper()
        lista = set(cfg.get("ignorar", []))
        (lista.add if d.get("ignorar") else lista.discard)(mac)
        cfg["ignorar"] = sorted(lista)
        datos.guardar(cfg)
        return {"ok": True, "ignorar": cfg["ignorar"]}

    if ruta == "/api/monitor/iniciar":
        if not Estado.monitor_on:
            Estado.monitor_on, Estado.muestras = True, []
            threading.Thread(target=bucle_monitor, daemon=True).start()
        return {"ok": True}
    if ruta == "/api/monitor/detener":
        Estado.monitor_on = False
        return {"ok": True}
    if ruta == "/api/monitor":
        with Estado.lock:
            return {"activo": Estado.monitor_on, "muestras": list(Estado.muestras)}

    if ruta == "/api/monitoreo":
        return monitoreo(cfg, d)

    if ruta == "/api/cobertura":
        c = cobertura.leer()
        return {"cuartos": c, "consejos": cobertura.consejos(c)}
    if ruta == "/api/cobertura/medir":
        r = None
        if modo_actual(cfg) == "asus" and not Estado.simulado and datos.configurado(cfg):
            r = rt.Router(cfg)
        m = cobertura.medir(str(d.get("cuarto", "")), cfg, r, simulado=Estado.simulado)
        c = cobertura.leer()
        return {"medicion": m, "cuartos": c, "consejos": cobertura.consejos(c)}
    if ruta == "/api/cobertura/borrar":
        c = cobertura.borrar(str(d.get("cuarto", "")))
        return {"cuartos": c, "consejos": cobertura.consejos(c)}

    if ruta == "/api/actualizacion":
        return actualizar.revisar(cfg, bool(d.get("forzar")))

    if ruta == "/api/ping":
        return sesion_ping(cfg).estado()
    if ruta == "/api/ping/config":
        ses = sesion_ping(cfg)
        malos = ses.configurar(str(d.get("texto", "")), d.get("intervalo"), d.get("timeout_ms"))
        cfg["ping_hosts"], cfg["ping_intervalo"], cfg["ping_timeout_ms"] = ses.estado()["texto"], ses.intervalo, ses.timeout_ms
        datos.guardar(cfg)
        return {**ses.estado(), "invalidos": malos}
    if ruta == "/api/ping/iniciar":
        ses = sesion_ping(cfg)
        if not ses.hosts:
            return {"ok": False, "error": datos.tr("Agrega al menos un host.", "Add at least one host.")}
        ses.iniciar()
        return ses.estado()
    if ruta == "/api/ping/detener":
        sesion_ping(cfg).detener()
        return sesion_ping(cfg).estado()
    if ruta == "/api/ping/copiar":            # respaldo si el navegador no deja usar el portapapeles
        plataforma.copiar_al_portapapeles(multiping.exportar_tsv(sesion_ping(cfg), datos.IDIOMA))
        return {"ok": True}
    if ruta == "/api/ping/reiniciar":
        sesion_ping(cfg).reiniciar()
        return sesion_ping(cfg).estado()

    if ruta == "/api/salir":
        Estado.monitor_on = False
        Estado.pings.detener()
        threading.Timer(0.5, lambda: os._exit(0)).start()
        return {"ok": True}
    raise KeyError(ruta)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _host_ok(self):
        return (self.headers.get("Host") or "").split(":")[0] in ("127.0.0.1", "localhost")

    def _enviar(self, code, cuerpo, tipo="application/json; charset=utf-8"):
        b = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", tipo)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _exportar_ping(self, d):
        """Descarga del archivo (TXT, CSV, Excel). Además deja una copia en ~/.spidernet/reportes/ping."""
        cfg = datos.cargar()
        cuerpo, tipo, nombre = multiping.exportar(sesion_ping(cfg), str(d.get("formato", "txt")), datos.IDIOMA, "SPIDERNET")
        copia = datos.REPORTES / "ping" / nombre
        if not nombre.endswith(".tsv"):                 # "copiar" no deja archivo
            copia.parent.mkdir(parents=True, exist_ok=True)
            copia.write_bytes(cuerpo)
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
        self.send_header("X-Archivo", nombre)
        self.send_header("X-Copia", str(copia).encode("ascii", "replace").decode())
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if not self._host_ok():
            return self._enviar(403, {"error": "host"})
        if self.path in ("/", "/index.html"):
            pagina = HTML.read_text(encoding="utf-8").replace("__TOKEN__", TOKEN)
            pagina = pagina.replace("<!--I18N-->", "<script>" + (HTML.parent / "i18n.js").read_text(encoding="utf-8") + "</script>")
            pagina = pagina.replace("<!--AYUDA-->", "<script>" + (HTML.parent / "ayuda.js").read_text(encoding="utf-8") + "</script>")
            return self._enviar(200, pagina.encode(), "text/html; charset=utf-8")
        if self.path == "/api/ping":
            return self._enviar(200, {"ok": True, "app": "spidernet"})
        self._enviar(404, {"error": "no existe"})

    def do_POST(self):
        if not self._host_ok() or self.headers.get("X-Panel-Token") != TOKEN:
            return self._enviar(403, {"error": "No autorizado"})
        largo = int(self.headers.get("Content-Length") or 0)
        try:
            d = json.loads(self.rfile.read(largo) or b"{}") if largo else {}
            if self.path == "/api/ping/exportar":
                return self._exportar_ping(d)
            self._enviar(200, api(self.path, d))
        except KeyError:
            self._enviar(404, {"error": "no existe"})
        except ConnectionError as e:
            self._enviar(502, {"error": datos.tr("No pude conectar al router: ", "Couldn't connect to the router: ") + str(e)})
        except Exception as e:
            self._enviar(500, {"error": f"{type(e).__name__}: {e}"})


def iniciar(simulado=False, abrir=True):
    Estado.simulado = simulado
    try:
        srv = ThreadingHTTPServer(("127.0.0.1", PUERTO), Handler)
    except OSError:
        if abrir:                                   # ya hay un panel abierto: solo mostrarlo
            webbrowser.open(f"http://127.0.0.1:{PUERTO}")
        return
    print(f"SPIDERNET en http://127.0.0.1:{PUERTO}{'  (SIMULADO)' if simulado else ''}  ·  Ctrl+C para salir")
    if abrir:
        threading.Timer(0.7, lambda: webbrowser.open(f"http://127.0.0.1:{PUERTO}")).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
