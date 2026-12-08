@echo off
setlocal
set "ROOT=C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"

mkdir "%ROOT%" 2>nul
mkdir "%ROOT%\firmware" 2>nul
mkdir "%ROOT%\firmware\data" 2>nul
mkdir "%ROOT%\saas_vercel" 2>nul
mkdir "%ROOT%\saas_vercel\api" 2>nul
mkdir "%ROOT%\saas_vercel\lib" 2>nul
mkdir "%ROOT%\saas_vercel\public" 2>nul
mkdir "%ROOT%\sql" 2>nul

type nul > "%ROOT%\firmware\Config.h"
type nul > "%ROOT%\firmware\SecurityManager.h"
type nul > "%ROOT%\firmware\SecurityManager.cpp"
type nul > "%ROOT%\firmware\SaaSClient.h"
type nul > "%ROOT%\firmware\SaaSClient.cpp"
type nul > "%ROOT%\firmware\NetworkManager.cpp"
type nul > "%ROOT%\firmware\WebInterface.cpp"
type nul > "%ROOT%\firmware\atalaia3_saas.ino"

type nul > "%ROOT%\saas_vercel\package.json"
type nul > "%ROOT%\saas_vercel\vercel.json"
type nul > "%ROOT%\saas_vercel\.env.example"
type nul > "%ROOT%\saas_vercel\lib\db.js"
type nul > "%ROOT%\saas_vercel\lib\security.js"
type nul > "%ROOT%\saas_vercel\api\ingest.js"
type nul > "%ROOT%\saas_vercel\api\telemetry.js"
type nul > "%ROOT%\saas_vercel\api\command.js"
type nul > "%ROOT%\saas_vercel\api\auth.js"
type nul > "%ROOT%\saas_vercel\public\index.html"
type nul > "%ROOT%\saas_vercel\public\app.js"
type nul > "%ROOT%\saas_vercel\public\style.css"
type nul > "%ROOT%\sql\schema.sql"

echo [OK] Estrutura criada em %ROOT%