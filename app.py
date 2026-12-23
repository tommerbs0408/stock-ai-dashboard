# -*- coding: utf-8 -*-
"""
קיימא השקעות וניתוחים — גרסה 8
================================
דשבורד מניות בעברית (RTL) בסגנון Investing.com.

עקרון מנחה בגרסה זו: **אין נתונים מומצאים**.
כל מספר מגיע מ-Yahoo Finance (yfinance) או מחושב באופן שקוף מהיסטוריית
מחירים אמיתית. נתון חסר מוצג כ-"—" ולא מוחלף בנוסחה/הערכה שקטה.

הרצה מקומית:  streamlit run app-v8.py
מפתח Gemini (אופציונלי): st.secrets["GEMINI_API_KEY"] או משתנה סביבה.
"""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

try:
    import google.generativeai as genai
except Exception:  # החבילה אופציונלית — הדשבורד עובד גם בלעדיה
    genai = None

IL_TZ = ZoneInfo("Asia/Jerusalem")
MISSING = "—"
DISCLAIMER = (
    "⚠️ אין זו המלצת השקעה. הנתונים מ-Yahoo Finance ועלולים להיות מעוכבים "
    "או שגויים. הציונים והאותות מחושבים אוטומטית ואינם תחליף לייעוץ מקצועי."
)

