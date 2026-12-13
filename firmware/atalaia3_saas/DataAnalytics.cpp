#include "DataAnalytics.h"
#include "Storage.h"
#include "Sensors.h"
#include <math.h>
#include <stdlib.h>

static const int MAX_ANALYTICS_BUF = 180;

static float extractVariableValue(const SensorData& s, AnalyticsVariable var) {
  switch (var) {
    case VAR_TEMPERATURE: return s.temperature;
    case VAR_HUMIDITY:    return s.humidity;
    case VAR_MQ135_RAW:   return (float)s.mq135_raw;
    case VAR_MQ135_RATIO: return s.mq135_ratio;
    case VAR_MQ135_EST:   return s.mq135_ppm_est;
    case VAR_DEW_POINT:   return s.dew_point;
    case VAR_HEAT_INDEX:  return s.heat_index;
    case VAR_CPU_TEMP:    return s.cpu_temp;
    case VAR_MQ2_RAW:     return (float)s.mq2_raw;
    case VAR_MQ2_RATIO:   return s.mq2_ratio;
    case VAR_MQ2_EST:     return s.mq2_ppm_est;
    case VAR_LDR_PCT:     return s.ldr_pct;
    case VAR_LDR_RAW:     return (float)s.ldr_raw;
    default:              return s.temperature;
  }
}

static bool isSampleValidForVar(const SensorData& s, AnalyticsVariable var) {
  if (!verifySampleIntegrity(s)) return false;
  if (var == VAR_CPU_TEMP) {
    return (s.cpu_temp > -20.0f && s.cpu_temp < 125.0f);
  }
  if (var == VAR_MQ135_RAW || var == VAR_MQ135_RATIO || var == VAR_MQ135_EST) {
    return (s.mq_state != SENSOR_FAIL && s.mq135_raw >= 0 && s.mq135_raw <= 4095);
  }
  if (var == VAR_MQ2_RAW || var == VAR_MQ2_RATIO || var == VAR_MQ2_EST) {
    return (s.mq2_state != SENSOR_FAIL && s.mq2_raw >= 0 && s.mq2_raw <= 4095);
  }
  if (var == VAR_LDR_PCT || var == VAR_LDR_RAW) {
    return (s.ldr_raw >= 0 && s.ldr_raw <= 4095);
  }
  return (s.data_quality != DATA_INVALID && !isnan(s.temperature) && !isnan(s.humidity));
}

static int compareFloatsAsc(const void* a, const void* b) {
  float fa = *(const float*)a;
  float fb = *(const float*)b;
  if (fa < fb) return -1;
  if (fa > fb) return 1;
  return 0;
}

static float percentileFromSorted(const float* sorted, int n, float pct) {
  if (!sorted || n <= 0) return 0.0f;
  if (n == 1) return sorted[0];
  float pos = (pct / 100.0f) * (float)(n - 1);
  int idx0 = (int)floorf(pos);
  int idx1 = (int)ceilf(pos);
  if (idx0 < 0) idx0 = 0;
  if (idx1 >= n) idx1 = n - 1;
  float frac = pos - (float)idx0;
  return sorted[idx0] + frac * (sorted[idx1] - sorted[idx0]);
}

