let chart = null;
let lastData = null;

function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.style.display = 'block';
  clearTimeout(window._t);
  window._t = setTimeout(() => (el.style.display = 'none'), 3000);
}

function setupTooltips() {
  const tip = document.getElementById('floatingTip');
  if (!tip) return;

  const show = (el, x, y) => {
    const txt = el.getAttribute('data-tip');
    if (!txt) return;
    tip.textContent = txt;
    tip.style.display = 'block';
    const pad = 12;
    const rect = tip.getBoundingClientRect();
    let left = x + 14;
    let top = y + 14;
    if (left + rect.width > window.innerWidth - pad) left = Math.max(pad, x - rect.width - 12);
    if (top + rect.height > window.innerHeight - pad) top = Math.max(pad, y - rect.height - 12);
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  };

  document.addEventListener('mouseover', (e) => {
    const target = e.target.closest('[data-tip]');
    if (target) show(target, e.clientX, e.clientY);
  });
  document.addEventListener('mousemove', (e) => {
    if (tip.style.display === 'block') show(e.target.closest('[data-tip]') || tip, e.clientX, e.clientY);
  });
  document.addEventListener('mouseout', (e) => {
    if (e.target.closest('[data-tip]')) tip.style.display = 'none';
  });
  document.addEventListener('touchstart', (e) => {
    const target = e.target.closest('[data-tip]');
    if (target && e.touches[0]) {
      show(target, e.touches[0].clientX, e.touches[0].clientY);
      clearTimeout(window._tipTouch);
      window._tipTouch = setTimeout(() => (tip.style.display = 'none'), 2600);
    } else {
      tip.style.display = 'none';
    }
  }, { passive: true });
}

function setServoPreset(ang, autoSend = false) {
  const sl = document.getElementById('servoSlider');
  const lbl = document.getElementById('servoTargetLbl');
  if (sl) sl.value = ang;
  if (lbl) lbl.textContent = `${ang}°`;
  if (autoSend) sendCmd('servo', { angle: Number(ang) });
}

