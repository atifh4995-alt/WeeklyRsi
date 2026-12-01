#!/usr/bin/env python3
"""
Weekly RSI-7 Crossover Scanner — Binance FUTURES + Telegram (v2.3)
==================================================================
Strategy (atif ki strategy, exactly as given):
  * Timeframe: WEEKLY (1w candles)
  * RSI period: 7
  * BULLISH: Weekly RSI-7 crosses ABOVE 57  -> 🟢 Telegram alert
  * BEARISH: Weekly RSI-7 crosses BELOW 43  -> 🔴 Telegram alert
  * LIVE PRICE: signal closing candle par NAHI, current live price par
    check hota hai. Matlab: pichli band weekly candles + aaj ki live
    price ko maujooda week ki candle ka close maan kar RSI nikala
    jata hai. Jaise hi RSI 57 se upar ya 43 se neeche jaye, usi waqt
    alert — hafte ke end ka wait nahi.
  * NO REPEAT: ek hi crossover dobara NAHI bheja jata jab tak
    condition dobara reset na ho. Misal: RSI 57 se upar gaya -> ek
    bullish alert. Phir RSI 57 se neeche gir kar dobara upar jaye
    tab hi dusra bullish alert. Beech mein RSI 57 se upar hi rahe
    to koi dobara alert nahi.

v2 CHANGES (atif, 26 Nov 2026):
  * Sirf Top 150 NAHI — Binance Futures ke TAMAM USDT Perpetual
    coins scan hote hain (aaj ~518 coins, exchangeInfo se live list).
  * BATCHING: har run mein sirf 100 coins scan hote hain.
    GitHub mode: har 5 minute par agle 100 coins (cron — GitHub
    5 minute se kam par nahi chalta), phir bot sleep (run khatam).
    --loop mode (PC/VM): bot band nahi hota, har batch ke baad
    sirf 3 minute wait, phir agla batch (v2.3).
    Aaj 518 coins = 6 batches = poora cycle 30 minute (GitHub)
    ya 18 minute (--loop, 3-min wait).
    Har coin har ~30 minute (GitHub) ya ~18 minute (--loop) par check hota hai.
  * HAR BATCH ke baad Telegram par ek status message bhi aata hai:
    signal ho to signal + status, signal na ho to bhi status
    (taake pata chale bot zinda hai aur batch mukammal hua).
    Band karna ho to SEND_SUMMARY=false kar do (guide dekho).
  * FAIL-SAFE (v2.1): agar batch Binance/API ki wajah se fail bhi
    ho jaye to bhi Telegram par ⚠️ error message aata hai — kabhi
    khamoshi nahi hoti. Agla batch 5 min mein dobara try karta hai.
  * SKIP RULE (v2.2): kisi coin ka data (klines ya live price) na
    mile to sirf woh coin skip hota hai — poora batch fail nahi
    hota, error message nahi aata. Summary mein "Skip" count
    dikhta hai. Error sirf tab aata hai jab batch ke KISI coin ka
    bhi data na mile (matlab Binance/API hi down hai).
  * 3-MINUTE WAIT (v2.3, atif, 1 Dec 2026): --loop mode mein
    batches ke beech wait 5 minute se 3 minute kar diya — bot
    band nahi hota, sirf 3 minute wait karta hai, phir agla batch.
    Binance API limit se bachne ke liye halka sa gap rakha hai
    (har batch mein sirf 1-2 requests hoti hain cache hone par).
    GitHub Actions ka cron ab bhi 5 minute hai — GitHub is se
    kam par nahi chalta, is liye 3-minute wala cycle sirf --loop
    mode mein hai (PC/VM/server par).

Coins: Binance Futures USDT Perpetual, status TRADING.
       Stablecoins (USDC/USDT waghera), gold (PAXG/XAUT) aur
       leveraged tokens (UP/DOWN/BULL/BEAR) nikaal diye jate hain.
       Batch order alphabetical hai — taake koi coin chhoote nahi
       aur koi dobara na aaye.

Free data: Binance Futures public API — koi API key nahi chahiye.
  www.binance.com/fapi pehle try hota hai (yeh har jagah chalta hai;
  fapi.binance.com kuch locations par blocked hota hai),
  phir fapi.binance.com / data-fapi.binance.vision fallback hain.

State:
  * state.json — har coin ki aakhri state (bull/bear/neutral),
    isi se repeat alerts roke jate hain.
  * rotation.json — agla batch kaun sa hai (0, 1, 2, ...).
    GitHub Actions par dono files har run ke baad repo mein wapas
    commit ho jati hain (workflow mein likha hai).
  * cache_weekly.json — band weekly closes (hafta badalne par hi refetch).

Run:
  python3 rsi_scanner.py                  # GitHub mode: EK batch (100 coins), phir exit/sleep
  python3 rsi_scanner.py --dry-run        # Telegram NAHI bhejega, sirf print karega
  python3 rsi_scanner.py --test-telegram  # Telegram par test message bhejega
  python3 rsi_scanner.py --loop           # PC/VM mode: hamesha chalta rahega, har 3 min agla batch
  python3 rsi_scanner.py --all            # Ek hi run mein TAMAM coins (test ke liye)
  python3 rsi_scanner.py --batch 2        # Sirf batch number 2 scan kare (0 se shuru)
"""