DescriptiveStats computeDescriptiveStats(AnalyticsVariable var, uint32_t windowSeconds) {
  DescriptiveStats st;
  memset(&st, 0, sizeof(DescriptiveStats));
  st.available = false;

  if (ESP.getMaxAllocHeap() < (sizeof(SensorData) * MAX_ANALYTICS_BUF + 4096U)) {
    return st;
  }

  SensorData* samples = (SensorData*)malloc(sizeof(SensorData) * MAX_ANALYTICS_BUF);
  if (!samples) return st;

  int count = (windowSeconds > 0)
                  ? readSamplesInWindow(samples, MAX_ANALYTICS_BUF, windowSeconds)
                  : readRecentSamples(samples, MAX_ANALYTICS_BUF);

  st.totalObs = (uint32_t)count;
  if (count <= 0) {
    free(samples);
    return st;
  }

  float* vals = (float*)malloc(sizeof(float) * count);
  if (!vals) {
    free(samples);
    return st;
  }

  int validN = 0;
  int invalidN = 0;
  for (int i = 0; i < count; i++) {
    if (isSampleValidForVar(samples[i], var)) {
      vals[validN++] = extractVariableValue(samples[i], var);
    } else {
      invalidN++;
    }
  }
  free(samples);

  st.validObs   = (uint32_t)validN;
  st.invalidObs = (uint32_t)invalidN;

  if (validN < 2) {
    free(vals);
    return st;
  }

  st.available = true;

  double sum = 0.0;
  for (int i = 0; i < validN; i++) sum += vals[i];
  double mean = sum / (double)validN;
  st.mean = (float)mean;

  double m2 = 0.0, m3 = 0.0, m4 = 0.0;
  for (int i = 0; i < validN; i++) {
    double d = (double)vals[i] - mean;
    double d2 = d * d;
    m2 += d2;
    m3 += d2 * d;
    m4 += d2 * d2;
  }

  double varPop = m2 / (double)validN;
  double varSamp = (validN > 1) ? (m2 / (double)(validN - 1)) : 0.0;

  st.popVariance = (float)varPop;
  st.sampleVariance = (float)varSamp;
  st.popStdDev = sqrtf(max(0.0f, (float)varPop));
  st.sampleStdDev = sqrtf(max(0.0f, (float)varSamp));

  if (fabs(mean) > 1e-6) {
    st.coeffVariationPct = (float)((st.sampleStdDev / fabs(mean)) * 100.0);
  }

  if (st.sampleStdDev > 1e-6f && validN >= 3) {
    st.skewness = (float)((m3 / (double)validN) / pow((double)st.sampleStdDev, 3.0));
    if (validN >= 4) {
      st.kurtosis = (float)((m4 / (double)validN) / pow((double)st.sampleStdDev, 4.0)) - 3.0f;
    }
  }

  st.stdErrorMean = st.sampleStdDev / sqrtf((float)validN);
  float margin95 = 1.96f * st.stdErrorMean;
  st.ci95Lower = st.mean - margin95;
  st.ci95Upper = st.mean + margin95;

  qsort(vals, validN, sizeof(float), compareFloatsAsc);
  st.minVal   = vals[0];
  st.maxVal   = vals[validN - 1];
  st.rangeVal = st.maxVal - st.minVal;

  st.p5  = percentileFromSorted(vals, validN, 5.0f);
  st.p10 = percentileFromSorted(vals, validN, 10.0f);
  st.p25 = percentileFromSorted(vals, validN, 25.0f);
  st.p50 = percentileFromSorted(vals, validN, 50.0f);
  st.p75 = percentileFromSorted(vals, validN, 75.0f);
  st.p90 = percentileFromSorted(vals, validN, 90.0f);
  st.p95 = percentileFromSorted(vals, validN, 95.0f);

  st.median = st.p50;
  st.q1     = st.p25;
  st.q2     = st.p50;
  st.q3     = st.p75;
  st.iqr    = st.q3 - st.q1;

  int bestRun = 1, curRun = 1;
  float bestVal = vals[0];
  for (int i = 1; i < validN; i++) {
    if (fabsf(vals[i] - vals[i - 1]) <= 0.1f) {
      curRun++;
      if (curRun > bestRun) {
        bestRun = curRun;
        bestVal = vals[i];
      }
    } else {
      curRun = 1;
    }
  }
  if (bestRun >= 3 && validN >= 5) {
    st.hasMode = true;
    st.mode = bestVal;
  } else {
    st.hasMode = false;
    st.mode = 0.0f;
  }

  free(vals);
  return st;
}

