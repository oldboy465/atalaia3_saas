#include "ReportManager.h"
#include "Actuators.h"
#include "DataAnalytics.h"
#include "Diagnostics.h"
#include "Storage.h"
#include "Sensors.h"
#include "EventManager.h"
#include "PrivacyManager.h"
#include "LocationManager.h"
#include "NetworkManager.h"
#include "AtalaiaModel.h"

static String detailTag(ReportDetailLevel d) {
  switch (d) {
    case RPT_SUMMARY: return "RESUMIDO";
    case RPT_TECH:    return "TECNICO";
    case RPT_DEMO:    return "DEMONSTRACAO";
    default:          return "COMPLETO";
  }
}

static String windowLabel(uint32_t sec) {
  if (sec == 0) return "HISTORICO COMPLETO (ATÉ 12H)";
  if (sec <= 600) return "ÚLTIMOS 10 MIN";
  if (sec <= 1800) return "ÚLTIMOS 30 MIN";
  if (sec <= 3600) return "ÚLTIMA HORA";
  if (sec <= 10800) return "ÚLTIMAS 3 HORAS";
  if (sec <= 21600) return "ÚLTIMAS 6 HORAS";
  return "ÚLTIMAS 12 HORAS";
}

String generateReportHtml(ReportTopic topic, ReportDetailLevel detail, uint32_t windowSec) {
  String dtStr = formatCurrentDateTimeOrUptime();
  String winStr = windowLabel(windowSec);
  DescriptiveStats stT = computeDescriptiveStats(VAR_TEMPERATURE, windowSec);
  uint32_t obsCount = stT.totalObs;

  String out = "📊 <b>RELATÓRIO ATALAIA 3 [" + detailTag(detail) + "]</b>\n";
  out += "🕒 <b>Data/Hora:</b> <code>" + dtStr + "</code>\n";
  out += "🪟 <b>Janela:</b> <code>" + winStr + "</code> | <b>Amostras:</b> <code>" + String(obsCount) + "</code>\n";
  out += "🛡️ <b>Privacidade:</b> <code>" + String(getPrivacyModeLabel(getPrivacyMode())) + "</code>\n\n";

  switch (topic) {
    case RPT_CLIMATE: {
      EnvironmentalIndicators env = computeEnvironmentalIndicators(windowSec);
      out += "🌡️ <b>RELATÓRIO CLIMÁTICO</b>\n";
      out += "• Temp. Atual: <code>" + String(currentData.temperature, 1) + " °C</code> (Média: <code>" + String(env.avgTemp, 1) + " °C</code>)\n";
      out += "• Mín / Máx: <code>" + String(env.minTemp, 1) + " °C</code> / <code>" + String(env.maxTemp, 1) + " °C</code>\n";
      out += "• Umidade Atual: <code>" + String(currentData.humidity, 1) + " %</code> (Média: <code>" + String(env.avgHumidity, 1) + " %</code>)\n";
      out += "• Sensação Térmica: <code>" + String(env.thermalSensation, 1) + " °C</code> | Conforto: <code>" + String(env.comfortStatus) + "</code>\n";
      out += "• Ponto de Orvalho: <code>" + String(env.dewPoint, 1) + " °C</code> (Delta: <code>" + String(env.dewSpreadC, 1) + " °C</code>)\n";
      if (detail != RPT_SUMMARY) {
        out += "• Taxa Térmica: <code>" + String(env.thermalRateCMin, 2) + " °C/min</code> | Estabilidade: <code>" + String(env.stabilityPct, 0) + "%</code>\n";
        out += "• Condensação Potencial: <code>" + String(env.condensationRisk ? "SIM" : "NÃO") + "</code>\n";
      }
      break;
    }

    case RPT_AIR_QUALITY: {
      Mq135Indicators mq = computeMq135Indicators(windowSec);
      out += "🌫️ <b>RELATÓRIO MQ-135 (ESTIMATIVA EXPERIMENTAL)</b>\n";
      out += "<i>Aviso: Valor experimental sem calibração certificada por gás padrão ou índice AQI oficial.</i>\n";
      out += "• ADC Bruto (D34): <code>" + String(mq.rawAdc) + "</code> | Tensão Pino: <code>" + String(mq.voltagePin, 3) + " V</code>\n";
      out += "• Rs Estimado: <code>" + String(mq.rsKohm, 2) + " kΩ</code> | Razão Rs/R0: <code>" + String(mq.rsR0Ratio, 3) + "</code>\n";
      out += "• Estimativa Experimental: <code>" + String(mq.ppmExperimentalEst, 0) + " (est.)</code>\n";
      out += "• Linha de Base: <code>" + String(mq.baselineRatio, 3) + "</code> (Desvio: <code>" + String(mq.deviationFromBaselinePct, 1) + "%</code>)\n";
      out += "• Tendência: <code>" + String(mq.trendLabel) + "</code> | Estabilidade: <code>" + String(mq.stabilityPct, 0) + "%</code>\n";
      out += "• Calibração: <code>" + String(mq.calibrationQuality) + "</code>\n";
      break;
    }

    case RPT_STATISTICS: {
      DescriptiveStats sT = computeDescriptiveStats(VAR_TEMPERATURE, windowSec);
      DescriptiveStats sH = computeDescriptiveStats(VAR_HUMIDITY, windowSec);
      TimeSeriesMetrics tsT = computeTimeSeriesMetrics(VAR_TEMPERATURE, windowSec);
      AssociationMetrics assTH = computeAssociation(VAR_TEMPERATURE, VAR_HUMIDITY, windowSec);

      out += "📈 <b>RELATÓRIO ESTATÍSTICO</b>\n";
      if (!sT.available) {
        out += "• <i>Observações insuficientes (mínimo de 2 amostras válidas na janela).</i>\n";
      } else {
        out += "• <b>Temp (n=" + String(sT.validObs) + "):</b> Média <code>" + String(sT.mean, 2) +
               "</code> | Mediana <code>" + String(sT.median, 2) +
               "</code> | DP <code>" + String(sT.sampleStdDev, 2) + "</code>\n";
        out += "• Quartis: Q1=<code>" + String(sT.q1, 1) + "</code> | Q2=<code>" + String(sT.q2, 1) +
               "</code> | Q3=<code>" + String(sT.q3, 1) + "</code> | IIQ=<code>" + String(sT.iqr, 1) + "</code>\n";
        if (detail != RPT_SUMMARY) {
          out += "• Var. Amostral/Pop: <code>" + String(sT.sampleVariance, 3) + "</code> / <code>" + String(sT.popVariance, 3) + "</code>\n";
          out += "• CV: <code>" + String(sT.coeffVariationPct, 1) + "%</code> | Assimetria: <code>" + String(sT.skewness, 2) +
                 "</code> | Curtose: <code>" + String(sT.kurtosis, 2) + "</code>\n";
          out += "• IC 95% Média: [<code>" + String(sT.ci95Lower, 2) + "</code> ; <code>" + String(sT.ci95Upper, 2) + "</code>]\n";
        }
      }
      if (sH.available) {
        out += "• <b>Umid (n=" + String(sH.validObs) + "):</b> Média <code>" + String(sH.mean, 1) +
               "%</code> | DP <code>" + String(sH.sampleStdDev, 1) + "%</code>\n";
      }
      if (tsT.available) {
        out += "• <b>Série Temp:</b> Tendência <code>" + String(tsT.trendLabel) +
               "</code> | Inclinação <code>" + String(tsT.linearSlopePerMin, 3) + " °C/min</code> | EMA <code>" + String(tsT.ema, 1) + " °C</code>\n";
        out += "• Picos/Quedas/Abruptas/Anom: <code>" + String(tsT.peaksCount) + "/" + String(tsT.valleysCount) +
               "/" + String(tsT.abruptChangesCount) + "/" + String(tsT.anomaliesCount) + "</code>\n";
      }
      if (assTH.available) {
        out += "• <b>Associação T x U:</b> Pearson r=<code>" + String(assTH.pearsonR, 2) +
               "</code> | Spearman ρ=<code>" + String(assTH.spearmanRho, 2) +
               "</code> (" + String(assTH.strengthLabel) + ") <i>[associação, não causalidade]</i>\n";
      }
      break;
    }

    case RPT_ESP32_HEALTH: {
      SystemHealth h = getSystemHealth();
      out += "🧠 <b>SAÚDE DO ESP32</b>\n";
      out += "• CPU: <code>" + String(h.cpuFreqMHz) + " MHz</code> | Temp. Interna Silício: <code>" + String(h.cpuTemperature, 1) + " °C</code> <i>(não é temp. ambiente)</i>\n";
      out += "• Uptime: <code>" + String(h.uptimeSeconds) + " s</code> | Boot #" + String(h.bootCount) + " | WDT: <code>" + String(h.watchdogActive ? "ATIVO" : "OFF") + "</code>\n";
      out += "• Último Reset: <code>" + h.resetReason + "</code>\n";
      out += "• Heap Livre: <code>" + String(h.freeHeap) + " B</code> (Mín: <code>" + String(h.minFreeHeap) + " B</code> | Frag: <code>" + String(h.heapFragmentation) + "%</code>)\n";
      out += "• Sensores: DHT=<code>" + String(getDhtTypeLabel()) + "</code> | MQ Aquec: <code>" + String(h.mqWarmupElapsedSec) + "/" + String(h.mqWarmupTargetSec) + "s</code>\n";
      out += "• Telegram: Env <code>" + String(h.tgSentCount) + "</code> | Rec <code>" + String(h.tgReceivedCount) + "</code> | Falhas <code>" + String(h.tgFailCount) + "</code>\n";
      break;
    }

    case RPT_CPU_TEMP: {
      SystemHealth h = getSystemHealth();
      out += "🔥 <b>TEMPERATURA DO PROCESSADOR ESP32</b>\n";
      out += "• Temperatura Interna do Chip: <code>" + String(h.cpuTemperature, 1) + " °C</code>\n";
      out += "• Frequência CPU: <code>" + String(h.cpuFreqMHz) + " MHz</code> | Wi-Fi Sleep: <code>DESATIVADO</code>\n";
      out += "• <i>Nota: Reflete aquecimento interno do SoC, distinto da temperatura ambiente do DHT22 (D4).</i>\n";
      break;
    }

    case RPT_MEMORY: {
      SystemHealth h = getSystemHealth();
      out += "💾 <b>RELATÓRIO DE MEMÓRIA E ARMAZENAMENTO</b>\n";
      out += "• Heap Livre: <code>" + String(h.freeHeap) + " Bytes</code>\n";
      out += "• Menor Heap Registrado: <code>" + String(h.minFreeHeap) + " Bytes</code>\n";
      out += "• Maior Bloco Contíguo: <code>" + String(h.maxAllocHeap) + " Bytes</code>\n";
      out += "• Fragmentação Estimada: <code>" + String(h.heapFragmentation) + "%</code>\n";
      out += "• PSRAM: <code>" + (h.psramTotal > 0 ? (String(h.psramFree) + "/" + String(h.psramTotal) + " B") : String("Não presente no DevKit V1")) + "</code>\n";
      out += "• LittleFS: <code>" + String(h.fsUsedBytes) + " / " + String(h.fsTotalBytes) + " Bytes</code> (Livre: <code>" + String(h.fsFreeBytes) + " B</code>)\n";
      break;
    }

    case RPT_CONNECTIVITY: {
      SystemHealth h = getSystemHealth();
      String ipStr = formatProtectedIp(WiFi.localIP().toString());
      String apIpStr = formatProtectedIp(WiFi.softAPIP().toString());
      String ssidStr = formatProtectedSsid(WiFi.SSID());
      String macStr = formatProtectedMac(WiFi.macAddress());

      out += "🌐 <b>RELATÓRIO DE CONECTIVIDADE</b>\n";
      out += "• STA Conectado: <code>" + String(h.staConnected ? "SIM" : "NÃO") + "</code>\n";
      out += "• SSID: <code>" + ssidStr + "</code> | RSSI: <code>" + String(h.wifiRssi) + " dBm</code> (" + String(h.wifiSignalQuality) + "%)\n";
      out += "• IP STA: <code>" + ipStr + "</code> | IP AP: <code>" + apIpStr + "</code>\n";
      out += "• MAC: <code>" + macStr + "</code>\n";
      out += "• SoftAP 'atalaia3': <code>" + String(h.apActive ? "ATIVO" : "INATIVO") + "</code> (Clientes: <code>" + String(h.apClientsCount) + "</code>)\n";
      out += "• Falhas Conexão: <code>" + String(h.wifiConnectFails) + "</code> | Reconexões: <code>" + String(h.wifiReconnectAttempts) + "</code>\n";
      break;
    }

    case RPT_LOCATION: {
      const GeoLocationData& g = getLocationData();
      out += "📍 <b>LOCALIZAÇÃO APROXIMADA DA ESTAÇÃO</b>\n";
      if (!canExposeLocation()) {
        out += "• Status: <code>[OCULTO PELA POLÍTICA DE PRIVACIDADE]</code>\n";
      } else if (!g.hasValidFix) {
        out += "• Localização aproximada por IP indisponível no momento (estação sem GPS).\n";
      } else {
        out += "• Local Estimado: <code>" + String(g.placeName) + "</code>\n";
        out += "• Cidade: <code>" + String(g.city) + "</code>\n";
        out += "• Estado: <code>" + String(g.region) + "</code>\n";
        out += "• País: <code>" + String(g.country) + "</code>\n";
        out += "• Latitude: <code>" + String(g.latitude, 4) + "</code>\n";
        out += "• Longitude: <code>" + String(g.longitude, 4) + "</code>\n";
        out += "• Fuso Horário: <code>" + String(g.timezone) + "</code>\n";
        out += "• Precisão / Método: <code>" + String(g.accuracyLabel) + "</code> (" + String(g.method) + ")\n";
        out += "• Atualização: <code>" + String(g.lastUpdateText) + "</code>\n";
        out += "• Estado do Dado: <code>" + String(g.isStale ? "DESATUALIZADO (OFFLINE/CACHE)" : "ATUALIZADO") + "</code>\n";
      }
      break;
    }

    case RPT_ALARMS: {
      TiltMonitorState tm = getTiltMonitorState();
      out += "🚨 <b>RELATÓRIO DE ALARMES E ESTADO DO SW-520D</b>\n";
      out += "• Estado Atual SW-520D (D2): <code>" + String(tm.rawLogicState ? "ESTADO_1" : "ESTADO_0") + "</code>\n";
      out += "• Janela de Alarme (5s): <code>" + String(tm.alarmWindowActive ? ("ATIVA (" + String(tm.alarmRemainingMs) + " ms)") : "INATIVA") + "</code>\n";
      out += "• Alarme Armado: <code>" + String(sysCfg.tiltAlarmArmed ? "SIM" : "NÃO") + "</code> | Padrão: <code>" +
             String(sysCfg.tiltAlarmPattern == TILT_PAT_COUNTDOWN ? "CONTAGEM REGRESSIVA" : "AMBULÂNCIA") + "</code>\n";
      out += "• Alterações Registradas: <code>" + String(tm.eventCount) + "</code> (Repetidas: <code>" + String(tm.repeatedEventCount) + "</code>)\n";
      out += "• Tempo Acumulado em Alarme: <code>" + String(tm.accumulatedDurationSec) + " s</code>\n";
      out += "• Buzzer Silenciado: <code>" + String(isBuzzerSilenced() ? "SIM" : "NÃO") + "</code>\n";
      out += "• Nível de Risco Atual: <code>" + String(getRiskLevelName((RiskLevel)currentData.risk_level)) + "</code>\n";
      break;
    }

    case RPT_STORAGE: {
      StorageDiagnostics sd = getStorageDiagnostics();
      float pct = (sd.capacityRecords > 0) ? ((float)sd.storedRecords / (float)sd.capacityRecords) * 100.0f : 0.0f;
      out += "📂 <b>RELATÓRIO DE ARMAZENAMENTO (LITTLEFS)</b>\n";
      out += "• Registros Armazenados: <code>" + String(sd.storedRecords) + " / " + String(sd.capacityRecords) + "</code> (" + String(pct, 1) + "%)\n";
      out += "• Janela Máxima: <code>12 horas @ 10s (FIFO Circular)</code>\n";
      out += "• Amostras Válidas / Inválidas: <code>" + String(sd.validCount) + " / " + String(sd.invalidCount) + "</code>\n";
      out += "• Exportações: <code>" + String(sd.exportCount) + "</code> | Limpezas Manuais: <code>" + String(sd.clearCount) + "</code>\n";
      out += "• Flushes Flash: <code>" + String(sd.flashWriteFlushes) + "</code> | Erros: <code>" + String(sd.flashWriteErrors) + "</code> | CRC Recup: <code>" + String(sd.crcRecoveries) + "</code>\n";
      break;
    }

    case RPT_DATA_QUALITY: {
      StorageDiagnostics sd = getStorageDiagnostics();
      out += "🔬 <b>RELATÓRIO DE QUALIDADE DOS DADOS</b>\n";
      out += "• Qualidade Última Amostra: <code>" + String(currentData.data_quality == DATA_VALID ? "VALIDA" : (currentData.data_quality == DATA_SUSPECT ? "SUSPEITA" : "INVALIDA")) + "</code>\n";
      out += "• Total Válidas / Inválidas: <code>" + String(sd.validCount) + " / " + String(sd.invalidCount) + "</code>\n";
      out += "• Erros Acumulados DHT22 (D4): <code>" + String(diagDhtErrors) + "</code>\n";
      out += "• Integridade CRC-32 Metadados: <code>" + String(sd.metaCrcValid ? "ÍNTEGRO" : "RECUPERADO") + "</code>\n";
      break;
    }

    case RPT_CONSOLIDATED:
    default: {
      EnvironmentalIndicators env = computeEnvironmentalIndicators(windowSec);
      Mq135Indicators mq = computeMq135Indicators(windowSec);
      SystemHealth h = getSystemHealth();
      StorageDiagnostics sd = getStorageDiagnostics();
      TiltMonitorState tm = getTiltMonitorState();

      out += "📋 <b>RELATÓRIO CONSOLIDADO</b>\n";
      out += "• Clima: <code>" + String(currentData.temperature, 1) + "°C</code> | Umid <code>" + String(currentData.humidity, 0) +
             "%</code> | Orvalho <code>" + String(currentData.dew_point, 1) + "°C</code>\n";
      out += "• MQ-135: Rs/R0=<code>" + String(mq.rsR0Ratio, 2) + "</code> | Est. <code>" + String(mq.ppmExperimentalEst, 0) + "</code> (exp.)\n";
      out += "• SW-520D: <code>" + String(tm.rawLogicState ? "ESTADO_1" : "ESTADO_0") +
             "</code> | Alarme 5s: <code>" + String(tm.alarmWindowActive ? "ATIVO" : "INATIVO") +
             "</code> | Risco: <code>" + String(getRiskLevelName((RiskLevel)currentData.risk_level)) + "</code>\n";
      out += "• ESP32: Heap <code>" + String(h.freeHeap / 1024) + "KB</code> | CPU <code>" + String(h.cpuTemperature, 1) +
             "°C</code> | Memória: <code>" + String(sd.storedRecords) + "/4320</code>\n";
      (void)env;
      break;
    }
  }

  return out;
}

