from .base_strategy import BaseStrategy
from trading_system.utils.models import Signal
from trading_system.utils.logger import log

class TrendFollowingStrategy(BaseStrategy):
    def generate_signals(self, data: dict) -> list:
        """
        추세 중 조정(pullback)이 발생했을 때 추세 방향으로 진입하는 신호를 생성합니다.
        - 상위 프레임 추세 확인 (HTF EMA)
        - 하위 프레임 추세 확인 (LTF EMA Cross)
        - 조정 발생 확인 (가격이 LTF 단기 EMA에 닿았을 때)
        """
        signals = []
        ltf = data['ltf'].iloc[-1]
        htf = data['htf'].iloc[-1]
        
        # 필터 1: 상위 프레임 추세 확인
        htf_trend = 'UP' if htf['close'] > htf['htf_trend_ema'] else 'DOWN'
        
        # 필터 2: 하위 프레임 추세 확인
        ltf_trend_up = ltf['fast_ema'] > ltf['slow_ema']
        ltf_trend_down = ltf['fast_ema'] < ltf['slow_ema']

        # 필터 3: RSI로 과열 여부 확인
        rsi_ok_for_long = ltf['rsi'] < self.params.get('rsi_overbought', 60)
        rsi_ok_for_short = ltf['rsi'] > self.params.get('rsi_oversold', 40)
        
        # 롱 포지션 진입 조건: 상위 추세 UP + 하위 추세 UP + 조정 발생 + 과열 아님
        if htf_trend == 'UP' and ltf_trend_up and rsi_ok_for_long:
            # 조정 확인: 현재 봉의 저가가 단기 EMA를 터치하고, 종가는 그 위에 있을 때
            if ltf['low'] < ltf['fast_ema'] and ltf['close'] > ltf['fast_ema']:
                log.info(f"[{self.symbol}/{self.strategy_name}] 추세 추종 매수 신호 생성.")
                signals.append(Signal(symbol=self.symbol, side='Buy', strategy_name=self.strategy_name))

        # 숏 포지션 진입 조건: 상위 추세 DOWN + 하위 추세 DOWN + 조정 발생 + 과열 아님
        if htf_trend == 'DOWN' and ltf_trend_down and rsi_ok_for_short:
            # 조정 확인: 현재 봉의 고가가 단기 EMA를 터치하고, 종가는 그 아래에 있을 때
            if ltf['high'] > ltf['fast_ema'] and ltf['close'] < ltf['fast_ema']:
                log.info(f"[{self.symbol}/{self.strategy_name}] 추세 추종 매도 신호 생성.")
                signals.append(Signal(symbol=self.symbol, side='Sell', strategy_name=self.strategy_name))
        
        return signals
