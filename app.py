arrtrt
import os, time, threading, requests
from flask import Flask
from PIL import Image, ImageDraw, ImageFont
import io

app = Flask(__name__)

TOKEN = "9149057758:AAHMi6ScIIZH4V8RcoekMaxcHXyMeGolUDY"
CHAT_ID = "@ssp_trading_bd"

PAIRS = ["EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "EUR/USD-OTC", "GBP/USD-OTC"]

def send_text(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": text})

def make_image(signal):
    W, H = 600, 400
    color = (0, 180, 80) if signal == "CALL" else (220, 50, 40)
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    try:
        f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 110)
    except:
        f = ImageFont.load_default()
    bbox = d.textbbox((0,0), signal, font=f)
    tw = bbox[2]-bbox[0]
    d.text(((W-tw)/2, 60), signal, fill="white", font=f)
    if signal == "CALL":
        d.line([(120,320),(250,210),(350,260),(480,110)], fill="white", width=16)
        d.polygon([(480,110),(430,115),(475,160)], fill="white")
    else:
        d.line([(120,140),(250,250),(350,200),(480,330)], fill="white", width=16)
        d.polygon([(480,330),(430,325),(475,280)], fill="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf

def send_signal_image(pair, signal, price, rsi):
    # 1. Get Ready
    send_text(f"⚡ Get Ready ⚡\n{pair} আসতেছে...")
    time.sleep(3)
    # 2. Photo + Caption
    url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
    caption = f"ASSET : {pair}\nTIME : 1MIN\n[NO Need MTG]\n\nPrice : {price}\nRSI : {rsi}\nSignal : {signal} 👈"
    img = make_image(signal)
    requests.post(url, data={"chat_id": CHAT_ID, "caption": caption}, files={"photo": ("signal.png", img, "image/png")})

def get_data(symbol):
    try:
        yahoo_symbol = symbol.replace("/","").replace("-OTC","") + "=X"
        if "OTC" in symbol:
            yahoo_symbol = symbol.replace("/","").replace("-OTC","") + "=X"
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}?range=1d&interval=1m"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10).json()
        closes = r['chart']['result'][0]['indicators']['quote'][0]['close']
        closes = [x for x in closes if x is not None]
        return closes
    except:
        return None

def calc_rsi_ema(closes):
    price = closes[-1]
    gains, losses = 0, 0
    for i in range(1, 15):
        d = closes[-15+i] - closes[-16+i]
        if d > 0: gains += d
        else: losses += -d
    avg_gain = gains/14
    avg_loss = losses/14
    if avg_loss == 0: rsi = 100
    else:
        rs = avg_gain/avg_loss
        rsi = 100 - (100/(1+rs))
    # EMA 9
    ema = sum(closes[-9:])/9
    return price, round(rsi,1), round(ema,5)

def bot_loop():
    send_text("🤖 SSP AI Bot চালু হয়ে গেছে ✅\nCALL / PUT ছবি সহ সিগন্যাল আসবে")
    while True:
        for pair in PAIRS:
            closes = get_data(pair)
            if not closes or len(closes) < 20:
                continue
            price, rsi, ema = calc_rsi_ema(closes)
            signal = None
            # RSI + EMA ফিল্টার = শক্ত সিগন্যাল
            if rsi < 35 and price > ema:
                signal = "CALL"
            elif rsi > 65 and price < ema:
                signal = "PUT"
            if signal:
                send_signal_image(pair, signal, round(price,5), rsi)
        time.sleep(60)

@app.route("/")
def home():
    return "Bot Running"

threading.Thread(target=bot_loop, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