function classifyAirQuality(l) {
  const r135 = Number(l.mq_ratio ?? 1);
  const ppm135 = Number(l.mq_ppm_est ?? 10);
  const r2 = Number(l.mq2_ratio ?? 1);
  const ppm2 = Number(l.mq2_ppm_est ?? 35);

  // Classificação MQ-135 (Ar / VOCs)
  let q135 = { lvl: 'EXCELENTE', cls: '', desc: 'Ar limpo, baixa carga de VOCs/CO2' };
  if (r135 < 0.35 || ppm135 >= 800) q135 = { lvl: 'CRÍTICA', cls: 'crit', desc: 'Alta saturação de poluentes/voláteis' };
  else if (r135 < 0.55 || ppm135 >= 400) q135 = { lvl: 'MODERADA', cls: 'warn', desc: 'Elevação perceptível de VOCs' };
  else if (r135 < 0.80 || ppm135 >= 150) q135 = { lvl: 'BOA', cls: 'mod', desc: 'Dentro da faixa operacional normal' };

  // Classificação MQ-2 (Gases Combustíveis / Fumaça)
  let q2 = { lvl: 'LIMPO', cls: '', desc: 'Ausência de GLP, metano ou fumaça' };
  if (r2 < 0.35 || ppm2 >= 1200) q2 = { lvl: 'PERIGO / GÁS', cls: 'crit', desc: 'Concentração crítica de gás inflamável/fumaça' };
  else if (r2 < 0.55 || ppm2 >= 500) q2 = { lvl: 'ATENÇÃO', cls: 'warn', desc: 'Traços elevados de hidrocarbonetos/fumaça' };
  else if (r2 < 0.80 || ppm2 >= 180) q2 = { lvl: 'NORMAL', cls: 'mod', desc: 'Leitura estável próxima à linha de base' };

  // Índice Combinado (pior cenário ponderado)
  const score = Math.min(100, Math.max(0, Math.round((Math.min(r135, 1.2) / 1.2) * 50 + (Math.min(r2, 1.2) / 1.2) * 50)));
  let comb = { lvl: `ÍNDICE ${score}/100 • ÓTIMO`, cls: '', title: 'Atmosfera Limpa e Segura', sub: 'MQ-135 e MQ-2 em equilíbrio nominal' };
  if (q135.cls === 'crit' || q2.cls === 'crit') {
    comb = { lvl: `ÍNDICE ${score}/100 • CRÍTICO`, cls: 'crit', title: 'Alerta Químico / Fumaça', sub: 'Ventilar ambiente imediatamente' };
  } else if (q135.cls === 'warn' || q2.cls === 'warn') {
    comb = { lvl: `ÍNDICE ${score}/100 • ALERTA`, cls: 'warn', title: 'Alteração Atmosférica', sub: 'Desvio detectado em um dos sensores MQ' };
  } else if (q135.cls === 'mod' || q2.cls === 'mod') {
    comb = { lvl: `ÍNDICE ${score}/100 • BOM`, cls: 'mod', title: 'Qualidade do Ar Aceitável', sub: 'Pequena variação ambiental sem risco' };
  }

  const applyCard = (cardId, badgeId, valId, subId, data) => {
    const c = document.getElementById(cardId);
    if (!c) return;
    c.className = `air-card ${data.cls}`;
    document.getElementById(badgeId).textContent = data.badge;
    document.getElementById(valId).textContent = data.val;
    document.getElementById(subId).textContent = data.sub;
  };

  applyCard('cardAirCombined', 'badgeAirCombined', 'valAirCombined', 'subAirCombined', {
    cls: comb.cls, badge: comb.lvl, val: comb.title, sub: comb.sub
  });
  applyCard('cardAirMq135', 'badgeAirMq135', 'valAirMq135', 'subAirMq135', {
    cls: q135.cls, badge: q135.lvl, val: `${r135.toFixed(2)} Rs/R0 (${ppm135.toFixed(0)} PPM)`, sub: q135.desc
  });
  applyCard('cardAirMq2', 'badgeAirMq2', 'valAirMq2', 'subAirMq2', {
    cls: q2.cls, badge: q2.lvl, val: `${r2.toFixed(2)} Rs/R0 (${ppm2.toFixed(0)} PPM)`, sub: q2.desc
  });

  const t = Number(l.temperature ?? 25);
  const h = Number(l.humidity ?? 50);
  const dp = Number(l.dew_point ?? 12);
  const hi = Number(l.heat_index ?? t);
  const spread = t - dp;
  let psy = { cls: '', badge: 'CONFORTÁVEL', val: `Sensação ${hi.toFixed(1)} °C`, sub: `Orvalho ${dp.toFixed(1)} °C • Spread ${spread.toFixed(1)} °C` };
  if (spread <= 1.5 || h >= 90) {
    psy = { cls: 'warn', badge: 'RISCO CONDENSAÇÃO', val: `Spread ${spread.toFixed(1)} °C`, sub: `Umidade elevada (${h.toFixed(0)}%) próxima ao orvalho` };
  } else if (hi >= 32) {
    psy = { cls: 'warn', badge: 'CALOR / DESCONFORTO', val: `Sensação ${hi.toFixed(1)} °C`, sub: `Temp. real ${t.toFixed(1)} °C com umidade ${h.toFixed(0)}%` };
  } else if (h < 35) {
    psy = { cls: 'mod', badge: 'AR SECO', val: `Umidade ${h.toFixed(1)}%`, sub: `Orvalho ${dp.toFixed(1)} °C • Spread ${spread.toFixed(1)} °C` };
  }
  applyCard('cardPsychro', 'badgePsychro', 'valPsychro', 'subPsychro', psy);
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
    `*ATALAIA 3 — BOLETIM AMBIENTAL v6.3*\n` +
    `• Status: ${l.online ? 'ONLINE' : 'OFFLINE'} (há ${l.age_sec}s)\n` +
    `• Temp: ${Number(l.temperature).toFixed(1)} °C | Umid: ${Number(l.humidity).toFixed(1)} % | Orvalho: ${Number(l.dew_point).toFixed(1)} °C\n` +
    `• MQ-135 (D34): Rs/R0=${Number(l.mq_ratio).toFixed(2)} (${Number(l.mq_ppm_est).toFixed(0)} PPM)\n` +
    `• MQ-2 (D35): Rs/R0=${Number(l.mq2_ratio ?? 1).toFixed(2)} (${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM)\n` +
    `• SW-520D: ${l.tilt_active ? 'ALERTA' : 'ESTÁVEL'} | SG90: ${l.servo_angle ?? 90}° | Risco: ${l.risk_name}`;
  navigator.clipboard.writeText(txt).then(() => toast('Boletim copiado para WhatsApp!'));
}

