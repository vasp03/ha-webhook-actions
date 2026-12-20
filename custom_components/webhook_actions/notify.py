"""Notify entity for Webhook Actions."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp
import voluptuous as vol

from homeassistant.components.notify import NotifyEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, TemplateError
from homeassistant.helpers import config_validation as cv, entity_platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.template import Template

from .const import (
    CONF_PRESET,
    CONF_TEMPLATE,
    CONF_URL,
    CONF_USERNAME,
    DOMAIN,
    REQUEST_TIMEOUT,
    SERVICE_SEND,
)
from .payload import PRESET_CUSTOM, build_payload, parse_custom
from .security import is_https_webhook_url

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the notify entity and register the `send` entity action."""
    async_add_entities([WebhookNotifyEntity(entry)])

    platform = entity_platform.async_get_current_platform()
    platform.async_register_entity_service(
        SERVICE_SEND,
        {
            vol.Required("message"): cv.string,
            vol.Optional("title"): cv.string,
            vol.Optional("username"): cv.string,
            vol.Optional("extra"): dict,
        },
        "async_send_webhook",
    )


class WebhookNotifyEntity(NotifyEntity):
    """A notify entity that POSTs JSON to one webhook URL."""

    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, entry: ConfigEntry) -> None:
        """Initialise the entity."""
        self._entry = entry
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def _config(self) -> dict[str, Any]:
        """Return data merged with options (options win)."""
        return {**self._entry.data, **self._entry.options}

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        """Handle the standard notify.send_message action."""
        await self.async_send_webhook(message=message, title=title)

    async def async_send_webhook(
        self,
        message: str,
        title: str | None = None,
        username: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        """Build the payload and POST it to the webhook."""
        config = self._config
        username = username or config.get(CONF_USERNAME) or None
        extra = extra or {}
        preset = config[CONF_PRESET]

        if preset == PRESET_CUSTOM:
            variables = {
                "message": message,
                "title": title or "",
                "username": username or "",
                "extra": extra,
                "name": self._entry.title,
            }
            try:
                rendered = Template(config.get(CONF_TEMPLATE, ""), self.hass).async_render(
                    variables, parse_result=False
                )
                payload = parse_custom(rendered)
            except TemplateError as err:
                raise HomeAssistantError(
                    f"Could not render payload template: {err}"
                ) from err
            except ValueError as err:
                raise HomeAssistantError(str(err)) from err
        else:
            payload = build_payload(preset, message, title, username, extra)

        await self._post(payload)

    async def _post(self, payload: dict[str, Any]) -> None:
        """POST the payload. Error text never includes the webhook URL."""
        session = async_get_clientsession(self.hass)
        url = self._config[CONF_URL]
        if not is_https_webhook_url(url):
            raise HomeAssistantError(
                f"Webhook '{self._entry.title}' has an invalid or insecure URL"
            )
        try:
            async with session.post(
                url,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,
            ) as resp:
                if resp.status >= 300:
                    body = (await resp.text())[:200]
                    raise HomeAssistantError(
                        f"Webhook '{self._entry.title}' returned HTTP {resp.status}: {body}"
                    )
        except asyncio.TimeoutError as err:
            raise HomeAssistantError(
                f"Webhook '{self._entry.title}' timed out after {REQUEST_TIMEOUT}s"
            ) from err
        except aiohttp.ClientError as err:
            raise HomeAssistantError(
                f"Webhook '{self._entry.title}' request failed ({type(err).__name__})"
            ) from err
