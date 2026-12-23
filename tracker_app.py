"""CAN SLIM tracker -- local app over data/canslim.db.

Pages: Today (what to do at the next open, the list), Paper portfolio (main system; three others beside it),
On the move (lookout, not picks), Earnings gap-up, 200-day touch, Sectors, Other frameworks, Past picks, Stock (rule checks, chart and research brief of any symbol), My holdings (traffic
light, decisions), Insights (what the tests found, data/research/insights/*.md).
Research only. Nothing here places orders. The version before 2026-12-22 is in canslim/studies/old_app/.

usage: run_app.bat   (or: python -m streamlit run tracker_app.py)
"""
import json
from datetime import date
from pathlib import Path

import pandas as pd
import altair as alt
import streamlit as st
import streamlit.components.v1 as components

from canslim import datapack, db, holdings, stockchart

st.set_page_config(page_title="CAN SLIM tracker", layout="wide")


COMMITTED_DB = db.ROOT / "data" / "canslim.db" if datapack.ON_CLOUD else db.DB


@st.cache_resource(show_spinner="Checking for new data...", ttl=1800)
def _data_ready(version: str):
    """On the website: the nightly run's database and prices, checked every 30 minutes (canslim/datapack.py)."""
    try:
        out = datapack.ensure_live(COMMITTED_DB, log=lambda m: None)
        st.cache_data.clear()                    # charts read the old price files otherwise
        return out
    except Exception as e:                       # app still works without charts
        return COMMITTED_DB, f"Price data could not be downloaded ({e}); charts may be missing."


db.DB, _msg = _data_ready(datapack._read(datapack.VERSION_FILE))
if _msg:
    st.warning(_msg)
LIGHT = {"GREEN": "🟢", "AMBER": "🟠", "RED": "🔴", "GREY": "⚪"}


def con():
    return db.connect()


def q(sql, params=()):
    c = con()
    try:
        return pd.read_sql_query(sql, c, params=list(params))
    finally:
        c.close()


def exec_(sql, params=()):
    c = con()
    try:
        cur = c.execute(sql, params)
        c.commit()
        return cur.lastrowid
    finally:
        c.close()


def pct(x):
    return "" if x is None or pd.isna(x) else f"{x:+.1%}"


# ------------------------------------------------------------------ chart panel (click any stock)
DARK = getattr(getattr(st.context, "theme", None), "type", "light") == "dark"
INK, EMA20, EMA200 = ("#c3c2b7", "#d95926", "#3987e5") if DARK else ("#52514e", "#eb6834", "#2a78d6")


@st.cache_data(show_spinner=False)
def price_ema(sym):
    return stockchart.series(sym)


@st.cache_data(show_spinner=False)
def volume_surge_text(sym, scan):         # scan = latest scan date, so a new scan refreshes the cache
    return stockchart.volume_surge_text(sym)


@st.cache_data(show_spinner=False, ttl=3600)
def known_symbols():
    return stockchart.universe()


def _open_chart(sym):
    st.session_state.chart = sym


def has_table(name) -> bool:                      # the website can run on a database from before a table existed
    return not q("SELECT name FROM sqlite_master WHERE type='table' AND name=?", [name]).empty


def table(df, key, sym="symbol", **kw):
    """st.dataframe; if it has a symbol column, clicking a row opens that stock's chart panel."""
    if sym not in df.columns or df.empty:
        return st.dataframe(df, **kw)
    syms = df[sym].tolist()

    def picked():                                    # any cell of the row; positions refer to df, not the sorted view
        cells = st.session_state[key].selection.cells
        if cells:
            _open_chart(syms[cells[0][0]])
    return st.dataframe(df, key=key, on_select=picked, selection_mode="single-cell", **kw)


def chips(syms, key, label="Chart"):
    """Clickable symbols for stocks named in text."""
    syms = list(dict.fromkeys(s for s in syms if s))
    if not syms:
        return
    st.pills(label, syms, key=key, on_change=lambda: st.session_state[key] and _open_chart(st.session_state[key]))


# TradingView's open-source chart library: wheel zooms, drag scrolls, the price axis refits to what is visible.
TV_JS = "https://unpkg.com/lightweight-charts@5.0.8/dist/lightweight-charts.standalone.production.js"
TV_HTML = """<style>
 body{margin:0;font:12px/1.4 "Source Sans Pro",system-ui,sans-serif;color:__FG__;overflow:hidden}
 .bar{display:flex;gap:4px;align-items:center;margin:0 0 4px;flex-wrap:wrap}
 .bar button{font:inherit;padding:2px 10px;border:1px solid __LINE__;border-radius:6px;background:none;color:__FG__;cursor:pointer}
 .bar button.on{border-color:__EMA200__;color:__EMA200__} .bar label{color:__MUT__;cursor:pointer;margin-right:10px;white-space:nowrap}
 .bar .sp{margin-left:auto}
 .lg{display:flex;flex-wrap:wrap;gap:2px 12px;color:__MUT__;min-height:34px;align-content:flex-start}
 .lg i{display:inline-block;width:12px;height:2px;vertical-align:middle;margin-right:4px} .lg b{color:__FG__;font-weight:600}
 .lg .ev{color:__FG__} #c{height:430px} .hint{color:__MUT__;font-size:11px;margin-top:2px}
</style>
<div class=bar><button data-y=1>1y</button><button data-y=2>2y</button><button data-y=5>5y</button><button data-y=0>All</button>
<span class=sp></span><label><input type=checkbox id=cdl checked> Candles</label><label style="margin-right:0"><input type=checkbox id=log> Log</label></div>
<div class=bar><label><input type=checkbox id=sig checked> Signals</label><label><input type=checkbox id=res checked> Results</label>
<label><input type=checkbox id=rsl checked> RS line</label><label><input type=checkbox id=vol checked> Volume</label>
<label><input type=checkbox id=bas checked> Base</label></div>
<div class=lg id=lg></div><div id=c></div>
<div class=hint>Scroll to zoom · drag to move through time · hover a marker for details</div>
<script src="__TVJS__"></script>
<script>
const D=__DATA__, C=__COLORS__, N=D.t.length, last=D.t[N-1], H=430, L=LightweightCharts, el=document.getElementById('c'), $=id=>document.getElementById(id);
const pos={}; D.t.forEach((t,i)=>pos[t]=i);
const ev={}, add=(t,s)=>(ev[t]=ev[t]||[]).push(s);
D.signals.forEach(m=>add(m.time,(m.buy?'▲ ':'▼ ')+m.text)); D.results.forEach(m=>add(m.time,'Result: profit '+m.text.replace(/^E ?/,'')));
D.rsmarks.forEach(m=>add(m.time,'RS line leads price'));
let ch=null, cur=5, moved=false;
const day=t=>typeof t==='string'?t:t.year?`${t.year}-${String(t.month).padStart(2,'0')}-${String(t.day).padStart(2,'0')}`:new Date(t*1000).toISOString().slice(0,10);
const f=v=>v==null?'–':v.toLocaleString('en-IN',{maximumFractionDigits:2});
const fv=v=>v==null?'–':v>=1e7?(v/1e7).toFixed(2)+' Cr':v>=1e5?(v/1e5).toFixed(1)+' L':v.toLocaleString('en-IN');
function legend(p){const t=p&&p.time?day(p.time):null,i=t&&pos[t]!=null?pos[t]:N-1,it=(n,col,v)=>`<span><i style="background:${col}"></i>${n} <b>${v}</b></span>`;
 $('lg').innerHTML=(t?'<span>'+t+'</span>':'')+($('cdl').checked&&D.o?`<span>O <b>${f(D.o[i])}</b> H <b>${f(D.h[i])}</b> L <b>${f(D.l[i])}</b> C <b>${f(D.c[i])}</b>`
      +(i?` <b style="color:${D.c[i]>=D.c[i-1]?C.buy:C.sell}">${(D.c[i]/D.c[i-1]*100-100).toFixed(2)}%</b>`:'')+'</span>':it('Price',C.ink,f(D.c[i])))+it('20 EMA',C.e20,f(D.e20[i]))+it('200 EMA',C.e200,f(D.e200[i]))
  +($('rsl').checked?it('RS line',C.rs,f(D.rs[i])):'')+($('vol').checked?it('Vol',C.mut,fv(D.v[i])+(D.v50[i]?' · '+(D.v[i]/D.v50[i]).toFixed(1)+'x avg':'')):'')
  +(t&&ev[t]?'<span class=ev>'+ev[t].join(' · ')+'</span>':'')}
function build(){
 const lr=ch?ch.timeScale().getVisibleLogicalRange():null; if(ch)ch.remove();
 const rsOn=$('rsl').checked, volOn=$('vol').checked;
 ch=L.createChart(el,{width:el.clientWidth,height:H,layout:{background:{type:'solid',color:'rgba(0,0,0,0)'},textColor:C.mut,fontSize:11,
  panes:{separatorColor:C.grid,separatorHoverColor:C.grid}},grid:{vertLines:{visible:false},horzLines:{color:C.grid}},
  rightPriceScale:{borderVisible:false},timeScale:{borderVisible:false,minBarSpacing:0.05},crosshair:{mode:0}});
 const line=(k,o,pane)=>{const s=ch.addSeries(L.LineSeries,Object.assign({priceLineVisible:false,lastValueVisible:false,crosshairMarkerRadius:3},o),pane);
  s.setData(D.t.map((t,i)=>D[k][i]==null?{time:t}:{time:t,value:D[k][i]}));return s};
 let price;
 if($('cdl').checked&&D.o&&D.o.length===N){price=ch.addSeries(L.CandlestickSeries,{upColor:C.buy,downColor:C.sell,borderVisible:false,
   wickUpColor:C.buy,wickDownColor:C.sell,priceLineVisible:false},0);
  price.setData(D.t.map((t,i)=>({time:t,open:D.o[i],high:D.h[i],low:D.l[i],close:D.c[i]})))}
 else price=line('c',{color:C.ink,lineWidth:2},0); line('e20',{color:C.e20,lineWidth:1},0); line('e200',{color:C.e200,lineWidth:2},0);
 if($('log').checked)price.priceScale().applyOptions({mode:1});
 const M=[].concat($('sig').checked?D.signals.map(m=>({time:m.time,position:m.position,shape:m.shape,color:m.buy?C.buy:C.sell,
   size:m.text.startsWith('BT')?.7:1,text:m.text.startsWith('BT')?undefined:m.text.split(' ')[0]})):[],
  $('res').checked?D.results.map(m=>({time:m.time,position:'aboveBar',shape:'circle',size:.5,color:m.good?C.good:C.mut})):[])
  .sort((a,b)=>a.time<b.time?-1:a.time>b.time?1:0);
 if(M.length)L.createSeriesMarkers(price,M);
 D.lines.forEach(x=>{if(x.kind==='you'||$('bas').checked)price.createPriceLine({price:x.price,title:x.kind==='you'?'Your buy':x.kind==='pivot'?'Pivot':'Zone +5%',
  lineWidth:1,axisLabelVisible:true,color:x.kind==='you'?C.you:C.ink,lineStyle:x.kind==='zone'?1:x.kind==='pivot'?2:0})});
 let pane=1;
 if(rsOn){const r=line('rs',{color:C.rs,lineWidth:1,crosshairMarkerVisible:false,priceScaleId:'left'},pane);  // left axis is hidden by default; hiding the right one crashes lightweight-charts 5.0.8
  if(D.rsmarks.length)L.createSeriesMarkers(r,D.rsmarks.map(m=>({time:m.time,position:'belowBar',shape:'circle',size:.6,color:C.rs})));pane++}
 if(volOn){const v=ch.addSeries(L.HistogramSeries,{priceFormat:{type:'volume'},priceLineVisible:false,lastValueVisible:false},pane);
  v.setData(D.t.map((t,i)=>({time:t,value:D.v[i],color:D.heavy[i]?(D.up[i]?C.buy:C.sell):C.volbar})));
  line('v50',{color:C.mut,lineWidth:1,crosshairMarkerVisible:false,priceFormat:{type:'volume'}},pane)}
 const sf=rsOn&&volOn?[6,1.6,2.2]:rsOn?[7,2]:volOn?[7,2.2]:[1];
 ch.panes().forEach((p,i)=>p.setStretchFactor(sf[i]));
 price.priceScale().applyOptions({scaleMargins:{top:.06,bottom:.04}});
 ch.subscribeCrosshairMove(legend);legend();
 if(lr)ch.timeScale().setVisibleLogicalRange(lr);else range(cur)}
function range(y){cur=y;moved=false;document.querySelectorAll('.bar button').forEach(b=>b.classList.toggle('on',+b.dataset.y===y));
 const d=new Date(last);d.setFullYear(d.getFullYear()-y);const from=d.toISOString().slice(0,10);
 if(!y||D.t[0]>from){ch.timeScale().fitContent();return} ch.timeScale().setVisibleRange({from,to:last})}
['wheel','mousedown','touchstart'].forEach(e=>el.addEventListener(e,()=>moved=true));
document.querySelectorAll('.bar button').forEach(b=>b.onclick=()=>range(+b.dataset.y));
['sig','res','rsl','vol','bas','log','cdl'].forEach(id=>$(id).onchange=build);
build();let rw=el.clientWidth;new ResizeObserver(()=>{if(el.clientWidth!==rw){rw=el.clientWidth;ch.resize(rw,H);if(!moved)range(cur)}}).observe(el);
</script>"""


