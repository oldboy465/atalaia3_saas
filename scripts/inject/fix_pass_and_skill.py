import os
import shutil
from datetime import datetime

ROOT = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6"
BACKUP_DIR = os.path.join(ROOT, "scripts", "backups", "pass_" + datetime.now().strftime("%Y%m%d_%H%M%S"))

def patch_file(rel_path: str, replacements: list[tuple[str, str]]):
    full = os.path.join(ROOT, rel_path)
    if not os.path.isfile(full):
        print(f"[PULADO] Nao encontrado: {rel_path}")
        return
    with open(full, "r", encoding="utf-8") as f:
        orig = f.read()
    upd = orig
    count = 0
    for old, new in replacements:
        if old in upd:
            upd = upd.replace(old, new)
            count += 1
    if count > 0:
        dst = os.path.join(BACKUP_DIR, rel_path)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(full, dst)
        with open(full, "w", encoding="utf-8", newline="\n") as f:
            f.write(upd)
        print(f"[OK] {rel_path} ({count} substituicoes)")
    else:
        print(f"[IGUAL] {rel_path} (nada para trocar)")

def main():
    patch_file("SKILL.md", [
        ("TroqueEstaSenha@2026", "465465"),
        ("undertaker465", "465465"),
    ])
    patch_file(os.path.join("firmware", "atalaia3_saas", "Config.h"), [
        ('#define WEB_ADMIN_PASSWORD_DEFAULT   "TroqueEstaSenha@2026"', '#define WEB_ADMIN_PASSWORD_DEFAULT   "465465"'),
        ('#define WEB_ADMIN_PASSWORD_DEFAULT   "undertaker"', '#define WEB_ADMIN_PASSWORD_DEFAULT   "465465"'),
    ])
    # Permite senha de 6+ caracteres (465465 tem 6 digitos)
    patch_file(os.path.join("firmware", "atalaia3_saas", "SecurityManager.cpp"), [
        ("if (newPass.length() >= 8 && newPass.length() < sizeof(secrets.adminPassword))",
         "if (newPass.length() >= 6 && newPass.length() < sizeof(secrets.adminPassword))"),
        ("if (newPass.length() < 8 || newPass.length() >= sizeof(secrets.adminPassword)) return false;",
         "if (newPass.length() < 6 || newPass.length() >= sizeof(secrets.adminPassword)) return false;"),
        ("ERRO: Senha deve ter entre 8 e 38 caracteres.",
         "ERRO: Senha deve ter entre 6 e 38 caracteres."),
    ])
    print("Concluido.")

if __name__ == "__main__":
    main()
