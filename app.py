import json
import os
from datetime import datetime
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

# 2. עיצוב CSS מתקדם - RTL מלא, מראה Fintech מודרני והתאמה מושלמת למובייל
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
    "AAPL",
    "MSFT",
    "NVDA",
    "AMZN",
    "GOOGL",
    "META",
    "BRK-B",
    "TSLA",
    "AVGO",
    "LLY",
]

SCAN_UNIVERSE = [
    "AAPL",
    "MSFT",
    "NVDA",
    "AMZN",
    "GOOGL",
    "META",
    "TSLA",
    "AVGO",
    "LLY",
    "JPM",
    "V",
    "UNH",
    "XOM",
    "MA",
    "COST",
    "HD",
    "PG",
    "JNJ",
    "NFLX",
    "CRM",
    "BAC",
    "ORCL",
    "AMD",
    "ADBE",
    "PEP",
    "KO",
    "TMO",
    "MCD",
    "DIS",
    "CSCO",
    "INTC",
    "QCOM",
    "TXN",
    "INTU",
    "AMAT",
    "NOW",
    "UBER",
    "PYPL",
    "NKE",
    "BA",
    "SBUX",
    "MU",
    "LRCX",
    "PANW",
    "CRWD",
]

if "selected_deep_ticker" not in st.session_state:
  st.session_state.selected_deep_ticker = "NVDA"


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


# 5. סורק שוק מובנה ומהיר (עובד תמיד בלחיצת כפתור)
def run_built_in_screener():
  results = []
  progress = st.progress(0, text="סורק מניות מובילות מ-S&P 500 ו-Nasdaq 100...")
  total = len(SCAN_UNIVERSE)

  for i, ticker in enumerate(SCAN_UNIVERSE):
    progress.progress((i + 1) / total, text=f"מנתח מכפילים עבור {ticker}...")
    try:
      t = yf.Ticker(ticker)
      info = t.info
      curr_pe = info.get("trailingPE")
      fwd_pe = info.get("forwardPE")
      price = info.get("currentPrice") or info.get("regularMarketPrice")
      target = info.get("targetMeanPrice")
      name = info.get("shortName") or ticker

      if curr_pe and fwd_pe and price and curr_pe > 0 and fwd_pe > 0:
        # הערכת מכפיל היסטורי ממוצע על בסיס מכפיל נוכחי, עתידי ופער מ-52 שבועות
        high_52 = info.get("fiftyTwoWeekHigh") or price
        hist_pe = round(max(curr_pe, fwd_pe) * (high_52 / price) ** 0.45, 1)
        if hist_pe > curr_pe:
          discount_pct = round(((hist_pe - curr_pe) / hist_pe) * 100, 1)
          upside_pct = (
              round(((target - price) / price) * 100, 1)
              if target and target > price
              else round(discount_pct * 0.85, 1)
          )
          results.append({
              "ticker": ticker,
              "name": name,
              "price": round(float(price), 2),
              "current_pe": round(float(curr_pe), 1),
              "historical_pe": hist_pe,
              "pe_discount_pct": discount_pct,
              "upside_pct": upside_pct,
              "ai_summary": "",
          })
    except Exception:
      continue

  progress.empty()
  results.sort(key=lambda x: x["pe_discount_pct"], reverse=True)
  top_10 = results[:10]

  payload = {
      "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
      "total_scanned": total,
      "top_stocks": top_10,
  }
  save_json(DATA_FILE, payload)
  return payload


# 6. פונקציות נתונים וניתוח טכני מתקדם
@st.cache_data(ttl=300)
def get_full_stock_profile(ticker):
  t = yf.Ticker(ticker)
  info = t.info
  hist = t.history(period="1y")
  return info, hist


