import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
SAAS_PUB = os.path.join(ROOT, "saas_vercel", "public")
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
# 1. FIRMWARE: Config.h, Storage.cpp, Sensors.h, Sensors.cpp, Security, SaaS
# ==============================================================================
def update_config_and_storage():
    cfg_path = os.path.join(FW_DIR, "Config.h")
    patch_idempotent(
        cfg_path,
        "#define LDR_DARK_RAW_DEFAULT",
        "#define LDR_SERIES_RESISTOR_KOHM    10.0f",
        """#define LDR_SERIES_RESISTOR_KOHM    10.0f
#define LDR_DARK_RAW_DEFAULT        2850
#define LDR_LIGHT_RAW_DEFAULT       3980""",
        "Config.h (LDR bounds)"
    )

    patch_idempotent(
        cfg_path,
        "int32_t  ldrDarkRaw;",
        "  int16_t  servoTrimUs;",
        """  int16_t  servoTrimUs;
  int32_t  ldrDarkRaw;
  int32_t  ldrLightRaw;""",
        "Config.h (SystemConfig LDR)"
    )

    st_path = os.path.join(FW_DIR, "Storage.cpp")
    patch_idempotent(
        st_path,
        "sysCfg.ldrDarkRaw          = LDR_DARK_RAW_DEFAULT;",
        "  sysCfg.servoTrimUs         = 0;",
        """  sysCfg.servoTrimUs         = 0;
  sysCfg.ldrDarkRaw          = LDR_DARK_RAW_DEFAULT;
  sysCfg.ldrLightRaw         = LDR_LIGHT_RAW_DEFAULT;""",
        "Storage.cpp (defaults LDR)"
    )
    patch_idempotent(
        st_path,
        'sysCfg.ldrDarkRaw          = doc["ldr_dark"] | LDR_DARK_RAW_DEFAULT;',
        '    sysCfg.servoTrimUs         = doc["srv_trim"] | 0;',
        """    sysCfg.servoTrimUs         = doc["srv_trim"] | 0;
    sysCfg.ldrDarkRaw          = doc["ldr_dark"] | LDR_DARK_RAW_DEFAULT;
    sysCfg.ldrLightRaw         = doc["ldr_light"] | LDR_LIGHT_RAW_DEFAULT;""",
        "Storage.cpp (load LDR)"
    )
    patch_idempotent(
        st_path,
        'doc["ldr_dark"]     = sysCfg.ldrDarkRaw;',
        '  doc["srv_trim"]     = sysCfg.servoTrimUs;',
        """  doc["srv_trim"]     = sysCfg.servoTrimUs;
  doc["ldr_dark"]     = sysCfg.ldrDarkRaw;
  doc["ldr_light"]    = sysCfg.ldrLightRaw;""",
        "Storage.cpp (save LDR)"
    )