def tv_chart(L):
    fg, mut, line, grid, volbar = (
        ("#fafafa", "#a3a8b8", "rgba(250,250,250,.2)", "rgba(250,250,250,.08)", "rgba(195,194,183,.28)") if DARK else
        ("#31333f", "#6b6e7b", "rgba(49,51,63,.2)", "rgba(49,51,63,.08)", "rgba(82,81,78,.22)"))
    colors = {"ink": INK, "e20": EMA20, "e200": EMA200, "mut": mut, "grid": grid, "volbar": volbar,
              "buy": "#199e70" if DARK else "#1baf7a", "sell": "#e66767" if DARK else "#e34948",
              "good": "#9085e9" if DARK else "#6250d6", "rs": "#d55181" if DARK else "#e87ba4",
              "you": "#c98500" if DARK else "#eda100"}
    out = TV_HTML
    for k, v in {"__DATA__": json.dumps(L, separators=(",", ":")), "__COLORS__": json.dumps(colors),
                 "__TVJS__": TV_JS, "__FG__": fg, "__MUT__": mut, "__LINE__": line, "__EMA200__": EMA200}.items():
        out = out.replace(k, v)
    components.html(out, height=560)


@st.cache_data(show_spinner=False)
def chart_layers(sym, scan, v=6):    # v: bump when the layers change (6 = main paper portfolio only)           # scan = latest scan date, so a new scan refreshes the cache
    return stockchart.layers(sym, q("SELECT date, symbol FROM picks WHERE list='canslim'"),
                             q("SELECT * FROM paper_trades"), q("SELECT * FROM holdings"))


def chart_panel():
    sym = st.session_state.get("chart")
    if not sym:
        return
    bg, line = ("#0e1117", "rgba(250,250,250,.16)") if DARK else ("#ffffff", "rgba(49,51,63,.16)")
    st.html(f"""<style>
      .st-key-chartpanel {{position: fixed; top: 3.75rem; right: 1rem; width: min(560px, calc(100vw - 2rem));
        max-height: calc(100vh - 4.75rem); overflow-y: auto; z-index: 999990; background: {bg};
        border: 1px solid {line}; border-radius: 10px; padding: 10px 14px 6px; box-shadow: 0 8px 28px rgba(0,0,0,.22);}}
      @media (min-width: 1300px) {{ [data-testid="stMainBlockContainer"] {{padding-right: 600px !important;}} }}
    </style>""")
    with st.container(key="chartpanel"):
        h, x = st.columns([6, 1], vertical_alignment="center")
        h.markdown(f"**{sym}** · daily candles, 20-day and 200-day EMA")
        x.button("✕", key="chart_close", help="Close the chart", on_click=_open_chart, args=(None,))
        df = price_ema(sym)
        if df.empty:
            st.warning(f"No price file for {sym} in data/prices.")
            return
        L = chart_layers(sym, dates[0] if dates else "")
        tv_chart(L)
        yrs = 5
        d = df.loc[df.index[-1] - pd.DateOffset(years=yrs):]
        last, start = df.iloc[-1], d.close.iloc[0]
        a, b, c_ = st.columns(3)
        short = d.index[0] > df.index[-1] - pd.DateOffset(years=yrs) + pd.Timedelta(days=10)
        a.metric("Close", f"{last.close:,.2f}", f"{(last.close / start - 1):+.0%} " +
                 (f"since {d.index[0]:%Y}" if short else f"in {yrs}y"))
        b.metric("vs 20 EMA", f"{last.close / last.ema20 - 1:+.1%}")
        c_.metric("vs 200 EMA", f"{last.close / last.ema200 - 1:+.1%}")
        if L.get("base"):
            st.markdown(f"**Base:** {L['base']}")
        st.caption(f"Last close {df.index[-1]:%d %b %Y}. Adjusted for splits and bonuses; averages use the full "
                   f"history from {df.index[0]:%Y}. [Screener](https://www.screener.in/company/{sym}/)")
        with st.expander("What the marks mean"):
            st.markdown("- **Signals** ▲ buy ▼ sell. BT: backtest 2016-26. List / Off list: joined or left the CAN SLIM list. "
                        "Rules: the paper portfolio. You: your holdings.\n"
                        "- **Results** E = result day, profit against a year ago (purple = up 25% or more).\n"
                        "- **RS line** = price ÷ Nifty 500. A dot = it is at a 52-week high while the price is not.\n"
                        "- **Volume** is coloured on days 40%+ above average.\n"
                        "- **Base** = buy point (dashed) and top of the buy zone (dotted).")


dates = q("SELECT DISTINCT date FROM snapshot ORDER BY date DESC").date.tolist()
MENU = {"": ["Today", "Paper portfolio", "My holdings"],
        "Find stocks": ["On the move", "Earnings gap-up", "200-day touch", "Sectors", "Other frameworks"],
        "Look up": ["Stock", "Past picks", "Insights"]}
page = st.navigation({head: [st.Page(lambda: None, title=t, url_path=t.lower().replace(" ", "-"), default=t == "Today") for t in items]
                      for head, items in MENU.items()}, expanded=True).title     # the page itself is drawn further down
st.sidebar.caption(f"Latest scan: {dates[0] if dates else 'none'}  \nClick any stock to see its chart.  \n"
                   "Research only. No orders are placed.")
st.sidebar.markdown("**Srijon Roy**")
chart_panel()


def inr(v, sign=False) -> str:
    """Rs with Indian grouping: 1065878 -> Rs 10,65,878."""
    n = f"{abs(round(v)):d}"
    head, tail = n[:-3], n[-3:]
    while head:
        tail, head = head[-2:] + "," + tail, head[:-2]
    return ("-" if round(v) < 0 else "+" if sign else "") + "Rs " + tail


