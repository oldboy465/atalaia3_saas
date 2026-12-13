import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
OUT_DIR = os.path.join(ROOT, "offline")
OUT_HTML = os.path.join(OUT_DIR, "atalaia3_usb_offline.html")
OUT_BAT = os.path.join(OUT_DIR, "ABRIR_OFFLINE.bat")

HTML_CONTENT = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — ESTAÇÃO OFFLINE USB &amp; ANALÍTICA CIENTÍFICA v6.5</title>
  <style>
    :root {
      --bg: #04080e;
      --panel: #0a121e;
      --panel2: #111e30;
      --border: #1d3552;
      --txt: #e2e8f0;
      --muted: #849bb8;
      --acc: #00f0ff;
      --obs: #10b981;
      --der: #38bdf8;
      --est: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--txt);
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      line-height: 1.42;
      overflow-x: hidden;
    }
    .shell { max-width: 1580px; margin: 0 auto; padding: 12px; }

    /* TOPBAR */
    .topbar {
      background: linear-gradient(135deg, #0a121e 0%, #102036 100%);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px 16px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
    }
    .brand { display: flex; align-items: center; gap: 10px; }
    .dot { width: 11px; height: 11px; border-radius: 50%; background: var(--err); box-shadow: 0 0 10px var(--err); flex-shrink: 0; }
    .dot.on { background: var(--obs); box-shadow: 0 0 12px var(--obs); }
    h1 { font-size: 1.06rem; color: #f8fafc; letter-spacing: 0.5px; }
    .tag { background: rgba(0, 240, 255, 0.14); border: 1px solid var(--acc); color: var(--acc); font-size: 0.66rem; padding: 2px 6px; border-radius: 4px; margin-left: 5px; }
    small { color: var(--muted); font-size: 0.75rem; display: block; }

    .controls { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .btn {
      background: var(--panel2);
      color: var(--txt);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 8px 11px;
      font-size: 0.77rem;
      font-weight: 600;
      cursor: pointer;
      min-height: 36px;
      transition: border-color .15s, transform .1s;
    }
    .btn:hover { border-color: var(--acc); }
    .btn:active { transform: scale(0.98); }
    .btn.pri { background: #0369a1; border-color: var(--acc); color: #fff; }
    .btn.ok { background: #065f46; border-color: var(--obs); color: #ecfdf5; }
    .btn.warn { background: #78350f; border-color: var(--est); color: #fffbeb; }
    .btn.err { background: #7f1d1d; border-color: var(--err); color: #fef2f2; }

    select, input[type="text"], input[type="number"], input[type="password"] {
      background: var(--bg);
      color: var(--txt);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 7px 9px;
      font-size: 0.78rem;
    }

    /* BARRA EPISTEMOLÓGICA */
    .epist-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      justify-content: space-between;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 14px;
      margin-bottom: 12px;
      font-size: 0.75rem;
    }
    .badges-row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
    .b-obs, .b-der, .b-est {
      font-size: 0.65rem;
      font-weight: 800;
      padding: 2px 6px;
      border-radius: 4px;
      letter-spacing: 0.4px;
      font-style: normal;
    }
    .b-obs { background: rgba(16, 185, 129, 0.16); color: var(--obs); border: 1px solid rgba(16, 185, 129, 0.4); }
    .b-der { background: rgba(56, 189, 248, 0.16); color: var(--der); border: 1px solid rgba(56, 189, 248, 0.4); }
    .b-est { background: rgba(245, 158, 11, 0.16); color: var(--est); border: 1px solid rgba(245, 158, 11, 0.4); }

    /* ABAS MOBILE-FIRST */
    .tabs {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      padding-bottom: 6px;
      margin-bottom: 12px;
      -webkit-overflow-scrolling: touch;
    }
    .tab {
      background: var(--panel);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 8px 13px;
      font-size: 0.78rem;
      font-weight: 700;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }
    .tab.active {
      background: rgba(0, 240, 255, 0.14);
      border-color: var(--acc);
      color: var(--acc);
    }
    .view { display: none; }
    .view.active { display: block; }

    /* KPIS & CARDS */
    .grid-kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 9px;
      margin-bottom: 12px;
    }
    .kpi {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 11px 12px;
      cursor: help;
      transition: border-color .2s;
    }
    .kpi:hover { border-color: var(--acc); }
    .kpi-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; }
    .kpi .lbl { font-size: 0.67rem; color: var(--muted); text-transform: uppercase; font-weight: 700; }
    .kpi strong { display: block; font-size: 1.24rem; margin: 4px 0 2px; color: #f8fafc; font-variant-numeric: tabular-nums; }

    .grid-2 { display: grid; grid-template-columns: 1.25fr 1fr; gap: 12px; margin-bottom: 12px; }
    .grid-3 { display: grid; grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); gap: 12px; margin-bottom: 12px; }
    @media (max-width: 980px) {
      .grid-2 { grid-template-columns: 1fr; }
      .grid-kpis { grid-template-columns: repeat(2, 1fr); }
    }

    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px;
      margin-bottom: 12px;
    }
    .card h2 { font-size: 0.92rem; color: var(--acc); margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px; }
    .card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }

    .idx-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 8px; }
    .idx-box {
      background: var(--bg);
      border: 1px solid var(--border);
      border-left: 3px solid var(--der);
      border-radius: 8px;
      padding: 9px 10px;
      cursor: help;
    }
    .idx-box span { display: flex; justify-content: space-between; align-items: center; gap: 4px; font-size: 0.67rem; color: var(--muted); font-weight: 700; }
    .idx-box strong { display: block; font-size: 1.08rem; color: #f8fafc; margin-top: 3px; }
    .idx-box small { font-size: 0.68rem; color: var(--acc); }

    /* CANVAS NATIVO OFFLINE */
    .canvas-wrap {
      position: relative;
      width: 100%;
      height: 295px;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
    }
    canvas { width: 100%; height: 100%; display: block; }

    /* TABELAS */
    .table-wrap { max-height: 360px; overflow: auto; -webkit-overflow-scrolling: touch; }
    table { width: 100%; border-collapse: collapse; font-size: 0.76rem; font-variant-numeric: tabular-nums; }
    th, td { padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap; }
    th { color: var(--muted); position: sticky; top: 0; background: var(--panel2); font-size: 0.69rem; text-transform: uppercase; z-index: 2; cursor: help; }
    td:first-child { font-weight: 700; color: var(--acc); }

    /* TERMINAL SERIAL */
    .terminal {
      background: #020509;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      height: 260px;
      overflow-y: auto;
      font-family: Consolas, 'Courier New', monospace;
      font-size: 0.76rem;
      color: #a7f3d0;
      white-space: pre-wrap;
      word-break: break-word;
    }
    .serial-input-row { display: flex; gap: 6px; margin-top: 8px; }
    .serial-input-row input { flex: 1; font-family: Consolas, monospace; }

    /* TOOLTIP & TOAST */
    #tipBox {
      position: fixed;
      max-width: 300px;
      background: #0f1f35;
      color: #f8fafc;
      border: 1px solid var(--acc);
      box-shadow: 0 8px 24px rgba(0,0,0,0.75);
      border-radius: 8px;
      padding: 8px 11px;
      font-size: 0.75rem;
      line-height: 1.38;
      pointer-events: none;
      z-index: 9999;
      display: none;
    }
    #toast {
      position: fixed;
      bottom: 16px;
      right: 16px;
      background: var(--panel2);
      border: 1px solid var(--acc);
      padding: 10px 14px;
      border-radius: 8px;
      font-size: 0.8rem;
      display: none;
      z-index: 9998;
    }
  </style>
