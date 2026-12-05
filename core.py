"""Calculation engine: XBRL parsing, metrics, Solvency Health Index, Benford, debt sizing, shocks."""
import math, copy, re
import xml.etree.ElementTree as ET
from datetime import date
import numpy as np, pandas as pd
from scipy.optimize import linprog

VERSION = 2
CR = 1e7  # NSE integrated filings are in rupees -> crore
X = '{http://www.xbrl.org/2003/instance}'
XD = 'http://xbrl.org/2006/xbrldi'

# ----------------------------------------------------------------------------- XBRL parsing
def parse_xbrl(data: bytes):
    root = ET.fromstring(data)
    ctx, ident = {}, None
    for c in root.iter(X + 'context'):
        per = c.find(X + 'period')
        s, e, i = (per.findtext(X + 'startDate'), per.findtext(X + 'endDate'), per.findtext(X + 'instant'))
        dim = c.find(X + 'scenario') is not None or c.find('.//' + X + 'segment') is not None
        idn = c.find('.//' + X + 'identifier')
        if ident is None and idn is not None:
            ident = (idn.get('scheme', ''), (idn.text or '').strip())
        d = lambda x: date.fromisoformat(x) if x else None
        ctx[c.get('id')] = dict(s=d(s), e=d(e or i), inst=bool(i), dim=dim)
    facts = []
    for el in root:
        if 'contextRef' not in el.attrib or not el.tag.startswith('{') or 'in-capmkt' not in el.tag:
            continue
        try:
            v = float(el.text)
        except (TypeError, ValueError):
            continue
        facts.append((el.tag.split('}')[1], el.get('contextRef'), v))
    # main fiscal year = latest end date having an ~annual duration context without dimensions
    ann = [c for c in ctx.values() if not c['inst'] and not c['dim'] and 300 <= (c['e'] - c['s']).days <= 380]
    if not ann:
        raise ValueError('No annual (full-year) figures found – upload the annual/Q4 integrated filing.')
    fy = max(c['e'] for c in ann)
    t = {}
    for tag, cid, v in facts:
        c = ctx.get(cid)
        if not c or c['dim'] or c['e'] != fy:
            continue
        if c['inst'] or 300 <= (c['e'] - c['s']).days <= 380:
            t[tag] = v
    return dict(fy=fy, tags=t, facts=facts, ctx=ctx, ident=ident)

def extract_fin(t: dict, eps_key='BasicEarningsLossPerShareFromContinuingAndDiscontinuedOperations'):
    g = lambda k: t.get(k, 0.0) / CR
    has = lambda k: k in t
    f = {}
    f['rev'] = g('RevenueFromOperations'); f['other_inc'] = g('OtherIncome'); f['dep'] = g('DepreciationDepletionAndAmortisationExpense')
    f['fin'] = g('FinanceCosts'); f['pbt'] = g('ProfitBeforeTax'); f['tax'] = g('TaxExpense'); f['pat'] = g('ProfitLossForPeriod')
    f['pat_owner'] = g('ProfitOrLossAttributableToOwnersOfParent') or f['pat']
    f['eps'] = t.get(eps_key)
    f['ebit'] = f['pbt'] + f['fin']; f['ebitda'] = f['ebit'] + f['dep']
    f['expenses'] = g('Expenses')
    for k, tag in dict(ta='Assets', ca='CurrentAssets', cl='CurrentLiabilities', tl='Liabilities', equity='Equity', re='OtherEquity',
                       inv='Inventories', rec='TradeReceivablesCurrent', cash='CashAndCashEquivalents', bank='BankBalanceOtherThanCashAndCashEquivalents',
                       cur_inv='CurrentInvestments', nc_inv='NoncurrentInvestments', eq_inv='InvestmentsAccountedForUsingEquityMethod').items():
        f[k] = g(tag)
    f['tl'] = f['tl'] or (f['ta'] - f['equity'])
    f['debt'] = g('BorrowingsNoncurrent') + g('BorrowingsCurrent')
    f['liquid'] = f['cash'] + f['bank'] + f['cur_inv']
    f['net_debt'] = f['debt'] - f['liquid']
    f['cfo'] = g('CashFlowsFromUsedInOperatingActivities') if has('CashFlowsFromUsedInOperatingActivities') else None
    f['cfi'] = g('CashFlowsFromUsedInInvestingActivities') if has('CashFlowsFromUsedInInvestingActivities') else None
    f['int_paid'] = g('InterestPaidClassifiedAsFinancingActivities') + g('InterestPaidClassifiedAsOperatingActivities') or f['fin']
    f['repay'] = g('RepaymentsOfBorrowingsClassifiedAsFinancingActivities')
    f['capex'] = g('PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities')
    f['noa'] = (f['ta'] - f['liquid'] - f['nc_inv']) - (f['tl'] - f['debt'])
    f['cfo_rep'] = f['cfo']; f['cfi_rep'] = f['cfi']; f['cfi_adj'] = None
    f['cff'] = g('CashFlowsFromUsedInFinancingActivities') if has('CashFlowsFromUsedInFinancingActivities') else None
    f['eps_basic'] = f['eps']; f['eps_diluted'] = t.get('DilutedEarningsLossPerShareFromContinuingAndDiscontinuedOperations')
    return f

