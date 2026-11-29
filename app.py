import os
import json
import subprocess
import sys
from datetime import datetime
import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="דשבורד מניות AI | S&P 500 & Nasdaq 100",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Full RTL Hebrew & Dark Financial Terminal Styling
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700;800&display=swap');
    html, body, [class*="css"] {
        font-family: 'Heebo', sans-serif;
        direction: rtl;
        text-align: right;
    }
    .stApp {
        background-color: #0b0f19;
        color: #f1f5f9;
    }
    .metric-card {
        background: #111827;
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .rank-badge {
        background: linear-gradient(135deg, #2563eb, #1d4ed8);
        color: white;
        padding: 4px 12px;
        border-radius: 999px;
        font-weight: 800;
        font-size: 14px;
    }
    .buy-badge {
        background: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.35);
        padding: 3px 10px;
        border-radius: 8px;
        font-weight: 700;
        font-size: 13px;
    }
    div[data-testid="stSidebar"] {
        background-color: #0f172a;
        border-left: 1px solid #1e293b;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DATA_FILE = "daily_top10.json"


@st.cache_data(ttl=60)
def fetch_live_quote_and_history(ticker: str, period: str = "6mo"):
    """Fetches real-time quote (1-min cache) and historical OHLCV for interactive charting."""
    tk = yf.Ticker(ticker)
    hist = tk.history(period=period, interval="1d")
    fast = tk.fast_info
    live_price = float(fast.last_price) if getattr(fast, "last_price", None) else float(hist["Close"].iloc[-1])
    prev_close = float(fast.previous_close) if getattr(fast, "previous_close", None) else float(hist["Close"].iloc[-2])
    change_pct = ((live_price - prev_close) / prev_close) * 100 if prev_close else 0.0
    return live_price, change_pct, hist


def load_daily_top10():
    if not os.path.exists(DATA_FILE):
        return None
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def render_candlestick_chart(ticker: str, hist: pd.DataFrame, support: float, resistance: float):
    close = hist["Close"]
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Candlestick(
            x=hist.index,
            open=hist["Open"],
            high=hist["High"],
            low=hist["Low"],
            close=hist["Close"],
            name="מחיר",
            increasing_line_color="#10b981",
            decreasing_line_color="#ef4444",
        )
    )
    fig.add_trace(go.Scatter(x=hist.index, y=sma50, line=dict(color="#f59e0b", width=1.6), name="SMA 50"))
    fig.add_trace(go.Scatter(x=hist.index, y=sma200, line=dict(color="#a855f7", width=1.6), name="SMA 200"))

    fig.add_hline(y=support, line_dash="dash", line_color="#10b981", annotation_text=f"תמיכה ${support}")
    fig.add_hline(y=resistance, line_dash="dash", line_color="#ef4444", annotation_text=f"התנגדות ${resistance}")

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        height=440,
        margin=dict(l=20, r=20, t=30, b=20),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# --- SIDEBAR ---
with st.sidebar:
    st.title("📈 מערכת מניות AI")
    st.caption("סורק יומי: S&P 500 + Nasdaq 100")

    if st.button("🔄 הרץ סריקת שוק מלאה עכשיו", use_container_width=True, type="primary"):
        with st.spinner("סורק את כל מניות S&P 500 ו-Nasdaq 100, מחשב מכפילים היסטוריים ומנתח עם AI... (כ-2-3 דקות)"):
            subprocess.run([sys.executable, "screener.py"], check=False)
        st.success("הסריקה הושלמה!")
        st.rerun()

    if st.button("⚡ רענן שערים חיים", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    custom_ticker = st.text_input("בדיקת מניה חופשית (למשל NVDA, GOOGL):", "").upper().strip()
    chart_period = st.selectbox("טווח גרף", ["3mo", "6mo", "1y", "2y", "5y"], index=1)

    st.divider()
    api_status = "✅ מחובר" if os.getenv("GEMINI_API_KEY") else "⚠️ חסר מפתח בקובץ .env"
    st.caption(f"סטטוס מנוע AI (Gemini): {api_status}")


# --- MAIN VIEW ---
data = load_daily_top10()

if not data:
    st.warning("עדיין לא בוצעה סריקה יומית במחשב זה.")
    st.info("לחץ על הכפתור **'🔄 הרץ סריקת שוק מלאה עכשיו'** בתפריט הימני כדי לסרוק את כל מניות S&P 500 ו-Nasdaq 100 ולמצוא את 10 המניות במכפיל ההיסטורי הנמוך ביותר.")
    st.stop()

st.markdown(
    f"### 🏆 10 המניות בשפל המכפיל ההיסטורי (S&P 500 + Nasdaq 100) — מדורגות לפי פוטנציאל עלייה"
)
st.caption(
    f"עודכן לאחרונה: **{data.get('last_updated')}** | נסרקו **{data.get('universe_count')}** מניות | "
    f"שערים חיים מתעדכנים בזמן אמת"
)

top10 = data.get("top10", [])

# Live Top-10 Summary Table with real-time prices
rows = []
for item in top10:
    tkr = item["ticker"]
    try:
        live_p, chg, _ = fetch_live_quote_and_history(tkr, "1mo")
    except Exception:
        live_p, chg = item["technicals"]["price"], item["technicals"]["change_pct"]

    live_upside = ((item["target_price"] - live_p) / max(live_p, 0.01)) * 100.0
    rows.append({
        "דירוג": f"#{item['rank']}",
        "סימול": tkr,
        "חברה": item["name"],
        "שער חי ($)": round(live_p, 2),
        "שינוי יומי %": f"{chg:+.2f}%",
        "מכפיל נוכחי": item["current_pe"],
        "שפל 5 שנים": item["pe_min_5y"],
        "חציון 5 שנים": item["pe_median_5y"],
        "הנחה לממוצע %": f"{item['discount_to_median_pct']}%",
        "יעד אנליסטים ($)": item["target_price"],
        "אפסייד חי %": f"{live_upside:+.1f}%",
        "RSI (14)": item["technicals"]["rsi"],
        "המלצת AI": f"{item['ai_verdict']} ({item['ai_score']}/100)",
    })

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.divider()

# Detailed Drill-down Selector
selected_ticker = custom_ticker if custom_ticker else st.selectbox(
    "בחר מניה לניתוח טכני מעמיק והמלצות AI:",
    options=[x["ticker"] for x in top10],
    format_func=lambda t: next((f"#{x['rank']} | {x['ticker']} - {x['name']} (אפסייד {x['analyst_upside_pct']}%)" for x in top10 if x["ticker"] == t), t),
)

selected_item = next((x for x in top10 if x["ticker"] == selected_ticker), None)

try:
    live_price, change_pct, hist = fetch_live_quote_and_history(selected_ticker, chart_period)
except Exception as e:
    st.error(f"שגיאה בטעינת נתונים חיים עבור {selected_ticker}: {e}")
    st.stop()

col_header1, col_header2, col_header3, col_header4 = st.columns(4)
col_header1.metric("שער חי בזמן אמת", f"${live_price:,.2f}", f"{change_pct:+.2f}%")

if selected_item:
    live_upside = ((selected_item["target_price"] - live_price) / max(live_price, 0.01)) * 100.0
    col_header2.metric(
        "מכפיל נוכחי vs חציון 5Y",
        f"{selected_item['current_pe']}x",
        f"שפל 5Y: {selected_item['pe_min_5y']}x",
        delta_color="inverse",
    )
    col_header3.metric(
        "מחיר יעד אנליסטים",
        f"${selected_item['target_price']:,.2f}",
        f"{live_upside:+.1f}% אפסייד",
    )
    col_header4.metric(
        "RSI (14) טכני",
        f"{selected_item['technicals']['rsi']}",
        "מכירת יתר (אטרקטיבי)" if selected_item["technicals"]["rsi"] < 35 else "ניטרלי / מומנטום",
    )

left_col, right_col = st.columns([2, 1])

with left_col:
    supp = selected_item["technicals"]["support"] if selected_item else float(hist["Low"].tail(60).min())
    res = selected_item["technicals"]["resistance"] if selected_item else float(hist["High"].tail(60).max())
    st.plotly_chart(render_candlestick_chart(selected_ticker, hist, supp, res), use_container_width=True)

with right_col:
    if selected_item:
        st.markdown(
            f"""
            <div class="metric-card">
                <span class="rank-badge">מקום #{selected_item['rank']} בדירוג הפוטנציאל</span>
                <span class="buy-badge" style="margin-right: 8px;">{selected_item['ai_verdict']} ({selected_item['ai_score']}/100)</span>
                <h4 style="margin-top: 12px;">תזת השקעה והמלצות מהרשת</h4>
                <p style="font-size: 14px; line-height: 1.6; color: #cbd5e1;">{selected_item['ai_thesis']}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("**זרזים חיוביים:**")
        for c in selected_item.get("catalysts", []):
            st.markdown(f"- ✅ {c}")

        st.markdown("**סיכונים למעקב:**")
        for r in selected_item.get("risks", []):
            st.markdown(f"- ⚠️ {r}")

        if selected_item.get("news"):
            st.markdown("**כותרות אחרונות:**")
            for n in selected_item["news"][:3]:
                st.caption(f"📰 {n}")
    else:
        st.info(f"מציג גרף חי עבור {selected_ticker}. מניה זו אינה ברשימת ה-Top 10 היומית.")