# ---------------------------------------------------------------------------
# 1. הגדרות עמוד ועיצוב
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="קיימא השקעות וניתוחים",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;600;700&display=swap');
    html, body, [class*="css"], .stApp {
        font-family: 'Rubik', sans-serif !important;
        direction: rtl; text-align: right;
        background-color: #0B0F19; color: #F3F4F6;
    }
    #MainMenu, footer, .stDeployButton {visibility: hidden; display: none !important;}
    header {background: transparent !important;}
    .block-container {padding-top: 1rem !important; max-width: 1200px;}

    .hero-header {
        background: linear-gradient(135deg, #111827 0%, #1E293B 100%);
        border: 1px solid rgba(56,189,248,.28); border-radius: 18px;
        padding: 16px 18px; margin-bottom: 12px;
    }
    .hero-title {font-size: 1.5rem; font-weight: 700; margin: 0;
        background: linear-gradient(90deg,#38BDF8,#818CF8);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;}
    .hero-subtitle {font-size: .82rem; color: #94A3B8; margin: 2px 0 0;}

    .kpi-grid {display: grid; grid-template-columns: repeat(auto-fit,minmax(150px,1fr));
        gap: 8px; margin-bottom: 12px;}
    .kpi-card {background:#111827; border:1px solid #1F2937; border-radius:14px;
        padding:11px 8px; text-align:center;}
    .kpi-label {font-size:.72rem; color:#9CA3AF; margin-bottom:3px;}
    .kpi-value {font-size:1.08rem; font-weight:700; color:#F9FAFB;}
    .kpi-sub {font-size:.75rem; margin-top:2px;}

    .stock-card {background:#111827; border:1px solid #1F2937; border-radius:14px;
        padding:14px; margin-bottom:10px;}
    .pos {color:#34D399;} .neg {color:#F87171;} .muted {color:#9CA3AF;}
    .ltr {direction:ltr; unicode-bidi:isolate; display:inline-block;}

    /* שדות קלט כהים — בלי לבן בוהק */
    .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div,
    .stMultiSelect div[data-baseweb="select"] > div, .stTextArea textarea {
        background-color:#111827 !important; color:#F3F4F6 !important;
        border:1px solid #374151 !important; border-radius:10px !important;
    }
    .stTextInput label, .stSelectbox label, .stMultiSelect label,
    .stSlider label, .stCheckbox label, .stRadio label {color:#D1D5DB !important;}
    [data-testid="stDataFrame"] {background:#111827; border-radius:12px;}
    .stTabs [data-baseweb="tab-list"] {gap:4px; flex-wrap:wrap;}
    .stTabs [data-baseweb="tab"] {background:#111827; border:1px solid #1F2937;
        border-radius:10px 10px 0 0; color:#D1D5DB; padding:6px 12px;}
    .stTabs [aria-selected="true"] {color:#38BDF8 !important; border-bottom:2px solid #38BDF8;}
    .disclaimer {font-size:.75rem; color:#9CA3AF; border-top:1px solid #1F2937;
        padding-top:10px; margin-top:18px; line-height:1.6;}
    @media (max-width: 640px) {
        .hero-title {font-size:1.15rem;}
        .kpi-value {font-size:.95rem;}
    }
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# 2. יקום המניות (S&P 100 בקירוב) ומדדי שוק
# ---------------------------------------------------------------------------
MEGA_CAP_TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL",
                    "META", "BRK-B", "TSLA", "AVGO", "LLY"]

SCAN_UNIVERSE = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "BRK-B", "TSLA", "AVGO", "LLY",
    "JPM", "V", "UNH", "XOM", "MA", "COST", "HD", "PG", "JNJ", "NFLX",
    "CRM", "BAC", "ORCL", "AMD", "ADBE", "PEP", "KO", "TMO", "MCD", "DIS",
    "CSCO", "INTC", "QCOM", "TXN", "INTU", "AMAT", "NOW", "UBER", "PYPL", "NKE",
    "BA", "SBUX", "MU", "LRCX", "PANW", "CRWD", "WMT", "CVX", "ABT", "MRK",
    "ACN", "LIN", "DHR", "VZ", "T", "NEE", "PM", "UNP", "HON", "LOW",
    "IBM", "CAT", "GS", "MS", "AXP", "BLK", "SPGI", "BKNG", "ADI", "GILD",
    "MDLZ", "ADP", "VRTX", "REGN", "MMC", "CB", "C", "WFC", "SCHW", "DE",
    "SYK", "BSX", "TJX", "EL", "CI", "MO", "DUK", "SO", "CL", "EOG",
    "SLB", "COP", "ISRG", "ZTS", "PGR", "CME", "ICE", "AON", "USB", "PNC",
    "MMM", "GE", "RTX", "LMT", "NOC", "F", "GM", "MAR", "HLT", "ORLY",
]

MARKET_INDICES = [
    ("^GSPC", "S&P 500"), ("^IXIC", "Nasdaq"), ("^DJI", "Dow Jones"),
    ("^VIX", "VIX"), ("ILS=X", "USD/ILS"),
]

WATCHLIST_FILE = "watchlist.json"
HOT_HISTORY_FILE = "hot_alerts_history.json"
DEFAULT_WATCHLIST = ["NVDA", "GOOGL", "META", "MCD", "MU"]

# ---------------------------------------------------------------------------
# 3. עזרי עיצוב מספרים (עם בידוד bidi כדי ש-+25.0% יוצג נכון ב-RTL)
# ---------------------------------------------------------------------------

def ltr(text):
    """עוטף מספר/אחוז ב-span עם כיוון LTR מבודד."""
    return f'<span class="ltr">{text}</span>'


def _is_num(v):
    return v is not None and isinstance(v, (int, float, np.floating)) and np.isfinite(float(v))


def fmt_money(v, digits=2):
    return ltr(f"${float(v):,.{digits}f}") if _is_num(v) else MISSING


def fmt_num(v, digits=1):
    return ltr(f"{float(v):,.{digits}f}") if _is_num(v) else MISSING


def fmt_pct(v, digits=1, signed=True):
    """v כשבר עשרוני (0.25 = 25%)."""
    if not _is_num(v):
        return MISSING
    sign = "+" if signed and float(v) > 0 else ""
    cls = "pos" if float(v) > 0 else ("neg" if float(v) < 0 else "muted")
    return f'<span class="ltr {cls}">{sign}{float(v) * 100:.{digits}f}%</span>'


def fmt_big(v):
    """שווי שוק: $3.20T / $850.0B / $95.0M."""
    if not _is_num(v) or float(v) <= 0:
        return MISSING
    v = float(v)
    if v >= 1e12:
        return ltr(f"${v / 1e12:.2f}T")
    if v >= 1e9:
        return ltr(f"${v / 1e9:.1f}B")
    if v >= 1e6:
        return ltr(f"${v / 1e6:.1f}M")
    return ltr(f"${v:,.0f}")


def safe_float(v):
    try:
        f = float(v)
        return f if np.isfinite(f) else None
    except (TypeError, ValueError):
        return None

# ---------------------------------------------------------------------------
# 4. אינדיקטורים טכניים וציון שקוף (פונקציות טהורות — ניתנות לבדיקה)
# ---------------------------------------------------------------------------

def compute_indicators(df):
    """מחזיר אינדיקטורים + פירוק הצבעות. כל הצבעה: +1 שורי / 0 ניטרלי / -1 דובי."""
    if df is None or df.empty or "Close" not in df.columns or len(df) < 30:
        return {}
    close = df["Close"].astype(float)
    price = float(close.iloc[-1])

    def ma(n):
        return float(close.rolling(n).mean().iloc[-1]) if len(close) >= n else None

    ma20, ma50, ma200 = ma(20), ma(50), ma(200)

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi_series = 100 - 100 / (1 + rs)
    rsi = safe_float(rsi_series.iloc[-1])
    if rsi is None:
        rsi = 50.0

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd = float(macd_line.iloc[-1])
    macd_sig = float(signal_line.iloc[-1])

    votes = []  # (תווית, הצבעה, פירוט)

    def ma_vote(label, value):
        if value is None:
            votes.append((label, 0, "אין מספיק היסטוריה"))
        elif price > value:
            votes.append((label, 1, f"מחיר מעל {label} (${value:,.2f})"))
        else:
            votes.append((label, -1, f"מחיר מתחת ל{label} (${value:,.2f})"))

    ma_vote("MA20", ma20)
    ma_vote("MA50", ma50)
    ma_vote("MA200", ma200)

    if ma50 is not None and ma200 is not None:
        votes.append(("MA50 מול MA200", 1 if ma50 > ma200 else -1,
                      "MA50 מעל MA200" if ma50 > ma200 else "MA50 מתחת ל-MA200"))

    if macd > macd_sig:
        votes.append(("MACD", 1, f"MACD ({macd:.2f}) מעל קו האות ({macd_sig:.2f})"))
    else:
        votes.append(("MACD", -1, f"MACD ({macd:.2f}) מתחת לקו האות ({macd_sig:.2f})"))

    if rsi < 30:
        votes.append(("RSI", 1, f"RSI {rsi:.0f} — מכירת יתר (פוטנציאל תיקון)"))
    elif rsi > 70:
        votes.append(("RSI", -1, f"RSI {rsi:.0f} — קניית יתר"))
    elif rsi >= 50:
        votes.append(("RSI", 1, f"RSI {rsi:.0f} — מומנטום חיובי"))
    else:
        votes.append(("RSI", -1, f"RSI {rsi:.0f} — מומנטום שלילי"))

    total = sum(v for _, v, _ in votes)
    max_total = len(votes)
    score = round(100 * total / max_total) if max_total else 0  # ‎-100..+100

    # תווית מגמה כנה: לעולם לא "מגמת עלייה" כשהמחיר מתחת לשני הממוצעים
    below_both = (ma50 is not None and ma200 is not None
                  and price < ma50 and price < ma200)
    above_both = (ma50 is not None and ma200 is not None
                  and price > ma50 and price > ma200)
    if below_both and score <= 0:
        label = "שלילי — מגמת ירידה 🔴"
    elif above_both and score >= 40:
        label = "חיובי — מגמת עלייה 🟢"
    elif score >= 40:
        label = "חיובי 🟢"
    elif score <= -40:
        label = "שלילי 🔴"
    else:
        label = "ניטרלי / מעורב 🟡"

    recent = df.tail(30)
    return {
        "price": price, "ma20": ma20, "ma50": ma50, "ma200": ma200,
        "rsi": rsi, "macd": macd, "macd_signal": macd_sig,
        "macd_hist": macd - macd_sig,
        "support": safe_float(recent["Low"].min()) if "Low" in recent else None,
        "resistance": safe_float(recent["High"].max()) if "High" in recent else None,
        "votes": votes, "score": score, "label": label,
        "_macd_line": macd_line, "_signal_line": signal_line, "_rsi_series": rsi_series,
    }


def composite_score(info, tech, pe_discount=None):
    """
    ציון משוקלל שקוף 0..100 משלושה רכיבים. רכיב בלי נתונים מושמט
    והמשקלות מנורמלות מחדש — לא ממציאים ערכים.
    מחזיר (ציון, תווית, פירוק[(שם, ציון-רכיב, הסבר)]).
    """
    parts = []  # (שם, משקל, ציון 0..100, הסבר)

    # תמחור: אפסייד ליעד אנליסטים + הנחת P/E מול היסטורי
    price = safe_float(info.get("currentPrice"))
    target = safe_float(info.get("targetMeanPrice"))
    val_scores, val_notes = [], []
    if price and target and price > 0:
        upside = target / price - 1
        val_scores.append(max(0.0, min(100.0, 50 + upside * 200)))  # +25% -> 100
        val_notes.append(f"אפסייד ליעד אנליסטים {upside * 100:+.1f}%")
    if pe_discount is not None:
        val_scores.append(max(0.0, min(100.0, 50 - pe_discount * 200)))
        val_notes.append(f"P/E מול ממוצע היסטורי {pe_discount * 100:+.1f}%")
    if val_scores:
        parts.append(("תמחור", 0.40, float(np.mean(val_scores)), "; ".join(val_notes)))

    # איכות: ROE, שולי רווח, צמיחת הכנסות
    q_scores, q_notes = [], []
    roe = safe_float(info.get("returnOnEquity"))
    if roe is not None:
        q_scores.append(max(0.0, min(100.0, roe * 250)))  # ROE 40% -> 100
        q_notes.append(f"ROE {roe * 100:.1f}%")
    margin = safe_float(info.get("profitMargins"))
    if margin is not None:
        q_scores.append(max(0.0, min(100.0, margin * 250)))
        q_notes.append(f"שולי רווח {margin * 100:.1f}%")
    growth = safe_float(info.get("revenueGrowth"))
    if growth is not None:
        q_scores.append(max(0.0, min(100.0, 50 + growth * 150)))
        q_notes.append(f"צמיחת הכנסות {growth * 100:+.1f}%")
    if q_scores:
        parts.append(("איכות פיננסית", 0.35, float(np.mean(q_scores)), "; ".join(q_notes)))

    # מומנטום טכני
    if tech and "score" in tech:
        parts.append(("מומנטום טכני", 0.25, (tech["score"] + 100) / 2,
                      f"ציון טכני {tech['score']:+d} מתוך 100"))

    if not parts:
        return None, "אין מספיק נתונים", []

    total_w = sum(w for _, w, _, _ in parts)
    score = sum(w * s for _, w, s, _ in parts) / total_w
    breakdown = [(name, round(s), note) for name, _, s, note in parts]

    if score >= 75:
        label = "STRONG BUY 🟢🟢"
    elif score >= 60:
        label = "BUY 🟢"
    elif score >= 45:
        label = "HOLD 🟡"
    elif score >= 30:
        label = "SELL 🔴"
    else:
        label = "STRONG SELL 🔴🔴"
    return round(score), label, breakdown

# ---------------------------------------------------------------------------
# 5. שכבת נתונים — Yahoo Finance בלבד, עם מטמון
# ---------------------------------------------------------------------------

@st.cache_data(ttl=900, show_spinner=False)
def get_history(ticker, period="1y"):
    """היסטוריית מחירים אמיתית. מחזיר DataFrame ריק אם אין נתונים."""
    try:
        df = yf.Ticker(ticker).history(period=period, auto_adjust=False)
        if df is None or df.empty:
            return pd.DataFrame()
        return df.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def get_info(ticker):
    """נתוני חברה מ-yfinance .info. מילון ריק אם נכשל — בלי השלמות מומצאות."""
    try:
        info = yf.Ticker(ticker).info
        return info if isinstance(info, dict) else {}
    except Exception:
        return {}


@st.cache_data(ttl=3600, show_spinner=False)
def get_news(ticker, limit=6):
    try:
        raw = yf.Ticker(ticker).news or []
    except Exception:
        return []
    items = []
    for entry in raw[:limit]:
        content = entry.get("content", entry) if isinstance(entry, dict) else {}
        title = content.get("title")
        url = (content.get("canonicalUrl") or {}).get("url") or content.get("link")
        publisher = (content.get("provider") or {}).get("displayName") or content.get("publisher")
        if title and url:
            items.append({"title": title, "url": url, "publisher": publisher or ""})
    return items


@st.cache_data(ttl=3600, show_spinner=False)
def get_next_earnings(ticker):
    """תאריך דוח קרוב כמחרוזת, או None."""
    info = get_info(ticker)
    ts = info.get("earningsTimestamp") or info.get("earningsTimestampStart")
    if ts:
        try:
            return datetime.fromtimestamp(float(ts), tz=IL_TZ).strftime("%d/%m/%Y")
        except Exception:
            pass
    try:
        cal = yf.Ticker(ticker).calendar
        dates = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if dates:
            d = dates[0]
            return d.strftime("%d/%m/%Y") if hasattr(d, "strftime") else str(d)
    except Exception:
        pass
    return None


@st.cache_data(ttl=900, show_spinner=False)
def get_market_strip():
    """מדדי שוק: מחיר אחרון ושינוי יומי אמיתי מהיסטוריה."""
    out = []
    try:
        data = yf.download([s for s, _ in MARKET_INDICES], period="5d",
                           progress=False, group_by="ticker", threads=True)
    except Exception:
        return out
    for symbol, label in MARKET_INDICES:
        try:
            closes = data[symbol]["Close"].dropna()
            if len(closes) >= 2:
                last, prev = float(closes.iloc[-1]), float(closes.iloc[-2])
                out.append((label, last, last / prev - 1))
            elif len(closes) == 1:
                out.append((label, float(closes.iloc[-1]), None))
        except Exception:
            continue
    return out


def build_stock_row(ticker):
    """
    שורת מניה אחת לסריקה/כרטיסים. כל הערכים אמיתיים או None.
    P/E היסטורי: קירוב שקוף = ממוצע מחיר סגירה 6 חודשים / EPS מדווח (trailingEps).
    """
    info = get_info(ticker)
    hist = get_history(ticker, "1y")
    if hist.empty and not info:
        return None

    price = safe_float(info.get("currentPrice")) or safe_float(info.get("regularMarketPrice"))
    if price is None and not hist.empty:
        price = float(hist["Close"].iloc[-1])
    prev = safe_float(info.get("previousClose"))
    if prev is None and len(hist) >= 2:
        prev = float(hist["Close"].iloc[-2])
    day_change = (price / prev - 1) if price and prev else None

    pe = safe_float(info.get("trailingPE"))
    eps = safe_float(info.get("trailingEps"))
    pe_hist = None
    if eps and eps > 0 and len(hist) >= 60:
        avg_close_6m = float(hist["Close"].tail(126).mean())
        pe_hist = avg_close_6m / eps
    pe_discount = (pe / pe_hist - 1) if pe and pe_hist and pe_hist > 0 else None

    target = safe_float(info.get("targetMeanPrice"))
    upside = (target / price - 1) if price and target else None

    tech = compute_indicators(hist)
    score, label, breakdown = composite_score(
        {**info, "currentPrice": price}, tech, pe_discount)

    return {
        "ticker": ticker,
        "name": info.get("shortName") or info.get("longName") or ticker,
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "price": price,
        "day_change": day_change,
        "market_cap": safe_float(info.get("marketCap")),
        "pe": pe,
        "forward_pe": safe_float(info.get("forwardPE")),
        "pe_hist": pe_hist,
        "pe_discount": pe_discount,
        "eps": eps,
        "target": target,
        "target_low": safe_float(info.get("targetLowPrice")),
        "target_high": safe_float(info.get("targetHighPrice")),
        "num_analysts": info.get("numberOfAnalystOpinions"),
        "upside": upside,
        "revenue_growth": safe_float(info.get("revenueGrowth")),
        "profit_margin": safe_float(info.get("profitMargins")),
        "roe": safe_float(info.get("returnOnEquity")),
        "free_cashflow": safe_float(info.get("freeCashflow")),
        "dividend_yield": safe_float(info.get("dividendYield")),
        "beta": safe_float(info.get("beta")),
        "score": score,
        "label": label,
        "breakdown": breakdown,
        "tech": tech,
        "info": info,
        "hist": hist,
    }


def scan_universe(tickers, progress_cb=None):
    """סורק רשימת מניות במקביל. מחזיר רשימת שורות תקינות בלבד."""
    rows = []
    done = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        for row in pool.map(build_stock_row, tickers):
            done += 1
            if progress_cb:
                progress_cb(done, len(tickers))
            if row and row["price"]:
                rows.append(row)
    return rows


def is_hot(row):
    """
    לוגיקת 'מניה חמה' המקורית, על נתונים אמיתיים בלבד:
    רווחית + תזרים חופשי חיובי + צמיחת הכנסות חיובית +
    P/E נמוך ב-20% לפחות מהממוצע ההיסטורי (קירוב מתועד).
    """
    return (
        row["pe_discount"] is not None and row["pe_discount"] <= -0.20
        and row["profit_margin"] is not None and row["profit_margin"] > 0
        and row["free_cashflow"] is not None and row["free_cashflow"] > 0
        and row["revenue_growth"] is not None and row["revenue_growth"] > 0
    )

# ---------------------------------------------------------------------------
# 6. שמירת מצב: רשימת מעקב (URL + קובץ) והיסטוריית התראות (קובץ)
# ---------------------------------------------------------------------------

def load_json(path, default):
    try:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return default


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception:
        return False


def get_watchlist():
    """קודם מה-URL (?wl=NVDA,GOOGL) — שורד רענון; אחר כך מקובץ; אחר כך ברירת מחדל."""
    param = st.query_params.get("wl")
    if param:
        wl = [t.strip().upper() for t in param.split(",") if t.strip()]
        if wl:
            return wl
    wl = load_json(WATCHLIST_FILE, None)
    if isinstance(wl, list) and wl:
        return [str(t).upper() for t in wl]
    return list(DEFAULT_WATCHLIST)


def save_watchlist(wl):
    st.query_params["wl"] = ",".join(wl)
    save_json(WATCHLIST_FILE, wl)  # ב-Streamlit Cloud הקובץ עלול להתאפס; ה-URL נשמר


def record_hot_history(hot_rows):
    """מתעד התראות 'מניה חמה' להיום (קובץ מקומי; ב-Cloud עלול להתאפס בהפעלה מחדש)."""
    log = load_json(HOT_HISTORY_FILE, [])
    if not isinstance(log, list):
        log = []
    today = datetime.now(IL_TZ).strftime("%Y-%m-%d")
    existing = {(i.get("date"), i.get("ticker")) for i in log if isinstance(i, dict)}
    changed = False
    for r in hot_rows:
        if (today, r["ticker"]) not in existing:
            log.insert(0, {
                "date": today, "ticker": r["ticker"], "name": r["name"],
                "alert_price": r["price"], "pe": r["pe"],
                "pe_hist": r["pe_hist"], "pe_discount": r["pe_discount"],
            })
            changed = True
    if changed:
        save_json(HOT_HISTORY_FILE, log[:200])
    return log

# ---------------------------------------------------------------------------
# 7. גרף מתקדם: נרות/קו + נפח + RSI + MACD
# ---------------------------------------------------------------------------

def render_chart(df, ticker, chart_type="נרות", show_ma=(20, 50, 200),
                 show_rsi=True, show_macd=True):
    if df is None or df.empty:
        st.info("אין נתוני מחיר זמינים למניה זו.")
        return
    tech = compute_indicators(df)
    rows = 1 + 1 + int(show_rsi) + int(show_macd)  # מחיר + נפח + ...
    heights = [0.52, 0.14] + ([0.17] if show_rsi else []) + ([0.17] if show_macd else [])
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                        vertical_spacing=0.03, row_heights=heights)

    if chart_type == "נרות" and {"Open", "High", "Low"}.issubset(df.columns):
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"], low=df["Low"],
            close=df["Close"], name="מחיר",
            increasing_line_color="#10B981", decreasing_line_color="#EF4444",
        ), row=1, col=1)
    else:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["Close"], name="מחיר סגירה",
            line=dict(color="#38BDF8", width=1.8),
            fill="tozeroy", fillcolor="rgba(56,189,248,0.08)",
        ), row=1, col=1)

    ma_colors = {20: "#38BDF8", 50: "#F59E0B", 200: "#A78BFA"}
    for n in show_ma:
        if len(df) >= n:
            fig.add_trace(go.Scatter(
                x=df.index, y=df["Close"].rolling(n).mean(),
                name=f"MA{n}", line=dict(color=ma_colors.get(n, "#94A3B8"), width=1.3),
            ), row=1, col=1)

    if "Volume" in df.columns:
        colors = ["#10B981" if c >= o else "#EF4444"
                  for c, o in zip(df["Close"], df.get("Open", df["Close"]))]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="נפח",
                             marker_color=colors, opacity=0.55), row=2, col=1)

    r = 3
    if show_rsi and tech:
        fig.add_trace(go.Scatter(x=df.index, y=tech["_rsi_series"], name="RSI(14)",
                                 line=dict(color="#F472B6", width=1.4)), row=r, col=1)
        for level in (30, 70):
            fig.add_hline(y=level, line=dict(color="rgba(148,163,184,.5)", dash="dot"),
                          row=r, col=1)
        fig.update_yaxes(range=[0, 100], row=r, col=1)
        r += 1
    if show_macd and tech:
        hist_vals = tech["_macd_line"] - tech["_signal_line"]
        fig.add_trace(go.Bar(x=df.index, y=hist_vals, name="MACD Hist",
                             marker_color=np.where(hist_vals >= 0, "#10B981", "#EF4444"),
                             opacity=0.6), row=r, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=tech["_macd_line"], name="MACD",
                                 line=dict(color="#38BDF8", width=1.4)), row=r, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=tech["_signal_line"], name="Signal",
                                 line=dict(color="#F59E0B", width=1.2)), row=r, col=1)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(17,24,39,0.95)", plot_bgcolor="rgba(11,15,25,0.95)",
        margin=dict(l=55, r=15, t=35, b=10), height=560,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1,
                    font=dict(size=11, color="#E5E7EB")),
        font=dict(family="Rubik, sans-serif", size=11, color="#E5E7EB"),
        title=dict(text=f"{ticker} — גרף מחיר", x=0.98, xanchor="right"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.06)", automargin=True)
    st.plotly_chart(fig, use_container_width=True,
                    config={"displayModeBar": True, "displaylogo": False})