TimeSeriesMetrics computeTimeSeriesMetrics(AnalyticsVariable var, uint32_t windowSeconds) {
  TimeSeriesMetrics ts;
  memset(&ts, 0, sizeof(TimeSeriesMetrics));
  ts.available = false;
  ts.windowSeconds = windowSeconds;
  ts.trendLabel = "INDISPONIVEL";

  if (ESP.getMaxAllocHeap() < (sizeof(SensorData) * MAX_ANALYTICS_BUF + 4096U)) {
    return ts;
  }

  SensorData* samples = (SensorData*)malloc(sizeof(SensorData) * MAX_ANALYTICS_BUF);
  if (!samples) return ts;

  int n = readSamplesInWindow(samples, MAX_ANALYTICS_BUF, windowSeconds);
  if (n < 3) {
    free(samples);
    return ts;
  }

  float* y = (float*)malloc(sizeof(float) * n);
  float* tMin = (float*)malloc(sizeof(float) * n);
  if (!y || !tMin) {
    if (y) free(y);
    if (tMin) free(tMin);
    free(samples);
    return ts;
  }

  int k = 0;
  uint32_t baseUp = samples[0].uptime_sec;
  for (int i = 0; i < n; i++) {
    if (isSampleValidForVar(samples[i], var)) {
      y[k] = extractVariableValue(samples[i], var);
      tMin[k] = (samples[i].uptime_sec >= baseUp)
                  ? ((float)(samples[i].uptime_sec - baseUp) / 60.0f)
                  : ((float)k * (10.0f / 60.0f));
      k++;
    }
  }
  free(samples);

  ts.sampleCount = (uint32_t)k;
  if (k < 3) {
    free(y);
    free(tMin);
    return ts;
  }

  ts.available = true;
  ts.lastDelta = y[k - 1] - y[k - 2];
  if (fabsf(y[k - 2]) > 1e-6f) {
    ts.lastPctChange = (ts.lastDelta / fabsf(y[k - 2])) * 100.0f;
  }

  float totalDtMin = tMin[k - 1] - tMin[0];
  if (totalDtMin > 0.05f) {
    ts.growthRatePerMin = (y[k - 1] - y[0]) / totalDtMin;
  }

  double sumD1 = 0.0, sumD2 = 0.0, sumMov = 0.0;
  float alpha = 2.0f / (float)(min(k, 12) + 1);
  float ema = y[0];

  int movStart = max(0, k - 10);
  for (int i = movStart; i < k; i++) sumMov += y[i];
  ts.movingAvg = (float)(sumMov / (double)(k - movStart));

  float prevD1 = 0.0f;
  bool hasPrevD1 = false;
  float d1Arr[MAX_ANALYTICS_BUF];
  int d1Count = 0;

  for (int i = 0; i < k; i++) {
    if (i > 0) {
      ema = alpha * y[i] + (1.0f - alpha) * ema;
      float d1 = y[i] - y[i - 1];
      if (d1Count < MAX_ANALYTICS_BUF) {
        d1Arr[d1Count++] = d1;
      }
      sumD1 += d1;
      if (hasPrevD1) {
        sumD2 += (d1 - prevD1);
      }
      prevD1 = d1;
      hasPrevD1 = true;
    }
  }

  ts.ema = ema;
  ts.firstDiffMean = (k > 1) ? (float)(sumD1 / (double)(k - 1)) : 0.0f;
  ts.secondDiffMean = (k > 2) ? (float)(sumD2 / (double)(k - 2)) : 0.0f;
  ts.acceleration = ts.secondDiffMean;

  double sumT = 0.0, sumY = 0.0, sumTY = 0.0, sumTT = 0.0;
  for (int i = 0; i < k; i++) {
    sumT  += tMin[i];
    sumY  += y[i];
    sumTY += tMin[i] * y[i];
    sumTT += tMin[i] * tMin[i];
  }
  double denom = ((double)k * sumTT) - (sumT * sumT);
  if (fabs(denom) > 1e-6) {
    ts.linearSlopePerMin = (float)((((double)k * sumTY) - (sumT * sumY)) / denom);
    ts.linearIntercept   = (float)((sumY - ((double)ts.linearSlopePerMin * sumT)) / (double)k);
  }

  if (ts.linearSlopePerMin > 0.08f) ts.trendLabel = "CRESCENTE";
  else if (ts.linearSlopePerMin < -0.08f) ts.trendLabel = "DECRESCENTE";
  else ts.trendLabel = "ESTAVEL";

  double varD1 = 0.0;
  for (int i = 0; i < d1Count; i++) {
    double dd = (double)d1Arr[i] - (double)ts.firstDiffMean;
    varD1 += dd * dd;
  }
  float sdD1 = (d1Count > 1) ? sqrtf((float)(varD1 / (double)(d1Count - 1))) : 0.0f;
  float abruptThresh = max(0.5f, 2.5f * sdD1);

  for (int i = 1; i < k - 1; i++) {
    if (y[i] > y[i - 1] && y[i] > y[i + 1]) ts.peaksCount++;
    if (y[i] < y[i - 1] && y[i] < y[i + 1]) ts.valleysCount++;
  }

  for (int i = 0; i < d1Count; i++) {
    if (fabsf(d1Arr[i]) >= abruptThresh) {
      ts.abruptChangesCount++;
    }
  }

  double sqErr = 0.0;
  for (int i = 0; i < k; i++) {
    double e = (double)y[i] - (double)ts.movingAvg;
    sqErr += e * e;
  }
  float rmse = sqrtf((float)(sqErr / (double)k));
  float anomThresh = max(1.0f, 3.0f * rmse);
  for (int i = 0; i < k; i++) {
    if (fabsf(y[i] - ts.movingAvg) > anomThresh) {
      ts.anomaliesCount++;
    }
  }

  float stab = 100.0f - (float)(ts.abruptChangesCount * 8 + ts.anomaliesCount * 12);
  ts.stabilityIndexPct = constrain(stab, 0.0f, 100.0f);

  free(y);
  free(tMin);
  return ts;
}