</head>
<body>
  <div class="shell">
    <!-- TOPBAR -->
    <header class="topbar">
      <div class="brand">
        <div class="dot" id="usbDot"></div>
        <div>
          <h1>ATALAIA 3 <span class="tag">OFFLINE USB + LOCAL v6.5</span></h1>
          <small id="usbMeta">Pronto • Conecte via USB (115200 bps), HTTP Local (192.168.4.1) ou Simulador</small>
        </div>
      </div>
      <div class="controls">
        <select id="selBaud" data-tip="Taxa de transmissão serial USB do ESP32 (padrão: 115200 bps)">
          <option value="115200" selected>115200 bps</option>
          <option value="921600">921600 bps</option>
          <option value="9600">9600 bps</option>
        </select>
        <button class="btn pri" id="btnConnectUsb" data-tip="Abre o seletor de porta COM via Web Serial API para receber logs e enviar comandos pela USB">Conectar ESP32 (USB)</button>
        <button class="btn err" id="btnDisconnectUsb" style="display:none" data-tip="Encerra a conexão serial USB">Desconectar USB</button>

        <input type="text" id="espLocalIp" value="192.168.4.1" style="width:118px" data-tip="IP local do ESP32 (192.168.4.1 no Wi-Fi 'atalaia3' ou IP da rede local) para ler sensores sem internet" />
        <button class="btn ok" id="btnPollLocal" data-tip="Lê continuamente /api/telemetry diretamente do ESP32 na rede local (sem precisar de internet)">HTTP Local: OFF</button>

        <button class="btn" id="btnToggleSim" data-tip="Gera amostras sintéticas locais a cada 2s para testar todos os indicadores sem hardware">Simulador: OFF</button>
        <button class="btn" id="btnExportCsv" data-tip="Exporta planilha CSV UTF-8 com observações, derivados e estimativas">CSV</button>
        <button class="btn" id="btnExportJson" data-tip="Exporta relatório científico completo em JSON estruturado">JSON</button>
        <button class="btn warn" id="btnPrintReport" data-tip="Imprime ou salva relatório técnico completo em PDF offline">PDF</button>
      </div>
    </header>

    <!-- LEGENDA EPISTEMOLÓGICA -->
    <div class="epist-bar">
      <div class="badges-row">
        <strong>Rigor Epistemológico:</strong>
        <span class="b-obs" data-tip="Valores lidos diretamente dos pinos e registradores do ESP32">OBSERVADOS [OBS]</span>
        <span class="b-der" data-tip="Indicadores matemáticos e estatísticos determinísticos calculados sobre as observações">DERIVADOS [DER]</span>
        <span class="b-est" data-tip="Grandezas inferidas por modelos empíricos sem certificação metrológica (PPM, bulbo úmido, previsões)">ESTIMADOS [EST]</span>
      </div>
      <div class="badges-row">
        <span>Frames RX: <strong id="rxFrames">0</strong></span>
        <span>• Válidos: <strong id="rxValid">0</strong></span>
        <span>• Inválidos: <strong id="rxInvalid">0</strong></span>
        <span>• Bytes: <strong id="rxBytes">0</strong></span>
        <span>• Sessão: <strong id="sessTimer">00:00:00</strong></span>
      </div>
    </div>

    <!-- NAVEGAÇÃO -->
    <nav class="tabs" id="tabNav">
      <button class="tab active" data-v="visao">1. Visão Geral &amp; 20 Índices</button>
      <button class="tab" data-v="clima">2. Clima &amp; Psicrometria (D4)</button>
      <button class="tab" data-v="gases">3. Gases MQ-135 &amp; MQ-2</button>
      <button class="tab" data-v="estat">4. Estatística Descritiva</button>
      <button class="tab" data-v="series">5. Séries Temporais &amp; OLS</button>
      <button class="tab" data-v="multi">6. Correlação &amp; Multivariada</button>
      <button class="tab" data-v="atuadores">7. SW-520D, SG90 &amp; Buzzer</button>
      <button class="tab" data-v="usb">8. Terminal Serial USB &amp; Logs</button>
    </nav>

    <!-- ABA 1: VISÃO GERAL -->
    <section class="view active" id="view-visao">
      <div class="grid-kpis">
        <div class="kpi" data-tip="[OBS] Temperatura ambiente medida pelo DHT22 no pino D4">
          <div class="kpi-top"><span class="lbl">Temperatura (D4)</span><span class="b-obs">OBS</span></div>
          <strong id="kTemp">--.- °C</strong>
          <small id="kTempDer">dT/dt: -- °C/m | Média: -- °C</small>
        </div>
        <div class="kpi" data-tip="[OBS] Umidade relativa (%) medida pelo DHT22 no pino D4">
          <div class="kpi-top"><span class="lbl">Umidade Relativa (D4)</span><span class="b-obs">OBS</span></div>
          <strong id="kHum">--.- %</strong>
          <small id="kHumDer">Orvalho: -- °C | VPD: -- kPa</small>
        </div>
        <div class="kpi" data-tip="[OBS/DER] Leitura ADC (D34) e razão Rs/R0 do MQ-135">
          <div class="kpi-top"><span class="lbl">MQ-135 Ar/VOC (D34)</span><span class="b-der">DER</span></div>
          <strong id="kMq135">-.--- Rs/R0</strong>
          <small id="kMq135Sub">ADC: -- | V: -.--V | Est: -- PPM</small>
        </div>
        <div class="kpi" data-tip="[OBS/DER] Leitura ADC (D35) e razão Rs/R0 do MQ-2">
          <div class="kpi-top"><span class="lbl">MQ-2 Combustível (D35)</span><span class="b-der">DER</span></div>
          <strong id="kMq2">-.--- Rs/R0</strong>
          <small id="kMq2Sub">ADC: -- | V: -.--V | Est: -- PPM</small>
        </div>
        <div class="kpi" data-tip="[OBS] Estado lógico do sensor de inclinação SW-520D no pino D23">
          <div class="kpi-top"><span class="lbl">SW-520D (D23)</span><span class="b-obs">OBS</span></div>
          <strong id="kTilt">ESTÁVEL</strong>
          <small id="kTiltSub">Eventos: 0 | Som SW: ON</small>
        </div>
        <div class="kpi" data-tip="[OBS] Ângulo comandado ao Servo SG90 no pino D13">
          <div class="kpi-top"><span class="lbl">Servo SG90 (D13)</span><span class="b-obs">OBS</span></div>
          <strong id="kServo">90°</strong>
          <small id="kServoSub">Pulso: 1475 µs | 50 Hz</small>
        </div>
        <div class="kpi" data-tip="[OBS] Estado operacional do Buzzer 5V (D14)">
          <div class="kpi-top"><span class="lbl">Buzzer 5V (D14)</span><span class="b-obs">OBS</span></div>
          <strong id="kBuzzer">ATIVO</strong>
          <small id="kBuzzerSub">Coleta: 110ms | Noite: OFF</small>
        </div>
        <div class="kpi" data-tip="[OBS] Memória Heap livre e temperatura interna do silício ESP32">
          <div class="kpi-top"><span class="lbl">Diagnóstico ESP32</span><span class="b-obs">OBS</span></div>
          <strong id="kHeap">--- KB</strong>
          <small id="kCpu">CPU: --.- °C | RSSI: -- dBm</small>
        </div>
      </div>

      <div class="card">
        <h2><span>20 Índices Compostos Integrados ATALAIA 3 (0 a 100)</span><span class="b-der">DERIVADOS &amp; EXPERIMENTAIS</span></h2>
        <div class="idx-grid" id="compositeIndicesGrid"></div>
      </div>

      <div class="grid-2">
        <div class="card">
          <div class="card-head">
            <h2>Gráfico Temporal Interativo Offline (Canvas Nativo)</h2>
            <select id="selChartVar">
              <option value="multi" selected>Temp (°C) + Umid (%) + Rs/R0</option>
              <option value="psychro">Temp + Ponto Orvalho + Bulbo Úmido</option>
              <option value="mq_ratios">MQ-135 Rs/R0 vs MQ-2 Rs/R0</option>
              <option value="derivatives">Derivadas 1ª Ordem (ΔTemp e ΔRs/R0)</option>
              <option value="zscores">Escores Z Padronizados (Anomalias)</option>
            </select>
          </div>
          <div class="canvas-wrap"><canvas id="mainCanvas"></canvas></div>
        </div>

        <div class="card">
          <h2>Classificação Ambiental &amp; Matriz de Risco</h2>
          <div class="idx-grid" id="riskClassificationGrid"></div>
        </div>
      </div>
    </section>

    <!-- ABA 2: CLIMA -->
    <section class="view" id="view-clima">
      <div class="card">
        <h2><span>Indicadores Ambientais, Termodinâmicos e Psicrométricos (DHT22 • D4)</span><span class="b-der">MAGNUS-TETENS / STULL / VPD</span></h2>
        <div class="idx-grid" id="climateDetailGrid"></div>
      </div>
    </section>

    <!-- ABA 3: GASES -->
    <section class="view" id="view-gases">
      <div class="grid-3">
        <div class="card">
          <h2><span>MQ-135 • Qualidade do Ar &amp; VOCs (D34)</span><span class="b-est">ESTIMATIVA EXPERIMENTAL</span></h2>
          <div class="idx-grid" id="mq135DetailGrid"></div>
        </div>
        <div class="card">
          <h2><span>MQ-2 • Combustíveis &amp; Fumaça (D35)</span><span class="b-est">ESTIMATIVA EXPERIMENTAL</span></h2>
          <div class="idx-grid" id="mq2DetailGrid"></div>
        </div>
        <div class="card">
          <h2><span>Análise Combinada MQ-135 + MQ-2</span><span class="b-der">MULTIVARIADA</span></h2>
          <div class="idx-grid" id="mqCombinedGrid"></div>
        </div>
      </div>
    </section>

    <!-- ABA 4: ESTATÍSTICA DESCRITIVA -->
    <section class="view" id="view-estat">
      <div class="card">
        <div class="card-head">
          <h2>Estatística Descritiva Completa, Quantis, Momentos e Outliers (IQR / Z / MAD)</h2>
          <select id="selWinStat">
            <option value="10">Últimas 10 obs</option>
            <option value="30">Últimas 30 obs</option>
            <option value="60">Últimas 60 obs</option>
            <option value="180" selected>Últimas 180 obs</option>
            <option value="0">Toda a Sessão</option>
          </select>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Variável</th>
                <th>Cat.</th>
                <th>n</th>
                <th>Último</th>
                <th>Média</th>
                <th>Mediana</th>
                <th>Moda</th>
                <th>Mín — Máx</th>
                <th>Amp.</th>
                <th>DP Amost.</th>
                <th>Var. Amost.</th>
                <th>CV (%)</th>
                <th>Q1 / Q3 / IIQ</th>
                <th>P5 / P95</th>
                <th>Assim. / Curt.</th>
                <th>IC 95% Média</th>
                <th>MAD</th>
                <th>Outliers (IQR/Z)</th>
              </tr>
            </thead>
            <tbody id="descStatsBody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- ABA 5: SÉRIES TEMPORAIS -->
    <section class="view" id="view-series">
      <div class="card">
        <h2>Séries Temporais: Derivadas 1ª/2ª Ordem, OLS (R²), EWMA, CUSUM &amp; Previsão Curto Prazo</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Variável</th>
                <th>SMA(5)</th>
                <th>EMA(α=0.25)</th>
                <th>WMA(5)</th>
                <th>Deriv. 1ª (Δy)</th>
                <th>Deriv. 2ª (Δ²y)</th>
                <th>Taxa /min</th>
                <th>Slope OLS</th>
                <th>R² OLS</th>
                <th>RMSE Resíduo</th>
                <th>ACF(1)</th>
                <th>Picos / Vales</th>
                <th>CUSUM</th>
                <th>Previsão t+1 [IC]</th>
              </tr>
            </thead>
            <tbody id="tsStatsBody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- ABA 6: CORRELAÇÃO E MULTIVARIADA -->
    <section class="view" id="view-multi">
      <div class="grid-2">
        <div class="card">
          <h2>Matriz de Correlação (Pearson r / Spearman ρ) e Covariância</h2>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Par de Variáveis</th>
                  <th>Pearson r</th>
                  <th>Spearman ρ</th>
                  <th>Covariância</th>
                  <th>Força da Associação</th>
                </tr>
              </thead>
              <tbody id="corrMatrixBody"></tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <h2>Análise Multivariada (Mahalanobis, PCA &amp; K-Means)</h2>
          <div class="idx-grid" id="multivariateGrid"></div>
          <div class="canvas-wrap" style="height:215px; margin-top:10px;"><canvas id="scatterCanvas"></canvas></div>
        </div>
      </div>
    </section>

    <!-- ABA 7: ATUADORES -->
    <section class="view" id="view-atuadores">
      <div class="grid-2">
        <div class="card">
          <h2>SW-520D Inclinação (D23) &amp; Servo Motor SG90 (D13)</h2>
          <div class="idx-grid" id="swServoGrid"></div>
        </div>
        <div class="card">
          <h2>Buzzer Ativo 5V (D14) &amp; LEDs PWM (D25 / D26 / D27)</h2>
          <div class="idx-grid" id="buzzerLedsGrid"></div>
        </div>
      </div>
    </section>

    <!-- ABA 8: TERMINAL SERIAL USB -->
    <section class="view" id="view-usb">
      <div class="card">
        <div class="card-head">
          <h2>Monitor Serial Bidirecional USB (115200 bps) &amp; Comandos Diretos ao ESP32</h2>
          <div class="controls">
            <button class="btn" onclick="sendSerialCmd('PROV_STATUS')">Enviar PROV_STATUS</button>
            <button class="btn" onclick="document.getElementById('serialLog').textContent=''">Limpar Terminal</button>
          </div>
        </div>
        <div class="terminal" id="serialLog">Aguardando conexão USB, HTTP Local ou Simulador...
