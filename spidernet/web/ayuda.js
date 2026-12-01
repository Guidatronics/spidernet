// Ayuda para gente sin conocimientos de redes: qué significa cada dato, qué es bueno o malo y qué hacer.
// Los textos van en los dos idiomas aquí mismo (no pasan por el traductor): todo lo que se pinta lleva data-no-t.
const L = (es, en) => LANG === "en" ? en : es;

// cada entrada: título, qué es, cómo leerlo [clase, español, inglés] y qué hacer
const AYUDA = {
  diagnostico: {t: ["Diagnóstico completo", "Full diagnosis"],
    que: ["Una revisión de 45 segundos desde esta computadora: velocidad de bajada y subida, ping, latencia bajo carga, tu señal WiFi y qué DNS responde más rápido. Al terminar verás un resumen en palabras simples y los consejos se ajustan a tu resultado.",
          "A 45-second check from this computer: download and upload speed, ping, latency under load, your Wi-Fi signal and which DNS answers fastest. When it ends you'll see a plain-words summary and the tips adapt to your result."],
    rangos: [["ok", "verde: bien", "green: good"], ["warn", "amarillo: se puede mejorar", "yellow: can be improved"], ["bad", "rojo: atiéndelo", "red: needs attention"]],
    hacer: ["No uses mucho internet mientras corre. Hazlo antes y después de cada cambio para comparar: cada recuadro muestra la diferencia «vs 1ª medición».",
            "Don't use much internet while it runs. Do it before and after each change to compare: every box shows the difference \"vs 1st measurement\"."]},
  bajada: {t: ["Bajada (descarga)", "Download"],
    que: ["Qué tan rápido llega internet a tu casa: ver videos, abrir páginas, descargar juegos. Se mide en Mbps (megabits por segundo); entre más, mejor. Compáralo con lo que pagas a tu proveedor.",
          "How fast the internet reaches your home: streaming, web pages, game downloads. Measured in Mbps (megabits per second); higher is better. Compare it with what you pay your provider for."],
    rangos: [["ok", "80 % o más de lo que pagas: excelente", "80 % or more of your plan: excellent"],
             ["warn", "50–80 %: aceptable (por WiFi es normal perder algo)", "50–80 %: acceptable (some loss over Wi-Fi is normal)"],
             ["bad", "menos de 50 %: algo está frenando tu internet", "under 50 %: something is slowing your internet down"]],
    hacer: ["Para saber si el problema es el WiFi o tu proveedor, mide una vez con la computadora conectada por cable al router. Si por cable sale bien, el problema es el WiFi (mira la pestaña cobertura_wifi). Si por cable también sale bajo varios días seguidos, reporta al proveedor con la captura.",
            "To tell whether the problem is Wi-Fi or your provider, measure once with the computer plugged into the router by cable. If it's fine by cable, the problem is Wi-Fi (see the wifi_coverage tab). If it's low by cable for several days, report it to your provider with a screenshot."],
    ref: ["Referencia: un video 4K usa unos 25 Mbps; una videollamada HD, 3–4 Mbps.", "Reference: a 4K video uses about 25 Mbps; an HD video call, 3–4 Mbps."]},
  subida: {t: ["Subida (carga)", "Upload"],
    que: ["Qué tan rápido sale información de tu casa: tu imagen en videollamadas, subir fotos a la nube, transmitir en vivo, cámaras de seguridad.",
          "How fast data leaves your home: your camera in video calls, uploading photos to the cloud, live streaming, security cameras."],
    rangos: [["ok", "80 % o más de lo contratado: excelente", "80 % or more of your plan: excellent"],
             ["warn", "50–80 %: aceptable", "50–80 %: acceptable"],
             ["bad", "menos de 50 %: revisa WiFi o proveedor", "under 50 %: check Wi-Fi or provider"]],
    hacer: ["Igual que la bajada: si por cable sale bien, el problema es el WiFi.", "Same as download: if it's fine by cable, the problem is Wi-Fi."]},
  ping: {t: ["Ping (tiempo de respuesta)", "Ping (response time)"],
    que: ["Cuánto tarda un mensaje en ir a internet y regresar, en milisegundos (ms). No es velocidad: es reacción. Importa mucho para juegos en línea y videollamadas. Entre menos, mejor.",
          "How long a message takes to reach the internet and come back, in milliseconds (ms). It isn't speed: it's reaction time. It matters a lot for online games and video calls. Lower is better."],
    rangos: [["ok", "menos de 20 ms: excelente", "under 20 ms: excellent"], ["ok", "20–50 ms: bueno", "20–50 ms: good"],
             ["warn", "50–100 ms: se nota en juegos", "50–100 ms: noticeable in games"], ["bad", "más de 100 ms: lento", "over 100 ms: slow"]],
    hacer: ["Si es alto solo por WiFi, acércate al router o usa cable. Si es alto también por cable, suele ser la ruta de tu proveedor.",
            "If it's high only over Wi-Fi, move closer to the router or use a cable. If it's high by cable too, it's usually your provider's route."]},
  latencia_carga: {t: ["Latencia bajo carga (bufferbloat)", "Latency under load (bufferbloat)"],
    que: ["Cuánto se alenta la respuesta de internet cuando alguien en casa está descargando o subiendo algo pesado. Es la razón número uno de «se traba la videollamada cuando alguien ve Netflix». Se califica como en la escuela: A, B, C o F.",
          "How much your internet's response slows down while someone at home downloads or uploads something big. It's the number-one reason for \"the video call freezes when someone watches Netflix\". It's graded like school: A, B, C or F."],
    rangos: [["ok", "A (menos de +30 ms): nadie lo nota", "A (under +30 ms): nobody notices"], ["ok", "B (+30 a +60 ms): bien", "B (+30 to +60 ms): fine"],
             ["warn", "C (+60 a +200 ms): juegos y llamadas se pueden trabar", "C (+60 to +200 ms): games and calls may stutter"], ["bad", "F (más de +200 ms): se traba seguido", "F (over +200 ms): frequent freezes"]],
    hacer: ["Debajo del resultado verás «wifi +X · línea +Y»: si la mayor parte es del WiFi, la solución es acercarte o usar cable; si es de la línea, activa QoS/Smart Queue en tu router (la pestaña optimizar te dice cómo para tu marca).",
            "Under the result you'll see \"wifi +X · line +Y\": if most of it is Wi-Fi, move closer or use a cable; if it's the line, turn on QoS/Smart Queue in your router (the optimize tab tells you how for your brand)."]},
  jitter: {t: ["Jitter (variación)", "Jitter (variation)"],
    que: ["Qué tanto cambia el ping de un momento a otro. Un ping que brinca hace que la voz se corte y los juegos den saltos aunque el promedio sea bueno.",
          "How much the ping changes from one moment to the next. A jumpy ping makes voices cut out and games stutter even when the average is good."],
    rangos: [["ok", "menos de 5 ms: estable", "under 5 ms: stable"], ["warn", "5–15 ms: se nota en llamadas", "5–15 ms: noticeable in calls"], ["bad", "más de 15 ms: inestable", "over 15 ms: unstable"]],
    hacer: ["Casi siempre es WiFi: interferencia (microondas, redes vecinas en el mismo canal) o señal débil.", "It's almost always Wi-Fi: interference (microwave, neighbor networks on the same channel) or weak signal."]},
  perdida: {t: ["Pérdida de paquetes", "Packet loss"],
    que: ["Porcentaje de mensajes que nunca llegaron. Cualquier pérdida hace que se congelen llamadas o que el juego «teletransporte» a los jugadores.",
          "Percentage of messages that never arrived. Any loss freezes calls or makes players \"teleport\" in games."],
    rangos: [["ok", "0 %: perfecto", "0 %: perfect"], ["warn", "hasta 1 %: aceptable", "up to 1 %: acceptable"], ["bad", "más de 1 %: problema", "over 1 %: a problem"]],
    hacer: ["Si hay pérdida al router de casa, es el WiFi. Si solo hay pérdida hacia internet, es la línea o el proveedor.", "If there's loss to your home router, it's Wi-Fi. If there's loss only to the internet, it's the line or the provider."]},
  senal: {t: ["Señal WiFi (dBm)", "Wi-Fi signal (dBm)"],
    que: ["Qué tan fuerte llega el WiFi a esta computadora. Se mide en números negativos: entre más cerca de cero, mejor (-50 es mucho mejor que -75).",
          "How strong the Wi-Fi reaches this computer. It's measured in negative numbers: the closer to zero, the better (-50 is much better than -75)."],
    rangos: [["ok", "-30 a -60: excelente", "-30 to -60: excellent"], ["ok", "-60 a -67: buena", "-60 to -67: good"],
             ["warn", "-67 a -74: justa (videollamadas pueden fallar)", "-67 to -74: borderline (video calls may fail)"], ["bad", "menos de -74: mala", "below -74: poor"]],
    hacer: ["Acerca el router o un repetidor/nodo mesh, sácalo de muebles cerrados y ponlo en alto. Usa la pestaña cobertura_wifi para medir cada cuarto.",
            "Move the router or an extender/mesh node closer, take it out of closed furniture and put it up high. Use the wifi_coverage tab to measure each room."]},
  banda: {t: ["Banda WiFi (2.4 / 5 / 6 GHz)", "Wi-Fi band (2.4 / 5 / 6 GHz)"],
    que: ["El «carril» por el que viaja tu WiFi. 2.4 GHz llega más lejos pero es lento y está saturado; 5 GHz es mucho más rápido pero atraviesa menos paredes; 6 GHz es el más rápido y limpio, solo en equipos nuevos y de cerca.",
          "The \"lane\" your Wi-Fi travels in. 2.4 GHz reaches farther but is slow and crowded; 5 GHz is much faster but goes through fewer walls; 6 GHz is the fastest and cleanest, only on new devices and up close."],
    rangos: [["ok", "5 o 6 GHz: ideal para computadoras, celulares y TV", "5 or 6 GHz: ideal for computers, phones and TVs"], ["warn", "2.4 GHz: normal para cámaras y enchufes; lento para una computadora", "2.4 GHz: normal for cameras and smart plugs; slow for a computer"]],
    hacer: ["Si tu computadora quedó en 2.4 GHz estando cerca del router, revisa que el router tenga activado 5 GHz.", "If your computer is on 2.4 GHz while close to the router, make sure the router has 5 GHz turned on."]},
  canal: {t: ["Canal WiFi y redes vecinas", "Wi-Fi channel and neighbor networks"],
    que: ["Tu WiFi y el de tus vecinos comparten el aire. Si están en el mismo canal se estorban, como varias personas hablando a la vez. En 2.4 GHz los únicos canales que no se enciman son 1, 6 y 11.",
          "Your Wi-Fi and your neighbors' share the air. If they're on the same channel they get in each other's way, like several people talking at once. In 2.4 GHz the only non-overlapping channels are 1, 6 and 11."],
    rangos: [["ok", "pocas redes en tu canal: bien", "few networks on your channel: good"], ["warn", "muchas redes fuertes en tu canal: cámbialo", "many strong networks on your channel: change it"]],
    hacer: ["La pestaña optimizar te dice qué canal elegir y dónde se cambia en tu router.", "The optimize tab tells you which channel to pick and where to change it on your router."]},
  dns: {t: ["DNS", "DNS"],
    que: ["La «agenda de contactos» de internet: traduce nombres como google.com a la dirección real. Un DNS lento hace que cada página tarde en empezar a cargar, aunque tu velocidad sea buena.",
          "The internet's \"contact list\": it turns names like google.com into the real address. A slow DNS makes every page slow to start loading, even when your speed is good."],
    rangos: [["ok", "menos de 30 ms: rápido", "under 30 ms: fast"], ["warn", "30–80 ms: normal", "30–80 ms: normal"], ["bad", "más de 80 ms o fallos: cámbialo", "over 80 ms or failures: change it"]],
    hacer: ["El que dice «más rápido» es el que te conviene. En optimizar te decimos cómo ponerlo en tu router (por ejemplo Cloudflare 1.1.1.1 o Google 8.8.8.8).",
            "The one marked \"fastest\" is your best choice. The optimize tab tells you how to set it on your router (for example Cloudflare 1.1.1.1 or Google 8.8.8.8)."]},
  cgnat: {t: ["CGNAT (IP compartida)", "CGNAT (shared IP)"],
    que: ["Muchos proveedores ponen a varios clientes detrás de una misma dirección de internet. Para navegar no importa, pero impide entrar a tu casa desde fuera (VPN propia, cámaras sin app en la nube, abrir puertos para servidores de juegos).",
          "Many providers put several customers behind one internet address. It doesn't matter for browsing, but it blocks reaching your home from outside (your own VPN, cameras without a cloud app, opening ports for game servers)."],
    rangos: [["ok", "sin CGNAT: tienes IP pública propia", "no CGNAT: you have your own public IP"], ["warn", "con CGNAT: normal, solo importa si quieres acceso remoto", "behind CGNAT: normal, only matters if you want remote access"]],
    hacer: ["Si necesitas acceso remoto, llama a tu proveedor y pide una «IP pública» (a veces es gratis, a veces tiene costo).", "If you need remote access, call your provider and ask for a \"public IP\" (sometimes free, sometimes paid)."]},
  microcortes: {t: ["Microcortes", "Micro-outages"],
    que: ["Cortes de internet de unos segundos que los speedtests no ven, pero que tiran videollamadas y partidas. SPIDERNET revisa cada 2 segundos si hay salida a internet y anota cada corte con su hora y duración.",
          "Internet drops lasting a few seconds that speed tests miss, but that kill video calls and matches. SPIDERNET checks every 2 seconds whether the internet is reachable and logs each drop with its time and length."],
    rangos: [["ok", "ninguno o muy pocos al mes: normal", "none or very few a month: normal"], ["warn", "varios por semana: vigílalo", "several a week: keep an eye on it"], ["bad", "varios al día o de más de 30 s: repórtalo", "several a day or over 30 s: report it"]],
    hacer: ["Si se repiten, reinicia el módem del proveedor y revisa que los cables estén firmes. Si siguen, la lista con horas es tu evidencia para el reporte.",
            "If they repeat, restart the provider's modem and check the cables are firm. If they continue, the list with times is your evidence for the report."]},
  vigilancia: {t: ["Revisión automática (vigilancia)", "Automatic check (watchdog)"],
    que: ["Una tarea que corre sola cada 10 minutos, aunque el panel esté cerrado: revisa que haya internet, que tus equipos importantes sigan conectados, mide la velocidad cada noche y te avisa en la computadora o en Telegram si algo falla.",
          "A task that runs by itself every 10 minutes, even with the panel closed: it checks there's internet, that your important devices are still online, measures speed every night and alerts you on the computer or on Telegram if something fails."],
    rangos: [["ok", "[OK]: todo en orden", "[OK]: all good"], ["warn", "aviso amarillo: algo a revisar", "yellow notice: something to check"], ["bad", "aviso rojo: falla ahora", "red notice: failing now"]],
    hacer: ["Actívala en configuración (paso 5). Gasta muy pocos recursos.", "Turn it on in settings (step 5). It uses very few resources."]},
  equipos: {t: ["Equipos de tu red", "Devices on your network"],
    que: ["Todo lo que está conectado a tu internet: celulares, TV, consolas, cámaras, enchufes. La IP es su «número de casa» dentro de tu red y la MAC es su «huella» de fábrica. «Privada» quiere decir que el celular cambia su huella por seguridad (es normal).",
          "Everything connected to your internet: phones, TVs, consoles, cameras, plugs. The IP is its \"house number\" inside your network and the MAC is its factory \"fingerprint\". \"Private\" means the phone changes its fingerprint for privacy (that's normal)."],
    rangos: [["ok", "los reconoces todos: bien", "you recognize them all: good"], ["warn", "uno «nuevo» que no reconoces: revísalo", "a \"new\" one you don't recognize: check it"]],
    hacer: ["Ponle nombre con ✎ a lo que reconozcas y marca 👁 lo que no debe desconectarse (cámaras, alarmas): te avisaremos si se cae. Si hay algo extraño, cambia la contraseña del WiFi.",
            "Name what you recognize with ✎ and mark 👁 what must stay online (cameras, alarms): we'll alert you if it drops. If something looks strange, change the Wi-Fi password."]},
  cobertura: {t: ["Mapa de cobertura WiFi", "Wi-Fi coverage map"],
    que: ["Caminas con la laptop por la casa y en cada cuarto pulsas «medir aquí». Así ves en qué cuartos el WiFi llega bien y en cuáles falla, con una calificación sencilla.",
          "You walk around the house with the laptop and press \"measure here\" in each room. You'll see which rooms get good Wi-Fi and which don't, with a simple grade."],
    rangos: [["ok", "excelente / buena: sin problema", "excellent / good: no problem"], ["warn", "regular: puede fallar en llamadas", "fair: may fail in calls"], ["bad", "mala: hace falta acercar un nodo o repetidor", "poor: you need a closer node or extender"]],
    hacer: ["Mide parado donde usas el equipo (sillón, escritorio). Los consejos de abajo te dicen dónde poner un nodo.", "Measure where you actually use the device (couch, desk). The tips below tell you where to place a node."]},
  ping_multiple: {t: ["Ping múltiple", "Multi-ping"],
    que: ["Revisa cada pocos segundos si varios equipos o sitios responden (cámaras, impresora, google.com). Sirve para descubrir cuál se desconecta y a qué hora.",
          "Checks every few seconds whether several devices or sites respond (cameras, printer, google.com). It helps you find which one drops and when."],
    rangos: [["ok", "0 fallos: estable", "0 failures: stable"], ["warn", "fallos de vez en cuando: señal floja o equipo en ahorro de energía", "occasional failures: weak signal or device in power-saving"], ["bad", "todos fallan a la vez: se cayó tu internet o tu WiFi", "all fail at once: your internet or Wi-Fi went down"]],
    hacer: ["Puedes guardar los resultados en texto, CSV o Excel para mandarlos a soporte.", "You can save the results as text, CSV or Excel to send to support."]},
  monitor: {t: ["Monitor en vivo", "Live monitor"],
    que: ["Gráfica del ping a tu router y a internet, segundo a segundo. Si la línea del router brinca, el problema es tu WiFi; si solo brinca la de internet, es la línea o el proveedor.",
          "A second-by-second chart of the ping to your router and to the internet. If the router line jumps, the problem is your Wi-Fi; if only the internet line jumps, it's the line or the provider."],
    rangos: [["ok", "líneas planas y bajas: estable", "flat, low lines: stable"], ["bad", "picos altos o huecos: cortes o saturación", "tall spikes or gaps: drops or congestion"]],
    hacer: ["Déjalo corriendo mientras pasa el problema (por ejemplo durante una videollamada que se traba).", "Leave it running while the problem happens (for example during a video call that freezes)."]},
  salud_router: {t: ["Salud del router", "Router health"],
    que: ["Temperatura, carga y memoria del router ASUS. Un router muy caliente o con la memoria llena se vuelve lento o se reinicia solo.",
          "Temperature, load and memory of the ASUS router. A very hot router, or one with full memory, gets slow or reboots by itself."],
    rangos: [["ok", "procesador 45–80 °C: normal", "CPU 45–80 °C: normal"], ["warn", "80–90 °C: dale más ventilación", "80–90 °C: give it more airflow"], ["bad", "90 °C o más, o memoria arriba de 92 %: revísalo", "90 °C or more, or memory above 92 %: check it"]],
    hacer: ["Que no esté encerrado ni pegado a la pared o la TV. Si la memoria está llena, un reinicio lo resuelve.", "Keep it out of closed spaces and away from walls or the TV. If memory is full, a reboot fixes it."]},
  firmware: {t: ["Firmware", "Firmware"],
    que: ["El «sistema operativo» del router. Las versiones nuevas corrigen fallas de seguridad y de estabilidad.", "The router's \"operating system\". New versions fix security and stability problems."],
    rangos: [["ok", "al día: bien", "up to date: good"], ["warn", "hay versión nueva: actualiza en un momento sin uso", "new version available: update when nobody is online"]],
    hacer: ["Actualiza desde la app ASUS (Ajustes → Firmware): la red se reinicia unos minutos.", "Update from the ASUS app (Settings → Firmware): the network restarts for a few minutes."]},
  aiprotection: {t: ["AiProtection (seguridad)", "AiProtection (security)"],
    que: ["El antivirus de red de los routers ASUS (de Trend Micro). Bloquea sitios peligrosos, ataques desde internet y equipos de tu casa que intentan hablar con servidores de virus.",
          "The network antivirus in ASUS routers (by Trend Micro). It blocks dangerous sites, attacks from the internet and home devices trying to talk to malware servers."],
    rangos: [["ok", "sitios maliciosos bloqueados: normal, el router hizo su trabajo", "malicious sites blocked: normal, the router did its job"], ["warn", "ataques bloqueados: normal en internet, mantén el firmware al día", "attacks blocked: normal on the internet, keep firmware updated"], ["bad", "«equipo infectado»: revisa ese equipo", "\"infected device\": check that device"]],
    hacer: ["Si un equipo aparece como infectado, actualízalo, quita apps que no uses y, si se repite, desconéctalo.", "If a device shows up as infected, update it, remove apps you don't use and, if it repeats, disconnect it."]},
  consejos: {t: ["Consejos y recomendaciones", "Tips and recommendations"],
    que: ["Lo que conviene cambiar en tu red, en orden de importancia, explicado paso a paso para la marca de tu router. En modo universal SPIDERNET no toca nada: tú decides y lo aplicas. En modo ASUS puedes aplicarlo con un clic y siempre se guarda un respaldo para deshacer.",
          "What's worth changing on your network, by priority, explained step by step for your router's brand. In universal mode SPIDERNET touches nothing: you decide and apply it. In ASUS mode you can apply it with one click and a backup is always saved so you can undo it."],
    rangos: [["bad", "importante: atiéndelo primero", "important: do this first"], ["warn", "recomendado: mejora notable", "recommended: noticeable improvement"], ["ok", "opcional: detalle fino", "optional: fine-tuning"]],
    hacer: ["Haz un diagnóstico antes y otro después: en inicio verás la diferencia «vs 1ª medición».", "Run a diagnosis before and after: on home you'll see the difference \"vs 1st measurement\"."]},
  velocidad: {t: ["Prueba de velocidad", "Speed test"],
    que: ["Mide bajada, subida y ping. En modo ASUS la hace el propio router, así ves la velocidad real de tu línea sin que el WiFi influya; en modo universal la hace esta computadora (por cable es más exacta). Con la revisión automática se mide sola cada noche.",
          "Measures download, upload and ping. In ASUS mode the router itself runs it, so you see your line's real speed without Wi-Fi in the way; in universal mode this computer runs it (more accurate by cable). With the automatic check on, it runs by itself every night."],
    rangos: [["ok", "cerca de lo que pagas: bien", "close to what you pay for: good"], ["bad", "muy por debajo varios días: repórtalo", "far below for several days: report it"]],
    hacer: ["Las mediciones nocturnas son la mejor evidencia para tu proveedor: a esa hora casi nadie usa internet.", "Night measurements are the best evidence for your provider: almost nobody is online at that hour."]},
};

// clave de ayuda de cada tarjeta (por su título original en español)
const AYUDA_TARJETA = [[/^DIAGNOSTICO_COMPLETO/, "diagnostico"], [/^SALUD_DE_LA_RED/, "vigilancia"], [/^VELOCIDAD/, "velocidad"],
  [/^MICROCORTES/, "microcortes"], [/^SALUD_DEL_ROUTER/, "salud_router"], [/^SEGURIDAD/, "aiprotection"], [/^BENCHMARK_DNS/, "dns"],
  [/^EQUIPOS/, "equipos"], [/^REDES_WIFI_VECINAS|^ESCANER_CANALES/, "canal"], [/^CONSEJOS_DE_COBERTURA|^MAPA_DE_LA_CASA|^MEDIR/, "cobertura"],
  [/^CONSEJOS|^RECOMENDACIONES/, "consejos"], [/^LATENCIA_MS/, "monitor"], [/^HOSTS|^RESULTADOS/, "ping_multiple"],
  [/^PASO_5/, "vigilancia"], [/^PASO_3 \/\/ EQUIPOS/, "equipos"]];

function ponerBotonesAyuda() {
  document.querySelectorAll(".card[data-t]").forEach(c => {
    if (c.querySelector(":scope > .q")) return;
    const titulo = c["__es_data-t"] || c.dataset.t;
    const par = AYUDA_TARJETA.find(([rx]) => rx.test(titulo));
    if (!par) return;
    const b = document.createElement("button");
    b.className = "q"; b.dataset.noT = ""; b.textContent = "?";
    b.title = L("¿qué significa?", "what does this mean?");
    b.onclick = () => abrirAyuda(par[1]);
    c.appendChild(b);
  });
}

