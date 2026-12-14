import os, time, threading, requests
from flask import Flask
from datetime import datetime

app = Flask(__name__)

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHANNEL = "@ssp_trading_bd"
candles = []

def send_signal(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHANNEL, "text": text, "parse_mode": "HTML"})

def get_price():
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/GBPUSD=X", timeout=10).json()
        return r['chart']['result'][0]['meta']['regularMarketPrice']
    except:
        return None

def bot_loop():
    last_price = None
    while True:
        price = get_price()
        if price and last_price:
            candle = "GREEN" if price > last_price else "RED"
            candles.append(candle)
            if len(candles) > 3:
                candles.pop(0)
            signal = None
            if len(candles) >= 2 and candles[-1]=="GREEN" and candles[-2]=="GREEN":
                signal = "🟢 <b>GBP/USD - 1M - BUY</b>\nMODE 1 - TREND\nS.S.P AI"
            elif len(candles) >= 2 and candles[-1]=="RED" and candles[-2]=="RED":
                signal = "🔴 <b>GBP/USD - 1M - SELL</b>\nMODE 1 - TREND\nS.S.P AI"
            elif len(candles) >= 3 and candles[-1]=="GREEN" and candles[-2]=="GREEN" and candles[-3]=="GREEN":
                signal = "🔴 <b>GBP/USD - 1M - SELL</b>\nMODE 2 - REVERSAL\nS.S.P AI"
            elif len(candles) >= 3 and candles[-1]=="RED" and candles[-2]=="RED" and candles[-3]=="RED":
                signal = "🟢 <b>GBP/USD - 1M - BUY</b>\nMODE 2 - REVERSAL\nS.S.P AI"
            if signal:
                send_signal(signal)
        last_price = price
        time.sleep(60)

@app.route("/")
def home():
    return "S.S.P AI Bot is Running!"

if __name__ == "__main__":
    threading.Thread(target=bot_loop, daemon=True).start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