def performance(E, name, main="Main portfolio", short=None):
    """Value and gap to both indices, then all lines as % change since the start. E: date, equity, nifty500,
    nifty50 and, for an experiment, main = the value of the portfolio it is compared with (labelled `main`).
    short: a shorter name for the grey labels, which cut off long ones."""
    e0, e1 = E.iloc[0], E.iloc[-1]
    mine = e1.equity / e0.equity - 1
    lines = {"equity": name, **({"main": main} if "main" in E.columns else {}),
             "nifty500": "Nifty 500", "nifty50": "Nifty 50"}
    cols = st.columns(len(lines))
    cols[0].metric(f"{name} portfolio", inr(e1.equity), f"{pct(mine)} ({inr(e1.equity - e0.equity, True)})")
    for box, k in zip(cols[1:], list(lines)[1:]):
        r = e1[k] / e0[k] - 1
        box.metric(lines[k], pct(r), f"{short or name.lower()} {abs(mine - r) * 100:.1f} points {'ahead' if mine >= r else 'behind'}",
                   delta_color="off", delta_arrow="off")
    ch = E.set_index("date")[list(lines)]
    ch = (ch / ch.iloc[0] - 1).rename(columns=lines)
    ch.index = pd.to_datetime(ch.index)
    ch = ch.rename_axis("date").reset_index().melt("date", var_name="line", value_name="change")
    st.altair_chart(alt.Chart(ch).mark_line().encode(
        x=alt.X("date:T", title=None, axis=alt.Axis(format="%d %b")),
        y=alt.Y("change:Q", title="change since the start", axis=alt.Axis(format="+.0%")),
        color=alt.Color("line:N", title=None, legend=alt.Legend(orient="top"), scale=alt.Scale(
            domain=list(lines.values()), range=[{"main": "#4a3aa7", "nifty500": "#2a78d6", "nifty50": "#eda100"}.get(k, "#e34948")
                                                for k in lines])),
        tooltip=[alt.Tooltip("date:T", format="%d %b %Y"), "line:N", alt.Tooltip("change:Q", format="+.1%")]),
        width="stretch")


