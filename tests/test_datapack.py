"""Offline checks of the nightly upload and the website's download, against a fake GitHub release held in memory.

run: python -m unittest tests.test_datapack
"""
import io
import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from canslim import datapack as dp
from canslim import db


class Reply:
    def __init__(self, body=b"", status=200):
        self.body, self.status_code = body if isinstance(body, bytes) else json.dumps(body).encode(), status

    def json(self):
        return json.loads(self.body)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise dp.requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, n):
        return iter([self.body])

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeGitHub:
    """Only what datapack uses: one release whose assets can be listed, added, renamed, deleted and downloaded."""
    RequestException, HTTPError = dp.requests.RequestException, dp.requests.HTTPError

    def __init__(self):
        self.assets, self.n, self.fail, self.downloads = {}, 0, None, []

    def by_name(self, name):
        return next((b for n, b in self.assets.values() if n == name), None)

    def get(self, url, **k):
        if "/releases/tags/" in url:
            return Reply({"upload_url": "http://up/assets{?name}", "assets": [
                {"id": i, "name": n} for i, (n, _) in self.assets.items()]})
        if "/releases/assets/" in url:
            return Reply(self.assets[int(url.rsplit("/", 1)[1])][1])
        name = url.rsplit("/", 1)[1].split("?")[0]          # GitHub ignores the ?t= that avoids its cache
        self.downloads.append(name)
        body = self.by_name(name)
        return Reply(b"", 404) if body is None else Reply(body)

    def post(self, url, data=None, **k):
        name = url.split("name=")[1]
        if self.fail and self.fail in name:
            return Reply(b"", 500)
        self.n += 1
        self.assets[self.n] = (name, data.read())
        return Reply({"id": self.n})

    def delete(self, url, **k):
        del self.assets[int(url.rsplit("/", 1)[1])]
        return Reply()

    def patch(self, url, json=None, **k):
        i = int(url.rsplit("/", 1)[1])
        self.assets[i] = (json["name"], self.assets[i][1])
        return Reply()


class NightlyUpload(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.dir = Path(td.name)
        self.pc, self.site = self.dir / "pc.db", self.dir / "site.db"
        self.gh = FakeGitHub()
        prices = self.dir / "prices"
        prices.mkdir()
        (prices / "X.parquet").write_bytes(b"x")
        for obj, name, val in ((dp, "requests", self.gh), (dp, "_token", lambda: "t"), (dp, "ON_CLOUD", True),
                               (dp, "LIVE_DB", self.dir / "live" / "canslim.db"), (dp, "PRICES", prices),
                               (dp, "LOCAL_VERSION", prices / ".version"), (dp, "VERSION_FILE", self.dir / "pv.txt")):
            p = mock.patch.object(obj, name, val)
            p.start()
            self.addCleanup(p.stop)
        self.make(self.pc, "2026-12-18", "my own holding")
        self.make(self.site, "2026-12-07", "typed on the site")
        p = mock.patch.object(db, "DB", self.pc)
        p.start()
        self.addCleanup(p.stop)

    def make(self, path, scan, thesis):
        with mock.patch.object(db, "DB", path):
            c = db.connect()
        c.execute("DELETE FROM snapshot")
        c.execute("INSERT INTO snapshot(date, symbol) VALUES(?, 'AAA')", [scan])
        c.execute("DELETE FROM holdings")
        c.execute("INSERT INTO holdings(symbol, buy_date, qty, buy_price, thesis) VALUES('AAA', '2026-11-01', 5, 10, ?)", [thesis])
        c.commit()
        c.close()

    def theses(self, path):
        c = sqlite3.connect(path)
        try:
            return [r[0] for r in c.execute("SELECT thesis FROM holdings")]
        finally:
            c.close()

    def ensure(self):
        return dp.ensure_live(self.site, log=lambda m: None)

    def test_personal_rows_never_leave_the_pc(self):
        dp.publish_db(lambda m: None)
        with zipfile.ZipFile(io.BytesIO(self.gh.by_name(dp.DB_ASSET))) as z:
            self.assertNotIn(b"my own holding", z.read("canslim.db"))
        self.assertEqual(self.theses(self.pc), ["my own holding"])          # the local database is untouched

    def test_site_gets_the_new_scan_and_keeps_its_own_rows(self):
        dp.publish_db(lambda m: None)
        path, problem = self.ensure()
        self.assertEqual((path, problem), (dp.LIVE_DB, ""))
        self.assertEqual((dp._last_scan(path), self.theses(path)), ("2026-12-18", ["typed on the site"]))
        self.ensure()
        self.assertEqual(self.gh.downloads.count(dp.DB_ASSET), 1)            # nothing new: not downloaded again
        self.make(self.pc, "2026-12-21", "my own holding")
        dp.publish_db(lambda m: None)
        path, _ = self.ensure()
        self.assertEqual((dp._last_scan(path), self.theses(path)), ("2026-12-21", ["typed on the site"]))

    def test_links_never_repeat(self):                    # a repeated link can get a cached "not found"
        with mock.patch.object(dp.time, "time_ns", side_effect=[1, 2]):
            self.assertNotEqual(dp._link(dp.VERSIONS), dp._link(dp.VERSIONS))

    def test_failures_keep_the_old_data(self):
        self.assertEqual(self.ensure(), (self.site, ""))                     # nothing uploaded yet
        dp.publish_db(lambda m: None)
        self.ensure()
        before = self.gh.by_name(dp.DB_ASSET)
        self.gh.fail = dp.DB_ASSET
        with self.assertRaises(dp.requests.HTTPError):
            dp.publish_db(lambda m: None)
        self.assertEqual(self.gh.by_name(dp.DB_ASSET), before)               # a failed upload leaves the old file
        dp._announce({}, db="broken")
        i = next(i for i, (n, _) in self.gh.assets.items() if n == dp.DB_ASSET)
        self.gh.assets[i] = (dp.DB_ASSET, b"not a zip")
        path, problem = self.ensure()
        self.assertEqual((path, dp._last_scan(path)), (dp.LIVE_DB, "2026-12-18"))
        self.assertIn("database could not be downloaded", problem)

    def test_versions_are_merged_and_a_newer_push_wins(self):
        dp._announce({}, prices="p1")
        dp.publish_db(lambda m: None)
        v = dp.latest_versions()
        self.assertEqual(v["prices"], "p1")
        self.assertTrue(v["db"].startswith("scan 2026-12-18"))
        dp._announce({}, prices="")
        self.make(self.site, "2026-12-31", "typed on the site")
        self.assertEqual(self.ensure()[0], self.site)

    def test_scanner_pc_is_never_overwritten(self):
        dp.publish_db(lambda m: None)
        self.gh.downloads.clear()
        with mock.patch.object(dp, "ON_CLOUD", False):
            self.assertEqual(dp.ensure_live(self.pc, log=lambda m: None), (self.pc, ""))
        self.assertEqual(self.gh.downloads, [])
        self.assertFalse(dp.LIVE_DB.exists())


if __name__ == "__main__":
    unittest.main()