# ----------------------------------------------------------------------------- metric definitions
# key: (name, pillar, higher_is_better, adverse, excellent, worst/lo, best/hi, fmt, weight, formula)
GEN, CAP = 'General', 'Capital-intensive (utilities, infra, power, telecom)'
D = {
 # short-term solvency / liquidity (15)
 'cr':   ('Current Ratio', 'Short-term Solvency', 1, 1.0, 1.5, .4, 2.5, 'x', 3, 'Current Assets ÷ Current Liabilities'),
 'tacr': ('Time-Adjusted Current Ratio', 'Short-term Solvency', 1, .9, 1.2, .3, 2.0, 'x', 3, '(Cash+Bank+Cur.Inv + 80% Receivables + 40% Inventory) ÷ Current Liabilities'),
 'ocfr': ('Operating Cash Flow Ratio', 'Short-term Solvency', 1, .2, .5, -.1, 1.0, 'x', 4, 'CFO ÷ Current Liabilities'),
 'dir':  ('Defensive Interval Ratio (days)', 'Short-term Solvency', 1, 60, 120, 0, 240, 'd', 2.5, '(Cash+Bank+Cur.Inv + Receivables) ÷ (Cash operating expenses ÷ 365)'),
 'cce':  ('Cash Conversion Efficiency', 'Short-term Solvency', 1, .5, .8, 0, 1.1, '%', 2.5, 'CFO ÷ EBITDA'),
 # long-term solvency (25)
 'dscr': ('DSCR', 'Long-term Solvency', 1, 1.0, 1.5, .5, 2.5, 'x', 7, 'CFADS (CFO) ÷ (Interest paid + Borrowings repaid)'),
 'icr':  ('Interest Coverage (ICR)', 'Long-term Solvency', 1, 2.0, 4.0, 0, 8, 'x', 6, 'EBIT ÷ Finance costs'),
 'nde':  ('Net Debt / EBITDA', 'Long-term Solvency', 0, 4.0, 2.0, 7, 0, 'x', 5, '(Borrowings − Cash − Bank − Cur.Inv) ÷ EBITDA'),
 'de':   ('Debt / Equity', 'Long-term Solvency', 0, 2.0, 1.0, 4, 0, 'x', 4, 'Borrowings ÷ Total Equity'),
 'ffod': ('FFO / Total Debt', 'Long-term Solvency', 1, .15, .30, 0, .5, '%', 3, '(PAT + Depreciation) ÷ Borrowings'),
 # distress (25)
 'zpp':  ('Altman Z″ (emerging / non-mfg)', 'Distress Scores', 1, 1.10, 2.60, -1, 5, 'n', 9, '6.56·X1 + 3.26·X2 + 6.72·X3 + 1.05·X4'),
 'z':    ('Altman Z (listed manufacturer)', 'Distress Scores', 1, 1.81, 2.99, -1, 5, 'n', 6, '1.2·X1 + 1.4·X2 + 3.3·X3 + 0.6·X4 + 1.0·X5  (X4 uses market cap)'),
 'ohl':  ('Ohlson O-Score → P(distress)', 'Distress Scores', 0, .25, .05, .8, 0, '%', 10, 'P = e^T ÷ (1+e^T)'),
 # earnings quality (20)
 'sloan':('Sloan Ratio (TATA)', 'Earnings Quality', 0, .10, .05, .25, -.10, '%', 6, '(Net Income − CFO) ÷ Average Total Assets'),
 'bsa':  ('Balance-Sheet Accrual Ratio', 'Earnings Quality', 0, .10, .05, .25, -.05, '%', 5, 'ΔNOA ÷ Average NOA'),
 'cfa':  ('Cash-Flow Accrual Ratio', 'Earnings Quality', 0, .15, .05, .30, -.05, '%', 6, '[NI − (CFO + CFI)] ÷ Average NOA'),
 'bf':   ('Benford KS ÷ cut-off', 'Earnings Quality', 0, 1.0, .6, 2.0, 0, 'n', 3, 'max|cum. actual − cum. Benford| ÷ (1.36/√N)'),
 # profitability (15)
 'patg': ('PAT Growth (YoY)', 'Profitability', 1, 0.0, .10, -.4, .4, '%', 2, '(PAT₁ ÷ PAT₀) − 1'),
 'pm':   ('PAT Margin', 'Profitability', 1, .05, .12, -.05, .25, '%', 3, 'PAT ÷ Revenue from operations'),
 'roce': ('ROCE', 'Profitability', 1, .08, .15, 0, .3, '%', 4, 'EBIT ÷ (Total Assets − Current Liabilities)'),
 'epsg': ('EPS Growth (YoY)', 'Profitability', 1, 0.0, .10, -.4, .4, '%', 2, '(EPS₁ ÷ EPS₀) − 1'),
 'roe':  ('ROE (DuPont)', 'Profitability', 1, .08, .15, -.05, .30, '%', 4, 'Tax burden × Interest burden × EBIT margin × Asset turnover × Equity multiplier'),
 # DuPont components (display only, weight 0)
 'tb':   ('Tax burden (PAT ÷ PBT)', 'DuPont', 1, .60, .70, .3, 1.0, 'x', 0, 'PAT ÷ PBT'),
 'ib':   ('Interest burden (PBT ÷ EBIT)', 'DuPont', 1, .60, .85, .3, 1.0, 'x', 0, 'PBT ÷ EBIT'),
 'em_':  ('EBIT margin', 'DuPont', 1, .08, .15, -.05, .3, '%', 0, 'EBIT ÷ Revenue'),
 'ato':  ('Asset turnover', 'DuPont', 1, .30, .80, .05, 1.5, 'x', 0, 'Revenue ÷ Total Assets'),
 'emu':  ('Equity multiplier', 'DuPont', 0, 4.0, 2.5, 7, 1, 'x', 0, 'Total Assets ÷ Total Equity'),
}
CAP_OVR = {'cr': (.8, 1.2), 'tacr': (.7, 1.0), 'ocfr': (.15, .35), 'dscr': (1.0, 1.3), 'icr': (1.75, 3.0), 'nde': (5.5, 3.5), 'de': (3.0, 1.5),
           'ffod': (.10, .20), 'ato': (.2, .4), 'emu': (5.0, 3.0), 'pm': (.04, .10), 'roce': (.07, .12), 'em_': (.15, .30)}
