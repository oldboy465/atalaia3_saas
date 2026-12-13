let authToken = sessionStorage.getItem("atalaia_v5_token") || "";
let latestTelemetry = null;
let dashChart = null;
let tsChart = null;

function notify(msg) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window._t);
  window._t = setTimeout(() => el.classList.remove("show"), 3000);
}

function setAuthBadge() {
  const b = document.getElementById("badgeAuth");
  if (!b) return;
  if (authToken) {
    b.textContent = "ADMIN AUTENTICADO";
    b.style.borderColor = "#10b981";
    b.style.color = "#10b981";
  } else {
    b.textContent = "VISITANTE";
    b.style.borderColor = "#334155";
    b.style.color = "#94a3b8";
  }
}

async function apiPost(url, params = {}, needsAuth = false) {
  const headers = { "Content-Type": "application/x-www-form-urlencoded" };
  if (needsAuth && authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }
  const body = new URLSearchParams(params);
  const res = await fetch(url, { method: "POST", headers, body });
  const json = await res.json();
  if (json.message) notify(json.message);
  if (!json.ok && json.error) notify(`Erro: ${json.error}`);
  return json;
}

async function apiGet(url, needsAuth = false) {
  const headers = {};
  if (needsAuth && authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }
  const res = await fetch(url, { headers, cache: "no-store" });
  return await res.json();
}

function downloadFile(url) {
  window.location.href = url;
}

function setupNavigation() {
  const titles = {
    dashboard: "1. Dashboard",
    climate: "2. Clima",
    air: "3. Qualidade do Ar",
    stats: "4. Estatísticas",
    timeseries: "5. Séries Temporais",
    events: "6. Eventos",
    alarms: "7. Alarmes",
    leds: "8. Controle de LEDs",
    audio: "9. Controle de Áudio",
    health: "10. Saúde do ESP32",
    network: "11. Conectividade",
    location: "12. Localização",
    database: "13. Banco de Dados",
    exports: "14. Exportações",
    settings: "15. Configurações",
    security: "16. Segurança"
  };

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const page = btn.dataset.page;
      document.querySelectorAll(".page").forEach((p) => p.classList.remove("active"));
      document.getElementById(`page-${page}`).classList.add("active");
      document.getElementById("pageTitle").textContent = titles[page] || page;
      document.getElementById("sidebar").classList.remove("open");

      if (page === "stats") loadStats();
      if (page === "timeseries") loadTimeSeries();
      if (page === "events") renderEventsTable();
    });
  });

  document.getElementById("btnToggleMenu").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
  });

  document.getElementById("btnQuickLogin").addEventListener("click", () => {
    document.querySelector('.nav-btn[data-page="security"]').click();
  });
}

function initCharts() {
  if (typeof Chart === "undefined") return;
  const dEl = document.getElementById("dashChart");
  const tEl = document.getElementById("tsChart");
  if (dEl) {
    dashChart = new Chart(dEl.getContext("2d"), {
      type: "line",
      data: { labels: [], datasets: [{ label: "Série", data: [], borderColor: "#38bdf8", tension: 0.25, pointRadius: 1.5 }] },
      options: { responsive: true, maintainAspectRatio: false, animation: false }
    });
  }
  if (tEl) {
    tsChart = new Chart(tEl.getContext("2d"), {
      type: "line",
      data: {
        labels: [],
        datasets: [
          { label: "Temp (°C)", data: [], borderColor: "#f97316", tension: 0.2, pointRadius: 1 },
          { label: "Umidade (%)", data: [], borderColor: "#38bdf8", tension: 0.2, pointRadius: 1 },
          { label: "MQ-135 Rs/R0", data: [], borderColor: "#10b981", tension: 0.2, pointRadius: 1 }
        ]
      },
      options: { responsive: true, maintainAspectRatio: false, animation: false }
    });
  }
}

function kvHtml(pairs) {
  return pairs.map(([k, v]) => `<div class="kv-item"><span>${k}</span><strong>${v}</strong></div>`).join("");
}

