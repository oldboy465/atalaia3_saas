import os
import shutil

SRC = r"C:\Users\Cliente\Desktop\ESP32\ATALAIA3"
DST = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware"

FILES_TO_COPY = [
    "Actuators.h", "Actuators.cpp",
    "AtalaiaModel.h",
    "DataAnalytics.h", "DataAnalytics.cpp",
    "DataExporter.h", "DataExporter.cpp",
    "Diagnostics.h", "Diagnostics.cpp",
    "EventManager.h", "EventManager.cpp",
    "LocationManager.h", "LocationManager.cpp",
    "NetworkManager.h",
    "PrivacyManager.h", "PrivacyManager.cpp",
    "ReportManager.h", "ReportManager.cpp",
    "Sensors.h", "Sensors.cpp",
    "Storage.h", "Storage.cpp",
    "WebInterface.h",
]

DATA_FILES = ["index.html", "app.js", "style.css"]

def main():
    if not os.path.isdir(SRC):
        raise FileNotFoundError(f"Pasta origem nao encontrada: {SRC}")
    os.makedirs(os.path.join(DST, "data"), exist_ok=True)

    copied = 0
    for f in FILES_TO_COPY:
        s_path = os.path.join(SRC, f)
        d_path = os.path.join(DST, f)
        if os.path.exists(s_path):
            shutil.copy2(s_path, d_path)
            copied += 1
        else:
            print(f"[AVISO] Ausente na origem: {f}")

    for df in DATA_FILES:
        s_path = os.path.join(SRC, "data", df)
        d_path = os.path.join(DST, "data", df)
        if os.path.exists(s_path):
            shutil.copy2(s_path, d_path)
            copied += 1

    print(f"[OK] {copied} arquivos base migrados de ATALAIA3 para firmware/ (Telegram removido).")

if __name__ == "__main__":
    main()