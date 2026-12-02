# Credit Analyst Solvency Dashboard — User Manual

**Who is it for?** A credit analyst deciding whether credit can be extended to a listed Indian (non-financial) company.
**What does it tell you?** How solvent the company is (short and long term), whether it shows distress, whether its earnings can be trusted, how profitable it is, how much debt its cash flows can carry, and whether a specific loan (amount + tenure) looks serviceable.

---

## 1. Quick start (2 minutes)
1. In the **left sidebar**, type a name in **Find a company** (e.g. "NTPC") and pick it from **Matching companies**.
2. Wait a few seconds while live statements are fetched from Yahoo Finance.
3. Read the **Solvency Health Index** at the top, then scroll through the **Overview** tab.
4. Use the other tabs for debt sizing, stress tests and the loan wizard.

No files are needed. XML upload is optional (see step 4).

## 2. Step-by-step

### Step 1 – Choose the company
- **🔎 Find a company:** type a company name or NSE symbol (e.g. "Bharat Forge", "NTPC") in the sidebar box.
- **📋 Matching companies:** a dropdown of matches appears (built-in list plus live Yahoo search). Select your company.
- If the company is not listed, choose the last entry, *Use “XYZ” as NSE symbol*.
- **🔄 Refresh live data:** clears the one-hour cache and re-fetches.
- Banks, NBFCs and insurers are not supported (different statement structure).

### Step 2 – Choose the threshold profile
- **General:** default Adverse/Decent/Excellent ranges.
- **Capital-intensive:** relaxed leverage/coverage ranges for utilities, power, infrastructure, telecom.
Changing it recalculates every status and the index.

### Step 3 – Read the header
- Company name, price, market cap and the **data source** (Yahoo live, or NSE XML).
- **Solvency Health Index (SHI)** (0–100): **Adverse < 40 · Decent 40–75 · Excellent ≥ 75**. Click **ⓘ** to see every weight, score and contribution.
- The bar chart shows the five pillar scores: Short-term solvency, Long-term solvency, Distress, Earnings quality, Profitability.
- A red note means the Excellent band was capped (Altman Z″ in distress, Ohlson probability > 25%, or Benford failed).

### Step 4 – (Optional) Upload NSE XML filings
Open **Optional: upload NSE XML filings** in the sidebar. Upload **two consecutive years** of the company's *consolidated* integrated-filing XML. They override Yahoo with filing-grade figures.
How to get them: nseindia.com → Companies Listing → Financial Results → select company, *Consolidated*, *Annual* → **Integrated Filing (Financials)** → XBRL link. Repeat for the previous year. (Prowess can export the same statements to Excel for cross-checking; menu names vary by version.)

### Step 5 – Overview tab (in this order)
1. **Solvency** – *Short-term*: Current ratio, Time-adjusted current ratio, Operating cash-flow ratio, Defensive interval, Cash conversion efficiency. *Long-term*: DSCR, Interest coverage, Net debt/EBITDA, Debt/Equity, FFO/Debt.
2. **Distress scores** – Altman Z″ (primary for non-manufacturers), Altman Z (needs market cap), Ohlson O-score converted to probability of distress.
3. **Benford analysis** – first-digit test on all reported numbers. KS above the cut-off (1.36/√N) = pattern deviates; it flags *where to look*, it is not proof of fraud.
4. **Earnings quality** – Sloan ratio, balance-sheet accrual ratio, cash-flow accrual ratio. High on both accrual ratios = serious concern; high on one = investigate.
5. **Profitability** – PAT, PAT growth, PAT margin, ROCE, EPS growth and a 5-step DuPont (tax burden × interest burden × EBIT margin × asset turnover × equity multiplier).

**How to read each row:** metric name · value with a coloured subscript (**Adverse / Decent / Excellent**) · a score bar with the three ranges · **ⓘ**. Click **ⓘ** to see the formula, the numbers substituted, every input value, the ranges, the score and the weight.
The **Watch-list** and **Strengths** boxes at the top of the tab summarise the Adverse and best metrics.

