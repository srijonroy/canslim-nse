"""Reads the PDFs of NSE credit-rating notices and finds upgrades. Plan: data/tune/better-system/PLAN6.md. No returns are read; prices only decide which
stocks were in the universe that day. usage: python rating_pdfs.py list PANELDIR | fetch [MAX] | parse"""
import sys, re, json, glob, time, pathlib
from concurrent.futures import ProcessPoolExecutor
import pandas as pd
EV = pathlib.Path("data/events"); TXT = EV / "rating_text"; LIST = EV / "rating_todo.parquet"
SC = {g: i for i, g in enumerate(["D", "C", "B", "BB", "BBB", "A", "AA", "AAA"])}
GR = r"(?:\[?\s*(?:CRISIL|ICRA|CARE|IND|IVR|ACUITE|ACUIT\S?|BWR|FITCH|PROVISIONAL|LT)\s*\]?[\s:\-]*)?(?:\(?(?:SO|CE)\)?\s*)?\b(AAA|AA|A|BBB|BB|B|C|D)\b\s?([+\-\u2010\u2011\u2013\u2212](?![A-Za-z0-9]))?(?!\d)"
def level(g, s): return SC[g] * 3 + (1 if s == "+" else -1 if s else 0)
STR = re.compile(r"(?:revis|chang|mov)\w*[^.]{0,120}?\bfrom\b\s*['\"\u2018\u201c]?" + GR + r"(.{0,90}?)\bto\b\s*['\"\u2018\u201c]?" + GR, re.I | re.S)
UP = re.compile(r"\bupgrad(?:ed|es|ation|e|ing)\b", re.I)
NOT = re.compile(r"could|may |might|would|likely|sensitivit|upward|factors?|scenario|if |should|triggers?|potential|future|downgrad\w*\s*/|/\s*downgrad|or downgrad|downgrade or|definition|suspend|withdraw\w*,|capacity|plant|technolog|facilit\w+ upgrad|infrastructure|moderni[sz]|best-case|worst-case|percentile|appeal against|lead to|leading to|positive rating action|rating actions?\s*/|possible|propensity|upgrad\w+\s+(?:in |of |to |the |its |their |our |[\w&.]+(?: [\w&.]+){0,3}['\u2019]s )*(?:rating |ratings |credit |long[- ]term )*outlook|outlook\s+(?:is |was |has been |have been )?upgrad\w*(?!\w*\s+(?:credit|long|from\s+\W*[a-d]))|re-? ?affirm\w*\s*/\s*other|software|higher-priced|premiumi[sz]ation|\bsystems?\b|network|earlier on", re.I)
POLITE = re.compile(r"\b(?:would|should) (?:also |further |hereby )?(?:like|wish|be pleased) to|\bmay (?:kindly|please|be noted|note)|\b(?:you )?may (?:kindly )?be ?acknowledged", re.I)
SAME = re.compile(r"\bto\b\s*['\"\u2018\u201c]?" + GR + r".{0,60}?\bfrom\b\s*['\"\u2018\u201c]?" + GR, re.S)
DATE = re.compile(r"(\d{1,2})[ \-/.](Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[ \-/.,]+(20\d\d|\d\d)\b", re.I)
def old(w, pub):
    """True if the last date just before the statement is more than 120 days before the filing: a line of a rating-history table."""
    d = DATE.findall(w)
    if pub is None or not d: return False
    x = pd.to_datetime(f"{d[-1][0]} {d[-1][1]} {d[-1][2][-2:]}", format="%d %b %y", errors="coerce"); return pd.notna(x) and (pub - x).days > 120
def verdict(t, pub=None):
    """'upgrade' with the sentence that says so, or ''."""
    t = re.sub(r"\s+", " ", t)
    for m in UP.finditer(t):
        w = t[max(0, m.start() - 110):m.end() + 110]; near = POLITE.sub(" ", t[max(0, m.start() - 75):m.start()])[-60:] + t[m.start():m.end()] + POLITE.sub(" ", t[m.end():m.end() + 75])[:60]
        if NOT.search(near) or old(t[max(0, m.start() - 200):m.start()], pub): continue
        pr = [(level(k.group(1).upper(), k.group(2)), level(k.group(3).upper(), k.group(4))) for k in SAME.finditer(t[m.start():m.end() + 260])]
        if pr and all(u <= v for u, v in pr): continue
        if re.search(r"rating|crisil|icra|\bcare\b|ind-ra|\bind\b|acuit|infomerics|\bivr\b|brickwork|\bbwr\b|fitch|moody|long[- ]term|short[- ]term|bank facilit|ncd|stable|positive", w, re.I): return "upgrade", w
    for m in STR.finditer(t):
        if not (m.group(1).isupper() and m.group(4).isupper()): continue
        if level(m.group(4).upper(), m.group(5)) > level(m.group(1).upper(), m.group(2)): return "upgrade", t[max(0, m.start() - 40):m.end() + 60]
    return "", ""
def text(b):
    """Text of a PDF, or of the PDFs in a ZIP (2016 to mid-2018). Read in memory; nothing is unpacked to disk."""
    if b[:2] == b"PK":
        import io, zipfile
        try:
            z = zipfile.ZipFile(io.BytesIO(b)); m = [i for i in z.infolist() if i.filename.lower().endswith(".pdf") and i.file_size < 4e7][:4]
            return "\n".join(text(z.read(i)) for i in m) if m else "UNREADABLE no pdf in zip"
        except Exception as e: return f"UNREADABLE {type(e).__name__}"
    import io, logging; logging.disable(logging.CRITICAL)
    from pypdf import PdfReader
    try: return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(b)).pages[:8])
    except Exception as e: return f"UNREADABLE {type(e).__name__}"
