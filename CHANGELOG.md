# Changelog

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