static void computeRanks(const float* arr, int n, float* ranks) {
  for (int i = 0; i < n; i++) {
    int less = 0, equal = 0;
    for (int j = 0; j < n; j++) {
      if (arr[j] < arr[i]) less++;
      else if (fabsf(arr[j] - arr[i]) < 1e-6f) equal++;
    }
    ranks[i] = (float)less + 0.5f * (float)(equal - 1) + 1.0f;
  }
}

AssociationMetrics computeAssociation(AnalyticsVariable varX, AnalyticsVariable varY, uint32_t windowSeconds) {
  AssociationMetrics res;
  memset(&res, 0, sizeof(AssociationMetrics));
  res.available = false;
  res.strengthLabel = "INDISPONIVEL";

  if (ESP.getMaxAllocHeap() < (sizeof(SensorData) * MAX_ANALYTICS_BUF + 4096U)) {
    return res;
  }

  SensorData* samples = (SensorData*)malloc(sizeof(SensorData) * MAX_ANALYTICS_BUF);
  if (!samples) return res;

  int n = readSamplesInWindow(samples, MAX_ANALYTICS_BUF, windowSeconds);
  if (n < 4) {
    free(samples);
    return res;
  }

  float* x = (float*)malloc(sizeof(float) * n);
  float* y = (float*)malloc(sizeof(float) * n);
  if (!x || !y) {
    if (x) free(x);
    if (y) free(y);
    free(samples);
    return res;
  }

  int m = 0;
  for (int i = 0; i < n; i++) {
    if (isSampleValidForVar(samples[i], varX) && isSampleValidForVar(samples[i], varY)) {
      x[m] = extractVariableValue(samples[i], varX);
      y[m] = extractVariableValue(samples[i], varY);
      m++;
    }
  }
  free(samples);

  res.pairsCount = m;
  if (m < 4) {
    free(x);
    free(y);
    return res;
  }

  double mx = 0.0, my = 0.0;
  for (int i = 0; i < m; i++) { mx += x[i]; my += y[i]; }
  mx /= m;
  my /= m;

  double num = 0.0, dx2 = 0.0, dy2 = 0.0;
  for (int i = 0; i < m; i++) {
    double dx = x[i] - mx;
    double dy = y[i] - my;
    num += dx * dy;
    dx2 += dx * dx;
    dy2 += dy * dy;
  }
  if (dx2 > 1e-9 && dy2 > 1e-9) {
    res.pearsonR = (float)(num / sqrt(dx2 * dy2));
    res.pearsonR = constrain(res.pearsonR, -1.0f, 1.0f);
  }

  float* rx = (float*)malloc(sizeof(float) * m);
  float* ry = (float*)malloc(sizeof(float) * m);
  if (rx && ry) {
    computeRanks(x, m, rx);
    computeRanks(y, m, ry);
    double mrx = 0.0, mry = 0.0;
    for (int i = 0; i < m; i++) { mrx += rx[i]; mry += ry[i]; }
    mrx /= m;
    mry /= m;
    double rnum = 0.0, rdx2 = 0.0, rdy2 = 0.0;
    for (int i = 0; i < m; i++) {
      double d1 = rx[i] - mrx;
      double d2 = ry[i] - mry;
      rnum += d1 * d2;
      rdx2 += d1 * d1;
      rdy2 += d2 * d2;
    }
    if (rdx2 > 1e-9 && rdy2 > 1e-9) {
      res.spearmanRho = (float)(rnum / sqrt(rdx2 * rdy2));
      res.spearmanRho = constrain(res.spearmanRho, -1.0f, 1.0f);
    }
  }
  if (rx) free(rx);
  if (ry) free(ry);
  free(x);
  free(y);

  res.available = true;
  float absR = fabsf(res.pearsonR);
  if (absR >= 0.70f) res.strengthLabel = "FORTE";
  else if (absR >= 0.40f) res.strengthLabel = "MODERADA";
  else if (absR >= 0.20f) res.strengthLabel = "FRACA";
  else res.strengthLabel = "MUITO_FRACA_OU_NULA";

  return res;
}

