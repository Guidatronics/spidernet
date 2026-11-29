#!/bin/bash
# SPIDERNET by Guidatronics — instalador para macOS (doble clic).
# Si macOS dice que no puede abrirlo: clic derecho → Abrir → Abrir.
cd "$(dirname "$0")"
clear
echo ""
echo "  SPIDERNET · instalador para macOS · by Guidatronics"
echo ""
PY=""
for c in python3 /usr/local/bin/python3 /opt/homebrew/bin/python3 /usr/bin/python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)' 2>/dev/null; then PY="$c"; break; fi
done
if [ -z "$PY" ]; then
  echo "  Falta Python 3 (gratis). macOS lo instala con las herramientas de Apple."
  echo "  Se abrirá una ventana: pulsa 'Instalar' y, al terminar, vuelve a abrir este instalador."
  xcode-select --install 2>/dev/null || open "https://www.python.org/downloads/macos/"
  read -n 1 -s -r -p "  Pulsa una tecla para cerrar…"; exit 1
fi
command -v ssh >/dev/null || { echo "  Falta ssh (raro en macOS)."; exit 1; }
"$PY" instalador.py
echo "  Listo. Ya puedes cerrar esta ventana."
