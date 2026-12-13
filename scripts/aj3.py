import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW = os.path.join(ROOT, "firmware", "atalaia3_saas")
SAAS = os.path.join(ROOT, "saas_vercel")

# =============================================================================
# FRONTEND SAAS VERCEL v6.3 (MOBILE-FIRST, TOOLTIPS INTERATIVOS, ÍNDICES AR/CLIMA)
# =============================================================================
PRO_SAAS_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=5.0" />
  <title>ATALAIA 3 — INTELLIGENCE &amp; TELEMETRY SUITE v6.3</title>
  <link rel="stylesheet" href="/style.css" />
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
</head>
<body>
  <div class="shell">
    <!-- TOPBAR -->
    <header class="topbar">
      <div class="brand-area">
        <div class="pulse-ring"></div>
        <div>
          <h1>ATALAIA 3 <span class="tag">SUITE v6.3</span></h1>
          <small id="metaInfo">Sincronizando telemetria serverless...</small>
        </div>
      </div>
      <div class="top-actions">
        <span class="pill" id="connPill" data-tip="Status da última comunicação HTTP POST recebida do ESP32">OFFLINE</span>
        <span class="pill" id="riskPill" data-tip="Classificação global de risco calculada pelo motor AtalaiaModel no ESP32">RISCO: --</span>
        <span class="pill" id="authPill" data-tip="Nível de acesso atual. Faça login para enviar comandos remotos">VISITANTE</span>
        <input type="password" id="adminPass" placeholder="Senha Admin" aria-label="Senha Administrativa" />
        <button class="btn pri" id="btnLogin" data-tip="Autentica sessão administrativa por 4 horas">Entrar</button>
        <button class="btn" id="btnLogout" style="display:none" data-tip="Encerra a sessão administrativa atual">Sair</button>
      </div>
    </header>

    <!-- FAIXAS DE QUALIDADE DO AR & CONFORTO TÉRMICO (CLASSIFICAÇÃO COMBINADA) -->
    <section class="air-banner-grid">
      <div class="air-card" id="cardAirCombined" data-tip="Índice composto que cruza a razão Rs/R0 do MQ-135 (VOCs/CO2/NH3) e do MQ-2 (GLP/Fumaça/Metano) com penalidade higrométrica">
        <div class="air-head">
          <span class="air-lbl">QUALIDADE DO AR COMBINADA (MQ-135 + MQ-2)</span>
          <span class="air-badge" id="badgeAirCombined">--</span>
        </div>
        <div class="air-val" id="valAirCombined">Calculando índice...</div>
        <div class="air-sub" id="subAirCombined">Aguardando telemetria dos dois sensores químicos</div>
      </div>

      <div class="air-card" id="cardAirMq135" data-tip="Faixa qualitativa baseada exclusivamente no sensor MQ-135 (D34): sensível a amônia, benzeno, álcool, fumaça e CO2">
        <div class="air-head">
          <span class="air-lbl">FAIXA MQ-135 • AR &amp; VOLÁTEIS (D34)</span>
          <span class="air-badge" id="badgeAirMq135">--</span>
        </div>
        <div class="air-val" id="valAirMq135">-- Rs/R0</div>
        <div class="air-sub" id="subAirMq135">Estimativa: -- PPM | ADC: --</div>
      </div>

      <div class="air-card" id="cardAirMq2" data-tip="Faixa qualitativa baseada exclusivamente no sensor MQ-2 (D35): alta sensibilidade a GLP, propano, butano, hidrogênio e fumaça">
        <div class="air-head">
          <span class="air-lbl">FAIXA MQ-2 • COMBUSTÍVEIS &amp; FUMAÇA (D35)</span>
          <span class="air-badge" id="badgeAirMq2">--</span>
        </div>
        <div class="air-val" id="valAirMq2">-- Rs/R0</div>
        <div class="air-sub" id="subAirMq2">GLP/Fumaça: -- PPM | ADC: --</div>
      </div>

      <div class="air-card" id="cardPsychro" data-tip="Diagnóstico termo-higrométrico cruzando Temperatura, Umidade Relativa, Ponto de Orvalho e Índice de Calor (Heat Index)">
        <div class="air-head">
          <span class="air-lbl">ÍNDICE PSICROMÉTRICO &amp; CONFORTO (D4)</span>
          <span class="air-badge" id="badgePsychro">--</span>
        </div>
        <div class="air-val" id="valPsychro">--.- °C</div>
        <div class="air-sub" id="subPsychro">Orvalho: -- °C | Spread: -- °C</div>
      </div>
    </section>

    <!-- 8 KPIS PRIMÁRIOS -->
    <section class="kpis">
      <div class="kpi" data-tip="Temperatura ambiente medida pelo DHT22 no pino D4 e derivada térmica dT/dt em °C/min">
        <div class="kpi-top"><span class="lbl">Temperatura (D4)</span><span class="badge-mini" id="bTempTrend">--</span></div>
        <strong id="kTemp">--.- °C</strong>
        <small id="kTempSub">dT/dt: -- °C/m</small>
      </div>
      <div class="kpi" data-tip="Umidade relativa do ar (%) e diferença (Spread) entre temperatura ambiente e ponto de orvalho">
        <div class="kpi-top"><span class="lbl">Umidade (D4)</span><span class="badge-mini" id="bComfort">--</span></div>
        <strong id="kHum">--.- %</strong>
        <small id="kDew">Spread Orvalho: -- °C</small>
      </div>
      <div class="kpi" data-tip="Razão Rs/R0 do MQ-135 (D34). Valores próximos ou acima de 1.0 indicam ar limpo; quedas indicam presença de poluentes">
        <div class="kpi-top"><span class="lbl">MQ-135 (D34)</span><span class="badge-mini" id="bMq135">ADC --</span></div>
        <strong id="kMq">-.--</strong>
        <small id="kMqSub">Est.: -- PPM</small>
      </div>
      <div class="kpi" data-tip="Razão Rs/R0 do MQ-2 (D35) para gases inflamáveis e fumaça. Linha de base em ar limpo ~1.0">
        <div class="kpi-top"><span class="lbl">MQ-2 (D35)</span><span class="badge-mini" id="bMq2">ADC --</span></div>
        <strong id="kMq2">-.--</strong>
        <small id="kMq2Sub">GLP: -- PPM</small>
      </div>
      <div class="kpi" data-tip="Sensor de inclinação SW-520D no pino D23 com filtro majoritário de 7 amostras, janela de 3.5s e cooldown de 8s">
        <div class="kpi-top"><span class="lbl">SW-520D (D23)</span><span class="badge-mini" id="bTiltState">--</span></div>
        <strong id="kTilt">ESTÁVEL</strong>
        <small id="kCls">--</small>
      </div>
      <div class="kpi" data-tip="Posição angular atual do micro servo SG90 no pino PWM D13 (0° a 180°)">
        <div class="kpi-top"><span class="lbl">Servo SG90 (D13)</span><span class="badge-mini" id="bServoMode">MANUAL</span></div>
        <strong id="kServo">90°</strong>
        <small id="kServoSub">PWM 50Hz</small>
      </div>
      <div class="kpi" data-tip="Estado independente do Buzzer 5V (D14): controla separadamente o bip suave de coleta (35ms) e o som do SW-520D">
        <div class="kpi-top"><span class="lbl">Buzzer (D14)</span><span class="badge-mini" id="bAudioMode">--</span></div>
        <strong id="kAudio">--</strong>
        <small id="kAudioSub">SW Som: -- | Coleta: --</small>
      </div>
      <div class="kpi" data-tip="Memória RAM livre (Heap), temperatura interna do silício ESP32 e ocupação do Ring Buffer circular de 4.320 registros">
        <div class="kpi-top"><span class="lbl">ESP32 &amp; Flash</span><span class="badge-mini" id="bRssi">-- dBm</span></div>
        <strong id="kHeap">--- KB</strong>
        <small id="kStore">CPU: -- °C | 0/4320</small>
      </div>
    </section>

    <!-- GRÁFICO MULTIVARIADO + CENTRAL DE COMANDO -->
    <div class="grid-main">
      <div class="card">
        <div class="card-head">
          <h2>Série Temporal, Derivadas e Tendência</h2>
          <div class="row">
            <select id="selMetric" data-tip="Alterne entre variáveis brutas, indicadores psicrométricos, gases em PPM ou derivadas de 1ª ordem">
              <option value="multi" selected>Multivariada (Temp + Umid + MQ-135/MQ-2)</option>
              <option value="temp_psychro">Térmica (Temp + Orvalho + Sensação)</option>
              <option value="gases_ppm">Gases Estimados (MQ-135 vs MQ-2 PPM)</option>
              <option value="derivatives">Derivadas 1ª Ordem (ΔTemp / ΔMQ-2)</option>
            </select>
            <select id="selLimit" data-tip="Quantidade de amostras históricas carregadas do Neon Postgres">
              <option value="60">60 pts (10m)</option>
              <option value="180" selected>180 pts (30m)</option>
              <option value="360">360 pts (1h)</option>
              <option value="1000">1000 pts</option>
            </select>
            <button class="btn" id="btnCsv" data-tip="Baixa planilha CSV UTF-8 com todos os dados brutos e calculados da janela">CSV</button>
            <button class="btn" id="btnWpp" data-tip="Copia boletim técnico formatado para colar no WhatsApp">WhatsApp</button>
          </div>
        </div>
        <div class="chart-box"><canvas id="mainChart"></canvas></div>
      </div>

      <div class="card">
        <h2>Central de Atuação &amp; Controle Acústico Granular</h2>

        <div class="servo-panel" data-tip="Controle angular direto do Servo SG90 (pino D13). O comando é entregue ao ESP32 em até 10 segundos">
          <div class="servo-head">
            <span>Servo Motor SG90 (<strong>D13</strong>)</span>
            <strong id="servoTargetLbl">90°</strong>
          </div>
          <input type="range" id="servoSlider" min="0" max="180" value="90" />
          <div class="servo-presets">
            <button class="btn" onclick="setServoPreset(0)">0°</button>
            <button class="btn" onclick="setServoPreset(45)">45°</button>
            <button class="btn pri" onclick="setServoPreset(90)">90°</button>
            <button class="btn" onclick="setServoPreset(135)">135°</button>
            <button class="btn" onclick="setServoPreset(180)">180°</button>
            <button class="btn ok" onclick="sendCmd('servo',{angle:Number(document.getElementById('servoSlider').value)})" data-tip="Envia o ângulo escolhido no slider para o SG90">Aplicar</button>
            <button class="btn warn" onclick="sendCmd('servo',{sweep:true})" data-tip="Executa varredura de teste entre 10° e 170° por 3 segundos">Varredura</button>
          </div>
        </div>

        <div class="cmd-grid">
          <button class="btn ok" onclick="sendCmd('tilt_sound',{enabled:true})" data-tip="Ativa o alerta sonoro no buzzer quando o sensor de inclinação SW-520D (D23) detectar movimento">Som SW-520D ON</button>
          <button class="btn warn" onclick="sendCmd('tilt_sound',{enabled:false})" data-tip="Desliga APENAS o som do SW-520D (D23). O bip de coleta e alarmes de gás/temperatura continuam funcionando normalmente">Som SW-520D OFF</button>

          <button class="btn ok" onclick="sendCmd('arm_tilt')" data-tip="Habilita o monitoramento e registro de eventos do sensor de inclinação SW-520D (D23)">Armar SW-520D</button>
          <button class="btn warn" onclick="sendCmd('disarm_tilt')" data-tip="Desarma completamente a detecção de inclinação do SW-520D (D23)">Desarmar SW-520D</button>

          <button class="btn ok" onclick="sendCmd('beep_collect',{enabled:true})" data-tip="Ativa o pulso curto e suave (35ms) a cada coleta de 10s (silenciado automaticamente entre 22h e 07h)">Bip Coleta ON</button>
          <button class="btn warn" onclick="sendCmd('beep_collect',{enabled:false})" data-tip="Desativa o bip curto de coleta a cada 10s">Bip Coleta OFF</button>

          <button class="btn err" onclick="sendCmd('mute')" data-tip="Silencia TODOS os sons do buzzer D14 por 5 minutos">Silenciar Tudo (5m)</button>
          <button class="btn ok" onclick="sendCmd('unmute')" data-tip="Cancela o silenciamento temporário e reativa o áudio geral">Reativar Áudio</button>

          <button class="btn" onclick="sendCmd('test_audio',{type:'short'})" data-tip="Emite um pulso de teste de 35ms idêntico ao bip de coleta">Testar Bip Coleta</button>
          <button class="btn" onclick="sendCmd('test_audio',{type:'ambulance'})" data-tip="Emite o toque triplo cadenciado usado no alarme do SW-520D">Testar Toque SW</button>

          <button class="btn" onclick="sendCmd('led',{led:'green',mode:0,pwm:160})" data-tip="Coloca o LED Verde (D25) em modo respiração automática">LED Verde Auto</button>
          <button class="btn" onclick="sendCmd('led',{led:'blue',mode:0,pwm:180})" data-tip="Coloca o LED Azul (D26) em pulso automático de sincronização">LED Azul Auto</button>

          <button class="btn warn" onclick="sendCmd('calibrate_mq')" data-tip="Define a resistência atual como linha de base R0 de ar limpo para MQ-135 (D34) e MQ-2 (D35)">Calibrar MQ-135 + MQ-2</button>
          <button class="btn err" onclick="if(confirm('Reiniciar ESP32?')) sendCmd('reboot')" data-tip="Salva o lote em Flash e reinicia o microcontrolador ESP32 remotamente">Reiniciar ESP32</button>
        </div>
        <div id="pendingBox" class="pending-box">Nenhum comando pendente na fila.</div>
      </div>
    </div>

    <!-- ESTATÍSTICA AVANÇADA + ANÁLISE COMBINADA TEMP × UMIDADE × GASES -->
    <div class="card" style="margin-bottom:14px">
      <div class="card-head">
        <h2>Estatística Avançada, Derivadas e Correlações Multivariadas</h2>
        <div class="row" id="corrBadges"></div>
      </div>
      <div class="table-wrap">
        <table class="stats-table">
          <thead>
            <tr>
              <th data-tip="Variável ambiental ou química monitorada na janela selecionada">Variável</th>
              <th data-tip="Valor mais recente registrado pelo ESP32">Último</th>
              <th data-tip="Média aritmética e Desvio-Padrão amostral (s)">Média ± DP</th>
              <th data-tip="Mediana (P50) e Intervalo Interquartil (IIQ = Q3 - Q1), robustos contra outliers">Mediana (IIQ)</th>
              <th data-tip="Valores mínimo e máximo observados na janela">Mín — Máx</th>
              <th data-tip="Coeficiente de Variação (DP / Média × 100): mede dispersão relativa">CV (%)</th>
              <th data-tip="Assimetria (Skewness) e Curtose em excesso (Kurtosis) da distribuição">Assim. / Curt.</th>
              <th data-tip="Intervalo de Confiança de 95% para a média populacional (μ ± 1.96 × EP)">IC 95% Média</th>
              <th data-tip="Taxa média de variação de 1ª ordem entre amostras consecutivas (Δy)">Derivada (Δ/am)</th>
              <th data-tip="Coeficiente angular da regressão linear por Mínimos Quadrados Ordinários (OLS) por minuto">Tendência OLS</th>
            </tr>
          </thead>
          <tbody id="advStatsBody"></tbody>
        </table>
      </div>
    </div>

    <!-- MATRIZ DE HARDWARE + EVENTOS -->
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

    <!-- TABELA DE DADOS BRUTOS ABSOLUTOS E TRABALHADOS -->
    <div class="card" style="margin-top:14px">
      <div class="card-head">
        <h2>Telemetria Granular: Dados Brutos Absolutos (ADC) &amp; Indicadores Trabalhados</h2>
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
              <th>MQ2 GLP</th>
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

  <!-- TOOLTIP FLUTUANTE GLOBAL (DESKTOP + MOBILE) -->
  <div id="floatingTip" role="tooltip"></div>
  <div id="toast"></div>
  <script src="/app.js"></script>
