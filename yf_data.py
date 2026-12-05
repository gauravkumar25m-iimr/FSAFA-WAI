"""Yahoo Finance helpers: market data, statements (₹ crore), Benford leaf-item sample, EPS."""
import re, datetime as dt
import numpy as np, pandas as pd
from core import CR, NONCURRENCY, BENFORD_METHOD
VERSION = 2

# ---- Benford whitelist: canonical accounting concept -> aliases in preference order (first available alias is the only one used)
LEAF = {
 'Cash and cash equivalents': ['Cash And Cash Equivalents', 'Cash Financial'], 'Other short-term investments': ['Other Short Term Investments'],
 'Trade receivables': ['Accounts Receivable', 'Gross Accounts Receivable'], 'Allowance for doubtful receivables': ['Allowance For Doubtful Accounts Receivable'],
 'Inventory': ['Inventory'], 'Prepaid assets': ['Prepaid Assets'], 'Other current assets': ['Other Current Assets'],
 'Land and improvements': ['Land And Improvements'], 'Buildings and improvements': ['Buildings And Improvements'], 'Machinery and equipment': ['Machinery Furniture Equipment'],
 'Capital work in progress': ['Construction In Progress'], 'Accumulated depreciation': ['Accumulated Depreciation'], 'Goodwill': ['Goodwill'], 'Other intangible assets': ['Other Intangible Assets'],
 'Long-term equity investments': ['Long Term Equity Investment'], 'Other non-current assets': ['Other Non Current Assets'],
 'Trade payables': ['Accounts Payable'], 'Current debt': ['Current Debt'], 'Current lease obligations': ['Current Capital Lease Obligation'], 'Current provisions': ['Current Provisions'],
 'Other current liabilities': ['Other Current Liabilities'], 'Current deferred revenue': ['Current Deferred Revenue'], 'Long-term debt': ['Long Term Debt'],
 'Long-term lease obligations': ['Long Term Capital Lease Obligation'], 'Long-term provisions': ['Long Term Provisions'], 'Other non-current liabilities': ['Other Non Current Liabilities'],
 'Deferred tax liabilities': ['Non Current Deferred Taxes Liabilities'], 'Share capital': ['Capital Stock', 'Common Stock'], 'Additional paid-in capital': ['Additional Paid In Capital'],
 'Retained earnings': ['Retained Earnings'], 'Minority interest': ['Minority Interest'],
 'Operating revenue': ['Operating Revenue', 'Total Revenue'], 'Cost of revenue': ['Cost Of Revenue'], 'Selling, general and administration': ['Selling General And Administration'],
 'Other operating expenses': ['Other Operating Expenses'], 'Employee cost': ['Salaries And Wages'],
 'Depreciation and amortisation': ['Depreciation And Amortization In Income Statement', 'Depreciation Amortization Depletion Income Statement', 'Depreciation And Amortization', 'Depreciation Amortization Depletion'],
 'Interest expense': ['Interest Expense', 'Interest Expense Non Operating'], 'Interest income': ['Interest Income', 'Interest Income Non Operating'],
 'Other non-operating income': ['Other Non Operating Income Expenses'], 'Special items': ['Special Income Charges'], 'Tax provision': ['Tax Provision'],
 'Equity-method income': ['Earnings From Equity Interest', 'Earnings From Equity Interest Net Of Tax'], 'Minority interest (P&L)': ['Minority Interests'],
 'Deferred income tax': ['Deferred Income Tax', 'Deferred Tax'], 'Stock-based compensation': ['Stock Based Compensation'], 'Change in receivables': ['Change In Receivables', 'Changes In Account Receivables'],
 'Change in inventory': ['Change In Inventory'], 'Change in payables': ['Change In Payables And Accrued Expense', 'Change In Payable'], 'Change in other current assets': ['Change In Other Current Assets'],
 'Change in other current liabilities': ['Change In Other Current Liabilities'], 'Other non-cash items': ['Other Non Cash Items'],
 'Capital expenditure': ['Purchase Of PPE', 'Capital Expenditure'], 'Sale of PPE': ['Sale Of PPE'], 'Business acquisitions': ['Purchase Of Business'], 'Business disposals': ['Sale Of Business'],
 'Purchase of investments': ['Purchase Of Investment'], 'Sale of investments': ['Sale Of Investment'], 'Other investing flows': ['Net Other Investing Changes'],
 'Interest paid': ['Interest Paid Supplemental Data', 'Interest Paid Cfo', 'Interest Paid Cff'], 'Income tax paid': ['Income Tax Paid Supplemental Data'],
 'Debt issued': ['Issuance Of Debt', 'Long Term Debt Issuance'], 'Debt repaid': ['Repayment Of Debt', 'Long Term Debt Payments'], 'Dividends paid': ['Cash Dividends Paid', 'Common Stock Dividend Paid'],
 'Share issuance': ['Common Stock Issuance', 'Issuance Of Capital Stock'], 'Share repurchase': ['Common Stock Payments', 'Repurchase Of Capital Stock'], 'Other financing flows': ['Net Other Financing Charges'],
}
ALIAS2CONCEPT = {al: c for c, als in LEAF.items() for al in als}

