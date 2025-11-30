from .base_strategy import BaseStrategy
from trading_system.utils.models import Signal
from trading_system.utils.logger import log

class MeanReversionStrategy(BaseStrategy):
    def generate_signals(self, data: dict) -> list:
        """
        가격이 볼린저 밴드를 이탈했을 때 평균으로 회귀하는 성질을 이용해
        과매도 구간에서 매수, 과매수 구간에서 매도 신호를 생성합니다. (횡보장용)
        """
        signals = []
        ltf = data['ltf'].iloc[-1]
        
        # 횡보장 판단 (예: HTF의 EMA와 가격이 가깝게 움직일 때. 여기서는 단순화)
        # 이 부분은 포트폴리오 매니저에서 시장 상황 판단 로직으로 고도화될 수 있습니다.

        # 롱 신호: 가격이 볼린저 밴드 하단을 하향 이탈 + RSI 과매도
        is_oversold = ltf['close'] < ltf['bb_lower']
        rsi_confirm_long = ltf['rsi'] < self.params.get('rsi_oversold', 30)
        
        if is_oversold and rsi_confirm_long:
            log.info(f"[{self.symbol}/{self.strategy_name}] 평균 회귀 매수 신호 생성.")
            signals.append(Signal(symbol=self.symbol, side='Buy', strategy_name=self.strategy_name))

        # 숏 신호: 가격이 볼린저 밴드 상단을 상향 이탈 + RSI 과매수
        is_overbought = ltf['close'] > ltf['bb_upper']
        rsi_confirm_short = ltf['rsi'] > self.params.get('rsi_overbought', 70)
        
        if is_overbought and rsi_confirm_short:
            log.info(f"[{self.symbol}/{self.strategy_name}] 평균 회귀 매도 신호 생성.")
            signals.append(Signal(symbol=self.symbol, side='Sell', strategy_name=self.strategy_name))
            
        return signals
