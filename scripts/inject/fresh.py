import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INJECT_SCRIPT = os.path.join(ROOT, "scripts", "inject", "inject.py")

FILES_TO_STAGE = [
    "firmware/atalaia3_saas/Config.h",
    "firmware/atalaia3_saas/SaaSClient.cpp",
    "scripts/inject/inject.py",
    "scripts/fresh.py",
]


def run(cmd: list[str], cwd: str = ROOT, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=check)


def main() -> int:
    print("====================================================")
    print("ATALAIA 3 — FRESH UPDATE")
    print("RECUPERACAO FUNCIONAL V6")
    print("====================================================")

    print("[01] Verificacao do ambiente")
    required = [
        "firmware/atalaia3_saas/atalaia3_saas.ino",
        "firmware/atalaia3_saas/Config.h",
        "firmware/atalaia3_saas/SaaSClient.cpp",
        "saas_vercel/vercel.json",
    ]
    for rel in required:
        if not os.path.isfile(os.path.join(ROOT, rel)):
            print(f"[ERRO] Arquivo obrigatorio ausente: {rel}")
            return 1

    print("[02] Verificacao do Git")
    git_status = run(["git", "status", "--short"])
    if git_status.returncode != 0:
        print("[ERRO] Repositorio Git nao encontrado ou invalido.")
        return 1

    print("[03] Injecao das correcoes")
    inj = run([sys.executable, INJECT_SCRIPT])
    print(inj.stdout)
    if inj.returncode != 0:
        print(inj.stderr)
        print("STATUS FINAL: REPROVADO (falha na injecao)")
        return 1

    print("[04] Validacao de sintaxe Python")
    for py_rel in ["scripts/inject/inject.py", "scripts/fresh.py"]:
        chk = run([sys.executable, "-m", "py_compile", os.path.join(ROOT, py_rel)])
        if chk.returncode != 0:
            print(f"[ERRO] Falha de sintaxe em {py_rel}:\n{chk.stderr}")
            return 1

    print("[05] Validacao de sintaxe JavaScript (quando node disponivel)")
    if shutil.which("node"):
        for js_rel in [
            "saas_vercel/api/ingest.js",
            "saas_vercel/api/telemetry.js",
            "saas_vercel/api/auth.js",
            "saas_vercel/public/app.js",
        ]:
            js_path = os.path.join(ROOT, js_rel)
            if os.path.isfile(js_path):
                chk = run(["node", "--check", js_path])
                if chk.returncode != 0:
                    print(f"[ERRO] Falha de sintaxe JS em {js_rel}:\n{chk.stderr}")
                    return 1
    else:
        print("   [AVISO] node nao encontrado no PATH — verificacao JS ignorada.")

    print("[06] Validacao do firmware (quando arduino-cli disponivel)")
    if shutil.which("arduino-cli"):
        sketch = os.path.join(ROOT, "firmware", "atalaia3_saas")
        comp = run([
            "arduino-cli", "compile",
            "--fqbn", "esp32:esp32:esp32:PartitionScheme=huge_app",
            sketch,
        ])
        if comp.returncode != 0:
            print(f"[ERRO] Falha na compilacao do firmware:\n{comp.stderr}")
            print("STATUS FINAL: REPROVADO (compilacao falhou; push cancelado)")
            return 1
        print("   Compilacao do firmware concluida com sucesso.")
    else:
        print("   [AVISO] arduino-cli nao encontrado — compile e grave via Arduino IDE.")

    print("[07] Git add (apenas arquivos da correcao)")
    existing_to_stage = [f for f in FILES_TO_STAGE if os.path.isfile(os.path.join(ROOT, f))]
    run(["git", "add"] + existing_to_stage)

    diff = run(["git", "diff", "--cached", "--stat"])
    if not diff.stdout.strip():
        print("Nenhuma alteracao nova para commit.")
        print("STATUS FINAL: APROVADO (sem alteracoes pendentes)")
        return 0

    print("[08] Git commit")
    c = run(["git", "commit", "-m", "fix(recovery): logs SaaS, timeout HTTP 8s e senha admin local"])
    if c.returncode != 0:
        print(f"[ERRO] Falha no commit:\n{c.stderr}")
        return 1

    print("[09] Git push origin main")
    p = run(["git", "push", "origin", "main"])
    if p.returncode != 0:
        print(f"[ERRO] Falha no push:\n{p.stderr}")
        print("STATUS FINAL: REPROVADO (push falhou)")
        return 1

    print("[10] Resultado da atualizacao")
    print("Push concluido. O deploy no Vercel depende da integracao automatica com o branch main.")
    print("IMPORTANTE: A gravacao fisica do firmware no ESP32 deve ser feita separadamente.")
    print("STATUS FINAL: APROVADO (publicado no GitHub)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