PILLAR_W = {'Short-term Solvency': 15, 'Long-term Solvency': 25, 'Distress Scores': 25, 'Earnings Quality': 20, 'Profitability': 15}
BANDS = (40, 75)  # SHI / score: <40 Adverse, 40-75 Decent, >=75 Excellent

def thr(key, profile):
    d = D[key]; a, e = d[3], d[4]
    if profile == CAP and key in CAP_OVR: a, e = CAP_OVR[key]
    return a, e

def fmt(v, kind):
    if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))): return 'n/a'
    return {'x': f'{v:,.2f}x', '%': f'{v*100:,.1f}%', 'd': f'{v:,.0f} d', 'n': f'{v:,.2f}'}[kind]

def make(key, val, inputs, calc, profile=GEN, note='', ovr=None):
    nm, pill, hb, _, _, lo, hi, kind, w, formula = D[key]
    a, e = thr(key, profile); da, de = a, e
    custom = bool(ovr and key in ovr)
    if custom:
        a, e = ovr[key]
        if hb:                                   # keep interpolation anchors ordered around custom limits
            if lo >= a: lo = a - (e - a)
            if hi <= e: hi = e + (e - a)
        else:
            if lo <= a: lo = a + (a - e)
            if hi >= e: hi = e - (a - e)
    m = dict(key=key, name=nm, pillar=pill, value=val, kind=kind, weight=w, formula=formula, inputs=inputs, calc=calc, hb=bool(hb), adv=a, exc=e, note=note, custom=custom, def_adv=da, def_exc=de)
    if val is None or (isinstance(val, float) and (math.isnan(val) or math.isinf(val))):
        m.update(value=None, status='N/A', score=None); return m
    if hb:
        st = 'Adverse' if val < a else 'Excellent' if val >= e else 'Decent'
        sc = float(np.interp(val, [lo, a, e, hi], [0, BANDS[0], BANDS[1], 100]))
    else:
        st = 'Adverse' if val > a else 'Excellent' if val <= e else 'Decent'
        sc = float(np.interp(-val, [-lo, -a, -e, -hi], [0, BANDS[0], BANDS[1], 100]))
    m.update(status=st, score=sc)
    m['range'] = (f"Adverse: {'<' if hb else '>'} {fmt(a, kind)}  |  Decent: between  |  Excellent: {'≥' if hb else '≤'} {fmt(e, kind)}")
    return m

def band(score):
    return 'Adverse' if score < BANDS[0] else 'Excellent' if score >= BANDS[1] else 'Decent'

# ----------------------------------------------------------------------------- metrics engine
def sdiv(a, b):
    try:
        return None if (a is None or b is None or b == 0) else a / b
    except Exception: return None

