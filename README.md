<p align="center">
  <img src="assets/spidernet.png" width="120" alt="SPIDERNET logo">
</p>

<h1 align="center">SPIDERNET</h1>
<p align="center"><b>Optimizer & watchdog for home networks — any router, with a full auto-tuning mode for ASUS AiMesh</b><br>
by <a href="https://github.com/Guidatronics">Guidatronics</a> — dev + automation</p>

<p align="center">
  <a href="README.es.md">🇲🇽 Leer en español</a> ·
  <img alt="macOS" src="https://img.shields.io/badge/macOS-supported-00ff66?style=flat-square">
  <img alt="Windows" src="https://img.shields.io/badge/Windows%2010%2F11-supported-00ff66?style=flat-square">
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-00ff66?style=flat-square">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-00ff66?style=flat-square">
</p>

<p align="center"><img src="docs/panel.jpg" width="820" alt="SPIDERNET panel"></p>

> **Interface language:** Spanish or English — switch with the **ES | EN** button in the header (advice and alerts change too).

SPIDERNET is a hacker-terminal style web panel that runs **only on your computer**. It has two modes:

### 🌐 Universal mode — any router or ISP modem
Telmex, Totalplay, Izzi, Megacable, Comcast, TP-Link, Deco, Huawei, ZTE, Netgear… SPIDERNET never logs into your router: it measures everything from your computer and tells you, step by step **for your router's brand**, what to change.

- 🩺 **Diagnoses** your connection: speed vs. your plan, latency **under load** (bufferbloat), Wi-Fi band/signal/link rate, packet loss, jitter and the fastest DNS for you.
- 🔎 **Detects your router's brand and model** from its login page.
- 📋 **Lists every device on your network**, lets you name them and alerts you when an **unknown device joins** (intruder detection).
- 📶 **Scans your neighbours' Wi-Fi** and finds the least crowded 2.4 GHz channel and 5 GHz channel group.
- 💡 **Prioritised advice** with menu paths for your brand (where QoS, channel, DNS, DMZ, WPS… live).
- 🔔 **24/7 watchdog** from your computer: router, internet and DNS up, and the devices you mark (cameras, plugs, console) still connected.
- 📶 **Multi-ping:** ping many hosts and IPs every N seconds (or a TCP port for devices that block ping) and watch successes, failures and average time in a table — export to **TXT, CSV or Excel**, or copy it.

<p align="center"><img src="docs/consejos_en.jpg" width="820" alt="Prioritised advice for your router brand (English UI)"></p>

### ⚡ ASUS mode — full auto-tuning
Everything above, plus SPIDERNET **talks to your ASUS router over SSH**:

- 🛠️ **Recommends router settings** and applies them **only when you approve each one** — always with a full backup and one-click undo.
- 📡 **Measures your real internet speed from the router itself** (Ookla speedtest built into many ASUS firmwares) — no Wi-Fi in the way.
- 🕸️ **Sees your whole AiMesh mesh**: every device, which node it uses, band and signal, and watches the backhaul between nodes.

Both modes alert you on **Telegram** and/or desktop notifications, run a nightly speed test and send a **weekly report**.

### 📶 Multi-ping (both modes)
Type hosts or IPs (optionally `Name = IP`, or `host:port` for devices that block ping), pick the interval and watch successes, failures, loss and average/min/max time live. Export to **TXT, CSV or Excel**, or copy the table.

<p align="center"><img src="docs/ping_en.jpg" width="820" alt="Multi-ping tab with export to TXT, CSV and Excel"></p>

<p align="center"><img src="docs/red.jpg" width="820" alt="Universal mode: devices on your network"></p>
<p align="center"><img src="docs/equipos.jpg" width="820" alt="ASUS mode: whole-mesh device view"></p>

## ✅ Requirements

| | |
|---|---|
| Computer | **macOS 11+** or **Windows 10/11** |
| Router | **Universal mode:** any router or modem. **ASUS mode:** ASUS with official firmware (Asuswrt 3.0.0.4 / 3.0.0.6) or **Asuswrt-Merlin**, with SSH; AiMesh nodes supported; best on Broadcom-based models (RT-AX/GT-AX/ZenWiFi XT/ET…) |
| Python | 3.9+ (the installer helps you get it) — no extra packages |

## 🚀 Install (3 steps)

