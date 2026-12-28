# Market Opportunities Dashboard — staged build

## Purpose
Build a private, personal research dashboard that helps identify mutual-fund categories and schemes that deserve attention. This is not a public investor platform and does not execute transactions.

## Agreed application structure
1. **Market Opportunities** — analyse the wider mutual-fund universe and identify where to focus research.
2. **My Portfolio Health** — analyse only the user's own holdings and support hold / add / monitor / exit-review decisions.

The first development stream is Market Opportunities. Portfolio Health remains a separate future stream.

## Baby-step delivery plan
1. Reuse and assess the existing `AMFI_MF_Dashboard_6` Streamlit project on a feature branch. Preserve all existing data and ranking repositories.
2. Build Market Opportunities V1: category-level market strength, peer comparison, transparent research-priority flags, explanations and CSV export.
3. Validate thresholds against actual output and historical behaviour; add risk and consistency measures where reliable data exists.
4. Replace the legacy raw-workbook URL with the approved authenticated data-exchange method. Keep credentials in Streamlit secrets only.
5. Build Portfolio Health separately with a private holdings input.

## V1 signal definitions
The page strictly screens Open Ended Growth schemes. Peer groups use AMFI sub-category; if a sub-category is missing, the broader AMFI asset class is used. Unknown categories are not percentile-ranked, and groups with fewer than five valid schemes do not receive percentile-based signals.

- **Strong research candidate:** positive 1Y and 3Y returns and at least 75th percentile in both periods.
- **Recent strength — monitor:** top-quartile 1Y performance without matching 3Y strength.
- **Weak — low priority:** negative 1Y and 3Y returns and bottom-quartile 1Y performance.
- **Below peers — monitor:** bottom-quartile 1Y performance.
- **Mixed — further review:** none of the above.
- **Insufficient history:** insufficient valid return or peer data.

These are initial screening labels only, not investment recommendations. Validate before using them as decision rules.

## Change control
- Do not modify AMFI ingestion, historical databases, ranking-engine weights or production schedules as part of dashboard work.
- Do not put personal holdings, API tokens or private credentials in the repository.
- Keep market opportunity and portfolio analysis separate.
- Make one small change at a time and validate before proceeding.


## Privacy and deployment gate

The current repository visibility is public. The Market Opportunities page uses market-wide mutual-fund data and does not require personal holdings. However, this project is intended as a personal research workbench. Before any deployment, confirm the app's access controls and hosting visibility. Do not add personal portfolio holdings, private exports, API tokens, or other secrets to this public repository. Portfolio Health must not be deployed here until a private access model is confirmed.


## Google Drive workbook connection (prepared, not deployed)

The dashboard now has a Google Drive source option. It calls the authenticated Apps Script endpoint to download `dashboard_data.xlsx`, verifies the response byte count and XLSX ZIP integrity, and then reads the `Active_Analytics` sheet.

After the matching Apps Script version is reviewed and deployed, configure Streamlit secrets in the hosting app (never in GitHub files):

```toml
[amfi_drive]
web_app_url = "YOUR_EXISTING_APPS_SCRIPT_WEB_APP_URL"
token = "YOUR_EXISTING_PRIVATE_TOKEN"
```

The dashboard loader expects these exact secret keys: `amfi_drive.web_app_url` and `amfi_drive.token`.

Do not paste the URL/token into chat or commit them. Until the endpoint is updated and the secrets are configured, the Google Drive source option remains unavailable; GitHub URL and manual Excel upload remain as fallback sources.


## Workbook contract checked against the DataXL builder

The current DataXL builder writes:
- `Active_Analytics` — active schemes, including scheme code/name, AMC, category, latest NAV/date, status and configured return periods.
- `Full_Audit_Trail` — latest NAV/date and active/stale status for the audit view.

The configured return periods include 365, 730 and 1095 days, so the V1 page's required `return_365d` and `return_1095d` fields are produced. The builder also creates `scheme_name`, `amc_name`, `scheme_category`, `cat_level_1`, `cat_level_2`, `cat_level_3`, `plan_type` and `option_type`. The loader re-parses category fields and normalizes numeric return columns.

This is a source-code/schema verification only. It is not yet a live workbook download or a visual validation against a newly generated production workbook.
