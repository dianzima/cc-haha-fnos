import json
import os
import tempfile
import unittest

from tests._support import APP_DIR  # noqa: F401
from ccfnos import commands

TEMPLATE = 'map $a $b { "" "Bearer __H5_TOKEN__"; }\nmap "$arg_token" $e { "" "/?token=__H5_TOKEN__"; }\n'
IP_OUT = (
    "1: lo    inet 127.0.0.1/8 scope host lo\n"
    "2: eth0    inet 192.168.3.247/24 brd 192.168.3.255 scope global eth0\n"
    "3: docker0    inet 172.17.0.1/16 brd 172.17.255.255 scope global docker0\n"
    "4: tailscale0    inet 100.96.60.6/32 scope global tailscale0\n"
)


class FakeRun:
    """Records docker calls and answers inspect/port/ip/pair queries."""

    def __init__(self, pair_out='{"connectUri": "cchaha://connect?code=abc"}', inspect=True):
        self.calls = []
        self.pair_out = pair_out
        self.inspect = inspect

    def __call__(self, args):
        self.calls.append(list(args))
        if args[:2] == ["ip", "-4"]:
            return 0, IP_OUT, ""
        if args[0] == "hostname":
            return 0, "192.168.3.247 100.96.60.6\n", ""
        if args[:2] == ["docker", "inspect"] and self.inspect:
            dest = args[-1].split('"')[1]
            return 0, {"/run/fnos": "/tmp/pkgvar", "/home/cchaha/.claude": "/tmp/claude",
                       "/workspace": "/tmp/workspace"}.get(dest, ""), ""
        if args[:2] == ["docker", "port"]:
            return 0, "0.0.0.0:5288\n", ""
        if args[:2] == ["docker", "exec"]:
            return 0, self.pair_out, ""
        return 0, "", ""

    def names(self):
        return [c[0] for c in self.calls]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class CommandsTestBase(unittest.TestCase):
    def setUp(self):
        # Relative paths: TRIM_DATA_SHARE_PATHS uses ':' as the list separator
        # (bash ${VAR%%:*}), so Windows drive letters would be split off.
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        os.chdir(self.root)
        self.pkgvar = "pkgvar"
        self.pkgdest = "target"
        self.docker_dir = os.path.join(self.pkgdest, "docker")
        self.pkg_home = "apphome"
        self.claude_dir = os.path.join(self.pkg_home, "claude")
        self.workspace = "workspace"
        for d in (self.docker_dir, self.workspace):
            os.makedirs(d)
        with open(os.path.join(self.docker_dir, "nginx.conf"), "w", encoding="utf-8", newline="\n") as f:
            f.write(TEMPLATE)

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def base_env(self, **extra):
        env = {
            "TRIM_PKGVAR": self.pkgvar,
            "TRIM_APPDEST": self.pkgdest,
            "TRIM_PKGHOME": self.pkg_home,
            "TRIM_DATA_SHARE_PATHS": self.workspace + ":/vol1/other",
            "wizard_service_port": "5288",
        }
        env.update(extra)
        return env


