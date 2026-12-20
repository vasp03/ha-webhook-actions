"""Pure payload helpers (no Home Assistant imports so they are easy to test)."""

from __future__ import annotations

import json
from typing import Any

PRESET_DISCORD = "discord"
PRESET_SLACK = "slack"
PRESET_GENERIC = "generic"
PRESET_CUSTOM = "custom"

PRESETS = [PRESET_DISCORD, PRESET_SLACK, PRESET_GENERIC, PRESET_CUSTOM]

DISCORD_MAX_LENGTH = 2000


def _with_title(title: str | None, message: str, bold: str) -> str:
    """Prefix the message with a bold title when one is given."""
    if title:
        return f"{bold}{title}{bold}\n{message}"
    return message


def build_payload(
    preset: str,
    message: str,
    title: str | None = None,
    username: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the JSON body for one of the built-in presets.

    Keys in ``extra`` are merged last, so they can add or override fields
    (for example Discord ``embeds`` or Slack ``channel``).
    """
    if preset == PRESET_DISCORD:
        payload: dict[str, Any] = {
            "content": _with_title(title, message, "**")[:DISCORD_MAX_LENGTH]
        }
        if username:
            payload["username"] = username
    elif preset == PRESET_SLACK:
        payload = {"text": _with_title(title, message, "*")}
        if username:
            payload["username"] = username
    elif preset == PRESET_GENERIC:
        payload = {"message": message}
        if title:
            payload["title"] = title
        if username:
            payload["username"] = username
    else:
        raise ValueError(f"Unknown preset: {preset}")

    if extra:
        payload.update(extra)
    return payload


def parse_custom(rendered: str) -> dict[str, Any]:
    """Parse the output of a user template; it must be a JSON object."""
    try:
        data = json.loads(rendered)
    except json.JSONDecodeError as err:
        raise ValueError(
            f"Template did not render valid JSON: {err.msg} "
            f"(line {err.lineno}, column {err.colno})"
        ) from err
    if not isinstance(data, dict):
        raise ValueError("Template must render a JSON object, not a list or value")
    return data
