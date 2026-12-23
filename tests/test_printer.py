"""Tests against entities shaped like those of a real Bambu Lab P2S."""

from __future__ import annotations

from datetime import timedelta
from importlib import import_module

import pytest

from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

from .common import BAMBU, DOMAIN, SERIAL, add_bambu, add_entities, add_printer, tray

ENTITY = "3d_printer.bambu_p2s"


async def _settle(hass: HomeAssistant) -> None:
    """Let the collected updates through."""
    await hass.async_block_till_done()
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done()


async def test_a_running_print(hass: HomeAssistant) -> None:
    """Everything about the print is on one entity."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    state = hass.states.get(ENTITY)
    assert state.state == "printing"
    a = state.attributes
    assert a["job_name"] == "Phone stand"
    assert a["stage"] == "changing_filament"
    assert (a["progress"], a["current_layer"], a["total_layers"]) == (45, 210, 478)
    assert a["finish_time"] == "2099-12-23T10:00:00+00:00"
    assert (a["nozzle_temperature"], a["nozzle_target_temperature"]) == (219, 220)
    assert (a["bed_temperature"], a["bed_target_temperature"], a["chamber_temperature"]) == (55, 55, 31)
    assert a["door"] == "closed"
    assert a["entity_picture"] == "/api/image_proxy/cover"
    assert a["icon"] == "mdi:printer-3d-nozzle"
    assert a["entities"]["camera"] == ids["camera.camera"]
    assert a["entities"]["light"] == ids["light.chamber_light"]
    assert a["entities"]["speed"] == ids["sensor.speed_profile"]
    assert a["supported_features"] == 0


async def test_it_sits_on_the_printers_own_device(hass: HomeAssistant) -> None:
    """So it follows the printer's area."""
    device_id, _ = add_bambu(hass)
    await add_printer(hass, device_id)
    assert er.async_get(hass).async_get(ENTITY).device_id == device_id


async def test_the_ams_and_its_spools(hass: HomeAssistant) -> None:
    """The AMS comes first, the external spool last."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    a = hass.states.get(ENTITY).attributes
    ams, spool = a["filament_units"]
    assert (ams["name"], ams["external"], ams["temperature"], ams["humidity"]) == ("AMS 2 Pro", False, 23, 32)
    assert "drying" not in ams
    assert [slot["empty"] for slot in ams["slots"]] == [False, False, False, True]
    assert [slot["slot"] for slot in ams["slots"]] == [1, 2, 3, 4]
    first, second, *_ = ams["slots"]
    assert first["active"] and first["type"] == "PLA" and first["colors"] == ["#F72323FF"]
    assert "remaining" not in first  # -1: a spool without a tag
    assert second["remaining"] == 64
    assert a["active_filament"] == "Generic PLA"
    assert spool["external"] and spool["slots"][0]["empty"]

    hass.states.async_set(ids["binary_sensor.drying"], "on")
    hass.states.async_set(ids["sensor.remaining_drying_time"], "2.5", {"unit_of_measurement": "h"})
    hass.states.async_set(ids["sensor.tray_1"], "Generic PLA", tray(1, "Generic PLA", "#F72323FF"))
    await _settle(hass)
    a = hass.states.get(ENTITY).attributes
    assert a["filament_units"][0]["drying"] and a["filament_units"][0]["drying_remaining"] == 9000
    assert "active_filament" not in a


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("prepare", "preparing"), ("slicing", "preparing"), ("pause", "paused"), ("finish", "finished"),
        ("failed", "failed"), ("idle", "idle"), ("offline", "offline"), ("unknown", "unknown"),
        ("unavailable", "unavailable"),
        # Others
        ("Operational", "idle"), ("attention", "attention"), ("standby", "idle"), ("complete", "finished"),
        ("cancelled", "cancelled"), ("printing_sd", "printing"), ("Bed leveling", "preparing"),
        ("filament error", "error"),
    ],
)  # fmt: skip
async def test_states(hass: HomeAssistant, raw: str, expected: str) -> None:
    """Every integration has its own words."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    hass.states.async_set(ids["sensor.print_status"], raw)
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY).state == expected


async def test_a_finished_print_has_no_finish_time_or_picture(hass: HomeAssistant) -> None:
    """They are about the print that runs."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    hass.states.async_set(ids["sensor.print_status"], "finish")
    await hass.async_block_till_done()
    a = hass.states.get(ENTITY).attributes
    assert "finish_time" not in a and "remaining_time" not in a and "entity_picture" not in a
    assert a["job_name"] == "Phone stand"


async def test_the_finish_time_follows_from_the_remaining_time(hass: HomeAssistant) -> None:
    """For printers that only tell how long it takes."""
    device_id, ids = add_bambu(hass)
    hass.states.async_set(ids["sensor.end_time"], "unknown")
    await add_printer(hass, device_id)
    finish = dt_util.parse_datetime(hass.states.get(ENTITY).attributes["finish_time"])
    assert abs((finish - dt_util.utcnow()).total_seconds() - 1.2 * 3600) < 90


async def test_alerts_carry_their_text(hass: HomeAssistant) -> None:
    """What Bambu Lab says about it, or else the name of the sensor."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    assert hass.states.get(ENTITY).attributes["active_alerts"] == []
    hass.states.async_set(
        ids["binary_sensor.hms"], "on", {"Count": 1, "1-Code": "HMS_0300", "1-Error": "The nozzle is clogged.", "1-Wiki": "https://x"}
    )
    hass.states.async_set(ids["binary_sensor.print_error"], "on", {"friendly_name": "Print error"})
    await _settle(hass)
    a = hass.states.get(ENTITY).attributes
    assert len(a["active_alerts"]) == 2
    assert sorted(a["alert_messages"]) == ["Print error", "The nozzle is clogged."]


