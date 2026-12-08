import os

BASE = r"C:\Users\Cliente\Desktop\ESP32\atalaia3_saas_v6\firmware"

SEC_H = r'''#ifndef SECURITY_MANAGER_H
#define SECURITY_MANAGER_H

#include "Config.h"

struct RuntimeSecrets {
  char saasEndpoint[160];
  char saasApiKey[96];
  char adminPassword[40];
  bool isProvisioned;
};

void initSecurityManager();
bool loadSecretsFromFlash();
bool saveSecretsToFlash();
const RuntimeSecrets& getRuntimeSecrets();

void processSerialProvisioning();
bool updateAdminPassword(const String& currentPass, const String& newPass);
bool updateSaasCredentials(const String& endpointUrl, const String& apiKey);

bool attemptWebLogin(const String& password, const String& clientIp, String& outToken);
bool validateWebSession(const String& token, const String& clientIp);
void revokeWebSession(const String& token);
void revokeAllWebSessions();
bool isClientRateLimited(const String& clientIp);

bool isSafeFilename(const String& name);
String sanitizeTextInput(const String& raw, size_t maxLen = 64);

#endif
'''

SEC_CPP = r'''#include "SecurityManager.h"
#include "EventManager.h"
#include <LittleFS.h>
#include <ArduinoJson.h>

static RuntimeSecrets secrets;

struct WebSessionSlot {
  bool          active;
  char          token[33];
  char          clientIp[24];
  unsigned long expiresAtMs;
};

struct LoginAttemptSlot {
  char          clientIp[24];
  uint8_t       failCount;
  unsigned long lockedUntilMs;
};

static WebSessionSlot   sessions[MAX_WEB_SESSIONS];
static LoginAttemptSlot attempts[6];

static void generateRandomHexToken(char* outBuf33) {
  const char hex[] = "0123456789abcdef";
  for (int i = 0; i < 32; i += 8) {
    uint32_t r = esp_random();
    for (int j = 0; j < 8; j++) {
      outBuf33[i + j] = hex[(r >> (j * 4)) & 0x0F];
    }
  }
  outBuf33[32] = '\0';
}

static void refreshProvisionedFlag() {
  bool hasUrl = (strncmp(secrets.saasEndpoint, "http", 4) == 0 &&
                 strstr(secrets.saasEndpoint, "seu-projeto") == nullptr);
  bool hasKey = (strlen(secrets.saasApiKey) >= 16 &&
                 strcmp(secrets.saasApiKey, SAAS_API_KEY_DEFAULT) != 0);
  secrets.isProvisioned = (hasUrl && hasKey);
}

static void applyHardcodedDefaults() {
  strlcpy(secrets.saasEndpoint, SAAS_INGEST_URL_DEFAULT, sizeof(secrets.saasEndpoint));
  strlcpy(secrets.saasApiKey, SAAS_API_KEY_DEFAULT, sizeof(secrets.saasApiKey));
  strlcpy(secrets.adminPassword, WEB_ADMIN_PASSWORD_DEFAULT, sizeof(secrets.adminPassword));
  refreshProvisionedFlag();
}

void initSecurityManager() {
  memset(&secrets, 0, sizeof(RuntimeSecrets));
  memset(sessions, 0, sizeof(sessions));
  memset(attempts, 0, sizeof(attempts));

  applyHardcodedDefaults();

  if (loadSecretsFromFlash()) {
    logSystemEvent(EVT_SECURITY, 0, "Credenciais SaaS carregadas da Flash.", "SECURITY");
  } else {
    logSystemEvent(EVT_SECURITY, 1, "Aguardando provisionamento SaaS (PROV_SAAS).", "SECURITY");
  }
}

bool loadSecretsFromFlash() {
  if (!LittleFS.exists(FILE_SECRETS)) return false;

  File f = LittleFS.open(FILE_SECRETS, "r");
  if (!f) return false;

  JsonDocument doc;
  DeserializationError err = deserializeJson(doc, f);
  f.close();
  if (err) return false;

  const char* ep   = doc["saas_endpoint"] | "";
  const char* key  = doc["saas_api_key"] | "";
  const char* pass = doc["admin_password"] | "";

  if (strlen(ep) > 8)    strlcpy(secrets.saasEndpoint, ep, sizeof(secrets.saasEndpoint));
  if (strlen(key) >= 8)  strlcpy(secrets.saasApiKey, key, sizeof(secrets.saasApiKey));
  if (strlen(pass) >= 6) strlcpy(secrets.adminPassword, pass, sizeof(secrets.adminPassword));

  refreshProvisionedFlag();
  return secrets.isProvisioned;
}

bool saveSecretsToFlash() {
  JsonDocument doc;
  doc["saas_endpoint"]  = secrets.saasEndpoint;
  doc["saas_api_key"]   = secrets.saasApiKey;
  doc["admin_password"] = secrets.adminPassword;

  File f = LittleFS.open(FILE_SECRETS, "w");
  if (!f) return false;

  size_t written = serializeJson(doc, f);
  f.close();
  refreshProvisionedFlag();
  return (written > 0);
}

const RuntimeSecrets& getRuntimeSecrets() {
  return secrets;
}

void processSerialProvisioning() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;

  if (line.startsWith("PROV_SAAS ")) {
    int sp = line.indexOf(' ', 10);
    if (sp > 10) {
      String url = line.substring(10, sp);
      String key = line.substring(sp + 1);
      url.trim();
      key.trim();
      if (updateSaasCredentials(url, key)) {
        Serial.println("[SEC] Endpoint e API Key do SaaS gravados na Flash.");
      } else {
        Serial.println("[SEC] ERRO: URL ou API Key invalidos.");
      }
    }
  } else if (line.startsWith("PROV_PASS ")) {
    String newPass = line.substring(10);
    newPass.trim();
    if (newPass.length() >= 8 && newPass.length() < sizeof(secrets.adminPassword)) {
      strlcpy(secrets.adminPassword, newPass.c_str(), sizeof(secrets.adminPassword));
      saveSecretsToFlash();
      revokeAllWebSessions();
      Serial.println("[SEC] Nova senha administrativa salva.");
    } else {
      Serial.println("[SEC] ERRO: Senha deve ter entre 8 e 38 caracteres.");
    }
  } else if (line == "PROV_RESET_DEFAULTS") {
    applyHardcodedDefaults();
    saveSecretsToFlash();
    revokeAllWebSessions();
    Serial.println("[SEC] Credenciais restauradas.");
  } else if (line == "PROV_STATUS") {
    Serial.printf("[SEC] SaaS Provisionado: %s | Endpoint: %s | KeyLen: %u\n",
                  secrets.isProvisioned ? "SIM" : "NAO",
                  secrets.saasEndpoint,
                  (unsigned int)strlen(secrets.saasApiKey));
  }
}

bool updateAdminPassword(const String& currentPass, const String& newPass) {
  if (currentPass != String(secrets.adminPassword)) return false;
  if (newPass.length() < 8 || newPass.length() >= sizeof(secrets.adminPassword)) return false;
  strlcpy(secrets.adminPassword, newPass.c_str(), sizeof(secrets.adminPassword));
  bool ok = saveSecretsToFlash();
  if (ok) revokeAllWebSessions();
  return ok;
}

bool updateSaasCredentials(const String& endpointUrl, const String& apiKey) {
  if (!endpointUrl.startsWith("http://") && !endpointUrl.startsWith("https://")) return false;
  if (endpointUrl.length() >= sizeof(secrets.saasEndpoint)) return false;
  if (apiKey.length() < 16 || apiKey.length() >= sizeof(secrets.saasApiKey)) return false;

  strlcpy(secrets.saasEndpoint, endpointUrl.c_str(), sizeof(secrets.saasEndpoint));
  strlcpy(secrets.saasApiKey, apiKey.c_str(), sizeof(secrets.saasApiKey));
  bool ok = saveSecretsToFlash();
  if (ok) {
    logSystemEvent(EVT_SECURITY, 1, "Credenciais SaaS Vercel atualizadas.", "SECURITY");
  }
  return ok;
}

static LoginAttemptSlot* findOrCreateAttemptSlot(const String& clientIp) {
  int freeIdx = 0;
  for (int i = 0; i < 6; i++) {
    if (String(attempts[i].clientIp) == clientIp) return &attempts[i];
    if (attempts[i].clientIp[0] == '\0') freeIdx = i;
  }
  strlcpy(attempts[freeIdx].clientIp, clientIp.c_str(), sizeof(attempts[freeIdx].clientIp));
  attempts[freeIdx].failCount = 0;
  attempts[freeIdx].lockedUntilMs = 0;
  return &attempts[freeIdx];
}

bool isClientRateLimited(const String& clientIp) {
  unsigned long now = millis();
  for (int i = 0; i < 6; i++) {
    if (String(attempts[i].clientIp) == clientIp) {
      if (attempts[i].lockedUntilMs > now) return true;
      if (attempts[i].lockedUntilMs != 0 && now >= attempts[i].lockedUntilMs) {
        attempts[i].lockedUntilMs = 0;
        attempts[i].failCount = 0;
      }
    }
  }
  return false;
}

bool attemptWebLogin(const String& password, const String& clientIp, String& outToken) {
  if (isClientRateLimited(clientIp)) return false;
  LoginAttemptSlot* slot = findOrCreateAttemptSlot(clientIp);
  if (password != String(secrets.adminPassword)) {
    slot->failCount++;
    if (slot->failCount >= 5) slot->lockedUntilMs = millis() + 180000UL;
    return false;
  }
  slot->failCount = 0;
  slot->lockedUntilMs = 0;

  int targetIdx = 0;
  unsigned long oldestExp = 0xFFFFFFFFUL;
  unsigned long now = millis();
  for (int i = 0; i < MAX_WEB_SESSIONS; i++) {
    if (!sessions[i].active || now >= sessions[i].expiresAtMs) {
      targetIdx = i;
      break;
    }
    if (sessions[i].expiresAtMs < oldestExp) {
      oldestExp = sessions[i].expiresAtMs;
      targetIdx = i;
    }
  }

  generateRandomHexToken(sessions[targetIdx].token);
  strlcpy(sessions[targetIdx].clientIp, clientIp.c_str(), sizeof(sessions[targetIdx].clientIp));
  sessions[targetIdx].active = true;
  sessions[targetIdx].expiresAtMs = now + WEB_SESSION_TTL_MS;
  outToken = String(sessions[targetIdx].token);
  return true;
}

bool validateWebSession(const String& token, const String& clientIp) {
  (void)clientIp;
  if (token.length() != 32) return false;
  unsigned long now = millis();
  for (int i = 0; i < MAX_WEB_SESSIONS; i++) {
    if (sessions[i].active && token == String(sessions[i].token)) {
      if (now >= sessions[i].expiresAtMs) {
        sessions[i].active = false;
        return false;
      }
      sessions[i].expiresAtMs = now + WEB_SESSION_TTL_MS;
      return true;
    }
  }
  return false;
}

void revokeWebSession(const String& token) {
  for (int i = 0; i < MAX_WEB_SESSIONS; i++) {
    if (sessions[i].active && token == String(sessions[i].token)) {
      memset(&sessions[i], 0, sizeof(WebSessionSlot));
    }
  }
}

void revokeAllWebSessions() {
  memset(sessions, 0, sizeof(sessions));
}

bool isSafeFilename(const String& name) {
  if (name.length() == 0 || name.length() > 48) return false;
  if (name.indexOf("..") >= 0 || name.indexOf('/') >= 0 || name.indexOf('\\') >= 0) return false;
  for (size_t i = 0; i < name.length(); i++) {
    char c = name[i];
    if (!(isAlphaNumeric(c) || c == '_' || c == '-' || c == '.')) return false;
  }
  return true;
}

String sanitizeTextInput(const String& raw, size_t maxLen) {
  String out = "";
  size_t lim = min(raw.length(), maxLen);
  out.reserve(lim);
  for (size_t i = 0; i < lim; i++) {
    char c = raw[i];
    if (c >= 32 && c != '<' && c != '>' && c != '"' && c != '\'') out += c;
  }
  out.trim();
  return out;
}
'''

os.makedirs(BASE, exist_ok=True)
with open(os.path.join(BASE, "SecurityManager.h"), "w", encoding="utf-8") as f:
    f.write(SEC_H.lstrip("\n"))
with open(os.path.join(BASE, "SecurityManager.cpp"), "w", encoding="utf-8") as f:
    f.write(SEC_CPP.lstrip("\n"))

print("[OK] SecurityManager.h e SecurityManager.cpp gravados com sucesso.")