function htmlAyuda(k, conTitulo) {
  const a = AYUDA[k]; if (!a) return "";
  const i = LANG === "en" ? 1 : 0;
  return (conTitulo ? `<h3 class="ay-t">${esc(a.t[i])}</h3>` : "")
    + `<p>${esc(a.que[i])}</p>`
    + `<p class="ay-h">${L("Cómo leerlo", "How to read it")}</p><ul class="ay-r">${a.rangos.map(r => `<li><span class="${r[0]}">●</span> ${esc(r[i + 1])}</li>`).join("")}</ul>`
    + `<p class="ay-h">${L("Qué hacer", "What to do")}</p><p>${esc(a.hacer[i])}</p>`
    + (a.ref ? `<p class="mut">${esc(a.ref[i])}</p>` : "");
}

function abrirAyuda(k) {
  const a = AYUDA[k]; if (!a) return;
  dialogo(a.t[LANG === "en" ? 1 : 0], `<div data-no-t class="ay">${htmlAyuda(k, false)}
    <p class="mut" style="margin-bottom:0">${L("Todas las explicaciones están en la pestaña", "Every explanation is in the")} <a href="#" onclick="$('#dlg').close();ir('ayuda');return false">${L("ayuda", "help")}</a>${L(".", " tab.")}</p></div>`,
    [[L("entendido", "got it")]]);
}