def momgold_portfolio():
    """Paper portfolio page: the system that is not CAN SLIM, half momentum stocks and half gold (canslim/momgold.py)."""
    from canslim import momgold as mg
    if not has_table("momgold_equity") or (E := q("SELECT * FROM momgold_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run.")
        return
    e1 = E.iloc[-1]
    st.caption("Not CAN SLIM. Half in the 20 strongest of the 300 most traded stocks, half in gold (GOLDBEES). Checked once a month.")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left").ffill(), "Momentum + gold",
                "CAN SLIM (main)")
    T = q("SELECT * FROM momgold_trades")
    op, cl = T[T.status == "open"].copy(), T[T.status == "closed"].copy()
    total = e1.equity - mg.CAPITAL
    st.caption(f"Since {E.date.iloc[0]}, data to {e1.date}. Profit so far: stocks {inr(T.pnl.sum(), True)}, gold "
               f"{inr(total - T.pnl.sum(), True)}. Now: stocks {inr(e1.stocks)} ({e1.stocks / e1.equity:.0%}), gold "
               f"{inr(e1.gold)} ({e1.gold / e1.equity:.0%}).")
    P = q("SELECT * FROM momgold_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{side.lower()} " + ", ".join(g.symbol) for side, g in P.groupby("side")) +
                ". Then gold is set back to half.")
    op["weight"] = op.value / e1.equity
    for df_ in (op, cl):
        for k in ("invested", "value", "pnl"):
            df_[k] = df_[k].round(0)
    N, R = st.column_config.NumberColumn, lambda t: st.column_config.NumberColumn(t, format="localized")
    cols = {"entry_date": "bought", "entry": N("first bought at", format="%.2f"), "exit_date": "sold", "ret": N("return", format="percent"),
            "weight": N("% of portfolio", format="percent"), "invested": R("invested (Rs)"), "pnl": R("profit (Rs)")}
    st.subheader(f"Stocks held now ({len(op)})")
    table(op.sort_values("pnl", ascending=False)[["symbol", "entry_date", "entry", "exit", "ret", "pnl", "invested", "value", "weight"]],
          "t_momgold_open", hide_index=True, width="stretch",
          column_config={**cols, "exit": N("price now", format="%.2f"), "value": R("value now (Rs)")})
    with st.expander(f"Stocks sold ({len(cl)})"):
        table(cl.sort_values("exit_date", ascending=False)[["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "pnl", "invested"]],
              "t_momgold_sold", hide_index=True, width="stretch", column_config={**cols, "exit": N("sold at", format="%.2f")})
    G = q("SELECT * FROM momgold_picks WHERE date=(SELECT MAX(date) FROM momgold_picks) ORDER BY rank")
    with st.expander(f"The latest monthly ranking ({G.date.iloc[0] if len(G) else 'none'})"):
        st.caption("New stocks come from the top. A stock already held stays while it's anywhere in this list of 40.")
        table(G[["rank", "symbol", "ret6", "ret12"]], "t_momgold_rank", hide_index=True, width="stretch",
              column_config={"ret6": N("6-month rise (last month left out)", format="percent"),
                             "ret12": N("12-month rise (last month left out)", format="percent")})
    with st.expander("Rules and backtest"):
        st.markdown("- Stocks are ranked by their 6- and 12-month rise; steadier climbs rank higher. One is sold when it drops out "
                    "of the top 40. There is no stop-loss.\n"
                    "- Backtest: 21.5% a year from 2016 to 1 Oct 2026, worst fall -22%. In 2006 to 2015, years not used to choose it: "
                    "14.6% a year, worst fall -47% (Nifty 500 with dividends: 12.0% and -64%).\n"
                    "- Built on 2026-12-20. Everything before that is a replay.")


def gapgold_portfolio():
    """Paper portfolio page: the main rules, empty slots filled with earnings gap-ups, spare cash in gold (canslim/gapgold.py)."""
    if not has_table("gapgold_equity") or (E := q("SELECT * FROM gapgold_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run.")
        return
    e1 = E.iloc[-1]
    st.caption("Our 10-stock system. Slots it leaves empty go to stocks that jumped on their results, and spare cash sits in gold (GOLDBEES).")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left"), "Picks + gap-ups + gold", "Our system")
    T = q("SELECT * FROM gapgold_trades")
    op, cl = T[T.status == "open"].copy(), T[T.status == "closed"].copy()
    by = T.groupby("bought_as").pnl.sum()
    keep = has_table("gapkeep_equity") and len(EK := q("SELECT * FROM gapkeep_equity ORDER BY date")) > 0
    if keep:
        k1, TK, PK = EK.iloc[-1], q("SELECT * FROM gapkeep_trades"), q("SELECT * FROM gapkeep_pending")
        put, bk = E.equity.iloc[0], TK.groupby("bought_as").pnl.sum()
        gold = lambda value, put_in, t_: inr(value - put_in - t_.pnl.sum(), True)
        rows = {"Value now": (inr(e1.equity), inr(k1.equity)), "Money put in": (inr(put), inr(k1.added)),
                "Profit": (inr(e1.equity - put, True), inr(k1.equity - k1.added, True)),
                "Return since the start": (pct(e1.equity / put - 1), pct(k1.unit - 1)),
                "Profit on CAN SLIM stocks": (inr(by.get("CAN SLIM", 0), True), inr(bk.get("CAN SLIM", 0), True)),
                "Profit on gap-ups": (inr(by.get("gap-up", 0), True), inr(bk.get("gap-up", 0), True)),
                "Profit on gold": (gold(e1.equity, put, T), gold(k1.equity, k1.added, TK)),
                "Stocks held (gap-ups)": (f"{e1.n_pos} ({e1.n_gap})", f"{k1.n_pos} ({k1.n_gap})"),
                "Backtest since 2016, a year": ("+35.8%", "+32.1%"), "Backtest, worst fall": ("-27.6%", "-28.5%")}
        st.subheader("Sell a gap-up to make room, or keep it?")
        st.table(pd.DataFrame(rows, index=["Make room (our rule)", "Keep it, add money (your version)"]).T)
        st.caption("Your version buys the CAN SLIM stock with new money and sells a gap-up only by its own rules. Added money isn't counted as profit.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Profit on CAN SLIM stocks", inr(by.get("CAN SLIM", 0), True))
        m2.metric("Profit on gap-ups", inr(by.get("gap-up", 0), True))
        m3.metric("Profit on gold", inr(e1.equity - E.equity.iloc[0] - T.pnl.sum(), True))
        m4.metric("In gold now", inr(e1.gold), f"{e1.gold / e1.equity:.0%} of the portfolio", delta_color="off", delta_arrow="off")
    st.caption(f"Since {E.date.iloc[0]}. Built on 23 Dec 2026, so everything up to 22 Dec was worked out afterwards.")
    P = q("SELECT * FROM gapgold_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{r.side.lower()} {r.symbol} ({r.reason})" for r in P.itertuples()) + ".")
    if keep and len(PK):
        st.info("Your version, at the next open: " + "; ".join(f"{r.side.lower()} {r.symbol} ({r.reason})" for r in PK.itertuples()) + ".")
    stale = op[op.price_date < e1.date]
    if len(stale):
        st.warning("Old price, so the total may be off: " + ", ".join(f"{r.symbol} ({r.price_date})" for r in stale.itertuples()))
    op["version"], n10 = "both" if keep else "our rule", len(op)
    op["weight"] = op.value / e1.equity
    if keep:
        ok = TK[TK.status == "open"]
        op.loc[~op.symbol.isin(ok.symbol), "version"] = "our rule only"
        more = ok[~ok.symbol.isin(op.symbol)].assign(version="your version", weight=lambda x: x.value / k1.equity)
        op = pd.concat([op, more], ignore_index=True) if len(more) else op
    for df_ in (op, cl):
        for k in ("invested", "value", "pnl"):
            df_[k] = df_[k].round(0)
    N, R = st.column_config.NumberColumn, lambda t: st.column_config.NumberColumn(t, format="localized")
    cols = {"bought_as": "bought as", "entry_date": "bought", "entry": N("bought at", format="%.2f"), "exit_date": "sold",
            "ret": N("return", format="percent"), "weight": N("% of portfolio", format="percent"), "invested": R("invested (Rs)"),
            "pnl": R("profit (Rs)"), "why": "note"}
    st.subheader(f"Stocks held now ({n10}" + (f", and {len(op) - n10} more in your version)" if keep else ")"))
    st.caption("For stocks in both, the money shown is our rule's.")
    table(op.sort_values("pnl", ascending=False)[["symbol", "version", "bought_as", "entry_date", "entry", "exit", "ret", "pnl", "invested", "value", "weight", "why"]],
          "t_gapgold_open", hide_index=True, width="stretch", height=35 * (len(op) + 1) + 3,
          column_config={**cols, "exit": N("price now", format="%.2f"), "value": R("value now (Rs)")})
    with st.expander(f"Stocks sold ({len(cl)})"):
        table(cl.sort_values("exit_date", ascending=False)[["symbol", "bought_as", "entry_date", "entry", "exit_date", "exit", "ret", "pnl", "why"]],
              "t_gapgold_sold", hide_index=True, width="stretch", column_config={**cols, "exit": N("sold at", format="%.2f")})
    with st.expander("Rules and backtest"):
        st.markdown("- CAN SLIM stocks come first, by the main rules, and take a slot back from the weakest gap-up when all 10 are full, "
                    "even if its stop was not hit. Letting gap-ups stay made less in the backtest: 28.5% a year against 35.8%.\n"
                    "- Gap-up: opened 3%+ up and closed 7%+ up on 3x volume right after results. Sold after a close 8% below the buy price "
                    "or 25% below its high.\n"
                    "- Gold is sold when a stock needs the money.\n"
                    "- Backtest, 2016 to 18 Dec 2026: 35.8% a year, worst fall -27.6% (our system: 20.4% and -26.1%). Estimated after tax: 29.1% "
                    "against 16.6%. These years were used for many tests and delisted stocks are missing, so expect less.")


def goldslice_portfolio():
    """Paper portfolio page: 80% in picks + gap-ups + gold, 20% always in gold (canslim/goldslice.py)."""
    if not has_table("goldslice_equity") or (E := q("SELECT * FROM goldslice_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run.")
        return
    S = q("SELECT date, equity AS main, gold AS spare FROM gapgold_equity")
    E = E.merge(S, on="date", how="left")
    e0, e1 = E.iloc[0], E.iloc[-1]
    st.caption("80% follows Our picks + gap-ups + gold: the same stocks, bought and sold on the same days. The other 20% always stays in gold "
               "(GOLDBEES). It's meant to make the falls smaller.")
    performance(E, "80% system + 20% gold", "System alone", short="this one")
    k = e1.system / e1.main                               # size of the system part against the system's own portfolio
    paid = q("SELECT COALESCE(SUM(amount), 0) x FROM goldslice_moves").x.iloc[0]
    in_gold, gain = e1.gold + e1.spare * k, e1.gold - paid
    fall = lambda x: pct((x / x.cummax() - 1).min())
    rows = {"Value now": (inr(e1.main), inr(e1.equity)), "Profit": (inr(e1.main - e0.main, True), inr(e1.equity - e0.equity, True)),
            "Return since the start": (pct(e1.main / e0.main - 1), pct(e1.equity / e0.equity - 1)),
            "Worst fall so far": (fall(E.main), fall(E.equity)),
            "In gold now": (f"{abs(e1.spare) / e1.main:.0%}", f"{in_gold / e1.equity:.0%}"),
            "Backtest since 2016, a year": ("+35.8%", "+32.9%"), "Backtest, worst fall": ("-27.6%", "-19.8%")}
    st.subheader("What the 20% in gold changes")
    st.table(pd.DataFrame(rows, index=["System alone", "80% system + 20% gold"]).T)
    st.caption(f"Since {e0.date}, data to {e1.date}. Profit so far: system part {inr(e1.equity - e0.equity - gain, True)}, fixed gold "
               f"{inr(gain, True)}. Built on 23 Dec 2026, so everything up to 22 Dec was worked out afterwards.")
    P, R_ = q("SELECT * FROM gapgold_pending WHERE signal_date=?", [e1.date]), q("SELECT to_gold FROM goldslice_pending")
    todo = [f"{r.side.lower()} {r.symbol} ({r.reason})" for r in P.itertuples()]
    if len(R_) and e1.cash == 0:
        x = R_.to_gold.iloc[0]
        todo.append(f"yearly reset, move {inr(abs(x))} from {'the stocks into gold' if x > 0 else 'gold into the stocks'}")
    if todo:
        st.info("At the next open: " + "; ".join(todo) + ".")
    op = q("SELECT * FROM gapgold_trades WHERE status='open'")
    op["value"] = (op.value * k).round(0)
    op["weight"] = op.value / e1.equity
    N = st.column_config.NumberColumn
    st.subheader(f"Stocks held now ({len(op)})")
    table(op.sort_values("ret", ascending=False)[["symbol", "bought_as", "entry_date", "entry", "exit", "ret", "value", "weight", "why"]],
          "t_goldslice_open", hide_index=True, width="stretch", height=35 * (len(op) + 1) + 3,
          column_config={"bought_as": "bought as", "entry_date": "bought", "entry": N("bought at", format="%.2f"), "exit": N("price now", format="%.2f"),
                         "ret": N("return", format="percent"), "value": N("value now (Rs)", format="localized"),
                         "weight": N("% of portfolio", format="percent"), "why": "note"})
    st.caption("Stocks sold are the same as in Our picks + gap-ups + gold.")
    with st.expander("Rules and backtest"):
        st.markdown("- The split is set back to 80 / 20 once a year: decided after the first scan of the year, done at the next open. In between it "
                    f"drifts (now {1 - e1.gold / e1.equity:.0%} / {e1.gold / e1.equity:.0%}; 11% to 29% in gold in the backtest).\n"
                    "- The fixed gold isn't sold when a stock needs money. The system part's own spare cash also sits in gold, as in its own view.\n"
                    "- Backtest, 2016 to 18 Dec 2026: 32.9% a year, worst fall -19.8% (system alone: 35.8% and -27.6%).\n"
                    "- The worst fall was in 2022, a year in which gold rose. If gold and stocks fall together, this won't help.\n"
                    "- These years were used for many tests and delisted stocks are missing, so expect less.")


# ------------------------------------------------------------------ Today
if page == "Today":
    st.title("Today")
    if not dates:
        st.warning("No scans in the database yet. Run the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", dates)
    mk = q("SELECT state FROM market WHERE date=?", [d])
    state = mk.state.iloc[0] if len(mk) else "?"
    words = state.replace("_", " ").lower()
    if state in ("CONFIRMED_UPTREND", "UPTREND_UNDER_PRESSURE"):
        st.success(f"Market: {words}. New buys are allowed.")
    else:
        st.error(f"Market: {words}. No new buys; the list is for watching.")
    if d == dates[0]:
        P = q("SELECT symbol, side, reason FROM paper_pending ORDER BY side, symbol")
        st.subheader("Paper portfolio: next open")
        if P.empty:
            st.write("Nothing to buy or sell.")
        for r in P.itertuples():
            st.markdown(f"- **{r.side.title()} {r.symbol}** ({r.reason})")

    cs = q("SELECT rank, symbol, close, rs, industry FROM picks WHERE date=? AND list='canslim' ORDER BY rank", [d])
    prev = q("SELECT MAX(date) d FROM picks WHERE list='canslim' AND date<?", [d]).d.iloc[0]
    before = set(q("SELECT symbol FROM picks WHERE date=? AND list='canslim'", [prev]).symbol) if prev else set()
    from canslim.autobrief import brief_info
    cs["new"] = ["NEW" if prev and s not in before else "" for s in cs.symbol]
    held = set(q("SELECT symbol FROM paper_trades WHERE entry_date<=? AND (exit_date IS NULL OR exit_date>?)", [d, d]).symbol)
    cs["held"] = ["yes" if s in held else "" for s in cs.symbol]
    bi = {s: brief_info(s) for s in cs.symbol}
    cs["brief"] = [f"{bi[s][1]}/5" if bi[s][1] else "" for s in cs.symbol]
    st.subheader(f"The CAN SLIM list ({len(cs)})")
    table(cs, "t_cs", hide_index=True, width="stretch",
          column_config={"rs": st.column_config.NumberColumn("RS", format="%.0f", help="strength against all other stocks, 0 to 99"),
                         "held": st.column_config.TextColumn("in paper portfolio"),
                         "brief": st.column_config.TextColumn("brief", help="suggested conviction; the full brief is on the Stock page")})
    if dropped := sorted(before - set(cs.symbol)):
        chips(dropped, "c_dropped", f"Dropped off since {prev}")

    if d == dates[0]:                                # the watching table holds the latest scan only
        W = q("SELECT status, symbol, source, left_date, left_price, close, since_left, rs, failed FROM watching ORDER BY CASE status "
              "WHEN 'QUALIFIES AGAIN' THEN 0 WHEN '1 rule away' THEN 1 ELSE 2 END, rs DESC")
        W = W[~W.symbol.isin(set(cs.symbol) | held)]
        with st.expander(f"Left the list or sold ({len(W)}), {int((W.status == 'QUALIFIES AGAIN').sum())} pass every rule again"):
            table(W, "t_watch", hide_index=True, width="stretch",
                  column_config={"since_left": st.column_config.NumberColumn("change since", format="percent"),
                                 "rs": st.column_config.NumberColumn("RS", format="%.0f")})
    ea = q("SELECT symbol, close, rs, industry, note FROM picks WHERE date=? AND list='earnings' ORDER BY rs DESC", [d])
    with st.expander(f"Strong recent results, with the price rising too ({len(ea)})"):
        table(ea, "t_earn", hide_index=True, width="stretch", column_config={"rs": st.column_config.NumberColumn("RS", format="%.0f")})
    em = q("SELECT rank, symbol, close, rs, industry, note FROM picks WHERE date=? AND list='emerging' ORDER BY rank", [d])
    with st.expander(f"Emerging and turnaround stocks ({len(em)}), higher risk"):
        st.caption("Strong recent results and price, but short of the ROE and 3-year growth rules. Worst fall in the backtest: -39%.")
        table(em, "t_em", hide_index=True, width="stretch", column_config={"rs": st.column_config.NumberColumn("RS", format="%.0f")})

# ------------------------------------------------------------------ Paper portfolio
elif page == "Paper portfolio":
    from canslim import paper
    st.title("Paper portfolio")
    view = st.radio("Portfolio", ["Our system (CAN SLIM)", "Our picks + gap-ups + gold", "80% system + 20% gold", "Momentum + half gold"], horizontal=True,
                    label_visibility="collapsed", key="paper_view")
    if view != "Our system (CAN SLIM)":
        if "gap-ups" in view:
            gapgold_portfolio()
        elif "20% gold" in view:
            goldslice_portfolio()
        else:
            momgold_portfolio()
        st.stop()
    E = q("SELECT * FROM paper_equity ORDER BY date")
    if E.empty:
        st.info("No paper history yet. It's built by the daily run.")
        st.stop()
    e0, e1 = E.iloc[0], E.iloc[-1]
    performance(E, "System")
    st.caption(f"Since {e0.date}. Market now: {e1.market.replace('_', ' ').lower()}.")
    pend = q("SELECT * FROM paper_pending")
    if len(pend):
        st.info("At the next open: " + "; ".join(f"{r.side.lower()} {r.symbol} ({r.reason})" for r in pend.itertuples()) + ".")
    T = q("SELECT * FROM paper_trades")
    # Money per trade, same arithmetic as paper.run: the slot money buys shares*entry after 0.3% cost,
    # a sale returns shares*exit less 0.3%. Open positions are valued at the close (no sale cost yet).
    T["invested"] = T.shares * T.entry / (1 - paper.COST)
    op = T[T.status == "open"].copy()
    cl = T[T.status == "closed"].copy()
    op["value"] = op.shares * op.exit
    op["pnl"] = op.value - op.invested
    cl["proceeds"] = cl.shares * cl.exit * (1 - paper.COST)
    cl["pnl"] = cl.proceeds - cl.invested
    unreal, real = op.pnl.sum(), cl.pnl.sum()
    for df_ in (op, cl):                             # whole rupees; "localized" shows Indian grouping (1,00,000)
        for col in ("invested", "value", "proceeds", "pnl"):
            if col in df_:
                df_[col] = df_[col].round(0)
    st.subheader("Money")
    m1, m2, m3 = st.columns(3)
    m1.metric("Open profit (stocks held now)", inr(unreal, True))
    m2.metric("Booked profit (stocks sold)", inr(real, True))
    m3.metric("Cash", inr(e1.cash), f"{e1.cash / e1.equity:.0%} of the portfolio", delta_color="off", delta_arrow="off")
    money = {"invested": st.column_config.NumberColumn("invested (Rs)", format="localized"),
             "value": st.column_config.NumberColumn("value now (Rs)", format="localized"),
             "proceeds": st.column_config.NumberColumn("sold for (Rs)", format="localized"),
             "pnl": st.column_config.NumberColumn("profit (Rs)", format="localized"),
             "weight": st.column_config.NumberColumn("% of equity", format="percent"),
             "shares": st.column_config.NumberColumn(format="%.1f"),
             "return": st.column_config.NumberColumn(format="percent"),
             "ret": st.column_config.NumberColumn("return", format="percent"),
             "rs": st.column_config.NumberColumn(format="%.0f")}
    st.subheader(f"Open positions ({len(op)})")
    if len(op):
        snap = q("SELECT symbol, rs, sys_rank, n_fail, failed FROM snapshot WHERE date=?", [e1.date])
        op = op.merge(snap, on="symbol", how="left")
        op["weight"] = op.value / e1.equity
        top = q("SELECT symbol FROM picks WHERE list='canslim' AND date=? ORDER BY rank", [e1.date]).symbol.tolist()
        moving = set(pend.symbol)                    # already named in the next-open line
        extra = op[~op.symbol.isin(top)]
        line = f"{len(op) - len(extra)} of {len(op)} are in today's top {len(top)}."
        extra, wait = extra[~extra.symbol.isin(moving)], [s for s in top if s not in set(op.symbol) | moving]
        if len(extra):
            line += " Kept although outside it, because no sell rule has fired: " + ", ".join(
                f"{r.symbol} (rank {int(r.sys_rank)})" if pd.notna(r.sys_rank) else f"{r.symbol} (no rank today)"
                for r in extra.itertuples()) + "."
        if wait:
            line += " On the list but not held: " + ", ".join(wait) + (
                "; every slot is full, so a new stock is bought only after one is sold." if len(op) >= paper.N else ".")
        st.caption(line)
        table(op.sort_values("pnl", ascending=False)[
                  ["symbol", "entry_date", "shares", "entry", "exit", "invested", "value", "pnl", "ret", "weight",
                   "rs", "sys_rank", "failed"]].rename(columns={"exit": "close", "ret": "return", "sys_rank": "rank today"}), "t_open",
              hide_index=True, width="stretch", column_config=money)
    else:
        st.write("None. In cash.")
    with st.expander(f"Closed trades ({len(cl)})"):
        if len(cl):
            a, b, c3 = st.columns(3)
            a.metric("Win rate", f"{(cl.ret > 0).mean():.0%}")
            b.metric("Average trade", pct(cl.ret.mean()))
            c3.metric("Booked profit", inr(real, True))
            table(cl[["symbol", "entry_date", "entry", "exit_date", "exit", "shares", "invested", "proceeds", "pnl",
                      "ret", "why"]].sort_values("exit_date", ascending=False), "t_cl", hide_index=True, width="stretch",
                  column_config=money)
    with st.expander("The rules it follows"):
        st.markdown("- Holds up to 10 stocks from the daily list, in equal amounts. Started with Rs 10 lakh.\n"
                    "- Buys only in a market uptrend, at the next open.\n"
                    "- Sells after 3 failing scans in a row (a rule failed, or rank below 30), or at once after a close 8% below the buy price.\n"
                    "- Profit is after 0.3% cost on every buy and sale. Scans before 8 Dec 2026 were recalculated after data fixes.")

# ------------------------------------------------------------------ On the move
elif page == "On the move":
    st.title("On the move")
    st.caption("Stocks that have been beating the market for weeks. Something to read about, not picks.")
    if not has_table("movers") or (mdates := q("SELECT DISTINCT date FROM movers ORDER BY date DESC").date.tolist()) == []:
        st.info("No list yet. It is made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", mdates)
    V = q("SELECT m.*, s.np_yoy, s.sales_yoy, s.n_fail, s.failed FROM movers m LEFT JOIN snapshot s ON s.date=m.date AND s.symbol=m.symbol "
          "WHERE m.date=? ORDER BY m.rank", [d])
    V["weeks"] = (V.age / 5).round().astype(int)
    V["rules"] = ["no profit data" if pd.isna(n) else "passes all" if n == 0 else f"fails {int(n)}: {f}" for n, f in zip(V.n_fail, V.failed)]
    for k in ("np_yoy", "sales_yoy"):
        V[k] = V[k] / 100
    cols = ["symbol", "weeks", "gain", "rel", "ext", "value_x", "np_yoy", "sales_yoy", "industry", "rules"]
    N = st.column_config.NumberColumn
    conf = {"weeks": N("weeks moving", help="since the run began"), "gain": N("rise since then", format="percent"),
            "rel": N("ahead of Nifty 500", format="percent"), "ext": N("above 50-day avg", format="percent", help="30%+ is stretched: it often pulls back first"),
            "value_x": N("trading vs before", format="%.1fx", help="money traded a day, last 50 sessions against the 200 before"),
            "np_yoy": N("profit growth", format="percent", help="latest quarter against a year ago"),
            "sales_yoy": N("sales growth", format="percent"), "rules": "system's rules"}
    a, b, c_ = st.columns(3)
    a.metric("On the move", len(V))
    b.metric("New in the last 5 sessions", int(V.is_new.sum()))
    c_.metric("Pass every system rule", int((V.n_fail == 0).sum()))
    f1, f2, f3 = st.columns([2, 1, 1])
    ind = f1.multiselect("Industry", sorted(V.industry.dropna().unique()))
    grow = f2.checkbox("Profit up 25%+ only")
    calm = f3.checkbox("Hide stretched (30%+ above average)")
    if ind:
        V = V[V.industry.isin(ind)]
    if grow:
        V = V[V.np_yoy >= .25]
    if calm:
        V = V[V.ext < .30]
    new = V[V.is_new == 1]
    st.subheader(f"New this week ({len(new)})")
    table(new[cols], "t_mov_new", hide_index=True, width="stretch", column_config=conf)
    old = V[V.is_new == 0]
    st.subheader(f"Moving for a while ({len(old)})")
    st.caption("Biggest rise against the Nifty 500 first.")
    table(old[cols], "t_mov_old", hide_index=True, width="stretch", column_config=conf)
    if (i := mdates.index(d)) + 5 < len(mdates):
        gone = q("SELECT symbol FROM movers WHERE date=? AND symbol NOT IN (SELECT symbol FROM movers WHERE date=?) ORDER BY rank", [mdates[i + 5], d]).symbol.tolist()
        st.subheader(f"Dropped off in the last 5 scans ({len(gone)})")
        st.caption(", ".join(gone) or "none")

    with st.expander("How the list works, and how good it is"):
        st.markdown("- **To be listed:** 3 weeks to a year into its run, 10%+ ahead of the Nifty 500 since it began, above a rising "
                    "50-day average, and trading Rs 3 crore a day.\n"
                    "- **As a lookout: good.** Of the stocks that doubled within a year since 2016, it listed 97-99%. At first sight "
                    "they were typically up about 30%, with a further 82% still to come.\n"
                    "- **As a buying list: not good enough.** 27% of the 25 strongest rose 50%+ within six months in 2023-26, against "
                    "18% of all liquid stocks (28% against 20% in 2006-15). That missed the bar set before the test (1.5 times as often in "
                    "both), and in 2023-26 the typical stock here did slightly worse than the typical stock overall.\n"
                    "- So most names here will not become big winners. Use it to decide what to read about next.")

# ------------------------------------------------------------------ Earnings gap-up
elif page == "Earnings gap-up":
    from canslim import epgap
    st.title("Earnings gap-up")
    st.caption("Stocks that jumped on their quarterly results in the last 5 sessions: opened 3%+ up, closed 7%+ up, on 3x normal volume.")
    gdates = q("SELECT DISTINCT date FROM picks WHERE list=? ORDER BY date DESC", [epgap.LIST_NAME]).date.tolist()
    if not gdates:
        st.info("No earnings gap-up list yet. It is made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", gdates)
    lst = q("SELECT symbol, close, note FROM picks WHERE date=? AND list=? ORDER BY rank", [d, epgap.LIST_NAME])
    view = pd.concat([lst.drop(columns="note"),
                      pd.DataFrame([json.loads(n) if n else {} for n in lst.note])], axis=1)
    view = view.assign(**{"Check on Screener": "https://www.screener.in/company/" + view.symbol + "/"})
    st.subheader(f"{len(view)} stocks")
    table(view, "t_epgap", use_container_width=True, hide_index=True,
          column_config={"Check on Screener": st.column_config.LinkColumn(display_text="open")})
    st.caption("since gap % = close today vs the gap day's close. holds gap-day low = has not closed below the gap "
               "day's low since (a close below it usually means the gap failed). quiet before = the 60 sessions "
               "before had a high-to-low range of 35% or less.")

    with st.expander("How it did in the backtest"):
        st.markdown("- As its own 10-stock portfolio, 2016-22: 24.6% a year, worst fall -25.5%.\n"
                    "- Filling empty slots in our system, 2016 to 18 Dec 2026, with the growth rule corrected: 29.5% a year against 17.7% "
                    "for the system alone, worst fall -25% against -24%.\n"
                    "- The idea was chosen after looking at this data, so live results have to confirm it.")

# ------------------------------------------------------------------ 200-day touch
elif page == "200-day touch":
    from canslim import ma200
    st.title("200-day touch")
    st.caption(f"Stocks with a rising 200-day average whose price came within {ma200.BAND:.0%} of it in the last {ma200.TOUCH_DAYS} sessions. "
               "A list to look through, not picks.")
    tdates = q("SELECT DISTINCT date FROM picks WHERE list=? ORDER BY date DESC", [ma200.LIST_NAME]).date.tolist()
    if not tdates:
        st.info("No 200-day touch list yet. It is made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", tdates)
    lst = q("SELECT symbol, close, note FROM picks WHERE date=? AND list=? ORDER BY rank", [d, ma200.LIST_NAME])
    view = pd.concat([lst.drop(columns="note"),
                      pd.DataFrame([json.loads(n) if n else {} for n in lst.note])], axis=1)
    if "200 rising" in view:                     # lists saved before 16 Nov 2026 kept falling 200-day lines too
        view = view[view["200 rising"] == True].drop(columns="200 rising")  # noqa: E712
    c1, c2, c3 = st.columns(3)
    appr = c1.multiselect("How price got there", list(ma200.APPROACH_ORDER),
                          default=["Pullback from above", "Rising from below"],
                          help="Judged on the close vs the 200-day SMA 5-30 sessions ago: stayed >3% above = "
                               "pullback, stayed >3% below = rising from below, otherwise around the line.")
    line = c2.multiselect("Line touched", ["SMA", "EMA", "SMA + EMA"], default=["SMA", "EMA", "SMA + EMA"])
    min_rs = c3.slider("Minimum RS", 0, 99, 0)
    v = view[view.approach.isin(appr) & view.line.isin(line) & (view.RS.fillna(0) >= min_rs)]
    st.subheader(f"{len(v)} of {len(view)} stocks")
    v = v.assign(**{"Check on Screener": "https://www.screener.in/company/" + v.symbol + "/"})
    table(v, "t_ma200", use_container_width=True, hide_index=True,
          column_config={"Check on Screener": st.column_config.LinkColumn(display_text="open")})
    st.caption("days ago = sessions since the most recent touch (0 = today). vs SMA % = today's close against the "
               "200-day SMA (a long lower wick means it dipped to the line and bounced). RS = relative strength "
               "percentile in the liquid universe.")

    with st.expander("How it did in the backtest"):
        st.markdown("Buying pullbacks to the line in a market uptrend, with an 8% stop and a 25% trailing stop:\n"
                    "- 2016-22: 19.2% a year, worst fall -31.7% (Nifty 500: 12.8% and -38.3%).\n"
                    "- 2023 on: -2.1% a year (Nifty 500: 9.8%).")

# ------------------------------------------------------------------ Sectors
elif page == "Sectors":
    st.title("Sector radar")
    st.caption("Industries ranked by how strong their stocks are, 100 = strongest. Strong now = the top fifth.")
    rdates = q("SELECT DISTINCT date FROM sector_radar ORDER BY date DESC").date.tolist()
    if not rdates:
        st.info("No radar yet. It is made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", rdates)
    rad = q("SELECT grp AS 'Group', stocks AS 'Stocks', strength AS 'Strength', weeks_top AS 'Weeks in top 20%', "
            "weeks_top_last_year AS 'Top-20% weeks, last year', status AS 'Status', "
            "weeks_since_drop AS 'Weeks since dropped out' FROM sector_radar WHERE date=? ORDER BY strength DESC", [d])
    a, b, c_ = st.columns(3)
    a.metric("Strong now (top 20%)", int((rad.Strength >= 80).sum()))
    b.metric("Dropped out, last 13 weeks", int((rad.Status == "Dropped out").sum()))
    c_.metric("Groups ranked", len(rad))
    show = st.multiselect("Status", ["Leading", "New leader", "Dropped out", "Weak", ""],
                          default=["Leading", "New leader", "Dropped out"])
    st.dataframe(rad[rad.Status.isin(show)], use_container_width=True, hide_index=True)
    g = st.selectbox("Stocks in group", rad.Group.tolist())
    mem = q("SELECT symbol, rs, sys_rank, n_fail FROM snapshot WHERE date=(SELECT MAX(date) FROM snapshot WHERE date<=?) "
            "AND industry=? ORDER BY rs DESC", [d, g])
    table(mem, "t_sector_mem", use_container_width=True, hide_index=True)

    with st.expander("How much this has helped"):
        st.markdown("Tested on 2016-26: the top fifth beat the bottom fifth by about 4% over the next 3 months. A group usually stays in "
                    "the top fifth for about 2 months. Groups that drop out lagged the market by 1-5% over the next 3 to 12 months.")

# ------------------------------------------------------------------ Other frameworks
elif page == "Other frameworks":
    import json
    from pathlib import Path
    from canslim import frameworks as fw
    st.title("Other frameworks")
    st.caption("Seven other ways of picking stocks, each with its own daily list. They don't change the CAN SLIM picks.")
    fdates = q("SELECT DISTINCT date FROM picks WHERE list LIKE 'fw_%' ORDER BY date DESC").date.tolist()
    if not fdates:
        st.info("No framework lists yet. They are made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", fdates)
    sj = Path(__file__).resolve().parent / "data" / "tune" / "frameworks" / "summary.json"
    summ = json.loads(sj.read_text()) if sj.exists() else None
    if summ:
        bt = pd.DataFrame(summ["results"]).set_index("framework")
    tabs = st.tabs([fw.RULES[k][0].split(" (")[0] for k in fw.RULES])
    for tab, (key, (title, rule)) in zip(tabs, fw.RULES.items()):
        with tab:
            st.markdown(f"**{title}**")
            st.markdown(rule)
            if summ and title in bt.index:
                r = bt.loc[title]
                st.caption(f"Backtest: {r['CAGR %']}%/yr, Sharpe {r['Sharpe']}, worst drop {r['maxDD %']}%, "
                           f"invested {r.get('avg invested %', '')}% of the time.")
            lst = q("SELECT rank, symbol, close, note FROM picks WHERE date=? AND list=? ORDER BY rank", [d, f"fw_{key}"])
            if not len(lst):
                st.info("No stock passes these rules today.")
                continue
            inp = pd.DataFrame([json.loads(n) if n else {} for n in lst.note])
            view = pd.concat([lst.drop(columns="note"), inp], axis=1)
            view["Check on Screener"] = "https://www.screener.in/company/" + view.symbol + "/"
            table(view, f"t_fw_{key}", use_container_width=True, hide_index=True,
                         column_config={"Check on Screener": st.column_config.LinkColumn(display_text="open")})
            st.caption("Spot-check: open two or three stocks on Screener and compare P/E, ROCE, debt and growth with the "
                       "columns above. Small differences are normal (Screener shows the latest year; some columns here are "
                       "minimums or averages over 10 years).")

    if summ:
      with st.expander("Backtests side by side, 2016 to 2026"):
        cols = [c for c in ["CAGR %", "Sharpe", "maxDD %", "avg invested %", "CAGR 2016-19", "CAGR 2020-22",
                            "CAGR 2023-26", "corr with CAN SLIM"] if c in bt]
        st.dataframe(bt[cols], use_container_width=True)
        bad = summ.get("lookahead_bad", {})
        st.caption(f"Backtest run {summ.get('run')}. Look-ahead check on {summ.get('lookahead_date')}: "
                   + ("passed — no score changed when future data was removed."
                      if bad and not any(bad.values()) else f"stocks whose score changed: {bad}"))
    with st.expander("Data notes (read before trusting old numbers)"):
        st.markdown(fw.__doc__.split("Data notes (also shown in the app):")[-1])

# ------------------------------------------------------------------ Past picks
elif page == "Past picks":
    st.title("Past picks")
    st.caption("The CAN SLIM list as it would have looked each week since 2016, using only what was known on that date. "
               "Only stocks still listed today, so some that failed are missing.")
    base = Path(__file__).resolve().parent / "data" / "history"
    if not (base / "past_picks_summary.csv").exists():
        st.info("Not built yet. Run: python -m canslim.pastpicks")
        st.stop()
    S = pd.read_csv(base / "past_picks_summary.csv")
    W = pd.read_csv(base / "past_picks_weekly.csv")
    t1, t2, t3 = st.tabs(["Every stock", "By year", "Week by week"])
    with t1:
        c1, c2 = st.columns([2, 1])
        yrs = sorted(S["first on list"].str[:4].unique())
        pick = c1.multiselect("First on the list in", yrs, default=yrs)
        sort = c2.selectbox("Sort by", ["first on list", "now vs first listed (x)", "best gain within 12m %",
                                        "12m %", "weeks on list"])
        v = S[S["first on list"].str[:4].isin(pick)].sort_values(sort, ascending=sort == "first on list")
        st.subheader(f"{len(v)} stocks")
        table(v, "t_pp_all", use_container_width=True, hide_index=True)
        st.caption("Returns are from the close of the first week on the list (split/bonus adjusted), not from a "
                   "buy price: the system only buys when the market is in an uptrend and a slot is free. "
                   "12m vs Nifty 500 = return minus Nifty 500's over the same 12 months, in points.")
    with t2:
        S2 = S.assign(year=S["first on list"].str[:4])
        Y = S2.groupby("year").agg(**{"new stocks": ("symbol", "size"), "median 12m %": ("12m %", "median"),
                                      "median 12m vs Nifty (pts)": ("12m vs Nifty 500 (pts)", "median"),
                                      "doubled within 12m": ("best gain within 12m %", lambda x: int((x >= 100).sum())),
                                      "fell 30%+ within 12m": ("worst drop within 12m %", lambda x: int((x <= -30).sum()))})
        st.dataframe(Y, use_container_width=True)
        st.caption("By the year a stock first made the list. The latest year has no 12-month result yet.")
    with t3:
        wk = st.selectbox("Week", sorted(W.week.unique(), reverse=True))
        lw = W[W.week == wk]
        st.markdown(f"Market that week: **{(lw.market.iloc[0] or '?').replace('_', ' ').title()}** · {len(lw)} stocks "
                    "pass every rule")
        table(lw.drop(columns=["week"]), "t_pp_week", use_container_width=True, hide_index=True)

# ------------------------------------------------------------------ Stock
elif page == "Stock":
    import re
    from canslim import briefreq
    from canslim.autobrief import brief_info, claude_exe
    from canslim.docs import COMPANIES
    st.title("Stock")
    syms = sorted(known_symbols())
    top = q("SELECT symbol FROM picks WHERE list='canslim' AND date=? ORDER BY rank", [dates[0] if dates else ""]).symbol.tolist()
    start = st.session_state.get("chart") or (top[0] if top else None)
    sym = st.selectbox("NSE symbol", syms, index=syms.index(start) if start in syms else 0)
    st.button("Open the chart", on_click=_open_chart, args=(sym,))
    snap = q("SELECT * FROM snapshot WHERE symbol=? ORDER BY date DESC", [sym])
    if len(snap):
        r = snap.iloc[0]
        a, b, c_, d_ = st.columns(4)
        a.metric("RS", f"{r.rs:.0f}" if pd.notna(r.rs) else "–")
        b.metric("System rank", f"{int(r.sys_rank)}" if pd.notna(r.sys_rank) else "not passing")
        c_.metric("Quarterly profit growth", f"{r.np_yoy:.0f}%" if pd.notna(r.np_yoy) else "–")
        d_.metric("ROE", f"{r.roe:.0f}%" if pd.notna(r.roe) else "–")
        st.markdown(f"**Fails on {r.date}:** {r.failed or 'nothing, it passes every rule'}")
        with st.expander("Rule checks day by day"):
            on = q("SELECT date, rank AS 'list rank' FROM picks WHERE symbol=? AND list='canslim'", [sym])
            st.dataframe(snap[["date", "close", "rs", "sys_rank", "n_fail", "failed", "np_yoy", "sales_yoy", "roe"]].merge(on, on="date", how="left"),
                         hide_index=True, width="stretch")
    else:
        st.info("The system has never checked this stock (no fundamentals, or too thinly traded).")

    st.subheader("Research brief")
    base = COMPANIES / sym
    brief = (base / "brief.md").read_text(encoding="utf-8") if (base / "brief.md").exists() else ""
    m = re.search(r"Suggested conviction:\s*(\d)", brief)
    suggested = int(m.group(1)) if m else None
    rows = re.findall(r"^\|\s*(\d{1,2})\s*\|([^|]+)\|\s*([0-2])\s*\|", brief, flags=re.M)
    total = sum(int(r[2]) for r in rows) if rows else None
    bdate = (re.search(r"Brief date:\s*(\S+)", brief) or [None, None])[1]
    a, b, c_ = st.columns(3)
    a.metric("Suggested conviction", f"{suggested}/5" if suggested else "–")
    b.metric("Checklist total", f"{total}/24" if total is not None else "–")
    last = q("SELECT score, date, notes FROM conviction WHERE symbol=? ORDER BY id DESC LIMIT 1", [sym])
    c_.metric("Your conviction", f"{int(last.score.iloc[0])}/5" if len(last) else "not set",
              help=f"set {last.date.iloc[0]}" if len(last) else None)
    t1, t2, t3 = st.tabs(["Brief", "Facts", "Sources"])
    with t1:
        st.markdown(brief or "_No brief yet for " + sym + ". Request one below._")
    with t2:
        st.markdown((base / "facts.md").read_text(encoding="utf-8") if (base / "facts.md").exists() else "_none_")
    with t3:
        st.markdown((base / "sources.md").read_text(encoding="utf-8") if (base / "sources.md").exists() else "_none_")
    with st.expander("Set your conviction"), st.form("conv", clear_on_submit=True):
        score = st.slider("Conviction (1 = weak, 5 = very strong)", 1, 5, suggested or 3, key=f"conv_{sym}")
        notes = st.text_area("Why (required) — especially where you differ from the brief, and what you saw yourself")
        if st.form_submit_button("Save conviction"):
            if not notes.strip():
                st.error("Write why. Later, the journal compares your conviction with what happened.")
            else:
                exec_("INSERT INTO conviction(symbol, date, score, suggested, checklist_total, brief_date, notes) "
                      "VALUES(?,?,?,?,?,?,?)", (sym, str(date.today()), score, suggested, total, bdate, notes.strip()))
                st.success("Saved.")
                st.rerun()
    hist = q("SELECT date, score, suggested, checklist_total, notes FROM conviction WHERE symbol=? ORDER BY id DESC", [sym])
    if len(hist):
        st.caption("Conviction history")
        st.dataframe(hist, hide_index=True, width="stretch")

    # ---- request a brief for any stock (canslim/briefreq.py: queued as a GitHub issue, written by the scanner PC)
    from canslim import briefreq
    from canslim.autobrief import brief_info, claude_exe

    def _queue_token():
        try:
            t = st.secrets.get("GITHUB_QUEUE_TOKEN")
        except Exception:
            t = None
        if t:
            return t
        try:
            return datapack._token()             # on the scanner PC: the login git already uses
        except Exception:
            return None

    @st.cache_data(show_spinner=False, ttl=60)
    def _queue():
        tok = _queue_token()
        return briefreq.requests_list(tok), briefreq.requests_list(tok, state="closed", n=5)

    with st.expander("Request a brief", expanded=False):
        qtok = _queue_token()
        if not qtok:
            st.info("Requests are not set up on this copy of the app yet (the queue token is missing).")
        else:
            rs = sym
            if st.button(f"Request a brief for {sym}"):
                bd = brief_info(rs)[0]
                age = (date.today() - date.fromisoformat(bd)).days if bd else None
                if age is not None and age <= briefreq.FRESH_DAYS:
                    st.info(f"{rs} already has a brief from {bd}. It is shown on this page.")
                else:
                    try:
                        st.success(briefreq.submit(rs, qtok, known_symbols()) +
                                   " A brief takes about 10-20 minutes once the scanner PC picks it up "
                                   "(it checks every 15 minutes while it is on).")
                        _queue.clear()
                        if claude_exe():                 # this is the scanner PC: start on it right away
                            import subprocess
                            import sys
                            subprocess.Popen([sys.executable, "-m", "canslim.briefreq", "work"],
                                             cwd=Path(__file__).resolve().parent,
                                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    except ValueError as e:
                        st.warning(str(e))
                    except Exception as e:
                        st.error(f"Could not queue the request: {e}")
            try:
                waiting, recent = _queue()
                if waiting:
                    st.markdown("**Waiting:** " + ", ".join(f"{r['symbol']} (asked {r['opened']})" for r in reversed(waiting)))
                if recent:
                    st.caption("Recent requests: " + ", ".join(f"{r['symbol']} {r['result']} {r['closed']}" for r in recent))
            except Exception as e:
                st.caption(f"Queue status unavailable ({e}).")

# ------------------------------------------------------------------ My holdings
elif page == "My holdings":
    st.title("My holdings")
    c = con()
    stt = holdings.status(c)
    H = holdings.open_holdings(c)
    c.close()
    if H.empty:
        st.info("No open holdings. Add one below when you buy.")
    else:
        v = stt.merge(H[["id", "buy_date", "qty", "buy_price"]], left_on="holding_id", right_on="id")
        v["light"] = v.light.map(lambda x: f"{LIGHT.get(x, '')} {x}")
        v["value"] = v.qty * v.close
        v["P&L"] = v.qty * (v.close - v.buy_price)
        cv = q("SELECT symbol, score FROM conviction WHERE id IN (SELECT MAX(id) FROM conviction GROUP BY symbol)")
        v["conviction"] = v.symbol.map(dict(zip(cv.symbol, cv.score)))
        table(v[["light", "symbol", "conviction", "buy_date", "qty", "buy_price", "close", "gain", "from_peak",
                        "sys_rank", "rs", "value", "P&L", "reasons"]], "t_hold",
                     hide_index=True, width="stretch",
                     column_config={"gain": st.column_config.NumberColumn(format="percent"),
                                    "from_peak": st.column_config.NumberColumn(format="percent"),
                                    "rs": st.column_config.NumberColumn(format="%.0f"),
                                    "value": st.column_config.NumberColumn(format="%.0f"),
                                    "P&L": st.column_config.NumberColumn(format="%.0f")})
        st.caption(f"Status as of {stt.date.iloc[0] if len(stt) else '?'} (latest scan). "
                   "The daily run also stores each day's light, so the history is kept.")

        st.subheader("Log a decision / sell")
        names = {f"{r.symbol} (bought {r.buy_date} @ {r.buy_price:g})": r for r in H.itertuples()}
        pick = st.selectbox("Holding", list(names))
        h = names[pick]
        cur = stt[stt.holding_id == h.id].iloc[0] if len(stt) else None
        st.markdown(f"**Plan at entry** — why: {h.thesis or '—'}  \n**Wrong if:** {h.wrong_if or '—'}")
        if cur is not None:
            st.markdown(f"**Today:** {LIGHT.get(cur.light, '')} {cur.light} — {cur.reasons}")
        with st.form("decide", clear_on_submit=True):
            action = st.radio("Action", ["HOLD", "SELL", "NOTE"], horizontal=True,
                              help="HOLD on a RED light is an override: say why. SELL closes the position.")
            reason = st.text_area("Reason (required) — what do you see that the rules don't?")
            col1, col2 = st.columns(2)
            sell_price = col1.number_input("Sell price (for SELL)", min_value=0.0,
                                           value=float(cur.close) if cur is not None and cur.close else 0.0)
            sell_date = col2.date_input("Date", value=date.today())
            if st.form_submit_button("Save"):
                if not reason.strip():
                    st.error("Write a reason. The log is only useful if every decision has one.")
                else:
                    exec_("INSERT INTO decisions(date, symbol, holding_id, light, action, reason, price) "
                          "VALUES(?,?,?,?,?,?,?)",
                          (str(sell_date), h.symbol, int(h.id), cur.light if cur is not None else None,
                           action, reason.strip(), float(cur.close) if action != "SELL" else sell_price))
                    if action == "SELL":
                        exec_("UPDATE holdings SET sell_date=?, sell_price=?, sell_reason=? WHERE id=?",
                              (str(sell_date), sell_price, reason.strip(), int(h.id)))
                    st.success("Saved.")
                    st.rerun()
        hist = q("SELECT date, light, reasons, close, sys_rank FROM holding_status WHERE holding_id=? "
                 "ORDER BY date DESC", [int(h.id)])
        if len(hist):
            st.caption("Light history")
            st.dataframe(hist, hide_index=True, width="stretch")

    with st.expander("Add a holding", expanded=H.empty):
        syms = q("SELECT DISTINCT symbol FROM snapshot ORDER BY symbol").symbol.tolist()
        with st.form("add", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns(4)
            sym = c1.text_input("NSE symbol", placeholder="e.g. CUPID").strip().upper()
            bd = c2.date_input("Buy date", value=date.today())
            qty = c3.number_input("Quantity", min_value=0.0, step=1.0)
            bp = c4.number_input("Buy price", min_value=0.0)
            thesis = st.text_area("Why I'm buying (required)", placeholder="RS 97, profit +140%, broke out of a cup at 852")
            wrong = st.text_area("I'm wrong if (required)", placeholder="closes below the 200-day, or next quarter's profit growth halves")
            if st.form_submit_button("Add holding"):
                if not (sym and qty > 0 and bp > 0 and thesis.strip() and wrong.strip()):
                    st.error("Fill in symbol, quantity, price, and both plan fields.")
                elif holdings.closes(sym).empty:
                    st.error(f"No price file for {sym} in data/prices. Check the NSE symbol.")
                else:
                    hid = exec_("INSERT INTO holdings(symbol, buy_date, qty, buy_price, thesis, wrong_if) VALUES(?,?,?,?,?,?)",
                                (sym, str(bd), qty, bp, thesis.strip(), wrong.strip()))
                    exec_("INSERT INTO decisions(date, symbol, holding_id, light, action, reason, price) VALUES(?,?,?,?,?,?,?)",
                          (str(bd), sym, hid, None, "BUY", thesis.strip(), bp))
                    if sym not in syms:
                        st.warning(f"{sym} is not in the system's universe, so its light will be GREY.")
                    st.success(f"Added {sym}.")
                    st.rerun()

    closed = q("SELECT symbol, buy_date, buy_price, sell_date, sell_price, qty, sell_reason FROM holdings "
               "WHERE sell_date IS NOT NULL ORDER BY sell_date DESC")
    if len(closed):
        closed["return"] = closed.sell_price / closed.buy_price - 1
        closed["P&L"] = closed.qty * (closed.sell_price - closed.buy_price)
        st.subheader("Closed")
        table(closed, "t_closed", hide_index=True, width="stretch",
                     column_config={"return": st.column_config.NumberColumn(format="percent")})

    with st.expander("How the light works"):
        st.markdown("- 🔴 **Red**: sell. It failed a rule, or ranked below 30, on 3 scans in a row, or closed 8% below your buy price.\n"
                    "- 🟠 **Amber**: still fine, with a warning: rank 21-30, below the 50-day average, 15% off its peak, or weakening.\n"
                    "- 🟢 **Green**: passes every rule and ranks in the top 20.\n"
                    "- ⚪ **Grey**: the system can't judge it (no fundamentals, or too thinly traded).")
    j = q("SELECT d.id, d.date, d.symbol, d.action, d.light, d.price, d.reason FROM decisions d ORDER BY d.date DESC, d.id DESC")
    if j.empty:
        st.stop()
    st.subheader("Decisions")
    table(j.drop(columns="id"), "t_journal", hide_index=True, width="stretch")
    st.subheader("Did overriding the rule help?")
    st.caption("Every HOLD logged while the light was RED (the rule said sell). Compares the price then with the "
               "latest close, or the sell price if you've since sold. Positive = the override beat the rule.")
    ov = j[(j.action == "HOLD") & (j.light == "RED")].copy()
    if ov.empty:
        st.write("No overrides yet.")
    else:
        H = q("SELECT id, symbol, sell_price FROM holdings")
        rows = []
        for r in ov.itertuples():
            hid = q("SELECT holding_id FROM decisions WHERE id=?", [int(r.id)]).holding_id.iloc[0]
            sp = H.set_index("id").sell_price.get(hid)
            now = sp if sp is not None and pd.notna(sp) else holdings.closes(r.symbol).iloc[-1]
            rows.append({"date": r.date, "symbol": r.symbol, "rule said sell at": r.price, "now / sold": now,
                         "override vs rule": now / r.price - 1 if r.price else None, "reason": r.reason})
        o = pd.DataFrame(rows)
        table(o, "t_override", hide_index=True, width="stretch",
                     column_config={"override vs rule": st.column_config.NumberColumn(format="percent")})
        st.metric("Average override result", pct(o["override vs rule"].mean()), help=f"{len(o)} overrides")

# ------------------------------------------------------------------ Insights
elif page == "Insights":
    from pathlib import Path
    st.title("Market insights")
    st.caption("What the tests on NSE history found. Open one for the evidence.")
    folder = Path(__file__).resolve().parent / "data" / "research" / "insights"
    items = []
    seen = set()
    for f in sorted(folder.glob("*.md"), reverse=True):
        slug = f.stem.partition("_")[2]
        if slug in seen:                             # a test that was run again: only the newest result counts
            continue
        seen.add(slug)
        text = f.read_text(encoding="utf-8")
        meta, body = {}, text
        if text.startswith("---"):
            head, _, body = text[3:].partition("\n---")
            for line in head.strip().splitlines():
                k, _, v = line.partition(":")
                meta[k.strip()] = v.strip()
        meta["body"] = body.strip()
        meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
        items.append(meta)
    if not items:
        st.info("No findings yet.")
        st.stop()

    def group(status):
        s = status.lower()
        if s.startswith(("adopted", "live", "bug fixed")):
            return "In the system"
        if s.startswith(("passed", "running")):
            return "Mixed or undecided"
        if s.startswith(("rejected", "not adopted", "failed", "edge refuted")) or "not adopted" in s:
            return "Didn't work"
        return "Background and checks"

    find = st.text_input("Search")
    shown = [it for it in items if not find or find.lower() in (it.get("title", "") + it.get("takeaway", "") + it["body"]).lower()]
    names = ["In the system", "Mixed or undecided", "Didn't work", "Background and checks"]
    by = {n: [it for it in shown if group(it.get("status", "")) == n] for n in names}
    for tab, n in zip(st.tabs([f"{n} ({len(by[n])})" for n in names]), names):
        with tab:
            for it in by[n]:
                with st.expander(f"{it.get('title', '')} ({it.get('date', '')})"):
                    st.markdown(f"**{it.get('takeaway', '')}**")
                    st.markdown(it["body"])
                    chips(stockchart.mentioned(it["body"], known_symbols()), f"c_ins_{it.get('date', '')}_{it.get('title', '')}")
                    st.caption(f"Status: {it.get('status', '')}. Source: {it.get('source', '')}")
