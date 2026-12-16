import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import netinfo

IP_OUT = """\
1: lo    inet 127.0.0.1/8 scope host lo\\       valid_lft forever preferred_lft forever
2: eth0    inet 192.168.3.247/24 brd 192.168.3.255 scope global eth0\\       valid_lft forever preferred_lft forever
3: docker0    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0\\       valid_lft forever preferred_lft forever
4: br-abc    inet 172.18.0.1/16 brd 172.18.255.255 scope global br-abc\\       valid_lft forever preferred_lft forever
5: veth1    inet 169.254.1.5/16 scope global veth1\\       valid_lft forever preferred_lft forever
6: tailscale0    inet 100.96.60.6/32 scope global tailscale0\\       valid_lft forever preferred_lft forever
7: wg0    inet 10.8.0.2/24 scope global wg0\\       valid_lft forever preferred_lft forever
8: virbr0    inet 192.168.122.1/24 scope global virbr0\\       valid_lft forever preferred_lft forever
9: eth1    inet 172.20.1.9/24 scope global eth1\\       valid_lft forever preferred_lft forever
10: eth2    inet 8.8.8.8/24 scope global eth2\\       valid_lft forever preferred_lft forever
"""


class NetinfoTest(unittest.TestCase):
    def test_parse_excludes_lo_docker_bridges(self):
        parsed = netinfo.parse_ip_addrs(IP_OUT)
        self.assertEqual(parsed, [
            ("eth0", "192.168.3.247"),
            ("tailscale0", "100.96.60.6"),
            ("wg0", "10.8.0.2"),
            ("eth1", "172.20.1.9"),
            ("eth2", "8.8.8.8"),
        ])

    def test_format_labels(self):
        text = netinfo.format_addrs(netinfo.parse_ip_addrs(IP_OUT), 5288)
        lines = text.splitlines()
        self.assertEqual(lines[0], "http://192.168.3.247:5288/  （eth0 · 局域网）")
        self.assertEqual(lines[1], "http://100.96.60.6:5288/  （tailscale0 · 异地组网/VPN）")
        self.assertEqual(lines[2], "http://10.8.0.2:5288/  （wg0 · 异地组网/VPN）")
        self.assertEqual(lines[3], "http://172.20.1.9:5288/  （eth1 · 局域网）")
        self.assertEqual(lines[4], "http://8.8.8.8:5288/  （eth2 · 局域网）")

    def test_fallback_addrs(self):
        text = netinfo.fallback_addrs("127.0.0.1 192.168.3.247 172.17.0.1 172.29.0.1 100.64.0.9", "5288")
        self.assertEqual(text, "http://192.168.3.247:5288/\nhttp://100.64.0.9:5288/")

    def test_pick_lan_ip_prefers_private(self):
        self.assertEqual(netinfo.pick_lan_ip(netinfo.parse_ip_addrs(IP_OUT), "10.9.9.9"), "192.168.3.247")
        self.assertEqual(netinfo.pick_lan_ip([("tailscale0", "100.1.2.3")], "10.9.9.9"), "10.9.9.9")
        self.assertEqual(netinfo.pick_lan_ip([], ""), "")

    def test_detect_addrs_uses_ip_then_fallback(self):
        calls = []

        def run_fail_ip(args):
            calls.append(args)
            if args[0] == "ip":
                return 1, "", "ip: not found"
            return 0, "10.1.2.3 172.17.0.1\n", ""

        text = netinfo.detect_addrs(run_fail_ip, 5288)
        self.assertEqual(text, "http://10.1.2.3:5288/")
        self.assertEqual([c[0] for c in calls], ["ip", "hostname"])

        def run_ok(args):
            return (0, IP_OUT, "") if args[0] == "ip" else (0, "", "")

        self.assertIn("（eth0 · 局域网）", netinfo.detect_addrs(run_ok, 5288))

    def test_list_addrs(self):
        def run_ok(args):
            return (0, IP_OUT, "") if args[0] == "ip" else (0, "", "")
        self.assertEqual(netinfo.list_addrs(run_ok), [
            ("eth0", "192.168.3.247", "局域网"),
            ("tailscale0", "100.96.60.6", "异地组网/VPN"),
            ("wg0", "10.8.0.2", "异地组网/VPN"),
            ("eth1", "172.20.1.9", "局域网"),
            ("eth2", "8.8.8.8", "局域网"),
        ])

        def run_fb(args):
            if args[0] == "ip":
                return 1, "", ""
            return 0, "127.0.0.1 10.1.2.3 172.17.0.1\n", ""
        self.assertEqual(netinfo.list_addrs(run_fb), [("", "10.1.2.3", "局域网")])


if __name__ == "__main__":
    unittest.main()
