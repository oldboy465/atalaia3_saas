import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
SAAS_API = os.path.join(ROOT, "saas_vercel", "api")


def read_utf8(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_utf8(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content.lstrip("\n"))
    print(f"[OK] Gravado: {os.path.relpath(path, ROOT)}")


# ==============================================================================
# 1. FIRMWARE: Config.h + Sensors.cpp (Garante 4Hz real e LDR responsivo)
# ==============================================================================
def update_config_h():
    cfg_path = os.path.join(FW_DIR, "Config.h")
    c = read_utf8(cfg_path)
    c = c.replace("#define LDR_DARK_RAW_DEFAULT        2850", "#define LDR_DARK_RAW_DEFAULT        180")
    c = c.replace("#define LDR_LIGHT_RAW_DEFAULT       3980", "#define LDR_LIGHT_RAW_DEFAULT       3200")
    write_utf8(cfg_path, c)


def update_sensors_cpp():
    sc_path = os.path.join(FW_DIR, "Sensors.cpp")
    c = read_utf8(sc_path)

    # Substitui do inicio de readLdrDetailed() ate getMq135BaselineRatio()
    s1_start = "LdrReading readLdrDetailed() {"
    s1_end = "float getMq135BaselineRatio() {"
    if s1_start not in c or s1_end not in c:
        raise RuntimeError("[ERRO] Delimitadores de LDR nao encontrados em Sensors.cpp")

    new_ldr_block = """LdrReading readLdrDetailed() {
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

  // Ignora valores antigos salvos com default 2850/3980 para evitar travamento em 0%
  int32_t darkRef  = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4000 && sysCfg.ldrDarkRaw != 2850) ? sysCfg.ldrDarkRaw : 180;
  int32_t lightRef = (sysCfg.ldrLightRaw > darkRef + 80 && sysCfg.ldrLightRaw != 3980) ? sysCfg.ldrLightRaw : 3200;

  float norm = (float)(r.rawAdc - darkRef) / (float)(lightRef - darkRef);
  norm = constrain(norm, 0.0f, 1.0f);
  r.lightPct = constrain(pow(norm, 1.35f) * 100.0f, 0.0f, 100.0f);
  r.luxEstimate = constrain(pow(norm, 1.8f) * 1000.0f, 0.0f, 5000.0f);
  r.healthState = SENSOR_OK;
  return r;
}

void calibrateLdrDark() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrDarkRaw = constrain(r.rawAdc, 5, 3800);
  if (sysCfg.ldrLightRaw <= sysCfg.ldrDarkRaw + 120) {
    sysCfg.ldrLightRaw = min((int32_t)4080, sysCfg.ldrDarkRaw + 900);
  }
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto ESCURO (0%) calibrado em ADC=" + String(sysCfg.ldrDarkRaw), "LDR");
}

void calibrateLdrLight() {
  LdrReading r = readLdrDetailed();
  sysCfg.ldrLightRaw = constrain(r.rawAdc, sysCfg.ldrDarkRaw + 120, 4090);
  saveSystemConfig();
  logSystemEvent(EVT_SENSOR, 0, "LDR (D35) ponto CLARO (100%) calibrado em ADC=" + String(sysCfg.ldrLightRaw), "LDR");
}

"""
    c = c[:c.index(s1_start)] + new_ldr_block + c[c.index(s1_end):]

    # Substitui updateFastOfflineTelemetryNonBlocking() ate executePeriodicSampling10s()
    s2_start = "static int32_t readAdcFastAvg4(uint8_t pin)"
    if s2_start not in c:
        s2_start = "void updateFastOfflineTelemetryNonBlocking() {"
    s2_end = "void executePeriodicSampling10s() {"

    if s2_start not in c or s2_end not in c:
        raise RuntimeError("[ERRO] Delimitadores de updateFastOfflineTelemetryNonBlocking nao encontrados em Sensors.cpp")

    new_fast_block = """static int32_t readAdcFastAvg4(uint8_t pin) {
  int a = analogRead(pin);
  int b = analogRead(pin);
  int c = analogRead(pin);
  int d = analogRead(pin);
  int mn = min(min(a, b), min(c, d));
  int mx = max(max(a, b), max(c, d));
  return (int32_t)((a + b + c + d - mn - mx) / 2);
}

void updateFastOfflineTelemetryNonBlocking() {
  static unsigned long lastFastMs = 0;
  unsigned long now = millis();
  // Stream offline de 250 ms (4 Hz) — envia sempre sem bloqueio de buffer UART
  if ((now - lastFastMs) < 250UL) return;
  lastFastMs = now;

  float t = lastValidTemp;
  float h = lastValidHum;

  int32_t raw1 = readAdcFastAvg4(PIN_MQ135_AO);
  float vPin1 = ((float)constrain(raw1, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens1 = constrain(vPin1 * MQ135_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs1 = ((MQ135_VCC_SENSOR - vSens1) / vSens1) * MQ135_RL_KOHM;
  float r0_1 = (sysCfg.mq135R0Kohm > 0.1f) ? sysCfg.mq135R0Kohm : MQ135_RO_DEFAULT_KOHM;
  float ratio1 = rs1 / r0_1;
  float ppm1 = constrain(116.602f * pow(constrain(ratio1, 0.08f, 10.0f), -2.769f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  int32_t raw2 = readAdcFastAvg4(PIN_MQ2_AO);
  float vPin2 = ((float)constrain(raw2, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens2 = constrain(vPin2 * MQ2_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs2 = ((MQ135_VCC_SENSOR - vSens2) / vSens2) * MQ2_RL_KOHM;
  float r0_2 = (sysCfg.mq2R0Kohm > 0.1f) ? sysCfg.mq2R0Kohm : MQ2_RO_DEFAULT_KOHM;
  float ratio2 = rs2 / r0_2;
  float ppm2 = constrain(35.0f * pow(constrain(ratio2, 0.08f, 10.0f), -2.35f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  int32_t rawL = readAdcFastAvg4(PIN_LDR_AO);
  float vPinL = ((float)constrain(rawL, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSafeL = constrain(vPinL, 0.01f, MQ135_ADC_VREF - 0.01f);
  float rLdr = LDR_SERIES_RESISTOR_KOHM * ((MQ135_ADC_VREF - vSafeL) / vSafeL);

  int32_t dRef = (sysCfg.ldrDarkRaw > 0 && sysCfg.ldrDarkRaw < 4000 && sysCfg.ldrDarkRaw != 2850) ? sysCfg.ldrDarkRaw : 180;
  int32_t lRef = (sysCfg.ldrLightRaw > dRef + 80 && sysCfg.ldrLightRaw != 3980) ? sysCfg.ldrLightRaw : 3200;
  float normL = constrain((float)(rawL - dRef) / (float)(lRef - dRef), 0.0f, 1.0f);
  float pctL = constrain(pow(normL, 1.35f) * 100.0f, 0.0f, 100.0f);
  float luxL = constrain(pow(normL, 1.8f) * 1000.0f, 0.0f, 5000.0f);

  currentData.uptime_sec    = now / 1000UL;
  currentData.mq135_raw     = raw1;
  currentData.mq135_voltage = vPin1;
  currentData.mq135_rs_kohm = rs1;
  currentData.mq135_ratio   = ratio1;
  currentData.mq135_ppm_est = ppm1;
  currentData.mq2_raw       = raw2;
  currentData.mq2_voltage   = vPin2;
  currentData.mq2_rs_kohm   = rs2;
  currentData.mq2_ratio     = ratio2;
  currentData.mq2_ppm_est   = ppm2;
  currentData.ldr_raw       = rawL;
  currentData.ldr_voltage   = vPinL;
  currentData.ldr_pct       = pctL;
  currentData.ldr_lux_est   = luxL;
  currentData.servo_angle   = getServoAngle();
  currentData.free_heap     = ESP.getFreeHeap();

  Serial.printf("USB_JSON_FAST:{\"uptime_ms\":%lu,\"temperature\":%.2f,\"humidity\":%.2f,\"dew_point\":%.2f,\"mq_raw\":%ld,\"mq_voltage\":%.3f,\"mq_ratio\":%.3f,\"mq_ppm_est\":%.1f,\"mq2_raw\":%ld,\"mq2_voltage\":%.3f,\"mq2_ratio\":%.3f,\"mq2_ppm_est\":%.1f,\"ldr_raw\":%ld,\"ldr_voltage\":%.3f,\"ldr_kohm\":%.2f,\"ldr_pct\":%.1f,\"ldr_lux_est\":%.1f,\"tilt_logic\":%d,\"tilt_active\":%d,\"tilt_events\":%lu,\"servo_angle\":%u,\"free_heap\":%lu,\"risk_name\":\"%s\"}\n",
                (unsigned long)now,
                t,
                h,
                currentData.dew_point,
                (long)raw1,
                vPin1,
                ratio1,
                ppm1,
                (long)raw2,
                vPin2,
                ratio2,
                ppm2,
                (long)rawL,
                vPinL,
                rLdr,
                pctL,
                luxL,
                (int)lastStableTiltLogic,
                (int)currentData.tilt_state,
                (unsigned long)tiltEventCount,
                (unsigned int)getServoAngle(),
                (unsigned long)currentData.free_heap,
                getRiskLevelName((RiskLevel)currentData.risk_level));
  yield();
}

"""
    c = c[:c.index(s2_start)] + new_fast_block + c[c.index(s2_end):]
    write_utf8(sc_path, c)


# ==============================================================================
# 2. BACKEND VERCEL: saas_vercel/api/command.js (Libera todos os comandos v6.2)
# ==============================================================================
COMMAND_JS = r'''import { getSql } from '../lib/db.js';
import { verifyAdminSession } from '../lib/security.js';

const ALLOWED_ACTIONS = new Set([
  'arm_tilt',
  'disarm_tilt',
  'mute',
  'unmute',
  'tilt_pattern',
  'test_audio',
  'led',
  'calibrate_mq',
  'cal_ldr_dark',
  'cal_ldr_light',
  'servo',
  'beep_collect',
  'tilt_sound',
  'night_mute',
  'clear_storage',
  'config',
  'reboot'
]);

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  if (req.method !== 'POST') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  const auth = verifyAdminSession(req);
  if (!auth.valid) {
    return res.status(401).json({ ok: false, error: 'Sessao administrativa invalida ou expirada' });
  }

  try {
    const body = typeof req.body === 'string' ? JSON.parse(req.body) : (req.body || {});
    const stationId = String(body.station_id || 'ATALAIA-03').slice(0, 32);
    const payload = body.payload || {};
    const action = String(payload.action || '');

    if (!ALLOWED_ACTIONS.has(action)) {
      return res.status(400).json({ ok: false, error: `Acao nao permitida: ${action}` });
    }

    const sql = getSql();
    const inserted = await sql`
      INSERT INTO device_commands (station_id, payload, status)
      VALUES (${stationId}, ${JSON.stringify(payload)}::jsonb, 'PENDING')
      RETURNING id, created_at
    `;

    return res.status(200).json({
      ok: true,
      command_id: inserted[0]?.id,
      action,
      message: `Comando '${action}' enfileirado para ${stationId}`
    });
  } catch (err) {
    console.error('[COMMAND_ERR]', err);
    return res.status(500).json({ ok: false, error: err.message || 'Erro ao enfileirar comando' });
  }
}
'''


def git_auto_deploy():
    print("\n[GIT] Publicando correcao de comandos no GitHub -> Vercel...")
    for cmd in [
        ["git", "add", "."],
        ["git", "commit", "-m", "fix(v6.2-aj16): stream USB 4Hz desbloqueado, escala LDR real e comandos Vercel"],
        ["git", "push", "origin", "main"]
    ]:
        res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        print(f"[{'OK' if res.returncode == 0 else 'INFO'}] {' '.join(cmd)}")


def main():
    print("=================================================================")
    print("  ATALAIA 3 — AJUSTE 16 COMPLETO: 4Hz + LDR + COMANDOS VERCEL")
    print("=================================================================")
    update_config_h()
    update_sensors_cpp()
    write_utf8(os.path.join(SAAS_API, "command.js"), COMMAND_JS)
    git_auto_deploy()
    print("\n[CONCLUIDO] 1) Recompile e envie no Arduino IDE | 2) Recarregue Vercel (Ctrl+F5)!")


if __name__ == "__main__":
    main()