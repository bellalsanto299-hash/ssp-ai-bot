import os, time, threading, requests
from flask import Flask
from datetime import datetime

app = Flask(__name__)

TOKEN = os.9149057758:AAEia5PfYVKVPQ1AhyyAwcNY0iekIxASCoc
CHANNEL = "@ssp_ai_signal"

def send_signal(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHANNEL, "text": text})

def get_rsi():
    try:
        url = "https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X?range=1d&interval=1m"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10).json()
        closes = r['chart']['result'][0]['indicators']['quote'][0]['close']
        closes = [x for x in closes if x is not None]
        price = closes[-1]

        # RSI 14
        gains = 0
        losses = 0
        for i in range(1, 15):
            d = closes[-15+i] - closes[-16+i]
            if d > 0:
                gains += d
            else:
                losses += abs(d)
        avg_gain = gains / 14
        avg_loss = losses / 14
        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        return price, rsi
    except:
        return None, None

def bot_loop():
    time.sleep(10)
    send_signal("🤖 S.S.P AI Signal Bot চালু হয়ে গেছে ✅\n\nপ্রতি 5 মিনিটে EUR/USD সিগন্যাল আসবে।\n\n⚠️ এটা গ্যারান্টি না, শুধু AI অ্যানালাইসিস।")
    while True:
        price, rsi = get_rsi()
        if price and rsi:
            now = datetime.now().strftime("%H:%M")
            if rsi < 30:
                sig = "🟢 CALL ⬆️ UP"
                reason = "RSI Oversold"
            elif rsi > 70:
                sig = "🔴 PUT ⬇️ DOWN"
                reason = "RSI Overbought"
            else:
                sig = "⚪ WAIT - ট্রেড নিও না"
                reason = "মাঝামাঝি, ক্লিয়ার না"

            msg = f"📊 EUR/USD AI SIGNAL\n\n🕐 Time: {now}\n💲 Price: {price:.5f}\n📈 RSI: {rsi:.1f}\n\n🎯 Signal: {sig}\n🧠 Reason: {reason}\n⏰ Expiry: 1 Min\n\n⚠️ S.S.P AI - গ্যারান্টি না"
            send_signal(msg)
        time.sleep(300)  # 5 মিনিট পর পর

threading.Thread(target=bot_loop, daemon=True).start()

@app.route("/")
def home():
    return "S.S.P AI Bot Running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