def _frames(t):
    gp = lambda n: getattr(t, n, None)
    return dict(bs_a=gp('balance_sheet'), bs_q=gp('quarterly_balance_sheet'), is_a=gp('income_stmt') if gp('income_stmt') is not None else gp('financials'),
                is_q=gp('quarterly_income_stmt') if gp('quarterly_income_stmt') is not None else gp('quarterly_financials'), cf_a=gp('cashflow'), cf_q=gp('quarterly_cashflow'))

def _ok(df): return df is not None and hasattr(df, 'empty') and not df.empty

def benford_sample(fr):
    """Leaf-level, de-aliased, period-unique sample. Quarterly preferred; annual only for years ending before the quarterly window."""
    items, excl_rows = [], []
    all_names, used_names = set(), set()
    for kind in ('bs', 'is', 'cf'):
        a, q = fr[kind + '_a'], fr[kind + '_q']
        pcols = []                                           # (frame, column, period type)
        qcols = list(q.columns) if _ok(q) else []
        if _ok(q): pcols += [(q, c, 'Quarter') for c in qcols]
        if _ok(a):
            for c in a.columns:
                if kind == 'bs':                              # balance-sheet dates must simply be unique
                    if not any(pd.Timestamp(c) == pd.Timestamp(x) for x in qcols): pcols.append((a, c, 'Annual'))
                else:                                         # flows: annual year only if it ends before the quarterly window starts
                    if not qcols or pd.Timestamp(c) < pd.Timestamp(min(qcols)) - pd.Timedelta(days=60): pcols.append((a, c, 'Annual'))
        for df in [x for x in (a, q) if _ok(x)]: all_names |= set(map(str, df.index))
        for conc, aliases in LEAF.items():
            for df, c, pt in pcols:
                for al in aliases:
                    if al in df.index and pd.notna(df.loc[al, c]) and float(df.loc[al, c]) != 0:
                        items.append(('Yahoo Finance', conc, str(pd.Timestamp(c).date()), float(df.loc[al, c]), pt)); used_names.add(al); break
    # classify everything that was not used
    for nm in sorted(all_names - used_names):
        if NONCURRENCY.search(nm): why = 'Non-currency field (shares, ratio, per-share, %)'
        elif nm in ALIAS2CONCEPT: why = 'Alias of a concept already counted (or no value)'
        else: why = 'Aggregate / derived / reconciliation item – not a leaf accounting concept'
        excl_rows.append((nm, why))
    ex = pd.DataFrame(excl_rows, columns=['Yahoo line item', 'Reason excluded'])
    meta = dict(source='Yahoo Finance standardised statements (quarterly where available, annual otherwise)', excluded_aggregate=int(ex['Reason excluded'].str.startswith('Aggregate').sum()),
                excluded_non_currency=int(ex['Reason excluded'].str.startswith('Non-currency').sum()), excluded_alias=int(ex['Reason excluded'].str.startswith('Alias').sum()), excluded_table=ex,
                quarters=len({str(pd.Timestamp(c).date()) for kind in ('bs', 'is', 'cf') for c in (fr[kind+'_q'].columns if _ok(fr[kind+'_q']) else [])}),
                note=BENFORD_METHOD)
    return items, meta