import argparse
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:  # Python < 3.9 fallback
    ZoneInfo = None

import requests

# ---------------- Config ----------------
RSI_PERIOD = 7
BULL_LEVEL = 57.0
BEAR_LEVEL = 43.0
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "100"))
BATCH_INTERVAL_SEC = int(os.environ.get("BATCH_INTERVAL_SEC", "180"))  # 3 minute (v2.3)
SEND_SUMMARY = os.environ.get("SEND_SUMMARY", "true").strip().lower() not in ("0", "false", "no", "off")
TIMEFRAME = "1w"
KLINES_LIMIT = 60  # kitni pichli weekly candles RSI ke liye chahiye (7 se zyada honi chahiye)

# Binance Futures public endpoints. www.binance.com pehle — yeh
# fapi.binance.com ke muqable mein kam blocked hota hai.
BASE_URLS = [
    "https://www.binance.com",
    "https://fapi.binance.com",
    "https://data-fapi.binance.vision",
    "https://api.binance.com",
]

# Yeh coins scan nahi honge (stablecoins / gold / leveraged / tokenized stocks)
STABLE_BASES = {
    "USDT", "USDC", "FDUSD", "TUSD", "USDP", "DAI", "USD1", "AEUR",
    "EUR", "BUSD", "USTC",
}
NON_CRYPTO_BASES = {
    "XAUT", "PAXG", "XAU", "XAG",  # gold / silver
    "SOXLB", "NVDAB", "SPCXB", "SOXL", "SOXS", "SPCX", "NVDA", "SNDK",
    "AAPL", "TSLA", "MSFT", "AMZN", "GOOGL", "META", "NFLX", "COIN",
    "MSTR", "AMD", "INTC", "PLTR", "HOOD", "CRCL", "BMNR",
}
LEVERAGED_MARKERS = ("UPUSDT", "DOWNUSDT", "BULLUSDT", "BEARUSDT")

_HERE = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(_HERE, "state.json")
CACHE_FILE = os.path.join(_HERE, "cache_weekly.json")
ROTATION_FILE = os.path.join(_HERE, "rotation.json")

PKT = ZoneInfo("Asia/Karachi") if ZoneInfo else timezone.utc

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "RSI-Weekly-Scanner/2.0"})


# ---------------- Helpers ----------------
def log(msg):
    now = datetime.now(PKT).strftime("%d %b %Y, %I:%M %p PKT")
    print(f"[{now}] {msg}", flush=True)


def pkt_now_str():
    return datetime.now(PKT).strftime("%d %b %Y, %I:%M:%S %p PKT")


def fmt_price(p):
    """Price ko readable format mein: $61,023.80 ya $0.0234 waghera."""
    if p >= 1000:
        return f"${p:,.2f}"
    if p >= 1:
        return f"${p:,.2f}"
    if p >= 0.01:
        return f"${p:.4f}"
    return f"${p:.6f}"


