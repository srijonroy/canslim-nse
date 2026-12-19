"""The nightly data (database + price files) travels on a GitHub Release, not in git history.

data/prices holds ~2,600 parquet files that every scan rewrites (~150 MB) and data/canslim.db changes with every
scan. In git each scan would add the whole lot again, forever. Instead:

  publish()      (local, after the daily scan) replaces two files on the release `data-latest`:
                   canslim_db.zip  the database WITHOUT the personal tables (PERSONAL: holdings, decisions, conviction,
                                   holding_status), because the release is public
                   prices.zip      data/prices/*.parquet
                 and versions.json, which says what is there. Each upload overwrites the last one.
  ensure_live()  (cloud app, every 30 minutes at most) reads versions.json and downloads whatever is new, so the site
                 follows the nightly run without a push. Rows typed on the site into the personal tables are kept.
                 On the scanner PC it does nothing: the local database is never overwritten.

Until 2026-12-19 only the prices were uploaded, and the database reached the site only with a manual push.
Upload auth: the GitHub login git already uses (Windows Credential Manager via `git credential fill`),
read at upload time only, never printed or saved. Download needs no auth (public repo).

    python -m canslim.datapack publish        (both; also: publish-db, publish-prices)
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
PRICES = ROOT / "data" / "prices"
VERSION_FILE = ROOT / "data" / "prices_version.txt"      # tracked: what the deployed commit expects
LOCAL_VERSION = PRICES / ".version"                     # untracked: what is unpacked here
REPO = "srijonroy/canslim-nse"
TAG = "data-latest"
ASSET = "prices.zip"
DB_ASSET = "canslim_db.zip"
VERSIONS = "versions.json"
BASE_URL = f"https://github.com/{REPO}/releases/download/{TAG}"
PERSONAL = ("holdings", "decisions", "conviction", "holding_status")     # never uploaded
LIVE_DB = ROOT / "data" / "live" / "canslim.db"           # cloud only, untracked: the downloaded database
# Streamlit Cloud runs the repo from /mount/src; CANSLIM_CLOUD=1 is for tests
ON_CLOUD = ROOT.as_posix().startswith("/mount/src/") or os.environ.get("CANSLIM_CLOUD") == "1"
API = f"https://api.github.com/repos/{REPO}"


def _read(p: Path) -> str:
    try:
        return p.read_text().strip()
    except OSError:
        return ""


# ---------------------------------------------------------------- cloud side

def _link(asset: str) -> str:
    """The changing ?t= stops GitHub answering from its cache, e.g. a "not found" from while the file was being replaced."""
    return f"{BASE_URL}/{asset}?t={time.time_ns()}"


def _download(asset: str, to: Path):
    with requests.get(_link(asset), stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(to, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)


def latest_versions() -> dict:
    """What the release holds now: {"db": ..., "prices": ...}; {} when it can't be read."""
    try:
        r = requests.get(_link(VERSIONS), timeout=20, headers={"Cache-Control": "no-cache"})
        return r.json() if r.status_code == 200 else {}
    except (requests.RequestException, ValueError):
        return {}


def _last_scan(path: Path) -> str:
    """Date of the newest scan in a database file; '' when there is none."""
    if not path.exists():
        return ""
    c = sqlite3.connect(path)
    try:
        return c.execute("SELECT MAX(date) FROM snapshot").fetchone()[0] or ""
    except sqlite3.Error:
        return ""
    finally:
        c.close()


def _copy_personal(src: Path, dst: Path):
    """Carry what was typed on the site (holdings, decisions, conviction) into the new database."""
    a, b = sqlite3.connect(src), sqlite3.connect(dst)
    try:
        for t in PERSONAL:
            have = [r[1] for r in b.execute(f"PRAGMA table_info({t})")]
            cols = [r[1] for r in a.execute(f"PRAGMA table_info({t})") if r[1] in have]
            if cols and (rows := a.execute(f"SELECT {', '.join(cols)} FROM {t}").fetchall()):
                b.execute(f"DELETE FROM {t}")
                b.executemany(f"INSERT INTO {t}({', '.join(cols)}) VALUES({', '.join('?' * len(cols))})", rows)
        b.commit()
    finally:
        a.close()
        b.close()