# ---------------------------------------------------------------------------
# 8. שכבת ידידותיות: הסברים בשפה פשוטה, סיכום מניה, כרטיסים
# ---------------------------------------------------------------------------
METRIC_HELP = {
    "pe": "מכפיל רווח (P/E): כמה משלמים על כל דולר רווח שנתי. נמוך = זול יחסית. "
          "מתחת ל-15 נחשב זול, 15–25 סביר, מעל 35 יקר (תלוי בענף).",
    "forward_pe": "מכפיל רווח עתידי: כמו P/E אבל לפי תחזית הרווח לשנה הקרובה. "
                  "נמוך מה-P/E הרגיל = צפויה צמיחה ברווחים.",
    "peg": "PEG: מכפיל רווח חלקי קצב הצמיחה. סביב 1 = מחיר הוגן לצמיחה, "
           "מתחת ל-1 זול יחסית, מעל 2 יקר.",
    "roe": "תשואה על ההון (ROE): כמה רווח החברה מייצרת מהכסף של בעלי המניות. "
           "מעל 15% טוב, מעל 25% מצוין.",
    "margin": "שולי רווח נקי: כמה נשאר מכל דולר מכירות אחרי כל ההוצאות. "
              "מעל 10% טוב, מעל 20% מצוין (משתנה לפי ענף).",
    "growth": "צמיחת הכנסות שנתית: בכמה המכירות גדלו מול השנה שעברה. חיובי = החברה גדלה.",
    "upside": "אפסייד: המרחק באחוזים בין המחיר היום למחיר היעד הממוצע של האנליסטים. "
              "חיובי = האנליסטים רואים מקום לעלייה. זו תחזית, לא הבטחה.",
    "rsi": "RSI: מד מומנטום 0–100. מתחת ל-30 = המניה נמכרה יותר מדי (אולי הזדמנות), "
           "מעל 70 = נקנתה יותר מדי (זהירות), באמצע = מאוזן.",
    "macd": "MACD: משווה ממוצעי מחיר קצרים וארוכים. כשהוא מעל קו האות — המומנטום "
            "מתחזק; מתחתיו — נחלש.",
    "beta": "בטא: כמה המניה תנודתית מול השוק. 1 = כמו השוק, מעל 1 = תנודתית יותר, "
            "מתחת ל-1 = רגועה יותר.",
    "dividend": "תשואת דיבידנד: התשלום השנתי לבעלי מניות כאחוז מהמחיר. "
                "2–4% נחשב נאה; גבוה מאוד עלול לרמז על סיכון.",
    "market_cap": "שווי שוק: המחיר של כל החברה (מחיר מניה × מספר מניות). "
                  "מעל 200 מיליארד דולר = חברת ענק.",
    "score": "ציון משוקלל 0–100 מתמחור, איכות פיננסית ומומנטום טכני. "
             "הפירוק המלא מוצג ליד הציון — אפשר לראות בדיוק ממה הוא מורכב.",
}


