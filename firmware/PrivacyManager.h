#ifndef PRIVACY_MANAGER_H
#define PRIVACY_MANAGER_H

#include "Config.h"

// ============================================================================
// GERENCIAMENTO DE PRIVACIDADE E SANITIZAÇÃO DE RELATÓRIOS (TELEGRAM & WEB)
// ============================================================================

void setPrivacyMode(PrivacyMode mode);
PrivacyMode getPrivacyMode();
const char* getPrivacyModeLabel(PrivacyMode mode);

void setPrivacyShowIp(bool show);
void setPrivacyShowLocation(bool show);
void setPrivacyShowWifi(bool show);

bool canExposeIp();
bool canExposeLocation();
bool canExposeWifiDetails();
bool canExposeInfrastructure();

String formatProtectedIp(const String& realIp);
String formatProtectedMac(const String& realMac);
String formatProtectedSsid(const String& realSsid);
String formatProtectedCoords(const String& lat, const String& lon);
String formatProtectedLocationName(const String& cityRegion);

#endif // PRIVACY_MANAGER_H
