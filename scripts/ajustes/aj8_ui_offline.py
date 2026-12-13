import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
SAAS_PUB = os.path.join(ROOT, "saas_vercel", "public")
OFFLINE_DIR = os.path.join(ROOT, "offline")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")


def write_utf8(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))
    print(f"[OK] Gravado: {os.path.relpath(path, ROOT)}")


# ==============================================================================
# 1. FRONTEND SAAS VERCEL (index.html, style.css, app.js) — 6 GRAFICOS CHART.JS
# ==============================================================================
SAAS_INDEX_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — CLOUD SAAS ANALYTICS v6.2</title>
  <link rel="stylesheet" href="/style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body>
  <div class="container">
    <!-- TOPBAR -->
    <header class="topbar">
      <div class="brand">
        <div class="status-dot" id="onlineDot"></div>
        <div>
          <h1>ATALAIA 3 <span class="badge-ver">v6.2 CLOUD ANALYTICS</span></h1>
          <small id="metaInfo">Conectando ao Neon Serverless Postgres...</small>
        </div>
      </div>

      <div class="top-actions">
        <span class="pill" id="riskBadge" data-tip="Classificação consolidada do modelo de risco em tempo real">RISCO: NORMAL</span>
        <span class="pill" id="authBadge" data-tip="Status da sessão administrativa (Cookie HttpOnly)">VISITANTE</span>
        <select id="selLimit" data-tip="Janela de amostras históricas exibidas nos 6 gráficos">
          <option value="30">30 pts (~5m)</option>
          <option value="60" selected>60 pts (~10m)</option>
          <option value="120">120 pts (~20m)</option>
          <option value="240">240 pts (~40m)</option>
        </select>
        <input type="password" id="adminPass" placeholder="Senha admin" />
        <button class="btn pri" id="btnLogin">Entrar</button>
        <button class="btn" id="btnLogout" style="display:none">Sair</button>
      </div>
    </header>

    <!-- KPI CARDS (8 SENSORES / ATUADORES) -->
    <section class="kpi-grid">
      <div class="kpi" data-tip="Temperatura ambiente medida pelo DHT22 no pino D4">
        <span class="lbl">Temperatura (D4)</span>
        <strong id="kTemp">--.- °C</strong>
        <small id="kTempSub">Orvalho: --.- °C | Sens: --.- °C</small>
      </div>
      <div class="kpi" data-tip="Umidade relativa do ar medida pelo DHT22 no pino D4">
        <span class="lbl">Umidade Relativa (D4)</span>
        <strong id="kHum">--.- %</strong>
        <small id="kHumSub">Taxa: --.-- °C/min</small>
      </div>
      <div class="kpi" data-tip="Sensor MQ-135 no pino D34 (ADC1_CH6) com divisor 6,03k/10k (fator 1.603)">
        <span class="lbl">MQ-135 Ar/VOC (D34)</span>
        <strong id="kMq135">-.--- Rs/R0</strong>
        <small id="kMq135Sub">Est: --- PPM | ADC: ---</small>
      </div>
      <div class="kpi" data-tip="Sensor MQ-2 no pino D32 (ADC1_CH4) com divisor 6,03k/10k (fator 1.603)">
        <span class="lbl">MQ-2 Combustível (D32)</span>
        <strong id="kMq2">-.--- Rs/R0</strong>
        <small id="kMq2Sub">GLP/Fumaça: --- PPM | ADC: ---</small>
      </div>
      <div class="kpi" data-tip="Sensor de luminosidade LDR 10k no pino D35 (ADC1_CH7)">
        <span class="lbl">Luminosidade LDR (D35)</span>
        <strong id="kLdr">--.- %</strong>
        <small id="kLdrSub">~--- lux | -.-- V (ADC: ---)</small>
      </div>
      <div class="kpi" data-tip="Interruptor de inclinação SW-520D no pino D23">
        <span class="lbl">SW-520D Inclinação (D23)</span>
        <strong id="kTilt">ESTÁVEL</strong>
        <small id="kTiltSub">Eventos: 0 | Armado: SIM</small>
      </div>
      <div class="kpi" data-tip="Servo Motor SG90 no pino D13 (LEDC Ch 4, 14-bit @ 50Hz)">
        <span class="lbl">Servo SG90 (D13)</span>
        <strong id="kServo">90°</strong>
        <small id="kServoSub">Buzzer D14: ATIVO</small>
      </div>
      <div class="kpi" data-tip="Diagnóstico de hardware e conectividade do ESP32 DevKit V1">
        <span class="lbl">Saúde ESP32</span>
        <strong id="kHeap">--- KB</strong>
        <small id="kCpu">CPU: --.- °C | RSSI: -- dBm</small>
      </div>
    </section>

    <!-- GRADE PRINCIPAL DE 6 GRÁFICOS CHART.JS -->
    <section class="charts-grid">
      <div class="card">
        <div class="card-head">
          <h2>1. Série Multivariada Climática (DHT22 • D4)</h2>
          <span class="tag-pill">Temp • Umid • Orvalho</span>
        </div>
        <div class="chart-box"><canvas id="chartClimate"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>2. Gases &amp; Fumaça — Razão Rs/R0 (Divisor 1.603)</h2>
          <span class="tag-pill">MQ-135 (D34) vs MQ-2 (D32)</span>
        </div>
        <div class="chart-box"><canvas id="chartGases"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>3. Luminosidade Ambiente (LDR 10 kΩ • D35)</h2>
          <span class="tag-pill">% Luz &amp; Lux Relativo</span>
        </div>
        <div class="chart-box"><canvas id="chartLdr"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>4. Dispersão Bivariada (Correlação em Tempo Real)</h2>
          <select id="selScatterPair">
            <option value="th" selected>Temperatura × Umidade</option>
            <option value="tl">Luminosidade × Temperatura</option>
            <option value="mm">MQ-135 Rs/R0 × MQ-2 Rs/R0</option>
          </select>
        </div>
        <div class="chart-box"><canvas id="chartScatter"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>5. Radar de Equilíbrio Ambiental &amp; Bancada</h2>
          <span class="tag-pill">Escala 0–100</span>
        </div>
        <div class="chart-box"><canvas id="chartRadar"></canvas></div>
      </div>

      <div class="card">
        <div class="card-head">
          <h2>6. Telemetria do Silício &amp; Sinal Wi-Fi (ESP32)</h2>
          <span class="tag-pill">CPU °C &amp; RSSI dBm</span>
        </div>
        <div class="chart-box"><canvas id="chartHardware"></canvas></div>
      </div>
    </section>

    <!-- PAINEL DE COMANDOS REMOTOS (PIGGYBACK) -->
    <section class="card">
      <div class="card-head">
        <h2>Central de Comando Bidirecional (Piggyback REST → ESP32)</h2>
        <span class="tag-pill" id="cmdQueueInfo">Fila de Comandos Ativa</span>
      </div>

      <div class="ctrl-grid">
        <div class="ctrl-group">
          <label>Servo Motor SG90 (Pino D13 • 14-bit PWM)</label>
          <div class="row">
            <input type="range" id="rngServo" min="0" max="180" value="90" oninput="document.getElementById('lblServoRng').textContent=this.value+'°'" />
            <strong id="lblServoRng" style="min-width:40px">90°</strong>
            <button class="btn pri" onclick="sendCmd({action:'servo',angle:Number(document.getElementById('rngServo').value)})">Mover</button>
            <button class="btn" onclick="sendCmd({action:'servo',sweep:true})">Varredura</button>
          </div>
          <div class="row" style="margin-top:6px">
            <input type="number" id="inpTrimUs" min="-250" max="250" step="5" value="0" style="width:95px" placeholder="Trim µs" />
            <button class="btn" onclick="sendCmd({action:'servo',trim_us:Number(document.getElementById('inpTrimUs').value)})">Ajustar Trim (µs)</button>
          </div>
        </div>

        <div class="ctrl-group">
          <label>Alarme Inclinação SW-520D (D23) &amp; Buzzer (D14)</label>
          <div class="row">
            <button class="btn ok" onclick="sendCmd({action:'arm_tilt'})">Armar SW-520D</button>
            <button class="btn warn" onclick="sendCmd({action:'disarm_tilt'})">Desarmar</button>
            <button class="btn err" onclick="sendCmd({action:'mute'})">Silenciar Buzzer</button>
            <button class="btn ok" onclick="sendCmd({action:'unmute'})">Reativar Áudio</button>
            <button class="btn" onclick="sendCmd({action:'tilt_sound'})">Alternar Som SW</button>
          </div>
        </div>

        <div class="ctrl-group">
          <label>Calibração MQ-135 (D34) / MQ-2 (D32) &amp; Testes</label>
          <div class="row">
            <button class="btn pri" onclick="sendCmd({action:'calibrate_mq'})">Calibrar Ar Limpo (R0)</button>
            <button class="btn" onclick="sendCmd({action:'test_audio',type:'short'})">Bip Curto</button>
            <button class="btn" onclick="sendCmd({action:'test_audio',type:'ambulance'})">Teste Ambulância</button>
            <button class="btn" onclick="sendCmd({action:'beep_collect'})">Alternar Bip Coleta</button>
          </div>
        </div>

        <div class="ctrl-group">
          <label>LEDs PWM (D25 Verde • D26 Azul • D27 Vermelho)</label>
          <div class="row">
            <button class="btn ok" onclick="sendCmd({action:'led',led:'green',mode:0,pwm:180})">Verde Auto</button>
            <button class="btn pri" onclick="sendCmd({action:'led',led:'blue',mode:0,pwm:220})">Azul Auto</button>
            <button class="btn err" onclick="sendCmd({action:'led',led:'red',mode:0,pwm:255})">Vermelho Auto</button>
            <button class="btn warn" onclick="if(confirm('Reiniciar ESP32?'))sendCmd({action:'reboot'})">Reiniciar ESP32</button>
          </div>
        </div>
      </div>
    </section>

    <!-- TABELA DE EVENTOS RECENTES -->
    <section class="card">
      <div class="card-head">
        <h2>Auditoria de Eventos &amp; Alertas (Neon Postgres)</h2>
        <span class="tag-pill" id="locInfo">Localização: --</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Data/Hora</th>
              <th>Categoria</th>
              <th>Severidade</th>
              <th>Origem</th>
              <th>Descrição</th>
            </tr>
          </thead>
          <tbody id="eventsBody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <div id="tipBox"></div>
  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
