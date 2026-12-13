#ifndef LOCATION_MANAGER_H
#define LOCATION_MANAGER_H

#include "Config.h"

// ============================================================================
// GEOLOCALIZAÇÃO APROXIMADA VIA IP + GEOCODIFICAÇÃO REVERSA (SEM GPS)
// ============================================================================

struct GeoLocationData {
  bool          hasValidFix;
  bool          isStale;
  char          country[40];
  char          region[40];
  char          city[48];
  char          placeName[80];
  char          timezone[40];
  char          method[32];
  char          accuracyLabel[32];
  char          lastUpdateText[40];
  float         latitude;
  float         longitude;
  char          source[40];
  uint32_t      lastUpdateUnix;
  unsigned long lastUpdateMillis;
};

void initLocationManager();
void updateLocationNonBlocking();
bool forceLocationLookupNow();
const GeoLocationData& getLocationData();
uint32_t getLocationAgeSeconds();

#endif // LOCATION_MANAGER_H
