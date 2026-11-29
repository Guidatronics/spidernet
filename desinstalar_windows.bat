@echo off
cd /d "%~dp0"
py -3 instalador.py desinstalar 2>nul || python instalador.py desinstalar
pause
