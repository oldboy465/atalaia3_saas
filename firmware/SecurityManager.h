#ifndef SECURITY_MANAGER_H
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
