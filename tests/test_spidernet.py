"""Pruebas sin router ni internet:  python3 -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from spidernet import actualizar, asus_extra, cobertura, datos, microcortes, multiping, plataforma, reglas, router as rt, universal  # noqa: E402

NETSH_ES = """
Hay 1 interfaz en el sistema:

    Nombre                 : Wi-Fi
    Descripción            : Intel(R) Wi-Fi 6 AX201 160MHz
    GUID                   : 1234
    Dirección física       : aa:bb:cc:dd:ee:ff
    Estado                 : conectado
    SSID                   : MiCasa-5G
    BSSID                  : 11:22:33:44:55:66
    Tipo de red            : Infraestructura
    Tipo de radio          : 802.11ax
    Autenticación          : WPA2-Personal
    Cifrado                : CCMP
    Modo de conexión       : Perfil
    Banda                  : 5 GHz
    Canal                  : 44
    Velocidad de recepción (Mbps)  : 1201
    Velocidad de transmisión (Mbps) : 1201
    Señal                  : 86%
    Perfil                 : MiCasa-5G
"""
NETSH_EN = """
    Name                   : Wi-Fi
    State                  : connected
    SSID                   : Home
    Radio type             : 802.11n
    Channel                : 6
    Receive rate (Mbps)    : 144.4
    Transmit rate (Mbps)   : 144.4
    Signal                 : 60%
"""
NETSH_DESCONECTADO = """
    Name                   : Wi-Fi
    State                  : disconnected
"""
MAC_PROFILER = """
        Current Network Information:
          Casa:
            PHY Mode: 802.11ax
            Channel: 40 (5GHz, 80MHz)
            Signal / Noise: -48 dBm / -92 dBm
            Transmit Rate: 1200
        Other Local Wi-Fi Networks:
"""


class Plataforma(unittest.TestCase):
    def test_netsh_espanol(self):
        d = plataforma.parsear_wifi_windows(NETSH_ES)
        self.assertEqual(d["canal"], 44)
        self.assertEqual(d["banda"], "5 GHz")
        self.assertEqual(d["senal"], -57)
        self.assertEqual(d["tasa"], 1201)
        self.assertEqual(d["phy"], "802.11ax")

    def test_netsh_ingles_sin_banda(self):
        d = plataforma.parsear_wifi_windows(NETSH_EN)
        self.assertEqual((d["canal"], d["banda"], d["senal"], d["tasa"]), (6, "2.4 GHz", -70, 144))

    def test_netsh_desconectado(self):
        self.assertEqual(plataforma.parsear_wifi_windows(NETSH_DESCONECTADO), {})

    def test_mac(self):
        d = plataforma.parsear_wifi_mac(MAC_PROFILER)
        self.assertEqual((d["canal"], d["banda"], d["ancho"], d["senal"], d["tasa"]), (40, "5 GHz", 80, -48, 1200))

    def test_latencia_sin_respuesta(self):
        r = plataforma.latencia("203.0.113.1", 9, n=1, timeout=0.3, pausa=0)   # red de documentación: no responde
        self.assertEqual(r["perdida"], 100.0)


class Router(unittest.TestCase):
    NV = {"cfg_device_list": "<GT-AX11000_Pro>192.168.50.1>E8:9C:25:00:00:01>1<Nodo-Sala>192.168.50.40>C8:7F:54:00:00:80>0",
          "cfg_relist": "<C8:7F:54:00:00:80>C8:7F:54:00:00:81>C8:7F:54:00:00:88>1721545649",
          "wl0_ssid": "Casa", "wl1_ssid": "Casa-5G", "wl0.1_ssid": "Invitados", "wl0_nband": "2", "wl1_nband": "1"}

    def test_nodos_y_estaciones(self):
        nodos = rt.nodos_mesh(self.NV)
        self.assertEqual(nodos["C8:7F:54:00:00:80"]["nombre"], "Nodo-Sala")
        self.assertTrue(nodos["E8:9C:25:00:00:01"]["principal"])
        self.assertEqual(rt.estaciones_mesh(self.NV), {"C8:7F:54:00:00:81", "C8:7F:54:00:00:88"})

    def test_escaneo_ignora_redes_propias(self):
        salida = ('SSID: "Casa"\nRSSI: -40 dBm\nChannel: 1\nSSID: "Invitados"\nRSSI: -42 dBm\nChannel: 1\n'
                  'SSID: "Vecino"\nRSSI: -60 dBm\nChannel: 6\nACTUAL 1\n')
        r = rt.analizar_canal_24(salida, rt.ssids_propios(self.NV))
        self.assertEqual(r["propias_excluidas"], 2)
        self.assertGreater(r["puntaje"][6], 0)
        self.assertIn(r["mejor"], (1, 11))

    def test_ancho(self):
        self.assertEqual(rt.ancho("149/80 (0xe09b)"), 80)
        self.assertEqual(rt.ancho("153 (0xd099)"), 20)
        self.assertEqual(rt.ancho("40/160"), 160)

    def test_vigilante_revierte(self):
        s = rt.script_vigilante({"wan0_proto": "dhcp"})
        self.assertIn("nvram set wan0_proto=dhcp", s)
        self.assertIn('service "restart_wan_if 0"', s)


class Reglas(unittest.TestCase):
    def test_recomendaciones_simuladas(self):
        sim = rt.RouterSimulado({})
        nv = sim.nvram()
        recs, notas = reglas.recomendar(nv, None, {"plan_bajada_mbps": 0, "plan_subida_mbps": 0}, None, sim.clientes(nv))
        titulos = [r.titulo for r in recs]
        self.assertIn("Desactivar WPS", titulos)
        self.assertTrue(any("WPA2/WPA3" in t for t in titulos))
        self.assertTrue(any("roaming a -80" in t for t in titulos))     # cámara a -79 con umbral -70
        self.assertTrue(any("DOBLE NAT" in n for n in notas))
        self.assertTrue(all("IP fija en la WAN" not in r.titulo for r in recs))

    def test_nunca_toca_la_wan_con_ip_fija(self):
        sim = rt.RouterSimulado({})
        recs, _ = reglas.recomendar(sim.nvram(), None, {}, None, [])
        for r in recs:
            self.assertNotIn("wan0_proto", r.cambios)


REDES_MAC = """
          Current Network Information:
            <redacted>:
              Channel: 40 (5GHz, 80MHz)
          Other Local Wi-Fi Networks:
            <redacted>:
              PHY Mode: 802.11b/g/n
              Channel: 6 (2GHz, 20MHz)
              Security: WPA2 Personal
              Signal / Noise: -61 dBm / -95 dBm
            Vecino:
              Channel: 149 (5GHz, 80MHz)
              Security: None
        awdl0:
          Supported Channels: 1 (2GHz), 2 (2GHz)
