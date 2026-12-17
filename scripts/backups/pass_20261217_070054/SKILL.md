---
name: atalaia3-saas-cloud-context
description: Contexto operacional, credenciais, arquitetura, comandos de provisionamento, rotas serverless e mapa completo de arquivos do projeto Atalaia 3 v6.0 SaaS (ESP32 DevKit V1 + Vercel + Neon Postgres) para Philipe Sampaio Lima (oldboy465).
---

# Atalaia 3 v6.0 SaaS — Contexto Mestre Operacional

## 1. Identidade, Git e Infraestrutura de Produção
* **Autor / Desenvolvedor:** Philipe Sampaio Lima (`oldboy465`)
* **Git Config:**
  * `git config user.name "oldboy465"`
  * `git config user.email "167724562+oldboy465@users.noreply.github.com"`
* **Repositório GitHub:** `https://github.com/oldboy465/atalaia3_saas.git` (branch `main`)
* **Diretório Local Raiz:** `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6`
* **Portal SaaS em Produção:** `https://atalaia3saas.vercel.app/` (Root Directory no Vercel: `saas_vercel`, sem BOM UTF-8 em `vercel.json`)
* **Banco de Dados:** Neon Serverless Postgres (`atalaia_db`, isolado do projeto `sgo`) com tabelas `telemetry_samples`, `device_events` e `device_commands`

## 2. Credenciais e Comandos de Provisionamento
* **Comando Serial de Vinculação do ESP32 (`115200` bps):**
  `PROV_SAAS https://atalaia3saas.vercel.app/api/ingest 81e56f671cd2ac46a005fe890e9bb34eb0e78af0ae0e8f0007def2ae8c80cf3a`
* **Variáveis de Ambiente no Vercel (`saas_vercel`):**
  * `DEVICE_API_KEY`: `81e56f671cd2ac46a005fe890e9bb34eb0e78af0ae0e8f0007def2ae8c80cf3a`
  * `SESSION_SECRET`: `b5bf6371fc5785c3c413af50a23c3f83421be0a998d287f4498d8068ea00df80`
  * `ADMIN_PASSWORD`: `undertaker465`
  * `POSTGRES_URL`: configurada via integração Neon (`atalaia_db`)
* **Credenciais / Padrões Locais do Firmware (`Config.h` / `SecurityManager.cpp`):**
  * `STATION_ID_DEFAULT`: `ATALAIA-03`
  * `FIRMWARE_VERSION_STR`: `6.0.0-SAAS`
  * `WEB_ADMIN_PASSWORD_DEFAULT`: `TroqueEstaSenha@2026`
  * SoftAP Local: SSID `atalaia3` em `192.168.4.1` (porta `80`)

## 3. Regras Críticas de Compilação, Hardware e Fluxo
* **Arduino IDE:** usar `Partition Scheme: Huge APP (3MB No OTA/1MB SPIFFS)` (ou `No OTA (2MB APP/2MB SPIFFS)`) para evitar estouro da seção `.text` (~1,39 MB com TLS/Wi-Fi).
* **Pinagem Dxx (ESP32 DevKit V1 — 30 pinos):**
  * `D4`: DHT22 (1-Wire)
  * `D34`: MQ-135 AO (`ADC1_CH6`, divisor resistivo seguro `<= 3.3V`)
  * `D23`: SW-520D (inclinação/posição, debounce + janela de alarme de 5s)
  * `D14`: Buzzer Ativo 5V
  * `D25`: LED Verde (PWM LEDC)
  * `D26`: LED Azul (PWM LEDC)
  * `D27`: LED Vermelho (PWM LEDC)
* **Sincronização Bidirecional (Piggyback REST):** `SaaSClient` envia telemetria + eventos para `POST /api/ingest` (a cada 10s ou imediatamente em inclinação/alerta) e recebe/executa comandos pendentes (`commands`) na própria resposta HTTP, sem dependência do Telegram.
* **Operação Híbrida & Granularidade:** Mantém LittleFS circular (4.320 amostras / 12h @ 10s com CRC-16/32) e painel local quando offline. Em alterações de código, usar scripts `.py` modulares e preservadores.

## 4. Endereços Completos dos Arquivos do Projeto
### Raiz e Scripts
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\.gitignore`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\Listador de Estruturas.bat`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\criar_estrutura.bat`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\migrar_base.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\organizar.bat`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject1_firmware.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject2_firmware.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject3_firmware.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject4_firmware.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas1.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas2.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas3.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas4.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas5.py`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\scripts\inject_saas6.py`

### Banco de Dados
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\sql\schema.sql`

### Firmware ESP32 (`firmware\atalaia3_saas` e `firmware\data`)
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\atalaia3_saas.ino`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Config.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\AtalaiaModel.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Actuators.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Actuators.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Sensors.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Sensors.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Storage.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Storage.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\EventManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\EventManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Diagnostics.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\Diagnostics.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\SecurityManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\SecurityManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\PrivacyManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\PrivacyManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\LocationManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\LocationManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\NetworkManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\NetworkManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\SaaSClient.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\SaaSClient.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\DataAnalytics.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\DataAnalytics.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\DataExporter.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\DataExporter.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\ReportManager.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\ReportManager.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\WebInterface.h`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\atalaia3_saas\WebInterface.cpp`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\data\index.html`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\data\app.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware\data\style.css`

### SaaS Vercel (`saas_vercel`)
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\.env.example`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\package.json`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\vercel.json`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\lib\db.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\lib\security.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api\auth.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api\command.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api\ingest.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\api\telemetry.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\public\index.html`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\public\app.js`
* `C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\public\style.css`
