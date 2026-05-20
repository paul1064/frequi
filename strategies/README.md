# Effiziente Pandas Trading Strategien

Dieses Verzeichnis enthält hochoptimierte Trading-Strategien für Freqtrade, die auf pandas Vektoroperationen basieren.

## Enthaltene Strategien

### 1. EfficientPandasStrategy (Hauptstrategie)

Eine umfassende Trendfolge-Strategie mit multiplen Indikatoren:

**Features:**
- ✅ Vektorisierte pandas Operationen für maximale Performance
- ✅ EMA Crossover für Trend-Erkennung
- ✅ RSI für Momentum-Analyse
- ✅ Bollinger Bands für Volatilität
- ✅ Volumen-Bestätigung
- ✅ Dynamischer ATR-basierter Stoploss
- ✅ Trailing Stoploss für Gewinnsicherung
- ✅ Hyperopt-fähige Parameter

**Timeframe:** 5 Minuten (empfohlen)

**Verwendung:**
```bash
# Backtesting
freqtrade backtesting --strategy EfficientPandasStrategy --timerange 20240101-20241231

# Hyperopt für optimale Parameter
freqtrade hyperopt --strategy EfficientPandasStrategy --epochs 100

# Live Trading
freqtrade trade --strategy EfficientPandasStrategy
```

**Konfiguration:**
```python
minimal_roi = {
    "0": 0.10,      # 10% nach 0 Minuten
    "30": 0.05,     # 5% nach 30 Minuten
    "60": 0.03,     # 3% nach 60 Minuten
    "120": 0.01,    # 1% nach 120 Minuten
}

stoploss = -0.05  # -5% Stoploss
trailing_stop = True
```

### 2. UltraFastScalpingStrategy (Alternative für High-Frequency)

Eine minimalistische Scalping-Strategie für sehr kurze Timeframes:

**Features:**
- ✅ Minimale Indikator-Berechnung
- ✅ 1-Minuten Timeframe
- ✅ Long und Short Support
- ✅ Sehr enge Stoploss und ROI

**Timeframe:** 1 Minute

## Performance-Optimierungen

Alle Strategien verwenden folgende Optimierungstechniken:

1. **Vektorisierung**: Alle Operationen nutzen pandas vektorisierte Funktionen statt Loops
2. **EWMA statt SMA**: Exponential Moving Average ist effizienter zu berechnen
3. **Cache-freundlich**: Minimale Speicherallokation durch In-Place Operationen
4. **Numpy Integration**: Verwendung von numpy für mathematische Operationen

## Buy-Signal Kriterien (EfficientPandasStrategy)

Ein Buy-Signal wird generiert wenn ALLE folgenden Bedingungen erfüllt sind:

1. ✅ EMA Short > EMA Long (Trend aufwärts)
2. ✅ RSI < Threshold (nicht überkauft, default 40)
3. ✅ Preis in unterer Hälfte der Bollinger Bands
4. ✅ Volumen > Durchschnitt (default 1.5x)
5. ✅ Positives Momentum (ROC > 0)
6. ✅ Ausreichende Trendstärke

## Sell-Signal Kriterien

Ein Sell-Signal wird generiert wenn EINE der folgenden Bedingungen erfüllt ist:

1. ✅ EMA Short < EMA Long (Trend abwärts)
2. ✅ RSI > Threshold UND Preis nahe oberer BB (überkauft)
3. ✅ Negatives Momentum UND Preis unter EMA Short

## Risikomanagement

### Dynamischer Stoploss
Der Stoploss passt sich automatisch an die Marktvolatilität an:
- Basierend auf ATR (Average True Range)
- Enge Stoploss bei niedriger Volatilität
- Weitere Stoploss bei hoher Volatilität
- Automatische Anpassung bei Profit

### Custom Exit
Zusätzliche Exit-Kriterien:
- Zeitlimit: Exit nach 3 Stunden ohne Profit
- Major Take-Profit: Exit bei >15% Profit

## Hyperopt Empfehlungen

Für die besten Ergebnisse empfehle ich folgende Hyperopt-Konfiguration:

```bash
freqtrade hyperopt \
  --strategy EfficientPandasStrategy \
  --epochs 200 \
  --spaces buy sell roi stoploss \
  --hyperopt-loss SharpeHyperOptLossDaily \
  --timerange 20240101-20241231
```

## Best Practices

1. **Backtesting**: Teste die Strategie immer zuerst mit historischen Daten
2. **Dry-Run**: Starte mit einem Dry-Run bevor du echtes Geld einsetzt
3. **Position Sizing**: Riskiere nie mehr als 1-2% pro Trade
4. **Monitoring**: Überwache die Performance regelmäßig
5. **Anpassung**: Passe Parameter an verschiedene Marktbedingungen an

## Warnungen

⚠️ **Trading birgt Risiken**: Diese Strategien garantieren keine Gewinne
⚠️ **Backtesting ≠ Zukunft**: Vergangene Performance garantiert keine zukünftigen Ergebnisse
⚠️ **Marktbedingungen**: Strategien funktionieren nicht in allen Marktphasen gleich gut
⚠️ **Eigenverantwortung**: Nutze nur Geld, dessen Verlust du verkraften kannst

## Support & Weiterentwicklung

Für Fragen oder Verbesserungen öffne bitte ein Issue im Repository.

## Lizenz

Siehe Haupt-Lizenzdatei im Projektroot.
