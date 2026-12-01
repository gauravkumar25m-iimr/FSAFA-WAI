# Credit Analyst Solvency Dashboard (Streamlit)

Open the in-app **User manual** (also downloadable; source: `USER_MANUAL.md`).

Tabs: **Overview** (Solvency → Distress → Benford → Earnings quality → Profitability, each metric with ⓘ detail + Adverse/Decent/Excellent tag, Solvency Health Index on top) · **Debt Sizing** (LP replica of the Excel Solver sheet) · **Scenario Analysis** · **Sensitivity Analysis** · **Loan Wizard**.

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```
## Deploy (GitHub → Render)
1. Push this folder to a GitHub repo (root must contain `app.py`, `core.py`, `yf_data.py`, `companies.csv`, `requirements.txt`, `render.yaml`).
2. Render → **New → Blueprint** (reads `render.yaml`) or **New → Web Service**: build `pip install -r requirements.txt`, start `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
3. Free-tier instances sleep after inactivity – open the URL once before the demo.

## Data
* NSE integrated-filing XML (consolidated, two consecutive years) – uploaded by the user; amounts are in ₹ and converted to ₹ crore.
* Yahoo Finance (`yfinance`) – market cap / price / sector, and a statement fallback when no XML is uploaded. – now the default, fully live source (no files needed).
* Add companies by editing `companies.csv` (or use "Other NSE symbol" in the sidebar).
Not intended for banks/NBFCs (different filing taxonomy and ratios).
