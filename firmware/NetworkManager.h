#ifndef NETWORK_MANAGER_H
#define NETWORK_MANAGER_H

#include "Config.h"
#include <ESPmDNS.h>
#include <time.h>

// ============================================================================
// GERENCIAMENTO DE REDE (SOFTAP 'atalaia3' + STA SIMULTÂNEO), NTP E TELEMETRIA REMOTA
// ============================================================================

struct ScannedWifiNetwork {
  char    ssid[33];
  int8_t  rssi;
  uint8_t channel;
  bool    isOpen;
  char    authLabel[16];
};

struct NetAttemptRecord {
  char          ssid[33];
  bool          success;
  uint32_t      uptimeSec;
  char          reason[48];
};

void initNetworkManager();
void updateNetworkNonBlocking();

int startWifiScanBlocking();
int getScannedNetworksCount();
bool getScannedNetwork(int index, ScannedWifiNetwork& out);
bool connectToWifiNetwork(const String& ssid, const String& password, bool saveCreds = true);
bool forgetWifiNetwork(const String& ssid);
int getNetAttemptHistory(NetAttemptRecord* outList, int maxItems);

void syncTimeWithNtpNow();
bool isInternetAvailable();
String formatCurrentDateTimeOrUptime();
void postTelemetryIfConfigured();

#endif // NETWORK_MANAGER_H