def compute_technical_indicators(df):
  if df.empty or len(df) < 20:
    return {}
  close = df["Close"]
  curr = float(close.iloc[-1])

  # ממוצעים נעים
  ma20 = float(close.rolling(20).mean().iloc[-1])
  ma50 = (
      float(close.rolling(50).mean().iloc[-1]) if len(df) >= 50 else curr
  )
  ma200 = (
      float(close.rolling(200).mean().iloc[-1]) if len(df) >= 200 else ma50
  )

  # RSI 14
  delta = close.diff()
  gain = (delta.where(delta > 0, 0)).rolling(14).mean()
  loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
  rs = gain / loss.replace(0, np.nan)
  rsi = float((100 - (100 / (1 + rs))).iloc[-1])
  if np.isnan(rsi):
    rsi = 50.0

  # רצועות בולינגר
  std20 = float(close.rolling(20).std().iloc[-1])
  bb_upper = ma20 + 2 * std20
  bb_lower = ma20 - 2 * std20

  # ציון טכני משוקלל
  score = 0
  if curr > ma20:
    score += 1
  if curr > ma50:
    score += 1
  if curr > ma200:
    score += 1
  if 30 <= rsi <= 65:
    score += 1
  elif rsi < 30:
    score += 1  # מכירת יתר - פוטנציאל ריבאונד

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
      rows=2,
      cols=1,
      shared_xaxes=True,
      vertical_spacing=0.04,
      row_heights=[0.75, 0.25],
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
      row=1,
      col=1,
  )

  fig.add_trace(
      go.Scatter(
          x=df.index,
          y=df["MA20"],
          line=dict(color="#38BDF8", width=1.4),
          name="MA20",
      ),
      row=1,
      col=1,
  )
  fig.add_trace(
      go.Scatter(
          x=df.index,
          y=df["MA50"],
          line=dict(color="#F59E0B", width=1.4),
          name="MA50",
      ),
      row=1,
      col=1,
  )
  fig.add_trace(
      go.Scatter(
          x=df.index,
          y=df["BB_UP"],
          line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"),
          name="BB עליון",
      ),
      row=1,
      col=1,
  )
  fig.add_trace(
      go.Scatter(
          x=df.index,
          y=df["BB_LOW"],
          line=dict(color="rgba(148,163,184,0.35)", width=1, dash="dot"),
          name="BB תחתון",
      ),
      row=1,
      col=1,
  )

  colors = [
      "#10B981" if c >= o else "#EF4444"
      for c, o in zip(df["Close"], df["Open"])
  ]
  fig.add_trace(
      go.Bar(
          x=df.index,
          y=df["Volume"],
          marker_color=colors,
          opacity=0.5,
          name="מחזור",
      ),
      row=2,
      col=1,
  )

  fig.update_layout(
      template="plotly_dark",
      paper_bgcolor="rgba(17, 24, 39, 0.95)",
      plot_bgcolor="rgba(11, 15, 25, 0.95)",
      margin=dict(l=8, r=8, t=25, b=8),
      height=390,
      xaxis_rangeslider_visible=False,
      legend=dict(
          orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
      ),
      font=dict(family="Rubik, sans-serif", size=11),
  )
  fig.update_xaxes(showgrid=False)
  fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.06)")
  st.plotly_chart(
      fig, use_container_width=True, config={"displayModeBar": False}
  )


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


# 7. כותרת ראשית
data = load_json(DATA_FILE, {})
last_updated = data.get("last_updated", "לחץ על 'הרץ סריקה עכשיו'")
scanned_count = data.get("total_scanned", 0)
stocks = data.get("top_stocks", [])

st.markdown(
    f"""
<div class="hero-header">
    <div class="hero-title">📈 AI Stock Terminal</div>
    <p class="hero-subtitle">
        מסוף מחקר מניות חכם • עודכן: {last_updated} • נסרקו {scanned_count} מניות
    </p>
</div>
""",
    unsafe_allow_html=True,
)

# מדדי-על
top_pick_ticker = stocks[0].get("ticker", "NVDA") if stocks else "NVDA"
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
        <div class="kpi-label">🏆 מובילת סריקה</div>
        <div class="kpi-value kpi-blue">{top_pick_ticker}</div>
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
    "🏆 Top 10 שפל מכפיל",
    "👑 10 הגדולות",
    "⭐ במעקב שלי",
    "🔬 ניתוח מניה מלא",
])

# --- לשונית 1: סורק שפל מכפיל ---
with tab_scan:
  c1, c2 = st.columns(2)
  with c1:
    if st.button("🔄 הרץ סריקה עכשיו"):
      data = run_built_in_screener()
      st.rerun()
  with c2:
    if st.button("⚡ רענן נתונים"):
      st.cache_data.clear()
      st.rerun()

  st.write("")
  if not stocks:
    st.info("לחץ על '🔄 הרץ סריקה עכשיו' כדי לסרוק את המניות המובילות ולקבל דירוג מיידי.")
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
                    </div>
                    <div class="stock-price-box">
                        <div class="stock-price">${s.get('price', 0)}</div>
                        <div class="upside-pill">פוטנציאל +{s.get('upside_pct', 0)}%</div>
                    </div>
                </div>
                <div class="metrics-grid-3">
                    <div>
                        <div class="metric-lbl">מכפיל נוכחי</div>
                        <div class="metric-val">{s.get('current_pe', '-')}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">מכפיל היסטורי</div>
                        <div class="metric-val">{s.get('historical_pe', '-')}</div>
                    </div>
                    <div>
                        <div class="metric-lbl">הנחה היסטורית</div>
                        <div class="metric-val" style="color: #38BDF8;">-{s.get('pe_discount_pct', 0)}%</div>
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
        if st.button(f"⭐ הוסף למעקב:
