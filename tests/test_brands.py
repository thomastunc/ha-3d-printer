"""Other printers. Keys and unique IDs come from the integrations' source code."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .common import add_entities, add_printer

C = {"unit_of_measurement": "°C"}


async def _printer(hass: HomeAssistant, platform: str, uid: str, rows) -> tuple[dict, dict[str, str]]:
    config = MockConfigEntry(domain=platform)
    config.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(config_entry_id=config.entry_id, identifiers={(platform, "1")}, name="P")
    ids = add_entities(hass, platform, device.id, uid, rows)
    await add_printer(hass, device.id, title="Printer")
    return hass.states.get("3d_printer.printer"), ids


async def test_prusalink(hass: HomeAssistant) -> None:
    """PrusaLink has translation keys."""
    state, _ = await _printer(hass, "prusalink", "abc_{}", [
        ("sensor", "printer.state", "printer_state", "printing", {}),
        ("sensor", "printer.telemetry.temp-bed", "heatbed_temperature", "60", C),
        ("sensor", "printer.telemetry.temp-nozzle", "nozzle_temperature", "215", C),
        ("sensor", "printer.telemetry.target-nozzle", "nozzle_target_temperature", "215", C),
        ("sensor", "job.progress", "progress", "12", {}),
        ("sensor", "job.filename", "filename", "benchy.gcode", {}),
        ("sensor", "job.finish", "print_finish", "2099-01-01T00:00:00+00:00", {}),
        ("camera", "job_preview", "job_preview", "idle", {"entity_picture": "/preview"}),
        ("button", "job.cancel_job", "cancel_job", "unknown", {}),
        ("button", "job.pause_job", "pause_job", "unknown", {}),
        ("button", "job.resume_job", "resume_job", "unknown", {}),
        ("button", "job.continue_job", "continue_job", "unknown", {}),
    ])  # fmt: skip
    a = state.attributes
    assert state.state == "printing"
    assert (a["job_name"], a["progress"], a["bed_temperature"], a["nozzle_target_temperature"]) == ("benchy.gcode", 12, 60, 215)
    assert a["entity_picture"] == "/preview" and a["supported_features"] == 7
    assert "camera" not in a["entities"]


async def test_octoprint(hass: HomeAssistant) -> None:
    """OctoPrint is only recognisable by its unique IDs."""
    state, ids = await _printer(hass, "octoprint", "{}-dev1", [
        ("sensor", "Current State", "status", "printing", {}),
        ("sensor", "Job Percentage", None, "33", {}),
        ("sensor", "Current File", None, "vase.gcode", {}),
        ("sensor", "Estimated Finish Time", None, "2099-01-01T00:00:00+00:00", {}),
        ("sensor", "actual tool0 temp", None, "200", C),
        ("sensor", "target tool0 temp", None, "205", C),
        ("sensor", "actual bed temp", None, "50", C),
        ("button", "Pause Job", None, "unknown", {}),
        ("button", "Resume Job", None, "unknown", {}),
        ("button", "Stop Job", None, "unknown", {}),
        ("button", "Shutdown System", None, "unknown", {}),
    ])  # fmt: skip
    a = state.attributes
    assert state.state == "printing"
    assert (a["job_name"], a["progress"], a["nozzle_temperature"], a["nozzle_target_temperature"]) == ("vase.gcode", 33, 200, 205)
    assert a["entities"]["stop"] == ids["button.Stop Job"]


async def test_moonraker(hass: HomeAssistant) -> None:
    """Klipper. The emergency stop must never be taken for stopping the print."""
    state, ids = await _printer(hass, "moonraker", "entry_{}", [
        ("sensor", "state", "state", "ready", {}),
        ("sensor", "print_state", "print_state", "paused", {}),
        ("sensor", "filename", "filename", "gear.gcode", {}),
        ("sensor", "progress", "progress", "80", {}),
        ("sensor", "print_eta", "print_eta", "2099-01-01T00:00:00+00:00", {}),
        ("sensor", "extruder_temp", "heater_temperature", "240", C),
        ("sensor", "heater_bed_temp", "bed_temperature", "80", C),
        ("camera", "thumbnail", "thumbnail", "idle", {"entity_picture": "/thumb"}),
        ("button", "emergency_stop", "emergency_stop", "unknown", {}),
        ("button", "pause_print", "pause_print", "unknown", {}),
        ("button", "resume_print", "resume_print", "unknown", {}),
        ("button", "cancel_print", "cancel_print", "unknown", {}),
    ])  # fmt: skip
    a = state.attributes
    assert state.state == "paused"
    assert (a["nozzle_temperature"], a["bed_temperature"], a["job_name"]) == (240, 80, "gear.gcode")
    assert a["entities"]["stop"] == ids["button.cancel_print"]
    assert a["entity_picture"] == "/thumb"


async def test_an_unknown_brand(hass: HomeAssistant) -> None:
    """Keywords do the rest."""
    state, ids = await _printer(hass, "some_printer", "xyz_{}", [
        ("sensor", "print_status", None, "Printing", {}),
        ("sensor", "nozzle_temp", None, "210", C),
        ("sensor", "target_nozzle_temp", None, "215", C),
        ("sensor", "bed_temp", None, "60", C),
        ("sensor", "box_temp", None, "35", C),
        ("sensor", "print_progress", None, "7", {}),
        ("sensor", "file_name", None, "cube", {}),
        ("camera", "chamber_camera", None, "idle", {}),
        ("button", "emergency_stop", None, "unknown", {}),
        ("light", "box_light", None, "on", {}),
    ])  # fmt: skip
    a = state.attributes
    assert state.state == "printing"
    assert (a["nozzle_temperature"], a["nozzle_target_temperature"], a["bed_temperature"], a["chamber_temperature"]) == (210, 215, 60, 35)
    assert (a["progress"], a["job_name"]) == (7, "cube")
    assert a["entities"]["camera"] == ids["camera.chamber_camera"]
    assert "stop" not in a["entities"]


async def test_without_a_device(hass: HomeAssistant) -> None:
    """Every entity picked by hand."""
    hass.states.async_set("sensor.x", "printing")
    await add_printer(hass, None, title="Ender", status="sensor.x")
    state = hass.states.get("3d_printer.ender")
    assert state.state == "printing" and state.attributes["filament_units"] == []
