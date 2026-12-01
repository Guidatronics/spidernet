<p align="center">
  <img src="assets/spidernet.png" width="120" alt="logo SPIDERNET">
</p>

<h1 align="center">SPIDERNET</h1>
<p align="center"><b>Optimizador y vigía para redes de casa — cualquier router, con modo de ajuste automático para ASUS AiMesh</b><br>
by <a href="https://github.com/Guidatronics">Guidatronics</a> — dev + automation</p>

<p align="center">
  <a href="README.md">🇺🇸 Read in English</a> ·
  <img alt="macOS" src="https://img.shields.io/badge/macOS-compatible-00ff66?style=flat-square">
  <img alt="Windows" src="https://img.shields.io/badge/Windows%2010%2F11-compatible-00ff66?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-00ff66?style=flat-square">
  <img alt="Licencia" src="https://img.shields.io/badge/licencia-MIT-00ff66?style=flat-square">
  <a href="https://paypal.me/FranciscoGuida1"><img alt="Donar con PayPal" src="https://img.shields.io/badge/PayPal-Donar-00ff66?style=flat-square&logo=paypal&logoColor=white"></a>
</p>

<p align="center"><img src="docs/panel_es.png" width="880" alt="panel de SPIDERNET"></p>

SPIDERNET es un panel web estilo terminal que corre **solo en tu computadora**, en **español o inglés** (botón **ES | EN** arriba). Tiene dos modos:

> 🧭 **No necesitas saber de redes.** La primera vez el panel te guía en 5 pasos; cada resultado viene con una calificación en palabras simples («excelente: recibes lo que pagas», «se traba cuando alguien descarga») y un resumen del diagnóstico. Toca cualquier **?** para saber qué significa un dato, qué es bueno o malo y qué hacer, o abre la pestaña **ayuda** (glosario completo y preguntas frecuentes).

<p align="center"><img src="docs/ayuda_es.png" width="880" alt="Pestaña de ayuda: cómo empezar y qué significa cada resultado"></p>

### 🌐 Modo universal: cualquier router o módem
Telmex, Totalplay, Izzi, Megacable, TP-Link, Deco, Huawei, ZTE, Netgear… SPIDERNET nunca entra a tu router: mide todo desde tu computadora y te dice, paso a paso **para la marca de tu router**, qué cambiar.

- 🩺 **Diagnostica** tu conexión: velocidad contra tu plan, latencia **bajo carga** (bufferbloat) —y **si ese lag viene de tu WiFi o de tu proveedor**—, banda, señal y enlace WiFi, pérdida de paquetes, jitter y el DNS más rápido para ti.
- 🔎 **Detecta la marca y modelo de tu router** por su página de inicio de sesión, y si tu proveedor te tiene en **CGNAT** (IP compartida que impide VPN y acceso remoto), con cómo pedir una IP pública.
- 📋 **Lista todos los equipos de tu red**, te deja ponerles nombre y avisa cuando **se conecta uno desconocido** (detección de intrusos).
- 📶 **Escanea el WiFi de tus vecinos** y encuentra el canal de 2.4 GHz y el grupo de 5 GHz con menos interferencia.
- 💡 **Consejos priorizados** con la ruta del menú para tu marca (dónde está el QoS, el canal, el DNS, el DMZ, el WPS…).
- 🔔 **Vigilancia 24/7** desde la computadora: router, internet y DNS funcionando, y los equipos que marques (cámaras, enchufes, consola) siguen conectados.
- 📉 **Detector de microcortes:** anota cada corte de internet de unos segundos (los que los speedtests nunca ven) y dónde fue —la línea de tu proveedor o tu WiFi/router—, y te avisa de los largos o repetidos. Evidencia para reclamar.
- 🗺️ **Mapa de cobertura WiFi:** caminas con tu laptop, mides cada cuarto y ves cuáles están flojos y qué hacer.
- 📶 **Ping múltiple:** ping a muchos hosts e IPs cada N segundos (o a un puerto TCP para equipos que bloquean el ping) con éxitos, fallos y tiempo promedio en una tabla; exporta a **TXT, CSV o Excel**, o cópiala.

