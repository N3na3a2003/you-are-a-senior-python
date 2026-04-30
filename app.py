import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import ta
import warnings
warnings.filterwarnings('ignore')

# ─── إعدادات الصفحة ───────────────────────────────────────────────────────────
st.set_page_config(
    page_title="محلل البورصة المصرية",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── CSS مخصص ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700&display=swap');
    
    * { font-family: 'Cairo', sans-serif !important; }
    
    .main { background-color: #0e1117; }
    
    .metric-card {
        background: linear-gradient(135deg, #1a1f2e, #242938);
        border: 1px solid #2d3348;
        border-radius: 12px;
        padding: 16px 20px;
        text-align: center;
        margin: 4px 0;
    }
    .metric-label {
        color: #8b92a5;
        font-size: 13px;
        margin-bottom: 6px;
    }
    .metric-value {
        font-size: 22px;
        font-weight: 700;
        color: #ffffff;
    }
    .metric-delta-pos { color: #00d084; font-size: 13px; }
    .metric-delta-neg { color: #ff4757; font-size: 13px; }

    .signal-buy {
        background: linear-gradient(135deg, #00382a, #00d084);
        color: white;
        padding: 6px 18px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 14px;
        display: inline-block;
    }
    .signal-sell {
        background: linear-gradient(135deg, #3a0014, #ff4757);
        color: white;
        padding: 6px 18px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 14px;
        display: inline-block;
    }
    .signal-hold {
        background: linear-gradient(135deg, #2a2400, #f0a500);
        color: white;
        padding: 6px 18px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 14px;
        display: inline-block;
    }

    .stock-card {
        background: #1a1f2e;
        border: 1px solid #2d3348;
        border-radius: 10px;
        padding: 14px;
        margin: 6px 0;
        cursor: pointer;
        transition: border-color 0.2s;
    }
    .stock-card:hover { border-color: #4a9eff; }

    .header-title {
        font-size: 28px;
        font-weight: 700;
        color: #ffffff;
        text-align: center;
        padding: 10px 0;
    }
    .header-sub {
        font-size: 14px;
        color: #8b92a5;
        text-align: center;
        margin-bottom: 20px;
    }

    .section-header {
        font-size: 18px;
        font-weight: 600;
        color: #4a9eff;
        border-bottom: 2px solid #2d3348;
        padding-bottom: 8px;
        margin: 20px 0 14px 0;
    }

    .stSelectbox > div > div { background-color: #1a1f2e; }
    .stButton > button {
        background: linear-gradient(135deg, #1d4ed8, #4a9eff);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: 600;
        width: 100%;
        padding: 10px;
    }
    .stButton > button:hover { opacity: 0.9; }

    div[data-testid="stSidebarContent"] { background-color: #131720; }

    .portfolio-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 10px 0;
        border-bottom: 1px solid #2d3348;
    }

    .indicator-box {
        background: #1a1f2e;
        border: 1px solid #2d3348;
        border-radius: 8px;
        padding: 12px;
        text-align: center;
    }
    .indicator-name { font-size: 12px; color: #8b92a5; }
    .indicator-val { font-size: 18px; font-weight: 600; color: white; margin: 4px 0; }
    .indicator-sig { font-size: 11px; }
</style>
""", unsafe_allow_html=True)

# ─── قاموس أسهم EGX ──────────────────────────────────────────────────────────
EGX_STOCKS = {
    # البنوك
    "COMI.CA": "البنك التجاري الدولي (CIB)",
    "ADIB.CA": "أبوظبي الإسلامي مصر",
    "FAITA.CA": "فيصل الإسلامي",
    "HDBK.CA": "البنك العقاري المصري",
    "NBEK.CA": "البنك الأهلي الكويتي",
    # العقارات
    "TMGH.CA": "طلعت مصطفى",
    "EMFD.CA": "إعمار مصر",
    "MNHD.CA": "مدينة نصر للإسكان",
    "IDICB.CA": "إيديك للتنمية",
    "PHDC.CA": "بالم هيلز",
    # الاتصالات والتكنولوجيا
    "ORTE.CA": "أوراسكوم تيليكوم",
    "ETEL.CA": "المصرية للاتصالات",
    "SWDY.CA": "سويدي إلكتريك",
    "ESRS.CA": "عز الدخيلة",
    # الصناعة والطاقة
    "AMOC.CA": "أموك",
    "EKHO.CA": "إيكو",
    "SKPC.CA": "سيدبك",
    "POLO.CA": "بولو",
    # المحفظة الخاصة بك
    "SPMD.CA": "سيمكو للهندسة (SPMD)",
    "BTFH.CA": "بلتون المالية (BTFH)",
    "AMER.CA": "عامر جروب (AMER)",
    "CCAP.CA": "قلعة القابضة (CCAP)",
    "FNAR.CA": "فنار مصر (FNAR)",
    # المؤشرات
    "^CASE30": "مؤشر EGX30",
    "^EFGI": "مؤشر EGX70",
}

PORTFOLIO = {
    "SPMD.CA": {"shares": None, "cost": 410.50, "name": "SPMD"},
    "BTFH.CA": {"shares": None, "cost": 2979.20, "name": "BTFH"},
    "AMER.CA": {"shares": None, "cost": 336.96, "name": "AMER"},
    "CCAP.CA": {"shares": None, "cost": 2960.98, "name": "CCAP"},
    "FNAR.CA": {"shares": None, "cost": 2502.28, "name": "FNAR"},
}

PERIODS = {
    "يوم واحد": "1d",
    "أسبوع": "5d",
    "شهر": "1mo",
    "3 أشهر": "3mo",
    "6 أشهر": "6mo",
    "سنة": "1y",
    "سنتين": "2y",
    "5 سنوات": "5y",
}

INTERVALS = {
    "1d": "5m",
    "5d": "15m",
    "1mo": "1h",
    "3mo": "1d",
    "6mo": "1d",
    "1y": "1d",
    "2y": "1wk",
    "5y": "1wk",
}

# ─── دوال مساعدة ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=900)
def get_stock_data(ticker, period="1y"):
    try:
        interval = INTERVALS.get(period, "1d")
        df = yf.download(ticker, period=period, interval=interval,
                         auto_adjust=True, progress=False)
        if df.empty:
            return None
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
        df.dropna(inplace=True)
        return df
    except Exception:
        return None

@st.cache_data(ttl=900)
def get_current_price(ticker):
    try:
        t = yf.Ticker(ticker)
        info = t.fast_info
        return {
            "price": getattr(info, "last_price", None),
            "prev_close": getattr(info, "previous_close", None),
            "market_cap": getattr(info, "market_cap", None),
            "volume": getattr(info, "last_volume", None),
            "52w_high": getattr(info, "year_high", None),
            "52w_low": getattr(info, "year_low", None),
        }
    except Exception:
        return {}

def compute_indicators(df):
    if df is None or len(df) < 20:
        return df
    close = df["Close"].squeeze()
    high  = df["High"].squeeze()
    low   = df["Low"].squeeze()
    vol   = df["Volume"].squeeze()

    # ── المتوسطات المتحركة
    df["MA20"]  = ta.trend.sma_indicator(close, 20)
    df["MA50"]  = ta.trend.sma_indicator(close, 50)
    df["MA200"] = ta.trend.sma_indicator(close, 200)
    df["EMA20"] = ta.trend.ema_indicator(close, 20)

    # ── RSI
    df["RSI"] = ta.momentum.rsi(close, 14)

    # ── MACD
    macd = ta.trend.MACD(close)
    df["MACD"]        = macd.macd()
    df["MACD_signal"] = macd.macd_signal()
    df["MACD_diff"]   = macd.macd_diff()

    # ── Bollinger Bands
    bb = ta.volatility.BollingerBands(close, 20, 2)
    df["BB_upper"] = bb.bollinger_hband()
    df["BB_lower"] = bb.bollinger_lband()
    df["BB_mid"]   = bb.bollinger_mavg()

    # ── Stochastic
    stoch = ta.momentum.StochasticOscillator(high, low, close)
    df["Stoch_K"] = stoch.stoch()
    df["Stoch_D"] = stoch.stoch_signal()

    # ── ATR & Volume MA
    df["ATR"]      = ta.volatility.average_true_range(high, low, close)
    df["Vol_MA20"] = vol.rolling(20).mean()

    # ── دعم ومقاومة بسيط
    df["Support"]    = low.rolling(20).min()
    df["Resistance"] = high.rolling(20).max()

    return df

def generate_signal(df, info):
    if df is None or len(df) < 30:
        return "لا توجد بيانات كافية", "⚠️", 50, []

    last = df.iloc[-1]
    close = df["Close"].squeeze()
    reasons_buy  = []
    reasons_sell = []
    score = 50

    rsi = last.get("RSI", 50)
    if not pd.isna(rsi):
        if rsi < 35:
            score += 15; reasons_buy.append(f"RSI منخفض ({rsi:.1f}) → إشارة تشبع بيعي")
        elif rsi > 70:
            score -= 15; reasons_sell.append(f"RSI مرتفع ({rsi:.1f}) → إشارة تشبع شرائي")
        else:
            reasons_buy.append(f"RSI في المنطقة المحايدة ({rsi:.1f})")

    macd = last.get("MACD"); macd_sig = last.get("MACD_signal")
    if not pd.isna(macd) and not pd.isna(macd_sig):
        if macd > macd_sig:
            score += 10; reasons_buy.append("MACD فوق خط الإشارة ✅")
        else:
            score -= 10; reasons_sell.append("MACD تحت خط الإشارة ❌")

    price = float(close.iloc[-1])
    ma20  = last.get("MA20"); ma50 = last.get("MA50"); ma200 = last.get("MA200")
    if not pd.isna(ma20):
        if price > ma20:
            score += 8; reasons_buy.append("السعر فوق MA20 ✅")
        else:
            score -= 8; reasons_sell.append("السعر تحت MA20 ❌")
    if not pd.isna(ma50):
        if price > ma50:
            score += 10; reasons_buy.append("السعر فوق MA50 ✅")
        else:
            score -= 10; reasons_sell.append("السعر تحت MA50 ❌")
    if not pd.isna(ma200):
        if price > ma200:
            score += 12; reasons_buy.append("السعر فوق MA200 (اتجاه صاعد طويل) ✅")
        else:
            score -= 12; reasons_sell.append("السعر تحت MA200 (اتجاه هابط طويل) ❌")

    bb_upper = last.get("BB_upper"); bb_lower = last.get("BB_lower")
    if not pd.isna(bb_upper) and not pd.isna(bb_lower):
        if price < bb_lower:
            score += 8; reasons_buy.append("السعر تحت الباند السفلي → فرصة")
        elif price > bb_upper:
            score -= 8; reasons_sell.append("السعر فوق الباند العلوي → ضغط")

    returns = close.pct_change().dropna()
    if len(returns) > 5:
        mom5 = float(close.iloc[-1]) / float(close.iloc[-6]) - 1
        if mom5 > 0.03:
            score += 5; reasons_buy.append(f"زخم إيجابي 5 أيام +{mom5*100:.1f}% ✅")
        elif mom5 < -0.03:
            score -= 5; reasons_sell.append(f"زخم سلبي 5 أيام {mom5*100:.1f}% ❌")

    score = max(0, min(100, score))

    if score >= 65:
        return "شراء", "🟢", score, reasons_buy + reasons_sell
    elif score <= 40:
        return "بيع / تجنب", "🔴", score, reasons_sell + reasons_buy
    else:
        return "انتظار", "🟡", score, reasons_buy + reasons_sell

def plot_candlestick(df, ticker, name):
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.55, 0.15, 0.15, 0.15],
        subplot_titles=("", "الحجم", "RSI", "MACD")
    )

    close = df["Close"].squeeze()
    open_ = df["Open"].squeeze()
    high  = df["High"].squeeze()
    low   = df["Low"].squeeze()
    vol   = df["Volume"].squeeze()

    # ── شمعة يابانية
    fig.add_trace(go.Candlestick(
        x=df.index, open=open_, high=high, low=low, close=close,
        name="السعر",
        increasing_fillcolor="#00d084", increasing_line_color="#00d084",
        decreasing_fillcolor="#ff4757", decreasing_line_color="#ff4757"
    ), row=1, col=1)

    # ── المتوسطات
    colors = {"MA20": "#4a9eff", "MA50": "#f0a500", "MA200": "#ff6b9d", "EMA20": "#a78bfa"}
    for ma, color in colors.items():
        if ma in df.columns and not df[ma].isna().all():
            fig.add_trace(go.Scatter(
                x=df.index, y=df[ma].squeeze(),
                name=ma, line=dict(color=color, width=1.5), opacity=0.8
            ), row=1, col=1)

    # ── Bollinger Bands
    if "BB_upper" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_upper"].squeeze(),
            name="BB علوي", line=dict(color="#888", width=1, dash="dot"), showlegend=False
        ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_lower"].squeeze(),
            name="BB سفلي", line=dict(color="#888", width=1, dash="dot"),
            fill="tonexty", fillcolor="rgba(100,100,100,0.05)", showlegend=False
        ), row=1, col=1)

    # ── الحجم
    colors_vol = ["#00d084" if float(c) >= float(o) else "#ff4757"
                  for c, o in zip(close, open_)]
    fig.add_trace(go.Bar(
        x=df.index, y=vol, name="الحجم",
        marker_color=colors_vol, showlegend=False
    ), row=2, col=1)
    if "Vol_MA20" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["Vol_MA20"].squeeze(),
            name="متوسط الحجم", line=dict(color="#f0a500", width=1.2)
        ), row=2, col=1)

    # ── RSI
    if "RSI" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["RSI"].squeeze(),
            name="RSI", line=dict(color="#a78bfa", width=1.5)
        ), row=3, col=1)
        for lvl, clr in [(70, "rgba(255,71,87,0.3)"), (30, "rgba(0,208,132,0.3)"),
                         (50, "rgba(255,255,255,0.15)")]:
            fig.add_hline(y=lvl, line_dash="dot", line_color=clr, row=3, col=1)

    # ── MACD
    if "MACD" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MACD"].squeeze(),
            name="MACD", line=dict(color="#4a9eff", width=1.5)
        ), row=4, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MACD_signal"].squeeze(),
            name="Signal", line=dict(color="#f0a500", width=1.2)
        ), row=4, col=1)
        diff = df["MACD_diff"].squeeze()
        fig.add_trace(go.Bar(
            x=df.index, y=diff,
            name="Histogram",
            marker_color=["#00d084" if v >= 0 else "#ff4757" for v in diff],
            showlegend=False
        ), row=4, col=1)

    fig.update_layout(
        title=dict(text=f"📈 {name} ({ticker})", font=dict(size=18, color="white")),
        paper_bgcolor="#0e1117",
        plot_bgcolor="#131720",
        font=dict(color="#8b92a5", family="Cairo"),
        xaxis_rangeslider_visible=False,
        legend=dict(
            bgcolor="#1a1f2e", bordercolor="#2d3348", borderwidth=1,
            font=dict(size=11)
        ),
        height=750,
        margin=dict(l=10, r=10, t=50, b=10)
    )
    fig.update_xaxes(gridcolor="#1e2330", showgrid=True)
    fig.update_yaxes(gridcolor="#1e2330", showgrid=True)
    return fig

def screener_score(ticker):
    df = get_stock_data(ticker, "3mo")
    if df is None or len(df) < 30:
        return None
    df = compute_indicators(df)
    info = get_current_price(ticker)
    signal, icon, score, _ = generate_signal(df, info)

    close = df["Close"].squeeze()
    ret_1m = (float(close.iloc[-1]) / float(close.iloc[-22]) - 1) * 100 if len(close) >= 22 else 0
    ret_3m = (float(close.iloc[-1]) / float(close.iloc[0]) - 1) * 100

    return {
        "ticker": ticker,
        "name": EGX_STOCKS.get(ticker, ticker),
        "price": float(close.iloc[-1]),
        "signal": signal,
        "score": score,
        "ret_1m": ret_1m,
        "ret_3m": ret_3m,
        "rsi": float(df["RSI"].iloc[-1]) if "RSI" in df.columns else None,
    }

# ─── الشريط الجانبي ───────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="header-title">📈 EGX Analyzer</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-sub">محلل البورصة المصرية المتكامل</div>', unsafe_allow_html=True)
    st.markdown("---")

    page = st.radio(
        "القائمة الرئيسية",
        ["🏠 الرئيسية", "📊 تحليل سهم", "💼 محفظتي", "🔍 فلتر الأسهم", "📋 ترشيحات اليوم"],
        label_visibility="collapsed"
    )

    st.markdown("---")
    st.markdown("**⏱️ آخر تحديث**")
    st.markdown(f"🕐 {datetime.now().strftime('%H:%M:%S')}")
    if st.button("🔄 تحديث البيانات"):
        st.cache_data.clear()
        st.rerun()

    st.markdown("---")
    st.markdown("**⚠️ تنبيه مهم**")
    st.caption("هذا البرنامج للمعلومات فقط وليس نصيحة مالية. البيانات متأخرة 15-20 دقيقة.")

# ══════════════════════════════════════════════════════════════════════════════
# صفحة: الرئيسية
# ══════════════════════════════════════════════════════════════════════════════
if page == "🏠 الرئيسية":
    st.markdown('<div class="header-title">🏛️ محلل البورصة المصرية</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-sub">نظام متكامل للتحليل الفني وتتبع المحفظة</div>', unsafe_allow_html=True)

    st.markdown('<div class="section-header">📊 مؤشرات السوق الرئيسية</div>', unsafe_allow_html=True)

    indices = {"^CASE30": "EGX30", "^EFGI": "EGX70"}
    cols = st.columns(len(indices) + 2)

    for i, (ticker, name) in enumerate(indices.items()):
        info = get_current_price(ticker)
        price = info.get("price")
        prev  = info.get("prev_close")
        with cols[i]:
            if price and prev:
                chg     = price - prev
                chg_pct = (chg / prev) * 100
                color   = "#00d084" if chg >= 0 else "#ff4757"
                arrow   = "▲" if chg >= 0 else "▼"
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{name}</div>
                    <div class="metric-value">{price:,.1f}</div>
                    <div style="color:{color}; font-size:13px;">{arrow} {chg_pct:+.2f}%</div>
                </div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-label">{name}</div>
                    <div class="metric-value">—</div>
                </div>""", unsafe_allow_html=True)

    # ── محفظتك السريعة
    st.markdown('<div class="section-header">💼 محفظتي — نظرة سريعة</div>', unsafe_allow_html=True)

    total_cost    = sum(v["cost"] for v in PORTFOLIO.values())
    total_current = 0
    port_data     = []

    for ticker, data in PORTFOLIO.items():
        info  = get_current_price(ticker)
        price = info.get("price")
        df_s  = get_stock_data(ticker, "1mo")
        if df_s is not None and len(df_s) > 0:
            price = float(df_s["Close"].squeeze().iloc[-1])
        if price:
            ratio   = price / (data["cost"] / 100) if data["cost"] < 1000 else price
            current = data["cost"]
            pnl_pct = 0
            if df_s is not None and len(df_s) >= 2:
                first = float(df_s["Close"].squeeze().iloc[0])
                last  = float(df_s["Close"].squeeze().iloc[-1])
                pnl_pct = (last / first - 1) * 100
            total_current += data["cost"] * (1 + pnl_pct / 100)
            port_data.append({
                "name": data["name"], "cost": data["cost"],
                "pnl_pct": pnl_pct, "price": price
            })

    pcols = st.columns(5)
    for i, p in enumerate(port_data):
        color = "#00d084" if p["pnl_pct"] >= 0 else "#ff4757"
        arrow = "▲" if p["pnl_pct"] >= 0 else "▼"
        with pcols[i]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{p['name']}</div>
                <div class="metric-value">{p['cost']:,.0f}</div>
                <div style="color:{color}; font-size:13px;">{arrow} {p['pnl_pct']:+.1f}%</div>
            </div>""", unsafe_allow_html=True)

    # ── رسم EGX30
    st.markdown('<div class="section-header">📈 أداء EGX30 — آخر 6 أشهر</div>', unsafe_allow_html=True)
    df_egx = get_stock_data("^CASE30", "6mo")
    if df_egx is not None and len(df_egx) > 0:
        close = df_egx["Close"].squeeze()
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df_egx.index, y=close,
            fill="tozeroy",
            fillcolor="rgba(74,158,255,0.1)",
            line=dict(color="#4a9eff", width=2),
            name="EGX30"
        ))
        fig.update_layout(
            paper_bgcolor="#0e1117", plot_bgcolor="#131720",
            font=dict(color="#8b92a5"), height=300,
            margin=dict(l=10, r=10, t=10, b=10),
            xaxis=dict(gridcolor="#1e2330"),
            yaxis=dict(gridcolor="#1e2330"),
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# صفحة: تحليل سهم
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📊 تحليل سهم":
    st.markdown('<div class="header-title">📊 تحليل سهم متكامل</div>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        selected = st.selectbox(
            "اختر السهم",
            options=list(EGX_STOCKS.keys()),
            format_func=lambda x: f"{x} — {EGX_STOCKS[x]}"
        )
    with col2:
        period_label = st.selectbox("الفترة الزمنية", list(PERIODS.keys()), index=5)
        period = PERIODS[period_label]
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        analyze = st.button("🔍 تحليل")

    name = EGX_STOCKS.get(selected, selected)

    with st.spinner(f"جاري تحليل {name}..."):
        df   = get_stock_data(selected, period)
        info = get_current_price(selected)

        if df is None or df.empty:
            st.error("❌ لا توجد بيانات لهذا السهم. تأكد من الاتصال بالإنترنت.")
        else:
            df = compute_indicators(df)
            signal, icon, score, reasons = generate_signal(df, info)

            close   = df["Close"].squeeze()
            current = float(close.iloc[-1])
            prev    = float(close.iloc[-2]) if len(close) >= 2 else current
            chg     = current - prev
            chg_pct = (chg / prev) * 100 if prev != 0 else 0

            # ── معلومات السهم
            st.markdown('<div class="section-header">📌 ملخص السهم</div>', unsafe_allow_html=True)
            m1, m2, m3, m4, m5 = st.columns(5)

            with m1:
                color = "#00d084" if chg >= 0 else "#ff4757"
                arrow = "▲" if chg >= 0 else "▼"
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">السعر الحالي</div>
                    <div class="metric-value">{current:.2f} ج</div>
                    <div style="color:{color};font-size:13px;">{arrow} {chg_pct:+.2f}%</div>
                </div>""", unsafe_allow_html=True)

            yh = info.get("52w_high"); yl = info.get("52w_low")
            with m2:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">أعلى 52 أسبوع</div>
                    <div class="metric-value">{yh:.2f if yh else '—'}</div>
                </div>""", unsafe_allow_html=True)
            with m3:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">أدنى 52 أسبوع</div>
                    <div class="metric-value">{yl:.2f if yl else '—'}</div>
                </div>""", unsafe_allow_html=True)

            last_rsi = df["RSI"].iloc[-1] if "RSI" in df.columns else None
            with m4:
                rsi_color = "#ff4757" if last_rsi and last_rsi > 70 else "#00d084" if last_rsi and last_rsi < 30 else "#f0a500"
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">RSI (14)</div>
                    <div class="metric-value" style="color:{rsi_color};">{last_rsi:.1f if last_rsi else '—'}</div>
                </div>""", unsafe_allow_html=True)

            with m5:
                sig_class = "signal-buy" if signal == "شراء" else "signal-sell" if "بيع" in signal else "signal-hold"
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">التوصية</div>
                    <div class="metric-value">
                        <span class="{sig_class}">{icon} {signal}</span>
                    </div>
                </div>""", unsafe_allow_html=True)

            # ── الشارت الرئيسي
            st.markdown('<div class="section-header">📈 الرسم البياني</div>', unsafe_allow_html=True)
            fig = plot_candlestick(df, selected, name)
            st.plotly_chart(fig, use_container_width=True)

            # ── مقياس القوة + الأسباب
            st.markdown('<div class="section-header">🎯 تحليل الإشارات</div>', unsafe_allow_html=True)
            col_score, col_reasons = st.columns([1, 2])

            with col_score:
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=score,
                    title={"text": "قوة الإشارة", "font": {"color": "white", "size": 14}},
                    gauge={
                        "axis": {"range": [0, 100], "tickfont": {"color": "#8b92a5"}},
                        "bar": {"color": "#4a9eff"},
                        "steps": [
                            {"range": [0, 40],  "color": "#2d1a1a"},
                            {"range": [40, 65], "color": "#2a2000"},
                            {"range": [65, 100], "color": "#1a2d1a"},
                        ],
                        "threshold": {"line": {"color": "white", "width": 3}, "value": score}
                    },
                    number={"font": {"color": "white", "size": 36}}
                ))
                gauge.update_layout(
                    paper_bgcolor="#1a1f2e", font_color="white",
                    height=250, margin=dict(l=20, r=20, t=40, b=20)
                )
                st.plotly_chart(gauge, use_container_width=True)

            with col_reasons:
                st.markdown("**أسباب التوصية:**")
                for r in reasons[:8]:
                    st.markdown(f"- {r}")

            # ── مؤشرات تفصيلية
            st.markdown('<div class="section-header">📐 المؤشرات التقنية</div>', unsafe_allow_html=True)
            ind_cols = st.columns(4)
            last_row = df.iloc[-1]

            indicators = [
                ("MA20",  "المتوسط 20",  f"{last_row.get('MA20',0):.2f}",
                 "✅ فوقه" if current > last_row.get("MA20", current) else "❌ تحته"),
                ("MA50",  "المتوسط 50",  f"{last_row.get('MA50',0):.2f}",
                 "✅ فوقه" if current > last_row.get("MA50", current) else "❌ تحته"),
                ("MA200", "المتوسط 200", f"{last_row.get('MA200',0):.2f}",
                 "✅ فوقه" if current > last_row.get("MA200", current) else "❌ تحته"),
                ("Stoch", "ستوكاستيك",  f"{last_row.get('Stoch_K',0):.1f}",
                 "تشبع شرائي" if last_row.get("Stoch_K", 50) > 80
                 else "تشبع بيعي" if last_row.get("Stoch_K", 50) < 20 else "محايد"),
            ]

            for i, (key, label, val, sig) in enumerate(indicators):
                with ind_cols[i]:
                    sig_color = "#00d084" if "✅" in sig or "بيعي" in sig else "#ff4757" if "❌" in sig else "#f0a500"
                    st.markdown(f"""
                    <div class="indicator-box">
                        <div class="indicator-name">{label}</div>
                        <div class="indicator-val">{val}</div>
                        <div class="indicator-sig" style="color:{sig_color};">{sig}</div>
                    </div>""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# صفحة: محفظتي
# ══════════════════════════════════════════════════════════════════════════════
elif page == "💼 محفظتي":
    st.markdown('<div class="header-title">💼 محفظتي الاستثمارية</div>', unsafe_allow_html=True)

    # ── إدخال بيانات المحفظة
    st.markdown('<div class="section-header">⚙️ بيانات المحفظة</div>', unsafe_allow_html=True)
    st.info("أدخل تكلفة شرائك لكل سهم (بالجنيه المصري) لحساب الربح والخسارة بدقة")

    user_portfolio = {}
    cols_p = st.columns(5)
    defaults = {"SPMD.CA": 410.50, "BTFH.CA": 2979.20, "AMER.CA": 336.96,
                "CCAP.CA": 2960.98, "FNAR.CA": 2502.28}

    for i, (ticker, data) in enumerate(PORTFOLIO.items()):
        with cols_p[i]:
            cost = st.number_input(
                f"{data['name']}",
                value=float(defaults[ticker]),
                step=10.0, format="%.2f",
                key=f"cost_{ticker}"
            )
            user_portfolio[ticker] = {"name": data["name"], "cost": cost}

    # ── حساب وعرض المحفظة
    st.markdown('<div class="section-header">📊 أداء المحفظة</div>', unsafe_allow_html=True)

    total_invested = 0
    total_current  = 0
    port_results   = []

    for ticker, data in user_portfolio.items():
        df_p  = get_stock_data(ticker, "3mo")
        info  = get_current_price(ticker)

        if df_p is not None and len(df_p) > 5:
            df_p    = compute_indicators(df_p)
            close   = df_p["Close"].squeeze()
            price   = float(close.iloc[-1])
            buy_day = float(close.iloc[0])

            pnl_pct  = (price / buy_day - 1) * 100
            sig, icon, score, _ = generate_signal(df_p, info)

            invested  = data["cost"]
            current_v = invested * (1 + pnl_pct / 100)
            pnl_egp   = current_v - invested

            total_invested += invested
            total_current  += current_v

            port_results.append({
                "ticker": ticker, "name": data["name"],
                "price": price, "invested": invested,
                "current": current_v, "pnl_egp": pnl_egp,
                "pnl_pct": pnl_pct, "signal": sig,
                "icon": icon, "score": score, "df": df_p
            })

    # ── ملخص إجمالي
    total_pnl     = total_current - total_invested
    total_pnl_pct = (total_pnl / total_invested * 100) if total_invested > 0 else 0

    sm1, sm2, sm3, sm4 = st.columns(4)
    color_total = "#00d084" if total_pnl >= 0 else "#ff4757"
    arrow_total = "▲" if total_pnl >= 0 else "▼"

    with sm1:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-label">إجمالي الاستثمار</div>
            <div class="metric-value">{total_invested:,.0f} ج</div>
        </div>""", unsafe_allow_html=True)
    with sm2:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-label">القيمة الحالية</div>
            <div class="metric-value">{total_current:,.0f} ج</div>
        </div>""", unsafe_allow_html=True)
    with sm3:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-label">ربح / خسارة</div>
            <div class="metric-value" style="color:{color_total};">{arrow_total} {total_pnl:+,.0f} ج</div>
        </div>""", unsafe_allow_html=True)
    with sm4:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-label">النسبة الإجمالية</div>
            <div class="metric-value" style="color:{color_total};">{arrow_total} {total_pnl_pct:+.2f}%</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── تفصيل كل سهم
    for p in port_results:
        color = "#00d084" if p["pnl_pct"] >= 0 else "#ff4757"
        arrow = "▲" if p["pnl_pct"] >= 0 else "▼"
        sig_class = "signal-buy" if p["signal"] == "شراء" else "signal-sell" if "بيع" in p["signal"] else "signal-hold"

        with st.expander(f"📌 {p['name']} ({p['ticker']}) — {arrow} {p['pnl_pct']:+.2f}%", expanded=False):
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">السعر الحالي</div>
                    <div class="metric-value">{p['price']:.2f}</div>
                </div>""", unsafe_allow_html=True)
            with c2:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">المستثمر</div>
                    <div class="metric-value">{p['invested']:,.0f} ج</div>
                </div>""", unsafe_allow_html=True)
            with c3:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">الحالي</div>
                    <div class="metric-value">{p['current']:,.0f} ج</div>
                </div>""", unsafe_allow_html=True)
            with c4:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">ربح/خسارة</div>
                    <div class="metric-value" style="color:{color};">{p['pnl_egp']:+,.0f} ج</div>
                </div>""", unsafe_allow_html=True)
            with c5:
                st.markdown(f"""<div class="metric-card">
                    <div class="metric-label">التوصية</div>
                    <div class="metric-value"><span class="{sig_class}">{p['icon']} {p['signal']}</span></div>
                </div>""", unsafe_allow_html=True)

            fig_p = plot_candlestick(p["df"], p["ticker"], p["name"])
            st.plotly_chart(fig_p, use_container_width=True)

    # ── توزيع المحفظة
    st.markdown('<div class="section-header">🥧 توزيع المحفظة</div>', unsafe_allow_html=True)
    if port_results:
        fig_pie = go.Figure(go.Pie(
            labels=[p["name"] for p in port_results],
            values=[p["invested"] for p in port_results],
            hole=0.5,
            marker_colors=["#4a9eff", "#00d084", "#f0a500", "#ff4757", "#a78bfa"]
        ))
        fig_pie.update_layout(
            paper_bgcolor="#0e1117", font_color="white",
            height=350, margin=dict(l=10, r=10, t=10, b=10)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# صفحة: فلتر الأسهم
# ══════════════════════════════════════════════════════════════════════════════
elif page == "🔍 فلتر الأسهم":
    st.markdown('<div class="header-title">🔍 فلتر ومقارنة الأسهم</div>', unsafe_allow_html=True)

    selected_stocks = st.multiselect(
        "اختر الأسهم للمقارنة (حتى 6)",
        options=list(EGX_STOCKS.keys()),
        format_func=lambda x: f"{x} — {EGX_STOCKS[x]}",
        default=list(PORTFOLIO.keys()),
        max_selections=6
    )

    if selected_stocks:
        period_label = st.selectbox("الفترة", list(PERIODS.keys()), index=5, key="screener_period")
        period = PERIODS[period_label]

        if st.button("📊 تحليل الأسهم المختارة"):
            results = []
            prog = st.progress(0)
            for i, ticker in enumerate(selected_stocks):
                prog.progress((i + 1) / len(selected_stocks))
                df_s  = get_stock_data(ticker, period)
                info  = get_current_price(ticker)
                if df_s is not None and len(df_s) >= 20:
                    df_s = compute_indicators(df_s)
                    sig, icon, score, reasons = generate_signal(df_s, info)
                    close = df_s["Close"].squeeze()
                    ret   = (float(close.iloc[-1]) / float(close.iloc[0]) - 1) * 100
                    results.append({
                        "ticker": ticker,
                        "name": EGX_STOCKS.get(ticker, ticker),
                        "price": float(close.iloc[-1]),
                        "return": ret,
                        "signal": sig,
                        "icon": icon,
                        "score": score,
                        "rsi": float(df_s["RSI"].iloc[-1]) if "RSI" in df_s.columns else None,
                        "df": df_s
                    })

            prog.empty()

            if results:
                # ── جدول مقارنة
                st.markdown('<div class="section-header">📋 جدول المقارنة</div>', unsafe_allow_html=True)
                for r in sorted(results, key=lambda x: x["score"], reverse=True):
                    color  = "#00d084" if r["return"] >= 0 else "#ff4757"
                    arrow  = "▲" if r["return"] >= 0 else "▼"
                    sig_cl = "signal-buy" if r["signal"] == "شراء" else "signal-sell" if "بيع" in r["signal"] else "signal-hold"

                    col_n, col_p, col_r, col_rsi, col_sc, col_sg = st.columns([2, 1, 1, 1, 1, 1])
                    with col_n:
                        st.markdown(f"**{r['name']}**<br><small style='color:#8b92a5'>{r['ticker']}</small>", unsafe_allow_html=True)
                    with col_p:
                        st.markdown(f"{r['price']:.2f} ج")
                    with col_r:
                        st.markdown(f"<span style='color:{color}'>{arrow} {r['return']:+.1f}%</span>", unsafe_allow_html=True)
                    with col_rsi:
                        rsi_color = "#ff4757" if r["rsi"] and r["rsi"] > 70 else "#00d084" if r["rsi"] and r["rsi"] < 30 else "#f0a500"
                        st.markdown(f"<span style='color:{rsi_color}'>{r['rsi']:.1f if r['rsi'] else '—'}</span>", unsafe_allow_html=True)
                    with col_sc:
                        st.markdown(f"{r['score']}/100")
                    with col_sg:
                        st.markdown(f"<span class='{sig_cl}'>{r['icon']} {r['signal']}</span>", unsafe_allow_html=True)
                    st.divider()

                # ── مقارنة الأداء
                st.markdown('<div class="section-header">📈 مقارنة الأداء النسبي</div>', unsafe_allow_html=True)
                fig_comp = go.Figure()
                for r in results:
                    close = r["df"]["Close"].squeeze()
                    norm  = (close / float(close.iloc[0]) - 1) * 100
                    fig_comp.add_trace(go.Scatter(
                        x=r["df"].index, y=norm,
                        name=r["name"], mode="lines", line=dict(width=2)
                    ))
                fig_comp.add_hline(y=0, line_dash="dot", line_color="white", opacity=0.3)
                fig_comp.update_layout(
                    paper_bgcolor="#0e1117", plot_bgcolor="#131720",
                    font=dict(color="#8b92a5"), height=400,
                    yaxis_title="العائد %",
                    margin=dict(l=10, r=10, t=10, b=10),
                    xaxis=dict(gridcolor="#1e2330"),
                    yaxis=dict(gridcolor="#1e2330"),
                )
                st.plotly_chart(fig_comp, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# صفحة: ترشيحات اليوم
# ══════════════════════════════════════════════════════════════════════════════
elif page == "📋 ترشيحات اليوم":
    st.markdown('<div class="header-title">📋 ترشيحات اليوم</div>', unsafe_allow_html=True)
    st.markdown('<div class="header-sub">أقوى الأسهم بناءً على التحليل التقني الآلي</div>', unsafe_allow_html=True)

    if st.button("🚀 تشغيل الفلتر الآن", key="run_screener"):
        st.markdown('<div class="section-header">⏳ جاري تحليل الأسهم...</div>', unsafe_allow_html=True)

        all_tickers = [t for t in EGX_STOCKS.keys() if not t.startswith("^")]
        results_s   = []
        prog_s      = st.progress(0)
        status_txt  = st.empty()

        for i, ticker in enumerate(all_tickers):
            prog_s.progress((i + 1) / len(all_tickers))
            status_txt.text(f"يتم تحليل: {ticker} ({i+1}/{len(all_tickers)})")
            res = screener_score(ticker)
            if res:
                results_s.append(res)

        prog_s.empty()
        status_txt.empty()

        if results_s:
            buy_list  = [r for r in results_s if r["signal"] == "شراء"]
            hold_list = [r for r in results_s if r["signal"] == "انتظار"]
            sell_list = [r for r in results_s if "بيع" in r["signal"]]

            buy_list.sort(key=lambda x: x["score"], reverse=True)

            st.markdown(f'<div class="section-header">🟢 أسهم الشراء ({len(buy_list)} سهم)</div>', unsafe_allow_html=True)
            for r in buy_list:
                ret_color = "#00d084" if r["ret_1m"] >= 0 else "#ff4757"
                st.markdown(f"""
                <div class="stock-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <strong style="color:white; font-size:16px;">{r['name']}</strong>
                            <span style="color:#8b92a5; font-size:12px; margin-right:8px;">{r['ticker']}</span>
                        </div>
                        <span class="signal-buy">🟢 شراء — {r['score']}/100</span>
                    </div>
                    <div style="margin-top:8px; display:flex; gap:20px; font-size:13px; color:#8b92a5;">
                        <span>السعر: <strong style="color:white;">{r['price']:.2f} ج</strong></span>
                        <span>شهر: <strong style="color:{ret_color};">{r['ret_1m']:+.1f}%</strong></span>
                        <span>3 أشهر: <strong style="color:{'#00d084' if r['ret_3m']>=0 else '#ff4757'};">{r['ret_3m']:+.1f}%</strong></span>
                        <span>RSI: <strong style="color:white;">{r['rsi']:.1f if r['rsi'] else '—'}</strong></span>
                    </div>
                </div>""", unsafe_allow_html=True)

            st.markdown(f'<div class="section-header">🟡 أسهم الانتظار ({len(hold_list)} سهم)</div>', unsafe_allow_html=True)
            for r in hold_list[:5]:
                st.markdown(f"""
                <div class="stock-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <strong style="color:white;">{r['name']}</strong>
                            <span style="color:#8b92a5; font-size:12px; margin-right:8px;">{r['ticker']}</span>
                        </div>
                        <span class="signal-hold">🟡 انتظار — {r['score']}/100</span>
                    </div>
                </div>""", unsafe_allow_html=True)

            st.markdown(f'<div class="section-header">🔴 أسهم يُنصح بتجنبها ({len(sell_list)} سهم)</div>', unsafe_allow_html=True)
            for r in sell_list[:5]:
                st.markdown(f"""
                <div class="stock-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <div>
                            <strong style="color:white;">{r['name']}</strong>
                            <span style="color:#8b92a5; font-size:12px; margin-right:8px;">{r['ticker']}</span>
                        </div>
                        <span class="signal-sell">🔴 تجنب — {r['score']}/100</span>
                    </div>
                </div>""", unsafe_allow_html=True)

    else:
        st.markdown("""
        <div style="text-align:center; padding: 60px 20px; color: #8b92a5;">
            <div style="font-size: 60px;">🔍</div>
            <div style="font-size: 20px; color: white; margin: 16px 0;">اضغط زر التشغيل لبدء الفلتر</div>
            <div style="font-size: 14px;">سيتم تحليل جميع أسهم EGX تقنياً وترتيبها حسب قوة الإشارة</div>
        </div>""", unsafe_allow_html=True)
