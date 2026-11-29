@echo off
chcp 65001 >nul
title SPIDERNET - instalador
cd /d "%~dp0"
echo.
echo   SPIDERNET - instalador para Windows - by Guidatronics
echo.
set "PY="
where py >nul 2>nul && (py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul && set "PY=py -3")
if not defined PY (
  where python >nul 2>nul && (python -c "import sys; sys.exit(0 if sys.version_info >= (3,9) else 1)" >nul 2>nul && set "PY=python")
)
if not defined PY (
  echo   Falta Python 3 ^(gratis^).
  where winget >nul 2>nul && (
    choice /C SN /M "   Instalarlo ahora con winget"
    if not errorlevel 2 (
      winget install -e --id Python.Python.3.12 --scope user --accept-package-agreements --accept-source-agreements
      echo.
      echo   Python instalado. Cierra esta ventana y vuelve a abrir el instalador.
      pause & exit /b
    )
  )
  echo   Descargalo de https://www.python.org/downloads/windows/  ^(marca "Add python.exe to PATH"^)
  start "" "https://www.python.org/downloads/windows/"
  pause & exit /b 1
)
where ssh >nul 2>nul || (
  echo   Falta el "Cliente OpenSSH" de Windows.
  echo   Configuracion ^> Aplicaciones ^> Caracteristicas opcionales ^> Agregar ^> Cliente OpenSSH
  start "" "ms-settings:optionalfeatures"
  pause & exit /b 1
)
%PY% instalador.py
echo   Listo. Ya puedes cerrar esta ventana.
pause