<p align="center"><img src="docs/consejos_es.png" width="880" alt="Consejos priorizados para tu marca de router"></p>
<p align="center"><img src="docs/cgnat_es.png" width="880" alt="CGNAT detectado: cómo pedir a tu proveedor una IP pública"></p>

### ⚡ Modo ASUS: ajuste automático completo
Todo lo anterior y además SPIDERNET **se conecta a tu router ASUS por SSH**:

- 🛠️ **Recomienda ajustes del router** y los aplica **solo cuando apruebas cada uno**, siempre con respaldo completo y botón de deshacer.
- 📡 **Mide la velocidad real desde el propio router** (speedtest de Ookla que traen muchos firmwares ASUS), sin el WiFi de por medio.
- 🕸️ **Ve toda tu malla AiMesh**: cada equipo, a qué nodo está conectado, su banda y su señal, y vigila el enlace entre nodos.
- 🌡️ **Salud del router y firmware:** temperatura del procesador y los radios, carga y memoria, y aviso cuando ASUS publica firmware nuevo.
- 🛡️ **Amenazas de AiProtection:** sitios maliciosos, ataques y equipos infectados que bloqueó el router, por equipo, con aviso de ataques e infectados.
- 📉 El detector de microcortes corre **en el propio router**: funciona aunque tu computadora esté apagada.

En ambos modos avisa por **Telegram** y/o notificaciones de la computadora, mide la velocidad cada noche y manda un **reporte semanal**.

### 📶 Ping múltiple (en ambos modos)
Escribe hosts o IPs (con nombre opcional `Nombre = IP`, o `host:puerto` para equipos que bloquean el ping), elige el intervalo y mira en vivo los éxitos, fallos, pérdida y tiempo promedio/mínimo/máximo. Exporta a **TXT, CSV o Excel**, o copia la tabla.

<p align="center"><img src="docs/ping_es.png" width="880" alt="Pestaña de ping múltiple con exportación a TXT, CSV y Excel"></p>

<p align="center"><img src="docs/monitoreo_es.png" width="880" alt="Microcortes, salud del router, firmware y AiProtection"></p>
<p align="center"><img src="docs/cobertura_es.png" width="880" alt="Mapa de cobertura WiFi por cuarto"></p>
<p align="center"><img src="docs/red_es.png" width="880" alt="Modo universal: equipos de tu red"></p>
<p align="center"><img src="docs/equipos_es.png" width="880" alt="Modo ASUS: equipos de toda la malla"></p>

## ✅ Requisitos

| | |
|---|---|
| Computadora | **macOS 11+** o **Windows 10/11** |
| Router | **Modo universal:** cualquier router o módem. **Modo ASUS:** ASUS con firmware oficial (Asuswrt 3.0.0.4 / 3.0.0.6) o **Asuswrt-Merlin**, con SSH; compatible con nodos AiMesh; funciona mejor en modelos con chip Broadcom (RT-AX, GT-AX, ZenWiFi XT/ET…) |
| Python | **No hace falta** con el programa listo (`.exe` / `.app`). Solo el ZIP de código necesita Python 3.9 o más nuevo (sin paquetes extra) |
| Drivers o programas extra | **Ninguno.** Usa lo que ya trae el sistema (ping, ssh, curl, WiFi). Solo necesitas un navegador (Chrome, Edge, Safari o Firefox) |

## 🚀 Instalación

**Lo más fácil: sin Python.** En [Releases](../../releases/latest) descarga:

| | Archivo | La primera vez |
|---|---|---|
| **Windows 10/11** | `SPIDERNET-x.y.z-windows.exe` | Ponlo en una carpeta donde se vaya a quedar (por ejemplo *Documentos*) y dale doble clic. Si aparece SmartScreen: **Más información → Ejecutar de todas formas**. |
| **macOS 11+** (Apple Silicon e Intel) | `SPIDERNET-x.y.z-macos.zip` | Descomprímelo, arrastra **SPIDERNET** a *Aplicaciones* y luego **clic derecho → Abrir → Abrir** (o *Ajustes del Sistema → Privacidad y seguridad → Abrir de todas formas*). |

