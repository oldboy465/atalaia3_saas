#ifndef ATALAIA_MODEL_H
#define ATALAIA_MODEL_H

#include "Config.h"

/**
 * @brief Classificador Baseado em Regras e Histerese para Avaliação Ambiental e Física.
 */
class AtalaiaModel {
public:
  struct ClassifierInput {
    float   temperature;
    float   humidity;
    float   dewPoint;
    float   dtRatePerMin;
    float   mqRatio;
    float   mqPpmEst;
    float   mqBaselineRatio;
    bool    mqWarmupComplete;
    float   mq2Ratio;
    float   mq2PpmEst;
    uint8_t mq2Health;
    bool    tiltActive;
    uint8_t dhtHealth;
    uint8_t mqHealth;
    uint8_t thermalPersistCount;
    uint8_t gasPersistCount;
  };

  struct ClassifierOutput {
    ClassifierState state;
    RiskLevel       risk;
    const char*     codeName;
    const char*     summary;
    const char*     badgeColor;
  };

  static inline ClassifierOutput evaluate(const ClassifierInput& in) {
    // 1. Alteração de estado/posição detectada no SW-520D (D2)
    if (in.tiltActive) {
      return {
        CLS_MOVIMENTO_DETECTADO,
        RISK_ALERTA,
        "MOVIMENTO_DETECTADO",
        "Alteracao de estado/posicao detectada no interruptor SW-520D (D2).",
        "#f59e0b"
      };
    }

    // 2. Avaliação de Gases / Voláteis (MQ-135 no D34) após aquecimento e confirmação temporal
    if (in.mqWarmupComplete && in.mqHealth != SENSOR_FAIL) {
      bool gasCritical = (in.mqRatio <= sysCfg.gasCriticalRatio) ||
                         (in.mqPpmEst >= sysCfg.gasAlertThresholdPpm && in.gasPersistCount >= 2);
      if (gasCritical) {
        return {
          CLS_ALTERACAO_GASES,
          RISK_CRITICO,
          "ALTERACAO_GASES_CRITICA",
          "Queda acentuada na razao Rs/R0 ou concentracao estimada acima do limiar critico.",
          "#ef4444"
        };
      }

      bool gasAlert = (in.mqRatio <= sysCfg.gasAlertRatio && in.gasPersistCount >= 2) ||
                      (in.mqPpmEst >= (sysCfg.gasAlertThresholdPpm * 0.75f) && in.gasPersistCount >= 2);
      if (gasAlert) {
        return {
          CLS_ALTERACAO_GASES,
          RISK_ALERTA,
          "ALTERACAO_GASES_ALERTA",
          "Desvio persistente de gases/compostos volateis em relacao a linha de base.",
          "#f97316"
        };
      }
    }

    // 2B. Avaliação de Gases Inflamáveis / Fumaça (MQ-2 no D32)
    if (in.mqWarmupComplete && in.mq2Health != SENSOR_FAIL) {
      if (in.mq2Ratio <= 0.32f || in.mq2PpmEst >= sysCfg.mq2AlertThresholdPpm) {
        return {
          CLS_ALTERACAO_GASES,
          RISK_CRITICO,
          "GAS_INFLAMAVEL_MQ2_CRITICO",
          "Concentracao elevada de gas inflamavel/fumaca detectada pelo MQ-2 (D32).",
          "#ef4444"
        };
      }
      if (in.mq2Ratio <= sysCfg.mq2AlertRatio) {
        return {
          CLS_ALTERACAO_GASES,
          RISK_ALERTA,
          "GAS_INFLAMAVEL_MQ2_ALERTA",
          "Desvio significativo de gases combustiveis/fumaca no MQ-2 (D32).",
          "#f97316"
        };
      }
    }

    // 3. Avaliação de Anomalia Térmica (Temperatura absoluta + derivada dT/dt + persistência)
    if (in.dhtHealth != SENSOR_FAIL) {
      if (in.temperature >= sysCfg.tempCriticalC ||
          (in.dtRatePerMin >= (sysCfg.thermalRateTrigger * 1.5f) && in.thermalPersistCount >= 2)) {
        return {
          CLS_ANOMALIA_TERMICA,
          RISK_CRITICO,
          "ANOMALIA_TERMICA_CRITICA",
          "Temperatura critica ou gradiente de aquecimento rapido persistente.",
          "#ef4444"
        };
      }

      if (in.temperature >= sysCfg.tempAlertC ||
          (in.dtRatePerMin >= sysCfg.thermalRateTrigger && in.thermalPersistCount >= 2)) {
        return {
          CLS_ANOMALIA_TERMICA,
          RISK_ALERTA,
          "ANOMALIA_TERMICA_ALERTA",
          "Elevacao termica acima do limite operacional configurado.",
          "#f97316"
        };
      }

      // 4. Avaliação Psicrométrica / Risco de Condensação
      float dewSpread = in.temperature - in.dewPoint;
      if ((in.humidity >= 92.0f && dewSpread <= 1.2f) || (in.humidity >= 95.0f)) {
        return {
          CLS_CONDENSACAO_ORVALHO_CRIT,
          RISK_ALERTA,
          "CONDENSACAO_ORVALHO_CRIT",
          "Alta umidade relativa e proximidade critica do ponto de orvalho (risco de condensacao).",
          "#0284c7"
        };
      }

      // 5. Nível de Atenção Preventiva
      bool attentionTemp = (in.temperature >= sysCfg.tempAttentionC);
      bool attentionHum  = (in.humidity >= 85.0f && dewSpread <= 2.5f);
      bool attentionGas  = (in.mqWarmupComplete && in.mqRatio <= sysCfg.gasAttentionRatio);

      if (attentionTemp || attentionHum || attentionGas) {
        ClassifierState st = attentionGas ? CLS_ALTERACAO_GASES :
                             (attentionHum ? CLS_CONDENSACAO_ORVALHO_CRIT : CLS_ANOMALIA_TERMICA);
        return {
          st,
          RISK_ATENCAO,
          "ATENCAO_AMBIENTAL",
          "Parametro ambiental em faixa de atencao preventiva.",
          "#eab308"
        };
      }
    } else {
      return {
        CLS_FALHA_SENSOR,
        RISK_ALERTA,
        "FALHA_SENSOR_PRIMARIO",
        "Sensor ambiental DHT22 (D4) sem leitura valida; usando contingencia.",
        "#8b5cf6"
      };
    }

    // 6. Estado Nominal Estável
    return {
      CLS_AMBIENTE_ESTAVEL,
      RISK_NORMAL,
      "AMBIENTE_ESTAVEL",
      "Todos os parametros ambientais e fisicos estao dentro da faixa nominal.",
      "#10b981"
    };
  }

  static inline const char* getStateName(ClassifierState state) {
    switch (state) {
      case CLS_AMBIENTE_ESTAVEL:         return "AMBIENTE_ESTAVEL";
      case CLS_CONDENSACAO_ORVALHO_CRIT: return "CONDENSACAO_ORVALHO_CRIT";
      case CLS_ANOMALIA_TERMICA:         return "ANOMALIA_TERMICA";
      case CLS_ALTERACAO_GASES:          return "ALTERACAO_GASES";
      case CLS_MOVIMENTO_DETECTADO:      return "MOVIMENTO_DETECTADO";
      case CLS_FALHA_SENSOR:             return "FALHA_SENSOR";
      default:                           return "DESCONHECIDO";
    }
  }
};

#endif // ATALAIA_MODEL_H
