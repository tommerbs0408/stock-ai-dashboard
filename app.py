import streamlit as st
import pandas as pd
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import json
import os
from datetime import datetime
import google.generativeai as genai

# 1. הגדרות עמוד בסיסיות
st.set_page_config(
    page_title="AI Stock Radar",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# 2. עיצוב CSS מתקדם - RTL מלא, מראה Fintech מודרני והתאמה מושלמת למובייל
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Rubik:wght@300;400;500;600;700&display=swap');

    /* יישור כללי לימין ופונט מודרני */
    html, body, [class*="css"], .stApp {
        font-family: 'Rubik', sans-serif !important;
        direction: rtl;
        text-align: right;
        background-color: #0B0F19;
        color: #F3F4F6;
    }

    /* הסתרת אלמנטים מיושנים של Streamlit */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {background: transparent !important;}
    .stDeployButton {display: none !important;}

    /* צמצום שוליים למסך פלאפון */
    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 2rem !important;
        padding-left: 0.8rem !important;
        padding-right: 0.8rem !important;
        max-width: 1100px;
    }

    /* באנר כותרת ראשי */
    .hero-header {
        background: linear-gradient(135deg, #131B2E 0%, #1E293B 100%);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 18px;
        padding: 18px 20px;
        margin-bottom: 16px;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
    }
    .hero-title {
        font-size: 1.55rem;
        font-weight: 700;
        background: linear-gradient(90deg, #38BDF8, #818CF8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0 0 6px 0;
    }
    .hero-subtitle {
        font-size: 0.85rem;
        color: #94A3B8;
        margin: 0;
    }

    /* כרטיסיות מדדי על (KPI) */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 10px;
        margin-bottom: 18px;
    }
    .kpi-card {
        background: #111827;
        border: 1px solid #1F2937;
        border-radius: 14px;
        padding: 12px 10px;
        text-align: center;
    }
    .kpi-label {
        font-size: 0.72rem;
        color: #9CA3AF;
        margin-bottom: 4px;
    }
    .kpi-value {
        font-size: 1.15rem;
        font-weight: 700;
        color: #F9FAFB;
    }
    .kpi-green { color: #10B981; }
    .kpi-blue { color: #38BDF8; }

    /* כרטיסיית מניה מודרנית */
    .stock-card {
        background: linear-gradient(145deg, #111827 0%, #161F33 100%);
        border: 1px solid #1E293B;
        border-right: 4px solid #38BDF8;
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 12px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25);
        transition: transform 0.2s ease;
    }
    .stock-card-top {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .stock-rank-badge {
        background: rgba(56, 189, 248, 0.15);
        color: #38BDF8;
        border: 1px solid rgba(56, 189, 248, 0.4);
        font-weight: 700;
        font-size: 0.85rem;
        padding: 3px 10px;
        border-radius: 999px;
    }
    .stock-ticker {
        font-size: 1.25rem;
        font-weight: 700;
        color: #FFFFFF;
        margin-right: 8px;
        letter-spacing: 0.5px;
    }
    .stock-name {
        font-size: 0.82rem;
        color: #94A3B8;
        display: block;
        margin-top: 2px;
    }
    .stock-price-box {
        text-align: left;
        direction: ltr;
    }
    .stock-price {
        font-size: 1.2rem;
        font-weight: 700;
        color: #F8FAFC;
    }
    .upside-pill {
        display: inline-block;
        background: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        font-size: 0.78rem;
        font-weight: 600;
        padding: 2px 8px;
        border-radius: 8px;
        margin-top: 3px;
    }

    /* שורת נתוני מכפילים בתוך הכרטיסייה */
    .stock-metrics-row {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        background: rgba(11, 15, 25, 0.6);
        border-radius: 12px;
        padding: 10px;
        margin-top: 10px;
        text-align: center;
    }
    .metric-item-label {
        font-size: 0.7rem;
        color: #64748B;
    }
    .metric-item-val {
        font-size: 0.92rem;
        font-weight: 600;
        color: #E2E8F0;
        margin-top: 2px;
    }

    /* תיבת תובנת AI */
    .ai-box {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.12) 0%, rgba(56, 189, 248, 0.08) 100%);
        border: 1px solid rgba(129, 140, 248, 0.3);
        border-radius: 14px;
        padding: 15px;
        margin-top: 12px;
        line-height: 1.65;
        font-size: 0.92rem;
    }

    /* התאמת לשוניות (Tabs) לימין */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #111827;
        padding: 6px;
        border-radius: 14px;
        border: 1px solid #1F2937;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        padding: 8px 14px;
        color: #9CA3AF;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background-color: #1E293B !important;
        color: #38BDF8 !important;
        font-weight: 600;
    }

    /* כפתורים מעוצבים */
    .stButton > button {
        width: 100%;
        border-radius: 12px;
        font-weight: 600;
        border: 1px solid rgba(56, 189, 248, 0.3);
        background: linear-gradient(90deg, #0284C7, #2563EB);
        color: white;
        padding: 0.55rem 1rem;
        transition: all 0.2s;
    }
    .stButton > button:hover {
        opacity: 0.92;
        border-color: #38BDF8;
    }

    /* יישור תיבות בחירה וטקסט לימין */
    .stSelectbox, .stTextInput {
        direction: rtl;
        text-align: right;
    }
</style>
""", unsafe_allow_html=True)

# 3. חיבור למנוע Gemini AI
api_key = st.secrets.get("GEMINI_API_KEY") or os.environ.get("GEMINI_API_KEY")
ai_connected = False
if api_key:
    try:
        genai.configure(api_key=api_key)
        ai_connected = True
    except Exception:
        ai_connected = False

# 4. טעינת נתוני הסריקה
DATA_FILE = "scan_results.json"

def load_scan_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None

@st.cache_data(ttl=300)
def get_live_price(ticker):
    try:
        stock = yf.Ticker(ticker)
        hist = stock.history(period="2d")
        if not hist.empty:
            curr = float(hist["Close"].iloc[-1])
            prev = float(hist["Close"].iloc[0]) if len(hist) > 1 else curr
            chg = ((curr - prev) / prev) * 100 if prev else 0.0
            return round(curr, 2), round(chg, 2)
    except Exception:
        pass
    return None, 0.0

@st.cache_data(ttl=600)
def get_stock_chart_data(ticker, period="6mo"):
    stock = yf.Ticker(ticker)
    df = stock.history(period=period)
    if not df.empty:
        df["MA20"] = df["Close"].rolling(20).mean()
        df["MA50"] = df["Close"].rolling(50).mean()
    return df

def render_plotly_chart(df, ticker):
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.75, 0.25]
    )
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["Open"], high=df["High"],
        low=df["Low"], close=df["Close"],
        name="מחיר",
        increasing_line_color="#10B981",
        decreasing_line_color="#EF4444"
    ), row=1, col=1)

    if "MA20" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MA20"],
            line=dict(color="#38BDF8", width=1.5),
            name="ממוצע 20"
        ), row=1, col=1)

    if "MA50" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MA50"],
            line=dict(color="#F59E0B", width=1.5),
            name="ממוצע 50"
        ), row=1, col=1)

    colors = ["#10B981" if c >= o else "#EF4444" for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(go.Bar(
        x=df.index, y=df["Volume"],
        marker_color=colors,
        opacity=0.5,
        name="מחזור"
    ), row=2, col=1)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(17, 24, 39, 0.9)",
        plot_bgcolor="rgba(11, 15, 25, 0.9)",
        margin=dict(l=10, r=10, t=25, b=10),
        height=390,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        font=dict(family="Rubik, sans-serif", size=11)
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.06)")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

def analyze_with_gemini(ticker, info_summary):
    if not ai_connected:
        return "⚠️ מפתח Gemini API לא מוגדר ב-Secrets."
    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        prompt = f"""
        אתה אנליסט השקעות בכיר בוול סטריט. נתח בקצרה ובצורה חדה בעברית את המניה {ticker} עבור משקיע פרטי.
        נתונים עדכניים: {info_summary}
        החזר 3 נקודות קצרות וברורות עם אימוג'ים:
        1. 💎 **תמחור ומכפיל:** האם הירידה במכפיל מוצדקת או שזו הזדמנות קנייה?
        2. ⚠️ **סיכון מרכזי:** מה האיום העיקרי על החברה כרגע?
        3. 🎯 **שורה תחתונה:** טווח יעד/אסטרטגיית כניסה מומלצת.
        """
        resp = model.generate_content(prompt)
        return resp.text
    except Exception as e:
        return f"שגיאה בניתוח AI: {e}"

# 5. כותרת ראשית מודרנית
data = load_scan_data()
last_updated = data.get("last_updated", "לא ידוע") if data else "ממתין לסריקה"
scanned_count = data.get("total_scanned", 0) if data else 0
stocks = data.get("top_stocks", []) if data else []

st.markdown(f"""
<div class="hero-header">
    <div class="hero-title">📈 AI Stock Radar</div>
    <p class="hero-subtitle">
        סורק S&P 500 + Nasdaq 100 בשפל מכפיל היסטורי • עודכן: {last_updated} • נסרקו {scanned_count} מניות
    </p>
</div>
""", unsafe_allow_html=True)

# 6. מדדי-על (KPIs) בראש המסך
if stocks:
    top_pick = stocks[0]
    avg_upside = sum(float(s.get("upside_pct", 0)) for s in stocks) / len(stocks)
    ai_status_txt = "מחובר 🟢" if ai_connected else "מנותק 🔴"

    st.markdown(f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-label">🏆 מניה מובילה</div>
            <div class="kpi-value kpi-blue">{top_pick.get('ticker', '-')}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">🚀 אפסייד ממוצע</div>
            <div class="kpi-value kpi-green">+{avg_upside:.1f}%</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-label">🧠 מנוע AI</div>
            <div class="kpi-value" style="font-size: 0.95rem;">{ai_status_txt}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

# 7. ניווט מודרני בלשוניות (Tabs) מותאם לאצבע
tab1, tab2, tab3 = st.tabs(["🏆 דירוג Top 10", "📊 גרף וניתוח עומק", "🔍 בדיקת מניה"])

with tab1:
    col_btn1, col_btn2 = st.columns(2)
    with col_btn1:
        if st.button("⚡ רענן שערים חיים"):
            st.cache_data.clear()
            st.rerun()
    with col_btn2:
        if st.button("🔄 הרץ סריקה מחדש"):
            with st.spinner("מריץ סריקת שוק מלאה..."):
                try:
                    import screener
                    screener.run_screener()
                    st.cache_data.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"שגיאה בהרצה: {e}")

    st.write("")

    if not stocks:
        st.info("אין עדיין תוצאות סריקה. לחץ על 'הרץ סריקה מחדש' למעלה.")
    else:
        for idx, s in enumerate(stocks, start=1):
            ticker = s.get("ticker", "")
            name = s.get("name", ticker)
            live_p, day_chg = get_live_price(ticker)
            price_display = f"${live_p}" if live_p else f"${s.get('price', 0)}"
            chg_color = "#10B981" if day_chg >= 0 else "#EF4444"
            chg_sign = "+" if day_chg >= 0 else ""

            curr_pe = s.get("current_pe", "-")
            hist_pe = s.get("historical_pe", "-")
            discount = s.get("pe_discount_pct", 0)
            upside = s.get("upside_pct", 0)
            ai_note = s.get("ai_summary", "")

            st.markdown(f"""
            <div class="stock-card">
                <div class="stock-card-top">
                    <div>
                        <span class="stock-rank-badge">#{idx}</span>
                        <span class="stock-ticker">{ticker}</span>
                        <span class="stock-name">{name}</span>
                    </div>
                    <div class="stock-price-box">
                        <div class="stock-price">{price_display}</div>
                        <div style="font-size: 0.78rem; color: {chg_color}; font-weight: 600;">
                            {chg_sign}{day_chg}% היום
                        </div>
                        <div class="upside-pill">פוטנציאל +{upside}%</div>
                    </div>
                </div>
                <div class="stock-metrics-row">
                    <div>
                        <div class="metric-item-label">מכפיל נוכחי</div>
                        <div class="metric-item-val">{curr_pe}</div>
                    </div>
                    <div>
                        <div class="metric-item-label">מכפיל היסטורי</div>
                        <div class="metric-item-val">{hist_pe}</div>
                    </div>
                    <div>
                        <div class="metric-item-label">הנחה היסטורית</div>
                        <div class="metric-item-val" style="color: #38BDF8;">-{discount}%</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            if ai_note:
                with st.expander(f"🧠 קרא תובנת AI על {ticker}"):
                    st.markdown(f'<div class="ai-box">{ai_note}</div>', unsafe_allow_html=True)

with tab2:
    if stocks:
        tickers_list = [s.get("ticker") for s in stocks]
        c1, c2 = st.columns([2, 1])
        with c1:
            selected_ticker = st.selectbox("בחר מניה מהדירוג:", tickers_list)
        with c2:
            period = st.selectbox("טווח זמן:", ["1mo", "3mo", "6mo", "1y", "2y"], index=2)

        df_chart = get_stock_chart_data(selected_ticker, period)
        if not df_chart.empty:
            render_plotly_chart(df_chart, selected_ticker)

        selected_obj = next((item for item in stocks if item["ticker"] == selected_ticker), {})
        if selected_obj.get("ai_summary"):
            st.markdown(f"""
            <div class="ai-box">
                <strong>🧠 סיכום אנליסט AI עבור {selected_ticker}:</strong><br><br>
                {selected_obj.get("ai_summary")}
            </div>
            """, unsafe_allow_html=True)

        if st.button(f"✨ הפק ניתוח AI מעודכן ל-{selected_ticker}"):
            with st.spinner("מנתח נתונים עם Gemini..."):
                analysis = analyze_with_gemini(selected_ticker, str(selected_obj))
                st.markdown(f'<div class="ai-box">{analysis}</div>', unsafe_allow_html=True)
    else:
        st.info("הרץ סריקה כדי לצפות בגרפים של המניות המובילות.")

with tab3:
    st.markdown("##### 🔍 בדיקת כל מניה בוול סטריט בזמן אמת")
    custom_ticker = st.text_input("הקלד סימול מניה (למשל: NVDA, GOOGL, META, MCD):").strip().upper()
    custom_period = st.selectbox("טווח גרף:", ["1mo", "3mo", "6mo", "1y", "5y"], index=2, key="custom_p")

    if custom_ticker:
        with st.spinner(f"מושך נתונים חיים עבור {custom_ticker}..."):
            df_custom = get_stock_chart_data(custom_ticker, custom_period)
            if df_custom.empty:
                st.error("לא נמצאו נתונים עבור הסימול הזה. ודא שהסימול באנגלית תקין.")
            else:
                live_p, day_chg = get_live_price(custom_ticker)
                st.markdown(f"""
                <div class="stock-card">
                    <div class="stock-card-top">
                        <div>
                            <span class="stock-ticker">{custom_ticker}</span>
                            <span class="stock-name">נתוני מסחר חיים</span>
                        </div>
                        <div class="stock-price-box">
                            <div class="stock-price">${live_p}</div>
                            <div class="upside-pill">{day_chg:+.2f}% היום</div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                render_plotly_chart(df_custom, custom_ticker)

                if st.button(f"🧠 נתח את {custom_ticker} עם Gemini AI"):
                    with st.spinner("מבצע ניתוח פונדמנטלי וטכני..."):
                        info = yf.Ticker(custom_ticker).info
                        summary = {
                            "price": live_p,
                            "trailingPE": info.get("trailingPE"),
                            "forwardPE": info.get("forwardPE"),
                            "52wHigh": info.get("fiftyTwoWeekHigh"),
                            "52wLow": info.get("fiftyTwoWeekLow"),
                            "sector": info.get("sector")
                        }
                        res = analyze_with_gemini(custom_ticker, str(summary))
                        st.markdown(f'<div class="ai-box">{res}</div>', unsafe_allow_html=True)
