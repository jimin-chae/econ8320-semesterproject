

# Actual Dashboard
#run: "streamlit run app.py" in termianl

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from series_config import SERIES, STAGE_ORDER, BASE_MONTH, REAL_WAGE_ID

st.set_page_config(page_title="Food Supply Chain Labor", page_icon="🥫", layout="wide")

DATA_FILE = Path(__file__).parent / "data" / "labor_data.csv"
FINDINGS_FILE = Path(__file__).parent / "findings.md"

CHAIN_IDS = [sid for sid, m in SERIES.items()
             if m["kind"] == "employment" and m["stage"] in STAGE_ORDER]
COLORS = {m["name"]: m["color"] for m in SERIES.values()}


@st.cache_data(ttl=3600)
def load_data():
    return pd.read_csv(DATA_FILE, parse_dates=["date"])

def one_series(df, sid):
    return df[df.series_id == sid].sort_values("date")

def latest(df, sid):
    """Most recent month that has a value."""
    s = one_series(df, sid).dropna(subset=["value"])
    return s.iloc[-1]


def month(d):
    return d.strftime("%b %Y")

def tidy(fig, y_title):
    fig.update_layout(template="plotly_white", hovermode="x unified", height=420,
                      legend=dict(orientation="h", y=1.1, title=None),
                      margin=dict(l=10, r=10, t=40, b=10))
    fig.update_yaxes(title=y_title)
    fig.update_xaxes(title=None)
    return fig


if not DATA_FILE.exists():
    st.error("No data yet. Run `python fetch_bls.py` first.")
    st.stop()

all_data = load_data()

#sidebarfilters
st.sidebar.title("Filters")
months = sorted(all_data.date.unique())
start, end = st.sidebar.select_slider("Date range", options=months,
                                      value=(months[0], months[-1]), format_func=month)
stages = st.sidebar.multiselect("Supply chain stages", STAGE_ORDER, default=STAGE_ORDER)

df = all_data[(all_data.date >= start) & (all_data.date <= end)]
chain_ids = [sid for sid in CHAIN_IDS if SERIES[sid]["stage"] in stages]

jobs = latest(all_data, "CES0000000001")
st.sidebar.caption(f"Jobs data through **{month(jobs.date)}**. "
                   "Source: U.S. Bureau of Labor Statistics.")

#dashboard header:
st.title("Labor Across the U.S. Food Supply Chain")
st.write("How jobs, wages and prices have changed at each step that gets food to your "
         "table: processing → freight → wholesale → grocery stores → restaurants, "
         "from the COVID shock in 2020 through the 2021-2023 food inflation surge.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["Latest release", "Supply chain jobs", "Restaurant workers",
     "Food prices", "Findings", "About the data"])
#Table1
with tab1:
    unemp = latest(all_data, "LNS14000000")
    c1, c2 = st.columns(2)
    c1.metric(f"Total jobs ({month(jobs.date)})", f"{jobs.value / 1000:,.1f} million",
              f"{jobs.change:+,.0f}K vs last month")
    c2.metric(f"Unemployment rate ({month(unemp.date)})", f"{unemp.value:.1f}%")

    st.subheader("Jobs at each stage, latest month")
    cols = st.columns(3)
    for i, sid in enumerate(chain_ids):
        row = latest(all_data, sid)
        cols[i % 3].metric(SERIES[sid]["name"], f"{row.value:,.1f}K",
                           f"{row.change:+,.1f}K vs last month")
    st.caption("In thousands of jobs, seasonally adjusted. The latest month is "
               "preliminary and BLS revises it over the next two months.")
