import os

PUB = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\saas_vercel\public"

INDEX_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ATALAIA 3 — CLOUD SAAS TELEMETRY</title>
  <link rel="stylesheet" href="/style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div>
        <h1>ATALAIA 3 <span class="tag">CLOUD SAAS v6</span></h1>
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
      <div class="kpi"><span class="lbl">Temperatura (DHT22)</span><strong id="kTemp">--.- °C</strong><small id="kTempSub">Taxa: -- °C/m</small></div>
      <div class="kpi"><span class="lbl">Umidade Relativa</span><strong id="kHum">--.- %</strong><small id="kDew">Orvalho: --.- °C</small></div>
      <div class="kpi"><span class="lbl">MQ-135 (Rs/R0)</span><strong id="kMq">-.--</strong><small id="kMqSub">Est. exp.: -- PPM</small></div>
      <div class="kpi"><span class="lbl">SW-520D (D23)</span><strong id="kTilt">--</strong><small id="kCls">--</small></div>
      <div class="kpi"><span class="lbl">Saúde ESP32</span><strong id="kHeap">--- KB</strong><small id="kCpu">CPU: -- °C | RSSI: --</small></div>
      <div class="kpi"><span class="lbl">Ring Buffer Flash</span><strong id="kStore">0 / 4320</strong><small id="kSync">IP: --</small></div>
    </section>

    <div class="grid-main">
      <div class="card">
        <div class="card-head">
          <h2>Série Temporal em Tempo Real</h2>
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
        <h2>Central de Comando Remoto (Piggyback &le;10s)</h2>
        <div class="cmd-grid">
          <button class="btn ok" onclick="sendCmd('arm_tilt')">Armar SW-520D</button>
          <button class="btn warn" onclick="sendCmd('disarm_tilt')">Desarmar SW-520D</button>
          <button class="btn err" onclick="sendCmd('mute')">Silenciar Buzzer (5m)</button>
          <button class="btn ok" onclick="sendCmd('unmute')">Reativar Buzzer</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:0})">Sirene Ambulância</button>
          <button class="btn" onclick="sendCmd('tilt_pattern',{pattern:1})">Sirene Regressiva</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'short'})">Teste Bip Curto</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'ambulance'})">Teste Ambulância</button>
          <button class="btn" onclick="sendCmd('led',{led:'green',mode:0,pwm:180})">LED Verde Auto</button>
          <button class="btn" onclick="sendCmd('led',{led:'blue',mode:1,pwm:220})">LED Azul ON</button>
          <button class="btn" onclick="sendCmd('led',{led:'red',mode:0,pwm:255})">LED Vermelho Auto</button>
          <button class="btn warn" onclick="sendCmd('calibrate_mq')">Calibrar MQ-135 (Ar Limpo)</button>
          <button class="btn err" onclick="if(confirm('Limpar Flash do ESP32?')) sendCmd('clear_storage')">Limpar Flash ESP32</button>
          <button class="btn err" onclick="if(confirm('Reiniciar ESP32?')) sendCmd('reboot')">Reiniciar ESP32</button>
        </div>
        <div id="pendingBox" class="pending-box">Nenhum comando pendente na fila.</div>
      </div>
    </div>

    <div class="grid-main">
      <div class="card">
        <h2>Estatística Descritiva da Janela</h2>
        <div id="statsGrid" class="stats-grid"></div>
      </div>

      <div class="card">
        <h2>Auditoria de Eventos Recentes</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>ESP ID</th><th>Uptime</th><th>Cat</th><th>Sev</th><th>Descrição</th></tr></thead>
            <tbody id="eventsBody"></tbody>
          </table>
        </div>
      </div>
    </div>
  </div>

  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
'''

STYLE_CSS = r'''
:root {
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
.shell { max-width: 1400px; margin: 0 auto; padding: 16px; }
.topbar {
  background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
  padding: 14px 18px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px;
}
h1 { font-size: 1.15rem; color: var(--acc); letter-spacing: 1px; }
.tag { background: rgba(0, 240, 255, 0.12); border: 1px solid var(--acc); font-size: 0.7rem; padding: 2px 7px; border-radius: 4px; }
small { color: var(--muted); font-size: 0.78rem; }
.top-actions { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.pill { background: var(--panel2); border: 1px solid var(--border); padding: 5px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }
input, select { background: var(--bg); color: var(--txt); border: 1px solid var(--border); border-radius: 6px; padding: 7px 10px; font-size: 0.82rem; }
.btn { background: var(--panel2); color: var(--txt); border: 1px solid var(--border); border-radius: 6px; padding: 7px 12px; font-size: 0.8rem; font-weight: 600; cursor: pointer; }
.btn:hover { border-color: var(--acc); }
.btn.pri { background: #0369a1; border-color: var(--acc); }
.btn.ok { background: #065f46; border-color: var(--ok); }
.btn.warn { background: #78350f; border-color: var(--warn); }
.btn.err { background: #7f1d1d; border-color: var(--err); }

.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr)); gap: 10px; margin-bottom: 14px; }
.kpi { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 13px; }
.kpi .lbl { display: block; font-size: 0.72rem; color: var(--muted); text-transform: uppercase; }
.kpi strong { display: block; font-size: 1.35rem; margin: 4px 0; color: #f8fafc; }

.grid-main { display: grid; grid-template-columns: 1.3fr 1fr; gap: 14px; margin-bottom: 14px; }
@media (max-width: 960px) { .grid-main { grid-template-columns: 1fr; } }

.card { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 15px; }
.card h2 { font-size: 0.95rem; color: var(--acc); margin-bottom: 12px; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.row { display: flex; gap: 8px; flex-wrap: wrap; }
.chart-box { position: relative; height: 290px; width: 100%; }

.cmd-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
.pending-box { margin-top: 12px; padding: 8px 10px; background: var(--bg); border: 1px dashed var(--border); border-radius: 6px; font-size: 0.78rem; color: var(--muted); }

.stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
.stat-item { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 10px; }
.stat-item span { display: block; font-size: 0.7rem; color: var(--muted); }
.stat-item strong { font-size: 0.9rem; }

.table-wrap { max-height: 270px; overflow-y: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.78rem; }
th, td { padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; }
th { color: var(--muted); position: sticky; top: 0; background: var(--panel); }

#toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.82rem; display: none; z-index: 99; }
'''

os.makedirs(PUB, exist_ok=True)
with open(os.path.join(PUB, "index.html"), "w", encoding="utf-8") as f:
    f.write(INDEX_HTML.lstrip("\n"))
with open(os.path.join(PUB, "style.css"), "w", encoding="utf-8") as f:
    f.write(STYLE_CSS.lstrip("\n"))

print("[OK] saas_vercel/public/index.html e style.css gravados com sucesso.")