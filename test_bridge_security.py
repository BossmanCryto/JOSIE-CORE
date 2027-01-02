import unittest

from bridge_security import is_allowed_target, parse_port, token_matches


class BridgeSecurityTests(unittest.TestCase):
    def test_port_validation(self):
        self.assertEqual(parse_port("1"), 1)
        self.assertEqual(parse_port("65535"), 65535)
        for value in ("", "0", "65536", "-1", "1.5", "１２３"):
            with self.subTest(value=value):
                self.assertIsNone(parse_port(value))

    def test_target_must_be_local_or_tailscale(self):
        self.assertTrue(is_allowed_target("100.66.159.200"))
        self.assertTrue(is_allowed_target("192.168.1.10"))
        self.assertFalse(is_allowed_target("8.8.8.8"))
        self.assertFalse(is_allowed_target("bad address"))

    def test_bridge_token_is_required_and_compared(self):
        self.assertFalse(token_matches("", "anything"))
        self.assertFalse(token_matches("expected", "wrong"))
        self.assertTrue(token_matches("expected", "expected"))


if __name__ == "__main__":
    unittest.main()
