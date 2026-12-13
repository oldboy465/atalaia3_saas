import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW = os.path.join(ROOT, "firmware", "atalaia3_saas")
FW_DATA = os.path.join(ROOT, "firmware", "data")
SAAS = os.path.join(ROOT, "saas_vercel")

# =============================================================================
# FRONTEND SAAS VERCEL (DESIGN ROBUSTO, ESTATÍSTICA AVANÇADA, DERIVADAS & BRUTOS)
# =============================================================================
ADV_SAAS_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ATALAIA 3 — TELEMETRIA ANALÍTICA &amp; CONTROLE v6.2</title>
  <link rel="stylesheet" href="/style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand-area">
        <div class="logo-dot"></div>
        <div>
          <h1>ATALAIA 3 <span class="tag">ANALÍTICA v6.2</span></h1>
          <small id="metaInfo">Sincronizando telemetria serverless...</small>
        </div>
      </div>
      <div class="top-actions">
        <span class="pill" id="connPill">OFFLINE</span>
        <span class="pill" id="riskPill">RISCO: --</span>
        <span class="pill" id="authPill">VISITANTE</span>
        <input type="password" id="adminPass" placeholder="Senha Mestre" />
        <button class="btn pri" id="btnLogin">Entrar</button>
        <button class="btn" id="btnLogout" style="display:none">Sair</button>
      </div>
    </header>

    <!-- 8 KPIS PRIMÁRIOS COM INDICADORES DERIVADOS -->
    <section class="kpis">
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">Temperatura (DHT22 • D4)</span><span class="badge-mini" id="bTempTrend">--</span></div>
        <strong id="kTemp">--.- °C</strong>
        <small id="kTempSub">dT/dt: -- °C/m | Orvalho: -- °C</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">Umidade &amp; Psicrometria (D4)</span><span class="badge-mini" id="bComfort">--</span></div>
        <strong id="kHum">--.- %</strong>
        <small id="kDew">Sensação: --.- °C | Spread: -- °C</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">MQ-135 Ar/VOC (D34)</span><span class="badge-mini" id="bMq135">ADC --</span></div>
        <strong id="kMq">-.-- Rs/R0</strong>
        <small id="kMqSub">Est.: -- PPM | Tensão: -.--V</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">MQ-2 Gás/Fumaça (D35)</span><span class="badge-mini" id="bMq2">ADC --</span></div>
        <strong id="kMq2">-.-- Rs/R0</strong>
        <small id="kMq2Sub">GLP: -- PPM | Tensão: -.--V</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">SW-520D Inclinação (D23)</span><span class="badge-mini" id="bTiltState">--</span></div>
        <strong id="kTilt">ESTÁVEL</strong>
        <small id="kCls">--</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">Servo SG90 (D13)</span><span class="badge-mini" id="bServoMode">MANUAL</span></div>
        <strong id="kServo">90°</strong>
        <small id="kServoSub">PWM 50Hz • Eixo Central</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">Áudio &amp; Coleta (D14)</span><span class="badge-mini" id="bAudioMode">--</span></div>
        <strong id="kAudio">SUAVE</strong>
        <small id="kAudioSub">Bip Coleta: -- | Mudo: --</small>
      </div>
      <div class="kpi">
        <div class="kpi-top"><span class="lbl">SoC ESP32 &amp; Flash</span><span class="badge-mini" id="bRssi">-- dBm</span></div>
        <strong id="kHeap">--- KB</strong>
        <small id="kStore">CPU: -- °C | Buffer: 0/4320</small>
      </div>
    </section>

    <!-- GRÁFICO MULTIVARIADO + CENTRAL DE COMANDO -->
    <div class="grid-main">
      <div class="card">
        <div class="card-head">
          <h2>Série Temporal, Derivadas e Tendência</h2>
          <div class="row">
            <select id="selMetric">
              <option value="multi" selected>Multivariada (Temp + Umid + MQ-135/MQ-2)</option>
              <option value="temp_psychro">Térmica (Temp + Orvalho + Sensação)</option>
              <option value="gases_ppm">Gases Estimados (MQ-135 vs MQ-2 PPM)</option>
              <option value="derivatives">Derivadas 1ª Ordem (ΔTemp / ΔRsR0)</option>
            </select>
            <select id="selLimit">
              <option value="60">60 pts (10m)</option>
              <option value="180" selected>180 pts (30m)</option>
              <option value="360">360 pts (1h)</option>
              <option value="1000">1000 pts</option>
            </select>
            <button class="btn" id="btnCsv">Exportar CSV</button>
            <button class="btn" id="btnWpp">WhatsApp</button>
          </div>
        </div>
        <div class="chart-box"><canvas id="mainChart"></canvas></div>
      </div>

      <div class="card">
        <h2>Central de Atuação &amp; Proteção Acústica</h2>

        <div class="servo-panel">
          <div class="servo-head">
            <span>Posicionamento Servo SG90 (<strong>D13</strong>)</span>
            <strong id="servoTargetLbl">90°</strong>
          </div>
          <input type="range" id="servoSlider" min="0" max="180" value="90" />
          <div class="servo-presets">
            <button class="btn" onclick="setServoPreset(0)">0°</button>
            <button class="btn" onclick="setServoPreset(45)">45°</button>
            <button class="btn pri" onclick="setServoPreset(90)">90°</button>
            <button class="btn" onclick="setServoPreset(135)">135°</button>
            <button class="btn" onclick="setServoPreset(180)">180°</button>
            <button class="btn ok" onclick="sendCmd('servo',{angle:Number(document.getElementById('servoSlider').value)})">Aplicar</button>
            <button class="btn warn" onclick="sendCmd('servo',{sweep:true})">Varredura</button>
          </div>
        </div>

        <div class="cmd-grid">
          <button class="btn ok" onclick="sendCmd('arm_tilt')">Armar SW-520D (D23)</button>
          <button class="btn warn" onclick="sendCmd('disarm_tilt')">Desarmar SW-520D</button>
          <button class="btn ok" onclick="sendCmd('beep_collect',{enabled:true})">Bip Coleta Suave ON</button>
          <button class="btn warn" onclick="sendCmd('beep_collect',{enabled:false})">Bip Coleta OFF</button>
          <button class="btn err" onclick="sendCmd('mute')">Silenciar Tudo (5m)</button>
          <button class="btn ok" onclick="sendCmd('unmute')">Reativar Áudio</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:0})">Toque Cadenciado</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:1})">Toque Progressivo</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'short'})">Testar Bip Coleta (35ms)</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'ambulance'})">Testar Alarme SW</button>
          <button class="btn" onclick="sendCmd('led',{led:'green',mode:0,pwm:160})">LED Verde Auto (D25)</button>
          <button class="btn" onclick="sendCmd('led',{led:'blue',mode:0,pwm:180})">LED Azul Auto (D26)</button>
          <button class="btn" onclick="sendCmd('led',{led:'red',mode:0,pwm:220})">LED Vermelho Auto (D27)</button>
          <button class="btn warn" onclick="sendCmd('calibrate_mq')">Calibrar MQ-135 + MQ-2</button>
          <button class="btn err" onclick="if(confirm('Limpar Flash do ESP32?')) sendCmd('clear_storage')">Limpar Flash ESP32</button>
          <button class="btn err" onclick="if(confirm('Reiniciar ESP32?')) sendCmd('reboot')">Reiniciar ESP32</button>
        </div>
        <div id="pendingBox" class="pending-box">Nenhum comando pendente na fila.</div>
      </div>
    </div>

    <!-- PAINEL ESTATÍSTICO AVANÇADO (MOMENTOS, QUANTIS, IC95%, DERIVADAS E CORRELAÇÕES) -->
    <div class="card" style="margin-bottom:14px">
      <div class="card-head">
        <h2>Análise Estatística Avançada, Derivadas e Correlações da Janela</h2>
        <div class="row" id="corrBadges"></div>
      </div>
      <div class="table-wrap">
        <table class="stats-table">
          <thead>
            <tr>
              <th>Variável</th>
              <th>Último</th>
              <th>Média ± DP</th>
              <th>Mediana (IIQ)</th>
              <th>Mín — Máx</th>
              <th>CV (%)</th>
              <th>Assimetria / Curtose</th>
              <th>IC 95% Média</th>
              <th>Derivada Média (Δ/amostra)</th>
              <th>Inclinação OLS (/min)</th>
            </tr>
          </thead>
          <tbody id="advStatsBody"></tbody>
        </table>
      </div>
    </div>

    <!-- MATRIZ DE HARDWARE + DADOS BRUTOS ABSOLUTOS E TRABALHADOS -->
    <div class="grid-main">
      <div class="card">
        <h2>Matriz de Hardware &amp; Diagnóstico Elétrico (ESP32 30 Pinos)</h2>
        <div id="hwMatrix" class="hw-grid"></div>
      </div>

      <div class="card">
        <h2>Auditoria de Eventos Recentes</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ID</th><th>Uptime</th><th>Cat</th><th>Sev</th><th>Descrição</th></tr></thead>
            <tbody id="eventsBody"></tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TABELA DE DADOS BRUTOS ABSOLUTOS E INDICADORES TRABALHADOS -->
    <div class="card" style="margin-top:14px">
      <div class="card-head">
        <h2>Telemetria Granular: Dados Brutos Absolutos (ADC / Tensão / Rs) e Indicadores Trabalhados</h2>
        <small>Últimas 20 amostras sincronizadas</small>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Seq</th>
              <th>Hora</th>
              <th>Temp (°C)</th>
              <th>Umid (%)</th>
              <th>Orvalho (°C)</th>
              <th>Sensação (°C)</th>
              <th>MQ135 ADC</th>
              <th>MQ135 Rs/R0</th>
              <th>MQ2 ADC</th>
              <th>MQ2 Rs/R0</th>
              <th>MQ2 Est.</th>
              <th>SG90</th>
              <th>SW-520D</th>
              <th>Risco</th>
            </tr>
          </thead>
          <tbody id="rawTableBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