function renderTelemetry(d) {
  latestTelemetry = d;
  document.getElementById("stationMeta").textContent =
    `${d.station_id} • Sessão #${d.session_id} • ${d.datetime}`;

  document.getElementById("badgeRisk").textContent = `RISCO: ${d.risk_name}`;
  document.getElementById("kpiTemp").textContent = `${Number(d.temperature).toFixed(1)} °C`;
  document.getElementById("kpiTempSub").textContent = `${d.dht_model} D4 • Taxa ${Number(d.temp_rate_min).toFixed(2)} °C/m`;
  document.getElementById("kpiHum").textContent = `${Number(d.humidity).toFixed(1)} %`;
  document.getElementById("kpiMq").textContent = `${Number(d.mq_ratio).toFixed(2)} Rs/R0`;
  document.getElementById("kpiMqSub").textContent = `Est. exp.: ${Number(d.mq_ppm_est).toFixed(0)} (ADC ${d.mq_raw})`;
  if(document.getElementById("kpiMq2")) document.getElementById("kpiMq2").textContent = `${Number(d.mq2_ratio ?? 1).toFixed(2)} Rs/R0`;
  if(document.getElementById("kpiMq2Sub")) document.getElementById("kpiMq2Sub").textContent = `GLP/Fumaça: ${Number(d.mq2_ppm_est ?? 0).toFixed(0)} (ADC ${d.mq2_raw ?? 0})`;
  if(document.getElementById("kpiServo")) document.getElementById("kpiServo").textContent = `${d.servo_angle ?? 90}°`;
  document.getElementById("kpiDew").textContent = `${Number(d.dew_point).toFixed(1)} °C`;
  document.getElementById("kpiDewSub").textContent = `Delta: ${Number(d.dew_spread).toFixed(1)} °C`;
  document.getElementById("kpiHeat").textContent = `${Number(d.heat_index).toFixed(1)} °C`;
  document.getElementById("kpiHeatSub").textContent = d.comfort_status;
  document.getElementById("kpiTilt").textContent = d.tilt_active ? "ALARME 5s!" : (d.tilt_logic ? "ESTADO_1" : "ESTADO_0");
  document.getElementById("kpiRisk").textContent = d.risk_name;
  document.getElementById("kpiCls").textContent = d.classifier;
  document.getElementById("kpiUp").textContent = `${d.uptime_sec} s`;
  document.getElementById("kpiSeq").textContent = `Amostra #${d.sample_seq}`;
  document.getElementById("kpiHeap").textContent = `${Math.round(d.free_heap / 1024)} KB`;
  document.getElementById("kpiCpu").textContent = `CPU: ${Number(d.cpu_temp).toFixed(1)} °C`;
  document.getElementById("kpiWifi").textContent = d.sta_connected ? "ONLINE" : "AP LOCAL";
  document.getElementById("kpiWifiSub").textContent = d.local_ip;
  document.getElementById("kpiStore").textContent = `${d.storage_used} / ${d.storage_cap}`;

  document.getElementById("climateBox").innerHTML = `<h2>Indicadores Climáticos e Psicrométricos</h2><div class="kv-grid">` + kvHtml([
    ["Temperatura Ambiente", `${Number(d.temperature).toFixed(2)} °C`],
    ["Umidade Relativa", `${Number(d.humidity).toFixed(2)} %`],
    ["Sensação Térmica", `${Number(d.heat_index).toFixed(2)} °C`],
    ["Ponto de Orvalho", `${Number(d.dew_point).toFixed(2)} °C`],
    ["Diferença T - Orvalho", `${Number(d.dew_spread).toFixed(2)} °C`],
    ["Taxa Térmica", `${Number(d.temp_rate_min).toFixed(3)} °C/min`],
    ["Conforto Térmico", d.comfort_status],
    ["Condensação Potencial", d.condensation_risk ? "SIM" : "NÃO"]
  ]) + `</div>`;

  document.getElementById("airBox").innerHTML = `<h2>Telemetria MQ-135 (Estimativa Experimental)</h2><div class="kv-grid">` + kvHtml([
    ["ADC Bruto (D34)", d.mq_raw],
    ["Tensão no Pino D34", `${Number(d.mq_voltage).toFixed(3)} V`],
    ["Resistência Rs", `${Number(d.mq_rs_kohm).toFixed(2)} kΩ`],
    ["Razão Rs/R0", Number(d.mq_ratio).toFixed(3)],
    ["Linha de Base", Number(d.mq_baseline).toFixed(3)],
    ["Desvio Linha de Base", `${Number(d.mq_dev_pct).toFixed(1)} %`],
    ["Estimativa Experimental", `${Number(d.mq_ppm_est).toFixed(1)} (não certificada)`],
    ["Status Calibração", d.mq_cal_status]
  ]) + `</div>`;

  document.getElementById("healthBox").innerHTML = `<h2>Diagnóstico Interno do ESP32</h2><div class="kv-grid">` + kvHtml([
    ["Frequência CPU", `${d.cpu_mhz} MHz`],
    ["Temperatura Interna CPU", `${Number(d.cpu_temp).toFixed(1)} °C (não ambiente)`],
    ["Heap Livre / Mínimo", `${d.free_heap} B / ${d.min_free_heap} B`],
    ["Maior Bloco / Frag.", `${d.max_alloc_heap} B / ${d.heap_frag_pct}%`],
    ["LittleFS Usado / Total", `${d.fs_used_bytes} / ${d.fs_total_bytes} B`],
    ["Último Reset", d.reset_reason],
    ["Contagem de Boots", d.boot_count],
    ["Modo Privacidade", d.privacy_mode]
  ]) + `</div>`;

  document.getElementById("netStatusBox").innerHTML = `<h2>Estado de Rede (STA + SoftAP 'atalaia3')</h2><div class="kv-grid">` + kvHtml([
    ["STA Conectado", d.sta_connected ? "SIM" : "NÃO"],
    ["SSID", d.wifi_ssid],
    ["RSSI", d.wifi_rssi],
    ["IP Local STA", d.local_ip],
    ["IP SoftAP", d.ap_ip],
    ["MAC", d.mac_addr],
    ["Clientes AP", d.ap_clients]
  ]) + `</div>`;

  document.getElementById("locationBox").innerHTML = `<h2>Localização Aproximada</h2><div class="kv-grid">` + kvHtml([
    ["Local Estimado", d.location_place],
    ["Cidade", d.location_city],
    ["Coordenadas", d.location_coords],
    ["Método / Precisão", `${d.location_method} (${d.location_accuracy})`],
    ["Atualização", d.location_updated],
    ["Estado do Dado", d.location_stale ? "DESATUALIZADO / CACHE" : "ATUALIZADO"]
  ]) + `</div>`;

  document.getElementById("alarmStatusBox").innerHTML = kvHtml([
    ["Estado SW-520D (D2)", d.tilt_logic ? "ESTADO_1" : "ESTADO_0"],
    ["Janela 5s Ativa", d.tilt_active ? "SIM" : "NÃO"],
    ["Alarme Armado", d.tilt_armed ? "SIM" : "NÃO"],
    ["Padrão Ativo", d.tilt_pattern === 1 ? "CONTAGEM REGRESSIVA" : "AMBULÂNCIA"],
    ["Alterações Registradas", d.tilt_events],
    ["Alterações Repetidas", d.tilt_repeated],
    ["Tempo Acumulado", `${d.tilt_accum_sec} s`],
    ["Buzzer Silenciado", d.buzzer_muted ? "SIM" : "NÃO"]
  ]);

  const pct = d.storage_cap > 0 ? ((d.storage_used / d.storage_cap) * 100).toFixed(1) : "0.0";
  document.getElementById("dbStatsBox").innerHTML = kvHtml([
    ["Registros Armazenados", `${d.storage_used} / ${d.storage_cap} (${pct}%)`],
    ["Amostras Válidas", d.storage_valid],
    ["Amostras Inválidas", d.storage_invalid],
    ["Exportações", d.storage_exports],
    ["Limpezas Manuais", d.storage_clears],
    ["Histórico Máximo", "12 horas @ 10s (FIFO circular)"]
  ]);
}

