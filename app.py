"""
Dengue Early Warning Dashboard - Bangladesh
Shows next-month dengue alert forecasts for Bangladesh's 8 divisions,
how the model performed on 2024-2025, and which factors drive a HIGH alert.

Data: Monthly Division-Level Dengue Cases & Mortality with Climate and
Environmental Indicators in Bangladesh (2020-2025), Mendeley Data, CC BY 4.0.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Dengue Early Warning · Bangladesh", page_icon="🦟", layout="wide")

# ---------- Data ----------
@st.cache_data
def load_data():
    forecast = pd.read_csv("dashboard_data/forecast.csv")
    history = pd.read_csv("dashboard_data/history.csv")
    importance = pd.read_csv("dashboard_data/importance.csv")
    cases = pd.read_csv("dashboard_data/cases.csv")
    return forecast, history, importance, cases

forecast, history, importance, cases = load_data()

ALERT_ORDER = ["Very Low", "Low", "Medium", "High"]
ALERT_COLOURS = {"Very Low": "#4CAF50", "Low": "#C0CA33", "Medium": "#FFA000", "High": "#D32F2F"}

# Approximate coordinates of each division's headquarters city (for the map)
COORDS = {
    "Barishal": (22.70, 90.37), "Chattogram": (22.36, 91.78), "Dhaka": (23.81, 90.41),
    "Khulna": (22.85, 89.54), "Mymensingh": (24.75, 90.41), "Rajshahi": (24.37, 88.60),
    "Rangpur": (25.74, 89.25), "Sylhet": (24.89, 91.87),
}

# Readable names for model features
FEATURE_NAMES = {
    "log_Infected": "Cases this month", "log_Death": "Deaths this month",
    "log_Infected_lag1": "Cases last month", "log_Infected_lag2": "Cases 2 months ago",
    "Pressure": "Air pressure", "Temperature": "Temperature", "Humidity": "Humidity",
    "Temperature_lag1": "Temperature last month", "Temperature_lag2": "Temperature 2 months ago",
    "Humidity_lag1": "Humidity last month", "Humidity_lag2": "Humidity 2 months ago",
    "Month_num": "Month of the year", "Class_num": "Current alert level",
    "Pollution_num": "Air pollution level", "Density_num": "Population density",
}

forecast["Lat"] = forecast["Division"].map(lambda d: COORDS[d][0])
forecast["Lon"] = forecast["Division"].map(lambda d: COORDS[d][1])
data_month = forecast["Data month"].iloc[0]
next_month = (pd.to_datetime(data_month, format="%B %Y") + pd.DateOffset(months=1)).strftime("%B %Y")

# ---------- Header ----------
st.title("🦟 Dengue Early Warning: Bangladesh")
st.markdown(
    f"Predicts each division's **dengue alert level one month ahead** from recent cases and climate data. "
    f"Latest data: **{data_month}** → forecast for **{next_month}**."
)

# ---------- Key numbers ----------
cases["Year"] = cases["Date"].str[:4].astype(int)
latest_year = cases["Year"].max()
year_cases = cases[cases["Year"] == latest_year]
outside_share = 1 - year_cases.loc[year_cases["Division"] == "Dhaka", "Infected"].sum() / year_cases["Infected"].sum()
n_high = (forecast["Predicted next-month alert"] == "High").sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric(f"Divisions forecast HIGH ({next_month})", f"{n_high} of 8")
c2.metric(f"Cases outside Dhaka division ({latest_year})", f"{outside_share:.0%}")
c3.metric("Rising outbreaks warned of (2024–25 test)", "74%", help="23 of 31 months where the alert level rose. A 'same as last month' forecast catches 0%.")
c4.metric("Predictions within one alert level", "99.5%", help="On 192 test months, 2024–2025.")

st.divider()

# ---------- Forecast map + cards ----------
left, right = st.columns([1.1, 1])

with left:
    st.subheader(f"Forecast for {next_month}")
    fig_map = go.Figure()
    for level in ALERT_ORDER:
        sub = forecast[forecast["Predicted next-month alert"] == level]
        if sub.empty:
            continue
        fig_map.add_trace(go.Scattergeo(
            lat=sub["Lat"], lon=sub["Lon"], text=sub["Division"], mode="markers+text",
            textposition="top center", name=level,
            marker=dict(size=26, color=ALERT_COLOURS[level], line=dict(width=1, color="white")),
            customdata=sub[["Current alert", "Probability of HIGH"]].values,
            hovertemplate="<b>%{text}</b><br>Forecast: " + level +
                          "<br>Current: %{customdata[0]}<br>P(High): %{customdata[1]:.0%}<extra></extra>",
        ))
    fig_map.update_geos(
        lataxis_range=[20.5, 26.8], lonaxis_range=[87.8, 92.8],
        showcountries=True, countrycolor="#999", showland=True, landcolor="#f2f2f2",
        showocean=True, oceancolor="#dbe9f6", showrivers=True, rivercolor="#9cc3e6",
        resolution=50, projection_type="mercator",
    )
    fig_map.update_layout(height=520, margin=dict(l=0, r=0, t=10, b=0),
                          legend=dict(title="Forecast alert", orientation="h", y=-0.05))
    st.plotly_chart(fig_map, width="stretch")
    st.caption("Markers are placed at each division's headquarters city.")

with right:
    st.subheader("Division by division")
    ranked = forecast.assign(order=forecast["Predicted next-month alert"].map(ALERT_ORDER.index)) \
                     .sort_values(["order", "Probability of HIGH"], ascending=False)
    for _, row in ranked.iterrows():
        level = row["Predicted next-month alert"]
        arrow = "→"
        if ALERT_ORDER.index(level) > ALERT_ORDER.index(row["Current alert"]):
            arrow = "↑"
        elif ALERT_ORDER.index(level) < ALERT_ORDER.index(row["Current alert"]):
            arrow = "↓"
        st.markdown(
            f"<div style='border-left:8px solid {ALERT_COLOURS[level]};padding:6px 12px;margin-bottom:6px;"
            f"background:rgba(128,128,128,0.08);border-radius:4px'>"
            f"<b>{row['Division']}</b> &nbsp; {row['Current alert']} {arrow} <b>{level}</b>"
            f"<span style='float:right'>P(High): {row['Probability of HIGH']:.0%}</span></div>",
            unsafe_allow_html=True,
        )

st.divider()

# ---------- Division explorer ----------
st.subheader("Explore a division")
division = st.selectbox("Choose a division", sorted(forecast["Division"].unique()), index=0)

col_a, col_b = st.columns([1.4, 1])
with col_a:
    d_cases = cases[cases["Division"] == division].copy()
    d_cases["Date"] = pd.to_datetime(d_cases["Date"])
    fig_cases = px.line(d_cases, x="Date", y="Infected", log_y=True,
                        title=f"Monthly dengue cases in {division} (log scale)")
    fig_cases.update_traces(line_color="#D32F2F")
    fig_cases.update_layout(height=380, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig_cases, width="stretch")

with col_b:
    d_hist = history[history["Division"] == division].copy()
    correct = (d_hist["Actual alert"] == d_hist["Predicted alert"]).mean()
    st.markdown(f"**Model vs reality, 2024–2025:** correct in **{correct:.0%}** of months")
    d_hist["Match"] = (d_hist["Actual alert"] == d_hist["Predicted alert"]).map({True: "✅", False: "❌"})
    st.dataframe(d_hist[["Month", "Actual alert", "Predicted alert", "Match"]].iloc[::-1],
                 hide_index=True, height=330, width="stretch")

st.divider()

# ---------- What drives a HIGH alert ----------
st.subheader("What drives a HIGH alert?")
top = importance.head(10).copy()
top["Feature"] = top["Feature"].map(lambda f: FEATURE_NAMES.get(f, f.replace("Div_", "Division: ")))
fig_imp = px.bar(top.iloc[::-1], x="Importance", y="Feature", orientation="h",
                 labels={"Importance": "Average influence on a HIGH prediction (SHAP)", "Feature": ""})
fig_imp.update_traces(marker_color="#D32F2F")
fig_imp.update_layout(height=420, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig_imp, width="stretch")
st.markdown(
    "- **Current cases and deaths** are the strongest signals: outbreaks that are already growing tend to persist.\n"
    "- **Low air pressure** pushes towards a High alert. It tracks the monsoon season, which the dataset has no rainfall column for.\n"
    "- **Higher temperature** also raises risk, consistent with faster mosquito breeding."
)

# ---------- About ----------
with st.expander("About this project, data and limitations"):
    st.markdown(
        """
**Model:** XGBoost classifier predicting next month's alert level (Very Low / Low / Medium / High) from this month's
cases, deaths and alert level, the previous two months' cases and climate, month of the year, division, pollution and
population density. Trained on 2020–2023 and tested on 2024–2025 (time-based split, so the model never sees the future).

**Results on 2024–2025:** 66% accuracy (same as a "same as last month" forecast), but it warned of **74% of rising
outbreaks**, which persistence cannot do, and was within one alert level 99.5% of the time. It adds the most value in
divisions where dengue levels change more often from month to month.

**Limitations:** monthly division-level data only; no rainfall data; small test set (192 months, 31 rises); alert
levels are defined by the dataset from both infection and death rates. This is a research prototype, not an official
public-health tool.

**Data:** *Monthly Division-Level Dengue Cases & Mortality with Climate and Environmental Indicators in Bangladesh
(2020–2025)*, Mendeley Data, DOI 10.17632/cgwjshkx5k.2, CC BY 4.0.

**Author:** Sabah Azrin Karim · [GitHub](https://github.com/Sabah5552) · [LinkedIn](https://www.linkedin.com/in/sabah-azrin-karim-387bb4215)
"""
    )
