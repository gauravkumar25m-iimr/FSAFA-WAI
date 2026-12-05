# Credit Analyst Solvency Dashboard — User Manual

**Who is it for?** A credit analyst deciding whether credit can be extended to a listed Indian (non-financial) company.
**What does it answer?** How solvent is the company (short and long term)? Is it drifting towards distress? Can its earnings be trusted? How much debt can its cash flows carry? Is a specific loan (amount and tenor) serviceable?

---

## 1. Quick start
1. In the sidebar, type a company name or NSE symbol under **Company** and pick it from **Matching companies**.
2. Wait a few seconds while live statements are fetched from Yahoo Finance. No files are needed.
3. Read the **Solvency Health Index (SHI)** and the **KPI cards**, then the Watch-list and Strengths on the **Overview** tab.
4. Use **Debt Sizing**, **Scenario Analysis**, **Sensitivity Analysis** and **Loan Wizard** for the lending decision.

Every section has a **Guide** (ⓘ) button beside its title. Click it for the purpose, how to use the section, the basis of prefilled values, the method and how to interpret results. Click outside the box (or press Esc) to close it.

## 2. Sidebar
- **Company:** search by name or symbol. If a company is not listed, choose *Use “XYZ” as NSE symbol*.
- **Analysis settings – Threshold profile:** *General*, or *Capital-intensive* (utilities, power, infrastructure, telecom) which relaxes leverage and coverage limits.
- **Data – Upload NSE XML filings (optional):** upload two consecutive consolidated integrated-filing XML files to override Yahoo with filing-grade figures. NSE: nseindia.com → Companies Listing → Financial Results → Consolidated, Annual → Integrated Filing (Financials) XBRL link; repeat for the prior year.
- **Market capitalisation override:** use only if the live market cap fails (needed for Altman Z).
- **Refresh live data** clears cached data. **Download user manual** saves this guide.

## 3. Overview tab
- **Header:** company, ticker, financial year, data source, reporting basis, refresh time.
- **SHI gauge and pillar scores:** SHI is 0–100; **Adverse < 40, Decent 40–75, Excellent ≥ 75**. Click **Details** for every weight, score and contribution.
- **KPI cards:** Altman Z″, Ohlson probability of distress, cash-flow accrual ratio, debt/equity, interest coverage, ROCE, and basic and diluted EPS (₹ per share).
- **Sections:** 1 Solvency (short term then long term) · 2 Distress scores · 3 Benford screen · 4 Earnings quality · 5 Profitability and DuPont.
- **Each metric row:** value with a status tag (**Adverse / Decent / Excellent**), a score bar and the ranges. **Info** (ⓘ) shows the formula, the substituted calculation, every input value and the ranges. **Limits** (⚙) opens the threshold editor.
- Status colours: green = Excellent, orange = Decent, red = Adverse, grey = not available. A text label always accompanies the colour.

### 3.1 Custom thresholds (⚙)
Each metric has an Adverse limit and an Excellent limit; Decent is the range between them. For *higher-is-better* metrics (e.g. DSCR) Adverse must be lower than Excellent; for *lower-is-better* metrics (e.g. net debt/EBITDA) Adverse must be higher than Excellent. Invalid limits are rejected and the defaults stay in force. Changes update the classification, the score and the SHI immediately, are marked **CUSTOM**, apply only to the selected company and profile in this session, and can be undone with **Restore defaults**.

### 3.2 Benford first-digit screen
- **What is tested:** leading digits of leaf-level rupee line items only. Totals and roll-ups (total assets, current assets, gross profit, EBITDA, net income, free cash flow, working capital), reconciliation lines and non-currency fields (share counts, ratios, per-share figures) are excluded. Different labels for the same economic item are counted once per period (first available alias).
- **Periods:** quarterly statements where the source provides them; annual statements only for years that end before the quarterly window, so no period is counted twice. Nothing is duplicated or invented.
- **Shown:** valid observations (N), periods covered and date range, accounting concepts, number of excluded items, KS statistic vs the 1.36/√N cut-off, MAD and chi-square.
- **Chart:** observed frequency (percentage printed on each bar) against the Benford expectation (red line).
- **Caution:** if N < 100 a warning appears and the test is left out of the SHI. Benford analysis is an anomaly screen, **not proof of fraud or manipulation**.
- **Download Benford data (Excel):** summary, methodology, digit analysis, every observation used, and every excluded item with the reason.

### 3.3 Earnings quality and adjusted CFI
Ratios: Sloan, balance-sheet accrual and cash-flow accrual. Cash-flow accrual = [net income − (CFO + CFI)] ÷ average net operating assets, with CFI signed (outflows negative).
Reported CFI can include movements in liquid funds, fixed deposits and marketable securities. Open **Cash-flow accrual: adjusted CFI** and enter the net treasury-investment flow (outflow negative, redemption positive). CFI then becomes *operating capex & M&A CFI* = reported CFI − treasury flow, the ratio is labelled **(adjusted)**, and a reconciliation of reported and adjusted CFI is shown. The data sources do not separate treasury and strategic investments reliably, so **no adjustment is made unless you enter one**.

