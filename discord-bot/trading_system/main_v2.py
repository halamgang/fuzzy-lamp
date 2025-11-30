import time
import threading
from queue import Queue

from trading_system.utils.logger import setup_logger
from trading_system.config import config_manager
from trading_system.data_handler import DataHandler
from trading_system.strategy_manager import StrategyManager
from trading_system.portfolio_manager_v2 import PortfolioManagerV2
from trading_system.execution_handler import ExecutionHandler

class TradingSystemV2:
    def __init__(self, log_queue: Queue, notification_queue: Queue, stop_event: threading.Event):
        self.log = setup_logger(log_queue)
        self.stop_event = stop_event
        
        self.log.info("실전 트레이딩 시스템 V3를 초기화합니다...")
        
        # 각 모듈에 동적 설정 관리자 및 큐 전달
        self.execution_handler = ExecutionHandler(notification_queue)
        self.portfolio_manager = PortfolioManagerV2(self.execution_handler, notification_queue)
        self.data_handler = DataHandler()
        self.strategy_manager = StrategyManager()
        
        self.log.info("모든 모듈(V3)이 성공적으로 초기화되었습니다.")

    def run(self):
        self.log.info("실전 트레이딩 시스템 가동 시작.")
        self.log.info("==================================================")
        
        # 시작 시 레버리지 설정 동기화
        self.synchronize_leverage()

        while not self.stop_event.is_set():
            try:
                cycle_start_time = time.time()
                self.log.info("새로운 거래 사이클을 시작합니다...")

                symbols = config_manager.get('symbols_to_trade', [])
                for symbol in symbols:
                    if self.stop_event.is_set(): break
                    self.data_handler.fetch_and_prepare_data(symbol)
                
                if self.stop_event.is_set(): break

                self.portfolio_manager.refresh_positions()
                self.portfolio_manager.manage_open_positions(self.data_handler.market_data)
                
                signals = self.strategy_manager.run_strategies(self.data_handler.market_data)
                self.portfolio_manager.on_new_signals(signals, self.data_handler.market_data)
                
                cycle_end_time = time.time()
                elapsed_time = cycle_end_time - cycle_start_time
                sleep_time = max(0, config_manager.get('loop_interval_seconds', 60) - elapsed_time)
                
                self.log.info(f"거래 사이클 완료. 소요 시간: {elapsed_time:.2f}초.")
                self.log.info("==================================================")
                
                self.stop_event.wait(timeout=sleep_time)

            except Exception as e:
                self.log.critical(f"메인 루프에서 예측하지 못한 심각한 오류 발생: {e}", exc_info=True)
                self.log.info("10분 후 재시도합니다...")
                time.sleep(600)
        
        self.log.info("정지 신호를 수신하여 트레이딩 시스템을 안전하게 종료합니다.")

    def synchronize_leverage(self):
        """Config의 레버리지 설정을 실제 바이비트 계정에 동기화합니다."""
        leverage = config_manager.get('global_leverage')
        symbols = config_manager.get('symbols_to_trade', [])
        self.log.info(f"계정 레버리지를 {leverage}x로 동기화합니다...")
        try:
            for symbol in symbols:
                self.execution_handler.session.set_leverage(
                    symbol=symbol, buy_leverage=leverage, sell_leverage=leverage
                )
            self.log.info("레버리지 동기화 완료.")
        except Exception as e:
            self.log.error(f"레버리지 설정 실패: {e}")