</body>
</html>
'''

PRO_SAAS_CSS = r''':root {
  --bg: #04080e;
  --panel: #0a121e;
  --panel2: #111e30;
  --border: #1d3552;
  --txt: #e2e8f0;
  --muted: #849bb8;
  --acc: #00f0ff;
  --ok: #10b981;
  --warn: #f59e0b;
  --err: #ef4444;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body { background: var(--bg); color: var(--txt); font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; line-height: 1.42; overflow-x: hidden; }
.shell { max-width: 1540px; margin: 0 auto; padding: 12px; }

.topbar {
  background: linear-gradient(135deg, #0a121e 0%, #102036 100%);
  border: 1px solid var(--border); border-radius: 12px;
  padding: 12px 16px; display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 12px;
}
.brand-area { display: flex; align-items: center; gap: 10px; }
.pulse-ring { width: 11px; height: 11px; border-radius: 50%; background: var(--acc); box-shadow: 0 0 12px var(--acc); flex-shrink: 0; }
h1 { font-size: 1.08rem; color: #f8fafc; letter-spacing: 0.6px; }
.tag { background: rgba(0, 240, 255, 0.14); border: 1px solid var(--acc); color: var(--acc); font-size: 0.66rem; padding: 2px 6px; border-radius: 4px; margin-left: 5px; }
small { color: var(--muted); font-size: 0.75rem; display: block; }
.top-actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.pill { background: var(--panel2); border: 1px solid var(--border); padding: 4px 10px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; cursor: help; }
input[type="password"], select { background: var(--bg); color: var(--txt); border: 1px solid var(--border); border-radius: 7px; padding: 7px 9px; font-size: 0.8rem; max-width: 100%; }
.btn { background: var(--panel2); color: var(--txt); border: 1px solid var(--border); border-radius: 7px; padding: 8px 10px; font-size: 0.77rem; font-weight: 600; cursor: pointer; transition: border-color .15s, transform .1s; min-height: 36px; }
.btn:hover { border-color: var(--acc); }
.btn:active { transform: scale(0.98); }
.btn.pri { background: #0369a1; border-color: var(--acc); color: #fff; }
.btn.ok { background: #065f46; border-color: var(--ok); color: #ecfdf5; }
.btn.warn { background: #78350f; border-color: var(--warn); color: #fffbeb; }
.btn.err { background: #7f1d1d; border-color: var(--err); color: #fef2f2; }

/* FAIXAS DE QUALIDADE DO AR & PSICROMETRIA */
.air-banner-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 10px; margin-bottom: 12px; }
.air-card {
  background: linear-gradient(160deg, #0b1524 0%, #0e1c2f 100%);
  border: 1px solid var(--border); border-left: 4px solid var(--ok);
  border-radius: 10px; padding: 12px 14px; cursor: help; transition: transform .15s, border-color .2s;
}
.air-card:hover { transform: translateY(-1px); border-color: var(--acc); }
.air-card.mod { border-left-color: #38bdf8; }
.air-card.warn { border-left-color: var(--warn); }
.air-card.crit { border-left-color: var(--err); }
.air-head { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 5px; }
.air-lbl { font-size: 0.67rem; font-weight: 700; color: var(--muted); letter-spacing: 0.4px; }
.air-badge { font-size: 0.68rem; font-weight: 800; padding: 2px 7px; border-radius: 4px; background: rgba(16,185,129,0.16); color: var(--ok); }
.air-card.mod .air-badge { background: rgba(56,189,248,0.16); color: #38bdf8; }
.air-card.warn .air-badge { background: rgba(245,158,11,0.16); color: var(--warn); }
.air-card.crit .air-badge { background: rgba(239,68,68,0.18); color: var(--err); }
.air-val { font-size: 1.05rem; font-weight: 800; color: #f8fafc; }
.air-sub { font-size: 0.73rem; color: var(--muted); margin-top: 3px; }

/* KPIS */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(155px, 1fr)); gap: 9px; margin-bottom: 12px; }
.kpi { background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 11px 12px; cursor: help; transition: border-color .2s; }
.kpi:hover { border-color: var(--acc); }
.kpi-top { display: flex; justify-content: space-between; align-items: center; gap: 4px; }
.kpi .lbl { font-size: 0.67rem; color: var(--muted); text-transform: uppercase; font-weight: 600; }
.badge-mini { font-size: 0.63rem; background: var(--panel2); border: 1px solid var(--border); padding: 1px 5px; border-radius: 4px; color: var(--acc); font-family: monospace; }
.kpi strong { display: block; font-size: 1.24rem; margin: 4px 0 2px; color: #f8fafc; font-variant-numeric: tabular-nums; }

.grid-main { display: grid; grid-template-columns: 1.3fr 1fr; gap: 12px; margin-bottom: 12px; }
@media (max-width: 980px) {
  .grid-main { grid-template-columns: 1fr; }
  .shell { padding: 10px; }
  .kpis { grid-template-columns: repeat(2, 1fr); }
}

.card { background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 14px; }
.card h2 { font-size: 0.92rem; color: var(--acc); margin-bottom: 10px; }
.card-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
.row { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
.chart-box { position: relative; height: 310px; width: 100%; }

.servo-panel { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 10px; margin-bottom: 10px; }
.servo-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; font-size: 0.82rem; }
.servo-head strong { color: var(--acc); font-size: 1rem; }
input[type="range"] { width: 100%; accent-color: var(--acc); margin: 5px 0 8px; cursor: pointer; height: 24px; }
.servo-presets { display: flex; flex-wrap: wrap; gap: 5px; }

.cmd-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px; }
.pending-box { margin-top: 10px; padding: 8px 10px; background: var(--bg); border: 1px dashed var(--border); border-radius: 7px; font-size: 0.75rem; color: var(--muted); }

.hw-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 8px; }
.hw-card { background: var(--bg); border: 1px solid var(--border); border-left: 3px solid var(--ok); border-radius: 7px; padding: 9px 10px; cursor: help; }
.hw-card.warn { border-left-color: var(--warn); }
.hw-card .hw-top { display: flex; justify-content: space-between; font-size: 0.73rem; font-weight: 700; color: var(--acc); }
.hw-card .hw-val { font-size: 0.84rem; margin-top: 3px; color: var(--txt); }
.hw-card .hw-sub { font-size: 0.69rem; color: var(--muted); margin-top: 2px; }

.table-wrap { max-height: 310px; overflow: auto; -webkit-overflow-scrolling: touch; }
table { width: 100%; border-collapse: collapse; font-size: 0.76rem; font-variant-numeric: tabular-nums; }
th, td { padding: 7px 8px; border-bottom: 1px solid var(--border); text-align: left; white-space: nowrap; }
th { color: var(--muted); position: sticky; top: 0; background: var(--panel2); font-size: 0.69rem; text-transform: uppercase; z-index: 2; cursor: help; }
.stats-table td:first-child { font-weight: 700; color: var(--acc); }

/* BALÃO EXPLICATIVO (TOOLTIP) */
#floatingTip {
  position: fixed;
  max-width: 290px;
  background: #0f1f35;
  color: #f8fafc;
  border: 1px solid var(--acc);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.65);
  border-radius: 8px;
  padding: 8px 11px;
  font-size: 0.76rem;
  line-height: 1.38;
  pointer-events: none;
  z-index: 9999;
  display: none;
}

#toast { position: fixed; bottom: 16px; right: 16px; background: var(--panel2); border: 1px solid var(--acc); padding: 10px 14px; border-radius: 8px; font-size: 0.8rem; display: none; z-index: 9998; }
'''

PRO_SAAS_APP_JS = r'''let chart = null;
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

function setServoPreset(ang) {
  const sl = document.getElementById('servoSlider');
  const lbl = document.getElementById('servoTargetLbl');
  if (sl) sl.value = ang;
  if (lbl) lbl.textContent = `${ang}°`;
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
      document.getElementById('kAudioSub').textContent = `Coleta: ${l.collection_beep ? '35ms' : 'OFF'}`;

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
    # 1. Config.h — Novo campo tiltSoundEnabled + debounce 350ms
    # =========================================================================
    patch_file(
        os.path.join(FW, "Config.h"),
        [
            (
                "#define TILT_DEFAULT_DEBOUNCE_MS    180UL",
                "#define TILT_DEFAULT_DEBOUNCE_MS    350UL"
            ),
            (
                "  bool     masterSoundEnabled;\n  bool     alarmsAudioEnabled;\n  bool     collectionBeepEnabled;\n  uint16_t beepPulseMs;",
                "  bool     masterSoundEnabled;\n  bool     alarmsAudioEnabled;\n  bool     tiltSoundEnabled;\n  bool     collectionBeepEnabled;\n  uint16_t beepPulseMs;"
            )
        ],
        "firmware/atalaia3_saas/Config.h"
    )

    # =========================================================================
    # 2. Storage.cpp — Persistência de tiltSoundEnabled (padrão true)
    # =========================================================================
    patch_file(
        os.path.join(FW, "Storage.cpp"),
        [
            (
                "  sysCfg.masterSoundEnabled   = true;\n  sysCfg.alarmsAudioEnabled   = true;\n  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 35;",
                "  sysCfg.masterSoundEnabled   = true;\n  sysCfg.alarmsAudioEnabled   = true;\n  sysCfg.tiltSoundEnabled     = true;\n  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 35;"
            ),
            (
                "    sysCfg.masterSoundEnabled   = doc[\"snd_master\"] | true;\n    sysCfg.alarmsAudioEnabled   = doc[\"snd_alarms\"] | true;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 35;",
                "    sysCfg.masterSoundEnabled   = doc[\"snd_master\"] | true;\n    sysCfg.alarmsAudioEnabled   = doc[\"snd_alarms\"] | true;\n    sysCfg.tiltSoundEnabled     = doc[\"snd_tilt\"] | true;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 35;"
            ),
            (
                "  doc[\"snd_master\"]   = sysCfg.masterSoundEnabled;\n  doc[\"snd_alarms\"]   = sysCfg.alarmsAudioEnabled;\n  doc[\"snd_col\"]      = sysCfg.collectionBeepEnabled;",
                "  doc[\"snd_master\"]   = sysCfg.masterSoundEnabled;\n  doc[\"snd_alarms\"]   = sysCfg.alarmsAudioEnabled;\n  doc[\"snd_tilt\"]     = sysCfg.tiltSoundEnabled;\n  doc[\"snd_col\"]      = sysCfg.collectionBeepEnabled;"
            )
        ],
        "firmware/atalaia3_saas/Storage.cpp"
    )

    # =========================================================================
    # 3. Actuators.h & Actuators.cpp — Controle de som exclusivo do SW-520D
    # =========================================================================
    patch_file(
        os.path.join(FW, "Actuators.h"),
        [
            (
                "void setAlarmsAudioEnabled(bool enabled);",
                "void setAlarmsAudioEnabled(bool enabled);\nvoid setTiltSoundEnabled(bool enabled);"
            )
        ],
        "firmware/atalaia3_saas/Actuators.h"
    )

    patch_file(
        os.path.join(FW, "Actuators.cpp"),
        [
            (
                "void setAlarmsAudioEnabled(bool enabled) {\n  sysCfg.alarmsAudioEnabled = enabled;\n  if (!enabled) setBuzzerRaw(false);\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Audio de alarmes ATIVADO.\" : \"Audio de alarmes SILENCIADO (LEDs e eventos ativos).\",\n                 \"AUDIO\");\n}",
                "void setAlarmsAudioEnabled(bool enabled) {\n  sysCfg.alarmsAudioEnabled = enabled;\n  if (!enabled) setBuzzerRaw(false);\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Audio de alarmes ATIVADO.\" : \"Audio de alarmes SILENCIADO (LEDs e eventos ativos).\",\n                 \"AUDIO\");\n}\n\nvoid setTiltSoundEnabled(bool enabled) {\n  sysCfg.tiltSoundEnabled = enabled;\n  if (!enabled && (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN)) {\n    setBuzzerRaw(false);\n  }\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Som exclusivo do SW-520D ATIVADO.\" : \"Som exclusivo do SW-520D DESATIVADO (demais sons ativos).\",\n                 \"AUDIO\");\n}"
            ),
            (
                "  if (isRealAlarm && !sysCfg.alarmsAudioEnabled) {\n    setBuzzerRaw(false);\n    return;\n  }",
                "  bool isTiltSound = (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN);\n  if (isTiltSound && !sysCfg.tiltSoundEnabled) {\n    setBuzzerRaw(false);\n    return;\n  }\n  if (isRealAlarm && !sysCfg.alarmsAudioEnabled) {\n    setBuzzerRaw(false);\n    return;\n  }"
            )
        ],
        "firmware/atalaia3_saas/Actuators.cpp"
    )

    # =========================================================================
    # 4. Sensors.cpp — Filtro majoritário SW-520D (7 amostras) + Curva MQ-2 + Seq real
    # =========================================================================
    patch_file(
        os.path.join(FW, "Sensors.cpp"),
        [
            (
                "  // Curva log-log tipica GLP/Propano MQ-2 (Rs/R0)\n  float estPpm = 574.25f * pow(constrain(r.rsR0Ratio, 0.08f, 10.0f), -2.222f);\n  r.ppmEstimate = constrain(estPpm, GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);",
                "  // Curva calibrada MQ-2: Rs/R0 ~1.0 em ar limpo -> ~35 PPM base; sobe rapidamente com GLP/fumaca\n  float estPpm = 35.0f * pow(constrain(r.rsR0Ratio, 0.08f, 10.0f), -2.35f);\n  r.ppmEstimate = constrain(estPpm, GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);"
            ),
            (
                "void updateFastTiltMonitorNonBlocking() {\n  unsigned long now = millis();\n  int pinVal = digitalRead(PIN_TILT_SW);\n  bool curLogic = (pinVal == LOW);",
                "void updateFastTiltMonitorNonBlocking() {\n  unsigned long now = millis();\n  // Filtro majoritario de 7 leituras contra ruido eletromagnetico do servo/Wi-Fi\n  int lowVotes = 0;\n  for (int i = 0; i < 7; i++) {\n    if (digitalRead(PIN_TILT_SW) == LOW) lowVotes++;\n    delayMicroseconds(250);\n  }\n  bool curLogic = (lowVotes >= 5);"
            ),
            (
                "  currentData = s;\n  appendSampleToStorage(s);",
                "  s.sample_seq = ringMeta.next_sample_seq;\n  currentData = s;\n  appendSampleToStorage(s);"
            )
        ],
        "firmware/atalaia3_saas/Sensors.cpp"
    )

    # =========================================================================
    # 5. SaaSClient.cpp & WebInterface.cpp — Comando tilt_sound + telemetria
    # =========================================================================
    patch_file(
        os.path.join(FW, "SaaSClient.cpp"),
        [
            (
                "    } else if (strcmp(action, \"beep_collect\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.collectionBeepEnabled;\n      setCollectionBeepEnabled(en);\n      saveSystemConfig();\n      if (en) triggerCollectionBeepNonBlocking();\n    }",
                "    } else if (strcmp(action, \"beep_collect\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.collectionBeepEnabled;\n      setCollectionBeepEnabled(en);\n      saveSystemConfig();\n      if (en) triggerCollectionBeepNonBlocking();\n    } else if (strcmp(action, \"tilt_sound\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.tiltSoundEnabled;\n      setTiltSoundEnabled(en);\n      saveSystemConfig();\n    }"
            ),
            (
                "  doc[\"collection_beep\"]= sysCfg.collectionBeepEnabled;",
                "  doc[\"collection_beep\"]= sysCfg.collectionBeepEnabled;\n  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;"
            )
        ],
        "firmware/atalaia3_saas/SaaSClient.cpp"
    )

    patch_file(
        os.path.join(FW, "WebInterface.cpp"),
        [
            (
                "  doc[\"collection_beep\"]= sysCfg.collectionBeepEnabled;",
                "  doc[\"collection_beep\"]= sysCfg.collectionBeepEnabled;\n  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;"
            )
        ],
        "firmware/atalaia3_saas/WebInterface.cpp"
    )

    # =========================================================================
    # 6. SaaS Backend (ingest.js, command.js, telemetry.js)
    # =========================================================================
    patch_file(
        os.path.join(SAAS, "api", "ingest.js"),
        [
            (
                "    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE`;",
                "    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS collection_beep BOOLEAN DEFAULT TRUE`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS tilt_sound BOOLEAN DEFAULT TRUE`;"
            ),
            (
                "        servo_angle, servo_auto, collection_beep,",
                "        servo_angle, servo_auto, collection_beep, tilt_sound,"
            ),
            (
                "        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)},",
                "        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)}, ${Boolean(b.tilt_sound ?? true)},"
            )
        ],
        "saas_vercel/api/ingest.js"
    )

    patch_file(
        os.path.join(SAAS, "api", "command.js"),
        [
            (
                "  'servo', 'beep_collect'\n]);",
                "  'servo', 'beep_collect', 'tilt_sound'\n]);"
            )
        ],
        "saas_vercel/api/command.js"
    )

    patch_file(
        os.path.join(SAAS, "api", "telemetry.js"),
        [
            (
                "    const dArr = series.map((x) => Number(x.dp));",
                "    const dArr = series.map((x) => Number(x.dp));\n    const hiArr = series.map((x) => Number(x.hi));"
            ),
            (
                "      dew: calcAdvancedStats(dArr, tsArr),",
                "      dew: calcAdvancedStats(dArr, tsArr),\n      heat: calcAdvancedStats(hiArr, tsArr),"
            ),
            (
                "        mq_pearson: calcPearson(m1Arr, m2Arr)\n      }",
                "        mq_pearson: calcPearson(m1Arr, m2Arr),\n        t_mq135: calcPearson(tArr, m1Arr),\n        h_mq2: calcPearson(hArr, m2Arr)\n      }"
            )
        ],
        "saas_vercel/api/telemetry.js"
    )

    # =========================================================================
    # 7. SaaS Frontend (index.html, style.css, app.js)
    # =========================================================================
    with open(os.path.join(SAAS, "public", "index.html"), "w", encoding="utf-8") as f:
        f.write(PRO_SAAS_HTML.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "style.css"), "w", encoding="utf-8") as f:
        f.write(PRO_SAAS_CSS.lstrip("\n"))
    with open(os.path.join(SAAS, "public", "app.js"), "w", encoding="utf-8") as f:
        f.write(PRO_SAAS_APP_JS.lstrip("\n"))
    print("[OK] Frontend SaaS v6.3 (Mobile-First + Tooltips + Faixas Ar/Clima) gravado.")

    # =========================================================================
    # 8. Auto-Deploy GitHub -> Vercel
    # =========================================================================
    print("\n[GIT] Publicando v6.3 no GitHub (auto-deploy Vercel)...")
    cmds = [
        ["git", "config", "user.name", "oldboy465"],
        ["git", "config", "user.email", "167724562+oldboy465@users.noreply.github.com"],
        ["git", "add", "."],
        ["git", "commit", "-m", "feat(v6.3): filtro majoritario SW-520D, som exclusivo SW, faixas qualidade do ar e UI mobile-first com tooltips"],
        ["git", "push", "origin", "main"]
    ]
    for cmd in cmds:
        res = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        if res.stdout.strip():
            print(res.stdout.strip())
        if res.returncode != 0 and "nothing to commit" not in (res.stdout + res.stderr):
            print(f"[AVISO GIT] {' '.join(cmd)}: {res.stderr.strip()}")

    print("\n=====================================================================")
    print(" [CONCLUIDO] aj3.py executado e enviado ao GitHub / Vercel!")
    print("=====================================================================")


if __name__ == "__main__":
    main()