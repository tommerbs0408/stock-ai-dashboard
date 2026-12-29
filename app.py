# -*- coding: utf-8 -*-
"""
קיימא השקעות וניתוחים — גרסה 11
================================
דשבורד מניות בעברית (RTL), כהה וידידותי, בסגנון Investing.com / TradingView.

עקרון מנחה: **אין נתונים מומצאים**. כל מספר מגיע מ-Yahoo Finance (yfinance)
או מחושב באופן שקוף מהיסטוריית מחירים אמיתית. נתון חסר מוצג כ-"—".

מה חדש בגרסה 11:
- ניווט ראשי משלנו בראש הדף (segmented control + session_state) במקום
  st.tabs: קריא בניגודיות גבוהה, בלי חיתוך בקצוות בטלפון, ניסיון sticky.
- תיקון HTML גולמי גלוי בשורת הציון הטכני ובפירוק הציון בניתוח מניה.
- שורת סטטוס קצרה שנכנסת בשורה אחת בטלפון.
(גרסה 10: סריקה יומית אוטומטית, פתיחה קצרה, כרטיסים נקיים, מיון/סינון.)

הרצה מקומית:  streamlit run app.py
מפתח Gemini (אופציונלי): st.secrets["GEMINI_API_KEY"] או משתנה סביבה.
"""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time as dtime, timezone
from pathlib import Path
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
NY_TZ = ZoneInfo("America/New_York")
MISSING = "—"
DISCLAIMER = (
    "אין זו המלצת השקעה. הנתונים מ-Yahoo Finance ועלולים להיות מעוכבים "
    "או שגויים. הציונים והאותות מחושבים אוטומטית ואינם תחליף לייעוץ מקצועי."
)