// ── veredicto en palabras simples para cada recuadro de inicio
function veredicto(tipo, v, plan) {
  if (v == null) return null;
  const P = (c, es, en) => [c, L(es, en)];
  switch (tipo) {
    case "vel": {
      if (plan) { const p = v / plan * 100;
        return p >= 80 ? P("ok", "excelente: recibes lo que pagas", "excellent: you get what you pay for")
          : p >= 50 ? P("warn", "aceptable: algo se pierde en el camino", "acceptable: some is lost on the way")
          : P("bad", "baja: algo frena tu internet", "low: something is slowing it down"); }
      return v >= 100 ? P("ok", "rápida", "fast") : v >= 25 ? P("warn", "suficiente para video", "enough for video") : P("bad", "lenta", "slow");
    }
    case "lag": return v < 30 ? P("ok", "no se traba aunque alguien descargue", "no freezing even while someone downloads")
      : v < 60 ? P("ok", "bien: casi no se nota", "fine: barely noticeable")
      : v < 200 ? P("warn", "llamadas y juegos se pueden trabar", "calls and games may stutter")
      : P("bad", "se traba cuando alguien descarga", "freezes when someone downloads");
    case "ping": return v < 20 ? P("ok", "respuesta excelente", "excellent response") : v < 50 ? P("ok", "respuesta buena", "good response")
      : v < 100 ? P("warn", "se nota en juegos", "noticeable in games") : P("bad", "respuesta lenta", "slow response");
    case "senal": return v > -60 ? P("ok", "señal excelente", "excellent signal") : v > -67 ? P("ok", "señal buena", "good signal")
      : v > -74 ? P("warn", "señal justa", "borderline signal") : P("bad", "señal mala: acércate al router", "poor signal: move closer to the router");
  }
  return null;
}
const lineaVeredicto = r => r ? `<div class="ver ${r[0]}" data-no-t>● ${esc(r[1])}</div>` : "";
const qTile = k => `<button class="qi" data-no-t onclick="abrirAyuda('${k}')" title="?">?</button>`;

