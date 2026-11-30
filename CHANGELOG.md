# Changelog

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
