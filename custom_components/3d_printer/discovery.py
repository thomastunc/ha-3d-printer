"""Find the entities of a printer that fill each role.

Discovery runs in two layers, so new brands work without code changes but known
brands are matched precisely:

1. A profile per integration (Bambu Lab, PrusaLink, OctoPrint, Moonraker).
   Profiles match on translation_key and unique_id, which do not depend on the
   user's language or on renamed entities. They were written against the
   integrations' own source code.
2. Keywords in the translation key, unique_id, entity_id and name.

Whatever the user picks in the config flow always wins.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import DOMAIN, ROLE_DOMAINS, Role

R = Role


@dataclass(frozen=True)
class Rule:
    """Match an entity to a role by translation key or by the end or start of its unique ID."""

    role: Role
    keys: tuple[str, ...] = ()
    uid_suffix: tuple[str, ...] = ()
    uid_prefix: tuple[str, ...] = ()

    def matches(self, entry: er.RegistryEntry) -> bool:
        """Whether this rule describes the entity."""
        if entry.domain not in ROLE_DOMAINS[self.role]:
            return False
        uid = entry.unique_id or ""
        return (
            (entry.translation_key or "") in self.keys
            or (bool(self.uid_suffix) and uid.endswith(self.uid_suffix))
            or (bool(self.uid_prefix) and uid.startswith(self.uid_prefix))
        )


# Within a profile the first rule that finds an entity fills the role, so a
# control (a number or select) goes before the sensor that only reports it.
PROFILES: dict[str, tuple[Rule, ...]] = {
    "bambu_lab": (
        Rule(R.STATUS, ("print_status",)),
        Rule(R.STAGE, ("stage",)),
        Rule(R.DOOR, ("door_open",)),
        Rule(R.JOB_NAME, ("subtask_name",)),
        Rule(R.JOB_NAME, ("gcode_file",)),
        Rule(R.IMAGE, ("cover_image",)),
        Rule(R.PROGRESS, ("print_progress",)),
        Rule(R.START_TIME, ("start_time",)),
        Rule(R.FINISH_TIME, ("end_time",)),
        Rule(R.REMAINING_TIME, ("remaining_time",)),
        Rule(R.CURRENT_LAYER, ("current_layer",)),
        Rule(R.TOTAL_LAYERS, ("total_layers",)),
        Rule(R.WEIGHT, ("print_weight",)),
        Rule(R.LENGTH, ("print_length",)),
        Rule(R.NOZZLE, ("nozzle_temp",)),
        Rule(R.NOZZLE_TARGET, ("target_nozzle_temp",)),
        Rule(R.NOZZLE_LEFT, ("left_nozzle_temp",)),
        Rule(R.NOZZLE_LEFT_TARGET, ("left_target_nozzle_temp",)),
        Rule(R.NOZZLE_RIGHT, ("right_nozzle_temp",)),
        Rule(R.NOZZLE_RIGHT_TARGET, ("right_target_nozzle_temp",)),
        Rule(R.BED, ("bed_temp",)),
        Rule(R.BED_TARGET, ("target_bed_temp",)),
        Rule(R.CHAMBER, ("chamber_temp",)),
        Rule(R.CHAMBER_TARGET, ("target_chamber_temp",)),
        Rule(R.CAMERA, uid_suffix=("_camera",)),
        Rule(R.LIGHT, ("chamber_light", "camera_light")),
        Rule(R.SPEED, ("printing_speed",)),
        Rule(R.SPEED, ("speed_profile",)),
        Rule(R.PAUSE, ("pause",)),
        Rule(R.RESUME, ("resume",)),
        Rule(R.STOP, ("stop",)),
        Rule(R.NOZZLE_SIZE, ("nozzle_diameter",)),
        Rule(R.NOZZLE_TYPE, ("nozzle_type",)),
        Rule(R.TOTAL_TIME, ("total_usage_hours",)),
    ),
    "prusalink": (
        Rule(R.STATUS, ("printer_state",)),
        Rule(R.JOB_NAME, ("filename",)),
        Rule(R.IMAGE, ("job_preview",)),
        Rule(R.PROGRESS, ("progress",)),
        Rule(R.START_TIME, ("print_start",)),
        Rule(R.FINISH_TIME, ("print_finish",)),
        Rule(R.NOZZLE, ("nozzle_temperature",)),
        Rule(R.NOZZLE_TARGET, ("nozzle_target_temperature",)),
        Rule(R.BED, ("heatbed_temperature",)),
        Rule(R.BED_TARGET, ("heatbed_target_temperature",)),
        Rule(R.SPEED, ("print_speed",)),
        Rule(R.PAUSE, ("pause_job",)),
        Rule(R.RESUME, ("resume_job",)),
        Rule(R.STOP, ("cancel_job",)),
        Rule(R.NOZZLE_SIZE, ("nozzle_diameter",)),
    ),
    "octoprint": (
        Rule(R.STATUS, uid_prefix=("Current State-",)),
        Rule(R.JOB_NAME, uid_prefix=("Current File-",)),
        Rule(R.PROGRESS, uid_prefix=("Job Percentage-",)),
        Rule(R.START_TIME, uid_prefix=("Start Time-",)),
        Rule(R.FINISH_TIME, uid_prefix=("Estimated Finish Time-",)),
        Rule(R.NOZZLE, uid_prefix=("actual tool0 temp-",)),
        Rule(R.NOZZLE_TARGET, uid_suffix=("_tool0_temperature",)),
        Rule(R.NOZZLE_TARGET, uid_prefix=("target tool0 temp-",)),
        Rule(R.BED, uid_prefix=("actual bed temp-",)),
        Rule(R.BED_TARGET, uid_suffix=("_bed_temperature",)),
        Rule(R.BED_TARGET, uid_prefix=("target bed temp-",)),
        Rule(R.PAUSE, uid_prefix=("Pause Job-",)),
        Rule(R.RESUME, uid_prefix=("Resume Job-",)),
        Rule(R.STOP, uid_prefix=("Stop Job-",)),
    ),
    # Klipper
    "moonraker": (
        Rule(R.STATUS, ("print_state",)),
        Rule(R.STAGE, ("display_message",)),
        Rule(R.JOB_NAME, ("filename",)),
        Rule(R.IMAGE, uid_suffix=("_thumbnail",)),
        Rule(R.PROGRESS, ("progress",)),
        Rule(R.FINISH_TIME, ("print_eta",)),
        Rule(R.REMAINING_TIME, ("print_time_left",)),
        Rule(R.CURRENT_LAYER, ("current_layer",)),
        Rule(R.TOTAL_LAYERS, ("total_layer",)),
        Rule(R.NOZZLE, uid_suffix=("_extruder_temp",)),
        Rule(R.BED, uid_suffix=("_heater_bed_temp",)),
        Rule(R.PAUSE, ("pause_print",)),
        Rule(R.RESUME, ("resume_print",)),
        Rule(R.STOP, ("cancel_print",)),
        Rule(R.TOTAL_TIME, ("total_print_time",)),
    ),
}

# Layer 2. All words of one group must appear; the most specific groups go first.
KEYWORDS: tuple[tuple[Role, tuple[tuple[str, ...], ...]], ...] = (
    (R.NOZZLE_TARGET, (("nozzle", "target"), ("extruder", "target"), ("hotend", "target"), ("tool0", "target"))),
    (R.BED_TARGET, (("bed", "target"),)),
    (R.CHAMBER_TARGET, (("chamber", "target"), ("enclosure", "target"))),
    (R.NOZZLE, (("nozzle", "temp"), ("extruder", "temp"), ("hotend", "temp"), ("tool0", "temp"))),
    (R.BED, (("bed", "temp"),)),
    (R.CHAMBER, (("chamber", "temp"), ("enclosure", "temp"), ("box", "temp"))),
    (R.STATUS, (("print", "status"), ("print", "state"), ("current", "state"), ("current", "status"))),
    (R.CURRENT_LAYER, (("current", "layer"),)),
    (R.TOTAL_LAYERS, (("total", "layer"),)),
    (R.REMAINING_TIME, (("remaining", "time"), ("time", "left"))),
    (R.FINISH_TIME, (("finish", "time"), ("end", "time"), ("eta",))),
    (R.PROGRESS, (("progress",), ("percent", "complete"))),
    (R.JOB_NAME, (("file", "name"), ("filename",), ("job", "name"), ("task", "name"))),
    (R.IMAGE, (("thumbnail",), ("cover", "image"), ("preview",))),
    (R.CAMERA, (("camera",), ("webcam",), ("stream",))),
    (R.PAUSE, (("pause",),)),
    (R.RESUME, (("resume",),)),
    (R.STOP, (("cancel",), ("stop", "print"))),
    (R.LIGHT, (("light",), ("led",))),
    (R.DOOR, (("door",),)),
)


@dataclass
class FilamentUnit:
    """A filament changer such as an AMS, or the holder for an external spool."""

    name: str
    external: bool = False
    slots: list[str] = field(default_factory=list)
    temperature: str | None = None
    humidity: str | None = None
    humidity_index: str | None = None
    drying: str | None = None
    drying_remaining: str | None = None

    def entities(self) -> list[str]:
        """Every entity this unit is built from."""
        extra = (
            self.temperature,
            self.humidity,
            self.humidity_index,
            self.drying,
            self.drying_remaining,
        )
        return [*self.slots, *(entity_id for entity_id in extra if entity_id)]


@dataclass
class Discovered:
    """What was found on a source device."""

    roles: dict[Role, str] = field(default_factory=dict)
    alerts: list[str] = field(default_factory=list)
    units: list[FilamentUnit] = field(default_factory=list)


def _entries(hass: HomeAssistant, device_id: str) -> list[er.RegistryEntry]:
    """The enabled entities of a device, without our own."""
    entries = er.async_entries_for_device(er.async_get(hass), device_id)
    return sorted((e for e in entries if e.domain != DOMAIN), key=lambda e: e.entity_id)


def child_devices(hass: HomeAssistant, device_id: str) -> list[dr.DeviceEntry]:
    """Devices connected through the printer, such as an AMS."""
    registry = dr.async_get(hass)
    if (printer := registry.async_get(device_id)) is None:
        return []
    # Home Assistant went from a set of config entries per device to a single one.
    if hasattr(printer, "config_entry_id"):
        entry_ids = {printer.config_entry_id}
    else:
        entry_ids = printer.config_entries
    return [
        device
        for entry_id in entry_ids
        for device in dr.async_entries_for_config_entry(registry, entry_id)
        if device.via_device_id == device_id
    ]


# What the entities of an AMS are, by translation key.
_BAMBU_UNIT_FIELDS = {
    "ams_temp": "temperature",
    "humidity": "humidity",
    "humidity_index": "humidity_index",
    "drying": "drying",
    "remaining_drying_time": "drying_remaining",
}


def _slot_order(entry: er.RegistryEntry) -> tuple[int, str]:
    tail = (entry.unique_id or "").rsplit("_", 1)[-1]
    return (int(tail) if tail.isdigit() else 0, entry.entity_id)


def _bambu_unit(device: dr.DeviceEntry, entries: Iterable[er.RegistryEntry]) -> FilamentUnit | None:
    unit = FilamentUnit(name=device.name_by_user or device.name or device.model or "AMS")
    slots: list[er.RegistryEntry] = []
    for entry in entries:
        key = entry.translation_key or ""
        if entry.domain == "sensor" and key in ("tray", "external_spool"):
            slots.append(entry)
            unit.external = unit.external or key == "external_spool"
        elif key in _BAMBU_UNIT_FIELDS:
            setattr(unit, _BAMBU_UNIT_FIELDS[key], entry.entity_id)
    if not slots:
        return None
    unit.slots = [entry.entity_id for entry in sorted(slots, key=_slot_order)]
    return unit


def _haystack(entry: er.RegistryEntry) -> str:
    parts = (entry.translation_key, entry.unique_id, entry.entity_id, entry.original_name)
    return " ".join(part for part in parts if part).lower()


def discover(hass: HomeAssistant, device_id: str | None) -> Discovered:
    """Map the entities of a printer, and of what hangs off it, to roles."""
    found = Discovered()
    if not device_id:
        return found

    entries = _entries(hass, device_id)
    found.alerts = [
        e.entity_id
        for e in entries
        if e.domain == "binary_sensor" and (e.device_class or e.original_device_class) == "problem"
    ]

    known = [e for e in entries if e.platform in PROFILES]
    for platform in dict.fromkeys(e.platform for e in known):
        for rule in PROFILES[platform]:
            if rule.role in found.roles:
                continue
            for entry in known:
                if entry.platform == platform and rule.matches(entry):
                    found.roles[rule.role] = entry.entity_id
                    break

    # Keywords are guesses, so only for integrations that have no profile, and
    # each entity is used once.
    used: set[str] = set(found.roles.values())
    guesses = [(e, _haystack(e)) for e in entries if e.platform not in PROFILES]
    for role, groups in KEYWORDS:
        if role in found.roles:
            continue
        for words in groups:
            match = next(
                (
                    e.entity_id
                    for e, hay in guesses
                    if e.entity_id not in used
                    and e.domain in ROLE_DOMAINS[role]
                    and all(word in hay for word in words)
                ),
                None,
            )
            if match:
                found.roles[role] = match
                used.add(match)
                break

    for device in child_devices(hass, device_id):
        children = [e for e in _entries(hass, device.id) if e.platform == "bambu_lab"]
        if children and (unit := _bambu_unit(device, children)):
            found.units.append(unit)
    # The changers first, then the loose spools.
    found.units.sort(key=lambda unit: (unit.external, unit.name))
    return found


def find_printers(hass: HomeAssistant) -> list[str]:
    """Devices that are certainly a printer: a known integration reports its status."""
    devices: list[str] = []
    for entry in er.async_get(hass).entities.values():
        if entry.device_id is None or entry.disabled_by or entry.device_id in devices:
            continue
        rules = PROFILES.get(entry.platform, ())
        if any(rule.role is R.STATUS and rule.matches(entry) for rule in rules):
            devices.append(entry.device_id)
    return devices
