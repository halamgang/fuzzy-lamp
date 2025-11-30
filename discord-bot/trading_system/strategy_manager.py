import importlib
import pkgutil

from trading_system.utils.logger import log
from trading_system.config import config_manager
from trading_system.strategies.base_strategy import BaseStrategy

class StrategyManager:
    def __init__(self):
        log.info("StrategyManager (실전용)를 초기화합니다.")
        self.symbols = config_manager.get('symbols_to_trade', [])
        self.strategies = self._load_strategies()

    def _load_strategies(self) -> dict:
        strategies = {symbol: [] for symbol in self.symbols}
        strategy_configs = config_manager.get('strategy_config', {})
        
        import trading_system.strategies
        
        for _, module_name, _ in pkgutil.iter_modules(trading_system.strategies.__path__):
            if module_name == 'base_strategy':
                continue
            
            module = importlib.import_module(f"trading_system.strategies.{module_name}")
            for attribute_name in dir(module):
                attribute = getattr(module, attribute_name)
                if isinstance(attribute, type) and issubclass(attribute, BaseStrategy) and attribute is not BaseStrategy:
                    strategy_config = strategy_configs.get(attribute.__name__)
                    if strategy_config and strategy_config.get('active', False):
                        for symbol in self.symbols:
                            log.info(f"전략 로딩: [{symbol}]에 '{attribute.__name__}'를 활성화합니다.")
                            strategies[symbol].append(attribute(attribute.__name__, symbol, strategy_config))
        
        if all(not s for s in strategies.values()):
            log.warning("활성화된 전략이 하나도 없습니다. settings.json을 확인하세요.")
            
        return strategies

    def run_strategies(self, data: dict) -> list:
        all_signals = []
        # 설정이 실시간으로 변경될 수 있으므로, 실행 시점의 심볼 목록을 다시 가져옴
        current_symbols = config_manager.get('symbols_to_trade', [])
        for symbol in current_symbols:
            symbol_data = data.get(symbol)
            if not symbol_data:
                continue

            # 해당 심볼에 할당된 전략들을 실행
            if symbol in self.strategies:
                for strategy in self.strategies[symbol]:
                    # 전략이 비활성화 상태이면 건너뛰기
                    strategy_configs = config_manager.get('strategy_config', {})
                    if not strategy_configs.get(strategy.strategy_name, {}).get('active', False):
                        continue
                    
                    try:
                        signals = strategy.generate_signals(symbol_data)
                        if signals:
                            all_signals.extend(signals)
                    except Exception as e:
                        log.error(f"[{symbol}/{strategy.strategy_name}] 실행 중 오류: {e}", exc_info=True)
        
        return all_signals