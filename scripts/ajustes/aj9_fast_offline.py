import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
OFFLINE_DIR = os.path.join(ROOT, "offline")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")


def read_utf8(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_utf8(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))
    print(f"[OK] Gravado: {os.path.relpath(path, ROOT)}")


def patch_idempotent(path, marker, old, new, label):
    content = read_utf8(path)
    if marker in content:
        print(f"[SKIP/OK] {label} ja atualizado.")
        return
    if old not in content:
        raise RuntimeError(f"[ERRO] Trecho alvo nao encontrado em {label}:\n{old[:180]}")
    content = content.replace(old, new, 1)
    write_utf8(path, content)


# ==============================================================================
# 1. FIRMWARE: Stream Offline Rapido (250 ms = 4 Hz) sem sobrecarregar Flash
# ==============================================================================
def update_firmware_fast_offline():
    # Sensors.h
    sh_path = os.path.join(FW_DIR, "Sensors.h")
    patch_idempotent(
        sh_path,
        "void updateFastOfflineTelemetryNonBlocking();",
        "void initSensors();\nvoid updateFastTiltMonitorNonBlocking();\nvoid executePeriodicSampling10s();",
        "void initSensors();\nvoid updateFastTiltMonitorNonBlocking();\nvoid updateFastOfflineTelemetryNonBlocking();\nvoid executePeriodicSampling10s();",
        "Sensors.h (updateFastOfflineTelemetryNonBlocking)"
    )

    # Sensors.cpp
    sc_path = os.path.join(FW_DIR, "Sensors.cpp")
    fast_fn = """void updateFastOfflineTelemetryNonBlocking() {
  static unsigned long lastFastMs = 0;
  unsigned long now = millis();
  // Cadencia segura: 250 ms (4 Hz) para ADC1 (LDR D35, MQ135 D34, MQ2 D32) + DHT22 cacheado (2.2s)
  if ((now - lastFastMs) < 250UL) return;
  lastFastMs = now;

  float t = lastValidTemp;
  float h = lastValidHum;
  if ((now - lastDhtReadMs) >= DHT_MIN_READ_INTERVAL_MS) {
    readDhtNonBlockingSafe(t, h);
  }

  Mq135Reading mq = readMq135Detailed(t, h);
  Mq135Reading mq2 = readMq2Detailed(t, h);
  LdrReading ldr = readLdrDetailed();

  currentData.uptime_sec    = now / 1000UL;
  currentData.temperature   = t;
  currentData.humidity      = h;
  currentData.heat_index    = calculateHeatIndex(t, h);
  currentData.dew_point     = calculateDewPoint(t, h);
  currentData.mq135_raw     = mq.rawAdc;
  currentData.mq135_voltage = mq.voltagePin;
  currentData.mq135_rs_kohm = mq.rsKohm;
  currentData.mq135_ratio   = mq.rsR0Ratio;
  currentData.mq135_ppm_est = mq.ppmEstimate;
  currentData.mq2_raw       = mq2.rawAdc;
  currentData.mq2_voltage   = mq2.voltagePin;
  currentData.mq2_rs_kohm   = mq2.rsKohm;
  currentData.mq2_ratio     = mq2.rsR0Ratio;
  currentData.mq2_ppm_est   = mq2.ppmEstimate;
  currentData.ldr_raw       = ldr.rawAdc;
  currentData.ldr_voltage   = ldr.voltagePin;
  currentData.ldr_pct       = ldr.lightPct;
  currentData.ldr_lux_est   = ldr.luxEstimate;
  currentData.servo_angle   = getServoAngle();
  currentData.free_heap     = ESP.getFreeHeap();

  Serial.printf("USB_JSON_FAST:{\\"uptime_ms\\":%lu,\\"temperature\\":%.2f,\\"humidity\\":%.2f,\\"dew_point\\":%.2f,\\"mq_raw\\":%ld,\\"mq_voltage\\":%.3f,\\"mq_ratio\\":%.3f,\\"mq_ppm_est\\":%.1f,\\"mq2_raw\\":%ld,\\"mq2_voltage\\":%.3f,\\"mq2_ratio\\":%.3f,\\"mq2_ppm_est\\":%.1f,\\"ldr_raw\\":%ld,\\"ldr_voltage\\":%.3f,\\"ldr_kohm\\":%.2f,\\"ldr_pct\\":%.1f,\\"ldr_lux_est\\":%.1f,\\"tilt_logic\\":%d,\\"tilt_active\\":%d,\\"tilt_events\\":%lu,\\"servo_angle\\":%u,\\"free_heap\\":%lu,\\"risk_name\\":\\"%s\\"}\\n",
                (unsigned long)now,
                currentData.temperature,
                currentData.humidity,
                currentData.dew_point,
                (long)currentData.mq135_raw,
                currentData.mq135_voltage,
                currentData.mq135_ratio,
                currentData.mq135_ppm_est,
                (long)currentData.mq2_raw,
                currentData.mq2_voltage,
                currentData.mq2_ratio,
                currentData.mq2_ppm_est,
                (long)currentData.ldr_raw,
                currentData.ldr_voltage,
                ldr.resistanceKohm,
                currentData.ldr_pct,
                currentData.ldr_lux_est,
                (int)lastStableTiltLogic,
                (int)currentData.tilt_state,
                (unsigned long)tiltEventCount,
                (unsigned int)getServoAngle(),
                (unsigned long)currentData.free_heap,
                getRiskLevelName((RiskLevel)currentData.risk_level));
}

void executePeriodicSampling10s() {"""

    patch_idempotent(
        sc_path,
        "void updateFastOfflineTelemetryNonBlocking()",
        "void executePeriodicSampling10s() {",
        fast_fn,
        "Sensors.cpp (updateFastOfflineTelemetryNonBlocking 250ms)"
    )

    # atalaia3_saas.ino: chama updateFastOfflineTelemetryNonBlocking() no loop()
    ino_path = os.path.join(FW_DIR, "atalaia3_saas.ino")
    patch_idempotent(
        ino_path,
        "updateFastOfflineTelemetryNonBlocking();",
        "  updateFastTiltMonitorNonBlocking();\n  updateActuatorsNonBlocking();",
        "  updateFastTiltMonitorNonBlocking();\n  updateFastOfflineTelemetryNonBlocking();\n  updateActuatorsNonBlocking();",
        "atalaia3_saas.ino (loop fast offline)"
    )

    # WebInterface.cpp: adiciona rota leve GET /api/fast para polling HTTP local a 300ms
    wi_path = os.path.join(FW_DIR, "WebInterface.cpp")
    fast_route = """  server.on("/api/fast", HTTP_GET, []() {
    String j = "{";
    j += "\\"uptime_ms\\":" + String(millis()) + ",";
    j += "\\"temperature\\":" + String(currentData.temperature, 2) + ",";
    j += "\\"humidity\\":" + String(currentData.humidity, 2) + ",";
    j += "\\"dew_point\\":" + String(currentData.dew_point, 2) + ",";
    j += "\\"mq_raw\\":" + String(currentData.mq135_raw) + ",";
    j += "\\"mq_voltage\\":" + String(currentData.mq135_voltage, 3) + ",";
    j += "\\"mq_ratio\\":" + String(currentData.mq135_ratio, 3) + ",";
    j += "\\"mq_ppm_est\\":" + String(currentData.mq135_ppm_est, 1) + ",";
    j += "\\"mq2_raw\\":" + String(currentData.mq2_raw) + ",";
    j += "\\"mq2_voltage\\":" + String(currentData.mq2_voltage, 3) + ",";
    j += "\\"mq2_ratio\\":" + String(currentData.mq2_ratio, 3) + ",";
    j += "\\"mq2_ppm_est\\":" + String(currentData.mq2_ppm_est, 1) + ",";
    j += "\\"ldr_raw\\":" + String(currentData.ldr_raw) + ",";
    j += "\\"ldr_voltage\\":" + String(currentData.ldr_voltage, 3) + ",";
    j += "\\"ldr_pct\\":" + String(currentData.ldr_pct, 1) + ",";
    j += "\\"ldr_lux_est\\":" + String(currentData.ldr_lux_est, 1) + ",";
    j += "\\"tilt_active\\":" + String(currentData.tilt_state) + ",";
    j += "\\"servo_angle\\":" + String(getServoAngle()) + ",";
    j += "\\"free_heap\\":" + String(ESP.getFreeHeap()) + ",";
    j += "\\"risk_name\\":\\"" + String(getRiskLevelName((RiskLevel)currentData.risk_level)) + "\\"";
    j += "}";
    sendJson(200, j);
  });
  server.on("/api/telemetry", HTTP_GET, handleApiTelemetry);"""

    patch_idempotent(
        wi_path,
        'server.on("/api/fast"',
        '  server.on("/api/telemetry", HTTP_GET, handleApiTelemetry);',
        fast_route,
        "WebInterface.cpp (/api/fast)"
    )


