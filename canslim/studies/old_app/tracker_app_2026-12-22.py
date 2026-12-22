"""CAN SLIM tracker -- local app over data/canslim.db.

Pages: Today (lists + market), Other frameworks (7 other methods), Sectors (sector radar), Insights (research findings, data/research/insights/*.md), Holdings (traffic light, add / log / sell), Stock (history of any symbol),
Journal (every decision, and whether overriding the rule helped).
Research only. Nothing here places orders.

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
def chart_layers(sym, scan, v=5):    # v: bump when stockchart.layers changes (5 = all four paper portfolios)           # scan = latest scan date, so a new scan refreshes the cache
    return stockchart.layers(sym, q("SELECT date, symbol FROM picks WHERE list='canslim'"),
                             q("SELECT * FROM paper_trades"), q("SELECT * FROM holdings"),
                             q("SELECT * FROM picks_trades") if has_table("picks_trades") else None,
                             q("SELECT * FROM nolimit_trades") if has_table("nolimit_trades") else None,
                             q("SELECT * FROM trail_trades") if has_table("trail_trades") else None)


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
        st.caption("**Signals** ▲ buy ▼ sell — BT: backtest of the current rules 2016–26 · List / Off list: joined or "
                   "left the live CAN SLIM list · Rules / Picks / No limit / Trail: the paper portfolios (main with sell rules / exact list / the two experiments) · You: your holdings (line = your buy price). "
                   "**Results** E = result day, net profit vs a year ago (purple = +25% or better). **RS line** = price ÷ "
                   "Nifty 500; 'RS leads' = RS line at a 52-week high while the price is still 5%+ below its own high "
                   "(book: often comes before a breakout). **Volume** coloured on days 40%+ above the 50-day average "
                   "(green up, red down); line = 50-day average. **Base** = pivot (dashed) and top of the buy zone (dotted).")


dates = q("SELECT DISTINCT date FROM snapshot ORDER BY date DESC").date.tolist()
page = st.sidebar.radio("Page", ["Today", "On the move", "Past picks", "Earnings gap-up", "200-day touch", "Other frameworks", "Sectors", "Insights", "Holdings", "Research",
                                 "Paper portfolio", "Watching", "Stock", "Journal"])
st.sidebar.caption(f"Database: {db.DB}\n\nLatest scan: {dates[0] if dates else 'none'}")
st.sidebar.caption("Research only. No orders are placed.")
st.sidebar.divider()
st.sidebar.markdown("**Srijon Roy**")
st.sidebar.caption("Click any stock (a table row or a symbol chip) to see its chart on the right.")
chart_panel()

def inr(v, sign=False) -> str:
    """Rs with Indian grouping: 1065878 -> Rs 10,65,878."""
    n = f"{abs(round(v)):d}"
    head, tail = n[:-3], n[-3:]
    while head:
        tail, head = head[-2:] + "," + tail, head[:-2]
    return ("-" if round(v) < 0 else "+" if sign else "") + "Rs " + tail


def performance(E, name, main="Main portfolio"):
    """Value and gap to both indices, then all lines as % change since the start. E: date, equity, nifty500,
    nifty50 and, for an experiment, main = the value of the portfolio it is compared with (labelled `main`)."""
    e0, e1 = E.iloc[0], E.iloc[-1]
    mine = e1.equity / e0.equity - 1
    lines = {"equity": name, **({"main": main} if "main" in E.columns else {}),
             "nifty500": "Nifty 500", "nifty50": "Nifty 50"}
    cols = st.columns(len(lines))
    cols[0].metric(f"{name} portfolio", inr(e1.equity), f"{pct(mine)} ({inr(e1.equity - e0.equity, True)})")
    for box, k in zip(cols[1:], list(lines)[1:]):
        r = e1[k] / e0[k] - 1
        box.metric(lines[k], pct(r), f"{name.lower()} {abs(mine - r) * 100:.1f} points {'ahead' if mine >= r else 'behind'}",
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


def picks_portfolio():
    """Paper portfolio page, first view: holds exactly the CAN SLIM list (canslim/picktrack.py)."""
    from canslim import picktrack
    if not has_table("picks_equity") or (E := q("SELECT * FROM picks_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key="rebuild_picks"):
            st.write(picktrack.run())
        return
    e0, e1 = E.iloc[0], E.iloc[-1]
    T, S = q("SELECT * FROM picks_trades"), q("SELECT * FROM picks_stats")
    L = q("SELECT symbol, rank FROM picks WHERE list='canslim' AND date=?", [e1.date])
    st.caption(f"Rs 10 lakh on {e0.date}, always holding the CAN SLIM list: a stock is bought when it joins and sold when "
               f"it leaves, at the next open. Numbers are to {e1.date}, after 0.3% cost per trade.")
    performance(E, "Picks")

    held, sold = T[T.status == "open"], T[T.status == "closed"]
    buy, sell = sorted(set(L.symbol) - set(held.symbol)), sorted(set(held.symbol) - set(L.symbol))
    if buy or sell:
        st.info("At the next open: " + "; ".join(x for x in (
            "buy " + ", ".join(buy) if buy else "", "sell " + ", ".join(sell) if sell else "") if x) + ".")
    stale = S[S.symbol.isin(held.symbol) & (S.price_date < e1.date)]
    if len(stale):
        st.warning("Old price, so the total may be off: " + ", ".join(f"{r.symbol} ({r.price_date})" for r in stale.itertuples()))

    # one row per stock: every trade in it added up, so the column sums to the portfolio's profit
    G = S.set_index("symbol")[["buy_date", "buy_price", "close", "ret", "nifty500", "price_date"]]
    G = G.join(L.set_index("symbol")["rank"]).join(T.groupby("symbol").size().rename("times"))
    G["done"] = sold.groupby("symbol").pnl.sum()
    G["open"] = held.groupby("symbol").pnl.sum()
    G[["done", "open"]] = G[["done", "open"]].fillna(0.0)
    G["pnl"] = G.done + G.open
    G = G.sort_values(["rank", "pnl"], ascending=[True, False], na_position="last").reset_index()
    st.subheader(f"Every pick, one row each ({len(G)})")
    st.caption(f"Today's {len(L)} picks first, in rank order, then the stocks that have left (no rank). "
               f"The total profit column adds up to {inr(G.pnl.sum(), True)}, the portfolio's profit.")
    back = sold[sold.symbol.isin(L.symbol)].pnl.sum()
    if len(sold) and sold.pnl.sum() < 0:
        st.caption(f"Today's holdings have made {inr(held.pnl.sum(), True)}. Earlier trades lost {inr(abs(sold.pnl.sum()))} "
                   f"({(sold.pnl > 0).sum()} of {len(sold)} made money)" +
                   (f"; {inr(abs(back))} of that was lost on stocks that dropped off the list and came back." if back < 0 else "."))
    for k in ("done", "open", "pnl"):
        G[k] = G[k].round(0)
    P, R, N = (lambda t: st.column_config.NumberColumn(t, format="percent")), \
              (lambda t: st.column_config.NumberColumn(t, format="localized")), st.column_config.NumberColumn
    table(G[["rank", "symbol", "pnl", "open", "done", "times", "buy_date", "buy_price", "close", "ret", "nifty500"]],
          "t_pk_all", hide_index=True, width="stretch", height=35 * (len(G) + 1) + 3, column_config={
              "pnl": R("total profit (Rs)"), "open": R("holding now (Rs)"), "done": R("earlier trades (Rs)"),
              "times": "times bought", "buy_date": "first bought", "buy_price": N("price then", format="%.2f"),
              "close": N("price now", format="%.2f"), "ret": P("price change"), "nifty500": P("Nifty 500")})
    old = G[G.price_date < e1.date]
    st.caption("Price change = from the first buy until now, as if never sold, before costs; Nifty 500 = its change over the same days. " + (
        "Last price we have: " + ", ".join(f"{r.symbol} {r.price_date}" for r in old.itertuples()) + "." if len(old) else ""))
    with st.expander(f"Every trade ({len(T)})"):
        X = T.copy()
        X["days"] = (pd.to_datetime(X.exit_date).fillna(pd.Timestamp(e1.date)) - pd.to_datetime(X.entry_date)).dt.days
        X["status"] = X.status.map({"open": "holding", "closed": "sold"})
        for k in ("invested", "value", "trimmed", "pnl"):
            X[k] = X[k].round(0)
        table(X.sort_values(["entry_date", "symbol"], ascending=[False, True])[
                  ["symbol", "status", "entry_date", "entry", "exit_date", "exit", "days", "ret", "nifty500", "invested",
                   "value", "trimmed", "pnl"]], "t_pk_trades", hide_index=True, width="stretch", column_config={
                  "entry_date": "bought", "entry": N("bought at", format="%.2f"), "exit_date": "sold",
                  "exit": N("sold at / price now", format="%.2f"), "days": "days held", "ret": P("return"),
                  "nifty500": P("Nifty 500 same days"), "invested": R("invested (Rs)"), "value": R("sold for / value now (Rs)"),
                  "trimmed": R("trimmed (Rs)"), "pnl": R("profit (Rs)")})
        st.caption("Trimmed = part of a winner sold to pay for a new pick. Profit = value + trimmed - invested.")
    st.caption("Lists before 8 Dec 2026 were recalculated after data fixes, so some differ from what was shown that day.")
    if st.button("Rebuild now", key="rebuild_picks"):
        st.write(picktrack.run())


def experiment_portfolio(key):
    """Paper portfolio page, experiments (canslim/nolimit.py). key: nolimit, or trail (the same with a trailing stop)."""
    from canslim import nolimit
    trail = key == "trail"
    if not has_table(f"{key}_equity") or (E := q(f"SELECT * FROM {key}_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key=f"rebuild_{key}"):
            st.write(nolimit.run())
        return
    e1 = E.iloc[-1]
    if trail:
        x = nolimit.EXPERIMENTS["trail"].trail
        st.caption(f"Experiment: the no-limit portfolio plus a {x:.0%} trailing stop. A stock is sold once it closes {x:.0%} "
                   "below its highest close since the buy, and bought again only after it closes above that old high. The "
                   "other exits stay: a close 8% below the buy price, or 3 failing scans in a row. Built on 2026-12-19, so "
                   "everything before that is a replay of stored scans.")
    else:
        st.caption("Experiment: buys every stock that passes all the rules, however many there are. No 10-stock limit and no "
               "industry limit. Each gets 10% while 10 or fewer are held, and an equal smaller share beyond that (13 "
               "stocks: about 7.7% each); winners are trimmed to pay for new stocks. The rest is the same as the main "
               "portfolio: sell after 3 failing scans in a row or a close 8% below the buy price, buy only in a market "
               "uptrend, 0.3% cost per trade. Built on 2026-12-19, so everything before that is a replay of stored scans.")
    M = q(f"SELECT date, equity AS main FROM {'nolimit' if trail else 'paper'}_equity")
    performance(E.merge(M, on="date", how="left"), "Trailing stop" if trail else "No limit",
                "No limit, no trailing stop" if trail else "Main portfolio")
    T = q(f"SELECT * FROM {key}_trades")
    op, cl = T[T.status == "open"].copy(), T[T.status == "closed"].copy()
    st.caption(f"Since {E.date.iloc[0]}. Market now: {str(e1.market).replace('_', ' ').lower()}. "
               f"Stocks held now have made {inr(op.pnl.sum(), True)}, stocks sold {inr(cl.pnl.sum(), True)}. "
               f"Cash: {inr(e1.cash)} ({e1.cash / e1.equity:.0%}).")
    P = q(f"SELECT * FROM {key}_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{side.lower()} " + ", ".join(g.symbol)
                                                for side, g in P.groupby("side")) + ".")
    stale = op[op.price_date < e1.date]
    if len(stale):
        st.warning("Old price, so the total may be off: " + ", ".join(f"{r.symbol} ({r.price_date})" for r in stale.itertuples()))
    snap = q("SELECT symbol, sys_rank FROM snapshot WHERE date=?", [e1.date])
    op = op.merge(snap, on="symbol", how="left").sort_values("sys_rank", na_position="last")
    op["weight"] = op.value / e1.equity
    for df_ in (op, cl):
        for k in ("invested", "trimmed", "value", "pnl"):
            df_[k] = df_[k].round(0)
    N, R = st.column_config.NumberColumn, lambda t: st.column_config.NumberColumn(t, format="localized")
    cols = {"sys_rank": N("rank today", format="%d"), "sell_below": N("sells below", format="%.2f"), "entry_date": "bought", "entry": N("bought at", format="%.2f"),
            "exit_date": "sold", "ret": N("return", format="percent"), "weight": N("% of portfolio", format="percent"),
            "invested": R("invested (Rs)"), "trimmed": R("trimmed (Rs)"), "pnl": R("profit (Rs)"), "why": "note"}
    st.subheader(f"Holding now ({len(op)})")
    good = q("SELECT symbol FROM snapshot WHERE date=? AND n_fail=0 ORDER BY sys_rank", [e1.date]).symbol
    wait = [s for s in good if s not in set(op.symbol) | set(P.symbol)]
    st.caption(f"{int(e1.n_pass)} stocks pass every rule today. Sells below = a close at or under this price sells the stock." +
               (" Not bought back yet, waiting for a close above the old high: " + ", ".join(wait) + "." if wait and trail else ""))
    table(op[["sys_rank", "symbol", "entry_date", "entry", "exit", "ret", "sell_below", "pnl", "invested", "trimmed", "value",
              "weight", "why"]],
          f"t_{key}_open", hide_index=True, width="stretch", height=35 * (len(op) + 1) + 3,
          column_config={**cols, "exit": N("price now", format="%.2f"), "value": R("value now (Rs)")})
    st.subheader(f"Sold ({len(cl)})")
    if len(cl):
        table(cl.sort_values("exit_date", ascending=False)[
                  ["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "pnl", "invested", "trimmed", "value", "why"]],
              f"t_{key}_sold", hide_index=True, width="stretch",
              column_config={**cols, "exit": N("sold at", format="%.2f"), "value": R("sold for (Rs)"), "why": "why"})
    st.caption("Trimmed = part of a holding sold to pay for a new stock. Profit = value + trimmed - invested.")
    if st.button("Rebuild now", key=f"rebuild_{key}"):
        st.write(nolimit.run())


def cashfund_portfolio(key="cashfund"):
    """Paper portfolio page: the main rules with idle cash in NIFTYBEES (canslim/cashfund.py) or in gold (canslim/pickgold.py)."""
    from canslim import cashfund, pickgold
    gold = key == "pickgold"
    cf, etf = (pickgold, pickgold.GOLD) if gold else (cashfund, cashfund.ETF)
    if not has_table(f"{key}_equity") or (E := q(f"SELECT * FROM {key}_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key=f"rebuild_{key}"):
            st.write(cf.run())
        return
    e1 = E.iloc[-1]
    if gold:
        st.caption("The same stocks and sell rules as the main portfolio, but spare cash sits in GOLDBEES, a gold fund, instead of "
                   "earning nothing. Gold is sold when a stock needs the money. Backtest with the code used here, before tax, 2016 to "
                   "1 Oct 2026: 27.4% a year with the 3-year growth bug fixed and 31.6% with the rules as they run now, worst fall "
                   "-20% (momentum + gold 23.2% and -21%, Nifty 500 with dividends 13.0% and -38%). If gold had made only 8% a year: "
                   "22.6% with the bug fixed. These years have been used for many tests and older years can't be checked, so "
                   "expect less. Built on 2026-12-20, so everything before that is a replay.")
    else:
        st.caption(f"Experiment: the same stocks and sell rules as the main portfolio, but spare cash sits in {etf}, a Nifty 50 "
                   "ETF you can sell any time the market is open. The fund is sold when a stock needs the money. Backtest 2016 to "
                   "Dec 2026: 29.3% a year against 23.2% for the main rules, but a worst fall of -38% against -24%, because the "
                   "money no longer sits out a crash. Built on 2026-12-19, so everything before that is a replay of stored scans.")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left"), "Our picks + gold" if gold else "With fund")
    T, M = q(f"SELECT * FROM {key}_trades"), q(f"SELECT * FROM {key}_moves")
    op, cl = T[T.status == "open"].copy(), T[T.status == "closed"].copy()
    fund_pnl = e1.equity - E.equity.iloc[0] - T.pnl.sum()
    st.caption(f"Since {E.date.iloc[0]}. Market now: {str(e1.market).replace('_', ' ').lower()}. Profit so far: stocks held now "
               f"{inr(op.pnl.sum(), True)}, stocks sold {inr(cl.pnl.sum(), True)}, the fund {inr(fund_pnl, True)}. "
               f"In the fund now: {inr(e1.fund)} ({e1.fund / e1.equity:.0%}). Cash: {inr(e1.cash)}.")
    P = q(f"SELECT * FROM {key}_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{side.lower()} " + ", ".join(g.symbol) for side, g in P.groupby("side")) + ".")
    stale = op[op.price_date < e1.date]
    if len(stale):
        st.warning("Old price, so the total may be off: " + ", ".join(f"{r.symbol} ({r.price_date})" for r in stale.itertuples()))
    op["weight"] = op.value / e1.equity
    for df_ in (op, cl):
        for k in ("invested", "value", "pnl"):
            df_[k] = df_[k].round(0)
    N, R = st.column_config.NumberColumn, lambda t: st.column_config.NumberColumn(t, format="localized")
    cols = {"entry_date": "bought", "entry": N("bought at", format="%.2f"), "exit_date": "sold", "ret": N("return", format="percent"),
            "weight": N("% of portfolio", format="percent"), "invested": R("invested (Rs)"), "pnl": R("profit (Rs)"), "why": "note"}
    st.subheader(f"Stocks held now ({len(op)})")
    table(op.sort_values("pnl", ascending=False)[["symbol", "entry_date", "entry", "exit", "ret", "pnl", "invested", "value", "weight", "why"]],
          f"t_{key}_open", hide_index=True, width="stretch",
          column_config={**cols, "exit": N("price now", format="%.2f"), "value": R("value now (Rs)")})
    st.subheader(f"{etf} bought and sold ({len(M)})")
    st.caption("Prices are the fund's own opening price, with 0.1% cost. Units bought the day before can't pay for a stock yet, so "
               "such a buy waits for the next scan." if gold else
               "Prices here are the fair opening price (last close moved by the Nifty 50's opening gap), with 0.1% cost. The "
               "ETF's first trade of the day is often 1% or more off, so in real life use a limit order, not a market order at "
               "9:15. Units bought the day before can't pay for a stock yet, so such a buy waits for the next scan.")
    M[["units", "amount"]] = M[["units", "amount"]].round(0)
    st.dataframe(M.sort_values("date", ascending=False), hide_index=True, width="stretch",
                 column_config={"price": N(format="%.2f"), "units": R("units"), "amount": R("amount (Rs)")})
    st.subheader(f"Stocks sold ({len(cl)})")
    if len(cl):
        table(cl.sort_values("exit_date", ascending=False)[
                  ["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "pnl", "invested", "value", "why"]],
              f"t_{key}_sold", hide_index=True, width="stretch",
              column_config={**cols, "exit": N("sold at", format="%.2f"), "value": R("sold for (Rs)"), "why": "why"})
    if st.button("Rebuild now", key=f"rebuild_{key}"):
        st.write(cf.run())


def gapfill_portfolio():
    """Paper portfolio page, experiment: the main rules with empty slots filled by earnings gap-ups (canslim/gapfill.py)."""
    from canslim import gapfill as gf
    if not has_table("gapfill_equity") or (E := q("SELECT * FROM gapfill_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key="rebuild_gapfill"):
            st.write(gf.run())
        return
    e1 = E.iloc[-1]
    st.caption("Experiment: the main portfolio's rules, with empty slots filled by earnings gap-ups: stocks that opened 3%+ and "
               "closed 7%+ higher on 3x normal volume right after their results. CAN SLIM stocks come first and take the slot "
               "back when they need it. A gap-up is sold after a close 8% below the buy price or 25% below its high. Backtest "
               "2016 to 18 Dec 2026, with the 3-year growth rule corrected: 29.5% a year against 17.7% for the main rules, worst fall "
               "-25% against -24%. From 1 January to 18 December 2026: +10.8% against +6.3%. The portfolio below still uses "
               "the uncorrected growth rule. Built on 2026-12-19, so everything before "
               "that is a replay that assumes each gap-up was spotted the same evening.")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left"), "With gap-ups")
    T = q("SELECT * FROM gapfill_trades")
    op, cl = T[T.status == "open"].copy(), T[T.status == "closed"].copy()
    by = T.groupby("bought_as").pnl.sum()
    st.caption(f"Since {E.date.iloc[0]}. Market now: {str(e1.market).replace('_', ' ').lower()}. Profit so far: CAN SLIM stocks "
               f"{inr(by.get('CAN SLIM', 0), True)}, gap-ups {inr(by.get('gap-up', 0), True)} "
               f"({int((T.bought_as == 'gap-up').sum())} bought). Cash: {inr(e1.cash)} ({e1.cash / e1.equity:.0%}).")
    P = q("SELECT * FROM gapfill_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{side.lower()} " + ", ".join(g.symbol) for side, g in P.groupby("side")) + ".")
    stale = op[op.price_date < e1.date]
    if len(stale):
        st.warning("Old price, so the total may be off: " + ", ".join(f"{r.symbol} ({r.price_date})" for r in stale.itertuples()))
    op["weight"] = op.value / e1.equity
    for df_ in (op, cl):
        for k in ("invested", "value", "pnl"):
            df_[k] = df_[k].round(0)
    N, R = st.column_config.NumberColumn, lambda t: st.column_config.NumberColumn(t, format="localized")
    cols = {"bought_as": "bought as", "kind": "now held as", "entry_date": "bought", "entry": N("bought at", format="%.2f"),
            "exit_date": "sold", "ret": N("return", format="percent"), "weight": N("% of portfolio", format="percent"),
            "invested": R("invested (Rs)"), "pnl": R("profit (Rs)"), "why": "note"}
    st.subheader(f"Stocks held now ({len(op)})")
    table(op.sort_values("pnl", ascending=False)[["symbol", "bought_as", "kind", "entry_date", "entry", "exit", "ret", "pnl",
                                                  "invested", "value", "weight", "why"]],
          "t_gapfill_open", hide_index=True, width="stretch",
          column_config={**cols, "exit": N("price now", format="%.2f"), "value": R("value now (Rs)")})
    st.subheader(f"Stocks sold ({len(cl)})")
    if len(cl):
        table(cl.sort_values("exit_date", ascending=False)[["symbol", "bought_as", "entry_date", "entry", "exit_date", "exit",
                                                            "ret", "pnl", "invested", "value", "why"]],
              "t_gapfill_sold", hide_index=True, width="stretch",
              column_config={**cols, "exit": N("sold at", format="%.2f"), "value": R("sold for (Rs)"), "why": "why"})
    G = q("SELECT * FROM gap_signals ORDER BY date DESC, rs DESC")
    with st.expander(f"Every gap-up found ({len(G)})"):
        first = T[T.bought_as == "gap-up"].groupby("symbol").signal_date.apply(set).to_dict()
        G["result"] = ["found too late, not bought" if r.found != r.date else "bought" if r.date in first.get(r.symbol, ())
                       else "not bought" for r in G.itertuples()]
        st.caption("Not bought = no empty slot, already held, sold less than 10 scans earlier, 3 from the same industry, or waiting "
                   "for the next open. Found too late = the results reached the scan after the day of the jump.")
        table(G[["date", "symbol", "day_gain", "volume_x", "rs", "industry", "result"]], "t_gapfill_sig", hide_index=True,
              width="stretch", column_config={"day_gain": N("rise that day", format="percent"),
                                              "volume_x": N("volume (x normal)", format="%.1f"), "rs": N("RS", format="%.0f")})
    if st.button("Rebuild now", key="rebuild_gapfill"):
        st.write(gf.run())


def upgrades_portfolio():
    """Paper portfolio page: half rating upgrades, half momentum + gold (canslim/upgrades.py)."""
    from canslim import upgrades as up
    if not has_table("upgrades_equity") or (E := q("SELECT * FROM upgrades_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key="rebuild_upgrades"):
            st.write(up.run())
        return
    e1 = E.iloc[-1]
    st.caption("A separate system, not CAN SLIM. Half the money buys companies whose credit rating was just upgraded (next open, 5% of "
               "this half each, at most 20, held about a year, idle money in GOLDBEES). The other half is the Momentum + gold "
               "portfolio. Backtest with the code used here: 2016 to 1 Oct 2026 21.7% a year, worst fall -24% (Nifty 500 with "
               "dividends: 13.0% and -38%). 2012 to 2015, years not used to choose the upgrade rule: 21.0% a year against 18.4%, but "
               "a deeper worst fall, -21% against -16%, so it missed the pass mark set beforehand. **The upgrade idea has since failed a "
               "bigger test:** 964 upgrades that were hidden in PDFs made 10.0% a year against 13.5% for the Nifty 500 and beat only "
               "14 of 100 random portfolios. Don't rely on it. Built on 2026-12-20, so everything before that is a replay, as if the "
               "upgrades half had been running for a year on 30 Sep.")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left").ffill(), "Rating upgrades mix",
                "CAN SLIM (main)")
    half = up.CAPITAL / 2
    st.caption(f"Since {E.date.iloc[0]}, data to {e1.date}. Now: upgrade stocks {inr(e1.stocks)} ({e1.stocks / e1.equity:.0%}), idle money "
               f"in gold {inr(e1.gold)} ({e1.gold / e1.equity:.0%}), Momentum + gold {inr(e1.momgold)} ({e1.momgold / e1.equity:.0%}). "
               f"The halves started at {inr(half)} each and are set back to equal every month.")
    P = q("SELECT * FROM upgrades_pending")
    if len(P):
        st.info("At the next open: " + "; ".join(f"{side.lower()} " + ", ".join(g.symbol) for side, g in P.groupby("side")) + ".")
    T = q("SELECT * FROM upgrades_trades")
    op, cl = T[T.status == "open"], T[T.status == "closed"]
    N = st.column_config.NumberColumn
    cols = {"entry_date": "bought", "entry": N("bought at", format="%.2f"), "exit_date": "sold", "ret": N("return", format="percent"),
            "weight": N("% of portfolio", format="percent"), "sessions": N("sessions held", format="%d")}
    st.subheader(f"Upgrade stocks held now ({len(op)})")
    st.caption(f"Each is sold after {up.HOLD} sessions. The stocks of the other half are on the Momentum + gold page.")
    table(op.sort_values("ret", ascending=False)[["symbol", "entry_date", "entry", "exit", "ret", "weight", "sessions"]],
          "t_upgrades_open", hide_index=True, width="stretch", column_config={**cols, "exit": N("price now", format="%.2f")})
    st.subheader(f"Upgrade stocks sold ({len(cl)})")
    if len(cl):
        table(cl.sort_values("exit_date", ascending=False)[["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "sessions"]],
              "t_upgrades_sold", hide_index=True, width="stretch", column_config={**cols, "exit": N("sold at", format="%.2f")})
    G = q("SELECT * FROM upgrade_signals ORDER BY date DESC")
    with st.expander(f"Every upgrade found ({len(G)})"):
        G["tradable"] = ["yes" if x else "no, too thinly traded or under Rs 20" for x in G.ok]
        table(G[["date", "symbol", "filed", "found", "tradable", "txt"]], "t_upgrades_sig", hide_index=True, width="stretch",
              column_config={"txt": "what the filing said"})
    if st.button("Rebuild now", key="rebuild_upgrades"):
        st.write(up.run())


def threeway_portfolio():
    """Paper portfolio page: a third each in momentum stocks, gold and US technology (canslim/threeway.py)."""
    from canslim import threeway as tw
    if not has_table("threeway_equity") or (E := q("SELECT * FROM threeway_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key="rebuild_threeway"):
            st.write(tw.run())
        return
    e1 = E.iloc[-1]
    st.caption("A separate system, not CAN SLIM. A third of the money follows the 20 momentum stocks of the Momentum + gold page, a "
               "third is in GOLDBEES and a third is in QQQ, the US fund of the 100 largest Nasdaq companies. Set back to a third each "
               "once a month. Backtest with the code used here, before tax: 2016 to 1 Oct 2026 22.5% a year, worst fall -22% (Nifty 500 "
               "with dividends: 13.0% and -38%). 2006 to 2015: 15.3% and -41% (12.0% and -64%). Gold and US technology are known "
               "winners of these years; if both had made only 8% a year, the system would have made about 15% and 12%. Built on "
               "2026-12-20, so everything before that is a replay.")
    st.caption("QQQ is bought in the US through an overseas account. The Nasdaq fund on the NSE, MON100, holds the same stocks, but "
               "on 17 Dec 2026 it cost about 23% more than it holds (estimate). Check that gap before buying it.")
    performance(E.merge(q("SELECT date, equity AS main FROM paper_equity"), on="date", how="left").ffill(), "Three-way mix",
                "CAN SLIM (main)")
    st.caption(f"Since {E.date.iloc[0]}, data to {e1.date}. Now: stocks {inr(e1.stocks)} ({e1.stocks / e1.equity:.0%}), gold "
               f"{inr(e1.gold)} ({e1.gold / e1.equity:.0%}), US fund {inr(e1.us)} ({e1.us / e1.equity:.0%}). The stocks and the next "
               "trades are on the Momentum + gold page.")
    V = q("SELECT * FROM threeway_moves ORDER BY date DESC")
    st.subheader(f"US fund bought and sold ({len(V)})")
    V["amount"] = V.amount.round(0)
    N = st.column_config.NumberColumn
    st.dataframe(V, hide_index=True, width="stretch",
                 column_config={"price": N("price (Rs)", format="localized"), "units": N(format="%.2f"), "amount": N("amount (Rs)", format="localized")})
    if st.button("Rebuild now", key="rebuild_threeway"):
        st.write(tw.run())


def momgold_portfolio():
    """Paper portfolio page: the system that is not CAN SLIM, half momentum stocks and half gold (canslim/momgold.py)."""
    from canslim import momgold as mg
    if not has_table("momgold_equity") or (E := q("SELECT * FROM momgold_equity ORDER BY date")).empty:
        st.info("Not built yet. It's built by the daily run (or press Rebuild now).")
        if st.button("Rebuild now", key="rebuild_momgold"):
            st.write(mg.run())
        return
    e1 = E.iloc[-1]
    st.caption("A separate system, not CAN SLIM. Half the money is in the 20 strongest of the 300 most traded stocks (6- and "
               "12-month rise, steadier climbs rank higher) and half is in GOLDBEES, a gold fund. It's checked once a month, on the "
               "first trading day, and trades at the next open. A stock is sold when it drops out of the top 40. There is no "
               "stop-loss. Backtest with the code used here: 2016 to 1 Oct 2026 21.5% a year, worst fall -22%. 2006 to 2015, years "
               "not used to choose it: 14.6% a year, worst fall -47% (Nifty 500 with dividends: 12.0% and -64%). Built on "
               "2026-12-20, so everything before that is a replay.")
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
    st.subheader(f"Stocks sold ({len(cl)})")
    if len(cl):
        table(cl.sort_values("exit_date", ascending=False)[["symbol", "entry_date", "entry", "exit_date", "exit", "ret", "pnl", "invested"]],
              "t_momgold_sold", hide_index=True, width="stretch", column_config={**cols, "exit": N("sold at", format="%.2f")})
    G = q("SELECT * FROM momgold_picks WHERE date=(SELECT MAX(date) FROM momgold_picks) ORDER BY rank")
    with st.expander(f"The latest monthly ranking ({G.date.iloc[0] if len(G) else 'none'})"):
        st.caption("New stocks come from the top. A stock already held stays while it's anywhere in this list of 40.")
        table(G[["rank", "symbol", "ret6", "ret12"]], "t_momgold_rank", hide_index=True, width="stretch",
              column_config={"ret6": N("6-month rise (last month left out)", format="percent"),
                             "ret12": N("12-month rise (last month left out)", format="percent")})
    if st.button("Rebuild now", key="rebuild_momgold"):
        st.write(mg.run())


# ------------------------------------------------------------------ Today
if page == "Today":
    if not dates:
        st.warning("No scans in the database yet. Run the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", dates)
    mk = q("SELECT state FROM market WHERE date=?", [d])
    state = mk.state.iloc[0] if len(mk) else "?"
    if state in ("CONFIRMED_UPTREND", "UPTREND_UNDER_PRESSURE"):
        st.success(f"Market: {state} — new buys allowed")
    else:
        st.error(f"Market: {state} — the system makes NO new buys. Lists are for watching.")
    prev = q("SELECT MAX(date) d FROM picks WHERE list='canslim' AND date<?", [d]).d.iloc[0]
    cs = q("SELECT rank, symbol, close, rs, industry FROM picks WHERE date=? AND list='canslim' ORDER BY rank", [d])
    if prev:
        before = set(q("SELECT symbol FROM picks WHERE date=? AND list='canslim'", [prev]).symbol)
        cs["new?"] = ["" if s in before else "NEW" for s in cs.symbol]
        dropped = sorted(before - set(cs.symbol))
    from canslim.autobrief import brief_info
    bi = {s: brief_info(s) for s in cs.symbol}
    cs["brief"] = [f"{bi[s][1]}/5 ({bi[s][2]}/24) {bi[s][0]}" if bi[s][1] else "—" for s in cs.symbol]
    cs["volume surge"] = [volume_surge_text(s, d) for s in cs.symbol]
    st.subheader(f"CAN SLIM — {len(cs)} pass every rule")
    st.caption("volume surge = the biggest up-day in the last 20 sessions as a multiple of normal volume (shown when 2x "
               "or more). Information only: as a buy rule it failed its test (Insights, 14 Nov 2026).")
    st.caption("brief = suggested conviction from the research brief (Research page), checklist total, brief date. "
               "Briefs for new names are written automatically after the evening scan.")
    table(cs, "t_cs", hide_index=True, width="stretch",
                 column_config={"rs": st.column_config.NumberColumn(format="%.0f")})
    if prev and dropped:
        st.caption(f"Dropped since {prev}: " + ", ".join(dropped))
        chips(dropped, "c_dropped", "Chart a dropped stock")
    a, b = st.columns(2)
    with a:
        st.subheader("Emerging / turnaround (higher risk)")
        table(q("SELECT rank, symbol, close, rs, industry, note FROM picks WHERE date=? AND list='emerging' "
                "ORDER BY rank", [d]), "t_em", hide_index=True, width="stretch")
    with b:
        st.subheader("Earnings monitor (price confirming)")
        table(q("SELECT symbol, close, rs, industry, note FROM picks WHERE date=? AND list='earnings' "
                "ORDER BY rs DESC", [d]), "t_earn", hide_index=True, width="stretch")
    st.caption("Full report with bases and buy points: data/reports/latest.html")

# ------------------------------------------------------------------ Holdings
elif page == "Holdings":
    st.title("Holdings")
    with st.expander("How the light works", expanded=False):
        st.markdown(holdings.__doc__)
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

    st.subheader("Add a holding")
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

# ------------------------------------------------------------------ Insights
elif page == "Insights":
    from pathlib import Path
    st.title("Market insights")
    st.caption("What the research on NSE history found. Newest first. Each finding comes from a test in the "
               "project (script named under Source); 'Adopted' means the rule is now part of the system.")
    folder = Path(__file__).resolve().parent / "data" / "research" / "insights"
    items = []
    for f in sorted(folder.glob("*.md"), reverse=True):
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
    badge = {"Adopted": "🟢 Adopted", "Rejected": "🔴 Rejected", "Not adopted": "🟠 Not adopted",
             "Research only": "🔵 Research only"}
    a, b, c_ = st.columns([2, 2, 3])
    tags = a.multiselect("Topic", sorted({t for it in items for t in it["tags"]}))
    stats = b.multiselect("Status", sorted({it.get("status", "") for it in items}))
    find = c_.text_input("Search")
    shown = [it for it in items
             if (not tags or set(tags) & set(it["tags"])) and (not stats or it.get("status") in stats)
             and (not find or find.lower() in (it.get("title", "") + it["body"]).lower())]
    st.subheader("Key takeaways")
    for it in shown:
        st.markdown(f"- **{it.get('title', '')}** — {it.get('takeaway', '')}")
    st.divider()
    for it in shown:
        with st.expander(f"{it.get('date', '')} · {it.get('title', '')}  ·  "
                         f"{badge.get(it.get('status', ''), it.get('status', ''))}"):
            st.markdown(f"**Takeaway:** {it.get('takeaway', '')}")
            st.markdown(it["body"])
            chips(stockchart.mentioned(it["body"], known_symbols()), f"c_ins_{it.get('date', '')}_{it.get('title', '')}")
            st.caption(f"Topics: {', '.join(it['tags'])}  ·  Source: {it.get('source', '')}")

# ------------------------------------------------------------------ Other frameworks
elif page == "Past picks":
    st.title("Past picks — the list every week since 2016")
    st.caption("The CAN SLIM top-10 list as it would have looked each week, rebuilt with today's rules from data known "
               "on that date (NSE-checked result dates), ranked by RS with at most 3 per industry. Only stocks still "
               "listed today; weekly, so a stock that qualified for a few days between two weeks can be missed. "
               "Rebuilt by: python -m canslim.pastpicks")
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

elif page == "Earnings gap-up":
    from canslim import epgap
    st.title("Earnings gap-up")
    st.caption("Liquid stocks that gapped up on their quarterly results in the last 5 sessions: open 3%+ above the "
               "previous close, close 7%+ up, volume 3x+ normal, on the result day or the session after. "
               "Information only - building a live record before any money follows it. Research only.")
    st.info("Backtest (17 Nov 2026). As its own 10-stock portfolio (8% stop, 25% trail): 24.6%/yr in 2016-22, Sharpe "
            "1.01, worst drop -25.5%. Filling CAN SLIM's idle slots with these stocks (they give up their slot when "
            "CAN SLIM needs it, and become CAN SLIM holdings when they qualify): 36.1%/yr, Sharpe 1.61, worst drop "
            "-22.6% vs 25.6% / 1.34 / -21.1% for CAN SLIM alone; 32-36% in every nearby setting tried; 2023-26 "
            "39-45% vs 34.4% but a deeper worst drop (-18 to -27% vs -14%). Chosen after looking at the data, so the "
            "live record has to confirm it first.")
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

elif page == "On the move":
    st.title("On the move")
    st.caption("Stocks that started beating the market weeks ago and are still at it. Worth a look, not picks: nothing here has "
               "passed the system's profit rules unless the last column says so. Prices only, every stock that trades Rs 3 crore "
               "a day. To be listed, a stock has been in its run for 3 weeks to a year, has risen 10%+ more than the Nifty 500 since the "
               "run began, and is above its rising 50-day average. Research only.")
    if not has_table("movers") or (mdates := q("SELECT DISTINCT date FROM movers ORDER BY date DESC").date.tolist()) == []:
        st.info("No list yet. It is made by the daily scan (run_daily.bat).")
        st.stop()
    with st.expander("How good is this list? (tested on 2006 to 2026)"):
        st.markdown("- **As a lookout: good.** Of the stocks that doubled within a year since 2016, it listed 97-99%. At first sight "
                    "they were typically up about 30%, with a further 82% still to come.\n"
                    "- **As a buying list: not good enough.** 27% of the 25 strongest rose 50%+ within six months in 2023-26, against "
                    "18% of all liquid stocks (28% against 20% in 2006-15). That missed the bar set before the test (1.5 times as often in "
                    "both), and in 2023-26 the typical stock here did slightly worse than the typical stock overall.\n"
                    "- So most names here will not become big winners. Use it to decide what to read about next.")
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

elif page == "200-day touch":
    from canslim import ma200
    st.title("200-day touch")
    st.caption("Liquid stocks with a RISING 200-day average whose price came to it (SMA or EMA) in the last "
               f"{ma200.TOUCH_DAYS} sessions — the day's range reached within {ma200.BAND:.0%} of the line. "
               "Separate filter; it does not change the CAN SLIM picks and has NOT been backtested. Research only.")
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

elif page == "Other frameworks":
    import json
    from pathlib import Path
    from canslim import frameworks as fw
    st.title("Other frameworks")
    st.caption("Seven other ways of picking stocks, run every day next to CAN SLIM (canslim/frameworks.py). Each list is "
               "separate; nothing here changes the CAN SLIM picks. Rules are taken from the original sources and were "
               "fixed before testing. Research only.")
    fdates = q("SELECT DISTINCT date FROM picks WHERE list LIKE 'fw_%' ORDER BY date DESC").date.tolist()
    if not fdates:
        st.info("No framework lists yet. They are made by the daily scan (run_daily.bat).")
        st.stop()
    d = st.selectbox("Scan date", fdates)
    sj = Path(__file__).resolve().parent / "data" / "tune" / "frameworks" / "summary.json"
    summ = json.loads(sj.read_text()) if sj.exists() else None
    if summ:
        bt = pd.DataFrame(summ["results"]).set_index("framework")
        st.subheader("Backtest 2016–2026 (daily checks, 0.3% cost per side)")
        cols = [c for c in ["CAGR %", "Sharpe", "maxDD %", "avg invested %", "CAGR 2016-19", "CAGR 2020-22",
                            "CAGR 2023-26", "corr with CAN SLIM"] if c in bt]
        st.dataframe(bt[cols], use_container_width=True)
        bad = summ.get("lookahead_bad", {})
        st.caption(f"Backtest run {summ.get('run')}. Look-ahead check on {summ.get('lookahead_date')}: "
                   + ("passed — no score changed when future data was removed."
                      if bad and not any(bad.values()) else f"stocks whose score changed: {bad}"))
    with st.expander("Data notes (read before trusting old numbers)"):
        st.markdown(fw.__doc__.split("Data notes (also shown in the app):")[-1])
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

# ------------------------------------------------------------------ Sectors
elif page == "Sectors":
    st.title("Sector radar")
    st.caption("Industries (Screener basic industry) with at least 5 liquid stocks, ranked weekly by the average RS of "
               "their stocks; strength 100 = strongest. Tested 2016–26 (canslim/sectortest.py): the top 20% beat the "
               "bottom 20% by about 4% over the next 3 months; a group usually stays in the top 20% for about 2 months "
               "(15% last 6+ months); groups that drop out lagged the market by 1–5% over the next 3–12 months. "
               "Holdings in a group that dropped out get an amber warning.")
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

# ------------------------------------------------------------------ Research
elif page == "Research":
    import re
    from canslim.docs import COMPANIES
    st.title("Research & conviction")
    st.caption("Claude reads each company's earnings calls, presentations and annual report and answers a 12-question "
               "checklist with cited evidence. You set the conviction; the brief only suggests.")
    have = sorted(p.parent.name for p in COMPANIES.glob("*/brief.md")) if COMPANIES.exists() else []
    fetched = sorted(p.parent.name for p in COMPANIES.glob("*/facts.md")) if COMPANIES.exists() else []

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

    with st.expander("Request a brief for any NSE stock", expanded=not fetched):
        qtok = _queue_token()
        if not qtok:
            st.info("Requests are not set up on this copy of the app yet (the queue token is missing).")
        else:
            with st.form("briefreq", clear_on_submit=True):
                rs = st.selectbox("Stock", sorted(known_symbols()), index=None, placeholder="Type a symbol, e.g. TITAN")
                go = st.form_submit_button("Request brief")
            if go and rs:
                bd = brief_info(rs)[0]
                age = (date.today() - date.fromisoformat(bd)).days if bd else None
                if age is not None and age <= briefreq.FRESH_DAYS:
                    st.info(f"{rs} already has a brief from {bd}. Pick it in the Company list below.")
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

    if not fetched:
        st.info("No research yet. Request a brief above.")
        st.stop()
    sym = st.selectbox("Company", sorted(set(have) | set(fetched)),
                       format_func=lambda s: s + ("" if s in have else "  (documents only, no brief yet)"))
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
    chips([sym] + stockchart.mentioned(brief, known_symbols()), f"c_brief_{sym}", "Chart")
    t1, t2, t3 = st.tabs(["Brief", "Facts", "Sources"])
    with t1:
        st.markdown(brief or "_No brief yet for " + sym + ". Request one above._")
    with t2:
        st.markdown((base / "facts.md").read_text(encoding="utf-8") if (base / "facts.md").exists() else "_none_")
    with t3:
        st.markdown((base / "sources.md").read_text(encoding="utf-8") if (base / "sources.md").exists() else "_none_")
    st.subheader("Set your conviction")
    with st.form("conv", clear_on_submit=True):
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

# ------------------------------------------------------------------ Paper portfolio
elif page == "Paper portfolio":
    from canslim import paper
    st.title("Paper portfolio")
    if st.radio("Portfolio", ["Our system (CAN SLIM)", "Momentum + half gold"], horizontal=True,
                label_visibility="collapsed", key="paper_view") == "Momentum + half gold":
        momgold_portfolio()
        st.stop()
    st.caption("The system trading its own daily lists from the first stored scan, by the backtested rules: "
               "10 slots; sell after 3 failing scans in a row (a rule failed or rank > 30), or at once after a close 8% "
               "below the buy price; buy only in a market uptrend; fills at the next open; 0.3% cost each way; Rs 10 "
               "lakh notional. Scans before 8 Dec 2026 were recalculated after data fixes.")
    if st.button("Rebuild now"):
        st.write(paper.run())
    E = q("SELECT * FROM paper_equity ORDER BY date")
    if E.empty:
        st.info("No paper history yet. It's built by the daily run (or press Rebuild now).")
        st.stop()
    e0, e1 = E.iloc[0], E.iloc[-1]
    performance(E, "System")
    st.caption(f"Since {e0.date}. Market now: {e1.market.replace('_', ' ').lower()}.")
    pend = q("SELECT * FROM paper_pending")
    if len(pend):
        st.subheader("Signals for the next open")
        table(pend, "t_pend", hide_index=True, width="stretch")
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
    st.caption("Total profit = open profit + booked profit, after 0.3% cost on every buy and sale. Open positions "
               "are valued at the last close. Shares are fractional (equal rupee slots), as in the backtest.")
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
        extra, wait = op[~op.symbol.isin(top)], [s for s in top if s not in set(op.symbol)]
        line = f"{len(op) - len(extra)} of {len(op)} are in today's top {len(top)}."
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
    st.subheader(f"Closed trades ({len(cl)})")
    if len(cl):
        a, b, c3 = st.columns(3)
        a.metric("Win rate", f"{(cl.ret > 0).mean():.0%}")
        b.metric("Average trade", pct(cl.ret.mean()))
        c3.metric("Booked profit", inr(real, True))
        table(cl[["symbol", "entry_date", "entry", "exit_date", "exit", "shares", "invested", "proceeds", "pnl",
                  "ret", "why"]].sort_values("exit_date", ascending=False), "t_cl", hide_index=True, width="stretch",
              column_config=money)

# ------------------------------------------------------------------ Watching
elif page == "Watching":
    st.title("Sold, still watching")
    st.caption("Every stock that left the CAN SLIM list or was sold by the paper portfolio in the last 24 months, "
               "so a later comeback isn't missed. QUALIFIES AGAIN = passes every rule and ranks <= 30 today: the "
               "system would buy it back in an uptrend. Use the Stock page to look closer.")
    W = q("SELECT * FROM watching ORDER BY CASE status WHEN 'QUALIFIES AGAIN' THEN 0 WHEN '1 rule away' THEN 1 "
          "ELSE 2 END, rs DESC")
    if W.empty:
        st.info("Nothing yet.")
    else:
        table(W.drop(columns=["as_of"]), "t_watch", hide_index=True, width="stretch",
                     column_config={"since_left": st.column_config.NumberColumn(format="percent"),
                                    "rs": st.column_config.NumberColumn(format="%.0f")})
        st.caption(f"As of {W.as_of.iloc[0]}.")

# ------------------------------------------------------------------ Stock
elif page == "Stock":
    st.title("Stock lookup")
    sym = st.text_input("NSE symbol", value="CUPID").strip().upper()
    px = holdings.closes(sym)
    if px.empty:
        st.warning("No price file for that symbol.")
        st.stop()
    chips([sym], f"c_stock_{sym}", "Open in the chart panel (signals, base, RS line, volume, results)")
    years = st.slider("Years of chart", 1, 10, 2)
    p = px.loc[px.index[-1] - pd.DateOffset(years=years):]
    ch = pd.DataFrame({"close": p, "50-day": px.rolling(50).mean().reindex(p.index),
                       "200-day": px.rolling(200).mean().reindex(p.index)})
    st.line_chart(ch)
    snap = q("SELECT * FROM snapshot WHERE symbol=? ORDER BY date DESC", [sym])
    if len(snap):
        r = snap.iloc[0]
        a, b, c_, d_ = st.columns(4)
        a.metric("RS", f"{r.rs:.0f}" if pd.notna(r.rs) else "–")
        b.metric("System rank", f"{int(r.sys_rank)}" if pd.notna(r.sys_rank) else "not passing")
        c_.metric("Qtr profit growth", f"{r.np_yoy:.0f}%" if pd.notna(r.np_yoy) else "–")
        d_.metric("ROE", f"{r.roe:.0f}%" if pd.notna(r.roe) else "–")
        st.markdown(f"**Fails today:** {r.failed or 'nothing — passes every rule'}")
        st.caption("Daily snapshot history")
        st.dataframe(snap[["date", "close", "rs", "sys_rank", "n_fail", "failed", "np_yoy", "sales_yoy", "roe"]],
                     hide_index=True, width="stretch")
    else:
        st.info("Not in the system's universe on any stored day (no fundamentals or too illiquid).")
    lists = q("SELECT date, list, rank FROM picks WHERE symbol=? ORDER BY date DESC", [sym])
    st.caption("Days on a list")
    st.dataframe(lists, hide_index=True, width="stretch") if len(lists) else st.write("Never listed.")

# ------------------------------------------------------------------ Journal
elif page == "Journal":
    st.title("Decision journal")
    j = q("SELECT d.id, d.date, d.symbol, d.action, d.light, d.price, d.reason FROM decisions d ORDER BY d.date DESC, d.id DESC")
    if j.empty:
        st.info("No decisions yet. Every buy, hold, sell and note you log on the Holdings page lands here.")
        st.stop()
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
