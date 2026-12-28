# 📊 MF Intelligence Dashboard

Mutual Fund analytics · Streamlit · Modern light workspace

---

## 🏗️ Project Structure

```
mf_dashboard/
├── app.py                        # Main entry point + sidebar navigation
├── requirements.txt
├── utils/
│   ├── loader.py                 # Excel + GitHub data loading
│   └── filters.py                # Shared filters, charts, styling
├── pages/
│   ├── 1_overview.py             # Market overview + heatmap + AMC leaderboard
│   ├── 2_short_term.py           # 1W / 2W / 1M / 3M / 6M returns
│   ├── 3_long_term.py            # 1Y / 2Y / 3Y / CAGR returns
│   ├── 4_screener.py             # Advanced screener + scheme deep dive
│   ├── 5_watchlist.py            # Multiple watchlists via JSON
│   ├── 6_audit.py                # Data freshness + stale schemes
│   └── 7_market_opportunities.py # Market-wide research shortlist
└── watchlists/
    └── sample_watchlist.json     # Reference JSON format
```

---

## 🚀 Run Locally

```bash
pip install -r requirements.txt
streamlit run mf_dashboard/app.py
```

---

## ☁️ Deploy on Streamlit Cloud

1. Keep the `mf_dashboard/` folder in the repository
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. New app → select repo and branch → Main file: `mf_dashboard/app.py`
4. Deploy 🚀

---

## 📂 Data Sources

### Option A — Google Drive (authenticated)
- Select **Google Drive** in the sidebar to download `dashboard_data.xlsx` through the authenticated Apps Script endpoint.
- Configure `amfi_drive.web_app_url` and `amfi_drive.token` in Streamlit secrets; never commit the token.
- The loader verifies the response size and Excel ZIP integrity before reading the workbook.

### Option B — Upload Excel
- Upload `output/dashboard_data.xlsx` directly in the sidebar
- Auto-reads `Active_Analytics` and `Full_Audit_Trail` sheets

### Option C — GitHub URL
- Paste raw URL to your `dashboard_data.xlsx` in the sidebar
- Example: `https://raw.githubusercontent.com/rahulshirke7951/mf-data-pipeline/main/output/dashboard_data.xlsx`
- Cached for 30 minutes per session

---

## ⭐ Watchlist JSON Format

Create a JSON file and upload it (or host on GitHub):

```json
{
  "Core Portfolio": {
    "description": "Long-term wealth creation",
    "scheme_codes": ["119551", "120503", "118834"]
  },
  "Momentum Picks": {
    "description": "High recent momentum",
    "scheme_codes": ["125354", "130503"]
  }
}
```

- `scheme_codes` must match the `scheme_code` column in your NAV database
- You can have **unlimited named watchlists** in one JSON file
- Host on GitHub and load via URL for auto-refresh

---

## ➕ Add 1W / 2W Returns to Pipeline

Add `7` and `14` to your `config.json`:

```json
{
  "return_periods_days": [7, 14, 30, 90, 180, 365, 730, 1095],
  ...
}
```

The dashboard auto-detects which return columns are present.

---

## 📊 Pages Summary

Market Opportunities is a separate market-wide research page. It intentionally does not inherit the general sidebar filters and does not make buy/sell recommendations. Portfolio Health is a separate future workstream.

| Page | What it shows |
|------|--------------|
| 🏠 Overview | KPIs, category heatmap, AMC leaderboard |
| 📈 Short-Term | 1W/2W/1M/3M/6M · top/bottom · breadth · heatmap |
| 📊 Long-Term | 1Y/2Y/3Y/CAGR · distribution · category comparison |
| 🔍 Screener | Filter + threshold + per-scheme deep dive + peer rank |
| ⭐ Watchlists | JSON watchlists · multi-period compare · scheme detail |
| 📋 Audit | NAV date distribution · stale schemes · data health |
| 🎯 Market Opportunities | Open-ended Growth scheme universe · category pulse · transparent 1Y/3Y research signals |