// ── resumen de todo el diagnóstico en 2-4 frases
function resumenSimple(d) {
  const caja = $("#resumen-simple"); if (!caja) return;
  if (!d) { caja.style.display = "none"; return; }
  const pb = estado.plan_bajada_mbps, frases = [];
  const rv = veredicto("vel", d.bajada, pb), rl = veredicto("lag", d.bufferbloat), rp = veredicto("ping", d.internet_ms), rs = veredicto("senal", d.senal);
  const malos = [rv, rl, rp, rs].filter(r => r && r[0] === "bad").length, medios = [rv, rl, rp, rs].filter(r => r && r[0] === "warn").length;
  const titulo = malos ? ["bad", L("Hay algo importante que corregir", "There's something important to fix")]
    : medios ? ["warn", L("Tu internet funciona bien, con detalles por mejorar", "Your internet works well, with a few things to improve")]
    : ["ok", L("Tu internet está en muy buen estado ✅", "Your internet is in great shape ✅")];
  if (pb && d.bajada != null) frases.push(L(`Recibes ${fmt(d.bajada / pb * 100)} % de la velocidad que pagas (${fmt(d.bajada)} de ${pb} Mbps).`,
    `You get ${fmt(d.bajada / pb * 100)} % of the speed you pay for (${fmt(d.bajada)} of ${pb} Mbps).`));
  else if (d.bajada != null) frases.push(L(`Bajas a ${fmt(d.bajada)} Mbps: alcanza para unos ${Math.max(0, Math.floor(d.bajada / 25))} videos 4K a la vez. Escribe en configuración cuánto pagas para compararlo.`,
    `You download at ${fmt(d.bajada)} Mbps: enough for about ${Math.max(0, Math.floor(d.bajada / 25))} 4K videos at once. Enter what you pay for in settings to compare.`));
  if (d.bufferbloat != null) {
    if (d.bufferbloat < 60) frases.push(L("Aunque alguien esté descargando, las videollamadas y los juegos siguen fluidos.", "Even while someone downloads, video calls and games stay smooth."));
    else {
      const wifi = d.lag_wifi != null && d.lag_wifi >= Math.max(15, d.bufferbloat * 0.5);
      frases.push(L(`Cuando alguien descarga o sube algo, la respuesta se alenta +${fmt(d.bufferbloat)} ms y las llamadas se pueden trabar. ${wifi ? "La causa principal es el WiFi de esta computadora." : "La causa principal es la línea o el router: activar QoS suele resolverlo."}`,
        `When someone downloads or uploads, response slows by +${fmt(d.bufferbloat)} ms and calls may stutter. ${wifi ? "The main cause is this computer's Wi-Fi." : "The main cause is the line or the router: turning on QoS usually fixes it."}`));
    }
  }
  if (d.senal != null && d.senal <= -67) frases.push(L(`El WiFi llega ${d.senal <= -74 ? "débil" : "justo"} a donde está esta computadora (${d.senal} dBm).`, `Wi-Fi reaches this computer ${d.senal <= -74 ? "weakly" : "just barely"} (${d.senal} dBm).`));
  if (d.banda && /2\.4/.test(d.banda)) frases.push(L("Esta computadora está en la banda lenta de 2.4 GHz.", "This computer is on the slow 2.4 GHz band."));
  caja.style.display = "";
  caja.innerHTML = `<div data-no-t><p class="rs-t ${titulo[0]}">${esc(titulo[1])}</p>${frases.map(f => `<p>${esc(f)}</p>`).join("")}
    <p class="mut" style="margin-bottom:0">${malos || medios ? L("Qué hacer: abre la pestaña", "What to do: open the") + ` <a href="#" onclick="ir('optimizar');return false">${L("optimizar", "optimize")}</a>${L(", ahí están los pasos para tu router.", " tab for the steps for your router.")}` : L("Repite el diagnóstico cuando notes algo raro para comparar.", "Run the diagnosis again whenever something feels off, to compare.")}
    ${L("Toca cualquier", "Tap any")} <b class="q-ej">?</b> ${L("para saber qué significa un dato.", "to learn what a number means.")}</p></div>`;
}