> [!IMPORTANT]
> **La primera vez verás un aviso de seguridad. Es normal:** el programa todavía no tiene firma digital de pago (certificado de Microsoft / Apple), así que el sistema no reconoce al autor. Pasa solo la primera vez.
>
> **Windows** — aparece *«Windows protegió su PC»* (SmartScreen):
> 1. Haz clic en **Más información**.
> 2. Haz clic en **Ejecutar de todas formas**.
>
> **Mac** — aparece *«no se puede abrir porque es de un desarrollador no identificado»*:
> 1. En *Aplicaciones*, haz **clic derecho** (o Control + clic) sobre **SPIDERNET** → **Abrir**.
> 2. En el aviso, vuelve a pulsar **Abrir**.
> 3. Si no aparece el botón *Abrir*: *Ajustes del Sistema → Privacidad y seguridad* → baja hasta SPIDERNET → **Abrir de todas formas**.
>
> Los ejecutables los arma GitHub Actions automáticamente a partir del código público de este repositorio (`.github/workflows`), sin pasar por la computadora de nadie.

El programa no tiene ventana propia: abre el panel en tu navegador. No lo cambies de lugar después de activar la vigilancia 24/7 (la revisión programada apunta a él).

**Alternativa: ZIP de código (necesita Python 3.9+):** descarga `SPIDERNET-x.y.z.zip`, descomprímelo y dale doble clic a `instalar_mac.command` (macOS) o `instalar_windows.bat` (Windows).

**Después (≈1–3 minutos):** se abre el panel en tu navegador y detecta tu router. Elige tu modo (paso 0):
   - **Cualquier router (universal):** escribe la velocidad de tu plan y marca con 👁 los equipos que quieras vigilar. ≈1 minuto.
   - **ASUS (completo):** escribe el usuario del router (no la contraseña) y tu plan, activa SSH en el router (*Administración → Sistema*: SSH **Solo LAN**, inicio con contraseña **No**), pega la llave que creó SPIDERNET y prueba la conexión: detecta tu malla automáticamente. ≈3 minutos.
   - Después, en ambos: *(opcional)* avisos por Telegram (crea un bot con @BotFather, pega el token y pulsa *vincular*) y *(opcional)* la vigilancia 24/7.

Con el ZIP de código se crea el acceso **SPIDERNET** en tu escritorio. ¿Quieres verlo antes de conectar nada? Ejecuta `python3 spidernet.py --simulado` (Windows: `py spidernet.py --simulado`) para usar **datos de prueba** (elige cualquiera de los dos modos en Configuración).

## 🛡️ Seguridad ante todo

En modo universal SPIDERNET solo lee (el WiFi de tu computadora, la tabla ARP y el título de la página del router) y nunca cambia nada. En modo ASUS cambia la configuración del equipo del que depende toda tu casa, así que es conservador por diseño:

- **No aplica nada sin tu confirmación**, y cada recomendación explica el *porqué* y su *riesgo*.
- **Respaldo** de la configuración del router antes de cada cambio (sin contraseñas: las del WiFi, del router y de la VPN nunca se copian) y **deshacer con un clic** (pestaña Historial).
- **Los cambios de internet (WAN) llevan un vigilante que corre en el router**: si no hay internet en ~2 minutos, regresa solo a lo anterior, aunque tu computadora esté apagada.
- **Nunca** pone IP fija en la WAN (muchos módems de proveedor solo dan internet a las IPs que ellos reparten).
- Entra solo con llave SSH y **solo desde tu red local**. Nunca pide ni guarda la contraseña de tu router.
- El panel solo escucha en `127.0.0.1` y usa un token por sesión: ninguna página web puede mandarle órdenes.
- Tus datos (configuración, respaldos, reportes) viven en `~/.spidernet` en tu computadora, en una carpeta **que solo tu usuario puede leer**: nunca en esta carpeta ni se suben a ningún lado. Telegram es opcional y solo recibe el texto de los avisos.
- **El token de tu bot de Telegram se guarda cifrado:** en el **Llavero de macOS** o con el cifrado de **Windows (DPAPI)**, que solo tu usuario en esa computadora puede abrir. Nunca en texto plano.

## 🔧 Qué puede ajustar (modo ASUS)

