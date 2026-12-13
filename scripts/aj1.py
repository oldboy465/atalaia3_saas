import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW = os.path.join(ROOT, "firmware", "atalaia3_saas")
FW_DATA = os.path.join(ROOT, "firmware", "data")
SAAS = os.path.join(ROOT, "saas_vercel")

NEW_SAAS_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ATALAIA 3 — CLOUD SAAS TELEMETRY v6.1</title>
  <link rel="stylesheet" href="/style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div>
        <h1>ATALAIA 3 <span class="tag">CLOUD SAAS v6.1</span></h1>
        <small id="metaInfo">Conectando ao banco serverless...</small>
      </div>
      <div class="top-actions">
        <span class="pill" id="connPill">OFFLINE</span>
        <span class="pill" id="riskPill">RISCO: --</span>
        <span class="pill" id="authPill">VISITANTE</span>
        <input type="password" id="adminPass" placeholder="Senha Admin" />
        <button class="btn pri" id="btnLogin">Entrar</button>
        <button class="btn" id="btnLogout" style="display:none">Sair</button>
      </div>
    </header>

    <section class="kpis">
      <div class="kpi"><span class="lbl">Temperatura (DHT22 • D4)</span><strong id="kTemp">--.- °C</strong><small id="kTempSub">Taxa: -- °C/m</small></div>
      <div class="kpi"><span class="lbl">Umidade Relativa (D4)</span><strong id="kHum">--.- %</strong><small id="kDew">Orvalho: --.- °C</small></div>
      <div class="kpi"><span class="lbl">MQ-135 Ar/VOC (D34)</span><strong id="kMq">-.--</strong><small id="kMqSub">Est. exp.: -- PPM</small></div>
      <div class="kpi"><span class="lbl">MQ-2 Gás/Fumaça (D35)</span><strong id="kMq2">-.--</strong><small id="kMq2Sub">GLP/Fumaça: -- PPM</small></div>
      <div class="kpi"><span class="lbl">SW-520D Inclinação (D23)</span><strong id="kTilt">--</strong><small id="kCls">--</small></div>
      <div class="kpi"><span class="lbl">Servo SG90 (D13)</span><strong id="kServo">90°</strong><small id="kServoSub">Modo: Manual</small></div>
      <div class="kpi"><span class="lbl">Saúde ESP32 / Buzzer D14</span><strong id="kHeap">--- KB</strong><small id="kCpu">CPU: -- °C | Bip: --</small></div>
      <div class="kpi"><span class="lbl">Ring Buffer Flash</span><strong id="kStore">0 / 4320</strong><small id="kSync">IP: --</small></div>
    </section>

    <div class="grid-main">
      <div class="card">
        <div class="card-head">
          <h2>Série Temporal Multivariada em Tempo Real</h2>
          <div class="row">
            <select id="selLimit">
              <option value="60">Últimas 60 amostras (10m)</option>
              <option value="180" selected>Últimas 180 amostras (30m)</option>
              <option value="360">Últimas 360 amostras (1h)</option>
              <option value="1000">Últimas 1000 amostras</option>
            </select>
            <button class="btn" id="btnCsv">CSV</button>
            <button class="btn" id="btnWpp">Resumo WhatsApp</button>
          </div>
        </div>
        <div class="chart-box"><canvas id="mainChart"></canvas></div>
      </div>

      <div class="card">
        <h2>Central de Atuação Remota (Piggyback &le;10s)</h2>

        <div class="servo-panel">
          <div class="servo-head">
            <span>Servo Motor SG90 (Pino <strong>D13</strong>)</span>
            <strong id="servoTargetLbl">90°</strong>
          </div>
          <input type="range" id="servoSlider" min="0" max="180" value="90" />
          <div class="servo-presets">
            <button class="btn" onclick="setServoPreset(0)">0°</button>
            <button class="btn" onclick="setServoPreset(45)">45°</button>
            <button class="btn pri" onclick="setServoPreset(90)">90° Centro</button>
            <button class="btn" onclick="setServoPreset(135)">135°</button>
            <button class="btn" onclick="setServoPreset(180)">180°</button>
            <button class="btn ok" onclick="sendCmd('servo',{angle:Number(document.getElementById('servoSlider').value)})">Aplicar Ângulo</button>
            <button class="btn warn" onclick="sendCmd('servo',{sweep:true})">Varredura SG90</button>
          </div>
        </div>

        <div class="cmd-grid">
          <button class="btn ok" onclick="sendCmd('arm_tilt')">Armar SW-520D (D23)</button>
          <button class="btn warn" onclick="sendCmd('disarm_tilt')">Desarmar SW-520D</button>
          <button class="btn ok" onclick="sendCmd('beep_collect',{enabled:true})">Ativar Bip Coleta (D14)</button>
          <button class="btn warn" onclick="sendCmd('beep_collect',{enabled:false})">Desativar Bip Coleta</button>
          <button class="btn err" onclick="sendCmd('mute')">Silenciar Buzzer (5m)</button>
          <button class="btn ok" onclick="sendCmd('unmute')">Reativar Buzzer</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:0})">Sirene Ambulância</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:1})">Sirene Regressiva</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'short'})">Teste Bip Curto</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'ambulance'})">Teste Ambulância</button>
          <button class="btn" onclick="sendCmd('led',{led:'green',mode:0,pwm:180})">LED Verde Auto (D25)</button>
          <button class="btn" onclick="sendCmd('led',{led:'blue',mode:1,pwm:220})">LED Azul ON (D26)</button>
          <button class="btn" onclick="sendCmd('led',{led:'red',mode:0,pwm:255})">LED Vermelho Auto (D27)</button>
          <button class="btn warn" onclick="sendCmd('calibrate_mq')">Calibrar MQ-135 + MQ-2</button>
          <button class="btn err" onclick="if(confirm('Limpar Flash do ESP32?')) sendCmd('clear_storage')">Limpar Flash ESP32</button>
          <button class="btn err" onclick="if(confirm('Reiniciar ESP32?')) sendCmd('reboot')">Reiniciar ESP32</button>
        </div>
        <div id="pendingBox" class="pending-box">Nenhum comando pendente na fila.</div>
      </div>
    </div>

    <div class="grid-main">
      <div class="card">
        <h2>Estatística Descritiva da Janela (Todos os Sensores)</h2>
        <div id="statsGrid" class="stats-grid"></div>
      </div>

      <div class="card">
        <h2>Mapa de Hardware Ativo (ESP32 DevKit V1 — 30 Pinos)</h2>
        <div id="hwMatrix" class="hw-grid"></div>
      </div>
    </div>

    <div class="card" style="margin-top:14px">
      <h2>Auditoria de Eventos Recentes</h2>
      <div class="table-wrap">
        <table>
          <thead><tr><th>ESP ID</th><th>Uptime</th><th>Cat</th><th>Sev</th><th>Descrição</th></tr></thead>
          <tbody id="eventsBody"></tbody>
        </table>
      </div>
    </div>
  </div>

  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
