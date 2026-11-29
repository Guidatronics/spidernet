#!/bin/bash
cd "$(dirname "$0")" && python3 instalador.py desinstalar; read -n 1 -s -r -p "Pulsa una tecla para cerrar…"
