"""A Fyers token made after midnight dies at 06:00 the same day: it must not be reused in the evening."""
import base64
import json
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

try:
    from canslim import fyers_auth as a
except Exception:            # no Fyers package or no .env on this machine
    a = None


def _token(exp):
    body = base64.urlsafe_b64encode(json.dumps({"exp": exp}).encode()).decode().rstrip("=")
    return f"h.{body}.s"


@unittest.skipIf(a is None, "Fyers is not set up here")
class OnlyALiveTokenIsReused(unittest.TestCase):
    def cached(self, token):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "t.json"
            f.write_text(json.dumps({"date": date.today().isoformat(), "access_token": token}))
            with mock.patch.object(a, "TOKEN_FILE", f):
                return a.cached_token()

    def test_live(self):
        t = _token(time.time() + 3600)
        self.assertEqual(self.cached(t), t)

    def test_expired_same_day(self):
        self.assertIsNone(self.cached(_token(time.time() - 3600)))

    def test_unreadable(self):
        self.assertIsNone(self.cached("garbage"))


if __name__ == "__main__":
    unittest.main()