def eps_block(fr, info, ni_row_names=('Net Income Common Stockholders',)):
    """Reported EPS (preferred) or, failing that, calculated EPS = NI to ordinary shareholders ÷ weighted-average shares. Never closing shares."""
    out = dict(basic=None, diluted=None, basic_prior=None, period='', calc=False, source='', reason=None)
    ia = fr['is_a']
    def row(df, names, i):
        for n in names:
            if _ok(df) and n in df.index and i < df.shape[1] and pd.notna(df.loc[n].iloc[i]): return float(df.loc[n].iloc[i])
        return None
    if _ok(ia):
        out['basic'], out['diluted'], out['basic_prior'] = row(ia, ['Basic EPS'], 0), row(ia, ['Diluted EPS'], 0), row(ia, ['Basic EPS'], 1)
        out['period'] = 'FY ending ' + str(pd.Timestamp(ia.columns[0]).date())
        if out['basic'] is not None or out['diluted'] is not None: out['source'] = 'Reported – Yahoo Finance annual income statement'
    if out['basic'] is None and _ok(ia):
        ni, wa = row(ia, list(ni_row_names), 0), row(ia, ['Basic Average Shares'], 0); ni0, wa0 = row(ia, list(ni_row_names), 1), row(ia, ['Basic Average Shares'], 1)
        if ni and wa:
            out['basic'] = ni / wa; out['calc'] = True; out['source'] = 'Calculated – net income to ordinary shareholders ÷ weighted-average basic shares (not reported by the provider)'
            if ni0 and wa0: out['basic_prior'] = ni0 / wa0
            dw = row(ia, ['Diluted Average Shares'], 0)
            if dw: out['diluted'] = ni / dw
    if out['basic'] is None and out['diluted'] is None:
        te = (info or {}).get('trailingEps')
        if te: out['basic'] = float(te); out['period'] = 'Trailing twelve months'; out['source'] = 'Reported (trailing) – Yahoo Finance quote data; basic/diluted split not provided'
        else: out['reason'] = 'Yahoo Finance returned no EPS fields and no weighted-average share count for this company, so EPS cannot be sourced or calculated reliably.'
    return out

def market(sym):
    """Market data. Tries fast_info (most reliable), then price x shares, then .info. Raises if market cap cannot be obtained."""
    import yfinance as yf
    t = yf.Ticker(sym + '.NS'); mc = price = shares = None; name, sector, errs = sym, None, []
    try:
        fi = t.fast_info
        g = lambda *ks: next((fi[k] for k in ks if k in fi and fi[k]), None)
        mc = g('marketCap', 'market_cap'); price = g('lastPrice', 'last_price'); shares = g('shares')
    except Exception as e: errs.append(f"fast_info: {e}")
    if not price:
        try: price = float(t.history(period='5d')['Close'].dropna().iloc[-1])
        except Exception as e: errs.append(f"history: {e}")
    info = {}
    try: info = t.info or {}
    except Exception as e: errs.append(f"info: {e}")
    name = info.get('longName') or name; sector = info.get('sector')
    mc = mc or info.get('marketCap'); price = price or info.get('currentPrice') or info.get('regularMarketPrice'); shares = shares or info.get('sharesOutstanding')
    if not mc and price and shares: mc = price * shares
    if not mc:
        try:
            sh = t.get_shares_full(start=None); mc = price * float(sh.dropna().iloc[-1]) if price is not None and sh is not None and len(sh) else None
        except Exception as e: errs.append(f"shares: {e}")
    if not mc: raise RuntimeError('; '.join(errs) or 'Yahoo returned no market capitalisation')
    return dict(name=name, price=price, mcap=mc / CR, sector=sector, industry=info.get('industry'))

