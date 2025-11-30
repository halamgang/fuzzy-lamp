import logging
import sys
from logging.handlers import QueueHandler
from queue import Queue

def setup_logger(queue: Queue = None):
    logger = logging.getLogger("TradingSystem")
    logger.setLevel(logging.INFO)
    
    # 이미 핸들러가 설정되어 있다면 중복 추가 방지
    if logger.hasHandlers():
        logger.handlers.clear()

    # 포매터 설정
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - [%(module)s] - %(message)s'
    )

    # 스트림 핸들러 (콘솔 출력)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    
    # 파일 핸들러 (파일 저장)
    file_handler = logging.FileHandler("trading_system.log", mode='a', encoding='utf-8')
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 큐 핸들러 (디스코드 봇으로 메시지 전달용)
    if queue:
        queue_handler = QueueHandler(queue)
        queue_handler.setFormatter(formatter)
        logger.addHandler(queue_handler)
    
    return logger

# 기본 로거 (큐 없이)
log = setup_logger()