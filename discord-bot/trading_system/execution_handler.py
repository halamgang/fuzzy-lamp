from pybit import usdt_perpetual
from queue import Queue

from trading_system.utils.logger import log
from trading_system.utils.models import Order, Position
from trading_system.config import config_manager

class ExecutionHandler:
    def __init__(self, notification_queue: Queue):
        self.notification_queue = notification_queue
        self.live_trading_enabled = False  # 기본적으로는 분석 모드로 시작
        
        api_key = config_manager.get('api_key')
        api_secret = config_manager.get('api_secret')

        if not api_key or "YOUR_" in api_key or not api_secret or "YOUR_" in api_secret:
            log.warning("Bybit API 키/시크릿이 설정되지 않았습니다. [분석 모드]로 작동합니다.")
            self.session = None
        else:
            log.info("API 키가 확인되었습니다. [실전 매매 모드]로 작동합니다.")
            self.live_trading_enabled = True
            self.session = usdt_perpetual.HTTP(
                endpoint="https://api.bybit.com",
                api_key=api_key,
                api_secret=api_secret
            )

    def execute_order(self, order: Order):
        if not self.live_trading_enabled:
            log.info(f"[{order.symbol}] 분석 모드: 실제 주문을 실행하지 않습니다.")
            return

        try:
            # ... (이전과 동일한 주문 실행 로직) ...
        except Exception as e:
            log.error(f"[{order.symbol}] 주문 실행 중 오류: {e}", exc_info=True)

    def close_position(self, symbol: str, reason: str):
        if not self.live_trading_enabled:
            log.info(f"[{symbol}] 분석 모드: 실제 포지션 종료를 실행하지 않습니다.")
            return
        
        try:
            # ... (이전과 동일한 포지션 종료 로직) ...
        except Exception as e:
            log.error(f"[{symbol}] 포지션 종료 중 오류: {e}", exc_info=True)

    def get_open_positions(self, symbol: str) -> Position | None:
        if not self.live_trading_enabled:
            return None # 분석 모드에서는 항상 포지션 없음
        
        try:
            # ... (이전과 동일한 포지션 조회 로직) ...
        except Exception as e:
            log.error(f"[{symbol}] 포지션 조회 실패: {e}")
            return None
    
    def get_available_balance(self, coin: str = "USDT") -> float:
        if not self.live_trading_enabled:
            return 10000.0 # 분석 모드에서는 가상 잔고 10,000 USDT를 반환
        
        try:
            # ... (이전과 동일한 잔고 조회 로직) ...
        except Exception as e:
            log.error(f"[{coin}] 잔고 조회 실패: {e}")
            return 0.0
            
    def set_leverage(self, leverage: float, symbols: list):
        if not self.live_trading_enabled:
            log.info(f"분석 모드: 레버리지 설정을 건너뜁니다.")
            return

        log.info(f"계정 레버리지를 {leverage}x로 동기화합니다...")
        try:
            for symbol in symbols:
                self.session.set_leverage(
                    symbol=symbol, buy_leverage=leverage, sell_leverage=leverage
                )
            log.info("레버리지 동기화 완료.")
            return True, f"모든 심볼의 레버리지가 {leverage}x로 설정되었습니다."
        except Exception as e:
            log.error(f"레버리지 설정 실패: {e}")
            return False, f"레버리지 설정 실패: {e}"
