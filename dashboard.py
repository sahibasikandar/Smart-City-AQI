"""
Smart City Air Quality Monitoring System
Professional Streamlit Dashboard

Run:
    streamlit run dashboard.py
"""

import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
import snowflake.connector

load_dotenv()

st.set_page_config(
    page_title="Smart City AQI | Pakistan",
    page_icon="🌫️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -------------------------------------------------------------------
# Theme / professional UI
# -------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }

    .stApp {
        background:
            radial-gradient(circle at 10% 0%, rgba(36, 99, 235, .12), transparent 28%),
            radial-gradient(circle at 90% 10%, rgba(20, 184, 166, .08), transparent 25%),
            #0a0f1a;
        color: #e5e7eb;
    }

    [data-testid="stSidebar"] {
        background: #0d1422;
        border-right: 1px solid rgba(255,255,255,.07);
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] label {
        color: #e5e7eb !important;
    }

    .block-container {
        max-width: 1500px;
        padding-top: 1.4rem;
        padding-bottom: 3rem;
    }

    .hero {
        position: relative;
        overflow: hidden;
        padding: 28px 30px;
        border: 1px solid rgba(255,255,255,.08);
        border-radius: 22px;
        background: linear-gradient(135deg, #111c31 0%, #0c1424 60%, #101a2c 100%);
        box-shadow: 0 18px 50px rgba(0,0,0,.22);
        margin-bottom: 18px;
    }

    .hero:after {
        content: "";
        position: absolute;
        width: 240px;
        height: 240px;
        right: -80px;
        top: -120px;
        border-radius: 50%;
        background: rgba(45, 212, 191, .08);
    }

    .hero-title {
        font-size: 2rem;
        font-weight: 800;
        letter-spacing: -.04em;
        color: #f8fafc;
        margin: 0;
    }

    .hero-subtitle {
        color: #94a3b8;
        margin-top: 7px;
        font-size: .93rem;
    }

    .hero-meta {
        display: flex;
        align-items: center;
        gap: 9px;
        color: #cbd5e1;
        font-size: .82rem;
        margin-top: 16px;
    }

    .live-dot {
        width: 9px;
        height: 9px;
        background: #22c55e;
        border-radius: 50%;
        display: inline-block;
        box-shadow: 0 0 0 6px rgba(34,197,94,.12);
    }

    .section-title {
        color: #f8fafc;
        font-size: 1.15rem;
        font-weight: 700;
        margin: 25px 0 12px 0;
    }

    .section-caption {
        color: #64748b;
        font-size: .78rem;
        margin-top: -7px;
        margin-bottom: 14px;
    }

    .kpi {
        background: linear-gradient(145deg, #111827, #0f172a);
        border: 1px solid rgba(255,255,255,.07);
        border-radius: 18px;
        padding: 18px 20px;
        min-height: 126px;
        box-shadow: 0 10px 30px rgba(0,0,0,.14);
    }

    .kpi-label {
        color: #94a3b8;
        font-size: .74rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: .06em;
    }

    .kpi-value {
        color: #f8fafc;
        font-size: 1.85rem;
        font-weight: 800;
        margin-top: 8px;
    }

    .kpi-note {
        color: #64748b;
        font-size: .76rem;
        margin-top: 3px;
    }

    .status-card {
        background: #111827;
        border: 1px solid rgba(255,255,255,.07);
        border-radius: 18px;
        padding: 18px;
        min-height: 170px;
        box-shadow: 0 10px 30px rgba(0,0,0,.13);
    }

    .status-city {
        color: #f8fafc;
        font-size: 1rem;
        font-weight: 700;
    }

    .status-aqi {
        font-size: 2rem;
        font-weight: 800;
        line-height: 1;
    }

    .status-label {
        font-size: .78rem;
        font-weight: 700;
        margin-top: 8px;
    }

    .status-advice {
        color: #94a3b8;
        font-size: .77rem;
        line-height: 1.45;
        margin-top: 10px;
    }

    .summary {
        border-radius: 18px;
        padding: 18px 22px;
        border: 1px solid rgba(255,255,255,.08);
        background: linear-gradient(135deg, rgba(30,41,59,.9), rgba(15,23,42,.92));
        margin: 10px 0 18px;
    }

    .summary-main {
        color: #f8fafc;
        font-weight: 700;
        font-size: 1.02rem;
    }

    .summary-sub {
        color: #94a3b8;
        font-size: .8rem;
        margin-top: 5px;
    }

    .legend {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 9px;
        margin: 10px 0 20px;
    }

    .legend-item {
        padding: 11px 13px;
        border-radius: 12px;
        border: 1px solid rgba(255,255,255,.06);
        background: rgba(15,23,42,.72);
    }

    .legend-name {
        font-size: .74rem;
        font-weight: 700;
    }

    .legend-range {
        color: #94a3b8;
        font-size: .7rem;
        margin-top: 3px;
    }

    .panel {
        background: rgba(15,23,42,.78);
        border: 1px solid rgba(255,255,255,.07);
        border-radius: 18px;
        padding: 8px 8px 4px;
    }

    .footer {
        text-align: center;
        color: #475569;
        font-size: .72rem;
        padding: 24px 0 8px;
    }

    div[data-testid="stMetric"] {
        background: transparent;
    }

    @media (max-width: 900px) {
        .legend { grid-template-columns: repeat(2, 1fr); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------
# AQI logic
# -------------------------------------------------------------------
AQI_LEVELS = [
    (0, 50, "Good", "#22c55e", "Air quality is good. Outdoor activities are fine."),
    (51, 100, "Moderate", "#eab308", "Generally acceptable; unusually sensitive people may notice effects."),
    (101, 150, "Unhealthy for sensitive groups", "#f97316",
     "Children, elderly people, and sensitive individuals should reduce prolonged outdoor activity."),
    (151, 200, "Unhealthy", "#ef4444",
     "Everyone may experience health effects. Consider reducing outdoor activity."),
    (201, 300, "Very Unhealthy", "#a855f7",
     "Avoid prolonged outdoor activity, especially for sensitive groups."),
    (301, 500, "Hazardous", "#7f1d1d",
     "Avoid outdoor activity and follow local health guidance."),
]


def aqi_info(value):
    if pd.isna(value):
        return "No data", "#475569", "No recent reading available."
    value = float(value)
    for low, high, label, color, advice in AQI_LEVELS:
        if low <= value <= high:
            return label, color, advice
    return "Hazardous", "#7f1d1d", "Avoid outdoor activity and follow local health guidance."


# -------------------------------------------------------------------
# Snowflake
# -------------------------------------------------------------------
@st.cache_resource
def get_connection():
    return snowflake.connector.connect(
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database="SMART_CITY_AQI",
    )


@st.cache_data(ttl=30)
def query_city_daily():
    conn = get_connection()
    return pd.read_sql(
        """
        SELECT *
        FROM ANALYTICS.CITY_DAILY
        WHERE REPORT_DATE = (
            SELECT MAX(REPORT_DATE)
            FROM ANALYTICS.CITY_DAILY
        )
        """,
        conn,
    )


@st.cache_data(ttl=30)
def query_recent_readings():
    conn = get_connection()
    return pd.read_sql(
        """
        SELECT SENSOR_ID, CITY, AQI_VALUE, HEALTH_RISK, RECORDED_AT
        FROM CLEAN.AQI_CLEAN
        WHERE RECORDED_AT >= DATEADD(hour, -6, CURRENT_TIMESTAMP())
        ORDER BY RECORDED_AT
        """,
        conn,
    )


# -------------------------------------------------------------------
# Header
# -------------------------------------------------------------------
now = datetime.now()

st.markdown(
    f"""
    <div class="hero">
        <div class="hero-title">🌫️ Smart City Air Quality</div>
        <div class="hero-subtitle">
            Real-time environmental intelligence for smarter, healthier cities
        </div>
        <div class="hero-meta">
            <span class="live-dot"></span>
            Live monitoring &nbsp;•&nbsp;
            Pakistan &nbsp;•&nbsp;
            {now.strftime("%A, %d %B %Y")} &nbsp;•&nbsp;
            {now.strftime("%I:%M:%S %p")}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# -------------------------------------------------------------------
# Sidebar
# -------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ⚙️ Dashboard Controls")
    st.caption("Use these controls to explore the latest sensor data.")

    if st.button("🔄 Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()

    st.markdown("### AQI Reference")
    for low, high, label, color, _ in AQI_LEVELS:
        st.markdown(
            f"""
            <div style="margin:7px 0; font-size:.78rem;">
                <span style="display:inline-block;width:9px;height:9px;border-radius:50%;
                background:{color};margin-right:7px;"></span>
                <b style="color:#e2e8f0;">{label}</b>
                <span style="color:#64748b;"> ({low}–{high})</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.divider()
    st.caption("Data sources")
    st.caption("• Snowflake ANALYTICS.CITY_DAILY")
    st.caption("• Snowflake CLEAN.AQI_CLEAN")
    st.caption("• Live IoT sensor readings")

# -------------------------------------------------------------------
# Load data
# -------------------------------------------------------------------
try:
    city_daily = query_city_daily()
    recent = query_recent_readings()
except Exception as exc:
    st.error("Unable to connect to Snowflake.")
    st.code(str(exc))
    st.info("Check your .env credentials and Snowflake warehouse/database settings.")
    st.stop()

# Normalize columns
city_daily.columns = [c.upper() for c in city_daily.columns]
recent.columns = [c.upper() for c in recent.columns]

# -------------------------------------------------------------------
# Filters
# -------------------------------------------------------------------
available_cities = sorted(
    recent["CITY"].dropna().astype(str).unique().tolist()
) if not recent.empty and "CITY" in recent.columns else []

with st.sidebar:
    st.markdown("### 🏙️ City Filter")
    selected_cities = st.multiselect(
        "Show cities",
        available_cities,
        default=available_cities,
        label_visibility="collapsed",
    )

filtered_recent = (
    recent[recent["CITY"].isin(selected_cities)]
    if selected_cities
    else recent
)

filtered_daily = (
    city_daily[city_daily["CITY"].isin(selected_cities)]
    if selected_cities
    else city_daily
)

# -------------------------------------------------------------------
# Summary
# -------------------------------------------------------------------
if not filtered_daily.empty and filtered_daily["AVG_AQI"].notna().any():
    worst = filtered_daily.loc[filtered_daily["AVG_AQI"].idxmax()]
    worst_label, worst_color, worst_advice = aqi_info(worst["AVG_AQI"])

    st.markdown(
        f"""
        <div class="summary" style="border-color:{worst_color}55;">
            <div class="summary-main">
                🚨 Highest pollution detected in {worst["CITY"]} —
                AQI {float(worst["AVG_AQI"]):.0f} · {worst_label}
            </div>
            <div class="summary-sub">{worst_advice}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    st.info("No air-quality data is available for the selected cities.")

# -------------------------------------------------------------------
# AQI legend
# -------------------------------------------------------------------
st.markdown('<div class="section-title">AQI Health Guide</div>', unsafe_allow_html=True)

legend_html = '<div class="legend">'
for low, high, label, color, _ in AQI_LEVELS:
    legend_html += (
        f'<div class="legend-item" style="border-color:{color}55;">'
        f'<div class="legend-name" style="color:{color};">{label}</div>'
        f'<div class="legend-range">AQI {low}\u2013{high}</div>'
        f'</div>'
    )
legend_html += "</div>"

st.markdown(legend_html, unsafe_allow_html=True)

# -------------------------------------------------------------------
# KPIs
# -------------------------------------------------------------------
if not filtered_daily.empty and filtered_daily["AVG_AQI"].notna().any():
    highest = filtered_daily.loc[filtered_daily["AVG_AQI"].idxmax()]
    highest_city = str(highest["CITY"])
    highest_aqi = float(highest["AVG_AQI"])
else:
    highest_city, highest_aqi = "N/A", 0

total_readings = (
    int(filtered_daily["READING_COUNT"].sum())
    if not filtered_daily.empty and "READING_COUNT" in filtered_daily.columns
    else 0
)

cities_tracked = (
    int(filtered_daily["CITY"].nunique())
    if not filtered_daily.empty and "CITY" in filtered_daily.columns
    else 0
)

if not filtered_recent.empty and "HEALTH_RISK" in filtered_recent.columns:
    risk_series = filtered_recent["HEALTH_RISK"].astype(str).str.upper()
    danger_pct = float(risk_series.isin(["HIGH", "CRITICAL"]).mean() * 100)
    clean_pct = float((risk_series == "LOW").mean() * 100)
else:
    danger_pct, clean_pct = 0, 0

st.markdown('<div class="section-title">City Health Overview</div>', unsafe_allow_html=True)
k1, k2, k3, k4 = st.columns(4)

kpis = [
    (k1, "Most polluted city", highest_city, f"AQI {highest_aqi:.0f}", "#ef4444"),
    (k2, "Sensor readings today", f"{total_readings:,}", f"{cities_tracked} cities monitored", "#38bdf8"),
    (k3, "Danger-zone readings", f"{danger_pct:.0f}%", "last 6 hours", "#f97316"),
    (k4, "Low-risk readings", f"{clean_pct:.0f}%", "last 6 hours", "#22c55e"),
]

for col, label, value, note, accent in kpis:
    col.markdown(
        f"""
        <div class="kpi" style="border-top:2px solid {accent};">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-note" style="color:{accent};">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# -------------------------------------------------------------------
# City cards
# -------------------------------------------------------------------
st.markdown('<div class="section-title">🏙️ Air Quality by City</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-caption">Health status and practical guidance based on the current AQI.</div>',
    unsafe_allow_html=True,
)

# Only keep cities that actually have AQI data
cards_data = filtered_daily.dropna(subset=["AVG_AQI"])

if not cards_data.empty:
    ordered = cards_data.sort_values("AVG_AQI", ascending=False)
    card_cols = st.columns(3)

    for i, (_, row) in enumerate(ordered.iterrows()):
        label, color, advice = aqi_info(row["AVG_AQI"])
        value = f'{float(row["AVG_AQI"]):.0f}'

        with card_cols[i % 3]:
            st.markdown(
                f"""
                <div class="status-card">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;">
                        <div class="status-city">{row["CITY"]}</div>
                        <div class="status-aqi" style="color:{color};">{value}</div>
                    </div>
                    <div class="status-label" style="color:{color};">{label}</div>
                    <div class="status-advice">💡 {advice}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
else:
    st.info("No city data available for the selected filters.")

# -------------------------------------------------------------------
# Charts
# -------------------------------------------------------------------
chart_left, chart_right = st.columns([1, 1.45])

with chart_left:
    st.markdown('<div class="section-title">📊 AQI Comparison</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-caption">Higher bars indicate more polluted air.</div>',
        unsafe_allow_html=True,
    )

    if not filtered_daily.empty and filtered_daily["AVG_AQI"].notna().any():
        plot_df = filtered_daily.dropna(subset=["AVG_AQI"]).sort_values("AVG_AQI")

        fig = go.Figure(
            go.Bar(
                x=plot_df["AVG_AQI"],
                y=plot_df["CITY"],
                orientation="h",
                text=[f"{v:.0f}" for v in plot_df["AVG_AQI"]],
                textposition="outside",
                marker_color=[aqi_info(v)[1] for v in plot_df["AVG_AQI"]],
                hovertemplate="<b>%{y}</b><br>AQI: %{x:.0f}<extra></extra>",
            )
        )

        fig.update_layout(
            height=390,
            margin=dict(l=10, r=40, t=15, b=10),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#cbd5e1"),
            xaxis=dict(
                title="AQI",
                gridcolor="rgba(148,163,184,.10)",
                zeroline=False,
            ),
            yaxis=dict(
                title="",
                gridcolor="rgba(0,0,0,0)",
            ),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No AQI comparison data available.")

with chart_right:
    st.markdown('<div class="section-title">📈 Live Sensor Trend</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="section-caption">AQI readings recorded during the last six hours.</div>',
        unsafe_allow_html=True,
    )

    if not filtered_recent.empty:
        pivot = (
            filtered_recent.pivot_table(
                index="RECORDED_AT",
                columns="SENSOR_ID",
                values="AQI_VALUE",
                aggfunc="mean",
            )
            .sort_index()
        )

        fig2 = go.Figure()
        for sensor in pivot.columns:
            fig2.add_trace(
                go.Scatter(
                    x=pivot.index,
                    y=pivot[sensor],
                    mode="lines+markers",
                    name=str(sensor),
                    line=dict(width=2),
                    marker=dict(size=4),
                    hovertemplate="%{y:.0f} AQI<extra>%{fullData.name}</extra>",
                )
            )

        fig2.update_layout(
            height=390,
            margin=dict(l=10, r=10, t=15, b=10),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#cbd5e1"),
            xaxis=dict(gridcolor="rgba(148,163,184,.10)"),
            yaxis=dict(title="AQI", gridcolor="rgba(148,163,184,.10)"),
            legend=dict(
                orientation="h",
                y=-0.22,
                font=dict(size=9),
            ),
            hovermode="x unified",
        )
        st.plotly_chart(fig2, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No recent sensor readings available.")

# -------------------------------------------------------------------
# Recent readings table
# -------------------------------------------------------------------
# -------------------------------------------------------------------
# Recent readings table
# -------------------------------------------------------------------
st.markdown('<div class="section-title">📋 Latest Sensor Readings</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="section-caption">Most recent readings from the selected cities.</div>',
    unsafe_allow_html=True,
)

RISK_COLORS = {
    "LOW": "#22c55e",
    "MEDIUM": "#eab308",
    "HIGH": "#f97316",
    "CRITICAL": "#ef4444",
}

if not filtered_recent.empty:
    display_df = filtered_recent.copy().sort_values("RECORDED_AT", ascending=False)

    display_df["AQI_STATUS"] = display_df["AQI_VALUE"].apply(lambda x: aqi_info(x)[0])
    display_df["AQI_COLOR"] = display_df["AQI_VALUE"].apply(lambda x: aqi_info(x)[1])
    display_df["AQI"] = display_df["AQI_VALUE"].round(0).astype("Int64")
    display_df["RECORDED_AT"] = pd.to_datetime(
        display_df["RECORDED_AT"]
    ).dt.strftime("%d %b %Y, %I:%M:%S %p")

    display_df = display_df.rename(
        columns={
            "SENSOR_ID": "Sensor",
            "CITY": "City",
            "RECORDED_AT": "Time Recorded",
            "HEALTH_RISK": "Sensor Risk",
        }
    )

    cell = "padding:9px 12px; border-bottom:1px solid rgba(255,255,255,.06);"

    rows_html = ""
    for _, r in display_df.head(200).iterrows():
        risk = str(r["Sensor Risk"]).upper()
        risk_color = RISK_COLORS.get(risk, "#94a3b8")
        aqi_color = r["AQI_COLOR"]

        rows_html += (
            f'<tr>'
            f'<td style="{cell}">{r["Sensor"]}</td>'
            f'<td style="{cell}">{r["City"]}</td>'
            f'<td style="{cell} text-align:right; font-weight:700;">{r["AQI"]}</td>'
            f'<td style="{cell}">'
            f'<span style="display:inline-block;width:8px;height:8px;border-radius:50%;'
            f'background:{aqi_color};margin-right:7px;"></span>'
            f'<span style="color:{aqi_color}; font-weight:700;">{r["AQI_STATUS"]}</span>'
            f'</td>'
            f'<td style="{cell} color:{risk_color}; font-weight:700;">{risk}</td>'
            f'<td style="{cell} color:#94a3b8;">{r["Time Recorded"]}</td>'
            f'</tr>'
        )

    table_html = f"""
    <div style="overflow-x:auto; border-radius:14px; border:1px solid rgba(255,255,255,.07);">
    <table style="width:100%; border-collapse:collapse; font-size:.85rem; color:#e5e7eb;">
        <thead>
            <tr style="background:rgba(255,255,255,.03); text-align:left;">
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em;">Sensor</th>
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em;">City</th>
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em; text-align:right;">AQI</th>
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em;">AQI Status</th>
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em;">Sensor Risk</th>
                <th style="{cell} color:#94a3b8; font-size:.74rem; text-transform:uppercase; letter-spacing:.05em;">Time Recorded</th>
            </tr>
        </thead>
        <tbody>
            {rows_html}
        </tbody>
    </table>
    </div>
    """
    st.markdown(table_html, unsafe_allow_html=True)
else:
    st.info("No readings to display for the selected cities.")

# -------------------------------------------------------------------
# Footer
# -------------------------------------------------------------------
if not filtered_recent.empty:
    earliest = pd.to_datetime(filtered_recent["RECORDED_AT"].min())
    latest = pd.to_datetime(filtered_recent["RECORDED_AT"].max())
    st.caption(
        f"Data window: {earliest.strftime('%d %b %Y, %I:%M %p')} → "
        f"{latest.strftime('%d %b %Y, %I:%M %p')}"
    )

st.markdown(
    '<div class="footer">Smart City Air Quality Monitoring System · Snowflake + Streamlit + Plotly</div>',
    unsafe_allow_html=True,
)