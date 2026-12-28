"""Market Opportunities — transparent market-wide research screening."""
import os
import sys
import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def peer_percentile(frame, value_col, group_col):
    counts = frame.groupby(group_col)[value_col].transform("count")
    ranks = frame.groupby(group_col)[value_col].rank(pct=True) * 100
    known = frame[group_col].astype(str).str.strip().str.lower().ne("unknown category")
    return ranks.where((counts >= 5) & known)

def research_signal(row):
    p1, p3 = row.get("peer_1y_pct"), row.get("peer_3y_pct")
    r1, r3 = row.get("return_365d"), row.get("return_1095d")
    if pd.isna(p1) or pd.isna(p3) or pd.isna(r1) or pd.isna(r3):
        return ("Insufficient history", "Not enough valid 1Y/3Y peer data for a fair comparison.")
    if r1 > 0 and r3 > 0 and p1 >= 75 and p3 >= 75:
        return ("Strong research candidate", "Positive 1Y and 3Y returns; top-quartile versus peers in both periods.")
    if p1 >= 75 and (p3 < 50 or r3 <= 0):
        return ("Recent strength — monitor", "Recent 1Y strength is not yet supported by the 3Y comparison.")
    if r1 < 0 and r3 < 0 and p1 <= 25:
        return ("Weak — low priority", "Negative 1Y and 3Y returns; bottom-quartile versus peers over 1Y.")
    if p1 <= 25:
        return ("Below peers — monitor", "Currently in the bottom quartile of its category on 1Y return.")
    return ("Mixed — further review", "Signals are mixed; compare risk and consistency before drawing a conclusion.")