function renderEventsTable() {
  if (!latestTelemetry || !Array.isArray(latestTelemetry.events)) return;
  const tb = document.getElementById("eventsTableBody");
  tb.innerHTML = latestTelemetry.events.map((e) =>
    `<tr><td>#${e.id}</td><td>${e.up}s</td><td>${e.cat}</td><td>${e.sev}</td><td>${e.src}</td><td>${e.desc}</td></tr>`
  ).join("");
}

async function refreshSeriesAndDashChart() {
  const s = await apiGet("/api/series?limit=60");
  if (!Array.isArray(s.series) || !dashChart) return;
  const vKey = document.getElementById("dashVarSelect").value;
  dashChart.data.labels = s.series.map((x) => `${x.up}s`);
  dashChart.data.datasets[0].label = vKey.toUpperCase();
  dashChart.data.datasets[0].data = s.series.map((x) => x[vKey]);
  dashChart.update();
}

async function loadStats() {
  const v = document.getElementById("statsVar").value;
  const w = document.getElementById("statsWindow").value;
  const st = await apiGet(`/api/analytics?var=${v}&window=${w}`);
  if (!st.stats_avail) {
    document.getElementById("statsContent").innerHTML = `<div class="kv-item"><span>Aviso</span><strong>Observações insuficientes na janela selecionada.</strong></div>`;
    return;
  }
  document.getElementById("statsContent").innerHTML = kvHtml([
    ["Média", Number(st.mean).toFixed(3)],
    ["Mediana (P50)", Number(st.median).toFixed(3)],
    ["Mínimo / Máximo", `${Number(st.min).toFixed(2)} / ${Number(st.max).toFixed(2)}`],
    ["Amplitude", Number(st.range).toFixed(2)],
    ["Desvio-Padrão Amostral", Number(st.std_samp).toFixed(3)],
    ["Desvio-Padrão Populacional", Number(st.std_pop).toFixed(3)],
    ["Variância Amostral / Pop.", `${Number(st.var_samp).toFixed(3)} / ${Number(st.var_pop).toFixed(3)}`],
    ["Coeficiente de Variação", `${Number(st.cv_pct).toFixed(1)} %`],
    ["Q1 / Q3 / IIQ", `${Number(st.q1).toFixed(2)} / ${Number(st.q3).toFixed(2)} / ${Number(st.iqr).toFixed(2)}`],
    ["Percentis P5 / P25 / P75 / P95", `${Number(st.p5).toFixed(1)} / ${Number(st.p25).toFixed(1)} / ${Number(st.p75).toFixed(1)} / ${Number(st.p95).toFixed(1)}`],
    ["Assimetria / Curtose", `${Number(st.skewness).toFixed(2)} / ${Number(st.kurtosis).toFixed(2)}`],
    ["Erro-Padrão / IC 95%", `${Number(st.se_mean).toFixed(3)} | [${Number(st.ci95_low).toFixed(2)}; ${Number(st.ci95_high).toFixed(2)}]`],
    ["Tendência / Inclinação", `${st.trend} (${Number(st.slope_min).toFixed(3)} /min)`],
    ["Picos / Quedas / Abruptas / Anom.", `${st.peaks} / ${st.valleys} / ${st.abrupt} / ${st.anomalies}`],
    ["Correlação T x U (Pearson / Spearman)", `${Number(st.corr_tu_r).toFixed(2)} / ${Number(st.corr_tu_rho).toFixed(2)}`]
  ]);
}

