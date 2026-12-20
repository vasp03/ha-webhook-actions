"""Tests for webhook URL validation. Run: python -m unittest discover tests"""

import importlib.util
import pathlib
import unittest

_PATH = (
    pathlib.Path(__file__).parent.parent
    / "custom_components"
    / "webhook_actions"
    / "url.py"
)
_spec = importlib.util.spec_from_file_location("webhook_url", _PATH)
webhook_url = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(webhook_url)


class HttpsUrlTests(unittest.TestCase):
    def test_accepts_https_url(self):
        self.assertTrue(
            webhook_url.is_https_url("https://example.com/webhook")
        )

    def test_rejects_http_url(self):
        self.assertFalse(
            webhook_url.is_https_url("http://example.com/webhook")
        )

    def test_rejects_relative_or_missing_host(self):
        self.assertFalse(webhook_url.is_https_url("/webhook"))
        self.assertFalse(webhook_url.is_https_url("https:///webhook"))

    def test_rejects_malformed_url(self):
        self.assertFalse(webhook_url.is_https_url("https://[invalid"))
        self.assertFalse(
            webhook_url.is_https_url("https://example .com/webhook")
        )


if __name__ == "__main__":
    unittest.main()
