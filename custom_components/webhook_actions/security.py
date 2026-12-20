"""Security helpers for webhook configuration."""

from urllib.parse import urlsplit


def is_https_webhook_url(url: str) -> bool:
    """Return whether url is an absolute HTTPS webhook URL."""
    try:
        parsed = urlsplit(url)
        return parsed.scheme.casefold() == "https" and bool(parsed.hostname)
    except (AttributeError, ValueError):
        return False