// ── guía de inicio (se muestra hasta el primer diagnóstico o hasta que la cierres)
const PASOS = () => [
  [L("Elige tu router", "Choose your router"), L("En configuración, paso 0. Si no es ASUS, elige «universal»: no necesitas contraseñas y SPIDERNET no cambia nada en tu router.", "In settings, step 0. If it isn't ASUS, choose \"universal\": no passwords needed and SPIDERNET changes nothing on your router."), "config"],
  [L("Escribe cuánto pagas", "Enter what you pay for"), L("En configuración, paso 1: la velocidad de tu plan (viene en tu recibo). Así sabremos si recibes lo que pagas.", "In settings, step 1: your plan's speed (it's on your bill). That's how we know if you get what you pay for."), "config"],
  [L("Haz el diagnóstico", "Run the diagnosis"), L("Aquí en inicio, botón «ejecutar diagnóstico» (45 segundos). Hazlo cerca del router o con cable para medir tu línea; desde otro cuarto para medir el WiFi de ahí.", "Here on home, \"run diagnosis\" button (45 seconds). Do it near the router or by cable to measure your line; from another room to measure the Wi-Fi there."), "inicio"],
  [L("Lee el resultado y sigue los consejos", "Read the result and follow the tips"), L("Arriba aparece un resumen en palabras simples. En optimizar están los cambios recomendados, paso a paso para tu marca.", "A plain-words summary shows up on top. The optimize tab has the recommended changes, step by step for your brand."), "optimizar"],
  [L("Deja que vigile por ti (opcional)", "Let it watch for you (optional)"), L("Activa la revisión automática (configuración, paso 5) y los avisos: te avisará de cortes, equipos caídos y velocidad baja.", "Turn on the automatic check (settings, step 5) and alerts: you'll hear about drops, offline devices and low speed."), "config"],
];
function htmlPasos() {
  return `<ol class="pasos">${PASOS().map(([t, d, v]) => `<li><b><a href="#" onclick="ir('${v}');return false">${esc(t)}</a></b><br><span class="mut">${esc(d)}</span></li>`).join("")}</ol>`;
}
function pintarGuia() {
  const g = $("#guia-inicio"); if (!g) return;
  let cerrada = false; try { cerrada = localStorage.getItem("spidernet_guia") === "no"; } catch (_) {}
  const sinDiag = !(estado.historial_diag || []).length;
  g.style.display = cerrada || !sinDiag ? "none" : "";
  g.innerHTML = `<div data-no-t><p style="margin-top:0">${L("¿Primera vez? Así se usa, en 5 pasos (no necesitas saber de redes):", "First time? Here's how it works in 5 steps (no networking knowledge needed):")}</p>${htmlPasos()}
    <div class="fila" style="justify-content:space-between"><span class="mut">${L("Toca cualquier", "Tap any")} <b class="q-ej">?</b> ${L("para saber qué significa un dato.", "to learn what a number means.")}</span>
    <button class="btn sec" onclick="try{localStorage.setItem('spidernet_guia','no')}catch(_){};pintarGuia()">${L("ocultar guía", "hide guide")}</button></div></div>`;
}

