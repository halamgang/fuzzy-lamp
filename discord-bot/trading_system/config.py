import json
from threading import Lock

from trading_system.utils.logger import log

class ConfigManager:
    """
    settings.json 파일에서 설정을 로드하고, 실시간으로 수정하며, 저장하는 동적 설정 관리자.
    Thread-safe를 위해 Lock을 사용합니다.
    """
    def __init__(self, file_path='trading_system/settings.json'):
        self.file_path = file_path
        self._lock = Lock()
        self.settings = self._load_settings()

    def _load_settings(self):
        with self._lock:
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    log.info("settings.json 파일에서 설정을 로드합니다.")
                    return json.load(f)
            except (FileNotFoundError, json.JSONDecodeError) as e:
                log.error(f"settings.json 파일을 로드하는 데 실패했습니다: {e}. 시스템을 시작할 수 없습니다.")
                raise

    def _save_settings(self):
        with self._lock:
            try:
                with open(self.file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.settings, f, indent=4)
                log.info("설정이 settings.json 파일에 저장되었습니다.")
            except Exception as e:
                log.error(f"settings.json 파일 저장 실패: {e}")

    def get(self, key, default=None):
        """설정 값을 가져옵니다."""
        with self._lock:
            return self.settings.get(key, default)

    def set(self, key, value):
        """설정 값을 실시간으로 변경하고 파일에 저장합니다."""
        with self._lock:
            keys = key.split('.')
            d = self.settings
            for k in keys[:-1]:
                d = d.get(k, {})
            
            # 타입 변환 시도
            original_value = d.get(keys[-1])
            if original_value is not None:
                try:
                    value = type(original_value)(value)
                except (ValueError, TypeError):
                    log.warning(f"'{key}' 설정 변경 실패: 타입 변환 불가. '{value}' (type: {type(value)}) -> (expected type: {type(original_value)})")
                    return False, f"잘못된 값 타입입니다. 예상 타입: {type(original_value).__name__}"

            d[keys[-1]] = value
            self._save_settings()
            log.info(f"설정 변경: '{key}'가 '{value}' (으)로 업데이트되었습니다.")
            return True, f"'{key}'가 '{value}' (으)로 업데이트되었습니다."

# 이 모듈이 임포트될 때 ConfigManager의 단일 인스턴스를 생성합니다.
# 다른 모듈에서는 이 `config_manager` 인스턴스를 임포트하여 사용합니다.
config_manager = ConfigManager()