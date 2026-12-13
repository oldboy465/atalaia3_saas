import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW = os.path.join(ROOT, "firmware", "atalaia3_saas")
HERE = os.path.dirname(os.path.abspath(__file__))
OFFLINE1 = os.path.join(HERE, "offline1.py")


def patch_file(path, replacements, label):
    assert os.path.exists(path), f"[ERRO] Arquivo nao encontrado: {path}"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    for old, new in replacements:
        assert old in content, f"[ERRO] Trecho alvo ausente em {label}:\n{old[:140]}"
        content = content.replace(old, new, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] {label} atualizado.")


def main():
    # =========================================================================
    # 1. FIRMWARE: Sensors.cpp — Emite linha USB_JSON:{...} a cada coleta (10s)
    # =========================================================================
    usb_emit_code = '''  s.sample_seq = ringMeta.next_sample_seq;
  currentData = s;
  appendSampleToStorage(s);

  Serial.printf("USB_JSON:{\\"sample_seq\\":%lu,\\"uptime_sec\\":%lu,\\"temperature\\":%.2f,\\"humidity\\":%.2f,\\"mq_raw\\":%ld,\\"mq_voltage\\":%.3f,\\"mq_rs_kohm\\":%.2f,\\"mq_ratio\\":%.3f,\\"mq_ppm_est\\":%.1f,\\"mq2_raw\\":%ld,\\"mq2_voltage\\":%.3f,\\"mq2_rs_kohm\\":%.2f,\\"mq2_ratio\\":%.3f,\\"mq2_ppm_est\\":%.1f,\\"tilt_logic\\":%d,\\"tilt_active\\":%d,\\"tilt_events\\":%lu,\\"tilt_armed\\":%d,\\"tilt_sound\\":%d,\\"collection_beep\\":%d,\\"night_mute\\":%d,\\"buzzer_muted\\":%d,\\"servo_angle\\":%u,\\"cpu_temp\\":%.1f,\\"free_heap\\":%lu,\\"wifi_rssi\\":%d,\\"risk_name\\":\\"%s\\",\\"classifier\\":\\"%s\\"}\\n",
                (unsigned long)currentData.sample_seq,
                (unsigned long)currentData.uptime_sec,
                currentData.temperature,
                currentData.humidity,
                (long)currentData.mq135_raw,
                currentData.mq135_voltage,
                currentData.mq135_rs_kohm,
                currentData.mq135_ratio,
                currentData.mq135_ppm_est,
                (long)currentData.mq2_raw,
                currentData.mq2_voltage,
                currentData.mq2_rs_kohm,
                currentData.mq2_ratio,
                currentData.mq2_ppm_est,
                (int)lastStableTiltLogic,
                (int)currentData.tilt_state,
                (unsigned long)tiltEventCount,
                (int)sysCfg.tiltAlarmArmed,
                (int)sysCfg.tiltSoundEnabled,
                (int)sysCfg.collectionBeepEnabled,
                (int)sysCfg.nightMuteEnabled,
                (int)isBuzzerSilenced(),
                (unsigned int)getServoAngle(),
                currentData.cpu_temp,
                (unsigned long)currentData.free_heap,
                (int)currentData.wifi_rssi,
                getRiskLevelName((RiskLevel)currentData.risk_level),
                AtalaiaModel::getStateName((ClassifierState)currentData.classifier_state));'''

    patch_file(
        os.path.join(FW, "Sensors.cpp"),
        [
            (
                "  s.sample_seq = ringMeta.next_sample_seq;\n  currentData = s;\n  appendSampleToStorage(s);",
                usb_emit_code
            )
        ],
        "firmware/atalaia3_saas/Sensors.cpp"
    )

    # =========================================================================
    # 2. FIRMWARE: SecurityManager.cpp — Comando serial instantaneo GET_TELEMETRY
    # =========================================================================
    patch_file(
        os.path.join(FW, "SecurityManager.cpp"),
        [
            (
                "#include \"SecurityManager.h\"\n#include \"EventManager.h\"",
                "#include \"SecurityManager.h\"\n#include \"EventManager.h\"\n#include \"Sensors.h\""
            ),
            (
                "  } else if (line == \"PROV_STATUS\") {",
                "  } else if (line == \"GET_TELEMETRY\") {\n    executePeriodicSampling10s();\n  } else if (line == \"PROV_STATUS\") {"
            )
        ],
        "firmware/atalaia3_saas/SecurityManager.cpp"
    )

    # =========================================================================
    # 3. Corrige offline1.py na mesma pasta para ler USB_JSON: e adicionar botao
    #    'Ler Agora (USB)'
    # =========================================================================
    assert os.path.exists(OFFLINE1), f"[ERRO] offline1.py nao encontrado em: {OFFLINE1}"
    with open(OFFLINE1, "r", encoding="utf-8") as f:
        off_code = f.read()

    old_parser = '''      // 1. Linha JSON direta (se firmware ou ponte enviar JSON)
      if (clean.startsWith('{') && clean.endsWith('}')) {
        try {
          const obj = JSON.parse(clean);
          ingestObservation(obj);
          return;
        } catch (_) {
          state.rxInvalid++;
          return;
        }
      }'''

    new_parser = '''      // 1. Linha USB_JSON:{...} ou JSON puro enviado pelo ESP32 via Serial USB
      if (clean.startsWith('USB_JSON:') || (clean.startsWith('{') && clean.endsWith('}'))) {
        const jsonPart = clean.startsWith('USB_JSON:') ? clean.slice(9).trim() : clean;
        try {
          const obj = JSON.parse(jsonPart);
          ingestObservation(obj);
          return;
        } catch (_) {
          state.rxInvalid++;
          return;
        }
      }'''

    assert old_parser in off_code, "[ERRO] Bloco parser JSON nao encontrado em offline1.py"
    off_code = off_code.replace(old_parser, new_parser, 1)

    old_btn = '''        <button class="btn pri" id="btnConnectUsb" data-tip="Abre o seletor de portas COM do navegador via Web Serial API para conectar diretamente ao ESP32 via cabo USB">Conectar ESP32 (USB)</button>'''
    new_btn = '''        <button class="btn pri" id="btnConnectUsb" data-tip="Abre o seletor de portas COM do navegador via Web Serial API para conectar diretamente ao ESP32 via cabo USB">Conectar ESP32 (USB)</button>
        <button class="btn ok" onclick="sendSerialCmd('GET_TELEMETRY')" data-tip="Solicita uma leitura imediata de todos os sensores pelo cabo USB">Ler Agora (USB)</button>'''

    assert old_btn in off_code, "[ERRO] Bloco btnConnectUsb nao encontrado em offline1.py"
    off_code = off_code.replace(old_btn, new_btn, 1)

    old_open = '''        toast('ESP32 conectado via USB!');
        appendLog(`[USB] Porta serial aberta a ${baud} bps.`);'''
    new_open = '''        toast('ESP32 conectado via USB!');
        appendLog(`[USB] Porta serial aberta a ${baud} bps.`);
        setTimeout(() => sendSerialCmd('GET_TELEMETRY'), 400);'''

    assert old_open in off_code, "[ERRO] Bloco usb open nao encontrado em offline1.py"
    off_code = off_code.replace(old_open, new_open, 1)

    with open(OFFLINE1, "w", encoding="utf-8") as f:
        f.write(off_code)
    print(f"[OK] {OFFLINE1} atualizado com suporte nativo a USB_JSON e GET_TELEMETRY.")

    # Executa offline1.py para regenerar offline/atalaia3_usb_offline.html
    res = subprocess.run(["python", OFFLINE1], cwd=HERE, text=True, capture_output=True)
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.returncode != 0:
        print("[ERRO ao executar offline1.py]", res.stderr)


if __name__ == "__main__":
    main()