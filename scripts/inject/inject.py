import hashlib
import os
import shutil
from datetime import datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", datetime.now().strftime("%Y%m%d_%H%M%S"))


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def backup_file(rel_path: str) -> str:
    src = os.path.join(ROOT, rel_path)
    dst = os.path.join(BACKUP_DIR, rel_path)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    return dst


def apply_patch(rel_path: str, patches: list[tuple[str, str, str]]) -> dict:
    full_path = os.path.join(ROOT, rel_path)
    result = {"file": rel_path, "status": "SKIPPED", "applied": 0, "messages": []}

    if not os.path.isfile(full_path):
        result["status"] = "MISSING"
        result["messages"].append("Arquivo nao encontrado.")
        return result

    with open(full_path, "r", encoding="utf-8") as f:
        original = f.read()

    updated = original
    applied = 0

    for label, anchor, replacement in patches:
        if replacement in updated:
            result["messages"].append(f"[IDEMPOTENTE] {label} ja aplicado.")
            continue
        if anchor not in updated:
            result["messages"].append(f"[ANCORA_NAO_ENCONTRADA] {label} — operacao interrompida.")
            continue
        updated = updated.replace(anchor, replacement, 1)
        applied += 1
        result["messages"].append(f"[APLICADO] {label}")

    if applied > 0:
        backup_file(rel_path)
        with open(full_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(updated)
        result["status"] = "UPDATED"
        result["applied"] = applied
        result["sha_before"] = sha256_text(original)[:12]
        result["sha_after"] = sha256_text(updated)[:12]
    else:
        result["status"] = "UNCHANGED"

    return result


def main() -> int:
    print("====================================================")
    print("ATALAIA 3 — INJETOR CIRURGICO (scripts/inject/inject.py)")
    print("====================================================")
    print(f"ROOT: {ROOT}")

    config_patches = [
        (
            "Senha padrao local admin (Config.h)",
            '#define WEB_ADMIN_PASSWORD_DEFAULT   "undertaker"',
            '#define WEB_ADMIN_PASSWORD_DEFAULT   "465465"',
        ),
    ]

    saas_client_patches = [
        (
            "Log de bloqueio por Wi-Fi offline",
            """  if (WiFi.status() != WL_CONNECTED) {
    syncStats.cloudOnline = false;
    return false;
  }""",
            """  if (WiFi.status() != WL_CONNECTED) {
    syncStats.cloudOnline = false;
    Serial.println("[WIFI] Desconectado — envio SaaS adiado.");
    return false;
  }""",
        ),
        (
            "Log de heap baixo antes de TLS",
            """  if (endpoint.startsWith("https://") && ESP.getFreeHeap() < 34000U) {
    return false;
  }""",
            """  if (endpoint.startsWith("https://") && ESP.getFreeHeap() < 34000U) {
    Serial.printf("[ERROR] Heap insuficiente para TLS: %u bytes\\n", ESP.getFreeHeap());
    return false;
  }""",
        ),
        (
            "Timeout HTTP 8s e logs de tentativa/resposta",
            """  HTTPClient http;
  http.setTimeout(3500);""",
            """  HTTPClient http;
  http.setTimeout(8000);
  Serial.printf("[COLLECT] Amostra #%lu | Up=%lus | Station=%s\\n",
                (unsigned long)currentData.sample_seq,
                (unsigned long)currentData.uptime_sec,
                sysCfg.stationId);
  Serial.printf("[JSON] Payload preparado (%u bytes) | LDR raw=%ld pct=%.1f\\n",
                (unsigned int)body.length(),
                (long)currentData.ldr_raw,
                currentData.ldr_pct);
  Serial.printf("[HTTPS] POST -> %s\\n", endpoint.c_str());""",
        ),
        (
            "Log de sucesso HTTP / INGEST / SYNC",
            """  if (code == HTTP_CODE_OK || code == 201) {
    String resp = http.getString();
    http.end();
    feedSystemWatchdog();""",
            """  Serial.printf("[HTTP] Codigo=%d | Latencia=%lums\\n", code, (unsigned long)dt);
  if (code == HTTP_CODE_OK || code == 201) {
    String resp = http.getString();
    http.end();
    feedSystemWatchdog();
    Serial.printf("[INGEST] Persistido seq=%lu (HTTP %d)\\n",
                  (unsigned long)currentData.sample_seq, code);
    Serial.println("[SYNC] Sincronizacao concluida.");""",
        ),
        (
            "Log detalhado de erro HTTP sem expor chave",
            """  } else {
    http.end();
    feedSystemWatchdog();
    syncStats.failCount++;""",
            """  } else {
    String errBody = http.getString();
    if (errBody.length() > 160) errBody = errBody.substring(0, 160);
    http.end();
    feedSystemWatchdog();
    Serial.printf("[ERROR] Falha POST HTTP=%d | Detalhe=%s\\n", code, errBody.c_str());
    syncStats.failCount++;""",
        ),
    ]

    reports = [
        apply_patch(os.path.join("firmware", "atalaia3_saas", "Config.h"), config_patches),
        apply_patch(os.path.join("firmware", "atalaia3_saas", "SaaSClient.cpp"), saas_client_patches),
    ]

    print("\nRELATORIO DE INJECAO:")
    for r in reports:
        print(f" - {r['file']} => {r['status']} (aplicadas: {r['applied']})")
        if "sha_before" in r:
            print(f"   SHA256: {r['sha_before']} -> {r['sha_after']}")
        for m in r["messages"]:
            print(f"   {m}")

    if any(r["status"] == "UPDATED" for r in reports):
        print(f"\nBackups salvos em: {BACKUP_DIR}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
