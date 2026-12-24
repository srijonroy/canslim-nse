"""Inline SVG charts with hover for the grid report. Colours are roles (CSS variables), so light and dark both work."""
import json
import math

W_, H_ = 860, 340
CSS = """
:root{color-scheme:light;--bg:#f7f7f5;--card:#fff;--ink:#191919;--ink2:#5f5f5f;--line:#e4e4e1;--s1:#257de0;--s2:#f47230;--s3:#00b894;--mut:#b9b9b4;--neg:#ec4647;--good:#0aac23;--bad:#dc3c3d;--tint:#eef4fd}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111;--card:#191919;--ink:#efefef;--ink2:#a5a5a5;--line:#2e2e2e;--s1:#338ced;--s2:#e76624;--s3:#00a888;--mut:#6b6b6b;--neg:#eb6263;--good:#0aac23;--bad:#dc3c3d;--tint:#16263b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,"Segoe UI",sans-serif}
main{max-width:920px;margin:0 auto;padding:36px 20px 80px}h1{font-size:30px;line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}h2{font-size:21px;margin:44px 0 8px}
p{margin:8px 0 12px;max-width:72ch}.sub{color:var(--ink2);margin-bottom:22px}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px 20px;margin:16px 0}
.verdict{border-left:4px solid var(--s1)}.verdict p{margin:6px 0}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:18px 0}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.tile .l{font-size:13px;color:var(--ink2)}.tile .v{font-size:25px;font-weight:600}.tile .d{font-size:13px;color:var(--ink2)}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{font-weight:600;color:var(--ink2);font-size:13px}th:first-child,td:first-child{text-align:left}td.t,th.t{text-align:left;white-space:normal}tr.b td{font-weight:600;background:var(--tint)}
details{margin:12px 0}summary{cursor:pointer;color:var(--ink2)}figure{margin:16px 0;position:relative}figcaption{font-weight:600;margin-bottom:2px}figcaption span{display:block;font-weight:400;color:var(--ink2);font-size:14px}
svg{display:block;width:100%;height:auto;overflow:visible}svg text{font:12px system-ui,"Segoe UI",sans-serif;fill:var(--ink2)}svg .lab{fill:var(--ink);font-weight:600}
.legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;color:var(--ink2);margin:6px 0}.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.tip{position:absolute;pointer-events:none;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:7px 10px;font-size:13px;box-shadow:0 4px 14px rgba(0,0,0,.14);display:none;white-space:nowrap;z-index:3}
"""
JS = """
document.querySelectorAll('figure[data-k]').forEach(f=>{const t=f.querySelector('.tip'),s=f.querySelector('svg'),put=(e,h)=>{t.innerHTML=h;t.style.display='block';const r=f.getBoundingClientRect();
let x=e.clientX-r.left+14,y=e.clientY-r.top-10;if(x+t.offsetWidth>r.width)x-=t.offsetWidth+28;t.style.left=x+'px';t.style.top=y+'px'};
if(f.dataset.k==='line'){const D=JSON.parse(f.querySelector('script').textContent),c=s.querySelector('.cross');s.addEventListener('pointermove',e=>{const b=s.getBoundingClientRect(),u=(e.clientX-b.left)/b.width*D.w;
let i=Math.round((u-D.x0)/(D.x1-D.x0)*(D.d.length-1));i=Math.max(0,Math.min(D.d.length-1,i));const x=D.x0+(D.x1-D.x0)*i/(D.d.length-1);c.setAttribute('x1',x);c.setAttribute('x2',x);c.style.display='';
put(e,'<b>'+D.d[i]+'</b><br>'+D.s.map(q=>q.n+': '+q.f[i]).join('<br>'))});s.addEventListener('pointerleave',()=>{t.style.display='none';c.style.display='none'})}
else s.querySelectorAll('[data-t]').forEach(m=>{m.addEventListener('pointermove',e=>put(e,m.dataset.t));m.addEventListener('pointerleave',()=>t.style.display='none')})});
"""


def fig(kind, title, sub, svg, legend=(), extra=""):
    lg = "".join(f'<span><i style="background:var(--{c})"></i>{n}</span>' for n, c in legend)
    return (f'<figure data-k="{kind}"><figcaption>{title}<span>{sub}</span></figcaption>' + (f'<div class="legend">{lg}</div>' if lg else "") + svg + '<div class="tip"></div>' + extra + "</figure>")