def show():
    st.markdown(
        """<div class="mf-header">
        <div style="font-size:.68rem;font-weight:700;letter-spacing:1.6px;color:#A9D5D8;text-transform:uppercase;margin-bottom:8px">MARKET RESEARCH · SCREENING</div>
        <h1>Market Opportunities</h1>
        <p>See which fund categories and schemes deserve a closer look — and understand why.</p>
        </div>""",
        unsafe_allow_html=True,
    )
    if not st.session_state.get("data_loaded"):
        st.info("Load the integrated dashboard workbook from the sidebar to begin.")
        return

    source = st.session_state["df"].copy()
    required = {"scheme_name", "cat_level_3", "return_365d", "return_1095d"}
    missing = sorted(required.difference(source.columns))
    if missing:
        st.error("The current data file is missing required fields: " + ", ".join(missing))
        st.caption("No ranking or research signal has been generated.")
        return
    if "cat_level_1" not in source.columns or "option_type" not in source.columns:
        st.error("The workbook is missing scheme type fields needed to isolate Open Ended Growth schemes.")
        st.caption("No market shortlist has been generated. Check the DataXL workbook fields.")
        return

    open_mask = source["cat_level_1"].astype(str).str.contains("Open Ended", case=False, na=False)
    growth_mask = source["option_type"].astype(str).str.strip().str.lower().eq("growth")
    source = source[open_mask & growth_mask].copy()
    if source.empty:
        st.warning("No Open Ended Growth schemes were identified. No broader universe has been substituted.")
        return

    for col in ["return_365d", "return_1095d", "latest_nav", "return_90d"]:
        if col in source.columns:
            source[col] = pd.to_numeric(source[col], errors="coerce")
    source = source.dropna(subset=["return_365d", "return_1095d"]).copy()
    if source.empty:
        st.warning("No schemes have both 1Y and 3Y return data.")
        return

    missing_values = {"", "na", "nan", "none", "null", "unknown"}
    sub = source["cat_level_3"].fillna("").astype(str).str.strip()
    sub_missing = sub.str.lower().isin(missing_values)
    if "cat_level_2" in source.columns:
        asset = source["cat_level_2"].fillna("").astype(str).str.strip()
        asset_missing = asset.str.lower().isin(missing_values)
        source["peer_group"] = sub.where(~sub_missing, asset)
        source.loc[sub_missing & asset_missing, "peer_group"] = "Unknown category"
    else:
        source["peer_group"] = sub.where(~sub_missing, "Unknown category")

    source["peer_1y_pct"] = peer_percentile(source, "return_365d", "peer_group")
    source["peer_3y_pct"] = peer_percentile(source, "return_1095d", "peer_group")
    signals = source.apply(research_signal, axis=1)
    source["research_signal"] = [v[0] for v in signals]
    source["signal_reason"] = [v[1] for v in signals]

    category = (
        source.groupby("peer_group", dropna=False)
        .agg(schemes=("scheme_name", "count"),
             median_1y=("return_365d", "median"),
             median_3y=("return_1095d", "median"),
             positive_1y=("return_365d", lambda s: (s > 0).mean() * 100))
        .reset_index()
    )
    # Keep the category landscape comparable: tiny peer groups and unknown
    # classifications remain visible in the scheme list, but not as ranked
    # category-level results.
    category = category[
        (category["schemes"] >= 5)
        & category["peer_group"].astype(str).str.strip().str.lower().ne("unknown category")
    ].sort_values("median_1y", ascending=False)
    strong = int(source["research_signal"].eq("Strong research candidate").sum())
    weak = int(source["research_signal"].eq("Weak — low priority").sum())
    review = int(source["research_signal"].isin([
        "Mixed — further review", "Recent strength — monitor", "Below peers — monitor"
    ]).sum())
    as_of = "—"
    if "latest_nav_date" in source.columns:
        dates = pd.to_datetime(source["latest_nav_date"], errors="coerce").dropna()
        if not dates.empty:
            as_of = dates.max().strftime("%d %b %Y")

    st.caption("MARKET-WIDE VIEW  ·  Open Ended Growth schemes  ·  Independent of the sidebar's general filters")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("NAV data as of", as_of)
    k2.metric("Schemes assessed", f"{len(source):,}")
    k3.metric("Strong research candidates", f"{strong:,}")
    k4.metric("Need closer review", f"{weak + review:,}")

    st.markdown("")
    category_tab, shortlist_tab, method_tab = st.tabs(
        ["Category landscape", "Fund research list", "How to read this"]
    )
    with category_tab:
        st.markdown("### Which categories are showing strength?")
        st.caption("Ranked by median 1-year return. Only categories with at least 5 schemes and a known classification are shown; smaller groups remain in the fund research list. Hover over a bar for 3-year return and breadth.")
        if not category.empty:
            chart_data = category.head(20).sort_values("median_1y", ascending=True)
            fig = px.bar(
                chart_data, x="median_1y", y="peer_group", orientation="h",
                color="median_1y", color_continuous_scale=["#D97757", "#D6A64F", "#27858A"],
                hover_data={"schemes": True, "median_3y": ":.2f", "positive_1y": ":.1f"},
                labels={"median_1y": "Median 1Y return (%)", "peer_group": "Category",
                        "schemes": "Schemes", "median_3y": "Median 3Y return (%)",
                        "positive_1y": "Positive 1Y schemes (%)"},
            )
            fig.update_layout(
                height=max(390, 30 * len(chart_data)), showlegend=False,
                coloraxis_showscale=False, plot_bgcolor="white", paper_bgcolor="white",
                margin=dict(l=8, r=16, t=16, b=8),
                xaxis=dict(showgrid=True, gridcolor="#EDF1F6", zeroline=True, zerolinecolor="#AAB6C7"),
                yaxis=dict(title=None, tickfont=dict(size=11)),
                font=dict(family="DM Sans, sans-serif", color="#344054"),
            )
            st.plotly_chart(fig, use_container_width=True)
            with st.expander("View category figures"):
                cat_view = category.rename(columns={
                    "peer_group":"Category","schemes":"Schemes",
                    "median_1y":"Median 1Y %","median_3y":"Median 3Y %",
                    "positive_1y":"Positive 1Y schemes %",
                })
                st.dataframe(cat_view, use_container_width=True, hide_index=True)
        else:
            st.info("Category data is not available.")

    with shortlist_tab:
        st.markdown("### Schemes to investigate")
        st.caption("These are research flags, not buy/sell recommendations. Start with the reason shown for each scheme.")
        signal_options = [
            "Strong research candidate", "Recent strength — monitor",
            "Mixed — further review", "Below peers — monitor",
            "Weak — low priority", "Insufficient history",
        ]
        selected = st.multiselect(
            "Research signal", signal_options,
            default=["Strong research candidate", "Recent strength — monitor"],
            key="market_signal_filter",
        )
        candidates = source[source["research_signal"].isin(selected)].copy()
        candidates = candidates.sort_values("peer_1y_pct", ascending=False, na_position="last")
        columns = [
            "scheme_name", "amc_name", "peer_group", "plan_type", "return_365d",
            "return_1095d", "peer_1y_pct", "peer_3y_pct",
            "volatility_1y_pct", "drawdown_3y_pct",
            "rolling_1y_positive_pct", "rolling_1y_worst_pct",
            "risk_metric_status", "research_signal", "signal_reason",
        ]
        columns = [c for c in columns if c in candidates.columns]
        labels = {
            "scheme_name":"Scheme", "amc_name":"Fund house", "peer_group":"Category",
            "plan_type":"Plan", "return_365d":"1Y return %", "return_1095d":"3Y return %",
            "peer_1y_pct":"1Y peer percentile", "peer_3y_pct":"3Y peer percentile",
            "volatility_1y_pct":"1Y volatility %", "drawdown_3y_pct":"3Y max drawdown %",
            "rolling_1y_positive_pct":"Positive rolling 1Y windows %",
            "rolling_1y_worst_pct":"Worst rolling 1Y return %",
            "risk_metric_status":"Risk data status",
            "research_signal":"Research signal", "signal_reason":"Why it is flagged",
        }
        view = candidates[columns].rename(columns=labels)
        st.dataframe(view, use_container_width=True, hide_index=True, height=560)
        st.download_button(
            "Download research shortlist (CSV)",
            data=view.to_csv(index=False).encode("utf-8"),
            file_name="market_opportunities_research_shortlist.csv",
            mime="text/csv",
            use_container_width=False,
        )

    with method_tab:
        st.markdown("### What the signals mean")
        definitions = [
            ("Strong research candidate", "Positive 1Y and 3Y returns, and top-quartile versus category peers in both periods."),
            ("Recent strength — monitor", "Top-quartile 1Y performance, but the 3Y comparison is weaker."),
            ("Below peers — monitor", "Bottom-quartile 1Y performance versus the category."),
            ("Weak — low priority", "Negative 1Y and 3Y returns, with bottom-quartile 1Y peer performance."),
            ("Mixed — further review", "The available return and peer signals do not point in one clear direction."),
            ("Insufficient history", "Not enough valid peer data for a fair comparison."),
        ]
        for name, explanation in definitions:
            with st.container(border=True):
                st.markdown(f"**{name}**")
                st.caption(explanation)
        if "risk_metric_status" in source.columns:
            risk_ready = int(source["risk_metric_status"].eq("OK").sum())
            st.caption(
                f"Risk and consistency context is available for {risk_ready:,} of {len(source):,} schemes. "
                "Blank measures mean the history or data quality did not meet the calculation rules."
            )
        else:
            st.caption(
                "This workbook predates the optional Risk_Consistency sheet. "
                "The return-based screen still works; risk context will appear after the DataXL update is run."
            )
        st.warning(
            "Research signals are still based on 1Y/3Y returns and category-relative percentiles. "
            "Risk and consistency measures are supporting context only and do not yet change the signal. "
            "Expenses, manager changes and personal suitability require separate trusted data."
        )

show()
