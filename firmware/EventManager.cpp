#include "EventManager.h"
#include "Storage.h"
#include <LittleFS.h>
#include <time.h>

static StructuredEvent eventRing[MAX_EVENT_LOGS];
static int      evtHead          = 0;
static int      evtCount         = 0;
static uint32_t nextEventId      = 1;
static uint32_t categoryCounters[13] = {0};

static MotionStats motionTelemetry = {0, 0, 0, 0, 0, false};

void initEventManager() {
  memset(eventRing, 0, sizeof(eventRing));
  memset(categoryCounters, 0, sizeof(categoryCounters));
  evtHead     = 0;
  evtCount    = 0;
  nextEventId = 1;
}

const char* getEventCategoryName(EventCategory cat) {
  switch (cat) {
    case EVT_BOOT:        return "BOOT";
    case EVT_SYSTEM:      return "SYSTEM";
    case EVT_SENSOR:      return "SENSOR";
    case EVT_MOTION:      return "MOTION";
    case EVT_ALARM:       return "ALARM";
    case EVT_AUDIO:       return "AUDIO";
    case EVT_LED:         return "LED";
    case EVT_WIFI:        return "WIFI";
    case EVT_TELEGRAM:    return "TELEGRAM";
    case EVT_STORAGE:     return "STORAGE";
    case EVT_EXPORT:      return "EXPORT";
    case EVT_SECURITY:    return "SECURITY";
    case EVT_DIAGNOSTICS: return "DIAGNOSTICS";
    default:              return "OTHER";
  }
}

const char* getEventSeverityName(uint8_t sev) {
  switch (sev) {
    case 3:  return "CRITICO";
    case 2:  return "ALERTA";
    case 1:  return "AVISO";
    default: return "INFO";
  }
}

void logSystemEvent(EventCategory cat, uint8_t severity, const String& desc,
                    const String& source, const String& prevSt, const String& nextSt) {
  StructuredEvent& e = eventRing[evtHead];
  e.id        = nextEventId++;
  e.sessionId = currentSessionId;
  e.uptimeSec = millis() / 1000UL;
  e.category  = (uint8_t)cat;
  e.severity  = severity;

  time_t nowEpoch = 0;
  if (ntpSynced) {
    time(&nowEpoch);
  }
  e.unixTs = (nowEpoch > 1700000000) ? (uint32_t)nowEpoch : 0;

  strlcpy(e.source,      source.c_str(), sizeof(e.source));
  strlcpy(e.prevState,   prevSt.c_str(), sizeof(e.prevState));
  strlcpy(e.nextState,   nextSt.c_str(), sizeof(e.nextState));
  strlcpy(e.description, desc.c_str(),   sizeof(e.description));

  if ((uint8_t)cat < 13) {
    categoryCounters[(uint8_t)cat]++;
  }

  evtHead = (evtHead + 1) % MAX_EVENT_LOGS;
  if (evtCount < MAX_EVENT_LOGS) {
    evtCount++;
  }

  Serial.printf("[EVT #%lu][%s][%s] %s\n",
                (unsigned long)e.id,
                getEventCategoryName(cat),
                getEventSeverityName(severity),
                e.description);
}

int getEventsCount() {
  return evtCount;
}

int queryEvents(StructuredEvent* outBuf, int maxItems, int filterCategory, uint32_t maxAgeSec) {
  if (!outBuf || maxItems <= 0 || evtCount == 0) return 0;

  uint32_t nowUp = millis() / 1000UL;
  int matched = 0;

  for (int i = 0; i < evtCount && matched < maxItems; i++) {
    int idx = (evtHead - 1 - i + MAX_EVENT_LOGS) % MAX_EVENT_LOGS;
    const StructuredEvent& item = eventRing[idx];

    if (filterCategory >= 0 && item.category != (uint8_t)filterCategory) {
      continue;
    }

    if (maxAgeSec > 0 && item.sessionId == currentSessionId) {
      if (nowUp >= item.uptimeSec && (nowUp - item.uptimeSec) > maxAgeSec) {
        continue;
      }
    }

    outBuf[matched++] = item;
  }

  return matched;
}

uint32_t getCategoryEventCounter(EventCategory cat) {
  if ((uint8_t)cat >= 13) return 0;
  return categoryCounters[(uint8_t)cat];
}

void clearAllEvents() {
  evtHead  = 0;
  evtCount = 0;
  memset(eventRing, 0, sizeof(eventRing));
  logSystemEvent(EVT_STORAGE, 1,
                 "Historico de eventos em memoria limpo pelo administrador.",
                 "STORAGE");
}

void recordMotionStart(uint32_t uptimeSec, bool isRepeated) {
  motionTelemetry.totalEvents++;
  if (isRepeated) motionTelemetry.repeatedEvents++;
  motionTelemetry.lastEventStartUptime = uptimeSec;
  motionTelemetry.currentlyActive      = true;
}

void recordMotionEnd(uint32_t uptimeSec, uint32_t durationSec) {
  (void)uptimeSec;
  motionTelemetry.currentlyActive      = false;
  motionTelemetry.lastEventDurationSec = durationSec;
  motionTelemetry.activeDurationSec   += durationSec;
}

MotionStats getMotionStats() {
  MotionStats st = motionTelemetry;
  if (st.currentlyActive) {
    uint32_t nowUp = millis() / 1000UL;
    if (nowUp >= st.lastEventStartUptime) {
      st.activeDurationSec += (nowUp - st.lastEventStartUptime);
    }
  }
  return st;
}