function renderHwMatrix(l) {
  const items = [
    { name: 'DHT22 Clima', pin: 'D4', val: `${Number(l.temperature).toFixed(2)}°C / ${Number(l.humidity).toFixed(1)}%`, sub: `Orvalho ${Number(l.dew_point).toFixed(1)}°C | dT/dt ${Number(l.temp_rate_min).toFixed(2)}°C/m`, tip: 'Sensor digital 1-Wire de temperatura e umidade relativa', warn: false },
    { name: 'MQ-135 Ar/VOC', pin: 'D34 (ADC1)', val: `Rs/R0 ${Number(l.mq_ratio).toFixed(3)} • ${Number(l.mq_ppm_est).toFixed(0)} PPM`, sub: `ADC: ${l.mq_raw} | Pino: ${Number(l.mq_voltage).toFixed(3)}V | Rs: ${Number(l.mq_rs_kohm).toFixed(1)}kΩ`, tip: 'Sensor analógico de qualidade do ar no ADC1_CH6 com divisor resistivo', warn: Number(l.mq_ratio) < 0.45 },
    { name: 'MQ-2 Gás/Fumaça', pin: 'D35 (ADC1)', val: `Rs/R0 ${Number(l.mq2_ratio ?? 1).toFixed(3)} • ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM`, sub: `ADC: ${l.mq2_raw ?? 0} | Pino: ${Number(l.mq2_voltage ?? 0).toFixed(3)}V | Rs: ${Number(l.mq2_rs_kohm ?? 0).toFixed(1)}kΩ`, tip: 'Sensor analógico de gases inflamáveis e fumaça no ADC1_CH7', warn: Number(l.mq2_ratio ?? 1) < 0.45 },
    { name: 'SW-520D Inclinação', pin: 'D23', val: l.tilt_active ? 'ALERTA (3.5s)' : (l.tilt_logic ? 'LOW (1)' : 'HIGH (0)'), sub: `Eventos: ${l.tilt_events} | Som SW: ${l.tilt_sound ? 'ON' : 'OFF'}`, tip: 'Chave de inclinação com filtro majoritário de 7 amostras e silenciamento sonoro independente', warn: Boolean(l.tilt_active) },
    { name: 'Servo Motor SG90', pin: 'D13 (LEDC3)', val: `Ângulo: ${l.servo_angle ?? 90}°`, sub: 'PWM 50Hz (550-2400µs)', tip: 'Atuador angular PWM de 0° a 180° controlado remotamente', warn: false },
    { name: 'Buzzer Ativo 5V', pin: 'D14', val: l.buzzer_muted ? 'MUDO' : 'ATIVO', sub: `Bip Coleta: ${l.collection_beep ? 'ON' : 'OFF'} | Som SW: ${l.tilt_sound ? 'ON' : 'OFF'}`, tip: 'Emissor sonoro com canais lógicos separados para coleta suave e alarmes', warn: Boolean(l.buzzer_muted) },
    { name: 'LEDs PWM Status', pin: 'D25/D26/D27', val: 'Verde • Azul • Vermelho', sub: `Classificador: ${l.classifier}`, tip: 'Sinalização visual contínua de operação (Verde), rede (Azul) e risco (Vermelho)', warn: Number(l.risk_level) >= 2 }
  ];
  document.getElementById('hwMatrix').innerHTML = items.map((c) => `
    <div class="hw-card ${c.warn ? 'warn' : ''}" data-tip="${c.tip}">
      <div class="hw-top"><span>${c.name}</span><span>${c.pin}</span></div>
      <div class="hw-val"><strong>${c.val}</strong></div>
      <div class="hw-sub">${c.sub}</div>
    </div>
  `).join('');
}

