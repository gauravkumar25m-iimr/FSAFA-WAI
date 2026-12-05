"""Contextual guidance shown in the (i) pop-ups. Plain strings (Markdown)."""
VERSION = 2
INFO = {}
INFO['overview'] = """
**A. Purpose** – A one-screen credit health check of the selected company: can it service its debt, is it drifting towards distress, and can its earnings be trusted?

**B. How to use** – Read the Solvency Health Index (SHI) and KPI cards first, then the *Watch-list* (adverse metrics) and *Strengths*. Scroll through the five blocks: solvency, distress, Benford screen, earnings quality, profitability. Click **Info** beside any metric for its formula and the numbers used, and **Limits** to change its Adverse / Excellent limits.

**C. Basis of values** – All figures are *company-reported* amounts (₹ crore) from Yahoo Finance (live) or from the NSE XML files you upload, for the two latest financial years. Ratios, scores and the SHI are *calculated* from them. The threshold limits and SHI weights are *default analyst assumptions* that you can override. Market capitalisation is fetched live (or typed in the sidebar).

**D. Method** – Each metric is converted to a 0–100 score between its worst, Adverse, Excellent and best anchors; the SHI is the weighted average (weights: long-term solvency 25, distress 25, earnings quality 20, short-term solvency 15, profitability 15). Key terms: *CFO* – cash flow from operations; *EBITDA* – earnings before interest, tax, depreciation and amortisation; *CFADS* – cash flow available for debt service; *DSCR* – CFADS ÷ (interest + principal); *ICR* – EBIT ÷ interest.

**E. Interpretation** – SHI below 40 = Adverse, 40–75 = Decent, 75 or above = Excellent. A decent index with an adverse DSCR or liquidity metric still needs structuring (shorter tenor, covenants, security). Treat Benford and accrual results as prompts for investigation, not as proof of manipulation.
"""
INFO['solvency'] = """
**Purpose** – Tests whether the company can meet obligations falling due soon (short-term) and over the loan life (long-term).

**Metrics** – Short-term: current ratio, time-adjusted current ratio (cash and liquid investments 100%, receivables 80%, inventory 40%), operating cash-flow ratio, defensive interval, cash conversion (CFO ÷ EBITDA). Long-term: DSCR, interest coverage, net debt ÷ EBITDA, debt ÷ equity, FFO ÷ debt.

**Units / basis** – ₹ crore, latest financial year, reported figures. DSCR uses CFO as CFADS and *gross* debt repaid, so it is conservative for borrowers who routinely refinance.

**Reading it** – Liquidity metrics below the Adverse limit mean near-term payment risk even if profits are high. A DSCR below 1.0 means operating cash did not cover interest plus repayments in the year.
"""
INFO['distress'] = """
**Purpose** – Statistical early-warning scores that combine several ratios into one distress signal.

**Models** – *Altman Z″* (emerging-market / non-manufacturing form; distress < 1.10, grey 1.10–2.60, safe > 2.60), *Altman Z* (listed manufacturers; needs market capitalisation), *Ohlson O-score* converted to a probability of distress.

**Basis** – Computed from reported balance-sheet and income-statement figures. "Other equity" (reserves) proxies retained earnings; the Ohlson size term uses total assets in ₹ crore with a price index of 100.

**Reading it** – Scores were estimated on other economies and periods; use them to rank and monitor, and combine with cash-flow evidence.
"""
INFO['benford'] = """
**Purpose** – A forensic screen. In naturally occurring financial data, about 30% of amounts start with 1 and about 5% with 9. Large departures can point to rounding, estimation, aggregation or manipulation.

**Sample** – Only leaf-level rupee line items are tested: totals, EBITDA, gross profit, net income, free cash flow, working capital and reconciliation lines are excluded; share counts, ratios and per-share data are excluded; each accounting concept is counted once per period. Quarterly statements are used where available; annual statements are added only for years before the quarterly window. Nothing is duplicated or invented.

**Statistics** – KS statistic (maximum gap between cumulative actual and expected shares) against the 5% cut-off 1.36 ÷ √N; MAD (mean absolute deviation of digit shares) and chi-square (df 8; 5% critical value 15.51) as supporting measures.

**Reading it** – Small samples (N < 100) have low power, so the dashboard shows a caution and leaves Benford out of the SHI. A deviation is a reason to inspect the underlying items, **not proof of fraud**.
"""
INFO['earnings'] = """
**Purpose** – Checks whether profit is backed by cash. High accruals (profit not yet received in cash) tend to be less persistent.

**Ratios** – *Sloan* = (net income − CFO) ÷ average total assets. *Balance-sheet accrual* = change in net operating assets (NOA) ÷ average NOA. *Cash-flow accrual* = [net income − (CFO + CFI)] ÷ average NOA, where CFI is investing cash flow with its sign (outflows negative).

**Adjusted CFI** – Reported CFI can include moves in liquid funds, deposits and marketable securities. If you enter the *net treasury-investment flow* in the panel below, CFI is adjusted to **operating capex & M&A CFI** = reported CFI − treasury flow, and the ratio is labelled *(adjusted)*. The data sources do not separate these flows reliably, so nothing is adjusted unless you enter a figure.

**Reading it** – Lower is better. Both accrual ratios high = serious concern; one high = investigate (capex-heavy firms show high balance-sheet accruals by construction).
"""
INFO['profitability'] = """
**Purpose** – Shows the earnings engine behind repayment capacity.

**Metrics** – PAT and growth, PAT margin, ROCE (EBIT ÷ capital employed), EPS, ROE and its five-step DuPont split (tax burden × interest burden × EBIT margin × asset turnover × equity multiplier).

**EPS** – *Reported* basic and diluted EPS (₹ per share) are used where the source provides them. Otherwise EPS is *calculated* as net income to ordinary shareholders ÷ weighted-average shares and labelled as calculated. If neither is possible the card shows N/A with the reason.

**Reading it** – Profitability carries the smallest SHI weight because a lender is repaid from cash, but weak margins or ROCE shrink the buffer for debt service.
"""
INFO['debt'] = """
**A. Purpose** – Finds the **maximum debt the projected cash flows can carry** while meeting your DSCR (and optional ICR) covenant and fully repaying by the last period.

**B. How to use**
1. Choose the CFO source: *company-reported* or *enter manually* (₹ crore). The manual figure overrides the reported CFO for the whole dashboard.
2. Check the interest rate; enter the DSCR covenant (required) and ICR covenant (optional).
3. Enter CFADS for t = 1…n (or click *Pre-fill*, then edit). Use the **＋** row to add periods.
4. Read the optimum debt, the binding constraint and the repayment schedule.

**C. Basis of prefilled values** – *Interest rate*: calculated = latest-year finance costs ÷ average borrowings (default 8% if unavailable). *CFADS*: calculated = CFO used × (1 + growth)^t, where growth is a default assumption (5%). Covenants are blank – you set them.

**D. Method** – Linear programme (equivalent to Excel Solver): maximise opening debt B₀ subject to B_t = B_{t−1}(1+r) − DS_t, B_n = 0, DS_t ≤ CFADS_t ÷ DSCR, interest_t ≤ CFADS_t ÷ ICR. Units: ₹ crore. CFADS ≈ CFO (Ind AS reports interest paid in financing).

**E. Interpretation** – If optimum debt is below the proposed or existing debt, cash flows cannot support it at those covenants. The *binding constraint* shows which covenant limits capacity.
"""
INFO['scenario'] = """
**A. Purpose** – Stress-tests the borrower: how do coverage, distress scores and the SHI change if revenue, margins, interest rates or working capital move?

**B. How to use** – Edit the shock table (rows can be added with **＋**). Each row is one scenario; the results table and chart update.

**C. Basis of values** – The *base year* is the latest reported financial year (with the CFO source you selected in Debt Sizing). The shocks in the table are **default illustrative assumptions**, not forecasts.

**D. Method** – Revenue × (1 + Δrevenue); EBITDA margin + Δmargin (percentage points); finance cost + borrowings × Δrate; extra profit taxed at 25.17%; CFO changes by the after-tax profit change less the working-capital hit (% of CFO). All metrics and the SHI are recomputed (Benford is unchanged).

**E. Interpretation** – Look for the first scenario in which DSCR < 1, ICR falls below your covenant or the SHI band changes; that is the cushion available to the lender.
"""
INFO['sensitivity'] = """
**A. Purpose** – Shows how one output moves when two drivers change together, and which single driver matters most.

**B. How to use** – Pick an output (SHI, DSCR, ICR, net debt ÷ EBITDA, Altman Z″). Read the heat map: columns = interest-rate shock, rows = EBITDA change. Then read the tornado chart.

**C. Units (from the calculation)** – *EBITDA change (%)* is the **percentage change in EBITDA relative to the latest year**, revenue unchanged. *Interest-rate shock* is in **basis points** added to the rate on total borrowings. The tornado shocks: revenue ±10%; EBITDA margin ±2 **percentage points**; rate +200 / −100 bps; CFO working-capital hit 20% of CFO / none.

**D. Method** – Same engine as Scenario Analysis; profit effects taxed at 25.17%. Tornado bars show the **change in SHI points** from the current value for the downside and upside shock.

**E. Interpretation** – Longer bars = bigger influence on credit health. Cells turning amber/red in the heat map show the combinations where the borrower becomes vulnerable.
"""
INFO['wizard'] = """
**A. Purpose** – Tests a specific proposed loan (amount and tenor) against your covenants and returns an indicative decision.

**B. How to use** – Enter amount, tenure, rate and CFADS growth; enter your minimum DSCR, minimum ICR and maximum net debt ÷ EBITDA; check the existing principal repayments. The result panel appears directly under the inputs.

**C. Basis of prefilled values** – *Interest rate*: calculated from reported finance costs ÷ average borrowings. *CFADS growth*: default assumption (3%). *Existing principal due per year*: calculated as reported borrowings ÷ 10 (assumed average remaining life) – replace with the actual maturity profile. *Existing interest*: reported interest paid. *Amount and tenure*: placeholder defaults – set your own. Covenants are blank.

**D. Method** – Pro-forma year-1 DSCR = CFADS₁ ÷ (existing interest + existing principal + new instalment); ICR = EBITDA ÷ (existing finance cost + new interest); leverage = (net debt + loan) ÷ EBITDA. The maximum loan under each covenant is computed separately; the smallest is the **binding constraint**.

**E. Interpretation** – Green = all checks pass; amber = constrained (reduce amount or tighten structure); red = adverse (fails several checks or no capacity).
"""
INFO['thresholds'] = """
Each metric has **Adverse**, **Decent** and **Excellent** zones. Use **Limits** to change the Adverse and Excellent limits; Decent is the range between them. For *higher-is-better* metrics Adverse < Excellent; for *lower-is-better* metrics Adverse > Excellent. Invalid or overlapping limits are rejected. Changes apply to the selected company and profile in this session and update the score and SHI immediately.
"""
