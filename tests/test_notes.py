import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import notes


class NotesTest(unittest.TestCase):
    def test_install_note_without_addrs(self):
        text = notes.install_note("TOK", "http://<NAS-IP>:5288", "")
        self.assertIn("浏览器/手机直接打开（无需令牌）：http://<NAS-IP>:5288/", text)
        self.assertIn("访问令牌：TOK", text)
        self.assertNotIn("检测到的本机访问地址", text)
        self.assertIn("docker exec -it cc-haha-server claude-haha server pair --public-url http://<NAS-IP>:5288", text)

    def test_install_note_with_addrs(self):
        addrs = "http://192.168.3.247:5288/  （eth0 · 局域网）"
        text = notes.install_note("TOK", "http://192.168.3.247:5288", addrs)
        self.assertIn("检测到的本机访问地址（任选其一）：\n" + addrs, text)

    def test_config_notes(self):
        opened = notes.config_note_open(5288)
        self.assertIn("令牌保护已关闭", opened)
        self.assertIn("http://<NAS-IP>:5288/", opened)
        self.assertIn("桌面端连接", opened)
        protected = notes.config_note_protected(5288, "TOK")
        self.assertIn("已开启令牌保护", protected)
        self.assertIn("http://<NAS-IP>:5288/?token=TOK", protected)
        self.assertIn("桌面端连接", protected)

    def test_pair_notes(self):
        text = notes.pair_note("cchaha://connect?x=1", "2026-12-16 10:00:00")
        self.assertIn("生成时间：2026-12-16 10:00:00", text)
        self.assertIn("cchaha://connect?x=1", text)
        self.assertIn("5 分钟内有效", text)
        self.assertIn("生成配对串失败", notes.pair_fail_note())


if __name__ == "__main__":
    unittest.main()


class AndroidNoteTest(unittest.TestCase):
    def test_note_lists_default_and_entries(self):
        from ccfnos import notes as n
        text = n.android_connect_note("http://<NAS-IP>:5288/", [
            ("01-局域网-1.2.3.4.png", "http://1.2.3.4:5288/?h5Token=T", "eno1", "局域网"),
            ("02-异地组网-VPN-100.64.0.1.png", "http://100.64.0.1:5288/?h5Token=T", "", "异地组网/VPN"),
        ])
        self.assertIn("默认方式：H5 浏览器访问", text)
        self.assertIn("01-局域网-1.2.3.4.png", text)
        self.assertIn("（eno1 · 局域网）", text)
        self.assertIn("（异地组网/VPN）", text)
