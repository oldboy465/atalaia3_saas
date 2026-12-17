import os
import shutil
import subprocess
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "cmdaction_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
CMD_REL = os.path.join("saas_vercel", "api", "command.js")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def main() -> int:
    cmd_path = os.path.join(ROOT, CMD_REL)
    if not os.path.isfile(cmd_path):
        print(f"[ERRO] Arquivo nao encontrado: {CMD_REL}")
        return 1

    with open(cmd_path, "r", encoding="utf-8") as f:
        src = f.read()

    old_sql = """    const inserted = await sql`
      INSERT INTO device_commands (station_id, payload, status)
      VALUES (${stationId}, ${JSON.stringify(payload)}::jsonb, 'PENDING')
      RETURNING id, created_at
    `;"""

    new_sql = """    const inserted = await sql`
      INSERT INTO device_commands (station_id, action, payload, status)
      VALUES (${stationId}, ${action}, ${JSON.stringify(payload)}::jsonb, 'PENDING')
      RETURNING id, created_at
    `;"""

    if new_sql in src:
        print("[IDEMPOTENTE] command.js ja inclui a coluna action no INSERT.")
        return 0

    if old_sql not in src:
        print("[ERRO] Ancora nao encontrada em command.js")
        return 1

    dst = os.path.join(BACKUP_DIR, CMD_REL)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(cmd_path, dst)

    with open(cmd_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(src.replace(old_sql, new_sql, 1))

    print(f"[OK] {CMD_REL} atualizado (backup em {BACKUP_DIR}).")

    run(["git", "add", "saas_vercel/api/command.js", "scripts/inject/fix_command_action.py"])
    c = run(["git", "commit", "-m", "fix(command): inclui coluna obrigatoria action no INSERT de device_commands"])
    if c.returncode != 0:
        print("[ERRO] Falha no commit:\n", c.stderr)
        return 1

    p = run(["git", "push", "origin", "main"])
    if p.returncode != 0:
        print("[ERRO] Falha no push:\n", p.stderr)
        return 1

    print("[OK] Git push concluido! Aguarde ~20s pelo deploy da Vercel.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