"""
REDES_WIN_ES = """
Nombre de interfaz : Wi-Fi
Hay 2 redes visibles actualmente.

SSID 1 : IZZI-55D1
    Tipo de red             : Infraestructura
    Autenticación           : WPA2-Personal
    Cifrado                 : CCMP
    BSSID 1                 : 11:22:33:44:55:66
         Señal              : 80%
         Tipo de radio      : 802.11ax
         Banda              : 2,4 GHz
         Canal              : 6
    BSSID 2                 : 11:22:33:44:55:67
         Señal              : 40%
         Banda              : 5 GHz
         Canal              : 44

SSID 2 : MiCasa
    Authentication          : WPA2-Personal
    BSSID 1                 : aa:aa:aa:aa:aa:aa
         Signal             : 90%
         Channel            : 1
"""
ARP_MAC = """router.lan (192.168.1.1) at e8:9c:25:0:1:2 on en0 ifscope [ethernet]
? (192.168.1.5) at 3c:84:6a:12:34:56 on en0 ifscope [ethernet]
? (192.168.1.6) at (incomplete) on en0 ifscope [ethernet]
? (192.168.1.255) at ff:ff:ff:ff:ff:ff on en0 ifscope [ethernet]
"""
ARP_WIN = """
Interfaz: 192.168.1.30 --- 0x7
  Dirección de Internet          Dirección física      Tipo
  192.168.1.1           e8-9c-25-00-01-02     dinámico
  192.168.1.5           3c-84-6a-12-34-56     dinámico
  224.0.0.22            01-00-5e-00-00-16     estático
