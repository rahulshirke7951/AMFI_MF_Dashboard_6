"""Market Opportunities — first decision-support view.

Signals are transparent research-priority flags, not buy/sell recommendations.
They compare schemes with peers in the same AMFI sub-category.
"""
import os
import sys

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

def peer_percentile(frame, value_col, group_col):
    counts = frame.groupby(group_col)[value_col].transform("count")
    ranks = frame.groupby(group_col)[value_col].rank(pct=True) * 100
    # Unknown/missing categories must never be compared as if they were peers.
    known_group = frame[group_col].astype(str).str.strip().str.lower().ne("unknown category")
    return ranks.where((counts >= 5) & known_group)

def research_signal(row):
    p1, p3 = row.get("peer_1y_pct"), row.get("peer_3y_pct")
    r1, r3 = row.get("return_365d"), row.get("return_1095d")
    if pd.isna(p1) or pd.isna(p3) or pd.isna(r1) or pd.isna(r3):
        return ("Insufficient history", "Not enough valid 1Y/3Y peer data for a fair comparison.")
    if r1 > 0 and r3 > 0 and p1 >= 75 and p3 >= 75:
        return ("Strong research candidate", "Positive 1Y and 3Y returns; top-quartile versus category peers in both periods.")
    if p1 >= 75 and (p3 < 50 or r3 <= 0):
        return ("Recent strength — monitor", "Recent 1Y peer strength is not yet supported by the 3Y comparison.")
    if r1 < 0 and r3 < 0 and p1 <= 25:
        return ("Weak — low priority", "Negative 1Y and 3Y returns; bottom-quartile versus category peers over 1Y.")
    if p1 <= 25:
        return ("Below peers — monitor", "Currently in the bottom quartile of its category on 1Y return.")
    return ("Mixed — further review", "Performance signals are mixed; compare risk and consistency before drawing a conclusion.")