def get_json(path, params=None):
    """Binance Futures ke kisi ek base URL se data lao — pehla kaam karne wala URL use karo."""
    last_err = None
    for base in BASE_URLS:
        try:
            r = SESSION.get(base + path, params=params, timeout=20)
            if r.status_code == 200:
                return r.json()
            last_err = f"{base} -> HTTP {r.status_code}"
        except Exception as e:  # noqa: BLE001 - koi bhi network error ho to agla URL try karo
            last_err = f"{base} -> {e}"
    raise RuntimeError(f"Binance Futures se data nahi mila. Last error: {last_err}")


# ---------------- RSI (Wilder's) ----------------
def compute_rsi(closes, period=RSI_PERIOD):
    """Wilder's RSI. closes = band weekly closes + live price (aakhri)."""
    if closes is None or len(closes) < period + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i - 1]
        gains.append(max(ch, 0.0))
        losses.append(max(-ch, 0.0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


# ---------------- Binance Futures data ----------------
def get_all_futures_symbols():
    """Binance Futures ke TAMAM USDT Perpetual coins (TRADING), alphabetical."""
    data = get_json("/fapi/v1/exchangeInfo")
    out = []
    for s in data.get("symbols", []):
        if s.get("quoteAsset") != "USDT":
            continue
        if s.get("contractType") != "PERPETUAL":
            continue
        if s.get("status") != "TRADING":
            continue
        sym = s.get("symbol", "")
        base = sym[:-4]
        if base in STABLE_BASES or base in NON_CRYPTO_BASES:
            continue
        if any(m in sym for m in LEVERAGED_MARKERS):
            continue
        out.append(sym)
    out.sort()  # alphabetical — rotation stable rahe, koi coin chhoote nahi
    log(f"Binance Futures USDT Perpetual coins: {len(out)} (tamam, Top 150 nahi).")
    return out


def get_all_prices():
    """Sab futures coins ki live price ek hi request mein."""
    data = get_json("/fapi/v1/ticker/price")
    return {d["symbol"]: float(d["price"]) for d in data if "symbol" in d and "price" in d}


def get_batch_prices(batch_symbols):
    """Is batch ke coins ki live price.
    Pehle ek hi request mein sab ki price lao (tez). Agar bulk fail
    ho jaye ya kuch coins na milein to un ki price alag se try karo.
    Jis coin ki price phir bhi na mile, use SKIP kar do — poora
    batch fail nahi hoga."""
    try:
        all_prices = get_all_prices()
    except Exception as e:  # noqa: BLE001 - bulk bilkul fail to har coin alag se try karo
        log(f"  Bulk price fetch fail ({e}) — har coin ki price alag se try kar raha hoon.")
        all_prices = {}
    got = {s: all_prices[s] for s in batch_symbols if s in all_prices}
    missing = [s for s in batch_symbols if s not in got]
    for sym in missing:
        try:
            d = get_json("/fapi/v1/ticker/price", params={"symbol": sym})
            got[sym] = float(d["price"])
        except Exception as e:  # noqa: BLE001 - is coin ko skip karo, baaqi chalte rahein
            log(f"  {sym} ki live price nahi mili, skip: {e}")
    return got


def week_start_monday_utc():
    """Is hafte ke Monday 00:00 UTC ka ISO string (cache key)."""
    now = datetime.now(timezone.utc)
    monday = now.replace(hour=0, minute=0, second=0, microsecond=0)
    monday = monday.fromtimestamp(
        monday.timestamp() - monday.weekday() * 86400, tz=timezone.utc
    )
    return monday.strftime("%Y-%m-%d")


def load_cache():
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_cache(cache):
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f)


def get_weekly_closed_closes(symbols):
    """
    Har coin ki BAND hui weekly candles ke closes (Futures klines).
    Weekly closes hafte mein sirf ek baar badalte hain (Monday),
    is liye cache karte hain — har batch par klines dobara nahi bhejte.
    Returns: {symbol: [close1, close2, ...]}  (maujooda khuli candle SHAMIL NAHI)
    """
    week = week_start_monday_utc()
    cache = load_cache()
    # v1 cache spot prices ka tha — source badal gaya ho to dobara fetch karo.
    if cache.get("source") != "futures-v2" or cache.get("week_start") != week:
        cache = {"source": "futures-v2", "week_start": week, "closes": {}}
    cached = cache.get("closes", {})
    missing = [s for s in symbols if s not in cached]
    if not missing:
        log(f"Weekly closes cache se liye (hafta {week}).")
        return cached
    if len(missing) < len(symbols):
        log(f"Cache mein {len(missing)} coins ke closes nahi — sirf woh fetch kar raha hoon.")
    else:
        log(f"Naya hafta ({week}) — is batch ke weekly closes fetch kar raha hoon...")
    closes_map = dict(cached)
    for i, sym in enumerate(missing, 1):
        try:
            klines = get_json(
                "/fapi/v1/klines",
                params={"symbol": sym, "interval": TIMEFRAME, "limit": KLINES_LIMIT},
            )
            # Aakhri kline maujooda (khuli hui) week ki candle hai — uska
            # close live price se replace hoga, is liye yahan sirf BAND
            # candles ke closes rakhte hain.
            closed = [float(k[4]) for k in klines[:-1]]
            if len(closed) >= RSI_PERIOD + 1:
                closes_map[sym] = closed
            if i % 50 == 0:
                log(f"  ... {i}/{len(missing)} klines fetch ho gaye")
            time.sleep(0.05)  # Binance rate limit se bachne ke liye halki si pause
        except Exception as e:  # noqa: BLE001 - ek coin fail ho to baaqi chalte rahein
            log(f"  {sym} ki klines nahi mili: {e}")
    save_cache({"source": "futures-v2", "week_start": week, "closes": closes_map})
    return closes_map


# ---------------- State (repeat rokne ke liye) ----------------
def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def load_rotation():
    try:
        with open(ROTATION_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return int(data.get("next_batch", 0)) if isinstance(data, dict) else 0
    except (FileNotFoundError, json.JSONDecodeError, ValueError, TypeError):
        return 0


def save_rotation(next_batch, total_symbols, num_batches):
    with open(ROTATION_FILE, "w", encoding="utf-8") as f:
        json.dump({
            "next_batch": next_batch,
            "total_symbols": total_symbols,
            "num_batches": num_batches,
            "batch_size": BATCH_SIZE,
            "updated_pkt": pkt_now_str(),
        }, f, indent=2)


def state_for(rsi):
    if rsi is None:
        return "neutral"
    if rsi > BULL_LEVEL:
        return "bull"
    if rsi < BEAR_LEVEL:
        return "bear"
    return "neutral"


# ---------------- Telegram ----------------
def send_telegram(token, chat_id, text):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    r = SESSION.post(
        url,
        json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=20,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Telegram error {r.status_code}: {r.text[:300]}")
    return r.json()


def bullish_msg(symbol, price, rsi):
    base = symbol[:-4]  # BTCUSDT -> BTC
    return (
        "🟢🟢🟢\n"
        "<b>BULLISH CROSSOVER</b>\n"
        f"<b>Coin:</b> {base} / USDT\n"
        f"<b>Price:</b> {fmt_price(price)}\n"
        f"<b>Weekly RSI (7):</b> {rsi:.2f} — crossed ABOVE 57\n"
        f"<b>Time (PKT):</b> {pkt_now_str()}\n"
        "<i>Live price par signal — closing candle ka wait nahi kiya.</i>"
    )


def bearish_msg(symbol, price, rsi):
    base = symbol[:-4]
    return (
        "🔴🔴🔴\n"
        "<b>BEARISH CROSSDOWN</b>\n"
        f"<b>Coin:</b> {base} / USDT\n"
        f"<b>Price:</b> {fmt_price(price)}\n"
        f"<b>Weekly RSI (7):</b> {rsi:.2f} — crossed BELOW 43\n"
        f"<b>Time (PKT):</b> {pkt_now_str()}\n"
        "<i>Live price par signal — closing candle ka wait nahi kiya.</i>"
    )


def batch_summary_msg(batch_idx, num_batches, batch_symbols, bullish, bearish, scanned, total_symbols, skipped=0, gap_min=5):
    """Har batch ke baad status — signal ho ya na ho, yeh bhi bheja jata hai."""
    next_batch = (batch_idx + 1) % num_batches
    if bullish or bearish:
        lines = []
        for sym, rsi in bullish:
            lines.append(f"🟢 {sym[:-4]} — RSI {rsi:.2f} (ABOVE 57)")
        for sym, rsi in bearish:
            lines.append(f"🔴 {sym[:-4]} — RSI {rsi:.2f} (BELOW 43)")
        signal_txt = "\n".join(lines)
        head = f"📊 <b>Batch {batch_idx + 1}/{num_batches} mukammal — {len(bullish) + len(bearish)} signal mila</b>"
    else:
        signal_txt = "Koi signal nahi — is batch mein koi coin 57 se upar ya 43 se neeche cross nahi hua."
        head = f"📊 <b>Batch {batch_idx + 1}/{num_batches} mukammal — koi signal nahi</b>"
    skip_line = f"<b>Skip kiye:</b> {skipped} coins (data nahi mila)\n" if skipped else ""
    return (
        f"{head}\n"
        f"<b>Coins scan kiye:</b> {scanned} ({batch_symbols[0][:-4]} se {batch_symbols[-1][:-4]} tak)\n"
        f"<b>Bullish:</b> {len(bullish)}  |  <b>Bearish:</b> {len(bearish)}\n"
        f"{skip_line}"
        f"<b>Total Futures coins:</b> {total_symbols}  |  <b>Agla batch:</b> {next_batch + 1}/{num_batches} ({gap_min} min mein)\n"
        f"<b>Time (PKT):</b> {pkt_now_str()}\n"
        f"<i>{signal_txt}</i>"
    )


def notify_error(token, chat_id, context, err, dry_run=False, gap_min=5):
    """FAIL-SAFE: batch fail ho bhi jaye to Telegram par message aaye — khamoshi nahi.
    Yeh function kabhi crash nahi karta — Telegram fail ho to sirf log karta hai."""
    text = (
        "⚠️ <b>Scanner batch fail ho gaya</b>\n"
        f"<b>Batch:</b> {context}\n"
        f"<b>Wajah:</b> {str(err)[:200]}\n"
        f"<b>Time (PKT):</b> {pkt_now_str()}\n"
        f"<i>Agla batch {gap_min} min mein dobara try karega.</i>"
    )
    log(f"⚠️ Batch fail ({context}): {err}")
    if dry_run:
        print("\n--- Error message (dry-run, Telegram nahi bheja) ---")
        print(text.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", ""))
        return
    try:
        send_telegram(token, chat_id, text)
    except Exception as e:  # noqa: BLE001 - Telegram khud down ho to bhi crash nahi
        log(f"  Error message bhi nahi bheja ja saka: {e}")


# ---------------- One batch ----------------
def run_one_batch(token, chat_id, symbols, batch_idx, dry_run, gap_min=5):
    num_batches = max(1, math.ceil(len(symbols) / BATCH_SIZE))
    batch_idx = batch_idx % num_batches
    batch_symbols = symbols[batch_idx * BATCH_SIZE:(batch_idx + 1) * BATCH_SIZE]
    log(f"Batch {batch_idx + 1}/{num_batches} — {len(batch_symbols)} coins "
        f"({batch_symbols[0]} se {batch_symbols[-1]} tak), tamam {len(symbols)} mein se.")

    state = load_state()
    # SKIP RULE: kisi coin ki price na mile to sirf woh coin skip hota hai.
    prices = get_batch_prices(batch_symbols)
    closes_map = get_weekly_closed_closes(batch_symbols)

    bullish, bearish, scanned = [], [], 0
    skipped = []
    for sym in batch_symbols:
        closed = closes_map.get(sym)
        price = prices.get(sym)
        if not closed or price is None:
            # Data nahi mila (klines ya live price) — coin skip, batch chalta rahega.
            skipped.append(sym)
            continue
        # LIVE RSI: band weekly closes + aaj ki LIVE price (maujooda week ka close maan kar)
        try:
            rsi = compute_rsi(closed + [price])
        except Exception as e:  # noqa: BLE001 - is coin ko skip karo, baaqi chalte rahein
            skipped.append(sym)
            log(f"  {sym} skip — RSI nahi nikal saka: {e}")
            continue
        if rsi is None:
            skipped.append(sym)
            continue
        scanned += 1
        new_state = state_for(rsi)
        # PEHLI BAAR: coin pehli dafa dikha to sirf baseline set karo,
        # alert NAHI bhejo — warna pehle hi cycle mein un sab coins ke
        # alert aa jayenge jo pehle se 57 se upar / 43 se neeche hain.
        is_first_seen = sym not in state
        old_state = state.get(sym, {}).get("state", "neutral")

        if new_state == "bull" and old_state != "bull" and not is_first_seen:
            msg = bullish_msg(sym, price, rsi)
            bullish.append((sym, rsi))
            log(f"🟢 BULLISH {sym}  RSI {rsi:.2f}  {fmt_price(price)}")
            if not dry_run:
                try:
                    send_telegram(token, chat_id, msg)
                except Exception as e:  # noqa: BLE001
                    log(f"  Telegram fail ({sym}): {e}")
        elif new_state == "bear" and old_state != "bear" and not is_first_seen:
            msg = bearish_msg(sym, price, rsi)
            bearish.append((sym, rsi))
            log(f"🔴 BEARISH {sym}  RSI {rsi:.2f}  {fmt_price(price)}")
            if not dry_run:
                try:
                    send_telegram(token, chat_id, msg)
                except Exception as e:  # noqa: BLE001
                    log(f"  Telegram fail ({sym}): {e}")

        # State update: bull/bear/neutral — is se dobara alert tab hi
        # aayega jab RSI wapas 43–57 ke beech aakar phir cross kare.
        state[sym] = {"state": new_state, "rsi": round(rsi, 2),
                      "price": price, "updated_pkt": pkt_now_str()}

    if scanned == 0:
        # Batch ke KISI coin ka bhi data nahi mila — ye ek coin ka masla
        # nahi, Binance/API ka masla hai. Is liye error message banta hai.
        raise RuntimeError(
            f"is batch mein kisi coin ka data nahi mila (skip: {len(skipped)} coins)")

    save_state(state)
    next_batch = (batch_idx + 1) % num_batches
    save_rotation(next_batch, len(symbols), num_batches)
    log(f"Batch {batch_idx + 1}/{num_batches} done — scanned {scanned}, "
        f"skipped {len(skipped)}, bullish: {len(bullish)}, bearish: {len(bearish)}. "
        f"Agla batch: {next_batch + 1}/{num_batches}.")

    # Har batch ke baad status bhi bhejo — signal ho ya na ho.
    if SEND_SUMMARY and not dry_run:
        try:
            send_telegram(
                token, chat_id,
                batch_summary_msg(batch_idx, num_batches, batch_symbols,
                                  bullish, bearish, scanned, len(symbols),
                                  skipped=len(skipped), gap_min=gap_min),
            )
        except Exception as e:  # noqa: BLE001
            log(f"  Batch summary Telegram fail: {e}")
    elif dry_run:
        print("\n--- Batch summary (dry-run, Telegram nahi bheja) ---")
        print(batch_summary_msg(batch_idx, num_batches, batch_symbols,
                                bullish, bearish, scanned, len(symbols),
                                skipped=len(skipped), gap_min=gap_min)
               .replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", ""))
    return {"batch": batch_idx, "num_batches": num_batches,
            "bullish": len(bullish), "bearish": len(bearish), "scanned": scanned,
            "skipped": len(skipped)}


# ---------------- Main ----------------
def main():
    global BATCH_SIZE
    ap = argparse.ArgumentParser(description="Weekly RSI-7 crossover scanner — Binance Futures, batched")
    ap.add_argument("--dry-run", action="store_true",
                    help="Telegram NAHI bhejega, sirf print karega (test ke liye)")
    ap.add_argument("--test-telegram", action="store_true",
                    help="Telegram par ek test message bhejega aur band ho jayega")
    ap.add_argument("--batch", type=int, default=None,
                    help="Sirf yeh batch number scan kare (0 se shuru). Default: rotation se agla batch.")
    ap.add_argument("--batch-size", type=int, default=BATCH_SIZE,
                    help=f"Ek batch mein kitne coins (default {BATCH_SIZE})")
    ap.add_argument("--all", action="store_true",
                    help="Ek hi run mein TAMAM coins scan kare (rotation nahi, test ke liye)")
    ap.add_argument("--loop", action="store_true",
                    help="PC/VM mode: hamesha chalta rahega — har batch ke baad 3 min wait, phir agla batch")
    ap.add_argument("--interval", type=int, default=BATCH_INTERVAL_SEC,
                    help=f"--loop mein batches ke beech kitne seconds wait (default {BATCH_INTERVAL_SEC} = 3 min)")
    args = ap.parse_args()

    BATCH_SIZE = args.batch_size

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    if args.test_telegram:
        if not token or not chat_id:
            print("ERROR: TELEGRAM_BOT_TOKEN aur TELEGRAM_CHAT_ID set karein, phir --test-telegram chalaye.")
            sys.exit(1)
        send_telegram(token, chat_id,
                      "✅ <b>RSI Scanner v2.3 test — OK</b>\n"
                      "Binance Futures, tamam coins, 100-coin batches.\n"
                      f"Time (PKT): {pkt_now_str()}")
        print("Test message Telegram par bhej diya gaya. ✅")
        return

    if not args.dry_run and (not token or not chat_id):
        print("ERROR: TELEGRAM_BOT_TOKEN aur TELEGRAM_CHAT_ID environment variables mein set karein.")
        print("Baghair in ke Telegram nahi bhej sakta. Test ke liye: python3 rsi_scanner.py --dry-run")
        sys.exit(1)

    # gap_min: agle batch tak kitne minute — --loop mein interval jitna,
    # GitHub mode mein cron jitna (5 min). Summary aur error message mein yehi likha jata hai.
    gap_min = args.interval // 60 if args.loop else 5
    log(f"Scanner v2.3 start — Weekly RSI {RSI_PERIOD}, Bull &gt; {BULL_LEVEL:.0f}, "
        f"Bear &lt; {BEAR_LEVEL:.0f}, Batch {BATCH_SIZE} coins, har {gap_min} min")
    try:
        symbols = get_all_futures_symbols()
    except Exception as e:  # noqa: BLE001 - coin list hi na mile to bhi Telegram par batao
        notify_error(token, chat_id, "coin list lena", e, args.dry_run, gap_min)
        sys.exit(1)

    if args.all:
        # Test mode: tamam coins ek hi run mein, batches mein tod kar.
        num_batches = max(1, math.ceil(len(symbols) / BATCH_SIZE))
        for b in range(num_batches):
            try:
                run_one_batch(token, chat_id, symbols, b, args.dry_run, gap_min)
            except Exception as e:  # noqa: BLE001
                notify_error(token, chat_id, f"Batch {b + 1}/{num_batches}", e, args.dry_run, gap_min)
        return

    if args.loop:
        batch_idx = load_rotation()
        while True:
            try:
                run_one_batch(token, chat_id, symbols, batch_idx, args.dry_run, gap_min)
            except Exception as e:  # noqa: BLE001 - ek batch fail ho to bhi Telegram par batao, agla phir bhi try karo
                notify_error(token, chat_id, f"Batch {batch_idx + 1} (loop)", e, args.dry_run, gap_min)
            batch_idx = load_rotation()
            # List refresh: naye futures coins aa sakte hain — har cycle par dobara lao.
            if batch_idx == 0:
                try:
                    symbols = get_all_futures_symbols()
                except Exception as e:  # noqa: BLE001
                    log(f"Symbol list refresh fail: {e}")
            log(f"Sleeping {args.interval // 60} min — phir agla batch...")
            time.sleep(args.interval)
        return

    # GitHub Actions mode (default): EK batch, phir exit — bot sleep, cron 5 min baad jagayega.
    batch_idx = args.batch if args.batch is not None else load_rotation()
    try:
        run_one_batch(token, chat_id, symbols, batch_idx, args.dry_run, gap_min)
    except Exception as e:  # noqa: BLE001 - batch fail ho to bhi Telegram par batao, phir fail ho kar niklo
        notify_error(token, chat_id, f"Batch {batch_idx + 1}", e, args.dry_run, gap_min)
        sys.exit(1)


if __name__ == "__main__":
    main()
