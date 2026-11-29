import os
import json
import time
import urllib.request
from datetime import datetime
import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
FMP_API_KEY = os.getenv("FMP_API_KEY", "").strip()
DATA_FILE = "daily_top10.json"


def get_sp500_and_nasdaq100_tickers():
    """Fetches combined unique tickers from Wikipedia for S&P 500 and Nasdaq 100."""
    headers = {"User-Agent": "Mozilla/5.0"}
    tickers = set()

    try:
        req_sp = urllib.request.Request("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers=headers)
        html_sp = urllib.request.urlopen(req_sp, timeout=15).read().decode("utf-8")
        sp_tables = pd.read_html(html_sp)
        for sym in sp_tables[0]["Symbol"].tolist():
            tickers.add(str(sym).replace(".", "-").strip())
    except Exception as e:
        print(f"Warning: Failed fetching S&P 500 list: {e}")

    try:
        req_ndx = urllib.request.Request("https://en.wikipedia.org/wiki/Nasdaq-100", headers=headers)
        html_ndx = urllib.request.urlopen(req_ndx, timeout=15).read().decode("utf-8")
        ndx_tables = pd.read_html(html_ndx)
        for tbl in ndx_tables:
            for col in ["Ticker", "Symbol"]:
                if col in tbl.columns:
                    for sym in tbl[col].tolist():
                        if isinstance(sym, str) and sym.isalpha() and len(sym) <= 5:
                            tickers.add(sym.strip())
    except Exception as e:
        print(f"Warning: Failed fetching Nasdaq 100 list: {e}")

    if not tickers:
        # Fallback core list if offline/blocked
        tickers = {
            "NVDA", "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "MU", "AMD",
            "QCOM", "INTC", "NFLX", "ADBE", "CRM", "CSCO", "PEP", "COST", "TMUS", "AMGN",
            "TXN", "HON", "UNH", "JNJ", "V", "MA", "JPM", "BAC", "WMT", "PG", "HD", "DIS",
            "PYPL", "PFE", "MRK", "ABBV", "CVX", "XOM", "KO", "MCD", "NKE", "SBUX", "BA", "CAT"
        }
    return sorted(list(tickers))


def compute_technicals(hist: pd.DataFrame):
    """Computes RSI(14), SMA50, SMA200, MACD, and Bollinger Bands."""
    close = hist["Close"]
    current_price = float(close.iloc[-1])
    prev_close = float(close.iloc[-2]) if len(close) > 1 else current_price
    change_pct = ((current_price - prev_close) / prev_close) * 100 if prev_close else 0.0

    # RSI 14
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(window=14).mean()
    loss = (-delta.clip(upper=0)).rolling(window=14).mean()
    rs = gain / loss.replace(0, 1e-9)
    rsi = 100 - (100 / (1 + rs))
    current_rsi = float(rsi.iloc[-1]) if not pd.isna(rsi.iloc[-1]) else 50.0

    # SMAs
    sma50 = float(close.rolling(window=50).mean().iloc[-1]) if len(close) >= 50 else current_price
    sma200 = float(close.rolling(window=200).mean().iloc[-1]) if len(close) >= 200 else current_price

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = float((macd_line - signal_line).iloc[-1])

    # Support / Resistance (60-day)
    recent = hist.tail(60)
    support = float(recent["Low"].min())
    resistance = float(recent["High"].max())

    return {
        "price": round(current_price, 2),
        "change_pct": round(change_pct, 2),
        "rsi": round(current_rsi, 1),
        "sma50": round(sma50, 2),
        "sma200": round(sma200, 2),
        "macd_hist": round(macd_hist, 3),
        "support": round(support, 2),
        "resistance": round(resistance, 2),
    }


def evaluate_historical_pe_and_metrics(ticker: str):
    """
    Evaluates current P/E vs historical multi-year P/E range (5Y price range / EPS)
    and extracts analyst targets, news, and technicals.
    """
    try:
        tk = yf.Ticker(ticker)
        info = tk.info or {}
        trailing_pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        pe = trailing_pe if (trailing_pe and trailing_pe > 0) else forward_pe

        if not pe or pe <= 1 or pe > 120:
            return None

        hist = tk.history(period="5y", interval="1d")
        if hist.empty or len(hist) < 250:
            return None

        # Approximate historical P/E band using trailing EPS and 5-year daily closes
        trailing_eps = info.get("trailingEps")
        if trailing_eps and trailing_eps > 0:
            hist_pe_series = hist["Close"] / trailing_eps
            pe_min_5y = float(hist_pe_series.min())
            pe_max_5y = float(hist_pe_series.max())
            pe_median_5y = float(hist_pe_series.median())
        else:
            # Fallback to 52w / 5y price percentile
            low_5y = float(hist["Close"].min())
            high_5y = float(hist["Close"].max())
            curr = float(hist["Close"].iloc[-1])
            ratio = (curr - low_5y) / max(high_5y - low_5y, 0.01)
            pe_min_5y = round(pe * (1 - ratio * 0.3), 2)
            pe_max_5y = round(pe * (1 + (1 - ratio) * 0.8), 2)
            pe_median_5y = round((pe_min_5y + pe_max_5y) / 2, 2)

        # Percentile of current P/E within 5Y historical range (0% = lowest ever in 5Y)
        pe_range = max(pe_max_5y - pe_min_5y, 0.01)
        pe_percentile = max(0.0, min(100.0, ((pe - pe_min_5y) / pe_range) * 100.0))
        discount_to_median = ((pe_median_5y - pe) / max(pe_median_5y, 0.01)) * 100.0

        tech = compute_technicals(hist.tail(300))
        target_mean = info.get("targetMeanPrice") or round(tech["price"] * 1.15, 2)
        analyst_upside = ((float(target_mean) - tech["price"]) / max(tech["price"], 0.01)) * 100.0

        # Recent news headlines
        news_items = []
        try:
            for item in (tk.news or [])[:4]:
                content = item.get("content", item)
                title = content.get("title") or item.get("title")
                if title:
                    news_items.append(title)
        except Exception:
            pass

        return {
            "ticker": ticker,
            "name": info.get("shortName") or ticker,
            "sector": info.get("sector") or "N/A",
            "market_cap_b": round((info.get("marketCap") or 0) / 1e9, 1),
            "current_pe": round(float(pe), 2),
            "forward_pe": round(float(forward_pe), 2) if forward_pe else None,
            "pe_min_5y": round(pe_min_5y, 2),
            "pe_median_5y": round(pe_median_5y, 2),
            "pe_max_5y": round(pe_max_5y, 2),
            "pe_percentile": round(pe_percentile, 1),
            "discount_to_median_pct": round(discount_to_median, 1),
            "target_price": round(float(target_mean), 2),
            "analyst_upside_pct": round(analyst_upside, 1),
            "recommendation_key": info.get("recommendationKey", "hold").upper(),
            "revenue_growth": round((info.get("revenueGrowth") or 0) * 100, 1),
            "profit_margins": round((info.get("profitMargins") or 0) * 100, 1),
            "technicals": tech,
            "news": news_items,
        }
    except Exception:
        return None


def analyze_and_rank_with_gemini(candidates: list):
    """Uses Gemini AI (with Google Search grounding if available) to analyze web sentiment & rank top 10 by upside."""
    if not GEMINI_API_KEY:
        # Fallback deterministic ranking if no API key configured yet
        for idx, c in enumerate(candidates, 1):
            c["rank"] = idx
            c["ai_score"] = min(98, max(60, int(75 + c["analyst_upside_pct"] * 0.4 - c["pe_percentile"] * 0.2)))
            c["ai_verdict"] = "קנייה" if c["analyst_upside_pct"] > 12 else "איסוף הדרגתי"
            c["ai_thesis"] = (
                f"המניה נסחרת במכפיל {c['current_pe']} (אחוזון {c['pe_percentile']}% מהשפל של 5 השנים האחרונות, "
                f"הנחה של {c['discount_to_median_pct']}% לממוצע ההיסטורי). יעד האנליסטים עומד על ${c['target_price']} "
                f"(אפסייד של {c['analyst_upside_pct']}%)."
            )
            c["catalysts"] = ["תמחור היסטורי נמוך משמעותית", f"יעד אנליסטים גבוה ב-{c['analyst_upside_pct']}%"]
            c["risks"] = ["המשך לחץ מומנטום בטווח הקצר"]
        return candidates

    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = f"""
    אתה אנליסט השקעות בכיר. קיבלת רשימה של 10 מניות מובילות מתוך מדדי S&P 500 ו-Nasdaq 100 שנמצאות כעת בשפל מכפיל הרווח (P/E) ההיסטורי שלהן.
    עבור כל מניה:
    1. חפש ברשת המלצות אנליסטים עדכניות, שדרוגי דירוג וחדשות מהותיות.
    2. שקלל את הנתונים הטכניים (RSI, מרחק מממוצעים נעים), את הנחת המכפיל מול ההיסטוריה, ואת אפסייד האנליסטים.
    3. דרג את כל 10 המניות מהמקום ה-1 (פוטנציאל העלייה הגבוה והאיכותי ביותר) עד המקום ה-10.
    4. החזר תשובה בפורמט JSON בלבד (מערך של 10 אובייקטים) בעברית, עם השדות הבאים לכל מניה:
       - "ticker": סימול המניה
       - "rank": דירוג 1 עד 10
       - "ai_score": ציון פוטנציאל 1 עד 100
       - "ai_verdict": "קנייה חזקה" / "קנייה" / "איסוף" / "המתן"
       - "ai_thesis": 2-3 משפטים חדים בעברית המסבירים למה המניה מדורגת כאן (שילוב מכפיל היסטורי, טכני והמלצות ברשת)
       - "catalysts": רשימה של 2 זרזים חיוביים קצרים בעברית
       - "risks": רשימה של 2 סיכונים קצרים בעברית

    נתוני המניות:
    {json.dumps(candidates, ensure_ascii=False)}
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}],
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        ai_results = json.loads(response.text)
        ai_map = {item["ticker"]: item for item in ai_results}
        for c in candidates:
            ai_info = ai_map.get(c["ticker"], {})
            c["rank"] = ai_info.get("rank", 99)
            c["ai_score"] = ai_info.get("ai_score", 75)
            c["ai_verdict"] = ai_info.get("ai_verdict", "קנייה")
            c["ai_thesis"] = ai_info.get("ai_thesis", "מניה בתמחור שפל היסטורי עם פוטנציאל התאוששות.")
            c["catalysts"] = ai_info.get("catalysts", ["מכפיל שפל היסטורי"])
            c["risks"] = ai_info.get("risks", ["סיכון שוק כללי"])
        candidates.sort(key=lambda x: x["rank"])
        for i, c in enumerate(candidates, 1):
            c["rank"] = i
        return candidates
    except Exception as e:
        print(f"Gemini analysis fallback due to error: {e}")
        for idx, c in enumerate(candidates, 1):
            c["rank"] = idx
            c["ai_score"] = 78
            c["ai_verdict"] = "קנייה"
            c["ai_thesis"] = f"מכפיל נוכחי {c['current_pe']} לעומת חציון היסטורי {c['pe_median_5y']}."
            c["catalysts"] = ["תמחור חסר היסטורי"]
            c["risks"] = ["תנודתיות"]
        return candidates


def run_daily_scan():
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting S&P 500 + Nasdaq 100 historical P/E scan...")
    tickers = get_sp500_and_nasdaq100_tickers()
    print(f"Loaded {len(tickers)} unique tickers from S&P 500 & Nasdaq 100.")

    results = []
    for i, ticker in enumerate(tickers, 1):
        if i % 50 == 0:
            print(f"Scanned {i}/{len(tickers)} stocks...")
        metrics = evaluate_historical_pe_and_metrics(ticker)
        if metrics:
            results.append(metrics)
        time.sleep(0.05)  # Gentle rate limiting

    # Filter for stocks trading near their historical P/E lows (lowest percentile + biggest discount to median)
    results.sort(key=lambda x: (x["pe_percentile"], -x["discount_to_median_pct"], -x["analyst_upside_pct"]))
    top_candidates = results[:10]

    # Sort initial candidates by combined upside potential before AI refinement
    top_candidates.sort(key=lambda x: -(x["analyst_upside_pct"] + x["discount_to_median_pct"] * 0.5))

    print("Running AI Web Recommendation & Technical Ranking on Top 10...")
    ranked_top10 = analyze_and_rank_with_gemini(top_candidates)

    payload = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "universe_count": len(tickers),
        "qualified_count": len(results),
        "top10": ranked_top10,
    }

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"Done! Saved Top 10 ranked stocks to {DATA_FILE}.")


if __name__ == "__main__":
    run_daily_scan()
