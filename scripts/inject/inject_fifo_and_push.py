import os
import shutil
import subprocess
import sys
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "fifo_" + datetime.now().strftime("%Y%m%d_%H%M%S"))

FILES_TO_STAGE = [
    "firmware/atalaia3_saas/Storage.cpp",
    "firmware/atalaia3_saas/NetworkManager.cpp",
    "firmware/atalaia3_saas/atalaia3_saas.ino",
    "scripts/inject/inject_fifo_and_push.py",
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def backup_and_save(rel_path: str, content: str) -> None:
    full = os.path.join(ROOT, rel_path)
    dst = os.path.join(BACKUP_DIR, rel_path)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(full, dst)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def patch_storage_fifo() -> bool:
    rel = os.path.join("firmware", "atalaia3_saas", "Storage.cpp")
    full = os.path.join(ROOT, rel)
    with open(full, "r", encoding="utf-8") as f:
        src = f.read()

    if "pruneOldestHalfFromStorage" in src:
        print("[IDEMPOTENTE] Storage.cpp ja possui FIFO com poda da metade mais antiga.")
        return False

    anchor = "void flushRamBatchToFlash() {"
    if anchor not in src:
        print("[ERRO] Ancora nao encontrada em Storage.cpp")
        return False

    fifo_helper = r"""// FIFO REAL: quando LittleFS encher ou atingir o limite, remove a metade mais antiga
static bool pruneOldestHalfFromStorage() {
  if (!storageReady) return false;
  uint32_t total = ringMeta.total_saved;
  if (total < 4) {
    return createFreshBinaryRingFile();
  }

  uint32_t keepCount = total / 2U;
  Serial.printf("[STORAGE][FIFO] Memoria cheia (%u/%u). Apagando metade mais antiga, mantendo %u recentes...\n",
                (unsigned int)total, (unsigned int)RING_BUFFER_SIZE, (unsigned int)keepCount);

  SensorData* keepBuf = (SensorData*)malloc(sizeof(SensorData) * keepCount);
  if (!keepBuf) {
    // Fallback seguro se RAM estiver justa: reinicia buffer binario
    Serial.println("[STORAGE][FIFO] RAM insuficiente para compactacao; reiniciando buffer binario.");
    return createFreshBinaryRingFile();
  }

  int readN = readRecentSamples(keepBuf, (int)keepCount);
  if (!createFreshBinaryRingFile()) {
    free(keepBuf);
    return false;
  }

  File f = LittleFS.open(FILE_BUFFER, "r+");
  if (!f) {
    free(keepBuf);
    return false;
  }

  uint32_t written = 0;
  for (int i = 0; i < readN; i++) {
    size_t offset = sizeof(StorageHeader) + ((size_t)i * sizeof(SensorData));
    if (!f.seek(offset) || f.write((const uint8_t*)&keepBuf[i], sizeof(SensorData)) != sizeof(SensorData)) {
      flashWriteErrors++;
      break;
    }
    if (keepBuf[i].data_quality == DATA_VALID) ringMeta.valid_count++;
    else ringMeta.invalid_count++;
    written++;
  }
  f.close();
  free(keepBuf);

  ringMeta.head_index = written % RING_BUFFER_SIZE;
  ringMeta.total_saved = written;
  saveMetadata();
  Serial.printf("[STORAGE][FIFO] Compactacao concluida: %u amostras preservadas.\n", (unsigned int)written);
  return true;
}

void flushRamBatchToFlash() {
  if (storageReady) {
    size_t totalB = LittleFS.totalBytes();
    size_t usedB = LittleFS.usedBytes();
    size_t freeB = (totalB >= usedB) ? (totalB - usedB) : 0;
    if (freeB < 24576U || ringMeta.total_saved >= RING_BUFFER_SIZE) {
      pruneOldestHalfFromStorage();
    }
  }"""

    src = src.replace(anchor, fifo_helper, 1)

    old_err_write = """    size_t w = f.write((const uint8_t*)&ramBatch[i], sizeof(SensorData));
    if (w != sizeof(SensorData)) {
      flashWriteErrors++;
      break;
    }"""

    new_err_write = """    size_t w = f.write((const uint8_t*)&ramBatch[i], sizeof(SensorData));
    if (w != sizeof(SensorData)) {
      flashWriteErrors++;
      f.close();
      pruneOldestHalfFromStorage();
      return;
    }"""

    if old_err_write in src:
        src = src.replace(old_err_write, new_err_write, 1)

    backup_and_save(rel, src)
    print("[OK] Storage.cpp atualizado com FIFO (poda da primeira metade).")
    return True


def patch_no_sleep() -> bool:
    changed = False

    ino_rel = os.path.join("firmware", "atalaia3_saas", "atalaia3_saas.ino")
    ino_full = os.path.join(ROOT, ino_rel)
    with open(ino_full, "r", encoding="utf-8") as f:
        ino_src = f.read()

    if "#include <esp_wifi.h>" not in ino_src:
        ino_src = ino_src.replace('#include "Config.h"', '#include "Config.h"\n#include <esp_wifi.h>', 1)
        changed = True

    if "esp_wifi_set_ps(WIFI_PS_NONE);" not in ino_src:
        anchor = "  initNetworkManager();"
        if anchor in ino_src:
            ino_src = ino_src.replace(
                anchor,
                "  initNetworkManager();\n  WiFi.setSleep(false);\n  esp_wifi_set_ps(WIFI_PS_NONE);",
                1,
            )
            changed = True

    if changed:
        backup_and_save(ino_rel, ino_src)
        print("[OK] atalaia3_saas.ino atualizado com WIFI_PS_NONE (sem sleep mode).")
    else:
        print("[IDEMPOTENTE] atalaia3_saas.ino ja esta sem sleep mode.")

    net_rel = os.path.join("firmware", "atalaia3_saas", "NetworkManager.cpp")
    net_full = os.path.join(ROOT, net_rel)
    with open(net_full, "r", encoding="utf-8") as f:
        net_src = f.read()

    if "WIFI_PS_NONE" not in net_src:
        if '#include "NetworkManager.h"' in net_src:
            net_src = net_src.replace(
                '#include "NetworkManager.h"',
                '#include "NetworkManager.h"\n#include <esp_wifi.h>',
                1,
            )
        net_src = net_src.replace(
            "  WiFi.setSleep(false);",
            "  WiFi.setSleep(false);\n  esp_wifi_set_ps(WIFI_PS_NONE);",
            1,
        )
        backup_and_save(net_rel, net_src)
        print("[OK] NetworkManager.cpp atualizado com esp_wifi_set_ps(WIFI_PS_NONE).")
        changed = True
    else:
        print("[IDEMPOTENTE] NetworkManager.cpp ja esta sem sleep mode.")

    return changed


def main() -> int:
    print("====================================================")
    print("ATALAIA 3 — INJECT FIFO + NO-SLEEP + GIT PUSH")
    print("====================================================")

    patch_storage_fifo()
    patch_no_sleep()

    print("\n[GIT] Preparando envio para origin/main...")
    existing = [f for f in FILES_TO_STAGE if os.path.isfile(os.path.join(ROOT, f))]
    run(["git", "add"] + existing)

    diff = run(["git", "diff", "--cached", "--stat"])
    if not diff.stdout.strip():
        print("[GIT] Nenhuma alteracao nova para commit.")
        return 0

    c = run(["git", "commit", "-m", "fix(firmware): FIFO metade mais antiga no LittleFS e Wi-Fi sem sleep"])
    if c.returncode != 0:
        print("[ERRO] Falha no commit:\n", c.stderr)
        return 1

    p = run(["git", "push", "origin", "main"])
    if p.returncode != 0:
        print("[ERRO] Falha no push:\n", p.stderr)
        return 1

    print("[OK] Git push concluido com sucesso!")
    print(f"[BACKUP] Backups salvos em: {BACKUP_DIR}")
    print("\nPROXIMO PASSO: Recompile e grave o firmware no ESP32 via Arduino IDE (Huge APP).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
