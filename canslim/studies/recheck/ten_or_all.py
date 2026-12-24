"""Our system with at most 10 stocks against every stock on the list, live code (paper.simulate) on the checked data. A question, not a search for a rule.
usage: python ten_or_all.py LIVE.pkl PARTS.npz MKTDIR"""
import contextlib
import io

with contextlib.redirect_stdout(io.StringIO()):
    from strong_gaps_live import C, D, L, O, at, cagr, days, dd, key, market, np, passing, pd
from canslim import paper

dates = list(passing)
snaps = {d: pd.DataFrame({"sys_rank": range(1, len(x) + 1), "n_fail": 0, "industry": [int(D["ind"][s]) if D["ind"][s] >= 0 else None for s in x]}, index=x) for d, x in passing.items()}


def go(start="2016-01-01", **k):
    held = {}

    def closes(s, d):
        held.setdefault(d, set()).add(s)
        return float(C[at[d], s])

    def opens(s, prev):
        i = at[prev] + 1
        while i < len(days) and not (O[i, s] > 0):
            i += 1
        if i >= len(days) or L.G["down" if s in held.get(prev, ()) else "up"][i, s]:
            return None
        return days[i], float(O[i, s])
    r = paper.simulate([d for d in dates if d >= start], market, snaps.get, passing, opens, closes, **k)
    T = pd.DataFrame(r["trades"])
    T["days"] = (pd.to_datetime(T.exit_date).fillna(pd.Timestamp(dates[-1])) - pd.to_datetime(T.entry_date)).dt.days.clip(lower=1)
    return pd.DataFrame(r["eq"]).assign(date=lambda x: pd.to_datetime(x.date)).set_index("date"), T


def fixed(T):
    """Rs 1 lakh in every buy: profit, money in use on average, profit a year on that money."""
    years = (pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days / 365.25
    use = T.days.sum() / 365.25 / years
    return f"buys {len(T):5} | profit Rs {T.ret.sum():6.1f} lakh | money in use Rs {use:4.1f} lakh on average | {T.ret.sum() / years / use:.1%} a year on it | average trade {T.ret.mean():+.1%}, at a profit {(T.ret > 0).mean():.0%}"


if __name__ == "__main__":
    a, Ta = go(top_from="2016-01-01")
    b, Tb = go(follow_from="2016-01-01")
    for n, e in (("at most 10", a), ("every listed stock", b)):
        u = e.unit
        print(f"{n:20} {cagr(u):.1f} a year, worst fall {dd(u):.1f} | 16-22 {cagr(u[:'2022']):.1f}, 23-26 {cagr(u['2023':]):.1f} | stocks held: average {e.n_pos.mean():.1f}, most {e.n_pos.max()} | days with more than 10: {(e.n_pos > 10).mean():.0%}")
    print("\nRs 1 lakh in every buy, no other limit")
    print("  at most 10        ", fixed(Ta))
    print("  every listed stock", fixed(Tb))
    for n, c0, c1 in (("16-22", "2016", "2023"), ("23-26", "2023", "2027")):
        f = lambda T: T[(T.entry_date >= c0) & (T.entry_date < c1)]
        print(f"  {n}: average trade {f(Ta).ret.mean():+.1%} against {f(Tb).ret.mean():+.1%}, total {f(Ta).ret.sum():.1f} against {f(Tb).ret.sum():.1f} lakh")
    k = set(zip(Ta.symbol, Ta.entry_date))
    x = Tb[[z not in k for z in zip(Tb.symbol, Tb.entry_date)]]
    print("  bought only without the limit:", fixed(x))
    y = lambda T: T.groupby(T.entry_date.str[:4]).ret.sum().round(1).to_dict()
    print("  by year of the buy, 10:", y(Ta), "\n                     all:", y(Tb))
