import unittest
from unittest import mock

from tests._support import APP_DIR  # noqa: F401
from ccfnos import cli


class CliTest(unittest.TestCase):
    def test_dispatches_install_upgrade_config(self):
        for name in ("install", "upgrade", "config"):
            fake = mock.Mock()
            run = mock.Mock(return_value=(0, "", ""))
            with mock.patch.dict(cli._COMMANDS, {name: fake}):
                rc = cli.main([name], env={"X": "1"}, run=run)
            self.assertEqual(rc, 0)
            fake.assert_called_once_with({"X": "1"}, run=run)

    def test_unknown_or_missing_command_returns_2(self):
        self.assertEqual(cli.main([], env={}), 2)
        self.assertEqual(cli.main(["bogus"], env={}), 2)


if __name__ == "__main__":
    unittest.main()