def compute(c, p, mcap=None, benford=None, profile=GEN, ovr=None):
    """c = current-year fin dict, p = prior-year fin dict (₹ crore). Returns dict of metric dicts."""
    M = {}; add = lambda m: M.__setitem__(m['key'], m)
    mk_ = lambda *a, **k: make(*a, ovr=ovr, **k)
    cashopex = c['expenses'] - c['dep'] if c['expenses'] else None
    # --- short-term
    add(mk_('cr', sdiv(c['ca'], c['cl']), [('Current assets', c['ca']), ('Current liabilities', c['cl'])], f"{c['ca']:,.0f} ÷ {c['cl']:,.0f}", profile))
    tacr_n = c['liquid'] + .8 * c['rec'] + .4 * c['inv']
    add(mk_('tacr', sdiv(tacr_n, c['cl']), [('Cash+Bank+Cur.Inv', c['liquid']), ('Receivables ×80%', .8 * c['rec']), ('Inventory ×40%', .4 * c['inv']), ('Current liabilities', c['cl'])],
             f"({c['liquid']:,.0f} + {.8*c['rec']:,.0f} + {.4*c['inv']:,.0f}) ÷ {c['cl']:,.0f}", profile, 'Realisation weights: cash and liquid investments 100%, receivables 80%, inventory 40% (analyst assumptions, editable in core.py).'))
    add(mk_('ocfr', sdiv(c['cfo'], c['cl']), [('CFO', c['cfo']), ('Current liabilities', c['cl'])], f"{c['cfo']} ÷ {c['cl']:,.0f}", profile))
    dir_ = sdiv(c['liquid'] + c['rec'], cashopex / 365 if cashopex else None)
    add(mk_('dir', dir_, [('Cash+Bank+Cur.Inv', c['liquid']), ('Receivables', c['rec']), ('Cash opex (Expenses − Dep.)', cashopex)], f"({c['liquid']:,.0f}+{c['rec']:,.0f}) ÷ ({cashopex:,.0f}/365)" if cashopex else '', profile))
    add(mk_('cce', sdiv(c['cfo'], c['ebitda']), [('CFO', c['cfo']), ('EBITDA', c['ebitda'])], f"{c['cfo']} ÷ {c['ebitda']:,.0f}", profile))
    # --- long-term
    ds = c['int_paid'] + c['repay']
    add(mk_('dscr', sdiv(c['cfo'], ds), [('CFADS (CFO)', c['cfo']), ('Interest paid', c['int_paid']), ('Borrowings repaid (gross, cash-flow stmt)', c['repay'])], f"{c['cfo']} ÷ ({c['int_paid']:,.0f}+{c['repay']:,.0f})", profile,
             'Gross repayments include refinanced debt, so DSCR is conservative for rolling-debt borrowers (e.g. utilities).'))
    add(mk_('icr', sdiv(c['ebit'], c['fin']), [('EBIT (PBT + finance cost)', c['ebit']), ('Finance costs', c['fin'])], f"{c['ebit']:,.0f} ÷ {c['fin']:,.0f}", profile))
    add(mk_('nde', sdiv(c['net_debt'], c['ebitda']), [('Borrowings', c['debt']), ('Cash+Bank+Cur.Inv', c['liquid']), ('EBITDA', c['ebitda'])], f"({c['debt']:,.0f}−{c['liquid']:,.0f}) ÷ {c['ebitda']:,.0f}", profile))
    add(mk_('de', sdiv(c['debt'], c['equity']), [('Borrowings', c['debt']), ('Total equity', c['equity'])], f"{c['debt']:,.0f} ÷ {c['equity']:,.0f}", profile))
    ffo = c['pat'] + c['dep']
    add(mk_('ffod', sdiv(ffo, c['debt']), [('PAT', c['pat']), ('Depreciation', c['dep']), ('Borrowings', c['debt'])], f"({c['pat']:,.0f}+{c['dep']:,.0f}) ÷ {c['debt']:,.0f}", profile))
    # --- distress
    wc = c['ca'] - c['cl']; X1 = sdiv(wc, c['ta']); X2 = sdiv(c['re'], c['ta']); X3 = sdiv(c['ebit'], c['ta']); X4 = sdiv(c['equity'], c['tl'])
    zi = [('WC ÷ TA (X1)', X1), ('Reserves ÷ TA (X2) [retained-earnings proxy]', X2), ('EBIT ÷ TA (X3)', X3), ('Book equity ÷ TL (X4)', X4)]
    zpp = None if None in (X1, X2, X3, X4) else 6.56*X1 + 3.26*X2 + 6.72*X3 + 1.05*X4
    add(mk_('zpp', zpp, zi, f"6.56×{X1:.3f} + 3.26×{X2:.3f} + 6.72×{X3:.3f} + 1.05×{X4:.3f}" if zpp is not None else '', profile,
             'Retained earnings is not tagged in XBRL; "Other equity" (reserves & surplus) is used as proxy. Distress < 1.10, Grey 1.10–2.60, Safe > 2.60.'))
    mv = sdiv(mcap, c['tl']); X5 = sdiv(c['rev'], c['ta'])
    z = None if None in (X1, X2, X3, mv, X5) else 1.2*X1 + 1.4*X2 + 3.3*X3 + .6*mv + X5
    add(mk_('z', z, zi[:3] + [('Market cap ÷ TL (X4)', mv), ('Sales ÷ TA (X5)', X5)], f"1.2×{X1:.3f}+1.4×{X2:.3f}+3.3×{X3:.3f}+0.6×{mv:.3f}+1.0×{X5:.3f}" if z is not None else 'Needs market cap from Yahoo Finance', profile,
             'Designed for listed manufacturers; use Z″ for utilities/services.'))
    ni, ni0 = c['pat'], p['pat']
    T = (-1.32 - .407*math.log(c['ta']/100) + 6.03*c['tl']/c['ta'] - 1.43*wc/c['ta'] + .0757*c['cl']/c['ca'] - 1.72*(1 if c['tl'] > c['ta'] else 0)
         - 2.37*ni/c['ta'] - 1.83*ffo/c['tl'] + .285*(1 if (ni < 0 and ni0 < 0) else 0) - .521*(ni - ni0)/(abs(ni)+abs(ni0)+1e-9)) if c['ca'] and c['ta'] else None
    P = None if T is None else 1/(1+math.exp(-T))
    add(mk_('ohl', P, [('O-score T', T), ('Total assets', c['ta']), ('Total liabilities', c['tl']), ('WC', wc), ('CL/CA', sdiv(c['cl'], c['ca'])), ('FFO/TL', sdiv(ffo, c['tl'])), ('NI t / t-1', f"{ni:,.0f} / {ni0:,.0f}")],
             f"T = {T:.3f};  P = e^T/(1+e^T)" if T is not None else '', profile, 'GNP price index set to 100; TA in ₹ crore.'))
    # --- earnings quality
    avgTA = (c['ta'] + p['ta'])/2; avgNOA = (c['noa'] + p['noa'])/2
    add(mk_('sloan', sdiv(None if c['cfo'] is None else c['pat'] - c['cfo'], avgTA), [('Net income', c['pat']), ('CFO', c['cfo']), ('Avg total assets', avgTA)], f"({c['pat']:,.0f} − {c['cfo']}) ÷ {avgTA:,.0f}", profile))
    add(mk_('bsa', sdiv(c['noa'] - p['noa'], avgNOA), [('NOA t', c['noa']), ('NOA t-1', p['noa']), ('Avg NOA', avgNOA)], f"({c['noa']:,.0f} − {p['noa']:,.0f}) ÷ {avgNOA:,.0f}", profile,
             'NOA = (Total assets − cash/bank/investments) − (Total liabilities − borrowings). Capex-heavy firms will show high values by construction.'))
    adj = c.get('cfi_adj')
    cfa = None if c['cfo'] is None or c['cfi'] is None else c['pat'] - (c['cfo'] + c['cfi'])
    ci = [('Net income', c['pat']), ('CFO', c['cfo'])]
    if adj is not None: ci += [('CFI as reported', c.get('cfi_rep')), ('Less: net treasury-investment flows (analyst entry)', adj), ('CFI – operating capex & M&A (adjusted)', c['cfi'])]
    else: ci += [('CFI as reported (outflow negative)', c['cfi'])]
    ci += [('Average net operating assets (NOA)', avgNOA)]
    nt = ('Adjusted measure: CFI excludes the net treasury-investment flows (liquid funds, deposits, marketable securities) entered by the analyst, so CFO + CFI approximates free cash flow after operating capex and acquisitions. '
          if adj is not None else 'Uses CFI as reported (outflow negative). Treasury flows are not separated by the data source; if material, enter an adjustment in the Earnings Quality panel. ') + 'Denominator: average NOA.'
    m_cfa = mk_('cfa', sdiv(cfa, avgNOA), ci, f"({c['pat']:,.0f} − ({c['cfo']} + {c['cfi']})) ÷ {avgNOA:,.0f}" if cfa is not None else '', profile, nt)
    if adj is not None: m_cfa['name'] = 'Cash-Flow Accrual Ratio (adjusted)'
    add(m_cfa)
    if benford and not benford.get('low_n'):
        r = benford['ks'] / benford['cutoff']
        add(mk_('bf', r, [('N (numbers tested)', benford['n']), ('KS statistic', benford['ks']), ('Cut-off 1.36/√N', benford['cutoff']), ('MAD', benford['mad'])], f"{benford['ks']:.4f} ÷ {benford['cutoff']:.4f}", profile,
                 'Anomaly screen, not proof of manipulation. A ratio above 1.0 means the digit pattern deviates from Benford’s distribution at the 5% level.'))
    else:
        add(mk_('bf', None, [], '', profile))
    # --- profitability
    g = lambda a, b: None if not b else a/b - 1
    add(mk_('patg', g(c['pat'], p['pat']), [('PAT t', c['pat']), ('PAT t-1', p['pat'])], f"{c['pat']:,.0f} ÷ {p['pat']:,.0f} − 1", profile))
    add(mk_('pm', sdiv(c['pat'], c['rev']), [('PAT', c['pat']), ('Revenue', c['rev'])], f"{c['pat']:,.0f} ÷ {c['rev']:,.0f}", profile))
    ce = c['ta'] - c['cl']
    add(mk_('roce', sdiv(c['ebit'], ce), [('EBIT', c['ebit']), ('Capital employed (TA−CL)', ce)], f"{c['ebit']:,.0f} ÷ {ce:,.0f}", profile))
    add(mk_('epsg', g(c['eps'], p['eps']) if c['eps'] is not None and p['eps'] else None, [('EPS t (₹)', c['eps']), ('EPS t-1 (₹)', p['eps'])], f"{c['eps']} ÷ {p['eps']} − 1", profile))
    tb, ib, em, ato, emu = sdiv(c['pat'], c['pbt']), sdiv(c['pbt'], c['ebit']), sdiv(c['ebit'], c['rev']), sdiv(c['rev'], c['ta']), sdiv(c['ta'], c['equity'])
    roe = sdiv(c['pat'], c['equity'])
    add(mk_('roe', roe, [('Tax burden', tb), ('Interest burden', ib), ('EBIT margin', em), ('Asset turnover', ato), ('Equity multiplier', emu)], f"{tb:.3f} × {ib:.3f} × {em:.3f} × {ato:.3f} × {emu:.3f}" if None not in (tb, ib, em, ato, emu) else '', profile,
             'Year-end balances used so the identity ROE = PAT ÷ Equity holds exactly. Tax burden >1 can arise from deferred-tax credits / associate income.'))
    for k, v, i, cs in [('tb', tb, [('PAT', c['pat']), ('PBT', c['pbt'])], ''), ('ib', ib, [('PBT', c['pbt']), ('EBIT', c['ebit'])], ''), ('em_', em, [('EBIT', c['ebit']), ('Revenue', c['rev'])], ''),
                        ('ato', ato, [('Revenue', c['rev']), ('Total assets', c['ta'])], ''), ('emu', emu, [('Total assets', c['ta']), ('Equity', c['equity'])], '')]:
        add(mk_(k, v, i, cs or f"{i[0][1]:,.0f} ÷ {i[1][1]:,.0f}", profile))
    return M

