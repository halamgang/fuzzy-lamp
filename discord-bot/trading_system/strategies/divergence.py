import pandas as pd
from .base_strategy import BaseStrategy
from trading_system.utils.models import Signal
from trading_system.utils.logger import log

class DivergenceStrategy(BaseStrategy):
    def __init__(self, strategy_name: str, symbol: str, config: dict):
        super().__init__(strategy_name, symbol, config)
        self.bullish_divergence_spotted = None
        self.bearish_divergence_spotted = None

    def generate_signals(self, data: dict) -> list:
        """RSI 다이버전스와 구조 돌파를 기반으로 신호를 생성합니다."""
        signals = []
        ltf_data = data['ltf']
        latest = ltf_data.iloc[-1]
        
        self._find_divergence(ltf_data)

        # 다이버전스 발생 후, 구조(단기 EMA)가 돌파될 때 신호 발생
        if self.bullish_divergence_spotted:
            log.info(f"[{self.symbol}/{self.strategy_name}] 상승 다이버전스 감지됨. 구조 돌파 확인 중...")
            if latest['close'] > latest['fast_ema'] and ltf_data['close'].iloc[-2] < ltf_data['fast_ema'].iloc[-2]:
                log.info(f"[{self.symbol}/{self.strategy_name}] 구조 돌파 확인! 매수 신호 생성.")
                signals.append(Signal(symbol=self.symbol, side='Buy', strategy_name=self.strategy_name))
                self.bullish_divergence_detected = None # 신호 발생 후 초기화

        if self.bearish_divergence_detected:
            log.info(f"[{self.symbol}/{self.strategy_name}] 하락 다이버전스 감지됨. 구조 돌파 확인 중...")
            if latest['close'] < latest['fast_ema'] and ltf_data['close'].iloc[-2] > ltf_data['fast_ema'].iloc[-2]:
                log.info(f"[{self.symbol}/{self.strategy_name}] 구조 돌파 확인! 매도 신호 생성.")
                signals.append(Signal(symbol=self.symbol, side='Sell', strategy_name=self.strategy_name))
                self.bearish_divergence_detected = None # 신호 발생 후 초기화
        
        return signals

    def _find_divergence(self, df: pd.DataFrame):
        """데이터프레임 내에서 다이버전스를 탐색합니다."""
        lookback_period = self.params.get('lookback', 40)
        rsi_period = self.params.get('rsi_period', 14)
        
        lookback_df = df.iloc[-lookback_period:]
        
        # 간단한 저점/고점 탐색 (더 정교한 알고리즘으로 개선 가능)
        price_low_idx = lookback_df['low'].idxmin()
        rsi_at_price_low = lookback_df['rsi'].loc[price_low_idx]
        
        prev_df = lookback_df[lookback_df.index < price_low_idx]
        if len(prev_df) > 10: # 이전 탐색 구간이 최소 10캔들 이상일 때
            prev_price_low_idx = prev_df['low'].idxmin()
            prev_rsi_at_price_low = prev_df['rsi'].loc[prev_price_low_idx]

            # 상승 다이버전스 조건
            if (lookback_df['low'].loc[price_low_idx] < prev_df['low'].loc[prev_price_low_idx] and
                rsi_at_price_low > prev_rsi_at_price_low + 3):
                self.bullish_divergence_spotted = True

        price_high_idx = lookback_df['high'].idxmax()
        rsi_at_price_high = lookback_df['rsi'].loc[price_high_idx]
        
        prev_df = lookback_df[lookback_df.index < price_high_idx]
        if len(prev_df) > 10:
            prev_price_high_idx = prev_df['high'].idxmax()
            prev_rsi_at_price_high = prev_df['rsi'].loc[prev_price_high_idx]

            # 하락 다이버전스 조건
            if (lookback_df['high'].loc[price_high_idx] > prev_df['high'].loc[prev_price_high_idx] and
                rsi_at_price_high < prev_rsi_at_price_high - 3):
                self.bearish_divergence_detected = True
