import os, time, requests, yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timezone, timedelta
import pytz

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "AUD/USD": "AUDUSD=X",
    "USD/JPY": "USDJPY=X",
    "USD/CAD": "USDCAD=X",
    "EUR/JPY": "EURJPY=X",
    "GBP/JPY": "GBPJPY=X",
}

last_signal_time = {}

# V4 - NEWS FILTER
# বাংলাদেশ টাইমে সন্ধ্যা 6:30 থেকে রাত 9:30 পর্যন্ত US নিউজ থাকে
# এই সময় বট সিগন্যাল দিবে না
def is_news_time():
    dhaka = pytz.timezone("Asia/Dhaka")
    now = datetime.now(dhaka)
    # শনি-রবি মার্কেট বন্ধ, তাও চেক
    if now.weekday() >= 5:
        return True
    # 18:30 থেকে 21:30 পর্যন্ত ব্লক
    start = now.replace(hour=18, minute=30, second=0)
    end = now.replace(hour=21, minute=30, second=0)
    if start <= now <= end:
        return True
    return False

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}, timeout=10)
    except Exception as e:
        print("Telegram Error:", e)

def get_rsi(close, period=14):
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = -delta.where(delta < 0, 0).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def check_pair(name, symbol):
    try:
        df = yf.download(symbol, period="1d", interval="1m", progress=False)
        if df.empty or len(df) < 50:
            return
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        close = df["Close"]
        rsi = get_rsi(close).iloc[-1]
        # Trend Filter - 20 EMA
        ema20 = close.ewm(span=20).mean().iloc[-1]
        price = close.iloc[-1]
        trend_up = price > ema20
        trend_down = price < ema20

        signal = None
        if rsi < 30 and trend_up:
            signal = "CALL"
        elif rsi > 70 and trend_down:
            signal = "PUT"

        if signal:
            now = time.time()
            # Cooldown - 15 মিনিটে 1 টার বেশি না
            if name in last_signal_time and now - last_signal_time[name] < 900:
                return
            last_signal_time[name] = now
            trend_txt = "UP ✅" if trend_up else "DOWN ✅"
            msg = f"🚨 *SSP V4 SIGNAL* 🚨\n\n💱 Pair: {name}\n📊 Direction: {signal}\n📈 RSI (1m): {rsi:.1f}\n📉 Trend: {trend_txt}\n⏱️ Expiry: 1 Minute\n\n⚡ *News Filter ON - Safe Time*"
            send(msg)
            print(f"Signal sent: {name} {signal}")
    except Exception as e:
        print(f"Error {name}: {e}")

send("🤖 *SSP Bot V4 Started!*\n✅ Trend Filter + Cooldown + News Filter ON\n🛡️ News Time (6:30PM-9:30PM) এ সিগন্যাল বন্ধ থাকবে")

while True:
    if is_news_time():
        print("News Time / Market Closed - Waiting...")
        time.sleep(60)
        continue
    for name, sym in PAIRS.items():
        check_pair(name, sym)
    time.sleep(60)