def update_sensors_ldr_curve():
    sh_path = os.path.join(FW_DIR, "Sensors.h")
    patch_idempotent(
        sh_path,
        "void calibrateLdrDark();",
        "LdrReading readLdrDetailed();",
        """LdrReading readLdrDetailed();
void calibrateLdrDark();
void calibrateLdrLight();""",
        "Sensors.h (calibracao LDR)"
    )

    sc_path = os.path.join(FW_DIR, "Sensors.cpp")
    c = read_utf8(sc_path)

    # Substituicao por delimitadores de funcao (robusta contra diferencas de comentario)
    fn_start = "LdrReading readLdrDetailed() {"
    fn_end = "static int32_t readAdcFastAvg4(uint8_t pin)"
    if fn_end not in c:
        fn_end = "void updateFastOfflineTelemetryNonBlocking() {"
    if fn_end not in c:
        fn_end = "void executePeriodicSampling10s() {"

    if fn_start not in c or fn_end not in c:
        raise RuntimeError("[ERRO] Delimitadores de readLdrDetailed() nao encontrados em Sensors.cpp")

    idx0 = c.index(fn_start)
    idx1 = c.index(fn_end)

    new_ldr_section = """LdrReading readLdrDetailed() {
  LdrReading r;
  memset(&r, 0, sizeof(LdrReading));

  const int N = 12;
  int vals[N];
  for (int i = 0; i < N; i++) {
    vals[i] = analogRead(PIN_LDR_AO);
  }
  for (int i = 0; i < N - 1; i++) {
    for (int j = i + 1; j < N; j++) {
      if (vals[j] < vals[i]) {
        int tmp = vals[i];
        vals[i] = vals[j];
        vals[j] = tmp;
      }
    }
  }
  long sum = 0;
  for (int i = 2; i < N - 2; i++) sum += vals[i];
  r.rawAdc = (int32_t)(sum / (N - 4));

  float vPin = ((float)constrain(r.rawAdc, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  r.voltagePin = constrain(vPin, 0.0f, MQ135_ADC_VREF);

  // Topologia: 3V3 -> LDR -> NO (D35) -> 10 kOhm -> GND
  float vSafe = constrain(r.voltagePin, 0.01f, MQ135_ADC_VREF - 0.01f);
  r.resistanceKohm = LDR_SERIES_RESISTOR_KOHM * ((MQ135_ADC_VREF - vSafe) / vSafe);

  int32_t darkRef  = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4050) ? sysCfg.ldrDarkRaw : LDR_DARK_RAW_DEFAULT;
  int32_t lightRef = (sysCfg.ldrLightRaw > darkRef + 100) ? sysCfg.ldrLightRaw : LDR_LIGHT_RAW_DEFAULT;

  // Normalizacao logaritmica entre escuro calibrado (0%) e luz maxima (100%)
  float norm = (float)(r.rawAdc - darkRef) / (float)(lightRef - darkRef);
  norm = constrain(norm, 0.0f, 1.0f);
  // Curva gamma 1.8 atenua hipersensibilidade na sombra (dedo sobre o LDR -> ~0-5%)
  r.lightPct = constrain(pow(norm, 1.8f) * 100.0f, 0.0f, 100.0f);
  r.luxEstimate = constrain(pow(norm, 2.2f) * 1000.0f, 0.0f, 5000.0f);
  r.healthState = SENSOR_OK;
  return r;
}

void calibrateLdrDark() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrDarkRaw = constrain(r.rawAdc, 50, 3900);
  if (sysCfg.ldrLightRaw <= sysCfg.ldrDarkRaw + 150) {
    sysCfg.ldrLightRaw = min((int32_t)4080, sysCfg.ldrDarkRaw + 800);
  }
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto ESCURO (0%) calibrado em ADC=" + String(sysCfg.ldrDarkRaw), "LDR");
}

void calibrateLdrLight() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrLightRaw = constrain(r.rawAdc, sysCfg.ldrDarkRaw + 150, 4090);
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto CLARO (100%) calibrado em ADC=" + String(sysCfg.ldrLightRaw), "LDR");
}

"""
    c = c[:idx0] + new_ldr_section + c[idx1:]

    # Atualiza tambem o calculo rapido de 2 Hz se existir
    old_fast_ldr = """  float pctL = constrain((vPinL / MQ135_ADC_VREF) * 100.0f, 0.0f, 100.0f);
  float luxL = constrain(120.0f * pow(constrain(10.0f / max(0.05f, rLdr), 0.01f, 100.0f), 1.35f), 0.0f, 10000.0f);"""

    new_fast_ldr = """  int32_t dRef = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4050) ? sysCfg.ldrDarkRaw : LDR_DARK_RAW_DEFAULT;
  int32_t lRef = (sysCfg.ldrLightRaw > dRef + 100) ? sysCfg.ldrLightRaw : LDR_LIGHT_RAW_DEFAULT;
  float normL = constrain((float)(rawL - dRef) / (float)(lRef - dRef), 0.0f, 1.0f);
  float pctL = constrain(pow(normL, 1.8f) * 100.0f, 0.0f, 100.0f);
  float luxL = constrain(pow(normL, 2.2f) * 1000.0f, 0.0f, 5000.0f);"""

    if old_fast_ldr in c:
        c = c.replace(old_fast_ldr, new_fast_ldr, 1)

    write_utf8(sc_path, c)

    # SecurityManager.cpp: comandos seriais CAL_LDR_DARK e CAL_LDR_LIGHT
    sm_path = os.path.join(FW_DIR, "SecurityManager.cpp")
    patch_idempotent(
        sm_path,
        'line == "CAL_LDR_DARK"',
        '  } else if (line == "GET_TELEMETRY") {\n    executePeriodicSampling10s();',
        '  } else if (line == "CAL_LDR_DARK") {\n    calibrateLdrDark();\n  } else if (line == "CAL_LDR_LIGHT") {\n    calibrateLdrLight();\n  } else if (line == "GET_TELEMETRY") {\n    executePeriodicSampling10s();',
        "SecurityManager.cpp (CAL_LDR)"
    )

    # SaaSClient.cpp: comandos Piggyback cal_ldr_dark e cal_ldr_light
    saas_path = os.path.join(FW_DIR, "SaaSClient.cpp")
    patch_idempotent(
        saas_path,
        'strcmp(action, "cal_ldr_dark")',
        '    } else if (strcmp(action, "calibrate_mq") == 0) {\n      calibrateMq135CleanAir(1.0f);\n      calibrateMq2CleanAir(1.0f);',
        '    } else if (strcmp(action, "calibrate_mq") == 0) {\n      calibrateMq135CleanAir(1.0f);\n      calibrateMq2CleanAir(1.0f);\n    } else if (strcmp(action, "cal_ldr_dark") == 0) {\n      calibrateLdrDark();\n    } else if (strcmp(action, "cal_ldr_light") == 0) {\n      calibrateLdrLight();',
        "SaaSClient.cpp (cal_ldr)"
    )


