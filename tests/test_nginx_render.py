import os
import tempfile
import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import nginx_render


class NginxRenderTest(unittest.TestCase):
    def test_render_substitutes_token_and_empty(self):
        tpl = 'map $x $y { "" "Bearer __H5_TOKEN__"; }\nurl "/?token=__H5_TOKEN__";\n'
        self.assertNotIn("__H5_TOKEN__", nginx_render.render(tpl, "K"))
        self.assertIn('"Bearer K"', nginx_render.render(tpl, "K"))
        self.assertIn('/?token=K', nginx_render.render(tpl, "K"))
        protected = nginx_render.render(tpl, "")
        self.assertNotIn("__H5_TOKEN__", protected)
        self.assertIn('"Bearer "', protected)
        self.assertIn('/?token=', protected)

    def test_render_file_writes_destination(self):
        with tempfile.TemporaryDirectory() as d:
            tpl = os.path.join(d, "nginx.conf")
            dst = os.path.join(d, "nginx.conf.out")
            with open(tpl, "w", encoding="utf-8", newline="\n") as f:
                f.write("Bearer __H5_TOKEN__")
            nginx_render.render_file(tpl, dst, "TOK")
            with open(dst, encoding="utf-8") as f:
                self.assertEqual(f.read(), "Bearer TOK")

    def test_save_template_copies(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "nginx.conf")
            tpl = os.path.join(d, "nginx.conf.tpl")
            with open(src, "w", encoding="utf-8", newline="\n") as f:
                f.write("Bearer __H5_TOKEN__")
            nginx_render.save_template(src, tpl)
            with open(tpl, encoding="utf-8") as f:
                self.assertEqual(f.read(), "Bearer __H5_TOKEN__")


if __name__ == "__main__":
    unittest.main()