# ---------------------------------------------------------------------------
# 1. הגדרות עמוד ועיצוב — כהה מהציור הראשון, ניגודיות AA, RTL מלא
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
    @import url('https://fonts.googleapis.com/css2?family=Heebo:wght@300;400;500;600;700;800&display=swap');

    :root {
        --bg: #0B1220; --surface: #111A2E; --surface2: #16223C;
        --border: #24314F; --text: #F1F5F9; --muted: #B6C2D9;
        --accent: #38BDF8; --accent-dark: #0284C7;
        --green: #34D399; --red: #F87171; --amber: #FBBF24;
    }
    html, body, .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stHeader"], [data-testid="stToolbar"] {
        background-color: var(--bg) !important;
        color: var(--text) !important;
        font-family: 'Heebo', sans-serif !important;
    }
    .stApp { direction: rtl; text-align: right; }
    .block-container {
        padding: 3.4rem 1.4rem 3rem !important;
        max-width: 1400px !important;
        line-height: 1.65;
    }
    #MainMenu, footer, .stDeployButton { visibility: hidden; display: none !important; }
    header[data-testid="stHeader"] { background: transparent !important; }
    p, li, span, div, label { font-family: 'Heebo', sans-serif; }
    a { color: var(--accent) !important; }
    h1, h2, h3, h4 { color: var(--text) !important; text-align: right; }

    /* ---------- כותרת וצ'יפים ---------- */
    .topbar { text-align: right; margin: 0 0 8px; }
    .topbar-title {
        font-size: 1.28rem; font-weight: 800; margin: 0; line-height: 1.35;
        color: var(--text); text-align: right; letter-spacing: .2px;
    }
    .topbar-title .brand { color: var(--accent); }
    .status-line { font-size: .86rem; color: var(--muted); margin: 2px 0 0;
        text-align: right; line-height: 1.5; white-space: nowrap;
        overflow: hidden; text-overflow: ellipsis; }
    .status-line .dot { display:inline-block; width:8px; height:8px;
        border-radius:50%; margin-left:6px; vertical-align: middle; }
    .score-why { font-size: .86rem; color: var(--muted); margin-top: 6px;
        line-height: 1.55; }
    .chips { display: flex; flex-wrap: wrap; gap: 8px; }
    .chip {
        background: rgba(56,189,248,.10); border: 1px solid rgba(56,189,248,.35);
        color: #E0F2FE; border-radius: 999px; padding: 4px 12px;
        font-size: .82rem; font-weight: 500; white-space: nowrap;
    }
    .chip.open  { background: rgba(52,211,153,.12); border-color: rgba(52,211,153,.45); color: #A7F3D0; }
    .chip.closed{ background: rgba(251,191,36,.10); border-color: rgba(251,191,36,.45); color: #FDE68A; }
    .chip .dot { display:inline-block; width:8px; height:8px; border-radius:50%;
        margin-left:6px; vertical-align: middle; }
    .dot-green { background: var(--green); } .dot-amber { background: var(--amber); }

    /* ---------- כרטיסי מדדים ומניות ---------- */
    .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
        gap: 10px; margin: 6px 0 16px; }
    .kpi-card {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: 14px; padding: 13px 14px; text-align: right;
    }
    .kpi-label { font-size: .8rem; color: var(--muted); margin-bottom: 3px; font-weight: 500; }
    .kpi-value { font-size: 1.22rem; font-weight: 700; color: var(--text); line-height: 1.3; }
    .kpi-sub { font-size: .82rem; margin-top: 3px; color: var(--muted); }
    .kpi-note { font-size: .74rem; color: var(--muted); margin-top: 5px; line-height: 1.45; }
    .stock-card {
        background: var(--surface); border: 1px solid var(--border);
        border-radius: 16px; padding: 16px 18px; margin-bottom: 8px;
    }
    .stock-head { display:flex; justify-content:space-between; align-items:flex-start;
        flex-wrap:wrap; gap:10px; }
    .ticker { font-size: 1.15rem; font-weight: 800; color: var(--text); }
    .company { color: var(--muted); font-size: .92rem; }
    .sector { color: var(--muted); font-size: .8rem; }
    .price-block { text-align: left; }
    .price { font-size: 1.15rem; font-weight: 700; }
    .metrics { margin-top: 10px; font-size: .93rem; line-height: 2; color: var(--text); }
    .metrics .k { color: var(--muted); }
    .pos { color: var(--green) !important; font-weight: 600; }
    .neg { color: var(--red) !important; font-weight: 600; }
    .warn { color: var(--amber) !important; font-weight: 600; }
    .muted { color: var(--muted) !important; }
    .ltr { direction: ltr; unicode-bidi: isolate; display: inline-block; }
    .score-badge { display:inline-block; border-radius:8px; padding:1px 9px;
        font-weight:700; font-size:.85rem; border:1px solid var(--border);
        background: var(--surface2); }
    .rank { font-size: .85rem; color: var(--accent); font-weight: 700; margin: 14px 2px 4px; }

    /* ---------- מצב ריק מעוצב ---------- */
    .empty-state {
        background: var(--surface); border: 1.5px dashed var(--border);
        border-radius: 16px; padding: 28px 22px; text-align: center;
        color: var(--muted); margin: 12px 0;
    }
    .empty-state .big { font-size: 1.08rem; color: var(--text); font-weight: 600; margin-bottom: 6px; }
    .empty-state p { margin: 4px 0; font-size: .93rem; }

    /* ---------- מדריך ממוספר (HTML, לא רשימת markdown ב-RTL) ---------- */
    .guide-item { display:flex; gap:12px; align-items:flex-start; padding:7px 2px; }
    .guide-num {
        flex: 0 0 26px; width:26px; height:26px; border-radius:50%;
        background: var(--accent-dark); color:#fff; font-weight:700;
        display:flex; align-items:center; justify-content:center; font-size:.85rem;
        margin-top: 2px;
    }
    .guide-text { font-size: .95rem; line-height: 1.6; color: var(--text); }
    .guide-text .muted { font-size: .88rem; }

    .tab-intro { font-size: 1rem; color: var(--text); margin: 4px 0 10px; line-height: 1.6; }
    .section-title { font-size: 1.12rem; font-weight: 700; margin: 22px 0 8px; color: var(--text); }
    .disclaimer { font-size: .8rem; color: var(--muted); border-top: 1px solid var(--border);
        padding-top: 12px; margin-top: 26px; line-height: 1.7; text-align: right; }
    .scroll-hint { display: none; font-size: .8rem; color: var(--muted); margin: 2px 0 6px; }

    /* ---------- כפתורים: רגיל / ראשי / מושבת / ריחוף ---------- */
    .stButton > button, .stDownloadButton > button {
        background: var(--surface2) !important; color: var(--text) !important;
        border: 1px solid var(--border) !important; border-radius: 11px !important;
        font-family: 'Heebo', sans-serif !important; font-weight: 600 !important;
        font-size: .95rem !important; padding: .55rem 1rem !important;
        min-height: 44px; transition: background .15s, border-color .15s;
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: #1E2E52 !important; border-color: var(--accent) !important;
        color: #fff !important;
    }
    .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
        background: var(--accent-dark) !important; color: #FFFFFF !important;
        border: 1px solid var(--accent) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: #0369A1 !important; color: #FFFFFF !important;
    }
    .stButton > button:disabled, .stDownloadButton > button:disabled {
        background: #1A2742 !important; color: #8FA3C4 !important;
        border-color: var(--border) !important; opacity: 1 !important;
        cursor: not-allowed;
    }
    .stButton > button:focus-visible, .stDownloadButton > button:focus-visible {
        outline: 2px solid var(--accent) !important; outline-offset: 2px;
    }

    /* ---------- שדות קלט ובחירה ---------- */
    .stTextInput input, .stNumberInput input, .stTextArea textarea {
        background: var(--surface) !important; color: var(--text) !important;
        border: 1px solid var(--border) !important; border-radius: 11px !important;
        font-family: 'Heebo', sans-serif !important; min-height: 44px;
        caret-color: var(--accent);
    }
    .stTextInput input::placeholder { color: #7E8FAD !important; }
    .stTextInput input:focus, .stNumberInput input:focus {
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px rgba(56,189,248,.35) !important;
    }
    .stSelectbox div[data-baseweb="select"] > div,
    .stMultiSelect div[data-baseweb="select"] > div {
        background: var(--surface) !important; color: var(--text) !important;
        border: 1px solid var(--border) !important; border-radius: 11px !important;
        min-height: 44px; font-family: 'Heebo', sans-serif !important;
    }
    .stSelectbox div[data-baseweb="select"] span,
    .stMultiSelect div[data-baseweb="select"] span { color: var(--text) !important; }
    .stSelectbox svg, .stMultiSelect svg { fill: var(--muted) !important; }
    /* תפריט נפתח של בחירה */
    div[data-baseweb="popover"], div[data-baseweb="popover"] > div,
    ul[data-baseweb="menu"], div[data-baseweb="menu"] {
        background: var(--surface2) !important; color: var(--text) !important;
        border: 1px solid var(--border) !important;
    }
    li[data-baseweb="menu-item"], div[data-baseweb="menu-item"] {
        background: var(--surface2) !important; color: var(--text) !important;
        font-family: 'Heebo', sans-serif !important;
    }
    li[data-baseweb="menu-item"]:hover, div[data-baseweb="menu-item"]:hover {
        background: #22345E !important;
    }
    /* תגיות בבחירה מרובה */
    .stMultiSelect span[data-baseweb="tag"] {
        background: var(--accent-dark) !important; color: #fff !important;
    }
    /* תוויות שדות */
    .stTextInput label, .stNumberInput label, .stSelectbox label,
    .stMultiSelect label, .stSlider label, .stCheckbox label,
    .stRadio label, [data-testid="stWidgetLabel"] p {
        color: var(--text) !important; font-weight: 500 !important;
        font-size: .93rem !important;
    }
    /* סליידר */
    .stSlider [data-baseweb="slider"] div[role="slider"] {
        background: var(--accent) !important; border-color: var(--accent) !important;
    }
    .stSlider [data-testid="stTickBar"] { color: var(--muted) !important; }
    /* רדיו וצ'קבוקס */
    .stRadio div[role="radiogroup"] label, .stCheckbox label { color: var(--text) !important; }

    /* ---------- ניווט ראשי (שלנו, לא st.tabs) ---------- */
    .st-key-main_nav_wrap {
        position: sticky; top: 3.0rem; z-index: 999;
        background: var(--bg) !important;
        padding: 8px 0 10px; margin: 4px 0 6px;
        border-bottom: 2px solid var(--border);
    }
    /* segmented control: גלילה אופקית נוחה, בלי חיתוך של הראשון/האחרון */
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] {
        overflow-x: auto; overflow-y: hidden;
        -webkit-overflow-scrolling: touch; scrollbar-width: thin;
        padding: 2px;
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] > div {
        flex-wrap: nowrap !important; width: max-content; min-width: 100%;
        gap: 6px !important; background: transparent !important;
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button {
        background: var(--surface2) !important; color: #F1F5F9 !important;
        border: 1px solid #3B4F7A !important; border-radius: 999px !important;
        padding: 10px 16px !important; font-size: .98rem !important;
        font-weight: 700 !important; white-space: nowrap !important;
        flex: 0 0 auto !important; min-height: 46px;
        font-family: 'Heebo', sans-serif !important;
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button p {
        color: inherit !important; font-size: .98rem !important; font-weight: 700 !important;
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button:hover {
        background: #1E2E52 !important; color: #fff !important;
        border-color: var(--accent) !important;
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button[aria-checked="true"],
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button[aria-pressed="true"] {
        background: var(--accent-dark) !important; color: #FFFFFF !important;
        border-color: var(--accent) !important;
        box-shadow: 0 0 0 2px rgba(56,189,248,.45);
    }
    .st-key-main_nav_wrap [data-testid="stButtonGroup"] button:focus-visible {
        outline: 2px solid var(--accent) !important; outline-offset: 2px;
    }
    /* נפילה לרדיו אופקי אם אין segmented control בגרסת Streamlit */
    .st-key-main_nav_wrap .stRadio div[role="radiogroup"] {
        flex-wrap: wrap; gap: 6px;
    }
    .st-key-main_nav_wrap .stRadio div[role="radiogroup"] label {
        background: var(--surface2) !important; color: #F1F5F9 !important;
        border: 1px solid #3B4F7A; border-radius: 999px;
        padding: 9px 15px; font-weight: 700; min-height: 44px;
        display: inline-flex; align-items: center;
    }
    .st-key-main_nav_wrap .stRadio div[role="radiogroup"] label:has(input:checked) {
        background: var(--accent-dark) !important; color: #fff !important;
        border-color: var(--accent);
    }

    /* ---------- אקספנדר, התראות, טבלאות, התקדמות ---------- */
    [data-testid="stExpander"] {
        background: var(--surface) !important; border: 1px solid var(--border) !important;
        border-radius: 12px !important; margin: 10px 0;
    }
    [data-testid="stExpander"] summary {
        color: var(--text) !important; font-weight: 600; padding: 10px 14px;
        font-family: 'Heebo', sans-serif !important;
    }
    [data-testid="stExpander"] summary:hover { color: var(--accent) !important; }
    [data-testid="stAlert"] {
        background: #12263F !important; color: var(--text) !important;
        border: 1px solid rgba(56,189,248,.4) !important; border-radius: 12px !important;
        text-align: right;
    }
    [data-testid="stAlert"] p { color: var(--text) !important; }
    [data-testid="stDataFrame"] {
        background: var(--surface) !important; border: 1px solid var(--border);
        border-radius: 12px; overflow: hidden;
    }
    [data-testid="stProgress"] > div > div {
        background: var(--accent) !important; border-radius: 999px;
    }
    [data-testid="stProgress"] { direction: rtl; }
    [data-testid="stCaptionContainer"], .stCaption, small {
        color: var(--muted) !important; font-size: .84rem !important; line-height: 1.6;
    }
    [data-testid="stSpinner"] p { color: var(--text) !important; }
    hr { border-color: var(--border) !important; }

    /* ---------- מובייל ---------- */
    @media (max-width: 640px) {
        .block-container { padding: 3.1rem 0.7rem 2.4rem !important; }
        .topbar-title { font-size: 1.18rem; }
        .status-line { font-size: .78rem; }
        .st-key-main_nav_wrap { top: 2.85rem; }
        .st-key-main_nav_wrap [data-testid="stButtonGroup"] button {
            padding: 9px 13px !important; font-size: .92rem !important; }
        .st-key-main_nav_wrap [data-testid="stButtonGroup"] button p {
            font-size: .92rem !important; }
        .kpi-grid { grid-template-columns: repeat(2, 1fr); gap: 8px; }
        .kpi-value { font-size: 1.05rem; }
        .metrics { line-height: 1.95; font-size: .9rem; }
        .price-block { text-align: right; }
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

# (סימול, שם, מטבע, ספרות אחרי הנקודה, הסבר קצר)
MARKET_INDICES = [
    ("^GSPC", "S&P 500", "", 2, "500 החברות הגדולות בארה״ב"),
    ("^IXIC", "Nasdaq", "", 2, "מדד הטכנולוגיה"),
    ("^DJI", "Dow Jones", "", 2, "30 חברות ענק ותיקות"),
    ("^VIX", "VIX — מדד הפחד", "", 2, "עולה כשהמשקיעים חוששים; יורד כשהשוק רגוע"),
    ("ILS=X", "דולר / שקל", "₪", 4, "כמה שקלים שווה דולר אחד"),
]

WATCHLIST_FILE = "watchlist.json"
HOT_HISTORY_FILE = "hot_alerts_history.json"
DEFAULT_WATCHLIST = ["NVDA", "GOOGL", "META", "MCD", "MU"]

# ---------------------------------------------------------------------------
# 3. עזרי עיצוב מספרים — בידוד bidi כדי ש-+25.0% ו-NVDA יוצגו נכון ב-RTL
# ---------------------------------------------------------------------------

def ltr(text):
    """עוטף מספר/סימול/תאריך ב-span עם כיוון LTR מבודד."""
    return f'<span class="ltr">{text}</span>'


def _is_num(v):
    return v is not None and isinstance(v, (int, float, np.floating)) and np.isfinite(float(v))


def fmt_money(v, digits=2):
    return ltr(f"${float(v):,.{digits}f}") if _is_num(v) else MISSING


def fmt_num(v, digits=1):
    return ltr(f"{float(v):,.{digits}f}") if _is_num(v) else MISSING


def fmt_pct(v, digits=1, signed=True, invert=False):
    """v כשבר עשרוני (0.25 = 25%). invert=True למדדים כמו VIX (עלייה = זהירות)."""
    if not _is_num(v):
        return f'<span class="muted">{MISSING}</span>'
    v = float(v)
    sign = "+" if signed and v > 0 else ""
    if v == 0:
        cls = "muted"
    elif (v > 0) != invert:
        cls = "pos"
    else:
        cls = "warn" if invert else "neg"
    return f'<span class="ltr {cls}">{sign}{v * 100:.{digits}f}%</span>'


def change_html(change, invert=False):
    """שינוי עם חץ וסימן — לא רק צבע (נגיש לעיוורי צבעים)."""
    if change is None or not _is_num(change):
        return f'<span class="muted">{MISSING}</span>'
    arrow = "▲" if change > 0 else ("▼" if change < 0 else "■")
    return fmt_pct(change, invert=invert).replace(">", f">{arrow} ", 1)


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
# 4. סטטוס שוק אמריקאי — לפי שעון ניו יורק
# ---------------------------------------------------------------------------

def market_status(now_ny=None):
    """
    מחזיר (קוד, טקסט עברי, פתוח?) לפי שעות המסחר הרגילות בוול סטריט:
    טרום־מסחר 04:00–09:30, מסחר 09:30–16:00, אחרי־מסחר 16:00–20:00 (שעון NY).
    לא מתחשב בחגים אמריקאיים.
    """
    now_ny = now_ny or datetime.now(NY_TZ)
    if now_ny.weekday() >= 5:  # שבת/ראשון
        return "closed", "השוק האמריקאי סגור (סוף שבוע)", False
    t = now_ny.time()
    if dtime(9, 30) <= t < dtime(16, 0):
        return "open", "השוק האמריקאי פתוח למסחר", True
    if dtime(4, 0) <= t < dtime(9, 30):
        return "pre", "טרום־מסחר בוול סטריט (המסחר הרגיל נפתח ב־16:30 שעון ישראל בקיץ)", False
    if dtime(16, 0) <= t < dtime(20, 0):
        return "after", "אחרי־מסחר בוול סטריט (המסחר הרגיל הסתיים)", False
    return "closed", "השוק האמריקאי סגור כרגע", False

# ---------------------------------------------------------------------------
# 5. אינדיקטורים טכניים וציון שקוף (פונקציות טהורות — ניתנות לבדיקה)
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
            votes.append((label, 1, f"המחיר מעל {label} (${value:,.2f})"))
        else:
            votes.append((label, -1, f"המחיר מתחת ל־{label} (${value:,.2f})"))

    ma_vote("MA20", ma20)
    ma_vote("MA50", ma50)
    ma_vote("MA200", ma200)

    if ma50 is not None and ma200 is not None:
        votes.append(("MA50 מול MA200", 1 if ma50 > ma200 else -1,
                      "MA50 מעל MA200 — מגמה ארוכה חיובית" if ma50 > ma200
                      else "MA50 מתחת ל־MA200 — מגמה ארוכה שלילית"))

    if macd > macd_sig:
        votes.append(("MACD", 1, f"MACD ({macd:.2f}) מעל קו האות ({macd_sig:.2f})"))
    else:
        votes.append(("MACD", -1, f"MACD ({macd:.2f}) מתחת לקו האות ({macd_sig:.2f})"))

    if rsi < 30:
        votes.append(("RSI", 1, f"RSI {rsi:.0f} — מכירת יתר, אולי הזדמנות לתיקון"))
    elif rsi > 70:
        votes.append(("RSI", -1, f"RSI {rsi:.0f} — קניית יתר, כדאי להיזהר"))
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
        label = "שלילי — מגמת ירידה"
    elif above_both and score >= 40:
        label = "חיובי — מגמת עלייה"
    elif score >= 40:
        label = "חיובי"
    elif score <= -40:
        label = "שלילי"
    else:
        label = "ניטרלי / מעורב"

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

    price = safe_float(info.get("currentPrice"))
    target = safe_float(info.get("targetMeanPrice"))
    val_scores, val_notes = [], []
    if price and target and price > 0:
        upside = target / price - 1
        val_scores.append(max(0.0, min(100.0, 50 + upside * 200)))  # +25% -> 100
        val_notes.append(f"אפסייד ליעד אנליסטים {upside * 100:+.1f}%")
    if pe_discount is not None:
        val_scores.append(max(0.0, min(100.0, 50 - pe_discount * 200)))
        val_notes.append(f"מכפיל רווח מול ממוצע היסטורי {pe_discount * 100:+.1f}%")
    if val_scores:
        parts.append(("תמחור", 0.40, float(np.mean(val_scores)), "; ".join(val_notes)))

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

    if tech and "score" in tech:
        parts.append(("מומנטום טכני", 0.25, (tech["score"] + 100) / 2,
                      f"ציון טכני {tech['score']:+d} מתוך 100"))

    if not parts:
        return None, "אין מספיק נתונים", []

    total_w = sum(w for _, w, _, _ in parts)
    score = sum(w * s for _, w, s, _ in parts) / total_w
    breakdown = [(name, round(s), note) for name, _, s, note in parts]

    if score >= 75:
        label = "STRONG BUY"
    elif score >= 60:
        label = "BUY"
    elif score >= 45:
        label = "HOLD"
    elif score >= 30:
        label = "SELL"
    else:
        label = "STRONG SELL"
    return round(score), label, breakdown

# ---------------------------------------------------------------------------
# 6. שכבת נתונים — Yahoo Finance בלבד, עם מטמון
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
    """תאריך דוח קרוב כמחרוזת DD/MM/YYYY, או None."""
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
    """
    מדדי שוק עם היסטוריה קצרה לספארקליין.
    מחזיר רשימת מילונים: label, value, change, points, closes, last_date, note, digits, currency.
    """
    out = []
    try:
        data = yf.download([s for s, *_ in MARKET_INDICES], period="1mo",
                           progress=False, group_by="ticker", threads=True)
    except Exception:
        return out
    for symbol, label, currency, digits, note in MARKET_INDICES:
        try:
            closes = data[symbol]["Close"].dropna()
            if len(closes) == 0:
                continue
            last = float(closes.iloc[-1])
            prev = float(closes.iloc[-2]) if len(closes) >= 2 else None
            out.append({
                "symbol": symbol, "label": label, "currency": currency,
                "digits": digits, "note": note, "value": last,
                "change": (last / prev - 1) if prev else None,
                "points": (last - prev) if prev else None,
                "closes": [float(c) for c in closes.tail(22)],
                "last_date": closes.index[-1].strftime("%d/%m/%Y"),
            })
        except Exception:
            continue
    return out


def build_stock_row(ticker):
    """
    שורת מניה אחת לסריקה/כרטיסים. כל הערכים אמיתיים או None.
    מכפיל היסטורי: קירוב שקוף = ממוצע מחיר סגירה 6 חודשים / EPS מדווח (trailingEps).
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
    לוגיקת 'מניה חמה' על נתונים אמיתיים בלבד:
    רווחית + תזרים חופשי חיובי + צמיחת הכנסות חיובית +
    מכפיל רווח נמוך ב-20% לפחות מהממוצע ההיסטורי (קירוב מתועד).
    """
    return (
        row["pe_discount"] is not None and row["pe_discount"] <= -0.20
        and row["profit_margin"] is not None and row["profit_margin"] > 0
        and row["free_cashflow"] is not None and row["free_cashflow"] > 0
        and row["revenue_growth"] is not None and row["revenue_growth"] > 0
    )

# ---------------------------------------------------------------------------
# 7. שמירת מצב: רשימת מעקב (URL + קובץ) והיסטוריית התראות (קובץ)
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
    """
    קודם מה-URL (?wl=NVDA,GOOGL) — שורד רענון; רשימה ריקה ב-URL (?wl=) היא ריקה באמת.
    אחר כך מקובץ; אחר כך ברירת מחדל.
    """
    if "wl" in st.query_params:
        param = st.query_params.get("wl") or ""
        return [t.strip().upper() for t in param.split(",") if t.strip()]
    wl = load_json(WATCHLIST_FILE, None)
    if isinstance(wl, list):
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
# 8. גרף מתקדם: נרות/קו + נפח + RSI + MACD
# ---------------------------------------------------------------------------

def render_chart(df, ticker, chart_type="נרות", show_ma=(20, 50, 200),
                 show_rsi=True, show_macd=True):
    if df is None or df.empty:
        empty_state("אין נתוני מחיר למניה זו",
                    "Yahoo Finance לא החזיר היסטוריית מחירים. נסה סימול אחר או רענן בעוד רגע.")
        return
    tech = compute_indicators(df)
    rows = 1 + 1 + int(show_rsi) + int(show_macd)
    heights = [0.52, 0.14] + ([0.17] if show_rsi else []) + ([0.17] if show_macd else [])
    fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                        vertical_spacing=0.03, row_heights=heights)

    if chart_type == "נרות" and {"Open", "High", "Low"}.issubset(df.columns):
        fig.add_trace(go.Candlestick(
            x=df.index, open=df["Open"], high=df["High"], low=df["Low"],
            close=df["Close"], name="מחיר",
            increasing_line_color="#34D399", decreasing_line_color="#F87171",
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
        colors = ["#34D399" if c >= o else "#F87171"
                  for c, o in zip(df["Close"], df.get("Open", df["Close"]))]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="נפח מסחר",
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
                             marker_color=np.where(hist_vals >= 0, "#34D399", "#F87171"),
                             opacity=0.6), row=r, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=tech["_macd_line"], name="MACD",
                                 line=dict(color="#38BDF8", width=1.4)), row=r, col=1)
        fig.add_trace(go.Scatter(x=df.index, y=tech["_signal_line"], name="Signal",
                                 line=dict(color="#F59E0B", width=1.2)), row=r, col=1)

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(17,26,46,0.95)", plot_bgcolor="rgba(11,18,32,0.95)",
        margin=dict(l=60, r=18, t=40, b=12), height=560,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1,
                    font=dict(size=11, color="#E5E7EB")),
        font=dict(family="Heebo, sans-serif", size=11, color="#E5E7EB"),
        title=dict(text=f"{ticker} — גרף מחיר", x=0.98, xanchor="right"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(255,255,255,0.06)", automargin=True)
    st.plotly_chart(fig, use_container_width=True,
                    config={"displayModeBar": True, "displaylogo": False})

# ---------------------------------------------------------------------------
# 9. שכבת ידידותיות: הסברים פשוטים, סיכום מניה, כרטיסים, מצבי ריק
# ---------------------------------------------------------------------------
METRIC_HELP = {
    "pe": "מכפיל רווח (P/E): כמה אתה משלם על כל דולר רווח שנתי. נמוך = זול יחסית. "
          "מתחת ל־15 נחשב זול, 15–25 סביר, מעל 35 יקר (תלוי בענף).",
    "forward_pe": "מכפיל רווח עתידי: כמו P/E אבל לפי תחזית הרווח לשנה הקרובה. "
                  "נמוך מה־P/E הרגיל = צפויה צמיחה ברווחים.",
    "peg": "PEG: מכפיל רווח חלקי קצב הצמיחה. סביב 1 = מחיר הוגן לצמיחה, "
           "מתחת ל־1 זול יחסית, מעל 2 יקר.",
    "roe": "תשואה על ההון (ROE): כמה רווח החברה מייצרת מהכסף של בעלי המניות. "
           "מעל 15% טוב, מעל 25% מצוין.",
    "margin": "שולי רווח נקי: כמה נשאר מכל דולר מכירות אחרי כל ההוצאות. "
              "מעל 10% טוב, מעל 20% מצוין (משתנה לפי ענף).",
    "growth": "צמיחת הכנסות שנתית: בכמה המכירות גדלו מול השנה שעברה. חיובי = החברה גדלה.",
    "upside": "אפסייד: המרחק באחוזים בין המחיר היום למחיר היעד הממוצע של האנליסטים. "
              "חיובי = האנליסטים רואים מקום לעלייה. זו תחזית, לא הבטחה.",
    "rsi": "RSI: מד מומנטום מ־0 עד 100. מתחת ל־30 = המניה נמכרה יותר מדי (אולי הזדמנות), "
           "מעל 70 = נקנתה יותר מדי (זהירות), באמצע = מאוזן.",
    "macd": "MACD: משווה ממוצעי מחיר קצרים וארוכים. כשהוא מעל קו האות — המומנטום "
            "מתחזק; מתחתיו — נחלש.",
    "beta": "בטא: כמה המניה תנודתית מול השוק. 1 = כמו השוק, מעל 1 = תנודתית יותר, "
            "מתחת ל־1 = רגועה יותר.",
    "dividend": "תשואת דיבידנד: התשלום השנתי לבעלי מניות כאחוז מהמחיר. "
                "2–4% נחשב נאה; גבוה מאוד עלול לרמז על סיכון.",
    "market_cap": "שווי שוק: המחיר של כל החברה (מחיר מניה × מספר מניות). "
                  "מעל 200 מיליארד דולר = חברת ענק.",
    "score": "ציון משוקלל 0–100 מתמחור, איכות פיננסית ומומנטום טכני. "
             "הפירוק המלא מוצג ליד הציון — אתה יכול לראות בדיוק ממה הוא מורכב.",
}


def help_expander(keys, key_suffix):
    with st.expander("מה המספרים האלה אומרים? הסבר פשוט"):
        for k in keys:
            if k in METRIC_HELP:
                st.markdown(f"- {METRIC_HELP[k]}")


def empty_state(title, body):
    st.markdown(
        f'<div class="empty-state"><div class="big">{title}</div><p>{body}</p></div>',
        unsafe_allow_html=True)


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


def sparkline_svg(closes, width=130, height=34, invert=False):
    """מיני-גרף SVG מרשימת מחירי סגירה אמיתיים."""
    if not closes or len(closes) < 5:
        return ""
    lo, hi = min(closes), max(closes)
    rng = (hi - lo) or 1.0
    pts = " ".join(
        f"{i * width / (len(closes) - 1):.1f},{height - 3 - (c - lo) / rng * (height - 6):.1f}"
        for i, c in enumerate(closes))
    up = closes[-1] >= closes[0]
    good = up != invert
    color = "#34D399" if good else "#F87171"
    arrow = "▲" if up else "▼"
    return (f'<svg width="{width}" height="{height}" role="img" '
            f'aria-label="מגמת מחיר אחרונה {arrow}">'
            f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/></svg>')


def hist_closes(hist, n=30):
    if hist is None or hist.empty or "Close" not in hist.columns:
        return []
    return [float(c) for c in hist["Close"].tail(n)]


def score_badge(row):
    if row.get("score") is None:
        return f'<span class="score-badge">{MISSING}</span>'
    return (f'<span class="score-badge">{ltr(str(row["score"]) + "/100")}'
            f' · {ltr(row["label"])}</span>')


def stock_card(row, key_prefix, show_summary=False):
    """כרטיס מניה ידידותי עם פעולות בלחיצה אחת. key_prefix ייחודי לכל לשונית."""
    wl = get_watchlist()
    in_wl = row["ticker"] in wl
    sector_line = " · ".join(x for x in [row.get("sector"), row.get("industry")] if x)
    _bd = row.get("breakdown") or []
    score_why = ("למה הציון הזה? " + " · ".join(
        f"{name} {s}/100" for name, s, _ in _bd)) if _bd else ''
    st.markdown(
        f"""<div class="stock-card">
        <div class="stock-head">
          <div><span class="ticker">{ltr(row['ticker'])}</span>
               <span class="company"> · {row['name']}</span><br>
               <span class="sector">{sector_line}</span></div>
          <div class="price-block">{sparkline_svg(hist_closes(row.get('hist')))}<br>
               <span class="price">{fmt_money(row['price'])}</span>
               {change_html(row.get('day_change'))}
               <span class="muted" style="font-size:.78rem">מהסגירה הקודמת</span></div>
        </div>
        <div class="metrics">
          <span class="k">מכפיל רווח:</span> <b>{fmt_num(row.get('pe'))}</b> ·
          <span class="k">עתידי:</span> <b>{fmt_num(row.get('forward_pe'))}</b> ·
          <span class="k">שווי שוק:</span> <b>{fmt_big(row.get('market_cap'))}</b><br>
          <span class="k">יעד אנליסטים:</span> <b>{fmt_money(row.get('target'))}</b>
          (<span class="k">אפסייד</span> {fmt_pct(row.get('upside'))}) ·
          <span class="k">ציון:</span> {score_badge(row)}
        </div>
        <div class="score-why">{score_why}</div></div>""",
        unsafe_allow_html=True,
    )
    if show_summary:
        st.info(f"**בשפה פשוטה:** {plain_summary(row)}")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("ניתוח מלא", key=f"{key_prefix}_deep_{row['ticker']}",
                     use_container_width=True, type="primary"):
            st.session_state.selected_deep_ticker = row["ticker"]
            st.session_state.goto_deep = True
            st.rerun()
    with c2:
        label = "הסר מהמעקב שלי" if in_wl else "הוסף למעקב שלי"
        if st.button(label, key=f"{key_prefix}_wl_{row['ticker']}",
                     use_container_width=True):
            wl = [t for t in wl if t != row["ticker"]] if in_wl else wl + [row["ticker"]]
            save_watchlist(wl)
            st.rerun()


def rows_to_table(rows, columns):
    """טבלה נקייה לתצוגה + הורדה. columns: [(מפתח, כותרת, פונקציית עיצוב-טקסט)]."""
    return pd.DataFrame([{title: fn(r) for _, title, fn in columns} for r in rows])


# ---------------------------------------------------------------------------
# 9ב. סריקה יומית אוטומטית — data/screener_latest.json/.csv ליד app.py
# ---------------------------------------------------------------------------
try:
    BASE_DIR = Path(__file__).resolve().parent
except NameError:  # הרצה אינטראקטיבית בלי __file__
    BASE_DIR = Path.cwd()
DAILY_JSON = BASE_DIR / "data" / "screener_latest.json"
DAILY_CSV = BASE_DIR / "data" / "screener_latest.csv"


def _daily_row(raw):
    """מנרמל שורת סריקה יומית; ערכים חסרים נשארים None, לא מומצאים."""
    def g(*names):
        for n in names:
            if isinstance(raw, dict) and raw.get(n) is not None:
                return raw.get(n)
        return None
    ticker = g("ticker", "symbol", "Ticker", "Symbol")
    if not ticker:
        return None
    above = g("above_sma50")
    return {
        "ticker": str(ticker).strip().upper(),
        "name": g("name", "company"),
        "price": safe_float(g("price", "close", "last_price")),
        "day_change_pct": safe_float(g("day_change_pct", "change_pct", "ret_1d_pct")),
        "ret_1m_pct": safe_float(g("ret_1m_pct", "ret_1m")),
        "ret_3m_pct": safe_float(g("ret_3m_pct", "ret_3m")),
        "ret_6m_pct": safe_float(g("ret_6m_pct", "ret_6m")),
        "rsi14": safe_float(g("rsi14", "rsi")),
        "above_sma50": above if isinstance(above, bool) else None,
        "volume_ratio": safe_float(g("volume_ratio")),
        "score": safe_float(g("score")),
    }


@st.cache_data(ttl=900, show_spinner=False)
def load_daily_screener():
    """
    טוען את תוצאות הסריקה היומית מהריפו, יחסית לקובץ app.py.
    מעדיף JSON (יש בו חותמת זמן), נופל ל-CSV עם זמן שינוי הקובץ.
    מחזיר dict עם rows/updated/source, או None אם אין קובץ תקין.
    """
    rows, updated, source = [], None, None
    try:
        if DAILY_JSON.exists():
            payload = json.loads(DAILY_JSON.read_text(encoding="utf-8"))
            raw_rows = payload.get("results") if isinstance(payload, dict) else payload
            stamp = payload.get("generated_utc") if isinstance(payload, dict) else None
            if stamp:
                dt = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                updated = dt.astimezone(IL_TZ).strftime("%d/%m/%Y %H:%M")
            source = "data/screener_latest.json"
            rows = [r for r in (_daily_row(x) for x in (raw_rows or [])) if r]
    except Exception:
        rows = []
    if not rows:
        try:
            if DAILY_CSV.exists():
                df = pd.read_csv(DAILY_CSV)
                rows = [r for r in (_daily_row(x) for x in df.to_dict("records")) if r]
                mtime = datetime.fromtimestamp(DAILY_CSV.stat().st_mtime, tz=IL_TZ)
                updated = mtime.strftime("%d/%m/%Y %H:%M")
                source = "data/screener_latest.csv"
        except Exception:
            rows = []
    if not rows:
        return None
    rows.sort(key=lambda r: (r["score"] is None, -(r["score"] or 0)))
    return {"rows": rows, "updated": updated, "source": source}


def daily_score_why(row):
    """הסבר קצר ושקוף לציון המומנטום, מהמספרים שבקובץ בלבד."""
    parts = []
    for label, key in [("חודש", "ret_1m_pct"), ("3 חודשים", "ret_3m_pct"),
                       ("חצי שנה", "ret_6m_pct")]:
        if row.get(key) is not None:
            parts.append(f"{label} {row[key]:+.1f}%")
    if row.get("above_sma50") is True:
        parts.append("מעל ממוצע 50 יום")
    elif row.get("above_sma50") is False:
        parts.append("מתחת לממוצע 50 יום")
    if row.get("rsi14") is not None:
        parts.append(f"RSI {row['rsi14']:.0f}" + (" (חם, זהירות)" if row["rsi14"] > 75 else ""))
    if row.get("volume_ratio") is not None:
        parts.append(f"נפח ×{row['volume_ratio']:.1f} מהממוצע")
    return " · ".join(parts) if parts else "אין פירוט נוסף בקובץ הסריקה."


def _pct_from_pct(v):
    """אחוז שכבר באחוזים (5.2 = 5.2%) לתצוגה צבעונית עם חץ."""
    return change_html(v / 100.0) if _is_num(v) else f'<span class="muted">{MISSING}</span>'


def daily_card(row, rank):
    """כרטיס נקי לתוצאת סריקה יומית: מחיר, שינויים בצבע, ציון + הסבר."""
    wl = get_watchlist()
    in_wl = row["ticker"] in wl
    score_txt = (f'<span class="score-badge">ציון מומנטום {ltr(f"{row["score"]:.1f}")}</span>'
                 if row.get("score") is not None else "")
    day_line = (f'<span class="k">שינוי יומי:</span> {_pct_from_pct(row["day_change_pct"])} · '
                if row.get("day_change_pct") is not None else "")
    name_line = f'<span class="company"> · {row["name"]}</span>' if row.get("name") else ""
    st.markdown(
        f"""<div class="stock-card">
        <div class="stock-head">
          <div><span class="rank" style="margin:0">{ltr("#" + str(rank))}</span>
               <span class="ticker"> {ltr(row['ticker'])}</span>{name_line}</div>
          <div class="price-block"><span class="price">{fmt_money(row['price'])}</span></div>
        </div>
        <div class="metrics">{day_line}<span class="k">חודש:</span> {_pct_from_pct(row.get('ret_1m_pct'))} ·
          <span class="k">3 חודשים:</span> {_pct_from_pct(row.get('ret_3m_pct'))} ·
          <span class="k">חצי שנה:</span> {_pct_from_pct(row.get('ret_6m_pct'))} ·
          {score_txt}</div>
        <div class="score-why">למה הציון הזה? {daily_score_why(row)}</div>
        </div>""",
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("ניתוח מלא", key=f"daily_deep_{row['ticker']}",
                     use_container_width=True, type="primary"):
            st.session_state.selected_deep_ticker = row["ticker"]
            st.session_state.goto_deep = True
            st.rerun()
    with c2:
        label = "הסר מהמעקב שלי" if in_wl else "הוסף למעקב שלי"
        if st.button(label, key=f"daily_wl_{row['ticker']}", use_container_width=True):
            wl = [t for t in wl if t != row["ticker"]] if in_wl else wl + [row["ticker"]]
            save_watchlist(wl)
            st.rerun()

# ---------------------------------------------------------------------------
# 10. Gemini AI — דוח מבוסס נתונים אמיתיים בלבד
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
        return ("דוח AI לא זמין כרגע: לא הוגדר מפתח Gemini. "
                "הוסף GEMINI_API_KEY ב־Secrets של Streamlit Cloud כדי להפעיל אותו.")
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
מבנה: 1. תמחור 2. מגמה טכנית 3. סיכונים 4. שורה תחתונה.
סיים במשפט: אין זו המלצת השקעה.
נתונים: {json.dumps(facts, ensure_ascii=False)}"""
    try:
        genai.configure(api_key=key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        return model.generate_content(prompt).text
    except Exception:
        return "משהו השתבש בהפקת דוח ה־AI. נסה שוב בעוד רגע."

# ---------------------------------------------------------------------------
# 11. ממשק ראשי
# ---------------------------------------------------------------------------
if "selected_deep_ticker" not in st.session_state:
    st.session_state.selected_deep_ticker = "NVDA"
if "scan_rows" not in st.session_state:
    st.session_state.scan_rows = None
if "last_scan_at" not in st.session_state:
    st.session_state.last_scan_at = None

now_il = datetime.now(IL_TZ)
status_code, status_text, market_open = market_status()
status_chip_cls = "open" if market_open else "closed"
status_dot = "dot-green" if market_open else "dot-amber"

status_short = "שוק פתוח" if market_open else "שוק סגור"
st.markdown(
    f"""<div class="topbar">
        <p class="topbar-title"><span class="brand">קיימא</span> השקעות וניתוחים</p>
        <p class="status-line" title="{status_text} · עודכן שעון ישראל · מקור: Yahoo Finance, ייתכן עיכוב עד 15 דקות"><span class="dot {status_dot}"></span>{status_short} · {ltr(now_il.strftime('%d/%m %H:%M'))} · {ltr('Yahoo')} · עיכוב עד {ltr('15')} דק׳</p>
    </div>""",
    unsafe_allow_html=True,
)


def render_market_strip():
    strip = get_market_strip()
    if not strip:
        empty_state("מדדי השוק לא נטענו כרגע",
                    "Yahoo Finance לא ענה. רענן את הדף בעוד רגע — שאר הדשבורד עובד כרגיל.")
        return
    cards = []
    for item in strip:
        is_vix = item["symbol"] == "^VIX"
        value_txt = f"{item['currency']}{item['value']:,.{item['digits']}f}"
        points_txt = ""
        if item["points"] is not None:
            sign = "+" if item["points"] > 0 else ""
            points_txt = ltr(f"{sign}{item['points']:,.{item['digits']}f}")
        when = "ערך אחרון" if market_open else f"סגירה אחרונה · {ltr(item['last_date'])}"
        cards.append(
            f'<div class="kpi-card"><div class="kpi-label">{item["label"]}</div>'
            f'<div class="kpi-value">{ltr(value_txt)}</div>'
            f'<div class="kpi-sub">{change_html(item["change"], invert=is_vix)}'
            f' {points_txt} <span class="muted">מהסגירה הקודמת</span></div>'
            f'{sparkline_svg(item["closes"], width=150, height=36, invert=is_vix)}'
            f'<div class="kpi-note">{when} · {item["note"]}</div></div>'
        )
    st.markdown(f'<div class="kpi-grid">{"".join(cards)}</div>', unsafe_allow_html=True)


# חיפוש מהיר עם הצעות
all_tickers = sorted(set(SCAN_UNIVERSE + get_watchlist()))
search_col, btn_col = st.columns([4, 1])
with search_col:
    search_pick = st.selectbox(
        "חיפוש מניה — הקלד סימול, למשל NVDA או AAPL",
        options=[""] + all_tickers,
        format_func=lambda t: "בחר מניה…" if t == "" else t,
        key="quick_search",
    )
with btn_col:
    st.write("")
    if st.button("פתח ניתוח", key="quick_search_btn", use_container_width=True,
                 type="primary", disabled=not search_pick):
        st.session_state.selected_deep_ticker = search_pick
        st.session_state.goto_deep = True

if st.session_state.pop("goto_deep", False):
    # מעבר מדור לפני יצירת וידג'ט הניווט — כך מותר לעדכן את מצבו
    st.session_state.main_nav = "ניתוח מניה"
    st.info(f"הניתוח המלא של **{st.session_state.selected_deep_ticker}** "
            "מוצג למטה במדור «ניתוח מניה».")

try:
    render_market_strip()
except Exception:
    empty_state("מדדי השוק לא נטענו כרגע", "רענן את הדף בעוד רגע — שאר הדשבורד עובד כרגיל.")


# ניווט ראשי משלנו במקום st.tabs: קריא, בלי חיתוך, עם מצב בסשן.
NAV_SECTIONS = [
    "הסריקה היומית", "המלצות חמות", "סקרינר", "10 הגדולות",
    "במעקב שלי", "ניתוח מניה", "השוואה והיסטוריה",
]
if st.session_state.get("main_nav") not in NAV_SECTIONS:
    st.session_state.main_nav = NAV_SECTIONS[0]

with st.container(key="main_nav_wrap"):
    if hasattr(st, "segmented_control"):
        active_section = st.segmented_control(
            "ניווט ראשי", NAV_SECTIONS, key="main_nav",
            label_visibility="collapsed")
    else:  # גרסת Streamlit ישנה בלי segmented control
        active_section = st.radio(
            "ניווט ראשי", NAV_SECTIONS, key="main_nav",
            horizontal=True, label_visibility="collapsed")
if active_section not in NAV_SECTIONS:  # ביטול בחירה בלחיצה חוזרת
    active_section = st.session_state.main_nav = NAV_SECTIONS[0]


def ensure_scan(key_suffix):
    """
    סריקה כבדה רק בלחיצה; התוצאה נשמרת בסשן ובמטמון.
    key_suffix ייחודי לכל לשונית — זה התיקון לקריסת DuplicateElementKey של v8.
    """
    if st.session_state.scan_rows is not None:
        return st.session_state.scan_rows
    daily = load_daily_screener()
    if daily:
        empty_state(
            "הסריקה היומית כבר טעונה במדור הראשון",
            "כאן אפשר להריץ בנוסף סריקה ידנית מלאה עם נתונים חיים ופונדמנטליים "
            "(מכפיל, אפסייד, שווי שוק). לוקח כחצי דקה בפעם הראשונה.")
    else:
        empty_state(
            "עוד לא הרצת סריקה",
            "לחץ על הכפתור ואסרוק עבורך כ־100 מניות גדולות מ־Yahoo Finance. "
            "הסריקה הראשונה לוקחת כחצי דקה; אחר כך הכול במטמון ומהיר.")
    if st.button("הרץ סריקה — כ־100 מניות, נתונים אמיתיים",
                 key=f"run_scan_{key_suffix}", use_container_width=True, type="primary"):
        bar = st.progress(0, text="מתחיל לסרוק…")

        def cb(done, total):
            bar.progress(done / total, text=f"סורק מניות מ־Yahoo Finance… {done} מתוך {total}")

        with st.spinner("טוען נתונים אמיתיים, זה לוקח כחצי דקה בפעם הראשונה…"):
            st.session_state.scan_rows = scan_universe(SCAN_UNIVERSE, cb)
        st.session_state.last_scan_at = datetime.now(IL_TZ).strftime("%d/%m/%Y %H:%M")
        bar.empty()
        st.rerun()
    return None



def run_manual_scan(key_suffix):
    """הרצה ידנית מלאה (אפשרות, לא חובה) — נתונים חיים מ-Yahoo Finance."""
    if st.button("הרץ סריקה ידנית מלאה — כ־100 מניות, נתונים חיים",
                 key=f"manual_scan_{key_suffix}", use_container_width=True):
        bar = st.progress(0, text="מתחיל לסרוק…")

        def cb(done, total):
            bar.progress(done / total,
                         text=f"סורק מניות מ־Yahoo Finance… {done} מתוך {total}")

        with st.spinner("טוען נתונים אמיתיים, זה לוקח כחצי דקה בפעם הראשונה…"):
            st.session_state.scan_rows = scan_universe(SCAN_UNIVERSE, cb)
        st.session_state.last_scan_at = datetime.now(IL_TZ).strftime("%d/%m/%Y %H:%M")
        bar.empty()
        st.rerun()


def render_daily_tab():
    st.markdown('<p class="tab-intro">תוצאות הסריקה היומית האוטומטית, '
                'נטענות לבד מהריפו — בלי ללחוץ כלום.</p>', unsafe_allow_html=True)
    daily = load_daily_screener()
    if not daily:
        empty_state(
            "לא נמצא קובץ סריקה יומית",
            "הקובץ data/screener_latest.json או .csv לא נמצא ליד app.py, "
            "או שהוא ריק. אפשר להריץ סריקה ידנית מלאה כאן למטה.")
        run_manual_scan("daily")
        if st.session_state.scan_rows:
            top = sorted(st.session_state.scan_rows,
                         key=lambda r: (r["score"] is None, -(r["score"] or 0)))[:10]
            st.markdown('<p class="section-title">המובילות מהסריקה הידנית</p>',
                        unsafe_allow_html=True)
            for r in top:
                stock_card(r, "daily_manual")
        return

    rows = daily["rows"]
    updated = daily["updated"] or "לא ידוע"
    st.caption(f"עודכן: {updated} שעון ישראל · {len(rows)} מניות נסרקו · "
               f"מקור: {daily['source']} (נתוני Yahoo Finance מהריצה היומית). "
               "הציון הוא ציון מומנטום/מגמה שקוף — כלי מעקב, לא המלצת השקעה. "
               + DISCLAIMER)

    c1, c2 = st.columns([2, 2])
    with c1:
        query = st.text_input("חיפוש לפי סימול", key="daily_query",
                              placeholder="למשל: NVDA").strip().upper()
    with c2:
        sort_by = st.selectbox(
            "מיון לפי",
            ["ציון מומנטום", "שינוי חודש", "שינוי 3 חודשים",
             "שינוי חצי שנה", "RSI", "מחיר"],
            key="daily_sort")
    c3, c4 = st.columns(2)
    with c3:
        only_trend = st.checkbox("רק מניות מעל ממוצע 50 יום", key="daily_trend")
    with c4:
        max_rsi = st.slider("RSI מקסימלי", 30, 100, 100, key="daily_rsi")

    filtered = [r for r in rows
                if (not query or query in r["ticker"])
                and (not only_trend or r.get("above_sma50") is True)
                and (r.get("rsi14") is None or r["rsi14"] <= max_rsi)]
    sort_keys = {"ציון מומנטום": "score", "שינוי חודש": "ret_1m_pct",
                 "שינוי 3 חודשים": "ret_3m_pct", "שינוי חצי שנה": "ret_6m_pct",
                 "RSI": "rsi14", "מחיר": "price"}
    k = sort_keys[sort_by]
    filtered.sort(key=lambda r: (r.get(k) is None, -(r.get(k) or 0)))

    st.caption(f"מציג {len(filtered)} מניות, ממוינות לפי {sort_by}.")
    if not filtered:
        empty_state("אף מניה לא עומדת בסינון",
                    "נסה לנקות את החיפוש או להרחיב את סף ה־RSI.")
        return
    for i, r in enumerate(filtered[:10], start=1):
        daily_card(r, i)

    st.markdown('<p class="section-title">כל התוצאות בטבלה</p>', unsafe_allow_html=True)
    table = pd.DataFrame([{
        "סימול": r["ticker"],
        "מחיר": txt_money(r["price"]),
        "שינוי יומי": (f"{r['day_change_pct']:+.1f}%"
                       if r.get("day_change_pct") is not None else MISSING),
        "חודש": f"{r['ret_1m_pct']:+.1f}%" if r.get("ret_1m_pct") is not None else MISSING,
        "3 חודשים": f"{r['ret_3m_pct']:+.1f}%" if r.get("ret_3m_pct") is not None else MISSING,
        "חצי שנה": f"{r['ret_6m_pct']:+.1f}%" if r.get("ret_6m_pct") is not None else MISSING,
        "RSI": txt_num(r.get("rsi14"), 0),
        "מעל ממוצע 50": ("כן" if r.get("above_sma50") is True
                         else "לא" if r.get("above_sma50") is False else MISSING),
        "ציון מומנטום": txt_num(r.get("score"), 1),
    } for r in filtered])
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.download_button("הורד את הטבלה כ־CSV",
                       table.to_csv(index=False).encode("utf-8-sig"),
                       "daily_screener.csv", "text/csv", key="daily_csv")
    with st.expander("רוצה נתונים חיים ופונדמנטליים עכשיו?"):
        st.caption("הסריקה הידנית מביאה מכפיל, אפסייד ושווי שוק עדכניים "
                   "למדורים «המלצות חמות» ו«סקרינר».")
        run_manual_scan("daily_opt")


def render_hot_tab():
    st.markdown('<p class="tab-intro">מניות רווחיות וצומחות, שהמחיר שלהן ירד '
                'ביחס לרווחים — אולי הזדמנות, אולי מלכודת. הנתונים לפניך.</p>',
                unsafe_allow_html=True)
    with st.expander("איך נבחרת מניה חמה?"):
        st.markdown(
            "מניה נכנסת לרשימה רק אם היא עומדת בכל התנאים: רווחית, תזרים מזומנים "
            "חופשי חיובי, הכנסות צומחות, ומכפיל הרווח שלה נמוך ב־20% לפחות "
            "מהממוצע ההיסטורי שלה. המכפיל ההיסטורי הוא קירוב שקוף: ממוצע מחיר "
            "הסגירה ב־6 החודשים האחרונים חלקי הרווח למניה המדווח (EPS). "
            "כל הקלטים מוצגים בכרטיס כדי שתוכל לאמת בעצמך.")
    rows = ensure_scan("hot")
    if rows is None:
        return
    hot = sorted([r for r in rows if is_hot(r)], key=lambda r: r["pe_discount"])
    st.caption(f"נסרקו {len(rows)} מניות · נמצאו {len(hot)} מניות חמות. {DISCLAIMER}")
    if not hot:
        empty_state("היום אין מניות חמות",
                    "אף מניה לא עומדת בכל הקריטריונים — הסינון מחמיר בכוונה. "
                    "נסה את הסקרינר במדור הבא, שם אתה קובע את הכללים.")
    else:
        record_hot_history(hot)
        for r in hot:
            stock_card(r, "hot", show_summary=True)
            st.caption(
                f"למה היא כאן? מכפיל נוכחי {txt_num(r['pe'])} מול היסטורי "
                f"{txt_num(r['pe_hist'])} (הנחה {txt_pct(r['pe_discount'])}), "
                f"שולי רווח {txt_pct(r['profit_margin'])}, "
                f"צמיחת הכנסות {txt_pct(r['revenue_growth'])}, תזרים חופשי חיובי.")
    help_expander(["pe", "upside", "score"], "hot")


def render_screen_tab():
    st.markdown('<p class="tab-intro">סינון חופשי של כ־100 המניות הגדולות — '
                'לפי מה שחשוב לך.</p>', unsafe_allow_html=True)
    rows = ensure_scan("screen")
    if rows is None:
        return
    sectors = sorted({r["sector"] for r in rows if r["sector"]})
    f1, f2 = st.columns(2)
    with f1:
        sel_sectors = st.multiselect("ענף (אפשר כמה)", sectors, key="screen_sector",
                                     placeholder="כל הענפים")
    with f2:
        query = st.text_input("חיפוש לפי סימול או שם חברה", key="screen_query",
                              placeholder="למשל: NVDA או Apple")
    f3, f4, f5 = st.columns(3)
    with f3:
        max_pe = st.slider("מכפיל רווח מקסימלי", 5, 80, 80, key="screen_pe")
    with f4:
        min_upside = st.slider("אפסייד מינימלי (%)", -50, 60, -50, key="screen_upside")
    with f5:
        min_mcap = st.selectbox("שווי שוק מינימלי", [0, 50, 100, 200, 500, 1000],
                                format_func=lambda v: "הכול" if v == 0 else f"${v}B+",
                                key="screen_mcap")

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
    sort_by = st.selectbox(
        "מיון לפי",
        ["ציון", "שינוי יומי", "אפסייד", "שווי שוק", "מכפיל רווח (מהזול)"],
        key="screen_sort")
    _sort_map = {"ציון": ("score", True), "שינוי יומי": ("day_change", True),
                 "אפסייד": ("upside", True), "שווי שוק": ("market_cap", True),
                 "מכפיל רווח (מהזול)": ("pe", False)}
    _k, _desc = _sort_map[sort_by]
    filtered.sort(key=lambda r: (r.get(_k) is None,
                                 -(r.get(_k) or 0) if _desc else (r.get(_k) or 0)))

    st.caption(f"נמצאו {len(filtered)} מניות מתוך {len(rows)} שנסרקו, "
               f"ממוינות לפי {sort_by}.")
    if not filtered:
        empty_state("אף מניה לא עומדת בסינון שלך",
                    "נסה להרחיב את מכפיל הרווח, להוריד את האפסייד המינימלי, "
                    "או לנקות את בחירת הענף.")
        return
    table = rows_to_table(filtered, [
        ("ticker", "סימול", lambda r: r["ticker"]),
        ("name", "חברה", lambda r: r["name"]),
        ("price", "מחיר", lambda r: txt_money(r["price"])),
        ("day", "שינוי מהסגירה הקודמת", lambda r: txt_pct(r["day_change"])),
        ("pe", "P/E", lambda r: txt_num(r["pe"])),
        ("fpe", "Forward P/E", lambda r: txt_num(r["forward_pe"])),
        ("mcap", "שווי שוק", lambda r: txt_big(r["market_cap"])),
        ("target", "יעד אנליסטים", lambda r: txt_money(r["target"])),
        ("upside", "אפסייד", lambda r: txt_pct(r["upside"])),
        ("score", "ציון", lambda r: txt_num(r["score"], 0)),
        ("label", "תווית", lambda r: r["label"]),
    ])
    st.dataframe(table, use_container_width=True, hide_index=True)
    st.download_button("הורד את הטבלה כ־CSV", table.to_csv(index=False).encode("utf-8-sig"),
                       "screener.csv", "text/csv", key="screen_csv")
    st.markdown(f'<p class="section-title">הכרטיסים המובילים לפי {sort_by}</p>',
                unsafe_allow_html=True)
    for r in filtered[:5]:
        stock_card(r, "screen")
    help_expander(["pe", "forward_pe", "upside", "market_cap", "score"], "screen")


def render_mega_tab():
    st.markdown('<p class="tab-intro">עשר החברות הגדולות בוול סטריט, '
                'ממוינות לפי שווי שוק אמיתי — מהגדולה לקטנה.</p>',
                unsafe_allow_html=True)
    if "mega_rows" not in st.session_state:
        empty_state("עוד לא טענת את 10 הגדולות",
                    "לחץ על הכפתור ואביא את הנתונים העדכניים מ־Yahoo Finance. "
                    "אחרי הטעינה הראשונה הכול במטמון לשעה.")
        if st.button("טען את 10 הגדולות", key="mega_load",
                     use_container_width=True, type="primary"):
            with st.spinner("טוען נתונים אמיתיים…"):
                st.session_state.mega_rows = scan_universe(MEGA_CAP_TICKERS)
            st.rerun()
        return
    mega = sorted(st.session_state.mega_rows, key=lambda r: -(r["market_cap"] or 0))
    if not mega:
        empty_state("לא הצלחתי לטעון את הנתונים",
                    "Yahoo Finance לא ענה כרגע. רענן את הדף ונסה שוב בעוד רגע.")
        if st.button("נסה שוב", key="mega_retry", use_container_width=True, type="primary"):
            del st.session_state.mega_rows
            st.rerun()
        return
    for i, r in enumerate(mega, start=1):
        st.markdown(f'<div class="rank">מקום {ltr("#" + str(i))} בשווי שוק</div>',
                    unsafe_allow_html=True)
        stock_card(r, "mega")
    help_expander(["market_cap", "pe", "upside"], "mega")


def render_watch_tab():
    st.markdown('<p class="tab-intro">הרשימה האישית שלך, עם מחיר, ציון וסיכום פשוט '
                'לכל מניה. הרשימה נשמרת בקישור הדף — שמור אותו במועדפים.</p>',
                unsafe_allow_html=True)
    wl = get_watchlist()
    add_col, btn_col = st.columns([4, 1])
    with add_col:
        new_ticker = st.text_input(
            "הוסף סימול מניה", key="watch_add",
            placeholder="למשל AMD, TSLA, או מניה ישראלית כמו TEVA").strip().upper()
    with btn_col:
        st.write("")
        if st.button("הוסף לרשימה", key="watch_add_btn", use_container_width=True,
                     type="primary", disabled=not new_ticker):
            if new_ticker not in wl:
                save_watchlist(wl + [new_ticker])
            st.rerun()

    if not wl:
        empty_state("רשימת המעקב שלך ריקה",
                    "הוסף סימול בשדה למעלה, לחץ על «הוסף למעקב שלי» בכל כרטיס מניה, "
                    "או התחל מאחת הדוגמאות:")
        ex_cols = st.columns(3)
        for col, example in zip(ex_cols, ["NVDA", "AAPL", "MSFT"]):
            with col:
                if st.button(f"הוסף {example}", key=f"watch_example_{example}",
                             use_container_width=True):
                    save_watchlist([example])
                    st.rerun()
        return

    with st.spinner("טוען את רשימת המעקב שלך…"):
        watch_rows = scan_universe(wl)
    found = {r["ticker"] for r in watch_rows}
    for t in wl:
        if t not in found:
            st.warning(f"לא נמצאו נתונים עבור {t}. בדוק שהסימול כתוב נכון, "
                       "או הסר אותו מהרשימה.")
            if st.button(f"הסר את {t} מהרשימה", key=f"watch_remove_missing_{t}"):
                save_watchlist([x for x in wl if x != t])
                st.rerun()
    for r in watch_rows:
        stock_card(r, "watch", show_summary=True)
        earnings = get_next_earnings(r["ticker"])
        if earnings:
            st.caption(f"הדוח הקרוב של {r['ticker']}: {earnings}")
    help_expander(["pe", "upside", "score"], "watch")


def render_deep_tab():
    st.markdown('<p class="tab-intro">ניתוח עומק למניה אחת: גרף מקצועי, מדדים, '
                'אנליסטים, חדשות וסיכום בשפה פשוטה. עובד גם בלי סריקה.</p>',
                unsafe_allow_html=True)
    deep_options = sorted(set(SCAN_UNIVERSE + get_watchlist()
                              + [st.session_state.selected_deep_ticker]))
    d1, d2 = st.columns([3, 2])
    with d1:
        ticker = st.selectbox(
            "בחר מניה מהרשימה", deep_options,
            index=deep_options.index(st.session_state.selected_deep_ticker)
            if st.session_state.selected_deep_ticker in deep_options else 0,
            key="deep_ticker")
    with d2:
        free_ticker = st.text_input("או הקלד כל סימול אחר", key="deep_free",
                                    placeholder="למשל: BRK-B, TEVA").strip().upper()
    if free_ticker:
        ticker = free_ticker
    st.session_state.selected_deep_ticker = ticker

    with st.spinner(f"טוען נתונים אמיתיים עבור {ticker}…"):
        row = build_stock_row(ticker)
    if not row or not row["price"]:
        empty_state(f"לא מצאתי נתונים עבור {ticker}",
                    "בדוק שהסימול כתוב נכון (למשל NVDA, AAPL, BRK-B) ונסה שוב. "
                    "אם הסימול נכון, ייתכן ש־Yahoo Finance לא זמין כרגע — רענן בעוד רגע.")
        return

    info, tech = row["info"], row["tech"]
    st.markdown(f'<p class="section-title">{ltr(row["ticker"])} · {row["name"]}</p>',
                unsafe_allow_html=True)
    sector_line = " · ".join(x for x in [row.get("sector"), row.get("industry")] if x)
    st.caption(f"{sector_line} · [צפה ב־Yahoo Finance]"
               f"(https://finance.yahoo.com/quote/{ticker})")
    st.info(f"**בשפה פשוטה:** {plain_summary(row)}")

    kpis = [
        ("מחיר", fmt_money(row["price"]),
         f"{change_html(row['day_change'])} <span class='muted'>מהסגירה הקודמת</span>"),
        ("שווי שוק", fmt_big(row["market_cap"]), ""),
        ("ציון משוקלל", score_badge(row), ""),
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
        with st.expander("איך חושב הציון? שקיפות מלאה"):
            for name, s, note in row["breakdown"]:
                st.markdown(f"- **{name}: {ltr(str(s) + '/100')}** — {note}",
                            unsafe_allow_html=True)
            st.caption("הסולם: 75 ומעלה STRONG BUY · 60 ומעלה BUY · 45 ומעלה HOLD · "
                       "30 ומעלה SELL · מתחת ל־30 STRONG SELL. " + DISCLAIMER)

    g1, g2, g3 = st.columns(3)
    with g1:
        period_label = st.radio("טווח זמן", ["חודש", "3 חודשים", "חצי שנה", "שנה", "5 שנים"],
                                index=3, horizontal=True, key="deep_period")
    with g2:
        chart_type = st.radio("סוג גרף", ["נרות", "קו"], horizontal=True, key="deep_type")
    with g3:
        show_ma = st.multiselect("ממוצעים נעים", [20, 50, 200], default=[20, 50, 200],
                                 key="deep_ma", placeholder="בחר ממוצעים")
    period_map = {"חודש": "1mo", "3 חודשים": "3mo", "חצי שנה": "6mo",
                  "שנה": "1y", "5 שנים": "5y"}
    chart_hist = get_history(ticker, period_map[period_label])
    render_chart(chart_hist, ticker, chart_type, tuple(show_ma))

    st.markdown('<p class="section-title">ניתוח טכני — מה הגרף אומר</p>',
                unsafe_allow_html=True)
    if tech:
        tech_score_txt = f"{tech['score']:+d}"
        st.markdown(f"**האות הטכני: {tech['label']}** "
                    f"(ציון {ltr(tech_score_txt)} מתוך 100)",
                    unsafe_allow_html=True)
        for label, vote, detail in tech["votes"]:
            icon = "▲" if vote > 0 else ("▼" if vote < 0 else "■")
            cls = "pos" if vote > 0 else ("neg" if vote < 0 else "muted")
            st.markdown(f'- <span class="{cls}">{icon}</span> **{label}** — {detail}',
                        unsafe_allow_html=True)
        st.caption(f"תמיכה (30 יום): {txt_money(tech['support'])} · "
                   f"התנגדות: {txt_money(tech['resistance'])} · "
                   f"RSI: {txt_num(tech['rsi'], 0)} · MACD: {txt_num(tech['macd'], 2)}")
    else:
        empty_state("אין מספיק היסטוריה לניתוח טכני",
                    "למניה זו אין מספיק ימי מסחר כדי לחשב אינדיקטורים אמינים.")
    help_expander(["rsi", "macd"], "deep_tech")

    st.markdown('<p class="section-title">מדדי מפתח</p>', unsafe_allow_html=True)
    low52 = safe_float(info.get("fiftyTwoWeekLow"))
    high52 = safe_float(info.get("fiftyTwoWeekHigh"))
    stats = [
        ("מכפיל רווח P/E", fmt_num(row["pe"])),
        ("Forward P/E", fmt_num(row["forward_pe"])),
        ("PEG", fmt_num(safe_float(info.get("pegRatio")), 2)),
        ("מחיר/מכירות P/S", fmt_num(safe_float(info.get("priceToSalesTrailing12Months")), 2)),
        ("מחיר/הון P/B", fmt_num(safe_float(info.get("priceToBook")), 2)),
        ("EPS — רווח למניה", fmt_money(row["eps"])),
        ("צמיחת הכנסות", fmt_pct(row["revenue_growth"])),
        ("שולי רווח", fmt_pct(row["profit_margin"])),
        ("ROE", fmt_pct(row["roe"])),
        ("תשואת דיבידנד", fmt_pct(row["dividend_yield"], 2)),
        ("בטא", fmt_num(row["beta"], 2)),
        ("טווח 52 שבועות", f"{fmt_money(low52)} – {fmt_money(high52)}"),
        ("יעד אנליסטים (טווח)", f"{fmt_money(row['target_low'])} – {fmt_money(row['target_high'])}"),
        ("מספר אנליסטים", fmt_num(row["num_analysts"], 0)),
        ("דוח קרוב", ltr(get_next_earnings(ticker)) if get_next_earnings(ticker) else MISSING),
        ("חוב/הון", fmt_num(safe_float(info.get("debtToEquity")), 1)),
    ]
    st.markdown(
        '<div class="kpi-grid">' + "".join(
            f'<div class="kpi-card"><div class="kpi-label">{a}</div>'
            f'<div class="kpi-value" style="font-size:1rem">{b}</div></div>'
            for a, b in stats) + "</div>",
        unsafe_allow_html=True)
    st.caption("נתון שמוצג כ־\"—\" לא זמין ב־Yahoo Finance עבור מניה זו. לא הומצא תחליף.")
    help_expander(["pe", "forward_pe", "peg", "roe", "margin", "growth",
                   "dividend", "beta", "upside"], "deep_stats")

    st.markdown('<p class="section-title">חדשות אחרונות</p>', unsafe_allow_html=True)
    news = get_news(ticker)
    if news:
        for n in news:
            st.markdown(f"- [{n['title']}]({n['url']})"
                        + (f" · {n['publisher']}" if n["publisher"] else ""))
    else:
        empty_state("אין כותרות חדשות כרגע",
                    "Yahoo Finance לא החזיר חדשות למניה זו. נסה שוב מאוחר יותר.")

    st.markdown('<p class="section-title">דוח ניתוח AI</p>', unsafe_allow_html=True)
    st.caption("הדוח נכתב על ידי Gemini ומבוסס רק על המספרים האמיתיים שלמעלה.")
    angle = st.selectbox("זווית ניתוח",
                         ["סקירה מקיפה", "סיכונים והזדמנויות",
                          "השוואה למתחרים", "תחזית טכנית"],
                         key="deep_ai_angle")
    if st.button("הפק דוח AI", key="deep_ai_btn", use_container_width=True, type="primary"):
        with st.spinner("מנתח את הנתונים האמיתיים…"):
            st.session_state[f"ai_report_{ticker}"] = ai_report(ticker, row, angle)
    report = st.session_state.get(f"ai_report_{ticker}")
    if report:
        st.markdown(report)


def render_compare_tab():
    st.markdown('<p class="tab-intro">שלוש מניות זו מול זו — מי זולה יותר, '
                'מי צומחת יותר, ומה הציון של כל אחת.</p>', unsafe_allow_html=True)
    pool = sorted(set(SCAN_UNIVERSE + get_watchlist()))
    defaults = ["AAPL", "MSFT", "NVDA"]
    chosen = []
    cols = st.columns(3)
    for i, col in enumerate(cols):
        with col:
            chosen.append(st.selectbox(
                f"מניה {['א׳', 'ב׳', 'ג׳'][i]}", pool,
                index=pool.index(defaults[i]) if defaults[i] in pool else 0,
                key=f"compare_pick_{i}"))

    if st.session_state.get("compare_tickers") != chosen:
        empty_state("בחר שלוש מניות ולחץ על הכפתור",
                    "אביא את הנתונים העדכניים של שלושתן ואציג אותם זה מול זה.")
        if st.button("השווה את שלוש המניות", key="compare_run",
                     use_container_width=True, type="primary"):
            with st.spinner("טוען נתונים אמיתיים…"):
                st.session_state.compare_rows = scan_universe(chosen)
                st.session_state.compare_tickers = chosen
            st.rerun()
    else:
        cmp_rows = st.session_state.get("compare_rows") or []
        if not cmp_rows:
            empty_state("לא הצלחתי לטעון את המניות",
                        "Yahoo Finance לא ענה כרגע. שנה בחירה או רענן ונסה שוב.")
        else:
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
                st.info(f"**{r['ticker']} בשפה פשוטה:** {plain_summary(r)}")
    help_expander(["pe", "roe", "growth", "upside", "rsi"], "compare")

    st.markdown('<p class="section-title">יומן התראות «מניה חמה»</p>',
                unsafe_allow_html=True)
    st.caption("כל מניה חמה שהופיעה בסריקה נרשמת כאן, כדי שתוכל לראות "
               "מה קרה למחיר שלה מאז.")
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
        st.caption("היומן נשמר בקובץ מקומי; ב־Streamlit Cloud הוא עלול להתאפס "
                   "כשהאפליקציה מופעלת מחדש.")
    else:
        empty_state("היומן עדיין ריק",
                    "הרץ את סריקת ההמלצות החמות במדור «המלצות חמות», "
                    "וכל מניה חמה שתימצא תירשם כאן אוטומטית.")


# ---------------------------------------------------------------------------
# 12. הרצת המדור הפעיל — מבודד, תקלה בו לא מפילה את השאר
# ---------------------------------------------------------------------------
SECTION_RENDERERS = {
    "הסריקה היומית": render_daily_tab,
    "המלצות חמות": render_hot_tab,
    "סקרינר": render_screen_tab,
    "10 הגדולות": render_mega_tab,
    "במעקב שלי": render_watch_tab,
    "ניתוח מניה": render_deep_tab,
    "השוואה והיסטוריה": render_compare_tab,
}

try:
    SECTION_RENDERERS[active_section]()
except Exception:
    empty_state(
        f"משהו השתבש במדור «{active_section}»",
        "זו תקלה זמנית, כנראה בגלל עומס על מקור הנתונים. "
        "רענן את הדף ונסה שוב — שאר המדורים עובדים כרגיל.")

last_scan_txt = (f"סריקה אחרונה: {ltr(st.session_state.last_scan_at)} שעון ישראל · "
                 if st.session_state.last_scan_at else "")
st.markdown(
    f'<div class="disclaimer">{DISCLAIMER}<br>'
    f"{last_scan_txt}מקור הנתונים: Yahoo Finance דרך yfinance. "
    "מחירים עלולים להיות מעוכבים עד 15 דקות, ומחירי מדדים כשהשוק סגור הם מחירי סגירה אחרונים. "
    "ציון משוקלל: תמחור 40% · איכות פיננסית 35% · מומנטום טכני 25% "
    "(רכיב חסר מושמט והמשקלות מנורמלות). גרסה 11.</div>",
    unsafe_allow_html=True)
