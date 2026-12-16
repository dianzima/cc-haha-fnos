import hashlib
import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import qr

URL = "http://192.168.3.247:5288/?h5Token=GzH9z3cQD228EYhhUS4pG9FO09LvbvJr"


class QrTest(unittest.TestCase):
    def test_matrix_matches_reference_implementation(self):
        # Golden digest cross-checked against the python-qrcode library (ECC M, mask 0).
        m = qr.encode(URL)
        self.assertEqual(len(m), 37)
        self.assertTrue(all(v in (0, 1) for row in m for v in row))
        digest = hashlib.sha256("".join("".join(map(str, r)) for r in m).encode()).hexdigest()
        self.assertEqual(digest, "abbb9a30269b61107fa9bd364344973ba87e3da9850f58a88f081f81d36f5225")

    def test_finder_patterns_and_sizes(self):
        for text in ("hi", "A" * 100, "B" * 150):
            m = qr.encode(text)
            n = len(m)
            self.assertEqual((n - 17) % 4, 0)
            # top-left finder: 7x7 border dark, ring light, 3x3 core dark
            self.assertEqual(m[0][0:7], [1, 1, 1, 1, 1, 1, 1])
            self.assertEqual(m[1][1:6], [0, 0, 0, 0, 0])
            self.assertEqual(m[3][3], 1)
            self.assertEqual(m[0][n - 1], 1)
            self.assertEqual(m[n - 1][0], 1)

    def test_deterministic_and_too_long(self):
        self.assertEqual(qr.encode(URL), qr.encode(URL))
        with self.assertRaises(ValueError):
            qr.encode("x" * 240)

    def test_png_structure(self):
        png = qr.to_png(qr.encode(URL), scale=4, border=2)
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))
        n = len(qr.encode(URL))
        width = (n + 4) * 4
        self.assertEqual(int.from_bytes(png[16:20], "big"), width)
        self.assertEqual(int.from_bytes(png[20:24], "big"), width)
        self.assertTrue(png.endswith(b"IEND\xaeB`\x82"))


if __name__ == "__main__":
    unittest.main()
