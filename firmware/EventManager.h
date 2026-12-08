#ifndef EVENT_MANAGER_H
#define EVENT_MANAGER_H

#include "Config.h"

// ============================================================================
// SISTEMA ESTRUTURADO DE EVENTOS, AUDITORIA E TELEMETRIA DE ALARMES
// ============================================================================
struct StructuredEvent {
  uint32_t id;
  uint32_t sessionId;
  uint32_t unixTs;
  uint32_t uptimeSec;
  uint8_t  category;        // EventCategory
  uint8_t  severity;        // 0 = INFO, 1 = AVISO, 2 = ALERTA, 3 = CRITICO
  char     source[16];
  char     prevState[24];
  char     nextState[24];
  char     description[112];
};

struct MotionStats {
  uint32_t totalEvents;
  uint32_t repeatedEvents;
  uint32_t activeDurationSec;
  uint32_t lastEventStartUptime;
  uint32_t lastEventDurationSec;
  bool     currentlyActive;
};

void initEventManager();
void logSystemEvent(EventCategory cat, uint8_t severity, const String& desc,
                    const String& source = "SYSTEM",
                    const String& prevSt = "", const String& nextSt = "");

const char* getEventCategoryName(EventCategory cat);
const char* getEventSeverityName(uint8_t sev);

int getEventsCount();
int queryEvents(StructuredEvent* outBuf, int maxItems, int filterCategory = -1, uint32_t maxAgeSec = 0);
uint32_t getCategoryEventCounter(EventCategory cat);
void clearAllEvents();

void recordMotionStart(uint32_t uptimeSec, bool isRepeated);
void recordMotionEnd(uint32_t uptimeSec, uint32_t durationSec);
MotionStats getMotionStats();

#endif // EVENT_MANAGER_H
