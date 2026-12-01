// SPIDERNET · español ⇄ English
// La interfaz se escribe en español; este traductor cambia al inglés todo lo que aparece en pantalla
// (también lo que se genera al vuelo) usando la tabla de abajo:
//   · textos cortos o de una palabra: solo si el texto completo coincide
//   · frases y plantillas ({n}, {x}…): también dentro de textos más largos
// Los consejos, recomendaciones y avisos que genera Python ya llegan traducidos desde el servidor.
// Compartido por SPIDERNET público y la versión personal.
const I18N = [
  ...(typeof I18N_EXTRA !== "undefined" ? I18N_EXTRA : []),        // textos propios de cada instalación
  // ── marco, menú y encabezado
  ["ESTADO:", "STATUS:"], ["ROUTER:", "ROUTER:"], ["PLAN:", "PLAN:"], ["// MÓDULOS", "// MODULES"],
  ["ayuda", "help"], ["COMO_EMPEZAR", "GETTING_STARTED"], ["EN_PALABRAS_SIMPLES", "IN_PLAIN_WORDS"], ["Ayuda", "Help"],
  ["cómo empezar, qué significa cada resultado y preguntas frecuentes · no necesitas saber de redes", "how to get started, what each result means and FAQ · no networking knowledge needed"],
  ["inicio", "home"], ["router_y_equipos", "router_and_devices"], ["red_y_equipos", "network_and_devices"], ["optimizar", "optimize"],
  ["monitor_en_vivo", "live_monitor"], ["ping_multiple", "multi_ping"], ["historial", "history"], ["configuracion", "settings"],
  ["salir", "exit"], ["CONECTADO", "CONNECTED"], ["SIN CONFIGURAR", "NOT SET UP"], ["modo simulado", "simulated mode"], ["modo real", "real mode"],
  ["universal", "universal"], ["asus completo", "full asus"], ["// REGISTRO_DE_ACTIVIDAD", "// ACTIVITY_LOG"],
  ["H O M E N E T - O P S · c u a l q u i e r r o u t e r · A S U S A i M e s h", "H O M E N E T - O P S · a n y r o u t e r · A S U S A i M e s h"],
  ["N E T - O P S · A S U S A i M e s h", "N E T - O P S · A S U S A i M e s h"],
  ["> cargando módulos de diagnóstico ... [OK]", "> loading diagnostic modules ... [OK]"],
  ["> abriendo canal local seguro ... [OK]", "> opening secure local channel ... [OK]"],
  ["> leyendo configuración ...", "> reading settings ..."],
  ["llave SSH configurada [OK]", "SSH key set up [OK]"], ["modo universal [OK]", "universal mode [OK]"], ["sin configurar [!]", "not set up [!]"],
  ["modo SIMULADO", "SIMULATED mode"], ["· modo SIMULADO ·", "· SIMULATED mode ·"], ["· modo REAL ·", "· REAL mode ·"], ["no está conectado.", "is not connected."], ["modo REAL", "REAL mode"], ["sistema listo_", "system ready_"],
  ["sesión iniciada · router {ip} · modo simulado", "session started · router {ip} · simulated mode"],
  ["sesión iniciada · router {ip} · modo real", "session started · router {ip} · real mode"],

  // prompts decorativos
  ["usuario@spidernet", "user@spidernet"], ["$ ./estado_internet.sh", "$ ./internet_status.sh"], ["$ ./optimizar.sh --preguntar-cada-cambio", "$ ./optimize.sh --ask-every-change"],
  ["$ ping --hosts lista.txt --cada 5s", "$ ping --hosts list.txt --every 5s"], ["$ cat historial.log", "$ cat history.log"], ["$ ./configurar.sh", "$ ./setup.sh"],

  // ── inicio
  ["Estado de tu internet", "Your internet status"],
  ["medido desde esta computadora · diagnostica antes y después de optimizar para comparar", "measured from this computer · run a diagnosis before and after optimizing to compare"],
  ["medido desde este Mac · diagnostica antes y después de optimizar para comparar", "measured from this Mac · run a diagnosis before and after optimizing to compare"],
  ["DIAGNOSTICO_COMPLETO", "FULL_DIAGNOSIS"], ["velocidad · latencia bajo carga · wifi · dns — tarda ≈45 s", "speed · latency under load · wifi · dns — takes ≈45 s"],
  ["ejecutar diagnóstico", "run diagnosis"], ["SALUD_DE_LA_RED", "NETWORK_HEALTH"],
  ["lo que revisa la vigilancia automática (actívala en configuración)", "what the automatic watchdog checks (turn it on in settings)"],
  ["revisar ahora", "check now"], ["VELOCIDAD_REAL // DESDE_EL_ROUTER", "REAL_SPEED // FROM_THE_ROUTER"],
  ["VELOCIDAD // DESDE_ESTA_COMPUTADORA", "SPEED // FROM_THIS_COMPUTER"],
  ["speedtest de Ookla corriendo en el propio router: mide tu internet sin el WiFi de por medio · ≈30 s · automática cada noche 3:00 am",
   "Ookla speedtest running on the router itself: measures your internet without Wi-Fi in the way · ≈30 s · automatic every night at 3:00 am"],
  ["prueba de velocidad desde esta computadora (por cable es más exacta) · ≈30 s · automática cada noche 3:00 am con la vigilancia activa",
   "speed test from this computer (more accurate over cable) · ≈30 s · automatic every night at 3:00 am with the watchdog on"],
  ["medir velocidad real", "measure real speed"], ["medir velocidad", "measure speed"], ["BENCHMARK_DNS", "DNS_BENCHMARK"],
  ["sin mediciones todavía — ejecuta un diagnóstico", "no measurements yet — run a diagnosis"],
  ["sin mediciones todavía — pulsa MEDIR VELOCIDAD REAL", "no measurements yet — press MEASURE REAL SPEED"],
  ["sin mediciones todavía — pulsa MEDIR VELOCIDAD", "no measurements yet — press MEASURE SPEED"],
  ["BAJADA", "DOWNLOAD"], ["SUBIDA", "UPLOAD"], ["LATENCIA_CARGA", "LOADED_LATENCY"], ["PING_INTERNET", "INTERNET_PING"],
  ["WIFI_DE_ESTE_EQUIPO", "THIS_DEVICE_WIFI"], ["WIFI_MAC", "MAC_WIFI"], ["cable", "cable"], ["señal", "signal"], ["vs 1ª medición", "vs 1st measurement"],
  ["% del plan", "% of plan"], ["({p}% del plan)", "({p}% of plan)"], ["jitter {a} ms · pérdida {b}%", "jitter {a} ms · loss {b}%"],
  ["automático 20/40/80/160", "automatic 20/40/80/160"], ["latencia bajo carga +{n} ms", "latency under load +{n} ms"], ["del plan", "of plan"], ["nocturna", "nightly"], ["manual", "manual"],
  ["servidor", "server"], ["respuesta", "response"], ["fallos", "failures"], ["más rápido", "fastest"], ["sin respuesta", "no response"],
  ["fecha", "date"], ["tipo", "type"], ["bajada", "download"], ["subida", "upload"], ["ping", "ping"],
  ["ejecutando diagnóstico (~45 s) · evita usar mucho internet mientras tanto", "running diagnosis (~45 s) · avoid heavy internet use meanwhile"],
  ["diagnóstico completo: ↓{a} ↑{b} Mbps · latencia bajo carga +{c} ms", "diagnosis done: ↓{a} ↑{b} Mbps · latency under load +{c} ms"],
  ["prueba de velocidad desde esta computadora (~30 s)…", "speed test from this computer (~30 s)…"],
  ["speedtest desde el router (~30 s)…", "speedtest from the router (~30 s)…"],
  ["velocidad real: ↓{a} ↑{b} Mbps · ping {c} ms", "real speed: ↓{a} ↑{b} Mbps · ping {c} ms"],
  ["latencia bajo carga", "latency under load"], ["pérdida", "loss"],
  ["sin revisiones todavía", "no checks yet"], ["[OK] todo en orden", "[OK] all good"], ["revisión de salud completa", "health check done"],
  ["internet ok", "internet ok"], ["internet falla", "internet down"], ["router ok", "router ok"], ["router falla", "router down"],
  ["vigilados {x}", "watched {x}"], ["nodos {x}", "nodes {x}"], ["ip fija {x}", "fixed ip {x}"], ["{n} equipos", "{n} devices"], ["enlace {x}", "backhaul {x}"],
  ["Elige tu tipo de router en", "Choose your router type in"], ["configuración", "settings"],
  ["(paso 0). El diagnóstico de esta computadora ya funciona.", "(step 0). This computer's diagnosis already works."],
  ["Falta conectar el router. El diagnóstico de esta computadora ya funciona; para optimizar el router sigue los 5 pasos de",
   "The router is not connected yet. This computer's diagnosis already works; to optimize the router follow the 5 steps in"],
  ["Falta conectar el router. El diagnóstico ya funciona; para optimizar ve a", "The router is not connected yet. The diagnosis already works; to optimize go to"],

  // ── créditos
  ["· optimizador y vigía para redes de casa (cualquier router · modo completo para ASUS AiMesh) · creado por", "· optimizer & watchdog for home networks (any router · full mode for ASUS AiMesh) · created by"],
  ["· optimizador y vigía de la red de casa · diseñado y desarrollado por", "· home network optimizer & watchdog · designed and developed by"],
  ["© 2026 Francisco Guida (Guidatronics). Software libre bajo licencia MIT: puedes usarlo, modificarlo y compartirlo manteniendo este aviso de autoría (ver LICENSE). Se entrega \"tal cual\", sin garantía.",
   "© 2026 Francisco Guida (Guidatronics). Free software under the MIT license: you may use, modify and share it keeping this copyright notice (see LICENSE). Provided \"as is\", without warranty."],
  ["Usa: Python y su biblioteca estándar (PSF License) · ssh/ssh-keygen y curl del sistema · networkQuality (macOS) · speedtest de Ookla incluido en el firmware ASUS · API de Telegram (opcional).",
   "Uses: Python and its standard library (PSF License) · the system's ssh/ssh-keygen and curl · networkQuality (macOS) · Ookla speedtest built into ASUS firmware · Telegram API (optional)."],
  ["Componentes de terceros: Python y su biblioteca estándar (PSF License) · herramientas de macOS: networkQuality, ping, dig (Apple) · speedtest del router: Ookla (incluido en el firmware ASUS).",
   "Third-party components: Python and its standard library (PSF License) · macOS tools: networkQuality, ping, dig (Apple) · router speedtest: Ookla (built into ASUS firmware)."],
  ["ASUS, ROG, AiMesh y ZenWiFi son marcas de ASUSTeK Computer Inc. Este proyecto es independiente: no está afiliado ni respaldado por ASUS.",
   "ASUS, ROG, AiMesh and ZenWiFi are trademarks of ASUSTeK Computer Inc. This project is independent: not affiliated with or endorsed by ASUS."],

  ["💚 apoya el proyecto (PayPal)", "💚 support the project (PayPal)"],

  // ── router y equipos
  ["Router y equipos", "Router and devices"], ["Red y equipos", "Network and devices"],
  ["configuración de tu router ASUS y los equipos de toda la malla AiMesh", "your ASUS router settings and the devices on the whole AiMesh mesh"],
  ["tu router, los equipos conectados a tu red y las redes WiFi de tus vecinos — sin entrar al router", "your router, the devices on your network and your neighbours' Wi-Fi — without logging into the router"],
  ["TU_ROUTER", "YOUR_ROUTER"], ["sin detectar", "not detected"], ["EQUIPOS_EN_TU_RED", "DEVICES_ON_YOUR_NETWORK"],
  ["// 👁 = vigilar 24/7 (avisa si se desconecta: cámaras, enchufes, consola) · ✎ = ponerle nombre · nuevo = visto por primera vez en las últimas 24 h",
   "// 👁 = watch 24/7 (alerts if it disconnects: cameras, plugs, console) · ✎ = give it a name · new = first seen in the last 24 h"],
  ["buscar equipos", "find devices"], ["pulsa BUSCAR EQUIPOS (≈8 s)", "press FIND DEVICES (≈8 s)"], ["REDES_WIFI_VECINAS", "NEIGHBOUR_WIFI"],
  ["// busca el canal con menos interferencia, escaneando desde esta computadora (no corta nada · ≈15 s)", "// finds the least crowded channel by scanning from this computer (cuts nothing · ≈15 s)"],
  ["escanear redes", "scan networks"], ["CONFIG_ACTUAL", "CURRENT_SETTINGS"], ["actualizar", "refresh"],
  ["pulsa ACTUALIZAR para leer el router", "press REFRESH to read the router"], ["EQUIPOS_DE_LA_RED", "NETWORK_DEVICES"], ["EQUIPOS_ROUTER_PRINCIPAL", "MAIN_ROUTER_DEVICES"],
  ["// todos los nodos · ordenados de peor a mejor señal · 🔕 = no avisar si este equipo se desconecta (útil si lo apagas a propósito)",
   "// all nodes · sorted from worst to best signal · 🔕 = don't alert if this device disconnects (useful if you turn it off on purpose)"],
  ["leyendo el router…", "reading the router…"], ["leyendo nvram del router…", "reading router nvram…"], ["conectando al router por SSH…", "connecting to the router over SSH…"],
  ["> modelo", "> model"], ["firmware", "firmware"], ["malla:", "mesh:"], ["banda", "band"], ["ancho", "width"], ["canal", "channel"], ["seguridad", "security"],
  ["ancho de canal", "channel width"], ["(enlace entre nodos)", "(backhaul between nodes)"], ["sí", "yes"], ["no", "no"],
  ["qos activo", "qos on"], ["qos apagado", "qos off"], ["wps activo", "wps on"], ["wps apagado", "wps off"],
  ["reinicio semanal sí", "weekly reboot yes"], ["reinicio semanal no", "weekly reboot no"], ["dns:", "dns:"],
  ["del proveedor (automático)", "ISP's (automatic)"], ["automático", "automatic"], ["auto 20/40", "auto 20/40"],
  ["sin equipos", "no devices"], ["equipo", "device"], ["nodo", "node"], ["enlace de nodo", "node backhaul"], ["nodo aimesh", "aimesh node"], ["enlace mesh", "mesh link"],
  ["router leído: {m} · {n} equipos/enlaces", "router read: {m} · {n} devices/links"],
  ["no avisar si se desconecta", "don't alert if it disconnects"],
  ["no avisaré si ese equipo se desconecta", "I won't alert if that device disconnects"], ["volveré a avisar por ese equipo", "I'll alert about that device again"],
  ["MAC privada", "private MAC"],

  // universal: router, equipos, redes
  ["marca no reconocida", "brand not recognized"], ["módem de tu proveedor de internet", "your internet provider's modem"],
  ["sistema que se configura desde una app", "system managed from an app"], ["router", "router"],
  ["→ te recomendamos el modo ASUS completo", "→ we recommend the full ASUS mode"], ["→ te recomendamos el modo universal", "→ we recommend the universal mode"],
  ["→ si no es ASUS, usa el modo universal", "→ if it isn't ASUS, use the universal mode"], ["> en", "> at"], ["encontré:", "found:"], ["en", "at"],
  ["detectando tu router…", "detecting your router…"],
  ["// para cambiar algo, entra con el usuario y contraseña de la etiqueta del equipo (o los que tú pusiste). SPIDERNET no los necesita.",
   "// to change something, log in with the username and password on the device's label (or the ones you set). SPIDERNET doesn't need them."],
  [" En módems de proveedor algunos menús pueden estar bloqueados: si no encuentras una opción, llama a tu proveedor.", " On ISP modems some menus may be locked: if you can't find an option, call your provider."],
  ["buscando equipos en tu red (≈8 s)…", "looking for devices on your network (≈8 s)…"], ["buscando equipos…", "looking for devices…"],
  ["{n} equipos encontrados · {m} nuevos", "{n} devices found · {m} new"], ["{n} equipos encontrados", "{n} devices found"],
  ["no encontré equipos (¿esta computadora está conectada a tu red?)", "no devices found (is this computer connected to your network?)"],
  ["{n} equipos conectados ahora · los celulares en reposo a veces no aparecen", "{n} devices online now · phones on standby sometimes don't show"],
  ["visto desde", "first seen"], ["esta computadora", "this computer"], ["vía repetidor", "via extender"],
  ["la misma MAC aparece en varias IPs: está detrás de un repetidor o puente", "the same MAC shows on several IPs: it's behind an extender or bridge"],
  ["nuevo", "new"], ["desconectado", "disconnected"], ["celular/computadora (MAC privada)", "phone/computer (private MAC)"], ["sin nombre", "no name"],
  ["ponerle nombre", "give it a name"], ["dejar de vigilar", "stop watching"], ["vigilar 24/7: avisar si se desconecta", "watch 24/7: alert if it disconnects"],
  ["vigilaré {x}: aviso si se desconecta", "watching {x}: I'll alert if it disconnects"], ["dejé de vigilar {x}", "stopped watching {x}"],
  ["Nombre para {x}:", "Name for {x}:"], ["nombre guardado", "name saved"],
  ["// vigilando {n} equipos", "// watching {n} devices"], ["// vigilando {n} equipo", "// watching {n} device"], ["// todavía no marcas ningún equipo", "// no devices marked yet"],
  ["escaneando redes WiFi vecinas…", "scanning neighbour Wi-Fi…"], ["no se vieron redes", "no networks seen"],
  ["> {n} redes vecinas · 2.4 GHz:", "> {n} neighbour networks · 2.4 GHz:"], ["· 5 GHz:", "· 5 GHz:"], ["· 6 GHz:", "· 6 GHz:"],
  ["· tú estás en el canal", "· you are on channel"], ["{n} sin contraseña", "{n} without password"],
  ["2.4 GHz · interferencia por canal", "2.4 GHz · interference per channel"], ["5 GHz · interferencia por grupo", "5 GHz · interference per group"],
  ["← mejor", "← best"], ["← recomendado", "← recommended"],
  ["// macOS oculta los nombres de las redes vecinas: el conteo puede incluir tus propias redes (otra banda o nodos).", "// macOS hides neighbour network names: the count may include your own networks (other band or nodes)."],
  ["// los consejos (pestaña optimizar) ya toman en cuenta este escaneo.", "// the advice (optimize tab) already uses this scan."],
  ["escaneo listo: mejor canal 2.4 GHz → {a} · 5 GHz → {b}", "scan done: best 2.4 GHz channel → {a} · 5 GHz → {b}"],

  // ── optimizar
  ["Optimizar", "Optimize"],
  ["marca lo que quieras aplicar · respaldo automático antes de cada cambio · todo se puede deshacer", "tick what you want to apply · automatic backup before every change · everything can be undone"],
  ["consejos para tu red ordenados por importancia, con los pasos para tu marca de router · SPIDERNET no cambia nada por ti en este modo",
   "advice for your network sorted by importance, with the steps for your router brand · SPIDERNET changes nothing for you in this mode"],
  ["CONSEJOS", "ADVICE"],
  ["// revisa el último diagnóstico, tus equipos y las redes vecinas (≈25 s) · para mejores consejos ejecuta antes un diagnóstico en inicio",
   "// checks the last diagnosis, your devices and neighbour networks (≈25 s) · for better advice run a diagnosis on home first"],
  ["analizar mi red", "analyze my network"], ["pulsa ANALIZAR MI RED", "press ANALYZE MY NETWORK"], ["analizando tu red…", "analyzing your network…"],
  ["escaneando redes vecinas (≈15 s)…", "scanning neighbour networks (≈15 s)…"],
  ["Ejecuta primero un diagnóstico (inicio) para recibir consejos de velocidad, latencia, WiFi y DNS.", "Run a diagnosis first (home) to get advice on speed, latency, Wi-Fi and DNS."],
  ["Escanea las redes vecinas (red_y_equipos) para recibir el consejo de canal.", "Scan neighbour networks (network_and_devices) to get the channel advice."],
  ["importante", "important"], ["recomendado", "recommended"], ["opcional", "optional"],
  ["todos", "all"], ["wifi", "wifi"], ["latencia", "latency"], ["proveedor", "provider"], ["equipos", "devices"], ["estabilidad", "stability"],
  ["sin consejos en esta categoría [OK]", "no advice in this category [OK]"], ["{n} consejos · {m} importantes", "{n} tips · {m} important"],
  ["ESCANER_CANALES_2.4GHZ", "2.4GHZ_CHANNEL_SCANNER"],
  ["opcional: busca el canal con menos interferencia de tus vecinos (corta el wifi 2.4 GHz ~5 s)", "optional: finds the channel with the least interference from your neighbours (cuts 2.4 GHz wifi ~5 s)"],
  ["escanear canales", "scan channels"], ["RECOMENDACIONES", "RECOMMENDATIONS"], ["analizar router", "analyze router"],
  ["aplicar seleccionadas", "apply selected"], ["aplicar seleccionadas ({n})", "apply selected ({n})"], ["pulsa ANALIZAR ROUTER", "press ANALYZE ROUTER"], ["AVISOS", "NOTES"],
  ["El escaneo puede cortar el WiFi de 2.4 GHz unos segundos. ¿Continuar?", "The scan may cut 2.4 GHz Wi-Fi for a few seconds. Continue?"],
  ["escaneando redes vecinas en 2.4 GHz…", "scanning neighbour networks on 2.4 GHz…"],
  ["{n} redes vecinas · canal actual", "{n} neighbour networks · current channel"],
  ["escaneo listo: canal recomendado {n}. Pulsa ANALIZAR ROUTER.", "scan done: recommended channel {n}. Press ANALYZE ROUTER."],
  ["analizando configuración del router…", "analyzing router settings…"],
  ["Ejecuta primero un diagnóstico (inicio) para evaluar también QoS y DNS.", "Run a diagnosis first (home) to also evaluate QoS and DNS."],
  ["riesgo bajo", "low risk"], ["riesgo medio", "medium risk"],
  ["reinicia router ~3 min", "reboots router ~3 min"], ["corta internet segundos · protegido", "cuts internet for seconds · protected"],
  ["reinicia wifi ~1 min", "restarts wifi ~1 min"], ["sin cortes", "no interruption"], ["vacío", "empty"],
  ["sin cambios pendientes: tu router ya está optimizado en todo lo que revisa este panel [OK]", "no pending changes: your router is already optimized in everything this panel checks [OK]"],
  ["{n} recomendaciones · {m} avisos", "{n} recommendations · {m} notes"],
  ["CONFIRMAR_OPERACION", "CONFIRM_OPERATION"], ["¿Aplicar estos cambios al router?", "Apply these changes to the router?"],
  ["// se guarda un respaldo completo antes.", "// a full backup is saved first."], ["Algunos cambios necesitan", "Some changes need"],
  ["reiniciar el router", "rebooting the router"], ["(≈3 min sin internet).", "(≈3 min without internet)."], ["El wifi se cortará ≈1 minuto.", "Wi-Fi will drop for ≈1 minute."],
  ["No habrá cortes.", "There will be no interruption."],
  ["Los cambios de internet llevan vigilante: si no hay internet en ~2 min, se revierten solos.", "Internet changes are guarded: if there's no internet within ~2 min, they roll back by themselves."],
  ["Se puede deshacer en historial.", "It can be undone in history."], ["cancelar", "cancel"], ["sí, aplicar", "yes, apply"],
  ["aplicando {n} cambios (con respaldo previo)…", "applying {n} changes (with prior backup)…"], ["el router no aceptó: {x}", "the router rejected: {x}"],
  ["[OK] {n} cambios guardados y verificados en el router.", "[OK] {n} changes saved and verified on the router."],
  ["algunos cambios fallaron", "some changes failed"], ["{n} cambios verificados", "{n} changes verified"],
  ["// los cambios de internet ya se están aplicando con el vigilante del router: si no hay internet en ~2 min, se revierten solos.",
   "// internet changes are being applied with the router watchdog: if there's no internet within ~2 min, they roll back by themselves."],
  ["CAMBIOS_GUARDADOS", "CHANGES_SAVED"], ["Listo: ya están activos.", "Done: they're active now."], ["cerrar", "close"],
  ["Para activarlos hay que", "To activate them you need to"], ["(≈3 min sin internet)", "(≈3 min without internet)"], ["reiniciar el wifi (≈1 min)", "restart Wi-Fi (≈1 min)"],
  [". ¿Hacerlo ahora?", ". Do it now?"], ["más tarde", "later"], ["reiniciar router", "reboot router"], ["reiniciar wifi", "restart wifi"],
  ["cambios aplicados — cuando vuelva la conexión ejecuta un diagnóstico para comparar", "changes applied — when the connection is back run a diagnosis to compare"],

  // ── monitor
  ["Monitor en vivo", "Live monitor"], ["latencia al router y a internet cada 5 s · detecta cortes y lentitud a ciertas horas", "latency to the router and the internet every 5 s · spots drops and slowness at certain hours"],
  ["LATENCIA_MS", "LATENCY_MS"], ["detenido", "stopped"], ["midiendo", "measuring"], ["internet", "internet"], ["iniciar", "start"], ["detener", "stop"],
  ["INTERNET_AHORA", "INTERNET_NOW"], ["PROMEDIO", "AVERAGE"], ["PEOR", "WORST"], ["CON_PÉRDIDA", "WITH_LOSS"],
  ["monitor detenido", "monitor stopped"], ["monitor iniciado (cada 5 s)", "monitor started (every 5 s)"],
  ["pérdida de paquetes detectada a las {t}", "packet loss detected at {t}"], ["$ esperando datos — pulsa [INICIAR]", "$ waiting for data — press [START]"],

  // ── ping múltiple
  ["Ping múltiple", "Multi-ping"],
  ["ping automático a varios hosts e IPs cada cierto tiempo · éxitos, fallos y tiempo promedio · exporta a TXT, CSV o Excel", "automatic ping to several hosts and IPs at an interval · successes, failures and average time · export to TXT, CSV or Excel"],
  ["HOSTS", "HOSTS"], ["hosts o ips (uno por renglón)", "hosts or ips (one per line)"], ["// formatos:", "// formats:"],
  ["Nombre = 192.168.1.20", "Name = 192.168.1.20"], ["(con nombre) ·", "(with a name) ·"], ["(por puerto TCP, para equipos que no responden ping)", "(via TCP port, for devices that don't answer ping)"],
  ["intervalo (segundos)", "interval (seconds)"], ["tiempo de espera (ms)", "timeout (ms)"], ["guardar lista", "save list"], ["reiniciar contadores", "reset counters"],
  ["RESULTADOS", "RESULTS"], ["copiar", "copy"], ["escribe tus hosts y pulsa INICIAR", "type your hosts and press START"],
  ["host", "host"], ["estado", "status"], ["enviados", "sent"], ["éxitos", "succeeded"], ["promedio", "average"], ["mín", "min"], ["máx", "max"], ["último", "last"],
  ["últimos 30", "last 30"], ["esperando", "waiting"], ["falla", "failing"], ["caído", "down"], ["sin resolver", "unresolved"],
  ["{h} hosts · cada {s} s · ronda {r}", "{h} hosts · every {s} s · round {r}"], ["{n} caídos", "{n} down"], ["{n} caído", "{n} down"], ["{n} con fallas", "{n} failing"],
  ["renglones ignorados (no son host ni IP): {x}", "lines ignored (not a host or IP): {x}"], ["lista guardada: {n} hosts", "list saved: {n} hosts"],
  ["ping múltiple detenido", "multi-ping stopped"], ["ping múltiple: {n} hosts cada {s} s", "multi-ping: {n} hosts every {s} s"], ["contadores en cero", "counters reset"],
  ["descargado {f} · copia en {c}", "downloaded {f} · copy in {c}"], ["tabla copiada: pégala en Excel, Sheets o un correo", "table copied: paste it into Excel, Sheets or an email"],
  ["no pude copiar al portapapeles: usa TXT o CSV", "couldn't copy to the clipboard: use TXT or CSV"],

  // seguridad y acceso remoto
  ["SEGURIDAD // AIPROTECTION", "SECURITY // AIPROTECTION"], ["ACCESO_REMOTO // VPN", "REMOTE_ACCESS // VPN"],
  ["// amenazas que el router bloqueó (Trend Micro): sitios maliciosos, ataques a vulnerabilidades y equipos infectados · te aviso por Telegram de ataques e infectados",
   "// threats the router blocked (Trend Micro): malicious sites, vulnerability attacks and infected devices · I alert you on Telegram about attacks and infections"],
  ["cargando…", "loading…"], ["sin eventos de AiProtection (o aún no se copian del router)", "no AiProtection events (or not copied from the router yet)"],
  ["sitios maliciosos", "malicious sites"], ["ataques", "attacks"], ["equipos infectados", "infected devices"], ["7 días", "7 days"], ["30 días", "30 days"],
  ["// equipos con más bloqueos en 30 días", "// devices with the most blocks in 30 days"], ["// últimos bloqueos", "// latest blocks"],
  ["ataque", "attack"], ["sitio malicioso", "malicious site"], ["equipo infectado", "infected device"], ["destino", "destination"],
  ["// copia del router: {x}", "// copied from the router: {x}"], ["sin revisar", "not checked"], ["cgnat · ip compartida", "cgnat · shared ip"],
  ["ip pública", "public ip"], ["ip pública {x}", "public ip {x}"], ["wireguard encendido", "wireguard on"], ["wireguard apagado", "wireguard off"],
  ["nunca", "never"], ["cliente vpn", "vpn client"], ["última conexión", "last connection"],
  ["Tienes IP pública: la VPN funciona desde fuera de casa.", "You have a public IP: the VPN works from outside your home."],
  ["// ruta a internet: {r} · revisado {f}", "// path to the internet: {r} · checked {f}"],
  ["leyendo AiProtection, CGNAT y VPN del router…", "reading AiProtection, CGNAT and VPN from the router…"], ["seguridad actualizada", "security updated"],

  // versión nueva y CGNAT
  ["Hay una versión nueva de SPIDERNET: v{v} (tienes v{a}).", "A new SPIDERNET version is available: v{v} (you have v{a})."], ["descargar", "download"],
  ["versión nueva disponible: v{v}", "new version available: v{v}"],
  ["avisarme cuando haya una versión nueva de SPIDERNET", "tell me when there's a new SPIDERNET version"],
  ["(consulta GitHub al abrir el panel; nunca instala nada solo)", "(checks GitHub when the panel opens; never installs anything by itself)"],

  // monitoreo (versión personal): microcortes, salud del router, QoS automático y cobertura
  ["MICROCORTES // LINEA_DE_INTERNET", "MICRO_OUTAGES // INTERNET_LINE"],
  ["// el router hace ping a internet cada 2 s y anota cada corte (aunque dure segundos) · te aviso por Telegram de cortes de 30 s o más y si hay 3 en una hora",
   "// the router pings the internet every 2 s and logs every outage (even a few seconds long) · I alert you on Telegram about outages of 30 s or more and if there are 3 in an hour"],
  ["SALUD_DEL_ROUTER // FIRMWARE", "ROUTER_HEALTH // FIRMWARE"],
  ["// temperatura, carga y memoria del router (cada 10 min) · firmware revisado una vez al día", "// router temperature, load and memory (every 10 min) · firmware checked once a day"],
  ["leer ahora", "read now"], ["buscar firmware", "check firmware"], ["hay firmware nuevo: {v}", "new firmware available: {v}"], ["firmware al día", "firmware up to date"],
  ["firmware nuevo", "new firmware"], ["firmware: sin revisar todavía", "firmware: not checked yet"], ["· revisado {f}", "· checked {f}"],
  ["· tienes {a} · actualiza desde la app ASUS (también los nodos)", "· you have {a} · update from the ASUS app (nodes too)"],
  ["cortes", "outages"], ["el más largo", "longest"], ["duración", "duration"], ["hora", "time"], ["dónde", "where"],
  ["línea del proveedor (el módem respondía)", "provider's line (the modem answered)"], ["módem o cable módem-router", "modem or modem-router cable"],
  ["[OK] sin cortes registrados", "[OK] no outages logged"], ["sin lecturas todavía — pulsa LEER AHORA", "no readings yet — press READ NOW"],
  ["procesador", "cpu"], ["radio {x}", "radio {x}"], ["carga", "load"], ["memoria", "memory"], ["encendido", "uptime"],
  ["// temperatura del procesador, últimas 48 h:", "// cpu temperature, last 48 h:"],
  ["QOS_AUTOMATICO", "AUTO_QOS"], ["calibrar qos", "calibrate qos"], ["sin calibraciones todavía", "no calibrations yet"],
  ["// prueba varios ajustes del QoS midiendo desde el router (sin el WiFi de por medio) y te dice cuál da menos lag sin perder velocidad · ≈3 min · al final deja todo como estaba",
   "// tries several QoS settings measuring from the router (no Wi-Fi in the way) and tells you which gives the least lag without losing speed · ≈3 min · leaves everything as it was"],
  ["CALIBRAR_QOS", "CALIBRATE_QOS"],
  ["Voy a probar 5 ajustes del QoS (como está, apagado, 95 %, 90 % y 85 % de tu plan) con un speedtest desde el router en cada uno.",
   "I'll try 5 QoS settings (as it is, off, 95 %, 90 % and 85 % of your plan) with a speedtest from the router on each."],
  ["Tarda ≈3 minutos y usa ≈10 GB de tu plan (sin límite de datos en fibra).", "It takes ≈3 minutes and uses ≈10 GB of your plan (unlimited data on fiber)."],
  ["Entre pruebas el internet puede cortarse 1–2 s.", "Between tests the internet may drop for 1–2 s."],
  ["Los ajustes de prueba no se guardan: al final todo queda como estaba. Aplicar el recomendado es un paso aparte.",
   "Test settings aren't saved: at the end everything is as it was. Applying the recommended one is a separate step."],
  ["sí, calibrar", "yes, calibrate"], ["calibrando QoS (≈3 min)…", "calibrating QoS (≈3 min)…"], ["calibración lista", "calibration done"],
  ["calibración de QoS lista", "QoS calibration done"], ["preparando…", "preparing…"], ["restaurando el QoS como estaba…", "restoring QoS as it was…"],
  ["ajuste", "setting"], ["ping reposo", "idle ping"], ["ping línea llena", "loaded ping"], ["lag extra", "extra lag"],
  ["Como está ahora", "As it is now"], ["QoS apagado", "QoS off"], ["QoS al {p} % de tu plan", "QoS at {p} % of your plan"],
  ["// calibrado {f}", "// calibrated {f}"], ["aplicar recomendado", "apply recommended"], ["con respaldo · se deshace en historial", "with backup · undo in history"],
  ["¿Aplicar el ajuste de QoS recomendado? El internet se corta 1–2 s.", "Apply the recommended QoS setting? Internet drops for 1–2 s."], ["QoS aplicado: {x}", "QoS applied: {x}"],
  ["cobertura_wifi", "wifi_coverage"], ["$ ./mapa_cobertura.sh --cuarto", "$ ./coverage_map.sh --room"], ["Cobertura WiFi", "Wi-Fi coverage"],
  ["camina con la Mac por la casa: en cada cuarto escribe su nombre y pulsa MEDIR AQUÍ · ≈15 s por cuarto",
   "walk around the house with the Mac: in each room type its name and press MEASURE HERE · ≈15 s per room"],
  ["MEDIR", "MEASURE"], ["ej. recámara principal", "e.g. master bedroom"], ["medir aquí", "measure here"],
  ["// mide la señal y el ruido del WiFi, a qué nodo quedó conectada la Mac, el ping al router y una descarga corta de prueba",
   "// measures Wi-Fi signal and noise, which node the Mac joined, ping to the router and a short test download"],
  ["MAPA_DE_LA_CASA", "HOME_MAP"], ["todavía no mides ningún cuarto", "no rooms measured yet"], ["CONSEJOS_DE_COBERTURA", "COVERAGE_ADVICE"],
  ["escribe el nombre del cuarto", "type the room's name"], ["midiendo cobertura en «{c}» (≈15 s)…", "measuring coverage in “{c}” (≈15 s)…"],
  ["{c}: {s} dBm por {n} · {d} Mbps", "{c}: {s} dBm via {n} · {d} Mbps"], ["¿Borrar la medición de {c}?", "Delete the measurement for {c}?"],
  ["cuarto", "room"], ["calidad", "quality"], ["descarga", "download"], ["medido", "measured"],
  ["excelente", "excellent"], ["buena", "good"], ["regular", "fair"], ["mala", "poor"], ["Router principal", "Main router"],

  ["wifi +{w} · línea +{l} ms", "wifi +{w} · line +{l} ms"],

  // pública 1.3: microcortes, salud del router, AiProtection y cobertura
  ["// cortes de internet de unos segundos que los speedtests no ven · se activa con la revisión automática (configuración) · aviso de cortes de 30 s o más y si hay 3 en una hora",
   "// internet outages of a few seconds that speedtests miss · turns on with the automatic check (settings) · alerts for outages of 30 s or more and 3 in an hour"],
  ["detector activo", "detector on"], ["detector apagado", "detector off"],
  ["actívalo con la revisión automática (configuración, paso 5)", "turn it on with the automatic check (settings, step 5)"],
  ["// amenazas que el router bloqueó (Trend Micro): sitios maliciosos, ataques a vulnerabilidades y equipos infectados · aviso de ataques e infectados",
   "// threats the router blocked (Trend Micro): malicious sites, vulnerability attacks and infected devices · alerts for attacks and infections"],
  ["sin eventos de AiProtection (actívalo en la app ASUS: Seguridad → AiProtection)", "no AiProtection events (turn it on in the ASUS app: Security → AiProtection)"],
  ["camina con tu laptop por la casa: en cada cuarto escribe su nombre y pulsa MEDIR AQUÍ · ≈15 s por cuarto",
   "walk around the house with your laptop: in each room type its name and press MEASURE HERE · ≈15 s per room"],
  ["// mide la señal y el ruido del WiFi, el ping a tu router y una descarga corta de prueba · en modo ASUS también a qué nodo quedó conectada",
   "// measures Wi-Fi signal and noise, ping to your router and a short test download · in ASUS mode also which node it joined"],
  ["{c}: {s} dBm · {d} Mbps", "{c}: {s} dBm · {d} Mbps"],
  ["Cloudflare limitó las pruebas de velocidad por ahora (demasiadas seguidas): vuelve a intentar en unos minutos",
   "Cloudflare is limiting speed tests for now (too many in a row): try again in a few minutes"],

  // ── historial
  ["Historial", "History"], ["diagnósticos y cambios aplicados al router", "diagnoses and changes applied to the router"],
  ["DIAGNOSTICOS", "DIAGNOSES"], ["CAMBIOS_APLICADOS", "APPLIED_CHANGES"], ["sin diagnósticos", "no diagnoses"], ["latencia carga", "loaded latency"],
  ["todavía no se ha aplicado ningún cambio", "no changes applied yet"], ["cambios", "changes"], ["deshacer", "undo"],
  ["REVERTIR_CAMBIOS", "REVERT_CHANGES"], ["Se restaurarán los valores que tenía el router antes de aplicar estos cambios.", "The router's values from before these changes will be restored."],
  ["sí, deshacer", "yes, undo"], ["valores anteriores restaurados", "previous values restored"], ["VALORES_RESTAURADOS", "VALUES_RESTORED"],
  ["Para activarlos hay que reiniciar. ¿Hacerlo ahora?", "A restart is needed to activate them. Do it now?"], ["reiniciar", "restart"],

  // ── configuración
  ["Configuración", "Settings"],
  ["elige tu tipo de router y sigue los pasos · SPIDERNET nunca pide ni guarda la contraseña de tu router", "choose your router type and follow the steps · SPIDERNET never asks for or stores your router password"],
  ["conexión por llave SSH · el panel nunca pide ni guarda la contraseña del router", "SSH key login · the panel never asks for or stores the router password"],
  ["PASO_0 // TU_ROUTER", "STEP_0 // YOUR_ROUTER"], ["CUALQUIER ROUTER O MÓDEM", "ANY ROUTER OR MODEM"],
  ["Telmex, Totalplay, Izzi, Megacable, TP-Link, Deco, Huawei, ZTE… Diagnóstico, equipos de tu red, redes vecinas, vigilancia 24/7 y consejos paso a paso para tu marca. No entra al router: tú aplicas los cambios. Listo en 1 minuto.",
   "Telmex, Totalplay, Izzi, Comcast, TP-Link, Deco, Huawei, ZTE… Diagnosis, devices on your network, neighbour networks, 24/7 watchdog and step-by-step advice for your brand. It never logs into the router: you apply the changes. Ready in 1 minute."],
  ["ROUTER ASUS (MODO COMPLETO)", "ASUS ROUTER (FULL MODE)"],
  ["Todo lo anterior y además: SPIDERNET optimiza el router por ti (con tu aprobación, respaldo y deshacer), ve toda la malla AiMesh y mide la velocidad desde el router. Requiere activar SSH (≈3 min).",
   "All of the above plus: SPIDERNET optimizes the router for you (with your approval, backup and undo), sees the whole AiMesh mesh and measures speed from the router. Needs SSH turned on (≈3 min)."],
  ["PASO_1 // TUS_DATOS", "STEP_1 // YOUR_DETAILS"], ["PARAMETROS", "PARAMETERS"], ["ip del router (detectada)", "router ip (detected)"],
  ["usuario administrador del router", "router admin user"], ["puerto ssh", "ssh port"], ["bajada contratada (Mbps)", "plan download (Mbps)"],
  ["subida contratada (Mbps)", "plan upload (Mbps)"], ["ej. 500", "e.g. 500"], ["ej. 50", "e.g. 50"],
  ["ip_router", "router_ip"], ["usuario_router", "router_user"], ["puerto_ssh", "ssh_port"], ["bajada_contratada_mbps", "plan_download_mbps"], ["subida_contratada_mbps", "plan_upload_mbps"],
  ["// el usuario es el mismo con el que entras a la web del router (no la contraseña). El plan sale en tu recibo.", "// the user is the one you use for the router's web page (not the password). Your plan is on your bill."],
  ["// la velocidad contratada sale en tu recibo: sirve para saber si te llega lo que pagas.", "// your plan speed is on your bill: it tells you whether you get what you pay for."],
  ["guardar y crear llave", "save and create key"], ["guardar", "save"], ["guardado", "saved"],
  ["PASO_2 // CONOCE_TU_ROUTER", "STEP_2 // KNOW_YOUR_ROUTER"], ["volver a detectar", "detect again"], ["abrir router", "open router"],
  ["PASO_3 // EQUIPOS_A_VIGILAR", "STEP_3 // DEVICES_TO_WATCH"], ["En", "In"], ["pulsa", "press"], ["y marca con", "and mark with"],
  ["los que quieras vigilar (cámaras, enchufes, consola, impresora…).", "the ones you want to watch (cameras, plugs, console, printer…)."],
  ["Funciona mejor con equipos que siempre están encendidos.", "Works best with devices that are always on."],
  ["PASO_2 // ACTIVAR_SSH_EN_EL_ROUTER", "STEP_2 // ENABLE_SSH_ON_THE_ROUTER"], ["LLAVE_SSH", "SSH_KEY"],
  ["Abre", "Open"], ["e inicia sesión", "and log in"], ["e inicia sesión.", "and log in."], ["(botón “abrir router”)", "(“open router” button)"], ["Ve a", "Go to"],
  ["Administración → Sistema", "Administration → System"], ["(Administration → System)", ""], ["Habilitar SSH:", "Enable SSH:"], ["“Solo LAN”", "“LAN only”"], ["“Solo LAN”.", "“LAN only”."],
  ["(LAN only)", ""], ["Inicio de sesión con contraseña:", "Allow password login:"], ["“No”.", "“No”."], ["Claves autorizadas", "Authorized Keys"], ["(Authorized Keys)", ""],
  ["pega esta llave (ya está copiada) y pulsa", "paste this key (already copied) and press"], ["pega esta llave y pulsa", "paste this key and press"], ["Aplicar", "Apply"],
  ["copiar llave", "copy key"], ["PASO_3 // PROBAR_CONEXION", "STEP_3 // TEST_CONNECTION"], ["probar conexión", "test connection"],
  ["// conecta, detecta tu malla AiMesh y aprende cómo se enlazan tus nodos", "// connects, detects your AiMesh mesh and learns how your nodes link"],
  ["conectando…", "connecting…"], ["[OK] conectado a {m}", "[OK] connected to {m}"], ["conexión SSH verificada: {m}", "SSH connection verified: {m}"],
  ["sin nodos", "no nodes"], ["no detectado (¿nodos por cable o sin nodos?)", "not detected (wired nodes or no nodes?)"],
  ["malla: {a} · enlace entre nodos: {b} · speedtest en el router: {c}", "mesh: {a} · backhaul: {b} · router speedtest: {c}"],
  ["doble NAT: tu router recibe {ip} del módem. Si configuras DMZ en el módem hacia esa IP, escríbela abajo (paso 5) para que SPIDERNET avise si cambia.",
   "double NAT: your router gets {ip} from the modem. If you set the modem's DMZ to that IP, type it below (step 5) so SPIDERNET alerts you if it changes."],
  ["PASO_4 // AVISOS", "STEP_4 // ALERTS"], ["notificaciones en esta computadora", "notifications on this computer"], ["Telegram (opcional)", "Telegram (optional)"],
  ["— avisos en tu celular aunque no estés en casa", "— alerts on your phone even when you're away"], ["En Telegram abre", "In Telegram open"], [", envía", ", send"],
  ["y ponle un nombre. Te dará un", "and give it a name. It will give you a"], ["Pega el token aquí abajo y pulsa", "Paste the token below and press"],
  ["guardar token", "save token"], ["Abre tu bot nuevo, mándale", "Open your new bot, send it"], ["hola", "hello"], ["y pulsa", "and press"], ["vincular", "link"],
  ["aviso de prueba", "test alert"], ["[OK] vinculado", "[OK] linked"], ["token guardado · falta vincular", "token saved · link pending"], ["sin configurar", "not set up"],
  ["token guardado: ahora mándale 'hola' a tu bot y pulsa VINCULAR", "token saved: now send 'hello' to your bot and press LINK"], ["aviso de prueba enviado", "test alert sent"],
  ["PASO_5 // REVISION_AUTOMATICA", "STEP_5 // AUTOMATIC_CHECK"],
  ["Cada 10 min revisa internet, nodos y equipos con IP fija; cada noche (3 am) mide la velocidad real; los lunes manda un reporte.",
   "Every 10 min it checks internet, nodes and fixed-IP devices; every night (3 am) it measures real speed; on Mondays it sends a report."],
  ["Funciona aunque el panel esté cerrado (la computadora debe estar encendida).", "Works even with the panel closed (the computer must be on)."],
  ["Cada 10 min revisa desde esta computadora tu router, internet, el DNS y los equipos marcados con 👁; cada noche (3 am) mide la velocidad; los lunes manda un reporte.",
   "Every 10 min it checks from this computer your router, internet, DNS and the devices marked with 👁; every night (3 am) it measures speed; on Mondays it sends a report."],
  ["Funciona aunque el panel esté cerrado; la computadora debe estar encendida y en tu red (si es laptop y sales de casa, la vigilancia espera a que vuelvas).",
   "Works even with the panel closed; the computer must be on and on your network (if it's a laptop and you leave home, the watchdog waits until you're back)."],
  ["activar", "turn on"], ["desactivar", "turn off"], ["inactiva", "off"], ["[OK] activa cada 10 min", "[OK] on, every 10 min"],
  ["avisarme cuando se conecte un equipo nuevo a mi red", "alert me when a new device joins my network"],
  ["(detecta intrusos; los celulares con \"dirección privada\" pueden aparecer como nuevos de vez en cuando)", "(spots intruders; phones with a \"private address\" may show up as new now and then)"],
  ["ip esperada del router (solo si usas dmz en el módem)", "expected router ip (only if you use the modem's dmz)"],
  ["// tus datos (configuración, respaldos, reportes) se guardan en", "// your data (settings, backups, reports) is stored in"],
  ["guardado · llave creada y copiada: sigue el paso 2", "saved · key created and copied: follow step 2"], ["configuración guardada", "settings saved"],
  ["llave copiada", "key copied"], ["llave copiada al portapapeles", "key copied to the clipboard"],
  ["tu router es ASUS: el modo completo te da más (puedes cambiarlo cuando quieras)", "your router is ASUS: the full mode gives you more (you can switch any time)"],
  ["tu router parece {m}: el modo ASUS solo funciona con routers ASUS", "your router looks like {m}: the ASUS mode only works with ASUS routers"],
  ["listo: guarda tu plan (paso 1) y marca los equipos a vigilar (paso 3)", "done: save your plan (step 1) and mark the devices to watch (step 3)"],
  ["sigue el paso 1", "follow step 1"], ["modo universal elegido", "universal mode chosen"], ["modo ASUS completo elegido", "full ASUS mode chosen"],
  ["idioma", "language"],

  // ── varios
  ["procesando", "processing"], ["Respuesta inválida", "Invalid response"], ["¿Cerrar el panel?", "Close the panel?"], ["$ exit", "$ exit"],
  ["sesión terminada", "session ended"], ["ábrelo de nuevo desde el ícono del escritorio", "open it again from the desktop icon"],
  ["smart connect", "smart connect"], ["wifi mac", "mac wifi"],
];