20 MHz en 2.4 GHz · canal fijo de 2.4 GHz con menos vecinos (escanea ignorando tus propias redes) · 160 MHz en 5 GHz · beamforming · OFDMA · WMM · asistente de roaming (cuidando cámaras lejanas) · WPA2/WPA3 mixto · desactivar WPS · aceleración NAT por hardware · reinicio semanal programado · QoS adaptativo al tamaño de tu plan (solo si detecta bufferbloat) · DNS más rápido (solo si es claramente más rápido que el de tu proveedor). El enlace entre nodos de la malla nunca se toca.

Y consejos que no puede aplicar por ti: doble NAT (y cómo resolverlo con el DMZ o modo puente del módem), nodos con enlace débil, ubicación de nodos, picos de latencia por AirDrop/Handoff en Mac.

## ❓ Preguntas frecuentes

- **¿Funciona con otras marcas?** Sí, en modo universal (diagnóstico, equipos, escaneo WiFi, consejos y vigilancia 24/7). El ajuste automático necesita ASUS (usa su `nvram` por SSH); OpenWrt es lo siguiente.
- **¿Por qué faltan equipos en la lista?** Los celulares en reposo a veces no responden; los equipos detrás de un repetidor pueden compartir una MAC (aparecen como *vía repetidor*). En redes más grandes que /24 el escaneo es parcial.
- **Windows 11 pide Ubicación para escanear el WiFi.** Es una regla de Windows para cualquier escáner WiFi: Configuración → Privacidad → Ubicación → activar.
- **¿Tiene que quedarse abierto?** No. La vigilancia 24/7 corre sola (launchd en macOS, Programador de tareas en Windows). La computadora debe estar encendida.
- **Windows Defender o mi antivirus marca el `.exe`.** Los programas sin firma hechos con PyInstaller a veces dan falsos positivos. El `.exe` lo arma GitHub Actions automáticamente a partir del código de este repositorio (ver `.github/workflows`); si prefieres, usa el ZIP de código.
- **¿El detector de microcortes alenta algo?** No. En modo ASUS corre en el router (un ping cada 2 s). En modo universal es un proceso diminuto en tu computadora (un intento de conexión cada 2 s, alrededor de 1 MB al día); se pausa si tu laptop sale de casa y se detiene al apagar la vigilancia.
- **¿Se conecta a algo en internet?** Solo para medir (velocidad, DNS, ping), a Telegram si lo activas, y para preguntar a GitHub si hay versión nueva al abrir el panel (se puede apagar en Configuración). Nunca instala nada por su cuenta.
- **Desinstalar:** apaga la vigilancia en Configuración y borra el programa (con el ZIP de código: ejecuta `desinstalar_mac.command` / `desinstalar_windows.bat`). Tus datos se quedan en `~/.spidernet` (bórralos si quieres). Después puedes desactivar SSH en el router.

## 🗺️ Próximamente

Linux · ajuste automático para OpenWrt · gráficas del historial de ping y cortes · comandos por Telegram (/estado, /velocidad…) · gráficas del historial de velocidad · tráfico por equipo.

## 🤝 Contribuir

Issues y pull requests son bienvenidos, sobre todo pruebas con otros modelos ASUS, módems de proveedor (para que la guía por marca tenga rutas de menú más exactas) y configuraciones de Windows. Nunca pegues en un issue tus archivos de `~/.spidernet`: contienen los nombres y direcciones de los equipos de tu casa.

Las capturas se generan en alta resolución con `node tools/capturas.mjs` (Google Chrome sin ventana + el panel en modo simulado con datos de demostración).

## 💚 Apoya el proyecto

SPIDERNET es gratis y lo seguirá siendo. Si te ayudó con tu red, puedes invitarme un café:

[![Donar con PayPal](https://img.shields.io/badge/PayPal-Donar-00ff66?style=for-the-badge&logo=paypal&logoColor=white)](https://paypal.me/FranciscoGuida1)

Darle una estrella ⭐ al repositorio y contar cómo te funcionó con tu router también ayuda mucho.

## 📜 Licencia

[MIT](LICENSE) © 2026 Francisco Guida ([Guidatronics](https://github.com/Guidatronics)). El nombre y logo de Guidatronics no están cubiertos por la licencia.
ASUS, ROG, AiMesh y ZenWiFi son marcas de ASUSTeK Computer Inc. Este proyecto es independiente y no está afiliado a ASUS.
