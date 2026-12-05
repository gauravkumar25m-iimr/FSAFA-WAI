# Credit Analyst Solvency Dashboard (Streamlit)

Tabs: **Overview** · **Debt Sizing** · **Scenario Analysis** · **Sensitivity Analysis** · **Loan Wizard**. The user manual (`USER_MANUAL.md`) is shown on the opening screen and is downloadable.

## Run locally
```
pip install -r requirements.txt
streamlit run app.py
```
## Deploy (GitHub → Render)
1. Replace **every** file in your GitHub repository root with the contents of this folder (app.py alone is not enough – the files must match) (`app.py`, `core.py`, `yf_data.py`, `guide.py`, `companies.csv`, `USER_MANUAL.md`, `requirements.txt`, `render.yaml`, `.streamlit/config.toml`). Commit and push.
2. Render redeploys automatically (or use *Manual Deploy → Deploy latest commit*). Start command: `streamlit run app.py --server.port $PORT --server.address 0.0.0.0`.
3. Open the site, hard-refresh (Ctrl+Shift+R) and check the sidebar footer shows **Build 2026-12-05 · v2.3**.

## Data
Yahoo Finance (`yfinance`) for live statements and market data; optional NSE integrated-filing XML for filing-grade figures. Edit `companies.csv` to extend the built-in list.
