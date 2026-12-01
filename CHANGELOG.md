# Changelog

## 1.4.0 — 2026-11-30
- **Para gente sin conocimientos de redes:** guía de inicio en 5 pasos, una calificación en palabras simples debajo de cada resultado y un **resumen del diagnóstico** («recibes 94 % de lo que pagas», «se traba cuando alguien descarga, la causa es el WiFi»).
  *Beginner friendly: 5-step getting-started guide, a plain-words grade under every result and a diagnosis summary.*
- **Botón ? en cada resultado y tarjeta** y pestaña nueva **ayuda**: qué significa cada dato, qué es bueno o malo, qué hacer, y preguntas frecuentes (23 temas, español e inglés).
  *A ? button on every result and card, plus a new help tab: what each number means, good/bad ranges, what to do, and FAQ.*
- **Seguridad:** el token de Telegram se guarda cifrado (Llavero de macOS / DPAPI de Windows; las configuraciones anteriores se migran solas), la carpeta `~/.spidernet` queda solo para tu usuario y los respaldos del router ya no copian contraseñas (WiFi, router, VPN, DDNS). El token tampoco aparece en la lista de procesos al mandar avisos.
  *Security: Telegram token encrypted at rest (macOS Keychain / Windows DPAPI, auto-migrated), private data folder, router backups without passwords.*

## 1.3.0 — 2026-11-29
- **¿El lag es de tu WiFi o de tu proveedor?** Durante la prueba de velocidad se mide el ping a internet y a tu router: si el de tu router sube, el lag es del WiFi (y el QoS no ayuda); si no, es de la línea. El bufferbloat ahora se mide como lo sienten juegos y llamadas.
  *Is your lag Wi-Fi or provider? The diagnosis splits loaded latency into Wi-Fi vs line.*
- **Detector de microcortes** (ambos modos): en el router en modo ASUS, en la computadora en modo universal. Dice dónde fue cada corte y avisa de los de 30 s o más y si hay 3 en una hora.
  *Micro-outage detector with location of each drop and alerts.*
- **Mapa de cobertura WiFi** por cuarto (pestaña nueva), con el nodo AiMesh en modo ASUS.
  *Wi-Fi coverage map by room.*
- **Modo ASUS:** salud del router (temperaturas, carga, memoria), aviso de **firmware nuevo** y tarjeta de **AiProtection** con aviso de ataques y equipos infectados.
  *ASUS mode: router health, new-firmware alerts and AiProtection threats.*
- Si Cloudflare limita las pruebas de velocidad (demasiadas seguidas), el panel lo dice claro.

## 1.2.1 — 2026-11-29
- **El programa de Mac ahora es universal:** un solo `SPIDERNET-1.2.1-macos.zip` para Mac con **Apple Silicon e Intel** (probado en ambos en GitHub Actions).
  *The Mac app is now universal (Apple Silicon + Intel).*
- Enlace discreto «💚 apoya el proyecto (PayPal)» en los créditos del panel y botón de donación en GitHub.
  *PayPal donation link in the panel credits and a Sponsor button on GitHub.*

## 1.2.0 — 2026-11-29
- **Programa listo para usar, sin Python:** `SPIDERNET-1.2.0-windows.exe` y `SPIDERNET-1.2.0-macos.zip` (Apple Silicon). Los arma y prueba GitHub Actions en Windows y macOS reales.
  *Ready-to-run program, no Python needed (.exe for Windows, .app for macOS), built and smoke-tested by GitHub Actions.*
- **Detección de CGNAT** en el diagnóstico: si tu proveedor comparte tu IP, un consejo explica qué implica y cómo pedir una IP pública (modo universal) o una nota (modo ASUS).
  *CGNAT detection in the diagnosis, with advice on asking for a public IP.*
- **Aviso de versión nueva:** al abrir el panel pregunta a GitHub por el último release y muestra un enlace de descarga (se puede apagar).
  *New-version notice in the panel (can be turned off).*

## 1.1.0 — 2026-11-29
- **Español / English:** botón ES|EN en el encabezado. Cambia toda la interfaz, los consejos, las recomendaciones y los avisos de Telegram.
  *Spanish / English switch in the header: the whole UI, advice, recommendations and Telegram alerts.*
- **Ping múltiple (pestaña nueva):** ping automático a varios hosts e IPs cada N segundos (con nombre opcional y ping por puerto TCP),
  tabla con enviados, éxitos, fallos, pérdida, promedio/mín/máx y gráfica de los últimos 30; exporta a **TXT, CSV y Excel (.xlsx)** o copia la tabla.
  *Multi-ping tab with export to TXT, CSV and Excel, or copy to clipboard.*
- Versión visible en el encabezado y en el arranque.

## 1.0.0 — 2026-11-29
Primera versión pública / first public release.

- **Modo universal para cualquier router o módem** (Telmex, Totalplay, Izzi, Megacable, TP-Link, Deco, Huawei, ZTE…), sin entrar al router:
  detección de la marca, equipos conectados (con aviso de equipos nuevos), escaneo de redes WiFi vecinas y canal recomendado,
  consejos priorizados con los pasos para tu marca, y vigilancia 24/7 desde la computadora.
- Modo ASUS completo (por SSH):
- Panel web estilo terminal (127.0.0.1) con asistente de configuración en 5 pasos.
- macOS y Windows 10/11 (Python 3.9+, sin dependencias).
- Diagnóstico: velocidad y bufferbloat (networkQuality en macOS, Cloudflare en Windows), latencia TCP, DNS por UDP.
- Velocidad real desde el router (Ookla integrado en el firmware ASUS).
- Equipos de toda la malla AiMesh con nodo, banda y señal.
- Recomendaciones con respaldo, verificación y deshacer; vigilante en el router para cambios de WAN.
- Escáner de canales 2.4 GHz que ignora tus propias redes.
- Vigilancia 24/7 (launchd / Programador de tareas) con avisos por Telegram o notificaciones del sistema, medición nocturna y reporte semanal.