# ==============================================================================
# 2. SAAS VERCEL & OFFLINE: Botoes Calibrar LDR Escuro (0%) / Claro (100%)
# ==============================================================================
def update_saas_and_offline_ui():
    saas_idx = os.path.join(SAAS_PUB, "index.html")
    patch_idempotent(
        saas_idx,
        "cal_ldr_dark",
        "<button class=\"btn pri\" onclick=\"sendCmd({action:'calibrate_mq'})\">Calibrar Ar Limpo (R0)</button>",
        """<button class="btn pri" onclick="sendCmd({action:'calibrate_mq'})">Calibrar Ar Limpo (R0)</button>
            <button class="btn warn" onclick="sendCmd({action:'cal_ldr_dark'})">LDR Escuro (0%)</button>
            <button class="btn ok" onclick="sendCmd({action:'cal_ldr_light'})">LDR Claro (100%)</button>""",
        "saas_vercel/public/index.html (botoes LDR)"
    )

    off1_path = os.path.join(OFFLINE_DIR, "offline1.py")
    if os.path.exists(off1_path):
        c = read_utf8(off1_path)
        if "CAL_LDR_DARK" not in c:
            c = c.replace(
                "<button class=\"btn\" onclick=\"sendSerialCmd('GET_TELEMETRY')\">Forçar Amostra 10s</button>",
                "<button class=\"btn warn\" onclick=\"sendSerialCmd('CAL_LDR_DARK')\">Calibrar Escuro (0%)</button>\n          <button class=\"btn pri\" onclick=\"sendSerialCmd('CAL_LDR_LIGHT')\">Calibrar Claro (100%)</button>\n          <button class=\"btn\" onclick=\"sendSerialCmd('GET_TELEMETRY')\">Forçar Amostra 10s</button>",
                1
            )
            write_utf8(off1_path, c)
            write_utf8(os.path.join(SCRIPTS_DIR, "offline1.py"), c)
            subprocess.run(["python", off1_path], check=True)