let LANG = "es";
const EXACTOS = new Map(), PATRONES = [], INVERSO = new Map();     // INVERSO: inglés → español (para regresar)
(function compilar() {
  const rxEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const [es, en] of I18N) {
    EXACTOS.set(es, en);
    if (!/\{\w+\}/.test(es) && en && !INVERSO.has(en)) INVERSO.set(en, es);
    const conVars = /\{\w+\}/.test(es);
    if (!conVars && (es.length < 14 || !/\s/.test(es))) continue;          // cortos: solo coincidencia exacta
    const nombres = [], partes = es.split(/(\{\w+\})/);
    const fuente = partes.map((p, i) => {
      const m = p.match(/^\{(\w+)\}$/);
      if (!m) return rxEsc(p);
      nombres.push(m[1]);
      return i === partes.length - 1 || (i === partes.length - 2 && partes[i + 1] === "") ? "(.+)" : "(.+?)";
    }).join("");
    PATRONES.push({rx: new RegExp("(?<![\\p{L}\\p{N}])" + fuente + "(?![\\p{L}])", "gu"), en, nombres, largo: es.length});
  }
  PATRONES.sort((a, b) => b.largo - a.largo);
})();

function tx(s) {
  if (LANG !== "en" || !s || !/[A-Za-zÁÉÍÓÚáéíóúÑñ]{2}/.test(s)) return s;
  const t = s.trim();
  if (EXACTOS.has(t)) return s.replace(t, EXACTOS.get(t));
  const tn = t.replace(/\s+/g, " ");                       // espacios duros (&nbsp;) cuentan como normales
  if (tn !== t && EXACTOS.has(tn)) return EXACTOS.get(tn);
  let r = s;
  for (const p of PATRONES) {
    p.rx.lastIndex = 0;
    if (!p.rx.test(r)) continue;
    p.rx.lastIndex = 0;
    r = r.replace(p.rx, (...m) => { let o = p.en; p.nombres.forEach((n, i) => { o = o.replace("{" + n + "}", m[i + 1]); }); return o; });
  }
  return r;
}
const T = (s, v) => v ? s.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "") : s;        // arma el texto en español; tx() lo traduce