def help_expander(keys):
    with st.expander("❓ מה המספרים האלה אומרים? (הסבר פשוט)"):
        for k in keys:
            if k in METRIC_HELP:
                st.markdown(f"- {METRIC_HELP[k]}")


def plain_summary(row):
    """סיכום בשפה פשוטה, 2–3 משפטים, מהמספרים האמיתיים בלבד."""
    parts = []
    pe, upside = row.get("pe"), row.get("upside")
    if pe is not None:
        level = "זולה יחסית" if pe < 15 else ("במחיר סביר" if pe <= 28 else "יקרה יחסית")
        parts.append(f"מבחינת מחיר, המניה {level} (מכפיל רווח {pe:.1f}).")
    if upside is not None:
        direction = "מעל" if upside > 0 else "מתחת ל"
        parts.append(
            f"האנליסטים מעריכים שהיא שווה {abs(upside) * 100:.0f}% {direction} המחיר הנוכחי.")
    tech = row.get("tech") or {}
    if tech.get("label"):
        trend = tech["label"].split("—")[-1].strip()
        parts.append(f"מבחינה טכנית המגמה כרגע: {trend} (ציון {tech['score']:+d}).")
    margin, growth = row.get("profit_margin"), row.get("revenue_growth")
    if margin is not None and growth is not None:
        quality = ("חברה רווחית וצומחת" if margin > 0 and growth > 0
                   else "כדאי לבדוק את הרווחיות והצמיחה מקרוב")
        parts.append(f"בשורה התחתונה: {quality}.")
    return " ".join(parts) if parts else "אין מספיק נתונים לסיכום אמין כרגע."