async function loadTimeSeries() {
  const lim = document.getElementById("tsLimit").value;
  const s = await apiGet(`/api/series?limit=${lim}`);
  if (!Array.isArray(s.series) || !tsChart) return;
  tsChart.data.labels = s.series.map((x) => `${x.up}s`);
  tsChart.data.datasets[0].data = s.series.map((x) => x.t);
  tsChart.data.datasets[1].data = s.series.map((x) => x.h);
  tsChart.data.datasets[2].data = s.series.map((x) => x.mq_r);
  tsChart.update();
}

async function postAlarm(action, extra = {}) {
  await apiPost("/api/alarm", { action, ...extra }, true);
  refreshAll();
}

async function applyLed(led) {
  const modeEl = document.getElementById(led === "green" ? "ledGMode" : (led === "blue" ? "ledBMode" : "ledRMode"));
  const pwmEl  = document.getElementById(led === "green" ? "ledGPwm"  : (led === "blue" ? "ledBPwm"  : "ledRPwm"));
  await apiPost("/api/led", { led, mode: modeEl.value, pwm: pwmEl.value }, true);
}

async function clearDatabaseWithConfirm() {
  if (!confirm("Confirma a limpeza completa do banco de dados de amostras?")) return;
  await apiPost("/api/storage/clear", { confirm: "YES" }, true);
  refreshAll();
}

async function exportXlsxWorkbook(andClear) {
  if (typeof XLSX === "undefined") {
    notify("Biblioteca SheetJS (XLSX) não carregada; exportando CSV.");
    downloadFile("/api/export/csv?limit=300");
    return;
  }
  const s = await apiGet("/api/series?limit=90");
  const wb = XLSX.utils.book_new();
  const wsRaw = XLSX.utils.json_to_sheet(s.series || []);
  XLSX.utils.book_append_sheet(wb, wsRaw, "Dados_Brutos");

  const wsMeta = XLSX.utils.json_to_sheet([latestTelemetry || {}]);
  XLSX.utils.book_append_sheet(wb, wsMeta, "Metadados");

  const wsEvents = XLSX.utils.json_to_sheet((latestTelemetry && latestTelemetry.events) || []);
  XLSX.utils.book_append_sheet(wb, wsEvents, "Eventos");

  XLSX.writeFile(wb, "atalaia3_relatorio_v5.xlsx");
  notify("Planilha XLSX gerada com sucesso.");

  if (andClear) {
    await clearDatabaseWithConfirm();
  }
}

