import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW_DIR = os.path.join(ROOT, "firmware", "atalaia3_saas")
SAAS_API = os.path.join(ROOT, "saas_vercel", "api")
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


# ==============================================================================
# 1. CORREÇÃO DO SISTEMA ONLINE (saas_vercel/api/telemetry.js + app.js)
# ==============================================================================
TELEMETRY_JS = r'''import { getSql } from '../lib/db.js';

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store, max-age=0');
  if (req.method !== 'GET') {
    return res.status(405).json({ ok: false, error: 'Method not allowed' });
  }

  try {
    const sql = getSql();

    // Auto-migracao segura e isolada (nunca derruba a consulta)
    try {
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_raw INTEGER DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_voltage DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_pct DOUBLE PRECISION DEFAULT 0`;
      await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS ldr_lux_est DOUBLE PRECISION DEFAULT 0`;
    } catch (_) {}

    const stationId = String(req.query.station_id || 'ATALAIA-03').slice(0, 32);
    const limit = Math.max(10, Math.min(360, parseInt(req.query.limit || '60', 10) || 60));

    const latestRows = await sql`
      SELECT *
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC, id DESC
      LIMIT 1
    `;

    const seriesRows = await sql`
      SELECT
        id,
        sample_seq,
        created_at,
        temperature,
        humidity,
        heat_index,
        dew_point,
        temp_rate_min,
        mq_raw,
        mq_voltage,
        mq_rs_kohm,
        mq_ratio,
        mq_ppm_est,
        mq2_raw,
        mq2_voltage,
        mq2_rs_kohm,
        mq2_ratio,
        mq2_ppm_est,
        servo_angle,
        ldr_raw,
        ldr_voltage,
        ldr_pct,
        ldr_lux_est,
        tilt_active,
        tilt_logic,
        tilt_events,
        risk_level,
        risk_name,
        classifier,
        cpu_temp,
        free_heap,
        wifi_rssi
      FROM telemetry_samples
      WHERE station_id = ${stationId}
      ORDER BY created_at DESC, id DESC
      LIMIT ${limit}
    `;

    let eventRows = [];
    try {
      eventRows = await sql`
        SELECT id, device_event_id, uptime_sec, category, severity, source, description, created_at
        FROM device_events
        WHERE station_id = ${stationId}
        ORDER BY created_at DESC, id DESC
        LIMIT 25
      `;
    } catch (_) {}

    const latest = latestRows[0] || null;
    let online = false;
    if (latest && latest.created_at) {
      const ageMs = Date.now() - new Date(latest.created_at).getTime();
      online = ageMs < 45000;
    }

    const orderedSeries = seriesRows.reverse().map((r, idx) => ({
      id: r.id,
      sample_seq: r.sample_seq ?? (idx + 1),
      seq: r.sample_seq ?? (idx + 1),
      created_at: r.created_at,
      ts: r.created_at,
      temperature: Number(r.temperature ?? 0),
      t: Number(r.temperature ?? 0),
      humidity: Number(r.humidity ?? 0),
      h: Number(r.humidity ?? 0),
      heat_index: Number(r.heat_index ?? r.temperature ?? 0),
      hi: Number(r.heat_index ?? r.temperature ?? 0),
      dew_point: Number(r.dew_point ?? 0),
      dp: Number(r.dew_point ?? 0),
      mq_raw: Number(r.mq_raw ?? 0),
      mq_ratio: Number(r.mq_ratio ?? 1),
      mq_r: Number(r.mq_ratio ?? 1),
      mq_ppm_est: Number(r.mq_ppm_est ?? 0),
      mq2_raw: Number(r.mq2_raw ?? 0),
      mq2_ratio: Number(r.mq2_ratio ?? 1),
      mq2_r: Number(r.mq2_ratio ?? 1),
      mq2_ppm_est: Number(r.mq2_ppm_est ?? 0),
      ldr_raw: Number(r.ldr_raw ?? 0),
      ldr_voltage: Number(r.ldr_voltage ?? 0),
      ldr_pct: Number(r.ldr_pct ?? 0),
      ldr: Number(r.ldr_pct ?? 0),
      ldr_lux_est: Number(r.ldr_lux_est ?? 0),
      servo_angle: Number(r.servo_angle ?? 90),
      tilt_active: Boolean(r.tilt_active),
      cpu_temp: Number(r.cpu_temp ?? 0),
      cpu: Number(r.cpu_temp ?? 0),
      free_heap: Number(r.free_heap ?? 0),
      wifi_rssi: Number(r.wifi_rssi ?? -70),
      rssi: Number(r.wifi_rssi ?? -70)
    }));

    return res.status(200).json({
      ok: true,
      online,
      latest,
      series: orderedSeries,
      events: eventRows
    });
  } catch (err) {
    console.error('[TELEMETRY_ERR]', err);
    return res.status(500).json({ ok: false, error: err.message || 'Erro interno' });
  }
}
'''


