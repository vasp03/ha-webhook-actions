"""Webhook URL validation."""

from __future__ import annotations

from urllib.parse import urlsplit


def is_https_url(value: str) -> bool:
    """Return whether value is an absolute HTTPS URL with a host."""
    if not isinstance(value, str) or not value or any(char.isspace() for char in value):
        return False

    try:
        parsed = urlsplit(value)
        return (
            parsed.scheme.lower() == "https"
            and bool(parsed.hostname)
            and bool(parsed.netloc)
        )
    except (TypeError, ValueError):
        return False