def shi(M):
    """Solvency Health Index = Σ w_i·score_i / Σ w_i over available metrics (weights renormalised if a metric is n/a)."""
    pill = {}
    for m in M.values():
        if m['weight'] and m['score'] is not None:
            d = pill.setdefault(m['pillar'], [0, 0]); d[0] += m['weight']*m['score']; d[1] += m['weight']
    ps = {k: v[0]/v[1] for k, v in pill.items()}
    num = sum(v[0] for v in pill.values()); den = sum(v[1] for v in pill.values())
    raw = num/den if den else None
    cap = None
    if raw is not None:
        flags = []
        if M['zpp']['status'] == 'Adverse': flags.append('Altman Z″ in distress zone')
        if M['ohl']['status'] == 'Adverse': flags.append('Ohlson P(distress) > 25%')
        if M['bf']['status'] == 'Adverse': flags.append('Benford test failed')
        if flags and raw >= BANDS[1]: cap = (BANDS[1]-0.1, flags)
    final = None if raw is None else min(raw, cap[0]) if cap else raw
    return dict(score=final, raw=raw, status=None if final is None else band(final), pillars=ps, cap=cap, coverage=den/sum(m['weight'] for m in M.values() if m['weight']) if den else 0)

# ----------------------------------------------------------------------------- Benford first-digit screen
SKIP = ('Ratio', 'Coverage', 'PerShare', 'Earnings', 'FaceValue', 'Percentage', 'NumberOf', 'ScripCode')
NONCURRENCY = re.compile(r'number|shares|ratio|per share|pershare|\beps\b|percent|%|\bdays\b', re.I)
# XBRL facts that are subtotals / roll-ups / segment splits are excluded from the NSE-XML sample
XML_AGG = re.compile(r'^(Assets|Liabilities|Equity|EquityAndLiabilities|CurrentAssets|NoncurrentAssets|CurrentLiabilities|NoncurrentLiabilities|Income|Expenses|'
                     r'ProfitBeforeTax|ProfitLossForPeriod\w*|ProfitBeforeExceptionalItemsAndTax|ComprehensiveIncome\w*|OtherComprehensiveIncome\w*|'
                     r'EquityAttributableToOwnersOfParent|ProfitOrLossAttributableTo\w*|CashFlowsFromUsed\w*|NetIncrease\w*|Total\w*|Segment\w*|OtherEquity)$')