def statements(sym):
    """Two latest annual years -> (current, prior, date1, date0, extras). Best-effort mapping of Yahoo labels. Amounts in ₹ crore."""
    import yfinance as yf
    t = yf.Ticker(sym + '.NS'); fr = _frames(t); bs, fi, cf = fr['bs_a'], fr['is_a'], fr['cf_a']
    if not _ok(bs) or not _ok(fi): raise ValueError('Yahoo Finance returned no statements for this symbol.')
    def g(df, names, i):
        for n in names:
            if _ok(df) and n in df.index and i < df.shape[1] and pd.notna(df.loc[n].iloc[i]): return float(df.loc[n].iloc[i]) / CR
        return 0.0
    def one(i):
        f = dict(rev=g(fi, ['Total Revenue'], i), other_inc=g(fi, ['Other Income Expense'], i), dep=g(cf, ['Depreciation And Amortization', 'Depreciation Amortization Depletion'], i),
                 fin=g(fi, ['Interest Expense'], i), pbt=g(fi, ['Pretax Income'], i), tax=g(fi, ['Tax Provision'], i), pat=g(fi, ['Net Income'], i), expenses=g(fi, ['Total Expenses'], i))
        f['pat_owner'] = f['pat']; f['eps'] = g(fi, ['Basic EPS'], i) * CR or None
        f['eps_basic'] = f['eps']; f['eps_diluted'] = g(fi, ['Diluted EPS'], i) * CR or None
        f['ebit'] = g(fi, ['EBIT'], i) or f['pbt'] + f['fin']; f['ebitda'] = g(fi, ['EBITDA'], i) or f['ebit'] + f['dep']
        f.update(ta=g(bs, ['Total Assets'], i), ca=g(bs, ['Current Assets'], i), cl=g(bs, ['Current Liabilities'], i), tl=g(bs, ['Total Liabilities Net Minority Interest'], i),
                 equity=g(bs, ['Stockholders Equity', 'Total Equity Gross Minority Interest'], i), re=g(bs, ['Retained Earnings'], i), inv=g(bs, ['Inventory'], i),
                 rec=g(bs, ['Accounts Receivable', 'Receivables'], i), cash=g(bs, ['Cash And Cash Equivalents'], i), bank=0.0, cur_inv=g(bs, ['Other Short Term Investments'], i),
                 nc_inv=g(bs, ['Long Term Equity Investment', 'Investments And Advances'], i), eq_inv=0.0)
        f['tl'] = f['tl'] or f['ta'] - f['equity']; f['debt'] = g(bs, ['Total Debt'], i)
        f['liquid'] = f['cash'] + f['bank'] + f['cur_inv']; f['net_debt'] = f['debt'] - f['liquid']
        f['cfo'] = g(cf, ['Operating Cash Flow'], i); f['cfi'] = g(cf, ['Investing Cash Flow'], i); f['cff'] = g(cf, ['Financing Cash Flow'], i)
        f['cfo_rep'] = f['cfo']; f['cfi_rep'] = f['cfi']; f['cfi_adj'] = None
        f['int_paid'] = g(cf, ['Interest Paid Supplemental Data', 'Interest Paid Cfo'], i) or f['fin']
        f['repay'] = abs(g(cf, ['Repayment Of Debt'], i)); f['capex'] = abs(g(cf, ['Capital Expenditure'], i))
        f['noa'] = (f['ta'] - f['liquid'] - f['nc_inv']) - (f['tl'] - f['debt'])
        return f
    try: info = t.info or {}
    except Exception: info = {}
    items, meta = benford_sample(fr)
    invest_lines = {}
    if _ok(cf):
        for n in ['Purchase Of Investment', 'Sale Of Investment', 'Net Investment Purchase And Sale', 'Capital Expenditure', 'Purchase Of Business', 'Sale Of Business', 'Investing Cash Flow']:
            if n in cf.index and pd.notna(cf.loc[n].iloc[0]): invest_lines[n] = float(cf.loc[n].iloc[0]) / CR
    extras = dict(bf_items=items, bf_meta=meta, eps=eps_block(fr, info), invest_lines=invest_lines, fetched=dt.datetime.now().strftime('%d %b %Y %H:%M'))
    return one(0), one(1), str(bs.columns[0].date()), str(bs.columns[1].date()), extras

def search(q):
    """Live company search on Yahoo -> [(name, NSE symbol)]"""
    import yfinance as yf
    out = []
    for r in (yf.Search(q, max_results=12).quotes or []):
        s = r.get('symbol', '')
        if s.endswith('.NS'): out.append((r.get('longname') or r.get('shortname') or s, s[:-3]))
    return out
