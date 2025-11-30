import discord
from discord.ext import commands, tasks
import asyncio
import threading
from queue import Queue, Empty
import os

from trading_system.main_v2 import TradingSystemV2
from trading_system.config import config_manager
from trading_system.utils.logger import setup_logger

# --- 전역 변수 및 스레드 통신 설정 ---
log_queue = Queue()
notification_queue = Queue()
stop_event = threading.Event()
trading_thread = None
trading_system_instance = None # TradingSystemV2 인스턴스를 저장할 변수
bot_log = setup_logger(log_queue)

# --- 디스코드 봇 설정 ---
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

SETTINGS_MAP = {
    "레버리지": "global_leverage",
    "리스크": "total_portfolio_risk_per_trade",
    "손익비": "take_profit_rrr",
}

# --- 백그라운드 작업: 트레이딩 시스템 실행 ---
def run_trading_system():
    global trading_system_instance
    try:
        trading_system_instance = TradingSystemV2(log_queue, notification_queue, stop_event)
        trading_system_instance.run()
    except Exception as e:
        bot_log.critical(f"트레이딩 시스템 스레드에서 치명적 오류 발생: {e}", exc_info=True)

@bot.event
async def on_ready():
    print(f'{bot.user} (으)로 로그인했습니다.')
    notification_sender.start()

@tasks.loop(seconds=1.0)
async def notification_sender():
    try:
        channel_id = int(config_manager.get('discord_channel_id'))
        channel = bot.get_channel(channel_id)
        if not channel: return

        while not notification_queue.empty():
            item = notification_queue.get_nowait()
            message = item.get('message')
            chart_path = item.get('chart_path')

            embed = discord.Embed(description=message, color=discord.Color.blue())
            
            if chart_path and os.path.exists(chart_path):
                file = discord.File(chart_path, filename="trade_chart.png")
                embed.set_image(url="attachment://trade_chart.png")
                await channel.send(embed=embed, file=file)
                os.remove(chart_path) # 전송 후 임시 파일 삭제
            else:
                await channel.send(embed=embed)
    except Empty:
        pass
    except Exception as e:
        bot_log.error(f"디스코드 알림 전송 중 오류: {e}")

@bot.command(name="시작")
async def start(ctx):
    global trading_thread
    if trading_thread and trading_thread.is_alive():
        await ctx.send("이미 시스템이 작동 중입니다.")
        return

    stop_event.clear()
    trading_thread = threading.Thread(target=run_trading_system, daemon=True)
    trading_thread.start()
    await ctx.send("✅ **실전/분석 트레이딩 시스템을 시작합니다.** API 키 유무에 따라 모드가 자동 결정됩니다.")

@bot.command(name="마감")
async def stop(ctx):
    global trading_thread
    if not trading_thread or not trading_thread.is_alive():
        await ctx.send("시스템이 이미 중지된 상태입니다.")
        return
        
    await ctx.send("⏹️ **시스템 중지 신호를 보냈습니다.** 현재 작업을 완료한 후 안전하게 종료됩니다.")
    stop_event.set()

@bot.command(name="설정")
async def set_config(ctx, key: str, *, value: str):
    mapped_key = SETTINGS_MAP.get(key.lower())
    if not mapped_key:
        await ctx.send(f"❌ 알 수 없는 설정 항목입니다. 사용 가능: `{', '.join(SETTINGS_MAP.keys())}`")
        return

    success, message = config_manager.set(mapped_key, value)
    if success:
        await ctx.send(f"✅ **설정 변경 완료:** {message}")
        # 레버리지 변경 시, 즉시 동기화
        if mapped_key == 'global_leverage' and trading_system_instance:
            pm = trading_system_instance.portfolio_manager
            symbols = config_manager.get('symbols_to_trade', [])
            success_sync, msg_sync = pm.execution_handler.set_leverage(float(value), symbols)
            if success_sync:
                await ctx.send(f"✅ **레버리지 실시간 동기화 완료**")
            else:
                await ctx.send(f"❌ **레버리지 실시간 동기화 실패:** {msg_sync}")
    else:
        await ctx.send(f"❌ **설정 변경 실패:** {message}")

if __name__ == "__main__":
    bot_log.info("디스코드 봇을 시작합니다...")
    token = config_manager.get('discord_bot_token')
    if not token or "YOUR_" in token:
        bot_log.critical("settings.json에 디스코드 봇 토큰을 설정해야 합니다.")
    else:
        bot.run(token)