BENFORD_METHOD = ('Observations are the leading digits of reported rupee amounts for leaf-level accounting concepts only. Roll-ups (totals, gross profit, EBITDA, net income, free cash flow, working capital), '
                  'reconciliation lines and non-currency fields (share counts, ratios, per-share data) are excluded. Each accounting concept contributes one observation per period '
                  '(first available alias), so several labels for the same economic item are never counted twice. Quarterly statements are used where available; annual statements are added only '
                  'for fiscal years that end before the quarterly window starts, so no period is counted twice. Values below ₹1,000 are dropped. No data is duplicated or invented.')

def benford_values(items, meta=None, min_n=30, low_n=100):
    """items: tuples (source, line item, period, value[, period type]). Returns test results incl. the exact table used."""
    rows, seen = [], set()
    for it in items:
        src, item, per, v, *rest = it if isinstance(it, (tuple, list)) else ('', '', '', it)
        v = abs(float(v)); pt = rest[0] if rest else ''
        if v < 1000 or (src, item, per) in seen: continue
        seen.add((src, item, per)); rows.append((src, item, per, pt, v, int(str(int(round(v)))[0])))
    n = len(rows)
    if n < min_n: return None
    table = pd.DataFrame(rows, columns=['Source', 'Accounting concept / line item', 'Period', 'Period type', 'Absolute value (₹)', 'Leading digit'])
    cnt = np.array([(table['Leading digit'] == d).sum() for d in range(1, 10)]); act = cnt / n
    exp = np.log10(1 + 1/np.arange(1, 10))
    ks = float(np.max(np.abs(np.cumsum(act) - np.cumsum(exp)))); cut = 1.36/math.sqrt(n); mad = float(np.mean(np.abs(act-exp)))
    from scipy.stats import chi2 as _chi2
    chi = float(n * np.sum((act-exp)**2/exp)); pval = float(_chi2.sf(chi, 8))
    meta = dict(meta or {}); per_set = sorted({p for p in table['Period'] if p})
    meta.update(periods=len(per_set), first=per_set[0] if per_set else '', last=per_set[-1] if per_set else '', concepts=int(table['Accounting concept / line item'].nunique()))
    return dict(n=n, counts=cnt, actual=act, expected=exp, ks=ks, cutoff=cut, mad=mad, chi2=chi, pvalue=pval, fail=ks > cut, table=table, meta=meta, low_n=n < low_n,
                mad_class='Close' if mad <= .006 else 'Acceptable' if mad <= .012 else 'Marginal' if mad <= .015 else 'Non-conformity')