### 3.4 EPS
Reported basic and diluted EPS (₹ per share) are shown with the period. If the source provides none, EPS is *calculated* as net income to ordinary shareholders ÷ weighted-average shares and labelled as calculated. Closing shares are never used. If neither is possible the card shows N/A with the reason.

## 4. Debt Sizing tab
Finds the maximum debt the cash flows can carry under your covenants.
1. **CFO source:** *Company-reported* or *Enter manually* (₹ crore). A manual value overrides the reported CFO for the whole dashboard (all ratios, schedules and the SHI recalculate); a banner shows the reported figure for comparison.
2. **Interest rate** (prefilled: latest finance cost ÷ average borrowings, or an 8% default if unavailable), **DSCR covenant** (required), **ICR covenant** (optional) – covenants start blank.
3. **CFADS table:** enter cash flow available for debt service for t = 1…n, or click *Prefill* (CFO used × (1 + growth)^t; growth defaults to 5%). Use the **＋** row to add periods.
4. Results: optimum debt, comparison with existing borrowings, the **binding constraint**, the repayment schedule and a chart.
A note under each input says whether the value is **Reported**, **Calculated**, an **Assumption** or **Manual**.

## 5. Scenario Analysis tab
Edit the shock table (revenue %, EBITDA margin in percentage points, interest rate in basis points, working-capital hit as % of CFO). The base is the latest reported year. The shocks are illustrative assumptions, not forecasts. Each scenario recomputes DSCR, ICR, net debt/EBITDA, Altman Z″, Ohlson probability and the SHI.

## 6. Sensitivity Analysis tab
- **Heat map:** the chosen output for combinations of **EBITDA change (% versus the latest year, revenue unchanged)** and **interest-rate shock (basis points on borrowings)**.
- **Tornado chart:** change in SHI points when one assumption is shocked alone (revenue ±10%, EBITDA margin ±2 percentage points, rate +200/−100 bps, working-capital hit 20%/none). Red = downside, green = upside; longer bars matter more.

## 7. Loan Wizard tab
1. Enter amount, tenure, rate and CFADS growth. Amount (₹1,000 cr) and tenure (7 years) are placeholders; the rate is calculated from reported data; growth (3%) is an assumption.
2. Enter your covenants (minimum DSCR, minimum ICR, maximum net debt/EBITDA).
3. Check **existing principal due per year** (prefilled as reported borrowings ÷ 10 – an assumption, replace it with the actual maturity schedule).
4. The **result panel** appears directly under the inputs: **green = acceptable, amber = constrained, red = adverse**, with the maximum supportable loan, requested amount, binding constraint, pro-forma DSCR/ICR/leverage and year-1 debt-service headroom. Below it: the pass/fail checks and the maximum loan allowed by each covenant.

## 8. Metric guide
| Metric | Meaning |
|---|---|
| Current / time-adjusted current ratio | Short-term assets (with haircuts for slow receivables and inventory) against short-term liabilities |
| OCF ratio, cash conversion | Is profit turning into cash? |
| Defensive interval | Days costs can be paid from liquid assets |
| DSCR | CFADS ÷ (interest + principal repaid) |
| ICR | EBIT ÷ interest |
| Net debt / EBITDA, debt/equity, FFO/debt | Leverage and internal funds against debt |
| Altman Z″, Z; Ohlson | Statistical distress scores / default probability |
| Sloan, balance-sheet and cash-flow accruals | Share of profit that is non-cash |
| Benford | Digit-pattern anomaly screen |
| ROCE, PAT margin, DuPont | Profitability and its drivers |

## 9. Limitations
- Yahoo Finance data can be incomplete or differ slightly from NSE filings; unavailable metrics show *N/A* and the SHI re-weights the rest. Use the XML override for filing-grade work.
- Thresholds and SHI weights are analyst judgement, not regulatory standards, and have not been back-tested against defaults.
- Benford and accrual ratios are screening tools, not proof of manipulation.
- DSCR uses gross repayments, which understates coverage for firms that routinely refinance.
- Yahoo usually provides only a few quarters of data, so the Benford sample may be small (a warning is shown).
- The tool supports, and does not replace, credit judgement. It is not designed for banks, NBFCs or insurers.

## 10. Troubleshooting
- *Live data could not be fetched:* press **Refresh live data**, try another company, or upload two NSE XML files.
- *A metric shows N/A:* the source did not report an input; open its ⓘ to see which.
- *Debt Sizing / Loan Wizard show only a prompt:* covenant boxes are intentionally blank; fill them in.
- *A section shows “could not be displayed”:* open **Technical details** inside it and share the text when asking for help.