def patch_saas_app_error_feedback():
    app_path = os.path.join(SAAS_PUB, "app.js")
    c = read_utf8(app_path)
    old_block = """    const r = await fetch(`/api/telemetry?station_id=ATALAIA-03&limit=${lim}`, { cache: 'no-store' });
    const d = await r.json();
    if (!d.ok) return;"""
    new_block = """    const r = await fetch(`/api/telemetry?station_id=ATALAIA-03&limit=${lim}`, { cache: 'no-store' });
    const d = await r.json();
    if (!d.ok) {
      document.getElementById('metaInfo').textContent = 'Erro API Neon: ' + (d.error || r.status);
      return;
    }"""
    if old_block in c:
        c = c.replace(old_block, new_block, 1)
        write_utf8(app_path, c)


# ==============================================================================
# 2. CORREÇÃO DO FIRMWARE: Evita Task Watchdog (WDT) no stream rápido offline
# ==============================================================================
def patch_firmware_anti_wdt():
    sc_path = os.path.join(FW_DIR, "Sensors.cpp")
    c = read_utf8(sc_path)

    # Localiza e substitui a funcao updateFastOfflineTelemetryNonBlocking por versao leve (500ms, 4 amostras ADC, yield + WDT)
    start_marker = "void updateFastOfflineTelemetryNonBlocking() {"
    end_marker = "void executePeriodicSampling10s() {"
    if start_marker in c and end_marker in c:
        idx0 = c.index(start_marker)
        idx1 = c.index(end_marker)
        new_fast_fn = """static int32_t readAdcFastAvg4(uint8_t pin) {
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
  // 500 ms (2 Hz) com 4 leituras ADC leves e yield() -> zero impacto no Task Watchdog (WDT)
  if ((now - lastFastMs) < 500UL) return;
  lastFastMs = now;

  // Se nao houver cliente Serial conectado (DTR/monitor fechado), evita saturar buffer UART
  if (!Serial) return;

  float t = lastValidTemp;
  float h = lastValidHum;

  // MQ-135 (D34) rapido
  int32_t raw1 = readAdcFastAvg4(PIN_MQ135_AO);
  float vPin1 = ((float)constrain(raw1, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens1 = constrain(vPin1 * MQ135_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs1 = ((MQ135_VCC_SENSOR - vSens1) / vSens1) * MQ135_RL_KOHM;
  float r0_1 = (sysCfg.mq135R0Kohm > 0.1f) ? sysCfg.mq135R0Kohm : MQ135_RO_DEFAULT_KOHM;
  float ratio1 = rs1 / r0_1;
  float ppm1 = constrain(116.602f * pow(constrain(ratio1, 0.08f, 10.0f), -2.769f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  // MQ-2 (D32) rapido
  int32_t raw2 = readAdcFastAvg4(PIN_MQ2_AO);
  float vPin2 = ((float)constrain(raw2, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSens2 = constrain(vPin2 * MQ2_VOLTAGE_DIVIDER_RATIO, 0.05f, MQ135_VCC_SENSOR - 0.05f);
  float rs2 = ((MQ135_VCC_SENSOR - vSens2) / vSens2) * MQ2_RL_KOHM;
  float r0_2 = (sysCfg.mq2R0Kohm > 0.1f) ? sysCfg.mq2R0Kohm : MQ2_RO_DEFAULT_KOHM;
  float ratio2 = rs2 / r0_2;
  float ppm2 = constrain(35.0f * pow(constrain(ratio2, 0.08f, 10.0f), -2.35f), GAS_PPM_MIN_ALLOWED, GAS_PPM_MAX_ALLOWED);

  // LDR (D35) rapido
  int32_t rawL = readAdcFastAvg4(PIN_LDR_AO);
  float vPinL = ((float)constrain(rawL, 0, 4095) / MQ135_ADC_MAX) * MQ135_ADC_VREF;
  float vSafeL = constrain(vPinL, 0.01f, MQ135_ADC_VREF - 0.01f);
  float rLdr = LDR_SERIES_RESISTOR_KOHM * ((MQ135_ADC_VREF - vSafeL) / vSafeL);
  float pctL = constrain((vPinL / MQ135_ADC_VREF) * 100.0f, 0.0f, 100.0f);
  float luxL = constrain(120.0f * pow(constrain(10.0f / max(0.05f, rLdr), 0.01f, 100.0f), 1.35f), 0.0f, 10000.0f);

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

  if (Serial.availableForWrite() >= 220) {
    Serial.printf("USB_JSON_FAST:{\\"uptime_ms\\":%lu,\\"temperature\\":%.2f,\\"humidity\\":%.2f,\\"dew_point\\":%.2f,\\"mq_raw\\":%ld,\\"mq_voltage\\":%.3f,\\"mq_ratio\\":%.3f,\\"mq_ppm_est\\":%.1f,\\"mq2_raw\\":%ld,\\"mq2_voltage\\":%.3f,\\"mq2_ratio\\":%.3f,\\"mq2_ppm_est\\":%.1f,\\"ldr_raw\\":%ld,\\"ldr_voltage\\":%.3f,\\"ldr_kohm\\":%.2f,\\"ldr_pct\\":%.1f,\\"ldr_lux_est\\":%.1f,\\"tilt_logic\\":%d,\\"tilt_active\\":%d,\\"tilt_events\\":%lu,\\"servo_angle\\":%u,\\"free_heap\\":%lu,\\"risk_name\\":\\"%s\\"}\\n",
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
  }
  yield();
}

"""
        c = c[:idx0] + new_fast_fn + c[idx1:]
        write_utf8(sc_path, c)
    else:
        print("[AVISO] Marcador nao encontrado em Sensors.cpp")