'''

SAAS_STYLE_CSS = r'''
:root {
  --bg: #050a14;
  --panel: #0c1526;
  --panel2: #14223b;
  --border: #23385c;
  --txt: #f1f5f9;
  --muted: #94a3b8;
  --acc: #38bdf8;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background: var(--bg);
  color: var(--txt);
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
  line-height: 1.42;
}
.container { max-width: 1540px; margin: 0 auto; padding: 14px; }

.topbar {
  background: linear-gradient(135deg, #0c1526 0%, #132542 100%);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 16px;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}
.brand { display: flex; align-items: center; gap: 10px; }
.status-dot { width: 11px; height: 11px; border-radius: 50%; background: var(--warn); box-shadow: 0 0 10px var(--warn); }
.status-dot.on { background: var(--ok); box-shadow: 0 0 12px var(--ok); }
h1 { font-size: 1.12rem; letter-spacing: 0.4px; }
.badge-ver { background: rgba(56, 189, 248, 0.16); border: 1px solid var(--acc); color: var(--acc); font-size: 0.68rem; padding: 2px 7px; border-radius: 999px; margin-left: 6px; }
small { color: var(--muted); font-size: 0.76rem; display: block; }

.top-actions { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
.pill { background: var(--panel2); border: 1px solid var(--border); padding: 6px 10px; border-radius: 8px; font-size: 0.76rem; font-weight: 700; cursor: help; }

input, select {
  background: var(--bg);
  color: var(--txt);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 7px 10px;
  font-size: 0.8rem;
}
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

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
  gap: 10px;
  margin-bottom: 14px;
}
.kpi {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 12px;
  cursor: help;
  transition: border-color .2s;
}
.kpi:hover { border-color: var(--acc); }
.kpi .lbl { font-size: 0.7rem; color: var(--muted); text-transform: uppercase; font-weight: 700; display: block; }
.kpi strong { font-size: 1.28rem; display: block; margin: 4px 0 2px; font-variant-numeric: tabular-nums; }

.charts-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  margin-bottom: 14px;
}
@media (max-width: 960px) {
  .charts-grid { grid-template-columns: 1fr; }
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
}

.card {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px;
  margin-bottom: 14px;
}
.charts-grid .card { margin-bottom: 0; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.card h2 { font-size: 0.94rem; color: var(--acc); }
.tag-pill { font-size: 0.72rem; color: var(--muted); background: var(--bg); border: 1px solid var(--border); padding: 3px 8px; border-radius: 999px; }

.chart-box { position: relative; width: 100%; height: 270px; }

.ctrl-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 12px; }
.ctrl-group { background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 11px; }
.ctrl-group label { display: block; font-size: 0.76rem; color: var(--muted); font-weight: 700; margin-bottom: 8px; }
.row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }

.table-wrap { max-height: 310px; overflow: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.78rem; }
th, td { padding: 8px; border-bottom: 1px solid var(--border); text-align: left; }
th { color: var(--muted); background: var(--panel2); position: sticky; top: 0; font-size: 0.7rem; text-transform: uppercase; }

#tipBox {
  position: fixed;
  max-width: 280px;
  background: #0f1f35;
  color: #f8fafc;
  border: 1px solid var(--acc);
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 0.75rem;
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
  font-size: 0.82rem;
  display: none;
  z-index: 9998;
}
'''

SAAS_APP_JS = r'''
let isAdmin = false;
let lastSeries = [];
const charts = {};

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._t);
  window._t = setTimeout(() => el.style.display = 'none', 2800);
}

function initTooltips() {
  const box = document.getElementById('tipBox');
  document.addEventListener('mouseover', (e) => {
    const t = e.target.closest('[data-tip]');
    if (!t) return;
    box.textContent = t.getAttribute('data-tip');
    box.style.display = 'block';
    box.style.left = Math.min(window.innerWidth - 295, e.clientX + 12) + 'px';
    box.style.top = Math.min(window.innerHeight - 90, e.clientY + 12) + 'px';
  });
  document.addEventListener('mouseout', (e) => {
    if (e.target.closest('[data-tip]')) box.style.display = 'none';
  });
}

function baseChartOpts(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: { labels: { color: '#cbd5e1', font: { size: 11 } } }
    },
    scales: {
      x: { ticks: { color: '#94a3b8', maxTicksLimit: 8, font: { size: 10 } }, grid: { color: 'rgba(51,65,85,0.28)' } },
      y: { ticks: { color: '#94a3b8', font: { size: 10 } }, grid: { color: 'rgba(51,65,85,0.28)' } }
    },
    ...extra
  };
}

function initCharts() {
  if (typeof Chart === 'undefined') return;

  charts.climate = new Chart(document.getElementById('chartClimate'), {
    type: 'line',
    data: {
      labels: [],
      datasets: [
        { label: 'Temp (°C)', data: [], borderColor: '#f97316', backgroundColor: 'rgba(249,115,22,0.12)', tension: 0.25, pointRadius: 1.5, fill: true },
        { label: 'Umidade (%)', data: [], borderColor: '#38bdf8', tension: 0.25, pointRadius: 1.5 },
        { label: 'Orvalho (°C)', data: [], borderColor: '#a78bfa', borderDash: [4, 4], tension: 0.25, pointRadius: 1 }
      ]
    },
    options: baseChartOpts()
  });

  charts.gases = new Chart(document.getElementById('chartGases'), {
    type: 'line',
    data: {
      labels: [],
      datasets: [
        { label: 'MQ-135 Rs/R0 (D34)', data: [], borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.12)', tension: 0.25, pointRadius: 1.5, fill: true },
        { label: 'MQ-2 Rs/R0 (D32)', data: [], borderColor: '#f59e0b', backgroundColor: 'rgba(245,158,11,0.12)', tension: 0.25, pointRadius: 1.5, fill: true }
      ]
    },
    options: baseChartOpts()
  });

  charts.ldr = new Chart(document.getElementById('chartLdr'), {
    type: 'line',
    data: {
      labels: [],
      datasets: [
        { label: 'Luminosidade (%)', data: [], borderColor: '#fde047', backgroundColor: 'rgba(253,224,71,0.16)', tension: 0.25, pointRadius: 1.5, fill: true, yAxisID: 'y' },
        { label: 'Lux Relativo (est.)', data: [], borderColor: '#38bdf8', tension: 0.25, pointRadius: 1, yAxisID: 'y1' }
      ]
    },
    options: baseChartOpts({
      scales: {
        x: { ticks: { color: '#94a3b8', maxTicksLimit: 8 }, grid: { color: 'rgba(51,65,85,0.28)' } },
        y: { position: 'left', min: 0, max: 100, ticks: { color: '#fde047' }, grid: { color: 'rgba(51,65,85,0.28)' } },
        y1: { position: 'right', ticks: { color: '#38bdf8' }, grid: { drawOnChartArea: false } }
      }
    })
  });

  charts.scatter = new Chart(document.getElementById('chartScatter'), {
    type: 'scatter',
    data: {
      datasets: [{ label: 'Observações', data: [], backgroundColor: '#38bdf8', pointRadius: 3.5 }]
    },
    options: baseChartOpts()
  });

  charts.radar = new Chart(document.getElementById('chartRadar'), {
    type: 'radar',
    data: {
      labels: ['Conforto Térmico', 'Pureza MQ-135', 'Segurança MQ-2', 'Luminosidade LDR', 'Estab. Física', 'Saúde ESP32'],
      datasets: [{
        label: 'Índice Atual (0-100)',
        data: [80, 85, 85, 50, 100, 90],
        borderColor: '#38bdf8',
        backgroundColor: 'rgba(56,189,248,0.22)',
        pointBackgroundColor: '#38bdf8'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      plugins: { legend: { labels: { color: '#cbd5e1' } } },
      scales: {
        r: {
          min: 0, max: 100,
          ticks: { display: false },
          grid: { color: 'rgba(148,163,184,0.22)' },
          angleLines: { color: 'rgba(148,163,184,0.22)' },
          pointLabels: { color: '#cbd5e1', font: { size: 10 } }
        }
      }
    }
  });

  charts.hardware = new Chart(document.getElementById('chartHardware'), {
    type: 'line',
    data: {
      labels: [],
      datasets: [
        { label: 'CPU Silício (°C)', data: [], borderColor: '#f43f5e', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
        { label: 'Wi-Fi RSSI (dBm)', data: [], borderColor: '#22d3ee', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' }
      ]
    },
    options: baseChartOpts({
      scales: {
        x: { ticks: { color: '#94a3b8', maxTicksLimit: 8 }, grid: { color: 'rgba(51,65,85,0.28)' } },
        y: { position: 'left', ticks: { color: '#f43f5e' }, grid: { color: 'rgba(51,65,85,0.28)' } },
        y1: { position: 'right', ticks: { color: '#22d3ee' }, grid: { drawOnChartArea: false } }
      }
    })
  });
}

function updateScatterChart() {
  if (!charts.scatter || !lastSeries.length) return;
  const pair = document.getElementById('selScatterPair').value;
  let pts = [];
  let lbl = 'Temperatura × Umidade';
  if (pair === 'tl') {
    lbl = 'Luminosidade (%) × Temperatura (°C)';
    pts = lastSeries.map((r) => ({ x: Number(r.ldr_pct ?? 0), y: Number(r.temperature ?? 0) }));
  } else if (pair === 'mm') {
    lbl = 'MQ-135 Rs/R0 × MQ-2 Rs/R0';
    pts = lastSeries.map((r) => ({ x: Number(r.mq_ratio ?? 1), y: Number(r.mq2_ratio ?? 1) }));
  } else {
    pts = lastSeries.map((r) => ({ x: Number(r.temperature ?? 0), y: Number(r.humidity ?? 0) }));
  }
  charts.scatter.data.datasets[0].label = lbl;
  charts.scatter.data.datasets[0].data = pts;
  charts.scatter.update();
}

function updateAllCharts(series) {
  lastSeries = series;
  if (!series.length || !charts.climate) return;

  const labels = series.map((r) => {
    const dt = new Date(r.created_at);
    return isNaN(dt.getTime()) ? `#${r.sample_seq}` : dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  });

  charts.climate.data.labels = labels;
  charts.climate.data.datasets[0].data = series.map((r) => Number(r.temperature ?? 0));
  charts.climate.data.datasets[1].data = series.map((r) => Number(r.humidity ?? 0));
  charts.climate.data.datasets[2].data = series.map((r) => Number(r.dew_point ?? 0));
  charts.climate.update();

  charts.gases.data.labels = labels;
  charts.gases.data.datasets[0].data = series.map((r) => Number(r.mq_ratio ?? 1));
  charts.gases.data.datasets[1].data = series.map((r) => Number(r.mq2_ratio ?? 1));
  charts.gases.update();

  charts.ldr.data.labels = labels;
  charts.ldr.data.datasets[0].data = series.map((r) => Number(r.ldr_pct ?? 0));
  charts.ldr.data.datasets[1].data = series.map((r) => Number(r.ldr_lux_est ?? 0));
  charts.ldr.update();

  charts.hardware.data.labels = labels;
  charts.hardware.data.datasets[0].data = series.map((r) => Number(r.cpu_temp ?? 0));
  charts.hardware.data.datasets[1].data = series.map((r) => Number(r.wifi_rssi ?? -70));
  charts.hardware.update();

  updateScatterChart();

  const cur = series[series.length - 1];
  const comfort = Math.max(0, Math.min(100, Math.round(100 - Math.abs(Number(cur.temperature ?? 25) - 23) * 4)));
  const mq1Score = Math.max(0, Math.min(100, Math.round((Math.min(1.2, Number(cur.mq_ratio ?? 1)) / 1.2) * 100)));
  const mq2Score = Math.max(0, Math.min(100, Math.round((Math.min(1.2, Number(cur.mq2_ratio ?? 1)) / 1.2) * 100)));
  const ldrScore = Math.max(0, Math.min(100, Math.round(Number(cur.ldr_pct ?? 50))));
  const tiltScore = cur.tilt_active ? 20 : 100;
  const espScore = Math.max(0, Math.min(100, Math.round((Number(cur.free_heap ?? 170000) / 327680) * 100)));

  charts.radar.data.datasets[0].data = [comfort, mq1Score, mq2Score, ldrScore, tiltScore, espScore];
  charts.radar.update();
}

async function checkAuth() {
  try {
    const r = await fetch('/api/auth', { cache: 'no-store' });
    const j = await r.json();
    isAdmin = Boolean(j.authenticated);
    const b = document.getElementById('authBadge');
    b.textContent = isAdmin ? 'ADMIN AUTENTICADO' : 'VISITANTE';
    b.style.color = isAdmin ? '#10b981' : '#94a3b8';
    document.getElementById('btnLogin').style.display = isAdmin ? 'none' : 'inline-block';
    document.getElementById('btnLogout').style.display = isAdmin ? 'inline-block' : 'none';
    document.getElementById('adminPass').style.display = isAdmin ? 'none' : 'inline-block';
  } catch (_) {}
}

async function doLogin() {
  const password = document.getElementById('adminPass').value;
  const r = await fetch('/api/auth', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'login', password })
  });
  const j = await r.json();
  if (j.ok) {
    toast('Autenticado com sucesso!');
    checkAuth();
  } else {
    toast(j.error || 'Senha inválida');
  }
}

async function doLogout() {
  await fetch('/api/auth', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'logout' })
  });
  toast('Sessão encerrada.');
  checkAuth();
}

