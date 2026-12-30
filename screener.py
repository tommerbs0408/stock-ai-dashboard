#!/usr/bin/env python3
"""
Daily S&P 500 & Nasdaq-100 screener — robust replacement.

Design goals (why the old run kept dying in ~30 seconds):
- No AI/API key required. A missing secret can never kill the scan.
- Every ticker is isolated: one bad symbol is skipped, never fatal.
- Partial results are always written, even if Yahoo throttles us.
- Exit code 0 when at least MIN_RESULTS rows were produced, so a
  throttled day does not turn the whole workflow red.
- Plain prints (flushed) so the Actions log shows exactly where it is.

Output: data/screener_latest.csv + data/screener_latest.json
Score is a transparent momentum/trend rank — a watchlist aid,
not investment advice.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MIN_RESULTS = 10

# Liquid large-cap fallback universe (S&P 500 / Nasdaq-100 core).
# If a tickers.txt exists next to this file (one symbol per line),
# it replaces this list — that is how the full 500+100 list plugs in.
FALLBACK_TICKERS = (
    "AAPL MSFT NVDA AMZN GOOGL META AVGO TSLA BRK-B JPM LLY V MA UNH XOM "
    "COST HD PG JNJ WMT NFLX ABBV BAC CRM ORCL CVX AMD PEP KO ADBE LIN "
    "MCD CSCO ACN MRK ABT TMO WFC IBM GE CAT TXN QCOM INTU AMGN BKNG ISRG "
    "NOW AMAT MU LRCX PANW ADP GILD ADI VRTX REGN KLAC SNPS CDNS MAR "
    "CRWD MELI CTAS PAYX ORLY FTNT PCAR MCHP ROST DXCM ADSK WDAY AEP "
    "MNST KDP FAST EA CTSH EXC VRSK XEL TEAM ZS DDOG ANSS TTWO BIIB ILMN "
    "WBD ON DLTR MRVL LULU AZN ARM ASML PDD SHOP MU"
).split()


def load_tickers() -> list[str]:
    f = ROOT / "tickers.txt"
    if f.exists():
        tickers = [ln.strip().upper() for ln in f.read_text().splitlines()
                   if ln.strip() and not ln.startswith("#")]
        if tickers:
            print(f"Universe: {len(tickers)} tickers from tickers.txt", flush=True)
            return sorted(set(tickers))
    tickers = sorted(set(FALLBACK_TICKERS))
    print(f"Universe: {len(tickers)} fallback tickers (add tickers.txt for full list)",
          flush=True)
    return tickers


def rsi(close: pd.Series, period: int = 14) -> float:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    if loss.iloc[-1] == 0 or pd.isna(loss.iloc[-1]):
        return float("nan")
    return float(100 - 100 / (1 + gain.iloc[-1] / loss.iloc[-1]))


def score_row(close: pd.Series, volume: pd.Series) -> dict | None:
    close = close.dropna()
    if len(close) < 60:
        return None
    price = float(close.iloc[-1])
    def ret(days: int) -> float:
        return float(close.iloc[-1] / close.iloc[-1 - days] - 1) if len(close) > days else np.nan
    sma50 = float(close.tail(50).mean())
    sma200 = float(close.tail(200).mean()) if len(close) >= 200 else np.nan
    vol_ratio = float(volume.tail(5).mean() / volume.tail(50).mean()) \
        if volume.tail(50).mean() else np.nan
    r = rsi(close)
    # Transparent score: momentum (1m/3m/6m) + trend + volume, RSI sanity band.
    score = (40 * np.nan_to_num(ret(21)) + 35 * np.nan_to_num(ret(63))
             + 25 * np.nan_to_num(ret(126)))
    score += 5 if price > sma50 else -5
    if not np.isnan(sma200):
        score += 5 if sma50 > sma200 else -5
    if not np.isnan(vol_ratio):
        score += min(vol_ratio, 2.0) * 2
    if not np.isnan(r) and r > 75:
        score -= 5  # overheated
    return {
        "price": round(price, 2),
        "day_change_pct": round(ret(1) * 100, 2),
        "ret_1m_pct": round(ret(21) * 100, 2),
        "ret_3m_pct": round(ret(63) * 100, 2),
        "ret_6m_pct": round(ret(126) * 100, 2),
        "rsi14": None if np.isnan(r) else round(r, 1),
        "above_sma50": bool(price > sma50),
        "volume_ratio": None if np.isnan(vol_ratio) else round(vol_ratio, 2),
        "score": round(float(score), 2),
    }


def main() -> int:
    import yfinance as yf  # imported here so --help / syntax checks stay light

    tickers = load_tickers()
    rows, failed = [], []
    # Batch download in chunks; a failed chunk retries ticker-by-ticker.
    for i in range(0, len(tickers), 50):
        chunk = tickers[i:i + 50]
        print(f"Downloading {chunk[0]}..{chunk[-1]} ({i + len(chunk)}/{len(tickers)})",
              flush=True)
        try:
            data = yf.download(chunk, period="1y", interval="1d",
                               group_by="ticker", auto_adjust=True,
                               threads=True, progress=False)
        except Exception as exc:  # noqa: BLE001 - never fatal
            print(f"  chunk failed ({exc}); retrying individually", flush=True)
            data = None
        for t in chunk:
            try:
                if data is not None and len(chunk) > 1:
                    frame = data[t]
                elif data is not None:
                    frame = data
                else:
                    frame = yf.Ticker(t).history(period="1y", auto_adjust=True)
                result = score_row(frame["Close"], frame["Volume"])
                if result is None:
                    failed.append(t)
                else:
                    rows.append({"ticker": t, **result})
            except Exception as exc:  # noqa: BLE001 - skip, don't die
                print(f"  skip {t}: {exc}", flush=True)
                failed.append(t)

    DATA.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat()
    df = pd.DataFrame(rows).sort_values("score", ascending=False) if rows else pd.DataFrame()
    df.to_csv(DATA / "screener_latest.csv", index=False)
    (DATA / "screener_latest.json").write_text(json.dumps(
        {"generated_utc": stamp, "count": len(rows), "failed": failed,
         "results": rows and df.to_dict("records") or []},
        ensure_ascii=False, indent=2))
    print(f"Done: {len(rows)} scored, {len(failed)} skipped -> data/screener_latest.csv",
          flush=True)
    if len(rows) < MIN_RESULTS:
        print(f"ERROR: only {len(rows)} results (< {MIN_RESULTS}); "
              "likely a data-source outage.", flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