def ensure_db(want: str, committed: Path) -> bool:
    """Download the database when the release has a newer one. Returns True if LIVE_DB changed."""
    mark = LIVE_DB.with_suffix(".version")
    if not want or (LIVE_DB.exists() and _read(mark) == want):
        return False
    LIVE_DB.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LIVE_DB.parent) as td:
        tmp = Path(td) / DB_ASSET
        _download(DB_ASSET, tmp)
        with zipfile.ZipFile(tmp) as z:
            if z.namelist() != ["canslim.db"]:
                raise RuntimeError(f"unexpected content in {DB_ASSET}: {z.namelist()[:3]}")
            z.extractall(td)
        new = Path(td) / "canslim.db"
        if not _last_scan(new):
            raise RuntimeError("the downloaded database has no scans")
        _copy_personal(LIVE_DB if LIVE_DB.exists() else committed, new)
        os.replace(new, LIVE_DB)
    mark.write_text(want)
    return True


def ensure_live(committed: Path, log=print) -> tuple[Path, str]:
    """(database file to use, problem text or ''). On the scanner PC: always its own database."""
    if not ON_CLOUD:
        ensure_prices(log)
        return committed, ""
    v, problems = latest_versions(), []
    for what, job in (("database", lambda: ensure_db(v.get("db", ""), committed)),
                      ("price data", lambda: ensure_prices(log, v.get("prices")))):
        try:
            job()
        except Exception as e:                            # the app still works on what it has
            problems.append(f"New {what} could not be downloaded ({e}); showing the last one.")
    # a manual push can be newer than the nightly upload
    return (LIVE_DB if _last_scan(LIVE_DB) >= _last_scan(committed) and LIVE_DB.exists() else committed), " ".join(problems)


def ensure_prices(log=print, want: str | None = None) -> bool:
    """Make data/prices match `want` (default: data/prices_version.txt). Returns True if it downloaded."""
    want = want or _read(VERSION_FILE)
    have_files = any(PRICES.glob("*.parquet"))
    have = _read(LOCAL_VERSION)
    if have_files and (not want or not have or have == want):
        return False          # local machine (no marker yet) or already current: never overwrite local data
    PRICES.mkdir(parents=True, exist_ok=True)
    log(f"downloading price data ({want or 'latest'})...")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / ASSET
        _download(ASSET, tmp)
        with zipfile.ZipFile(tmp) as z:
            for name in z.namelist():                  # flat archive of *.parquet only; refuse anything else
                if "/" in name or "\\" in name or not name.endswith(".parquet"):
                    raise RuntimeError(f"unexpected entry in {ASSET}: {name}")
            z.extractall(PRICES)
            ver = z.comment.decode() or want
    LOCAL_VERSION.write_text(ver)
    log(f"price data ready: {ver}")
    return True


# ---------------------------------------------------------------- local side