def show():
    st.markdown(
        """<div class="mf-header"><h1>🎯 Market Opportunities <span class="mf-badge">V1</span></h1>
        <p>Find funds and categories that deserve further research — with the reasons visible.</p></div>""",
        unsafe_allow_html=True,
    )
    if not st.session_state.get("data_loaded"):
        st.info("Load the integrated dashboard workbook from the sidebar to view market opportunities.")
        return

    # Market-wide screening must not inherit the sidebar filters used by other pages.
    source = st.session_state["df"].copy()
    required = {"scheme_name", "cat_level_3", "return_365d", "return_1095d"}
    missing = sorted(required.difference(source.columns))
    if missing:
        st.error("The current data file is missing required fields: " + ", ".join(missing))
        st.caption("No ranking or investment signal has been generated.")
        return

    # Apply the intended universe strictly. Never fall back to a broader set:
    # that could silently mix closed-ended or IDCW schemes into the shortlist.
    if "cat_level_1" not in source.columns or "option_type" not in source.columns:
        st.error("The workbook is missing scheme type fields needed to isolate Open Ended Growth schemes.")
        st.caption("No market shortlist has been generated. Check the DataXL workbook fields.")
        return

    open_ended_mask = source["cat_level_1"].astype(str).str.contains(
        "Open Ended", case=False, na=False
    )
    growth_mask = source["option_type"].astype(str).str.strip().str.lower().eq("growth")
    source = source[open_ended_mask & growth_mask].copy()
    if source.empty:
        st.warning("No Open Ended Growth schemes were identified. No broader scheme universe has been substituted.")
        return

    for col in ["return_365d", "return_1095d", "latest_nav"]:
        if col in source.columns:
            source[col] = pd.to_numeric(source[col], errors="coerce")
    source = source.dropna(subset=["return_365d", "return_1095d"]).copy()
    if source.empty:
        st.warning("No schemes have both 1Y and 3Y return data after the current filters.")
        return

    # Use the AMFI sub-category where available. If it is absent, fall back
    # to the broader asset class; never percentile-rank unknown categories.
    missing_category_values = {"", "na", "nan", "none", "null", "unknown"}
    subcategory = source["cat_level_3"].fillna("").astype(str).str.strip()
    subcategory_missing = subcategory.str.lower().isin(missing_category_values)
    if "cat_level_2" in source.columns:
        asset_class = source["cat_level_2"].fillna("").astype(str).str.strip()
        asset_class_missing = asset_class.str.lower().isin(missing_category_values)
        source["peer_group"] = subcategory.where(~subcategory_missing, asset_class)
        source.loc[subcategory_missing & asset_class_missing, "peer_group"] = "Unknown category"
    else:
        source["peer_group"] = subcategory.where(~subcategory_missing, "Unknown category")

    source["peer_1y_pct"] = peer_percentile(source, "return_365d", "peer_group")
    source["peer_3y_pct"] = peer_percentile(source, "return_1095d", "peer_group")
    signals = source.apply(research_signal, axis=1)
    source["research_signal"] = [x[0] for x in signals]
    source["signal_reason"] = [x[1] for x in signals]

    category = (
        source.groupby("peer_group", dropna=False)
        .agg(
            schemes=("scheme_name", "count"),
            median_1y=("return_365d", "median"),
            median_3y=("return_1095d", "median"),
            positive_1y=("return_365d", lambda s: (s > 0).mean() * 100),
        )
        .reset_index()
        .sort_values("median_1y", ascending=False)
    )
    strong_count = int(source["research_signal"].eq("Strong research candidate").sum())
    weak_count = int(source["research_signal"].eq("Weak — low priority").sum())
    mixed_count = int(source["research_signal"].isin([
        "Mixed — further review", "Recent strength — monitor", "Below peers — monitor"
    ]).sum())
    as_of = "—"
    if "latest_nav_date" in source.columns:
        dates = pd.to_datetime(source["latest_nav_date"], errors="coerce").dropna()
        if not dates.empty:
            as_of = dates.max().strftime("%d %b %Y")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("NAV data as of", as_of)
    k2.metric("Schemes assessed", f"{len(source):,}")
    k3.metric("Strong research candidates", f"{strong_count:,}")
    k4.metric("Need closer review", f"{weak_count + mixed_count:,}")
    st.caption(
        "This page scans the full loaded market universe; the general sidebar filters do not narrow it. "
        "Initial screening only: these flags use 1Y/3Y returns and category-relative percentiles. "
        "They do not yet include risk, rolling-return consistency, expenses, manager changes or personal suitability."
    )

    st.markdown("### Category pulse")
    if not category.empty:
        fig = px.bar(
            category.head(18), x="median_1y", y="peer_group", orientation="h",
            hover_data={"schemes": True, "median_3y": ":.2f", "positive_1y": ":.1f"},
            labels={"median_1y": "Median 1Y return (%)", "peer_group": "Category",
                    "schemes": "Schemes", "median_3y": "Median 3Y return (%)",
                    "positive_1y": "Positive 1Y schemes (%)"},
            title="Category strength — median 1Y return",
        )
        fig.update_layout(height=max(360, 28 * min(len(category), 18)),
                          yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
        category_display = category.rename(columns={
            "peer_group": "Category", "schemes": "Schemes",
            "median_1y": "Median 1Y %", "median_3y": "Median 3Y %",
            "positive_1y": "Positive 1Y schemes %",
        })
        st.dataframe(category_display, use_container_width=True, hide_index=True)

    st.markdown("### Funds worth researching")
    signal_options = [
        "Strong research candidate", "Recent strength — monitor",
        "Mixed — further review", "Below peers — monitor",
        "Weak — low priority", "Insufficient history",
    ]
    selected_signals = st.multiselect(
        "Show research signals", signal_options,
        default=["Strong research candidate", "Recent strength — monitor"],
        key="market_signal_filter",
    )
    candidates = source[source["research_signal"].isin(selected_signals)].copy()
    candidates = candidates.sort_values("peer_1y_pct", ascending=False, na_position="last")
    display_cols = [
        "scheme_name", "amc_name", "peer_group", "plan_type", "latest_nav",
        "return_90d", "return_365d", "return_1095d",
        "peer_1y_pct", "peer_3y_pct", "research_signal", "signal_reason",
    ]
    display_cols = [c for c in display_cols if c in candidates.columns]
    labels = {
        "scheme_name": "Scheme", "amc_name": "Fund house", "peer_group": "Category",
        "plan_type": "Plan", "latest_nav": "Latest NAV", "return_90d": "3M %",
        "return_365d": "1Y %", "return_1095d": "3Y %",
        "peer_1y_pct": "1Y peer percentile", "peer_3y_pct": "3Y peer percentile",
        "research_signal": "Research signal", "signal_reason": "Why it is flagged",
    }
    display = candidates[display_cols].rename(columns=labels)
    st.dataframe(display, use_container_width=True, hide_index=True, height=520)
    st.download_button(
        "Download current research shortlist (CSV)",
        data=display.to_csv(index=False).encode("utf-8"),
        file_name="market_opportunities_research_shortlist.csv",
        mime="text/csv",
    )

show()
