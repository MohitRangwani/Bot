import os
import sys
import time
import requests
import numpy as np
import pandas as pd
from datetime import datetime, time as dtime, timedelta
import pytz
from pathlib import Path
from dotenv import load_dotenv
import pyotp
from dhanhq import DhanContext, dhanhq

# ==============================================================================
# 1. CONFIGURATION & CREDENTIALS (loaded from ~/alert_bot/.env)
# ==============================================================================
load_dotenv("/home/mohitrangwani/alert_bot/.env")

DHAN_CLIENT_ID = os.getenv("DHAN_CLIENT_ID")
DHAN_PIN = os.getenv("DHAN_PIN")
DHAN_TOTP_SECRET = os.getenv("DHAN_TOTP_SECRET")
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
proxies = {
    'http': 'http://proxy.server:3128',
    'https': 'http://proxy.server:3128',
}

_missing = [
    name for name, val in {
        "DHAN_CLIENT_ID": DHAN_CLIENT_ID,
        "DHAN_PIN": DHAN_PIN,
        "DHAN_TOTP_SECRET": DHAN_TOTP_SECRET,
        "BOT_TOKEN": BOT_TOKEN,
        "CHAT_ID": CHAT_ID,
    }.items() if not val
]
if _missing:
    print(f"[-] Missing environment variables: {', '.join(_missing)}")
    print("[-] Add them to ~/alert_bot/.env and restart the service.")
    sys.exit(1)

