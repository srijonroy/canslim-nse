"""Daily closes from Yahoo for the diversification study (2026-12-05): Nasdaq-100, S&P 500, gold and silver
futures, USD/INR. Raw closes (no dividends); diversify.py cleans spikes, converts to rupees and adds yields.
Run once: python canslim/studies/assets_yahoo.py  ->  data/tune/diversify/yahoo_raw.parquet"""
import pandas as pd
import yfinance as yf

OUT = r"C:\Project\asd\data\tune\diversify\yahoo_raw.parquet"
out = {}
for t in ["^NDX", "^GSPC", "GC=F", "INR=X", "SI=F"]:
    d = yf.download(t, start="2000-01-01", end="2026-12-06", progress=False, auto_adjust=False)
    c = d["Close"].squeeze() if len(d) else pd.Series(dtype=float)
    out[t] = c
    print(t, len(c), c.index.min() if len(c) else None, c.index.max() if len(c) else None, flush=True)
pd.DataFrame(out).to_parquet(OUT)
