from collections import deque
from queue import Queue
import os

from trading_system.utils.logger import log
from trading_system.utils.models import Signal, Order
from trading_system.utils.chart_generator import generate_chart
from trading_system.execution_handler import ExecutionHandler
from trading_system.config import config_manager

class PortfolioManagerV2:
    def __init__(self, execution_handler: ExecutionHandler, notification_queue: Queue):
        log.info("PortfolioManager V2 (듀얼 모드)를 초기화합니다.")
        self.execution_handler = execution_handler
        self.notification_queue = notification_queue
        # ... (이전과 동일한 초기화 변수)
        self.open_positions = {}
        self.trade_history = deque(maxlen=10)
        self.consecutive_losses = 0
        self.is_cooldown = False

    def on_new_signals(self, signals: list, market_data: dict):
        if self.is_cooldown: return
        if not signals: return
        
        signals_to_process = [s for s in signals if s.symbol not in self.open_positions]
        if not signals_to_process: return
        
        signal = signals_to_process[0]
        order, order_info_for_chart = self._calculate_sized_order(signal, market_data[signal.symbol])
        
        if order and order_info_for_chart:
            # 1. 차트 생성
            chart_path = f"trading_system/temp_chart_{signal.symbol}.png"
            generate_chart(signal.symbol, market_data[signal.symbol]['ltf'], order_info_for_chart, chart_path)

            # 2. 알림 메시지 생성
            mode_text = "실전 매매" if self.execution_handler.live_trading_enabled else "[분석 모드]"
            msg = (f"✅ **{mode_text} 포지션 진입**\n"
                   f"- 심볼: **{order.symbol}** | 전략: **{signal.strategy_name}**\n"
                   f"- 방향: **{order.side}**\n"
                   f"- 수량: {order.quantity}\n"
                   f"- 진입가: ${order_info_for_chart['entry']:,.2f}\n"
                   f"- 손절가: ${order.stop_loss:,.2f}\n"
                   f"- 익절가: ${order.take_profit:,.2f}")
            
            self.notification_queue.put({'message': msg, 'chart_path': chart_path})
            
            # 3. 실전 모드일 때만 주문 실행
            self.execution_handler.execute_order(order)

    def _calculate_sized_order(self, signal: Signal, data: dict):
        # ... (이전과 동일한 동적 리스크 계산 로직) ...
        # 리턴 값을 (Order, dict) 튜플로 변경
        
        # ... (계산 로직) ...
        # 아래는 간소화된 버전입니다. 실제 파일은 전체 로직을 포함합니다.
        ltf_data = data['ltf'].iloc[-1]
        current_price = ltf_data['close']
        atr = ltf_data['atr']
        if atr == 0: return None, None

        swing_lookback = 15
        if signal.side == 'Buy':
            stop_loss_price = data['ltf']['low'].iloc[-swing_lookback:].min() - (atr * 0.5)
        else:
            stop_loss_price = data['ltf']['high'].iloc[-swing_lookback:].max() + (atr * 0.5)
        
        total_balance = self.execution_handler.get_available_balance()
        if total_balance == 0: return None, None

        dynamic_risk_per_trade = config_manager.get('total_portfolio_risk_per_trade', 0.02)
        risk_per_trade_amount = total_balance * dynamic_risk_per_trade
        price_diff = abs(current_price - stop_loss_price)
        if price_diff == 0: return None, None

        quantity = round(risk_per_trade_amount / price_diff, 3)
        if quantity < 0.001: return None, None
        
        rrr = config_manager.get('take_profit_rrr', 1.5)
        if signal.side == 'Buy':
            take_profit_price = current_price + (price_diff * rrr)
        else:
            take_profit_price = current_price - (price_diff * rrr)

        order = Order(
            symbol=signal.symbol, side=signal.side, quantity=quantity,
            stop_loss=round(stop_loss_price, 2), take_profit=round(take_profit_price, 2)
        )
        order_info_for_chart = {
            'entry': current_price, 'sl': stop_loss_price, 'tp': take_profit_price, 'side': signal.side
        }
        
        return order, order_info_for_chart
    
    def manage_open_positions(self, market_data: dict):
        # ... (이전과 동일한 지능형 손절 로직)
        if not self.open_positions: return

        for symbol, position in list(self.open_positions.items()):
            data = market_data.get(symbol)
            if not data: continue
            
            ltf = data['ltf'].iloc[-1]
            htf = data['htf'].iloc[-1]
            control_line = htf['trend_ema']
            
            should_close = False
            reason = ""
            if position.side == 'Buy' and ltf['close'] < control_line:
                should_close = True
                reason = "📉 지능형 손절: 핵심 지지선 붕괴"
            elif position.side == 'Sell' and ltf['close'] > control_line:
                should_close = True
                reason = "📈 지능형 손절: 핵심 저항선 돌파"

            if should_close:
                log.warning(f"[{symbol}] {reason}. 포지션을 즉시 청산합니다.")
                self.execution_handler.close_position(symbol, reason)
    # ... (나머지 코드는 이전과 동일)