def sparkline_svg(hist, width=120, height=32):
    """מיני-גרף SVG מהיסטוריית מחיר אמיתית (30 ימי מסחר אחרונים)."""
    if hist is None or hist.empty or len(hist) < 5:
        return ""
    closes = hist["Close"].tail(30).astype(float).tolist()
    lo, hi = min(closes), max(closes)
    rng = (hi - lo) or 1.0
    pts = " ".join(
        f"{i * width / (len(closes) - 1):.1f},{height - 3 - (c - lo) / rng * (height - 6):.1f}"
        for i, c in enumerate(closes))
    up = closes[-1] >= closes[0]
    color = "#34D399" if up else "#F87171"
    arrow = "▲" if up else "▼"
    return (f'<svg width="{width}" height="{height}" role="img" '
            f'aria-label="מגמת מחיר 30 יום {arrow}">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/></svg>')


def change_html(change):
    """שינוי עם חץ וסימן — לא רק צבע (נגיש לעיוורי צבעים)."""
    if change is None:
        return f'<span class="muted">{MISSING}</span>'
    arrow = "▲" if change > 0 else ("▼" if change < 0 else "■")
    return fmt_pct(change).replace(">", f">{arrow} ", 1)


def stock_card(row, key_prefix, show_summary=False):
    """כרטיס מניה ידידותי עם פעולות בלחיצה אחת."""
    wl = get_watchlist()
    in_wl = row["ticker"] in wl
    st.markdown(
        f"""<div class="stock-card">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <div><b style="font-size:1.05rem">{row['ticker']}</b>
               <span class="muted"> · {row['name']}</span><br>
               <span class="muted" style="font-size:.8rem">{row.get('sector') or ''}</span></div>
          <div style="text-align:left">{sparkline_svg(row.get('hist'))}<br>
               <b>{fmt_money(row['price'])}</b> {change_html(row.get('day_change'))}</div>
        </div>
        <div style="margin-top:8px;font-size:.9rem;line-height:1.9">
          מכפיל רווח: <b>{fmt_num(row.get('pe'))}</b> ·
          עתידי: <b>{fmt_num(row.get('forward_pe'))}</b> ·
          שווי שוק: <b>{fmt_big(row.get('market_cap'))}</b><br>
          יעד אנליסטים: <b>{fmt_money(row.get('target'))}</b>
          (אפסייד {fmt_pct(row.get('upside'))}) ·
          ציון: <b>{row['score'] if row.get('score') is not None else MISSING}/100</b>
          · {row.get('label') or ''}
        </div></div>""",
        unsafe_allow_html=True,
    )
    if show_summary:
        st.info(f"💬 **בשפה פשוטה:** {plain_summary(row)}")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔬 ניתוח מלא", key=f"{key_prefix}_deep_{row['ticker']}",
                     use_container_width=True):
            st.session_state.selected_deep_ticker = row["ticker"]
            st.session_state.goto_deep = True
            st.rerun()
    with c2:
        label = "⭐ הסר ממעקב" if in_wl else "⭐ הוסף למעקב"
        if st.button(label, key=f"{key_prefix}_wl_{row['ticker']}",
                     use_container_width=True):
            wl = [t for t in wl if t != row["ticker"]] if in_wl else wl + [row["ticker"]]
            save_watchlist(wl)
            st.rerun()


def rows_to_table(rows, columns):
    """טבלה נקייה לתצוגה + הורדה. columns: [(מפתח, כותרת, פונקציית עיצוב-טקסט)]."""
    data = []
    for r in rows:
        data.append({title: fn(r) for _, title, fn in columns})
    return pd.DataFrame(data)


def txt_money(v):
    return f"${v:,.2f}" if _is_num(v) else MISSING


def txt_pct(v):
    return f"{v * 100:+.1f}%" if _is_num(v) else MISSING


def txt_num(v, d=1):
    return f"{v:,.{d}f}" if _is_num(v) else MISSING


def txt_big(v):
    if not _is_num(v) or v <= 0:
        return MISSING
    if v >= 1e12:
        return f"${v / 1e12:.2f}T"
    if v >= 1e9:
        return f"${v / 1e9:.1f}B"
    return f"${v / 1e6:.1f}M"

# ---------------------------------------------------------------------------
# 9. Gemini AI — דוח מבוסס נתונים אמיתיים בלבד
# ---------------------------------------------------------------------------

def get_gemini_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY")
    except Exception:
        key = None
    return key or os.environ.get("GEMINI_API_KEY")


def ai_report(ticker, row, angle):
    key = get_gemini_key()
    if not key or genai is None:
        return ("⚠️ דוח AI לא זמין: לא הוגדר מפתח Gemini. "
                "הוסיפו GEMINI_API_KEY ב-Secrets של Streamlit Cloud כדי להפעיל.")
    facts = {
        "ticker": ticker, "name": row["name"], "price": row["price"],
        "pe": row["pe"], "forward_pe": row["forward_pe"],
        "market_cap": row["market_cap"], "target_mean": row["target"],
        "upside_pct": None if row["upside"] is None else round(row["upside"] * 100, 1),
        "revenue_growth_pct": None if row["revenue_growth"] is None else round(row["revenue_growth"] * 100, 1),
        "profit_margin_pct": None if row["profit_margin"] is None else round(row["profit_margin"] * 100, 1),
        "roe_pct": None if row["roe"] is None else round(row["roe"] * 100, 1),
        "rsi": None if not row["tech"] else round(row["tech"]["rsi"], 1),
        "technical_label": None if not row["tech"] else row["tech"]["label"],
        "composite_score": row["score"], "composite_label": row["label"],
    }
    prompt = f"""אתה אנליסט מניות. כתוב בעברית פשוטה וברורה ניתוח למניית {ticker} בזווית: {angle}.
השתמש אך ורק במספרים הבאים (מ-Yahoo Finance). אסור להמציא מספרים, תאריכים או אירועים.
אם נתון חסר (null) — ציין שהוא חסר ואל תנחש.
מבנה: 1. 💎 תמחור 2. 📈 מגמה טכנית 3. ⚠️ סיכונים 4. ✅ שורה תחתונה.
סיים במשפט: אין זו המלצת השקעה.
נתונים: {json.dumps(facts, ensure_ascii=False)}"""
    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        return model.generate_content(prompt).text
    except Exception as e:
        return f"⚠️ שגיאה בהפקת דוח AI: {e}. נסו שוב בעוד רגע."

# ---------------------------------------------------------------------------
# 10. ממשק ראשי
# ---------------------------------------------------------------------------
if "selected_deep_ticker" not in st.session_state:
    st.session_state.selected_deep_ticker = "NVDA"
if "scan_rows" not in st.session_state:
    st.session_state.scan_rows = None

