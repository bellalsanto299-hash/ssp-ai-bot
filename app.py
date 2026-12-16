
import os, time, threading, requests
from flask import Flask

app = Flask(__name__)

# তোমার আগের TOKEN টাই এখানে থাকবে - এই লাইন চেঞ্জ করবা না
TOKEN = "9149057758:AAHMi6ScIIZH4V8RcoekMaxcHXyMeGolUDY"
CHAT_ID = "@ssp_trading_bd"

# শুধু লাইভ পেয়ার - OTC নাই
PAIRS = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD", "EUR/JPY", "GBP/JPY"]

@app.route('/')
def home():
    return "Bot is Running!"

def send_text(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML"})
    except:
        pass

def get_rsi(symbol):
    try:
        yahoo = symbol.replace("/", "") + "=X"
        if "JPY" in symbol:
            pass
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo}?range=1d&interval=1m"
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).json()
        closes = r["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        closes = [x for x in closes if x is not None]
        if len(closes) < 15:
            return None
        gains, losses = [], []
        for i in range(1, len(closes)):
            diff = closes[i] - closes[i-1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))
        avg_gain = sum(gains[-14:]) / 14
        avg_loss = sum(losses[-14:]) / 14
        if avg_loss == 0:
            return 100
        rs = avg_gain / avg_loss
        return 100 - (100 / (1 + rs))
    except:
        return None

def bot_loop():
    last = ""
    while True:
        best = None
        best_score = 0
        for pair in PAIRS:
            rsi = get_rsi(pair)
            if rsi is None:
                continue
            if rsi < 32:
                sig = "CALL"
                score = 32 - rsi
            elif rsi > 68:
                sig = "PUT"
                score = rsi - 68
            else:
                continue
            if score > best_score:
                best_score = score
                best = (pair, sig, rsi)
        if best:
            pair, sig, rsi = best
            key = f"{pair}-{sig}"
            if key != last:
                msg = f"🚨 <b>QUOTEX SIGNAL</b> 🚨\n\nASSET: <b>{pair}</b>\nTIME: <b>1MIN</b>\nSignal: <b>{sig}</b>\nRSI: {rsi:.1f}\n\n[NO Need MTG]"
                send_text(msg)
                last = key
        time.sleep(60)

threading.Thread(target=bot_loop, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