'''

ADV_SAAS_CSS = r''':root {
  --bg: #04080e;
  --panel: #0a121d;
  --panel2: #111d2e;
  --border: #1b314b;
  --txt: #e2e8f0;
  --muted: #7c93b0;
  --acc: #00f0ff;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--txt); font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; line-height: 1.42; }
.shell { max-width: 1520px; margin: 0 auto; padding: 16px; }
.topbar {
  background: linear-gradient(135deg, #0a121d 0%, #0f1b2b 100%);
  border: 1px solid var(--border); border-radius: 12px;
  padding: 14px 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px;
}
.brand-area { display: flex; align-items: center; gap: 12px; }
.logo-dot { width: 12px; height: 12px; border-radius: 50%; background: var(--acc); box-shadow: 0 0 12px var(--acc); }
h1 { font-size: 1.15rem; color: #f8fafc; letter-spacing: 0.8px; }
.tag { background: rgba(0, 240, 255, 0.14); border: 1px solid var(--acc); color: var(--acc); font-size: 0.68rem; padding: 2px 7px; border-radius: 4px; margin-left: 6px; }
small { color: var(--muted); font-size: 0.77rem; }
.top-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.pill { background: var(--panel2); border: 1px solid var(--border); padding: 5px 11px; border-radius: 999px; font-size: 0.74rem; font-weight: 700; }
input[type="password"], select { background: var(--bg); color: var(--txt); border: 1px solid var(--border); border-radius: 7px; padding: 7px 10px; font-size: 0.8rem; }
.btn { background: var(--panel2); color: var(--txt); border: 1px solid var(--border); border-radius: 7px; padding: 7px 11px; font-size: 0.78rem; font-weight: 600; cursor: pointer; transition: border-color .15s, transform .1s; }
.btn:hover { border-color: var(--acc); }
.btn:active { transform: scale(0.98); }
.btn.pri { background: #0369a1; border-color: var(--acc); color: #fff; }
.btn.ok { background: #065f46; border-color: var(--ok); color: #ecfdf5; }
.btn.warn { background: #78350f; border-color: var(--warn); color: #fffbeb; }
.btn.err { background: #7f1d1d; border-color: var(--err); color: #fef2f2; }

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: 10px; margin-bottom: 14px; }
.kpi { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; transition: border-color .2s; }
.kpi:hover { border-color: var(--acc); }
.kpi-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; }
.kpi .lbl { font-size: 0.69rem; color: var(--muted); text-transform: uppercase; font-weight: 600; }
.badge-mini { font-size: 0.65rem; background: var(--panel2); border: 1px solid var(--border); padding: 1px 6px; border-radius: 4px; color: var(--acc); font-family: monospace; }
.kpi strong { display: block; font-size: 1.32rem; margin: 5px 0 3px; color: #f8fafc; font-variant-numeric: tabular-nums; }

.grid-main { display: grid; grid-template-columns: 1.3fr 1fr; gap: 14px; margin-bottom: 14px; }
@media (max-width: 1024px) { .grid-main { grid-template-columns: 1fr; } }

.card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 15px; }
.card h2 { font-size: 0.95rem; color: var(--acc); margin-bottom: 11px; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.row { display: flex; gap: 7px; flex-wrap: wrap; align-items: center; }
.chart-box { position: relative; height: 330px; width: 100%; }

.servo-panel { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 11px; margin-bottom: 11px; }
.servo-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; font-size: 0.83rem; }
.servo-head strong { color: var(--acc); font-size: 1rem; }
input[type="range"] { width: 100%; accent-color: var(--acc); margin: 5px 0 8px; cursor: pointer; }
.servo-presets { display: flex; flex-wrap: wrap; gap: 6px; }

.cmd-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 7px; }
.pending-box { margin-top: 11px; padding: 8px 10px; background: var(--bg); border: 1px dashed var(--border); border-radius: 7px; font-size: 0.77rem; color: var(--muted); }

.hw-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 8px; }
.hw-card { background: var(--bg); border: 1px solid var(--border); border-left: 3px solid var(--ok); border-radius: 7px; padding: 9px 11px; }
.hw-card.warn { border-left-color: var(--warn); }
.hw-card .hw-top { display: flex; justify-content: space-between; font-size: 0.75rem; font-weight: 700; color: var(--acc); }
.hw-card .hw-val { font-size: 0.86rem; margin-top: 3px; color: var(--txt); }
.hw-card .hw-sub { font-size: 0.7rem; color: var(--muted); margin-top: 2px; }

.table-wrap { max-height: 310px; overflow: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.78rem; font-variant-numeric: tabular-nums; }
th, td { padding: 7px 9px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap; }
th { color: var(--muted); position: sticky; top: 0; background: var(--panel2); font-size: 0.71rem; text-transform: uppercase; z-index: 2; }
.stats-table td:first-child { font-weight: 700; color: var(--acc); }

#toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.82rem; display: none; z-index: 99; }
'''

ADV_SAAS_APP_JS = r'''let chart = null;
let lastData = null;

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._t);
  window._t = setTimeout(() => (el.style.display = 'none'), 3000);
}

function setServoPreset(ang) {
  const sl = document.getElementById('servoSlider');
  const lbl = document.getElementById('servoTargetLbl');
  if (sl) sl.value = ang;
  if (lbl) lbl.textContent = `${ang}°`;
}

function initChart() {
  const ctx = document.getElementById('mainChart').getContext('2d');
  chart = new Chart(ctx, {
    type: 'line',
    data: { labels: [], datasets: [] },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      interaction: { mode: 'index', intersect: false },
      scales: {
        y: { type: 'linear', position: 'left', grid: { color: '#1b314b' } },
        y1: { type: 'linear', position: 'right', grid: { drawOnChartArea: false } }
      }
    }
  });
}

