"""A printer as the integrations register it."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

DOMAIN = "3d_printer"
BAMBU = "bambu_lab"
SERIAL = "22E8TEST"

# domain, key, translation key, state, attributes. From a P2S on firmware that
# does not allow control, so without buttons, fans and numbers.
P2S = [
    ("sensor", "print_status", "print_status", "running", {}),
    ("sensor", "stage", "stage", "changing_filament", {}),
    ("sensor", "subtask_name", "subtask_name", "Phone stand", {}),
    ("sensor", "print_progress", "print_progress", "45", {"unit_of_measurement": "%"}),
    ("sensor", "start_time", "start_time", "2026-12-23T06:00:00+00:00", {}),
    ("sensor", "end_time", "end_time", "2099-12-23T10:00:00+00:00", {}),
    ("sensor", "remaining_time", "remaining_time", "1.2", {"unit_of_measurement": "h"}),
    ("sensor", "current_layer", "current_layer", "210", {}),
    ("sensor", "total_layers", "total_layers", "478", {}),
    ("sensor", "print_weight", "print_weight", "52.56", {"unit_of_measurement": "g"}),
    ("sensor", "nozzle_temp", "nozzle_temp", "219", {"unit_of_measurement": "°C"}),
    ("sensor", "target_nozzle_temp", "target_nozzle_temp", "220", {"unit_of_measurement": "°C"}),
    ("sensor", "bed_temp", "bed_temp", "55", {"unit_of_measurement": "°C"}),
    ("sensor", "target_bed_temp", "target_bed_temp", "55", {"unit_of_measurement": "°C"}),
    ("sensor", "chamber_temp", "chamber_temp", "31", {"unit_of_measurement": "°C"}),
    ("sensor", "speed_profile", "speed_profile", "standard", {}),
    ("sensor", "nozzle_diameter", "nozzle_diameter", "0.4", {"unit_of_measurement": "mm"}),
    ("sensor", "nozzle_type", "nozzle_type", "hardened_steel", {}),
    ("sensor", "total_usage_hours", "total_usage_hours", "912.9", {"unit_of_measurement": "h"}),
    ("sensor", "active_tray", "active_tray", "Generic PLA", {}),
    ("sensor", "gcode_file_downloaded", "gcode_file_downloaded", "x.3mf", {}),
    ("binary_sensor", "door_open", "door_open", "off", {}),
    ("binary_sensor", "hms", "hms_errors", "off", {"Count": 0}),
    ("binary_sensor", "print_error", "print_error", "off", {}),
    ("binary_sensor", "online", "online", "on", {}),
    ("image", "cover_image", "cover_image", "2026-12-23T07:47:14", {"entity_picture": "/api/image_proxy/cover"}),
    ("image", "pick_image", "pick_image", "2026-12-23T07:47:14", {"entity_picture": "/api/image_proxy/pick"}),
    ("camera", "camera", "camera", "streaming", {"entity_picture": "/api/camera_proxy/camera"}),
    ("light", "chamber_light", "chamber_light", "off", {}),
    ("switch", "camera", "camera", "on", {}),
]


def tray(slot: int, name: str, color: str, **extra) -> dict:
    """The attributes of a tray sensor."""
    return {
        "slot": slot, "name": name, "type": name.split()[-1], "color": color, "cols": [color],
        "empty": False, "active": False, "remain": -1, "remain_enabled": True, **extra,
    }  # fmt: skip


AMS = [
    ("sensor", "temperature", "ams_temp", "23", {}),
    ("sensor", "humidity", "humidity", "32", {}),
    ("sensor", "humidity_index", "humidity_index", "3", {}),
    ("sensor", "remaining_drying_time", "remaining_drying_time", "0", {"unit_of_measurement": "h"}),
    ("binary_sensor", "drying", "drying", "off", {}),
    ("binary_sensor", "active_ams", "active_ams", "on", {}),
    ("sensor", "tray_1", "tray", "Generic PLA", tray(1, "Generic PLA", "#F72323FF", active=True)),
    ("sensor", "tray_2", "tray", "Bambu PLA Basic", tray(2, "Bambu PLA", "#161616FF", remain=64)),
    ("sensor", "tray_3", "tray", "Generic PETG", tray(3, "Generic PETG", "#FFFFFFFF")),
    ("sensor", "tray_4", "tray", "Empty", {"slot": 4, "empty": True, "active": False, "name": "Empty", "cols": [], "remain": -1}),
]
SPOOL = [("sensor", "external_spool", "external_spool", "Empty", {"empty": True, "active": False})]


def add_entities(hass: HomeAssistant, platform: str, device_id: str, uid: str, rows) -> dict[str, str]:
    """Register entities and give them a state."""
    registry = er.async_get(hass)
    result = {}
    for domain, key, translation_key, state, attrs in rows:
        entry = registry.async_get_or_create(
            domain, platform, uid.format(key), device_id=device_id,
            translation_key=translation_key, suggested_object_id=f"{device_id[-4:]}_{key}",
            original_device_class="problem" if key in ("hms", "print_error") else None,
        )  # fmt: skip
        hass.states.async_set(entry.entity_id, state, attrs)
        result[f"{domain}.{key}"] = entry.entity_id
    return result


def add_bambu(hass: HomeAssistant) -> tuple[str, dict[str, str]]:
    """A P2S with an AMS 2 Pro and an empty spool holder."""
    config = MockConfigEntry(domain=BAMBU)
    config.add_to_hass(hass)
    devices = dr.async_get(hass)
    printer = devices.async_get_or_create(
        config_entry_id=config.entry_id, identifiers={(BAMBU, SERIAL)}, name=f"P2S_{SERIAL}", model="P2S"
    )
    devices.async_update_device(printer.id, name_by_user="Bambu P2S")
    ids = add_entities(hass, BAMBU, printer.id, SERIAL + "_{}", P2S)
    for identifier, name, uid, rows in (
        ("AMS1", "AMS 2 Pro", f"P2S_{SERIAL}_AMS_AMS1_{{}}", AMS),
        ("spool", "Spool", f"P2S_{SERIAL}_ExternalSpool_{{}}", SPOOL),
    ):
        device = devices.async_get_or_create(
            config_entry_id=config.entry_id, identifiers={(BAMBU, identifier)}, name=name, via_device=(BAMBU, SERIAL)
        )
        ids |= add_entities(hass, BAMBU, device.id, uid, rows)
    return printer.id, ids


async def add_printer(hass: HomeAssistant, device_id: str | None, title="Bambu P2S", **options) -> MockConfigEntry:
    """Set up our own entry on top of a device."""
    entry = MockConfigEntry(domain=DOMAIN, title=title, data={"source_device": device_id}, options=options, unique_id=device_id)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