def benford(parsed_list):
    out, seen, excl = [], set(), dict(aggregate=0, non_currency=0)
    for pr in parsed_list:
        for tag, cid, v in pr['facts']:
            if any(s in tag for s in SKIP): excl['non_currency'] += 1; continue
            if XML_AGG.match(tag): excl['aggregate'] += 1; continue
            c = pr['ctx'].get(cid); k = (c['e'] if c else None, round(abs(v)))
            if k in seen: continue
            seen.add(k); d = (c['e'] - c['s']).days if c and c['s'] else 0
            out.append(('NSE XML', tag, str(c['e']) if c else '', v, 'Quarter' if 0 < d <= 100 else 'Annual' if d > 100 else 'Balance date'))
    return benford_values(out, dict(source='NSE integrated-filing XBRL (user upload)', excluded_aggregate=excl['aggregate'], excluded_non_currency=excl['non_currency'], excluded_alias=0,
                                    note='Includes quarterly and annual facts as filed; duplicate values removed.'))

def benford_excel(bf, label=''):
    """Excel workbook (bytes): summary, methodology, digit analysis, data used, excluded items."""
    import io
    d = pd.DataFrame({'Leading digit': range(1, 10), 'Count': bf['counts'], 'Actual %': bf['actual'], 'Benford expected %': bf['expected']})
    d['Difference'] = d['Actual %'] - d['Benford expected %']; d['Cumulative actual'] = d['Actual %'].cumsum(); d['Cumulative Benford'] = d['Benford expected %'].cumsum()
    d['|Cum. difference|'] = (d['Cumulative actual'] - d['Cumulative Benford']).abs()
    m = bf['meta']
    summ = pd.DataFrame([('Company / source', label), ('Valid observations (N)', bf['n']), ('Periods covered', f"{m.get('periods')} ({m.get('first')} to {m.get('last')})"), ('Accounting concepts included', m.get('concepts')),
                         ('Excluded – aggregates / derived', m.get('excluded_aggregate')), ('Excluded – non-currency fields', m.get('excluded_non_currency')), ('Excluded – alias duplicates', m.get('excluded_alias')),
                         ('KS statistic = max |cum. actual − cum. Benford|', bf['ks']), ('Cut-off = 1.36 / √N (5% level)', bf['cutoff']), ('Result', 'FAIL – investigate' if bf['fail'] else 'PASS'),
                         ('MAD (mean absolute deviation of digit shares)', bf['mad']), ('MAD conformity class (Nigrini)', bf['mad_class']), ('Chi-square (df = 8; 5% critical value 15.51)', bf['chi2']), ('Chi-square p-value', bf['pvalue']),
                         ('Sample adequacy', 'LOW – interpret with caution' if bf['low_n'] else 'Adequate'), ('Caution', 'Anomaly screen, not proof of manipulation.')], columns=['Item', 'Value'])
    meth = pd.DataFrame({'Methodology': [BENFORD_METHOD, m.get('note', '')]})
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as w:
        summ.to_excel(w, sheet_name='Test summary', index=False); meth.to_excel(w, sheet_name='Methodology', index=False)
        d.to_excel(w, sheet_name='Digit analysis', index=False); bf['table'].to_excel(w, sheet_name='Data used', index=False)
        if m.get('excluded_table') is not None: m['excluded_table'].to_excel(w, sheet_name='Excluded items', index=False)
        for sh, widths in {'Test summary': (52, 60), 'Methodology': (140,), 'Digit analysis': (14,) * 8, 'Data used': (14, 46, 14, 14, 22, 14), 'Excluded items': (46, 40)}.items():
            if sh in w.sheets:
                for k, wd in zip('ABCDEFGH', widths): w.sheets[sh].column_dimensions[k].width = wd
        for r in range(2, 11):
            for c in 'CDEFGH': w.sheets['Digit analysis'][f'{c}{r}'].number_format = '0.00%'
    return buf.getvalue()