async function refreshAll() {
  try {
    const d = await apiGet("/api/telemetry");
    renderTelemetry(d);
    if (document.getElementById("page-dashboard").classList.contains("active")) {
      await refreshSeriesAndDashChart();
    }
  } catch (_) {}
}

document.addEventListener("DOMContentLoaded", () => {
  setupNavigation();
  initCharts();
  setAuthBadge();

  document.getElementById("btnLogin").addEventListener("click", async () => {
    const pass = document.getElementById("authPassInput").value;
    const r = await apiPost("/api/auth/login", { password: pass });
    if (r.ok && r.token) {
      authToken = r.token;
      sessionStorage.setItem("atalaia_v5_token", authToken);
      setAuthBadge();
    }
  });

  document.getElementById("btnLogout").addEventListener("click", async () => {
    await apiPost("/api/auth/logout", {}, true);
    authToken = "";
    sessionStorage.removeItem("atalaia_v5_token");
    setAuthBadge();
  });

  document.getElementById("btnChangePass").addEventListener("click", async () => {
    await apiPost("/api/config", {
      cur_pass: document.getElementById("curPassInput").value,
      new_pass: document.getElementById("newPassInput").value
    }, true);
  });

  document.getElementById("btnSaveCfg").addEventListener("click", async () => {
    await apiPost("/api/config", {
      station_id: document.getElementById("cfgStationId").value,
      gas_thresh: document.getElementById("cfgGasThresh").value,
      temp_crit: document.getElementById("cfgTempCrit").value,
      debounce_ms: document.getElementById("cfgDebounce").value,
      stabilize_ms: document.getElementById("cfgStabilize").value,
      privacy_mode: document.getElementById("cfgPrivacy").value,
      remote_ep: document.getElementById("cfgRemoteEp").value
    }, true);
    refreshAll();
  });

  document.getElementById("btnScanWifi").addEventListener("click", async () => {
    const res = await apiGet("/api/wifi/scan", true);
    const box = document.getElementById("scanList");
    if (!res.ok || !Array.isArray(res.networks)) return;
    box.innerHTML = res.networks.map((n) =>
      `<div class="scan-chip" onclick="document.getElementById('wifiSsidInput').value='${n.ssid.replace(/'/g, "\\'")}'">${n.ssid} (${n.rssi} dBm, ${n.auth})</div>`
    ).join("");
  });

  document.getElementById("btnConnectWifi").addEventListener("click", async () => {
    await apiPost("/api/wifi/connect", {
      ssid: document.getElementById("wifiSsidInput").value,
      password: document.getElementById("wifiPassInput").value
    }, true);
  });

  document.getElementById("btnForgetWifi").addEventListener("click", async () => {
    await apiPost("/api/wifi/forget", { ssid: document.getElementById("wifiSsidInput").value }, true);
  });

  document.getElementById("btnExpJson").addEventListener("click", () => {
    const lim = document.getElementById("expLimit").value || 200;
    downloadFile(`/api/export/json?limit=${lim}`);
  });

  document.getElementById("btnExpCsv").addEventListener("click", () => {
    const lim = document.getElementById("expLimit").value || 500;
    const sep = document.getElementById("expSep").value;
    downloadFile(`/api/export/csv?limit=${lim}${sep ? `&sep=${sep}` : ""}`);
  });

  document.getElementById("btnExpXlsx").addEventListener("click", () => exportXlsxWorkbook(false));
  document.getElementById("btnExportDashJson").addEventListener("click", () => downloadFile("/api/export/json?limit=200"));
  document.getElementById("btnExportDashCsv").addEventListener("click", () => downloadFile("/api/export/csv?limit=300"));
  document.getElementById("btnRefreshStats").addEventListener("click", loadStats);
  document.getElementById("btnRefreshEvents").addEventListener("click", renderEventsTable);
  document.getElementById("btnResetZoom").addEventListener("click", loadTimeSeries);
  document.getElementById("dashVarSelect").addEventListener("change", refreshSeriesAndDashChart);
  document.getElementById("tsLimit").addEventListener("change", loadTimeSeries);

  refreshAll();
  setInterval(refreshAll, 5000);
});
