"""Config flow: pick the printer, check the suggested entities, done."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.data_entry_flow import section
from homeassistant.helpers import device_registry as dr, selector

from .const import (
    CONF_ALERTS,
    CONF_AUTO_DISCOVER,
    CONF_EXCLUDED,
    CONF_NAME,
    CONF_SOURCE_DEVICE,
    DOMAIN,
    ROLE_DOMAINS,
    TEMPERATURE_ROLES,
    Role,
)
from .discovery import discover, find_printers

SECTIONS: dict[str, tuple[Role, ...]] = {
    "printer": (
        Role.STATUS,
        Role.STAGE,
        Role.CAMERA,
        Role.LIGHT,
        Role.DOOR,
        Role.SPEED,
        Role.PAUSE,
        Role.RESUME,
        Role.STOP,
        Role.NOZZLE_SIZE,
        Role.NOZZLE_TYPE,
        Role.TOTAL_TIME,
    ),
    "job": (
        Role.JOB_NAME,
        Role.IMAGE,
        Role.PROGRESS,
        Role.START_TIME,
        Role.FINISH_TIME,
        Role.REMAINING_TIME,
        Role.CURRENT_LAYER,
        Role.TOTAL_LAYERS,
        Role.WEIGHT,
        Role.LENGTH,
    ),
    "temperatures": TEMPERATURE_ROLES,
}


def _schema(include_name: bool) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if include_name:
        fields[vol.Required(CONF_NAME)] = selector.TextSelector()
    fields[vol.Required(CONF_AUTO_DISCOVER, default=True)] = selector.BooleanSelector()
    for name, roles in SECTIONS.items():
        inner: dict[Any, Any] = {
            vol.Optional(str(role)): selector.EntitySelector(
                selector.EntitySelectorConfig(domain=ROLE_DOMAINS[role])
            )
            for role in roles
        }
        if name == "printer":
            inner[vol.Optional(CONF_ALERTS)] = selector.EntitySelector(
                selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
            )
        fields[vol.Required(name)] = section(vol.Schema(inner), {"collapsed": True})
    return vol.Schema(fields)


def _flatten(user_input: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for key, value in user_input.items():
        if key in SECTIONS:
            flat.update({k: v for k, v in value.items() if v})
        else:
            flat[key] = value
    return flat


def _nest(values: dict[str, Any]) -> dict[str, Any]:
    nested = {k: values[k] for k in (CONF_NAME, CONF_AUTO_DISCOVER) if k in values}
    for name, roles in SECTIONS.items():
        keys = [*(str(role) for role in roles), *([CONF_ALERTS] if name == "printer" else [])]
        nested[name] = {k: values[k] for k in keys if values.get(k)}
    return nested


class PrinterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create a printer from the entities of an existing device."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialise."""
        self._device_id: str | None = None
        self._suggested: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return PrinterOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose the device the printer is built from (optional)."""
        if user_input is not None:
            self._device_id = user_input.get(CONF_SOURCE_DEVICE) or None
            if self._device_id:
                await self.async_set_unique_id(self._device_id)
                self._abort_if_unique_id_configured()
            return await self.async_step_entities()

        taken = {entry.unique_id for entry in self._async_current_entries()}
        printer = next((d for d in find_printers(self.hass) if d not in taken), None)
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema({vol.Optional(CONF_SOURCE_DEVICE): selector.DeviceSelector()}),
                {CONF_SOURCE_DEVICE: printer},
            ),
        )

    async def async_step_entities(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Check or change the suggested entities."""
        errors: dict[str, str] = {}
        if user_input is not None:
            flat = _flatten(user_input)
            if flat.get(Role.STATUS):
                name = flat.pop(CONF_NAME)
                return self.async_create_entry(
                    title=name,
                    data={CONF_SOURCE_DEVICE: self._device_id},
                    options=_only_changes(flat, self._suggested),
                )
            errors["base"] = "no_status"
            values = flat
        else:
            found = discover(self.hass, self._device_id)
            self._suggested = {str(role): eid for role, eid in found.roles.items()}
            self._suggested[CONF_ALERTS] = found.alerts
            device = dr.async_get(self.hass).async_get(self._device_id) if self._device_id else None
            name = (device.name_by_user or device.name) if device else None
            values = {**self._suggested, CONF_NAME: name or "3D printer"}

        return self.async_show_form(
            step_id="entities",
            data_schema=self.add_suggested_values_to_schema(_schema(True), _nest(values)),
            errors=errors,
            description_placeholders={
                "found": str(len([key for key in self._suggested if key != CONF_ALERTS]))
            },
        )


def _only_changes(values: dict[str, Any], suggested: dict[str, Any]) -> dict[str, Any]:
    """Leave out what was found by itself, so it keeps following the printer.

    A renamed entity or a control that appears later is then picked up too.
    """
    if not values.get(CONF_AUTO_DISCOVER, True):
        return values
    changes = {key: value for key, value in values.items() if value != suggested.get(key)}
    if cleared := [key for key, value in suggested.items() if value and not values.get(key)]:
        changes[CONF_EXCLUDED] = cleared
    return changes


class PrinterOptionsFlow(OptionsFlow):
    """Change which entities make up the printer."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the same form as during setup."""
        found = discover(self.hass, self.config_entry.data.get(CONF_SOURCE_DEVICE))
        suggested: dict[str, Any] = {str(role): eid for role, eid in found.roles.items()}
        suggested[CONF_ALERTS] = found.alerts
        errors: dict[str, str] = {}
        excluded = self.config_entry.options.get(CONF_EXCLUDED, [])
        values = {k: v for k, v in suggested.items() if k not in excluded}
        values.update(self.config_entry.options)
        if not self.config_entry.options.get(CONF_AUTO_DISCOVER, True):
            values = dict(self.config_entry.options)
        if user_input is not None:
            values = _flatten(user_input)
            if values.get(Role.STATUS):
                return self.async_create_entry(data=_only_changes(values, suggested))
            errors["base"] = "no_status"
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(_schema(False), _nest(values)),
            errors=errors,
        )