EnvironmentalIndicators computeEnvironmentalIndicators(uint32_t windowSeconds) {
  EnvironmentalIndicators ind;
  memset(&ind, 0, sizeof(EnvironmentalIndicators));

  DescriptiveStats stT = computeDescriptiveStats(VAR_TEMPERATURE, windowSeconds);
  DescriptiveStats stH = computeDescriptiveStats(VAR_HUMIDITY, windowSeconds);
  TimeSeriesMetrics tsT = computeTimeSeriesMetrics(VAR_TEMPERATURE, windowSeconds);

  ind.available        = stT.available && stH.available;
  ind.avgTemp          = stT.available ? stT.mean : currentData.temperature;
  ind.minTemp          = stT.available ? stT.minVal : currentData.temperature;
  ind.maxTemp          = stT.available ? stT.maxVal : currentData.temperature;
  ind.avgHumidity      = stH.available ? stH.mean : currentData.humidity;
  ind.thermalSensation = calculateHeatIndex(ind.avgTemp, ind.avgHumidity);
  ind.comfortIndex     = calculateThermalComfortIndex(ind.avgTemp, ind.avgHumidity);
  ind.dewPoint         = calculateDewPoint(ind.avgTemp, ind.avgHumidity);
  ind.dewSpreadC       = ind.avgTemp - ind.dewPoint;
  ind.thermalRateCMin  = tsT.available ? tsT.growthRatePerMin : currentData.temp_rate_minute;
  ind.stabilityPct     = tsT.available ? tsT.stabilityIndexPct : 100.0f;
  ind.condensationRisk = (ind.dewSpreadC <= 1.5f || ind.avgHumidity >= 90.0f);

  if (ind.comfortIndex < 15.0f) ind.comfortStatus = "FRIO";
  else if (ind.comfortIndex <= 24.0f) ind.comfortStatus = "CONFORTAVEL";
  else if (ind.comfortIndex <= 27.0f) ind.comfortStatus = "LEVE_DESCONFORTO";
  else ind.comfortStatus = "DESCONFORTO_ELEVADO";

  return ind;
}

