import json
import os
import tempfile
import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import settings


class SettingsTest(unittest.TestCase):
    def test_read_token_missing_and_present(self):
        self.assertEqual(settings.read_token("/nonexistent/settings.json"), "")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w", encoding="utf-8") as f:
                f.write('{"h5Access": {"enabled": true, "token": "AbC-123_x"}}')
            self.assertEqual(settings.read_token(p), "AbC-123_x")

    def test_set_token_creates_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "cc-haha", "settings.json")
            os.makedirs(os.path.dirname(p))
            settings.set_token(p, "tok1")
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["h5Access"],
                             {"enabled": True, "token": "tok1", "allowedOrigins": []})
            self.assertEqual(settings.read_token(p), "tok1")

    def test_set_token_preserves_other_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"theme": "dark", "h5Access": {"token": "old", "allowedOrigins": ["http://a"]}}, f)
            settings.set_token(p, "new")
            with open(p, encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["theme"], "dark")
            self.assertEqual(data["h5Access"]["token"], "new")
            self.assertEqual(data["h5Access"]["allowedOrigins"], ["http://a"])
            self.assertTrue(data["h5Access"]["enabled"])

    def test_set_token_raises_on_invalid_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "settings.json")
            with open(p, "w", encoding="utf-8") as f:
                f.write("{not json")
            with self.assertRaises(ValueError):
                settings.set_token(p, "x")


if __name__ == "__main__":
    unittest.main()