// ── pestaña de ayuda completa
const PREGUNTAS = () => [
  [L("¿SPIDERNET cambia algo en mi router?", "Does SPIDERNET change anything on my router?"),
   L("En modo universal, nunca: solo mide desde tu computadora y te dice qué cambiar. En modo ASUS solo cambia lo que tú marques y aplicas, siempre guarda un respaldo y lo puedes deshacer desde historial.", "In universal mode, never: it only measures from your computer and tells you what to change. In ASUS mode it changes only what you tick and apply, always saves a backup, and you can undo it from history.")],
  [L("¿Mis datos salen de mi computadora?", "Does my data leave my computer?"),
   L("No. Todo se guarda en tu computadora (carpeta .spidernet, solo para tu usuario). El panel solo se abre desde esta misma computadora. Lo único que sale a internet son las pruebas de velocidad, la búsqueda de versión nueva en GitHub y, si los activas, tus avisos de Telegram. El token de Telegram se guarda cifrado (Llavero de macOS / cifrado de Windows) y los respaldos del router no guardan contraseñas.", "No. Everything stays on your computer (the .spidernet folder, readable only by your user). The panel only opens from this same computer. The only things that go out are speed tests, the GitHub new-version check and, if you turn them on, your Telegram alerts. The Telegram token is stored encrypted (macOS Keychain / Windows encryption) and router backups never store passwords.")],
  [L("¿Gasta mucho internet o batería?", "Does it use a lot of data or battery?"),
   L("No. La revisión automática hace un par de pings cada 10 minutos. Solo las pruebas de velocidad usan datos (unos cientos de MB), una vez por noche o cuando tú la pides.", "No. The automatic check does a couple of pings every 10 minutes. Only speed tests use data (a few hundred MB), once a night or when you ask for one.")],
  [L("¿Por qué la velocidad sale menor que lo que pago?", "Why is my speed lower than what I pay for?"),
   L("Por WiFi es normal perder entre 20 y 50 %. Mide con cable junto al router: si así sale completa, tu línea está bien y lo que hay que mejorar es el WiFi.", "Over Wi-Fi, losing 20–50 % is normal. Measure by cable next to the router: if it's complete that way, your line is fine and Wi-Fi is what needs work.")],
  [L("¿Qué hago si algo sale mal?", "What if something goes wrong?"),
   L("En modo ASUS: historial → deshacer, y la red vuelve a como estaba. En cualquier modo puedes reiniciar el router y el módem. Si necesitas ayuda, exporta tus resultados (ping múltiple → guardar) y envíalos.", "In ASUS mode: history → undo, and the network goes back to how it was. In any mode you can restart the router and modem. If you need help, export your results (multi-ping → save) and send them.")],
];
function pintarAyuda() {
  const v = $("#ayuda-contenido"); if (!v) return;
  const i = LANG === "en" ? 1 : 0;
  v.innerHTML = `<div data-no-t>
    <div class="card" data-t="${L("COMO_EMPEZAR", "GETTING_STARTED")}">${htmlPasos()}</div>
    <div class="card" data-t="${L("QUE_SIGNIFICA_CADA_RESULTADO", "WHAT_EACH_RESULT_MEANS")}">
      <p class="mut" style="margin-top:0">${L("toca un tema para abrirlo", "tap a topic to open it")}</p>
      ${Object.keys(AYUDA).map(k => `<details class="ay" id="ay-${k}"><summary>${esc(AYUDA[k].t[i])}</summary>${htmlAyuda(k, false)}</details>`).join("")}
    </div>
    <div class="card" data-t="${L("PREGUNTAS_FRECUENTES", "FAQ")}">
      ${PREGUNTAS().map(([p, r]) => `<details class="ay"><summary>${esc(p)}</summary><p>${esc(r)}</p></details>`).join("")}
    </div></div>`;
}

// se vuelve a pintar todo lo de ayuda al cambiar de idioma
function repintarAyuda() {
  document.querySelectorAll(".q").forEach(b => b.title = L("¿qué significa?", "what does this mean?"));
  pintarGuia(); pintarAyuda();
  const h = estado.historial_diag || [];
  if (typeof pintarTiles === "function") pintarTiles(h[h.length - 1], h.length > 1 ? h[0] : null);
}
