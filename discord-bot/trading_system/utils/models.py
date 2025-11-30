from pydantic import BaseModel
from typing import Literal

class Signal(BaseModel):
    """
    각 전략이 생성하는 원시 신호(Raw Signal).
    포트폴리오 매니저에게 전달되어 최종 주문으로 가공된다.
    """
    symbol: str
    side: Literal['Buy', 'Sell']
    strategy_name: str
    confidence: float = 1.0  # 신호 강도 (0.0 ~ 1.0), 포트폴리오 매니저가 참고

class Order(BaseModel):
    """
    포트폴리오 매니저가 모든 리스크를 계산한 후 생성하는 최종 주문.
    Execution Handler에게 전달되어 실제 거래소에 전송된다.
    """
    symbol: str
    side: Literal['Buy', 'Sell']
    quantity: float
    order_type: Literal['Market', 'Limit'] = 'Market'
    stop_loss: float
    take_profit: float

class Position(BaseModel):
    """
    현재 보유 포지션에 대한 표준화된 정보.
    """
    symbol: str
    side: Literal['Buy', 'Sell']
    quantity: float
    entry_price: float
    stop_loss: float
    take_profit: float
