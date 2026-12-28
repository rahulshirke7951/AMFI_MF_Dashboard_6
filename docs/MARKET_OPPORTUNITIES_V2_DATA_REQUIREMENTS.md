# Market Opportunities V2 — Risk and Consistency Data Requirements

## Purpose

V1 is a transparent screening layer based on 1-year and 3-year returns and category peer percentiles. V2 should add risk and consistency context so that a strong return is not mistaken for a strong, stable investment.

This document defines the next data step only. It does **not** change the AMFI ingestion pipeline, historical databases, ranking engines, or the existing workbook tables.

## Current data limitation

The current `dashboard_data.xlsx` export contains one row per active scheme with latest NAV/date and selected point-to-point returns (7, 14, 30, 90, 180, 365, 730 and 1095 days). It does not contain the historical NAV series needed to calculate volatility, drawdown or rolling-return consistency.

The DataXL builder does read merged historical NAV observations. It then reindexes and forward-fills a daily grid for its point-to-point return calculations. V2 risk calculations must use the **original observed NAV records**, not the forward-filled daily grid: repeated carried-forward NAV values would artificially reduce measured volatility and distort drawdown/consistency statistics.

## Proposed measures

| Measure | Proposed definition | Minimum data / guardrail |
|---|---|---|
| 1Y annualised volatility | Standard deviation of weekly NAV returns, annualised by square-root of 52 | At least 40 valid weekly return observations; use actual observed NAV points |
| 3Y maximum drawdown | Largest peak-to-trough percentage fall in the NAV series over the trailing 3 years | At least 2 years of valid observations; show the actual available period |
| Rolling 1Y consistency | Percentage of monthly rolling 1Y return windows that are positive | At least 36 monthly observations spanning enough history to form rolling windows; label sample size |
| Worst rolling 1Y return | Lowest monthly rolling 1Y return in the available period | Same window and coverage rules as rolling consistency |

These are research context measures, not standalone ratings. Comparisons should be made within suitable peer groups. Do not compare unlike categories as if their risk profiles were interchangeable.

## Proposed workbook contract

Add a separate optional sheet named `Risk_Consistency`; do not alter the existing `Active_Analytics` or `Full_Audit_Trail` column layouts.

One row per scheme, with fields:

- `scheme_code`
- `risk_data_start_date`, `risk_data_end_date`
- `weekly_return_observations`
- `volatility_1y_pct`
- `drawdown_3y_pct`
- `rolling_1y_windows`
- `rolling_1y_positive_pct`
- `rolling_1y_worst_pct`
- `risk_metric_status` (for example: `OK`, `Insufficient history`, `Data quality issue`)

Missing or unreliable metrics must remain blank and carry a status. Never replace missing values with zero.

## Data quality checks before enabling V2

1. Use original, de-duplicated NAV observations after source-priority resolution; do not use the forward-filled grid.
2. Sort by scheme and date; reject non-positive NAV values and invalid dates.
3. Avoid treating long gaps as ordinary weekly returns. Set a documented maximum gap and flag schemes that exceed it.
4. Validate split/merger or scheme-code continuity where source data permits; do not silently stitch unrelated scheme histories.
5. Test calculations against hand-worked sample NAV series, including a steady rise, a sharp drawdown, missing weeks and short history.
6. Confirm that category peer groups are comparable before showing percentile rankings for risk metrics.
7. Keep the existing point-to-point return calculations and current sheets unchanged.

## Delivery sequence

1. Review historical NAV coverage and scheme-code continuity without changing production files.
2. Build and test the optional `Risk_Consistency` output on a feature branch.
3. Validate results and data-quality flags on sample schemes.
4. Connect the optional sheet to Market Opportunities; keep V1 usable when the sheet is absent.
5. Only after review, consider merging or deploying.

## Explicit exclusions for this phase

Do not infer expense ratios, manager tenure/changes, benchmark alpha, downside capture or personal suitability from the current workbook. Those require separate trusted data sources and definitions.
