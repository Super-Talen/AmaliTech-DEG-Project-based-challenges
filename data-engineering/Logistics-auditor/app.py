"""
Veridi Logistics - Delivery Performance Audit dashboard (Streamlit).

Run locally:   streamlit run app.py
Data:          dashboard_data.csv + state_points.csv (both created by delivery_audit.ipynb)
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Data files sit next to this script (works locally and on Streamlit Cloud, whatever the working folder)
APP_FOLDER = Path(__file__).parent

st.set_page_config(page_title="Veridi Delivery Audit", page_icon="🚚", layout="wide")

# Same colours as the notebook, so the dashboard and the report look like one product
BLUE, ORANGE, GREY, RED = "#257de0", "#f47230", "#c2c2c2", "#ec4647"
STATUS_COLORS = {"On Time": "#0aac23", "Late": "#f18a59", "Super Late": "#dc3c3d"}
STATUS_ORDER = ["On Time", "Late", "Super Late"]
REGION_ORDER = ["North", "Northeast", "Center-West", "Southeast", "South"]


@st.cache_data
def load_orders():
    # One row per order, already cleaned in the notebook
    orders = pd.read_csv(APP_FOLDER / "dashboard_data.csv")
    orders["is_late"] = orders["delivery_status"].isin(["Late", "Super Late"])
    return orders


@st.cache_data
def load_state_points():
    # Centre point (lat/lng) and distance from São Paulo for each state
    return pd.read_csv(APP_FOLDER / "state_points.csv", index_col=0)


all_orders = load_orders()
state_points = load_state_points()

# ------------------------------------------------------------------ sidebar filters
st.sidebar.header("Filters")
picked_regions = st.sidebar.multiselect("Region", REGION_ORDER, default=REGION_ORDER)
state_options = sorted(all_orders.loc[all_orders["region"].isin(picked_regions), "customer_state"].unique())
picked_states = st.sidebar.multiselect("State (empty = all in region)", state_options)

month_list = sorted(all_orders["purchase_month"].unique())
month_list = [m for m in month_list if "2017-01" <= m <= "2018-08"]   # months with meaningful volume
start_month, end_month = st.sidebar.select_slider("Purchase month", options=month_list,
                                                   value=(month_list[0], month_list[-1]))
st.sidebar.caption("Late = delivered after the promised date. Super Late = more than 5 days late. "
                   "Canceled / unavailable / undelivered orders are excluded from delay metrics.")

# Apply the filters
in_scope = all_orders["region"].isin(picked_regions) & all_orders["purchase_month"].between(start_month, end_month)
if picked_states:
    in_scope &= all_orders["customer_state"].isin(picked_states)
scope_orders = all_orders[in_scope]
delivered = scope_orders[scope_orders["delivery_status"] != "Not Delivered"]

if delivered.empty:
    st.warning("No delivered orders match these filters.")
    st.stop()

# National benchmark (same months, all regions) to compare against
national = all_orders[all_orders["purchase_month"].between(start_month, end_month)
                      & (all_orders["delivery_status"] != "Not Delivered")]
national_late_pct = national["is_late"].mean() * 100

# ------------------------------------------------------------------ header + KPI tiles
st.title("🚚 The Last-Mile Logistics Auditor")
st.markdown("**Are we failing specific regions, or is this a nationwide problem?** "
            "Delivery performance vs. customer sentiment, Olist marketplace (Brazil) 2017-2018.")

late_pct = delivered["is_late"].mean() * 100
tile1, tile2, tile3, tile4, tile5 = st.columns(5)
tile1.metric("Delivered orders", f"{len(delivered):,}")
tile2.metric("Late deliveries", f"{late_pct:.1f}%", f"{late_pct - national_late_pct:+.1f} pts vs national",
             delta_color="inverse")
tile3.metric("Median days early", f"{delivered['Days_Difference'].median():.0f} days")
tile4.metric("Avg review score", f"{delivered['review_score'].mean():.2f} ★")
tile5.metric("Not delivered (flagged)", f"{(scope_orders['delivery_status'] == 'Not Delivered').sum():,}")

tab_geo, tab_sentiment, tab_blame, tab_trend, tab_category = st.tabs(
    ["🗺️ Geography", "⭐ Sentiment", "🔍 Delay blame split", "📈 Trend", "📦 Categories"])


def clean_layout(fig, height=430):
    # Shared chart styling: white background, light gridlines
    fig.update_layout(height=height, plot_bgcolor="white", margin=dict(l=10, r=10, t=50, b=10),
                      font=dict(color="#191919"), legend_title_text="")
    fig.update_xaxes(gridcolor="#e7e7e7", zeroline=False)
    fig.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return fig


# ------------------------------------------------------------------ Geography (Story 3)
with tab_geo:
    by_state = (delivered.groupby("customer_state")
                .agg(orders=("is_late", "size"), late_orders=("is_late", "sum"), late_pct=("is_late", "mean"),
                     avg_review=("review_score", "mean"), promised=("promised_days", "mean"),
                     actual=("actual_days", "mean"))
                .join(state_points)
                .reset_index())
    by_state["late_pct"] = (by_state["late_pct"] * 100).round(1)
    by_state["buffer_days"] = (by_state["promised"] - by_state["actual"]).round(1)

    left, right = st.columns([1.15, 1])
    with left:
        fig_map = px.scatter_geo(by_state, lat="lat", lon="lng", size="orders", color="late_pct",
                                 text="customer_state", color_continuous_scale="Reds", range_color=(0, 22),
                                 size_max=45, hover_name="customer_state",
                                 hover_data={"late_pct": ":.1f", "orders": ":,", "avg_review": ":.2f",
                                             "km_from_sp": ":,.0f", "lat": False, "lng": False},
                                 labels={"late_pct": "% late", "km_from_sp": "km from SP",
                                         "avg_review": "avg review"},
                                 title="Late-delivery map (bubble = order volume)")
        fig_map.update_geos(scope="south america", center=dict(lat=-14, lon=-52), projection_scale=2.3,
                            showcountries=True, countrycolor="#c2c2c2", landcolor="#f9f9f9",
                            showocean=True, oceancolor="#eef4fb")
        fig_map.update_traces(textposition="top center", textfont=dict(size=10))
        st.plotly_chart(clean_layout(fig_map, 520), width="stretch")
    with right:
        ranked = by_state.sort_values("late_pct")
        fig_bar = go.Figure(go.Bar(
            x=ranked["late_pct"], y=ranked["customer_state"], orientation="h",
            marker_color=[RED if v > national_late_pct else GREY for v in ranked["late_pct"]],
            customdata=ranked[["orders", "late_orders"]],
            hovertemplate="<b>%{y}</b><br>%{x:.1f}% late<br>%{customdata[1]:,} of %{customdata[0]:,} orders<extra></extra>"))
        fig_bar.add_vline(x=national_late_pct, line_dash="dash", line_color="#191919",
                          annotation_text=f"National {national_late_pct:.1f}%", annotation_position="bottom right")
        fig_bar.update_layout(title="% late by state (red = worse than national)", xaxis_title="% late")
        st.plotly_chart(clean_layout(fig_bar, 520), width="stretch")

    left2, right2 = st.columns(2)
    with left2:
        fig_dist = px.scatter(by_state, x="km_from_sp", y="late_pct", size="orders", text="customer_state",
                              color=by_state["region"].eq("Northeast").map({True: "Northeast", False: "Other regions"}),
                              color_discrete_map={"Northeast": RED, "Other regions": GREY},
                              labels={"km_from_sp": "Distance from São Paulo (km)", "late_pct": "% late"},
                              title="Remote ≠ late: distance vs % late")
        fig_dist.update_traces(textposition="top center")
        st.plotly_chart(clean_layout(fig_dist), width="stretch")
    with right2:
        by_region = (delivered.groupby("region").agg(promised=("promised_days", "mean"), actual=("actual_days", "mean"))
                     .reindex([r for r in REGION_ORDER if r in delivered["region"].unique()]).round(1).reset_index())
        fig_buffer = go.Figure([
            go.Bar(name="Promised (avg days)", x=by_region["region"], y=by_region["promised"], marker_color=BLUE),
            go.Bar(name="Actual (avg days)", x=by_region["region"], y=by_region["actual"], marker_color=ORANGE)])
        fig_buffer.update_layout(title="Promised vs actual delivery time (gap = safety buffer)", barmode="group",
                                 yaxis_title="Days from purchase")
        st.plotly_chart(clean_layout(fig_buffer), width="stretch")

    with st.expander("State table"):
        st.dataframe(by_state.drop(columns=["lat", "lng", "promised", "actual"]).sort_values("late_pct", ascending=False),
                     width="stretch", hide_index=True)

# ------------------------------------------------------------------ Sentiment (Story 4)
with tab_sentiment:
    left, right = st.columns([1, 1.6])
    reviewed = delivered.dropna(subset=["review_score"])
    with left:
        by_status = reviewed.groupby("delivery_status")["review_score"].mean().reindex(STATUS_ORDER).round(2)
        fig_status = go.Figure(go.Bar(x=by_status.index, y=by_status.values, text=by_status.values,
                                      marker_color=[STATUS_COLORS[s] for s in STATUS_ORDER],
                                      textposition="outside"))
        fig_status.update_layout(title="Average review: On Time vs Late", yaxis_range=[0, 5.3],
                                 yaxis_title="Avg review score (1-5)")
        st.plotly_chart(clean_layout(fig_status), width="stretch")
    with right:
        by_gap = (reviewed.assign(gap=reviewed["Days_Difference"].clip(-30, 30))
                  .groupby("gap").agg(avg_review=("review_score", "mean"), reviews=("review_score", "size")).reset_index())
        by_gap = by_gap[by_gap["reviews"] >= 30]
        fig_gap = px.line(by_gap, x="gap", y="avg_review", markers=True, hover_data={"reviews": ":,"},
                          labels={"gap": "Days_Difference (negative = days late)", "avg_review": "Avg review score"},
                          title="Delivery delay (days) vs average review score")
        fig_gap.update_traces(line_color=BLUE)
        fig_gap.add_vrect(x0=-30.5, x1=-0.5, fillcolor=RED, opacity=0.06, line_width=0,
                          annotation_text="late", annotation_position="top left")
        fig_gap.update_yaxes(range=[1, 5])
        st.plotly_chart(clean_layout(fig_gap), width="stretch")

    one_star = reviewed[reviewed["review_score"] == 1]
    st.info(f"Late orders are **{reviewed['is_late'].mean():.1%}** of reviewed orders but "
            f"**{one_star['is_late'].mean():.1%}** of all 1-star reviews (current filters).")

# ------------------------------------------------------------------ Delay blame split (Candidate's Choice)
with tab_blame:
    st.markdown("**Who causes the late orders, the seller or the carrier?** A late order is blamed on the "
                "seller if they handed it to the carrier after their `shipping_limit_date`, otherwise on carrier transit.")
    late_only = delivered[delivered["delay_cause"].isin(["Carrier transit delay", "Seller shipped late"])]
    left, right = st.columns([1.6, 1])
    with left:
        legs = (delivered.groupby("delivery_status")[["handling_days", "transit_days"]].mean()
                .reindex(STATUS_ORDER[::-1]).round(1).reset_index())
        fig_legs = go.Figure([
            go.Bar(name="Seller handling", y=legs["delivery_status"], x=legs["handling_days"], orientation="h",
                   marker_color=BLUE, text=legs["handling_days"], texttemplate="%{text}d"),
            go.Bar(name="Carrier transit", y=legs["delivery_status"], x=legs["transit_days"], orientation="h",
                   marker_color=ORANGE, text=legs["transit_days"], texttemplate="%{text}d")])
        fig_legs.update_layout(barmode="stack", title="Average days per leg of the journey", xaxis_title="Days")
        st.plotly_chart(clean_layout(fig_legs, 380), width="stretch")
    with right:
        if late_only.empty:
            st.write("No late orders in this selection.")
        else:
            cause = late_only["delay_cause"].value_counts(normalize=True).mul(100).round(1)
            fig_cause = go.Figure(go.Bar(x=cause.index, y=cause.values, text=[f"{v:.0f}%" for v in cause.values],
                                         textposition="outside",
                                         marker_color=[ORANGE if c.startswith("Carrier") else BLUE for c in cause.index]))
            fig_cause.update_layout(title="Cause of late orders", yaxis_range=[0, 105], yaxis_title="% of late orders")
            st.plotly_chart(clean_layout(fig_cause, 380), width="stretch")
    if not late_only.empty:
        cause_state = (pd.crosstab(late_only["customer_state"], late_only["delay_cause"], normalize="index") * 100).round(1)
        cause_state["late_orders"] = late_only["customer_state"].value_counts()
        st.dataframe(cause_state.sort_values("late_orders", ascending=False), width="stretch")

# ------------------------------------------------------------------ Trend
with tab_trend:
    monthly = (delivered.groupby("purchase_month")
               .agg(orders=("is_late", "size"), late_pct=("is_late", "mean")).reset_index())
    monthly["late_pct"] = (monthly["late_pct"] * 100).round(1)
    fig_trend = px.line(monthly, x="purchase_month", y="late_pct", markers=True, hover_data={"orders": ":,"},
                        labels={"purchase_month": "Purchase month", "late_pct": "% late"},
                        title="% late by purchase month: spikes in Nov 2017 (Black Friday) and Feb-Mar 2018")
    fig_trend.update_traces(line_color=BLUE)
    st.plotly_chart(clean_layout(fig_trend), width="stretch")

# ------------------------------------------------------------------ Categories (Bonus Story 5)
with tab_category:
    min_orders = st.slider("Minimum orders per category", 50, 2000, 500, step=50)
    by_cat = (delivered.groupby("category")
              .agg(orders=("is_late", "size"), late_pct=("is_late", "mean"), avg_days=("actual_days", "mean"),
                   avg_review=("review_score", "mean"))
              .query("orders >= @min_orders").sort_values("late_pct").reset_index())
    by_cat["late_pct"] = (by_cat["late_pct"] * 100).round(1)
    fig_cat = go.Figure(go.Bar(
        x=by_cat["late_pct"], y=by_cat["category"], orientation="h",
        marker_color=[RED if v > national_late_pct else GREY for v in by_cat["late_pct"]],
        customdata=by_cat[["orders", "avg_days"]],
        hovertemplate="<b>%{y}</b><br>%{x:.1f}% late<br>%{customdata[0]:,} orders<br>avg %{customdata[1]:.1f} days to arrive<extra></extra>"))
    fig_cat.add_vline(x=national_late_pct, line_dash="dash", line_color="#191919")
    fig_cat.update_layout(title="% late by product category (English names)", xaxis_title="% late")
    st.plotly_chart(clean_layout(fig_cat, max(400, 22 * len(by_cat))), width="stretch")

st.caption("Source: Olist Brazilian E-Commerce Public Dataset (Kaggle). Built with the delivery_audit.ipynb notebook.")
