# Change log – v2 (Build 2026-12-05)

## Bugs identified and resolved
1. **Debt Sizing `KeyError: ['DebtService'] not in index`.** Cause: the schedule was renamed (`DebtService` → `Debt service`) and then formatted using the original column names. It only appeared once cash flows were entered. Fix: schedule display now renames first, builds the format map from columns that exist, handles infinite/empty values, and cannot fail on optional columns.
2. **Tabs stopped after Debt Sizing** (earlier): default input values outside allowed ranges crashed the page. Fixed with validated defaults; each tab now runs in isolation and shows a short message with collapsed technical details instead of a traceback.
3. **Misleading banner labels** that looked like buttons were removed.
4. Zero/NaN equity in the Loan Wizard no longer causes a division error.

## New / changed features
- **Manual CFO override** (Debt Sizing): choose company-reported or manual (₹ crore); flows through every metric, schedule, scenario, wizard and the SHI; reported value preserved and shown.
- **Provenance tags** (Reported / Calculated / Assumption / Manual) beside every prefilled input in Debt Sizing, Scenario, Sensitivity and Loan Wizard.
- **ⓘ guidance pop-ups** for Overview, Debt Sizing, Scenario, Sensitivity, Loan Wizard and the Solvency, Distress, Benford, Earnings-quality and Profitability blocks (purpose, how to use, basis of values, method, interpretation).
- **Sensitivity**: units determined from the calculation (EBITDA change = % change in EBITDA, revenue unchanged; rate shock in bps; margin shock in percentage points). Heat map and tornado now have titles, axis labels, units, legend and value labels; interpretation note added.
- **Loan Wizard**: prominent green/amber/red result panel directly under the inputs with maximum supportable loan, binding constraint (DSCR, ICR or leverage, each computed separately), pro-forma DSCR/ICR/leverage and headroom.
- **Wording**: all references to teaching material removed from the app, manual and README.
- **Custom thresholds (⚙)** per metric: direction-aware, validated, per company and profile, instant re-scoring and SHI update, restore defaults, CUSTOM tag.
- **Benford redesign**: whitelist of leaf-level concepts; roll-ups, reconciliation lines and non-currency fields excluded; canonical aliases (one observation per concept per period); quarterly data used where available, annual only for earlier years; N, periods, concepts, exclusions, MAD and chi-square shown; low-N warning (N < 100 excluded from SHI); bar labels, legend and axis titles; Excel export with methodology and excluded items. NSE-XML sample also drops roll-ups and segment splits.
- **Cash-flow accrual**: reported vs adjusted CFI (operating capex & M&A) with reconciliation; adjustment only from an analyst entry because the sources do not separate treasury flows; metric labelled “(adjusted)”.
- **EPS**: basic and diluted EPS extracted (annual, with weighted-average-share calculation as labelled fallback, trailing EPS as last resort, otherwise N/A with a reason); shown in KPI cards and Profitability.
- **UI redesign**: solid navy/teal palette, no emojis or gradients, KPI cards, consistent status colours (green/blue/amber-red/grey) with text labels, grouped sidebar, standard chart styling, cash-flow composition chart, data-source/refresh header.

## Data points that cannot be reliably derived
- Liquid-fund / fixed-deposit flows inside CFI (not separable in Yahoo or the NSE XBRL tags) – manual entry only.
- Quarterly cash flows and more than ~5 quarters of history (Yahoo limits) – Benford sample may be small.
- Reporting basis (consolidated vs standalone) from Yahoo.
- Retained earnings (proxy: other equity); actual debt maturity profile (assumed borrowings ÷ 10).

## Testing
**Executed (offline, with the Streamlit calls stubbed and Yahoo data simulated – no internet in the build environment):** full script run for XML and Yahoo-shaped data, blank and filled covenants, prefilled cash flows, manual CFO, CFI adjustment, valid/invalid custom thresholds, low-N Benford, missing EPS, odd interest/zero equity, capital-intensive profile, per-company state isolation; schedule formatting (normal, infinite, empty); direction-aware threshold effects; wizard capacity; Benford sample (leaf filter, alias de-duplication, quarterly/annual rule); EPS block; Excel export; compile of all Python files; search for removed wording.
**Not executed – please verify manually on the deployed site:** live Yahoo fetches for TCS, BHEL and Marico (EPS availability, quarterly Benford sample size, Marico CFI lines); pop-up open/close behaviour; chart rendering in the browser; download buttons; Render deployment.
