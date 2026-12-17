import os
import shutil
import subprocess
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "authtok_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
APP_REL = os.path.join("saas_vercel", "public", "app.js")


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def main() -> int:
    app_path = os.path.join(ROOT, APP_REL)
    if not os.path.isfile(app_path):
        print(f"[ERRO] Arquivo nao encontrado: {APP_REL}")
        return 1

    with open(app_path, "r", encoding="utf-8") as f:
        src = f.read()

    if "a3_admin_token" in src:
        print("[IDEMPOTENTE] app.js ja usa Bearer token.")
        return 0

    # 1. Adiciona variavel de token no topo
    old_top = "let isAdmin = false;"
    new_top = "let isAdmin = false;\nlet adminToken = sessionStorage.getItem('a3_admin_token') || '';"
    if old_top not in src:
        print("[ERRO] Ancora 1 nao encontrada em app.js")
        return 1
    src = src.replace(old_top, new_top, 1)

    # 2. Envia Bearer token no checkAuth()
    old_check = "const r = await fetch('/api/auth', { cache: 'no-store' });"
    new_check = (
        "const hdrs = {};\n"
        "    if (adminToken) hdrs['Authorization'] = 'Bearer ' + adminToken;\n"
        "    const r = await fetch('/api/auth', { headers: hdrs, cache: 'no-store' });"
    )
    if old_check not in src:
        print("[ERRO] Ancora 2 nao encontrada em app.js")
        return 1
    src = src.replace(old_check, new_check, 1)

    # 3. Salva token no doLogin()
    old_login = """  if (j.ok) {
    toast('Autenticado com sucesso!');
    checkAuth();
  }"""
    new_login = """  if (j.ok) {
    if (j.token) {
      adminToken = j.token;
      sessionStorage.setItem('a3_admin_token', adminToken);
    }
    isAdmin = true;
    toast('Autenticado com sucesso!');
    checkAuth();
  }"""
    if old_login not in src:
        print("[ERRO] Ancora 3 nao encontrada em app.js")
        return 1
    src = src.replace(old_login, new_login, 1)

    # 4. Limpa token no doLogout()
    old_logout = """  toast('Sessão encerrada.');
  checkAuth();"""
    new_logout = """  adminToken = '';
  sessionStorage.removeItem('a3_admin_token');
  isAdmin = false;
  toast('Sessão encerrada.');
  checkAuth();"""
    if old_logout not in src:
        print("[ERRO] Ancora 4 nao encontrada em app.js")
        return 1
    src = src.replace(old_logout, new_logout, 1)

    # 5. Envia Bearer token no sendCmd()
    old_cmd = """  const r = await fetch('/api/command', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ station_id: 'ATALAIA-03', payload })
  });"""
    new_cmd = """  const cmdHeaders = { 'Content-Type': 'application/json' };
  if (adminToken) cmdHeaders['Authorization'] = 'Bearer ' + adminToken;
  const r = await fetch('/api/command', {
    method: 'POST',
    headers: cmdHeaders,
    body: JSON.stringify({ station_id: 'ATALAIA-03', payload })
  });"""
    if old_cmd not in src:
        print("[ERRO] Ancora 5 nao encontrada em app.js")
        return 1
    src = src.replace(old_cmd, new_cmd, 1)

    dst = os.path.join(BACKUP_DIR, APP_REL)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(app_path, dst)

    with open(app_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)

    print(f"[OK] {APP_REL} atualizado com Bearer token (backup em {BACKUP_DIR}).")

    run(["git", "add", "saas_vercel/public/app.js", "scripts/inject/fix_auth_token.py"])
    c = run(["git", "commit", "-m", "fix(auth): persiste Bearer token no sessionStorage para checkAuth e command"])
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
