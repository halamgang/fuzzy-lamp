from abc import ABC, abstractmethod
import pandas as pd

class BaseStrategy(ABC):
    """
    모든 거래 전략이 상속받아야 하는 추상 기본 클래스(Abstract Base Class).
    이 클래스는 모든 전략이 'generate_signals'라는 동일한 인터페이스를 갖도록 강제하여
    시스템의 일관성과 확장성을 보장합니다.
    """
    def __init__(self, strategy_name: str, symbol: str, config: dict):
        """
        Args:
            strategy_name (str): 전략의 이름
            symbol (str): 거래할 심볼
            config (dict): 해당 전략에 대한 설정값
        """
        self.strategy_name = strategy_name
        self.symbol = symbol
        self.config = config
        self.params = config['params']

    @abstractmethod
    def generate_signals(self, data: dict) -> list:
        """
        데이터를 받아 매수/매도 신호를 생성합니다.
        
        Args:
            data (dict): {'ltf': ltf_df, 'htf': htf_df} 형태의 시장 데이터
        
        Returns:
            list: 생성된 Signal 객체의 리스트. 신호가 없으면 빈 리스트.
        """
        pass