// texto en español a partir del original guardado (si el original nació en inglés, se regresa con INVERSO)
function aEspanol(s) {
  const t = (s || "").trim();
  return t && !EXACTOS.has(t) && INVERSO.has(t) ? s.replace(t, INVERSO.get(t)) : s;
}
const ATTRS = ["data-t", "placeholder", "title", "aria-label"];
const NO_TRADUCIR = "script,style,pre,textarea,[data-no-t]";
function trNodo(n) {
  if (n.nodeType === 3) {
    const p = n.parentElement;
    if (!p || p.closest(NO_TRADUCIR)) return;
    if (n.__es === undefined || (n.nodeValue !== n.__en && n.nodeValue !== n.__es)) n.__es = n.nodeValue;
    const v = LANG === "en" ? tx(n.__es) : aEspanol(n.__es);
    n.__en = v;
    if (n.nodeValue !== v) n.nodeValue = v;
  } else if (n.nodeType === 1) {
    if (n.closest(NO_TRADUCIR)) return;
    for (const a of ATTRS) {
      if (!n.hasAttribute(a)) continue;
      const actual = n.getAttribute(a);
      if (n["__es_" + a] === undefined || (actual !== n["__en_" + a] && actual !== n["__es_" + a])) n["__es_" + a] = actual;
      const v = LANG === "en" ? tx(n["__es_" + a]) : aEspanol(n["__es_" + a]);
      n["__en_" + a] = v;
      if (actual !== v) n.setAttribute(a, v);
    }
    for (const c of n.childNodes) trNodo(c);
  }
}
new MutationObserver(lista => {
  for (const m of lista) {
    if (m.type === "childList") m.addedNodes.forEach(trNodo);
    else if (m.type === "attributes") trNodo(m.target);
  }
}).observe(document.documentElement, {childList: true, subtree: true, attributes: true, attributeFilter: ATTRS});

function aplicarIdioma(lang) {
  LANG = lang === "en" ? "en" : "es";
  document.documentElement.lang = LANG;
  try { localStorage.setItem("spidernet_lang", LANG); } catch (_) {}
  document.querySelectorAll("[data-lang]").forEach(b => b.classList.toggle("on", b.dataset.lang === LANG));
  trNodo(document.body);
  document.title = "SPIDERNET // net-ops";
}
try { LANG = localStorage.getItem("spidernet_lang") === "en" ? "en" : "es"; } catch (_) {}