'''

NEW_SAAS_CSS = r''':root {
  --bg: #050a0f;
  --panel: #0b131e;
  --panel2: #131f30;
  --border: #1e334d;
  --txt: #e2e8f0;
  --muted: #64748b;
  --acc: #00f0ff;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--txt); font-family: 'Segoe UI', system-ui, monospace; line-height: 1.4; }
.shell { max-width: 1460px; margin: 0 auto; padding: 16px; }
.topbar {
  background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
  padding: 14px 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px;
}
h1 { font-size: 1.15rem; color: var(--acc); letter-spacing: 1px; }
.tag { background: rgba(0, 240, 255, 0.12); border: 1px solid var(--acc); font-size: 0.7rem; padding: 2px 7px; border-radius: 4px; }
small { color: var(--muted); font-size: 0.78rem; }
.top-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.pill { background: var(--panel2); border: 1px solid var(--border); padding: 5px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }
input[type="password"], select { background: var(--bg); color: var(--txt); border: 1px solid var(--border); border-radius: 6px; padding: 7px 10px; font-size: 0.82rem; }
.btn { background: var(--panel2); color: var(--txt); border: 1px solid var(--border); border-radius: 6px; padding: 7px 12px; font-size: 0.8rem; font-weight: 600; cursor: pointer; transition: border-color .15s, transform .1s; }
.btn:hover { border-color: var(--acc); }
.btn:active { transform: scale(0.98); }
.btn.pri { background: #0369a1; border-color: var(--acc); }
.btn.ok { background: #065f46; border-color: var(--ok); }
.btn.warn { background: #78350f; border-color: var(--warn); }
.btn.err { background: #7f1d1d; border-color: var(--err); }

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; margin-bottom: 14px; }
.kpi { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 13px; transition: border-color .2s; }
.kpi:hover { border-color: var(--acc); }
.kpi .lbl { display: block; font-size: 0.7rem; color: var(--muted); text-transform: uppercase; }
.kpi strong { display: block; font-size: 1.3rem; margin: 4px 0; color: #f8fafc; }

.grid-main { display: grid; grid-template-columns: 1.25fr 1fr; gap: 14px; margin-bottom: 14px; }
@media (max-width: 980px) { .grid-main { grid-template-columns: 1fr; } }

.card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 15px; }
.card h2 { font-size: 0.95rem; color: var(--acc); margin-bottom: 12px; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.row { display: flex; gap: 8px; flex-wrap: wrap; }
.chart-box { position: relative; height: 320px; width: 100%; }

.servo-panel { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 11px; margin-bottom: 12px; }
.servo-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; font-size: 0.84rem; }
.servo-head strong { color: var(--acc); font-size: 1rem; }
input[type="range"] { width: 100%; accent-color: var(--acc); margin: 6px 0 8px; cursor: pointer; }
.servo-presets { display: flex; flex-wrap: wrap; gap: 6px; }

.cmd-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
.pending-box { margin-top: 12px; padding: 8px 10px; background: var(--bg); border: 1px dashed var(--border); border-radius: 6px; font-size: 0.78rem; color: var(--muted); }

.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 8px; }
.stat-item { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; }
.stat-item span { display: block; font-size: 0.7rem; color: var(--muted); }
.stat-item strong { font-size: 0.88rem; color: #f8fafc; }

.hw-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 8px; }
.hw-card { background: var(--bg); border: 1px solid var(--border); border-left: 3px solid var(--ok); border-radius: 6px; padding: 9px 11px; }
.hw-card.warn { border-left-color: var(--warn); }
.hw-card .hw-top { display: flex; justify-content: space-between; font-size: 0.76rem; font-weight: 700; color: var(--acc); }
.hw-card .hw-val { font-size: 0.85rem; margin-top: 3px; color: var(--txt); }
.hw-card .hw-sub { font-size: 0.7rem; color: var(--muted); margin-top: 2px; }

.table-wrap { max-height: 270px; overflow-y: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.78rem; }
th, td { padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; }
th { color: var(--muted); position: sticky; top: 0; background: var(--panel); }

#toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.82rem; display: none; z-index: 99; }
'''

NEW_SAAS_APP_JS = r'''let chart = null;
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
    data: {
      labels: [],
      datasets: [
        { label: 'Temp (°C)', data: [], borderColor: '#f97316', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
        { label: 'Umidade (%)', data: [], borderColor: '#00f0ff', tension: 0.25, pointRadius: 1.5, yAxisID: 'y' },
        { label: 'MQ-135 Rs/R0', data: [], borderColor: '#10b981', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' },
        { label: 'MQ-2 Rs/R0', data: [], borderColor: '#eab308', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: false,
      scales: {
        y: { type: 'linear', position: 'left', grid: { color: '#1e334d' } },
        y1: { type: 'linear', position: 'right', grid: { drawOnChartArea: false } }
      }
    }
  });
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
  const header = 'seq;timestamp;uptime_sec;temp_c;humidity_pct;heat_index_c;dew_point_c;mq135_ratio;mq135_ppm;mq2_ratio;mq2_ppm;servo_deg;tilt;risk\n';
  const rows = lastData.series.map((s) =>
    `${s.seq};${new Date(s.ts * 1000).toISOString()};${s.up};${s.t};${s.h};${s.hi};${s.dp};${s.mq_r};${s.mq_e};${s.mq2_r ?? 1};${s.mq2_e ?? 0};${s.srv ?? 90};${s.tilt ? 1 : 0};${s.risk}`
  ).join('\n');
  const blob = new Blob(['\uFEFF' + header + rows], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `atalaia3_cloud_${Date.now()}.csv`;
  a.click();
}

function copyWhatsappSummary() {
  if (!lastData || !lastData.latest) return;
  const l = lastData.latest;
  const txt =
    `*ATALAIA 3 — TELEMETRIA CLOUD v6.1*\n` +
    `• Status: ${l.online ? 'ONLINE' : 'OFFLINE'} (há ${l.age_sec}s)\n` +
    `• Temperatura: ${Number(l.temperature).toFixed(1)} °C | Umidade: ${Number(l.humidity).toFixed(1)} %\n` +
    `• Ponto de Orvalho: ${Number(l.dew_point).toFixed(1)} °C | Sensação: ${Number(l.heat_index).toFixed(1)} °C\n` +
    `• MQ-135 (D34): Rs/R0=${Number(l.mq_ratio).toFixed(2)} | Est.: ${Number(l.mq_ppm_est).toFixed(0)} PPM\n` +
    `• MQ-2 (D35): Rs/R0=${Number(l.mq2_ratio ?? 1).toFixed(2)} | GLP/Fumaça: ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM\n` +
    `• SW-520D (D23): ${l.tilt_active ? 'ALARME ATIVO' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)')}\n` +
    `• Servo SG90 (D13): ${l.servo_angle ?? 90}° | Risco: ${l.risk_name}`;
  navigator.clipboard.writeText(txt).then(() => toast('Resumo copiado para WhatsApp!'));
}

function renderHwMatrix(l) {
  const items = [
    { name: 'DHT22 Clima', pin: 'D4', val: `${Number(l.temperature).toFixed(1)}°C / ${Number(l.humidity).toFixed(0)}%`, sub: `Orvalho ${Number(l.dew_point).toFixed(1)}°C`, warn: false },
    { name: 'MQ-135 Ar/VOC', pin: 'D34', val: `Rs/R0 ${Number(l.mq_ratio).toFixed(2)} (${Number(l.mq_ppm_est).toFixed(0)} PPM)`, sub: `ADC ${l.mq_raw} | ${Number(l.mq_voltage).toFixed(2)}V`, warn: Number(l.mq_ratio) < 0.45 },
    { name: 'MQ-2 Gás/Fumaça', pin: 'D35', val: `Rs/R0 ${Number(l.mq2_ratio ?? 1).toFixed(2)} (${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM)`, sub: `ADC ${l.mq2_raw ?? 0} | ${Number(l.mq2_voltage ?? 0).toFixed(2)}V`, warn: Number(l.mq2_ratio ?? 1) < 0.45 },
    { name: 'SW-520D Inclinação', pin: 'D23', val: l.tilt_active ? 'ALARME 5s!' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)'), sub: `${l.tilt_events} eventos | ${l.tilt_armed ? 'Armado' : 'Desarmado'}`, warn: Boolean(l.tilt_active) },
    { name: 'Servo Motor SG90', pin: 'D13', val: `Ângulo: ${l.servo_angle ?? 90}°`, sub: l.servo_auto ? 'Auto-Alerta ON' : 'Controle Manual', warn: false },
    { name: 'Buzzer Ativo 5V', pin: 'D14', val: l.buzzer_muted ? 'SILENCIADO' : 'ATIVO', sub: `Bip Coleta: ${l.collection_beep ? 'ON' : 'OFF'}`, warn: Boolean(l.buzzer_muted) },
    { name: 'LEDs de Status', pin: 'D25/D26/D27', val: 'Verde • Azul • Vermelho', sub: `Classificador: ${l.classifier}`, warn: Number(l.risk_level) >= 2 }
  ];
  document.getElementById('hwMatrix').innerHTML = items.map((c) => `
    <div class="hw-card ${c.warn ? 'warn' : ''}">
      <div class="hw-top"><span>${c.name}</span><span>${c.pin}</span></div>
      <div class="hw-val"><strong>${c.val}</strong></div>
      <div class="hw-sub">${c.sub}</div>
    </div>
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

      document.getElementById('kTemp').textContent = `${Number(l.temperature).toFixed(1)} °C`;
      document.getElementById('kTempSub').textContent = `${l.dht_model} • Taxa: ${Number(l.temp_rate_min).toFixed(2)} °C/m`;
      document.getElementById('kHum').textContent = `${Number(l.humidity).toFixed(1)} %`;
      document.getElementById('kDew').textContent = `Orvalho: ${Number(l.dew_point).toFixed(1)} °C`;
      document.getElementById('kMq').textContent = `${Number(l.mq_ratio).toFixed(2)}`;
      document.getElementById('kMqSub').textContent = `Est. exp.: ${Number(l.mq_ppm_est).toFixed(0)} PPM (ADC ${l.mq_raw})`;
      document.getElementById('kMq2').textContent = `${Number(l.mq2_ratio ?? 1).toFixed(2)}`;
      document.getElementById('kMq2Sub').textContent = `GLP/Fumaça: ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM (ADC ${l.mq2_raw ?? 0})`;
      document.getElementById('kTilt').textContent = l.tilt_active ? 'ALARME 5s!' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)');
      document.getElementById('kCls').textContent = `${l.classifier} (${l.tilt_events} evts)`;
      document.getElementById('kServo').textContent = `${l.servo_angle ?? 90}°`;
      document.getElementById('kServoSub').textContent = `Modo: ${l.servo_auto ? 'Auto-Alerta' : 'Manual'}`;
      document.getElementById('kHeap').textContent = `${Math.round(l.free_heap / 1024)} KB`;
      document.getElementById('kCpu').textContent = `CPU: ${Number(l.cpu_temp).toFixed(1)} °C | Bip: ${l.collection_beep ? 'ON' : 'OFF'}`;
      document.getElementById('kStore').textContent = `${l.storage_used} / ${l.storage_cap}`;
      document.getElementById('kSync').textContent = `IP: ${l.local_ip}`;

      renderHwMatrix(l);
    }

    if (chart && Array.isArray(d.series)) {
      chart.data.labels = d.series.map((s) => new Date(s.ts * 1000).toLocaleTimeString('pt-BR'));
      chart.data.datasets[0].data = d.series.map((s) => s.t);
      chart.data.datasets[1].data = d.series.map((s) => s.h);
      chart.data.datasets[2].data = d.series.map((s) => s.mq_r);
      chart.data.datasets[3].data = d.series.map((s) => Number(s.mq2_r ?? 1));
      chart.update();
    }

    const stT = d.analytics?.temp;
    const stH = d.analytics?.hum;
    const stM = d.analytics?.mq_ratio;
    const stM2 = d.analytics?.mq2_ratio;
    const stP2 = d.analytics?.mq2_ppm;
    if (stT && stH && stM) {
      const items = [
        ['Temp Média ± DP', `${stT.mean.toFixed(2)} ± ${stT.std.toFixed(2)} °C`],
        ['Temp Mediana (IIQ)', `${stT.median.toFixed(2)} (${stT.iqr.toFixed(2)}) °C`],
        ['Temp Mín / Máx', `${stT.min.toFixed(1)} / ${stT.max.toFixed(1)} °C`],
        ['Umid Média ± DP', `${stH.mean.toFixed(1)} ± ${stH.std.toFixed(1)} %`],
        ['MQ-135 Rs/R0 ± DP', `${stM.mean.toFixed(3)} ± ${stM.std.toFixed(3)}`],
        ['MQ-2 Rs/R0 ± DP', stM2 ? `${stM2.mean.toFixed(3)} ± ${stM2.std.toFixed(3)}` : 'N/D'],
        ['MQ-2 PPM Média / Máx', stP2 ? `${stP2.mean.toFixed(0)} / ${stP2.max.toFixed(0)} PPM` : 'N/D'],
        ['Amostras na Janela', `${stT.n} obs`]
      ];
      document.getElementById('statsGrid').innerHTML = items
        .map(([k, v]) => `<div class="stat-item"><span>${k}</span><strong>${v}</strong></div>`)
        .join('');
    }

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
    # 1. FIRMWARE: Config.h (Pinos D35 MQ-2, D13 Servo SG90, Structs e Config)
    # =========================================================================
    patch_file(
        os.path.join(FW, "Config.h"),
        [
            (
                "#ifndef D14\n  #define D14 14\n#endif",
                "#ifndef D13\n  #define D13 13\n#endif\n#ifndef D14\n  #define D14 14\n#endif"
            ),
            (
                "#ifndef D34\n  #define D34 34\n#endif",
                "#ifndef D34\n  #define D34 34\n#endif\n#ifndef D35\n  #define D35 35\n#endif"
            ),
            (
                "#define PIN_MQ135_AO              D34",
                "#define PIN_MQ135_AO              D34\n#define PIN_MQ2_AO                D35\n#define PIN_SERVO_SG90            D13"
            ),
            (
                "#define MQ135_RO_DEFAULT_KOHM       3.6f",
                "#define MQ135_RO_DEFAULT_KOHM       3.6f\n#define MQ2_VOLTAGE_DIVIDER_RATIO   2.0f\n#define MQ2_RL_KOHM                 5.0f\n#define MQ2_RO_DEFAULT_KOHM         9.8f"
            ),
            (
                "#define LEDC_CH_LED_VERMELHO        2\n#define PWM_FREQ_LED                5000\n#define PWM_RES_BITS                8",
                "#define LEDC_CH_LED_VERMELHO        2\n#define LEDC_CH_SERVO_SG90          3\n#define PWM_FREQ_LED                5000\n#define PWM_RES_BITS                8\n#define PWM_FREQ_SERVO              50\n#define PWM_RES_SERVO_BITS          16\n#define SERVO_MIN_US                550\n#define SERVO_MAX_US                2400"
            ),
            (
                "  float    mq135_ppm_est;",
                "  float    mq135_ppm_est;\n\n  int32_t  mq2_raw;\n  float    mq2_voltage;\n  float    mq2_rs_kohm;\n  float    mq2_ratio;\n  float    mq2_ppm_est;\n  uint8_t  mq2_state;\n  uint8_t  servo_angle;"
            ),
            (
                "  uint32_t warmupDurationMs;",
                "  uint32_t warmupDurationMs;\n\n  float    mq2R0Kohm;\n  bool     mq2Calibrated;\n  float    mq2AlertRatio;\n  float    mq2AlertThresholdPpm;\n  uint8_t  servoDefaultAngle;\n  bool     servoAutoAlertSweep;"
            )
        ],
        "firmware/atalaia3_saas/Config.h"
    )

    # =========================================================================
    # 2. FIRMWARE: DataAnalytics.h & DataAnalytics.cpp
    # =========================================================================
    patch_file(
        os.path.join(FW, "DataAnalytics.h"),
        [
            (
                "  VAR_CPU_TEMP    = 7\n};",
                "  VAR_CPU_TEMP    = 7,\n  VAR_MQ2_RAW     = 8,\n  VAR_MQ2_RATIO   = 9,\n  VAR_MQ2_EST     = 10\n};"
            )
        ],
        "firmware/atalaia3_saas/DataAnalytics.h"
    )

    patch_file(
        os.path.join(FW, "DataAnalytics.cpp"),
        [
            (
                "    case VAR_CPU_TEMP:    return s.cpu_temp;\n    default:              return s.temperature;",
                "    case VAR_CPU_TEMP:    return s.cpu_temp;\n    case VAR_MQ2_RAW:     return (float)s.mq2_raw;\n    case VAR_MQ2_RATIO:   return s.mq2_ratio;\n    case VAR_MQ2_EST:     return s.mq2_ppm_est;\n    default:              return s.temperature;"
            ),
            (
                "  if (var == VAR_MQ135_RAW || var == VAR_MQ135_RATIO || var == VAR_MQ135_EST) {\n    return (s.mq_state != SENSOR_FAIL && s.mq135_raw >= 0 && s.mq135_raw <= 4095);\n  }",
                "  if (var == VAR_MQ135_RAW || var == VAR_MQ135_RATIO || var == VAR_MQ135_EST) {\n    return (s.mq_state != SENSOR_FAIL && s.mq135_raw >= 0 && s.mq135_raw <= 4095);\n  }\n  if (var == VAR_MQ2_RAW || var == VAR_MQ2_RATIO || var == VAR_MQ2_EST) {\n    return (s.mq2_state != SENSOR_FAIL && s.mq2_raw >= 0 && s.mq2_raw <= 4095);\n  }"
            )
        ],
        "firmware/atalaia3_saas/DataAnalytics.cpp"
    )

    # =========================================================================
    # 3. FIRMWARE: Actuators.h & Actuators.cpp (Bip Coleta + Servo SG90 D13)
    # =========================================================================
    patch_file(
        os.path.join(FW, "Actuators.h"),
        [
            (
                "void triggerCollectionBeepNonBlocking();",
                "void triggerCollectionBeepNonBlocking();\n\n// Controle do Servo Motor SG90 (Pino D13)\nvoid setServoAngle(uint8_t angle, bool logEvt = true);\nuint8_t getServoAngle();\nvoid triggerServoSweepTest(uint32_t durationMs = 3000);\nvoid setServoAutoAlertEnabled(bool enabled);"
            )
        ],
        "firmware/atalaia3_saas/Actuators.h"
    )

    patch_file(
        os.path.join(FW, "Actuators.cpp"),
        [
            (
                "// Feedback curto não-bloqueante de coleta\nstatic unsigned long shortBeepEndMs    = 0;",
                "// Feedback curto não-bloqueante de coleta\nstatic unsigned long shortBeepEndMs    = 0;\n\n// Estado do Servo Motor SG90 (D13)\nstatic uint8_t       currentServoAngle = 90;\nstatic bool          servoSweepActive  = false;\nstatic unsigned long servoSweepEndMs   = 0;\nstatic unsigned long lastServoStepMs   = 0;\nstatic int           servoSweepDir     = 15;"
            ),
            (
                "static void setBuzzerRaw(bool on) {\n  if (!sysCfg.masterSoundEnabled || isTemporaryMuteActive()) {\n    on = false;\n  }\n  buzzerOutputState = on;\n  digitalWrite(PIN_BUZZER_5V, on ? HIGH : LOW);\n}",
                "static void setBuzzerRaw(bool on) {\n  if (!sysCfg.masterSoundEnabled || isTemporaryMuteActive()) {\n    on = false;\n  }\n  buzzerOutputState = on;\n  digitalWrite(PIN_BUZZER_5V, on ? HIGH : LOW);\n}\n\nstatic void writeServoPulseUs(uint32_t pulseUs) {\n  uint32_t clampedUs = constrain(pulseUs, (uint32_t)SERVO_MIN_US, (uint32_t)SERVO_MAX_US);\n  uint32_t duty = (clampedUs * 65535UL) / 20000UL;\n#if ESP_ARDUINO_VERSION >= ESP_ARDUINO_VERSION_VAL(3, 0, 0)\n  ledcWrite(PIN_SERVO_SG90, duty);\n#else\n  ledcWrite(LEDC_CH_SERVO_SG90, duty);\n#endif\n}\n\nvoid setServoAngle(uint8_t angle, bool logEvt) {\n  uint8_t safeAngle = (uint8_t)constrain((int)angle, 0, 180);\n  currentServoAngle = safeAngle;\n  uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)safeAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);\n  writeServoPulseUs(pulseUs);\n  if (logEvt) {\n    logSystemEvent(EVT_SYSTEM, 0, \"Servo SG90 (D13) posicionado em \" + String(safeAngle) + \" graus.\", \"SERVO\");\n  }\n}\n\nuint8_t getServoAngle() {\n  return currentServoAngle;\n}\n\nvoid triggerServoSweepTest(uint32_t durationMs) {\n  servoSweepActive = true;\n  servoSweepEndMs  = millis() + constrain(durationMs, 1000UL, 10000UL);\n  lastServoStepMs  = 0;\n  logSystemEvent(EVT_SYSTEM, 0, \"Teste de varredura do Servo SG90 (D13) iniciado.\", \"SERVO\");\n}\n\nvoid setServoAutoAlertEnabled(bool enabled) {\n  sysCfg.servoAutoAlertSweep = enabled;\n  logSystemEvent(EVT_SYSTEM, 0, enabled ? \"Atuacao automatica do Servo SG90 ATIVADA.\" : \"Atuacao automatica do Servo SG90 DESATIVADA.\", \"SERVO\");\n}"
            ),
            (
                "  ledcAttachChannel(PIN_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS, LEDC_CH_LED_VERMELHO);\n#else",
                "  ledcAttachChannel(PIN_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS, LEDC_CH_LED_VERMELHO);\n  ledcAttachChannel(PIN_SERVO_SG90,   PWM_FREQ_SERVO, PWM_RES_SERVO_BITS, LEDC_CH_SERVO_SG90);\n#else"
            ),
            (
                "  ledcSetup(LEDC_CH_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS);\n  ledcAttachPin(PIN_LED_VERMELHO, LEDC_CH_LED_VERMELHO);\n#endif",
                "  ledcSetup(LEDC_CH_LED_VERMELHO, PWM_FREQ_LED, PWM_RES_BITS);\n  ledcAttachPin(PIN_LED_VERMELHO, LEDC_CH_LED_VERMELHO);\n\n  ledcSetup(LEDC_CH_SERVO_SG90, PWM_FREQ_SERVO, PWM_RES_SERVO_BITS);\n  ledcAttachPin(PIN_SERVO_SG90, LEDC_CH_SERVO_SG90);\n#endif"
            ),
            (
                "  setLedGreenRaw(0);\n  setLedBlueRaw(0);\n  setLedRedRaw(0);\n}",
                "  setLedGreenRaw(0);\n  setLedBlueRaw(0);\n  setLedRedRaw(0);\n  setServoAngle(90, false);\n}"
            ),
            (
                "  if (buzzerOutputState)   mask |= (1 << 3);\n  return mask;",
                "  if (buzzerOutputState)   mask |= (1 << 3);\n  if (servoSweepActive)    mask |= (1 << 4);\n  return mask;"
            ),
            (
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 90UL, 300UL);\n  shortBeepEndMs = millis() + pulse;\n}",
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 150UL, 450UL);\n  shortBeepEndMs = millis() + pulse;\n  setBuzzerRaw(true);\n}"
            ),
            (
                "  bool criticalOrAlert = tiltAlarmSignalActive || alarmGasActive || alarmThermActive || alarmSensorActive ||\n                         (currentData.risk_level >= RISK_ALERTA);",
                "  bool criticalOrAlert = tiltAlarmSignalActive || alarmGasActive || alarmThermActive || alarmSensorActive ||\n                         (currentData.risk_level >= RISK_ALERTA);\n\n  // --------------------------------------------------------------------------\n  // 0. SERVO MOTOR SG90 (D13) — Varredura de Teste ou Resposta de Alerta\n  // --------------------------------------------------------------------------\n  if (servoSweepActive) {\n    if (now >= servoSweepEndMs) {\n      servoSweepActive = false;\n      setServoAngle(sysCfg.servoDefaultAngle > 180 ? 90 : sysCfg.servoDefaultAngle, false);\n    } else if (now - lastServoStepMs >= 160UL) {\n      lastServoStepMs = now;\n      int nextAng = (int)currentServoAngle + servoSweepDir;\n      if (nextAng >= 170) { nextAng = 170; servoSweepDir = -20; }\n      if (nextAng <= 10)  { nextAng = 10;  servoSweepDir = 20; }\n      setServoAngle((uint8_t)nextAng, false);\n    }\n  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {\n    if (now - lastServoStepMs >= 320UL) {\n      lastServoStepMs = now;\n      setServoAngle(currentServoAngle < 120 ? 150 : 30, false);\n    }\n  }"
            )
        ],
        "firmware/atalaia3_saas/Actuators.cpp"
    )

    # =========================================================================
    # 4. FIRMWARE: atalaia3_saas.ino (Garantir updateActuators antes/depois HTTPS)
    # =========================================================================
    patch_file(
        os.path.join(FW, "atalaia3_saas.ino"),
        [
            (
                "  if ((now - lastSampleTime) >= SAMPLE_INTERVAL_MS) {\n    lastSampleTime = now;\n    executePeriodicSampling10s();\n    feedSystemWatchdog();\n  }",
                "  if ((now - lastSampleTime) >= SAMPLE_INTERVAL_MS) {\n    lastSampleTime = now;\n    executePeriodicSampling10s();\n    updateActuatorsNonBlocking();\n    feedSystemWatchdog();\n  }"
            ),
            (
                "  handleWebInterfaceNonBlocking();\n  updateSaaSSyncNonBlocking();",
                "  handleWebInterfaceNonBlocking();\n  updateActuatorsNonBlocking();\n  updateSaaSSyncNonBlocking();\n  updateActuatorsNonBlocking();"
            )
        ],
        "firmware/atalaia3_saas/atalaia3_saas.ino"
    )

    # =========================================================================
    # 5. FIRMWARE: Storage.cpp (Ativar bip de coleta por padrao + MQ-2 + SG90)
    # =========================================================================
    patch_file(
        os.path.join(FW, "Storage.cpp"),
        [
            (
                "  sysCfg.warmupDurationMs    = DEFAULT_WARMUP_MS;",
                "  sysCfg.warmupDurationMs    = DEFAULT_WARMUP_MS;\n\n  sysCfg.mq2R0Kohm           = MQ2_RO_DEFAULT_KOHM;\n  sysCfg.mq2Calibrated       = false;\n  sysCfg.mq2AlertRatio       = 0.45f;\n  sysCfg.mq2AlertThresholdPpm= 600.0f;\n  sysCfg.servoDefaultAngle   = 90;\n  sysCfg.servoAutoAlertSweep = false;"
            ),
            (
                "  sysCfg.masterSoundEnabled   = true;\n  sysCfg.alarmsAudioEnabled   = true;\n  sysCfg.collectionBeepEnabled= false;\n  sysCfg.beepPulseMs          = 20;",
                "  sysCfg.masterSoundEnabled   = true;\n  sysCfg.alarmsAudioEnabled   = true;\n  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 160;"
            ),
            (
                "    sysCfg.warmupDurationMs    = doc[\"warmup_ms\"] | DEFAULT_WARMUP_MS;",
                "    sysCfg.warmupDurationMs    = doc[\"warmup_ms\"] | DEFAULT_WARMUP_MS;\n    sysCfg.mq2R0Kohm           = doc[\"mq2_r0\"] | MQ2_RO_DEFAULT_KOHM;\n    sysCfg.mq2Calibrated       = doc[\"mq2_cal\"] | false;\n    sysCfg.mq2AlertRatio       = doc[\"mq2_alt_r\"] | 0.45f;\n    sysCfg.mq2AlertThresholdPpm= doc[\"mq2_ppm_th\"] | 600.0f;\n    sysCfg.servoDefaultAngle   = doc[\"srv_ang\"] | 90;\n    sysCfg.servoAutoAlertSweep = doc[\"srv_auto\"] | false;"
            ),
            (
                "    sysCfg.masterSoundEnabled   = doc[\"snd_master\"] | true;\n    sysCfg.alarmsAudioEnabled   = doc[\"snd_alarms\"] | true;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | false;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 20;",
                "    sysCfg.masterSoundEnabled   = doc[\"snd_master\"] | true;\n    sysCfg.alarmsAudioEnabled   = doc[\"snd_alarms\"] | true;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 160;"
            ),
            (
                "  doc[\"warmup_ms\"]    = sysCfg.warmupDurationMs;",
                "  doc[\"warmup_ms\"]    = sysCfg.warmupDurationMs;\n  doc[\"mq2_r0\"]       = sysCfg.mq2R0Kohm;\n  doc[\"mq2_cal\"]      = sysCfg.mq2Calibrated;\n  doc[\"mq2_alt_r\"]    = sysCfg.mq2AlertRatio;\n  doc[\"mq2_ppm_th\"]   = sysCfg.mq2AlertThresholdPpm;\n  doc[\"srv_ang\"]      = sysCfg.servoDefaultAngle;\n  doc[\"srv_auto\"]     = sysCfg.servoAutoAlertSweep;"
            )
        ],
        "firmware/atalaia3_saas/Storage.cpp"
    )

    # =========================================================================
    # 6. FIRMWARE: Sensors.h, Sensors.cpp & AtalaiaModel.h (Leitura MQ-2 D35)
    # =========================================================================
    patch_file(
        os.path.join(FW, "AtalaiaModel.h"),
        [
            (
                "    float   mqBaselineRatio;\n    bool    mqWarmupComplete;",
                "    float   mqBaselineRatio;\n    bool    mqWarmupComplete;\n    float   mq2Ratio;\n    float   mq2PpmEst;\n    uint8_t mq2Health;"
            ),
            (
                "      if (gasAlert) {\n        return {\n          CLS_ALTERACAO_GASES,\n          RISK_ALERTA,\n          \"ALTERACAO_GASES_ALERTA\",\n          \"Desvio persistente de gases/compostos volateis em relacao a linha de base.\",\n          \"#f97316\"\n        };\n      }\n    }",
                "      if (gasAlert) {\n        return {\n          CLS_ALTERACAO_GASES,\n          RISK_ALERTA,\n          \"ALTERACAO_GASES_ALERTA\",\n          \"Desvio persistente de gases/compostos volateis em relacao a linha de base.\",\n          \"#f97316\"\n        };\n      }\n    }\n\n    // 2B. Avaliação de Gases Inflamáveis / Fumaça (MQ-2 no D35)\n    if (in.mqWarmupComplete && in.mq2Health != SENSOR_FAIL) {\n      if (in.mq2Ratio <= 0.32f || in.mq2PpmEst >= sysCfg.mq2AlertThresholdPpm) {\n        return {\n          CLS_ALTERACAO_GASES,\n          RISK_CRITICO,\n          \"GAS_INFLAMAVEL_MQ2_CRITICO\",\n          \"Concentracao elevada de gas inflamavel/fumaca detectada pelo MQ-2 (D35).\",\n          \"#ef4444\"\n        };\n      }\n      if (in.mq2Ratio <= sysCfg.mq2AlertRatio) {\n        return {\n          CLS_ALTERACAO_GASES,\n          RISK_ALERTA,\n          \"GAS_INFLAMAVEL_MQ2_ALERTA\",\n          \"Desvio significativo de gases combustiveis/fumaca no MQ-2 (D35).\",\n          \"#f97316\"\n        };\n      }\n    }"
            )
        ],
        "firmware/atalaia3_saas/AtalaiaModel.h"
    )

    patch_file(
        os.path.join(FW, "Sensors.h"),
        [
            (
                "// Controles e consultas do MQ-135 (D34)\nMq135Reading readMq135Detailed(float tempC, float humPct);\nbool calibrateMq135CleanAir(float knownCleanAirRatio = 1.0f);\nfloat getMq135BaselineRatio();",
                "// Controles e consultas do MQ-135 (D34) e MQ-2 (D35)\nMq135Reading readMq135Detailed(float tempC, float humPct);\nMq135Reading readMq2Detailed(float tempC, float humPct);\nbool calibrateMq135CleanAir(float knownCleanAirRatio = 1.0f);\nbool calibrateMq2CleanAir(float knownCleanAirRatio = 1.0f);\nfloat getMq135BaselineRatio();\nfloat getMq2BaselineRatio();"
            )
        ],
        "firmware/atalaia3_saas/Sensors.h"
    )

    patch_file(
        os.path.join(FW, "Sensors.cpp"),
        [
            (
                "static float   mqBaselineRatio     = 1.0f;\nstatic bool    mqBaselineInitialized = false;",
                "static float   mqBaselineRatio     = 1.0f;\nstatic bool    mqBaselineInitialized = false;\nstatic float   mq2BaselineRatio    = 1.0f;\nstatic bool    mq2BaselineInitialized = false;"
            ),
            (
                "  analogReadResolution(12);\n  analogSetPinAttenuation(PIN_MQ135_AO, ADC_11db);\n  pinMode(PIN_MQ135_AO, INPUT);",
                "  analogReadResolution(12);\n  analogSetPinAttenuation(PIN_MQ135_AO, ADC_11db);\n  pinMode(PIN_MQ135_AO, INPUT);\n  analogSetPinAttenuation(PIN_MQ2_AO, ADC_11db);\n  pinMode(PIN_MQ2_AO, INPUT);"
            ),
            (
                "  logSystemEvent(EVT_SENSOR, 0,\n                 String(\"Sensores inicializados: DHT=\") + getDhtTypeLabel() +\n                 \" (D4), MQ135_AO=D34, SW520D=D2 (pino inicial=\" +\n                 String(rawPin == LOW ? \"LOW\" : \"HIGH\") + \").\",\n                 \"SENSORS\");",
                "  logSystemEvent(EVT_SENSOR, 0,\n                 String(\"Sensores inicializados: DHT=\") + getDhtTypeLabel() +\n                 \" (D4), MQ135=D34, MQ2=D35, SW520D=D23, SG90=D13, BUZZER=D14.\",\n                 \"SENSORS\");"
            ),
            (
                "float getMq135BaselineRatio() {\n  return mqBaselineRatio;\n}",
                "Mq135Reading readMq2Detailed(float tempC, float humPct) {\n  Mq135Reading r;\n  memset(&r, 0, sizeof(Mq135Reading));\n\n  const int N = 12;\n  int vals[N];\n  for (int i = 0; i < N; i++) {\n    vals[i] = analogRead(PIN_MQ2_AO);\n  }\n  for (int i = 0; i < N - 1; i++) {\n    for (int j = i + 1; j < N; j++) {\n      if (vals[j] < vals[i]) {\n        int tmp = vals[i];\n        vals[i] = vals[j];\n        vals[j] = tmp;\n      }\n    }\n  }\n  long sum = 0;\n  for (int i = 2; i < N - 2; i++) sum += vals[i];\n  r.rawAdc = (int32_t)(sum / (N - 4));\n\n  float vPin = ((float)constrain(r.rawAdc, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;\n  r.voltagePin = constrain(vPin, 0.0f, MQ135_ADC_VREF);\n\n  float vSens = r.voltagePin * MQ2_VOLTAGE_DIVIDER_RATIO;\n  if (vSens < 0.05f) vSens = 0.05f;\n  if (vSens >= MQ135_VCC_SENSOR) vSens = MQ135_VCC_SENSOR - 0.05f;\n  r.voltageSensor = vSens;\n\n  r.rsKohm = ((MQ135_VCC_SENSOR - vSens) / vSens) * MQ2_RL_KOHM;\n\n  float envCorr = 1.0f - 0.0038f * (tempC - 20.0f) - 0.0018f * (humPct - 65.0f);\n  envCorr = constrain(envCorr, 0.55f, 1.45f);\n  float rsCorr = r.rsKohm / envCorr;\n\n  float r0 = (sysCfg.mq2R0Kohm > 0.1f) ? sysCfg.mq2R0Kohm : MQ2_RO_DEFAULT_KOHM;\n  r.rsR0Ratio  = rsCorr / r0;\n  r.calibrated = sysCfg.mq2Calibrated;\n  r.warmedUp   = (millis() >= sysCfg.warmupDurationMs);\n\n  // Curva log-log tipica GLP/Propano MQ-2 (Rs/R0)\n  float estPpm = 574.25f * pow(constrain(r.rsR0Ratio, 0.08f, 10.0f), -2.222f);\n  r.ppmEstimate = constrain(estPpm, GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);\n\n  if (r.rawAdc <= 5 || r.rawAdc >= 4090) {\n    r.healthState = SENSOR_FAIL;\n  } else if (!r.warmedUp) {\n    r.healthState = SENSOR_WARMING;\n  } else {\n    r.healthState = SENSOR_OK;\n  }\n  return r;\n}\n\nbool calibrateMq2CleanAir(float knownCleanAirRatio) {\n  Mq135Reading r = readMq2Detailed(lastValidTemp, lastValidHum);\n  if (r.rawAdc <= 10 || r.rawAdc >= 4085 || r.rsKohm <= 0.1f) return false;\n  float ratio = (knownCleanAirRatio > 0.1f) ? knownCleanAirRatio : 1.0f;\n  sysCfg.mq2R0Kohm     = r.rsKohm / ratio;\n  sysCfg.mq2Calibrated = true;\n  saveSystemConfig();\n  logSystemEvent(EVT_SENSOR, 0, \"MQ-2 (D35) calibrado: R0=\" + String(sysCfg.mq2R0Kohm, 2) + \" kOhm.\", \"MQ2\");\n  return true;\n}\n\nfloat getMq135BaselineRatio() {\n  return mqBaselineRatio;\n}\n\nfloat getMq2BaselineRatio() {\n  return mq2BaselineRatio;\n}"
            ),
            (
                "  Mq135Reading mq = readMq135Detailed(t, h);",
                "  Mq135Reading mq = readMq135Detailed(t, h);\n  Mq135Reading mq2 = readMq2Detailed(t, h);\n\n  if (mq2.warmedUp && mq2.healthState == SENSOR_OK) {\n    if (!mq2BaselineInitialized) {\n      mq2BaselineRatio = mq2.rsR0Ratio;\n      mq2BaselineInitialized = true;\n    } else if (currentData.risk_level == RISK_NORMAL) {\n      mq2BaselineRatio = (0.05f * mq2.rsR0Ratio) + (0.95f * mq2BaselineRatio);\n    }\n  }"
            ),
            (
                "  cIn.thermalPersistCount = thermalPersistCnt;\n  cIn.gasPersistCount     = gasPersistCnt;",
                "  cIn.thermalPersistCount = thermalPersistCnt;\n  cIn.gasPersistCount     = gasPersistCnt;\n  cIn.mq2Ratio            = mq2.rsR0Ratio;\n  cIn.mq2PpmEst           = mq2.ppmEstimate;\n  cIn.mq2Health           = mq2.healthState;"
            ),
            (
                "  if (mq.warmedUp && mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm) {",
                "  if (mq.warmedUp && (mq.ppmEstimate >= sysCfg.gasAlertThresholdPpm || mq2.ppmEstimate >= sysCfg.mq2AlertThresholdPpm)) {"
            ),
            (
                "  s.mq135_ppm_est    = mq.ppmEstimate;",
                "  s.mq135_ppm_est    = mq.ppmEstimate;\n  s.mq2_raw          = mq2.rawAdc;\n  s.mq2_voltage      = mq2.voltagePin;\n  s.mq2_rs_kohm      = mq2.rsKohm;\n  s.mq2_ratio        = mq2.rsR0Ratio;\n  s.mq2_ppm_est      = mq2.ppmEstimate;\n  s.mq2_state        = mq2.healthState;\n  s.servo_angle      = getServoAngle();"
            )
        ],
        "firmware/atalaia3_saas/Sensors.cpp"
    )

    # =========================================================================
    # 7. FIRMWARE: SaaSClient.cpp & WebInterface.cpp
    # =========================================================================
    patch_file(
        os.path.join(FW, "SaaSClient.cpp"),
        [
            (
                "    } else if (strcmp(action, \"calibrate_mq\") == 0) {\n      calibrateMq135CleanAir(1.0f);\n    }",
                "    } else if (strcmp(action, \"calibrate_mq\") == 0) {\n      calibrateMq135CleanAir(1.0f);\n      calibrateMq2CleanAir(1.0f);\n    } else if (strcmp(action, \"servo\") == 0) {\n      if (cmd[\"sweep\"].as<bool>()) {\n        triggerServoSweepTest(3200);\n      } else if (cmd[\"auto_alert\"].is<bool>()) {\n        setServoAutoAlertEnabled(cmd[\"auto_alert\"].as<bool>());\n        saveSystemConfig();\n      } else if (cmd[\"angle\"].is<int>()) {\n        uint8_t ang = (uint8_t)constrain(cmd[\"angle\"].as<int>(), 0, 180);\n        sysCfg.servoDefaultAngle = ang;\n        setServoAngle(ang, true);\n        saveSystemConfig();\n      }\n    } else if (strcmp(action, \"beep_collect\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.collectionBeepEnabled;\n      setCollectionBeepEnabled(en);\n      saveSystemConfig();\n      if (en) triggerCollectionBeepNonBlocking();\n    }"
            ),
            (
                "  doc[\"mq_cal\"]         = sysCfg.mq135Calibrated;",
                "  doc[\"mq_cal\"]         = sysCfg.mq135Calibrated;\n\n  doc[\"mq2_raw\"]        = currentData.mq2_raw;\n  doc[\"mq2_voltage\"]    = currentData.mq2_voltage;\n  doc[\"mq2_rs_kohm\"]    = currentData.mq2_rs_kohm;\n  doc[\"mq2_ratio\"]      = currentData.mq2_ratio;\n  doc[\"mq2_ppm_est\"]    = currentData.mq2_ppm_est;\n  doc[\"mq2_cal\"]        = sysCfg.mq2Calibrated;\n  doc[\"servo_angle\"]    = getServoAngle();\n  doc[\"servo_auto\"]     = sysCfg.servoAutoAlertSweep;\n  doc[\"collection_beep\"]= sysCfg.collectionBeepEnabled;"
            )
        ],
        "firmware/atalaia3_saas/SaaSClient.cpp"
    )

    patch_file(
        os.path.join(FW, "WebInterface.cpp"),
        [
            (
                "  doc[\"mq_certified\"]   = false;",
                "  doc[\"mq_certified\"]   = false;\n\n  doc[\"mq2_raw\"]        = currentData.mq2_raw;\n  doc[\"mq2_voltage\"]    = currentData.mq2_voltage;\n  doc[\"mq2_rs_kohm\"]    = currentData.mq2_rs_kohm;\n  doc[\"mq2_ratio\"]      = currentData.mq2_ratio;\n  doc[\"mq2_ppm_est\"]    = currentData.mq2_ppm_est;\n  doc[\"mq2_cal\"]        = sysCfg.mq2Calibrated;\n  doc[\"servo_angle\"]    = getServoAngle();\n  doc[\"servo_auto\"]     = sysCfg.servoAutoAlertSweep;"
            ),
            (
                "  int varIdx = server.hasArg(\"var\") ? server.arg(\"var\").toInt() : 0;\n  AnalyticsVariable var = (AnalyticsVariable)constrain(varIdx, 0, 7);",
                "  int varIdx = server.hasArg(\"var\") ? server.arg(\"var\").toInt() : 0;\n  AnalyticsVariable var = (AnalyticsVariable)constrain(varIdx, 0, 10);"
            ),
            (
                "      o[\"mq_e\"] = buf[i].mq135_ppm_est;",
                "      o[\"mq_e\"] = buf[i].mq135_ppm_est;\n      o[\"mq2_r\"]= buf[i].mq2_ratio;\n      o[\"mq2_e\"]= buf[i].mq2_ppm_est;\n      o[\"srv\"]  = buf[i].servo_angle;"
            ),
            (
                "  server.on(\"/api/led\", HTTP_POST, handleApiLedControl);",
                "  server.on(\"/api/led\", HTTP_POST, handleApiLedControl);\n  server.on(\"/api/servo\", HTTP_POST, []() {\n    if (!requireAdminAuth()) return;\n    if (server.arg(\"sweep\") == \"1\") {\n      triggerServoSweepTest(3200);\n      sendJson(200, \"{\\\"ok\\\":true,\\\"message\\\":\\\"Varredura Servo SG90 (D13) iniciada\\\"}\");\n      return;\n    }\n    if (server.hasArg(\"auto_alert\")) {\n      bool en = (server.arg(\"auto_alert\") == \"1\" || server.arg(\"auto_alert\") == \"true\");\n      setServoAutoAlertEnabled(en);\n      saveSystemConfig();\n      sendJson(200, \"{\\\"ok\\\":true,\\\"message\\\":\\\"Modo automatico SG90 atualizado\\\"}\");\n      return;\n    }\n    uint8_t ang = (uint8_t)constrain(server.arg(\"angle\").toInt(), 0, 180);\n    sysCfg.servoDefaultAngle = ang;\n    setServoAngle(ang, true);\n    saveSystemConfig();\n    sendJson(200, \"{\\\"ok\\\":true,\\\"message\\\":\\\"Servo SG90 posicionado em \" + String(ang) + \" graus\\\"}\");\n  });"
            )
        ],
        "firmware/atalaia3_saas/WebInterface.cpp"
    )

    # =========================================================================
    # 8. SQL + SAAS VERCEL BACKEND (schema.sql, ingest.js, telemetry.js, command.js)
    # =========================================================================
    patch_file(
        os.path.join(ROOT, "sql", "schema.sql"),
        [
            (
                "CREATE INDEX IF NOT EXISTS idx_commands_pending ON device_commands (station_id, status, id ASC);",
                "CREATE INDEX IF NOT EXISTS idx_commands_pending ON device_commands (station_id, status, id ASC);\n\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage REAL DEFAULT 0;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm REAL DEFAULT 0;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio REAL DEFAULT 1;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est REAL DEFAULT 0;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle SMALLINT DEFAULT 90;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_auto BOOLEAN DEFAULT FALSE;\nALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE;"
            )
        ],
        "sql/schema.sql"
    )

    patch_file(
        os.path.join(SAAS, "api", "ingest.js"),
        [
            (
                "    const b = req.body || {};\n    const stationId = sanitizeStr(b.station_id || 'ATALAIA-03', 32);",
                "    const b = req.body || {};\n    const stationId = sanitizeStr(b.station_id || 'ATALAIA-03', 32);\n\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_raw INTEGER DEFAULT 0`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_voltage REAL DEFAULT 0`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_rs_kohm REAL DEFAULT 0`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ratio REAL DEFAULT 1`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS mq2_ppm_est REAL DEFAULT 0`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_angle SMALLINT DEFAULT 90`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS servo_auto BOOLEAN DEFAULT FALSE`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE`;"
            ),
            (
                "        mq_raw, mq_voltage, mq_rs_kohm, mq_ratio, mq_ppm_est,\n        tilt_active, tilt_logic, tilt_events, tilt_armed, tilt_pattern, buzzer_muted,",
                "        mq_raw, mq_voltage, mq_rs_kohm, mq_ratio, mq_ppm_est,\n        mq2_raw, mq2_voltage, mq2_rs_kohm, mq2_ratio, mq2_ppm_est,\n        servo_angle, servo_auto, collection_beep,\n        tilt_active, tilt_logic, tilt_events, tilt_armed, tilt_pattern, buzzer_muted,"
            ),
            (
                "        ${Number(b.mq_raw || 0)}, ${Number(b.mq_voltage || 0)}, ${Number(b.mq_rs_kohm || 0)},\n        ${Number(b.mq_ratio || 0)}, ${Number(b.mq_ppm_est || 0)},\n        ${Boolean(b.tilt_active)},",
                "        ${Number(b.mq_raw || 0)}, ${Number(b.mq_voltage || 0)}, ${Number(b.mq_rs_kohm || 0)},\n        ${Number(b.mq_ratio || 0)}, ${Number(b.mq_ppm_est || 0)},\n        ${Number(b.mq2_raw || 0)}, ${Number(b.mq2_voltage || 0)}, ${Number(b.mq2_rs_kohm || 0)},\n        ${Number(b.mq2_ratio || 1)}, ${Number(b.mq2_ppm_est || 0)},\n        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)},\n        ${Boolean(b.tilt_active)},"
            )
        ],
        "saas_vercel/api/ingest.js"
    )

    patch_file(
        os.path.join(SAAS, "api", "telemetry.js"),
        [
            (
                "        mq_ratio AS mq_r,\n        mq_ppm_est AS mq_e,",
                "        mq_ratio AS mq_r,\n        mq_ppm_est AS mq_e,\n        COALESCE(mq2_ratio, 1) AS mq2_r,\n        COALESCE(mq2_ppm_est, 0) AS mq2_e,\n        COALESCE(servo_angle, 90) AS srv,"
            ),
            (
                "    const analytics = {\n      temp: calcStats(series.map((x) => Number(x.t))),\n      hum: calcStats(series.map((x) => Number(x.h))),\n      mq_ratio: calcStats(series.map((x) => Number(x.mq_r)))\n    };",
                "    const analytics = {\n      temp: calcStats(series.map((x) => Number(x.t))),\n      hum: calcStats(series.map((x) => Number(x.h))),\n      mq_ratio: calcStats(series.map((x) => Number(x.mq_r))),\n      mq2_ratio: calcStats(series.map((x) => Number(x.mq2_r))),\n      mq2_ppm: calcStats(series.map((x) => Number(x.mq2_e)))\n    };"
            )
        ],
        "saas_vercel/api/telemetry.js"
    )

    patch_file(
        os.path.join(SAAS, "api", "command.js"),
        [
            (
                "const ALLOWED_ACTIONS = new Set([\n  'arm_tilt', 'disarm_tilt', 'mute', 'unmute',\n  'tilt_pattern', 'test_audio', 'led',\n  'calibrate_mq', 'clear_storage', 'config', 'reboot'\n]);",
                "const ALLOWED_ACTIONS = new Set([\n  'arm_tilt', 'disarm_tilt', 'mute', 'unmute',\n  'tilt_pattern', 'test_audio', 'led',\n  'calibrate_mq', 'clear_storage', 'config', 'reboot',\n  'servo', 'beep_collect'\n]);"
            ),
            (
                "  if (body.collection_beep !== undefined) payload.collection_beep = Boolean(body.collection_beep);",
                "  if (body.collection_beep !== undefined) payload.collection_beep = Boolean(body.collection_beep);\n  if (body.angle !== undefined) payload.angle = Math.min(180, Math.max(0, Number(body.angle)));\n  if (body.sweep !== undefined) payload.sweep = Boolean(body.sweep);\n  if (body.auto_alert !== undefined) payload.auto_alert = Boolean(body.auto_alert);\n  if (body.enabled !== undefined) payload.enabled = Boolean(body.enabled);"
            )
        ],
        "saas_vercel/api/command.js"
    )

    # =========================================================================
    # 9. FRONTEND SAAS VERCEL (index.html, style.css, app.js)
    # =========================================================================
    with open(os.path.join(SAAS, "public", "index.html"), "w", encoding="utf-8") as f:
        f.write(NEW_SAAS_HTML.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "style.css"), "w", encoding="utf-8") as f:
        f.write(NEW_SAAS_CSS.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "app.js"), "w", encoding="utf-8") as f:
        f.write(NEW_SAAS_APP_JS.lstrip("\n"))
    print("[OK] Frontend SaaS Vercel (index.html, style.css, app.js) atualizado.")

    # =========================================================================
    # 10. PAINEL LOCAL EMBARCADO (firmware/data/index.html e app.js)
    # =========================================================================
    patch_file(
        os.path.join(FW_DATA, "index.html"),
        [
            (
                "<div class=\"kpi\"><div class=\"kpi-lbl\">MQ-135 (D34)</div><div class=\"kpi-val\" id=\"kpiMq\">-.-- Rs/R0</div><div class=\"kpi-sub\" id=\"kpiMqSub\">Est. exp.</div></div>",
                "<div class=\"kpi\"><div class=\"kpi-lbl\">MQ-135 (D34)</div><div class=\"kpi-val\" id=\"kpiMq\">-.-- Rs/R0</div><div class=\"kpi-sub\" id=\"kpiMqSub\">Est. exp.</div></div>\n            <div class=\"kpi\"><div class=\"kpi-lbl\">MQ-2 (D35)</div><div class=\"kpi-val\" id=\"kpiMq2\">-.-- Rs/R0</div><div class=\"kpi-sub\" id=\"kpiMq2Sub\">GLP/Fumaça</div></div>\n            <div class=\"kpi\"><div class=\"kpi-lbl\">Servo SG90 (D13)</div><div class=\"kpi-val\" id=\"kpiServo\">90°</div><div class=\"kpi-sub\" id=\"kpiServoSub\">Pino D13</div></div>"
            ),
            (
                "<option value=\"mq_r\">MQ-135 Razão Rs/R0</option>",
                "<option value=\"mq_r\">MQ-135 Razão Rs/R0</option>\n                  <option value=\"mq2_r\">MQ-2 Razão Rs/R0</option>"
            ),
            (
                "<button class=\"btn ok\" onclick=\"postAlarm('unmute')\">Reativar Áudio</button>\n            </div>",
                "<button class=\"btn ok\" onclick=\"postAlarm('unmute')\">Reativar Áudio</button>\n              <button class=\"btn primary\" onclick=\"apiPost('/api/config',{collection_beep:'1'},true)\">Ativar Bip Coleta</button>\n              <button class=\"btn\" onclick=\"apiPost('/api/servo',{sweep:'1'},true)\">Varredura Servo SG90 (D13)</button>\n            </div>"
            )
        ],
        "firmware/data/index.html"
    )

    patch_file(
        os.path.join(FW_DATA, "app.js"),
        [
            (
                "document.getElementById(\"kpiMqSub\").textContent = `Est. exp.: ${Number(d.mq_ppm_est).toFixed(0)} (ADC ${d.mq_raw})`;",
                "document.getElementById(\"kpiMqSub\").textContent = `Est. exp.: ${Number(d.mq_ppm_est).toFixed(0)} (ADC ${d.mq_raw})`;\n  if(document.getElementById(\"kpiMq2\")) document.getElementById(\"kpiMq2\").textContent = `${Number(d.mq2_ratio ?? 1).toFixed(2)} Rs/R0`;\n  if(document.getElementById(\"kpiMq2Sub\")) document.getElementById(\"kpiMq2Sub\").textContent = `GLP/Fumaça: ${Number(d.mq2_ppm_est ?? 0).toFixed(0)} (ADC ${d.mq2_raw ?? 0})`;\n  if(document.getElementById(\"kpiServo\")) document.getElementById(\"kpiServo\").textContent = `${d.servo_angle ?? 90}°`;"
            )
        ],
        "firmware/data/app.js"
    )

    print("\n=====================================================================")
    print(" [CONCLUIDO] aj1.py aplicado com sucesso!")
    print("=====================================================================")


if __name__ == "__main__":
    main()