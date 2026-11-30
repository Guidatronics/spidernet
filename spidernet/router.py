"""
Conexión con routers ASUS (firmware oficial Asuswrt / Asuswrt-Merlin) por SSH con llave.
Lee la configuración (nvram), los equipos de toda la malla AiMesh, escanea canales,
mide la velocidad real desde el router y aplica cambios con respaldo.
"""
from __future__ import annotations

import json
import re
import shlex
from collections import Counter
from datetime import datetime

from .datos import tr
from . import datos, plataforma

MAC_RX = re.compile(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$")
OOKLA_CFG = "http://www.speedtest.net/api/embed/vz0azjarf5enop8a/config"   # la que usa la web de ASUS
VELOCIDAD = datos.REPORTES / "velocidad_router.jsonl"

# Cómo se activa cada tipo de cambio en el router. Los reinicios van SIEMPRE en segundo plano:
# reiniciar el WiFi o la hora corta la propia sesión SSH.
ACCIONES = {"wireless": 'service restart_wireless', "wan": 'service "restart_wan_if 0"',
            "dhcp": "service restart_dnsmasq", "tiempo": "service restart_time", "reboot": "reboot"}
ORDEN_ACCIONES = ("tiempo", "dhcp", "wan", "wireless")


class Router:
    def __init__(self, cfg):
        self.cfg = cfg

    def run(self, comando, timeout=45):
        c = self.cfg
        datos.CARPETA.mkdir(parents=True, exist_ok=True)
        cmd = ["ssh", "-i", c["ssh_key"], "-p", str(c["ssh_port"]),
               "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
               "-o", "StrictHostKeyChecking=accept-new",
               "-o", f"UserKnownHostsFile={datos.KNOWN_HOSTS}",
               f"{c['ssh_user']}@{c['router_ip']}", comando]
        rc, out, err = plataforma.run(cmd, timeout=timeout)
        if rc in (255, 127):
            raise ConnectionError(err.strip() or tr("No se pudo conectar por SSH", "Couldn't connect over SSH"))
        return out

    def nvram(self):
        out = self.run("nvram show 2>/dev/null", timeout=60)
        nv = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
        if not nv:
            raise ConnectionError(tr("El router respondió pero no entregó su configuración (nvram).", "The router answered but didn't return its settings (nvram)."))
        return nv

    def nvram_set(self, cambios: dict):
        script = "; ".join(f"nvram set {k}={shlex.quote(str(v))}" for k, v in cambios.items())
        self.run(script + "; nvram commit")

    def nvram_get(self, claves):
        out = self.run("; ".join(f'echo "{k}=$(nvram get {k})"' for k in claves))
        return dict(l.split("=", 1) for l in out.splitlines() if "=" in l)

    def en_segundo_plano(self, comando):
        self.run(f"nohup sh -c {shlex.quote('sleep 2; ' + comando)} >/dev/null 2>&1 &")

    # ── equipos de toda la malla ──
    def clientes(self, nv):
        out = self.run("cat /tmp/clientlist.json 2>/dev/null; echo; echo '<<SN>>'; "
                       "cat /tmp/allwclientlist.json 2>/dev/null; echo; echo '<<SN>>'; "
                       "cat /var/lib/misc/dnsmasq.leases 2>/dev/null")
        partes = out.split("<<SN>>")
        rssi, donde = {}, {}

        def recorrer(obj, nodo=None, banda=None):
            if not isinstance(obj, dict):
                return
            for k, v in obj.items():
                if MAC_RX.match(k) and isinstance(v, dict) and v and (nodo or banda) and not any(MAC_RX.match(x) for x in v):
                    donde.setdefault(k.upper(), (nodo, banda))
                    if "rssi" in v:
                        rssi[k.upper()] = v.get("rssi")
                elif MAC_RX.match(k):
                    recorrer(v, k.upper(), banda)
                else:
                    recorrer(v, nodo, k)

        for txt in partes[:2]:
            for linea in txt.splitlines():
                if linea.strip().startswith("{"):
                    try:
                        recorrer(json.loads(linea))
                    except ValueError:
                        pass
        leases = {}
        for l in (partes[2] if len(partes) > 2 else "").splitlines():
            p = l.split()
            if len(p) >= 4:
                leases[p[1].upper()] = (p[2], p[3])
        nodos = nodos_mesh(nv)
        nombres_nodo = {m: n["nombre"] for m, n in nodos.items()}
        sta_nodos = estaciones_mesh(nv)
        lista = []
        for mac, (nodo, banda) in donde.items():
            ip, nombre = leases.get(mac, ("", ""))
            r = rssi.get(mac)
            lista.append({"mac": mac, "ip": ip, "nombre": "" if nombre in ("*", "?") else nombre,
                          "nodo": nombres_nodo.get(nodo or "", nodo or ""), "banda": _banda_txt(banda),
                          "rssi": int(r) if r not in (None, "") and re.fullmatch(r"-?\d+", str(r)) else None,
                          "es_nodo": mac in sta_nodos})
        return lista

    def escanear_24(self, nv):
        ifn = next((nv.get(f"wl{i}_ifname") for i in bandas(nv) if nv.get(f"wl{i}_nband") == "2"), "eth6")
        return self.run(f"wl -i {ifn} scan 2>/dev/null; sleep 5; wl -i {ifn} scanresults 2>/dev/null; "
                        f"echo ACTUAL $(wl -i {ifn} chanspec 2>/dev/null)", timeout=60)

    def tiene_speedtest(self):
        return "si" in self.run("[ -x /usr/sbin/ookla ] && echo si || echo no")

    def chanspec_actual(self, nv, i):
        return self.run(f"wl -i {nv.get(f'wl{i}_ifname')} chanspec 2>/dev/null").strip()


class RouterSimulado(Router):
    """Router falso para probar SPIDERNET sin tocar nada real (python spidernet.py --simulado)."""
    NV = {"productid": "RT-AX88U_PRO", "firmver": "3.0.0.6", "buildno": "102", "extendno": "34791",
          "smart_connect_x": "0", "wps_enable": "1", "qos_enable": "0", "qos_type": "1", "qos_ibw": "0",
          "qos_obw": "0", "runner_disable": "0", "fc_disable": "0", "wan0_dnsenable_x": "1",
          "wan0_dns": "10.0.0.53", "wan0_dns1_x": "", "wan0_dns2_x": "", "wan0_ipaddr": "192.168.1.20",
          "wan0_gateway": "192.168.1.1", "wan0_state_t": "2", "reboot_schedule_enable": "0",
          "reboot_schedule": "00000000000", "reboot_schedule_type": "0",
          "cfg_device_list": "<RT-AX88U_PRO>192.168.50.1>AA:00:00:00:00:01>1<RT-AX58U>192.168.50.2>AA:00:00:00:00:02>0",
          "cfg_relist": "<AA:00:00:00:00:02>AA:00:00:00:00:03>AA:00:00:00:00:04>0",
          "wl0_nband": "2", "wl1_nband": "1", "wl0_ifname": "eth6", "wl1_ifname": "eth7",
          "wl0_ssid": "MiCasa", "wl1_ssid": "MiCasa-5G",
          "wl0_bw": "0", "wl1_bw": "0", "wl1_bw_160": "0", "wl0_chanspec": "0", "wl1_chanspec": "0",
          "wl0_11ax": "1", "wl1_11ax": "1", "wl0_txbf": "1", "wl1_txbf": "1", "wl0_itxbf": "0",
          "wl1_itxbf": "1", "wl0_ofdma": "0", "wl1_ofdma": "1", "wl0_user_rssi": "-70", "wl1_user_rssi": "0",
          "wl0_wme": "on", "wl1_wme": "on", "wl1_auth_mode_x": "psk2", "wl1_mfp": "0",
          "dhcp_staticlist": "<AA:BB:CC:00:00:02>192.168.50.80>>camara-patio"}

    def __init__(self, cfg):
        super().__init__(cfg)
        self.nv = dict(self.NV)

    def run(self, comando, timeout=45):
        if "ookla" in comando:
            return "si"
        if "chanspec" in comando:
            return "36/80 (0xe02a)"
        return ""

    def nvram(self):
        return dict(self.nv)

    def nvram_set(self, cambios):
        self.nv.update({k: str(v) for k, v in cambios.items()})

    def nvram_get(self, claves):
        return {k: self.nv.get(k, "") for k in claves}

    def en_segundo_plano(self, comando):
        pass

    def clientes(self, nv):
        return [{"mac": "AA:BB:CC:00:00:01", "ip": "192.168.50.20", "nombre": "Laptop", "nodo": "RT-AX88U_PRO", "banda": "5 GHz", "rssi": -48, "es_nodo": False},
                {"mac": "AA:BB:CC:00:00:02", "ip": "192.168.50.80", "nombre": "camara-patio", "nodo": "RT-AX88U_PRO", "banda": "2.4 GHz", "rssi": -79, "es_nodo": False},
                {"mac": "AA:BB:CC:00:00:03", "ip": "192.168.50.31", "nombre": "TV-sala", "nodo": "RT-AX58U", "banda": "5 GHz", "rssi": -58, "es_nodo": False},
                {"mac": "AA:00:00:00:00:04", "ip": "", "nombre": "", "nodo": "RT-AX88U_PRO", "banda": "5 GHz", "rssi": -63, "es_nodo": True}]

    def escanear_24(self, nv):
        return ('SSID: "Vecino1"\nRSSI: -60 dBm\nChannel: 1\nSSID: "Vecino2"\nRSSI: -55 dBm\nChannel: 6\n'
                'SSID: "MiCasa"\nRSSI: -40 dBm\nChannel: 11\nSSID: "Vecino3"\nRSSI: -85 dBm\nChannel: 11\nACTUAL 6\n')

    def tiene_speedtest(self):
        return True


# ───────────────────────── utilidades de configuración ─────────────────────────
def bandas(nv):
    return [i for i in range(4) if nv.get(f"wl{i}_nband")]


def banda_nombre(nv, i):
    tipo = nv.get(f"wl{i}_nband")
    if tipo == "2":
        return "2.4 GHz"
    if tipo == "4":
        return "6 GHz"
    cincos = [j for j in bandas(nv) if nv.get(f"wl{j}_nband") == "1"]
    return f"5 GHz-{cincos.index(i) + 1}" if len(cincos) > 1 else "5 GHz"


def _banda_txt(b):
    return {"2G": "2.4 GHz", "5G": "5 GHz", "5G1": "5 GHz-2", "6G": "6 GHz", "wired_client_list": "cable"}.get(b or "", b or "")


def nodos_mesh(nv):
    """{mac: {nombre, ip, principal}} de cfg_device_list (router principal + nodos AiMesh)."""
    nodos = {}
    for parte in nv.get("cfg_device_list", "").split("<"):
        c = parte.split(">")
        if len(c) >= 3 and MAC_RX.match(c[2]):
            nodos[c[2].upper()] = {"nombre": c[0].replace("_", " "), "ip": c[1], "principal": c[3:4] == ["1"]}
    repetidos = Counter(n["nombre"] for n in nodos.values())
    for n in nodos.values():                       # dos nodos del mismo modelo: distinguirlos por IP
        if repetidos[n["nombre"]] > 1:
            n["nombre"] += f" (.{n['ip'].rsplit('.', 1)[-1]})"
    return nodos


def estaciones_mesh(nv):
    """MACs con las que los nodos se enlazan por WiFi al router (cfg_relist)."""
    macs = set()
    for parte in nv.get("cfg_relist", "").split("<"):
        c = [x.upper() for x in parte.split(">") if MAC_RX.match(x)]
        macs.update(c[1:])
    return macs


def detectar_enlace_mesh(router, nv):
    """Banda y canal que usan los nodos para enlazarse al router (para vigilar que no se degrade)."""
    sta = estaciones_mesh(nv)
    if not sta:
        return {}
    cuenta = Counter()
    for i in bandas(nv):
        out = router.run(f"wl -i {nv.get(f'wl{i}_ifname')} assoclist 2>/dev/null")
        cuenta[i] = sum(1 for m in re.findall(r"([0-9A-Fa-f:]{17})", out) if m.upper() in sta)
    if not cuenta or max(cuenta.values()) == 0:
        return {}
    i = max(cuenta, key=lambda b: (cuenta[b], nv.get(f"wl{b}_nband") == "1"))
    cs = router.chanspec_actual(nv, i)
    actual = cs.split()[0] if cs else ""
    return {"banda": i, "nombre": banda_nombre(nv, i), "chanspec": actual,
            "chanspec_nvram": nv.get(f"wl{i}_chanspec", ""), "ancho": ancho(actual)}


def ancho(chanspec):
    m = re.search(r"/(\d+)", chanspec or "")
    if m:
        return int(m.group(1))
    primero = (chanspec or "").strip().split(" ")[0]
    return 20 if re.fullmatch(r"\d+[lu]?", primero) else 0


def ssids_propios(nv):
    return {v for k, v in nv.items() if re.fullmatch(r"(wl\d(\.\d)?|apg\d+)_ssid", k) and v}


def analizar_canal_24(salida, excluir=()):
    """Elige entre 1/6/11 el canal con menos interferencia de VECINOS (tus redes no cuentan)."""
    aps, propias = [], 0
    for bloque in re.split(r"\n(?=SSID:)", salida):
        r = re.search(r"RSSI:\s*(-?\d+)", bloque)
        c = re.search(r"Chanspec:.*?channel (\d+)", bloque) or re.search(r"Channel:\s*(\d+)", bloque)
        s = re.search(r'SSID:\s*"(.*)"', bloque)
        if s and s.group(1) in excluir:
            propias += 1
            continue
        if r and c and int(r.group(1)) < 0:
            aps.append((int(c.group(1)), int(r.group(1))))
    puntaje = {}
    for cand in (1, 6, 11):
        puntaje[cand] = round(sum(max(0, rs + 100) * (1 - abs(ch - cand) / 5)
                                  for ch, rs in aps if abs(ch - cand) < 5), 1)
    act = re.search(r"ACTUAL\s+(\d+)", salida)
    return {"aps": aps, "puntaje": puntaje, "mejor": min(puntaje, key=puntaje.get),
            "actual": int(act.group(1)) if act else None, "propias_excluidas": propias}


def resumen(nv):
    pref = "wan0_" if "wan0_dnsenable_x" in nv else "wan_"
    auto = nv.get(f"{pref}dnsenable_x", "1") == "1"
    bw_txt = {"0": "automático", "1": "20 MHz", "2": "40 MHz", "3": "80 MHz", "5": "160 MHz"}
    out_bandas = []
    for i in bandas(nv):
        bw = nv.get(f"wl{i}_bw")
        out_bandas.append({
            "nombre": banda_nombre(nv, i),
            "ancho": ("auto 20/40" if bw == "0" and nv.get(f"wl{i}_nband") == "2" else bw_txt.get(bw, bw or "?")),
            "canal": "auto" if nv.get(f"wl{i}_chanspec") in ("0", "", None) else nv.get(f"wl{i}_chanspec"),
            "mhz160": None if f"wl{i}_bw_160" not in nv or nv.get(f"wl{i}_nband") == "2" else nv.get(f"wl{i}_bw_160") == "1",
            "oculta": nv.get(f"wl{i}_closed") == "1",
            "seguridad": {"psk2": "WPA2", "psk2sae": "WPA2/WPA3", "sae": "WPA3", "open": "abierta"}.get(nv.get(f"wl{i}_auth_mode_x", ""), nv.get(f"wl{i}_auth_mode_x", "")),
        })
    return {"modelo": nv.get("productid", "?").replace("_", " "),
            "firmware": f"{nv.get('firmver', '?')}.{nv.get('buildno', '?')}_{nv.get('extendno', '?')}",
            "bandas": out_bandas, "nodos": [n["nombre"] for n in nodos_mesh(nv).values()],
            "smart_connect": nv.get("smart_connect_x", "0") != "0", "qos": nv.get("qos_enable") == "1",
            "qos_bajada": int(nv.get("qos_ibw") or 0) / 1000, "qos_subida": int(nv.get("qos_obw") or 0) / 1000,
            "wps": nv.get("wps_enable") == "1", "reinicio_semanal": nv.get("reboot_schedule_enable") == "1",
            "wan_ip": nv.get("wan0_ipaddr", ""),
            "dns": (tr("del proveedor (automático) ", "ISP's (automatic) ") + nv.get("wan0_dns", "")) if auto
            else f"{nv.get(pref + 'dns1_x', '')} {nv.get(pref + 'dns2_x', '')}"}


# ───────────────────────── velocidad real desde el router ─────────────────────────
def speedtest_router(router, origen="manual"):
    """Speedtest de Ookla corriendo EN el router (muchos modelos ASUS lo traen): internet real, sin WiFi."""
    out = router.run(f"cd /tmp && /usr/sbin/ookla -c {OOKLA_CFG} -f json -p no 2>/dev/null", timeout=150)
    if isinstance(router, RouterSimulado):
        out = '{"type":"result","download":{"bandwidth":59100000},"upload":{"bandwidth":6050000},"ping":{"latency":3.2,"jitter":0.2},"packetLoss":0,"server":{"name":"Simulado","location":"Ciudad"}}'
    lineas = [l for l in out.splitlines() if '"type":"result"' in l]
    if not lineas:
        raise RuntimeError(tr("Tu router no tiene speedtest integrado o no respondió.", "Your router has no built-in speedtest or didn't answer."))
    d = json.loads(lineas[-1])
    mbps = lambda b: round(b * 8 / 1e6, 1)
    r = {"fecha": datetime.now().isoformat(timespec="seconds"), "origen": origen,
         "bajada_mbps": mbps(d["download"]["bandwidth"]), "subida_mbps": mbps(d["upload"]["bandwidth"]),
         "ping_ms": round(d["ping"]["latency"], 1), "jitter_ms": round(d["ping"]["jitter"], 2),
         "perdida_pct": d.get("packetLoss"), "servidor": f'{d["server"]["name"]} ({d["server"]["location"]})'}
    datos.agregar_linea(VELOCIDAD, r)
    return r


# ───────────────────────── vigilante de cambios de internet ─────────────────────────
def script_vigilante(anteriores, espera=90, hosts=("1.1.1.1", "8.8.8.8", "9.9.9.9"), prueba=False):
    """Corre EN EL ROUTER: reinicia la WAN y, si en ~2 min no hay internet, restaura solo la
    configuración anterior. No depende de que tu computadora siga conectada."""
    restaurar = "; ".join(f"nvram set {k}={shlex.quote(str(v))}" for k, v in anteriores.items())
    revertir = "echo PRUEBA: aqui revertiria >> $LOG" if prueba else f'{restaurar}; nvram commit; service "restart_wan_if 0"'
    return f"""LOG=/tmp/spidernet_vigilante.log
echo "$(date '+%H:%M:%S') inicio" > $LOG
{'echo PRUEBA >> $LOG' if prueba else 'service "restart_wan_if 0"'}
sleep {espera}
ok=0
for i in 1 2 3 4 5 6; do
  for h in {' '.join(hosts)}; do ping -c1 -W2 $h >/dev/null 2>&1 && ok=1 && break; done
  [ $ok = 1 ] && break
  sleep 5
done
if [ $ok = 1 ]; then echo "$(date '+%H:%M:%S') INTERNET OK: cambio confirmado" >> $LOG
else echo "$(date '+%H:%M:%S') SIN INTERNET: revirtiendo" >> $LOG; {revertir}; echo "$(date '+%H:%M:%S') revertido" >> $LOG
fi"""


def reiniciar_servicios(router, acciones):
    """Activa los cambios. Devuelve un mensaje para mostrar."""
    acciones = set(acciones)
    if "reboot" in acciones:
        router.en_segundo_plano("reboot")
        return tr("Reiniciando el router: vuelve en unos 3 minutos.", "Rebooting the router: back in about 3 minutes.")
    cmds = [ACCIONES[a] for a in ORDEN_ACCIONES if a in acciones]
    if cmds:
        router.en_segundo_plano("; ".join(cmds))
    if "wireless" in acciones:
        return tr("Reiniciando el WiFi: se corta ≈1 minuto y vuelve solo.", "Restarting Wi-Fi: it drops for ≈1 minute and comes back.")
    return tr("Cambios activados sin cortar el WiFi.", "Changes activated without dropping Wi-Fi.")
