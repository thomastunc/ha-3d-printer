"""3D Printer: one entity per 3D printer, with its own dialog."""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.entity_component import EntityComponent
from homeassistant.helpers.typing import ConfigType
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, FRONTEND_URL, PrinterEntityFeature as F
from .entity import PrinterEntity

_LOGGER = logging.getLogger(__name__)

DATA_COMPONENT: HassKey[EntityComponent[PrinterEntity]] = HassKey(DOMAIN)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the entity component, its actions and the frontend."""
    component = hass.data[DATA_COMPONENT] = EntityComponent[PrinterEntity](
        _LOGGER, DOMAIN, hass
    )
    await component.async_setup(config)

    component.async_register_entity_service("pause", None, "async_pause", [F.PAUSE])
    component.async_register_entity_service("resume", None, "async_resume", [F.RESUME])
    component.async_register_entity_service("stop", None, "async_stop", [F.STOP])

    await _async_register_frontend(hass)
    return True


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve the dialog, and load it on every dashboard."""
    if hass.http is None:  # e.g. in tests
        return
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    path = Path(__file__).parent / "frontend" / "3d_printer.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FRONTEND_URL, str(path), cache_headers=False)]
    )
    # A hash of the file in the URL, so browsers load a new version right after an update.
    digest = await hass.async_add_executor_job(
        lambda: hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    )
    add_extra_js_url(hass, f"{FRONTEND_URL}?v={digest}")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up one printer."""
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return await hass.data[DATA_COMPONENT].async_setup_entry(entry)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload one printer."""
    return await hass.data[DATA_COMPONENT].async_unload_entry(entry)


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