1. Download the latest **ZIP** from [Releases](../../releases) and unzip it.
2. Double-click the installer:
   - **macOS:** `instalar_mac.command` (if macOS blocks it: right-click → Open → Open)
   - **Windows:** `instalar_windows.bat` (if SmartScreen appears: More info → Run anyway)
3. The panel opens in your browser and detects your router. Pick your mode (step 0):
   - **Any router (universal):** enter your plan's speed, then mark the devices you want watched (👁). ≈1 minute.
   - **ASUS (full):** enter your router user (not the password) and plan, enable SSH on the router (*Administration → System*: SSH **LAN only**, password login **No**), paste the key SPIDERNET generated and test the connection — it detects your mesh automatically. ≈3 minutes.
   - Then, for both: *(optional)* alerts on Telegram (create a bot with @BotFather, paste the token, press *link*) and *(optional)* the 24/7 watchdog.

A **SPIDERNET** shortcut is created on your desktop. Want to look around first? Run `python3 spidernet.py --simulado` (Windows: `py spidernet.py --simulado`) to use **fake data** (choose either mode in Configuration).

## 🛡️ Safety first

In universal mode SPIDERNET only reads (your computer's Wi-Fi, ARP table, the router's login page title) and never changes anything. In ASUS mode it changes the settings of the device your whole home depends on, so it is conservative by design:

- **Nothing is applied without your confirmation**, and every recommendation explains *why* and its *risk*.
- **Full backup** of the router configuration before every change, and **one-click undo** (History tab).
- **Internet (WAN) changes are protected by a watchdog that runs on the router**: if there is no internet after ~2 minutes, it rolls back by itself — even if your computer is off.
- It **never** sets a static WAN IP (many ISP modems only give internet to IPs they hand out).
- SSH key login only, **LAN only**. SPIDERNET never asks for or stores your router password.
- The panel listens only on `127.0.0.1` and uses a per-session token, so websites can't send it commands.
- Your data (config, backups, reports) lives in `~/.spidernet` on your computer — never in this folder, never uploaded anywhere. Telegram is optional and only gets the alert texts.

## 🔧 What it can tune (ASUS mode)

20 MHz on 2.4 GHz · fixed least-crowded 2.4 GHz channel (scans your neighbours, ignoring your own networks) · 160 MHz on 5 GHz · beamforming · OFDMA · WMM · roaming assistant (careful with far-away cameras) · WPA2/WPA3 mixed mode · disable WPS · hardware NAT acceleration · weekly scheduled reboot · adaptive QoS sized to your plan (only if bufferbloat is detected) · faster DNS (only if clearly faster than your ISP's). The mesh backhaul between nodes is never touched.

Plus advice it can't apply for you: double NAT (and how to fix it with your modem's DMZ/bridge mode), weak node uplinks, node placement, AirDrop/Handoff latency spikes on Macs.

## ❓ FAQ

- **Does it work with other brands?** Yes, in universal mode (diagnosis, devices, Wi-Fi scan, advice and 24/7 watchdog). Automatic tuning needs ASUS (it relies on ASUS's `nvram` over SSH); OpenWrt is next.
- **Why are some devices missing from the list?** Phones in standby often don't answer; devices behind a Wi-Fi extender may share one MAC (shown as *via extender*). Networks bigger than /24 are only partially scanned.
- **Windows 11 asks for Location to scan Wi-Fi.** That's a Windows rule for any Wi-Fi scanner: Settings → Privacy → Location → on.
- **Does it need to stay open?** No. The 24/7 watchdog runs on its own (launchd on macOS, Task Scheduler on Windows). The computer must be on.
- **Uninstall:** run `desinstalar_mac.command` / `desinstalar_windows.bat`. Your data stays in `~/.spidernet` (delete it if you want). You can then disable SSH on the router.

## 🗺️ Roadmap

Linux · automatic tuning for OpenWrt · ping history graphs · graphs of the nightly speed history · per-device traffic.

## 🤝 Contributing

Issues and pull requests are welcome — especially test reports with different ASUS models, ISP modems (so the brand guide gets more exact menu paths) and Windows setups. Please never paste your `~/.spidernet` files or router backups in an issue: they contain your Wi-Fi passwords.

## 📜 License

[MIT](LICENSE) © 2026 Francisco Guida ([Guidatronics](https://github.com/Guidatronics)). The Guidatronics name and logo are not covered by the license.
ASUS, ROG, AiMesh and ZenWiFi are trademarks of ASUSTeK Computer Inc. — this project is independent and not affiliated with ASUS.
