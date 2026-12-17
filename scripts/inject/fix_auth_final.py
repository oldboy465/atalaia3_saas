import os
import shutil
import subprocess
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "authfinal_" + datetime.now().strftime("%Y%m%d_%H%M%S"))


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)


def backup_and_save(rel_path: str, content: str) -> None:
    full = os.path.join(ROOT, rel_path)
    dst = os.path.join(BACKUP_DIR, rel_path)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(full, dst)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main() -> int:
    # 1. Corrige app.js: atualiza a UI direto no login sem deixar checkAuth() resetar isAdmin
    app_rel = os.path.join("saas_vercel", "public", "app.js")
    app_path = os.path.join(ROOT, app_rel)
    with open(app_path, "r", encoding="utf-8") as f:
        app_src = f.read()

    old_block = """    isAdmin = true;
    toast('Autenticado com sucesso!');
    checkAuth();"""

    new_block = """    isAdmin = true;
    const b = document.getElementById('authBadge');
    if (b) { b.textContent = 'ADMIN AUTENTICADO'; b.style.color = '#10b981'; }
    document.getElementById('btnLogin').style.display = 'none';
    document.getElementById('btnLogout').style.display = 'inline-block';
    document.getElementById('adminPass').style.display = 'none';
    toast('Autenticado com sucesso!');"""

    if old_block in app_src:
        app_src = app_src.replace(old_block, new_block, 1)
        backup_and_save(app_rel, app_src)
        print("[OK] app.js atualizado: doLogin() nao e mais sobrescrito por checkAuth().")
    else:
        print("[AVISO] Bloco exato nao encontrado em app.js — pulando.")

    # 2. Garante que lib/security.js tambem aceite Authorization: Bearer no verifyAdminSession
    sec_rel = os.path.join("saas_vercel", "lib", "security.js")
    sec_path = os.path.join(ROOT, sec_rel)
    with open(sec_path, "r", encoding="utf-8") as f:
        sec_src = f.read()

    if "req.headers?.authorization" not in sec_src and "req.headers['authorization']" not in sec_src:
        anchor = "export function verifyAdminSession(req) {"
        if anchor in sec_src:
            inject_bearer = """export function verifyAdminSession(req) {
  const authHeader = req?.headers?.authorization || req?.headers?.Authorization || '';
  if (typeof authHeader === 'string' && authHeader.startsWith('Bearer ')) {
    const bearerTok = authHeader.slice(7).trim();
    if (bearerTok) {
      req.headers.cookie = (req.headers.cookie ? req.headers.cookie + '; ' : '') + `a3_session=${bearerTok}`;
    }
  }"""
            sec_src = sec_src.replace(anchor, inject_bearer, 1)
            backup_and_save(sec_rel, sec_src)
            print("[OK] lib/security.js atualizado para aceitar Authorization: Bearer.")
        else:
            print("[AVISO] Assinatura verifyAdminSession nao encontrada em lib/security.js.")
    else:
        print("[IDEMPOTENTE] lib/security.js ja le Authorization: Bearer.")

    # 3. Commit e Push
    run(["git", "add", "saas_vercel/public/app.js", "saas_vercel/lib/security.js", "scripts/inject/fix_auth_final.py"])
    c = run(["git", "commit", "-m", "fix(auth): impede checkAuth de resetar isAdmin e aceita Bearer no security.js"])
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