# ----------------------------------------------------------------------------- Debt sizing (LP = Excel Solver)
def size_debt(cfads, r, dscr, icr=None, allow_neg_amort=True, existing_ds=None):
    """Maximise opening debt B0 s.t. B_n=0, DS_t<=CFADS_t/DSCR (− existing DS), interest_t<=CFADS_t/ICR. Same objective Excel Solver was given."""
    cf = np.array(cfads, float); n = len(cf); eds = np.zeros(n) if existing_ds is None else np.array(existing_ds, float)
    nv = 2*n  # B0..B_{n-1}, x1..xn
    Aeq, beq = [], []
    for t in range(1, n+1):
        row = np.zeros(nv)
        if t < n: row[t] = 1
        row[t-1] += -(1+r); row[n+t-1] = 1
        Aeq.append(row); beq.append(0)
    Aub, bub = [], []
    for t in range(n):
        if icr:
            row = np.zeros(nv); row[t] = r; Aub.append(row); bub.append(max(cf[t], 0)/icr)
        if not allow_neg_amort and t >= 1:
            row = np.zeros(nv); row[t] = 1; row[t-1] = -1; Aub.append(row); bub.append(0)
    bounds = [(0, None)]*n + [(0, max(cf[t]/dscr - eds[t], 0)) for t in range(n)]
    c = np.zeros(nv); c[0] = -1
    res = linprog(c, A_ub=np.array(Aub) if Aub else None, b_ub=bub or None, A_eq=np.array(Aeq), b_eq=beq, bounds=bounds, method='highs')
    if not res.success: return None
    B = list(res.x[:n]) + [0.0]; x = res.x[n:]
    rows = []
    for t in range(n):
        i = r*B[t]; rows.append(dict(Period=t+1, CFADS=cf[t], Opening=B[t], Interest=i, Principal=x[t]-i, DebtService=x[t], Closing=B[t+1],
                                     DSCR=(cf[t]/(x[t]+eds[t]) if x[t]+eds[t] > 0 else np.inf), ICR=(cf[t]/i if i > 1e-9 else np.inf)))
    df = pd.DataFrame(rows)
    return dict(debt=float(B[0]), schedule=df, pv_check=float(sum(x[t]/(1+r)**(t+1) for t in range(n))))

def loan_capacity(c, cf_path, r, dscr, icr, nde, ex_ds):
    """Maximum new loan allowed by each covenant separately; returns (dict, binding constraint, binding amount)."""
    out = {}
    d = size_debt(cf_path, r, dscr, None, False, [ex_ds]*len(cf_path)) if cf_path else None
    out['Debt-service cover (DSCR)'] = max(d['debt'], 0.0) + 0.0 if d else 0.0
    out['Interest cover (ICR)'] = max((c['ebitda']/icr - c['fin'])/r, 0.0) + 0.0 if r > 0 and c['ebitda'] else 0.0
    out['Leverage (Net debt / EBITDA)'] = max(nde*c['ebitda'] - c['net_debt'], 0.0) + 0.0
    b = min(out, key=out.get); return out, b, out[b]

def annuity(P, r, n):
    return P/n if r == 0 else P*r/(1-(1+r)**-n)

# ----------------------------------------------------------------------------- shocks (scenario / sensitivity)
def shock(c, rev_g=0, margin_pp=0, rate_bps=0, ebitda_pct=0, cfo_hit=0, tax=.2517):
    s = copy.deepcopy(c)
    rev2 = c['rev']*(1+rev_g); m0 = c['ebitda']/c['rev'] if c['rev'] else 0
    e2 = rev2*(m0 + margin_pp)*(1+ebitda_pct); dE = e2 - c['ebitda']
    dI = c['debt']*rate_bps/1e4; dPAT = (dE - dI)*(1-tax)
    s.update(rev=rev2, ebitda=e2, ebit=c['ebit']+dE, pbt=c['pbt']+dE-dI, fin=c['fin']+dI, int_paid=c['int_paid']+dI, pat=c['pat']+dPAT,
             equity=c['equity']+dPAT, re=c['re']+dPAT)
    if c['eps'] is not None and c['pat']: s['eps'] = c['eps']*s['pat']/c['pat']
    if c['cfo'] is not None: s['cfo'] = c['cfo'] + dPAT - cfo_hit*abs(c['cfo'])
    if s['expenses']: s['expenses'] = c['expenses'] + (rev2 - c['rev']) - dE
    return s
