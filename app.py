import os, traceback
import numpy as np, pandas as pd, streamlit as st, plotly.graph_objects as go
import core
st.set_page_config(page_title="Credit Desk | Solvency Dashboard", layout="wide")
def _versions():
    out = {'core.py': getattr(core, 'VERSION', 1)}
    for name, fn in (('yf_data.py', 'yf_data'), ('guide.py', 'guide')):
        try: out[name] = getattr(__import__(fn), 'VERSION', 1)
        except Exception: out[name] = 0
    return out
_v = _versions(); _old = [k for k, v in _v.items() if v < 2]
if _old:
    st.error("Some project files in your repository are out of date: **" + ", ".join(_old) + "**. app.py (v2.3) needs the matching versions of ALL files. "
             "Replace every file in the repository with the contents of the latest zip (app.py, core.py, yf_data.py, guide.py, companies.csv, USER_MANUAL.md, requirements.txt, render.yaml), commit, and let the app redeploy.")
    st.stop()
from core import GEN, CAP, fmt
from guide import INFO

NAVY, TEAL, AMBER = '#0b2545', '#1b6f8a', '#b7791f'
COL = {'Excellent': '#1b7a43', 'Decent': '#d9822b', 'Adverse': '#b3392f', 'N/A': '#8a94a0'}
STC = {'Excellent': 'green', 'Decent': 'orange', 'Adverse': 'red', 'N/A': 'gray'}
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family:'Inter',sans-serif !important}
.block-container{padding-top:1rem;max-width:1450px}
.hero{background:#0b2545;color:#fff;border-radius:8px;padding:16px 24px;margin-bottom:10px}
.hero h1{margin:0;font-size:1.55rem;font-weight:700;color:#fff;letter-spacing:-.2px}.hero p{margin:3px 0 0;opacity:.85;font-size:.9rem}
section[data-testid="stSidebar"]{background:#f3f6fa;border-right:1px solid #dbe3ec}
section[data-testid="stSidebar"] h1{color:#0b2545;font-weight:700;font-size:1.35rem}
.sbh{font-size:.68rem;letter-spacing:.09em;color:#5b6b7d;font-weight:700;margin:.9rem 0 .2rem;text-transform:uppercase}
div[data-testid="stPopover"] button{padding:.25rem .5rem;white-space:nowrap}
.stButton>button,.stDownloadButton>button{border-radius:6px;border:1px solid #1b4a6b;color:#0b2545;font-weight:600;background:#fff}
.stButton>button:hover,.stDownloadButton>button:hover{background:#0b2545;color:#fff}
.stTabs [data-baseweb="tab-list"]{gap:2px;border-bottom:1px solid #d5dde6}
.stTabs [data-baseweb="tab"]{padding:9px 18px;font-weight:600;color:#4a5b6d;border-radius:6px 6px 0 0}
.stTabs [aria-selected="true"]{color:#0b2545 !important;background:#eaf0f7 !important}
h3{color:#0b2545;font-weight:700;margin-bottom:0 !important}
h4{color:#0b2545;font-weight:700;border-left:4px solid #1b6f8a;padding-left:10px;margin-top:1.1rem}
.sub{color:#5b6b7d;font-size:.85rem;margin:-2px 0 8px}
.val{font-size:1.1rem;font-weight:700;color:#0b2545}
.kpi{border:1px solid #d5dde6;border-left:5px solid #8a94a0;border-radius:6px;padding:9px 13px;background:#fff;min-height:96px;margin-bottom:8px}
.kpi .l{font-size:.74rem;color:#5b6b7d;font-weight:600;text-transform:uppercase;letter-spacing:.03em}.kpi .v{font-size:1.55rem;font-weight:700;color:#0b2545;line-height:1.25}
.kpi .s{font-size:.78rem;font-weight:700}.kpi .n{font-size:.7rem;color:#6b7c8f}
.bar{height:6px;border-radius:3px;background:#e3e9f0;margin-top:6px}.bar>div{height:6px;border-radius:3px}
.small{color:#6b7c8f;font-size:.75rem}
.pill{display:inline-block;font-size:.66rem;font-weight:700;border-radius:3px;padding:1px 6px;margin-right:6px;color:#fff;vertical-align:middle}
.p-rep{background:#4a6580}.p-calc{background:#1b6f8a}.p-asm{background:#b7791f}.p-man{background:#6b3fa0}.p-car{background:#7b8794}
.prov{font-size:.78rem;color:#4a5b6d;margin:-4px 0 8px}
.panel{border:1px solid #d5dde6;border-left:10px solid;border-radius:6px;padding:18px 22px;margin:10px 0 14px}
.panel .t{font-size:2.1rem;font-weight:800;letter-spacing:.01em;line-height:1.1}.panel .m{font-size:1.05rem;color:#14213d;margin-top:6px}
.panel .g{display:flex;gap:26px;flex-wrap:wrap;margin-top:12px}.panel .g div{min-width:120px}.panel .g b{display:block;font-size:1.25rem;color:#0b2545}.panel .g span{font-size:.72rem;color:#5b6b7d;text-transform:uppercase}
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

# ------------------------------------------------------------------ helpers
def safe(v, lo, hi, d):
    try: v = float(v)
    except (TypeError, ValueError): return d
    return d if (v != v or v < lo or v > hi) else v
def f2(v):
    if v is None: return 'n/a'
    if isinstance(v, str): return v
    return f"{v:,.4f}" if abs(v) < 10 else f"{v:,.1f}"
def prov(kind, text):
    cls = {'Reported': 'p-rep', 'Calculated': 'p-calc', 'Assumption': 'p-asm', 'Manual': 'p-man', 'Carried forward': 'p-car'}[kind]
    st.markdown(f"<div class='prov'><span class='pill {cls}'>{kind.upper()}</span>{text}</div>", unsafe_allow_html=True)
def title_row(title, sub, key, level=3):
    a, b = st.columns([7, 1.3])
    a.markdown(f"{'#' * level} {title}")
    with pop(b, "Guide", ":material/info:", "ⓘ Guide"): st.markdown(INFO[key])
    if sub: st.markdown(f"<div class='sub'>{sub}</div>", unsafe_allow_html=True)
def pop(cont, label, icon, fallback):
    try: return cont.popover(label, icon=icon, use_container_width=True)
    except TypeError: return cont.popover(fallback, use_container_width=True)
def style_fig(fig, title, xt=None, yt=None, h=330):
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=15, color=NAVY)), height=h, margin=dict(l=10, r=10, t=50, b=10), font=dict(family='Inter, sans-serif', size=12, color='#14213d'),
                      plot_bgcolor='#ffffff', paper_bgcolor='#ffffff', legend=dict(orientation='h', y=-0.22))
    if xt: fig.update_xaxes(title_text=xt, automargin=True)
    if yt: fig.update_yaxes(title_text=yt, automargin=True)
    return fig
def kpi(label, value, status='N/A', sub='', note=''):
    c = COL.get(status, '#1b6f8a') if status in COL else status
    st.markdown(f"<div class='kpi' style='border-left-color:{c}'><div class='l'>{label}</div><div class='v'>{value}</div>"
                f"<div class='s' style='color:{c}'>{status if status in COL else ''}</div><div class='n'>{sub}{(' · ' + note) if note else ''}</div></div>", unsafe_allow_html=True)
def mkpi(m, label=None, note=''):
    kpi(label or m['name'], fmt(m['value'], m['kind']), m['status'], note=note)

# ------------------------------------------------------------------ sidebar
cdf = companies()
with st.sidebar:
    st.title("Credit Desk")
    st.caption("Solvency screening for lenders")
    st.markdown("<div class='sbh'>Company</div>", unsafe_allow_html=True)
    q = st.text_input("Find a company", placeholder="Name or NSE symbol, e.g. Bharat Forge", label_visibility="collapsed")
    sym = cname = None
    if q and len(q.strip()) >= 2:
        qq = q.strip(); loc = cdf[cdf.name.str.contains(qq, case=False, regex=False) | cdf.symbol.str.contains(qq, case=False, regex=False)]
        hits = list(zip(loc.name, loc.symbol))
        if len(qq) >= 3:
            have = {s for _, s in hits}; hits += [h for h in live_search(qq) if h[1] not in have]
        hits.append((f"Use “{qq.upper()}” as NSE symbol", qq.upper()))
        labels = [f"{n} ({s})" if not n.startswith('Use ') else n for n, s in hits]
        pick = st.selectbox("Matching companies", labels, index=None, placeholder="Select from the matches")
        if pick: sym, cname = hits[labels.index(pick)][1], hits[labels.index(pick)][0]; cname = sym if cname.startswith('Use ') else cname
    st.markdown("<div class='sbh'>Analysis settings</div>", unsafe_allow_html=True)
    profile = st.radio("Threshold profile", [GEN, CAP], help="The capital-intensive profile relaxes leverage and coverage limits (utilities, power, infrastructure, telecom).")
    st.markdown("<div class='sbh'>Data</div>", unsafe_allow_html=True)
    with st.expander("Upload NSE XML filings (optional)"):
        st.caption("Statements are pulled live from Yahoo Finance. Upload two consecutive consolidated NSE integrated-filing XML files to override them with filing-grade figures.")
        files = st.file_uploader("Two consecutive years", type=['xml'], accept_multiple_files=True)
        st.caption("NSE: nseindia.com → Companies Listing → Financial Results → Consolidated, Annual → Integrated Filing (Financials) XBRL link; repeat for the prior year. Prowess (CMIE) can export the same statements to Excel for cross-checking.")
    with st.expander("Market capitalisation override"):
        mcap_in = st.number_input("Market cap (₹ crore)", min_value=0.0, value=None, placeholder="Only if the live fetch fails", key="mc_ov")
    if st.button("Refresh live data", use_container_width=True): st.cache_data.clear(); st.rerun()
    st.markdown("<div class='sbh'>Resources</div>", unsafe_allow_html=True)
    st.download_button("Download user manual", MANUAL, "Credit_Dashboard_User_Manual.md", "text/markdown", key="dl_side", use_container_width=True)
    st.caption("Build 2026-12-05 · v2.3")

st.markdown("<div class='hero'><h1>Credit Analyst Solvency Dashboard</h1><p>Can this company service its debt? Solvency, distress, earnings quality and debt capacity in one view.</p></div>", unsafe_allow_html=True)

if not sym:
    left, right = st.columns([1, 1.15])
    left.info("Type a company name under **Company** in the sidebar and select it from the matches. Statements and market data are pulled live from Yahoo Finance; no files are needed.")
    left.markdown("**What you will see:** Solvency Health Index · short- and long-term solvency · distress scores · Benford screen · earnings quality · profitability and DuPont · debt sizing · scenarios · sensitivities · loan wizard.")
    with right:
        st.download_button("Download user manual", MANUAL, "Credit_Dashboard_User_Manual.md", "text/markdown", key="dl_open")
        with st.container(height=620, border=True): st.markdown(MANUAL)
    st.stop()

# ------------------------------------------------------------------ data load
mk = get_market(sym); mcap = mcap_in or mk.get('mcap')
if not mcap: st.warning(f"Live market capitalisation is unavailable ({mk.get('err', 'no data')}). Altman Z (listed manufacturers) needs it: enter it in the sidebar under *Market capitalisation override* or press Refresh.")
parsed, extras, src, fy_cur, fy_pri, basis, fetched = [], {}, '', '', '', '', ''
if len(files or []) >= 2:
    try:
        parsed = sorted([core.parse_xbrl(f.getvalue()) for f in files], key=lambda p: p['fy'])[-2:]
        gap = (parsed[1]['fy'] - parsed[0]['fy']).days
        if not 350 <= gap <= 380: st.warning("The two files are not consecutive financial years; growth and accrual metrics may be unreliable.")
        idn = [p['ident'][1] for p in parsed if p['ident'] and p['ident'][0].endswith('Symbol')]
        if idn and any(i.upper() != sym for i in idn): st.warning(f"The XML symbol {set(idn)} differs from the selected company {sym}.")
        cur, pri = core.extract_fin(parsed[1]['tags']), core.extract_fin(parsed[0]['tags'])
        fy_cur, fy_pri = f"FY{parsed[1]['fy']:%Y}", f"FY{parsed[0]['fy']:%Y}"; src = "NSE integrated-filing XML (user upload)"; basis = "Consolidated (as uploaded)"; fetched = 'user upload'
        eps = dict(basic=cur['eps_basic'], diluted=cur['eps_diluted'], basic_prior=pri['eps_basic'], period=fy_cur, calc=False, source='Reported – NSE filing',
                   reason=None if (cur['eps_basic'] or cur['eps_diluted']) else 'The uploaded filing does not contain EPS tags.')
        invest_lines = {}
    except Exception as e:
        st.error(f"The XML files could not be read ({e}). Check that they are the annual consolidated integrated-filing XML files."); st.stop()
else:
    try:
        with st.spinner("Fetching live data from Yahoo Finance…"):
            cur, pri, d1, d0, extras = get_yahoo_fs(sym)
        fy_cur, fy_pri = f"FY ending {d1}", f"FY ending {d0}"; src = "Yahoo Finance (live)"; basis = "Yahoo standardised statements (consolidated / standalone basis not specified by the provider)"; fetched = extras.get('fetched', '')
        eps = extras['eps']; invest_lines = extras.get('invest_lines', {})
        if eps.get('calc') and eps['basic'] is not None: cur['eps'], pri['eps'] = eps['basic'], eps.get('basic_prior')
    except Exception as e:
        st.error(f"Live data could not be fetched for {sym} ({e}). Press Refresh, try another company, or upload two NSE XML filings in the sidebar."); st.stop()
if parsed: bf = core.benford(parsed)
else: bf = core.benford_values(extras.get('bf_items', []), extras.get('bf_meta'))

# ---- analyst overrides (widgets live in the tabs; their values are read here so every metric recalculates)
cfo_rep = cur['cfo_rep']; cfo_src = 'reported'
if st.session_state.get(f'cfo_mode_{sym}') == 'Enter manually':
    mv = st.session_state.get(f'cfo_manual_{sym}')
    if mv is not None and np.isfinite(mv) and abs(mv) <= 1e7: cur['cfo'] = float(mv); cfo_src = 'manual'
adj_v = st.session_state.get(f'cfi_adj_{sym}')
if adj_v is not None and np.isfinite(adj_v) and cur['cfi_rep'] is not None: cur['cfi_adj'] = float(adj_v); cur['cfi'] = cur['cfi_rep'] - float(adj_v)
cfo_used = cur['cfo']

PC = 'G' if profile == GEN else 'C'
tk = lambda k, w: f"thr_{sym}_{PC}_{k}_{w}"
def _scale(k): return 100.0 if core.D[k][7] == '%' else 1.0
ovr = {}
for k, d in core.D.items():
    ka, ke = tk(k, 'a'), tk(k, 'e')
    if ka in st.session_state and ke in st.session_state:
        try: a, e = st.session_state[ka] / _scale(k), st.session_state[ke] / _scale(k)
        except Exception: continue
        da, de = core.thr(k, profile)
        valid = (a < e) if d[2] else (a > e)
        if valid and (abs(a - da) > 1e-9 or abs(e - de) > 1e-9): ovr[k] = (a, e)
M = core.compute(cur, pri, mcap, bf, profile, ovr); S = core.shi(M)

# ------------------------------------------------------------------ metric rows
def _reset(ka, ke, da, de): st.session_state[ka] = da; st.session_state[ke] = de
def thr_editor(m):
    k, kind, hb = m['key'], m['kind'], m['hb']; sc = _scale(k); unit = {'%': '%', 'x': 'x', 'd': ' days', 'n': ''}[kind]
    da, de = m['def_adv'] * sc, m['def_exc'] * sc; step = {'%': 0.5, 'x': 0.05, 'd': 5.0, 'n': 0.05}[kind]
    st.markdown(f"**{m['name']}**")
    st.caption(("Higher is better. Adverse if below the Adverse limit; Excellent if at or above the Excellent limit." if hb else "Lower is better. Adverse if above the Adverse limit; Excellent if at or below the Excellent limit.") + " Decent lies between.")
    a = st.number_input(f"Adverse limit ({'below' if hb else 'above'}) {unit}", value=float(round(da, 4)), step=step, key=tk(k, 'a'), format="%.2f")
    e = st.number_input(f"Excellent limit ({'at or above' if hb else 'at or below'}) {unit}", value=float(round(de, 4)), step=step, key=tk(k, 'e'), format="%.2f")
    if (hb and not a < e) or (not hb and not a > e): st.error("Invalid limits: " + ("Adverse must be lower than Excellent." if hb else "Adverse must be higher than Excellent.") + " The default limits are used until corrected.")
    elif m.get('custom'): st.success("Custom limits active for this company and profile.")
    st.caption(f"Default: Adverse {da:g}{unit} · Excellent {de:g}{unit}")
    st.button("Restore defaults", key=f"rs_{tk(k, 'a')}", on_click=_reset, args=(tk(k, 'a'), tk(k, 'e'), float(round(da, 4)), float(round(de, 4))))
def detail(m):
    st.markdown(f"### {m['name']}"); st.markdown(f"**Formula:** {m['formula']}")
    if m['calc']: st.markdown(f"**Calculation:** `{m['calc']}`")
    if m['inputs']: st.table(pd.DataFrame([(a, f2(b)) for a, b in m['inputs']], columns=['Input (₹ crore unless stated)', 'Value']))
    st.markdown(f"**Result:** {fmt(m['value'], m['kind'])} → **:{STC[m['status']]}[{m['status']}]**")
    if m['score'] is not None:
        a, e = m['adv'], m['exc']
        st.table(pd.DataFrame({'Band': ['Adverse', 'Decent', 'Excellent'], 'Range': [f"{'<' if m['hb'] else '>'} {fmt(a, m['kind'])}", f"between {fmt(a, m['kind'])} and {fmt(e, m['kind'])}", f"{'≥' if m['hb'] else '≤'} {fmt(e, m['kind'])}"]}))
        st.caption(f"Score {m['score']:.0f}/100 · weight in SHI: {m['weight']}" if m['weight'] else f"Score {m['score']:.0f}/100 · display only (explains ROE)")
        if m.get('custom'): st.warning(f"Custom limits in use. Defaults: Adverse {fmt(m['def_adv'], m['kind'])}, Excellent {fmt(m['def_exc'], m['kind'])}.")
    if m['note']: st.info(m['note'])
def row(m):
    col = COL[m['status']]; c1, c2, c3, c4, c5 = st.columns([2.7, 1.8, 2.7, 1.15, 1.15])
    c1.markdown(f"<b>{m['name']}</b>{' <span class=pill style=background:#6b3fa0>CUSTOM</span>' if m.get('custom') else ''}", unsafe_allow_html=True)
    c2.markdown(f"<span class='val'>{fmt(m['value'], m['kind'])}</span><sub style='color:{col};font-weight:700'> {m['status']}</sub>", unsafe_allow_html=True)
    if m['score'] is not None: c3.markdown(f"<div class='bar'><div style='width:{m['score']:.0f}%;background:{col}'></div></div><span class='small'>{m.get('range', '')}</span>", unsafe_allow_html=True)
    with pop(c4, "Limits", ":material/settings:", "⚙ Limits"): thr_editor(m)
    with pop(c5, "Info", ":material/info:", "ⓘ Info"): detail(m)
def block(title, keys, sub=None, info=None):
    if info: title_row(title, sub, info, 4)
    else:
        st.markdown(f"#### {title}")
        if sub: st.markdown(f"<div class='sub'>{sub}</div>", unsafe_allow_html=True)
    for k in keys: row(M[k])

# ------------------------------------------------------------------ header + SHI
n_custom = len(ovr)
st.markdown(f"### {mk.get('name') or cname}  <span style='color:#5b6b7d;font-size:1rem'>NSE: {sym}</span>", unsafe_allow_html=True)
st.caption(f"Latest data: {fy_cur} (prior: {fy_pri}) · Source: {src} · Basis: {basis} · Refreshed: {fetched} · Amounts in ₹ crore"
           + (f" · Price ₹{mk['price']:,.1f}" if mk.get('price') else '') + (f" · Market cap ₹{mcap:,.0f} cr" if mcap else ''))
flags = []
if cfo_src == 'manual': flags.append(f"CFO override active: ₹{cfo_used:,.0f} cr used (reported ₹{cfo_rep:,.0f} cr)")
if cur.get('cfi_adj') is not None: flags.append(f"Cash-flow accrual uses adjusted CFI (treasury flows of ₹{cur['cfi_adj']:,.0f} cr removed)")
if n_custom: flags.append(f"Custom thresholds active for {n_custom} metric(s)")
if flags: st.info(" · ".join(flags))
sc = S['score']
with st.container(border=True):
    g1, g2, g3 = st.columns([1.2, 2.2, 2.6])
    fig = go.Figure(go.Indicator(mode='gauge+number', value=sc, number={'suffix': ' / 100', 'font': {'size': 30}},
        gauge={'axis': {'range': [0, 100]}, 'bar': {'color': COL[S['status']]}, 'steps': [{'range': [0, 40], 'color': '#f2d9d6'}, {'range': [40, 75], 'color': '#fbe6cc'}, {'range': [75, 100], 'color': '#d3e8da'}]}))
    fig.update_layout(height=190, margin=dict(l=10, r=10, t=10, b=0)); g1.plotly_chart(fig, use_container_width=True)
    t, i = g2.columns([5, 1.6])
    t.markdown(f"##### Solvency Health Index &nbsp;<span style='color:{COL[S['status']]}'>● {S['status']}</span>", unsafe_allow_html=True)
    with pop(i, "Details", ":material/info:", "ⓘ Details"):
        st.markdown("### Solvency Health Index (SHI)\n**SHI = Σ wᵢ·scoreᵢ ÷ Σ wᵢ** over available metrics. Each metric is scored 0–100 by linear interpolation between its worst, Adverse, Excellent and best anchors (Adverse edge = 40, Excellent edge = 75).")
        wt = pd.DataFrame([(m['pillar'], m['name'], m['weight'], None if m['score'] is None else round(m['score']), None if m['score'] is None else round(m['weight']*m['score']/100, 2)) for m in M.values() if m['weight']], columns=['Pillar', 'Metric', 'Weight', 'Score', 'Contribution'])
        st.dataframe(wt, hide_index=True, use_container_width=True)
        st.markdown("**Pillar weights:** short-term solvency 15 · long-term solvency 25 · distress 25 · earnings quality 20 · profitability 15.")
        st.markdown(f"**Bands:** Adverse < {core.BANDS[0]} · Decent {core.BANDS[0]}–{core.BANDS[1]} · Excellent ≥ {core.BANDS[1]}. Raw score {S['raw']:.1f}; metric coverage {S['coverage']:.0%} (weights are re-normalised when a metric is unavailable).")
        if S['cap']: st.error("The Excellent band was withheld because: " + '; '.join(S['cap'][1]))
    g2.markdown("<div class='kpi' style='border-left-color:#1b6f8a;min-height:0'><div class='n'>Bands: Adverse &lt; 40 · Decent 40–75 · Excellent ≥ 75</div></div>", unsafe_allow_html=True)
    if S['cap']: g2.error("Capped: " + '; '.join(S['cap'][1]))
    pf = go.Figure(go.Bar(x=list(S['pillars'].values()), y=list(S['pillars'].keys()), orientation='h', marker_color=[COL[core.band(v)] for v in S['pillars'].values()], text=[f"{v:.0f}" for v in S['pillars'].values()], textposition='inside'))
    style_fig(pf, 'Pillar scores (0–100)', 'Score (0 = worst, 100 = best)', None, 190); pf.update_layout(margin=dict(l=0, r=10, t=36, b=0), xaxis=dict(range=[0, 100]), yaxis=dict(autorange='reversed'), showlegend=False); g3.plotly_chart(pf, use_container_width=True)

# ------------------------------------------------------------------ tabs
def tab_overview():
    title_row("Overview", f"Executive snapshot · {fy_cur} · ₹ crore", 'overview')
    adv = [m for m in M.values() if m['status'] == 'Adverse' and m['weight']]; exc = [m for m in M.values() if m['status'] == 'Excellent' and m['weight']]
    a1, a2 = st.columns(2)
    a1.error("**Watch-list (Adverse):** " + (', '.join(f"{m['name']} {fmt(m['value'], m['kind'])}" for m in adv) or 'none'))
    a2.success("**Strengths (Excellent):** " + (', '.join(m['name'] for m in sorted(exc, key=lambda m: -m['weight'] * m['score'])[:5]) or 'none'))
    k = st.columns(4)
    with k[0]: mkpi(M['zpp'], 'Altman Z″ score')
    with k[1]: mkpi(M['ohl'], 'Ohlson probability of distress')
    with k[2]: mkpi(M['cfa'], 'Cash-flow accrual ratio', 'adjusted' if cur.get('cfi_adj') is not None else 'as reported CFI')
    with k[3]: mkpi(M['de'], 'Debt / equity')
    k = st.columns(4)
    with k[0]: mkpi(M['icr'], 'Interest coverage')
    with k[1]: mkpi(M['roce'], 'Return on capital employed')
    with k[2]: kpi('EPS – basic (₹ per share)', 'N/A' if eps['basic'] is None else f"₹{eps['basic']:,.2f}", '#4a6580', eps.get('period', ''), 'calculated' if eps.get('calc') else 'reported' if eps['basic'] is not None else '')
    with k[3]: kpi('EPS – diluted (₹ per share)', 'N/A' if eps['diluted'] is None else f"₹{eps['diluted']:,.2f}", '#4a6580', eps.get('period', ''), 'calculated' if eps.get('calc') and eps['diluted'] is not None else 'reported' if eps['diluted'] is not None else '')
    if eps.get('reason'): st.caption("EPS: " + eps['reason'])
    title_row("1 · Solvency", "Can the company meet obligations now and over the loan life?", 'solvency', 4)
    st.markdown("**Short-term solvency (liquidity)**")
    for key in ['cr', 'tacr', 'ocfr', 'dir', 'cce']: row(M[key])
    st.markdown("**Long-term solvency (repayment capacity and leverage)**")
    for key in ['dscr', 'icr', 'nde', 'de', 'ffod']: row(M[key])
    block("2 · Distress scores", ['zpp', 'z', 'ohl'], "Altman Z″ is the primary score for non-manufacturers; Ohlson converts to a probability of distress.", 'distress')
    title_row("3 · Benford first-digit screen", "Forensic anomaly screen on leaf-level reported amounts", 'benford', 4)
    if bf:
        m_ = bf['meta']
        if bf['low_n']: st.warning(f"Only {bf['n']} valid observations are available. The test has low statistical power, so it is shown for information and excluded from the Solvency Health Index. Treat it with caution.")
        elif m_.get('quarters', 1) == 0 and not parsed: st.info("No quarterly statements were available; the sample uses annual data only.")
        b1, b2 = st.columns([3, 2])
        fg = go.Figure([go.Bar(x=list(range(1, 10)), y=bf['actual']*100, name='Observed frequency', marker_color='#1f4e79', text=[f"{v*100:.1f}%" for v in bf['actual']], textposition='inside', insidetextanchor='end', textfont=dict(color='#ffffff', size=11)),
                        go.Scatter(x=list(range(1, 10)), y=bf['expected']*100, name='Expected (Benford)', mode='lines+markers', line=dict(color='#b3392f', width=2))])
        style_fig(fg, 'First-digit distribution: observed vs Benford expectation', 'First significant digit', 'Frequency (%)', 330); fg.update_xaxes(dtick=1); b1.plotly_chart(fg, use_container_width=True)
        s1, s2 = b2.columns(2)
        s1.metric("Valid observations (N)", bf['n']); s2.metric("Periods covered", m_.get('periods', '–')); s1.metric("Accounting concepts", m_.get('concepts', '–')); s2.metric("Items excluded", int((m_.get('excluded_aggregate') or 0) + (m_.get('excluded_non_currency') or 0) + (m_.get('excluded_alias') or 0)))
        b2.caption(f"Coverage: {m_.get('first', '')} to {m_.get('last', '')} · Source: {m_.get('source', '')}")
        b2.caption(f"KS {bf['ks']:.4f} vs cut-off {bf['cutoff']:.4f} → **{'deviation – investigate' if bf['fail'] else 'within tolerance'}** · MAD {bf['mad']:.4f} ({bf['mad_class']}) · Chi-square {bf['chi2']:.1f} (critical 15.51; p = {bf['pvalue']:.3f})")
        b2.caption("This is an anomaly screen, not proof of fraud or accounting manipulation.")
        st.download_button("Download Benford data (Excel)", core.benford_excel(bf, f"{sym} · {src}"), f"Benford_{sym}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key="dl_bf")
        row(M['bf'])
    else: st.info("Too few eligible observations are available for a reliable Benford test.")
    title_row("4 · Earnings quality (accruals)", "Is profit backed by cash? Both accrual ratios high = serious concern; one high = investigate.", 'earnings', 4)
    for key in ['sloan', 'bsa', 'cfa']: row(M[key])
    with st.expander("Cash-flow accrual: adjusted CFI (operating capex & M&A) and reconciliation"):
        st.markdown("Reported CFI can include net purchases or redemptions of liquid funds, fixed deposits and marketable securities. The data sources do **not** separate these reliably, so no adjustment is made unless you enter one.")
        if invest_lines: st.caption("Investing lines exposed by the data source (₹ crore, latest year, reference only – they may mix treasury and strategic investments): " + '; '.join(f"{k_}: {v_:,.0f}" for k_, v_ in invest_lines.items()))
        else: st.caption("The data source exposes no separate investing line items for this company.")
        st.number_input("Net treasury-investment cash flow included in CFI (₹ crore; outflow = negative, redemption = positive)", value=None, placeholder="Leave blank to use reported CFI", key=f'cfi_adj_{sym}', step=100.0, min_value=-1e7, max_value=1e7)
        prov('Manual', 'Analyst entry; blank means no adjustment. Reported CFI is shown below for comparison.')
        adj = cur.get('cfi_adj'); rep = cur['cfi_rep']
        rec = pd.DataFrame({'Item': ['CFI as reported', 'Less: net treasury-investment flows (entered)', 'Operating capex & M&A CFI (adjusted)', 'CFO (used)', 'CFO + CFI (free-cash-flow proxy)'],
                            '₹ crore': [rep, adj if adj is not None else 0.0, cur['cfi'], cfo_used, None if cfo_used is None or cur['cfi'] is None else cfo_used + cur['cfi']]})
        st.dataframe(rec.style.format({'₹ crore': '{:,.1f}'}, na_rep='n/a'), hide_index=True, use_container_width=True)
        st.caption("Ratio = [net income − (CFO + CFI)] ÷ average net operating assets. CFI keeps its sign (outflows negative). " + ("Adjusted measure in use." if adj is not None else "Reported CFI in use (adjustment not applied)."))
    cats = ['CFO', 'CFI (reported)', 'CFF'] + (['CFI (adjusted)'] if cur.get('cfi_adj') is not None else [])
    vals = lambda f, adj_: [f.get('cfo') or 0, f.get('cfi_rep') or 0, f.get('cff') or 0] + ([f['cfi'] or 0] if adj_ else [])
    cf_fig = go.Figure([go.Bar(x=cats, y=vals(pri, False) + ([0] if len(cats) > 3 else []), name=fy_pri, marker_color='#9db4c9'), go.Bar(x=cats, y=vals(cur, True) if len(cats) > 3 else vals(cur, False), name=fy_cur, marker_color='#0b2545')])
    style_fig(cf_fig, 'Cash-flow composition (₹ crore)', 'Cash-flow category', '₹ crore', 300); cf_fig.update_layout(barmode='group'); st.plotly_chart(cf_fig, use_container_width=True)
    title_row("5 · Profitability", "The earnings engine behind repayment capacity", 'profitability', 4)
    p1, p2, p3, p4 = st.columns(4)
    with p1: kpi('PAT (₹ crore)', f"{cur['pat']:,.0f}", '#4a6580', fy_cur, f"prior {pri['pat']:,.0f}")
    with p2: mkpi(M['pm'], 'PAT margin')
    with p3: kpi('EPS – basic (₹)', 'N/A' if eps['basic'] is None else f"{eps['basic']:,.2f}", '#4a6580', eps.get('period', ''), 'calculated' if eps.get('calc') else 'reported')
    with p4: kpi('EPS – diluted (₹)', 'N/A' if eps['diluted'] is None else f"{eps['diluted']:,.2f}", '#4a6580', eps.get('period', ''), 'calculated' if eps.get('calc') and eps['diluted'] is not None else 'reported')
    for key in ['patg', 'pm', 'roce', 'epsg']: row(M[key])
    st.markdown("**DuPont analysis (5-step):** ROE = tax burden × interest burden × EBIT margin × asset turnover × equity multiplier")
    for key in ['roe', 'tb', 'ib', 'em_', 'ato', 'emu']: row(M[key])
    st.caption("Use Limits beside any metric to adjust its Adverse and Excellent limits; Info shows its calculation.")

eff_raw = abs(cur['fin']) / ((cur['debt'] + pri['debt']) / 2) if (cur['debt'] + pri['debt']) else None
eff = safe(eff_raw, .01, .25, .08); eff_ok = eff_raw is not None and abs(eff - eff_raw) < 1e-12
def schedule_view(sch):
    if sch is None or sch.empty: st.caption("No schedule to display."); return
    d = sch.replace([np.inf, -np.inf], np.nan)
    ren = {'Period': 'Period (t)', 'CFADS': 'CFADS', 'Opening': 'Opening debt', 'Interest': 'Interest', 'Principal': 'Principal repaid', 'DebtService': 'Debt service', 'Closing': 'Closing debt', 'DSCR': 'DSCR (x)', 'ICR': 'ICR (x)'}
    d = d.rename(columns={k: v for k, v in ren.items() if k in d.columns})
    fm = {c: ('{:,.2f}' if c in ('DSCR (x)', 'ICR (x)') else '{:,.1f}') for c in d.columns if c != 'Period (t)'}
    st.dataframe(d.style.format(fm, na_rep='–'), hide_index=True, use_container_width=True)
def tab_debt():
    title_row("Debt Sizing", "Maximum debt the projected cash flows can carry at your covenants · ₹ crore", 'debt')
    with st.container(border=True):
        st.markdown("**Cash flow from operations (CFO) used in this analysis**")
        r1, r2 = st.columns([1.2, 1])
        mode = r1.radio("CFO source", ["Company-reported", "Enter manually"], key=f'cfo_mode_{sym}', horizontal=True)
        man = r2.number_input("Manual CFO (₹ crore, annual)", min_value=-1e7, max_value=1e7, value=None, step=100.0, placeholder="e.g. 5,000", key=f'cfo_manual_{sym}', disabled=(mode != 'Enter manually'))
        if mode == 'Enter manually' and man is None: st.warning("Enter a CFO value to use the manual override; the reported CFO is used until then.")
        if cfo_src == 'manual': prov('Manual', f"CFO in use = ₹{cfo_used:,.1f} cr, entered by you. It overrides the reported value for this session and recalculates every dependent metric, schedule and the SHI. Company-reported CFO ({fy_cur}): ₹{cfo_rep:,.1f} cr.")
        else: prov('Reported', f"CFO in use = ₹{cfo_used:,.1f} cr, company-reported for {fy_cur} ({src}). Choose *Enter manually* to apply your own estimate.")
    d1, d2, d3, d4 = st.columns(4)
    rate = d1.number_input("Interest rate (% p.a.)", 0.0, 40.0, round(eff * 100, 2), .25, key=f'ds_r_{sym}') / 100
    dscr_c = d2.number_input("DSCR covenant (x, required)", min_value=1.0, max_value=10.0, value=None, step=.05, placeholder="e.g. 1.25", key=f'ds_d_{sym}')
    icr_c = d3.number_input("ICR covenant (x, optional)", min_value=1.0, max_value=20.0, value=None, step=.1, placeholder="e.g. 2.0", key=f'ds_i_{sym}')
    neg = d4.checkbox("Allow negative amortisation", False, help="Allows principal to be negative in a weak year (as in a Solver-based schedule). Untick for a strict lender view.", key=f'ds_n_{sym}')
    if eff_ok: prov('Calculated', f"Interest rate prefilled = {fy_cur} finance costs ÷ average borrowings ({fy_cur} and {fy_pri}) = {eff*100:.2f}%. Override with the proposed rate.")
    else: prov('Assumption', "Finance cost or borrowings were unavailable or implausible, so the interest rate is prefilled with a default assumption of 8%. Override it with the proposed rate.")
    prov('Manual', "Covenants are left blank on purpose: enter the limits your credit policy requires.")
    p1, p2, p3 = st.columns([1, 1, 3])
    g_ = p1.number_input("CFADS growth (% p.a.)", -20.0, 50.0, 5.0, 1.0, key=f'ds_g_{sym}'); n_ = p2.number_input("Periods (years)", 1, 30, 5, key=f'ds_p_{sym}')
    ckey, vkey = f'cf_{sym}', f'cfv_{sym}'; st.session_state.setdefault(vkey, 0)
    if ckey not in st.session_state: st.session_state[ckey] = pd.DataFrame({'CFADS (₹ crore)': pd.Series([np.nan] * 3, dtype=float)})
    if p3.button("Prefill CFADS from CFO used (grown at the growth rate)", key=f'pf_{sym}') and cfo_used:
        st.session_state[ckey] = pd.DataFrame({'CFADS (₹ crore)': [round(cfo_used * (1 + g_ / 100) ** t, 1) for t in range(1, int(n_) + 1)]}); st.session_state[vkey] += 1; st.rerun()
    prov('Calculated', f"Prefill = CFO used (₹{cfo_used:,.0f} cr, {'manual' if cfo_src == 'manual' else 'reported ' + fy_cur}) × (1 + growth)^t. The growth rate is a default assumption (5%). Every value in the table can be edited.")
    ed = st.data_editor(st.session_state[ckey], num_rows='dynamic', use_container_width=True, key=f"cf_ed_{sym}_{st.session_state[vkey]}", hide_index=False)
    st.caption("Row 1 = t = 1, row 2 = t = 2 … Use the ＋ row at the bottom to add periods.")
    cf = ed['CFADS (₹ crore)'].dropna().astype(float).tolist()
    if dscr_c is None: st.info("Enter the DSCR covenant (and optionally the ICR covenant) and the cash flows for t = 1 … n to size the debt."); return
    if not cf: st.info("Enter CFADS for at least one period, or use the prefill button."); return
    R = core.size_debt(cf, rate, dscr_c, icr_c or None, neg)
    if not R: st.error("No feasible debt size exists under these covenants: the cash flows are too low. Lower the covenants or revise the cash flows."); return
    sch = R['schedule']
    dsb = [int(p) for p, v in zip(sch['Period'], sch['DSCR']) if np.isfinite(v) and v <= dscr_c * 1.0005]; icb = [int(p) for p, v in zip(sch['Period'], sch['ICR']) if icr_c and np.isfinite(v) and v <= icr_c * 1.0005]
    bind = ("DSCR covenant" + (f" (periods {', '.join(map(str, dsb))})" if dsb else '')) if dsb else ''
    if icb: bind += (' and ' if bind else '') + f"ICR covenant (periods {', '.join(map(str, icb))})"
    bind = bind or "Full repayment by the final period (cash flows exceed covenant requirements)"
    k1, k2, k3, k4 = st.columns(4)
    with k1: kpi("Optimum debt size (₹ crore)", f"{R['debt']:,.1f}", NAVY, f"Rate {rate*100:.2f}% · {len(cf)} periods")
    with k2: kpi("Versus existing borrowings", f"{R['debt']/cur['debt']*100:,.0f}%" if cur['debt'] else 'n/a', TEAL, f"Reported borrowings ₹{cur['debt']:,.0f} cr")
    with k3: kpi("Binding constraint", ('DSCR' if dsb else '') + (' + ' if dsb and icb else '') + ('ICR' if icb else '') or 'Full repayment', '#4a6580', bind)
    with k4: kpi("PV of debt service (check)", f"{R['pv_check']:,.1f}", '#4a6580', "equals optimum debt when no ICR/amortisation limit binds")
    schedule_view(sch)
    f3 = go.Figure([go.Bar(x=sch['Period'], y=sch['CFADS'], name='CFADS', marker_color='#9db4c9'), go.Bar(x=sch['Period'], y=sch['DebtService'], name='Debt service', marker_color='#0b2545'),
                    go.Scatter(x=sch['Period'], y=sch['Closing'], name='Closing debt balance', mode='lines+markers', line=dict(color='#b3392f'))])
    style_fig(f3, 'Cash flow available for debt service vs debt service and closing debt', 'Period t (years)', '₹ crore', 330); f3.update_layout(barmode='group'); f3.update_xaxes(dtick=1); st.plotly_chart(f3, use_container_width=True)

def tab_scenario():
    title_row("Scenario Analysis", "Re-run every metric and the SHI under stress · ₹ crore", 'scenario')
    prov('Reported', f"Base year = {fy_cur} reported figures from {src}; CFO is {'your manual override' if cfo_src == 'manual' else 'company-reported'}.")
    prov('Assumption', "The shocks in the table are default illustrative assumptions, not forecasts. Edit them or add scenarios with the ＋ row. Tax on incremental profit is 25.17%.")
    if 'sc' not in st.session_state:
        st.session_state.sc = pd.DataFrame({'Scenario': ['Base', 'Mild downside', 'Severe downside', 'Upside'], 'Revenue change (%)': [0.0, -5.0, -15.0, 8.0], 'EBITDA margin change (percentage points)': [0.0, -1.5, -4.0, 1.5],
                                            'Interest-rate change (bps)': [0.0, 100.0, 300.0, -50.0], 'CFO working-capital hit (% of CFO)': [0.0, 10.0, 30.0, 0.0]})
    es = st.data_editor(st.session_state.sc, num_rows='dynamic', use_container_width=True, key='sc_ed')
    out = []
    for _, r in es.dropna(subset=['Scenario']).iterrows():
        s2 = core.shock(cur, r.iloc[1]/100, r.iloc[2]/100, r.iloc[3], 0, r.iloc[4]/100)
        m2 = core.compute(s2, pri, mcap, bf, profile, ovr); S2 = core.shi(m2)
        out.append({'Scenario': r['Scenario'], 'SHI (0–100)': S2['score'], 'Band': S2['status'], 'DSCR (x)': m2['dscr']['value'], 'ICR (x)': m2['icr']['value'], 'Net debt / EBITDA (x)': m2['nde']['value'], 'Altman Z″': m2['zpp']['value'], 'Ohlson P(distress)': m2['ohl']['value'], 'CFO (₹ cr)': s2['cfo'], 'PAT (₹ cr)': s2['pat']})
    if not out: st.info("Add at least one scenario to see results."); return
    od = pd.DataFrame(out)
    st.dataframe(od.style.format({'SHI (0–100)': '{:.1f}', 'DSCR (x)': '{:.2f}', 'ICR (x)': '{:.2f}', 'Net debt / EBITDA (x)': '{:.2f}', 'Altman Z″': '{:.2f}', 'Ohlson P(distress)': '{:.1%}', 'CFO (₹ cr)': '{:,.0f}', 'PAT (₹ cr)': '{:,.0f}'}, na_rep='n/a'), hide_index=True, use_container_width=True)
    fs = go.Figure(go.Bar(x=od['Scenario'], y=od['SHI (0–100)'], marker_color=[COL[b] for b in od['Band']], text=[f"{v:.1f}" for v in od['SHI (0–100)']], textposition='outside', name='SHI'))
    fs.add_hline(y=40, line_dash='dot', annotation_text='Adverse below 40', annotation_position='bottom right'); fs.add_hline(y=75, line_dash='dot', annotation_text='Excellent from 75', annotation_position='top right')
    style_fig(fs, 'Solvency Health Index by scenario', 'Scenario', 'SHI (0–100)', 330); fs.update_yaxes(range=[0, 100]); fs.update_layout(showlegend=False); st.plotly_chart(fs, use_container_width=True)

def tab_sensitivity():
    title_row("Sensitivity Analysis", "Which assumptions move credit health most?", 'sensitivity')
    prov('Reported', f"Base year = {fy_cur} reported figures; the CFO used is {'your manual override' if cfo_src == 'manual' else 'company-reported'}.")
    prov('Assumption', "Shock ranges are fixed, illustrative assumptions. **EBITDA change (%)** is the percentage change in EBITDA versus the latest year (revenue unchanged); **interest-rate shock** is in basis points on total borrowings.")
    opts = {'Solvency Health Index (0–100)': 'shi', 'DSCR (x)': 'dscr', 'Interest coverage ICR (x)': 'icr', 'Net debt / EBITDA (x)': 'nde', 'Altman Z″ (score)': 'zpp'}
    outm = st.selectbox("Output metric", list(opts)); ok_ = opts[outm]
    pick = lambda M_, S_: S_['score'] if ok_ == 'shi' else M_[ok_]['value']
    ys = [-40, -30, -20, -10, 0, 10, 20]; xs = [-100, 0, 100, 200, 300, 400, 500]
    Z = []
    for y in ys:
        row_ = []
        for x in xs:
            m_ = core.compute(core.shock(cur, rate_bps=x, ebitda_pct=y/100), pri, mcap, bf, profile, ovr); row_.append(pick(m_, core.shi(m_)))
        Z.append(row_)
    hm = go.Figure(go.Heatmap(z=Z, x=[f"{x:+d}" for x in xs], y=[f"{y:+d}%" for y in ys], colorscale='RdYlGn_r' if ok_ == 'nde' else 'RdYlGn', colorbar=dict(title=outm), text=[[f"{v:.2f}" if v is not None else '' for v in r] for r in Z], texttemplate='%{text}'))
    style_fig(hm, f"{outm}: EBITDA change vs interest-rate shock", 'Interest-rate shock (basis points on borrowings)', 'EBITDA change (% vs latest year)', 400); st.plotly_chart(hm, use_container_width=True)
    base = S['score']
    tests = [('Revenue −10% / +10%', dict(rev_g=-.1), dict(rev_g=.1)), ('EBITDA margin −2 / +2 percentage points', dict(margin_pp=-.02), dict(margin_pp=.02)),
             ('Interest rate +200 / −100 bps', dict(rate_bps=200), dict(rate_bps=-100)), ('CFO working-capital hit 20% / none', dict(cfo_hit=.2), dict(cfo_hit=0))]
    tr = [(n, *[core.shi(core.compute(core.shock(cur, **d), pri, mcap, bf, profile, ovr))['score'] - base for d in (lo, hi)]) for n, lo, hi in tests]
    tf = go.Figure([go.Bar(y=[t[0] for t in tr], x=[t[1] for t in tr], orientation='h', name='Downside shock', marker_color='#b3392f', text=[f"{t[1]:+.1f}" for t in tr], textposition='outside'),
                    go.Bar(y=[t[0] for t in tr], x=[t[2] for t in tr], orientation='h', name='Upside shock', marker_color='#1b7a43', text=[f"{t[2]:+.1f}" for t in tr], textposition='outside')])
    style_fig(tf, 'Tornado: impact of each assumption on the Solvency Health Index', 'Change in SHI (points) versus current value', 'Assumption shocked (downside / upside)', 340)
    tf.update_layout(barmode='overlay', margin=dict(l=10, r=40, t=50, b=10)); tf.update_xaxes(zeroline=True, zerolinewidth=1.5, zerolinecolor='#14213d'); st.plotly_chart(tf, use_container_width=True)
    st.caption("How to read: each bar shows how many SHI points the index changes when one assumption is shocked alone. Red bars are the downside shock, green bars the upside shock; longer bars mean the assumption matters more to credit health.")

def result_panel(status, headline, big_label, big_val, req, items, binding):
    c = {'ok': '#1b7a43', 'warn': AMBER, 'bad': '#b3392f'}[status]; bg = {'ok': '#eef7f1', 'warn': '#fbf5e8', 'bad': '#fbeeed'}[status]
    cells = ''.join(f"<div><b>{v}</b><span>{k}</span></div>" for k, v in items)
    st.markdown(f"<div class='panel' style='border-left-color:{c};background:{bg}'><div class='t' style='color:{c}'>{headline}</div>"
                f"<div class='m'>{big_label}: <b style='font-size:1.5rem;color:{NAVY}'>{big_val}</b> &nbsp;·&nbsp; Requested: <b>{req}</b></div>"
                f"<div class='m'>Binding constraint: <b>{binding}</b></div><div class='g'>{cells}</div></div>", unsafe_allow_html=True)
def tab_wizard():
    title_row("Loan Wizard", "Test a proposed loan against your covenants · ₹ crore", 'wizard')
    w1, w2, w3, w4 = st.columns(4)
    amt = w1.number_input("Loan amount (₹ crore)", 1.0, 1e7, 1000.0, 100.0, key=f'w_a_{sym}'); ten = w2.number_input("Tenure (years)", 1, 30, 7, key=f'w_t_{sym}')
    wr = w3.number_input("Interest rate (% p.a.)", 1.0, 30.0, round(eff * 100, 2), .25, key=f'wr_{sym}') / 100; gw = w4.number_input("CFADS growth (% p.a.)", -20.0, 30.0, 3.0, 1.0, key=f'wg_{sym}') / 100
    prov('Assumption', "Loan amount (₹1,000 cr) and tenure (7 years) are placeholder defaults: set the proposed terms.")
    prov('Calculated', f"Interest rate prefilled = {fy_cur} finance costs ÷ average borrowings" + ("" if eff_ok else " (unavailable, so a default 8% assumption is used)") + ". Override with the proposed rate.")
    prov('Assumption', "CFADS growth defaults to 3% a year (assumption). Year-1 CFADS = CFO used × (1 + growth).")
    v1, v2, v3 = st.columns(3)
    cov_dscr = v1.number_input("Minimum DSCR covenant (x)", min_value=1.0, max_value=10.0, value=None, step=.05, placeholder="e.g. 1.25", key=f'w_d_{sym}')
    cov_icr = v2.number_input("Minimum ICR covenant (x)", min_value=1.0, max_value=20.0, value=None, step=.1, placeholder="e.g. 2.0", key=f'w_i_{sym}')
    cov_nde = v3.number_input("Maximum net debt / EBITDA (x)", min_value=0.5, max_value=15.0, value=None, step=.25, placeholder="e.g. 4.0", key=f'w_n_{sym}')
    prov('Manual', "Covenants are blank on purpose: enter your credit-policy limits.")
    ex_pr = st.number_input("Existing principal repayments due per year (₹ crore)", 0.0, 1e7, safe(round(cur['debt'] / 10, 0), 0.0, 1e7, 0.0), 100.0, key=f'w_p_{sym}')
    prov('Calculated', f"Existing principal prefilled = reported borrowings ({fy_cur}: ₹{cur['debt']:,.0f} cr) ÷ 10, assuming an average remaining life of 10 years. This is not company-reported: replace it with the actual maturity schedule. "
                       f"Existing interest = reported interest paid (₹{cur['int_paid']:,.0f} cr).")
    if None in (cov_dscr, cov_icr, cov_nde): st.info("Enter the three covenant limits to run the eligibility assessment."); return
    ex_ds = cur['int_paid'] + ex_pr; emi = core.annuity(amt, wr, int(ten)); cf_path = [cfo_used * (1 + gw) ** t for t in range(1, int(ten) + 1)] if cfo_used else []
    pf_dscr = cf_path[0] / (ex_ds + emi) if cf_path else None; pf_icr = cur['ebitda'] / (cur['fin'] + amt * wr) if cur['fin'] else None
    pf_nde = (cur['net_debt'] + amt) / cur['ebitda'] if cur['ebitda'] else None
    caps, bind, maxloan = core.loan_capacity(cur, cf_path, wr, cov_dscr, cov_icr, cov_nde, ex_ds)
    headroom = (cf_path[0] / cov_dscr - ex_ds) if cf_path else None
    checks = [("Solvency Health Index is not Adverse", S['status'] != 'Adverse', f"{S['score']:.0f} ({S['status']})"), ("Altman Z″ is not in the distress zone", M['zpp']['status'] != 'Adverse', fmt(M['zpp']['value'], 'n')),
              (f"Pro-forma year-1 DSCR ≥ {cov_dscr}", pf_dscr is not None and pf_dscr >= cov_dscr, fmt(pf_dscr, 'x')), (f"Pro-forma ICR (EBITDA ÷ interest) ≥ {cov_icr}", pf_icr is not None and pf_icr >= cov_icr, fmt(pf_icr, 'x')),
              (f"Pro-forma net debt / EBITDA ≤ {cov_nde}", pf_nde is not None and pf_nde <= cov_nde, fmt(pf_nde, 'x')), ("Requested loan ≤ maximum supportable loan", amt <= maxloan, f"maximum ₹{maxloan:,.0f} cr"),
              ("Benford screen not failed", not (bf and not bf['low_n'] and bf['fail']), 'not run' if not bf else ('deviation' if bf['fail'] else 'within tolerance'))]
    fails = [c for c in checks if not c[1]]
    if not fails: stt, head = 'ok', 'ACCEPTABLE – ALL CHECKS PASSED'
    elif maxloan <= 0 or len(fails) >= 3: stt, head = 'bad', 'ADVERSE – DO NOT DISBURSE AS PROPOSED'
    else: stt, head = 'warn', 'CONSTRAINED – RESTRUCTURE OR REDUCE'
    result_panel(stt, head, "Maximum supportable loan", f"₹{maxloan:,.0f} crore", f"₹{amt:,.0f} crore", [("Pro-forma DSCR", fmt(pf_dscr, 'x')), ("Pro-forma ICR", fmt(pf_icr, 'x')), ("Net debt / EBITDA", fmt(pf_nde, 'x')),
                 ("Year-1 debt-service headroom", f"₹{headroom:,.0f} cr" if headroom is not None else 'n/a'), ("New annual instalment", f"₹{emi:,.0f} cr"), ("Failed checks", f"{len(fails)} of {len(checks)}")], bind)
    st.dataframe(pd.DataFrame([("Pass" if ok else "Fail", n, v) for n, ok, v in checks], columns=['Result', 'Check', 'Value']), hide_index=True, use_container_width=True)
    st.dataframe(pd.DataFrame({'Covenant': list(caps), 'Maximum loan allowed (₹ crore)': list(caps.values())}).style.format({'Maximum loan allowed (₹ crore)': '{:,.0f}'}), hide_index=True, use_container_width=True)
    st.caption(f"Existing debt service assumed ₹{ex_ds:,.0f} cr a year (interest paid + principal above). Maximum loan = the smallest amount allowed by the DSCR, ICR and leverage covenants.")

def run(fn):
    try: fn()
    except Exception as e:
        st.error("This section could not be displayed. Check the inputs or press Refresh in the sidebar; if the problem continues, the technical details below can help diagnose it.")
        with st.expander("Technical details"): st.code(traceback.format_exc())
T = st.tabs(["Overview", "Debt Sizing", "Scenario Analysis", "Sensitivity Analysis", "Loan Wizard"])
for t_, fn_ in zip(T, [tab_overview, tab_debt, tab_scenario, tab_sensitivity, tab_wizard]):
    with t_: run(fn_)
