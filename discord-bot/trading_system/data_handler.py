from pybit import usdt_perpetual
import pandas as pd
import numpy as np

from trading_system.utils.logger import log
from trading_system.config import config_manager

class DataHandler:
    def __init__(self):
        log.info("DataHandler (실전용)을 초기화합니다.")
        api_key = config_manager.get('api_key')
        api_secret = config_manager.get('api_secret')
        self.session = usdt_perpetual.HTTP(
            endpoint="https://api.bybit.com",
            api_key=api_key,
            api_secret=api_secret
        )
        self.market_data = {}
        self.data_fetch_limit = 300

    def fetch_and_prepare_data(self, symbol: str):
        try:
            log.info(f"[{symbol}] 실전 시장 데이터를 가져오고 가공합니다...")
            ltf_interval = "15" # 하드코딩 또는 config에서 가져오기
            htf_interval = "240"

            ltf_data = self._get_klines_and_indicators(symbol, ltf_interval)
            htf_data = self._get_klines_and_indicators(symbol, htf_interval)

            if ltf_data is None or htf_data is None: return False

            self.market_data[symbol] = {'ltf': ltf_data, 'htf': htf_data}
            return True
        except Exception as e:
            log.error(f"[{symbol}] 데이터 처리 중 오류 발생: {e}", exc_info=True)
            return False

    def get_data(self, symbol: str):
        return self.market_data.get(symbol)

    def _get_klines_and_indicators(self, symbol: str, interval: str):
        try:
            klines = self.session.query_kline(
                symbol=symbol, interval=interval, limit=self.data_fetch_limit
            )['result']
            df = pd.DataFrame(klines, dtype=float).iloc[::-1].set_index('start_at')

            # --- ConfigManager에서 동적으로 파라미터 가져오기 ---
            strategy_configs = config_manager.get('strategy_config')
            
            # EMA
            df['fast_ema'] = df['close'].ewm(span=strategy_configs['TrendFollowingStrategy']['params']['fast_ema'], adjust=False).mean()
            df['slow_ema'] = df['close'].ewm(span=strategy_configs['TrendFollowingStrategy']['params']['slow_ema'], adjust=False).mean()
            df['htf_trend_ema'] = df['close'].ewm(span=50, adjust=False).mean()

            # RSI
            rsi_period = strategy_configs['DivergenceStrategy']['params']['rsi_period']
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=rsi_period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period).mean()
            rs = gain / loss
            df['rsi'] = 100 - (100 / (1 + rs))
            
            # Bollinger Bands
            bb_period = strategy_configs['MeanReversionStrategy']['params']['bb_period']
            bb_std_dev = strategy_configs['MeanReversionStrategy']['params']['bb_std_dev']
            df['bb_ma'] = df['close'].rolling(window=bb_period).mean()
            df['bb_std'] = df['close'].rolling(window=bb_period).std()
            df['bb_upper'] = df['bb_ma'] + (df['bb_std'] * bb_std_dev)
            df['bb_lower'] = df['bb_ma'] - (df['bb_std'] * bb_std_dev)

            # Volume
            df['volume_ma'] = df['volume'].rolling(window=20).mean()

            # ATR
            tr1 = pd.DataFrame(df['high'] - df['low'])
            tr2 = pd.DataFrame(abs(df['high'] - df['close'].shift(1)))
            tr3 = pd.DataFrame(abs(df['low'] - df['close'].shift(1)))
            tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
            df['atr'] = tr.rolling(14).mean()

            return df.dropna()
        except Exception as e:
            log.error(f"[{symbol}/{interval}] K-line 및 지표 계산 실패: {e}", exc_info=True)
            return None