"""


class Universal(unittest.TestCase):
    def test_redes_mac(self):
        r = plataforma.parsear_redes_mac(REDES_MAC)
        self.assertEqual([(x["canal"], x["banda"], x["senal"]) for x in r], [(6, "2.4 GHz", -61), (149, "5 GHz", None)])
        self.assertEqual(r[1]["ssid"], "Vecino")

    def test_redes_windows_mixto(self):
        r = plataforma.parsear_redes_windows(REDES_WIN_ES)
        self.assertEqual([(x["ssid"], x["canal"], x["banda"], x["senal"]) for x in r],
                         [("IZZI-55D1", 6, "2.4 GHz", -60), ("IZZI-55D1", 44, "5 GHz", -80), ("MiCasa", 1, "2.4 GHz", -55)])

    def test_unir_escaneos(self):
        a = [{"canal": 6, "banda": "2.4 GHz", "senal": None}, {"canal": 1, "banda": "2.4 GHz", "senal": -50}]
        b = [{"canal": 6, "banda": "2.4 GHz", "senal": -70}, {"canal": 6, "banda": "2.4 GHz", "senal": None}]
        r = plataforma.unir_escaneos([a, b])
        self.assertEqual(sorted(x["canal"] for x in r), [1, 6, 6])
        self.assertIn(-70, [x["senal"] for x in r if x["canal"] == 6])

    def test_arp(self):
        m = plataforma.parsear_arp(ARP_MAC)
        self.assertEqual(m["192.168.1.5"]["mac"], "3c:84:6a:12:34:56")
        self.assertEqual(m["192.168.1.1"]["nombre"], "router.lan")
        self.assertNotIn("192.168.1.6", m)
        self.assertNotIn("192.168.1.255", m)
        w = plataforma.parsear_arp(ARP_WIN)
        self.assertEqual(set(w), {"192.168.1.1", "192.168.1.5"})
        self.assertEqual(w["192.168.1.1"]["mac"], "e8:9c:25:00:01:02")

    def test_mac_privada(self):
        self.assertTrue(plataforma.mac_privada("8e:00:11:22:33:44"))
        self.assertFalse(plataforma.mac_privada("3c:84:6a:12:34:56"))

    def test_marcas(self):
        self.assertEqual(universal.identificar("<title>HG8145V5</title>"), "huawei")
        self.assertEqual(universal.identificar("location.href='/Main_Login.asp'"), "asus")
        self.assertEqual(universal.identificar("Welcome to ZXHN F670L"), "zte")
        self.assertEqual(universal.identificar("TP-Link Deco X20"), "tplink_deco")
        self.assertEqual(universal.identificar("TP-LINK Archer C6"), "tplink")
        self.assertEqual(universal.identificar("<title>Login</title>"), "")

    def test_analisis_canales_ignora_mi_red(self):
        redes = [{"ssid": "MiCasa", "canal": 1, "banda": "2.4 GHz", "senal": -40},
                 {"ssid": "A", "canal": 6, "banda": "2.4 GHz", "senal": -50},
                 {"ssid": "B", "canal": 11, "banda": "2.4 GHz", "senal": -80},
                 {"ssid": "C", "canal": 36, "banda": "5 GHz", "senal": -60}]
        a = universal.analizar_redes(redes, {"ssid": "MiCasa", "canal": 1, "banda": "2.4 GHz"})
        self.assertEqual(a["propias_excluidas"], 1)
        self.assertEqual(a["mejor_24"], 1)
        self.assertEqual(a["mejor_5"], "149–161")

    def test_consejos(self):
        diag = {"wifi": {"banda": "2.4 GHz", "senal": -55, "tasa": 144, "seguridad": "WEP"},
                "calidad": {"bajada_mbps": 90, "subida_mbps": 40, "bufferbloat_ms": 180},
                "ping_router": {"perdida": 0}, "ping_internet": {"perdida": 0, "jitter": 2},
                "dns": {"Proveedor": {"ips": ["192.168.1.1"] * 2, "mediana_ms": 60, "fallos": 0},
                        "Cloudflare": {"ips": ["1.1.1.1", "1.0.0.1"], "mediana_ms": 12, "fallos": 0}}}
        cfg = {"router_ip": "192.168.1.1", "plan_bajada_mbps": 500, "plan_subida_mbps": 100}
        cs, _ = universal.consejos(diag, cfg, "huawei")
        titulos = " | ".join(c["titulo"] for c in cs)
        self.assertIn("Tu WiFi limita", titulos)
        self.assertIn("Bufferbloat", titulos)
        self.assertIn("seguridad débil", titulos)
        self.assertIn("DNS más rápido: Cloudflare", titulos)
        bb = next(c for c in cs if "Bufferbloat" in c["titulo"])
        self.assertEqual(bb["prioridad"], "alta")
        self.assertTrue(any("router propio" in p for p in bb["pasos"]))       # Huawei de proveedor: sin QoS
        self.assertEqual(cs[0]["prioridad"], "alta")
        self.assertEqual(cs[-1]["prioridad"], "baja")

    def test_consejos_sin_diagnostico(self):
        cs, notas = universal.consejos(None, {"router_ip": "192.168.1.1"}, "")
        self.assertTrue(all(c["prioridad"] == "baja" for c in cs))
        self.assertTrue(any("diagnóstico" in n for n in notas))

    def test_ajustes_por_marca(self):
        self.assertIsNone(universal.ajuste("huawei", "qos"))
        self.assertIn("Forward Rules", universal.ajuste("huawei", "dmz"))
        self.assertEqual(universal.ajuste("tenda", "wifi"), universal.GENERICO["wifi"])



class PingMultiple(unittest.TestCase):
    def test_interpretar(self):
        self.assertEqual(multiping.interpretar("Cámara = 192.168.1.20:554"), {"etiqueta": "Cámara", "host": "192.168.1.20", "puerto": 554})
        self.assertEqual(multiping.interpretar("google.com")["puerto"], None)
        self.assertIsNone(multiping.interpretar("# comentario"))
        with self.assertRaises(ValueError):
            multiping.interpretar("mal host!!")

    def test_separar_sin_duplicados(self):
        hosts, malos = multiping.separar("8.8.8.8, 8.8.8.8\n1.1.1.1;; mal host!!")
        self.assertEqual([h["host"] for h in hosts], ["8.8.8.8", "1.1.1.1"])
        self.assertEqual(malos, ["mal host!!"])

    def _sesion(self):
        s = multiping.Sesion()
        s.configurar("A = 192.0.2.1\nB = 192.0.2.2", 5)
        a, b = s.hosts
        for ms in (10.0, 20.0, None):                       # A: 2 de 3
            s._ping = lambda h, ms=ms: (h, "192.0.2.1" if h is a else "192.0.2.2", ms if h is a else None, "")
            s.ronda_de_pings()
        return s

    def test_estadisticas(self):
        f = {x["etiqueta"]: x for x in self._sesion().filas()}
        self.assertEqual((f["A"]["enviados"], f["A"]["ok"], f["A"]["fallos"], f["A"]["promedio"]), (3, 2, 1, 15.0))
        self.assertEqual(f["A"]["perdida"], 33.3)
        self.assertEqual(f["B"]["estado"], "caido")

    def test_exportar(self):
        s = self._sesion()
        datos.IDIOMA = "en"
        txt = multiping.exportar_txt(s, "en")
        self.assertIn("Succeeded", txt)
        csv_es = multiping.exportar_csv(s, "es")
        self.assertIn("Exitosos;Fallidos", csv_es)
        self.assertIn("15,0", csv_es)                        # decimales con coma para Excel en español
        import io, zipfile
        z = zipfile.ZipFile(io.BytesIO(multiping.exportar_xlsx(s, "es")))
        self.assertIn("xl/worksheets/sheet2.xml", z.namelist())
        self.assertIn("Resumen", z.read("xl/workbook.xml").decode())
        datos.IDIOMA = "es"


class Idioma(unittest.TestCase):
    def tearDown(self):
        datos.IDIOMA = "es"

    def test_consejos_en_ingles(self):
        datos.IDIOMA = "en"
        cs, _ = universal.consejos(None, {"router_ip": "192.168.1.1"}, "tplink")
        self.assertTrue(any(c["titulo"] == "Turn off WPS" for c in cs))
        self.assertTrue(any("Advanced → System → Firmware Update" in c["porque"] for c in cs))

    def test_recomendaciones_en_ingles(self):
        datos.IDIOMA = "en"
        sim = rt.RouterSimulado({})
        recs, notas = reglas.recomendar(sim.nvram(), None, {}, None, [])
        self.assertIn("Turn off WPS", [r.titulo for r in recs])
        self.assertTrue(any("DOUBLE NAT" in n for n in notas))


class Cgnat(unittest.TestCase):
    MAC = """traceroute to 1.1.1.1 (1.1.1.1), 6 hops max, 40 byte packets
 1  192.168.50.1  7.1 ms
 2  192.168.100.1  7.1 ms
 3  172.28.32.1  7.7 ms
 4  *
 5  201.174.149.17  53.6 ms
