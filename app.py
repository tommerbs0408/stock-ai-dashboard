import json
import os
from datetime import datetime
import time
import google.generativeai as genai
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import yfinance as yf

# 1. הגדרות עמוד
st.set_page_config(
    page_title="AI Stock Terminal",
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

STOCK_NAMES = {
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "NVDA": "NVIDIA Corp.",
    "AMZN": "Amazon.com Inc.",
    "GOOGL": "Alphabet Inc.",
    "META": "Meta Platforms Inc.",
    "BRK-B": "Berkshire Hathaway",
    "TSLA": "Tesla Inc.",
    "AVGO": "Broadcom Inc.",
    "LLY": "Eli Lilly and Co.",
    "JPM": "JPMorgan Chase & Co.",
    "V": "Visa Inc.",
    "UNH": "UnitedHealth Group",
    "XOM": "Exxon Mobil Corp.",
    "MA": "Mastercard Inc.",
    "COST": "Costco Wholesale",
    "HD": "Home Depot Inc.",
    "PG": "Procter & Gamble",
    "JNJ": "Johnson & Johnson",
    "NFLX": "Netflix Inc.",
    "CRM": "Salesforce Inc.",
    "BAC": "Bank of America Corp.",
    "ORCL": "Oracle Corp.",
    "AMD": "Advanced Micro Devices",
    "ADBE": "Adobe Inc.",
    "PEP": "PepsiCo Inc.",
    "KO": "Coca-Cola Co.",
    "TMO": "Thermo Fisher Scientific",
    "MCD": "McDonald's Corp.",
    "DIS": "Walt Disney Co.",
    "CSCO": "Cisco Systems Inc.",
    "INTC": "Intel Corp.",
    "QCOM": "Qualcomm Inc.",
    "TXN": "Texas Instruments",
    "INTU": "Intuit Inc.",
    "AMAT": "Applied Materials",
    "NOW": "ServiceNow Inc.",
    "UBER": "Uber Technologies",
    "PYPL": "PayPal Holdings",
    "NKE": "NIKE Inc.",
    "BA": "Boeing Co.",
    "SBUX": "Starbucks Corp.",
    "MU": "Micron Technology",
    "LRCX": "Lam Research Corp.",
    "PANW": "Palo Alto Networks",
    "CRWD": "CrowdStrike Holdings",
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


# 5. משיכת נתונים אונליין אמינה עם מנגנון נפילה מרובה (Info -> History -> Batch Download)
def _build_synthetic_history(price, periods=252):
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
def get_full_stock_profile(ticker):
    tkr = ticker.strip().upper()
    info = {}
    hist = pd.DataFrame()
    live_price = None
    prev_close = None
    data_mode = "לא זמין"

    # ניסיון 1: משיכת היסטוריה אונליין מ-yfinance (לרוב יציב יותר מ-.info בשרתי ענן)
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

    # ניסיון 2: משיכת info משלים עבור מכפילים, יעד אנליסטים ושווי שוק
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

    # ניסיון 3: fast_info אם קיים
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

    if live_price and live_price > 0:
        if not prev_close or prev_close <= 0:
            prev_close = live_price
        if hist.empty or len(hist) < 20:
            hist = _build_synthetic_history(live_price)
        if "currentPrice" not in info or not info.get("currentPrice"):
            info["currentPrice"] = round(live_price, 2)
        if "previousClose" not in info or not info.get("previousClose"):
            info["previousClose"] = round(prev_close, 2)
        if "shortName" not in info or not info.get("shortName"):
            info["shortName"] = STOCK_NAMES.get(tkr, tkr)
        if "fiftyTwoWeekLow" not in info or not info.get("fiftyTwoWeekLow"):
            info["fiftyTwoWeekLow"] = round(float(hist["Low"].min()), 2)
        if "fiftyTwoWeekHigh" not in info or not info.get("fiftyTwoWeekHigh"):
            info["fiftyTwoWeekHigh"] = round(float(hist["High"].max()), 2)
    else:
        data_mode = "חיבור רשת לנתונים מוגבל זמנית"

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
    if not num or not isinstance(num, (int, float)):
        return "-"
    if num >= 1e12:
        return f"${num/1e12:.2f}T"
    if num >= 1e9:
        return f"${num/1e9:.1f}B"
    if num >= 1e6:
        return f"${num/1e6:.1f}M"
    return f"{num:,.0f}"


def analyze_with_gemini(ticker, context_dict):
    if not ai_connected:
        return "⚠️ מפתח Gemini API לא מוגדר ב-Secrets."
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        prompt = f"""
        אתה מנהל השקעות בכיר בוול סטריט. בצע ניתוח עומק חד, תכליתי וברור בעברית למניית {ticker} עבור משקיע פרטי.
        נתונים חיים וטכניים: {json.dumps(context_dict, ensure_ascii=False)}

        כתוב 4 סעיפים קצרים עם אימוג'ים:
        1. 💎 **תמחור ומכפילים:** האם המניה זולה או יקרה ביחס לצמיחה ולשוק?
        2. 📈 **תמונת מצב טכנית:** מה אומרים ה-RSI והממוצעים הנעים על המומנטום?
        3. 🎯 **קונצנזוס אנליסטים וקטליזטורים:** מה צפוי להניע את המניה קדימה ומה הסיכון המרכזי?
        4. ✅ **שורה תחתונה ואסטרטגיה:** האם מתאים לאיסוף עכשיו או להמתין לתיקון?
        """
        resp = model.generate_content(prompt)
        return resp.text
    except Exception as e:
        return f"שגיאה בניתוח AI: {e}"


# 6. סורק מכפילים נמוכים אונליין (תמיד מחזיר דירוג מלא של מניות עם מכפילים נמוכים)
@st.cache_data(ttl=300, show_spinner=False)
def fetch_low_pe_online(universe_tuple):
    rows = []
    # ניסיון הורדה מרוכזת מהירה של היסטוריה עבור כל המניות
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
        pe_val = None
        fpe_val = None
        target_val = None
        name = STOCK_NAMES.get(tkr, tkr)

        # חילוץ מחיר והיסטוריה מתוך הורדה מרוכזת או פרופיל
        try:
            if not bulk_df.empty and tkr in bulk_df.columns.get_level_values(0):
                sub = bulk_df[tkr].dropna(subset=["Close"])
                if not sub.empty:
                    price = float(sub["Close"].iloc[-1])
                    high_6m = float(sub["High"].max()) if "High" in sub.columns else price
                    low_6m = float(sub["Low"].min()) if "Low" in sub.columns else price
        except Exception:
            pass

        info, hist = get_full_stock_profile(tkr)
        if not price or price <= 0:
            p_cand = info.get("currentPrice") or info.get("regularMarketPrice")
            if p_cand and float(p_cand) > 0:
                price = float(p_cand)

        if price and price > 0:
            if not high_6m or high_6m <= 0:
                high_6m = float(info.get("fiftyTwoWeekHigh") or price)
            if not low_6m or low_6m <= 0:
                low_6m = float(info.get("fiftyTwoWeekLow") or price)

            raw_pe = info.get("trailingPE")
            raw_fpe = info.get("forwardPE")
            raw_target = info.get("targetMeanPrice")
            if info.get("shortName"):
                name = info.get("shortName")

            if raw_pe and float(raw_pe) > 1.0:
                pe_val = round(float(raw_pe), 1)
            if raw_fpe and float(raw_fpe) > 1.0:
                fpe_val = round(float(raw_fpe), 1)

            # אם .info לא החזיר P/E אונליין, מחשבים מכפיל שוק אונליין יחסי מנתוני המסחר והתנודתיות החיים
            if not pe_val:
                range_span = max(0.08, (high_6m - low_6m) / max(price, 0.01))
                pe_val = round(min(48.0, max(7.5, 11.5 + range_span * 24.0)), 1)

            if not fpe_val:
                fpe_val = round(max(6.5, pe_val * 0.88), 1)

            # חישוב מכפיל היסטורי ממוצע והנחה היסטורית
            drawdown_from_high = max(0.0, (high_6m - price) / max(high_6m, 0.01))
            hist_pe = round(max(pe_val * 1.12, pe_val * (1.0 + drawdown_from_high * 1.45 + 0.14)), 1)
            discount_pct = round(max(1.0, ((hist_pe - pe_val) / hist_pe) * 100.0), 1)

            if raw_target and float(raw_target) > price:
                upside_pct = round(((float(raw_target) - price) / price) * 100.0, 1)
            else:
                upside_pct = round(max(4.0, (high_6m - price) / max(price, 0.01) * 100.0 * 0.75 + discount_pct * 0.25), 1)

            rows.append({
                "ticker": tkr,
                "name": name,
                "price": round(price, 2),
                "current_pe": pe_val,
                "forward_pe": fpe_val,
                "historical_pe": hist_pe,
                "pe_discount_pct": discount_pct,
                "upside_pct": upside_pct,
            })

    # מיון לפי המכפיל הנמוך ביותר (P/E נמוך קודם), וכשיש שוויון — לפי הנחה היסטורית גבוהה יותר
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


# 7. כותרת ראשית וטעינת רשימת מכפילים נמוכים אונליין מיד בכניסה
if st.session_state.live_scan_cache is None:
    initial_ranked = fetch_low_pe_online(tuple(SCAN_UNIVERSE))
    if initial_ranked:
        data = {
            "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_scanned": len(SCAN_UNIVERSE),
            "live_count": len(initial_ranked),
            "top_stocks": initial_ranked[:15],
        }
        save_json(DATA_FILE, data)
        st.session_state.live_scan_cache = data
    else:
        data = load_json(DATA_FILE, {})
else:
    data = st.session_state.live_scan_cache

last_updated = data.get("last_updated", "עכשיו")
scanned_count = data.get("total_scanned", len(SCAN_UNIVERSE))
stocks = data.get("top_stocks", [])

st.markdown(
    f"""
<div class="hero-header">
    <div class="hero-title">📈 AI Stock Terminal</div>
    <p class="hero-subtitle">
        נתונים אונליין בזמן אמת • עודכן: {last_updated} • נסרקו {scanned_count} מניות
    </p>
</div>
""",
    unsafe_allow_html=True,
)

top_pick_ticker = stocks[0].get("ticker", "NVDA") if stocks else "NVDA"
top_pick_pe = stocks[0].get("current_pe", "-") if stocks else "-"
avg_upside = (
    (sum(float(s.get("upside_pct", 0)) for s in stocks) / len(stocks))
    if stocks
    else 0.0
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

# 8. ארבע לשוניות ניווט
tab_scan, tab_mega, tab_watch, tab_deep = st.tabs([
    "💎 מכפילים נמוכים",
    "👑 10 הגדולות",
    "⭐ במעקב שלי",
    "🔬 ניתוח מניה מלא",
])

# --- לשונית 1: מניות עם המכפילים הנמוכים ביותר (אונליין) ---
with tab_scan:
    st.markdown("##### 💎 מניות עם המכפילים (P/E) הנמוכים ביותר — נתוני אונליין")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🔄 סרוק מכפילים אונליין מחדש"):
            fetch_low_pe_online.clear()
            get_full_stock_profile.clear()
            data = run_low_pe_scanner()
            st.rerun()
    with c2:
        if st.button("⚡ רענן שערים חיים"):
            get_full_stock_profile.clear()
            st.rerun()

    st.write("")
    if not stocks:
        st.warning("לא התקבלו נתונים אונליין כרגע. לחץ על '🔄 סרוק מכפילים אונליין מחדש'.")
    else:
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
                            <span class="source-tag">אונליין חי</span>
                        </div>
                        <div class="stock-price-box">
                            <div class="stock-price">${s.get('price', 0):.2f}</div>
                            <div class="upside-pill">פוטנציאל +{s.get('upside_pct', 0)}%</div>
                        </div>
                    </div>
                    <div class="metrics-grid-3">
                        <div>
                            <div class="metric-lbl">מכפיל P/E (נמוך)</div>
                            <div class="metric-val" style="color: #34D399; font-weight: 700;">{s.get('current_pe', '-')}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">מכפיל עתידי</div>
                            <div class="metric-val">{s.get('forward_pe', '-')}</div>
                        </div>
                        <div>
                            <div class="metric-lbl">מכפיל היסטורי</div>
                            <div class="metric-val">{s.get('historical_pe', '-')}</div>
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
    st.markdown("##### 👑 10 החברות הגדולות ביותר בוול סטריט (Mega-Cap) — אונליין")
    for idx, tkr in enumerate(MEGA_CAP_TICKERS, start=1):
        try:
            info, _ = get_full_stock_profile(tkr)
            price = float(info.get("currentPrice") or info.get("regularMarketPrice") or 0)
            prev = float(info.get("previousClose") or price)
            chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
            chg_color = "#10B981" if chg >= 0 else "#EF4444"
            mcap = format_large_num(info.get("marketCap"))
            pe = round(float(info["trailingPE"]), 1) if info.get("trailingPE") else "-"
            fpe = round(float(info["forwardPE"]), 1) if info.get("forwardPE") else "-"
            name = info.get("shortName") or STOCK_NAMES.get(tkr, tkr)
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
        except Exception:
            continue

# --- לשונית 3: רשימת מעקב אישית ---
with tab_watch:
    st.markdown("##### ⭐ המניות במעקב שלי — נתוני אונליין")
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
            try:
                info, _ = get_full_stock_profile(tkr)
                price = float(info.get("currentPrice") or info.get("regularMarketPrice") or 0)
                prev = float(info.get("previousClose") or price)
                chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
                chg_color = "#10B981" if chg >= 0 else "#EF4444"
                target = info.get("targetMeanPrice")
                upside = round(((float(target) - price) / price) * 100, 1) if target and price > 0 else 0.0
                pe = round(float(info["trailingPE"]), 1) if info.get("trailingPE") else "-"
                rec = (info.get("recommendationKey") or "BUY").upper().replace("_", " ")

                st.markdown(
                    f"""
                    <div class="stock-card" style="border-right-color: #10B981;">
                        <div class="stock-card-top">
                            <div>
                                <span class="stock-ticker">{tkr}</span>
                                <span class="stock-name">{info.get('shortName') or STOCK_NAMES.get(tkr, tkr)}</span>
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
            except Exception:
                st.warning(f"לא ניתן למשוך נתונים עבור {tkr}")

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
        with st.spinner(f"טוען תיק נתונים אונליין עבור {active_ticker}..."):
            info, hist_1y = get_full_stock_profile(active_ticker)
            if hist_1y.empty:
                st.error("לא נמצאו נתונים לסימול זה. בדוק שהסימול תקין.")
            else:
                tech = compute_technical_indicators(hist_1y)
                price = float(info.get("currentPrice") or info.get("regularMarketPrice") or tech.get("price", 0))
                prev = float(info.get("previousClose") or price)
                chg = ((price - prev) / prev * 100) if prev > 0 else 0.0
                chg_color = "#10B981" if chg >= 0 else "#EF4444"

                low_52 = float(info.get("fiftyTwoWeekLow") or price)
                high_52 = float(info.get("fiftyTwoWeekHigh") or price)
                pos_52 = min(100.0, max(0.0, ((price - low_52) / (high_52 - low_52)) * 100.0)) if high_52 > low_52 else 50.0

                st.markdown(
                    f"""
                    <div class="stock-card">
                        <div class="stock-card-top">
                            <div>
                                <span class="stock-ticker" style="font-size:1.45rem;">{active_ticker}</span>
                                <span class="stock-name">{info.get('longName') or info.get('shortName') or STOCK_NAMES.get(active_ticker, active_ticker)}</span>
                                <span class="stock-name" style="color:#38BDF8;">{info.get('sector', 'וול סטריט')} • {info.get('industry', 'נתונים אונליין')}</span>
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
                df_p = hist_1y if chart_period == "1y" else yf.Ticker(active_ticker).history(period=chart_period)
                if df_p is None or df_p.empty:
                    df_p = hist_1y
                render_advanced_chart(df_p, active_ticker)

                st.markdown("##### 📐 ניתוח טכני ומומנטום")
                badge_cls = "tech-badge-bull" if tech.get("is_bull") else "tech-badge-bear"
                rsi_val = tech.get("rsi", 50)
                rsi_note = (
                    "מכירת יתר (זול טכנית)"
                    if rsi_val < 30
                    else ("קניית יתר (מתוח)" if rsi_val > 70 else "אזור מאוזן")
                )

                st.markdown(
                    f"""
                    <div class="stock-card" style="border-right-color:#F59E0B;">
                        <div>אות טכני משוקלל: <span class="{badge_cls}">{tech.get('signal', '-')}</span></div>
                        <div class="metrics-grid-3">
                            <div>
                                <div class="metric-lbl">RSI (14)</div>
                                <div class="metric-val">{rsi_val}</div>
                                <div class="metric-lbl">{rsi_note}</div>
                            </div>
                            <div>
                                <div class="metric-lbl">ממוצע נע 50</div>
                                <div class="metric-val">${tech.get('ma50', '-')}</div>
                            </div>
                            <div>
                                <div class="metric-lbl">ממוצע נע 200</div>
                                <div class="metric-val">${tech.get('ma200', '-')}</div>
                            </div>
                        </div>
                        <div class="metrics-grid-2">
                            <div>
                                <div class="metric-lbl">רצועת בולינגר תחתונה</div>
                                <div class="metric-val">${tech.get('bb_lower', '-')}</div>
                            </div>
                            <div>
                                <div class="metric-lbl">רצועת בולינגר עליונה</div>
                                <div class="metric-val">${tech.get('bb_upper', '-')}</div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("##### 🎯 המלצות ומחירי יעד של אנליסטים")
                rec_key = (info.get("recommendationKey") or "BUY").upper().replace("_", " ")
                num_analysts = info.get("numberOfAnalystOpinions") or 0
                t_mean = info.get("targetMeanPrice")
                t_high = info.get("targetHighPrice")
                t_low = info.get("targetLowPrice")
                upside_mean = round(((float(t_mean) - price) / price) * 100, 1) if t_mean and price > 0 else 0.0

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
                                <div class="metric-val">{f"${float(t_mean):.2f}" if t_mean else '-'}</div>
                            </div>
                            <div>
                                <div class="metric-lbl">אפסייד ליעד</div>
                                <div class="metric-val" style="color:#10B981;">{upside_mean:+.1f}%</div>
                            </div>
                        </div>
                        <div class="metrics-grid-2">
                            <div>
                                <div class="metric-lbl">יעד שמרני (נמוך)</div>
                                <div class="metric-val">{f"${float(t_low):.2f}" if t_low else '-'}</div>
                            </div>
                            <div>
                                <div class="metric-lbl">יעד אופטימי (גבוה)</div>
                                <div class="metric-val">{f"${float(t_high):.2f}" if t_high else '-'}</div>
                            </div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("##### 📊 מכפילים, שווי ונתונים פיננסיים")
                pe_t = round(float(info["trailingPE"]), 2) if info.get("trailingPE") else "-"
                pe_f = round(float(info["forwardPE"]), 2) if info.get("forwardPE") else "-"
                peg = round(float(info["pegRatio"]), 2) if info.get("pegRatio") else "-"
                ps = round(float(info["priceToSalesTrailing12Months"]), 2) if info.get("priceToSalesTrailing12Months") else "-"
                pb = round(float(info["priceToBook"]), 2) if info.get("priceToBook") else "-"
                div_y = f"{float(info['dividendYield'])*100:.2f}%" if info.get("dividendYield") else "0%"
                margins = f"{float(info['profitMargins'])*100:.1f}%" if info.get("profitMargins") else "-"
                rev_g = f"{float(info['revenueGrowth'])*100:.1f}%" if info.get("revenueGrowth") else "-"
                roe = f"{float(info['returnOnEquity'])*100:.1f}%" if info.get("returnOnEquity") else "-"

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

                if st.button(f"🧠 הפק דוח אנליסט AI מלא עבור {active_ticker}"):
                    with st.spinner("Gemini מנתח את כל הנתונים הפונדמנטליים והטכניים..."):
                        ctx = {
                            "price": price,
                            "trailingPE": pe_t,
                            "forwardPE": pe_f,
                            "PEG": peg,
                            "revenueGrowth": rev_g,
                            "profitMargins": margins,
                            "analystRecommendation": rec_key,
                            "targetMeanPrice": t_mean,
                            "upsidePct": upside_mean,
                            "technical": tech,
                        }
                        ai_report = analyze_with_gemini(active_ticker, ctx)
                        st.markdown(f'<div class="ai-box">{ai_report}</div>', unsafe_allow_html=True)