class InstallTest(CommandsTestBase):
    def test_fresh_install_generates_token_renders_nginx_writes_note(self):
        run = FakeRun()
        commands.install(self.base_env(), run=run, make_token=lambda: "GEN" + "x" * 29)

        env_file = os.path.join(self.pkgvar, "h5.env")
        self.assertEqual(read(env_file), "H5_TOKEN=GEN" + "x" * 29 + "\nH5_PUBLIC_URL=\n")
        nginx = os.path.join(self.docker_dir, "nginx.conf")
        rendered = read(nginx)
        self.assertNotIn("__H5_TOKEN__", rendered)
        self.assertIn('"Bearer GEN' + "x" * 29 + '"', rendered)
        self.assertIn('"/?token=GEN', rendered)
        self.assertEqual(read(os.path.join(self.docker_dir, "nginx.conf.tpl")), TEMPLATE)
        note = read(os.path.join(self.workspace, "CC-HAHA-访问信息.txt"))
        self.assertIn("访问令牌：GEN" + "x" * 29, note)
        self.assertIn("：http://<NAS-IP>:5288/", note)
        self.assertNotIn("检测到的本机访问地址", note)
        self.assertIn(["docker", "restart", "cc-haha-web"], run.calls)

    def test_reuses_existing_token_on_upgrade(self):
        os.makedirs(self.pkgvar, exist_ok=True)
        with open(os.path.join(self.pkgvar, "h5.env"), "w", encoding="utf-8", newline="\n") as f:
            f.write("H5_TOKEN=OLD_TOKEN\n")
        commands.install(self.base_env(), run=FakeRun(), make_token=lambda: "SHOULD_NOT_USE")
        self.assertEqual(read(os.path.join(self.pkgvar, "h5.env")), "H5_TOKEN=OLD_TOKEN\nH5_PUBLIC_URL=\n")

    def test_sanitizes_wizard_token_and_public_url_and_writes_anthropic(self):
        env = self.base_env(
            wizard_h5_token=" my token! ",
            wizard_public_url="https://nas.example.com:5288/ x",
            wizard_anthropic_base_url="https://api.example.com/anthropic",
            wizard_anthropic_auth_token="sk-1",
            wizard_anthropic_model="m1",
        )
        commands.install(env, run=FakeRun())
        self.assertEqual(
            read(os.path.join(self.pkgvar, "h5.env")),
            "H5_TOKEN=mytoken\nH5_PUBLIC_URL=https://nas.example.com:5288/x\n"
            "ANTHROPIC_BASE_URL=https://api.example.com/anthropic\n"
            "ANTHROPIC_AUTH_TOKEN=sk-1\nANTHROPIC_MODEL=m1\n",
        )

    def test_auto_access_mode_lists_addrs_and_uses_first_as_base(self):
        env = self.base_env(wizard_access_mode="auto")
        commands.install(env, run=FakeRun())
        note = read(os.path.join(self.workspace, "CC-HAHA-访问信息.txt"))
        self.assertIn("检测到的本机访问地址（任选其一）：\n"
                      "http://192.168.3.247:5288/  （eth0 · 局域网）\n"
                      "http://100.96.60.6:5288/  （tailscale0 · 异地组网/VPN）", note)
        self.assertIn("：http://192.168.3.247:5288/", note)
        self.assertNotIn("：http://192.168.3.247:5288//", note)

    def test_public_url_overrides_base(self):
        env = self.base_env(wizard_public_url="http://nas.lan:5288", wizard_access_mode="auto")
        commands.install(env, run=FakeRun())
        note = read(os.path.join(self.workspace, "CC-HAHA-访问信息.txt"))
        self.assertIn("：http://nas.lan:5288/", note)

    def test_requires_pkgvar(self):
        with self.assertRaises(RuntimeError):
            commands.install({"TRIM_APPDEST": self.pkgdest}, run=FakeRun())

    def test_skips_nginx_when_docker_dir_missing(self):
        run = FakeRun()
        env = self.base_env(TRIM_APPDEST=os.path.join(self.root, "nope"))
        commands.install(env, run=run)
        self.assertNotIn(["docker", "restart", "cc-haha-web"], run.calls)


class UpgradeTest(CommandsTestBase):
    def test_token_from_h5_env(self):
        os.makedirs(self.pkgvar, exist_ok=True)
        with open(os.path.join(self.pkgvar, "h5.env"), "w", encoding="utf-8", newline="\n") as f:
            f.write("H5_TOKEN=ENVTOK\nH5_PUBLIC_URL=http://x\n")
        run = FakeRun()
        commands.upgrade(self.base_env(), run=run, make_token=lambda: "NO")
        rendered = read(os.path.join(self.docker_dir, "nginx.conf"))
        self.assertIn("Bearer ENVTOK", rendered)
        self.assertTrue(os.path.isfile(os.path.join(self.docker_dir, "nginx.conf.tpl")))
        self.assertNotIn(["docker", "restart", "cc-haha-server"], run.calls)

    def test_falls_back_to_settings_json_then_generated(self):
        os.makedirs(self.pkgvar, exist_ok=True)
        settings_path = os.path.join(self.claude_dir, "cc-haha", "settings.json")
        os.makedirs(os.path.dirname(settings_path))
        with open(settings_path, "w", encoding="utf-8") as f:
            f.write('{"h5Access": {"token": "SETTOK"}}')
        commands.upgrade(self.base_env(), run=FakeRun(), make_token=lambda: "NO")
        self.assertIn("Bearer SETTOK", read(os.path.join(self.docker_dir, "nginx.conf")))

        os.remove(settings_path)
        # An upgrade refreshes the package files, so nginx.conf is the template again.
        with open(os.path.join(self.docker_dir, "nginx.conf"), "w", encoding="utf-8", newline="\n") as f:
            f.write(TEMPLATE)
        commands.upgrade(self.base_env(), run=FakeRun(), make_token=lambda: "GENTOK")
        self.assertIn("Bearer GENTOK", read(os.path.join(self.docker_dir, "nginx.conf")))