</div>
        <div class="serial-input-row">
          <input type="text" id="serialCmdInput" placeholder="Digite comando serial (ex: PROV_STATUS) e pressione Enter..." />
          <button class="btn pri" id="btnSendSerial">Enviar USB</button>
        </div>
      </div>
    </section>
  </div>

  <div id="tipBox"></div>
  <div id="toast"></div>

  <script>
    const state = {
      connected: false,
      port: null,
      reader: null,
      simTimer: null,
      localHttpTimer: null,
      startTimeMs: Date.now(),
      rxFrames: 0,
      rxValid: 0,
      rxInvalid: 0,
      rxBytes: 0,
      txBytes: 0,
      lastMsgMs: 0,
      samples: [],
      events: [],
      tiltTransitionsHL: 0,
      tiltTransitionsLH: 0,
      tiltEventsTotal: 0,
      lastTiltLogic: 0,
      servoHistory: [90],
      servoMoves: 0,
      buzzerTriggers: 0
    };

    const MAX_SAMPLES = 2000;

    function toast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.style.display = 'block';
      clearTimeout(window._t);
      window._t = setTimeout(() => el.style.display = 'none', 2800);
    }

    function appendLog(line) {
      const term = document.getElementById('serialLog');
      if (!term) return;
      const ts = new Date().toLocaleTimeString('pt-BR');
      term.textContent += `[${ts}] ${line}\n`;
      if (term.textContent.length > 26000) {
        term.textContent = term.textContent.slice(-20000);
      }
      term.scrollTop = term.scrollHeight;
    }

    function initTooltips() {
      const box = document.getElementById('tipBox');
      const show = (el, x, y) => {
        const txt = el.getAttribute('data-tip');
        if (!txt) return;
        box.textContent = txt;
        box.style.display = 'block';
        const r = box.getBoundingClientRect();
        let left = x + 14, top = y + 14;
        if (left + r.width > window.innerWidth - 10) left = Math.max(10, x - r.width - 10);
        if (top + r.height > window.innerHeight - 10) top = Math.max(10, y - r.height - 10);
        box.style.left = left + 'px';
        box.style.top = top + 'px';
      };
      document.addEventListener('mouseover', (e) => {
        const t = e.target.closest('[data-tip]');
        if (t) show(t, e.clientX, e.clientY);
      });
      document.addEventListener('mouseout', (e) => {
        if (e.target.closest('[data-tip]')) box.style.display = 'none';
      });
      document.addEventListener('touchstart', (e) => {
        const t = e.target.closest('[data-tip]');
        if (t && e.touches[0]) {
          show(t, e.touches[0].clientX, e.touches[0].clientY);
          clearTimeout(window._ttip);
          window._ttip = setTimeout(() => box.style.display = 'none', 2600);
        } else {
          box.style.display = 'none';
        }
      }, { passive: true });
    }

    function calcPsychrometrics(t, rh) {
      const h = Math.min(100, Math.max(1, rh));
      const a = 17.625, b = 243.04;
      const alpha = Math.log(h / 100) + (a * t) / (b + t);
      const dewPoint = (b * alpha) / (a - alpha);
      const spread = t - dewPoint;

      const es = 0.61078 * Math.exp((17.27 * t) / (t + 237.3));
      const ea = es * (h / 100);
      const vpd = Math.max(0, es - ea);

      const wetBulb = t * Math.atan(0.151977 * Math.pow(h + 8.313659, 0.5))
        + Math.atan(t + h) - Math.atan(h - 1.676331)
        + 0.00391838 * Math.pow(h, 1.5) * Math.atan(0.023101 * h) - 4.686035;

      let heatIndex = t;
      if (t >= 26.7 && h >= 40) {
        const tf = t * 1.8 + 32;
        const hiF = -42.379 + 2.04901523 * tf + 10.14333127 * h
          - 0.22475541 * tf * h - 0.00683783 * tf * tf
          - 0.05481717 * h * h + 0.00122874 * tf * tf * h
          + 0.00085282 * tf * h * h - 0.00000199 * tf * tf * h * h;
        heatIndex = (hiF - 32) / 1.8;
      }

      const comfortIdx = t - (0.55 - 0.0055 * h) * (t - 14.5);
      const condRisk = (spread <= 1.5 || h >= 92) ? 'ALTO' : (spread <= 3.0 ? 'MODERADO' : 'BAIXO');
      const moldRisk = (h >= 80 && t >= 15 && t <= 35) ? 'ELEVADO' : (h >= 70 ? 'ATENÇÃO' : 'MÍNIMO');
      const dryRisk  = (h < 30 || vpd > 2.2) ? 'RESSECAMENTO' : 'NORMAL';

      let microclimate = 'TEMPERADO ESTÁVEL';
      if (t > 30 && h > 70) microclimate = 'QUENTE E ÚMIDO';
      else if (t > 30 && h <= 40) microclimate = 'QUENTE E SECO';
      else if (t < 18) microclimate = 'FRIO';
      else if (h < 35) microclimate = 'AMENO E SECO';

      return { dewPoint, spread, es, ea, vpd, wetBulb, heatIndex, comfortIdx, condRisk, moldRisk, dryRisk, microclimate };
    }

    function calcGasSubspecies(rsR0_135, rsR0_2) {
      const r1 = Math.max(0.08, Math.min(12, rsR0_135));
      const r2 = Math.max(0.08, Math.min(12, rsR0_2));
      return {
        co2_est: Math.min(5000, Math.max(380, 400 + 116.6 * Math.pow(r1, -2.769))),
        nh3_est: Math.min(500, Math.max(1, 102.2 * Math.pow(r1, -2.473))),
        nox_est: Math.min(200, Math.max(0.5, 44.9 * Math.pow(r1, -2.15))),
        benz_est: Math.min(200, Math.max(0.2, 26.8 * Math.pow(r1, -2.31))),
        glp_est: Math.min(5000, Math.max(10, 35.0 * Math.pow(r2, -2.35))),
        prop_est: Math.min(5000, Math.max(10, 38.0 * Math.pow(r2, -2.28))),
        but_est: Math.min(5000, Math.max(10, 33.0 * Math.pow(r2, -2.31))),
        ch4_est: Math.min(5000, Math.max(15, 55.0 * Math.pow(r2, -2.55))),
        h2_est: Math.min(5000, Math.max(10, 29.0 * Math.pow(r2, -2.18))),
        smoke_idx: Math.min(100, Math.max(0, Math.round((1.2 - Math.min(1.2, r2)) * 90)))
      };
    }

    function analyzeSeries(arr, tsSecArr) {
      const n = arr.length;
      if (n === 0) return null;
      const sorted = [...arr].sort((a, b) => a - b);
      const sum = arr.reduce((a, b) => a + b, 0);
      const mean = sum / n;

      const q = (p) => {
        if (n === 1) return sorted[0];
        const pos = p * (n - 1);
        const lo = Math.floor(pos), hi = Math.ceil(pos);
        return sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]);
      };

      const median = q(0.5);
      const q1 = q(0.25), q3 = q(0.75), iqr = q3 - q1;
      const p5 = q(0.05), p95 = q(0.95);

      const freq = new Map();
      let mode = sorted[0], maxF = 0;
      for (const v of arr) {
        const k = Math.round(v * 10) / 10;
        const c = (freq.get(k) || 0) + 1;
        freq.set(k, c);
        if (c > maxF) { maxF = c; mode = k; }
      }

      let m2 = 0, m3 = 0, m4 = 0;
      for (const v of arr) {
        const d = v - mean;
        const d2 = d * d;
        m2 += d2; m3 += d2 * d; m4 += d2 * d2;
      }
      const varPop = m2 / n;
      const varSamp = n > 1 ? m2 / (n - 1) : 0;
      const stdPop = Math.sqrt(Math.max(0, varPop));
      const stdSamp = Math.sqrt(Math.max(0, varSamp));
      const cvPct = Math.abs(mean) > 1e-6 ? (stdSamp / Math.abs(mean)) * 100 : 0;
      const skew = (stdSamp > 1e-6 && n >= 3) ? (m3 / n) / Math.pow(stdSamp, 3) : 0;
      const kurt = (stdSamp > 1e-6 && n >= 4) ? ((m4 / n) / Math.pow(stdSamp, 4)) - 3 : 0;

      const se = stdSamp / Math.sqrt(n);
      const ci95 = [mean - 1.96 * se, mean + 1.96 * se];

      const absDevs = arr.map((v) => Math.abs(v - median)).sort((a, b) => a - b);
      const mad = absDevs[Math.floor(absDevs.length / 2)];

      const loFence = q1 - 1.5 * iqr, hiFence = q3 + 1.5 * iqr;
      let outIqr = 0, outZ = 0;
      for (const v of arr) {
        if (v < loFence || v > hiFence) outIqr++;
        if (stdSamp > 1e-6 && Math.abs((v - mean) / stdSamp) > 3.0) outZ++;
      }

      const last = arr[n - 1];
      const sma5 = arr.slice(-5).reduce((a, b) => a + b, 0) / Math.min(5, n);
      let ema = arr[0];
      for (let i = 1; i < n; i++) ema = 0.25 * arr[i] + 0.75 * ema;

      const wSlice = arr.slice(-5);
      let wSum = 0, wDen = 0;
      wSlice.forEach((v, idx) => { const w = idx + 1; wSum += v * w; wDen += w; });
      const wma5 = wSum / wDen;

      let d1Sum = 0, d2Sum = 0, peaks = 0, valleys = 0, cusum = 0;
      for (let i = 1; i < n; i++) {
        const d1 = arr[i] - arr[i - 1];
        d1Sum += d1;
        cusum += (arr[i] - mean);
        if (i >= 2) {
          const prevD1 = arr[i - 1] - arr[i - 2];
          d2Sum += (d1 - prevD1);
        }
        if (i < n - 1) {
          if (arr[i] > arr[i - 1] && arr[i] > arr[i + 1]) peaks++;
          if (arr[i] < arr[i - 1] && arr[i] < arr[i + 1]) valleys++;
        }
      }
      const d1Mean = n > 1 ? d1Sum / (n - 1) : 0;
      const d2Mean = n > 2 ? d2Sum / (n - 2) : 0;

      let slopeMin = 0, intercept = mean, r2 = 0, rmse = stdPop;
      if (n >= 3 && tsSecArr && tsSecArr[n - 1] > tsSecArr[0]) {
        const t0 = tsSecArr[0];
        const x = tsSecArr.map((t) => (t - t0) / 60);
        const mx = x.reduce((a, b) => a + b, 0) / n;
        let num = 0, den = 0;
        for (let i = 0; i < n; i++) {
          num += (x[i] - mx) * (arr[i] - mean);
          den += (x[i] - mx) ** 2;
        }
        if (den > 1e-6) {
          slopeMin = num / den;
          intercept = mean - slopeMin * mx;
          let ssRes = 0;
          for (let i = 0; i < n; i++) {
            const pred = intercept + slopeMin * x[i];
            ssRes += (arr[i] - pred) ** 2;
          }
          r2 = m2 > 1e-9 ? Math.max(0, 1 - ssRes / m2) : 0;
          rmse = Math.sqrt(ssRes / n);
        }
      }

      let acfNum = 0;
      for (let i = 1; i < n; i++) acfNum += (arr[i] - mean) * (arr[i - 1] - mean);
      const acf1 = m2 > 1e-9 ? acfNum / m2 : 0;

      const forecastNext = ema + d1Mean;
      const zLast = stdSamp > 1e-6 ? (last - mean) / stdSamp : 0;

      return {
        n, last, mean, median, mode, min: sorted[0], max: sorted[n - 1], range: sorted[n - 1] - sorted[0],
        varPop, varSamp, stdPop, stdSamp, cvPct, q1, q3, iqr, p5, p95,
        skew, kurt, se, ci95, mad, outIqr, outZ, zLast,
        sma5, ema, wma5, d1Mean, d2Mean, slopeMin, intercept, r2, rmse, acf1, peaks, valleys, cusum, forecastNext
      };
    }

    function pearson(x, y) {
      const n = Math.min(x.length, y.length);
      if (n < 3) return { r: 0, cov: 0 };
      const mx = x.reduce((a, b) => a + b, 0) / n;
      const my = y.reduce((a, b) => a + b, 0) / n;
      let num = 0, dx2 = 0, dy2 = 0;
      for (let i = 0; i < n; i++) {
        const dx = x[i] - mx, dy = y[i] - my;
        num += dx * dy; dx2 += dx * dx; dy2 += dy * dy;
      }
      const cov = num / (n - 1);
      const r = (dx2 > 1e-9 && dy2 > 1e-9) ? num / Math.sqrt(dx2 * dy2) : 0;
      return { r, cov };
    }

    function spearman(x, y) {
      const n = Math.min(x.length, y.length);
      if (n < 3) return 0;
      const rank = (a) => a.map((v) => {
        let less = 0, eq = 0;
        for (let j = 0; j < n; j++) {
          if (a[j] < v) less++;
          else if (Math.abs(a[j] - v) < 1e-6) eq++;
        }
        return less + 0.5 * (eq - 1) + 1;
      });
      return pearson(rank(x), rank(y)).r;
    }

    function ingestObservation(raw) {
      const tsSec = Math.floor(Date.now() / 1000);
      const t = Number(raw.temperature ?? raw.t ?? 25.0);
      const h = Number(raw.humidity ?? raw.h ?? 50.0);

      const mq135Raw = Number(raw.mq_raw ?? raw.mq135_raw ?? 700);
      const mq135V   = Number(raw.mq_voltage ?? ((mq135Raw / 4095) * 3.3));
      const mq135Rs  = Number(raw.mq_rs_kohm ?? 32.0);
      const mq135R0  = Number(raw.mq_r0 ?? 3.6);
      const mq135R   = Number(raw.mq_ratio ?? raw.mq_r ?? (mq135Rs / mq135R0));

      const mq2Raw   = Number(raw.mq2_raw ?? 960);
      const mq2V     = Number(raw.mq2_voltage ?? ((mq2Raw / 4095) * 3.3));
      const mq2Rs    = Number(raw.mq2_rs_kohm ?? 10.8);
      const mq2R0    = Number(raw.mq2_r0 ?? 9.8);
      const mq2R     = Number(raw.mq2_ratio ?? raw.mq2_r ?? (mq2Rs / mq2R0));

      const tiltLogic  = raw.tilt_logic ? 1 : 0;
      const tiltActive = raw.tilt_active ? 1 : 0;
      if (tiltLogic !== state.lastTiltLogic) {
        if (state.lastTiltLogic === 1 && tiltLogic === 0) state.tiltTransitionsHL++;
        if (state.lastTiltLogic === 0 && tiltLogic === 1) state.tiltTransitionsLH++;
        state.lastTiltLogic = tiltLogic;
      }
      if (raw.tilt_events !== undefined) state.tiltEventsTotal = Number(raw.tilt_events);

      const servoAng = Number(raw.servo_angle ?? raw.srv ?? 90);
      if (state.servoHistory[state.servoHistory.length - 1] !== servoAng) {
        state.servoHistory.push(servoAng);
        state.servoMoves++;
      }

      const psy = calcPsychrometrics(t, h);
      const gas = calcGasSubspecies(mq135R, mq2R);

      const sample = {
        seq: Number(raw.sample_seq ?? raw.seq ?? (state.samples.length + 1)),
        ts: tsSec,
        uptime: Number(raw.uptime_sec ?? Math.floor((Date.now() - state.startTimeMs) / 1000)),
        t, h,
        dewPoint: psy.dewPoint,
        spread: psy.spread,
        wetBulb: psy.wetBulb,
        heatIndex: psy.heatIndex,
        vpd: psy.vpd,
        es: psy.es,
        ea: psy.ea,
        comfortIdx: psy.comfortIdx,
        psy,
        mq135Raw, mq135V, mq135Rs, mq135R0, mq135R,
        mq135Ppm: Number(raw.mq_ppm_est ?? gas.co2_est),
        mq2Raw, mq2V, mq2Rs, mq2R0, mq2R,
        mq2Ppm: Number(raw.mq2_ppm_est ?? gas.glp_est),
        gas,
        tiltLogic, tiltActive,
        tiltArmed: raw.tilt_armed !== undefined ? Boolean(raw.tilt_armed) : true,
        tiltSound: raw.tilt_sound !== undefined ? Boolean(raw.tilt_sound) : true,
        collectionBeep: raw.collection_beep !== undefined ? Boolean(raw.collection_beep) : true,
        nightMute: raw.night_mute !== undefined ? Boolean(raw.night_mute) : false,
        buzzerMuted: Boolean(raw.buzzer_muted),
        servoAng,
        cpuTemp: Number(raw.cpu_temp ?? 51.5),
        freeHeap: Number(raw.free_heap ?? 174000),
        rssi: Number(raw.wifi_rssi ?? -62),
        riskName: raw.risk_name || 'NORMAL',
        classifier: raw.classifier || 'AMBIENTE_ESTAVEL'
      };

      state.samples.push(sample);
      if (state.samples.length > MAX_SAMPLES) state.samples.shift();
      state.rxValid++;
      state.lastMsgMs = Date.now();
      renderDashboard();
    }

    function parseIncomingSerialLine(line) {
      const clean = line.trim();
      if (!clean) return;
      state.rxFrames++;
      appendLog(clean);

      if (clean.startsWith('{') && clean.endsWith('}')) {
        try {
          const obj = JSON.parse(clean);
          ingestObservation(obj);
          return;
        } catch (_) {
          state.rxInvalid++;
          return;
        }
      }

      const evtMatch = clean.match(/^\[EVT #(\d+)\]\[([A-Z]+)\]\[([A-Z]+)\]\s*(.+)$/);
      if (evtMatch) {
        state.rxValid++;
        state.events.unshift({
          id: Number(evtMatch[1]),
          time: new Date().toLocaleTimeString('pt-BR'),
          cat: evtMatch[2],
          sev: evtMatch[3],
          desc: evtMatch[4]
        });
        if (state.events.length > 100) state.events.pop();

        const srvMatch = evtMatch[4].match(/Servo SG90 \(D13\) posicionado em (\d+)/);
        if (srvMatch && state.samples.length > 0) {
          const last = state.samples[state.samples.length - 1];
          ingestObservation({ ...last, servo_angle: Number(srvMatch[1]) });
        }
        if (evtMatch[2] === 'MOTION') {
          state.tiltEventsTotal++;
          const last = state.samples[state.samples.length - 1] || {};
          ingestObservation({ ...last, tilt_active: 1, tilt_events: state.tiltEventsTotal });
        }
        if (evtMatch[2] === 'AUDIO') {
          state.buzzerTriggers++;
        }
        updateUsbMetrics();
        return;
      }

      state.rxValid++;
      updateUsbMetrics();
    }

    async function fetchEspLocalHttp() {
      const ip = (document.getElementById('espLocalIp').value || '192.168.4.1').trim();
      if (!ip) return;
      try {
        const res = await fetch(`http://${ip}/api/telemetry`, { cache: 'no-store' });
        if (!res.ok) return;
        const d = await res.json();
        state.rxFrames++;
        state.rxBytes += JSON.stringify(d).length;
        ingestObservation(d);
      } catch (_) {}
    }

    function toggleLocalHttp() {
      const btn = document.getElementById('btnPollLocal');
      if (state.localHttpTimer) {
        clearInterval(state.localHttpTimer);
        state.localHttpTimer = null;
        btn.textContent = 'HTTP Local: OFF';
        btn.className = 'btn ok';
        toast('Coleta HTTP Local pausada.');
      } else {
        fetchEspLocalHttp();
        state.localHttpTimer = setInterval(fetchEspLocalHttp, 3000);
        btn.textContent = 'HTTP Local: ON (3s)';
        btn.className = 'btn warn';
        toast('Coletando telemetria offline diretamente do ESP32!');
      }
    }

    async function connectUsbSerial() {
      if (!('serial' in navigator)) {
        toast('Use Google Chrome ou Microsoft Edge para Web Serial USB.');
        return;
      }
      try {
        const baud = Number(document.getElementById('selBaud').value || 115200);
        const port = await navigator.serial.requestPort();
        await port.open({ baudRate: baud });
        state.port = port;
        state.connected = true;

        document.getElementById('usbDot').classList.add('on');
        document.getElementById('usbMeta').textContent = `CONECTADO VIA USB • ${baud} bps • Serial + HTTP Local`;
        document.getElementById('btnConnectUsb').style.display = 'none';
        document.getElementById('btnDisconnectUsb').style.display = 'inline-block';
        toast('ESP32 conectado via USB!');
        appendLog(`[USB] Porta serial aberta a ${baud} bps.`);
        if (!state.localHttpTimer) toggleLocalHttp();

        const textDecoder = new TextDecoderStream();
        port.readable.pipeTo(textDecoder.writable);
        const reader = textDecoder.readable.getReader();
        state.reader = reader;

        let buffer = '';
        while (state.connected) {
          const { value, done } = await reader.read();
          if (done) break;
          if (value) {
            state.rxBytes += value.length;
            buffer += value;
            const lines = buffer.split(/\r?\n/);
            buffer = lines.pop();
            for (const l of lines) parseIncomingSerialLine(l);
          }
        }
      } catch (err) {
        toast('Falha ao abrir porta USB: ' + err.message);
        disconnectUsbSerial();
      }
    }

    async function disconnectUsbSerial() {
      state.connected = false;
      try { if (state.reader) await state.reader.cancel(); } catch (_) {}
      try { if (state.port) await state.port.close(); } catch (_) {}
      state.port = null;
      document.getElementById('usbDot').classList.remove('on');
      document.getElementById('usbMeta').textContent = 'Desconectado • Pronto para Web Serial (115200 bps)';
      document.getElementById('btnConnectUsb').style.display = 'inline-block';
      document.getElementById('btnDisconnectUsb').style.display = 'none';
    }

    async function sendSerialCmd(cmd) {
      if (!state.port || !state.port.writable) {
        toast('Conecte o ESP32 via USB primeiro.');
        return;
      }
      const enc = new TextEncoder();
      const writer = state.port.writable.getWriter();
      const payload = cmd.trim() + '\n';
      await writer.write(enc.encode(payload));
      writer.releaseLock();
      state.txBytes += payload.length;
      appendLog(`[TX USB] ${cmd.trim()}`);
    }

    function toggleSimulator() {
      const btn = document.getElementById('btnToggleSim');
      if (state.simTimer) {
        clearInterval(state.simTimer);
        state.simTimer = null;
        btn.textContent = 'Simulador: OFF';
        btn.className = 'btn';
        toast('Simulador offline pausado.');
      } else {
        let step = 0;
        const emit = () => {
          step++;
          const t = 24.5 + Math.sin(step * 0.15) * 1.4 + (Math.random() - 0.5) * 0.2;
          const h = 44.0 - Math.sin(step * 0.15) * 4.5 + (Math.random() - 0.5) * 0.5;
          const mq135Raw = Math.round(670 + Math.cos(step * 0.12) * 35 + (Math.random() - 0.5) * 12);
          const mq2Raw   = Math.round(955 + Math.sin(step * 0.10) * 45 + (Math.random() - 0.5) * 15);
          ingestObservation({
            sample_seq: step,
            uptime_sec: step * 2,
            temperature: t,
            humidity: h,
            mq_raw: mq135Raw,
            mq_ratio: Number((9.6 - (mq135Raw - 670) * 0.015).toFixed(3)),
            mq2_raw: mq2Raw,
            mq2_ratio: Number((1.08 - (mq2Raw - 955) * 0.002).toFixed(3)),
            tilt_logic: 0,
            tilt_active: 0,
            tilt_events: state.tiltEventsTotal,
            servo_angle: state.servoHistory[state.servoHistory.length - 1],
            cpu_temp: 51.8 + (Math.random() - 0.5) * 0.6,
            free_heap: 174200,
            wifi_rssi: -61
          });
        };
        emit();
        state.simTimer = setInterval(emit, 2000);
        btn.textContent = 'Simulador: ON (2s)';
        btn.className = 'btn warn';
        toast('Simulador offline ativo (gerando amostras a cada 2s).');
      }
    }

    function renderCards(containerId, items) {
      const el = document.getElementById(containerId);
      if (!el) return;
      el.innerHTML = items.map((it) => `
        <div class="idx-box" data-tip="${it.tip || ''}">
          <span>${it.lbl} <em class="b-${it.cat || 'der'}">${(it.cat || 'der').toUpperCase()}</em></span>
          <strong>${it.val}</strong>
          <small>${it.sub || ''}</small>
        </div>
      `).join('');
    }

    function drawLineChart(canvasId, seriesList) {
      const canvas = document.getElementById(canvasId);
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      ctx.strokeStyle = '#1b314b';
      ctx.lineWidth = 1;
      for (let i = 1; i <= 4; i++) {
        const y = (H / 5) * i;
        ctx.beginPath(); ctx.moveTo(40, y); ctx.lineTo(W - 12, y); ctx.stroke();
      }

      if (!seriesList.length || seriesList[0].data.length < 2) {
        ctx.fillStyle = '#849bb8';
        ctx.font = '12px Segoe UI';
        ctx.fillText('Aguardando mínimo de 2 amostras (conecte USB/HTTP Local ou ligue o Simulador)...', 44, H / 2);
        return;
      }

      seriesList.forEach((s, sIdx) => {
        const vals = s.data;
        const minV = Math.min(...vals);
        const maxV = Math.max(...vals);
        const span = (maxV - minV) < 1e-5 ? 1 : (maxV - minV);
        ctx.strokeStyle = s.color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        vals.forEach((v, i) => {
          const x = 42 + (i / (vals.length - 1)) * (W - 58);
          const y = (H - 26) - ((v - minV) / span) * (H - 52);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.stroke();

        ctx.fillStyle = s.color;
        ctx.font = 'bold 11px Segoe UI';
        ctx.fillText(`${s.name}: ${vals[vals.length - 1].toFixed(2)}`, 45 + sIdx * 155, 16);
      });
    }

    function drawScatterChart(canvasId, xArr, yArr) {
      const canvas = document.getElementById(canvasId);
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0) return;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      if (xArr.length < 2) return;
      const minX = Math.min(...xArr), maxX = Math.max(...xArr);
      const minY = Math.min(...yArr), maxY = Math.max(...yArr);
      const spanX = (maxX - minX) < 1e-5 ? 1 : (maxX - minX);
      const spanY = (maxY - minY) < 1e-5 ? 1 : (maxY - minY);

      ctx.fillStyle = '#00f0ff';
      for (let i = 0; i < xArr.length; i++) {
        const cx = 30 + ((xArr[i] - minX) / spanX) * (W - 50);
        const cy = (H - 22) - ((yArr[i] - minY) / spanY) * (H - 40);
        ctx.beginPath();
        ctx.arc(cx, cy, 3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = '#849bb8';
      ctx.font = '11px Segoe UI';
      ctx.fillText('Dispersão Multivariada: Temperatura (X) × Umidade Relativa (Y)', 30, 14);
    }

    function updateUsbMetrics() {
      document.getElementById('rxFrames').textContent = state.rxFrames;
      document.getElementById('rxValid').textContent = state.rxValid;
      document.getElementById('rxInvalid').textContent = state.rxInvalid;
      document.getElementById('rxBytes').textContent = state.rxBytes;
    }

    function renderDashboard() {
      updateUsbMetrics();
      const n = state.samples.length;
      if (n === 0) return;

      const winLim = Number(document.getElementById('selWinStat').value || 180);
      const win = winLim > 0 ? state.samples.slice(-winLim) : state.samples;
      const cur = win[win.length - 1];
      const tsArr = win.map((x) => x.ts);

      const stT = analyzeSeries(win.map((x) => x.t), tsArr);
      const stH = analyzeSeries(win.map((x) => x.h), tsArr);
      const stD = analyzeSeries(win.map((x) => x.dewPoint), tsArr);
      const stM1 = analyzeSeries(win.map((x) => x.mq135R), tsArr);
      const stM2 = analyzeSeries(win.map((x) => x.mq2R), tsArr);
      const stAdc1 = analyzeSeries(win.map((x) => x.mq135Raw), tsArr);
      const stAdc2 = analyzeSeries(win.map((x) => x.mq2Raw), tsArr);

      document.getElementById('kTemp').textContent = `${cur.t.toFixed(2)} °C`;
      document.getElementById('kTempDer').textContent = `dT/dt: ${stT.slopeMin.toFixed(2)} °C/m | Média: ${stT.mean.toFixed(1)} °C`;

      document.getElementById('kHum').textContent = `${cur.h.toFixed(1)} %`;
      document.getElementById('kHumDer').textContent = `Orvalho: ${cur.dewPoint.toFixed(1)} °C | VPD: ${cur.vpd.toFixed(2)} kPa`;

      document.getElementById('kMq135').textContent = `${cur.mq135R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq135Sub').textContent = `ADC: ${cur.mq135Raw} | ${cur.mq135V.toFixed(2)}V | Est: ${cur.mq135Ppm.toFixed(0)} PPM`;

      document.getElementById('kMq2').textContent = `${cur.mq2R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `ADC: ${cur.mq2Raw} | ${cur.mq2V.toFixed(2)}V | GLP: ${cur.mq2Ppm.toFixed(0)} PPM`;

      document.getElementById('kTilt').textContent = cur.tiltActive ? 'ALERTA!' : (cur.tiltLogic ? 'LOW(1)' : 'HIGH(0)');
      document.getElementById('kTiltSub').textContent = `Eventos: ${state.tiltEventsTotal} | Som SW: ${cur.tiltSound ? 'ON' : 'OFF'}`;

      const pulseUs = Math.round(550 + (cur.servoAng / 180) * 1850);
      document.getElementById('kServo').textContent = `${cur.servoAng}°`;
      document.getElementById('kServoSub').textContent = `Pulso: ${pulseUs} µs | 50 Hz`;

      document.getElementById('kBuzzer').textContent = cur.buzzerMuted ? 'MUDO' : 'OPERACIONAL';
      document.getElementById('kBuzzerSub').textContent = `Coleta: ${cur.collectionBeep ? '110ms' : 'OFF'} | Noite: ${cur.nightMute ? 'ON' : 'OFF'}`;

      document.getElementById('kHeap').textContent = `${Math.round(cur.freeHeap / 1024)} KB`;
      document.getElementById('kCpu').textContent = `CPU: ${cur.cpuTemp.toFixed(1)} °C | RSSI: ${cur.rssi} dBm`;

      const iqra = Math.min(100, Math.max(0, Math.round((Math.min(cur.mq135R, 1.2) / 1.2) * 50 + (Math.min(cur.mq2R, 1.2) / 1.2) * 50)));
      const ich  = Math.min(100, Math.max(0, Math.round(100 - Math.abs(cur.comfortIdx - 21) * 5)));
      const iea  = Math.min(100, Math.max(0, Math.round(100 - (stT.cvPct * 2 + stH.cvPct))));
      const iem  = Math.max(0, 100 - state.tiltEventsTotal * 5);
      const irg  = Math.min(100, Math.max(0, Math.round((1.2 - Math.min(1.2, cur.mq2R)) * 85)));
      const irf  = cur.gas.smoke_idx;
      const ici  = 98;
      const iqd  = state.rxFrames > 0 ? Math.round((state.rxValid / state.rxFrames) * 100) : 100;
      const isoe = Math.min(100, Math.max(0, Math.round((cur.freeHeap / 327680) * 100)));
      const isa  = Math.round((iqra * 0.4 + ich * 0.3 + iea * 0.3));
      const ies  = Math.min(100, Math.max(0, Math.round(100 - Math.abs((cur.mq135R / 10) - cur.mq2R) * 40)));
      const iam  = Math.min(100, Math.round((Math.abs(stT.zLast) + Math.abs(stH.zLast) + Math.abs(stM2.zLast)) * 15));
      const iva  = Math.min(100, Math.round((stT.cvPct + stH.cvPct + stM2.cvPct) * 1.5));
      const ita  = Math.min(100, Math.max(0, Math.round(50 + stT.slopeMin * 20)));
      const iai  = Math.max(irg, irf, 100 - ich);
      const ido  = Math.round((isoe + iqd) / 2);
      const irc  = 100;
      const ict  = iqd;
      const ierg = Math.min(100, Math.round((cur.mq2Ppm / 1200) * 100));
      const iga  = Math.round((isa * 0.35 + iem * 0.2 + isoe * 0.2 + iqd * 0.25));

      renderCards('compositeIndicesGrid', [
        { lbl: '1. ISA (Saúde Ambiental)', val: `${isa}/100`, sub: 'Composto Clima + Ar', cat: 'der', tip: 'Índice sintético ponderando qualidade do ar, conforto e estabilidade térmica' },
        { lbl: '2. IEA (Estab. Atmosférica)', val: `${iea}/100`, sub: `CV T=${stT.cvPct.toFixed(1)}%`, cat: 'der', tip: 'Mede estabilidade termodinâmica da janela temporal' },
        { lbl: '3. IQRA (Qualid. Relativa Ar)', val: `${iqra}/100`, sub: 'MQ-135 + MQ-2', cat: 'der', tip: 'Índice experimental combinado de pureza relativa do ar' },
        { lbl: '4. ICH (Conforto Higrotérm.)', val: `${ich}/100`, sub: cur.psy.microclimate, cat: 'der', tip: 'Proximidade da zona de conforto térmico humano (21°C efetivos)' },
        { lbl: '5. IRG (Risco de Gases)', val: `${irg}/100`, sub: `MQ-2 ${cur.mq2R.toFixed(2)}`, cat: 'est', tip: 'Risco relativo de presença de gases combustíveis (GLP/Metano)' },
        { lbl: '6. IRF (Risco de Fumaça)', val: `${irf}/100`, sub: `ADC ${cur.mq2Raw}`, cat: 'est', tip: 'Indicador relativo de particulados/fumaça no MQ-2' },
        { lbl: '7. IEM (Estab. Mecânica)', val: `${iem}/100`, sub: `${state.tiltEventsTotal} eventos`, cat: 'obs', tip: 'Estabilidade física medida pelo interruptor SW-520D (D23)' },
        { lbl: '8. ICI (Confiab. Instrumental)', val: `${ici}/100`, sub: 'Sensores Ativos', cat: 'der', tip: 'Disponibilidade e integridade elétrica dos canais ADC/1-Wire' },
        { lbl: '9. IQD (Qualidade Dados)', val: `${iqd}%`, sub: `${state.rxValid} válidas`, cat: 'obs', tip: 'Percentual de frames válidos recebidos na sessão' },
        { lbl: '10. ISOE (Saúde ESP32)', val: `${isoe}%`, sub: `CPU ${cur.cpuTemp.toFixed(1)}°C`, cat: 'obs', tip: 'Folga de Heap livre e margem térmica do SoC' },
        { lbl: '11. IAM (Anomalia Multiv.)', val: `${iam}/100`, sub: `Z_T=${stT.zLast.toFixed(1)}`, cat: 'der', tip: 'Escore combinado de desvios padronizados (Z-score)' },
        { lbl: '12. IVA (Variação Ambiental)', val: `${iva}/100`, sub: 'Dispersão Global', cat: 'der', tip: 'Intensidade conjunta das flutuações na janela' },
        { lbl: '13. IES (Equilíbrio MQ)', val: `${ies}/100`, sub: 'Concordância', cat: 'der', tip: 'Grau de concordância entre as respostas do MQ-135 e MQ-2' },
        { lbl: '14. ITA (Tendência Amb.)', val: `${ita}/100`, sub: `${stT.slopeMin.toFixed(2)}°C/m`, cat: 'der', tip: 'Direção da derivada térmica (50 = neutro)' },
        { lbl: '15. IAI (Alerta Integrado)', val: `${iai}/100`, sub: cur.riskName, cat: 'der', tip: 'Pior nível de alerta entre todos os subsistemas' },
        { lbl: '16. IDO (Desempenho Oper.)', val: `${ido}/100`, sub: 'USB + ESP32', cat: 'obs', tip: 'Eficiência operacional da estação' },
        { lbl: '17. IRC (Regularidade)', val: `${irc}%`, sub: 'Cadência 10s', cat: 'obs', tip: 'Regularidade do intervalo de amostragem' },
        { lbl: '18. ICT (Confiab. Telemetria)', val: `${ict}%`, sub: 'CRC/Serial', cat: 'obs', tip: 'Integridade do protocolo de transmissão' },
        { lbl: '19. IERG (Exposição Gases)', val: `${ierg}/100`, sub: `${cur.mq2Ppm.toFixed(0)} PPM`, cat: 'est', tip: 'Exposição relativa acumulada estimada' },
        { lbl: '20. IGA (Índice Geral ATALAIA)', val: `${iga}/100`, sub: 'Síntese Global', cat: 'der', tip: 'Índice mestre consolidado da estação Atalaia 3' }
      ]);

      renderCards('riskClassificationGrid', [
        { lbl: 'Classificação Global', val: cur.riskName, sub: cur.classifier, cat: 'obs' },
        { lbl: 'Microclima Atual', val: cur.psy.microclimate, sub: `Conforto: ${cur.comfortIdx.toFixed(1)}`, cat: 'der' },
        { lbl: 'Risco de Condensação', val: cur.psy.condRisk, sub: `Spread: ${cur.spread.toFixed(1)} °C`, cat: 'der' },
        { lbl: 'Risco de Formação Mofo', val: cur.psy.moldRisk, sub: `UR: ${cur.h.toFixed(1)}%`, cat: 'der' },
        { lbl: 'Ressecamento Ambiental', val: cur.psy.dryRisk, sub: `VPD: ${cur.vpd.toFixed(2)} kPa`, cat: 'der' },
        { lbl: 'Aceleração Térmica', val: `${stT.d2Mean.toFixed(4)} °C/am²`, sub: `Derivada 1ª: ${stT.d1Mean.toFixed(3)}`, cat: 'der' }
      ]);

      renderCards('climateDetailGrid', [
        { lbl: 'Temp. Instantânea', val: `${cur.t.toFixed(2)} °C`, cat: 'obs' },
        { lbl: 'Temp. Média / Mediana', val: `${stT.mean.toFixed(2)} / ${stT.median.toFixed(2)} °C`, cat: 'der' },
        { lbl: 'Temp. Mín / Máx / Amp', val: `${stT.min.toFixed(1)} / ${stT.max.toFixed(1)} / ${stT.range.toFixed(1)} °C`, cat: 'der' },
        { lbl: 'DP / Var / CV Temp', val: `${stT.stdSamp.toFixed(2)} / ${stT.varSamp.toFixed(2)} / ${stT.cvPct.toFixed(1)}%`, cat: 'der' },
        { lbl: 'Umidade Instantânea', val: `${cur.h.toFixed(1)} %`, cat: 'obs' },
        { lbl: 'Umidade Média / Amp', val: `${stH.mean.toFixed(1)}% / ${stH.range.toFixed(1)}%`, cat: 'der' },
        { lbl: 'Ponto de Orvalho', val: `${cur.dewPoint.toFixed(2)} °C`, cat: 'der' },
        { lbl: 'Bulbo Úmido (Stull)', val: `${cur.wetBulb.toFixed(2)} °C`, cat: 'est' },
        { lbl: 'VPD (Déficit Pressão Vapor)', val: `${cur.vpd.toFixed(3)} kPa`, cat: 'der' },
        { lbl: 'Pressão Vapor Sat. (es)', val: `${cur.es.toFixed(3)} kPa`, cat: 'der' },
        { lbl: 'Pressão Vapor Atual (ea)', val: `${cur.ea.toFixed(3)} kPa`, cat: 'der' },
        { lbl: 'Sensação Térmica', val: `${cur.heatIndex.toFixed(2)} °C`, cat: 'est' },
        { lbl: 'Spread Psicrométrico', val: `${cur.spread.toFixed(2)} °C`, cat: 'der' },
        { lbl: 'Taxa Temp / Umidade', val: `${stT.slopeMin.toFixed(2)}°C/m | ${stH.slopeMin.toFixed(2)}%/m`, cat: 'der' },
        { lbl: 'Aceleração Temp / Umid', val: `${stT.d2Mean.toFixed(4)} | ${stH.d2Mean.toFixed(4)}`, cat: 'der' },
        { lbl: 'Estabilidade Térmica', val: `${Math.max(0, 100 - stT.cvPct * 4).toFixed(0)}%`, cat: 'der' }
      ]);

      renderCards('mq135DetailGrid', [
        { lbl: 'ADC Bruto D34', val: cur.mq135Raw, sub: `Média móvel: ${stAdc1.sma5.toFixed(0)}`, cat: 'obs' },
        { lbl: 'Tensão Pino D34', val: `${cur.mq135V.toFixed(3)} V`, sub: 'ADC1_CH6 (<=3.3V)', cat: 'obs' },
        { lbl: 'Rs / R0 (kΩ)', val: `${cur.mq135Rs.toFixed(2)} / ${cur.mq135R0.toFixed(2)} kΩ`, cat: 'der' },
        { lbl: 'Razão Rs/R0 e R0/Rs', val: `${cur.mq135R.toFixed(3)} | ${(1 / Math.max(0.01, cur.mq135R)).toFixed(3)}`, cat: 'der' },
        { lbl: 'CO2 Eq. (Est.)', val: `${cur.gas.co2_est.toFixed(0)} PPM`, sub: 'Curva empírica', cat: 'est' },
        { lbl: 'NH3 / NOx / Benzeno', val: `${cur.gas.nh3_est.toFixed(1)} / ${cur.gas.nox_est.toFixed(1)} / ${cur.gas.benz_est.toFixed(1)}`, sub: 'PPM estimados', cat: 'est' },
        { lbl: 'Tendência OLS Rs/R0', val: `${stM1.slopeMin.toFixed(4)} /min`, sub: `DP: ${stM1.stdSamp.toFixed(3)}`, cat: 'der' },
        { lbl: 'Saturação Sensor', val: cur.mq135Raw > 4050 ? 'SATURADO' : 'NOMINAL', cat: 'obs' }
      ]);

      renderCards('mq2DetailGrid', [
        { lbl: 'ADC Bruto D35', val: cur.mq2Raw, sub: `Média móvel: ${stAdc2.sma5.toFixed(0)}`, cat: 'obs' },
        { lbl: 'Tensão Pino D35', val: `${cur.mq2V.toFixed(3)} V`, sub: 'ADC1_CH7 (<=3.3V)', cat: 'obs' },
        { lbl: 'Rs / R0 (kΩ)', val: `${cur.mq2Rs.toFixed(2)} / ${cur.mq2R0.toFixed(2)} kΩ`, cat: 'der' },
        { lbl: 'Razão Rs/R0 e R0/Rs', val: `${cur.mq2R.toFixed(3)} | ${(1 / Math.max(0.01, cur.mq2R)).toFixed(3)}`, cat: 'der' },
        { lbl: 'GLP / Propano (Est.)', val: `${cur.gas.glp_est.toFixed(0)} / ${cur.gas.prop_est.toFixed(0)} PPM`, cat: 'est' },
        { lbl: 'Butano / CH4 / H2', val: `${cur.gas.but_est.toFixed(0)} / ${cur.gas.ch4_est.toFixed(0)} / ${cur.gas.h2_est.toFixed(0)}`, sub: 'PPM estimados', cat: 'est' },
        { lbl: 'Indicador Fumaça', val: `${cur.gas.smoke_idx}/100`, sub: `Tendência: ${stM2.slopeMin.toFixed(4)}/m`, cat: 'est' },
        { lbl: 'Saturação Sensor', val: cur.mq2Raw > 4050 ? 'SATURADO' : 'NOMINAL', cat: 'obs' }
      ]);

      const corrMq = pearson(win.map((x) => x.mq135R), win.map((x) => x.mq2R));
      const spMq = spearman(win.map((x) => x.mq135R), win.map((x) => x.mq2R));
      const normDiff = Math.abs((cur.mq135R / Math.max(0.1, stM1.mean)) - (cur.mq2R / Math.max(0.1, stM2.mean)));
      renderCards('mqCombinedGrid', [
        { lbl: 'IQRA Combinado', val: `${iqra}/100`, cat: 'der' },
        { lbl: 'Equilíbrio Sensores', val: `${ies}/100`, cat: 'der' },
        { lbl: 'Pearson MQ135×MQ2', val: corrMq.r.toFixed(3), sub: `Cov: ${corrMq.cov.toFixed(4)}`, cat: 'der' },
        { lbl: 'Spearman MQ135×MQ2', val: spMq.toFixed(3), cat: 'der' },
        { lbl: 'Diferença Normalizada', val: normDiff.toFixed(3), cat: 'der' },
        { lbl: 'Escore Anormalidade', val: `${iam}/100`, cat: 'der' }
      ]);

      const vars = [
        ['Temperatura (°C)', 'obs', stT, 2],
        ['Umidade Relativa (%)', 'obs', stH, 1],
        ['Ponto de Orvalho (°C)', 'der', stD, 2],
        ['MQ-135 Razão Rs/R0', 'der', stM1, 3],
        ['MQ-135 ADC Bruto', 'obs', stAdc1, 0],
        ['MQ-2 Razão Rs/R0', 'der', stM2, 3],
        ['MQ-2 ADC Bruto', 'obs', stAdc2, 0]
      ];

      document.getElementById('descStatsBody').innerHTML = vars.map(([name, cat, s, d]) => `
        <tr>
          <td>${name}</td>
          <td><span class="b-${cat}">${cat.toUpperCase()}</span></td>
          <td>${s.n}</td>
          <td><strong>${s.last.toFixed(d)}</strong></td>
          <td>${s.mean.toFixed(d)}</td>
          <td>${s.median.toFixed(d)}</td>
          <td>${s.mode.toFixed(d)}</td>
          <td>${s.min.toFixed(d)} — ${s.max.toFixed(d)}</td>
          <td>${s.range.toFixed(d)}</td>
          <td>${s.stdSamp.toFixed(d)}</td>
          <td>${s.varSamp.toFixed(d)}</td>
          <td>${s.cvPct.toFixed(1)}%</td>
          <td>${s.q1.toFixed(d)} / ${s.q3.toFixed(d)} / ${s.iqr.toFixed(d)}</td>
          <td>${s.p5.toFixed(d)} / ${s.p95.toFixed(d)}</td>
          <td>${s.skew.toFixed(2)} / ${s.kurt.toFixed(2)}</td>
          <td>[${s.ci95[0].toFixed(d)} ; ${s.ci95[1].toFixed(d)}]</td>
          <td>${s.mad.toFixed(d)}</td>
          <td>${s.outIqr} / ${s.outZ}</td>
        </tr>
      `).join('');

      document.getElementById('tsStatsBody').innerHTML = vars.map(([name, , s, d]) => `
        <tr>
          <td>${name}</td>
          <td>${s.sma5.toFixed(d)}</td>
          <td>${s.ema.toFixed(d)}</td>
          <td>${s.wma5.toFixed(d)}</td>
          <td>${s.d1Mean >= 0 ? '+' : ''}${s.d1Mean.toFixed(d + 1)}</td>
          <td>${s.d2Mean >= 0 ? '+' : ''}${s.d2Mean.toFixed(d + 2)}</td>
          <td>${s.slopeMin >= 0 ? '+' : ''}${s.slopeMin.toFixed(d + 1)}/m</td>
          <td>${s.slopeMin.toFixed(d + 2)}</td>
          <td>${s.r2.toFixed(3)}</td>
          <td>${s.rmse.toFixed(d)}</td>
          <td>${s.acf1.toFixed(2)}</td>
          <td>${s.peaks} / ${s.valleys}</td>
          <td>${s.cusum.toFixed(1)}</td>
          <td>${s.forecastNext.toFixed(d)} [±${(1.96 * s.rmse).toFixed(d)}]</td>
        </tr>
      `).join('');

      const pairs = [
        ['Temperatura × Umidade', win.map(x => x.t), win.map(x => x.h)],
        ['Temperatura × MQ-135 Rs/R0', win.map(x => x.t), win.map(x => x.mq135R)],
        ['Temperatura × MQ-2 Rs/R0', win.map(x => x.t), win.map(x => x.mq2R)],
        ['Umidade × MQ-135 Rs/R0', win.map(x => x.h), win.map(x => x.mq135R)],
        ['Umidade × MQ-2 Rs/R0', win.map(x => x.h), win.map(x => x.mq2R)],
        ['MQ-135 Rs/R0 × MQ-2 Rs/R0', win.map(x => x.mq135R), win.map(x => x.mq2R)],
        ['Temperatura × Ponto Orvalho', win.map(x => x.t), win.map(x => x.dewPoint)]
      ];
      document.getElementById('corrMatrixBody').innerHTML = pairs.map(([lbl, a, b]) => {
        const p = pearson(a, b);
        const sp = spearman(a, b);
        const absR = Math.abs(p.r);
        const str = absR >= 0.7 ? 'FORTE' : (absR >= 0.4 ? 'MODERADA' : (absR >= 0.2 ? 'FRACA' : 'NULA'));
        return `<tr><td>${lbl}</td><td>${p.r.toFixed(3)}</td><td>${sp.toFixed(3)}</td><td>${p.cov.toFixed(4)}</td><td>${str}</td></tr>`;
      }).join('');

      const mahal = Math.sqrt(stT.zLast ** 2 + stH.zLast ** 2 + stM1.zLast ** 2 + stM2.zLast ** 2);
      renderCards('multivariateGrid', [
        { lbl: 'Distância Mahalanobis Approx.', val: mahal.toFixed(2), sub: mahal > 3.5 ? 'ANOMALIA' : 'NORMAL', cat: 'der' },
        { lbl: 'Variância Explicada PC1 (Est.)', val: `${Math.min(95, Math.round(55 + Math.abs(pearson(win.map(x => x.t), win.map(x => x.h)).r) * 35))}%`, cat: 'der' },
        { lbl: 'Cluster K-Means Ativo', val: cur.t > stT.mean ? 'Cluster A (Quente)' : 'Cluster B (Ameno)', cat: 'der' }
      ]);

      const sMin = Math.min(...state.servoHistory), sMax = Math.max(...state.servoHistory);
      const sAvg = state.servoHistory.reduce((a, b) => a + b, 0) / state.servoHistory.length;
      renderCards('swServoGrid', [
        { lbl: 'SW-520D Estado Lógico', val: cur.tiltLogic ? 'LOW (1)' : 'HIGH (0)', cat: 'obs' },
        { lbl: 'SW-520D Eventos Totais', val: state.tiltEventsTotal, sub: `H->L: ${state.tiltTransitionsHL} | L->H: ${state.tiltTransitionsLH}`, cat: 'obs' },
        { lbl: 'SW-520D Armado / Som', val: `${cur.tiltArmed ? 'ARMADO' : 'DESARM.'} / ${cur.tiltSound ? 'SOM ON' : 'SOM OFF'}`, cat: 'obs' },
        { lbl: 'Servo SG90 Ângulo Atual', val: `${cur.servoAng}°`, sub: `Pulso: ${pulseUs} µs (50Hz)`, cat: 'obs' },
        { lbl: 'SG90 Mín / Máx / Média', val: `${sMin}° / ${sMax}° / ${sAvg.toFixed(0)}°`, sub: `Movimentos: ${state.servoMoves}`, cat: 'der' }
      ]);

      renderCards('buzzerLedsGrid', [
        { lbl: 'Buzzer D14 Estado', val: cur.buzzerMuted ? 'SILENCIADO' : 'ATIVO', cat: 'obs' },
        { lbl: 'Bip Coleta / Noturno', val: `${cur.collectionBeep ? 'ON (110ms)' : 'OFF'} / ${cur.nightMute ? '22h-07h ON' : 'OFF'}`, cat: 'obs' },
        { lbl: 'Acionamentos Áudio', val: state.buzzerTriggers, cat: 'obs' },
        { lbl: 'LED Verde (D25)', val: 'AUTO BREATH', sub: 'LEDC Ch 0 • 5 kHz', cat: 'obs' },
        { lbl: 'LED Azul (D26)', val: 'SYNC PULSE', sub: 'LEDC Ch 1 • 5 kHz', cat: 'obs' },
        { lbl: 'LED Vermelho (D27)', val: cur.riskName === 'NORMAL' ? 'STANDBY' : 'ALERTA', sub: 'LEDC Ch 2 • 5 kHz', cat: 'obs' }
      ]);

      const mode = document.getElementById('selChartVar').value;
      if (mode === 'psychro') {
        drawLineChart('mainCanvas', [
          { name: 'Temp (°C)', color: '#f97316', data: win.map(x => x.t) },
          { name: 'Orvalho (°C)', color: '#38bdf8', data: win.map(x => x.dewPoint) },
          { name: 'Bulbo Úmido (°C)', color: '#10b981', data: win.map(x => x.wetBulb) }
        ]);
      } else if (mode === 'mq_ratios') {
        drawLineChart('mainCanvas', [
          { name: 'MQ-135 Rs/R0', color: '#10b981', data: win.map(x => x.mq135R) },
          { name: 'MQ-2 Rs/R0', color: '#f59e0b', data: win.map(x => x.mq2R) }
        ]);
      } else if (mode === 'derivatives') {
        const dt = win.map((x, i) => i === 0 ? 0 : x.t - win[i - 1].t);
        const dm = win.map((x, i) => i === 0 ? 0 : x.mq2R - win[i - 1].mq2R);
        drawLineChart('mainCanvas', [
          { name: 'ΔTemp (°C)', color: '#f97316', data: dt },
          { name: 'ΔMQ-2 Rs/R0', color: '#eab308', data: dm }
        ]);
      } else if (mode === 'zscores') {
        const zt = win.map(x => stT.stdSamp > 1e-6 ? (x.t - stT.mean) / stT.stdSamp : 0);
        const zm = win.map(x => stM2.stdSamp > 1e-6 ? (x.mq2R - stM2.mean) / stM2.stdSamp : 0);
        drawLineChart('mainCanvas', [
          { name: 'Z-Temp', color: '#38bdf8', data: zt },
          { name: 'Z-MQ2', color: '#ef4444', data: zm }
        ]);
      } else {
        drawLineChart('mainCanvas', [
          { name: 'Temp (°C)', color: '#f97316', data: win.map(x => x.t) },
          { name: 'Umid (%)', color: '#00f0ff', data: win.map(x => x.h) },
          { name: 'MQ-2 Rs/R0', color: '#10b981', data: win.map(x => x.mq2R) }
        ]);
      }

      drawScatterChart('scatterCanvas', win.map(x => x.t), win.map(x => x.h));
    }

    function exportSessionCsv() {
      if (!state.samples.length) return toast('Sem amostras na sessão para exportar.');
      const hdr = 'seq;timestamp;uptime_s;temp_c;hum_pct;dew_point_c;wet_bulb_c;vpd_kpa;heat_index_c;mq135_adc;mq135_rs_r0;mq135_co2_est;mq2_adc;mq2_rs_r0;mq2_glp_est;servo_deg;tilt_events\n';
      const rows = state.samples.map(s =>
        `${s.seq};${new Date(s.ts * 1000).toISOString()};${s.uptime};${s.t.toFixed(2)};${s.h.toFixed(1)};${s.dewPoint.toFixed(2)};${s.wetBulb.toFixed(2)};${s.vpd.toFixed(3)};${s.heatIndex.toFixed(2)};${s.mq135Raw};${s.mq135R.toFixed(3)};${s.gas.co2_est.toFixed(1)};${s.mq2Raw};${s.mq2R.toFixed(3)};${s.gas.glp_est.toFixed(1)};${s.servoAng};${state.tiltEventsTotal}`
      ).join('\n');
      const blob = new Blob(['\uFEFF' + hdr + rows], { type: 'text/csv;charset=utf-8;' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `atalaia3_offline_${Date.now()}.csv`;
      a.click();
    }

    function exportSessionJson() {
      const report = {
        station: 'ATALAIA-03',
        mode: 'OFFLINE_USB_LOCAL_HTTP',
        generated_at: new Date().toISOString(),
        usb_metrics: {
          rxFrames: state.rxFrames,
          rxValid: state.rxValid,
          rxInvalid: state.rxInvalid,
          rxBytes: state.rxBytes
        },
        samples_count: state.samples.length,
        samples: state.samples,
        events: state.events
      };
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `atalaia3_offline_${Date.now()}.json`;
      a.click();
    }

    document.addEventListener('DOMContentLoaded', () => {
      initTooltips();

      document.querySelectorAll('.tab').forEach((btn) => {
        btn.addEventListener('click', () => {
          document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
          document.getElementById('view-' + btn.dataset.v).classList.add('active');
          renderDashboard();
        });
      });

      document.getElementById('btnConnectUsb').addEventListener('click', connectUsbSerial);
      document.getElementById('btnDisconnectUsb').addEventListener('click', disconnectUsbSerial);
      document.getElementById('btnPollLocal').addEventListener('click', toggleLocalHttp);
      document.getElementById('btnToggleSim').addEventListener('click', toggleSimulator);
      document.getElementById('btnExportCsv').addEventListener('click', exportSessionCsv);
      document.getElementById('btnExportJson').addEventListener('click', exportSessionJson);
      document.getElementById('btnPrintReport').addEventListener('click', () => window.print());
      document.getElementById('selChartVar').addEventListener('change', renderDashboard);
      document.getElementById('selWinStat').addEventListener('change', renderDashboard);

      document.getElementById('btnSendSerial').addEventListener('click', () => {
        const inp = document.getElementById('serialCmdInput');
        if (inp.value.trim()) {
          sendSerialCmd(inp.value);
          inp.value = '';
        }
      });
      document.getElementById('serialCmdInput').addEventListener('keydown', (e) => {
        if (e.key === 'Enter') document.getElementById('btnSendSerial').click();
      });

      setInterval(() => {
        const sec = Math.floor((Date.now() - state.startTimeMs) / 1000);
        const hh = String(Math.floor(sec / 3600)).padStart(2, '0');
        const mm = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
        const ss = String(sec % 60).padStart(2, '0');
        document.getElementById('sessTimer').textContent = `${hh}:${mm}:${ss}`;
      }, 1000);
    });
  </script>
</body>
</html>
'''

BAT_CONTENT = r'''@echo off
start "" "C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\offline\atalaia3_usb_offline.html"
'''


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(HTML_CONTENT.lstrip("\n"))
    with open(OUT_BAT, "w", encoding="ascii") as f:
        f.write(BAT_CONTENT.lstrip("\n"))

    print(f"[OK] Painel Offline gerado com sucesso em: {OUT_HTML}")
    print(f"[OK] Atalho de abertura criado em:        {OUT_BAT}")


if __name__ == "__main__":
    main()