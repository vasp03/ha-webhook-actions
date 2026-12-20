"""Config and options flow for Webhook Actions."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import TemplateError
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.helpers.template import Template

from .const import (
    CONF_PRESET,
    CONF_TEMPLATE,
    CONF_URL,
    CONF_USERNAME,
    DEFAULT_TEMPLATE,
    DOMAIN,
    TEMPLATE_VARIABLES_SAMPLE,
)
from .payload import PRESET_CUSTOM, PRESET_DISCORD, PRESETS, parse_custom
from .security import is_https_webhook_url


def _schema(include_name: bool) -> vol.Schema:
    """Build the form schema shared by the setup and options steps."""
    fields: dict[Any, Any] = {}
    if include_name:
        fields[vol.Required(CONF_NAME)] = TextSelector()
    fields[vol.Required(CONF_URL)] = TextSelector(
        TextSelectorConfig(type=TextSelectorType.URL)
    )
    fields[vol.Required(CONF_PRESET, default=PRESET_DISCORD)] = SelectSelector(
        SelectSelectorConfig(
            options=PRESETS,
            translation_key="preset",
            mode=SelectSelectorMode.DROPDOWN,
        )
    )
    fields[vol.Optional(CONF_USERNAME)] = TextSelector()
    fields[vol.Optional(CONF_TEMPLATE)] = TextSelector(
        TextSelectorConfig(multiline=True)
    )
    return vol.Schema(fields)


def _normalize(user_input: dict[str, Any]) -> dict[str, Any]:
    """Return explicit values for optional fields.

    Home Assistant omits cleared optional fields, so without this a cleared
    value in the options flow would silently fall back to the old setup value.
    """
    return {
        CONF_URL: user_input[CONF_URL].strip(),
        CONF_PRESET: user_input[CONF_PRESET],
        CONF_USERNAME: (user_input.get(CONF_USERNAME) or "").strip(),
        CONF_TEMPLATE: (user_input.get(CONF_TEMPLATE) or "").strip(),
    }


async def _validate(hass: HomeAssistant, values: dict[str, Any]) -> dict[str, str]:
    """Return form errors for the given normalized values."""
    errors: dict[str, str] = {}

    if not is_https_webhook_url(values[CONF_URL]):
        errors[CONF_URL] = "invalid_url"

    if values[CONF_PRESET] == PRESET_CUSTOM:
        template = values[CONF_TEMPLATE]
        if not template:
            errors[CONF_TEMPLATE] = "template_required"
        else:
            try:
                rendered = Template(template, hass).async_render(
                    TEMPLATE_VARIABLES_SAMPLE, parse_result=False
                )
                parse_custom(rendered)
            except (TemplateError, ValueError):
                errors[CONF_TEMPLATE] = "invalid_template"

    return errors


class WebhookActionsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add one webhook target. Run the flow again to add more."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the setup form."""
        errors: dict[str, str] = {}

        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            values = _normalize(user_input)
            errors = await _validate(self.hass, values)

            if any(
                entry.title.casefold() == name.casefold()
                for entry in self._async_current_entries()
            ):
                errors[CONF_NAME] = "name_exists"

            if not errors:
                return self.async_create_entry(title=name, data=values)

        schema = self.add_suggested_values_to_schema(
            _schema(include_name=True),
            user_input or {CONF_TEMPLATE: DEFAULT_TEMPLATE},
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return WebhookActionsOptionsFlow()


class WebhookActionsOptionsFlow(OptionsFlow):
    """Edit an existing webhook target."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the options form."""
        errors: dict[str, str] = {}

        if user_input is not None:
            values = _normalize(user_input)
            errors = await _validate(self.hass, values)
            if not errors:
                return self.async_create_entry(data=values)

        current = {**self.config_entry.data, **self.config_entry.options}
        schema = self.add_suggested_values_to_schema(
            _schema(include_name=False), user_input or current
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
