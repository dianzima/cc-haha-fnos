import os
import tempfile
import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import tokens


class TokensTest(unittest.TestCase):
    def test_sanitize_keeps_alnum_underscore_hyphen(self):
        self.assertEqual(tokens.sanitize(" aBc-1_2!@# "), "aBc-1_2")
        self.assertEqual(tokens.sanitize(None), "")

    def test_generate_token_is_32_alnum(self):
        tok = tokens.generate_token()
        self.assertEqual(len(tok), 32)
        self.assertTrue(tok.isalnum())
        self.assertNotEqual(tok, tokens.generate_token())

    def test_read_env_value(self):
        text = "H5_TOKEN=abc_1-X\nH5_PUBLIC_URL=http://x\n"
        self.assertEqual(tokens.read_env_value(text, "H5_TOKEN"), "abc_1-X")
        self.assertEqual(tokens.read_env_value(text, "MISSING"), "")

    def test_read_env_token_missing_file(self):
        self.assertEqual(tokens.read_env_token("/nonexistent/h5.env"), "")

    def test_update_env_token_replaces_and_keeps_others(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "h5.env")
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write("H5_TOKEN=old\nH5_PUBLIC_URL=http://x\nANTHROPIC_MODEL=m\n")
            tokens.update_env_token(p, "newtok")
            with open(p, encoding="utf-8") as f:
                content = f.read()
            self.assertEqual(content, "H5_TOKEN=newtok\nH5_PUBLIC_URL=http://x\nANTHROPIC_MODEL=m\n")
            self.assertEqual(tokens.read_env_token(p), "newtok")

    def test_update_env_token_appends_when_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "h5.env")
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write("H5_PUBLIC_URL=http://x\n")
            tokens.update_env_token(p, "t")
            with open(p, encoding="utf-8") as f:
                self.assertEqual(f.read(), "H5_PUBLIC_URL=http://x\nH5_TOKEN=t\n")


if __name__ == "__main__":
    unittest.main()