STOCK_SECURITY_MAP = {
    "360ONE": "13061", "ABB": "13", "ABCAPITAL": "21614", "ADANIENSOL": "10217",
    "ADANIENT": "25", "ADANIGREEN": "3563", "ADANIPORTS": "15083", "ADANIPOWER": "17388",
    "ALKEM": "11703", "AMBER": "1185", "AMBUJACEM": "1270", "ANGELONE": "324",
    "APLAPOLLO": "25780", "APOLLOHOSP": "157", "ASHOKLEY": "212", "ASIANPAINT": "236",
    "ASTRAL": "14418", "AUBANK": "21238", "AUROPHARMA": "275", "AXISBANK": "5900",
    "BAJAJ-AUTO": "16669", "BAJAJFINSV": "16675", "BAJAJHLDNG": "305", "BAJFINANCE": "317",
    "BANDHANBNK": "2263", "BANKBARODA": "4668", "BANKINDIA": "4745", "BDL": "2144",
    "BEL": "383", "BHARATFORG": "422", "BHARTIARTL": "10604", "BHEL": "438",
    "BIOCON": "11373", "BLUESTARCO": "8311", "BOSCHLTD": "2181", "BPCL": "526",
    "BRITANNIA": "547", "BSE": "19585", "CAMS": "342", "CANBK": "10794",
    "CDSL": "21174", "CGPOWER": "760", "CHOLAFIN": "19257", "CIPLA": "694",
    "COALINDIA": "20374", "COCHINSHIP": "21508", "COFORGE": "11543", "COLPAL": "15141",
    "CONCOR": "4749", "CROMPTON": "17094", "CUMMINSIND": "1901", "DABUR": "772",
    "DALBHARAT": "8075", "DELHIVERY": "9599", "DIVISLAB": "10940", "DIXON": "21690",
    "DLF": "14732", "DMART": "19913", "DRREDDY": "881", "EICHERMOT": "910",
    "ETERNAL": "5097", "EXIDEIND": "676", "FEDERALBNK": "1023", "FORCEMOT": "11573",
    "FORTIS": "14592", "GAIL": "4717", "GLENMARK": "7406", "GMRAIRPORT": "13528",
    "GODFRYPHLP": "1181", "GODREJCP": "10099", "GODREJPROP": "17875", "GRASIM": "1232",
    "HAL": "2303", "HAVELLS": "9819", "HCLTECH": "7229", "HDFCAMC": "4244",
    "HDFCBANK": "1333", "HDFCLIFE": "467", "HEROMOTOCO": "1348", "HINDALCO": "1363",
    "HINDPETRO": "1406", "HINDUNILVR": "1394", "HINDZINC": "1424", "HYUNDAI": "25844",
    "ICICIBANK": "4963", "ICICIGI": "21770", "ICICIPRULI": "18652", "IDEA": "14366",
    "IDFCFIRSTB": "11184", "IEX": "220", "INDHOTEL": "1512", "INDIANB": "14309",
    "INDIGO": "11195", "INDUSINDBK": "5258", "INDUSTOWER": "29135", "INFY": "1594",
    "INOXWIND": "7852", "IOC": "1624", "IREDA": "20261", "IRFC": "2029",
    "ITC": "1660", "JINDALSTEL": "6733", "JIOFIN": "18143", "JSWENERGY": "17869",
    "JSWSTEEL": "11723", "JUBLFOOD": "18096", "KALYANKJIL": "2955", "KAYNES": "12092",
    "KEI": "13310", "KFINTECH": "13359", "KOTAKBANK": "1922", "KPITTECH": "9683",
    "LAURUSLABS": "19234", "LICHSGFIN": "1997", "LICI": "9480", "LODHA": "3220",
    "LT": "11483", "LTF": "24948", "LTM": "17818", "LUPIN": "10440",
    "M&M": "2031", "MANAPPURAM": "19061", "MANKIND": "15380", "MARICO": "4067",
    "MARUTI": "10999", "MAXHEALTH": "22377", "MAZDOCK": "509", "MCX": "31181",
    "MFSL": "2142", "MOTHERSON": "25510", "MOTILALOFS": "14947", "MPHASIS": "4503",
    "MUTHOOTFIN": "23650", "NAM-INDIA": "357", "NATIONALUM": "6364", "NAUKRI": "13751",
    "NBCC": "31415", "NESTLEIND": "17963", "NHPC": "17400", "NMDC": "15332",
    "NTPC": "11630", "NUVAMA": "18721", "NYKAA": "6545", "OBEROIRLTY": "20242",
    "OFSS": "10738", "OIL": "17438", "ONGC": "2475", "PAGEIND": "14413",
    "PATANJALI": "17029", "PAYTM": "6705", "PERSISTENT": "18365", "PETRONET": "11351",
    "PFC": "14299", "PGEL": "25358", "PHOENIXLTD": "14552", "PIDILITIND": "2664",
    "PIIND": "24184", "PNB": "10666", "PNBHOUSING": "18908", "POLICYBZR": "6656",
    "POLYCAB": "9590", "POWERGRID": "14977", "POWERINDIA": "18457", "PREMIERENE": "25049",
    "PRESTIGE": "20302", "RBLBANK": "18391", "RECLTD": "15355", "RELIANCE": "2885",
    "RVNL": "9552", "SAIL": "2963", "SAMMAANCAP": "30125", "SBICARD": "17971",
    "SBILIFE": "21808", "SBIN": "3045", "SHREECEM": "3103", "SHRIRAMFIN": "4306",
    "SIEMENS": "3150", "SOLARINDS": "13332", "SONACOMS": "4684", "SRF": "3273",
    "SUNPHARMA": "3351", "SUPREMEIND": "3363", "SUZLON": "12018", "SWIGGY": "27066",
    "TATACONSUM": "3432", "TATAELXSI": "3411", "TATAPOWER": "3426", "TATASTEEL": "3499",
    "TCS": "11536", "TECHM": "13538", "TIINDIA": "312", "TITAN": "3506",
    "TMPV": "3456", "TORNTPHARM": "3518", "TRENT": "1964", "TVSMOTOR": "8479",
    "ULTRACEMCO": "11532", "UNIONBANK": "10753", "UNITDSPR": "10447", "UNOMINDA": "14154",
    "UPL": "11287", "VBL": "18921", "VEDL": "3063", "VMM": "27969",
    "VOLTAS": "3718", "WAAREEENER": "25907", "WIPRO": "3787", "YESBANK": "11915",
    "ZYDUSLIFE": "7929"
}

triggered_cache = set()
daily_cache = {}

# EMA smoothing factors (identical to pandas ewm(span=N, adjust=False))
A9, A12, A20, A26 = 2/10, 2/13, 2/21, 2/27

# Calendar days of 1-minute data fetched per stock per scan (lower = less CPU)
INTRA_DAYS = 5

