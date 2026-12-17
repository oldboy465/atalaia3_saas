import os
import shutil
import subprocess
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "auth_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
AUTH_REL = os.path.join("saas_vercel", "api", "auth.js")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def main() -> int:
    auth_path = os.path.join(ROOT, AUTH_REL)
    if not os.path.isfile(auth_path):
        print(f"[ERRO] Arquivo nao encontrado: {AUTH_REL}")
        return 1

    with open(auth_path, "r", encoding="utf-8") as f:
        src = f.read()

    old_line = "return res.status(200).json({ ok: true, authenticated: verifyAdminSession(req) });"
    new_line = (
        "const session = verifyAdminSession(req);\n"
        "    return res.status(200).json({ ok: true, authenticated: Boolean(session && session.valid) });"
    )

    if new_line in src:
        print("[IDEMPOTENTE] auth.js ja estava corrigido.")
        return 0

    if old_line not in src:
        print("[ERRO] Ancora nao encontrada em auth.js.")
        return 1

    dst = os.path.join(BACKUP_DIR, AUTH_REL)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(auth_path, dst)

    with open(auth_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(src.replace(old_line, new_line, 1))

    print(f"[OK] {AUTH_REL} corrigido (backup em {BACKUP_DIR}).")

    run(["git", "add", "saas_vercel/api/auth.js", "scripts/inject/fix_auth_bug.py"])
    c = run(["git", "commit", "-m", "fix(auth): corrige retorno booleano de authenticated no GET /api/auth"])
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