class ConfigTest(CommandsTestBase):
    def setUp(self):
        super().setUp()
        os.makedirs(self.pkgvar, exist_ok=True)
        os.makedirs(self.workspace, exist_ok=True)
        self.settings_path = os.path.join(self.claude_dir, "cc-haha", "settings.json")
        os.makedirs(os.path.dirname(self.settings_path))
        with open(self.settings_path, "w", encoding="utf-8") as f:
            json.dump({"theme": "dark",
                       "h5Access": {"enabled": True, "token": "CURTOK", "allowedOrigins": []}}, f)
        with open(os.path.join(self.pkgvar, "h5.env"), "w", encoding="utf-8", newline="\n") as f:
            f.write("H5_TOKEN=CURTOK\nH5_PUBLIC_URL=http://keep.me\n")

    def test_protected_mode_empties_injection_keeps_token(self):
        run = FakeRun()
        commands.config(self.base_env(wizard_token_mode="on"), run=run, make_token=lambda: "NO")
        rendered = read(os.path.join(self.docker_dir, "nginx.conf"))
        self.assertNotIn("__H5_TOKEN__", rendered)
        self.assertIn('"Bearer "', rendered)
        self.assertIn('"/?token="', rendered)
        self.assertEqual(read(os.path.join(self.pkgvar, "h5.env")),
                         "H5_TOKEN=CURTOK\nH5_PUBLIC_URL=http://keep.me\n")
        with open(self.settings_path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["theme"], "dark")
        self.assertEqual(data["h5Access"]["token"], "CURTOK")
        note = read(os.path.join(self.workspace, "CC-HAHA-访问信息.txt"))
        self.assertIn("已开启令牌保护", note)
        self.assertIn("http://<NAS-IP>:5288/?token=CURTOK", note)
        self.assertIn(["docker", "restart", "cc-haha-web"], run.calls)
        self.assertIn(["docker", "restart", "cc-haha-server"], run.calls)

    def test_open_mode_injects_token(self):
        run = FakeRun()
        commands.config(self.base_env(), run=run, make_token=lambda: "NO")
        rendered = read(os.path.join(self.docker_dir, "nginx.conf"))
        self.assertIn("Bearer CURTOK", rendered)
        note = read(os.path.join(self.workspace, "CC-HAHA-访问信息.txt"))
        self.assertIn("令牌保护已关闭", note)
        self.assertIn("http://<NAS-IP>:5288/", note)

    def test_custom_token_updates_settings_env_and_nginx(self):
        commands.config(self.base_env(wizard_token_mode="on", wizard_h5_token="NEW-TOKEN_1"),
                        run=FakeRun(), make_token=lambda: "NO")
        with open(self.settings_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["h5Access"]["token"], "NEW-TOKEN_1")
        self.assertEqual(read(os.path.join(self.pkgvar, "h5.env")).splitlines()[0], "H5_TOKEN=NEW-TOKEN_1")

    def test_generates_token_when_none_exists(self):
        os.remove(self.settings_path)
        os.remove(os.path.join(self.pkgvar, "h5.env"))
        commands.config(self.base_env(wizard_token_mode="on"), run=FakeRun(), make_token=lambda: "FRESH")
        with open(self.settings_path, encoding="utf-8") as f:
            self.assertEqual(json.load(f)["h5Access"]["token"], "FRESH")

    def test_pair_mode_writes_pair_file(self):
        run = FakeRun(pair_out='{"connectUri": "cchaha://connect?code=abc"}')
        commands.config(self.base_env(wizard_pair_mode="on"), run=run, now="2026-12-16 10:00:00")
        pair = read(os.path.join(self.workspace, "CC-HAHA-桌面端配对.txt"))
        self.assertIn("cchaha://connect?code=abc", pair)
        self.assertIn("生成时间：2026-12-16 10:00:00", pair)
        self.assertIn(["docker", "exec", "cc-haha-server", "claude-haha", "server", "pair",
                       "--public-url", "http://192.168.3.247:5288", "--json", "--no-qr"], run.calls)
        self.assertFalse(os.path.exists(os.path.join(self.workspace, "CC-HAHA-桌面端配对.txt") + ".bak"))

    def test_pair_mode_writes_failure_note_without_uri(self):
        run = FakeRun(pair_out="not json")
        commands.config(self.base_env(wizard_pair_mode="on"), run=run, now="t")
        self.assertIn("生成配对串失败", read(os.path.join(self.workspace, "CC-HAHA-桌面端配对.txt")))

    def test_pair_off_does_not_write_pair_file(self):
        commands.config(self.base_env(), run=FakeRun(), now="t")
        self.assertFalse(os.path.exists(os.path.join(self.workspace, "CC-HAHA-桌面端配对.txt")))

    def test_falls_back_to_container_inspect_when_trim_env_missing(self):
        run = FakeRun()
        # TRIM_PKGHOME set, others missing: inspect returns /tmp/... which do not exist,
        # so only assert the flow reaches the docker calls without crashing on derive.
        env = {"TRIM_PKGHOME": self.pkg_home, "TRIM_APPDEST": self.pkgdest, "wizard_service_port": "5288"}
        # Point FakeRun's inspect answers at our real dirs instead.
        def run2(args):
            if args[:2] == ["docker", "inspect"]:
                run.calls.append(list(args))
                dest = args[-1].split('"')[1]
                return 0, {"/run/fnos": self.pkgvar, "/workspace": self.workspace}.get(dest, ""), ""
            return run(args)
        commands.config(env, run=run2, make_token=lambda: "NO")
        self.assertIn("Bearer CURTOK", read(os.path.join(self.docker_dir, "nginx.conf")))

    def test_missing_paths_raise(self):
        def bare_run(args):
            return 0, "", ""
        env = {"TRIM_APPDEST": self.pkgdest}
        with self.assertRaises(RuntimeError):
            commands.config(env, run=bare_run)


