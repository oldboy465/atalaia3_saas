#include "PrivacyManager.h"
#include "EventManager.h"

void setPrivacyMode(PrivacyMode mode) {
  sysCfg.privacyMode = (uint8_t)mode;
  switch (mode) {
    case PRIVACY_PUBLIC:
    case PRIVACY_DEMO:
      sysCfg.privacyShowIp       = false;
      sysCfg.privacyShowLocation = false;
      sysCfg.privacyShowWifi     = false;
      break;
    case PRIVACY_TECHNICAL:
      sysCfg.privacyShowIp       = false;
      sysCfg.privacyShowLocation = true;
      sysCfg.privacyShowWifi     = true;
      break;
    case PRIVACY_ADMIN:
      sysCfg.privacyShowIp       = true;
      sysCfg.privacyShowLocation = true;
      sysCfg.privacyShowWifi     = true;
      break;
  }
  logSystemEvent(EVT_SECURITY, 0,
                 String("Modo de privacidade alterado para: ") + getPrivacyModeLabel(mode),
                 "PRIVACY");
}

PrivacyMode getPrivacyMode() {
  return (PrivacyMode)sysCfg.privacyMode;
}

const char* getPrivacyModeLabel(PrivacyMode mode) {
  switch (mode) {
    case PRIVACY_PUBLIC:    return "PUBLICO";
    case PRIVACY_DEMO:      return "DEMONSTRACAO";
    case PRIVACY_TECHNICAL: return "TECNICO";
    case PRIVACY_ADMIN:     return "ADMINISTRATIVO";
    default:                return "RESTRITO";
  }
}

void setPrivacyShowIp(bool show) {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) {
    sysCfg.privacyMode = PRIVACY_TECHNICAL;
  }
  sysCfg.privacyShowIp = show;
}

void setPrivacyShowLocation(bool show) {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) {
    sysCfg.privacyMode = PRIVACY_TECHNICAL;
  }
  sysCfg.privacyShowLocation = show;
}

void setPrivacyShowWifi(bool show) {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) {
    sysCfg.privacyMode = PRIVACY_TECHNICAL;
  }
  sysCfg.privacyShowWifi = show;
}

bool canExposeIp() {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) return false;
  return sysCfg.privacyShowIp;
}

bool canExposeLocation() {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) return false;
  return sysCfg.privacyShowLocation;
}

bool canExposeWifiDetails() {
  if (sysCfg.privacyMode == PRIVACY_PUBLIC || sysCfg.privacyMode == PRIVACY_DEMO) return false;
  return sysCfg.privacyShowWifi;
}

bool canExposeInfrastructure() {
  return (sysCfg.privacyMode == PRIVACY_ADMIN);
}

String formatProtectedIp(const String& realIp) {
  if (!canExposeIp()) return "[OCULTO - PRIVACIDADE]";
  return realIp;
}

String formatProtectedMac(const String& realMac) {
  if (!canExposeInfrastructure()) return "[OCULTO - PRIVACIDADE]";
  return realMac;
}

String formatProtectedSsid(const String& realSsid) {
  if (!canExposeWifiDetails()) return "[REDE OCULTA]";
  return realSsid.length() > 0 ? realSsid : "N/A";
}

String formatProtectedCoords(const String& lat, const String& lon) {
  if (!canExposeLocation()) return "[COORDENADAS OCULTAS]";
  return lat + ", " + lon;
}

String formatProtectedLocationName(const String& cityRegion) {
  if (!canExposeLocation()) return "[LOCALIZACAO OCULTA - MODO PRIVADO]";
  return cityRegion;
}