dhan = None        # created by refresh_dhan_client()
token_date = None  # date on which the current token was generated

# ==============================================================================
# 2. HELPER FUNCTIONS
# ==============================================================================
def check_dhan_response(response_data, label=""):
    """Raise a readable error if Dhan returned a failure (e.g. expired token)."""
    if isinstance(response_data, dict) and response_data.get('status') == 'failure':
        raise RuntimeError(f"Dhan API failure {label}: {response_data.get('remarks') or response_data}")


def format_dhan_df(response_data):
    if not response_data or not isinstance(response_data, dict):
        return pd.DataFrame()

    data_content = response_data.get('data', {})
    if isinstance(data_content, (dict, list)):
        df = pd.DataFrame(data_content)
    else:
        return pd.DataFrame()

    if df.empty:
        return df

    time_col = None
    for col in ['start_time', 'start_Time', 'timestamp', 'time', 'date']:
        if col in df.columns:
            time_col = col
            break

    if time_col is None:
        return pd.DataFrame()

    df.rename(columns={time_col: 'Time', 'close': 'Close'}, inplace=True)

    if pd.api.types.is_numeric_dtype(df['Time']):
        df['Time'] = pd.to_datetime(df['Time'], unit='s')
    else:
        df['Time'] = pd.to_datetime(df['Time'])

    df.set_index('Time', inplace=True)
    return df


def send_telegram_alert(stock, signal_type, price, ist_time_str):
    message = (
        f"🚨 *ALGO TRADE ALERT* 🚨\n\n"
        f"📌 *Stock:* `{stock}`\n"
        f"📈 *Signal:* *{signal_type}*\n"
        f"💵 *Trigger Price:* ₹{price:.2f}\n"
        f"⏰ *Time:* {ist_time_str}\n\n"
        f"👉 *Action:* Open Dhan App and execute trade!"
    )
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message, "parse_mode": "Markdown"}

    try:
        res = requests.post(url, data=payload, timeout=10,proxies=proxies)
        if res.status_code == 200:
            print(f"[+] Alert sent successfully for {stock} ({ist_time_str})")
        else:
            print(f"[-] Telegram API Error: {res.text}")
    except Exception as e:
        print(f"[-] Failed to send Telegram alert: {e}")


def calculate_sleep_time(interval_minutes=5):
    ist = pytz.timezone('Asia/Kolkata')
    now = datetime.now(ist)
    remainder_minutes = interval_minutes - (now.minute % interval_minutes)
    target_time = now.replace(second=0, microsecond=0) + timedelta(minutes=remainder_minutes)

    if target_time <= now:
        target_time += timedelta(minutes=interval_minutes)

    sleep_seconds = (target_time - now).total_seconds()
    # ENFORCE MINIMUM 60s SLEEP TO PREVENT TARPIT INFINITE LOOP
    return max(60.0, sleep_seconds), target_time


def seconds_until_next_open(now_ist, market_start=dtime(9, 15)):
    """Next weekday 9:15 AM IST. Handles pre-market, post-market and weekends."""
    target = now_ist.replace(hour=market_start.hour, minute=market_start.minute,
                             second=0, microsecond=0)
    if now_ist >= target:
        target += timedelta(days=1)
    while target.weekday() >= 5:  # skip Sat/Sun
        target += timedelta(days=1)
    return (target - now_ist).total_seconds(), target


def sleep_until(target, chunk=600):
    """Sleep in chunks so a clock adjustment or suspend can't make us oversleep."""
    ist = pytz.timezone('Asia/Kolkata')
    while True:
        remaining = (target - datetime.now(ist)).total_seconds()
        if remaining <= 0:
            return
        time.sleep(min(remaining, chunk))


