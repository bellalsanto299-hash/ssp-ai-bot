
import requests
import time
import threading
from flask import Flask

TOKEN = "9149057758:AAHMi6ScIIZH4V8RcoekMaxcHXyMeGolUDY"
CHAT_ID = "@ssp_trading_bd"

app = Flask(__name__)
@app.route('/')
def home():
    return "SSP V3 Bot is Running!"

# শুধু লাইভ পেয়ার, OTC নাই
PAIRS = {
    "EUR/USD": "EURUSD=X",
    "GBP/USD": "GBPUSD=X",
    "USD/JPY": "USDJPY=X",
    "EUR/JPY": "EURJPY=X",
    "GBP/JPY": "GBPJPY=X",
    "AUD/USD": "AUDUSD=X",
    "USD/CAD": "USDCAD=X",
}

last_signal_time = {}

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, data={"chat_id": CHAT_ID, "text": msg, "parse_mode": "HTML"})
    except:
        pass

def get_data(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=1m"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
        closes = r["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        closes = [x for x in closes if x is not None]
        if len(closes) < 210:
            return None, None, None
        # RSI
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i-1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))
        avg_gain = sum(gains[-14:]) / 14
        avg_loss = sum(losses[-14:]) / 14
        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        # EMA 200 - Trend
        ema = closes[0]
        k = 2 / (200 + 1)
        for price in closes[1:]:
            ema = price * k + ema * (1 - k)
        return rsi, closes[-1], ema
    except:
        return None, None, None

def bot_loop():
    while True:
        print("V3 Checking...")
        for name, symbol in PAIRS.items():
            rsi, price, ema = get_data(symbol)
            if rsi is None:
                continue

            signal = None
            # Trend Filter সহ সিগন্যাল
            if rsi < 30 and price > ema:
                signal = "CALL"
            elif rsi > 70 and price < ema:
                signal = "PUT"
            else:
                continue

            # Cooldown - 15 মিনিটে 1 টার বেশি না
            now = time.time()
            if name in last_signal_time and (now - last_signal_time[name] < 900):
                continue
            last_signal_time[name] = now

            msg = f"🚨 <b>SSP V3 SIGNAL</b> 🚨\n\nASSET: {name}\nTIME: 1MIN\nSignal: {signal}\nRSI: {rsi:.1f}\nTrend: {'UP' if price > ema else 'DOWN'} ✅\n\n⚠️ Trend কনফার্ম করা সিগন্যাল"
            send(msg)
            print(f"Sent {name} {signal}")
        time.sleep(60)

threading.Thread(target=bot_loop, daemon=True).start()
app.run(host="0.0.0.0", port=10000)