function updateChartDatasets(series) {
  if (!chart || !Array.isArray(series)) return;
  const mode = document.getElementById('selMetric').value;
  chart.data.labels = series.map((s) => new Date(s.ts * 1000).toLocaleTimeString('pt-BR'));

  if (mode === 'temp_psychro') {
    chart.data.datasets = [
      { label: 'Temp (°C)', data: series.map((s) => s.t), borderColor: '#f97316', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Ponto Orvalho (°C)', data: series.map((s) => s.dp), borderColor: '#38bdf8', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Sensação Térmica (°C)', data: series.map((s) => s.hi), borderColor: '#ef4444', borderDash: [4, 3], tension: 0.25, pointRadius: 1, yAxisID: 'y' }
    ];
  } else if (mode === 'gases_ppm') {
    chart.data.datasets = [
      { label: 'MQ-135 Est. (PPM)', data: series.map((s) => s.mq_e), borderColor: '#10b981', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'MQ-2 GLP/Fumaça (PPM)', data: series.map((s) => Number(s.mq2_e ?? 0)), borderColor: '#eab308', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' }
    ];
  } else if (mode === 'derivatives') {
    const dTemp = series.map((s, i) => (i === 0 ? 0 : Number((s.t - series[i - 1].t).toFixed(3))));
    const dMq2 = series.map((s, i) => (i === 0 ? 0 : Number(((s.mq2_r ?? 1) - (series[i - 1].mq2_r ?? 1)).toFixed(4))));
    chart.data.datasets = [
      { label: 'ΔTemp (°C/amostra)', data: dTemp, borderColor: '#f97316', tension: 0.2, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'ΔMQ-2 Rs/R0', data: dMq2, borderColor: '#eab308', tension: 0.2, pointRadius: 1.5, yAxisID: 'y1' }
    ];
  } else {
    chart.data.datasets = [
      { label: 'Temp (°C)', data: series.map((s) => s.t), borderColor: '#f97316', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'Umidade (%)', data: series.map((s) => s.h), borderColor: '#00f0ff', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
      { label: 'MQ-135 Rs/R0', data: series.map((s) => s.mq_r), borderColor: '#10b981', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' },
      { label: 'MQ-2 Rs/R0', data: series.map((s) => Number(s.mq2_r ?? 1)), borderColor: '#eab308', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' }
    ];
  }
  chart.update();
}

async function login() {
  const password = document.getElementById('adminPass').value;
  const r = await fetch('/api/auth', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'login', password })
  });
  const j = await r.json();
  toast(j.message || j.error || 'OK');
  if (j.ok) {
    document.getElementById('adminPass').value = '';
    poll();
  }
}

async function logout() {
  await fetch('/api/auth', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'logout' })
  });
  toast('Sessão encerrada');
  poll();
}

async function sendCmd(action, extra = {}) {
  const r = await fetch('/api/command', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ station_id: 'ATALAIA-03', action, ...extra })
  });
  const j = await r.json();
  toast(j.message || j.error || 'OK');
  poll();
}