function renderAdvancedAnalytics(a) {
  if (!a) return;
  const rows = [
    ['Temperatura (°C)', a.temp, 2, 'Temperatura ambiente registrada pelo DHT22 (D4)'],
    ['Umidade Relativa (%)', a.hum, 1, 'Umidade relativa do ar (%) medida pelo DHT22 (D4)'],
    ['Ponto de Orvalho (°C)', a.dew, 2, 'Temperatura na qual o vapor d’água condensa (equação de Magnus-Tetens)'],
    ['Sensação Térmica (°C)', a.heat, 2, 'Índice de calor aparente combinando temperatura e umidade relativa'],
    ['MQ-135 Razão Rs/R0', a.mq_ratio, 3, 'Razão entre resistência atual Rs e resistência base R0 em ar limpo (D34)'],
    ['MQ-135 Est. (PPM)', a.mq_ppm, 1, 'Concentração equivalente estimada de compostos voláteis (D34)'],
    ['MQ-2 Razão Rs/R0', a.mq2_ratio, 3, 'Razão Rs/R0 do sensor de gases combustíveis e fumaça (D35)'],
    ['MQ-2 GLP/Fumaça (PPM)', a.mq2_ppm, 1, 'Concentração equivalente estimada de GLP/propano/fumaça (D35)']
  ];

  document.getElementById('advStatsBody').innerHTML = rows.map(([label, st, dec, tip]) => {
    if (!st) return `<tr><td data-tip="${tip}">${label}</td><td colspan="9">Aguardando amostras (n &ge; 2)</td></tr>`;
    return `
      <tr>
        <td data-tip="${tip}">${label}</td>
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
      <span class="badge-mini" data-tip="Correlação linear de Pearson entre Temperatura e Umidade">r(T×U): ${c.tu_pearson.toFixed(2)}</span>
      <span class="badge-mini" data-tip="Correlação monotônica por postos de Spearman entre Temperatura e Umidade">ρ(T×U): ${c.tu_spearman.toFixed(2)}</span>
      <span class="badge-mini" data-tip="Correlação linear entre MQ-135 e MQ-2">r(MQ135×MQ2): ${c.mq_pearson.toFixed(2)}</span>
      <span class="badge-mini" data-tip="Correlação entre Temperatura e MQ-135 Rs/R0">r(T×MQ135): ${(c.t_mq135 ?? 0).toFixed(2)}</span>
      <span class="badge-mini" data-tip="Correlação entre Umidade e MQ-2 Rs/R0">r(U×MQ2): ${(c.h_mq2 ?? 0).toFixed(2)}</span>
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
        `${l.station_id} • Sessão #${l.session_id} • Amostra #${l.sample_seq} • ${l.location_place || 'São Luís'}`;

      const rate = Number(l.temp_rate_min);
      document.getElementById('bTempTrend').textContent = rate > 0.05 ? 'SUBINDO' : (rate < -0.05 ? 'CAINDO' : 'ESTÁVEL');
      document.getElementById('kTemp').textContent = `${Number(l.temperature).toFixed(1)} °C`;
      document.getElementById('kTempSub').textContent = `dT/dt: ${rate.toFixed(2)} °C/m`;

      const spread = Number(l.temperature) - Number(l.dew_point);
      document.getElementById('bComfort').textContent = spread <= 1.5 ? 'ORVALHO' : 'NOMINAL';
      document.getElementById('kHum').textContent = `${Number(l.humidity).toFixed(1)} %`;
      document.getElementById('kDew').textContent = `Spread: ${spread.toFixed(1)} °C`;

      document.getElementById('bMq135').textContent = `ADC ${l.mq_raw}`;
      document.getElementById('kMq').textContent = `${Number(l.mq_ratio).toFixed(2)} Rs/R0`;
      document.getElementById('kMqSub').textContent = `Est.: ${Number(l.mq_ppm_est).toFixed(0)} PPM`;

      document.getElementById('bMq2').textContent = `ADC ${l.mq2_raw ?? 0}`;
      document.getElementById('kMq2').textContent = `${Number(l.mq2_ratio ?? 1).toFixed(2)} Rs/R0`;
      document.getElementById('kMq2Sub').textContent = `GLP: ${Number(l.mq2_ppm_est ?? 0).toFixed(0)} PPM`;

      document.getElementById('bTiltState').textContent = l.tilt_logic ? 'LOW(1)' : 'HIGH(0)';
      document.getElementById('kTilt').textContent = l.tilt_active ? 'ALERTA!' : 'ESTÁVEL';
      document.getElementById('kCls').textContent = `${l.tilt_events} evts • Som ${l.tilt_sound ? 'ON' : 'OFF'}`;

      document.getElementById('bServoMode').textContent = l.servo_auto ? 'AUTO' : 'MANUAL';
      document.getElementById('kServo').textContent = `${l.servo_angle ?? 90}°`;
      document.getElementById('kServoSub').textContent = 'PWM 50Hz • D13';

      document.getElementById('bAudioMode').textContent = l.buzzer_muted ? 'MUDO' : 'ATIVO';
      document.getElementById('kAudio').textContent = l.tilt_sound ? 'SW SOM ON' : 'SW SOM OFF';
      document.getElementById('kAudioSub').textContent = `Coleta: ${l.collection_beep ? '110ms' : 'OFF'} | Noite: ${l.night_mute ? 'MUDO' : '24h'}`;

      document.getElementById('bRssi').textContent = `${l.wifi_rssi} dBm`;
      document.getElementById('kHeap').textContent = `${Math.round(l.free_heap / 1024)} KB`;
      document.getElementById('kStore').textContent = `CPU: ${Number(l.cpu_temp).toFixed(1)}°C | ${l.storage_used}/${l.storage_cap}`;

      classifyAirQuality(l);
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
  setupTooltips();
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
    sl.addEventListener('change', () => {
      sendCmd('servo', { angle: Number(sl.value) });
    });
  }
  poll();
  setInterval(poll, 3000);
});
