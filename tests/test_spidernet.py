"""Pruebas sin router ni internet:  python3 -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from spidernet import plataforma, reglas, router as rt  # noqa: E402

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
    NV = {"cfg_device_list": "<GT-AX11000_Pro>192.168.50.1>E8:9C:25:00:00:01>1<GT6>192.168.50.28>C8:7F:54:00:00:80>0",
          "cfg_relist": "<C8:7F:54:00:00:80>C8:7F:54:00:00:81>C8:7F:54:00:00:88>1721545649",
          "wl0_ssid": "Casa", "wl1_ssid": "Casa-5G", "wl0.1_ssid": "Invitados", "wl0_nband": "2", "wl1_nband": "1"}

    def test_nodos_y_estaciones(self):
        nodos = rt.nodos_mesh(self.NV)
        self.assertEqual(nodos["C8:7F:54:00:00:80"]["nombre"], "GT6")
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


if __name__ == "__main__":
    unittest.main()