def refresh_dhan_client(retries=3):
    """Generate a fresh 24h access token via PIN + TOTP and rebuild the Dhan client."""
    global dhan
    last_err = "unknown"
    for attempt in range(retries):
        try:
            r = requests.post(
                "https://auth.dhan.co/app/generateAccessToken",
                params={
                    "dhanClientId": DHAN_CLIENT_ID,
                    "pin": DHAN_PIN,
                    "totp": pyotp.TOTP(DHAN_TOTP_SECRET).now(),
                },
                timeout=15,
            )
            data = r.json() if r.content else {}
            token = data.get("accessToken")
            if r.ok and token:
                dhan = dhanhq(DhanContext(DHAN_CLIENT_ID, token))
                print("[+] Dhan access token refreshed")
                return
            last_err = f"HTTP {r.status_code}: {str(data)[:200]}"
        except Exception as e:
            # Don't print the exception itself: requests errors can include the URL (PIN/TOTP)
            last_err = type(e).__name__
        print(f"[-] Token attempt {attempt + 1}/{retries} failed ({last_err})")
        if attempt < retries - 1:
            time.sleep(35)  # wait for the next TOTP window before retrying
    raise RuntimeError(f"Token generation failed after {retries} attempts ({last_err})")

# ==============================================================================
# 3. DAILY MACRO PRE-FILTER (CACHE DAILY DATA ONCE PER DAY)
# ==============================================================================
def update_daily_cache(today_str):
    global daily_cache
    print(f"\n[+] Refreshing Daily Macro Cache for {today_str}...")
    daily_cache.clear()

    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)
    from_date_daily = (now_ist - timedelta(days=90)).strftime('%Y-%m-%d')

    error_count = 0
    first_error = None

    for symbol, sec_id in STOCK_SECURITY_MAP.items():
        try:
            time.sleep(0.05)  # Fast 50ms pacing
            daily_res = dhan.historical_daily_data(
                security_id=str(sec_id),
                exchange_segment='NSE_EQ',
                instrument_type='EQUITY',
                from_date=from_date_daily,
                to_date=today_str
            )
            check_dhan_response(daily_res, f"(daily {symbol})")

            df_daily_raw = format_dhan_df(daily_res)
            if df_daily_raw.empty or len(df_daily_raw) < 30:
                continue

            df_daily_closed = df_daily_raw[df_daily_raw.index.strftime('%Y-%m-%d') < today_str].copy()
            if df_daily_closed.empty or len(df_daily_closed) < 30:
                continue

            ema12_hist = df_daily_closed['Close'].ewm(span=12, adjust=False).mean()
            ema26_hist = df_daily_closed['Close'].ewm(span=26, adjust=False).mean()
            macd_hist = ema12_hist - ema26_hist
            signal_hist = macd_hist.ewm(span=9, adjust=False).mean()

            daily_cache[symbol] = {
                'ema9': df_daily_closed['Close'].ewm(span=9, adjust=False).mean().iloc[-1],
                'ema12': ema12_hist.iloc[-1],
                'ema20': df_daily_closed['Close'].ewm(span=20, adjust=False).mean().iloc[-1],
                'ema26': ema26_hist.iloc[-1],
                'yest_macd': macd_hist.iloc[-1],
                'yest_signal': signal_hist.iloc[-1]
            }
        except Exception as e:
            error_count += 1
            if first_error is None:
                first_error = f"{symbol}: {e}"
            continue

    if error_count:
        print(f"[-] Daily cache: {error_count} errors. First error -> {first_error}")
    print(f"[+] Daily Cache updated for {len(daily_cache)} stocks.")
    if not daily_cache:
        print("[!] Daily cache is EMPTY. Check your Dhan access token (expires every 24h) and API access.")

