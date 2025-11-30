from trading_system.utils.logger import log
from trading_system.utils.models import Signal, Order
from trading_system.execution_handler import ExecutionHandler
import trading_system.config as config

class PortfolioManager:
    """
    시스템의 두뇌. 전략들로부터 받은 신호(Signal)를 리스크 관리 원칙에 따라
    최종 주문(Order)으로 변환하고, ExecutionHandler에게 전달합니다.
    """
    def __init__(self, execution_handler: ExecutionHandler):
        log.info("PortfolioManager를 초기화합니다.")
        self.execution_handler = execution_handler
        self.open_positions = {} # { 'BTCUSDT': Position, ... }

    def refresh_positions(self):
        """시스템이 거래하는 모든 심볼의 현재 포지션을 업데이트합니다."""
        log.info("현재 보유 포지션을 업데이트합니다...")
        for symbol in config.SYMBOLS_TO_TRADE:
            position = self.execution_handler.get_open_positions(symbol)
            if position:
                self.open_positions[symbol] = position
                log.info(f"[{symbol}] 포지션 확인: {position.side} {position.quantity} @ {position.entry_price}")
            elif symbol in self.open_positions:
                # 이전에 있었는데 지금은 없는 경우, 포지션이 종료된 것
                del self.open_positions[symbol]

    def on_new_signals(self, signals: list, market_data: dict):
        """
        새로운 신호들을 받아 처리하고, 조건이 맞으면 주문을 생성합니다.
        """
        if not signals:
            log.info("처리할 새로운 신호가 없습니다.")
            return

        log.info(f"{len(signals)}개의 새로운 신호를 접수했습니다. 포트폴리오 분석을 시작합니다...")
        
        # 신호가 들어온 심볼 중 이미 포지션이 있는 경우는 필터링
        signals_to_process = [
            s for s in signals if s.symbol not in self.open_positions
        ]
        
        if not signals_to_process:
            log.info("모든 신호가 이미 포지션을 보유한 심볼에 대한 것이므로, 추가 진입하지 않습니다.")
            return
            
        # TODO: 향후 고도화 - 여러 신호 중 우선순위 결정 로직 (예: 전략 가중치, 신호 강도 기반)
        # 현재는 들어온 첫 번째 유효 신호를 처리
        signal = signals_to_process[0]
        symbol = signal.symbol
        
        log.info(f"[{symbol}/{signal.strategy_name}] 신호를 기반으로 주문 생성을 시도합니다.")

        # 주문 사이즈 및 리스크 계산
        order = self._calculate_sized_order(signal, market_data[symbol])
        
        if order:
            self.execution_handler.execute_order(order)
            # 주문 후, 해당 심볼에 대한 추가 신호는 이번 사이클에서 무시
            # 성공적으로 포지션이 잡혔는지 확인하기 위해 다음 사이클에서 포지션 업데이트
            
    def _calculate_sized_order(self, signal: Signal, data: dict) -> Order | None:
        """
        신호와 시장 데이터를 기반으로 리스크를 관리하고,
        정확한 주문 수량, 손절/익절 가격을 포함한 Order 객체를 생성합니다.
        """
        ltf_data = data['ltf'].iloc[-1]
        current_price = ltf_data['close']
        atr = ltf_data['atr']
        
        if atr == 0:
            log.warning(f"[{signal.symbol}] ATR이 0이므로 주문 사이즈를 계산할 수 없습니다.")
            return None

        # 1. 손절 가격 결정 (ATR 기반)
        # 더 정교한 로직(예: 스윙 고/저점)으로 개선 가능
        stop_loss_distance = atr * 2.0 
        if signal.side == 'Buy':
            stop_loss_price = current_price - stop_loss_distance
        else: # Sell
            stop_loss_price = current_price + stop_loss_distance

        # 2. 총 자산 대비 리스크 금액 계산
        total_balance = self.execution_handler.get_available_balance()
        if total_balance == 0:
            log.error("계좌 잔고가 0이므로 주문을 생성할 수 없습니다.")
            return None
        
        risk_per_trade_amount = total_balance * config.TOTAL_PORTFOLIO_RISK_PER_TRADE

        # 3. 주문 수량 계산
        # 리스크 금액 / (진입가 - 손절가)
        price_diff = abs(current_price - stop_loss_price)
        if price_diff == 0:
            return None
        
        quantity = risk_per_trade_amount / price_diff
        
        # Bybit의 최소 주문 수량 등 거래소 제약조건에 맞춰 조정 필요
        # 예: BTCUSDT는 0.001
        if quantity < 0.001:
            log.warning(f"계산된 주문 수량({quantity})이 최소 주문 단위보다 작아 주문을 생성하지 않습니다.")
            return None
        
        quantity = round(quantity, 3)

        # 4. 익절 가격 결정 (손익비 기반)
        if signal.side == 'Buy':
            take_profit_price = current_price + (price_diff * config.TAKE_PROFIT_RRR)
        else: # Sell
            take_profit_price = current_price - (price_diff * config.TAKE_PROFIT_RRR)
            
        log.info(f"주문 계산 완료: 수량={quantity}, SL={stop_loss_price:.2f}, TP={take_profit_price:.2f}")

        return Order(
            symbol=signal.symbol,
            side=signal.side,
            quantity=quantity,
            stop_loss=round(stop_loss_price, 2),
            take_profit=round(take_profit_price, 2)
        )
