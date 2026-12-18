import os, time, requests, yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz
from flask import Flask
import threading

# Render কে বাঁচিয়ে রাখার জন্য ছোট ওয়েব সার্ভার
app = Flask(__name__)
@app.route('/')
def home():
    return "SSP Bot V4 is Running!"
def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
threading.Thread(target=run_web, daemon=True).start()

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

def is_news_time():
    dhaka = pytz.timezone("Asia/Dhaka")
    now = datetime.now(dhaka)
    if now.weekday() >= 5:
        return True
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
        df = yf.download(symbol, period="3mo", interval="1d", progress=False)
        if df.empty or len(df) < 50:
            return
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        close = df["Close"]
        rsi = get_rsi(close).iloc[-1]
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
            if name in last_signal_time and now - last_signal_time[name] < 900:
                return
            last_signal_time[name] = now
            trend_txt = "UP ✅" if trend_up else "DOWN 🔴"
        # --- NEW: Entry Time + Confidence ---
        from datetime import datetime, timedelta
        entry_dt = datetime.now(pytz.timezone("Asia/Dhaka")) + timedelta(minutes=1)
        entry_time = entry_dt.strftime("%H:%M")
        if signal == "CALL":
            confidence = int(75 + (30 - rsi) * 1.5)
        else:
            confidence = int(75 + (rsi - 70) * 1.5)
        confidence = max(75, min(confidence, 95))
        # --- END NEW ---
        reason = "RSI onek niche namse, tai CALL gese" if signal == "CALL" else "RSI onek upore uthse, tai PUT gese"
        msg = f"🚨 *SSP V4 SIGNAL* 🚨\n\nPair: {name}\nDirection: {signal} {'🟢 UP' if signal=='CALL' else '🔴 DOWN'}\nEntry Time: {entry_time}\nExpiry: 1 Minute\nRSI: {rsi:.1f}\nTrend: {trend_txt}\nConfidence: {confidence}%\nReason: {reason}\n\n⚡ 10 সেকেন্ডের মধ্যে এন্ট্রি নাও"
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
