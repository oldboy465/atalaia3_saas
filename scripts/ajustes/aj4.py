import os
import subprocess

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
FW = os.path.join(ROOT, "firmware", "atalaia3_saas")
SAAS = os.path.join(ROOT, "saas_vercel")


def patch_file(path, replacements, label):
    assert os.path.exists(path), f"[ERRO] Arquivo nao encontrado: {path}"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    for old, new in replacements:
        assert old in content, f"[ERRO] Trecho alvo ausente em {label}:\n{old[:160]}"
        content = content.replace(old, new, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[OK] {label} atualizado ({len(content.splitlines())} linhas).")


def main():
    # =========================================================================
    # 1. Config.h — Isola Servo SG90 no Canal LEDC 4 (Timer 2 exclusivo 50Hz)
    #    e adiciona flag nightMuteEnabled
    # =========================================================================
    patch_file(
        os.path.join(FW, "Config.h"),
        [
            (
                "#define LEDC_CH_SERVO_SG90          3",
                "#define LEDC_CH_SERVO_SG90          4"
            ),
            (
                "  bool     tiltSoundEnabled;\n  bool     collectionBeepEnabled;",
                "  bool     tiltSoundEnabled;\n  bool     nightMuteEnabled;\n  bool     collectionBeepEnabled;"
            )
        ],
        "firmware/atalaia3_saas/Config.h"
    )

    # =========================================================================
    # 2. Storage.cpp — Persiste nightMuteEnabled (padrao false) + pulso 110ms
    # =========================================================================
    patch_file(
        os.path.join(FW, "Storage.cpp"),
        [
            (
                "  sysCfg.tiltSoundEnabled     = true;\n  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 35;",
                "  sysCfg.tiltSoundEnabled     = true;\n  sysCfg.nightMuteEnabled     = false;\n  sysCfg.collectionBeepEnabled= true;\n  sysCfg.beepPulseMs          = 110;"
            ),
            (
                "    sysCfg.tiltSoundEnabled     = doc[\"snd_tilt\"] | true;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 35;",
                "    sysCfg.tiltSoundEnabled     = doc[\"snd_tilt\"] | true;\n    sysCfg.nightMuteEnabled     = doc[\"snd_night\"] | false;\n    sysCfg.collectionBeepEnabled= doc[\"snd_col\"] | true;\n    sysCfg.beepPulseMs          = doc[\"snd_pulse\"] | 110;"
            ),
            (
                "  doc[\"snd_tilt\"]     = sysCfg.tiltSoundEnabled;\n  doc[\"snd_col\"]      = sysCfg.collectionBeepEnabled;",
                "  doc[\"snd_tilt\"]     = sysCfg.tiltSoundEnabled;\n  doc[\"snd_night\"]    = sysCfg.nightMuteEnabled;\n  doc[\"snd_col\"]      = sysCfg.collectionBeepEnabled;"
            )
        ],
        "firmware/atalaia3_saas/Storage.cpp"
    )

    # =========================================================================
    # 3. Actuators.h & Actuators.cpp — Servo obediente (Timer 2 + reforco PWM)
    #    + Controle de Silencio Noturno por botao + Buzzer 110ms + Bip Boot
    # =========================================================================
    patch_file(
        os.path.join(FW, "Actuators.h"),
        [
            (
                "void setTiltSoundEnabled(bool enabled);",
                "void setTiltSoundEnabled(bool enabled);\nvoid setNightMuteEnabled(bool enabled);"
            )
        ],
        "firmware/atalaia3_saas/Actuators.h"
    )

    patch_file(
        os.path.join(FW, "Actuators.cpp"),
        [
            (
                "// Estado do Servo Motor SG90 (D13)\nstatic uint8_t       currentServoAngle = 90;\nstatic bool          servoSweepActive  = false;\nstatic unsigned long servoSweepEndMs   = 0;\nstatic unsigned long lastServoStepMs   = 0;\nstatic int           servoSweepDir     = 15;",
                "// Estado do Servo Motor SG90 (D13 - Timer 2 exclusivo)\nstatic uint8_t       currentServoAngle = 90;\nstatic bool          servoSweepActive  = false;\nstatic unsigned long servoSweepEndMs   = 0;\nstatic unsigned long lastServoStepMs   = 0;\nstatic unsigned long servoHoldUntilMs  = 0;\nstatic int           servoSweepDir     = 15;"
            ),
            (
                "void setServoAngle(uint8_t angle, bool logEvt) {\n  uint8_t safeAngle = (uint8_t)constrain((int)angle, 0, 180);\n  currentServoAngle = safeAngle;\n  uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)safeAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);\n  writeServoPulseUs(pulseUs);\n  if (logEvt) {\n    logSystemEvent(EVT_SYSTEM, 0, \"Servo SG90 (D13) posicionado em \" + String(safeAngle) + \" graus.\", \"SERVO\");\n  }\n}",
                "void setServoAngle(uint8_t angle, bool logEvt) {\n  uint8_t safeAngle = (uint8_t)constrain((int)angle, 0, 180);\n  currentServoAngle = safeAngle;\n  servoSweepActive = false;\n  servoHoldUntilMs = millis() + 650UL;\n  uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)safeAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);\n  writeServoPulseUs(pulseUs);\n  if (logEvt) {\n    logSystemEvent(EVT_SYSTEM, 0, \"Servo SG90 (D13) posicionado em \" + String(safeAngle) + \" graus.\", \"SERVO\");\n  }\n}"
            ),
            (
                "  setLedGreenRaw(0);\n  setLedBlueRaw(0);\n  setLedRedRaw(0);\n  setServoAngle(90, false);\n}",
                "  setLedGreenRaw(0);\n  setLedBlueRaw(0);\n  setLedRedRaw(0);\n  setServoAngle(90, false);\n\n  // Confirmacao sonora dupla de boot no D14\n  digitalWrite(PIN_BUZZER_5V, HIGH);\n  delay(85);\n  digitalWrite(PIN_BUZZER_5V, LOW);\n  delay(75);\n  digitalWrite(PIN_BUZZER_5V, HIGH);\n  delay(85);\n  digitalWrite(PIN_BUZZER_5V, LOW);\n}"
            ),
            (
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  // Silencio noturno automatico entre 22:00 e 06:59 quando relogio NTP estiver ativo\n  if (ntpSynced) {\n    struct tm tmNow;\n    if (getLocalTime(&tmNow, 5)) {\n      if (tmNow.tm_hour >= 22 || tmNow.tm_hour < 7) return;\n    }\n  }\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 25UL, 60UL);\n  shortBeepEndMs = millis() + pulse;\n  setBuzzerRaw(true);\n}",
                "void triggerCollectionBeepNonBlocking() {\n  if (!sysCfg.masterSoundEnabled || !sysCfg.collectionBeepEnabled) return;\n  if (tempMuteEndMs > 0 && millis() >= tempMuteEndMs) {\n    tempMuteEndMs = 0;\n  }\n  if (isTemporaryMuteActive()) return;\n  if (activeSoundMode != SR_IDLE || manualTestMode != SR_IDLE) return;\n  // Silencio noturno opcional controlado pelo usuario (22:00 as 06:59)\n  if (sysCfg.nightMuteEnabled && ntpSynced) {\n    struct tm tmNow;\n    if (getLocalTime(&tmNow, 5)) {\n      if (tmNow.tm_hour >= 22 || tmNow.tm_hour < 7) return;\n    }\n  }\n  uint32_t pulse = constrain((uint32_t)sysCfg.beepPulseMs, 95UL, 180UL);\n  shortBeepEndMs = millis() + pulse;\n  setBuzzerRaw(true);\n}"
            ),
            (
                "void triggerAudioTest(SoundRiskMode testMode, uint32_t durationMs) {\n  manualTestMode   = testMode;\n  manualTestEndMs  = millis() + constrain(durationMs, 150UL, 10000UL);",
                "void triggerAudioTest(SoundRiskMode testMode, uint32_t durationMs) {\n  tempMuteEndMs = 0;\n  sysCfg.masterSoundEnabled = true;\n  manualTestMode   = testMode;\n  manualTestEndMs  = millis() + constrain(durationMs, 250UL, 10000UL);"
            ),
            (
                "void setTiltSoundEnabled(bool enabled) {\n  sysCfg.tiltSoundEnabled = enabled;\n  if (!enabled && (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN)) {\n    setBuzzerRaw(false);\n  }\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Som exclusivo do SW-520D ATIVADO.\" : \"Som exclusivo do SW-520D DESATIVADO (demais sons ativos).\",\n                 \"AUDIO\");\n}",
                "void setTiltSoundEnabled(bool enabled) {\n  sysCfg.tiltSoundEnabled = enabled;\n  if (!enabled && (activeSoundMode == SR_TILT_AMBULANCE || activeSoundMode == SR_TILT_COUNTDOWN)) {\n    setBuzzerRaw(false);\n  }\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Som exclusivo do SW-520D ATIVADO.\" : \"Som exclusivo do SW-520D DESATIVADO (demais sons ativos).\",\n                 \"AUDIO\");\n}\n\nvoid setNightMuteEnabled(bool enabled) {\n  sysCfg.nightMuteEnabled = enabled;\n  logSystemEvent(EVT_AUDIO, 0,\n                 enabled ? \"Bloqueio sonoro noturno (22h-07h) ATIVADO.\" : \"Bloqueio sonoro noturno DESATIVADO.\",\n                 \"AUDIO\");\n}"
            ),
            (
                "  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {\n    if (now - lastServoStepMs >= 320UL) {\n      lastServoStepMs = now;\n      setServoAngle(currentServoAngle < 120 ? 150 : 30, false);\n    }\n  }",
                "  } else if (servoHoldUntilMs > 0 && now < servoHoldUntilMs) {\n    uint32_t pulseUs = SERVO_MIN_US + (((uint32_t)currentServoAngle * (SERVO_MAX_US - SERVO_MIN_US)) / 180UL);\n    writeServoPulseUs(pulseUs);\n  } else if (sysCfg.servoAutoAlertSweep && criticalOrAlert) {\n    if (now - lastServoStepMs >= 320UL) {\n      lastServoStepMs = now;\n      setServoAngle(currentServoAngle < 120 ? 150 : 30, false);\n    }\n  }"
            )
        ],
        "firmware/atalaia3_saas/Actuators.cpp"
    )

    # =========================================================================
    # 4. SaaSClient.cpp & WebInterface.cpp — Comando night_mute + telemetria
    # =========================================================================
    patch_file(
        os.path.join(FW, "SaaSClient.cpp"),
        [
            (
                "      else triggerAudioTest(SR_TEST_SHORT_BEEP, 250);",
                "      else triggerAudioTest(SR_TEST_SHORT_BEEP, 350);"
            ),
            (
                "    } else if (strcmp(action, \"tilt_sound\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.tiltSoundEnabled;\n      setTiltSoundEnabled(en);\n      saveSystemConfig();\n    }",
                "    } else if (strcmp(action, \"tilt_sound\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.tiltSoundEnabled;\n      setTiltSoundEnabled(en);\n      saveSystemConfig();\n    } else if (strcmp(action, \"night_mute\") == 0) {\n      bool en = cmd[\"enabled\"].is<bool>() ? cmd[\"enabled\"].as<bool>() : !sysCfg.nightMuteEnabled;\n      setNightMuteEnabled(en);\n      saveSystemConfig();\n    }"
            ),
            (
                "  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;",
                "  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;\n  doc[\"night_mute\"]     = sysCfg.nightMuteEnabled;"
            )
        ],
        "firmware/atalaia3_saas/SaaSClient.cpp"
    )

    patch_file(
        os.path.join(FW, "WebInterface.cpp"),
        [
            (
                "  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;",
                "  doc[\"tilt_sound\"]     = sysCfg.tiltSoundEnabled;\n  doc[\"night_mute\"]     = sysCfg.nightMuteEnabled;"
            )
        ],
        "firmware/atalaia3_saas/WebInterface.cpp"
    )

    # =========================================================================
    # 5. SaaS Backend (ingest.js & command.js)
    # =========================================================================
    patch_file(
        os.path.join(SAAS, "api", "ingest.js"),
        [
            (
                "    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS tilt_sound BOOLEAN DEFAULT TRUE`;",
                "    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS tilt_sound BOOLEAN DEFAULT TRUE`;\n    await sql`ALTER TABLE telemetry_samples ADD COLUMN IF NOT EXISTS night_mute BOOLEAN DEFAULT FALSE`;"
            ),
            (
                "        servo_angle, servo_auto, collection_beep, tilt_sound,",
                "        servo_angle, servo_auto, collection_beep, tilt_sound, night_mute,"
            ),
            (
                "        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)}, ${Boolean(b.tilt_sound ?? true)},",
                "        ${Number(b.servo_angle ?? 90)}, ${Boolean(b.servo_auto)}, ${Boolean(b.collection_beep ?? true)}, ${Boolean(b.tilt_sound ?? true)}, ${Boolean(b.night_mute ?? false)},"
            )
        ],
        "saas_vercel/api/ingest.js"
    )

    patch_file(
        os.path.join(SAAS, "api", "command.js"),
        [
            (
                "  'servo', 'beep_collect', 'tilt_sound'\n]);",
                "  'servo', 'beep_collect', 'tilt_sound', 'night_mute'\n]);"
            )
        ],
        "saas_vercel/api/command.js"
    )

    # =========================================================================
    # 6. Frontend SaaS (index.html & app.js) — Botoes Silencio Noturno ON/OFF
    #    + Envio imediato ao soltar slider do servo SG90
    # =========================================================================
    patch_file(
        os.path.join(SAAS, "public", "index.html"),
        [
            (
                "<h1>ATALAIA 3 <span class=\"tag\">SUITE v6.3</span></h1>",
                "<h1>ATALAIA 3 <span class=\"tag\">SUITE v6.4</span></h1>"
            ),
            (
                "<div class=\"servo-presets\">\n            <button class=\"btn\" onclick=\"setServoPreset(0)\">0°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(45)\">45°</button>\n            <button class=\"btn pri\" onclick=\"setServoPreset(90)\">90°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(135)\">135°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(180)\">180°</button>\n            <button class=\"btn ok\" onclick=\"sendCmd('servo',{angle:Number(document.getElementById('servoSlider').value)})\" data-tip=\"Envia o ângulo escolhido no slider para o SG90\">Aplicar</button>\n            <button class=\"btn warn\" onclick=\"sendCmd('servo',{sweep:true})\" data-tip=\"Executa varredura de teste entre 10° e 170° por 3 segundos\">Varredura</button>\n          </div>",
                "<div class=\"servo-presets\">\n            <button class=\"btn\" onclick=\"setServoPreset(0,true)\">0°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(45,true)\">45°</button>\n            <button class=\"btn pri\" onclick=\"setServoPreset(90,true)\">90°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(135,true)\">135°</button>\n            <button class=\"btn\" onclick=\"setServoPreset(180,true)\">180°</button>\n            <button class=\"btn ok\" onclick=\"sendCmd('servo',{angle:Number(document.getElementById('servoSlider').value)})\" data-tip=\"Reenvia o ângulo atual do slider para o SG90 (D13)\">Aplicar</button>\n            <button class=\"btn warn\" onclick=\"sendCmd('servo',{sweep:true})\" data-tip=\"Executa varredura de teste entre 10° e 170° por 3 segundos\">Varredura</button>\n          </div>"
            ),
            (
                "<button class=\"btn ok\" onclick=\"sendCmd('beep_collect',{enabled:true})\" data-tip=\"Ativa o pulso curto e suave (35ms) a cada coleta de 10s (silenciado automaticamente entre 22h e 07h)\">Bip Coleta ON</button>\n          <button class=\"btn warn\" onclick=\"sendCmd('beep_collect',{enabled:false})\" data-tip=\"Desativa o bip curto de coleta a cada 10s\">Bip Coleta OFF</button>",
                "<button class=\"btn ok\" onclick=\"sendCmd('beep_collect',{enabled:true})\" data-tip=\"Ativa o pulso curto e nítido (110ms) no D14 a cada coleta de 10s\">Bip Coleta ON</button>\n          <button class=\"btn warn\" onclick=\"sendCmd('beep_collect',{enabled:false})\" data-tip=\"Desativa o bip curto de coleta a cada 10s\">Bip Coleta OFF</button>\n\n          <button class=\"btn ok\" onclick=\"sendCmd('night_mute',{enabled:true})\" data-tip=\"Ativa o bloqueio sonoro programado: silencia o bip de coleta automaticamente entre 22:00 e 06:59\">Silêncio Noturno ON</button>\n          <button class=\"btn warn\" onclick=\"sendCmd('night_mute',{enabled:false})\" data-tip=\"Desativa o bloqueio por horário: o bip de coleta toca 24h enquanto estiver ligado\">Silêncio Noturno OFF</button>"
            )
        ],
        "saas_vercel/public/index.html"
    )

    patch_file(
        os.path.join(SAAS, "public", "app.js"),
        [
            (
                "function setServoPreset(ang) {\n  const sl = document.getElementById('servoSlider');\n  const lbl = document.getElementById('servoTargetLbl');\n  if (sl) sl.value = ang;\n  if (lbl) lbl.textContent = `${ang}°`;\n}",
                "function setServoPreset(ang, autoSend = false) {\n  const sl = document.getElementById('servoSlider');\n  const lbl = document.getElementById('servoTargetLbl');\n  if (sl) sl.value = ang;\n  if (lbl) lbl.textContent = `${ang}°`;\n  if (autoSend) sendCmd('servo', { angle: Number(ang) });\n}"
            ),
            (
                "document.getElementById('kAudioSub').textContent = `Coleta: ${l.collection_beep ? '35ms' : 'OFF'}`;",
                "document.getElementById('kAudioSub').textContent = `Coleta: ${l.collection_beep ? '110ms' : 'OFF'} | Noite: ${l.night_mute ? 'MUDO' : '24h'}`;"
            ),
            (
                "  if (sl) {\n    sl.addEventListener('input', () => {\n      document.getElementById('servoTargetLbl').textContent = `${sl.value}°`;\n    });\n  }",
                "  if (sl) {\n    sl.addEventListener('input', () => {\n      document.getElementById('servoTargetLbl').textContent = `${sl.value}°`;\n    });\n    sl.addEventListener('change', () => {\n      sendCmd('servo', { angle: Number(sl.value) });\n    });\n  }"
            )
        ],
        "saas_vercel/public/app.js"
    )

    # =========================================================================
    # 7. Auto-Deploy GitHub -> Vercel
    # =========================================================================
    print("\n[GIT] Publicando v6.4 no GitHub (auto-deploy Vercel)...")
    cmds = [
        ["git", "config", "user.name", "oldboy465"],
        ["git", "config", "user.email", "167724562+oldboy465@users.noreply.github.com"],
        ["git", "add", "."],
        ["git", "commit", "-m", "feat(v6.4): isola timer LEDC4 do Servo SG90, adiciona botao Silencio Noturno e corrige bip 110ms"],
        ["git", "push", "origin", "main"]
    ]
    for cmd in cmds:
        res = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
        if res.stdout.strip():
            print(res.stdout.strip())
        if res.returncode != 0 and "nothing to commit" not in (res.stdout + res.stderr):
            print(f"[AVISO GIT] {' '.join(cmd)}: {res.stderr.strip()}")

    print("\n=====================================================================")
    print(" [CONCLUIDO] aj4.py executado e enviado ao GitHub / Vercel!")
    print("=====================================================================")


if __name__ == "__main__":
    main()