now_il = datetime.now(IL_TZ).strftime("%d/%m/%Y %H:%M")
st.markdown(
    f"""<div class="hero-header">
        <p class="hero-title">📈 קיימא השקעות וניתוחים</p>
        <p class="hero-subtitle">נתונים מ-Yahoo Finance (ייתכן עיכוב של עד 15 דקות) ·
        עודכן: {now_il} שעון ישראל · גרסה 8 — נתונים אמיתיים בלבד, בלי מספרים מומצאים</p>
    </div>""",
    unsafe_allow_html=True,
)

with st.expander("🧭 איך להשתמש בדשבורד? (30 שניות)"):
    st.markdown(
        """
        1. **🔥 המלצות חמות** — מניות רווחיות וצומחות שהמכפיל שלהן ירד בחדות מול העבר.
        2. **🔎 סקרינר** — סינון חופשי לפי ענף, מכפיל, אפסייד ושווי שוק.
        3. **👑 10 הגדולות** — החברות הגדולות בוול סטריט, ממוינות לפי שווי שוק אמיתי.
        4. **⭐ במעקב שלי** — הרשימה האישית שלך (נשמרת בקישור — שמור אותו במועדפים).
        5. **🔬 ניתוח מניה** — גרף מקצועי, מדדים, חדשות, דוחות וסיכום בשפה פשוטה.
        6. **⚖️ השוואה** — שלוש מניות זו מול זו, ויומן התראות.

        בכל מקום תמצא הסבר פשוט למספרים, ונתון חסר יסומן "—" במקום להיות מומצא.
        """
    )

# רצועת שוק
strip = get_market_strip()
if strip:
    cards = "".join(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{ltr(f"{value:,.2f}")}</div>'
        f'<div class="kpi-sub">{change_html(change)}</div></div>'
        for label, value, change in strip
    )
    st.markdown(f'<div class="kpi-grid">{cards}</div>', unsafe_allow_html=True)
else:
    st.caption("מדדי השוק לא נטענו כרגע — נסו לרענן בעוד רגע.")

# חיפוש מהיר עם הצעות
all_tickers = sorted(set(SCAN_UNIVERSE + get_watchlist()))
search_col, btn_col = st.columns([4, 1])
with search_col:
    search_pick = st.selectbox(
        "🔍 חיפוש מניה מהיר (הקלידו סימול, למשל NVDA או AAPL)",
        options=[""] + all_tickers,
        format_func=lambda t: "בחרו מניה…" if t == "" else t,
        key="quick_search",
    )
with btn_col:
    st.write("")
    if st.button("פתח ניתוח", use_container_width=True, disabled=not search_pick):
        st.session_state.selected_deep_ticker = search_pick
        st.session_state.goto_deep = True

if st.session_state.pop("goto_deep", False):
    st.info(f"👇 הניתוח המלא של **{st.session_state.selected_deep_ticker}** "
            "נמצא בלשונית «🔬 ניתוח מניה» למטה.")

tab_hot, tab_screen, tab_mega, tab_watch, tab_deep, tab_compare = st.tabs([
    "🔥 המלצות חמות", "🔎 סקרינר", "👑 10 הגדולות",
    "⭐ במעקב שלי", "🔬 ניתוח מניה", "⚖️ השוואה והיסטוריה",
])


def ensure_scan(button_label="▶️ הרץ סריקה (כ-100 מניות, נתונים אמיתיים)"):
    """סריקה כבדה רק בלחיצה; התוצאה נשמרת בסשן ובמטמון."""
    if st.session_state.scan_rows is None:
        if st.button(button_label, key="run_scan", use_container_width=True):
            bar = st.progress(0, text="סורק מניות מ-Yahoo Finance…")

            def cb(done, total):
                bar.progress(done / total, text=f"סורק… {done}/{total} מניות")

            with st.spinner("טוען נתונים אמיתיים, זה לוקח כחצי דקה בפעם הראשונה…"):
                st.session_state.scan_rows = scan_universe(SCAN_UNIVERSE, cb)
            bar.empty()
            st.rerun()
        else:
            st.info("לחצו על הכפתור כדי לסרוק כ-100 מניות גדולות. "
                    "הסריקה הראשונה לוקחת כחצי דקה; אחר כך הכול במטמון ומהיר.")
            return None
    return st.session_state.scan_rows


# --- לשונית: המלצות חמות ---------------------------------------------------
with tab_hot:
    st.markdown("**מניות רווחיות, עם תזרים חיובי וצמיחה, שהמכפיל שלהן נמוך "
                "ב-20% לפחות מהממוצע ההיסטורי שלהן.**")
    st.caption("מכפיל היסטורי = קירוב שקוף: ממוצע מחיר סגירה ב-6 החודשים האחרונים "
               "חלקי הרווח למניה המדווח (EPS). כל הקלטים מוצגים בכרטיס כדי שתוכלו לאמת.")
    rows = ensure_scan()
    if rows is not None:
        hot = sorted([r for r in rows if is_hot(r)],
                     key=lambda r: r["pe_discount"])
        st.caption(f"נסרקו {len(rows)} מניות · נמצאו {len(hot)} מניות חמות · {DISCLAIMER}")
        if not hot:
            st.info("היום אין מניות שעומדות בכל הקריטריונים. זה תקין — "
                    "הסינון מחמיר בכוונה. אפשר להרחיב בסקרינר בלשונית הבאה.")
        else:
            record_hot_history(hot)
            for r in hot:
                stock_card(r, "hot", show_summary=True)
                st.caption(
                    f"למה היא כאן? מכפיל נוכחי {txt_num(r['pe'])} מול היסטורי "
                    f"{txt_num(r['pe_hist'])} (הנחה {txt_pct(r['pe_discount'])}), "
                    f"שולי רווח {txt_pct(r['profit_margin'])}, "
                    f"צמיחת הכנסות {txt_pct(r['revenue_growth'])}, תזרים חופשי חיובי.")
        help_expander(["pe", "upside", "score"])

# --- לשונית: סקרינר ---------------------------------------------------------
with tab_screen:
    st.markdown("**סינון חופשי של כ-100 המניות הגדולות — לפי מה שחשוב לכם.**")
    rows = ensure_scan()
    if rows is not None:
        sectors = sorted({r["sector"] for r in rows if r["sector"]})
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            sel_sectors = st.multiselect("ענף", sectors, key="f_sector")
        with f2:
            max_pe = st.slider("מכפיל רווח מקסימלי", 5, 80, 80, key="f_pe")
        with f3:
            min_upside = st.slider("אפסייד מינימלי (%)", -50, 60, -50, key="f_up")
        with f4:
            min_mcap = st.selectbox("שווי שוק מינימלי",
                                    [0, 50, 100, 200, 500, 1000],
                                    format_func=lambda v: "הכול" if v == 0 else f"${v}B+",
                                    key="f_mcap")
        query = st.text_input("חיפוש לפי סימול או שם חברה", key="f_query")

        filtered = []
        for r in rows:
            if sel_sectors and r["sector"] not in sel_sectors:
                continue
            if r["pe"] is None or r["pe"] > max_pe:
                continue
            if r["upside"] is None or r["upside"] * 100 < min_upside:
                continue
            if min_mcap and (r["market_cap"] is None or r["market_cap"] < min_mcap * 1e9):
                continue
            if query and query.upper() not in r["ticker"] \
                    and query.lower() not in r["name"].lower():
                continue
            filtered.append(r)
        filtered.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))

        st.caption(f"נמצאו {len(filtered)} מניות מתוך {len(rows)} שנסרקו.")
        if not filtered:
            st.info("אף מניה לא עומדת בסינון. נסו להרחיב את המכפיל או להוריד את האפסייד המינימלי.")
        else:
            table = rows_to_table(filtered, [
                ("ticker", "סימול", lambda r: r["ticker"]),
                ("name", "חברה", lambda r: r["name"]),
                ("price", "מחיר", lambda r: txt_money(r["price"])),
                ("day", "שינוי יומי", lambda r: txt_pct(r["day_change"])),
                ("pe", "P/E", lambda r: txt_num(r["pe"])),
                ("fpe", "Forward P/E", lambda r: txt_num(r["forward_pe"])),
                ("mcap", "שווי שוק", lambda r: txt_big(r["market_cap"])),
                ("target", "יעד אנליסטים", lambda r: txt_money(r["target"])),
                ("upside", "אפסייד", lambda r: txt_pct(r["upside"])),
                ("score", "ציון", lambda r: txt_num(r["score"], 0)),
                ("label", "תווית", lambda r: r["label"]),
            ])
            st.dataframe(table, use_container_width=True, hide_index=True)
            st.download_button("⬇️ הורד CSV", table.to_csv(index=False).encode("utf-8-sig"),
                               "screener.csv", "text/csv")
            st.markdown("#### הכרטיסים המובילים")
            for r in filtered[:5]:
                stock_card(r, "screen")
        help_expander(["pe", "forward_pe", "upside", "market_cap", "score"])