function exportCsv() {
  if (!lastData || !Array.isArray(lastData.series)) return;
  const header = 'seq;timestamp;uptime_sec;temp_c;humidity_pct;heat_index_c;dew_point_c;mq135_raw;mq135_ratio;mq135_ppm;mq2_raw;mq2_ratio;mq2_ppm;servo_deg;tilt;risk\n';
  const rows = lastData.series.map((s) =>
    `${s.seq};${new Date(s.ts * 1000).toISOString()};${s.up};${s.t};${s.h};${s.hi};${s.dp};${s.mq_raw ?? 0};${s.mq_r};${s.mq_e};${s.mq2_raw ?? 0};${s.mq2_r ?? 1};${s.mq2_e ?? 0};${s.srv ?? 90};${s.tilt ? 1 : 0};${s.risk}`
  ).join('\n');
  const blob = new Blob(['\uFEFF' + header + rows], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `atalaia3_analitica_${Date.now()}.csv`;
  a.click();
}

function copyWhatsappSummary() {
  if (!lastData || !lastData.latest) return;
  const l = lastData.latest;
  const txt =
    `*ATALAIA 3 — TELEMETRIA ANALÍTICA v6.2*\n` +
    `• Status: ${l.online ? 'ONLINE' : 'OFFLINE'} (há ${l.age_sec}s)\n` +
    `• Temperatura: ${Number(l.temperature).toFixed(1)} °C (dT/dt: ${Number(l.temp_rate_min).toFixed(2)} °C/m) | Umidade: ${Number(l.humidity).toFixed(1)} %\n` +
    `• Orvalho: ${Number(l.dew_point).toFixed(1)} °C | Sensação: ${Number(l.heat_index).toFixed(1)} °C\n` +
    `• MQ-135 (D34): Rs/R0=${Number(l.mq_ratio).toFixed(2)} | Est.: ${Number(l.mq_ppm_est).toFixed(0)} PPM\n` +
    `• MQ-2 (D35): Rs/R0=${Number(l.mq2_ratio ?? 1).toFixed(2)} | GLP/Fumaça: ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM\n` +
    `• SW-520D (D23): ${l.tilt_active ? 'ALARME 3.5s!' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)')} | SG90 (D13): ${l.servo_angle ?? 90}°\n` +
    `• Risco: ${l.risk_name} (${l.classifier})`;
  navigator.clipboard.writeText(txt).then(() => toast('Resumo copiado para WhatsApp!'));
}

function renderHwMatrix(l) {
  const items = [
    { name: 'DHT22 Clima', pin: 'D4', val: `${Number(l.temperature).toFixed(2)}°C / ${Number(l.humidity).toFixed(1)}%`, sub: `Orvalho ${Number(l.dew_point).toFixed(1)}°C | dT/dt ${Number(l.temp_rate_min).toFixed(2)}°C/m`, warn: false },
    { name: 'MQ-135 Ar/VOC', pin: 'D34 (ADC1)', val: `Rs/R0 ${Number(l.mq_ratio).toFixed(3)} • ${Number(l.mq_ppm_est).toFixed(0)} PPM`, sub: `Bruto ADC: ${l.mq_raw} | Pino: ${Number(l.mq_voltage).toFixed(3)}V | Rs: ${Number(l.mq_rs_kohm).toFixed(1)}kΩ`, warn: Number(l.mq_ratio) < 0.45 },
    { name: 'MQ-2 Gás/Fumaça', pin: 'D35 (ADC1)', val: `Rs/R0 ${Number(l.mq2_ratio ?? 1).toFixed(3)} • ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM`, sub: `Bruto ADC: ${l.mq2_raw ?? 0} | Pino: ${Number(l.mq2_voltage ?? 0).toFixed(3)}V | Rs: ${Number(l.mq2_rs_kohm ?? 0).toFixed(1)}kΩ`, warn: Number(l.mq2_ratio ?? 1) < 0.45 },
    { name: 'SW-520D Inclinação', pin: 'D23', val: l.tilt_active ? 'ALARME ATIVO (3.5s)' : (l.tilt_logic ? 'ESTADO LOW (1)' : 'ESTADO HIGH (0)'), sub: `Eventos: ${l.tilt_events} | ${l.tilt_armed ? 'Armado (Cooldown 8s)' : 'Desarmado'}`, warn: Boolean(l.tilt_active) },
    { name: 'Servo Motor SG90', pin: 'D13 (LEDC3)', val: `Ângulo Atual: ${l.servo_angle ?? 90}°`, sub: l.servo_auto ? 'Atuação Auto-Alerta ON' : 'Controle Manual Preciso', warn: false },
    { name: 'Buzzer Ativo 5V', pin: 'D14', val: l.buzzer_muted ? 'SILENCIADO' : 'OPERACIONAL', sub: `Bip Coleta (35ms): ${l.collection_beep ? 'ON' : 'OFF'}`, warn: Boolean(l.buzzer_muted) },
    { name: 'LEDs PWM Status', pin: 'D25/D26/D27', val: 'Verde • Azul • Vermelho', sub: `Classificador: ${l.classifier}`, warn: Number(l.risk_level) >= 2 }
  ];
  document.getElementById('hwMatrix').innerHTML = items.map((c) => `
    <div class="hw-card ${c.warn ? 'warn' : ''}">
      <div class="hw-top"><span>${c.name}</span><span>${c.pin}</span></div>
      <div class="hw-val"><strong>${c.val}</strong></div>
      <div class="hw-sub">${c.sub}</div>
    </div>
  `).join('');
}

function renderAdvancedAnalytics(a) {
  if (!a) return;
  const rows = [
    ['Temperatura (°C)', a.temp, 2],
    ['Umidade Relativa (%)', a.hum, 1],
    ['Ponto de Orvalho (°C)', a.dew, 2],
    ['MQ-135 Razão Rs/R0', a.mq_ratio, 3],
    ['MQ-135 Est. (PPM)', a.mq_ppm, 1],
    ['MQ-2 Razão Rs/R0', a.mq2_ratio, 3],
    ['MQ-2 GLP/Fumaça (PPM)', a.mq2_ppm, 1]
  ];

  document.getElementById('advStatsBody').innerHTML = rows.map(([label, st, dec]) => {
    if (!st) return `<tr><td>${label}</td><td colspan="9">Aguardando amostras suficientes (n &ge; 2)</td></tr>`;
    return `
      <tr>
        <td>${label}</td>
        <td><strong>${st.last.toFixed(dec)}</strong></td>
        <td>${st.mean.toFixed(dec)} ± ${st.std.toFixed(dec)}</td>
        <td>${st.median.toFixed(dec)} (${st.iqr.toFixed(dec)})</td>
        <td>${st.min.toFixed(dec)} — ${st.max.toFixed(dec)}</td>
        <td>${st.cv_pct.toFixed(1)}%</td>
        <td>${st.skewness.toFixed(2)} / ${st.kurtosis.toFixed(2)}</td>
        <td>[${st.ci95_low.toFixed(dec)} ; ${st.ci95_high.toFixed(dec)}]</td>
        <td>${st.mean_diff >= 0 ? '+' : ''}${st.mean_diff.toFixed(dec + 1)}</td>
        <td>${st.ols_slope_min >= 0 ? '+' : ''}${st.ols_slope_min.toFixed(dec + 1)}/m</td>
      </tr>
    `;
  }).join('');

  if (a.correlations) {
    const c = a.correlations;
    document.getElementById('corrBadges').innerHTML = `
      <span class="badge-mini">Pearson r(T×U): ${c.tu_pearson.toFixed(2)}</span>
      <span class="badge-mini">Spearman ρ(T×U): ${c.tu_spearman.toFixed(2)}</span>
      <span class="badge-mini">r(MQ135×MQ2): ${c.mq_pearson.toFixed(2)}</span>
    `;
  }
}

function renderRawTable(series) {
  if (!Array.isArray(series)) return;
  const recent = series.slice(-20).reverse();
  document.getElementById('rawTableBody').innerHTML = recent.map((s) => `
    <tr>
      <td>#${s.seq}</td>
      <td>${new Date(s.ts * 1000).toLocaleTimeString('pt-BR')}</td>
      <td>${Number(s.t).toFixed(2)}</td>
      <td>${Number(s.h).toFixed(1)}</td>
      <td>${Number(s.dp).toFixed(1)}</td>
      <td>${Number(s.hi).toFixed(1)}</td>
      <td>${s.mq_raw ?? '--'}</td>
      <td>${Number(s.mq_r).toFixed(3)}</td>
      <td>${s.mq2_raw ?? '--'}</td>
      <td>${Number(s.mq2_r ?? 1).toFixed(3)}</td>
      <td>${Number(s.mq2_e ?? 0).toFixed(0)}</td>
      <td>${s.srv ?? 90}°</td>
      <td>${s.tilt ? 'ALERTA' : 'OK'}</td>
      <td>${s.risk}</td>
    </tr>
  `).join('');
}

async function poll() {
  try {
    const limit = document.getElementById('selLimit').value;
    const r = await fetch(`/api/telemetry?station=ATALAIA-03&limit=${limit}`, { cache: 'no-store' });
    const d = await r.json();
    if (!d.ok) return;
    lastData = d;

    const authPill = document.getElementById('authPill');
    authPill.textContent = d.authenticated ? 'ADMIN' : 'VISITANTE';
    authPill.style.color = d.authenticated ? '#10b981' : '#94a3b8';
    document.getElementById('btnLogin').style.display = d.authenticated ? 'none' : 'inline-block';
    document.getElementById('adminPass').style.display = d.authenticated ? 'none' : 'inline-block';
    document.getElementById('btnLogout').style.display = d.authenticated ? 'inline-block' : 'none';

    const l = d.latest;
    if (l) {
      const connPill = document.getElementById('connPill');
      connPill.textContent = l.online ? `ONLINE (${l.age_sec}s)` : `OFFLINE (${l.age_sec}s)`;
      connPill.style.color = l.online ? '#10b981' : '#ef4444';

      document.getElementById('riskPill').textContent = `RISCO: ${l.risk_name}`;
      document.getElementById('metaInfo').textContent =
        `${l.station_id} • Sessão #${l.session_id} • Amostra #${l.sample_seq} • Local: ${l.location_place || 'N/D'}`;

      const rate = Number(l.temp_rate_min);
      document.getElementById('bTempTrend').textContent = rate > 0.05 ? 'SUBINDO' : (rate < -0.05 ? 'CAINDO' : 'ESTÁVEL');
      document.getElementById('kTemp').textContent = `${Number(l.temperature).toFixed(1)} °C`;
      document.getElementById('kTempSub').textContent = `dT/dt: ${rate.toFixed(2)} °C/m | Orvalho: ${Number(l.dew_point).toFixed(1)} °C`;

      const spread = Number(l.temperature) - Number(l.dew_point);
      document.getElementById('bComfort').textContent = spread <= 1.5 ? 'CONDENSAÇÃO' : 'NOMINAL';
      document.getElementById('kHum').textContent = `${Number(l.humidity).toFixed(1)} %`;
      document.getElementById('kDew').textContent = `Sensação: ${Number(l.heat_index).toFixed(1)} °C | Spread: ${spread.toFixed(1)} °C`;

      document.getElementById('bMq135').textContent = `ADC ${l.mq_raw}`;
      document.getElementById('kMq').textContent = `${Number(l.mq_ratio).toFixed(2)} Rs/R0`;
      document.getElementById('kMqSub').textContent = `Est.: ${Number(l.mq_ppm_est).toFixed(0)} PPM | ${Number(l.mq_voltage).toFixed(2)}V`;

      document.getElementById('bMq2').textContent = `ADC ${l.mq2_raw ?? 0}`;
      document.getElementById('kMq2').textContent = `${Number(l.mq2_ratio ?? 1).toFixed(2)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `GLP: ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM | ${Number(l.mq2_voltage ?? 0).toFixed(2)}V`;

      document.getElementById('bTiltState').textContent = l.tilt_logic ? 'LOW(1)' : 'HIGH(0)';
      document.getElementById('kTilt').textContent = l.tilt_active ? 'ALARME 3.5s!' : 'ESTÁVEL';
      document.getElementById('kCls').textContent = `${l.classifier} (${l.tilt_events} evts)`;

      document.getElementById('bServoMode').textContent = l.servo_auto ? 'AUTO' : 'MANUAL';
      document.getElementById('kServo').textContent = `${l.servo_angle ?? 90}°`;
      document.getElementById('kServoSub').textContent = `PWM 50Hz • ${l.servo_auto ? 'Auto-Alerta' : 'Eixo Fixo'}`;

      document.getElementById('bAudioMode').textContent = l.buzzer_muted ? 'MUDO' : 'ATIVO';
      document.getElementById('kAudio').textContent = l.collection_beep ? 'BIP 35ms' : 'SILENCIOSO';
      document.getElementById('kAudioSub').textContent = `Coleta: ${l.collection_beep ? 'ON' : 'OFF'} | Mudo: ${l.buzzer_muted ? 'SIM' : 'NÃO'}`;

      document.getElementById('bRssi').textContent = `${l.wifi_rssi} dBm`;
      document.getElementById('kHeap').textContent = `${Math.round(l.free_heap / 1024)} KB`;
      document.getElementById('kStore').textContent = `CPU: ${Number(l.cpu_temp).toFixed(1)} °C | ${l.storage_used}/${l.storage_cap}`;

      renderHwMatrix(l);
    }

    updateChartDatasets(d.series);
    renderAdvancedAnalytics(d.analytics);
    renderRawTable(d.series);

    document.getElementById('eventsBody').innerHTML = (d.events || [])
      .map((e) => `<tr><td>#${e.esp_event_id}</td><td>${e.up}s</td><td>${e.cat}</td><td>${e.sev}</td><td>${e.desc}</td></tr>`)
      .join('');

    const pend = d.pending_commands || [];
    document.getElementById('pendingBox').textContent = pend.length
      ? `Comandos aguardando próximo pulso do ESP32: ${pend.map((c) => c.action).join(', ')}`
      : 'Nenhum comando pendente na fila.';
  } catch (_) {}
}

document.addEventListener('DOMContentLoaded', () => {
  initChart();
  document.getElementById('btnLogin').addEventListener('click', login);
  document.getElementById('btnLogout').addEventListener('click', logout);
  document.getElementById('btnCsv').addEventListener('click', exportCsv);
  document.getElementById('btnWpp').addEventListener('click', copyWhatsappSummary);
  document.getElementById('selLimit').addEventListener('change', poll);
  document.getElementById('selMetric').addEventListener('change', () => {
    if (lastData && lastData.series) updateChartDatasets(lastData.series);
  });
  const sl = document.getElementById('servoSlider');
  if (sl) {
    sl.addEventListener('input', () => {
      document.getElementById('servoTargetLbl').textContent = `${sl.value}°`;
    });
  }
  poll();
  setInterval(poll, 3000);
});
'''

ADV_TELEMETRY_JS = r'''import { sql } from '../lib/db.js';
import { applySecurityHeaders, verifyAdminSession, sanitizeStr } from '../lib/security.js';

function calcAdvancedStats(arr, timestampsSec = []) {
  const n = arr.length;
  if (n < 2) return null;
  const sorted = [...arr].sort((a, b) => a - b);
  const mean = arr.reduce((s, v) => s + v, 0) / n;

  let m2 = 0, m3 = 0, m4 = 0;
  for (let i = 0; i < n; i++) {
    const d = arr[i] - mean;
    const d2 = d * d;
    m2 += d2;
    m3 += d2 * d;
    m4 += d2 * d2;
  }
  const variance = m2 / (n - 1);
  const std = Math.sqrt(Math.max(0, variance));
  const skewness = (std > 1e-6 && n >= 3) ? ((m3 / n) / Math.pow(std, 3)) : 0;
  const kurtosis = (std > 1e-6 && n >= 4) ? (((m4 / n) / Math.pow(std, 4)) - 3) : 0;

  const seMean = std / Math.sqrt(n);
  const ci95Low = mean - 1.96 * seMean;
  const ci95High = mean + 1.96 * seMean;

  let sumDiff = 0;
  for (let i = 1; i < n; i++) sumDiff += (arr[i] - arr[i - 1]);
  const meanDiff = sumDiff / (n - 1);

  let olsSlopeMin = 0;
  if (timestampsSec.length === n && timestampsSec[n - 1] > timestampsSec[0]) {
    const t0 = timestampsSec[0];
    const tMin = timestampsSec.map((t) => (t - t0) / 60);
    const meanT = tMin.reduce((s, v) => s + v, 0) / n;
    let num = 0, den = 0;
    for (let i = 0; i < n; i++) {
      num += (tMin[i] - meanT) * (arr[i] - mean);
      den += (tMin[i] - meanT) ** 2;
    }
    if (den > 1e-6) olsSlopeMin = num / den;
  }

  const q = (p) => {
    const pos = p * (n - 1);
    const lo = Math.floor(pos);
    const hi = Math.ceil(pos);
    return sorted[lo] + (pos - lo) * (sorted[hi] - sorted[lo]);
  };

  return {
    n,
    last: arr[n - 1],
    mean,
    median: q(0.5),
    min: sorted[0],
    max: sorted[n - 1],
    std,
    cv_pct: Math.abs(mean) > 1e-6 ? (std / Math.abs(mean)) * 100 : 0,
    q1: q(0.25),
    q3: q(0.75),
    iqr: q(0.75) - q(0.25),
    skewness,
    kurtosis,
    ci95_low: ci95Low,
    ci95_high: ci95High,
    mean_diff: meanDiff,
    ols_slope_min: olsSlopeMin
  };
}

function calcPearson(x, y) {
  const n = Math.min(x.length, y.length);
  if (n < 4) return 0;
  const mx = x.reduce((s, v) => s + v, 0) / n;
  const my = y.reduce((s, v) => s + v, 0) / n;
  let num = 0, dx2 = 0, dy2 = 0;
  for (let i = 0; i < n; i++) {
    const dx = x[i] - mx;
    const dy = y[i] - my;
    num += dx * dy;
    dx2 += dx * dx;
    dy2 += dy * dy;
  }
  return (dx2 > 1e-9 && dy2 > 1e-9) ? (num / Math.sqrt(dx2 * dy2)) : 0;
}

function calcSpearman(x, y) {
  const n = Math.min(x.length, y.length);
  if (n < 4) return 0;
  const rank = (arr) => arr.map((v) => {
    let less = 0, eq = 0;
    for (let j = 0; j < n; j++) {
      if (arr[j] < v) less++;
      else if (Math.abs(arr[j] - v) < 1e-6) eq++;
    }
    return less + 0.5 * (eq - 1) + 1;
  });
  return calcPearson(rank(x), rank(y));
}

export default async function handler(req, res) {
  applySecurityHeaders(res);
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method Not Allowed' });
  }

  const stationId = sanitizeStr(req.query.station || 'ATALAIA-03', 32);
  const limit = Math.min(Math.max(parseInt(req.query.limit || '180', 10), 10), 1000);
  const isAdmin = verifyAdminSession(req);

  try {
    const { rows: latestRows } = await sql`
      SELECT * FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY recorded_at DESC
      LIMIT 1
    `;

    const { rows: seriesRows } = await sql`
      SELECT
        sample_seq AS seq,
        EXTRACT(EPOCH FROM recorded_at)::BIGINT AS ts,
        uptime_sec AS up,
        temperature AS t,
        humidity AS h,
        heat_index AS hi,
        dew_point AS dp,
        mq_raw,
        mq_ratio AS mq_r,
        mq_ppm_est AS mq_e,
        COALESCE(mq2_raw, 0) AS mq2_raw,
        COALESCE(mq2_ratio, 1) AS mq2_r,
        COALESCE(mq2_ppm_est, 0) AS mq2_e,
        COALESCE(servo_angle, 90) AS srv,
        tilt_active AS tilt,
        risk_level AS risk,
        cpu_temp,
        free_heap,
        wifi_rssi
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY recorded_at DESC
      LIMIT ${limit}
    `;

    const { rows: eventRows } = await sql`
      SELECT id, esp_event_id, uptime_sec AS up, category AS cat, severity AS sev, source AS src, description AS desc, created_at
      FROM device_events
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC
      LIMIT 30
    `;

    const { rows: pendingRows } = await sql`
      SELECT id, action, status, created_at
      FROM device_commands
      WHERE station_id = ${stationId} AND status = 'PENDING'
      ORDER BY id ASC
      LIMIT 10
    `;

    const series = seriesRows.reverse();
    const latest = latestRows[0] || null;

    if (latest) {
      const ageSec = Math.max(0, Math.floor((Date.now() - new Date(latest.recorded_at).getTime()) / 1000));
      latest.age_sec = ageSec;
      latest.online = ageSec <= 35;
      if (!isAdmin) {
        latest.local_ip = '[OCULTO - LOGIN ADMIN]';
        if (latest.lat != null) latest.lat = Number(latest.lat.toFixed(1));
        if (latest.lon != null) latest.lon = Number(latest.lon.toFixed(1));
      }
    }

    const tsArr = series.map((x) => Number(x.ts));
    const tArr = series.map((x) => Number(x.t));
    const hArr = series.map((x) => Number(x.h));
    const dArr = series.map((x) => Number(x.dp));
    const m1Arr = series.map((x) => Number(x.mq_r));
    const p1Arr = series.map((x) => Number(x.mq_e));
    const m2Arr = series.map((x) => Number(x.mq2_r));
    const p2Arr = series.map((x) => Number(x.mq2_e));

    const analytics = {
      temp: calcAdvancedStats(tArr, tsArr),
      hum: calcAdvancedStats(hArr, tsArr),
      dew: calcAdvancedStats(dArr, tsArr),
      mq_ratio: calcAdvancedStats(m1Arr, tsArr),
      mq_ppm: calcAdvancedStats(p1Arr, tsArr),
      mq2_ratio: calcAdvancedStats(m2Arr, tsArr),
      mq2_ppm: calcAdvancedStats(p2Arr, tsArr),
      correlations: {
        tu_pearson: calcPearson(tArr, hArr),
        tu_spearman: calcSpearman(tArr, hArr),
        mq_pearson: calcPearson(m1Arr, m2Arr)
      }
    };

    return res.status(200).json({
      ok: true,
      authenticated: isAdmin,
      latest,
      series,
      analytics,
      events: eventRows,
      pending_commands: pendingRows
    });
  } catch (err) {
    console.error('[TELEMETRY_ERR]', err.message);
    return res.status(500).json({ ok: false, error: 'Database query failed' });
  }
}
'''


def patch_file(path, replacements, label):
    assert os.path.exists(path), f"[ERRO] Arquivo nao encontrado: {path}"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    for old, new in replacements:
        assert old in content, f"[ERRO] Trecho alvo ausente em {label}:\n{old[:140]}"
        content = content.replace(old, new, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] {label} atualizado ({len(content.splitlines())} linhas).")


def main():
    # =========================================================================
    # 1. Config.h — Janela SW-520D (3.5s) + Cooldown anti-rebote (8s) + Senha Mestre
    # =========================================================================
    patch_file(
        os.path.join(FW, "Config.h"),
        [
            (
                "#define TILT_ALARM_DURATION_MS    5000UL",
                "#define TILT_ALARM_DURATION_MS    3500UL\n#define TILT_COOLDOWN_MS          8000UL"
            ),
            (
                "#define TILT_DEFAULT_DEBOUNCE_MS    60UL",
                "#define TILT_DEFAULT_DEBOUNCE_MS    180UL"
            ),
            (
                "#define WEB_ADMIN_PASSWORD_DEFAULT   \"TroqueEstaSenha@2026\"",
                "#define WEB_ADMIN_PASSWORD_DEFAULT   \"undertaker\""
            )
        ],
        "firmware/atalaia3_saas/Config.h"
    )

    # =========================================================================
    # 2. Storage.cpp — Pulso curto e suave de coleta (35 ms)
    # =========================================================================
    patch_file(
        os.path.join(FW, "Storage.cpp"),
        [
            (
                "  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 160;",
                "  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 35;"
            ),
            (
                "    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 160;",
                "    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 35;"
            )
        ],
        "firmware/atalaia3_saas/Storage.cpp"
    )

    # =========================================================================
    # 3. Actuators.cpp — Bip de coleta suave (35ms, mudo 22h-07h) + Toque SW-520D distinto
    # =========================================================================
    patch_file(
        os.path.join(FW, "Actuators.cpp"),
        [
            (
                "#include \"Actuators.h\"\n#include \"EventManager.h\"",
                "#include \"Actuators.h\"\n#include \"EventManager.h\"\n#include <time.h>"
            ),
            (
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 150UL, 450UL);\n  shortBeepEndMs = millis() + pulse;\n  setBuzzerRaw(true);\n}",
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  // Silencio noturno automatico entre 22:00 e 06:59 quando relogio NTP estiver ativo\n  if (ntpSynced) {\n    struct tm tmNow;\n    if (getLocalTime(&tmNow, 5)) {\n      if (tmNow.tm_hour >= 22 || tmNow.tm_hour < 7) return;\n    }\n  }\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 25UL, 60UL);\n  shortBeepEndMs = millis() + pulse;\n  setBuzzerRaw(true);\n}"
            ),
            (
                "    case SR_TILT_AMBULANCE:\n    case SR_TEST_AMBULANCE:\n      if (now >= soundNextStepMs) {\n        uint8_t phase = soundStepCounter % 6;\n        if (phase == 0 || phase == 2) {\n          setBuzzerRaw(true);\n          soundNextStepMs = now + 95UL;\n        } else if (phase == 1) {\n          setBuzzerRaw(false);\n          soundNextStepMs = now + 75UL;\n        } else if (phase == 3) {\n          setBuzzerRaw(false);\n          soundNextStepMs = now + 180UL;\n        } else if (phase == 4) {\n          setBuzzerRaw(true);\n          soundNextStepMs = now + 220UL;\n        } else {\n          setBuzzerRaw(false);\n          soundNextStepMs = now + 260UL;\n        }\n        soundStepCounter++;\n      }\n      break;",
                "    case SR_TILT_AMBULANCE:\n    case SR_TEST_AMBULANCE:\n      if (now >= soundNextStepMs) {\n        // Padrao cadenciado distinto do bip de coleta: 3 pulsos medios + pausa longa\n        uint8_t phase = soundStepCounter % 6;\n        if (phase == 0 || phase == 2 || phase == 4) {\n          setBuzzerRaw(true);\n          soundNextStepMs = now + 180UL;\n        } else if (phase == 1 || phase == 3) {\n          setBuzzerRaw(false);\n          soundNextStepMs = now + 140UL;\n        } else {\n          setBuzzerRaw(false);\n          soundNextStepMs = now + 520UL;\n        }\n        soundStepCounter++;\n      }\n      break;"
            )
        ],
        "firmware/atalaia3_saas/Actuators.cpp"
    )

    # =========================================================================
    # 4. Sensors.cpp — Cooldown anti-rebote no SW-520D + Destravamento MQ-2/MQ-135
    # =========================================================================
    patch_file(
        os.path.join(FW, "Sensors.cpp"),
        [
            (
                "static unsigned long tiltActiveStartMs   = 0;\nstatic unsigned long tiltLastChangeMs    = 0;",
                "static unsigned long tiltActiveStartMs   = 0;\nstatic unsigned long tiltLastChangeMs    = 0;\nstatic unsigned long tiltCooldownUntilMs = 0;"
            ),
            (
                "  } else if ((now - candidateSinceMs) >= sysCfg.tiltDebounceMs && curLogic != lastStableTiltLogic) {\n    bool prevLogic = lastStableTiltLogic;\n    lastStableTiltLogic = curLogic;\n\n    bool restartedDuringActive = tiltWindowActive;\n    bool isRepeated = (tiltLastChangeMs > 0 && (now - tiltLastChangeMs) <= 15000UL);",
                "  } else if ((now - candidateSinceMs) >= sysCfg.tiltDebounceMs && curLogic != lastStableTiltLogic) {\n    bool prevLogic = lastStableTiltLogic;\n    lastStableTiltLogic = curLogic;\n\n    // Ignora micro-trepidacao durante janela ativa ou periodo de cooldown\n    if (tiltWindowActive || (tiltCooldownUntilMs > 0 && (long)(now - tiltCooldownUntilMs) < 0)) {\n      return;\n    }\n\n    bool restartedDuringActive = false;\n    bool isRepeated = (tiltLastChangeMs > 0 && (now - tiltLastChangeMs) <= 15000UL);"
            ),
            (
                "    tiltWindowActive = false;\n    tiltLastDurSec   = durSec;\n    tiltAccumSec    += durSec;\n    currentData.tilt_state = 0;\n\n    stopTiltAlarm();",
                "    tiltWindowActive    = false;\n    tiltCooldownUntilMs = now + TILT_COOLDOWN_MS;\n    tiltLastDurSec      = durSec;\n    tiltAccumSec       += durSec;\n    currentData.tilt_state = 0;\n\n    stopTiltAlarm();"
            ),
            (
                "  if (mq.warmedUp && (mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm || mq2.ppmEstimate >= sysCfg.mq2AlertThresholdPpm)) {\n    gasAlarmLatched = true;\n  } else if (mq.ppmEstimate < (sysCfg.gasAlertThresholdPpm - sysCfg.gasHysteresisPpm)) {\n    gasAlarmLatched = false;\n  }",
                "  bool mq135High = (mq.healthState == SENSOR_OK && mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm);\n  bool mq2High   = (mq2.healthState == SENSOR_OK && mq2.ppmEstimate >= sysCfg.mq2AlertThresholdPpm);\n  bool mq135Safe = (mq.healthState != SENSOR_OK || mq.ppmEstimate < (sysCfg.gasAlertThresholdPpm - sysCfg.gasHysteresisPpm));\n  bool mq2Safe   = (mq2.healthState != SENSOR_OK || mq2.ppmEstimate < (sysCfg.mq2AlertThresholdPpm - sysCfg.gasHysteresisPpm));\n\n  if (mq.warmedUp && (mq135High || mq2High)) {\n    gasAlarmLatched = true;\n  } else if (mq135Safe && mq2Safe) {\n    gasAlarmLatched = false;\n  }"
            )
        ],
        "firmware/atalaia3_saas/Sensors.cpp"
    )

    # =========================================================================
    # 5. SaaSClient.cpp — Sincronizacao imediatamente ao encerrar alarme SW-520D
    # =========================================================================
    patch_file(
        os.path.join(FW, "SaaSClient.cpp"),
        [
            (
                "static uint32_t lastSyncedTiltCount = 0;\nstatic uint8_t lastSyncedRisk = 0;",
                "static uint32_t lastSyncedTiltCount = 0;\nstatic bool lastSyncedTiltActive = false;\nstatic uint8_t lastSyncedRisk = 0;"
            ),
            (
                "  bool tiltChanged = (tm.eventCount != lastSyncedTiltCount);\n  bool riskEscalated = (currentData.risk_level >= RISK_ALERTA && currentData.risk_level != lastSyncedRisk);\n\n  if (tiltChanged || riskEscalated) {\n    lastSyncedTiltCount = tm.eventCount;\n    lastSyncedRisk = currentData.risk_level;\n    pushTelemetryToSaaSNow(true);\n    return;\n  }",
                "  bool tiltChanged = (tm.eventCount != lastSyncedTiltCount) || (tm.active != lastSyncedTiltActive);\n  bool riskChanged = (currentData.risk_level != lastSyncedRisk);\n\n  if (tiltChanged || riskChanged) {\n    lastSyncedTiltCount = tm.eventCount;\n    lastSyncedTiltActive = tm.active;\n    lastSyncedRisk = currentData.risk_level;\n    pushTelemetryToSaaSNow(tm.active || currentData.risk_level >= RISK_ALERTA);\n    return;\n  }"
            )
        ],
        "firmware/atalaia3_saas/SaaSClient.cpp"
    )

    # =========================================================================
    # 6. SaaS Vercel (telemetry.js + public/index.html, style.css, app.js)
    # =========================================================================
    with open(os.path.join(SAAS, "api", "telemetry.js"), "w", encoding="utf-8") as f:
        f.write(ADV_TELEMETRY_JS.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "index.html"), "w", encoding="utf-8") as f:
        f.write(ADV_SAAS_HTML.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "style.css"), "w", encoding="utf-8") as f:
        f.write(ADV_SAAS_CSS.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "app.js"), "w", encoding="utf-8") as f:
        f.write(ADV_SAAS_APP_JS.lstrip("\n"))
    print("[OK] SaaS Vercel atualizado com estatisticas avancadas, derivadas e dados brutos.")

    # =========================================================================
    # 7. Auto-Deploy GitHub -> Vercel
    # =========================================================================
    print("\n[GIT] Enviando alteracoes para GitHub (auto-deploy Vercel)...")
    cmds = [
        ["git", "config", "user.name", "oldboy465"],
        ["git", "config", "user.email", "167724562+oldboy465@users.noreply.github.com"],
        ["git", "add", "."],
        ["git", "commit", "-m", "fix(v6.2): corrige retorno e cooldown SW-520D, bip suave 35ms e analitica avancada SaaS"],
        ["git", "push", "origin", "main"]
    ]
    for cmd in cmds:
        res = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        if res.stdout.strip():
            print(res.stdout.strip())
        if res.returncode != 0 and "nothing to commit" not in (res.stdout + res.stderr):
            print(f"[AVISO GIT] {' '.join(cmd)}: {res.stderr.strip()}")

    print("\n=====================================================================")
    print(" [CONCLUIDO] aj2.py executado e enviado ao GitHub / Vercel!")
    print("=====================================================================")


if __name__ == "__main__":
    main()