SCAN = EV / "rating_scan"
def pictures(b, key):
    """A scanned notice has no text: keep its first 3 page pictures (grey JPEG) for ocr.ps1."""
    import io, zipfile
    from pypdf import PdfReader
    try:
        if b[:2] == b"PK":
            z = zipfile.ZipFile(io.BytesIO(b)); m = [i for i in z.infolist() if i.filename.lower().endswith(".pdf") and i.file_size < 4e7][:2]; docs = [z.read(i) for i in m]
        else: docs = [b]
        SCAN.mkdir(exist_ok=True); n = 0
        for x in docs:
            for pg in PdfReader(io.BytesIO(x)).pages[:3]:
                im = max((i.image for i in pg.images if i.image), key=lambda i: i.size[0] * i.size[1], default=None)
                if im is None or min(im.size) < 400: continue
                im = im.convert("L").rotate(-(pg.rotation or 0), expand=True); im.thumbnail((2600, 3600)); im.save(SCAN / f"{key}__{n}.jpg", quality=80); n += 1
    except Exception: pass
def work(key, b):
    t = text(b)
    if len(t.strip()) < 200: pictures(b, key)
    (TXT / f"{key}.txt").write_text(t, encoding="utf-8", errors="replace"); return 1
def read(k):
    """The notice's text; for a scan, what Windows read from the page pictures (ocr.ps1)."""
    t = (TXT / f"{k}.txt").read_text(encoding="utf-8")
    if len(t.strip()) >= 200: return t
    return t + "\n".join(f.read_text(encoding="utf-8") for n in range(6) if (f := SCAN / f"{k}__{n}.ocr.txt").exists())
if __name__ == "__main__":
    job = sys.argv[1]
    if job == "list":
        sys.argv = [sys.argv[0], sys.argv[2], "none"]; from jumps import *
        U7 = ((rk <= 750) & (lq > 0) & (W["raw"] >= 20) & W["eq"]).values; r = [x for f in sorted(glob.glob("data/events/rating_links/*.json")) for x in json.load(open(f, encoding="utf-8"))]; d = pd.DataFrame(r); d["pub"] = pd.to_datetime(d.an_dt, format="%d-%b-%Y %H:%M:%S", errors="coerce")
        tx = d.desc.fillna("") + " | " + d.attchmntText.fillna(""); print(len(d), "notices"); d = d[~tx.str.contains("upgrad", case=False) & d["pub"].notna()]; print(len(d), "do not say upgrade")
        d = d[d.attchmntFile.fillna("").str.lower().str.endswith((".pdf", ".zip"))]; print(len(d), "with a PDF or ZIP"); k = d.symbol.str.strip().map(SYM); p = days.searchsorted(d["pub"].dt.normalize()); ok = [pd.notna(a) and b < len(days) and U7[b, ci[a]] for a, b in zip(k, p)]
        d = d[ok].drop_duplicates(["symbol", "attchmntFile"]).sort_values("pub"); d["key"] = [re.sub(r"\W+", "_", u.rsplit("/", 1)[1][:-4])[:120] for u in d.attchmntFile]; d = d.drop_duplicates("key"); d.to_parquet(LIST); print(len(d), "in the universe that day", d.groupby(d["pub"].dt.year).size().to_dict())
    elif job == "fetch":
        from canslim.prefissue import nse_session
        TXT.mkdir(exist_ok=True); d = pd.read_parquet(LIST); d = d[[not (TXT / f"{k}.txt").exists() for k in d.key]]; d = d.sample(min(int(sys.argv[2]), len(d)), random_state=5) if len(sys.argv) > 2 else d
        s = nse_session(); t0 = time.time(); bad = run = 0; q = []
        with ProcessPoolExecutor(4) as ex:
            for n, x in enumerate(d.itertuples(), 1):
                b = None
                for k in range(3):
                    try:
                        r = s.get(x.attchmntFile, timeout=60)
                        if r.status_code == 200 and r.content[:4] in (b"%PDF", b"PK\x03\x04"): b = r.content; break
                        if r.status_code == 404: break
                    except Exception: pass
                    time.sleep(5 * (k + 1)); s = nse_session()
                bad, run = (bad, 0) if b else (bad + 1, run + 1)
                if b: q = [f for f in q if not f.done()]; q.append(ex.submit(work, x.key, b))
                while sum(not f.done() for f in q) > 24: time.sleep(.2)
                if run >= 15: print("15 failures in a row: NSE is refusing, stopping", flush=True); break
                if n % 100 == 0 or n == len(d): print(f"{n}/{len(d)} fetched, {bad} failed, {time.time() - t0:.0f}s", flush=True)
                time.sleep(.5)
    elif job == "parse":
        d = pd.read_parquet(LIST); d = d[[(TXT / f"{k}.txt").exists() for k in d.key]]; t = [read(k) for k in d.key]; v = [verdict(x, p) for x, p in zip(t, d["pub"])]; d["up"] = [a == "upgrade" for a, _ in v]; d["why"] = [b for _, b in v]; d["chars"] = [len(x.strip()) for x in t]
        d.to_parquet(EV / "rating_read.parquet"); print(len(d), "read;", (d.chars < 200).sum(), "could not be read at all;", d.up.sum(), "upgrades", d[d.up].groupby(d["pub"].dt.year).size().to_dict())
