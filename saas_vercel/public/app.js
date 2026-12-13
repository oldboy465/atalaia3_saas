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