def _token() -> str:
    out = subprocess.run(["git", "credential", "fill"], input="protocol=https\nhost=github.com\n\n",
                         capture_output=True, text=True, cwd=ROOT, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                         env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout
    tok = next((l.split("=", 1)[1] for l in out.splitlines() if l.startswith("password=")), "")
    if not tok:
        raise RuntimeError("no GitHub credential stored for git (push once from this PC first)")
    return tok


def _release(h: dict) -> dict:
    r = requests.get(f"{API}/releases/tags/{TAG}", headers=h, timeout=30)
    if r.status_code == 404:
        r = requests.post(f"{API}/releases", headers=h, timeout=30, json={
            "tag_name": TAG, "name": "Data (latest)", "prerelease": True, "make_latest": "false",
            "body": "Price files for the tracker app, replaced after each scan. Not a software release."})
    r.raise_for_status()
    return r.json()


def _auth() -> dict:
    return {"Authorization": f"Bearer {_token()}", "Accept": "application/vnd.github+json"}


def _upload(h: dict, name: str, path: Path, ctype: str = "application/zip"):
    """Replace one file on the release: upload first, swap after, so a failed upload never leaves no data."""
    rel = _release(h)
    old = {a["name"]: a["id"] for a in rel.get("assets", [])}
    staging = f"upload-{name}"
    if staging in old:
        requests.delete(f"{API}/releases/assets/{old[staging]}", headers=h, timeout=30).raise_for_status()
    with open(path, "rb") as f:
        r = requests.post(f"{rel['upload_url'].split('{')[0]}?name={staging}", headers={**h, "Content-Type": ctype},
                          data=f, timeout=1800)
    r.raise_for_status()
    if name in old:
        requests.delete(f"{API}/releases/assets/{old[name]}", headers=h, timeout=30).raise_for_status()
    requests.patch(f"{API}/releases/assets/{r.json()['id']}", headers=h, timeout=30, json={"name": name}).raise_for_status()


def _announce(h: dict, **new):
    """Tell the site what is on the release. Merged, so a failed price upload doesn't hide a new database."""
    cur = {}
    if aid := next((a["id"] for a in _release(h).get("assets", []) if a["name"] == VERSIONS), None):
        # through the API, not the public link, which can serve an old cached copy
        r = requests.get(f"{API}/releases/assets/{aid}", headers={**h, "Accept": "application/octet-stream"}, timeout=30)
        r.raise_for_status()
        cur = r.json()
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / VERSIONS
        f.write_text(json.dumps({**cur, **new}))
        _upload(h, VERSIONS, f, "application/json")


def public_copy(src: Path, dst: Path):
    """A consistent copy of the database with the personal tables emptied (VACUUM also wipes the deleted rows)."""
    a, b = sqlite3.connect(src), sqlite3.connect(dst)
    try:
        a.backup(b)
        for (t,) in b.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall():
            if t in PERSONAL:
                b.execute(f"DELETE FROM {t}")
        b.commit()
        b.execute("VACUUM")
        left = sum(b.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in PERSONAL
                   if b.execute("SELECT 1 FROM sqlite_master WHERE name=?", [t]).fetchone())
        if left or b.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("public copy of the database failed its check; not uploaded")
    finally:
        a.close()
        b.close()


def publish_db(log=print) -> str:
    from canslim import db
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        copy, tmp = Path(td) / "canslim.db", Path(td) / DB_ASSET
        public_copy(db.DB, copy)
        scan = _last_scan(copy)
        if not scan:
            raise RuntimeError("the database has no scans; refusing to publish")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(copy, "canslim.db")
        ver, mb = f"scan {scan}, uploaded {datetime.now():%Y-%m-%d %H:%M:%S}", tmp.stat().st_size / 1e6
        h = _auth()
        _upload(h, DB_ASSET, tmp)
        _announce(h, db=ver)
    log(f"datapack: published {DB_ASSET} ({mb:.0f} MB) in {time.time() - t0:.0f}s -> {ver}")
    return ver


def publish(log=print) -> str:
    files = sorted(PRICES.glob("*.parquet"))
    if len(files) < 100:
        raise RuntimeError(f"only {len(files)} price files in {PRICES}; refusing to publish")
    ver = datetime.now().strftime("%Y-%m-%d %H:%M") + f" ({len(files)} files)"
    t0 = time.time()
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / ASSET
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as z:   # parquet is already compressed
            for f in files:
                z.write(f, f.name)
            z.comment = ver.encode()
        mb = tmp.stat().st_size / 1e6
        log(f"datapack: zipped {len(files)} files, {mb:.0f} MB in {time.time() - t0:.0f}s; uploading...")
        h = _auth()
        _upload(h, ASSET, tmp)
        _announce(h, prices=ver)
    VERSION_FILE.write_text(ver + "\n")
    LOCAL_VERSION.write_text(ver)
    log(f"datapack: published {ASSET} ({mb:.0f} MB) in {time.time() - t0:.0f}s total -> {ver}")
    return ver


if __name__ == "__main__":
    jobs = {"publish": (publish_db, publish), "publish-db": (publish_db,), "publish-prices": (publish,)}
    say = lambda m: print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), m, flush=True)
    if len(sys.argv) != 2 or sys.argv[1] not in (*jobs, "ensure"):
        sys.exit("usage: python -m canslim.datapack publish|publish-db|publish-prices|ensure")
    if sys.argv[1] == "ensure":
        ensure_prices()
    else:
        failed = 0
        for job in jobs[sys.argv[1]]:                    # one failing must not stop the other
            try:
                job(say)
            except Exception as e:
                failed += 1
                say(f"datapack: {job.__name__} FAILED: {e}")
        sys.exit(1 if failed else 0)
