#ifndef DATA_ANALYTICS_H
#define DATA_ANALYTICS_H

#include "Config.h"

// ============================================================================
// MÓDULO DE ESTATÍSTICA DESCRITIVA, SÉRIES TEMPORAIS E ASSOCIAÇÃO
// ============================================================================

enum AnalyticsVariable {
  VAR_TEMPERATURE = 0,
  VAR_HUMIDITY    = 1,
  VAR_MQ135_RAW   = 2,
  VAR_MQ135_RATIO = 3,
  VAR_MQ135_EST   = 4,
  VAR_DEW_POINT   = 5,
  VAR_HEAT_INDEX  = 6,
  VAR_CPU_TEMP    = 7,
  VAR_MQ2_RAW     = 8,
  VAR_MQ2_RATIO   = 9,
  VAR_MQ2_EST     = 10,
  VAR_LDR_PCT     = 11,
  VAR_LDR_RAW     = 12
};

struct DescriptiveStats {
  bool     available;
  uint32_t totalObs;
  uint32_t validObs;
  uint32_t invalidObs;

  float    mean;
  float    median;
  float    mode;
  bool     hasMode;
  float    minVal;
  float    maxVal;
  float    rangeVal;

  float    sampleVariance;
  float    popVariance;
  float    sampleStdDev;
  float    popStdDev;
  float    coeffVariationPct;

  float    q1;
  float    q2;
  float    q3;
  float    iqr;

  float    p5;
  float    p10;
  float    p25;
  float    p50;
  float    p75;
  float    p90;
  float    p95;

  float    skewness;
  float    kurtosis;
  float    stdErrorMean;
  float    ci95Lower;
  float    ci95Upper;
};

struct TimeSeriesMetrics {
  bool     available;
  uint32_t windowSeconds;
  uint32_t sampleCount;

  float    lastDelta;
  float    lastPctChange;
  float    growthRatePerMin;
  float    firstDiffMean;
  float    secondDiffMean;
  float    movingAvg;
  float    ema;
  float    linearSlopePerMin;
  float    linearIntercept;
  float    acceleration;

  uint16_t peaksCount;
  uint16_t valleysCount;
  uint16_t abruptChangesCount;
  float    stabilityIndexPct;
  uint16_t anomaliesCount;

  const char* trendLabel;
};

struct AssociationMetrics {
  bool  available;
  int   pairsCount;
  float pearsonR;
  float spearmanRho;
  const char* strengthLabel;
};

struct EnvironmentalIndicators {
  bool  available;
  float avgTemp;
  float minTemp;
  float maxTemp;
  float avgHumidity;
  float thermalSensation;
  float comfortIndex;
  float dewPoint;
  float dewSpreadC;
  float thermalRateCMin;
  float stabilityPct;
  const char* comfortStatus;
  bool  condensationRisk;
};

struct Mq135Indicators {
  bool    available;
  int32_t rawAdc;
  float   voltagePin;
  float   rsKohm;
  float   rsR0Ratio;
  float   baselineRatio;
  float   deviationFromBaselinePct;
  float   ppmExperimentalEst;
  float   stabilityPct;
  const char* trendLabel;
  const char* calibrationQuality;
  bool    alertTriggered;
  bool    isCertifiedMeasurement;
};

DescriptiveStats computeDescriptiveStats(AnalyticsVariable var, uint32_t windowSeconds = 0);
TimeSeriesMetrics computeTimeSeriesMetrics(AnalyticsVariable var, uint32_t windowSeconds);
AssociationMetrics computeAssociation(AnalyticsVariable varX, AnalyticsVariable varY, uint32_t windowSeconds = 3600);
EnvironmentalIndicators computeEnvironmentalIndicators(uint32_t windowSeconds = 3600);
Mq135Indicators computeMq135Indicators(uint32_t windowSeconds = 3600);

String buildUnicodeSparkline(AnalyticsVariable var, uint32_t windowSeconds = 3600, int maxBars = 16);

#endif // DATA_ANALYTICS_H