"""
    WIN_EN = """Tracing route to one.one.one.one [1.1.1.1]
  1    <1 ms    <1 ms    <1 ms  192.168.1.1
  2     3 ms     2 ms     3 ms  187.190.12.1
  3     *        *        *     Request timed out.
"""

    def test_parsear(self):
        self.assertEqual(plataforma.parsear_ruta(self.MAC), ["192.168.50.1", "192.168.100.1", "172.28.32.1", None, "201.174.149.17"])
        self.assertEqual(plataforma.parsear_ruta(self.WIN_EN), ["192.168.1.1", "187.190.12.1", None])

    def test_clasificar(self):
        self.assertTrue(plataforma.es_cgnat(plataforma.parsear_ruta(self.MAC), "192.168.50.1"))
        self.assertFalse(plataforma.es_cgnat(plataforma.parsear_ruta(self.WIN_EN), "192.168.1.1"))
        self.assertTrue(plataforma.es_cgnat(["10.0.0.1", "100.72.1.1"], "10.0.0.1"))      # router de casa en 10.x
        self.assertIsNone(plataforma.es_cgnat(["192.168.1.1", None, None]))
        self.assertIsNone(plataforma.es_cgnat([]))

    def test_consejo(self):
        diag = {"ruta": {"saltos": [], "cgnat": True}}
        cs, _ = universal.consejos(diag, {"router_ip": "192.168.1.1"}, "")
        self.assertTrue(any("CGNAT" in c["titulo"] for c in cs))


class Actualizar(unittest.TestCase):
    def test_versiones(self):
        self.assertTrue(actualizar.es_nueva("1.10.0", "1.9.3"))
        self.assertTrue(actualizar.es_nueva("v2.0.0", "1.2.0"))
        self.assertFalse(actualizar.es_nueva("v1.2.0", "1.2.0"))
        self.assertFalse(actualizar.es_nueva("", "1.2.0"))

    def test_desactivado(self):
        self.assertEqual(actualizar.revisar({"buscar_actualizaciones": False})["activo"], False)


class RouterFalso:
    def __init__(self, respuestas):
        self.respuestas = respuestas

    def run(self, comando, timeout=45):
        for clave, texto in self.respuestas.items():
            if clave in comando:
                return texto
        return ""


class OrigenDelLag(unittest.TestCase):
    def test_origen(self):
        self.assertEqual(plataforma.origen_lag({"bufferbloat_ms": 80, "gw_lag_ms": 60}), "wifi")
        self.assertEqual(plataforma.origen_lag({"bufferbloat_ms": 80, "gw_lag_ms": 5}), "linea")
        self.assertIsNone(plataforma.origen_lag({"bufferbloat_ms": 12, "gw_lag_ms": 10}))
        self.assertIsNone(plataforma.origen_lag({"bufferbloat_ms": 80}))

    def test_consejo_wifi_sin_qos(self):
        diag = {"calidad": {"bufferbloat_ms": 90, "gw_lag_ms": 70}}
        cs, _ = universal.consejos(diag, {"router_ip": "192.168.1.1"}, "huawei")
        titulos = " | ".join(c["titulo"] for c in cs)
        self.assertIn("viene de tu WiFi", titulos)
        self.assertNotIn("Bufferbloat", titulos)


class Microcortes(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.tmp = Path(tempfile.mkdtemp())
        self.orig = microcortes.CORTES
        microcortes.CORTES = self.tmp / "microcortes.jsonl"

    def tearDown(self):
        microcortes.CORTES = self.orig

    def test_recoger_y_avisar(self):
        import time as t
        ahora = int(t.time())
        r = RouterFalso({"spidernet_cortes.log": f"{ahora - 60} {ahora - 20} vecino_ok\n{ahora - 30} {ahora - 26} vecino_falla\n"})
        nuevos = microcortes.recoger_router(r)
        self.assertEqual([c["seg"] for c in nuevos], [40, 4])
        self.assertIn("línea del proveedor", microcortes.donde(nuevos[0]))
        self.assertIn("módem", microcortes.donde(nuevos[1]))
        avisos = microcortes.avisos_nuevos(nuevos, {})
        self.assertEqual(len(avisos), 1)                       # solo el de 40 s (aún no hay 3 en una hora)
        self.assertEqual(microcortes.resumen()["dia"]["n"], 2)

    def test_tres_en_una_hora(self):
        import time as t
        ahora = int(t.time())
        lineas = "".join(f"{ahora - 900 * i - 5} {ahora - 900 * i} vecino_ok\n" for i in range(3))
        nuevos = microcortes.recoger_router(RouterFalso({"spidernet_cortes.log": lineas}))
        estado = {}
        avisos = microcortes.avisos_nuevos(nuevos, estado)
        self.assertTrue(any("3 microcortes" in a for a in avisos))
        self.assertFalse(any("3 microcortes" in a for a in microcortes.avisos_nuevos([], estado)))   # no repite antes de 3 h


class ExtrasAsus(unittest.TestCase):
    def test_salud(self):
        salida = "CPU 54866\nRADIO 0 2 45\nRADIO 1 1 49\nRADIO 2 1 47\nCARGA 0.15 0.14 0.15\nMEM 1018576 397252\nUP 109020\n"
        orig = asus_extra.HIST_ROUTER
        import tempfile
        asus_extra.HIST_ROUTER = Path(tempfile.mkdtemp()) / "h.jsonl"
        try:
            d = asus_extra.leer_salud(RouterFalso({"thermal_zone0": salida}))
        finally:
            asus_extra.HIST_ROUTER = orig
        self.assertEqual(d["cpu_c"], 54.9)
        self.assertEqual(d["radios"], {"2.4 GHz": 45, "5 GHz": 49, "5 GHz-2": 47})
        self.assertEqual((d["mem_pct"], d["uptime_h"]), (61, 30.3))
        self.assertEqual(asus_extra.problemas_salud(d), {})
        self.assertIn("router_temp", asus_extra.problemas_salud({"cpu_c": 93, "radios": {}}))

    def test_firmware(self):
        salida = "FLAG 1\nNUEVO 3006_102_38000-gabc\nACTUAL 3.0.0.6.102_37437-g2883f78\nMODELO GT-AX11000_PRO\n"
        fw = asus_extra.revisar_firmware(RouterFalso({"webs_state_flag": salida}), preguntar_a_asus=False)
        self.assertTrue(fw["hay_nuevo"])
        self.assertEqual(fw["disponible"], "3.0.0.6.102_38000-gabc")
        self.assertEqual(fw["modelo"], "GT-AX11000 PRO")


class Cobertura(unittest.TestCase):
    def test_calificar_y_consejos(self):
        self.assertEqual(cobertura.calificar({"senal": -50, "jitter_ms": 2, "perdida": 0}), "excelente")
        self.assertEqual(cobertura.calificar({"senal": -78, "jitter_ms": 2, "perdida": 0}), "mala")
        d = {"Cochera": {"senal": -78, "calidad": "mala", "nodo": "RT-AX58U"}, "Sala": {"senal": -50, "calidad": "excelente", "nodo": ""}}
        cs = cobertura.consejos(d)
        self.assertTrue(any(c.startswith("Cochera") and "Acerca" in c for c in cs))


class Secretos(unittest.TestCase):
    def test_respaldo_sin_contrasenas(self):
        nv = {"wl0_wpa_psk": "clave", "http_passwd": "x", "wgs1_priv": "k", "wl0_key1": "a", "wps_device_pin": "1",
              "wl0_chanspec": "6", "wl0_ssid": "Casa", "qos_enable": "1", "http_passwd_vacio": ""}
        r = datos.sin_secretos(nv)
        for k in ("wl0_wpa_psk", "http_passwd", "wgs1_priv", "wl0_key1", "wps_device_pin"):
            self.assertEqual(r[k], "«oculto»", k)
        self.assertEqual((r["wl0_chanspec"], r["wl0_ssid"], r["qos_enable"]), ("6", "Casa", "1"))

    def test_texto_plano_viejo_se_lee_igual(self):
        self.assertEqual(plataforma.abrir_secreto("123:ABC", "x"), "123:ABC")
        self.assertEqual(plataforma.abrir_secreto("", "x"), "")
        self.assertTrue(plataforma.esta_sellado("llavero:") and plataforma.esta_sellado("dpapi:AAAA"))
        self.assertFalse(plataforma.esta_sellado("123:ABC"))

    @unittest.skipUnless(plataforma.ES_WIN, "solo Windows")
    def test_dpapi_ida_y_vuelta(self):
        sellado = plataforma.sellar_secreto("prueba", "123456:ABC-def_ghi")
        self.assertTrue(sellado.startswith("dpapi:"))
        self.assertNotIn("ABC-def", sellado)
        self.assertEqual(plataforma.abrir_secreto(sellado, "prueba"), "123456:ABC-def_ghi")


if __name__ == "__main__":
    unittest.main()