async function sendCmd(payload) {
  if (!isAdmin) {
    toast('Faça login como administrador para enviar comandos ao ESP32.');
    return;
  }
  const r = await fetch('/api/command', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ station_id: 'ATALAIA-03', payload })
  });
  const j = await r.json();
  if (j.ok) {
    toast(`Comando '${payload.action}' enfileirado (Piggyback)!`);
  } else {
    toast(j.error || 'Falha ao enfileirar comando');
  }
}

async function pollTelemetry() {
  try {
    const lim = document.getElementById('selLimit').value || 60;
    const r = await fetch(`/api/telemetry?station_id=ATALAIA-03&limit=${lim}`, { cache: 'no-store' });
    const d = await r.json();
    if (!d.ok) return;

    const dot = document.getElementById('onlineDot');
    if (d.online) dot.classList.add('on'); else dot.classList.remove('on');

    const cur = d.latest;
    if (cur) {
      const dtStr = new Date(cur.created_at).toLocaleString('pt-BR');
      document.getElementById('metaInfo').textContent = `${cur.station_id} • ${cur.firmware || 'v6.2'} • Amostra #${cur.sample_seq} • ${dtStr}`;
      document.getElementById('riskBadge').textContent = `RISCO: ${cur.risk_name || 'NORMAL'}`;

      document.getElementById('kTemp').textContent = `${Number(cur.temperature ?? 0).toFixed(1)} °C`;
      document.getElementById('kTempSub').textContent = `Orvalho: ${Number(cur.dew_point ?? 0).toFixed(1)} °C | Sens: ${Number(cur.heat_index ?? 0).toFixed(1)} °C`;

      document.getElementById('kHum').textContent = `${Number(cur.humidity ?? 0).toFixed(1)} %`;
      document.getElementById('kHumSub').textContent = `Taxa: ${Number(cur.temp_rate_min ?? 0).toFixed(2)} °C/min`;

      document.getElementById('kMq135').textContent = `${Number(cur.mq_ratio ?? 0).toFixed(3)} Rs/R0`;
      document.getElementById('kMq135Sub').textContent = `Est: ${Number(cur.mq_ppm_est ?? 0).toFixed(0)} PPM | ADC: ${cur.mq_raw ?? 0}`;

      document.getElementById('kMq2').textContent = `${Number(cur.mq2_ratio ?? 0).toFixed(3)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `GLP/Fumaça: ${Number(cur.mq2_ppm_est ?? 0).toFixed(0)} PPM | ADC: ${cur.mq2_raw ?? 0}`;

      document.getElementById('kLdr').textContent = `${Number(cur.ldr_pct ?? 0).toFixed(1)} %`;
      document.getElementById('kLdrSub').textContent = `~${Number(cur.ldr_lux_est ?? 0).toFixed(0)} lux | ${Number(cur.ldr_voltage ?? 0).toFixed(2)} V (ADC ${cur.ldr_raw ?? 0})`;

      document.getElementById('kTilt').textContent = cur.tilt_active ? 'ALARME 3.5s!' : (cur.tilt_logic ? 'LOW (1)' : 'HIGH (0)');
      document.getElementById('kTiltSub').textContent = `Eventos: ${cur.tilt_events ?? 0} | Armado: ${cur.tilt_armed ? 'SIM' : 'NÃO'}`;

      document.getElementById('kServo').textContent = `${cur.servo_angle ?? 90}°`;
      document.getElementById('kServoSub').textContent = `Buzzer D14: ${cur.buzzer_muted ? 'SILENCIADO' : 'ATIVO'}`;

      document.getElementById('kHeap').textContent = `${Math.round(Number(cur.free_heap ?? 0) / 1024)} KB`;
      document.getElementById('kCpu').textContent = `CPU: ${Number(cur.cpu_temp ?? 0).toFixed(1)} °C | RSSI: ${cur.wifi_rssi ?? '--'} dBm`;

      if (cur.location_place || cur.location_city) {
        document.getElementById('locInfo').textContent = `Localização: ${cur.location_place || cur.location_city}`;
      }
    }

    if (Array.isArray(d.series) && d.series.length > 0) {
      updateAllCharts(d.series);
    }

    if (Array.isArray(d.events)) {
      document.getElementById('eventsBody').innerHTML = d.events.map((e) => `
        <tr>
          <td>#${e.device_event_id || e.id}</td>
          <td>${new Date(e.created_at).toLocaleTimeString('pt-BR')}</td>
          <td>${e.category || '-'}</td>
          <td><strong>${e.severity || 'INFO'}</strong></td>
          <td>${e.source || '-'}</td>
          <td>${e.description || ''}</td>
        </tr>
      `).join('');
    }
  } catch (_) {}
}

document.addEventListener('DOMContentLoaded', () => {
  initTooltips();
  initCharts();
  checkAuth();
  pollTelemetry();
  setInterval(pollTelemetry, 5000);

  document.getElementById('btnLogin').addEventListener('click', doLogin);
  document.getElementById('btnLogout').addEventListener('click', doLogout);
  document.getElementById('selLimit').addEventListener('change', pollTelemetry);
  document.getElementById('selScatterPair').addEventListener('change', updateScatterChart);
});
'''


# ==============================================================================
# 2. PAINEL OFFLINE USB (offline/offline1.py + atalaia3_usb_offline.html)
# ==============================================================================
OFFLINE1_PY = r'''import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
OUT_DIR = os.path.join(ROOT, "offline")
OUT_HTML = os.path.join(OUT_DIR, "atalaia3_usb_offline.html")
OUT_BAT = os.path.join(OUT_DIR, "ABRIR_OFFLINE.bat")

HTML_CONTENT = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — ESTAÇÃO OFFLINE USB &amp; ANALÍTICA CIENTÍFICA v6.6</title>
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
    }
    .btn:hover { border-color: var(--acc); }
    .btn.pri { background: #0369a1; border-color: var(--acc); color: #fff; }
    .btn.ok { background: #065f46; border-color: var(--obs); color: #ecfdf5; }
    .btn.warn { background: #78350f; border-color: var(--est); color: #fffbeb; }
    .btn.err { background: #7f1d1d; border-color: var(--err); color: #fef2f2; }
    select, input[type="text"] {
      background: var(--bg);
      color: var(--txt);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 7px 9px;
      font-size: 0.78rem;
    }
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
    .b-obs, .b-der, .b-est { font-size: 0.65rem; font-weight: 800; padding: 2px 6px; border-radius: 4px; font-style: normal; }
    .b-obs { background: rgba(16, 185, 129, 0.16); color: var(--obs); border: 1px solid rgba(16, 185, 129, 0.4); }
    .b-der { background: rgba(56, 189, 248, 0.16); color: var(--der); border: 1px solid rgba(56, 189, 248, 0.4); }
    .b-est { background: rgba(245, 158, 11, 0.16); color: var(--est); border: 1px solid rgba(245, 158, 11, 0.4); }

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
    }
    .kpi-top { display: flex; justify-content: space-between; align-items: center; }
    .kpi .lbl { font-size: 0.67rem; color: var(--muted); text-transform: uppercase; font-weight: 700; }
    .kpi strong { display: block; font-size: 1.24rem; margin: 4px 0 2px; color: #f8fafc; font-variant-numeric: tabular-nums; }

    .grid-2 { display: grid; grid-template-columns: 1.3fr 1fr; gap: 12px; margin-bottom: 12px; }
    @media (max-width: 980px) { .grid-2 { grid-template-columns: 1fr; } }
    .card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px; margin-bottom: 12px; }
    .card h2 { font-size: 0.92rem; color: var(--acc); margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
    .canvas-wrap { position: relative; width: 100%; height: 280px; background: var(--bg); border: 1px solid var(--border); border-radius: 8px; }
    canvas { width: 100%; height: 100%; display: block; }
    .idx-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 8px; }
    .idx-box { background: var(--bg); border: 1px solid var(--border); border-left: 3px solid var(--der); border-radius: 8px; padding: 9px 10px; }
    .idx-box span { display: flex; justify-content: space-between; font-size: 0.67rem; color: var(--muted); font-weight: 700; }
    .idx-box strong { display: block; font-size: 1.06rem; margin-top: 3px; }
    .idx-box small { font-size: 0.68rem; color: var(--acc); }
    .terminal { background: #020509; border: 1px solid var(--border); border-radius: 8px; padding: 10px; height: 210px; overflow-y: auto; font-family: Consolas, monospace; font-size: 0.76rem; color: #a7f3d0; white-space: pre-wrap; }
    #toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.8rem; display: none; z-index: 9998; }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="dot" id="usbDot"></div>
        <div>
          <h1>ATALAIA 3 <span class="tag">OFFLINE USB + LDR D35 + MQ2 D32 v6.6</span></h1>
          <small id="usbMeta">Conecte via USB (115200 bps), HTTP Local (192.168.4.1) ou Simulador</small>
        </div>
      </div>
      <div class="controls">
        <button class="btn pri" id="btnConnectUsb">Conectar ESP32 (USB)</button>
        <button class="btn err" id="btnDisconnectUsb" style="display:none">Desconectar USB</button>
        <input type="text" id="espLocalIp" value="192.168.4.1" style="width:118px" />
        <button class="btn ok" id="btnPollLocal">HTTP Local: OFF</button>
        <button class="btn" id="btnToggleSim">Simulador: OFF</button>
        <button class="btn" id="btnExportCsv">CSV</button>
      </div>
    </header>

    <div class="epist-bar">
      <div class="badges-row">
        <strong>Divisor MQ-135/MQ-2:</strong> <span>6,03 kΩ / 10 kΩ (Fator 1.603)</span>
        <span>• <strong>LDR 10 kΩ:</strong> Pino D35</span>
      </div>
      <div class="badges-row">
        <span>Frames RX: <strong id="rxFrames">0</strong></span>
        <span>• Válidos: <strong id="rxValid">0</strong></span>
        <span>• Bytes: <strong id="rxBytes">0</strong></span>
      </div>
    </div>

    <div class="grid-kpis">
      <div class="kpi"><div class="kpi-top"><span class="lbl">Temperatura (D4)</span><span class="b-obs">OBS</span></div><strong id="kTemp">--.- °C</strong><small id="kTempDer">Orvalho: --.- °C</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">Umidade (D4)</span><span class="b-obs">OBS</span></div><strong id="kHum">--.- %</strong><small id="kHumDer">VPD: --.-- kPa</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">MQ-135 (D34)</span><span class="b-der">1.603</span></div><strong id="kMq135">-.--- Rs/R0</strong><small id="kMq135Sub">ADC: -- | Est: -- PPM</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">MQ-2 (D32)</span><span class="b-der">1.603</span></div><strong id="kMq2">-.--- Rs/R0</strong><small id="kMq2Sub">ADC: -- | GLP: -- PPM</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">Luminosidade LDR (D35)</span><span class="b-obs">OBS</span></div><strong id="kLdr">--.- %</strong><small id="kLdrSub">~--- lux | -.-- V (ADC: --)</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">SW-520D (D23)</span><span class="b-obs">OBS</span></div><strong id="kTilt">ESTÁVEL</strong><small id="kTiltSub">Eventos: 0</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">Servo SG90 (D13)</span><span class="b-obs">14-BIT</span></div><strong id="kServo">90°</strong><small id="kServoSub">50 Hz • 550-2400 µs</small></div>
      <div class="kpi"><div class="kpi-top"><span class="lbl">Saúde ESP32</span><span class="b-obs">OBS</span></div><strong id="kHeap">--- KB</strong><small id="kCpu">CPU: --.- °C | RSSI: -- dBm</small></div>
    </div>

    <div class="grid-2">
      <div class="card">
        <h2>
          <span>Série Temporal Offline (Canvas Nativo)</span>
          <select id="selChartVar">
            <option value="multi" selected>Temp + Umid + LDR (%)</option>
            <option value="mq_ratios">MQ-135 (D34) vs MQ-2 (D32) Rs/R0</option>
            <option value="ldr">Luminosidade LDR (%) &amp; Tensão D35</option>
          </select>
        </h2>
        <div class="canvas-wrap"><canvas id="mainCanvas"></canvas></div>
      </div>

      <div class="card">
        <h2>Indicadores Derivados &amp; Luminosidade (D35)</h2>
        <div class="idx-grid" id="summaryGrid"></div>
      </div>
    </div>

    <div class="card">
      <h2>
        <span>Terminal Serial USB (115200 bps)</span>
        <div class="controls">
          <button class="btn" onclick="sendSerialCmd('GET_TELEMETRY')">Solicitar Leitura (GET_TELEMETRY)</button>
          <button class="btn" onclick="sendSerialCmd('PROV_STATUS')">PROV_STATUS</button>
          <button class="btn" onclick="document.getElementById('serialLog').textContent=''">Limpar</button>
        </div>
      </h2>
      <div class="terminal" id="serialLog">Aguardando frames USB_JSON: ou HTTP Local...
</div>
    </div>
  </div>
  <div id="toast"></div>

  <script>
    const state = {
      connected: false, port: null, reader: null, simTimer: null, localHttpTimer: null,
      rxFrames: 0, rxValid: 0, rxBytes: 0, samples: []
    };

    function toast(msg) {
      const el = document.getElementById('toast');
      el.textContent = msg;
      el.style.display = 'block';
      clearTimeout(window._t);
      window._t = setTimeout(() => el.style.display = 'none', 2600);
    }

    function appendLog(line) {
      const term = document.getElementById('serialLog');
      term.textContent += `[${new Date().toLocaleTimeString('pt-BR')}] ${line}\n`;
      if (term.textContent.length > 22000) term.textContent = term.textContent.slice(-16000);
      term.scrollTop = term.scrollHeight;
    }

    function ingestObservation(raw) {
      const t = Number(raw.temperature ?? raw.t ?? 25.0);
      const h = Number(raw.humidity ?? raw.h ?? 55.0);
      const mq135Raw = Number(raw.mq_raw ?? 680);
      const mq135R = Number(raw.mq_ratio ?? raw.mq_r ?? 1.05);
      const mq135Ppm = Number(raw.mq_ppm_est ?? 102);

      const mq2Raw = Number(raw.mq2_raw ?? 710);
      const mq2R = Number(raw.mq2_ratio ?? raw.mq2_r ?? 1.08);
      const mq2Ppm = Number(raw.mq2_ppm_est ?? 32);

      const ldrRaw = Number(raw.ldr_raw ?? 2200);
      const ldrV = Number(raw.ldr_voltage ?? ((ldrRaw / 4095) * 3.3));
      const ldrPct = Number(raw.ldr_pct ?? ((ldrV / 3.3) * 100));
      const ldrLux = Number(raw.ldr_lux_est ?? 240);

      const a = 17.625, b = 243.04;
      const alpha = Math.log(Math.max(1, h) / 100) + (a * t) / (b + t);
      const dewPoint = (b * alpha) / (a - alpha);
      const es = 0.61078 * Math.exp((17.27 * t) / (t + 237.3));
      const vpd = Math.max(0, es * (1 - h / 100));

      state.samples.push({
        seq: Number(raw.sample_seq ?? state.samples.length + 1),
        t, h, dewPoint, vpd,
        mq135Raw, mq135R, mq135Ppm,
        mq2Raw, mq2R, mq2Ppm,
        ldrRaw, ldrV, ldrPct, ldrLux,
        tiltLogic: raw.tilt_logic ? 1 : 0,
        tiltActive: raw.tilt_active ? 1 : 0,
        tiltEvents: Number(raw.tilt_events ?? 0),
        servoAng: Number(raw.servo_angle ?? 90),
        cpuTemp: Number(raw.cpu_temp ?? 51.0),
        freeHeap: Number(raw.free_heap ?? 174000),
        rssi: Number(raw.wifi_rssi ?? -60),
        riskName: raw.risk_name || 'NORMAL'
      });
      if (state.samples.length > 1500) state.samples.shift();
      state.rxValid++;
      renderDashboard();
    }

    function parseIncomingSerialLine(line) {
      const clean = line.trim();
      if (!clean) return;
      state.rxFrames++;
      appendLog(clean);

      let jsonPayload = null;
      if (clean.startsWith('USB_JSON:')) {
        jsonPayload = clean.slice(9).trim();
      } else if (clean.startsWith('{') && clean.endsWith('}')) {
        jsonPayload = clean;
      }

      if (jsonPayload) {
        try {
          ingestObservation(JSON.parse(jsonPayload));
          return;
        } catch (_) {}
      }
      document.getElementById('rxFrames').textContent = state.rxFrames;
      document.getElementById('rxBytes').textContent = state.rxBytes;
    }

    async function connectUsbSerial() {
      if (!('serial' in navigator)) return toast('Use Google Chrome ou Edge para Web Serial.');
      try {
        const port = await navigator.serial.requestPort();
        await port.open({ baudRate: 115200 });
        state.port = port;
        state.connected = true;
        document.getElementById('usbDot').classList.add('on');
        document.getElementById('usbMeta').textContent = 'CONECTADO VIA USB • 115200 bps';
        document.getElementById('btnConnectUsb').style.display = 'none';
        document.getElementById('btnDisconnectUsb').style.display = 'inline-block';

        setTimeout(() => sendSerialCmd('GET_TELEMETRY'), 450);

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
            for (const l of lines) parseIncomingSerialLine(l);
          }
        }
      } catch (e) {
        toast('Erro USB: ' + e.message);
        disconnectUsbSerial();
      }
    }

    async function disconnectUsbSerial() {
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
      const writer = state.port.writable.getWriter();
      await writer.write(new TextEncoder().encode(cmd.trim() + '\n'));
      writer.releaseLock();
      appendLog('[TX USB] ' + cmd.trim());
    }

    async function fetchEspLocalHttp() {
      const ip = (document.getElementById('espLocalIp').value || '192.168.4.1').trim();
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
      } else {
        fetchEspLocalHttp();
        state.localHttpTimer = setInterval(fetchEspLocalHttp, 3000);
        btn.textContent = 'HTTP Local: ON (3s)';
        btn.className = 'btn warn';
      }
    }

    function toggleSimulator() {
      const btn = document.getElementById('btnToggleSim');
      if (state.simTimer) {
        clearInterval(state.simTimer);
        state.simTimer = null;
        btn.textContent = 'Simulador: OFF';
      } else {
        let s = 0;
        const emit = () => {
          s++;
          const ldrRaw = Math.round(2450 + Math.sin(s * 0.2) * 500);
          ingestObservation({
            sample_seq: s,
            temperature: 25.2 + Math.sin(s * 0.15) * 1.1,
            humidity: 56.0 - Math.sin(s * 0.15) * 3.0,
            mq_raw: 640, mq_ratio: 1.08, mq_ppm_est: 94.0,
            mq2_raw: 690, mq2_ratio: 1.12, mq2_ppm_est: 27.0,
            ldr_raw: ldrRaw,
            ldr_voltage: (ldrRaw / 4095) * 3.3,
            ldr_pct: (ldrRaw / 4095) * 100,
            ldr_lux_est: 260 + Math.sin(s * 0.2) * 90,
            servo_angle: 90, cpu_temp: 50.5, free_heap: 175000, wifi_rssi: -58
          });
        };
        emit();
        state.simTimer = setInterval(emit, 2000);
        btn.textContent = 'Simulador: ON (2s)';
      }
    }

    function drawLineChart(seriesList) {
      const canvas = document.getElementById('mainCanvas');
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width) return;
      canvas.width = rect.width * dpr;
      canvas.height = rect.height * dpr;
      const ctx = canvas.getContext('2d');
      ctx.scale(dpr, dpr);
      const W = rect.width, H = rect.height;
      ctx.clearRect(0, 0, W, H);

      if (!seriesList.length || seriesList[0].data.length < 2) {
        ctx.fillStyle = '#849bb8';
        ctx.font = '12px Segoe UI';
        ctx.fillText('Aguardando 2+ amostras...', 32, H / 2);
        return;
      }

      seriesList.forEach((s, idx) => {
        const vals = s.data;
        const minV = Math.min(...vals), maxV = Math.max(...vals);
        const span = (maxV - minV) < 1e-5 ? 1 : (maxV - minV);
        ctx.strokeStyle = s.color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        vals.forEach((v, i) => {
          const x = 36 + (i / (vals.length - 1)) * (W - 50);
          const y = (H - 24) - ((v - minV) / span) * (H - 50);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        });
        ctx.stroke();
        ctx.fillStyle = s.color;
        ctx.font = 'bold 11px Segoe UI';
        ctx.fillText(`${s.name}: ${vals[vals.length - 1].toFixed(2)}`, 36 + idx * 165, 16);
      });
    }

    function renderDashboard() {
      document.getElementById('rxFrames').textContent = state.rxFrames;
      document.getElementById('rxValid').textContent = state.rxValid;
      document.getElementById('rxBytes').textContent = state.rxBytes;
      if (!state.samples.length) return;

      const win = state.samples.slice(-120);
      const cur = win[win.length - 1];

      document.getElementById('kTemp').textContent = `${cur.t.toFixed(1)} °C`;
      document.getElementById('kTempDer').textContent = `Orvalho: ${cur.dewPoint.toFixed(1)} °C`;
      document.getElementById('kHum').textContent = `${cur.h.toFixed(1)} %`;
      document.getElementById('kHumDer').textContent = `VPD: ${cur.vpd.toFixed(2)} kPa`;
      document.getElementById('kMq135').textContent = `${cur.mq135R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq135Sub').textContent = `ADC: ${cur.mq135Raw} | Est: ${cur.mq135Ppm.toFixed(0)} PPM`;
      document.getElementById('kMq2').textContent = `${cur.mq2R.toFixed(3)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `ADC: ${cur.mq2Raw} | GLP: ${cur.mq2Ppm.toFixed(0)} PPM`;
      document.getElementById('kLdr').textContent = `${cur.ldrPct.toFixed(1)} %`;
      document.getElementById('kLdrSub').textContent = `~${cur.ldrLux.toFixed(0)} lux | ${cur.ldrV.toFixed(2)} V (ADC: ${cur.ldrRaw})`;
      document.getElementById('kTilt').textContent = cur.tiltActive ? 'ALARME!' : (cur.tiltLogic ? 'LOW (1)' : 'HIGH (0)');
      document.getElementById('kTiltSub').textContent = `Eventos: ${cur.tiltEvents}`;
      document.getElementById('kServo').textContent = `${cur.servoAng}°`;
      document.getElementById('kHeap').textContent = `${Math.round(cur.freeHeap / 1024)} KB`;
      document.getElementById('kCpu').textContent = `CPU: ${cur.cpuTemp.toFixed(1)} °C | RSSI: ${cur.rssi} dBm`;

      const rLdrKohm = 10.0 * ((3.3 - Math.max(0.01, Math.min(3.29, cur.ldrV))) / Math.max(0.01, cur.ldrV));
      document.getElementById('summaryGrid').innerHTML = [
        ['Luminosidade LDR (D35)', `${cur.ldrPct.toFixed(1)} %`, `~${cur.ldrLux.toFixed(0)} lux`],
        ['Resistência LDR Est.', `${rLdrKohm.toFixed(2)} kΩ`, `Divisor 3V3 -> 10k GND`],
        ['MQ-135 (D34) Fator 1.603', `${cur.mq135R.toFixed(3)} Rs/R0`, `${cur.mq135Ppm.toFixed(1)} PPM est.`],
        ['MQ-2 (D32) Fator 1.603', `${cur.mq2R.toFixed(3)} Rs/R0`, `${cur.mq2Ppm.toFixed(1)} PPM est.`],
        ['Ponto de Orvalho', `${cur.dewPoint.toFixed(2)} °C`, `VPD: ${cur.vpd.toFixed(3)} kPa`],
        ['Risco Consolidado', cur.riskName, `Amostra #${cur.seq}`]
      ].map(([l, v, s]) => `<div class="idx-box"><span>${l}</span><strong>${v}</strong><small>${s}</small></div>`).join('');

      const mode = document.getElementById('selChartVar').value;
      if (mode === 'mq_ratios') {
        drawLineChart([
          { name: 'MQ-135 Rs/R0 (D34)', color: '#10b981', data: win.map(x => x.mq135R) },
          { name: 'MQ-2 Rs/R0 (D32)', color: '#f59e0b', data: win.map(x => x.mq2R) }
        ]);
      } else if (mode === 'ldr') {
        drawLineChart([
          { name: 'Luminosidade (%)', color: '#fde047', data: win.map(x => x.ldrPct) },
          { name: 'Tensão D35 (V)', color: '#38bdf8', data: win.map(x => x.ldrV) }
        ]);
      } else {
        drawLineChart([
          { name: 'Temp (°C)', color: '#f97316', data: win.map(x => x.t) },
          { name: 'Umidade (%)', color: '#00f0ff', data: win.map(x => x.h) },
          { name: 'LDR (%)', color: '#fde047', data: win.map(x => x.ldrPct) }
        ]);
      }
    }

    function exportCsv() {
      if (!state.samples.length) return toast('Sem dados para exportar.');
      const hdr = 'seq;temp_c;hum_pct;dew_point_c;mq135_adc;mq135_ratio;mq135_ppm;mq2_adc;mq2_ratio;mq2_ppm;ldr_adc;ldr_v;ldr_pct;ldr_lux;servo_deg\n';
      const rows = state.samples.map(s =>
        `${s.seq};${s.t.toFixed(2)};${s.h.toFixed(1)};${s.dewPoint.toFixed(2)};${s.mq135Raw};${s.mq135R.toFixed(3)};${s.mq135Ppm.toFixed(1)};${s.mq2Raw};${s.mq2R.toFixed(3)};${s.mq2Ppm.toFixed(1)};${s.ldrRaw};${s.ldrV.toFixed(3)};${s.ldrPct.toFixed(1)};${s.ldrLux.toFixed(1)};${s.servoAng}`
      ).join('\n');
      const blob = new Blob(['\uFEFF' + hdr + rows], { type: 'text/csv;charset=utf-8;' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = `atalaia3_offline_${Date.now()}.csv`;
      a.click();
    }

    document.addEventListener('DOMContentLoaded', () => {
      document.getElementById('btnConnectUsb').addEventListener('click', connectUsbSerial);
      document.getElementById('btnDisconnectUsb').addEventListener('click', disconnectUsbSerial);
      document.getElementById('btnPollLocal').addEventListener('click', toggleLocalHttp);
      document.getElementById('btnToggleSim').addEventListener('click', toggleSimulator);
      document.getElementById('btnExportCsv').addEventListener('click', exportCsv);
      document.getElementById('selChartVar').addEventListener('change', renderDashboard);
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
    print(f"[OK] Painel Offline atualizado: {OUT_HTML}")


if __name__ == "__main__":
    main()
'''


def git_auto_deploy():
    print("\n[GIT] Iniciando auto-deploy para GitHub (origin main -> Vercel)...")
    cmds = [
        ["git", "add", "."],
        ["git", "commit", "-m", "feat(v6.2): divisor 1.603 MQ135/MQ2 D32, LDR D35, SG90 14-bit e 6 graficos Chart.js"],
        ["git", "push", "origin", "main"]
    ]
    for cmd in cmds:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if res.returncode == 0:
            print(f"[OK] {' '.join(cmd)}")
        else:
            print(f"[INFO] {' '.join(cmd)} -> {res.stderr.strip() or res.stdout.strip()}")


def main():
    print("=================================================================")
    print("  ATALAIA 3 v6.2 — AJUSTE 8 (PARTE 2: UI CHART.JS + OFFLINE + GIT)")
    print("=================================================================")

    # 1. Atualiza Frontend SaaS Vercel
    write_utf8(os.path.join(SAAS_PUB, "index.html"), SAAS_INDEX_HTML)
    write_utf8(os.path.join(SAAS_PUB, "style.css"), SAAS_STYLE_CSS)
    write_utf8(os.path.join(SAAS_PUB, "app.js"), SAAS_APP_JS)

    # 2. Atualiza offline1.py (em offline\ e scripts\) e gera o HTML offline atualizado
    off1_path = os.path.join(OFFLINE_DIR, "offline1.py")
    write_utf8(off1_path, OFFLINE1_PY)
    write_utf8(os.path.join(SCRIPTS_DIR, "offline1.py"), OFFLINE1_PY)
    subprocess.run(["python", off1_path], check=True)

    # 3. Auto-deploy Git -> Vercel
    git_auto_deploy()

    print("\n[CONCLUIDO] Stack v6.2 atualizada e enviada ao Vercel!")


if __name__ == "__main__":
    main()