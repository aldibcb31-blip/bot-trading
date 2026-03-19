import os
import time
import hmac
import hashlib
import requests
import pandas as pd
from dotenv import load_dotenv
from datetime import datetime, timezone

load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")

BASE_URL = "https://indodax.com/tapi"
PAIR = "btc_idr"

STATE = "IDLE"
ENTRY_PRICE = 0
BTC_AMOUNT = 0

BUY_AMOUNT = 10000
TAKE_PROFIT = 0.02
STOP_LOSS = -0.01

RSI_PERIOD = 14
EMA_PERIOD = 20

RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70

# =========================
# SIGNATURE
# =========================
def generate_signature(params):
    return hmac.new(
        API_SECRET.encode(),
        params.encode(),
        hashlib.sha512
    ).hexdigest()

def get_timestamp():
    return int(datetime.now(timezone.utc).timestamp() * 1000)

# =========================
# SAFE REQUEST
# =========================
def safe_get(url):
    try:
        res = requests.get(url, timeout=5)
        if res.status_code != 200:
            return None
        return res.json()
    except:
        return None

# =========================
# MARKET DATA
# =========================
def get_trades():
    data = safe_get("https://indodax.com/api/btc_idr/trades")
    return data if isinstance(data, list) else []

def get_dataframe():
    trades = get_trades()
    prices = []

    for t in trades[-200:]:
        try:
            prices.append(float(t['price']))
        except:
            continue

    if len(prices) < 20:
        return None

    return pd.DataFrame(prices, columns=["close"])

# =========================
# RSI
# =========================
def calculate_rsi(series, period=14):
    delta = series.diff()

    gain = (delta.where(delta > 0, 0)).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()

    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))

    return rsi

# =========================
# EMA
# =========================
def calculate_ema(series, period=20):
    return series.ewm(span=period, adjust=False).mean()

# =========================
# BALANCE
# =========================
def get_balance():
    timestamp = get_timestamp()

    params = f"method=getInfo&timestamp={timestamp}"
    sign = generate_signature(params)

    headers = {
        "Key": API_KEY,
        "Sign": sign
    }

    try:
        res = requests.post(BASE_URL, data=params, headers=headers, timeout=5)
        return res.json()
    except:
        return {}

def get_idr_balance(data):
    try:
        return float(data['return']['balance']['idr'])
    except:
        return 0

# =========================
# BUY / SELL
# =========================
def buy_idr(idr_amount, price):
    timestamp = get_timestamp()

    params = f"method=trade&timestamp={timestamp}&pair={PAIR}&type=buy&price={int(price)}&idr={idr_amount}"
    sign = generate_signature(params)

    headers = {"Key": API_KEY, "Sign": sign}

    try:
        return requests.post(BASE_URL, data=params, headers=headers, timeout=5).json()
    except:
        return {}

def sell_btc(btc_amount):
    timestamp = get_timestamp()

    params = f"method=trade&timestamp={timestamp}&pair={PAIR}&type=sell&price=0&btc={btc_amount}"
    sign = generate_signature(params)

    headers = {"Key": API_KEY, "Sign": sign}

    try:
        return requests.post(BASE_URL, data=params, headers=headers, timeout=5).json()
    except:
        return {}

# =========================
# MAIN BOT FUNCTION
# =========================
def run_bot():
    global STATE, ENTRY_PRICE, BTC_AMOUNT

    print("🚀 BOT STARTED INSIDE SERVER")

    while True:
        try:
            balance = get_balance()
            idr_balance = get_idr_balance(balance)

            df = get_dataframe()
            if df is None:
                print("⚠️ Data belum cukup")
                time.sleep(5)
                continue

            price = df["close"].iloc[-1]

            df["rsi"] = calculate_rsi(df["close"], RSI_PERIOD)
            df["ema"] = calculate_ema(df["close"], EMA_PERIOD)

            rsi = df["rsi"].iloc[-1]
            ema = df["ema"].iloc[-1]

            print("\n=========================")
            print("Harga:", price)
            print("RSI:", round(rsi, 2))
            print("EMA:", round(ema, 2))
            print("STATE:", STATE)

            # ================= BUY =================
            if STATE == "IDLE":
                if idr_balance >= BUY_AMOUNT:
                    if rsi < RSI_OVERSOLD and price > ema:
                        print("➡️ BUY")

                        res = buy_idr(BUY_AMOUNT, price)
                        print("BUY RESPONSE:", res)

                        if res.get("success") == 1:
                            ENTRY_PRICE = price
                            BTC_AMOUNT = BUY_AMOUNT / price
                            STATE = "HOLDING"
                            print("✅ BUY SUCCESS")

            # ================= SELL =================
            elif STATE == "HOLDING":
                change = (price - ENTRY_PRICE) / ENTRY_PRICE
                print("P/L:", round(change * 100, 2), "%")

                if rsi > RSI_OVERBOUGHT or change >= TAKE_PROFIT or change <= STOP_LOSS:
                    print("➡️ SELL")

                    res = sell_btc(BTC_AMOUNT)
                    print("SELL RESPONSE:", res)

                    if res.get("success") == 1:
                        STATE = "IDLE"
                        ENTRY_PRICE = 0
                        BTC_AMOUNT = 0
                        print("✅ SELL SUCCESS")

            time.sleep(10)

        except Exception as e:
            print("ERROR:", e)
            time.sleep(5)