# ==============================================================================
# 4. LIGHTWEIGHT INTRADAY SCANNER (RUNS ON FILTERED STOCKS)
# ==============================================================================
def scan_market():
    ist = pytz.timezone('Asia/Kolkata')
    now_ist = datetime.now(ist)
    today_str = now_ist.strftime('%Y-%m-%d')
    today_date = now_ist.date()

    # Refresh daily cache once per day
    if not daily_cache:
        update_daily_cache(today_str)

    print(f"\n==================================================")
    print(f"[+] Scanning {len(daily_cache)} Active Watchlist Stocks at {now_ist.strftime('%I:%M:%S %p IST')}")
    print(f"==================================================")

    error_count = 0
    first_error = None

    for symbol in list(daily_cache.keys()):
        sec_id = STOCK_SECURITY_MAP[symbol]
        try:
            time.sleep(0.1)  # Lightweight pacing

            from_date_intra = (now_ist - timedelta(days=INTRA_DAYS)).strftime('%Y-%m-%d')
            intraday_res = dhan.intraday_minute_data(
                security_id=str(sec_id),
                exchange_segment='NSE_EQ',
                instrument_type='EQUITY',
                from_date=from_date_intra,
                to_date=today_str
            )
            check_dhan_response(intraday_res, f"(intraday {symbol})")

            df_1m = format_dhan_df(intraday_res)
            if df_1m.empty:
                continue

            if df_1m.index.tz is None:
                df_1m.index = df_1m.index.tz_localize('UTC').tz_convert(ist)
            else:
                df_1m.index = df_1m.index.tz_convert(ist)

            # Continuous 5m Resampling
            df_5m = pd.DataFrame()
            df_5m['Close'] = df_1m['Close'].resample('5min', closed='left', label='left').last().dropna()

            if len(df_5m) < 30:
                continue

            df_15m = pd.DataFrame()
            df_15m['Close'] = df_5m['Close'].resample('15min', closed='left', label='left').last().dropna()
            ema_12_15 = df_15m['Close'].ewm(span=12, adjust=False).mean()
            ema_26_15 = df_15m['Close'].ewm(span=26, adjust=False).mean()
            df_15m['MACD_15m'] = ema_12_15 - ema_26_15
            df_15m['Signal_15m'] = df_15m['MACD_15m'].ewm(span=9, adjust=False).mean()
            df_15m['MACD_15m_Green'] = df_15m['MACD_15m'] >= df_15m['Signal_15m']
            df_15m['MACD_15m_Red'] = df_15m['MACD_15m'] <= df_15m['Signal_15m']

            df = pd.merge_asof(
                df_5m.sort_index(),
                df_15m[['MACD_15m_Green', 'MACD_15m_Red']].sort_index(),
                left_index=True,
                right_index=True,
                direction='backward'
            )

            ema_12_5 = df['Close'].ewm(span=12, adjust=False).mean()
            ema_26_5 = df['Close'].ewm(span=26, adjust=False).mean()
            df['MACD'] = ema_12_5 - ema_26_5
            df['Signal_Line'] = df['MACD'].ewm(span=9, adjust=False).mean()
            df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
            df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()

            df['Prev_MACD'] = df['MACD'].shift(1)
            df['Prev_Signal'] = df['Signal_Line'].shift(1)

            df['MACD_Bull_Cross_5m'] = (df['MACD'] > df['Signal_Line']) & (df['Prev_MACD'] <= df['Prev_Signal'])
            df['MACD_Bear_Cross_5m'] = (df['MACD'] < df['Signal_Line']) & (df['Prev_MACD'] >= df['Prev_Signal'])

            df_today = df[df.index.date == today_date].copy()
            if df_today.empty:
                continue

            # Cached daily state (EMA values as of yesterday's close)
            dc = daily_cache[symbol]
            yest_macd = dc['yest_macd']
            yest_signal = dc['yest_signal']

            # Cheap vectorised pre-filter: only candles that pass every 5m/15m
            # condition (and whose daily cross direction is still possible) can trigger.
            bull_mask = (df_today['MACD_Bull_Cross_5m']
                         & (df_today['Close'] > df_today['EMA_9'])
                         & (df_today['Close'] > df_today['EMA_20'])
                         & (df_today['EMA_9'] > df_today['EMA_20'])
                         & df_today['MACD_15m_Green'].astype(bool))
            bear_mask = (df_today['MACD_Bear_Cross_5m']
                         & (df_today['Close'] < df_today['EMA_9'])
                         & (df_today['Close'] < df_today['EMA_20'])
                         & (df_today['EMA_9'] < df_today['EMA_20'])
                         & df_today['MACD_15m_Red'].astype(bool))
            can_bull = yest_macd <= yest_signal
            can_bear = yest_macd >= yest_signal

            candidates = df_today[(bull_mask & can_bull) | (bear_mask & can_bear)]
            if candidates.empty:
                continue

            for timestamp, row in candidates.iterrows():
                cache_key = f"{symbol}_{timestamp.strftime('%Y%m%d_%H%M')}"
                if cache_key in triggered_cache:
                    continue

                live_price = row['Close']

                # O(1) incremental EMA updates (same result as re-running ewm on the extended series)
                synth_ema12 = A12 * live_price + (1 - A12) * dc['ema12']
                synth_ema26 = A26 * live_price + (1 - A26) * dc['ema26']
                synth_macd_1d = synth_ema12 - synth_ema26
                synth_signal_1d = A9 * synth_macd_1d + (1 - A9) * yest_signal
                synth_ema9_1d = A9 * live_price + (1 - A9) * dc['ema9']
                synth_ema20_1d = A20 * live_price + (1 - A20) * dc['ema20']

                today_bull_cross = (yest_macd <= yest_signal) and (synth_macd_1d > synth_signal_1d)
                today_bear_cross = (yest_macd >= yest_signal) and (synth_macd_1d < synth_signal_1d)

                daily_bull_ema_trend = (live_price > synth_ema9_1d) and (synth_ema9_1d > synth_ema20_1d)
                daily_bear_ema_trend = (live_price < synth_ema9_1d) and (synth_ema9_1d < synth_ema20_1d)

                buy_call = (
                    row['MACD_Bull_Cross_5m'] and
                    (row['Close'] > row['EMA_9']) and (row['Close'] > row['EMA_20']) and (row['EMA_9'] > row['EMA_20']) and
                    row['MACD_15m_Green'] and
                    today_bull_cross and
                    daily_bull_ema_trend
                )

                buy_put = (
                    row['MACD_Bear_Cross_5m'] and
                    (row['Close'] < row['EMA_9']) and (row['Close'] < row['EMA_20']) and (row['EMA_9'] < row['EMA_20']) and
                    row['MACD_15m_Red'] and
                    today_bear_cross and
                    daily_bear_ema_trend
                )

                ist_time_str = timestamp.strftime('%I:%M %p IST')
                price = float(live_price)

                if buy_call:
                    print(f"🎯 CALL TRIGGER DETECTED: {symbol} at ₹{price:.2f} ({ist_time_str})")
                    send_telegram_alert(symbol, "BUY CALL (CE)", price, ist_time_str)
                    triggered_cache.add(cache_key)

                elif buy_put:
                    print(f"🎯 PUT TRIGGER DETECTED: {symbol} at ₹{price:.2f} ({ist_time_str})")
                    send_telegram_alert(symbol, "BUY PUT (PE)", price, ist_time_str)
                    triggered_cache.add(cache_key)

        except Exception as e:
            error_count += 1
            if first_error is None:
                first_error = f"{symbol}: {e}"
            continue

    if error_count:
        print(f"[-] Scan had {error_count} errors. First error -> {first_error}")
    print(f"[+] Scan completed efficiently across active universe.")