# ==============================================================================
# 2. PAINEL OFFLINE USB v7.0 — 4 Hz REAL-TIME + 8 GRÁFICOS INTERATIVOS
# ==============================================================================
OFFLINE1_FAST_PY = r'''import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
OUT_DIR = os.path.join(ROOT, "offline")
OUT_HTML = os.path.join(OUT_DIR, "atalaia3_usb_offline.html")
OUT_BAT = os.path.join(OUT_DIR, "ABRIR_OFFLINE.bat")

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — ESTAÇÃO OFFLINE HIGH-SPEED 4Hz (8 GRÁFICOS)</title>
  <style>
    :root {
      --bg: #030712;
      --panel: #0b1324;
      --panel2: #12203a;
      --border: #1e355c;
      --txt: #f1f5f9;
      --muted: #8ea4c8;
      --acc: #00f0ff;
      --lux: #fde047;
      --ok: #10b981;
      --warn: #f59e0b;
      --err: #ef4444;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg);
      color: var(--txt);
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      line-height: 1.4;
      overflow-x: hidden;
    }
    .shell { max-width: 1620px; margin: 0 auto; padding: 12px; }

    .topbar {
      background: linear-gradient(135deg, #0b1324 0%, #13274a 100%);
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
    .dot { width: 12px; height: 12px; border-radius: 50%; background: var(--err); box-shadow: 0 0 10px var(--err); }
    .dot.on { background: var(--ok); box-shadow: 0 0 14px var(--ok); }
    h1 { font-size: 1.08rem; letter-spacing: 0.4px; }
    .tag { background: rgba(0, 240, 255, 0.14); border: 1px solid var(--acc); color: var(--acc); font-size: 0.68rem; padding: 2px 7px; border-radius: 999px; margin-left: 6px; }
    small { color: var(--muted); font-size: 0.75rem; display: block; }

    .controls { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    .btn {
      background: var(--panel2);
      color: var(--txt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 12px;
      font-size: 0.78rem;
      font-weight: 600;
      cursor: pointer;
    }
    .btn:hover { border-color: var(--acc); }
    .btn.pri { background: #0369a1; border-color: var(--acc); color: #fff; }
    .btn.ok { background: #065f46; border-color: var(--ok); color: #ecfdf5; }
    .btn.warn { background: #78350f; border-color: var(--warn); color: #fffbeb; }
    .btn.err { background: #7f1d1d; border-color: var(--err); color: #fef2f2; }
    input, select {
      background: var(--bg);
      color: var(--txt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 7px 9px;
      font-size: 0.78rem;
    }

    .status-strip {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 8px 14px;
      margin-bottom: 12px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      font-size: 0.76rem;
    }
    .lux-meter-wrap { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 260px; max-width: 520px; }
    .lux-bar-bg { flex: 1; height: 12px; background: #040914; border: 1px solid var(--border); border-radius: 999px; overflow: hidden; }
    .lux-bar-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #38bdf8, #fde047, #ffffff); transition: width 0.12s linear; }

    .kpi-grid {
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
    }
    .kpi.highlight-lux { border-color: rgba(253, 224, 71, 0.55); box-shadow: inset 0 0 18px rgba(253, 224, 71, 0.06); }
    .kpi .lbl { font-size: 0.68rem; color: var(--muted); text-transform: uppercase; font-weight: 700; display: block; }
    .kpi strong { font-size: 1.28rem; display: block; margin: 3px 0 2px; font-variant-numeric: tabular-nums; }

    .charts-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 12px;
      margin-bottom: 12px;
    }
    @media (max-width: 980px) {
      .charts-grid { grid-template-columns: 1fr; }
      .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 13px;
    }
    .card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; flex-wrap: wrap; }
    .card h2 { font-size: 0.9rem; color: var(--acc); }
    .pill { font-size: 0.7rem; color: var(--muted); background: var(--bg); border: 1px solid var(--border); padding: 2px 8px; border-radius: 999px; }
    .canvas-box { position: relative; width: 100%; height: 235px; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; }
    canvas { width: 100%; height: 100%; display: block; }

    .terminal {
      background: #02050a;
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 10px;
      height: 170px;
      overflow-y: auto;
      font-family: Consolas, monospace;
      font-size: 0.74rem;
      color: #a7f3d0;
      white-space: pre-wrap;
    }
    #toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.8rem; display: none; z-index: 9999; }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="dot" id="usbDot"></div>
        <div>
          <h1>ATALAIA 3 <span class="tag">HIGH-SPEED OFFLINE 4 Hz (250 ms) • 8 GRÁFICOS</span></h1>
          <small id="usbMeta">Stream USB 250ms (LDR D35 / MQ135 D34 / MQ2 D32) + DHT22 (D4 @ 2.2s)</small>
        </div>
      </div>
      <div class="controls">
        <button class="btn pri" id="btnConnectUsb">Conectar USB (4 Hz)</button>
        <button class="btn err" id="btnDisconnectUsb" style="display:none">Desconectar USB</button>
        <input type="text" id="espLocalIp" value="192.168.4.1" style="width:112px" />
        <button class="btn ok" id="btnPollLocal">HTTP Rápido: OFF</button>
        <button class="btn" id="btnToggleSim">Simulador 4Hz: OFF</button>
        <select id="selWin">
          <option value="80">80 pts (~20s)</option>
          <option value="160" selected>160 pts (~40s)</option>
          <option value="320">320 pts (~80s)</option>
          <option value="600">600 pts (~2.5m)</option>
        </select>
        <button class="btn" id="btnExportCsv">CSV</button>
      </div>
    </header>

    <!-- BARRA DE LUMINOSIDADE INSTANTÂNEA & TAXA RX -->
    <div class="status-strip">
      <div class="lux-meter-wrap">
        <strong style="color:var(--lux);white-space:nowrap">☀ LDR D35 AO VIVO:</strong>
        <div class="lux-bar-bg"><div class="lux-bar-fill" id="luxLiveBar"></div></div>
        <strong id="luxLiveTxt" style="min-width:110px;text-align:right;color:var(--lux)">0.0% (~0 lx)</strong>
      </div>
      <div>
        <span>Taxa RX: <strong id="hzRate">0.0 Hz</strong></span>
        <span> • Frames: <strong id="rxFrames">0</strong></span>
        <span> • Válidos: <strong id="rxValid">0</strong></span>
        <span> • Bytes: <strong id="rxBytes">0</strong></span>
      </div>
    </div>

    <!-- 8 KPIS EM TEMPO REAL -->
    <div class="kpi-grid">
      <div class="kpi highlight-lux">
        <span class="lbl">Luminosidade LDR (D35)</span>
        <strong id="kLdr" style="color:var(--lux)">--.- %</strong>
        <small id="kLdrSub">~--- lux | -.-- V | --.- kΩ</small>
      </div>
      <div class="kpi">
        <span class="lbl">Variação Luz (dLux/dt)</span>
        <strong id="kLdrDeriv">0.0 %/s</strong>
        <small id="kLdrMinMax">Mín: --% | Máx: --%</small>
      </div>
      <div class="kpi">
        <span class="lbl">MQ-135 Ar/VOC (D34)</span>
        <strong id="kMq135">-.--- Rs/R0</strong>
        <small id="kMq135Sub">ADC: -- | Est: -- PPM</small>
      </div>
      <div class="kpi">
        <span class="lbl">MQ-2 Combustível (D32)</span>
        <strong id="kMq2">-.--- Rs/R0</strong>
        <small id="kMq2Sub">ADC: -- | GLP: -- PPM</small>
      </div>
      <div class="kpi">
        <span class="lbl">Temperatura (DHT22 D4)</span>
        <strong id="kTemp">--.- °C</strong>
        <small id="kTempSub">Orvalho: --.- °C (2.2s seguro)</small>
      </div>
      <div class="kpi">
        <span class="lbl">Umidade Relativa (D4)</span>
        <strong id="kHum">--.- %</strong>
        <small id="kHumSub">VPD: --.-- kPa</small>
      </div>
      <div class="kpi">
        <span class="lbl">SW-520D (D23) &amp; SG90 (D13)</span>
        <strong id="kTiltServo">ESTÁVEL • 90°</strong>
        <small id="kTiltSub">Eventos: 0 | PWM 14-bit</small>
      </div>
      <div class="kpi">
        <span class="lbl">ESP32 Heap &amp; Risco</span>
        <strong id="kHeap">--- KB</strong>
        <small id="kRisk">Risco: NORMAL</small>
      </div>
    </div>

    <!-- GRADE DE 8 GRÁFICOS INTERATIVOS EM TEMPO REAL -->
    <div class="charts-grid">
      <div class="card">
        <div class="card-head">
          <h2>1. Osciloscópio de Luminosidade LDR (D35 • 4 Hz)</h2>
          <span class="pill">% Luz &amp; Lux Relativo</span>
        </div>
        <div class="canvas-box"><canvas id="cLdrLive"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>2. Física Elétrica do Divisor LDR (Tensão V &amp; R_LDR kΩ)</h2>
          <span class="pill">3V3 → LDR → D35 → 10kΩ → GND</span>
        </div>
        <div class="canvas-box"><canvas id="cLdrElec"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>3. Gases em Tempo Real — Razão Rs/R0 (Divisor 1.603)</h2>
          <span class="pill">MQ-135 (D34) vs MQ-2 (D32)</span>
        </div>
        <div class="canvas-box"><canvas id="cGasesRatio"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>4. Concentração Experimental Estimada (PPM)</h2>
          <span class="pill">CO₂ Eq. (MQ-135) vs GLP (MQ-2)</span>
        </div>
        <div class="canvas-box"><canvas id="cGasesPpm"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>5. Derivada Instantânea (Transientes de Luz &amp; Gás)</h2>
          <span class="pill">ΔLuz/dt &amp; ΔRs/R0</span>
        </div>
        <div class="canvas-box"><canvas id="cDerivatives"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>6. Clima &amp; Psicrometria (DHT22 • D4)</h2>
          <span class="pill">Temperatura • Umidade • Orvalho</span>
        </div>
        <div class="canvas-box"><canvas id="cClimate"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>7. Dispersão Bivariada (Luminosidade % × Temperatura °C)</h2>
          <span class="pill">Correlação em Tempo Real</span>
        </div>
        <div class="canvas-box"><canvas id="cScatter"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>8. Radar de Equilíbrio da Bancada &amp; Memória Heap</h2>
          <span class="pill">Síntese Multidimensional</span>
        </div>
        <div class="canvas-box"><canvas id="cRadar"></canvas></div>
      </div>
    </div>

    <!-- TERMINAL SERIAL COMPACTO -->
    <div class="card">
      <div class="card-head">
        <h2>Monitor Serial High-Speed (USB_JSON_FAST @ 250 ms)</h2>
        <div class="controls">
          <label style="font-size:0.75rem"><input type="checkbox" id="chkLogFast" /> Exibir frames 4Hz no log</label>
          <button class="btn" onclick="sendSerialCmd('GET_TELEMETRY')">Forçar Amostra 10s</button>
          <button class="btn" onclick="document.getElementById('serialLog').textContent=''">Limpar</button>
        </div>
      </div>
      <div class="terminal" id="serialLog">Aguardando stream USB_JSON_FAST (250ms) ou HTTP Rápido (/api/fast)...
</div>
    </div>
  </div>
  <div id="toast"></div>

  <script>
    const state = {
      connected: false, port: null, reader: null, simTimer: null, localHttpTimer: null,
      rxFrames: 0, rxValid: 0, rxBytes: 0, rxTimestamps: [], samples: []
    };

    function toast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.style.display = 'block';
      clearTimeout(window._t);
      window._t = setTimeout(() => el.style.display = 'none', 2500);
    }

    function appendLog(line) {
      const term = document.getElementById('serialLog');
      term.textContent += `[${new Date().toLocaleTimeString('pt-BR')}] ${line}\n`;
      if (term.textContent.length > 20000) term.textContent = term.textContent.slice(-14000);
      term.scrollTop = term.scrollHeight;
    }

    function ingestObservation(raw) {
      const nowMs = Date.now();
      state.rxTimestamps.push(nowMs);
      while (state.rxTimestamps.length > 0 && (nowMs - state.rxTimestamps[0]) > 4000) {
        state.rxTimestamps.shift();
      }

      const t = Number(raw.temperature ?? raw.t ?? 25.0);
      const h = Number(raw.humidity ?? raw.h ?? 55.0);
      const a = 17.625, b = 243.04;
      const alpha = Math.log(Math.max(1, h) / 100) + (a * t) / (b + t);
      const dewPoint = Number(raw.dew_point ?? ((b * alpha) / (a - alpha)));
      const es = 0.61078 * Math.exp((17.27 * t) / (t + 237.3));
      const vpd = Math.max(0, es * (1 - h / 100));

      const ldrRaw = Number(raw.ldr_raw ?? 2200);
      const ldrV = Number(raw.ldr_voltage ?? ((ldrRaw / 4095) * 3.3));
      const vSafe = Math.max(0.01, Math.min(3.29, ldrV));
      const ldrKohm = Number(raw.ldr_kohm ?? (10.0 * ((3.3 - vSafe) / vSafe)));
      const ldrPct = Number(raw.ldr_pct ?? ((ldrV / 3.3) * 100));
      const ldrLux = Number(raw.ldr_lux_est ?? (120 * Math.pow(Math.min(100, 10 / Math.max(0.05, ldrKohm)), 1.35)));

      const prev = state.samples.length ? state.samples[state.samples.length - 1] : null;
      const dtSec = prev ? Math.max(0.1, (nowMs - prev.tsMs) / 1000) : 0.25;
      const dLdrPctSec = prev ? (ldrPct - prev.ldrPct) / dtSec : 0;
      const mq2R = Number(raw.mq2_ratio ?? 1.05);
      const dMq2Sec = prev ? (mq2R - prev.mq2R) / dtSec : 0;

      state.samples.push({
        tsMs: nowMs,
        seq: Number(raw.sample_seq ?? state.samples.length + 1),
        t, h, dewPoint, vpd,
        mq135Raw: Number(raw.mq_raw ?? 680),
        mq135R: Number(raw.mq_ratio ?? 1.05),
        mq135Ppm: Number(raw.mq_ppm_est ?? 95),
        mq2Raw: Number(raw.mq2_raw ?? 700),
        mq2R,
        mq2Ppm: Number(raw.mq2_ppm_est ?? 30),
        ldrRaw, ldrV, ldrKohm, ldrPct, ldrLux,
        dLdrPctSec, dMq2Sec,
        tiltActive: raw.tilt_active ? 1 : 0,
        tiltEvents: Number(raw.tilt_events ?? 0),
        servoAng: Number(raw.servo_angle ?? 90),
        freeHeap: Number(raw.free_heap ?? 174000),
        riskName: raw.risk_name || 'NORMAL'
      });
      if (state.samples.length > 1200) state.samples.shift();
      state.rxValid++;
      renderAll();
    }

    function parseLine(line) {
      const clean = line.trim();
      if (!clean) return;
      state.rxFrames++;

      let payload = null;
      const isFast = clean.startsWith('USB_JSON_FAST:');
      if (isFast) {
        payload = clean.slice(14).trim();
        if (document.getElementById('chkLogFast').checked) appendLog(clean);
      } else if (clean.startsWith('USB_JSON:')) {
        payload = clean.slice(9).trim();
        appendLog(clean);
      } else if (clean.startsWith('{') && clean.endsWith('}')) {
        payload = clean;
      } else {
        appendLog(clean);
      }

      if (payload) {
        try {
          ingestObservation(JSON.parse(payload));
          return;
        } catch (_) {}
      }
    }

    async function connectUsb() {
      if (!('serial' in navigator)) return toast('Use Google Chrome ou Edge.');
      try {
        const port = await navigator.serial.requestPort();
        await port.open({ baudRate: 115200 });
        state.port = port;
        state.connected = true;
        document.getElementById('usbDot').classList.add('on');
        document.getElementById('btnConnectUsb').style.display = 'none';
        document.getElementById('btnDisconnectUsb').style.display = 'inline-block';
        appendLog('[USB] Conectado a 115200 bps — recebendo stream 4 Hz (250 ms)...');

        const decoder = new TextDecoderStream();
        port.readable.pipeTo(decoder.writable);
        const reader = decoder.readable.getReader();
        state.reader = reader;

        let buf = '';
        while (state.connected) {
          const { value, done } = await reader.read();
          if (done) break;
          if (value) {
            state.rxBytes += value.length;
            buf += value;
            const lines = buf.split(/\r?\n/);
            buf = lines.pop();
            for (const l of lines) parseLine(l);
          }
        }
      } catch (e) {
        toast('Erro USB: ' + e.message);
        disconnectUsb();
      }
    }

    async function disconnectUsb() {
      state.connected = false;
      try { if (state.reader) await state.reader.cancel(); } catch (_) {}
      try { if (state.port) await state.port.close(); } catch (_) {}
      state.port = null;
      document.getElementById('usbDot').classList.remove('on');
      document.getElementById('btnConnectUsb').style.display = 'inline-block';
      document.getElementById('btnDisconnectUsb').style.display = 'none';
    }

    async function sendSerialCmd(cmd) {
      if (!state.port || !state.port.writable) return toast('Conecte o ESP32 via USB.');
      const w = state.port.writable.getWriter();
      await w.write(new TextEncoder().encode(cmd.trim() + '\n'));
      w.releaseLock();
      appendLog('[TX] ' + cmd.trim());
    }

    async function pollFastHttp() {
      const ip = (document.getElementById('espLocalIp').value || '192.168.4.1').trim();
      try {
        const r = await fetch(`http://${ip}/api/fast`, { cache: 'no-store' });
        if (!r.ok) return;
        const d = await r.json();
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
        btn.textContent = 'HTTP Rápido: OFF';
        btn.className = 'btn ok';
      } else {
        pollFastHttp();
        state.localHttpTimer = setInterval(pollFastHttp, 300);
        btn.textContent = 'HTTP Rápido: ON (300ms)';
        btn.className = 'btn warn';
      }
    }

    function toggleSim() {
      const btn = document.getElementById('btnToggleSim');
      if (state.simTimer) {
        clearInterval(state.simTimer);
        state.simTimer = null;
        btn.textContent = 'Simulador 4Hz: OFF';
      } else {
        let s = 0;
        const step = () => {
          s++;
          const ldrRaw = Math.round(2100 + Math.sin(s * 0.14) * 1400 + (Math.random() - 0.5) * 80);
          ingestObservation({
            sample_seq: s,
            temperature: 25.4 + Math.sin(s * 0.03) * 0.9,
            humidity: 55.0 - Math.sin(s * 0.03) * 2.5,
            mq_raw: 650, mq_ratio: 1.06 + Math.cos(s * 0.08) * 0.04, mq_ppm_est: 98,
            mq2_raw: 695, mq2_ratio: 1.11 + Math.sin(s * 0.07) * 0.05, mq2_ppm_est: 29,
            ldr_raw: Math.max(0, Math.min(4095, ldrRaw)),
            servo_angle: 90, free_heap: 175200
          });
        };
        step();
        state.simTimer = setInterval(step, 250);
        btn.textContent = 'Simulador 4Hz: ON (250ms)';
      }
    }

    function drawMultiLine(canvasId, series, fixedMinMax = null) {
      const canvas = document.getElementById(canvasId);
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      ctx.strokeStyle = '#162947';
      ctx.lineWidth = 1;
      for (let g = 1; g <= 3; g++) {
        const y = (H / 4) * g;
        ctx.beginPath(); ctx.moveTo(34, y); ctx.lineTo(W - 10, y); ctx.stroke();
      }

      if (!series.length || series[0].data.length < 2) return;

      series.forEach((s, idx) => {
        const vals = s.data;
        const minV = fixedMinMax ? fixedMinMax[0] : Math.min(...vals);
        const maxV = fixedMinMax ? fixedMinMax[1] : Math.max(...vals);
        const span = (maxV - minV) < 1e-5 ? 1 : (maxV - minV);

        ctx.strokeStyle = s.color;
        ctx.lineWidth = s.width || 2;
        ctx.beginPath();
        vals.forEach((v, i) => {
          const x = 36 + (i / (vals.length - 1)) * (W - 48);
          const y = (H - 20) - ((v - minV) / span) * (H - 44);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.stroke();

        if (s.fill) {
          ctx.lineTo(W - 12, H - 20);
          ctx.lineTo(36, H - 20);
          ctx.closePath();
          ctx.fillStyle = s.fill;
          ctx.fill();
        }

        ctx.fillStyle = s.color;
        ctx.font = 'bold 11px Segoe UI';
        ctx.fillText(`${s.name}: ${vals[vals.length - 1].toFixed(s.dec ?? 2)}`, 36 + idx * 165, 15);
      });
    }

    function drawScatter(canvasId, xArr, yArr) {
      const canvas = document.getElementById(canvasId);
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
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

      ctx.fillStyle = '#fde047';
      for (let i = 0; i < xArr.length; i++) {
        const cx = 32 + ((xArr[i] - minX) / spanX) * (W - 48);
        const cy = (H - 20) - ((yArr[i] - minY) / spanY) * (H - 38);
        ctx.beginPath();
        ctx.arc(cx, cy, 3, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = '#8ea4c8';
      ctx.font = '11px Segoe UI';
      ctx.fillText('Eixo X: Luminosidade LDR (%)  |  Eixo Y: Temperatura (°C)', 32, 14);
    }

    function drawRadar(canvasId, labels, values) {
      const canvas = document.getElementById(canvasId);
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      const cx = W / 2, cy = H / 2 + 6, R = Math.min(W, H) * 0.34;
      const N = labels.length;

      ctx.strokeStyle = '#1e355c';
      for (let ring = 1; ring <= 4; ring++) {
        ctx.beginPath();
        for (let i = 0; i < N; i++) {
          const ang = (Math.PI * 2 * i) / N - Math.PI / 2;
          const r = (R / 4) * ring;
          const x = cx + Math.cos(ang) * r, y = cy + Math.sin(ang) * r;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.closePath();
        ctx.stroke();
      }

      ctx.beginPath();
      values.forEach((v, i) => {
        const ang = (Math.PI * 2 * i) / N - Math.PI / 2;
        const r = (Math.max(0, Math.min(100, v)) / 100) * R;
        const x = cx + Math.cos(ang) * r, y = cy + Math.sin(ang) * r;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.closePath();
      ctx.fillStyle = 'rgba(0, 240, 255, 0.22)';
      ctx.fill();
      ctx.strokeStyle = '#00f0ff';
      ctx.lineWidth = 2;
      ctx.stroke();

      ctx.fillStyle = '#cbd5e1';
      ctx.font = 'bold 10px Segoe UI';
      labels.forEach((lbl, i) => {
        const ang = (Math.PI * 2 * i) / N - Math.PI / 2;
        const x = cx + Math.cos(ang) * (R + 24) - 22;
        const y = cy + Math.sin(ang) * (R + 16) + 3;
        ctx.fillText(lbl, x, y);
      });
    }

    function renderAll() {
      const hz = state.rxTimestamps.length > 1
        ? (state.rxTimestamps.length - 1) / ((state.rxTimestamps[state.rxTimestamps.length - 1] - state.rxTimestamps[0]) / 1000)
        : 0;
      document.getElementById('hzRate').textContent = `${hz.toFixed(1)} Hz`;
      document.getElementById('rxFrames').textContent = state.rxFrames;
      document.getElementById('rxValid').textContent = state.rxValid;
      document.getElementById('rxBytes').textContent = state.rxBytes;

      if (!state.samples.length) return;
      const lim = Number(document.getElementById('selWin').value || 160);
      const win = state.samples.slice(-lim);
      const cur = win[win.length - 1];

      const ldrArr = win.map(x => x.ldrPct);
      const minL = Math.min(...ldrArr), maxL = Math.max(...ldrArr);

      document.getElementById('luxLiveBar').style.width = `${cur.ldrPct.toFixed(1)}%`;
      document.getElementById('luxLiveTxt').textContent = `${cur.ldrPct.toFixed(1)}% (~${cur.ldrLux.toFixed(0)} lx)`;

      document.getElementById('kLdr').textContent = `${cur.ldrPct.toFixed(1)} %`;
      document.getElementById('kLdrSub').textContent = `~${cur.ldrLux.toFixed(0)} lux | ${cur.ldrV.toFixed(2)} V | ${cur.ldrKohm.toFixed(1)} kΩ`;
      document.getElementById('kLdrDeriv').textContent = `${cur.dLdrPctSec >= 0 ? '+' : ''}${cur.dLdrPctSec.toFixed(1)} %/s`;
      document.getElementById('kLdrMinMax').textContent = `Mín: ${minL.toFixed(1)}% | Máx: ${maxL.toFixed(1)}%`;

      document.getElementById('kMq135').textContent = `${cur.mq135R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq135Sub').textContent = `ADC: ${cur.mq135Raw} | Est: ${cur.mq135Ppm.toFixed(0)} PPM`;
      document.getElementById('kMq2').textContent = `${cur.mq2R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `ADC: ${cur.mq2Raw} | GLP: ${cur.mq2Ppm.toFixed(0)} PPM`;
      document.getElementById('kTemp').textContent = `${cur.t.toFixed(2)} °C`;
      document.getElementById('kTempSub').textContent = `Orvalho: ${cur.dewPoint.toFixed(1)} °C (DHT22 2.2s)`;
      document.getElementById('kHum').textContent = `${cur.h.toFixed(1)} %`;
      document.getElementById('kHumSub').textContent = `VPD: ${cur.vpd.toFixed(2)} kPa`;
      document.getElementById('kTiltServo').textContent = `${cur.tiltActive ? 'ALARME!' : 'ESTÁVEL'} • ${cur.servoAng}°`;
      document.getElementById('kTiltSub').textContent = `Eventos: ${cur.tiltEvents} | PWM 14-bit`;
      document.getElementById('kHeap').textContent = `${Math.round(cur.freeHeap / 1024)} KB`;
      document.getElementById('kRisk').textContent = `Risco: ${cur.riskName}`;

      // 8 Gráficos em Tempo Real
      drawMultiLine('cLdrLive', [
        { name: 'Luminosidade (%)', color: '#fde047', fill: 'rgba(253,224,71,0.14)', data: win.map(x => x.ldrPct), dec: 1 }
      ], [0, 100]);

      drawMultiLine('cLdrElec', [
        { name: 'Tensão D35 (V)', color: '#38bdf8', data: win.map(x => x.ldrV), dec: 3 },
        { name: 'Resist. LDR (kΩ)', color: '#f97316', data: win.map(x => Math.min(100, x.ldrKohm)), dec: 2 }
      ]);

      drawMultiLine('cGasesRatio', [
        { name: 'MQ-135 Rs/R0 (D34)', color: '#10b981', data: win.map(x => x.mq135R), dec: 3 },
        { name: 'MQ-2 Rs/R0 (D32)', color: '#f59e0b', data: win.map(x => x.mq2R), dec: 3 }
      ]);

      drawMultiLine('cGasesPpm', [
        { name: 'CO₂ Eq. (PPM)', color: '#34d399', data: win.map(x => x.mq135Ppm), dec: 1 },
        { name: 'GLP/Fumaça (PPM)', color: '#fbbf24', data: win.map(x => x.mq2Ppm), dec: 1 }
      ]);

      drawMultiLine('cDerivatives', [
        { name: 'dLuz/dt (%/s)', color: '#fde047', data: win.map(x => x.dLdrPctSec), dec: 1 },
        { name: 'dMQ2/dt (10x)', color: '#ef4444', data: win.map(x => x.dMq2Sec * 10), dec: 2 }
      ]);

      drawMultiLine('cClimate', [
        { name: 'Temp (°C)', color: '#f97316', data: win.map(x => x.t), dec: 2 },
        { name: 'Umidade (%)', color: '#00f0ff', data: win.map(x => x.h), dec: 1 },
        { name: 'Orvalho (°C)', color: '#a78bfa', data: win.map(x => x.dewPoint), dec: 1 }
      ]);

      drawScatter('cScatter', win.map(x => x.ldrPct), win.map(x => x.t));

      const comfort = Math.max(0, Math.min(100, 100 - Math.abs(cur.t - 23) * 4));
      const p135 = Math.max(0, Math.min(100, (Math.min(1.2, cur.mq135R) / 1.2) * 100));
      const p2 = Math.max(0, Math.min(100, (Math.min(1.2, cur.mq2R) / 1.2) * 100));
      const stab = cur.tiltActive ? 20 : 100;
      const heapPct = Math.max(0, Math.min(100, (cur.freeHeap / 327680) * 100));
      drawRadar('cRadar', ['Conforto', 'MQ-135', 'MQ-2', 'Luz LDR', 'Físico', 'Heap'], [comfort, p135, p2, cur.ldrPct, stab, heapPct]);
    }

    function exportCsv() {
      if (!state.samples.length) return toast('Sem dados para exportar.');
      const hdr = 'seq;temp_c;hum_pct;dew_point_c;mq135_ratio;mq135_ppm;mq2_ratio;mq2_ppm;ldr_adc;ldr_v;ldr_kohm;ldr_pct;ldr_lux;dldr_dt\n';
      const rows = state.samples.map(s =>
        `${s.seq};${s.t.toFixed(2)};${s.h.toFixed(1)};${s.dewPoint.toFixed(2)};${s.mq135R.toFixed(3)};${s.mq135Ppm.toFixed(1)};${s.mq2R.toFixed(3)};${s.mq2Ppm.toFixed(1)};${s.ldrRaw};${s.ldrV.toFixed(3)};${s.ldrKohm.toFixed(2)};${s.ldrPct.toFixed(1)};${s.ldrLux.toFixed(1)};${s.dLdrPctSec.toFixed(2)}`
      ).join('\n');
      const blob = new Blob(['\uFEFF' + hdr + rows], { type: 'text/csv;charset=utf-8;' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `atalaia3_4hz_${Date.now()}.csv`;
      a.click();
    }

    document.addEventListener('DOMContentLoaded', () => {
      document.getElementById('btnConnectUsb').addEventListener('click', connectUsb);
      document.getElementById('btnDisconnectUsb').addEventListener('click', disconnectUsb);
      document.getElementById('btnPollLocal').addEventListener('click', toggleLocalHttp);
      document.getElementById('btnToggleSim').addEventListener('click', toggleSim);
      document.getElementById('btnExportCsv').addEventListener('click', exportCsv);
      document.getElementById('selWin').addEventListener('change', renderAll);
    });
  </script>
</body>
</html>
"""

BAT_CONTENT = r"""@echo off
start "" "C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\offline\atalaia3_usb_offline.html"
"""


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_HTML, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML_CONTENT.lstrip("\n"))
    with open(OUT_BAT, "w", encoding="ascii", newline="\r\n") as f:
        f.write(BAT_CONTENT.lstrip("\n"))
    print(f"[OK] Painel Offline High-Speed 4Hz (8 Graficos) gerado em: {OUT_HTML}")


if __name__ == "__main__":
    main()
'''


def main():
    print("=================================================================")
    print("  ATALAIA 3 — AJUSTE 9: STREAM OFFLINE 4Hz (250ms) + 8 GRÁFICOS")
    print("=================================================================")
    update_firmware_fast_offline()

    off1_path = os.path.join(OFFLINE_DIR, "offline1.py")
    write_utf8(off1_path, OFFLINE1_FAST_PY)
    write_utf8(os.path.join(SCRIPTS_DIR, "offline1.py"), OFFLINE1_FAST_PY)
    subprocess.run(["python", off1_path], check=True)

    print("\n[CONCLUIDO] Recompile/envie o sketch no Arduino IDE e abra offline\\ABRIR_OFFLINE.bat!")


if __name__ == "__main__":
    main()