#Table2
with tab2:
    st.subheader("Jobs compared with February 2020 (= 100)")
    st.write("100 means the same number of jobs as just before COVID. "
             "90 means 10% fewer, 110 means 10% more.")
    ids = chain_ids + ["CES0000000001"]
    d = df[df.series_id.isin(ids)]
    fig = px.line(d, x="date", y="index_base", color="name", color_discrete_map=COLORS)
    fig.add_hline(y=100, line_color="lightgray")
    st.plotly_chart(tidy(fig, "Index (Feb 2020 = 100)"), width="stretch")

    # how far each stage fell, and where it is now
    rows = []
    for sid in ids:
        s = one_series(all_data, sid).dropna(subset=["index_base"])
        low = s.loc[s.index_base.idxmin()]
        rows.append({"Industry": SERIES[sid]["name"],
                     "Low point": f"{low.index_base - 100:+.1f}% ({month(low.date)})",
                     "Now vs Feb 2020": f"{s.index_base.iloc[-1] - 100:+.1f}%"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.caption("Trucking and warehousing move much more than food. They are shown "
               "as the freight backbone the food chain depends on.")
#Foodservice Labor
with tab3:
    if "Food service" not in stages:
        st.info("Add Food service in the sidebar to see this tab.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Restaurant and bar jobs")
            fig = px.line(one_series(df, "CES7072200001"), x="date", y="value")
            st.plotly_chart(tidy(fig, "Thousands of jobs"), width="stretch")
        with c2:
            st.subheader("Restaurant and hotel job openings")
            fig = px.line(one_series(df, "JTS720000000000000JOL"), x="date", y="value")
            st.plotly_chart(tidy(fig, "Thousands of openings"), width="stretch")
            st.caption("Job openings come out about a month after the jobs report.")

        st.subheader("Hourly pay: before and after inflation")
        st.write("**Paycheck** is the dollar amount. **Real** removes overall inflation "
                 "and shows pay in February 2020 dollars, i.e. what it can actually buy.")
        d = df[df.series_id.isin(["CES7072200003", REAL_WAGE_ID])].copy()
        d["pay"] = d.series_id.map({"CES7072200003": "Paycheck dollars",
                                    REAL_WAGE_ID: "Real (Feb 2020 dollars)"})
        fig = px.line(d, x="date", y="value", color="pay")
        st.plotly_chart(tidy(fig, "Dollars per hour"), width="stretch")

#Prices
with tab4:
    st.subheader("Grocery vs restaurant prices, and restaurant wages")
    st.write("Each line is the **% change from the same month a year earlier**.")
    labels = {"CUSR0000SAF11": "Grocery prices",
              "CUSR0000SEFV": "Restaurant prices",
              "CES7072200003": "Restaurant hourly pay",
              "CUSR0000SA0": "All prices"}
    d = df[df.series_id.isin(labels)].copy()
    d["line"] = d.series_id.map(labels)
    fig = px.line(d, x="date", y="yoy_pct", color="line")
    fig.add_hline(y=0, line_color="lightgray")
    st.plotly_chart(tidy(fig, "% change from a year earlier"), width="stretch")
    st.caption("Gaps are months BLS could not collect: October 2025 (federal "
               "government shutdown), and so also the yearly change for October 2026.")

# Findings 
def growth_since_feb2020(sid):
    s = one_series(all_data, sid).dropna(subset=["value"])
    base = s[s.date == BASE_MONTH].value.iloc[0]
    return (s.value.iloc[-1] / base - 1) * 100


with tab5:
    st.subheader("What the data shows")
    lows = {SERIES[sid]["name"]: one_series(all_data, sid).index_base.min() - 100
            for sid in CHAIN_IDS}
    worst = min(lows, key=lows.get)
    grocery = growth_since_feb2020("CUSR0000SAF11")
    restaurant = growth_since_feb2020("CUSR0000SEFV")
    pay = growth_since_feb2020("CES7072200003")
    prices = growth_since_feb2020("CUSR0000SA0")

    st.markdown(f"""
- **{worst}** took the biggest COVID hit: jobs fell {abs(lows[worst]):.0f}% below February 2020.
- Since February 2020, grocery prices are up **{grocery:.0f}%** and restaurant prices are up **{restaurant:.0f}%**.
- Restaurant hourly pay is up **{pay:.0f}%**, while prices overall are up **{prices:.0f}%**.
""")
    st.caption("These numbers update automatically with each new BLS release.")
    st.divider()
    if FINDINGS_FILE.exists():
        st.markdown(FINDINGS_FILE.read_text())

#Explanation
with tab6:
    st.subheader("Series used")
    table = [{"Stage": m["stage"], "Series": m["name"], "BLS ID": sid}
             for sid, m in SERIES.items()]
    st.dataframe(pd.DataFrame(table), hide_index=True, width="stretch")
    st.markdown("""
**How it updates.** A GitHub Action runs `fetch_bls.py` every weekday. When BLS has
published new data, the updated CSV is committed and this dashboard redeploys.

**Notes**
- All series are seasonally adjusted and start in January 2020.
- October 2025 is missing for the unemployment rate and most price series because of
  the federal government shutdown. Charts show a gap instead of a made-up value.
- Real wages = food-service hourly pay ÷ overall consumer prices (CPI-U all items).
""")