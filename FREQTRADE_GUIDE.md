# Freqtrade Installations- und Nutzungsanleitung

## 1. Freqtrade Installation

### Option A: Docker (Empfohlen - Einfachste Methode)

```bash
# Docker installieren (falls nicht vorhanden)
# Ubuntu/Debian:
sudo apt update
sudo apt install docker.io docker-compose -y
sudo systemctl enable docker
sudo systemctl start docker

# Freqtrade Setup mit dem offiziellen Installer
mkdir freqtrade && cd freqtrade
wget https://raw.githubusercontent.com/freqtrade/freqtrade/stable/docker-compose.yml
wget https://raw.githubusercontent.com/freqtrade/freqtrade/stable/.env
wget https://raw.githubusercontent.com/freqtrade/freqtrade/stable/freqtrade.sh
chmod +x freqtrade.sh

# Freqtrade Container starten
./freqtrade.sh up -d
```

### Option B: Manuelle Installation (Linux/Mac)

```bash
# Python 3.10+ installieren
sudo apt update
sudo apt install python3 python3-pip python3-venv git -y

# Virtuelle Umgebung erstellen
python3 -m venv .venv
source .venv/bin/activate

# Freqtrade klonen und installieren
git clone https://github.com/freqtrade/freqtrade.git
cd freqtrade
pip install -e .

# Abhängigkeiten installieren
./setup.sh -i
```

### Option C: pip Installation (Schnellste Methode)

```bash
# Virtuelle Umgebung erstellen
python3 -m venv .venv
source .venv/bin/activate

# Freqtrade installieren
pip install freqtrade
```

---

## 2. Freqtrade Erstkonfiguration

```bash
# Konfigurationsdatei erstellen
freqtrade new-config --config config.json
```

Beispiel `config.json`:
```json
{
  "max_open_trades": 3,
  "stake_currency": "USDT",
  "stake_amount": "unlimited",
  "tradable_balance_ratio": 0.99,
  "fiat_display_currency": "USD",
  "exchange": {
    "name": "binance",
    "key": "DEIN_API_KEY",
    "secret": "DEIN_API_SECRET",
    "ccxt_config": {},
    "ccxt_async_config": {},
    "pair_whitelist": [
      "BTC/USDT",
      "ETH/USDT",
      "BNB/USDT",
      "ADA/USDT",
      "SOL/USDT"
    ],
    "pair_blacklist": []
  },
  "dry_run": true,
  "timeframe": "5m",
  "stoploss": -0.10,
  "trailing_stop": true,
  "trailing_stop_positive": 0.02,
  "trailing_stop_positive_offset": 0.03,
  "trailing_only_offset_is_reached": false,
  "strategy": "EfficientPandasStrategy",
  "strategy_path": "strategies/",
  "db_url": "sqlite:///tradesv3.sqlite",
  "initial_state": "running",
  "forcebuy_enable": false,
  "internals": {
    "process_throttle_secs": 5
  }
}
```

---

## 3. EfficientPandasStrategy verwenden

### Schritt 1: Strategie kopieren

```bash
# Strategie-Verzeichnis erstellen
mkdir -p strategies

# Die erstellte Strategie kopieren (aus dem Workspace)
cp /workspace/strategies/efficient_pandas_strategy.py strategies/
```

### Schritt 2: Strategie in der Config aktivieren

In deiner `config.json`:
```json
{
  "strategy": "EfficientPandasStrategy",
  "strategy_path": "strategies/"
}
```

### Schritt 3: Dry-Run Modus testen (Empfohlen!)

```bash
# Im Docker-Modus
docker-compose exec freqtrade freqtrade trade --config config.json

# Oder im lokalen Modus (virtuelle Umgebung aktiviert)
freqtrade trade --config config.json
```

### Schritt 4: Backtesting durchführen

```bash
# Historische Daten herunterladen
freqtrade download-data --exchange binance --pairs BTC/USDT ETH/USDT BNB/USDT --days 365 --timeframes 5m

# Backtest laufen lassen
freqtrade backtesting --config config.json --strategy EfficientPandasStrategy --timeframe 5m

# Detaillierte Ergebnisse anzeigen
freqtrade backtesting --config config.json --strategy EfficientPandasStrategy --timeframe 5m --export trades

# Backtest Report generieren
freqtrade backtesting-show --config config.json
```

### Schritt 5: Hyperopt für Optimierung

```bash
# Strategie-Parameter optimieren
freqtrade hyperopt --config config.json --strategy EfficientPandasStrategy \
  --hyperopt-loss SharpeHyperOptLossDaily \
  --spaces all \
  --epochs 100 \
  --timerange 20230101-20240101

# Beste Strategie finden und speichern
freqtrade hyperopt --config config.json --strategy EfficientPandasStrategy \
  --hyperopt-loss SortinoHyperOptLoss \
  --spaces buy,sell,roi,stoploss,trailing \
  --epochs 200 \
  --print-all
```

