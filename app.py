import numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go
import os, core
from core import GEN, CAP, fmt

st.set_page_config(page_title="Credit Analyst Solvency Dashboard", page_icon="🏦", layout="wide")
COL = {'Adverse': '#c0392b', 'Decent': '#d68910', 'Excellent': '#1e8449', 'N/A': '#7f8c8d'}
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family:'Inter',sans-serif !important}
.block-container{padding-top:1rem;max-width:1400px}
.hero{background:linear-gradient(120deg,#0b2545 0%,#13486b 55%,#13a89e 100%);color:#fff;border-radius:16px;padding:22px 28px;margin-bottom:14px;box-shadow:0 6px 18px rgba(11,37,69,.25)}
.hero h1{margin:0;font-size:1.75rem;font-weight:800;color:#fff;letter-spacing:-.3px}.hero p{margin:4px 0 0;opacity:.88;font-size:.95rem}
.hero .chips span{display:inline-block;background:rgba(255,255,255,.16);border-radius:20px;padding:3px 12px;margin:10px 6px 0 0;font-size:.78rem}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#eaf2fb 0%,#f6fafe 100%);border-right:1px solid #d9e4f0}
section[data-testid="stSidebar"] h1{color:#0b2545;font-weight:800;font-size:1.5rem}
.stButton>button,.stDownloadButton>button{border-radius:10px;border:1px solid #13486b;color:#0b2545;font-weight:600;background:#fff;transition:.15s}
.stButton>button:hover,.stDownloadButton>button:hover{background:#13486b;color:#fff;border-color:#13486b}
.stTabs [data-baseweb="tab-list"]{gap:6px;background:#eef3f9;padding:6px;border-radius:12px}
.stTabs [data-baseweb="tab"]{border-radius:9px;padding:8px 16px;font-weight:600;color:#33506b}
.stTabs [aria-selected="true"]{background:#fff !important;color:#0b2545 !important;box-shadow:0 1px 4px rgba(0,0,0,.12)}
.stTabs [data-baseweb="tab-highlight"]{display:none}
[data-testid="stMetric"]{background:#f6fafe;border:1px solid #dbe6f2;border-left:4px solid #13a89e;border-radius:10px;padding:10px 14px}
h4{color:#0b2545;font-weight:700;border-left:5px solid #13a89e;padding-left:10px;margin-top:1.2rem}
.val{font-size:1.15rem;font-weight:700;color:#0b2545}
.card{border:1px solid #dbe6f2;border-radius:10px;padding:10px 16px;margin-bottom:6px;background:#f6fafe}
.bar{height:7px;border-radius:4px;background:#e1e9f1;margin-top:6px}.bar>div{height:7px;border-radius:4px}
.small{color:#6b7c8f;font-size:.76rem}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:14px}
</style>""", unsafe_allow_html=True)

MANUAL = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'USER_MANUAL.md'), encoding='utf-8').read()

@st.cache_data
def companies(): return pd.read_csv('companies.csv')
@st.cache_data(ttl=3600, show_spinner=False)
def _market(sym):
    import yf_data; return yf_data.market(sym)   # raises on failure -> failures are never cached
def get_market(sym):
    try: return _market(sym)
    except Exception as e: return dict(name=sym, price=None, mcap=None, sector=None, industry=None, err=str(e))

@st.cache_data(ttl=3600, show_spinner=False)
def get_yahoo_fs(sym):
    import yf_data; return yf_data.statements(sym)

@st.cache_data(ttl=3600, show_spinner=False)
def live_search(q):
    try:
        import yf_data; return yf_data.search(q)
    except Exception: return []

def safe(v, lo, hi, d):
    """Return v if it is a usable number inside [lo, hi], else default d (keeps widget defaults valid)."""
    try: v = float(v)
    except (TypeError, ValueError): return d
    return d if (v != v or v < lo or v > hi) else v

def f2(v):
    if v is None: return 'n/a'
    if isinstance(v, str): return v
    return f"{v:,.4f}" if abs(v) < 10 else f"{v:,.1f}"

def row(m, key):
    c1, c2, c3, c4 = st.columns([3.6, 2.2, 3.4, .6])
    col = COL[m['status']]
    c1.markdown(f"**{m['name']}**")
    c2.markdown(f"<span class='val'>{fmt(m['value'], m['kind'])}</span><sub style='color:{col};font-weight:700'> {m['status']}</sub>", unsafe_allow_html=True)
    if m['score'] is not None:
        c3.markdown(f"<div class='bar'><div style='width:{m['score']:.0f}%;background:{col}'></div></div><span class='small'>{m.get('range','')}</span>", unsafe_allow_html=True)
    with c4.popover("ⓘ"):
        st.markdown(f"### {m['name']}")
        st.markdown(f"**Formula:** {m['formula']}")
        if m['calc']: st.markdown(f"**Calculation:** `{m['calc']}`")
        if m['inputs']: st.table(pd.DataFrame([(a, f2(b)) for a, b in m['inputs']], columns=['Input (₹ crore unless stated)', 'Value']))
        st.markdown(f"**Result:** {fmt(m['value'], m['kind'])} → **:{ {'Adverse':'red','Decent':'orange','Excellent':'green','N/A':'gray'}[m['status']] }[{m['status']}]**")
        if m['score'] is not None:
            a, e = m['adv'], m['exc']
            st.table(pd.DataFrame({'Band': ['Adverse', 'Decent', 'Excellent'], 'Range': [f"{'<' if m['hb'] else '>'} {fmt(a, m['kind'])}", f"between {fmt(a, m['kind'])} and {fmt(e, m['kind'])}", f"{'≥' if m['hb'] else '≤'} {fmt(e, m['kind'])}"]}))
            st.caption(f"Score {m['score']:.0f}/100 · weight in Solvency Health Index: {m['weight']}" if m['weight'] else f"Score {m['score']:.0f}/100 · display only (explains ROE)")
        if m['note']: st.info(m['note'])

def section(title, keys, M, sub=None):
    st.markdown(f"#### {title}")
    if sub: st.caption(sub)
    for k in keys: row(M[k], k)

# ------------------------------------------------------------------ sidebar
cdf = companies()
with st.sidebar:
    st.title("🏦 Credit Desk")
    st.caption("Live solvency screening for lenders")
    q = st.text_input("🔎 Find a company", placeholder="Type a company name or NSE symbol, e.g. Bharat Forge")
    sym = cname = None
    if q and len(q.strip()) >= 2:
        qq = q.strip(); loc = cdf[cdf.name.str.contains(qq, case=False, regex=False) | cdf.symbol.str.contains(qq, case=False, regex=False)]
        hits = list(zip(loc.name, loc.symbol))
        if len(qq) >= 3:
            have = {s for _, s in hits}; hits += [h for h in live_search(qq) if h[1] not in have]
        hits.append((f"Use “{qq.upper()}” as NSE symbol", qq.upper()))
        labels = [f"{n} ({s})" if not n.startswith('Use ') else n for n, s in hits]
        pick = st.selectbox("📋 Matching companies – select one", labels, index=None, placeholder="Choose from the matches…")
        if pick: sym, cname = hits[labels.index(pick)][1], hits[labels.index(pick)][0]; cname = sym if cname.startswith('Use ') else cname
    st.markdown("---")
    profile = st.radio("⚙️ Threshold profile", [GEN, CAP], help="Capital-intensive profile relaxes leverage/coverage bands (utilities, power, infra, telecom).")
    with st.expander("📂 Optional: upload NSE XML filings"):
        st.caption("Not required. The dashboard pulls live statements from Yahoo Finance. Upload two consecutive consolidated NSE integrated-filing XMLs only if you want filing-grade figures to override Yahoo.")
        files = st.file_uploader("Two consecutive years", type=['xml'], accept_multiple_files=True)
        st.markdown("NSE: nseindia.com → Companies Listing → Financial Results → Consolidated, Annual → *Integrated Filing (Financials)* XBRL link (repeat for the prior year). Prowess (CMIE) can export the same statements to Excel for cross-checking; menu names vary by version.")
    with st.expander("💹 Market cap override (optional)"):
        mcap_in = st.number_input("Market cap (₹ crore)", min_value=0.0, value=None, placeholder="Only if live fetch fails", key="mc_ov")
    st.markdown("---")
    st.download_button("📘 Download user manual", MANUAL, "Credit_Dashboard_User_Manual.md", "text/markdown", key="dl_side", use_container_width=True)
    if st.button("🔄 Refresh live data", use_container_width=True): st.cache_data.clear(); st.rerun()

st.markdown("""<div class='hero'><h1>🏦 Credit Analyst Solvency Dashboard</h1><p>Can this company service its debt? Solvency, distress, earnings quality and debt capacity in one screen.</p>
<div class='chips'><span>🛡️ Solvency Health Index</span><span>📉 Distress scores</span><span>🔍 Benford test</span><span>🧮 Debt sizing</span><span>🎭 Scenarios</span><span>🧭 Loan wizard</span></div></div>""", unsafe_allow_html=True)

if not sym:
    left, right = st.columns([1, 1.15])
    left.info("👈 Type a company name in **Find a company** (sidebar), then pick it from the matches. Statements and market data are pulled live from Yahoo Finance – no files needed.")
    left.markdown("**What you will see:** Solvency Health Index · short & long-term solvency · distress scores · Benford test · earnings quality · profitability & DuPont · debt sizing · scenarios · sensitivities · loan wizard.")
    with right:
        st.download_button("⬇️ Download user manual", MANUAL, "Credit_Dashboard_User_Manual.md", "text/markdown", key="dl_open")
        with st.container(height=620, border=True): st.markdown(MANUAL)
    st.stop()

# ------------------------------------------------------------------ data load
mk = get_market(sym); mcap = mcap_in or mk.get('mcap')
if not mcap: st.warning(f"Live market cap unavailable from Yahoo ({mk.get('err', 'no data')}). Altman Z (listed manufacturer) needs it – enter it in the sidebar under 'Market cap override' or press 🔄 Refresh.")
parsed, src = [], ''
if len(files or []) >= 2:
    try:
        parsed = sorted([core.parse_xbrl(f.getvalue()) for f in files], key=lambda p: p['fy'])[-2:]
        gap = (parsed[1]['fy'] - parsed[0]['fy']).days
        if not 350 <= gap <= 380: st.warning("The two files are not consecutive financial years – Sloan/accrual/growth metrics may be unreliable.")
        idn = [p['ident'][1] for p in parsed if p['ident'] and p['ident'][0].endswith('Symbol')]
        if idn and any(i.upper() != sym for i in idn): st.warning(f"XML symbol {set(idn)} differs from selected company {sym}.")
        cur, pri = core.extract_fin(parsed[1]['tags']), core.extract_fin(parsed[0]['tags'])
        src = f"NSE XML filings · FY{parsed[1]['fy']:%Y} vs FY{parsed[0]['fy']:%Y}"
    except Exception as e:
        st.error(f"Could not read XML: {e}"); st.stop()
else:
    try:
        with st.spinner("Fetching live data from Yahoo Finance…"):
            cur, pri, d1, d0, raw = get_yahoo_fs(sym)
        src = f"Yahoo Finance (live) · FY ending {d1} vs {d0}"
    except Exception as e:
        st.error(f"Could not fetch live data for {sym}: {e}. Try 🔄 Refresh, another company, or upload NSE XML files in the sidebar."); st.stop()
bf = core.benford(parsed) if parsed else core.benford_values(raw)
M = core.compute(cur, pri, mcap, bf, profile); S = core.shi(M)

# ------------------------------------------------------------------ header + SHI
h1, h2 = st.columns([3, 2])
h1.markdown(f"### {mk.get('name') or cname}  `{sym}`")
h1.caption(f"{mk.get('sector') or ''} {('· ₹'+format(mk['price'],',.1f')) if mk.get('price') else ''} {('· Mkt cap ₹'+format(mcap,',.0f')+' cr') if mcap else ''} · Source: {src} · amounts in ₹ crore")
sc = S['score']
with st.container(border=True):
    g1, g2, g3 = st.columns([1.3, 2.2, 2.5])
    fig = go.Figure(go.Indicator(mode='gauge+number', value=sc, number={'suffix': ' /100', 'font': {'size': 34}},
        gauge={'axis': {'range': [0, 100]}, 'bar': {'color': COL[S['status']]}, 'steps': [{'range': [0, 40], 'color': '#f5d5d1'}, {'range': [40, 75], 'color': '#fbe9c8'}, {'range': [75, 100], 'color': '#cfe8d6'}]}))
    fig.update_layout(height=190, margin=dict(l=10, r=10, t=10, b=0)); g1.plotly_chart(fig, use_container_width=True)
    t, i = g2.columns([6, 1])
    t.markdown(f"##### Solvency Health Index <span style='color:{COL[S['status']]}'>● {S['status']}</span>", unsafe_allow_html=True)
    with i.popover("ⓘ"):
        st.markdown("### Solvency Health Index (SHI)\n**SHI = Σ wᵢ·scoreᵢ ÷ Σ wᵢ** over available metrics; every metric is scored 0–100 by linear interpolation between its worst / Adverse / Excellent / best anchors (Adverse edge = 40, Excellent edge = 75).")
        wt = pd.DataFrame([(m['pillar'], m['name'], m['weight'], None if m['score'] is None else round(m['score']), None if m['score'] is None else round(m['weight']*m['score']/100, 2)) for m in M.values() if m['weight']], columns=['Pillar', 'Metric', 'Weight', 'Score', 'Contribution'])
        st.dataframe(wt, hide_index=True, use_container_width=True)
        st.markdown("**Pillar weights:** Short-term solvency 15 · Long-term solvency 25 · Distress 25 · Earnings quality 20 · Profitability 15.")
        st.markdown(f"**Bands:** Adverse < {core.BANDS[0]} · Decent {core.BANDS[0]}–{core.BANDS[1]} · Excellent ≥ {core.BANDS[1]}. Raw score {S['raw']:.1f}; metric coverage {S['coverage']:.0%} (weights re-normalised if a metric is n/a).")
        if S['cap']: st.error("Excellent band capped at 74.9 because: " + '; '.join(S['cap'][1]))
    g2.markdown(f"<div class='card'><b>Ranges:</b> Adverse &lt; 40 · Decent 40–75 · Excellent ≥ 75</div>", unsafe_allow_html=True)
    if S['cap']: g2.error("Capped: " + '; '.join(S['cap'][1]))
    pf = go.Figure(go.Bar(x=list(S['pillars'].values()), y=list(S['pillars'].keys()), orientation='h', marker_color=[COL[core.band(v)] for v in S['pillars'].values()], text=[f"{v:.0f}" for v in S['pillars'].values()]))
    pf.update_layout(height=190, margin=dict(l=0, r=10, t=10, b=0), xaxis=dict(range=[0, 100]), yaxis=dict(autorange='reversed')); g3.plotly_chart(pf, use_container_width=True)

tabs = st.tabs(["📊 Overview", "🏗️ Debt Sizing", "🎭 Scenario Analysis", "🌡️ Sensitivity Analysis", "🧭 Loan Wizard"])

# ------------------------------------------------------------------ overview
with tabs[0]:
    try:
        adv = [m for m in M.values() if m['status'] == 'Adverse' and m['weight']]; exc = [m for m in M.values() if m['status'] == 'Excellent' and m['weight']]
        a1, a2 = st.columns(2)
        a1.error("**Watch-list (Adverse):** " + (', '.join(f"{m['name']} {fmt(m['value'], m['kind'])}" for m in adv) or 'none'))
        a2.success("**Strengths (Excellent):** " + (', '.join(m['name'] for m in sorted(exc, key=lambda m: -m['weight'] * m['score'])[:5]) or 'none'))
        section("1 · Solvency", [], M)
        st.markdown("**Short-term solvency (liquidity)**")
        for k in ['cr', 'tacr', 'ocfr', 'dir', 'cce']: row(M[k], k)
        st.markdown("**Long-term solvency (repayment capacity & leverage)**")
        for k in ['dscr', 'icr', 'nde', 'de', 'ffod']: row(M[k], k)
        section("2 · Distress scores", ['zpp', 'z', 'ohl'], M, "Altman Z″ is the primary score for non-manufacturers; Ohlson converts to a default probability.")
        st.markdown("#### 3 · Benford analysis")
        if bf:
            b1, b2 = st.columns([3, 2])
            fg = go.Figure([go.Bar(x=list(range(1, 10)), y=bf['actual'], name='Actual', marker_color='#2e6da4'), go.Scatter(x=list(range(1, 10)), y=bf['expected'], name='Benford', mode='lines+markers', line=dict(color='#c0392b'))])
            fg.update_layout(height=250, margin=dict(l=0, r=0, t=10, b=0), yaxis_tickformat='.0%', xaxis=dict(dtick=1, title='Leading digit'), legend=dict(orientation='h')); b1.plotly_chart(fg, use_container_width=True)
            b2.metric("Numbers tested (N)", bf['n']); b2.caption(f"KS {bf['ks']:.4f} vs cut-off {bf['cutoff']:.4f} → **{'FAIL – investigate' if bf['fail'] else 'PASS'}** · MAD {bf['mad']:.4f} ({bf['mad_class']})")
            b2.caption("All reported statement line items across the years loaded (duplicates removed). Anomaly detector, not proof of fraud.")
            st.download_button("📥 Download Benford data (Excel)", core.benford_excel(bf, f"{sym} · {src}"), f"Benford_{sym}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_bf")
            row(M['bf'], 'bf')
        else: st.info("Too few numbers available for a reliable Benford test.")
        section("4 · Earnings quality (accruals)", ['sloan', 'bsa', 'cfa'], M, "Lecture logic: both BS and CF accruals high ⇒ serious concern; one high ⇒ investigate (Session 7-8).")
        st.markdown("#### 5 · Profitability")
        row(M['patg'], 'patg')
        cA, cB = st.columns(2); cA.metric("PAT (₹ cr)", f"{cur['pat']:,.0f}", f"{M['patg']['value']*100:+.1f}%" if M['patg']['value'] is not None else None); cB.metric("EPS (₹)", cur['eps'], f"{M['epsg']['value']*100:+.1f}%" if M['epsg']['value'] is not None else None)
        for k in ['pm', 'roce', 'epsg']: row(M[k], k)
        st.markdown("**DuPont analysis (5-step)**  ·  ROE = Tax burden × Interest burden × EBIT margin × Asset turnover × Equity multiplier")
        for k in ['roe', 'tb', 'ib', 'em_', 'ato', 'emu']: row(M[k], k)
    except Exception as _e:
        st.error(f"This tab hit an error: {type(_e).__name__}: {_e}"); st.exception(_e)
# ------------------------------------------------------------------ debt sizing
with tabs[1]:
    try:
        st.markdown("#### Debt sizing – maximum debt the cash flows can carry")
        st.caption("Same method as your Excel Solver sheet: maximise opening debt such that the loan is fully repaid by period *n*, debt service ≤ CFADS ÷ DSCR and interest ≤ CFADS ÷ ICR. Solved exactly with linear programming (HiGHS).")
        d1, d2, d3, d4 = st.columns(4)
        eff = safe(abs(cur['fin']) / ((cur['debt'] + pri['debt']) / 2) if (cur['debt'] + pri['debt']) else None, .01, .25, .08)
        rate = d1.number_input("Interest rate (% p.a.)", 0.0, 40.0, round(eff*100, 2), .25, key='ds_r') / 100
        dscr_c = d2.number_input("DSCR covenant (required)", min_value=1.0, max_value=10.0, value=None, step=.05, placeholder="e.g. 1.25", key='ds_d')
        icr_c = d3.number_input("ICR covenant (optional)", min_value=1.0, max_value=20.0, value=None, step=.1, placeholder="e.g. 2.0", key='ds_i')
        neg = d4.checkbox("Allow negative amortisation", False, help="Excel sheet allowed it (principal can be negative in a weak year). Untick for strict lender view.")
        p1, p2, p3 = st.columns([1, 1, 3])
        g_ = p1.number_input("CFADS growth % p.a.", -20.0, 50.0, 5.0, 1.0); n_ = p2.number_input("Periods", 1, 30, 5)
        st.session_state.setdefault('cfv', 0)
        if 'cf' not in st.session_state: st.session_state.cf = pd.DataFrame({'CFADS (₹ cr)': pd.Series([np.nan]*3, dtype=float)})
        if p3.button("Pre-fill from company CFO (latest year, grown at g)") and cur['cfo']:
            st.session_state.cf = pd.DataFrame({'CFADS (₹ cr)': [round(cur['cfo']*(1+g_/100)**t, 1) for t in range(1, int(n_)+1)]}); st.session_state.cfv += 1
        ed = st.data_editor(st.session_state.cf, num_rows='dynamic', use_container_width=True, key=f"cf_ed_{st.session_state.cfv}", hide_index=False)
        st.caption("Row 1 = t=1, row 2 = t=2 …  Use the ＋ row at the bottom of the table to add more periods.")
        cf = ed['CFADS (₹ cr)'].dropna().astype(float).tolist()
        if dscr_c is None: st.info("Enter the DSCR covenant (and optionally ICR) and the expected cash flows CFADS at t = 1, 2, … n to size the debt.")
        elif len(cf) >= 1:
            R = core.size_debt(cf, rate, dscr_c, icr_c or None, neg)
            if not R: st.error("No feasible debt size under these covenants (cash flows too low).")
            else:
                k1, k2, k3 = st.columns(3); k1.metric("Optimum debt size (₹ cr)", f"{R['debt']:,.2f}"); k2.metric("vs existing borrowings", f"{R['debt']/cur['debt']*100:,.1f}%" if cur['debt'] else 'n/a'); k3.metric("PV of debt service (check)", f"{R['pv_check']:,.2f}")
                sch = R['schedule']; st.dataframe(sch.rename(columns={'DebtService': 'Debt service'}).style.format("{:,.2f}", subset=sch.columns[1:]), hide_index=True, use_container_width=True)
                f3 = go.Figure([go.Bar(x=sch.Period, y=sch.CFADS, name='CFADS', marker_color='#2e6da4'), go.Bar(x=sch.Period, y=sch.DebtService, name='Debt service', marker_color='#1e8449'), go.Scatter(x=sch.Period, y=sch.Closing, name='Closing balance', mode='lines+markers', line=dict(color='#c0392b'))])
                f3.update_layout(barmode='group', height=300, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(dtick=1, title='Period t')); st.plotly_chart(f3, use_container_width=True)
    except Exception as _e:
        st.error(f"This tab hit an error: {type(_e).__name__}: {_e}"); st.exception(_e)
# ------------------------------------------------------------------ scenarios
with tabs[2]:
    try:
        st.markdown("#### Scenario analysis – re-run every metric and the SHI under stress")
        st.caption("Edit the shocks. Tax rate on incremental profit 25.17%. Benford result is unchanged (historic data).")
        if 'sc' not in st.session_state:
            st.session_state.sc = pd.DataFrame({'Scenario': ['Base', 'Mild downside', 'Severe downside', 'Upside'], 'Revenue Δ %': [0, -5, -15, 8], 'EBITDA margin Δ (pp)': [0, -1.5, -4, 1.5], 'Interest rate Δ (bps)': [0, 100, 300, -50], 'CFO working-capital hit %': [0, 10, 30, 0]})
        es = st.data_editor(st.session_state.sc, num_rows='dynamic', use_container_width=True, key='sc_ed')
        out = []
        for _, r in es.dropna(subset=['Scenario']).iterrows():
            s2 = core.shock(cur, r['Revenue Δ %']/100, r['EBITDA margin Δ (pp)']/100, r['Interest rate Δ (bps)'], 0, r['CFO working-capital hit %']/100)
            m2 = core.compute(s2, pri, mcap, bf, profile); S2 = core.shi(m2)
            out.append({'Scenario': r['Scenario'], 'SHI': S2['score'], 'Band': S2['status'], 'DSCR': m2['dscr']['value'], 'ICR': m2['icr']['value'], 'Net Debt/EBITDA': m2['nde']['value'], 'Altman Z″': m2['zpp']['value'], 'Ohlson P(distress)': m2['ohl']['value'], 'CFO (₹ cr)': s2['cfo'], 'PAT (₹ cr)': s2['pat']})
        if out:
            od = pd.DataFrame(out); st.dataframe(od.style.format({'SHI': '{:.1f}', 'DSCR': '{:.2f}', 'ICR': '{:.2f}', 'Net Debt/EBITDA': '{:.2f}', 'Altman Z″': '{:.2f}', 'Ohlson P(distress)': '{:.1%}', 'CFO (₹ cr)': '{:,.0f}', 'PAT (₹ cr)': '{:,.0f}'}), hide_index=True, use_container_width=True)
            fs = go.Figure(go.Bar(x=od.Scenario, y=od.SHI, marker_color=[COL[b] for b in od.Band], text=[f"{v:.0f}" for v in od.SHI])); fs.add_hline(y=40, line_dash='dot'); fs.add_hline(y=75, line_dash='dot')
            fs.update_layout(height=300, yaxis=dict(range=[0, 100], title='SHI'), margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(fs, use_container_width=True)
    except Exception as _e:
        st.error(f"This tab hit an error: {type(_e).__name__}: {_e}"); st.exception(_e)
# ------------------------------------------------------------------ sensitivity
with tabs[3]:
    try:
        st.markdown("#### Sensitivity analysis")
        outm = st.selectbox("Output metric", ['Solvency Health Index', 'DSCR', 'ICR', 'Net Debt/EBITDA', 'Altman Z″'])
        pick = lambda M_, S_: {'Solvency Health Index': S_['score'], 'DSCR': M_['dscr']['value'], 'ICR': M_['icr']['value'], 'Net Debt/EBITDA': M_['nde']['value'], 'Altman Z″': M_['zpp']['value']}[outm]
        ys = [-40, -30, -20, -10, 0, 10, 20]; xs = [-100, 0, 100, 200, 300, 400, 500]
        Z = [[pick(*(lambda m_: (m_, core.shi(m_)))(core.compute(core.shock(cur, rate_bps=x, ebitda_pct=y/100), pri, mcap, bf, profile))) for x in xs] for y in ys]
        hm = go.Figure(go.Heatmap(z=Z, x=[f"{x:+d}" for x in xs], y=[f"{y:+d}%" for y in ys], colorscale='RdYlGn' if outm != 'Net Debt/EBITDA' else 'RdYlGn_r', text=[[f"{v:.2f}" if v is not None else '' for v in r] for r in Z], texttemplate='%{text}'))
        hm.update_layout(height=380, xaxis_title='Interest-rate shock (bps)', yaxis_title='EBITDA change', margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(hm, use_container_width=True)
        st.markdown("**Tornado – impact on SHI of one-at-a-time shocks**")
        base = S['score']; tests = {'Revenue ±10%': (dict(rev_g=-.1), dict(rev_g=.1)), 'EBITDA margin ∓2pp': (dict(margin_pp=-.02), dict(margin_pp=.02)), 'Interest rate +200 / −100 bps': (dict(rate_bps=200), dict(rate_bps=-100)), 'CFO working-capital hit 20% / 0': (dict(cfo_hit=.2), dict(cfo_hit=0))}
        tr = []
        for k, (lo, hi) in tests.items():
            v = [core.shi(core.compute(core.shock(cur, **d), pri, mcap, bf, profile))['score'] - base for d in (lo, hi)]; tr.append((k, v[0], v[1]))
        tf = go.Figure([go.Bar(y=[t[0] for t in tr], x=[t[1] for t in tr], orientation='h', name='Downside', marker_color='#c0392b'), go.Bar(y=[t[0] for t in tr], x=[t[2] for t in tr], orientation='h', name='Upside', marker_color='#1e8449')])
        tf.update_layout(barmode='overlay', height=280, xaxis_title='Δ SHI points', margin=dict(l=0, r=0, t=10, b=0)); st.plotly_chart(tf, use_container_width=True)
    except Exception as _e:
        st.error(f"This tab hit an error: {type(_e).__name__}: {_e}"); st.exception(_e)
# ------------------------------------------------------------------ wizard
with tabs[4]:
    try:
        st.markdown("#### Loan eligibility wizard")
        w1, w2, w3, w4 = st.columns(4)
        amt = w1.number_input("Loan amount (₹ cr)", 1.0, 1e7, 1000.0, 100.0); ten = w2.number_input("Tenure (years)", 1, 30, 7); wr = w3.number_input("Interest rate %", 1.0, 30.0, round(eff*100, 2), .25, key='wr') / 100
        gw = w4.number_input("CFADS growth % p.a.", -20.0, 30.0, 3.0, 1.0, key='wg') / 100
        v1, v2, v3 = st.columns(3)
        cov_dscr = v1.number_input("Min DSCR covenant", min_value=1.0, max_value=10.0, value=None, step=.05, placeholder="e.g. 1.25", key='w_d')
        cov_icr = v2.number_input("Min ICR covenant", min_value=1.0, max_value=20.0, value=None, step=.1, placeholder="e.g. 2.0", key='w_i')
        cov_nde = v3.number_input("Max Net Debt/EBITDA", min_value=0.5, max_value=15.0, value=None, step=.25, placeholder="e.g. 4.0", key='w_n')
        ex_pr = st.number_input("Existing principal repayments due per year (₹ cr)", 0.0, 1e7, safe(round(cur['debt']/10, 0), 0.0, 1e7, 0.0), 100.0, help="Default = existing borrowings ÷ 10 (assumed average residual life). Replace with the actual maturity profile.")
        if None in (cov_dscr, cov_icr, cov_nde):
            st.info("Enter the three covenant limits above to run the eligibility checks."); st.stop()
        ex_ds = cur['int_paid'] + ex_pr; emi = core.annuity(amt, wr, int(ten)); cf_path = [cur['cfo']*(1+gw)**t for t in range(1, int(ten)+1)] if cur['cfo'] else []
        pf_dscr = cf_path[0]/(ex_ds+emi) if cf_path else None; new_int = amt*wr
        pf_icr = cur['ebitda']/(cur['fin']+new_int) if cur['fin'] else None; pf_nde = (cur['net_debt']+amt)/cur['ebitda'] if cur['ebitda'] else None
        pf_de = (cur['debt']+amt)/cur['equity'] if cur['equity'] else float('nan'); cap_ = core.size_debt(cf_path, wr, cov_dscr, None, False, [ex_ds]*len(cf_path)) if cf_path else None
        checks = [("Solvency Health Index not Adverse", S['status'] != 'Adverse', f"{S['score']:.0f} ({S['status']})"), ("Altman Z″ not in distress", M['zpp']['status'] != 'Adverse', fmt(M['zpp']['value'], 'n')),
                  (f"Pro-forma Year-1 DSCR ≥ {cov_dscr}", pf_dscr is not None and pf_dscr >= cov_dscr, fmt(pf_dscr, 'x')), (f"Pro-forma ICR (EBITDA/interest) ≥ {cov_icr}", pf_icr is not None and pf_icr >= cov_icr, fmt(pf_icr, 'x')),
                  (f"Pro-forma Net Debt/EBITDA ≤ {cov_nde}", pf_nde is not None and pf_nde <= cov_nde, fmt(pf_nde, 'x')), ("Loan within debt capacity at DSCR covenant", bool(cap_) and amt <= cap_['debt'], f"capacity ₹{(max(cap_['debt'], 0.0) + 0.0):,.0f} cr" if cap_ else 'none'),
                  ("Benford test not failed", not (bf and bf['fail']), 'n/a' if not bf else ('FAIL' if bf['fail'] else 'PASS'))]
        fails = [c for c in checks if not c[1]]
        if not fails: st.success("✅ **Recommend approval** – all credit checks passed at the proposed amount and tenure.")
        elif len(fails) == 1 and fails[0][0].startswith(('Pro-forma ICR', 'Pro-forma Net')): st.warning("🟠 **Approve with conditions** – one leverage/coverage check fails; consider a lower amount, tighter covenants or security.")
        else: st.error(f"🔴 **Do not disburse as proposed** – {len(fails)} check(s) failed." + (f" Maximum supportable amount at {cov_dscr}x DSCR over {int(ten)} years ≈ ₹{(max(cap_['debt'], 0.0) + 0.0):,.0f} cr." if cap_ else ''))
        st.dataframe(pd.DataFrame([(('✅' if ok else '❌'), n, v) for n, ok, v in checks], columns=['', 'Check', 'Value']), hide_index=True, use_container_width=True)
        st.caption(f"New-loan annual instalment (annuity) ₹{emi:,.1f} cr · existing debt service assumed ₹{ex_ds:,.0f} cr/yr (interest paid + principal above) · pro-forma D/E {pf_de:.2f}x.")
    except Exception as _e:
        st.error(f"This tab hit an error: {type(_e).__name__}: {_e}"); st.exception(_e)
