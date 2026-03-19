import os
import time
import hmac
import hashlib
import requests
from dotenv import load_dotenv
from datetime import datetime, timezone

# Load env
load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")

BASE_URL = "https://indodax.com/tapi"

# =========================
# SIGNATURE
# =========================
def generate_signature(params):
    return hmac.new(
        API_SECRET.encode(),
        params.encode(),
        hashlib.sha512
    ).hexdigest()

# =========================
# TIMESTAMP (FIXED)
# =========================
def get_timestamp():
    return int(datetime.now(timezone.utc).timestamp() * 1000)

# =========================
# GET INFO / SALDO
# =========================
def get_info():
    timestamp = get_timestamp()

    params = f"method=getInfo&timestamp={timestamp}"
    sign = generate_signature(params)

    headers = {
        "Key": API_KEY,
        "Sign": sign,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = requests.post(BASE_URL, data=params, headers=headers)
    return response.json()

# =========================
# BUY BTC
# =========================
def buy_btc(jumlah_idr):
    timestamp = get_timestamp()

    params = f"method=trade&timestamp={timestamp}&pair=btc_idr&type=buy&price=0&idr={jumlah_idr}"
    sign = generate_signature(params)

    headers = {
        "Key": API_KEY,
        "Sign": sign,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = requests.post(BASE_URL, data=params, headers=headers)
    return response.json()

# =========================
# SELL BTC
# =========================
def sell_btc(jumlah_btc):
    timestamp = get_timestamp()

    params = f"method=trade&timestamp={timestamp}&pair=btc_idr&type=sell&price=0&btc={jumlah_btc}"
    sign = generate_signature(params)

    headers = {
        "Key": API_KEY,
        "Sign": sign,
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = requests.post(BASE_URL, data=params, headers=headers)
    return response.json()

# =========================
# MAIN
# =========================
if __name__ == "__main__":
    print("=== CEK SALDO ===")
    print(get_info())

    # TEST BUY (aktifkan kalau mau coba)
    # print("=== BUY BTC ===")
    # print(buy_btc(10000))

    # TEST SELL (aktifkan kalau mau coba)
    # print("=== SELL BTC ===")
    # print(sell_btc(0.0001))