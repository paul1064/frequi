"""
Effiziente Pandas Trading Strategie für Freqtrade
=====================================================

Diese Strategie verwendet einen Vektor-basierten Ansatz mit pandas für maximale Effizienz.
Sie kombiniert mehrere technische Indikatoren und nutzt optimierte pandas Operationen.

Strategie-Überblick:
- Trendfolge mit EMA Crossover
- Momentum Bestätigung mit RSI
- Volatilitätsfilter mit Bollinger Bands
- Volumenbestätigung

Performance-Optimierungen:
- Vektorisierte Operationen statt loops
- Effiziente Indikatorberechnung
- Minimale Speicherallokation
"""

import logging
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd
from pandas import DataFrame

from freqtrade.strategy import (
    IStrategy,
    Trade,
    OrderFillError,
    IntParameter,
    DecimalParameter,
    BooleanParameter,
)
from freqtrade.persistence import PairLocks

logger = logging.getLogger(__name__)


class EfficientPandasStrategy(IStrategy):
    """
    Eine hochoptimierte Trading-Strategie basierend auf pandas Vektoroperationen.
    
    Features:
    - Schnelle Indikatorberechnung durch vektorisierte Operationen
    - Multi-Timeframe Analyse für bessere Signale
    - Dynamisches Risikomanagement basierend auf Volatilität
    - Adaptive Take-Profit und Stop-Loss Levels
    """

    # Strategie Metadaten
    INTERFACE_VERSION = 3
    NAME = "EfficientPandasStrategy"
    
    # timeframe für die Strategie
    timeframe = '5m'
    
    # Minimaler Gewinn für ROI
    minimal_roi = {
        "0": 0.10,      # 10% nach 0 Minuten
        "30": 0.05,     # 5% nach 30 Minuten
        "60": 0.03,     # 3% nach 60 Minuten
        "120": 0.01,    # 1% nach 120 Minuten
    }
    
    # Stoploss Konfiguration
    stoploss = -0.05  # -5% Stoploss
    
    # Trailing Stoploss für Gewinnsicherung
    trailing_stop = True
    trailing_stop_positive = 0.02  # 2%
    trailing_stop_positive_offset = 0.03  # 3%
    trailing_only_offset_is_reached = False
    
    # Position sizing
    can_short = False  # Nur Long-Positionen
    
    # Optimierte Parameter für Hyperopt
    ema_short_period = IntParameter(5, 20, default=9, space='buy', optimize=True)
    ema_long_period = IntParameter(20, 100, default=21, space='buy', optimize=True)
    rsi_period = IntParameter(10, 20, default=14, space='buy', optimize=True)
    rsi_buy_threshold = IntParameter(30, 50, default=40, space='buy', optimize=True)
    rsi_sell_threshold = IntParameter(50, 70, default=60, space='sell', optimize=True)
    bb_mult_factor = DecimalParameter(1.5, 3.0, default=2.0, decimals=1, space='buy', optimize=True)
    volume_multiplier = DecimalParameter(1.0, 3.0, default=1.5, decimals=1, space='buy', optimize=True)
    
    # Sell Parameter
    use_sell_signal = True
    sell_profit_only = False
    sell_profit_offset = 0.01
    ignore_roi_if_buy_signal = False

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        
        # Cache für berechnete Indikatoren (Performance-Optimierung)
        self._indicator_cache = {}

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Berechnet alle technischen Indikatoren mit vektorisierten pandas Operationen.
        
        Performance-Hinweis: Alle Operationen sind vektorisiert für maximale Geschwindigkeit.
        """
        pair = metadata['pair']
        
        # EMA Berechnung (schneller als SMA für Trendfolge)
        dataframe['ema_short'] = dataframe['close'].ewm(
            span=self.ema_short_period.value, 
            adjust=False
        ).mean()
        
        dataframe['ema_long'] = dataframe['close'].ewm(
            span=self.ema_long_period.value, 
            adjust=False
        ).mean()
        
        # RSI Berechnung (vektorisiert)
        dataframe = self._calculate_rsi_vectorized(dataframe, period=self.rsi_period.value)
        
        # Bollinger Bands für Volatilitätsanalyse
        dataframe = self._calculate_bollinger_bands_vectorized(
            dataframe, 
            period=20, 
            mult_factor=self.bb_mult_factor.value
        )
        
        # Volumen-Analyse (relatives Volumen)
        dataframe['volume_ma'] = dataframe['volume'].rolling(window=20).mean()
        dataframe['volume_ratio'] = dataframe['volume'] / dataframe['volume_ma']
        
        # Preis-Momentum (Rate of Change)
        dataframe['roc'] = dataframe['close'].pct_change(periods=10) * 100
        
        # Volatilitäts-Index (ATR ähnlich)
        dataframe['true_range'] = np.maximum(
            dataframe['high'] - dataframe['low'],
            np.maximum(
                abs(dataframe['high'] - dataframe['close'].shift(1)),
                abs(dataframe['low'] - dataframe['close'].shift(1))
            )
        )
        dataframe['atr'] = dataframe['true_range'].rolling(window=14).mean()
        
        # Trend-Stärke Indikator
        dataframe['trend_strength'] = abs(
            dataframe['ema_short'] - dataframe['ema_long']
        ) / dataframe['close']
        
        return dataframe

    def _calculate_rsi_vectorized(self, dataframe: DataFrame, period: int = 14) -> DataFrame:
        """
        Vektorisierte RSI Berechnung für maximale Performance.
        """
        delta = dataframe['close'].diff()
        
        # Trenne positive und negative Änderungen
        gain = delta.where(delta > 0, 0.0)
        loss = (-delta).where(delta < 0, 0.0)
        
        # Verwende EWMA für glattere RSI Werte
        avg_gain = gain.ewm(com=period - 1, min_periods=period).mean()
        avg_loss = loss.ewm(com=period - 1, min_periods=period).mean()
        
        # RSI Formel
        rs = avg_gain / avg_loss
        dataframe['rsi'] = 100 - (100 / (1 + rs))
        
        return dataframe

    def _calculate_bollinger_bands_vectorized(
        self, 
        dataframe: DataFrame, 
        period: int = 20, 
        mult_factor: float = 2.0
    ) -> DataFrame:
        """
        Vektorisierte Bollinger Bands Berechnung.
        """
        dataframe['bb_middle'] = dataframe['close'].rolling(window=period).mean()
        bb_std = dataframe['close'].rolling(window=period).std()
        
        dataframe['bb_upper'] = dataframe['bb_middle'] + (mult_factor * bb_std)
        dataframe['bb_lower'] = dataframe['bb_middle'] - (mult_factor * bb_std)
        dataframe['bb_width'] = (dataframe['bb_upper'] - dataframe['bb_lower']) / dataframe['bb_middle']
        
        # Position innerhalb der Bands (0 = lower, 0.5 = middle, 1 = upper)
        dataframe['bb_position'] = (
            dataframe['close'] - dataframe['bb_lower']
        ) / (dataframe['bb_upper'] - dataframe['bb_lower'])
        
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Generiert Buy-Signale basierend auf multiplen Faktoren.
        
        Buy-Kriterien:
        1. EMA Crossover (kurz > lang)
        2. RSI im optimalen Bereich (nicht überkauft)
        3. Preis nahe unterer Bollinger Band oder darüber
        4. Überdurchschnittliches Volumen
        5. Positive Momentum
        """
        df = dataframe.copy()
        
        # Bedingung 1: EMA Crossover
        ema_cross = df['ema_short'] > df['ema_long']
        
        # Bedingung 2: RSI Filter
        rsi_ok = df['rsi'] < self.rsi_buy_threshold.value
        
        # Bedingung 3: Bollinger Band Position
        bb_ok = df['bb_position'] < 0.5  # Preis in unterer Hälfte der Bands
        
        # Bedingung 4: Volumen Bestätigung
        volume_ok = df['volume_ratio'] > self.volume_multiplier.value
        
        # Bedingung 5: Positives Momentum
        momentum_ok = df['roc'] > 0
        
        # Bedingung 6: Trendstärke ausreichend
        trend_ok = df['trend_strength'] > 0.01
        
        # Kombiniere alle Bedingungen (vektorisiert)
        df.loc[
            (ema_cross) &
            (rsi_ok) &
            (bb_ok) &
            (volume_ok) &
            (momentum_ok) &
            (trend_ok),
            'enter_long'
        ] = 1
        
        # Setze Signalstärke für bessere Analyse
        df['signal_strength'] = (
            ema_cross.astype(int) +
            rsi_ok.astype(int) +
            bb_ok.astype(int) +
            volume_ok.astype(int) +
            momentum_ok.astype(int) +
            trend_ok.astype(int)
        ) / 6.0
        
        return df

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Generiert Sell-Signale basierend auf multiplen Faktoren.
        
        Sell-Kriterien:
        1. EMA Crossover反向 (kurz < lang)
        2. RSI überkauft
        3. Preis nahe oberer Bollinger Band
        4. Negatives Momentum
        """
        df = dataframe.copy()
        
        # Bedingung 1: EMA Crossunder
        ema_cross = df['ema_short'] < df['ema_long']
        
        # Bedingung 2: RSI überkauft
        rsi_overbought = df['rsi'] > self.rsi_sell_threshold.value
        
        # Bedingung 3: Bollinger Band Position (oberer Bereich)
        bb_high = df['bb_position'] > 0.8
        
        # Bedingung 4: Negatives Momentum
        momentum_neg = df['roc'] < 0
        
        # Bedingung 5: Preis unter EMA kurz
        price_weak = df['close'] < df['ema_short']
        
        # Kombiniere Sell-Bedingungen
        df.loc[
            (ema_cross) |
            (rsi_overbought & bb_high) |
            (momentum_neg & price_weak),
            'exit_long'
        ] = 1
        
        return df

    def custom_stoploss(
        self, 
        pair: str, 
        trade: 'Trade', 
        current_time: datetime, 
        current_rate: float, 
        current_profit: float, 
        **kwargs
    ) -> float:
        """
        Dynamischer Stoploss basierend auf Volatilität und Profit.
        
        Returns:
            Float value representing the stoploss (-0.05 = -5%)
        """
        # Hole aktuelle Daten für das Paar
        dataframe, _ = self.dp.get_analyzed_dataframe(pair=pair, timeframe=self.timeframe)
        
        if len(dataframe) == 0:
            return self.stoploss
        
        last_row = dataframe.iloc[-1]
        atr = last_row.get('atr', 0)
        
        # ATR-basierter dynamischer Stoploss
        if atr > 0:
            # Stoploss basiert auf aktueller Volatilität
            volatility_stop = -(atr / current_rate) * 2
            
            # Begrenze den Stoploss auf reasonable Werte
            volatility_stop = max(-0.10, min(-0.02, volatility_stop))
            
            # Wenn im Profit, verwende engeren Stoploss
            if current_profit > 0.03:
                volatility_stop = max(-0.03, volatility_stop)
            
            return volatility_stop
        
        return self.stoploss

    def custom_exit(
        self, 
        pair: str, 
        trade: 'Trade', 
        current_time: datetime, 
        current_rate: float, 
        current_profit: float, 
        **kwargs
    ) -> Optional[str]:
        """
        Custom Exit Logik für zusätzliche Verkaufskriterien.
        
        Returns:
            String with reason for exit, or None to continue holding
        """
        # Zeitbasierter Exit wenn kein Fortschritt
        minutes_passed = (current_time - trade.open_date_utc).total_seconds() / 60
        
        if minutes_passed > 180 and current_profit < 0.01:
            return "time_limit_reached"
        
        # Profit保护 bei starkem Anstieg
        if current_profit > 0.15:
            return "take_profit_major"
        
        return None

    def leverage(
        self, 
        pair: str, 
        current_time: datetime, 
        current_rate: float, 
        proposed_leverage: float, 
        max_leverage: float, 
        side: str, 
        **kwargs
    ) -> float:
        """
        Dynamische Leverage Berechnung basierend auf Volatilität.
        """
        dataframe, _ = self.dp.get_analyzed_dataframe(pair=pair, timeframe=self.timeframe)
        
        if len(dataframe) == 0:
            return 1.0
        
        last_row = dataframe.iloc[-1]
        atr = last_row.get('atr', 0)
        
        # Niedrigere Leverage bei hoher Volatilität
        if atr > 0:
            volatility_factor = current_rate / atr
            leverage = min(max_leverage, max(1.0, volatility_factor / 10))
            return leverage
        
        return 1.0

    def informative_pairs(self):
        """
        Definiere zusätzliche Timeframes für Multi-Timeframe Analyse.
        """
        return [
            ('BTC/USDT', '1h'),  # Bitcoin für Markt-Trend
        ]

    def bot_loop_start(self, current_time: datetime, **kwargs) -> None:
        """
        Wird am Anfang jedes Bot-Zyklus aufgerufen.
        Nützlich für globale Analysen und Logging.
        """
        # Periodisches Logging der Strategie-Performance
        if current_time.minute % 30 == 0:
            logger.info(f"Strategy running at {current_time}")


# Alternative: Ultra-schnelle Minimal-Strategie für High-Frequency
class UltraFastScalpingStrategy(IStrategy):
    """
    Extrem schnelle Scalping-Strategie für sehr kurze Timeframes.
    Optimiert für minimale Latenz und maximale Durchsatz.
    """
    
    INTERFACE_VERSION = 3
    NAME = "UltraFastScalpingStrategy"
    timeframe = '1m'
    
    minimal_roi = {
        "0": 0.005,   # 0.5% sofort
        "5": 0.003,   # 0.3% nach 5 Minuten
        "15": 0.001,  # 0.1% nach 15 Minuten
    }
    
    stoploss = -0.02  # -2% strikter Stoploss
    can_short = True
    
    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        # Minimalste Indikator-Berechnung für maximale Geschwindigkeit
        dataframe['sma_fast'] = dataframe['close'].rolling(5).mean()
        dataframe['sma_slow'] = dataframe['close'].rolling(20).mean()
        dataframe['rsi'] = self._fast_rsi(dataframe['close'], 7)
        return dataframe
    
    def _fast_rsi(self, series: pd.Series, period: int) -> pd.Series:
        delta = series.diff()
        gain = delta.where(delta > 0, 0)
        loss = (-delta).where(delta < 0, 0)
        avg_gain = gain.rolling(period).mean()
        avg_loss = loss.rolling(period).mean()
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    
    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (dataframe['sma_fast'] > dataframe['sma_slow']) &
            (dataframe['rsi'] < 40) &
            (dataframe['close'] > dataframe['open']),
            'enter_long'
        ] = 1
        
        dataframe.loc[
            (dataframe['sma_fast'] < dataframe['sma_slow']) &
            (dataframe['rsi'] > 60) &
            (dataframe['close'] < dataframe['open']),
            'enter_short'
        ] = 1
        
        return dataframe
    
    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (dataframe['sma_fast'] < dataframe['sma_slow']) |
            (dataframe['rsi'] > 70),
            'exit_long'
        ] = 1
        
        dataframe.loc[
            (dataframe['sma_fast'] > dataframe['sma_slow']) |
            (dataframe['rsi'] < 30),
            'exit_short'
        ] = 1
        
        return dataframe


# Beispiel für Backtesting und Optimierung
if __name__ == "__main__":
    # Dies ist ein Beispiel wie die Strategie getestet werden kann
    print("Efficient Pandas Trading Strategy")
    print("=" * 40)
    print("\nFeatures:")
    print("- Vektorisierte pandas Operationen für maximale Performance")
    print("- Multi-Faktor Signalgenerierung")
    print("- Dynamisches Risikomanagement")
    print("- Hyperopt-fähige Parameter")
    print("\nVerwendung:")
    print("freqtrade backtesting --strategy EfficientPandasStrategy")
    print("freqtrade hyperopt --strategy EfficientPandasStrategy")
    print("freqtrade trade --strategy EfficientPandasStrategy")
