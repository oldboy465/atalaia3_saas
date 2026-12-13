import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OFFLINE1 = os.path.join(HERE, "offline1.py")


def main():
    assert os.path.exists(OFFLINE1), f"[ERRO] offline1.py nao encontrado em: {OFFLINE1}"

    with open(OFFLINE1, "r", encoding="utf-8") as f:
        code = f.read()

    # 1. Garante pedido imediato e ciclo automatico continuo ao conectar a USB
    old_open_block = (
        "        toast('ESP32 conectado via USB!');\n"
        "        appendLog(`[USB] Porta serial aberta a ${baud} bps.`);\n"
        "        setTimeout(() => sendSerialCmd('GET_TELEMETRY'), 400);"
    )
    new_open_block = (
        "        toast('ESP32 conectado via USB! Coleta automatica ativa.');\n"
        "        appendLog(`[USB] Porta serial aberta a ${baud} bps. Modo automatico ativo.`);\n"
        "        setTimeout(() => sendSerialCmd('GET_TELEMETRY'), 350);\n"
        "        if (window._usbAutoPoll) clearInterval(window._usbAutoPoll);\n"
        "        window._usbAutoPoll = setInterval(() => {\n"
        "          if (state.connected) sendSerialCmd('GET_TELEMETRY');\n"
        "        }, 5000);"
    )

    if old_open_block in code:
        code = code.replace(old_open_block, new_open_block, 1)
    else:
        anchor_open = "        appendLog(`[USB] Porta serial aberta a ${baud} bps.`);"
        assert anchor_open in code, "[ERRO] Ponto de abertura da USB nao encontrado em offline1.py"
        code = code.replace(anchor_open, new_open_block, 1)

    # 2. Limpa o intervalo automatico ao desconectar a USB
    old_disc = "      state.connected = false;"
    new_disc = (
        "      state.connected = false;\n"
        "      if (window._usbAutoPoll) { clearInterval(window._usbAutoPoll); window._usbAutoPoll = null; }"
    )
    assert old_disc in code, "[ERRO] Ponto de desconexao da USB nao encontrado em offline1.py"
    if "window._usbAutoPoll" not in code.split(old_disc, 1)[1][:160]:
        code = code.replace(old_disc, new_disc, 1)

    # 3. Marca versao v6.5 rev2 no titulo visivel do painel offline
    code = code.replace("OFFLINE USB + LOCAL v6.5", "OFFLINE USB AUTO v6.5.2", 1)
    code = code.replace("OFFLINE USB ANALYTICS v6.4", "OFFLINE USB AUTO v6.5.2", 1)

    with open(OFFLINE1, "w", encoding="utf-8") as f:
        f.write(code)
    print(f"[OK] {OFFLINE1} atualizado para leitura automatica continua via USB.")

    # Executa offline1.py para gerar a versao corrigida do HTML
    res = subprocess.run([sys.executable, OFFLINE1], cwd=HERE, text=True, capture_output=True)
    if res.stdout.strip():
        print(res.stdout.strip())
    if res.returncode != 0:
        print("[ERRO ao executar offline1.py]:", res.stderr)
        sys.exit(res.returncode)

    print("[CONCLUIDO] Segunda versao corrigida gerada com sucesso.")


if __name__ == "__main__":
    main()