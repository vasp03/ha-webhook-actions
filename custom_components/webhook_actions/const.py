"""Constants for Webhook Actions."""

from __future__ import annotations

from .payload import (  # noqa: F401  (re-exported)
    PRESET_CUSTOM,
    PRESET_DISCORD,
    PRESET_GENERIC,
    PRESET_SLACK,
    PRESETS,
)

DOMAIN = "webhook_actions"

CONF_URL = "url"
CONF_PRESET = "preset"
CONF_USERNAME = "username"
CONF_TEMPLATE = "template"

SERVICE_SEND = "send"

REQUEST_TIMEOUT = 15

# Shown as the suggested value when a new target is created. Only used by the
# "custom" preset. `tojson` escapes quotes and newlines so the JSON stays valid.
DEFAULT_TEMPLATE = (
    '{"content": {{ ((("**" ~ title ~ "**\\n") if title else "") ~ message) | tojson }}}'
)

# Variables available inside a custom template.
TEMPLATE_VARIABLES_SAMPLE = {
    "message": "Test message",
    "title": "Test title",
    "username": "Test sender",
    "extra": {},
    "name": "Test target",
}
