@echo off
setlocal
set "ROOT=C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
mkdir "%ROOT%\scripts" 2>nul
move /Y "%ROOT%\*.py" "%ROOT%\scripts\" 2>nul
move /Y "%ROOT%\criar_estrutura.bat" "%ROOT%\scripts\" 2>nul
echo [OK] Scripts de automacao organizados em %ROOT%\scripts\
