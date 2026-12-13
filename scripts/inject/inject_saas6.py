import os

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
PUB = os.path.join(ROOT, "saas_vercel", "public")

APP_JS = r'''let chart = null;
let lastData = null;

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._t);
  window._t = setTimeout(() => (el.style.display = 'none'), 3000);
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
        { label: 'MQ-135 Rs/R0', data: [], borderColor: '#10b981', tension: 0.25, pointRadius: 1.5, yAxisID: 'y1' }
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
  const header = 'seq;timestamp;uptime_sec;temp_c;humidity_pct;heat_index_c;dew_point_c;mq_ratio;mq_ppm_est;tilt;risk\n';
  const rows = lastData.series.map((s) =>
    `${s.seq};${new Date(s.ts * 1000).toISOString()};${s.up};${s.t};${s.h};${s.hi};${s.dp};${s.mq_r};${s.mq_e};${s.tilt ? 1 : 0};${s.risk}`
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
    `*ATALAIA 3 — TELEMETRIA CLOUD*\n` +
    `• Status: ${l.online ? 'ONLINE' : 'OFFLINE'} (há ${l.age_sec}s)\n` +
    `• Temperatura: ${Number(l.temperature).toFixed(1)} °C | Umidade: ${Number(l.humidity).toFixed(1)} %\n` +
    `• Ponto de Orvalho: ${Number(l.dew_point).toFixed(1)} °C | Sensação: ${Number(l.heat_index).toFixed(1)} °C\n` +
    `• MQ-135: Rs/R0=${Number(l.mq_ratio).toFixed(2)} | Est. Exp.: ${Number(l.mq_ppm_est).toFixed(0)} PPM\n` +
    `• SW-520D: ${l.tilt_active ? 'ALARME ATIVO' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)')}\n` +
    `• Risco: ${l.risk_name} (${l.classifier})`;
  navigator.clipboard.writeText(txt).then(() => toast('Resumo copiado para WhatsApp!'));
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
      document.getElementById('kTilt').textContent = l.tilt_active ? 'ALARME 5s!' : (l.tilt_logic ? 'LOW(1)' : 'HIGH(0)');
      document.getElementById('kCls').textContent = `${l.classifier} (${l.tilt_events} evts)`;
      document.getElementById('kHeap').textContent = `${Math.round(l.free_heap / 1024)} KB`;
      document.getElementById('kCpu').textContent = `CPU: ${Number(l.cpu_temp).toFixed(1)} °C | RSSI: ${l.wifi_rssi} dBm`;
      document.getElementById('kStore').textContent = `${l.storage_used} / ${l.storage_cap}`;
      document.getElementById('kSync').textContent = `IP: ${l.local_ip}`;
    }

    if (chart && Array.isArray(d.series)) {
      chart.data.labels = d.series.map((s) => new Date(s.ts * 1000).toLocaleTimeString('pt-BR'));
      chart.data.datasets[0].data = d.series.map((s) => s.t);
      chart.data.datasets[1].data = d.series.map((s) => s.h);
      chart.data.datasets[2].data = d.series.map((s) => s.mq_r);
      chart.update();
    }

    const stT = d.analytics?.temp;
    const stH = d.analytics?.hum;
    const stM = d.analytics?.mq_ratio;
    if (stT && stH && stM) {
      const items = [
        ['Temp Média ± DP', `${stT.mean.toFixed(2)} ± ${stT.std.toFixed(2)} °C`],
        ['Temp Mediana (IIQ)', `${stT.median.toFixed(2)} (${stT.iqr.toFixed(2)}) °C`],
        ['Temp Mín / Máx', `${stT.min.toFixed(1)} / ${stT.max.toFixed(1)} °C`],
        ['Umid Média ± DP', `${stH.mean.toFixed(1)} ± ${stH.std.toFixed(1)} %`],
        ['Rs/R0 Média ± DP', `${stM.mean.toFixed(3)} ± ${stM.std.toFixed(3)}`],
        ['Amostras Janela', `${stT.n} obs`]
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
  poll();
  setInterval(poll, 3000);
});
'''

ORGANIZAR_BAT = r'''@echo off
setlocal
set "ROOT=C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
mkdir "%ROOT%\scripts" 2>nul
move /Y "%ROOT%\*.py" "%ROOT%\scripts\" 2>nul
move /Y "%ROOT%\criar_estrutura.bat" "%ROOT%\scripts\" 2>nul
echo [OK] Scripts de automacao organizados em %ROOT%\scripts\
'''

os.makedirs(PUB, exist_ok=True)
with open(os.path.join(PUB, "app.js"), "w", encoding="utf-8") as f:
    f.write(APP_JS.lstrip("\n"))

with open(os.path.join(ROOT, "organizar.bat"), "w", encoding="utf-8") as f:
    f.write(ORGANIZAR_BAT.lstrip("\n"))

print("[OK] saas_vercel/public/app.js e organizar.bat gravados com sucesso.")