### Step 6 – Debt Sizing tab
Finds the **maximum debt the company's cash flows can support** (same method as the Excel Solver sheet).
1. Enter the **interest rate** (pre-filled with the company's effective rate – change it to the proposed rate).
2. Enter the **DSCR covenant** (required) and, optionally, the **ICR covenant**.
3. Enter **CFADS (cash flow available for debt service)** for t = 1, 2 … n in the table. Use the **＋ row** at the bottom to add periods. Shortcut: set *CFADS growth* and *Periods*, then click **Pre-fill from company CFO**.
4. Tick **Allow negative amortisation** only if principal may be negative in a weak year (as in the Excel sheet).
5. Read the **optimum debt size**, the repayment schedule (opening balance, interest, principal, debt service, closing balance, period DSCR and ICR) and the chart.
Interpretation: if the optimum debt is below the proposed loan, the cash flows cannot support it at those covenants.

### Step 7 – Scenario Analysis tab
Edit the table of scenarios (Base, Mild downside, Severe downside, Upside): revenue change %, EBITDA-margin change (percentage points), interest-rate change (bps), working-capital hit on CFO %. Add rows with ＋. The dashboard re-computes DSCR, ICR, Net debt/EBITDA, Altman Z″, Ohlson probability and the **SHI** for each scenario. Look for the scenario where the band turns Adverse.

### Step 8 – Sensitivity Analysis tab
- Choose an output metric (SHI, DSCR, ICR, Net debt/EBITDA, Altman Z″). The **heatmap** shows it for combinations of EBITDA change (−40% … +20%) and interest-rate shock (−100 … +500 bps).
- The **tornado chart** shows which single driver (revenue, margin, rate, working capital) moves the SHI most.

### Step 9 – Loan Wizard tab
1. Enter **loan amount (₹ crore)**, **tenure (years)**, **interest rate** and expected **CFADS growth**.
2. Enter the **existing annual principal repayments** (default = borrowings ÷ 10; replace with the real maturity profile).
3. Enter your **covenants**: minimum DSCR, minimum ICR, maximum Net debt/EBITDA. (Checks run only after all three are filled.)
4. Read the verdict – **Recommend approval**, **Approve with conditions**, or **Do not disburse as proposed** – and the checklist (SHI not Adverse, Z″ not in distress, pro-forma DSCR/ICR/Net debt-EBITDA, loan within debt capacity, Benford pass). If declined, the maximum supportable amount is shown.

## 3. Metric guide (short)
| Metric | Meaning |
|---|---|
| Current / Time-adjusted current ratio | Short-term assets (haircut for slow receivables/inventory) vs short-term liabilities |
| OCF ratio, Cash conversion | Is profit turning into cash? |
| Defensive interval | Days the company can pay costs from liquid assets |
| DSCR | Cash flow ÷ (interest + principal repaid) |
| ICR | EBIT ÷ interest |
| Net debt/EBITDA, Debt/Equity, FFO/Debt | Leverage and internal-fund coverage |
| Altman Z″, Ohlson | Statistical distress / default probability |
| Sloan, BS & CF accruals | Share of profit that is non-cash |
| Benford | Digit-pattern anomaly test |
| ROCE, PAT margin, DuPont | Profitability and its drivers |

## 4. Limitations
- Yahoo Finance data can be incomplete or differ slightly from NSE filings; unavailable metrics show *n/a* and the index re-weights the rest. Use the XML override for filing-grade work.
- Thresholds and SHI weights are analyst judgement, not regulatory standards.
- Benford and accrual ratios are screening tools, not proof of manipulation.
- DSCR uses gross repayments, which can understate coverage for firms that routinely refinance.
- This tool supports, and does not replace, credit judgement.

## 5. Troubleshooting
- *"Could not fetch live data"* – click **🔄 Refresh**, try another company, or upload the two NSE XML files.
- *A metric shows n/a* – the source did not report an input; open its **ⓘ** to see which.
- *Nothing in Debt Sizing/Wizard* – covenant boxes are intentionally blank; fill them in.

## 6. Benford data download and market cap
- Under **Benford analysis** click **📥 Download Benford data (Excel)**: the workbook has *Test summary*, *Digit analysis* (counts, shares, cumulative differences) and *Data used* (every number tested with source, line item, period and leading digit).
- **Market cap** (needed for Altman Z) is fetched live from Yahoo. If it fails, a warning shows the reason; enter the value manually in the sidebar under **💹 Market cap override** or press **🔄 Refresh**.