if __name__ == "__main__":
    unittest.main()


class AndroidQrTest(ConfigTest):
    def test_qr_mode_on_writes_one_png_per_address_and_readme(self):
        run = FakeRun()
        env = self.base_env(wizard_qr_mode="on")
        commands.config(env, run=run, make_token=lambda: "NO")
        out = os.path.join(self.workspace, "CC-HAHA-安卓端连接")
        files = sorted(os.listdir(out))
        self.assertEqual(files, ["01-局域网-192.168.3.247.png", "02-异地组网-VPN-100.96.60.6.png", "连接方式说明.txt"])
        with open(os.path.join(out, files[0]), "rb") as f:
            self.assertTrue(f.read(8) == b"\x89PNG\r\n\x1a\n")
        readme = read(os.path.join(out, "连接方式说明.txt"))
        self.assertIn("默认方式：H5 浏览器访问", readme)
        self.assertIn("http://192.168.3.247:5288/?h5Token=CURTOK", readme)
        self.assertIn("http://100.96.60.6:5288/?h5Token=CURTOK", readme)
        self.assertIn("eth0 · 局域网", readme)

    def test_qr_stale_pngs_removed_but_other_files_kept(self):
        out = os.path.join(self.workspace, "CC-HAHA-安卓端连接")
        os.makedirs(out)
        for name in ("99-old.png", "keep.txt"):
            with open(os.path.join(out, name), "w") as f:
                f.write("x")
        commands.config(self.base_env(wizard_qr_mode="on"), run=FakeRun(), make_token=lambda: "NO")
        names = os.listdir(out)
        self.assertNotIn("99-old.png", names)
        self.assertIn("keep.txt", names)

    def test_qr_mode_off_creates_nothing(self):
        commands.config(self.base_env(), run=FakeRun(), make_token=lambda: "NO")
        self.assertFalse(os.path.exists(os.path.join(self.workspace, "CC-HAHA-安卓端连接")))