def lines(title, sub, dates, series, fmt, ticks):
    """series: [(name, colour role, values)], log scale."""
    x0, x1, y0, y1 = 56, W_ - 120, H_ - 28, 10
    lo, hi = math.log(ticks[0] * .85), math.log(max(max(v) for _, _, v in series) * 1.05)
    X, Y = lambda i: x0 + (x1 - x0) * i / (len(dates) - 1), lambda v: y0 + (y1 - y0) * (math.log(v) - lo) / (hi - lo)
    o = [f'<svg viewBox="0 0 {W_} {H_}" role="img" aria-label="{title}">']
    o += [f'<line x1="{x0}" x2="{x1}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="var(--line)"/><text x="{x0 - 8}" y="{Y(t) + 4:.1f}" text-anchor="end">{fmt(t)}</text>' for t in ticks if math.log(t) < hi]
    last = None
    for i, d in enumerate(dates):
        if d[:4] != last and i and int(d[:4]) % 2 == 0:
            o.append(f'<text x="{X(i):.1f}" y="{H_ - 8}" text-anchor="middle">{d[:4]}</text>')
        last = d[:4]
    ends = sorted(((Y(v[-1]), n, v[-1], c) for n, c, v in series))
    py = -99
    for n, c, v in series:
        o.append(f'<polyline fill="none" stroke="var(--{c})" stroke-width="2" stroke-linejoin="round" points="' + " ".join(f"{X(i):.1f},{Y(a):.1f}" for i, a in enumerate(v)) + '"/>')
    for y, n, v, c in ends:
        t = max(y, py + 15)
        py = t
        o.append(f'<circle cx="{x1}" cy="{y:.1f}" r="4" fill="var(--{c})" stroke="var(--card)" stroke-width="2"/><rect x="{x1 + 12}" y="{t - 4:.1f}" width="9" height="9" rx="2" fill="var(--{c})"/><text class="lab" x="{x1 + 26}" y="{t + 4:.1f}">{fmt(v)}</text>')
    o.append(f'<line class="cross" y1="{y1}" y2="{y0}" stroke="var(--mut)" style="display:none"/></svg>')
    data = json.dumps({"w": W_, "x0": x0, "x1": x1, "d": dates, "s": [{"n": n, "f": [fmt(a) for a in v]} for n, _, v in series]})
    return fig("line", title, sub, "".join(o), [(n, c) for n, c, _ in series], f'<script type="application/json">{data}</script>')


