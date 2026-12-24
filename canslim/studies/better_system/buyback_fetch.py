"""Finished tender buybacks from ipoguru.in (its robots.txt allows this) -> DIR/*.html, one request a second. usage: python buyback_fetch.py DIR"""
import sys, re, time, pathlib, urllib.request
d = pathlib.Path(sys.argv[1]); d.mkdir(parents=True, exist_ok=True)
def get(u):
    f = d / (re.sub(r"[^A-Za-z0-9]+", "_", u.split(".in/")[1]) + ".html")
    if not f.exists(): f.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()); time.sleep(1)
    return f.read_text(encoding="utf-8", errors="replace")
b = "https://www.ipoguru.in/"; links = set()
for p in ("past-buybacks", "past-buybacks?page=2", "past-buybacks/2024", "past-buybacks/2025", "past-buybacks/2026"): links |= set(re.findall(r'href="(https://www\.ipoguru\.in/buyback/[a-z0-9-]+)"', get(b + p)))
for u in sorted(links): get(u)
print(len(links), "buybacks")