# --- לשונית: 10 הגדולות -----------------------------------------------------
with tab_mega:
    st.markdown("**עשר החברות הגדולות בוול סטריט, ממוינות לפי שווי שוק אמיתי מהגדול לקטן.**")
    if st.button("▶️ טען את 10 הגדולות", key="load_mega", use_container_width=True) \
            or "mega_rows" in st.session_state:
        if "mega_rows" not in st.session_state:
            with st.spinner("טוען נתונים אמיתיים…"):
                st.session_state.mega_rows = scan_universe(MEGA_CAP_TICKERS)
        mega = sorted(st.session_state.mega_rows,
                      key=lambda r: -(r["market_cap"] or 0))
        for i, r in enumerate(mega, start=1):
            st.markdown(f"**#{i}**")
            stock_card(r, "mega")
    else:
        st.info("לחצו כדי לטעון. הנתונים נשמרים במטמון לשעה.")
    help_expander(["market_cap", "pe", "upside"])

# --- לשונית: במעקב שלי -------------------------------------------------------
with tab_watch:
    st.markdown("**הרשימה האישית שלך.** היא נשמרת בקישור הדף — שמור אותו במועדפים "
                "כדי שהרשימה תישמר גם במכשיר אחר.")
    wl = get_watchlist()
    add_col, btn_col = st.columns([4, 1])
    with add_col:
        new_ticker = st.text_input("הוסף סימול מניה (למשל AMD, TSLA, או מניה ישראלית כמו TEVA)",
                                   key="wl_add").strip().upper()
    with btn_col:
        st.write("")
        if st.button("➕ הוסף", use_container_width=True, disabled=not new_ticker):
            if new_ticker not in wl:
                save_watchlist(wl + [new_ticker])
            st.rerun()
    if not wl:
        st.info("הרשימה ריקה. הוסיפו סימול למעלה, או לחצו ⭐ על כל כרטיס מניה בדשבורד.")
    else:
        with st.spinner("טוען את רשימת המעקב…"):
            watch_rows = scan_universe(wl)
        found = {r["ticker"] for r in watch_rows}
        for t in wl:
            if t not in found:
                st.warning(f"לא נמצאו נתונים עבור {t} — בדקו שהסימול נכון.")
        for r in watch_rows:
            stock_card(r, "watch", show_summary=True)
            earnings = get_next_earnings(r["ticker"])
            if earnings:
                st.caption(f"📅 דוח קרוב של {r['ticker']}: {earnings}")
    help_expander(["pe", "upside", "score"])

# --- לשונית: ניתוח מניה מלא ---------------------------------------------------
with tab_deep:
    st.markdown("**ניתוח עומק למניה אחת: גרף, מדדים, אנליסטים, חדשות וסיכום פשוט.**")
    deep_options = sorted(set(SCAN_UNIVERSE + get_watchlist()
                              + [st.session_state.selected_deep_ticker]))
    d1, d2 = st.columns([3, 2])
    with d1:
        ticker = st.selectbox(
            "בחרו מניה", deep_options,
            index=deep_options.index(st.session_state.selected_deep_ticker)
            if st.session_state.selected_deep_ticker in deep_options else 0,
            key="deep_ticker")
    with d2:
        free_ticker = st.text_input("או הקלידו כל סימול אחר", key="deep_free").strip().upper()
    if free_ticker:
        ticker = free_ticker
    st.session_state.selected_deep_ticker = ticker

    with st.spinner(f"טוען נתונים אמיתיים עבור {ticker}…"):
        row = build_stock_row(ticker)
    if not row or not row["price"]:
        st.error(f"לא נמצאו נתונים עבור {ticker}. בדקו את הסימול ונסו שוב.")
    else:
        info, tech = row["info"], row["tech"]
        st.markdown(f"### {row['ticker']} · {row['name']}")
        st.caption(f"{row.get('sector') or ''} · {row.get('industry') or ''} · "
                   f"[צפה ב-Yahoo Finance](https://finance.yahoo.com/quote/{ticker})")
        st.info(f"💬 **בשפה פשוטה:** {plain_summary(row)}")

        kpis = [
            ("מחיר", fmt_money(row["price"]), change_html(row["day_change"])),
            ("שווי שוק", fmt_big(row["market_cap"]), ""),
            ("ציון משוקלל", f"{row['score']}/100" if row["score"] is not None else MISSING,
             row["label"]),
            ("יעד אנליסטים", fmt_money(row["target"]),
             f"אפסייד {fmt_pct(row['upside'])}"),
        ]
        st.markdown(
            '<div class="kpi-grid">' + "".join(
                f'<div class="kpi-card"><div class="kpi-label">{a}</div>'
                f'<div class="kpi-value">{b}</div><div class="kpi-sub">{c}</div></div>'
                for a, b, c in kpis) + "</div>",
            unsafe_allow_html=True)

        if row["breakdown"]:
            with st.expander("🧮 איך חושב הציון? (שקיפות מלאה)"):
                for name, s, note in row["breakdown"]:
                    st.markdown(f"- **{name}: {s}/100** — {note}")
                st.caption("סולם: 75+ STRONG BUY · 60+ BUY · 45+ HOLD · 30+ SELL · מתחת STRONG SELL. "
                           + DISCLAIMER)

        # בקרות גרף
        g1, g2, g3 = st.columns(3)
        with g1:
            period_label = st.radio("טווח", ["חודש", "3 חודשים", "חצי שנה", "שנה", "5 שנים"],
                                    index=3, horizontal=True, key="deep_period")
        with g2:
            chart_type = st.radio("סוג גרף", ["נרות", "קו"], horizontal=True, key="deep_type")
        with g3:
            show_ma = st.multiselect("ממוצעים נעים", [20, 50, 200], default=[20, 50, 200],
                                     key="deep_ma")
        period_map = {"חודש": "1mo", "3 חודשים": "3mo", "חצי שנה": "6mo",
                      "שנה": "1y", "5 שנים": "5y"}
        chart_hist = get_history(ticker, period_map[period_label])
        # לאינדיקטורים צריך היסטוריה ארוכה גם כשהגרף קצר
        render_chart(chart_hist, ticker, chart_type, tuple(show_ma))

        # ניתוח טכני שקוף
        st.markdown("#### 📐 ניתוח טכני")
        if tech:
            st.markdown(f"**אות טכני: {tech['label']}** (ציון {tech['score']:+d} מתוך 100)")
            for label, vote, detail in tech["votes"]:
                icon = "🟢" if vote > 0 else ("🔴" if vote < 0 else "🟡")
                st.markdown(f"- {icon} **{label}** — {detail}")
            st.caption(f"תמיכה (30 יום): {fmt_money(tech['support'])} · "
                       f"התנגדות: {fmt_money(tech['resistance'])} · "
                       f"RSI: {fmt_num(tech['rsi'], 0)} · MACD: {fmt_num(tech['macd'], 2)}")
        else:
            st.info("אין מספיק היסטוריית מחיר לניתוח טכני אמין.")
        help_expander(["rsi", "macd"])

        # מדדי מפתח
        st.markdown("#### 🔢 מדדי מפתח")
        low52 = safe_float(info.get("fiftyTwoWeekLow"))
        high52 = safe_float(info.get("fiftyTwoWeekHigh"))
        stats = [
            ("מכפיל רווח P/E", fmt_num(row["pe"])),
            ("Forward P/E", fmt_num(row["forward_pe"])),
            ("PEG", fmt_num(safe_float(info.get("pegRatio")), 2)),
            ("מחיר/מכירות P/S", fmt_num(safe_float(info.get("priceToSalesTrailing12Months")), 2)),
            ("מחיר/הון P/B", fmt_num(safe_float(info.get("priceToBook")), 2)),
            ("EPS (רווח למניה)", fmt_money(row["eps"])),
            ("צמיחת הכנסות", fmt_pct(row["revenue_growth"])),
            ("שולי רווח", fmt_pct(row["profit_margin"])),
            ("ROE", fmt_pct(row["roe"])),
            ("תשואת דיבידנד", fmt_pct(row["dividend_yield"], 2)),
            ("בטא", fmt_num(row["beta"], 2)),
            ("טווח 52 שבועות", f"{fmt_money(low52)} – {fmt_money(high52)}"),
            ("יעד אנליסטים (טווח)",
             f"{fmt_money(row['target_low'])} – {fmt_money(row['target_high'])}"),
            ("מספר אנליסטים", fmt_num(row["num_analysts"], 0)),
            ("דוח קרוב", get_next_earnings(ticker) or MISSING),
            ("חוב/הון", fmt_num(safe_float(info.get("debtToEquity")), 1)),
        ]
        st.markdown(
            '<div class="kpi-grid">' + "".join(
                f'<div class="kpi-card"><div class="kpi-label">{a}</div>'
                f'<div class="kpi-value" style="font-size:.95rem">{b}</div></div>'
                for a, b in stats) + "</div>",
            unsafe_allow_html=True)
        st.caption("נתון שמוצג כ-\"—\" לא זמין ב-Yahoo Finance עבור מניה זו — לא הומצא תחליף.")
        help_expander(["pe", "forward_pe", "peg", "roe", "margin", "growth",
                       "dividend", "beta", "upside"])

        # חדשות
        st.markdown("#### 📰 חדשות אחרונות")
        news = get_news(ticker)
        if news:
            for n in news:
                st.markdown(f"- [{n['title']}]({n['url']})"
                            + (f" · {n['publisher']}" if n["publisher"] else ""))
        else:
            st.info("לא נמצאו כותרות חדשות כרגע עבור מניה זו.")

        # דוח AI
        st.markdown("#### 🤖 דוח ניתוח AI")
        angle = st.selectbox("זווית ניתוח",
                             ["סקירה מקיפה", "סיכונים והזדמנויות",
                              "השוואה למתחרים", "תחזית טכנית"],
                             key="ai_angle")
        if st.button("הפק דוח AI", key="ai_btn", use_container_width=True):
            with st.spinner("מנתח את הנתונים האמיתיים…"):
                st.session_state[f"ai_report_{ticker}"] = ai_report(ticker, row, angle)
        report = st.session_state.get(f"ai_report_{ticker}")
        if report:
            st.markdown(report)

