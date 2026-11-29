<p align="center">
  <img src="assets/spidernet.png" width="120" alt="logo SPIDERNET">
</p>

<h1 align="center">SPIDERNET</h1>
<p align="center"><b>Optimizador y vigía para redes de casa ASUS AiMesh</b><br>
by <a href="https://github.com/Guidatronics">Guidatronics</a> — dev + automation</p>

<p align="center">
  <a href="README.md">🇺🇸 Read in English</a> ·
  <img alt="macOS" src="https://img.shields.io/badge/macOS-compatible-00ff66?style=flat-square">
  <img alt="Windows" src="https://img.shields.io/badge/Windows%2010%2F11-compatible-00ff66?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-00ff66?style=flat-square">
  <img alt="Licencia" src="https://img.shields.io/badge/licencia-MIT-00ff66?style=flat-square">
</p>

<p align="center"><img src="docs/panel.jpg" width="820" alt="panel de SPIDERNET"></p>

SPIDERNET es un panel web estilo terminal que corre **solo en tu computadora** y:

- 🩺 **Diagnostica** tu conexión: velocidad, latencia **bajo carga** (bufferbloat), banda y señal WiFi, y el DNS más rápido para ti.
- 📡 **Mide la velocidad real desde el propio router** (speedtest de Ookla que traen muchos firmwares ASUS), sin el WiFi de por medio.
- 🛠️ **Recomienda ajustes del router** y los aplica **solo cuando apruebas cada uno**, siempre con respaldo completo y botón de deshacer.
- 🕸️ **Ve toda tu malla AiMesh**: cada equipo, a qué nodo está conectado, su banda y su señal.
- 🔔 **Vigila tu red 24/7** (cada 10 min): internet, nodos, el enlace entre nodos y tus cámaras/enchufes con IP fija. Avisa por **Telegram** y/o notificaciones de la computadora, mide la velocidad cada noche y manda un **reporte semanal**.

<p align="center"><img src="docs/equipos.jpg" width="820" alt="Equipos de toda la malla"></p>

## ✅ Requisitos

| | |
|---|---|
| Computadora | **macOS 11+** o **Windows 10/11** |
| Router | **ASUS** con firmware oficial (Asuswrt 3.0.0.4 / 3.0.0.6) o **Asuswrt-Merlin**, con SSH. Compatible con nodos AiMesh. Funciona mejor en modelos con chip Broadcom (RT-AX, GT-AX, ZenWiFi XT/ET…) |
| Python | 3.9 o más nuevo (el instalador te ayuda a conseguirlo). Sin paquetes extra |

## 🚀 Instalación (3 pasos)

1. Descarga el **ZIP** más reciente de [Releases](../../releases) y descomprímelo.
2. Doble clic al instalador:
   - **macOS:** `instalar_mac.command` (si macOS lo bloquea: clic derecho → Abrir → Abrir)
   - **Windows:** `instalar_windows.bat` (si aparece SmartScreen: Más información → Ejecutar de todas formas)
3. Se abre el panel en tu navegador. Sigue los **5 pasos de configuración** (≈3 minutos):
   1. Tus datos: usuario del router (no la contraseña) y la velocidad de tu plan.
   2. Activa SSH en el router (*Administración → Sistema*: SSH **Solo LAN**, inicio con contraseña **No**) y pega la llave que creó SPIDERNET.
   3. Prueba la conexión: detecta tu malla automáticamente.
   4. *(Opcional)* Avisos por Telegram: crea un bot con @BotFather, pega el token y pulsa *vincular*.
   5. *(Opcional)* Activa la vigilancia 24/7.

Se crea el acceso **SPIDERNET** en tu escritorio. ¿Quieres verlo antes de conectar nada? Ejecuta `python3 spidernet.py --simulado` (Windows: `py spidernet.py --simulado`) para usar un **router simulado**.

## 🛡️ Seguridad ante todo

SPIDERNET cambia la configuración del equipo del que depende toda tu casa, así que es conservador por diseño:

- **No aplica nada sin tu confirmación**, y cada recomendación explica el *porqué* y su *riesgo*.
- **Respaldo completo** de la configuración del router antes de cada cambio y **deshacer con un clic** (pestaña Historial).
- **Los cambios de internet (WAN) llevan un vigilante que corre en el router**: si no hay internet en ~2 minutos, regresa solo a lo anterior, aunque tu computadora esté apagada.
- **Nunca** pone IP fija en la WAN (muchos módems de proveedor solo dan internet a las IPs que ellos reparten).
- Entra solo con llave SSH y **solo desde tu red local**. Nunca pide ni guarda la contraseña de tu router.
- El panel solo escucha en `127.0.0.1` y usa un token por sesión: ninguna página web puede mandarle órdenes.
- Tus datos (configuración, respaldos, reportes) viven en `~/.spidernet` en tu computadora: nunca en esta carpeta ni se suben a ningún lado. Telegram es opcional y solo recibe el texto de los avisos.

## 🔧 Qué puede ajustar

20 MHz en 2.4 GHz · canal fijo de 2.4 GHz con menos vecinos (escanea ignorando tus propias redes) · 160 MHz en 5 GHz · beamforming · OFDMA · WMM · asistente de roaming (cuidando cámaras lejanas) · WPA2/WPA3 mixto · desactivar WPS · aceleración NAT por hardware · reinicio semanal programado · QoS adaptativo al tamaño de tu plan (solo si detecta bufferbloat) · DNS más rápido (solo si es claramente más rápido que el de tu proveedor). El enlace entre nodos de la malla nunca se toca.

Y consejos que no puede aplicar por ti: doble NAT (y cómo resolverlo con el DMZ o modo puente del módem), nodos con enlace débil, ubicación de nodos, picos de latencia por AirDrop/Handoff en Mac.

## ❓ Preguntas frecuentes

- **¿Funciona con otras marcas?** Todavía no: usa el `nvram` de ASUS por SSH.
- **¿Tiene que quedarse abierto?** No. La vigilancia 24/7 corre sola (launchd en macOS, Programador de tareas en Windows). La computadora debe estar encendida.
- **Desinstalar:** ejecuta `desinstalar_mac.command` / `desinstalar_windows.bat`. Tus datos se quedan en `~/.spidernet` (bórralos si quieres). Después puedes desactivar SSH en el router.

## 🗺️ Próximamente

Interfaz en inglés · Linux · otras marcas (OpenWrt) · gráficas del historial de velocidad · tráfico por equipo.

## 🤝 Contribuir

Issues y pull requests son bienvenidos, sobre todo pruebas con otros modelos ASUS y configuraciones de Windows. Nunca pegues en un issue tus archivos de `~/.spidernet` ni respaldos del router: contienen las contraseñas de tu WiFi.

## 📜 Licencia

[MIT](LICENSE) © 2026 Francisco Guida ([Guidatronics](https://github.com/Guidatronics)). El nombre y logo de Guidatronics no están cubiertos por la licencia.
ASUS, ROG, AiMesh y ZenWiFi son marcas de ASUSTeK Computer Inc. Este proyecto es independiente y no está afiliado a ASUS.
