#ifndef SAAS_CLIENT_H
#define SAAS_CLIENT_H

#include "Config.h"

struct SaaSSyncStats {
  uint32_t sentCount;
  uint32_t failCount;
  uint32_t commandsExecuted;
  uint32_t lastLatencyMs;
  unsigned long lastSuccessMs;
  bool     cloudOnline;
  int      lastHttpCode;
};

void initSaaSClient();
void updateSaaSSyncNonBlocking();
bool pushTelemetryToSaaSNow(bool urgentAlert = false);
const SaaSSyncStats& getSaaSSyncStats();

#endif