# ==============================================================================
# 3. CORREÇÃO DO OFFLINE (offline1.py -> atalaia3_usb_offline.html)
# ==============================================================================
def patch_offline_html():
    off1_path = os.path.join(OFFLINE_DIR, "offline1.py")
    if os.path.exists(off1_path):
        c = read_utf8(off1_path)
        c = c.replace("HIGH-SPEED OFFLINE 4 Hz (250 ms)", "HIGH-SPEED OFFLINE 2 Hz (500 ms Anti-WDT)")
        c = c.replace("Conectar USB (4 Hz)", "Conectar USB (2 Hz)")
        c = c.replace("Simulador 4Hz:", "Simulador 2Hz:")
        c = c.replace("setInterval(step, 250);", "setInterval(step, 500);")
        c = c.replace("setInterval(pollFastHttp, 300);", "setInterval(pollFastHttp, 500);")
        c = c.replace("HTTP Rápido: ON (300ms)", "HTTP Rápido: ON (500ms)")
        write_utf8(off1_path, c)
        write_utf8(os.path.join(SCRIPTS_DIR, "offline1.py"), c)
        subprocess.run(["python", off1_path], check=True)


def git_auto_deploy():
    print("\n[GIT] Publicando correcao do SaaS Online no GitHub -> Vercel...")
    cmds = [
        ["git", "add", "."],
        ["git", "commit", "-m", "fix(v6.2-aj11): corrige /api/telemetry Neon e stream offline 2Hz anti-WDT"],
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
    print("  ATALAIA 3 — AJUSTE 11: ONLINE VERCEL + OFFLINE ANTI-WDT")
    print("=================================================================")
    write_utf8(os.path.join(SAAS_API, "telemetry.js"), TELEMETRY_JS)
    patch_saas_app_error_feedback()
    patch_firmware_anti_wdt()
    patch_offline_html()
    git_auto_deploy()
    print("\n[CONCLUIDO] Siga a ordem de execucao abaixo!")


if __name__ == "__main__":
    main()