String generateChartSparklineReportHtml(int chartVarIndex, uint32_t windowSec) {
  AnalyticsVariable var = VAR_TEMPERATURE;
  String title = "TEMPERATURA";
  String unit = " °C";

  switch (chartVarIndex) {
    case 1: var = VAR_HUMIDITY;    title = "UMIDADE RELATIVA"; unit = " %"; break;
    case 2: var = VAR_MQ135_EST;   title = "MQ-135 (EST. EXP.)"; unit = ""; break;
    case 3: var = VAR_HEAT_INDEX;  title = "SENSAÇÃO TÉRMICA"; unit = " °C"; break;
    case 4: var = VAR_MQ135_RATIO; title = "RAZÃO RS/R0 MQ-135"; unit = ""; break;
    case 5: var = VAR_CPU_TEMP;    title = "TEMP. INTERNA CPU"; unit = " °C"; break;
    default: var = VAR_TEMPERATURE; title = "TEMPERATURA"; unit = " °C"; break;
  }

  String spark = buildUnicodeSparkline(var, windowSec, 16);
  DescriptiveStats st = computeDescriptiveStats(var, windowSec);
  TimeSeriesMetrics ts = computeTimeSeriesMetrics(var, windowSec);

  String msg = "📉 <b>" + title + " — " + windowLabel(windowSec) + "</b>\n";
  msg += "🕒 <code>" + formatCurrentDateTimeOrUptime() + "</code>\n\n";
  msg += "<code>" + spark + "</code>\n\n";

  if (st.available) {
    msg += "• <b>MÉDIA:</b> <code>" + String(st.mean, 1) + unit + "</code>\n";
    msg += "• <b>MÍNIMA:</b> <code>" + String(st.minVal, 1) + unit + "</code>\n";
    msg += "• <b>MÁXIMA:</b> <code>" + String(st.maxVal, 1) + unit + "</code>\n";
  } else {
    msg += "• <i>Estatísticas indisponíveis (amostras insuficientes).</i>\n";
  }
  msg += "• <b>TENDÊNCIA:</b> <code>" + String(ts.available ? ts.trendLabel : "ESTAVEL") + "</code>\n";
  return msg;
}