# ==============================================================================
# 5. EXECUTION LOOP WITH GUARANTEED REST
# ==============================================================================
if __name__ == "__main__":
    ist = pytz.timezone('Asia/Kolkata')
    market_start = dtime(9, 15)
    market_end = dtime(15, 30)

    print("🚀 CPU-Optimized DhanHQ Algo Alert Bot Started...")

    while True:
        try:
            now_ist = datetime.now(ist)
            in_session = now_ist.weekday() < 5 and market_start <= now_ist.time() <= market_end

            if in_session:
                if token_date != now_ist.date():
                    refresh_dhan_client()
                    token_date = now_ist.date()
                    daily_cache.clear()

                scan_market()
                sleep_sec, next_run = calculate_sleep_time(interval_minutes=5)
                print(f"[*] Sleeping for {int(sleep_sec)}s until next candle interval ({next_run.strftime('%I:%M:%S %p IST')})...\n")
                time.sleep(sleep_sec)
            else:
                daily_cache.clear()  # Clear cache outside market hours
                triggered_cache.clear()
                _, next_open = seconds_until_next_open(now_ist)
                print(f"[{now_ist.strftime('%a %I:%M %p IST')}] Market closed. Sleeping until {next_open.strftime('%a %d-%b %I:%M %p IST')}...")
                sleep_until(next_open)
        except Exception as e:
            # Never let the main loop die; log and retry after a short pause
            print(f"[!] Main loop error: {e}")
            time.sleep(60)