### Schritt 6: Live-Trading (NUR nach ausgiebigem Testing!)

```bash
# config.json anpassen:
# - "dry_run": false setzen
# - API Keys von Binance (oder anderer Börse) eintragen
# - Mit kleinem Stake Amount starten!

# Live-Trading starten
freqtrade trade --config config.json --logfile freqtrade.log
```

---

## 4. Wichtige Befehle im Überblick

```bash
# Status anzeigen
freqtrade status --config config.json

# Trade-Liste anzeigen
freqtrade list-trades --config config.json

# Performance anzeigen
freqtrade performance --config config.json

# Strategien auflisten
freqtrade list-strategies --config config.json

# Pairs auflisten
freqtrade list-pairs --config config.json --print-json

# Plotting für visuelle Analyse
freqtrade plot-dataframe --config config.json --strategy EfficientPandasStrategy \
  --pairs BTC/USDT --timeframe 5m --limit 100

# Profit-Plot erstellen
freqtrade plot-profit --config config.json --pairs BTC/USDT --timeframe 5m
```

---

## 5. Best Practices & Sicherheit

### 🔴 WICHTIGE SICHERHEITSHINWEISE:

1. **Immer zuerst im Dry-Run Modus testen!**
   - Mindestens 2-4 Wochen Dry-Run bevor echtes Geld verwendet wird
   
2. **API Keys sicher konfigurieren:**
   - Nur Trading-Berechtigung geben (KEINE Withdraw-Berechtigung!)
   - IP-Whitelisting aktivieren
   - API Keys regelmäßig rotieren

3. **Risikomanagement:**
   - Maximal 1-5% des Portfolios pro Trade riskieren
   - `max_open_trades` begrenzen
   - Angemessenen Stoploss setzen

4. **Backtesting Validierung:**
   - Über verschiedene Marktphasen testen (Bull/Bear/Sideways)
   - Out-of-Sample Testing durchführen
   - Look-Ahead Bias vermeiden

### Empfohlene Einstellungen für den Start:

```json
{
  "dry_run": true,
  "stake_amount": 50,
  "max_open_trades": 2,
  "stoploss": -0.05,
  "trailing_stop": true,
  "trailing_stop_positive": 0.02,
  "timeframe": "5m"
}
```

---

## 6. Troubleshooting

### Häufige Probleme:

**Problem:** ModuleNotFoundError
```bash
# Lösung: Abhängigkeiten neu installieren
pip install -r requirements.txt
# oder
./setup.sh -u
```

**Problem:** API Connection Error
```bash
# Lösung: 
# - Internetverbindung prüfen
# - API Keys überprüfen
# - Börse Status prüfen (manchmal Wartungsarbeiten)
```

**Problem:** Strategy not found
```bash
# Lösung:
# - strategy_path in config.json überprüfen
# - Strategie-Datei muss im richtigen Verzeichnis sein
# - Klassenname muss exakt übereinstimmen
```

**Problem:** Nicht genug Daten für Backtest
```bash
# Lösung: Mehr Daten herunterladen
freqtrade download-data --exchange binance --pairs BTC/USDT --days 730 --timeframes 5m
```

---

## 7. Nützliche Ressourcen

- **Offizielle Dokumentation:** https://www.freqtrade.io/
- **GitHub Repository:** https://github.com/freqtrade/freqtrade
- **Discord Community:** https://discord.gg/p7nuUNVfP7
- **Strategie Dokumentation:** https://www.freqtrade.io/en/stable/strategy-customization/

---

## 8. Quick Start Checklist

- [ ] Freqtrade installiert (Docker oder lokal)
- [ ] config.json erstellt und angepasst
- [ ] EfficientPandasStrategy ins strategies/ Verzeichnis kopiert
- [ ] Dry-Run Modus aktiviert
- [ ] Backtesting mit historischen Daten durchgeführt
- [ ] Hyperopt für Parameter-Optimierung genutzt
- [ ] Mindestens 2 Wochen Dry-Run erfolgreich abgeschlossen
- [ ] Risikomanagement-Einstellungen überprüft
- [ ] API Keys mit korrekten Berechtigungen konfiguriert
- [ ] Mit kleinem Stake Amount im Live-Modus gestartet

---

**⚠️ WARNUNG:** Trading birgt erhebliche Risiken. Diese Strategie ist ein Beispiel und garantiert keine Gewinne. Teste ausführlich im Dry-Run bevor du echtes Geld einsetzt!
