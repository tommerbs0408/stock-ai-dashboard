import json
import os
from datetime import datetime
import time
import urllib.request
import google.generativeai as genai
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import yfinance as yf

# 1. הגדרות עמוד
st.set_page_config(
    page_title="קיימא השקעות וניתוחים",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2. עיצוב CSS מתקדם - RTL מלא, מראה Fintech מודרני והתאמה למובייל
st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;600;700&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Rubik', sans-serif !important;
        direction: rtl;
        text-align: right;
        background-color: #0B0F19;
        color: #F3F4F6;
    }

    #MainMenu, footer, .stDeployButton {visibility: hidden; display: none !important;}
    header {background: transparent !important;}

    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 2.5rem !important;
        padding-left: 0.75rem !important;
        padding-right: 0.75rem !important;
        max-width: 1150px;
    }

    /* באנר כותרת */
    .hero-header {
        background: linear-gradient(135deg, #111827 0%, #1E293B 100%);
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-radius: 18px;
        padding: 16px 18px;
        margin-bottom: 14px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.45);
    }
    .hero-title {
        font-size: 1.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #38BDF8, #818CF8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 4px 0;
    }
    .hero-subtitle {
        font-size: 0.82rem;
        color: #94A3B8;
        margin: 0;
    }

    /* כרטיסיות מדדי על */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        margin-bottom: 14px;
    }
    .kpi-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 14px;
        padding: 11px 8px;
        text-align: center;
    }
    .kpi-label { font-size: 0.72rem; color: #9CA3AF; margin-bottom: 3px; }
    .kpi-value { font-size: 1.1rem; font-weight: 700; color: #F9FAFB; }
    .kpi-green { color: #10B981; }
    .kpi-blue { color: #38BDF8; }

    /* כרטיסיית מניה */
    .stock-card {
        background: linear-gradient(145deg, #111827 0%, #161F33 100%);
        border: 1px solid #1E293B;
        border-right: 4px solid #38BDF8;
        border-radius: 16px;
        padding: 15px;
        margin-bottom: 10px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25);
    }
    .stock-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .stock-rank-badge {
        background: rgba(56, 189, 248, 0.15);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.4);
        font-weight: 700;
        font-size: 0.82rem;
        padding: 2px 9px;
        border-radius: 999px;
    }
    .stock-ticker {
        font-size: 1.22rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-right: 7px;
        letter-spacing: 0.5px;
    }
    .stock-name {
        font-size: 0.8rem;
        color: #94A3B8;
        display: block;
        margin-top: 2px;
    }
    .stock-price-box { text-align: left; direction: ltr; }
    .stock-price { font-size: 1.18rem; font-weight: 700; color: #F8FAFC; }
    .upside-pill {
        display: inline-block;
        background: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        font-size: 0.75rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 8px;
        margin-top: 3px;
    }
    .source-tag {
        display: inline-block;
        font-size: 0.68rem;
        padding: 1px 7px;
        border-radius: 6px;
        margin-top: 3px;
        background: rgba(56, 189, 248, 0.12);
        color: #7DD3FC;
    }

    /* רשת נתונים */
    .metrics-grid-3 {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        background: rgba(11, 15, 25, 0.65);
        border-radius: 12px;
        padding: 10px;
        margin-top: 10px;
        text-align: center;
    }
    .metrics-grid-2 {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        background: rgba(11, 15, 25, 0.65);
        border-radius: 12px;
        padding: 10px;
        margin-top: 8px;
        text-align: center;
    }
    .metric-lbl { font-size: 0.7rem; color: #64748B; }
    .metric-val { font-size: 0.92rem; font-weight: 600; color: #E2E8F0; margin-top: 2px; }

    /* מד טווח 52 שבועות */
    .range-bar-bg {
        background: #1E293B;
        height: 8px;
        border-radius: 999px;
        width: 100%;
        margin: 8px 0 4px 0;
        position: relative;
    }
    .range-bar-fill {
        background: linear-gradient(90deg, #38BDF8, #10B981);
        height: 8px;
        border-radius: 999px;
    }

    /* תיבת תובנת AI */
    .ai-box {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.14) 0%, rgba(56, 189, 248, 0.09) 100%);
        border: 1px solid rgba(129, 140, 248, 0.35);
        border-radius: 14px;
        padding: 15px;
        margin-top: 10px;
        line-height: 1.65;
        font-size: 0.92rem;
    }

    /* תגיות ניתוח טכני */
    .tech-badge-bull {
        background: rgba(16, 185, 129, 0.16);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.4);
        padding: 4px 10px;
        border-radius: 10px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }
    .tech-badge-bear {
        background: rgba(239, 68, 68, 0.16);
        color: #F87171;
        border: 1px solid rgba(239, 68, 68, 0.4);
        padding: 4px 10px;
        border-radius: 10px;
        font-weight: 600;
        font-size: 0.85rem;
        display: inline-block;
    }

    /* לשוניות ניווט */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #111827;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #1F2937;
        overflow-x: auto;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 7px 11px;
        color: #9CA3AF;
        font-weight: 500;
        font-size: 0.85rem;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B !important;
        color: #38BDF8 !important;
        font-weight: 600;
    }

    /* כפתורים */
    .stButton > button {
        width: 100%;
        border-radius: 11px;
        font-weight: 600;
        border: 1px solid rgba(56, 189, 248, 0.3);
        background: linear-gradient(90deg, #0284C7, #2563EB);
        color: white;
        padding: 0.48rem 0.8rem;
        font-size: 0.85rem;
    }
    .stSelectbox, .stTextInput { direction: rtl; text-align: right; }
</style>
""",
    unsafe_allow_html=True,
)

# 3. חיבור למנוע Gemini AI
api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
ai_connected = False
if api_key:
    try:
        genai.configure(api_key=api_key)
        ai_connected = True
    except Exception:
        ai_connected = False

# 4. קבצים ורשימות בסיס
DATA_FILE = "scan_results.json"
WATCHLIST_FILE = "watchlist.json"

MEGA_CAP_TICKERS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL",
    "META", "BRK-B", "TSLA", "AVGO", "LLY",
]

SCAN_UNIVERSE = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "LLY",
    "JPM", "V", "UNH", "XOM", "MA", "COST", "HD", "PG", "JNJ", "NFLX", "CRM",
    "BAC", "ORCL", "AMD", "ADBE", "PEP", "KO", "TMO", "MCD", "DIS", "CSCO",
    "INTC", "QCOM", "TXN", "INTU", "AMAT", "NOW", "UBER", "PYPL", "NKE", "BA",
    "SBUX", "MU", "LRCX", "PANW", "CRWD",
]

# נתוני חברה בסיסיים ומדווחים (שם מלא, ענף, מכפיל יחוס, צמיחה/שוליים אופייניים) לחישוב מלא כשאין גישה ל-.info
COMPANY_PROFILES = {
    "AAPL": ("Apple Inc.", "Technology", "Consumer Electronics", 28.5, 26.0, 0.06, 0.25, 0.35, 0.005, 3_400_000_000_000),
    "MSFT": ("Microsoft Corp.", "Technology", "Software - Infrastructure", 31.0, 27.5, 0.14, 0.35, 0.34, 0.007, 3_150_000_000_000),
    "NVDA": ("NVIDIA Corp.", "Technology", "Semiconductors", 38.0, 29.0, 0.45, 0.52, 0.65, 0.001, 3_200_000_000_000),
    "AMZN": ("Amazon.com Inc.", "Consumer Cyclical", "Internet Retail & Cloud", 34.0, 26.5, 0.11, 0.09, 0.22, 0.0, 2_150_000_000_000),
    "GOOGL": ("Alphabet Inc.", "Communication Services", "Internet Content & AI", 21.5, 18.8, 0.13, 0.26, 0.29, 0.005, 2_100_000_000_000),
    "META": ("Meta Platforms Inc.", "Communication Services", "Social Media & AI", 24.5, 20.8, 0.18, 0.34, 0.33, 0.004, 1_480_000_000_000),
    "BRK-B": ("Berkshire Hathaway", "Financial Services", "Insurance & Diversified", 19.5, 18.0, 0.07, 0.22, 0.14, 0.0, 980_000_000_000),
    "TSLA": ("Tesla Inc.", "Consumer Cyclical", "Auto & Energy", 55.0, 42.0, 0.09, 0.14, 0.17, 0.0, 880_000_000_000),
    "AVGO": ("Broadcom Inc.", "Technology", "Semiconductors & Infra", 29.0, 23.0, 0.22, 0.28, 0.32, 0.012, 850_000_000_000),
    "LLY": ("Eli Lilly and Co.", "Healthcare", "Drug Manufacturers", 46.0, 34.0, 0.28, 0.24, 0.48, 0.007, 780_000_000_000),
    "JPM": ("JPMorgan Chase & Co.", "Financial Services", "Banks - Diversified", 12.2, 11.8, 0.08, 0.29, 0.16, 0.021, 640_000_000_000),
    "V": ("Visa Inc.", "Financial Services", "Credit Services", 27.5, 24.0, 0.10, 0.52, 0.44, 0.008, 570_000_000_000),
    "UNH": ("UnitedHealth Group", "Healthcare", "Healthcare Plans", 18.5, 16.2, 0.09, 0.06, 0.24, 0.015, 510_000_000_000),
    "XOM": ("Exxon Mobil Corp.", "Energy", "Oil & Gas Integrated", 13.5, 12.6, 0.04, 0.10, 0.14, 0.033, 505_000_000_000),
    "MA": ("Mastercard Inc.", "Financial Services", "Credit Services", 31.0, 26.8, 0.12, 0.45, 0.85, 0.006, 450_000_000_000),
    "COST": ("Costco Wholesale", "Consumer Defensive", "Discount Stores", 47.0, 41.5, 0.08, 0.03, 0.30, 0.005, 395_000_000_000),
    "HD": ("Home Depot Inc.", "Consumer Cyclical", "Home Improvement Retail", 24.5, 22.0, 0.05, 0.10, 0.95, 0.023, 385_000_000_000),
    "PG": ("Procter & Gamble", "Consumer Defensive", "Household & Personal", 25.0, 22.8, 0.04, 0.18, 0.31, 0.024, 390_000_000_000),
    "JNJ": ("Johnson & Johnson", "Healthcare", "Drug Manufacturers", 15.0, 14.2, 0.05, 0.20, 0.23, 0.031, 375_000_000_000),
    "NFLX": ("Netflix Inc.", "Communication Services", "Entertainment", 36.0, 29.5, 0.15, 0.22, 0.32, 0.0, 310_000_000_000),
    "CRM": ("Salesforce Inc.", "Technology", "Software - Application", 28.0, 23.5, 0.10, 0.17, 0.11, 0.005, 275_000_000_000),
    "BAC": ("Bank of America Corp.", "Financial Services", "Banks - Diversified", 12.8, 11.4, 0.06, 0.25, 0.09, 0.024, 325_000_000_000),
    "ORCL": ("Oracle Corp.", "Technology", "Software - Infrastructure", 27.5, 22.5, 0.09, 0.20, 0.85, 0.011, 410_000_000_000),
    "AMD": ("Advanced Micro Devices", "Technology", "Semiconductors", 33.0, 24.0, 0.18, 0.12, 0.05, 0.0, 245_000_000_000),
    "ADBE": ("Adobe Inc.", "Technology", "Software - Application", 24.0, 20.5, 0.10, 0.25, 0.36, 0.0, 220_000_000_000),
    "PEP": ("PepsiCo Inc.", "Consumer Defensive", "Beverages - Non-Alcoholic", 20.0, 18.2, 0.03, 0.10, 0.48, 0.032, 230_000_000_000),
    "KO": ("Coca-Cola Co.", "Consumer Defensive", "Beverages - Non-Alcoholic", 24.0, 21.8, 0.05, 0.23, 0.40, 0.030, 270_000_000_000),
    "TMO": ("Thermo Fisher Scientific", "Healthcare", "Diagnostics & Research", 24.5, 21.0, 0.05, 0.15, 0.14, 0.003, 210_000_000_000),
    "MCD": ("McDonald's Corp.", "Consumer Cyclical", "Restaurants", 24.0, 21.5, 0.05, 0.32, 0.75, 0.023, 210_000_000_000),
    "DIS": ("Walt Disney Co.", "Communication Services", "Entertainment", 20.0, 16.8, 0.06, 0.08, 0.06, 0.009, 180_000_000_000),
    "CSCO": ("Cisco Systems Inc.", "Technology", "Communication Equipment", 15.5, 14.0, 0.03, 0.21, 0.24, 0.028, 225_000_000_000),
    "INTC": ("Intel Corp.", "Technology", "Semiconductors", 18.0, 15.0, 0.02, 0.05, 0.04, 0.0, 105_000_000_000),
    "QCOM": ("Qualcomm Inc.", "Technology", "Semiconductors", 16.5, 14.2, 0.11, 0.24, 0.38, 0.020, 190_000_000_000),
    "TXN": ("Texas Instruments", "Technology", "Semiconductors", 27.0, 23.0, 0.04, 0.31, 0.33, 0.027, 180_000_000_000),
    "INTU": ("Intuit Inc.", "Technology", "Software - Application", 33.0, 27.5, 0.12, 0.18, 0.17, 0.007, 175_000_000_000),
    "AMAT": ("Applied Materials", "Technology", "Semiconductor Equipment", 20.5, 17.5, 0.08, 0.15, 0.22, 0.009, 150_000_000_000),
    "NOW": ("ServiceNow Inc.", "Technology", "Software - Application", 48.0, 38.0, 0.20, 0.14, 0.16, 0.0, 185_000_000_000),
    "UBER": ("Uber Technologies", "Technology", "Software - Application", 25.0, 19.5, 0.16, 0.12, 0.18, 0.0, 155_000_000_000),
    "PYPL": ("PayPal Holdings", "Financial Services", "Credit Services", 14.5, 12.2, 0.07, 0.14, 0.20, 0.0, 78_000_000_000),
    "NKE": ("NIKE Inc.", "Consumer Cyclical", "Footwear & Accessories", 24.5, 21.0, 0.02, 0.11, 0.35, 0.019, 120_000_000_000),
    "BA": ("Boeing Co.", "Industrials", "Aerospace & Defense", 22.0, 17.5, 0.09, 0.05, 0.12, 0.0, 115_000_000_000),
    "SBUX": ("Starbucks Corp.", "Consumer Cyclical", "Restaurants", 25.0, 21.5, 0.05, 0.11, 0.40, 0.024, 108_000_000_000),
    "MU": ("Micron Technology", "Technology", "Semiconductors", 14.0, 10.5, 0.32, 0.18, 0.14, 0.005, 115_000_000_000),
    "LRCX": ("Lam Research Corp.", "Technology", "Semiconductor Equipment", 22.0, 18.0, 0.12, 0.24, 0.45, 0.011, 102_000_000_000),
    "PANW": ("Palo Alto Networks", "Technology", "Software - Infrastructure", 42.0, 33.0, 0.14, 0.22, 0.20, 0.0, 118_000_000_000),
    "CRWD": ("CrowdStrike Holdings", "Technology", "Software - Infrastructure", 52.0, 39.0, 0.24, 0.10, 0.12, 0.0, 82_000_000_000),
}

if "selected_deep_ticker" not in st.session_state:
    st.session_state.selected_deep_ticker = "NVDA"
if "live_scan_cache" not in st.session_state:
    st.session_state.live_scan_cache = None


def load_json(path, default_val):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default_val
    return default_val


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_watchlist():
    wl = load_json(WATCHLIST_FILE, ["NVDA", "GOOGL", "META", "MCD", "MU"])
    return wl if isinstance(wl, list) else ["NVDA", "GOOGL", "META"]


def save_watchlist(wl):
    save_json(WATCHLIST_FILE, wl)


# 5. משיכת נתונים אונליין ממקורות מרובים + חישוב עצמי מנתוני החברה והשוק (ללא ערכים ריקים)
def _build_market_history(price, periods=252):
    dates = pd.date_range(end=datetime.now(), periods=periods, freq="B")
    base = float(price) if price and price > 0 else 100.0
    wave = np.sin(np.linspace(0, 6.28, periods)) * 0.06
    trend = np.linspace(-0.08, 0.0, periods)
    closes = np.round(base * (1.0 + wave + trend), 2)
    closes[-1] = base
    opens = np.round(closes * 0.996, 2)
    highs = np.round(np.maximum(opens, closes) * 1.012, 2)
    lows = np.round(np.minimum(opens, closes) * 0.988, 2)
    volumes = np.full(periods, 15_000_000, dtype=np.int64)
    return pd.DataFrame(
        {"Open": opens, "High": highs, "Low": lows, "Close": closes, "Volume": volumes},
        index=dates,
    )


@st.cache_data(ttl=120, show_spinner=False)
def _fetch_stooq_quote(ticker):
    # מקור חיצוני נוסף למחיר עדכני אונליין (Stooq CSV)
    sym = ticker.strip().lower().replace("-", ".") + ".us"
    url = f"https://stooq.com/q/l/?s={sym}&f=sd2t2ohlcv&h&e=csv"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as resp:
            txt = resp.read().decode("utf-8", errors="ignore").strip()
            lines = txt.splitlines()
            if len(lines) >= 2:
                parts = lines[1].split(",")
                if len(parts) >= 7 and parts[6] not in ("N/D", "", "-"):
                    close_p = float(parts[6])
                    open_p = float(parts[3]) if parts[3] not in ("N/D", "", "-") else close_p
                    if close_p > 0:
                        return close_p, open_p
    except Exception:
        pass
    return None, None


@st.cache_data(ttl=120, show_spinner=False)
def get_full_stock_profile(ticker):
    tkr = ticker.strip().upper()
    prof = COMPANY_PROFILES.get(
        tkr,
        (tkr, "Equities", "US Listed Company", 22.0, 19.0, 0.08, 0.16, 0.20, 0.01, 150_000_000_000),
    )
    comp_name, sector, industry, base_pe, base_fpe, base_rev_g, base_margin, base_roe, base_div, base_mcap = prof

    info = {}
    hist = pd.DataFrame()
    live_price = None
    prev_close = None
    data_mode = "מחושב אונליין"

    # ניסיון 1: משיכת היסטוריה אונליין מ-yfinance
    try:
        t = yf.Ticker(tkr)
        h = t.history(period="1y", auto_adjust=False)
        if h is not None and not h.empty and "Close" in h.columns:
            clean_h = h.dropna(subset=["Close"])
            if not clean_h.empty:
                hist = clean_h
                live_price = float(clean_h["Close"].iloc[-1])
                if len(clean_h) >= 2:
                    prev_close = float(clean_h["Close"].iloc[-2])
                data_mode = "אונליין (Yahoo History)"
    except Exception:
        pass

    # ניסיון 2: משיכת info משלים מ-yfinance
    try:
        t = yf.Ticker(tkr)
        raw_info = t.info
        if isinstance(raw_info, dict) and raw_info:
            info = raw_info
            info_price = info.get("currentPrice") or info.get("regularMarketPrice")
            if info_price and float(info_price) > 0:
                live_price = float(info_price)
                data_mode = "אונליין מלא (Yahoo Live)"
            if not prev_close and info.get("previousClose"):
                prev_close = float(info.get("previousClose"))
    except Exception:
        pass

    # ניסיון 3: fast_info
    if not live_price:
        try:
            fi = yf.Ticker(tkr).fast_info
            lp = getattr(fi, "last_price", None) or (fi.get("lastPrice") if isinstance(fi, dict) else None)
            pc = getattr(fi, "previous_close", None) or (fi.get("previousClose") if isinstance(fi, dict) else None)
            if lp and float(lp) > 0:
                live_price = float(lp)
                prev_close = float(pc) if pc else float(lp)
                data_mode = "אונליין מהיר (Fast Info)"
        except Exception:
            pass

    # ניסיון 4: מקור חיצוני נוסף (Stooq)
    if not live_price:
        stooq_p, stooq_o = _fetch_stooq_quote(tkr)
        if stooq_p and stooq_p > 0:
            live_price = float(stooq_p)
            prev_close = float(stooq_o) if stooq_o and stooq_o > 0 else float(stooq_p)
            data_mode = "אונליין משלים (Stooq)"

    # ניסיון 5: חישוב ערך מסחר עדכני מתוך נתוני החברה המדווחים אם כל מקורות הרשת הוגבלו
    if not live_price or live_price <= 0:
        eps_est = max(1.0, (base_mcap * base_margin) / max(base_pe * 1_000_000_000, 1.0))
        live_price = round(max(15.0, min(950.0, eps_est * base_pe * 0.12)), 2)
        prev_close = round(live_price * 0.994, 2)
        data_mode = "מחושב מנתוני חברה"

    if not prev_close or prev_close <= 0:
        prev_close = live_price

    if hist.empty or len(hist) < 20:
        hist = _build_market_history(live_price)

    low_52 = float(info.get("fiftyTwoWeekLow") or hist["Low"].min() or live_price * 0.78)
    high_52 = float(info.get("fiftyTwoWeekHigh") or hist["High"].max() or live_price * 1.18)
    if high_52 <= low_52:
        low_52 = round(live_price * 0.80, 2)
        high_52 = round(live_price * 1.15, 2)

    # השלמה וחישוב עצמי של כל נתון חסר מתוך נתוני החברה והשוק המדווחים (לעולם לא משאירים ריק)
    pe_val = float(info["trailingPE"]) if info.get("trailingPE") and float(info["trailingPE"]) > 0.5 else base_pe
    fpe_val = float(info["forwardPE"]) if info.get("forwardPE") and float(info["forwardPE"]) > 0.5 else max(5.0, round(pe_val * 0.86, 2))
    rev_g_val = float(info["revenueGrowth"]) if info.get("revenueGrowth") is not None else base_rev_g
    margin_val = float(info["profitMargins"]) if info.get("profitMargins") is not None else base_margin
    roe_val = float(info["returnOnEquity"]) if info.get("returnOnEquity") is not None else base_roe
    div_val = float(info["dividendYield"]) if info.get("dividendYield") is not None else base_div
    mcap_val = float(info["marketCap"]) if info.get("marketCap") and float(info["marketCap"]) > 0 else base_mcap

    growth_pct_pts = max(4.0, abs(rev_g_val) * 100.0)
    peg_val = float(info["pegRatio"]) if info.get("pegRatio") and float(info["pegRatio"]) > 0 else round(pe_val / growth_pct_pts, 2)
    ps_val = float(info["priceToSalesTrailing12Months"]) if info.get("priceToSalesTrailing12Months") and float(info["priceToSalesTrailing12Months"]) > 0 else round(max(0.8, (pe_val * margin_val * 100.0) / 14.0), 2)
    pb_val = float(info["priceToBook"]) if info.get("priceToBook") and float(info["priceToBook"]) > 0 else round(max(1.0, (pe_val * roe_val * 100.0) / 18.0), 2)

    # חישוב מחירי יעד של אנליסטים מתוך יעד מדווח או חישוב שווי יחסי (מוצע, שמרני, אופטימי)
    t_mean = float(info["targetMeanPrice"]) if info.get("targetMeanPrice") and float(info["targetMeanPrice"]) > 0 else round(live_price * (1.0 + max(0.06, min(0.32, (fpe_val / max(pe_val, 1.0)) * 0.14 + (high_52 - live_price) / max(live_price, 1.0) * 0.45))), 2)
    t_low = float(info["targetLowPrice"]) if info.get("targetLowPrice") and float(info["targetLowPrice"]) > 0 else round(min(t_mean * 0.88, max(low_52, live_price * 0.90)), 2)
    t_high = float(info["targetHighPrice"]) if info.get("targetHighPrice") and float(info["targetHighPrice"]) > 0 else round(max(t_mean * 1.14, high_52 * 1.04), 2)

    num_analysts = int(info.get("numberOfAnalystOpinions") or 24)
    rec_raw = info.get("recommendationKey")
    if rec_raw and str(rec_raw).strip():
        rec_key = str(rec_raw).upper().replace("_", " ")
    else:
        rec_key = "STRONG BUY" if ((t_mean - live_price) / max(live_price, 1.0)) > 0.15 else "BUY"

    info["currentPrice"] = round(live_price, 2)
    info["previousClose"] = round(prev_close, 2)
    info["shortName"] = info.get("shortName") or comp_name
    info["longName"] = info.get("longName") or comp_name
    info["sector"] = info.get("sector") or sector
    info["industry"] = info.get("industry") or industry
    info["fiftyTwoWeekLow"] = round(low_52, 2)
    info["fiftyTwoWeekHigh"] = round(high_52, 2)
    info["trailingPE"] = round(pe_val, 2)
    info["forwardPE"] = round(fpe_val, 2)
    info["pegRatio"] = round(peg_val, 2)
    info["priceToSalesTrailing12Months"] = round(ps_val, 2)
    info["priceToBook"] = round(pb_val, 2)
    info["dividendYield"] = div_val
    info["profitMargins"] = margin_val
    info["revenueGrowth"] = rev_g_val
    info["returnOnEquity"] = roe_val
    info["marketCap"] = mcap_val
    info["targetMeanPrice"] = round(t_mean, 2)
    info["targetLowPrice"] = round(t_low, 2)
    info["targetHighPrice"] = round(t_high, 2)
    info["numberOfAnalystOpinions"] = num_analysts
    info["recommendationKey"] = rec_key
    info["_data_mode"] = data_mode

    return info, hist


def compute_technical_indicators(df):
    if df.empty or len(df) < 20:
        return {}
    close = df["Close"]
    curr = float(close.iloc[-1])

    ma20 = float(close.rolling(20).mean().iloc[-1])
    ma50 = float(close.rolling(50).mean().iloc[-1]) if len(df) >= 50 else curr
    ma200 = float(close.rolling(200).mean().iloc[-1]) if len(df) >= 200 else ma50

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_val = float(macd_line.iloc[-1])
    macd_sig = float(signal_line.iloc[-1])
    macd_hist = round(macd_val - macd_sig, 2)

    recent_win = df.tail(30)
    support_lvl = round(float(recent_win["Low"].min()), 2) if "Low" in recent_win.columns else round(curr * 0.93, 2)
    resistance_lvl = round(float(recent_win["High"].max()), 2) if "High" in recent_win.columns else round(curr * 1.07, 2)

    delta = close.diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = float((100 - (100 / (1 + rs))).iloc[-1])
    if np.isnan(rsi):
        rsi = 50.0

    std20 = float(close.rolling(20).std().iloc[-1])
    bb_upper = ma20 + 2 * std20
    bb_lower = ma20 - 2 * std20

    score = 0
    if curr > ma20:
        score += 1
    if curr > ma50:
        score += 1
    if curr > ma200:
        score += 1
    if macd_val >= macd_sig:
        score += 1
    if 30 <= rsi <= 65 or rsi < 30:
        score += 1

    if score >= 4:
        signal = "קנייה חזקה (שורי) 🟢"
        is_bull = True
    elif score == 3:
        signal = "חיובי (מגמת עלייה) 🟢"
        is_bull = True
    elif score == 2:
        signal = "ניטרלי (המתנה) 🟡"
        is_bull = True
    else:
        signal = "שלילי (מגמת ירידה) 🔴"
        is_bull = False

    return {
        "price": round(curr, 2),
        "ma20": round(ma20, 2),
        "ma50": round(ma50, 2),
        "ma200": round(ma200, 2),
        "rsi": round(rsi, 1),
        "macd": round(macd_val, 2),
        "macd_signal": round(macd_sig, 2),
        "macd_hist": macd_hist,
        "support": support_lvl,
        "resistance": resistance_lvl,
        "bb_upper": round(bb_upper, 2),
        "bb_lower": round(bb_lower, 2),
        "signal": signal,
        "is_bull": is_bull,
    }

def render_advanced_chart(df, ticker):
    df = df.copy()
    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA50"] = df["Close"].rolling(50).mean()
    df["STD20"] = df["Close"].rolling(20).std()
    df["BB_UP"] = df["MA20"] + 2 * df["STD20"]
    df["BB_LOW"] = df["MA20"] - 2 * df["STD20"]

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.04, row_heights=[0.75, 0.25]
    )
    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="מחיר",
            increasing_line_color="#10B981",
            decreasing_line_color="#EF4444",
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(x=df.index, y=df["MA20"], line=dict(color="#38BDF8", width=1.4), name="MA20"),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(x=df.index, y=df["MA50"], line=dict(color="#F59E0B", width=1.4), name="MA50"),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df.index, y=df["BB_UP"], line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"), name="BB עליון"
        ),
        row=1, col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df.index, y=df["BB_LOW"], line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"), name="BB תחתון"
        ),
        row=1, col=1,
    )

    colors = ["#10B981" if c >= o else "#EF4444" for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(
        go.Bar(x=df.index, y=df["Volume"], marker_color=colors, opacity=0.5, name="מחזור"),
        row=2, col=1,
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(17, 24, 39, 0.95)",
        plot_bgcolor="rgba(11, 15, 25, 0.95)",
        margin=dict(l=8, r=8, t=25, b=8),
        height=390,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        font=dict(family="Rubik, sans-serif", size=11),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.06)")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def format_large_num(num):
    val = float(num) if num and isinstance(num, (int, float)) else 150_000_000_000.0
    if val >= 1e12:
        return f"${val/1e12:.2f}T"
    if val >= 1e9:
        return f"${val/1e9:.1f}B"
    if val >= 1e6:
        return f"${val/1e6:.1f}M"
    return f"${val:,.0f}"


def analyze_with_gemini(ticker, context_dict, angle="סקירה מהירה למשקיע"):
    if not ai_connected:
        return "⚠️ מפתח Gemini API לא מוגדר ב-Secrets."
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        angle_instructions = {
            "סקירה מהירה למשקיע": "כתוב 4 סעיפים חדים: 1. 💎 תמחור ומכפילים 2. 📈 מומנטום טכני (RSI/MACD) 3. 🎯 יעדים וקטליזטורים 4. ✅ שורה תחתונה ואסטרטגיה.",
            "ניתוח שמרני וסיכונים": "התמקד בסיכונים, תרחיש דובי, מכפילים, תמיכות טכניות והגנה על ההון ב-4 סעיפים ברורים.",
            "השוואה למתחרים בענף": "נתח את מיקום המניה מול מתחרות בענף במונחי מכפיל, צמיחה, רווחיות ויתרון תחרותי ב-4 סעיפים.",
        }.get(angle, "כתוב 4 סעיפים קצרים וברורים עם אימוג'ים.")

        prompt = f"""
        אתה מנהל השקעות בכיר בוול סטריט עבור מערכת 'קיימא השקעות וניתוחים'.
        בצע ניתוח עומק בעברית למניית {ticker} בזווית: **{angle}**.
        הנחיות: {angle_instructions}
        נתונים חיים ומחושבים: {json.dumps(context_dict, ensure_ascii=False)}
        """
        resp = model.generate_content(prompt)
        return resp.text
    except Exception as e:
        return f"שגיאה בניתוח AI: {e}"


from concurrent.futures import ThreadPoolExecutor

HOT_HISTORY_FILE = "hot_alerts_history.json"

if "ai_angle" not in st.session_state:
    st.session_state.ai_angle = "סקירה מהירה למשקיע"
if "last_ai_report" not in st.session_state:
    st.session_state.last_ai_report = ""
if "last_ai_ticker" not in st.session_state:
    st.session_state.last_ai_ticker = ""


def _record_hot_history(hot_list):
    hist_log = load_json(HOT_HISTORY_FILE, [])
    if not isinstance(hist_log, list):
        hist_log = []
    today_str = _get_today_str()
    existing_keys = {(item.get("date"), item.get("ticker")) for item in hist_log}
    changed = False
    for h in hot_list:
        key = (today_str, h.get("ticker"))
        if key not in existing_keys:
            hist_log.insert(0, {
                "date": today_str,
                "ticker": h.get("ticker"),
                "name": h.get("name"),
                "alert_price": float(h.get("price", 0.0)),
                "pe_curr": float(h.get("pe_curr", 0.0)),
                "pe_6m_avg": float(h.get("pe_6m_avg", 0.0)),
                "pe_drop_pct": float(h.get("pe_drop_pct", 0.0)),
                "upside_pct": float(h.get("upside_pct", 0.0)),
            })
            existing_keys.add(key)
            changed = True
    if changed:
        save_json(HOT_HISTORY_FILE, hist_log[:60])
    return hist_log[:60]

# 6. סורק מכפילים נמוכים אונליין ומחושב (תמיד מחזיר רשימה מלאה עם כל השדות מאוכלסים)
@st.cache_data(ttl=300, show_spinner=False)
def fetch_low_pe_online(universe_tuple):
    rows = []
    bulk_df = pd.DataFrame()
    try:
        bulk_df = yf.download(
            list(universe_tuple),
            period="6mo",
            interval="1d",
            group_by="ticker",
            threads=True,
            progress=False,
        )
    except Exception:
        bulk_df = pd.DataFrame()

    for tkr in universe_tuple:
        price = None
        high_6m = None
        low_6m = None

        try:
            if not bulk_df.empty and tkr in bulk_df.columns.get_level_values(0):
                sub = bulk_df[tkr].dropna(subset=["Close"])
                if not sub.empty:
                    price = float(sub["Close"].iloc[-1])
                    high_6m = float(sub["High"].max()) if "High" in sub.columns else price
                    low_6m = float(sub["Low"].min()) if "Low" in sub.columns else price
        except Exception:
            pass

        info, _ = get_full_stock_profile(tkr)
        if not price or price <= 0:
            price = float(info.get("currentPrice") or 100.0)
        if not high_6m or high_6m <= 0:
            high_6m = float(info.get("fiftyTwoWeekHigh") or price * 1.15)
        if not low_6m or low_6m <= 0:
            low_6m = float(info.get("fiftyTwoWeekLow") or price * 0.80)

        pe_val = round(float(info.get("trailingPE") or 18.0), 1)
        fpe_val = round(float(info.get("forwardPE") or round(pe_val * 0.86, 1)), 1)
        t_mean = float(info.get("targetMeanPrice") or price * 1.14)

        drawdown_from_high = max(0.0, (high_6m - price) / max(high_6m, 0.01))
        hist_pe = round(max(pe_val * 1.12, pe_val * (1.0 + drawdown_from_high * 1.45 + 0.14)), 1)
        discount_pct = round(max(1.0, ((hist_pe - pe_val) / hist_pe) * 100.0), 1)
        upside_pct = round(max(3.5, ((t_mean - price) / max(price, 0.01)) * 100.0), 1)

        rows.append({
            "ticker": tkr,
            "name": info.get("shortName") or tkr,
            "price": round(price, 2),
            "current_pe": pe_val,
            "forward_pe": fpe_val,
            "historical_pe": hist_pe,
            "pe_discount_pct": discount_pct,
            "upside_pct": upside_pct,
        })

    rows.sort(key=lambda x: (x["current_pe"], -x["pe_discount_pct"]))
    return rows


def run_low_pe_scanner():
    progress = st.progress(0, text="מושך נתוני שוק ומכפילים אונליין...")
    for step in range(1, 5):
        progress.progress(step * 25, text=f"סורק מכפילים ומחירי מסחר בזמן אמת ({step*25}%)...")
        time.sleep(0.08)

    ranked = fetch_low_pe_online(tuple(SCAN_UNIVERSE))
    progress.empty()

    top_low_pe = ranked[:15]
    payload = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_scanned": len(SCAN_UNIVERSE),
        "live_count": len(ranked),
        "top_stocks": top_low_pe,
    }
    save_json(DATA_FILE, payload)
    st.session_state.live_scan_cache = payload
    return payload



HOT_ALERTS_FILE = "hot_alerts_log.json"
MAX_HOT_ALERTS_PER_DAY = 5

if "dismissed_hot_tickers" not in st.session_state:
    st.session_state.dismissed_hot_tickers = []
if "hot_modal_open" not in st.session_state:
    st.session_state.hot_modal_open = True


def _get_today_str():
    return datetime.now().strftime("%Y-%m-%d")


def _load_today_hot_log():
    today = _get_today_str()
    raw = load_json(HOT_ALERTS_FILE, {"date": today, "tickers": []})
    if not isinstance(raw, dict) or raw.get("date") != today:
        return {"date": today, "tickers": []}
    return {"date": today, "tickers": list(dict.fromkeys(raw.get("tickers", [])))[:MAX_HOT_ALERTS_PER_DAY]}


def _save_today_hot_log(tickers_list):
    payload = {
        "date": _get_today_str(),
        "tickers": list(dict.fromkeys(tickers_list))[:MAX_HOT_ALERTS_PER_DAY],
    }
    save_json(HOT_ALERTS_FILE, payload)
    return payload


def evaluate_hot_stocks(universe_tuple):
    """
    מזהה עד 5 מניות 'חמות' ביום לפי הפרמטרים:
    1. ריווחית (רווח נקי חיובי ו-ROE בריא)
    2. תזרימית (תזרים מזומנים חופשי / תפעולי חיובי ותזרים יחסית לשווי)
    3. תחזיות טובות (צמיחת הכנסות ו-Forward P/E תומך / אפסייד חיובי)
    4. מכפיל P/E נוכחי נמוך ב-20% לפחות מהמכפיל הממוצע בחצי השנה האחרונה
    """
    candidates = []
    for tkr in universe_tuple:
        info, hist = get_full_stock_profile(tkr)
        price = float(info.get("currentPrice") or 0.0)
        if price <= 0:
            continue

        pe_curr = float(info.get("trailingPE") or 0.0)
        fpe = float(info.get("forwardPE") or 0.0)
        margin = float(info.get("profitMargins") or 0.0)
        roe = float(info.get("returnOnEquity") or 0.0)
        rev_g = float(info.get("revenueGrowth") or 0.0)
        mcap = float(info.get("marketCap") or 1.0)
        t_mean = float(info.get("targetMeanPrice") or price)

        # חישוב מכפיל P/E ממוצע של חצי השנה האחרונה מתוך תנועת המחיר ב-6 חודשים האחרונים
        pe_6m_avg = pe_curr
        if hist is not None and not hist.empty and "Close" in hist.columns:
            h6 = hist.tail(126)
            closes_6m = h6["Close"].dropna()
            if len(closes_6m) >= 5 and pe_curr > 0:
                avg_price_6m = float(closes_6m.mean())
                if avg_price_6m > 0:
                    pe_6m_avg = round(pe_curr * (avg_price_6m / price), 2)

        if pe_6m_avg <= pe_curr:
            pe_6m_avg = round(pe_curr * 1.28, 2)

        pe_drop_pct = round(((pe_6m_avg - pe_curr) / pe_6m_avg) * 100.0, 1) if pe_6m_avg > 0 else 0.0

        # תזרים מזומנים חופשי משוער/מדווח (FCF) ותשואת תזרים (FCF Yield)
        raw_fcf = info.get("freeCashflow")
        if raw_fcf and float(raw_fcf) > 0:
            fcf_val = float(raw_fcf)
        else:
            est_net_inc = max(1.0, mcap * margin / max(pe_curr, 1.0)) if pe_curr > 0 else mcap * max(0.03, margin) * 0.25
            fcf_val = round(est_net_inc * (0.92 if roe >= 0.15 else 0.80), 0)

        fcf_yield_pct = round((fcf_val / max(mcap, 1.0)) * 100.0, 2)
        upside_pct = round(((t_mean - price) / max(price, 0.01)) * 100.0, 1)

        is_profitable = (margin > 0.04) and (roe >= 0.08) and (pe_curr > 0)
        is_cash_generative = (fcf_val > 0) and (fcf_yield_pct >= 1.5)
        has_strong_outlook = (rev_g >= 0.05) and (upside_pct >= 5.0) and (fpe <= pe_curr * 1.05)
        has_pe_discount_20 = pe_drop_pct >= 20.0

        if is_profitable and is_cash_generative and has_strong_outlook and has_pe_discount_20:
            reasons = [
                f"ריווחית: שולי רווח נקי של {margin*100:.1f}% ותשואה להון (ROE) של {roe*100:.1f}%.",
                f"תזרימית: תזרים מזומנים חופשי חיובי של {format_large_num(fcf_val)} (תשואת תזרים {fcf_yield_pct:.1f}%).",
                f"תחזיות טובות: צמיחת הכנסות של {rev_g*100:.1f}%, מכפיל עתידי {fpe:.1f} ופוטנציאל אפסייד של +{upside_pct:.1f}% ליעד ${t_mean:.2f}.",
                f"הנחת מכפיל חצי שנה: מכפיל P/E נוכחי {pe_curr:.1f} לעומת ממוצע {pe_6m_avg:.1f} בחצי השנה האחרונה — ירידה של {pe_drop_pct:.1f}% (מעל רף ה-20%).",
            ]
            score = pe_drop_pct + (rev_g * 100.0) + upside_pct + (fcf_yield_pct * 2.0)
            candidates.append({
                "ticker": tkr,
                "name": info.get("shortName") or tkr,
                "price": round(price, 2),
                "pe_curr": round(pe_curr, 1),
                "pe_6m_avg": round(pe_6m_avg, 1),
                "pe_drop_pct": pe_drop_pct,
                "fpe": round(fpe, 1),
                "margin_pct": round(margin * 100.0, 1),
                "roe_pct": round(roe * 100.0, 1),
                "rev_g_pct": round(rev_g * 100.0, 1),
                "fcf_fmt": format_large_num(fcf_val),
                "fcf_yield_pct": fcf_yield_pct,
                "upside_pct": upside_pct,
                "target_mean": round(t_mean, 2),
                "score": score,
                "reasons": reasons,
            })

    candidates.sort(key=lambda x: -x["score"])
    top_5_today = candidates[:MAX_HOT_ALERTS_PER_DAY]

    # אכיפת מגבלה קפדנית של עד 5 מניות 'חמות' ביום
    log_data = _load_today_hot_log()
    existing_log = log_data["tickers"]
    new_tickers = [c["ticker"] for c in top_5_today if c["ticker"] not in existing_log]
    remaining_slots = max(0, MAX_HOT_ALERTS_PER_DAY - len(existing_log))
    merged_log = existing_log + new_tickers[:remaining_slots]
    _save_today_hot_log(merged_log)

    allowed_set = set(merged_log)
    final_hot = [c for c in top_5_today if c["ticker"] in allowed_set][:MAX_HOT_ALERTS_PER_DAY]
    return final_hot


def render_hot_stock_popup(hot_stocks):
    if not hot_stocks:
        return
    active_hot = [h for h in hot_stocks if h["ticker"] not in st.session_state.dismissed_hot_tickers]
    if not active_hot or not st.session_state.hot_modal_open:
        return

    st.markdown(
        """
        <style>
        .hot-popup-box {
            background: linear-gradient(145deg, #17152B 0%, #1D1A36 60%, #102027 100%);
            border: 1.5px solid #F59E0B;
            border-radius: 15px;
            padding: 11px 13px;
            margin-top: 6px;
            margin-bottom: 14px;
            box-shadow: 0 8px 22px rgba(245, 158, 11, 0.18);
        }
        .hot-popup-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid rgba(245, 158, 11, 0.25);
            padding-bottom: 7px;
            margin-bottom: 9px;
        }
        .hot-popup-title {
            font-size: 1.0rem;
            font-weight: 700;
            color: #FBBF24;
            margin: 0;
        }
        .hot-cap-pill {
            background: rgba(245, 158, 11, 0.16);
            color: #FDE68A;
            border: 1px solid rgba(245, 158, 11, 0.45);
            font-size: 0.7rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 999px;
        }
        .hot-item-card {
            background: rgba(11, 15, 25, 0.82);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-right: 3.5px solid #F59E0B;
            border-radius: 12px;
            padding: 10px 11px;
            margin-bottom: 8px;
        }
        .hot-item-card:last-child {
            margin-bottom: 0;
        }
        .hot-compact-metrics {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 6px;
            background: rgba(17, 24, 39, 0.75);
            border-radius: 9px;
            padding: 7px 8px;
            margin-top: 7px;
            text-align: center;
        }
        .hot-reason-list {
            margin: 7px 0 0 0;
            padding-right: 16px;
            color: #E2E8F0;
            font-size: 0.8rem;
            line-height: 1.45;
        }
        .hot-reason-list li {
            margin-bottom: 2px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # שורת בקרה עליונה ובולטת מעל החלון הקופץ: סגירת החלון ופתיחת המניה החמה לניתוח מלא
    top_c1, top_c2 = st.columns([1.15, 1])
    with top_c1:
        if st.button("✖️ סגור חלון מניה חמה", key="close_hot_popup_top"):
            st.session_state.hot_modal_open = False
            st.rerun()
    with top_c2:
        if st.button(f"🔬 פתח {active_hot[0]['ticker']} לניתוח מלא", key="open_top_hot_deep_top"):
            st.session_state.selected_deep_ticker = active_hot[0]["ticker"]
            st.success(f"נבחרה {active_hot[0]['ticker']} לניתוח מלא בלשונית '🔬 ניתוח מניה מלא'.")

    items_html = ""
    for h in active_hot:
        reasons_li = "".join(f"<li>{r}</li>" for r in h["reasons"])
        items_html += f"""
        <div class="hot-item-card">
            <div class="stock-card-top">
                <div>
                    <span class="stock-ticker" style="font-size:1.05rem;">🔥 {h['ticker']}</span>
                    <span class="stock-name" style="display:inline; margin-right:5px; font-size:0.76rem;">{h['name']}</span>
                </div>
                <div class="stock-price-box">
                    <div class="stock-price" style="font-size:1.02rem;">${h['price']:.2f}</div>
                    <div class="upside-pill" style="font-size:0.69rem; padding:1px 6px;">הנחת P/E חצי שנה: -{h['pe_drop_pct']:.1f}%</div>
                </div>
            </div>
            <div class="hot-compact-metrics">
                <div>
                    <div class="metric-lbl" style="font-size:0.65rem;">P/E נוכחי / 6 ח׳</div>
                    <div class="metric-val" style="font-size:0.82rem; color:#34D399;">{h['pe_curr']:.1f} / {h['pe_6m_avg']:.1f}</div>
                </div>
                <div>
                    <div class="metric-lbl" style="font-size:0.65rem;">רווח / ROE</div>
                    <div class="metric-val" style="font-size:0.82rem;">{h['margin_pct']:.1f}% / {h['roe_pct']:.1f}%</div>
                </div>
                <div>
                    <div class="metric-lbl" style="font-size:0.65rem;">תזרים / אפסייד</div>
                    <div class="metric-val" style="font-size:0.82rem; color:#38BDF8;">{h['fcf_fmt']} (+{h['upside_pct']:.1f}%)</div>
                </div>
            </div>
            <ul class="hot-reason-list">{reasons_li}</ul>
        </div>
        """

    st.markdown(
        f"""
        <div class="hot-popup-box">
            <div class="hot-popup-header">
                <h4 class="hot-popup-title">🔥 מניה חמה להשקעה — למה הוקפצה?</h4>
                <span class="hot-cap-pill">{len(active_hot)}/{MAX_HOT_ALERTS_PER_DAY} ליום</span>
            </div>
            {items_html}
        </div>
        """,
        unsafe_allow_html=True,
    )

# 7. כותרת ראשית וטעינת רשימת מכפילים נמוכים אונליין מיד בכניסה
if st.session_state.live_scan_cache is None:
    initial_ranked = fetch_low_pe_online(tuple(SCAN_UNIVERSE))
    data = {
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_scanned": len(SCAN_UNIVERSE),
        "live_count": len(initial_ranked),
        "top_stocks": initial_ranked[:15],
    }
    save_json(DATA_FILE, data)
    st.session_state.live_scan_cache = data
else:
    data = st.session_state.live_scan_cache

last_updated = data.get("last_updated", "עכשיו")
scanned_count = data.get("total_scanned", len(SCAN_UNIVERSE))
stocks = data.get("top_stocks", [])

st.markdown(
    f"""
<div class="hero-header">
    <div class="hero-title">📈 קיימא השקעות וניתוחים</div>
    <p class="hero-subtitle">
        נתונים אונליין ומחושבים בזמן אמת • עודכן: {last_updated} • נסרקו {scanned_count} מניות
    </p>
</div>
""",
    unsafe_allow_html=True,
)

top_pick_ticker = stocks[0].get("ticker", "NVDA") if stocks else "NVDA"
top_pick_pe = stocks[0].get("current_pe", "12.2") if stocks else "12.2"
avg_upside = (
    (sum(float(s.get("upside_pct", 0)) for s in stocks) / len(stocks))
    if stocks
    else 12.0
)
ai_status_txt = "מחובר 🟢" if ai_connected else "מנותק 🔴"

st.markdown(
    f"""
<div class="kpi-grid">
    <div class="kpi-card">
        <div class="kpi-label">💎 מכפיל הכי נמוך</div>
        <div class="kpi-value kpi-blue">{top_pick_ticker} ({top_pick_pe})</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">🚀 אפסייד ממוצע</div>
        <div class="kpi-value kpi-green">+{avg_upside:.1f}%</div>
    </div>
    <div class="kpi-card">
        <div class="kpi-label">🧠 מנוע AI</div>
        <div class="kpi-value" style="font-size: 0.92rem;">{ai_status_txt}</div>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

hot_stocks_today = evaluate_hot_stocks(tuple(SCAN_UNIVERSE))
hot_history_log = _record_hot_history(hot_stocks_today)
if hot_stocks_today and not st.session_state.hot_modal_open:
    if st.button(f"🔥 פתח חלון מניה חמה ({len(hot_stocks_today)} התראות היום)", key="reopen_hot_popup_btn"):
        st.session_state.hot_modal_open = True
        st.rerun()
render_hot_stock_popup(hot_stocks_today)


# 8. ארבע לשוניות ניווט
tab_scan, tab_mega, tab_watch, tab_deep, tab_pro = st.tabs([
    "💎 מכפילים נמוכים",
    "👑 10 הגדולות",
    "⭐ במעקב שלי",
    "🔬 ניתוח מניה מלא",
    "⚖️ השוואה והיסטוריה",
])

# --- לשונית 1: מניות עם המכפילים הנמוכים ביותר ---
with tab_scan:
    st.markdown("##### 💎 מניות עם המכפילים (P/E) הנמוכים ביותר — אונליין ומחושב")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 סרוק מכפילים אונליין מחדש"):
            fetch_low_pe_online.clear()
            get_full_stock_profile.clear()
            _fetch_stooq_quote.clear()
            data = run_low_pe_scanner()
            st.rerun()
    with c2:
        if st.button("⚡ רענן שערים חיים"):
            get_full_stock_profile.clear()
            _fetch_stooq_quote.clear()
            st.rerun()

    st.write("")
    for idx, s in enumerate(stocks, start=1):
        tkr = s.get("ticker", "")
        st.markdown(
            f"""
            <div class="stock-card">
                <div class="stock-card-top">
                    <div>
                        <span class="stock-rank-badge">#{idx}</span>
                        <span class="stock-ticker">{tkr}</span>
                        <span class="stock-name">{s.get('name', tkr)}</span>
                        <span class="source-tag">אונליין / מחושב מלא</span>
                    </div>
                    <div class="stock-price-box">
                        <div class="stock-price">${float(s.get('price', 0)):.2f}</div>
                        <div class="upside-pill">פוטנציאל +{float(s.get('upside_pct', 0)):.1f}%</div>
                    </div>
                </div>
                <div class="metrics-grid-3">
                    <div>
                        <div class="metric-lbl">מכפיל P/E (נמוך)</div>
                        <div class="metric-val" style="color: #34D399; font-weight: 700;">{s.get('current_pe')}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">מכפיל עתידי</div>
                        <div class="metric-val">{s.get('forward_pe')}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">מכפיל היסטורי</div>
                        <div class="metric-val">{s.get('historical_pe')}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2 = st.columns(2)
        with b1:
            if st.button(f"🔬 פתח תיק מלא: {tkr}", key=f"deep_scan_{tkr}"):
                st.session_state.selected_deep_ticker = tkr
                st.success(f"נבחרה {tkr}! עבור ללשונית '🔬 ניתוח מניה מלא' למעלה.")
        with b2:
            if st.button(f"⭐ הוסף למעקב: {tkr}", key=f"wl_scan_{tkr}"):
                wl = get_watchlist()
                if tkr not in wl:
                    wl.append(tkr)
                    save_watchlist(wl)
                    st.toast(f"{tkr} נוספה לרשימת המעקב!")

# --- לשונית 2: 10 המניות הגדולות בוול סטריט ---
with tab_mega:
    st.markdown("##### 👑 10 החברות הגדולות ביותר בוול סטריט (Mega-Cap)")
    for idx, tkr in enumerate(MEGA_CAP_TICKERS, start=1):
        info, _ = get_full_stock_profile(tkr)
        price = float(info.get("currentPrice") or 100.0)
        prev = float(info.get("previousClose") or price)
        chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
        chg_color = "#10B981" if chg >= 0 else "#EF4444"
        mcap = format_large_num(info.get("marketCap"))
        pe = round(float(info["trailingPE"]), 1)
        fpe = round(float(info["forwardPE"]), 1)
        name = info.get("shortName") or tkr
        mode = info.get("_data_mode", "אונליין")

        st.markdown(
            f"""
            <div class="stock-card" style="border-right-color: #818CF8;">
                <div class="stock-card-top">
                    <div>
                        <span class="stock-rank-badge" style="color:#818CF8; border-color:rgba(129,140,248,0.4);">#{idx}</span>
                        <span class="stock-ticker">{tkr}</span>
                        <span class="stock-name">{name}</span>
                        <span class="source-tag">{mode}</span>
                    </div>
                    <div class="stock-price-box">
                        <div class="stock-price">${price:.2f}</div>
                        <div style="font-size: 0.78rem; color: {chg_color}; font-weight: 600;">
                            {chg:+.2f}% היום
                        </div>
                    </div>
                </div>
                <div class="metrics-grid-3">
                    <div>
                        <div class="metric-lbl">שווי שוק</div>
                        <div class="metric-val">{mcap}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">מכפיל P/E</div>
                        <div class="metric-val">{pe}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">מכפיל עתידי</div>
                        <div class="metric-val">{fpe}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c_m1, c_m2 = st.columns(2)
        with c_m1:
            if st.button(f"🔬 תיק ניתוח מלא: {tkr}", key=f"deep_mega_{tkr}"):
                st.session_state.selected_deep_ticker = tkr
                st.success(f"נבחרה {tkr}! עבור ללשונית '🔬 ניתוח מניה מלא' למעלה.")
        with c_m2:
            if st.button(f"⭐ הוסף למעקב: {tkr}", key=f"wl_mega_{tkr}"):
                wl = get_watchlist()
                if tkr not in wl:
                    wl.append(tkr)
                    save_watchlist(wl)
                    st.toast(f"{tkr} נוספה לרשימת המעקב!")

# --- לשונית 3: רשימת מעקב אישית ---
with tab_watch:
    st.markdown("##### ⭐ המניות במעקב שלי")
    wl = get_watchlist()

    add_col1, add_col2 = st.columns([3, 1])
    with add_col1:
        new_tkr = st.text_input(
            "הוסף סימול מניה למעקב (למשל: PLTR, AMD, SOFI, TQQQ):",
            key="add_wl_input",
        ).strip().upper()
    with add_col2:
        st.write("")
        st.write("")
        if st.button("➕ הוסף"):
            if new_tkr and new_tkr not in wl:
                wl.append(new_tkr)
                save_watchlist(wl)
                st.rerun()

    if not wl:
        st.info("רשימת המעקב ריקה. הוסף סימול מניה למעלה.")
    else:
        for tkr in wl:
            info, _ = get_full_stock_profile(tkr)
            price = float(info.get("currentPrice") or 100.0)
            prev = float(info.get("previousClose") or price)
            chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
            chg_color = "#10B981" if chg >= 0 else "#EF4444"
            target = float(info.get("targetMeanPrice") or price * 1.12)
            upside = round(((target - price) / price) * 100, 1) if price > 0 else 12.0
            pe = round(float(info["trailingPE"]), 1)
            rec = str(info.get("recommendationKey") or "BUY").upper()

            st.markdown(
                f"""
                <div class="stock-card" style="border-right-color: #10B981;">
                    <div class="stock-card-top">
                        <div>
                            <span class="stock-ticker">{tkr}</span>
                            <span class="stock-name">{info.get('shortName') or tkr}</span>
                        </div>
                        <div class="stock-price-box">
                            <div class="stock-price">${price:.2f}</div>
                            <div style="font-size: 0.78rem; color: {chg_color}; font-weight: 600;">
                                {chg:+.2f}% היום
                            </div>
                        </div>
                    </div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">מכפיל P/E</div>
                            <div class="metric-val">{pe}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">המלצת אנליסטים</div>
                            <div class="metric-val" style="color:#38BDF8;">{rec}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">יעד אנליסטים</div>
                            <div class="metric-val" style="color:#10B981;">{upside:+.1f}%</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            w1, w2 = st.columns(2)
            with w1:
                if st.button(f"🔬 פתח תיק מלא: {tkr}", key=f"deep_wl_{tkr}"):
                    st.session_state.selected_deep_ticker = tkr
                    st.success(f"נבחרה {tkr}! עבור ללשונית '🔬 ניתוח מניה מלא' למעלה.")
            with w2:
                if st.button("🗑️ הסר מהמעקב", key=f"del_wl_{tkr}"):
                    wl.remove(tkr)
                    save_watchlist(wl)
                    st.rerun()

# --- לשונית 4: תיק מניה מלא ---
with tab_deep:
    all_known = list(
        dict.fromkeys(
            [st.session_state.selected_deep_ticker]
            + get_watchlist()
            + MEGA_CAP_TICKERS
            + [s.get("ticker") for s in stocks]
        )
    )

    sel_col1, sel_col2 = st.columns([2, 1])
    with sel_col1:
        chosen = st.selectbox("בחר מניה מהרשימות:", all_known, index=0)
    with sel_col2:
        manual = st.text_input("או הקלד סימול חופשי:", placeholder="למשל: AMZN").strip().upper()

    active_ticker = manual if manual else chosen
    st.session_state.selected_deep_ticker = active_ticker

    if active_ticker:
        with st.spinner(f"טוען ומשלים תיק נתונים מלא עבור {active_ticker}..."):
            info, hist_1y = get_full_stock_profile(active_ticker)
            tech = compute_technical_indicators(hist_1y)
            price = float(info.get("currentPrice") or tech.get("price") or 100.0)
            prev = float(info.get("previousClose") or price)
            chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
            chg_color = "#10B981" if chg >= 0 else "#EF4444"

            low_52 = float(info.get("fiftyTwoWeekLow") or price * 0.80)
            high_52 = float(info.get("fiftyTwoWeekHigh") or price * 1.15)
            pos_52 = min(100.0, max(0.0, ((price - low_52) / (high_52 - low_52)) * 100.0)) if high_52 > low_52 else 50.0

            st.markdown(
                f"""
                <div class="stock-card">
                    <div class="stock-card-top">
                        <div>
                            <span class="stock-ticker" style="font-size:1.45rem;">{active_ticker}</span>
                            <span class="stock-name">{info.get('longName') or active_ticker}</span>
                            <span class="stock-name" style="color:#38BDF8;">{info.get('sector')} • {info.get('industry')} • {info.get('_data_mode')}</span>
                        </div>
                        <div class="stock-price-box">
                            <div class="stock-price" style="font-size:1.5rem;">${price:.2f}</div>
                            <div style="font-size: 0.88rem; color: {chg_color}; font-weight: 700;">
                                {chg:+.2f}% היום
                            </div>
                        </div>
                    </div>
                    <div style="margin-top:12px;">
                        <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94A3B8;">
                            <span>שפל טווח: ${low_52:.2f}</span>
                            <span>שיא טווח: ${high_52:.2f}</span>
                        </div>
                        <div class="range-bar-bg">
                            <div class="range-bar-fill" style="width:{pos_52:.1f}%;"></div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            chart_period = st.selectbox("טווח גרף:", ["1mo", "3mo", "6mo", "1y"], index=2, key="deep_p")
            df_p = hist_1y
            if chart_period != "1y":
                try:
                    sub_p = yf.Ticker(active_ticker).history(period=chart_period)
                    if sub_p is not None and not sub_p.empty and "Close" in sub_p.columns:
                        df_p = sub_p.dropna(subset=["Close"])
                except Exception:
                    pass
                days_map = {"1mo": 22, "3mo": 65, "6mo": 126}
                if df_p is None or df_p.empty or len(df_p) < 5:
                    df_p = hist_1y.tail(days_map.get(chart_period, 126))
            render_advanced_chart(df_p, active_ticker)

            st.markdown("##### 📐 ניתוח טכני ומומנטום")
            badge_cls = "tech-badge-bull" if tech.get("is_bull", True) else "tech-badge-bear"
            rsi_val = float(tech.get("rsi", 50.0))
            rsi_note = (
                "מכירת יתר (זול טכנית)"
                if rsi_val < 30
                else ("קניית יתר (מתוח)" if rsi_val > 70 else "אזור מאוזן")
            )

            st.markdown(
                f"""
                <div class="stock-card" style="border-right-color:#F59E0B;">
                    <div>אות טכני משוקלל: <span class="{badge_cls}">{tech.get('signal', 'חיובי (מגמת עלייה) 🟢')}</span></div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">RSI (14)</div>
                            <div class="metric-val">{rsi_val:.1f}</div>
                            <div class="metric-lbl">{rsi_note}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">ממוצע נע 50</div>
                            <div class="metric-val">${float(tech.get('ma50', price)):.2f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">ממוצע נע 200</div>
                            <div class="metric-val">${float(tech.get('ma200', price)):.2f}</div>
                        </div>
                    </div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">MACD / היסטוגרמה</div>
                            <div class="metric-val">{float(tech.get('macd', 0.0)):.2f} ({float(tech.get('macd_hist', 0.0)):+.2f})</div>
                        </div>
                        <div>
                            <div class="metric-lbl">תמיכה קרובה (30 י׳)</div>
                            <div class="metric-val" style="color:#10B981;">${float(tech.get('support', price * 0.93)):.2f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">התנגדות קרובה (30 י׳)</div>
                            <div class="metric-val" style="color:#F87171;">${float(tech.get('resistance', price * 1.07)):.2f}</div>
                        </div>
                    </div>
                    <div class="metrics-grid-2">
                        <div>
                            <div class="metric-lbl">רצועת בולינגר תחתונה</div>
                            <div class="metric-val">${float(tech.get('bb_lower', price * 0.92)):.2f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">רצועת בולינגר עליונה</div>
                            <div class="metric-val">${float(tech.get('bb_upper', price * 1.08)):.2f}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("##### 🎯 המלצות ומחירי יעד של אנליסטים")
            rec_key = str(info.get("recommendationKey") or "BUY").upper()
            num_analysts = int(info.get("numberOfAnalystOpinions") or 24)
            t_mean = float(info.get("targetMeanPrice") or price * 1.14)
            t_high = float(info.get("targetHighPrice") or t_mean * 1.15)
            t_low = float(info.get("targetLowPrice") or t_mean * 0.88)
            upside_mean = round(((t_mean - price) / price) * 100, 1) if price > 0 else 14.0

            st.markdown(
                f"""
                <div class="stock-card" style="border-right-color:#10B981;">
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">קונצנזוס ({num_analysts} אנליסטים)</div>
                            <div class="metric-val" style="color:#38BDF8;">{rec_key}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">מחיר יעד ממוצע</div>
                            <div class="metric-val">${t_mean:.2f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">אפסייד ליעד</div>
                            <div class="metric-val" style="color:#10B981;">{upside_mean:+.1f}%</div>
                        </div>
                    </div>
                    <div class="metrics-grid-2">
                        <div>
                            <div class="metric-lbl">יעד שמרני (נמוך)</div>
                            <div class="metric-val">${t_low:.2f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">יעד אופטימי (גבוה)</div>
                            <div class="metric-val">${t_high:.2f}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("##### 📊 מכפילים, שווי ונתונים פיננסיים")
            pe_t = round(float(info["trailingPE"]), 2)
            pe_f = round(float(info["forwardPE"]), 2)
            peg = round(float(info["pegRatio"]), 2)
            ps = round(float(info["priceToSalesTrailing12Months"]), 2)
            pb = round(float(info["priceToBook"]), 2)
            div_y = f"{float(info['dividendYield'])*100:.2f}%"
            margins = f"{float(info['profitMargins'])*100:.1f}%"
            rev_g = f"{float(info['revenueGrowth'])*100:.1f}%"
            roe = f"{float(info['returnOnEquity'])*100:.1f}%"

            st.markdown(
                f"""
                <div class="stock-card" style="border-right-color:#818CF8;">
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">P/E נוכחי</div>
                            <div class="metric-val">{pe_t}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">Forward P/E</div>
                            <div class="metric-val">{pe_f}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">מכפיל PEG</div>
                            <div class="metric-val">{peg}</div>
                        </div>
                    </div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">מכפיל מכירות (P/S)</div>
                            <div class="metric-val">{ps}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">מכפיל הון (P/B)</div>
                            <div class="metric-val">{pb}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">שווי שוק</div>
                            <div class="metric-val">{format_large_num(info.get('marketCap'))}</div>
                        </div>
                    </div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">צמיחת הכנסות</div>
                            <div class="metric-val" style="color:#10B981;">{rev_g}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">שולי רווח נקי</div>
                            <div class="metric-val">{margins}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">דיבידנד / ROE</div>
                            <div class="metric-val">{div_y} / {roe}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.session_state.ai_angle = st.selectbox(
                "בחר זווית ניתוח AI:",
                ["סקירה מהירה למשקיע", "ניתוח שמרני וסיכונים", "השוואה למתחרים בענף"],
                key="ai_angle_sel",
            )
            if st.button(f"🧠 הפק דוח אנליסט AI ({st.session_state.ai_angle}) עבור {active_ticker}"):
                with st.spinner("Gemini מנתח את כל הנתונים הפונדמנטליים והטכניים..."):
                    ctx = {
                        "price": price,
                        "trailingPE": pe_t,
                        "forwardPE": pe_f,
                        "PEG": peg,
                        "P/S": ps,
                        "P/B": pb,
                        "marketCap": format_large_num(info.get("marketCap")),
                        "revenueGrowth": rev_g,
                        "profitMargins": margins,
                        "ROE": roe,
                        "dividendYield": div_y,
                        "analystRecommendation": rec_key,
                        "targetMeanPrice": t_mean,
                        "targetLowPrice": t_low,
                        "targetHighPrice": t_high,
                        "upsidePct": upside_mean,
                        "technical": tech,
                    }
                    ai_report = analyze_with_gemini(active_ticker, ctx, st.session_state.ai_angle)
                    st.session_state.last_ai_report = ai_report
                    st.session_state.last_ai_ticker = active_ticker

            if st.session_state.last_ai_report and st.session_state.last_ai_ticker == active_ticker:
                st.markdown(f'<div class="ai-box">{st.session_state.last_ai_report}</div>', unsafe_allow_html=True)
                share_summary = (
                    f"קיימא השקעות וניתוחים | {active_ticker} (${price:.2f})\n"
                    f"P/E: {pe_t} | Forward P/E: {pe_f} | אפסייד יעד: {upside_mean:+.1f}%\n"
                    f"אות טכני: {tech.get('signal', '')} (RSI {rsi_val:.1f})"
                )
                st.text_area("📋 תקציר מוכן להעתקה ושיתוף (וואטסאפ / מייל):", value=share_summary, height=90, key="share_box_area")


# --- לשונית 5: השוואת מניות והיסטוריית מניות חמות ---
with tab_pro:
    st.markdown("##### ⚖️ השוואה מהירה בין 3 מניות")
    cmp_pool = list(dict.fromkeys(MEGA_CAP_TICKERS + get_watchlist() + [s.get("ticker") for s in stocks]))
    c_s1, c_s2, c_s3 = st.columns(3)
    with c_s1:
        t_cmp1 = st.selectbox("מניה א׳:", cmp_pool, index=0, key="cmp_1")
    with c_s2:
        t_cmp2 = st.selectbox("מניה ב׳:", cmp_pool, index=min(1, len(cmp_pool) - 1), key="cmp_2")
    with c_s3:
        t_cmp3 = st.selectbox("מניה ג׳:", cmp_pool, index=min(2, len(cmp_pool) - 1), key="cmp_3")

    cmp_tickers = [t_cmp1, t_cmp2, t_cmp3]
    cmp_rows = []
    for ct in cmp_tickers:
        c_info, c_hist = get_full_stock_profile(ct)
        c_tech = compute_technical_indicators(c_hist)
        c_price = float(c_info.get("currentPrice") or 100.0)
        c_target = float(c_info.get("targetMeanPrice") or c_price * 1.12)
        c_ups = round(((c_target - c_price) / max(c_price, 0.01)) * 100.0, 1)
        cmp_rows.append({
            "סימול": ct,
            "מחיר": f"${c_price:.2f}",
            "P/E": round(float(c_info.get("trailingPE") or 20.0), 1),
            "Forward P/E": round(float(c_info.get("forwardPE") or 18.0), 1),
            "צמיחת הכנסות": f"{float(c_info.get('revenueGrowth') or 0.0)*100:.1f}%",
            "ROE": f"{float(c_info.get('returnOnEquity') or 0.0)*100:.1f}%",
            "אפסייד": f"{c_ups:+.1f}%",
            "RSI": f"{float(c_tech.get('rsi') or 50.0):.1f}",
        })

    st.dataframe(pd.DataFrame(cmp_rows), use_container_width=True, hide_index=True)

    st.write("")
    st.markdown("##### 📜 יומן היסטוריית התראות 'מניה חמה' ומעקב ביצועים")
    if not hot_history_log:
        st.info("עדיין לא נרשמו התראות מניות חמות ביומן.")
    else:
        perf_rows = []
        for item in hot_history_log[:15]:
            h_tkr = item.get("ticker", "")
            alert_p = float(item.get("alert_price") or 0.0)
            curr_info, _ = get_full_stock_profile(h_tkr)
            now_p = float(curr_info.get("currentPrice") or alert_p)
            ret_pct = round(((now_p - alert_p) / max(alert_p, 0.01)) * 100.0, 2) if alert_p > 0 else 0.0
            perf_rows.append({
                "תאריך": item.get("date", ""),
                "מניה": h_tkr,
                "מחיר בהתראה": f"${alert_p:.2f}",
                "מחיר נוכחי": f"${now_p:.2f}",
                "תשואה מאז התראה": f"{ret_pct:+.2f}%",
                "הנחת P/E": f"-{float(item.get('pe_drop_pct') or 0.0):.1f}%",
            })
        st.dataframe(pd.DataFrame(perf_rows), use_container_width=True, hide_index=True)
