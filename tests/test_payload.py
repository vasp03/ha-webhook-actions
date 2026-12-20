"""Tests for the pure payload helpers. Run: python -m unittest discover tests"""

import importlib.util
import pathlib
import unittest

# Load payload.py directly so Home Assistant does not need to be installed.
_PATH = (
    pathlib.Path(__file__).parent.parent
    / "custom_components"
    / "webhook_actions"
    / "payload.py"
)
_spec = importlib.util.spec_from_file_location("payload", _PATH)
payload = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(payload)


class BuildPayloadTests(unittest.TestCase):
    def test_discord_plain(self):
        self.assertEqual(
            payload.build_payload("discord", "hello"), {"content": "hello"}
        )

    def test_discord_title_and_username(self):
        self.assertEqual(
            payload.build_payload("discord", "body", title="T", username="HA"),
            {"content": "**T**\nbody", "username": "HA"},
        )

    def test_discord_truncates_to_2000(self):
        result = payload.build_payload("discord", "x" * 3000)
        self.assertEqual(len(result["content"]), 2000)

    def test_slack(self):
        self.assertEqual(
            payload.build_payload("slack", "body", title="T"),
            {"text": "*T*\nbody"},
        )

    def test_generic(self):
        self.assertEqual(
            payload.build_payload("generic", "body", title="T", username="HA"),
            {"message": "body", "title": "T", "username": "HA"},
        )

    def test_extra_is_merged_and_can_override(self):
        result = payload.build_payload(
            "discord", "body", extra={"tts": True, "content": "override"}
        )
        self.assertEqual(result, {"content": "override", "tts": True})

    def test_unknown_preset(self):
        with self.assertRaises(ValueError):
            payload.build_payload("nope", "body")


class ParseCustomTests(unittest.TestCase):
    def test_valid_object(self):
        self.assertEqual(payload.parse_custom('{"a": 1}'), {"a": 1})

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            payload.parse_custom("{not json")

    def test_not_an_object(self):
        with self.assertRaises(ValueError):
            payload.parse_custom("[1, 2]")


if __name__ == "__main__":
    unittest.main()
