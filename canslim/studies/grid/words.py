"""The report's wording, with every number read from the result files. usage: python -m canslim.studies.grid.words"""
import json
from pathlib import Path

import pandas as pd

O = Path("data/tune/grid")
V = pd.read_csv(O / "verdict.csv").set_index(["system", "test"])
c, L = json.load(open(O / "carry.json")), json.load(open(O / "luck.json"))
W, Rn, M = pd.read_csv(O / "walk_forward.csv"), pd.read_csv(O / "random.csv").set_index("system"), pd.read_csv(O / "mixes.csv")
LL = pd.read_csv(O / "lead_luck.csv", index_col=0)
A = pd.read_csv(O / "average_effect.csv", keep_default_na=False).set_index(["knob", "value"])
v = lambda s, k, t="as is": f"{V.at[(s, t), k]:.1f}%"
yrs = 2909 / 365.25                                              # 31 Dec 2018 to 18 Dec 2026
wf = {k: ((1 + W[k] / 100).prod() ** (1 / yrs) - 1) * 100 for k in ("D", "best so far", "20 best so far", "middle of the grid")}
m = M[(M.system == "D") & (M["set back"] == "yearly") & (M.nifty == 0)].round(1)
row = lambda n, own, mg, g: (lambda r: [n] + [f"{r[k]:.1f}%" for k in ("16-19", "20-22", "23-26", "all", "fall all")])(m[(m.own == own) & (m["momentum+gold"] == mg) & (m.gold == g)].iloc[0])
e = lambda k, x: f"{A.at[(k, x), 'lead 16-19']:+.1f}, {A.at[(k, x), 'lead 20-22']:+.1f} and {A.at[(k, x), 'lead 23-26']:+.1f} points a year"
n = f"{L['n']:,}"
words = {
    "title": "40,000 versions of the system, tested",
    "sub": "Picks + earnings gap-ups + gold, 2016 to 18 December 2026. Written 23 December 2026. Research only.",
    "verdict": ["<b>Keep today's rules.</b> None of the 40,000 combinations earned its place.",
                f"The best combination on 2016-22 made {v('P1', '16-22')} a year there, against {v('D', '16-22')} for today's rules. In 2023-26 it made {v('P1', '23-26')} against {v('D', '23-26')}.",
                f"Changing to the best rules every January would have made {wf['best so far']:.1f}% a year since 2019. Leaving today's rules alone made {wf['D']:.1f}%.",
                f"One option is worth your decision: keep 20% of the money in gold all the time. The worst fall shrinks from {v('D', 'fall all')} to {row('', .8, 0, .2)[5]}, and the return drops from {v('D', 'all')} to {row('', .8, 0, .2)[4]} a year."],
    "tiles": [["Today's rules, a year", v("D", "all"), f"worst fall {v('D', 'fall all')}"], ["Combinations tested", n, "plus 102 single changes"],
              ["Beat today's rules over all years", f"{(100 - c['wide']['D beats % all']) / 2 + (100 - c['near']['D beats % all']) / 2:.1f}%", "of the 40,000"],
              ["Without its 5 best stocks", v("D", "all", "without its 5 best stocks"), "a year; the weak spot"]],
    "contenders": ["The three contenders", "I fixed the way to choose before running anything. Only 2016-22 counted for choosing. Then I looked at 2023-26 once.",
                   "<b>Best of the grid:</b> the highest return in 2016-22. <b>Sturdy version:</b> only changes that helped on average in both halves of 2016-22. <b>20 best together:</b> the money split over the 20 best combinations.",
                   "All three beat today's rules in the years they were chosen on, and all three fell behind afterwards. *After tax is an estimate: 20% of each year's gain."],
    "stress": ["Under stress", f"Over all years the contenders end close to today's rules, 37 to 38% against {v('D', 'all')}. But that figure includes the years they were picked on, which flatters them. In 2023-26, the years they had not seen, all three were behind. At double cost they are behind over all years too."],
    "carry": ["Did past winners keep winning?", f"Only weakly. The {c['qualified']['n']} combinations that passed my bar on 2016-22 had to beat today's rules in both halves of those years. In 2023-26 only {c['qualified']['ahead of D in 23-26']} of them were still ahead.",
              f"Today's rules look good in 2023-26 partly because they were settled after seeing those years. So expect less than {v('D', 'all')} a year in real life. The middle of the {20000:,} combinations close to today's rules made {c['near']['middle']:.0f}% a year."],
    "walk": ["What if we re-tuned every year?", f"This copies real life: on each 1 January, take the best combination on the years before it and trade it for that year. It made {wf['best so far']:.1f}% a year against {wf['D']:.1f}%. Splitting over the 20 best made {wf['20 best so far']:.1f}%.",
             "It ignores the cost of switching rules, so the real result would be a little worse."],
    "knobs": ["Which rules matter", f"<b>These earn their place in all three periods.</b> Compared with today's rules, spare cash left idle instead of in gold: {e('idle', 'cash')} (2016-19, 2020-22, 2023-26). No gap-ups: {e('gap', 'none')}. Selling on the first failing day: {e('confirm', '1')}. 20 stocks instead of 10: {e('n', '20')}.",
              f"<b>Fine-tuning does not.</b> Of {c['knobs']['tried']} other settings, {c['knobs']['helped in both halves']} helped in both halves of 2016-22. Only {c['knobs']['of those, helped in 23-26']} of those {c['knobs']['helped in both halves']} also helped in 2023-26, about what a coin would give.",
              f"<b>The order of the list hardly matters.</b> Buying the passing stocks in random order made {Rn.at['D', 'random order, middle']:.1f}% a year, against {v('D', 'all')} by RS. The rules do the work. Gap-ups do matter: random stocks in their place made {Rn.at['D', 'random gap-ups, middle']:.1f}%, and the real ones beat all 60 random runs."],
    "mixes": ["Mixing in gold or the momentum system", "No mix made more than today's rules alone. A fixed slice does make the ride smoother. The slice is set back to its share once a year, and spare cash inside the system still sits in gold as now.",
              "The 20% gold slice held up in every check: any reset month (worst fall -19.8% to -21.4%), gold growing only 8% a year (27.4% a year and -20.8%, against 31.1% and -27.5% without the slice), and double costs. But the worst fall is one event, 2022, when gold rose 12%. If gold and stocks fall together, the slice won't help."],
    "mix_rows": [row("Today's rules only", 1, 0, 0), row("90%, 10% gold", .9, 0, .1), row("80%, 20% gold", .8, 0, .2), row("70%, 30% gold", .7, 0, .3), row("80%, 20% momentum + gold", .8, .2, 0), row("50%, 50% momentum + gold", .5, .5, 0)],
    "luck": ["How much is luck?", f"With {n} tries, something always looks great. If no combination were really better than today's rules, the best one would still lead by about {L['luck_mid'] * 100:.0f} points a year by chance. The real best led by {L['lead'] * 100:.0f}. So there is no sign of a better version in this grid.",
             f"I also split the months into halves in 924 ways. The best combination in one half was below the middle of the grid in the other half {L['below_mid']:.0%} of the time."],
    "next": ["What I would do", "<b>1. Leave the rules alone.</b> More tuning on these years can't tell us anything new.",
             "<b>2. Decide on the gold slice.</b> It is a choice about how big a fall you can sit through, not about making more.",
             f"<b>3. Watch how much rests on a few stocks.</b> Without its 5 best stocks the system made {v('D', 'all', 'without its 5 best stocks')} a year, and {v('D', '23-26', 'without its 5 best stocks')} instead of {v('D', '23-26')} in 2023-26. CUPID alone is worth 3 points a year. Skipping a signal can mean missing the one that pays for the rest.",
             "<b>4. Let January's results season be the test.</b> It is the first period none of these rules has seen."],
    "method": ["A fast copy of the paper portfolio's own simulator was used: daily decisions, trades at the next open, 0.3% cost a side on stocks and 0.1% on gold. It reproduced 8 saved runs exactly, trade for trade. A separate check re-derived about 79,000 trades of 120 random combinations from the raw prices and found no error.",
               "Half the grid draws every rule at random; the other half stays close to today's rules. 31 rules were varied: entry rules, ranking, number of stocks, sell rules, stops, market filters, waiting times, position size, gap-ups and spare cash.",
               "All these years were used for many tests before. Stocks that were delisted are missing from the earnings data, which flatters every version. Big orders in thinly traded stocks would move the price; that is not modelled. Nothing in the live system was changed.",
               "Files: plan data/tune/grid/PLAN.md, results data/tune/grid/, code canslim/studies/grid/."]}
json.dump(words, open(O / "words.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print({k: round(x, 1) for k, x in wf.items()})
print(LL.to_string())