async def test_only_the_state_is_written_at_once(hass: HomeAssistant) -> None:
    """Temperatures change all the time, and every write ends up in the database."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    unit = {"unit_of_measurement": "°C"}
    for temperature in (218, 217, 216):
        hass.states.async_set(ids["sensor.nozzle_temp"], str(temperature), unit)
        await hass.async_block_till_done()
    assert hass.states.get(ENTITY).attributes["nozzle_temperature"] == 219
    await _settle(hass)
    assert hass.states.get(ENTITY).attributes["nozzle_temperature"] == 216
    hass.states.async_set(ids["sensor.nozzle_temp"], "215", unit)
    hass.states.async_set(ids["sensor.print_status"], "pause")
    await hass.async_block_till_done()
    state = hass.states.get(ENTITY)
    assert (state.state, state.attributes["nozzle_temperature"]) == ("paused", 215)


async def test_controls_appear_once_the_printer_allows_them(hass: HomeAssistant) -> None:
    """Bambu Lab adds the buttons after switching on developer mode."""
    device_id, _ = add_bambu(hass)
    await add_printer(hass, device_id)
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(DOMAIN, "pause", {"entity_id": ENTITY}, blocking=True)
    buttons = [("button", key, key, "unknown", {}) for key in ("pause", "resume", "stop")]
    ids = add_entities(hass, BAMBU, device_id, SERIAL + "_{}", buttons)
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY).attributes["supported_features"] == 7
    presses = async_mock_service(hass, "button", "press")
    for action in ("pause", "resume", "stop"):
        await hass.services.async_call(DOMAIN, action, {"entity_id": ENTITY}, blocking=True)
    assert [call.data["entity_id"] for call in presses] == [ids[f"button.{key}"] for key in ("pause", "resume", "stop")]


async def test_a_renamed_entity_is_followed(hass: HomeAssistant) -> None:
    """Nothing breaks when the user tidies up names."""
    device_id, ids = add_bambu(hass)
    await add_printer(hass, device_id)
    er.async_get(hass).async_update_entity(ids["sensor.print_status"], new_entity_id="sensor.my_status")
    hass.states.async_set("sensor.my_status", "pause")
    await _settle(hass)
    assert hass.states.get(ENTITY).state == "paused"


async def test_set_up_by_hand(hass: HomeAssistant) -> None:
    """The form suggests the printer and its entities, and keeps only changes."""
    device_id, ids = add_bambu(hass)
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    key = next(iter(flow["data_schema"].schema))
    assert key.description["suggested_value"] == device_id
    flow = await hass.config_entries.flow.async_configure(flow["flow_id"], {"source_device": device_id})
    assert flow["step_id"] == "entities" and flow["errors"] == {}
    empty = {"printer": {}, "job": {}, "temperatures": {}}
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"name": "Bambu P2S", "auto_discover": True, **empty}
    )
    assert flow["errors"] == {"base": "no_status"}

    find = import_module("custom_components.3d_printer.discovery").discover
    roles = {str(role): entity_id for role, entity_id in find(hass, device_id).roles.items()}
    form = import_module("custom_components.3d_printer.config_flow")
    filled = form._nest(roles | {"alerts": find(hass, device_id).alerts})
    del filled["printer"]["light"]
    filled["job"]["job_name"] = ids["sensor.active_tray"]
    flow = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"name": "Bambu P2S", "auto_discover": True, **filled}
    )
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    entry = flow["result"]
    assert entry.options == {"auto_discover": True, "job_name": ids["sensor.active_tray"], "excluded": ["light"]}
    await hass.async_block_till_done()
    a = hass.states.get(ENTITY).attributes
    assert a["job_name"] == "Generic PLA" and "light" not in a["entities"]

    # The options start from what is used now, and can put the light back.
    options = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = options["data_schema"].schema["printer"].schema.schema
    light = next(key for key in suggested if key == "light")
    assert not (light.description or {}).get("suggested_value")
    filled["printer"]["light"] = ids["light.chamber_light"]
    await hass.config_entries.options.async_configure(options["flow_id"], {"auto_discover": True, **filled})
    await hass.async_block_till_done()
    assert hass.states.get(ENTITY).attributes["entities"]["light"] == ids["light.chamber_light"]

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    again = await hass.config_entries.flow.async_configure(again["flow_id"], {"source_device": device_id})
    assert (again["type"], again["reason"]) == (FlowResultType.ABORT, "already_configured")


async def test_unload(hass: HomeAssistant) -> None:
    """Removing it leaves the printer alone."""
    device_id, ids = add_bambu(hass)
    entry = await add_printer(hass, device_id)
    hass.states.async_set(ids["sensor.nozzle_temp"], "200")
    await hass.async_block_till_done()
    assert await hass.config_entries.async_remove(entry.entry_id)
    await _settle(hass)
    assert hass.states.get(ENTITY) is None
    assert hass.states.get(ids["sensor.print_status"]).state == "running"
