import pandas as pd
import mplfinance as mpf
import os

from trading_system.utils.logger import log

def generate_chart(symbol: str, df: pd.DataFrame, order_info: dict, file_path: str):
    """
    주어진 데이터프레임과 주문 정보를 바탕으로 금융 차트를 생성하고 이미지 파일로 저장합니다.

    Args:
        symbol (str): 차트 제목에 사용할 심볼
        df (pd.DataFrame): 캔들, 보조지표를 포함한 데이터
        order_info (dict): {'entry': 가격, 'sl': 가격, 'tp': 가격, 'side': 'Buy'/'Sell'}
        file_path (str): 저장할 이미지 파일의 경로
    """
    try:
        log.info(f"[{symbol}] 차트 생성을 시작합니다...")
        
        # 차트에 표시할 최근 100개의 데이터만 사용
        df_chart = df.tail(100).copy()
        
        # mplfinance에서 사용할 수 있도록 인덱스를 Datetime으로 변환
        df_chart.index = pd.to_datetime(df_chart.index, unit='s')

        # --- 차트에 그릴 추가 정보(addplot) 생성 ---
        plots = []
        
        # 보조지표
        plots.append(mpf.make_addplot(df_chart['fast_ema'], color='blue', width=0.7))
        plots.append(mpf.make_addplot(df_chart['slow_ema'], color='orange', width=0.7))
        plots.append(mpf.make_addplot(df_chart['bb_upper'], color='gray', linestyle='dotted', width=0.5))
        plots.append(mpf.make_addplot(df_chart['bb_lower'], color='gray', linestyle='dotted', width=0.5))

        # RSI를 별도 패널에 추가
        plots.append(mpf.make_addplot(df_chart['rsi'], panel=1, color='purple', ylabel='RSI'))

        # --- 스타일 및 색상 설정 ---
        mc = mpf.make_marketcolors(up='g', down='r', inherit=True)
        style = mpf.make_mpf_style(marketcolors=mc, gridstyle='--')

        # --- 진입/손절/익절 라인 추가 ---
        hlines_data = {
            'hlines': [order_info['entry'], order_info['sl'], order_info['tp']],
            'colors': ['green' if order_info['side'] == 'Buy' else 'red', 'red', 'green'],
            'linestyle': ['-', '--', '--']
        }

        # --- 차트 생성 및 저장 ---
        mpf.plot(
            df_chart,
            type='candle',
            style=style,
            title=f"{symbol} Trade Signal",
            ylabel='Price',
            addplot=plots,
            panel_ratios=(3, 1), # 가격 패널과 RSI 패널의 비율
            hlines=hlines_data,
            figratio=(16, 9),
            savefig=dict(fname=file_path, dpi=100, pad_inches=0.25)
        )
        log.info(f"차트가 '{file_path}'에 성공적으로 저장되었습니다.")
        return True

    except Exception as e:
        log.error(f"[{symbol}] 차트 생성 중 오류 발생: {e}", exc_info=True)
        return False