# --- לשונית: השוואה והיסטוריה -------------------------------------------------
with tab_compare:
    st.markdown("**השוואה בין שלוש מניות, ויומן ההתראות של מניות חמות.**")
    pool = sorted(set(SCAN_UNIVERSE + get_watchlist()))
    defaults = ["AAPL", "MSFT", "NVDA"]
    chosen = []
    cols = st.columns(3)
    for i, col in enumerate(cols):
        with col:
            chosen.append(st.selectbox(
                f"מניה {['א׳', 'ב׳', 'ג׳'][i]}", pool,
                index=pool.index(defaults[i]) if defaults[i] in pool else 0,
                key=f"cmp_{i}"))
    if st.button("▶️ השווה", key="cmp_btn", use_container_width=True) \
            or "cmp_rows" in st.session_state:
        if st.session_state.get("cmp_tickers") != chosen:
            with st.spinner("טוען נתונים אמיתיים…"):
                st.session_state.cmp_rows = scan_universe(chosen)
                st.session_state.cmp_tickers = chosen
        cmp_rows = st.session_state.cmp_rows
        if cmp_rows:
            table = rows_to_table(cmp_rows, [
                ("ticker", "סימול", lambda r: r["ticker"]),
                ("price", "מחיר", lambda r: txt_money(r["price"])),
                ("pe", "P/E", lambda r: txt_num(r["pe"])),
                ("fpe", "Forward P/E", lambda r: txt_num(r["forward_pe"])),
                ("growth", "צמיחת הכנסות", lambda r: txt_pct(r["revenue_growth"])),
                ("roe", "ROE", lambda r: txt_pct(r["roe"])),
                ("margin", "שולי רווח", lambda r: txt_pct(r["profit_margin"])),
                ("upside", "אפסייד", lambda r: txt_pct(r["upside"])),
                ("rsi", "RSI", lambda r: txt_num((r["tech"] or {}).get("rsi"), 0)),
                ("score", "ציון", lambda r: txt_num(r["score"], 0)),
                ("label", "תווית", lambda r: r["label"]),
            ])
            st.dataframe(table, use_container_width=True, hide_index=True)
            for r in cmp_rows:
                st.info(f"💬 **{r['ticker']} בשפה פשוטה:** {plain_summary(r)}")
    help_expander(["pe", "roe", "growth", "upside", "rsi"])

    st.markdown("#### 📜 יומן התראות 'מניה חמה'")
    log = load_json(HOT_HISTORY_FILE, [])
    if isinstance(log, list) and log:
        hist_rows = []
        for item in log[:30]:
            if not isinstance(item, dict):
                continue
            current = None
            h = get_history(item.get("ticker", ""), "5d")
            if not h.empty:
                current = float(h["Close"].iloc[-1])
            alert = safe_float(item.get("alert_price"))
            ret = (current / alert - 1) if current and alert else None
            hist_rows.append({
                "תאריך": item.get("date"), "סימול": item.get("ticker"),
                "מחיר בהתראה": txt_money(alert), "מחיר נוכחי": txt_money(current),
                "תשואה מאז": txt_pct(ret),
                "הנחת P/E": txt_pct(item.get("pe_discount")),
            })
        st.dataframe(pd.DataFrame(hist_rows), use_container_width=True, hide_index=True)
        st.caption("היומן נשמר בקובץ מקומי; ב-Streamlit Cloud הוא עלול להתאפס "
                   "כשהאפליקציה מופעלת מחדש.")
    else:
        st.info("עדיין אין התראות ביומן. הריצו את סריקת ההמלצות החמות כדי להתחיל לתעד.")

st.markdown(f'<div class="disclaimer">{DISCLAIMER}<br>'
            "מקור הנתונים: Yahoo Finance דרך yfinance. מחירים עלולים להיות מעוכבים עד 15 דקות. "
            "ציון משוקלל: תמחור 40% · איכות פיננסית 35% · מומנטום טכני 25% "
            "(רכיב חסר מושמט והמשקלות מנורמלות).</div>",
            unsafe_allow_html=True)