def scatter(title, sub, pts, marks, xl, yl, legend):
    """pts: [(x, y)] in grey-blue; marks: [(x, y, name, colour role)]"""
    x0, x1, y0, y1 = 56, W_ - 20, H_ + 60 - 44, 10
    xs, ys = [p[0] for p in pts] + [m[0] for m in marks], [p[1] for p in pts] + [m[1] for m in marks]
    st = lambda a, b: next(s for s in (5, 10, 20) if (b - a) / s <= 9)
    ax = lambda v: (math.floor(min(v) / 10) * 10, math.ceil(max(v) / 10) * 10)
    (a, b), (c, d) = ax(xs), ax(ys)
    X, Y = lambda v: x0 + (x1 - x0) * (v - a) / (b - a), lambda v: y0 + (y1 - y0) * (v - c) / (d - c)
    o = [f'<svg viewBox="0 0 {W_} {H_ + 60}" role="img" aria-label="{title}">']
    s = st(c, d)
    o += [f'<line x1="{x0}" x2="{x1}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="var(--line)"/><text x="{x0 - 8}" y="{Y(t) + 4:.1f}" text-anchor="end">{t:.0f}%</text>' for t in range(int(c), int(d) + 1, s)]
    s = st(a, b)
    o += [f'<text x="{X(t):.1f}" y="{y0 + 18}" text-anchor="middle">{t:.0f}%</text>' for t in range(int(a), int(b) + 1, s)]
    o += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="2" fill="var(--mut)" fill-opacity=".55"/>' for x, y in pts]
    o += [f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="7" fill="var(--{k})" stroke="var(--card)" stroke-width="2" data-t="{n}<br>{xl}: {x:.1f}%<br>{yl}: {y:.1f}%"/>' for x, y, n, k in marks]
    o.append(f'<text x="{(x0 + x1) / 2}" y="{y0 + 38}" text-anchor="middle">{xl}, % a year</text><text transform="translate(12 {(y0 + y1) / 2}) rotate(-90)" text-anchor="middle">{yl}, % a year</text></svg>')
    return fig("dot", title, sub, "".join(o), legend)


def columns(title, sub, cats, series):
    """grouped columns, % values. series: [(name, colour role, values)]"""
    x0, x1, y0, y1 = 48, W_ - 10, H_ - 30, 12
    v = [a for _, _, q in series for a in q] + [0]
    lo, hi = math.floor(min(v) / 20) * 20, math.ceil(max(v) / 20) * 20
    Y = lambda a: y0 + (y1 - y0) * (a - lo) / (hi - lo)
    bw, band = 22, (x1 - x0) / len(cats)
    o = [f'<svg viewBox="0 0 {W_} {H_}" role="img" aria-label="{title}">']
    step = 20 if hi - lo <= 160 else 50
    o += [f'<line x1="{x0}" x2="{x1}" y1="{Y(t):.1f}" y2="{Y(t):.1f}" stroke="var(--{"mut" if t == 0 else "line"})"/><text x="{x0 - 8}" y="{Y(t) + 4:.1f}" text-anchor="end">{t}%</text>' for t in range(lo, hi + 1, step)]
    for i, c in enumerate(cats):
        m = x0 + band * (i + .5)
        o.append(f'<text x="{m:.1f}" y="{H_ - 8}" text-anchor="middle">{c}</text>')
        tip = f"<b>{c}</b><br>" + "<br>".join(f"{n}: {q[i]:+.1f}%" for n, _, q in series)
        for k, (n, col, q) in enumerate(series):
            x, a, b, h = m + (k - len(series) / 2) * (bw + 2) + 1, Y(max(q[i], 0)), Y(min(q[i], 0)), 0
            r = min(4, abs(b - a))
            d = (f"M{x:.1f},{b:.1f}V{a + r:.1f}q0,-{r} {r},-{r}h{bw - 2 * r}q{r},0 {r},{r}V{b:.1f}z" if q[i] >= 0 else f"M{x:.1f},{a:.1f}V{b - r:.1f}q0,{r} {r},{r}h{bw - 2 * r}q{r},0 {r},-{r}V{a:.1f}z")
            o.append(f'<path d="{d}" fill="var(--{col})"/>')
        o.append(f'<rect x="{m - band / 2:.1f}" y="{y1}" width="{band:.1f}" height="{y0 - y1}" fill="transparent" data-t="{tip}"/>')
    return fig("bar", title, sub, "".join(o) + "</svg>", [(n, c) for n, c, _ in series])


def bars(title, sub, rows, unit=" pts"):
    """horizontal bars around zero: [(label, value, tooltip)]"""
    h, x0, x1 = 26, 330, W_ - 60
    lo, hi = min(0, min(r[1] for r in rows)), max(0, max(r[1] for r in rows))
    X = lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)
    o = [f'<svg viewBox="0 0 {W_} {h * len(rows) + 6}" role="img" aria-label="{title}">', f'<line x1="{X(0):.1f}" x2="{X(0):.1f}" y1="0" y2="{h * len(rows)}" stroke="var(--mut)"/>']
    for i, (n, v, t) in enumerate(rows):
        a, b, y = min(X(0), X(v)), max(X(0), X(v)), i * h + 5
        r = min(4, b - a)
        d = f"M{a:.1f},{y}h{b - a - r:.1f}q{r},0 {r},{r}v{16 - 2 * r}q0,{r} -{r},{r}H{a:.1f}z" if v >= 0 else f"M{b:.1f},{y}H{a + r:.1f}q-{r},0 -{r},{r}v{16 - 2 * r}q0,{r} {r},{r}H{b:.1f}z"
        o.append(f'<text x="8" y="{y + 12}" style="fill:var(--ink)">{n}</text><path d="{d}" fill="var(--{"s1" if v >= 0 else "neg"})"/>'
                 f'<text x="{(b + 6) if v >= 0 else (a - 6):.1f}" y="{y + 12}" text-anchor="{"start" if v >= 0 else "end"}">{v:+.1f}{unit}</text><rect x="0" y="{i * h}" width="{W_}" height="{h}" fill="transparent" data-t="{t}"/>')
    return fig("bar", title, sub, "".join(o) + "</svg>")


def table(head, rows, bold=(), text=()):
    c = lambda j: ' class="t"' if j in text else ""
    return ('<div class="wrap"><table><tr>' + "".join(f"<th{c(j)}>{x}</th>" for j, x in enumerate(head)) + "</tr>"
            + "".join(f'<tr{" class=b" if i in bold else ""}>' + "".join(f"<td{c(j)}>{x}</td>" for j, x in enumerate(r)) + "</tr>" for i, r in enumerate(rows)) + "</table></div>")