Mq135Indicators computeMq135Indicators(uint32_t windowSeconds) {
  Mq135Indicators m;
  memset(&m, 0, sizeof(Mq135Indicators));

  DescriptiveStats stR = computeDescriptiveStats(VAR_MQ135_RATIO, windowSeconds);
  TimeSeriesMetrics tsR = computeTimeSeriesMetrics(VAR_MQ135_RATIO, windowSeconds);

  m.available          = (currentData.mq_state != SENSOR_FAIL);
  m.rawAdc             = currentData.mq135_raw;
  m.voltagePin         = currentData.mq135_voltage;
  m.rsKohm             = currentData.mq135_rs_kohm;
  m.rsR0Ratio          = currentData.mq135_ratio;
  m.baselineRatio      = getMq135BaselineRatio();
  if (m.baselineRatio > 0.01f) {
    m.deviationFromBaselinePct = ((m.rsR0Ratio - m.baselineRatio) / m.baselineRatio) * 100.0f;
  }
  m.ppmExperimentalEst = currentData.mq135_ppm_est;
  m.stabilityPct       = tsR.available ? tsR.stabilityIndexPct : 100.0f;
  m.trendLabel         = tsR.available ? tsR.trendLabel : "ESTAVEL";
  m.calibrationQuality = sysCfg.mq135Calibrated ? "CALIBRADO_EM_CAMPO" : "NAO_CALIBRADO (ESTIMATIVA)";
  m.alertTriggered     = (currentData.risk_level == RISK_CRITICO && currentData.classifier_state == CLS_ALTERACAO_GASES);
  m.isCertifiedMeasurement = false;

  (void)stR;
  return m;
}

String buildUnicodeSparkline(AnalyticsVariable var, uint32_t windowSeconds, int maxBars) {
  static const char* const BARS[] = {"▁", "▂", "▃", "▄", "▅", "▆", "▇", "█"};
  int bars = constrain(maxBars, 4, 24);

  SensorData* buf = (SensorData*)malloc(sizeof(SensorData) * MAX_ANALYTICS_BUF);
  if (!buf) return "[SEM MEMORIA]";

  int n = readSamplesInWindow(buf, MAX_ANALYTICS_BUF, windowSeconds);
  if (n < 2) {
    free(buf);
    return "[DADOS INSUFICIENTES]";
  }

  float* v = (float*)malloc(sizeof(float) * n);
  if (!v) {
    free(buf);
    return "[SEM MEMORIA]";
  }

  int k = 0;
  float minV = 1e9f, maxV = -1e9f;
  for (int i = 0; i < n; i++) {
    if (isSampleValidForVar(buf[i], var)) {
      float val = extractVariableValue(buf[i], var);
      v[k++] = val;
      if (val < minV) minV = val;
      if (val > maxV) maxV = val;
    }
  }
  free(buf);

  if (k < 2) {
    free(v);
    return "[DADOS INSUFICIENTES]";
  }

  float span = maxV - minV;
  if (span < 1e-5f) span = 1.0f;

  String out = "";
  for (int b = 0; b < bars; b++) {
    int idx = (b * (k - 1)) / (bars - 1);
    float norm = (v[idx] - minV) / span;
    norm = constrain(norm, 0.0f, 0.999f);
    int level = (int)(norm * 8.0f);
    out += BARS[level];
  }

  free(v);
  return out;
}
