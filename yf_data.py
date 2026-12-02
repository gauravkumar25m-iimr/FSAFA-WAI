"""Yahoo Finance helpers (market data + statement fallback). All amounts converted to ₹ crore."""
import pandas as pd
from core import CR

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
    """Two latest annual years from Yahoo -> (current, prior) fin dicts. Best-effort field mapping."""
    import yfinance as yf
    t = yf.Ticker(sym + '.NS'); bs, fi, cf = t.balance_sheet, t.financials, t.cashflow
    if bs is None or bs.empty or fi is None or fi.empty: raise ValueError('Yahoo Finance returned no statements for this symbol.')
    def g(df, names, i):
        for n in names:
            if n in df.index and i < df.shape[1] and pd.notna(df.loc[n].iloc[i]): return float(df.loc[n].iloc[i]) / CR
        return 0.0
    def one(i):
        f = dict(rev=g(fi, ['Total Revenue'], i), other_inc=g(fi, ['Other Income Expense'], i), dep=g(cf, ['Depreciation And Amortization', 'Depreciation Amortization Depletion'], i),
                 fin=g(fi, ['Interest Expense'], i), pbt=g(fi, ['Pretax Income'], i), tax=g(fi, ['Tax Provision'], i), pat=g(fi, ['Net Income'], i),
                 expenses=g(fi, ['Total Expenses'], i))
        f['pat_owner'] = f['pat']; f['eps'] = g(fi, ['Basic EPS'], i) * CR or None
        f['ebit'] = g(fi, ['EBIT'], i) or f['pbt'] + f['fin']; f['ebitda'] = g(fi, ['EBITDA'], i) or f['ebit'] + f['dep']
        f.update(ta=g(bs, ['Total Assets'], i), ca=g(bs, ['Current Assets'], i), cl=g(bs, ['Current Liabilities'], i),
                 tl=g(bs, ['Total Liabilities Net Minority Interest'], i), equity=g(bs, ['Stockholders Equity', 'Total Equity Gross Minority Interest'], i),
                 re=g(bs, ['Retained Earnings'], i), inv=g(bs, ['Inventory'], i), rec=g(bs, ['Accounts Receivable', 'Receivables'], i),
                 cash=g(bs, ['Cash And Cash Equivalents'], i), bank=0.0, cur_inv=g(bs, ['Other Short Term Investments'], i), nc_inv=g(bs, ['Long Term Equity Investment', 'Investments And Advances'], i), eq_inv=0.0)
        f['tl'] = f['tl'] or f['ta'] - f['equity']; f['debt'] = g(bs, ['Total Debt'], i)
        f['liquid'] = f['cash'] + f['bank'] + f['cur_inv']; f['net_debt'] = f['debt'] - f['liquid']
        f['cfo'] = g(cf, ['Operating Cash Flow'], i); f['cfi'] = g(cf, ['Investing Cash Flow'], i)
        f['int_paid'] = g(cf, ['Interest Paid Supplemental Data', 'Interest Paid Cfo'], i) or f['fin']
        f['repay'] = abs(g(cf, ['Repayment Of Debt'], i))
        f['capex'] = abs(g(cf, ['Capital Expenditure'], i))
        f['noa'] = (f['ta'] - f['liquid'] - f['nc_inv']) - (f['tl'] - f['debt'])
        return f
    raw = [(nm, str(ix), str(getattr(c, 'date', lambda: c)()), float(df.loc[ix, c])) for nm, df in (('Balance Sheet', bs), ('Income Statement', fi), ('Cash Flow', cf))
           for ix in df.index for c in df.columns if pd.notna(df.loc[ix, c])]  # every reported number, all years -> Benford
    return one(0), one(1), str(bs.columns[0].date()), str(bs.columns[1].date()), raw

def search(q):
    """Live company search on Yahoo -> [(name, NSE symbol)]"""
    import yfinance as yf
    out = []
    for r in (yf.Search(q, max_results=12).quotes or []):
        s = r.get('symbol', '')
        if s.endswith('.NS'): out.append((r.get('longname') or r.get('shortname') or s, s[:-3]))
    return out