# ==============================================================================
# 3. GUIA VISUAL INTERATIVO DIDATICO (offline/esquema_ldr_d35.html)
# ==============================================================================
ESQUEMA_LDR_HTML = r'''<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Guia Visual Didático — Ligação LDR (D35) no ESP32 DevKit V1</title>
  <style>
    :root { --bg:#060c18; --panel:#0f172a; --border:#263b5e; --txt:#f1f5f9; --muted:#94a3b8; --ok:#10b981; --err:#ef4444; --acc:#38bdf8; --lux:#fde047; }
    * { box-sizing:border-box; margin:0; padding:0; }
    body { background:var(--bg); color:var(--txt); font-family:'Segoe UI',system-ui,sans-serif; padding:18px; line-height:1.5; }
    .wrap { max-width:1180px; margin:0 auto; }
    header { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px 20px; margin-bottom:16px; }
    h1 { font-size:1.25rem; color:var(--acc); }
    p.sub { color:var(--muted); font-size:0.86rem; margin-top:4px; }
    .grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:16px; }
    @media(max-width:900px){ .grid{ grid-template-columns:1fr; } }
    .card { background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:16px; }
    .card.ok { border-top:4px solid var(--ok); }
    .card.err { border-top:4px solid var(--err); }
    h2 { font-size:1rem; margin-bottom:10px; display:flex; align-items:center; gap:8px; }
    .badge-ok { background:rgba(16,185,129,.18); color:var(--ok); padding:2px 8px; border-radius:6px; font-size:0.75rem; }
    .badge-err { background:rgba(239,68,68,.18); color:var(--err); padding:2px 8px; border-radius:6px; font-size:0.75rem; }
    svg { width:100%; height:auto; background:#040811; border:1px solid var(--border); border-radius:10px; margin-bottom:12px; }
    ul { padding-left:18px; font-size:0.86rem; color:#cbd5e1; }
    li { margin-bottom:6px; }
    .sim-box { background:#040811; border:1px solid var(--border); border-radius:10px; padding:14px; margin-top:10px; }
    input[type=range] { width:100%; margin:10px 0; }
    .sim-vals { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:10px; margin-top:8px; }
    .sv { background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:10px; }
    .sv span { font-size:0.72rem; color:var(--muted); display:block; }
    .sv strong { font-size:1.1rem; color:var(--lux); }
  </style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>ATALAIA 3 — Diagrama Visual &amp; Simulador do Divisor LDR (Pino D35)</h1>
    <p class="sub">Comparativo didático entre a montagem correta (divisor de tensão paralelo ao nó D35) e o curto/série que desliga a USB do ESP32.</p>
  </header>

  <div class="grid">
    <!-- LADO ESQUERDO: LIGAÇÃO CORRETA -->
    <div class="card ok">
      <h2><span class="badge-ok">CORRETO</span> Divisor de Tensão no Nó D35</h2>
      <svg viewBox="0 0 460 300">
        <!-- Trilhos -->
        <rect x="25" y="20" width="120" height="34" rx="6" fill="#7f1d1d" stroke="#ef4444" stroke-width="2"/>
        <text x="85" y="42" fill="#fecaca" font-size="13" font-weight="bold" text-anchor="middle">PINO 3V3 (ESP32)</text>

        <rect x="295" y="133" width="140" height="36" rx="6" fill="#0c4a6e" stroke="#38bdf8" stroke-width="2"/>
        <text x="365" y="156" fill="#bae6fd" font-size="13" font-weight="bold" text-anchor="middle">PINO D35 (ADC1)</text>

        <rect x="25" y="246" width="120" height="34" rx="6" fill="#1e293b" stroke="#94a3b8" stroke-width="2"/>
        <text x="85" y="268" fill="#e2e8f0" font-size="13" font-weight="bold" text-anchor="middle">PINO GND (ESP32)</text>

        <!-- Fio 3V3 -> LDR -->
        <line x1="85" y1="54" x2="85" y2="82" stroke="#ef4444" stroke-width="4"/>

        <!-- LDR -->
        <circle cx="85" cy="105" r="23" fill="#422006" stroke="#fde047" stroke-width="3"/>
        <text x="85" y="109" fill="#fde047" font-size="12" font-weight="bold" text-anchor="middle">LDR</text>
        <text x="120" y="102" fill="#fde047" font-size="11">Perna 1 no 3V3</text>
        <text x="120" y="117" fill="#fde047" font-size="11">Perna 2 no NÓ D35</text>

        <!-- NÓ CENTRAL D35 -->
        <line x1="85" y1="128" x2="85" y2="174" stroke="#38bdf8" stroke-width="4"/>
        <circle cx="85" cy="151" r="7" fill="#38bdf8"/>
        <line x1="85" y1="151" x2="295" y2="151" stroke="#38bdf8" stroke-width="4"/>
        <text x="190" y="143" fill="#38bdf8" font-size="11" font-weight="bold" text-anchor="middle">MESMA COLUNA DA PROTOBOARD</text>

        <!-- Resistor 10k -> GND -->
        <rect x="67" y="174" width="36" height="48" rx="5" fill="#1e3a8a" stroke="#60a5fa" stroke-width="2"/>
        <text x="85" y="202" fill="#dbeafe" font-size="11" font-weight="bold" text-anchor="middle">10kΩ</text>
        <text x="120" y="195" fill="#93c5fd" font-size="11">Perna 1 no NÓ D35</text>
        <text x="120" y="210" fill="#93c5fd" font-size="11">Perna 2 no GND</text>

        <line x1="85" y1="222" x2="85" y2="246" stroke="#94a3b8" stroke-width="4"/>
      </svg>
      <ul>
        <li><strong>Passo 1 (USB Desconectada):</strong> Ligue uma perna do LDR no pino <strong>3V3</strong>.</li>
        <li><strong>Passo 2:</strong> Ligue a outra perna do LDR em uma coluna livre da protoboard (este é o <strong>Nó D35</strong>).</li>
        <li><strong>Passo 3:</strong> Nessa <strong>mesma coluna</strong>, espete um jumper indo para o pino <strong>D35</strong> do ESP32 e uma perna do resistor de <strong>10 kΩ</strong>.</li>
        <li><strong>Passo 4:</strong> Ligue a outra perna do resistor de <strong>10 kΩ</strong> no trilho <strong>GND</strong>.</li>
      </ul>
    </div>

    <!-- LADO DIREITO: POR QUE A PLACA DESLIGAVA -->
    <div class="card err">
      <h2><span class="badge-err">ERRO / CURTO</span> Por que a placa desligava ao encostar no GND</h2>
      <svg viewBox="0 0 460 300">
        <rect x="25" y="20" width="120" height="34" rx="6" fill="#7f1d1d" stroke="#ef4444" stroke-width="2"/>
        <text x="85" y="42" fill="#fecaca" font-size="13" font-weight="bold" text-anchor="middle">PINO 3V3</text>

        <line x1="85" y1="54" x2="85" y2="145" stroke="#ef4444" stroke-width="4"/>
        <circle cx="85" cy="95" r="20" fill="#422006" stroke="#fde047" stroke-width="2"/>
        <text x="85" y="99" fill="#fde047" font-size="11" font-weight="bold" text-anchor="middle">LDR</text>

        <!-- Curto direto 3V3 -> GND ou pino errado -->
        <path d="M 85 145 L 240 145 L 240 246" fill="none" stroke="#ef4444" stroke-width="4" stroke-dasharray="6,4"/>
        <text x="250" y="135" fill="#fca5a5" font-size="11" font-weight="bold">⚠ Se encostar no trilho 3V3 ou pino</text>
        <text x="250" y="150" fill="#fca5a5" font-size="11" font-weight="bold">vizinho com USB ligada = CURTO!</text>

        <rect x="180" y="246" width="120" height="34" rx="6" fill="#1e293b" stroke="#ef4444" stroke-width="2"/>
        <text x="240" y="268" fill="#fca5a5" font-size="13" font-weight="bold" text-anchor="middle">GND (DESARMA USB)</text>

        <text x="30" y="195" fill="#cbd5e1" font-size="12">• No DevKit V1 (30 pinos), o pino 3V3 fica</text>
        <text x="30" y="213" fill="#cbd5e1" font-size="12">  exatamente ao lado do GND na ponta da placa.</text>
        <text x="30" y="231" fill="#cbd5e1" font-size="12">• Qualquer esbarrão fecha curto no regulador 3.3V.</text>
      </svg>
      <ul>
        <li><strong>Causa 1:</strong> No ESP32 DevKit V1 de 30 pinos, os pinos <code>3V3</code> e <code>GND</code> ficam lado a lado na extremidade inferior esquerda. Ao espetar o resistor com a placa energizada, um leve toque fecha curto direto entre <code>3V3</code> e <code>GND</code>, fazendo o PC desconectar a porta COM por proteção.</li>
        <li><strong>Causa 2:</strong> Nunca coloque o resistor em série no fio do D35 deixando o D35 aterrado direto no GND (como no rascunho anterior), senão a leitura fica travada em <code>0 V</code>.</li>
      </ul>
    </div>
  </div>

  <!-- SIMULADOR INTERATIVO DA NOVA CURVA LOGARÍTMICA (aj13.py) -->
  <div class="card">
    <h2>Simulador Interativo da Nova Curva Calibrada (aj13.py • Gamma 1.8)</h2>
    <p class="sub">Arraste o controle abaixo para ver como o firmware v6.2 traduz a resistência do LDR no pino D35 após o <code>aj13.py</code>:</p>
    <div class="sim-box">
      <label><strong>Resistência Atual do LDR:</strong> <span id="lblR">15.0 kΩ (Sombra / Dedo)</span></label>
      <input type="range" id="rngR" min="0.4" max="30" step="0.2" value="15.0" oninput="simLdr()" />
      <div class="sim-vals">
        <div class="sv"><span>Tensão no Pino D35</span><strong id="vD35">1.32 V</strong></div>
        <div class="sv"><span>ADC Bruto (0–4095)</span><strong id="vAdc">1638</strong></div>
        <div class="sv"><span>Luminosidade Calibrada</span><strong id="vPct">0.0 %</strong></div>
        <div class="sv"><span>Lux Relativo Estimado</span><strong id="vLux">0 lux</strong></div>
      </div>
    </div>
  </div>
</div>

<script>
function simLdr() {
  const rLdr = Number(document.getElementById('rngR').value);
  const v = 3.3 * (10.0 / (rLdr + 10.0));
  const adc = Math.round((v / 3.3) * 4095);
  const darkRef = 2850, lightRef = 3980;
  const norm = Math.max(0, Math.min(1, (adc - darkRef) / (lightRef - darkRef)));
  const pct = Math.pow(norm, 1.8) * 100;
  const lux = Math.pow(norm, 2.2) * 1000;

  let cen = 'Ambiente Normal';
  if (rLdr >= 12) cen = 'Sombra Forte / Dedo em cima';
  else if (rLdr >= 4) cen = 'Sombra Leve / Luz Indireta';
  else if (rLdr <= 1.2) cen = 'Lanterna / Luz Direta';

  document.getElementById('lblR').textContent = `${rLdr.toFixed(1)} kΩ (${cen})`;
  document.getElementById('vD35').textContent = `${v.toFixed(2)} V`;
  document.getElementById('vAdc').textContent = adc;
  document.getElementById('vPct').textContent = `${pct.toFixed(1)} %`;
  document.getElementById('vLux').textContent = `${Math.round(lux)} lux`;
}
simLdr();
</script>
</body>
</html>
'''


def git_auto_deploy():
    print("\n[GIT] Enviando atualizacao para GitHub -> Vercel...")
    for cmd in [
        ["git", "add", "."],
        ["git", "commit", "-m", "feat(v6.2-aj13): calibracao logaritmica LDR D35 + diagrama visual"],
        ["git", "push", "origin", "main"]
    ]:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print(f"[{'OK' if res.returncode == 0 else 'INFO'}] {' '.join(cmd)}")


def main():
    print("=================================================================")
    print("  ATALAIA 3 — AJUSTE 13 (CORRIGIDO): CALIBRAÇÃO LOGARÍTMICA LDR")
    print("=================================================================")
    update_config_and_storage()
    update_sensors_ldr_curve()
    update_saas_and_offline_ui()

    html_guide = os.path.join(OFFLINE_DIR, "esquema_ldr_d35.html")
    write_utf8(html_guide, ESQUEMA_LDR_HTML)
    git_auto_deploy()

    # Abre automaticamente o guia visual no navegador
    os.startfile(html_guide)
    print("\n[CONCLUIDO] 1) Recompile o firmware no Arduino IDE | 2) Recarregue o Vercel (Ctrl+F5)!")


if __name__ == "__main__":
    main()