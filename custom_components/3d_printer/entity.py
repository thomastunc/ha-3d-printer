"""The printer entity: one entity that combines the entities of a 3D printer."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_ENTITY_PICTURE,
    ATTR_FRIENDLY_NAME,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.event import async_call_later, async_track_state_change_event
from homeassistant.util import dt as dt_util, slugify

from .const import (
    ACTIVE_STATES,
    ATTR_ACTIVE_ALERTS,
    ATTR_ACTIVE_FILAMENT,
    ATTR_ALERT_MESSAGES,
    ATTR_ALERTS,
    ATTR_CURRENT_LAYER,
    ATTR_DOOR,
    ATTR_ENTITIES,
    ATTR_FILAMENT_UNITS,
    ATTR_FINISH_TIME,
    ATTR_JOB_NAME,
    ATTR_PROGRESS,
    ATTR_RAW_STATE,
    ATTR_REMAINING_TIME,
    ATTR_SOURCE_DEVICE,
    ATTR_STAGE,
    ATTR_START_TIME,
    ATTR_TEMP_UNIT,
    ATTR_TOTAL_LAYERS,
    CONF_ALERTS,
    CONF_AUTO_DISCOVER,
    CONF_EXCLUDED,
    CONF_SOURCE_DEVICE,
    DOMAIN,
    TEMPERATURE_ROLES,
    PrinterEntityFeature,
    PrinterState,
    Role,
)
from .discovery import Discovered, FilamentUnit, child_devices, discover

P = PrinterState

# A printing printer changes a temperature about every second. Everything but
# the state itself is written at most this often, to spare the database.
WRITE_INTERVAL = 5

_INVALID = (None, STATE_UNAVAILABLE, STATE_UNKNOWN, "")

# Raw states, lower-cased with spaces and dashes as underscores.
STATE_MAP: dict[str, PrinterState] = {
    # Bambu Lab
    "init": P.PREPARING,
    "slicing": P.PREPARING,
    "prepare": P.PREPARING,
    "running": P.PRINTING,
    "pause": P.PAUSED,
    "finish": P.FINISHED,
    "failed": P.FAILED,
    "idle": P.IDLE,
    "offline": P.OFFLINE,
    # PrusaLink
    "busy": P.PREPARING,
    "ready": P.IDLE,
    "printing": P.PRINTING,
    "paused": P.PAUSED,
    "finished": P.FINISHED,
    "stopped": P.CANCELLED,
    "attention": P.ATTENTION,
    "error": P.ERROR,
    # OctoPrint
    "open_serial": P.OFFLINE,
    "detect_serial": P.OFFLINE,
    "connecting": P.OFFLINE,
    "operational": P.IDLE,
    "starting": P.PREPARING,
    "starting_sd": P.PREPARING,
    "starting_streaming": P.PREPARING,
    "transferring_file": P.PREPARING,
    "printing_sd": P.PRINTING,
    "printing_streaming": P.PRINTING,
    "resuming": P.PRINTING,
    "finishing": P.PRINTING,
    "pausing": P.PAUSED,
    "cancelling": P.CANCELLED,
    "offline_after_error": P.ERROR,
    # Moonraker
    "standby": P.IDLE,
    "complete": P.FINISHED,
    "cancelled": P.CANCELLED,
    # Seen elsewhere
    "canceled": P.CANCELLED,
    "completed": P.FINISHED,
    "done": P.FINISHED,
    "preparing": P.PREPARING,
    "heating": P.PREPARING,
    "off": P.OFFLINE,
    "disconnected": P.OFFLINE,
}

# For raw states nobody has listed: look at the words in it, most telling first.
STATE_WORDS: tuple[tuple[frozenset[str], PrinterState], ...] = (
    (frozenset({"error", "fault", "shutdown"}), P.ERROR),
    (frozenset({"failed", "failure"}), P.FAILED),
    (frozenset({"cancelled", "canceled", "cancelling", "aborted", "stopped"}), P.CANCELLED),
    (frozenset({"paused", "pause", "pausing"}), P.PAUSED),
    (frozenset({"preparing", "preheating", "heating", "leveling", "levelling", "calibrating", "homing", "slicing"}), P.PREPARING),
    (frozenset({"printing", "running", "print"}), P.PRINTING),
    (frozenset({"finished", "completed", "complete", "done"}), P.FINISHED),
    (frozenset({"idle", "standby", "ready", "operational"}), P.IDLE),
    (frozenset({"offline", "disconnected"}), P.OFFLINE),
)

_ICONS: dict[str, Any] = json.loads(
    (Path(__file__).parent / "icons.json").read_text(encoding="utf-8")
)["entity_component"]["_"]

_TIME_FACTORS = {"s": 1, "min": 60, "h": 3600, "d": 86400}


def normalise_state(raw: str) -> str:
    """Map any integration's state onto the printer states."""
    key = raw.strip().lower().replace(" ", "_").replace("-", "_")
    if key in STATE_MAP:
        return STATE_MAP[key]
    words = set(key.split("_"))
    for match, state in STATE_WORDS:
        if words & match:
            return state
    return key


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _usable(state: State | None) -> State | None:
    return None if state is None or state.state in _INVALID else state


class PrinterEntity(Entity):
    """One entity that represents a 3D printer."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    # What the card and dialog need, but nobody looks up afterwards.
    _unrecorded_attributes = frozenset(
        {
            ATTR_ALERTS,
            ATTR_ENTITIES,
            ATTR_FILAMENT_UNITS,
            ATTR_REMAINING_TIME,
            ATTR_SOURCE_DEVICE,
            ATTR_ENTITY_PICTURE,
            *(str(role) for role in TEMPERATURE_ROLES),
        }
    )

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialise from a config entry."""
        self.hass = hass
        conf = {**entry.data, **entry.options}
        self._source_device: str | None = conf.get(CONF_SOURCE_DEVICE)
        self._auto: bool = conf.get(CONF_AUTO_DISCOVER, True)
        self._explicit_roles = {
            Role(key): value
            for key, value in conf.items()
            if key in Role._value2member_map_ and value
        }
        self._excluded: set[str] = set(conf.get(CONF_EXCLUDED) or [])
        self._explicit_alerts: list[str] = list(conf.get(CONF_ALERTS) or [])
        self._attr_unique_id = entry.entry_id
        self._attach_to_device(entry)
        # The name of the entry, also when the source device calls itself P2S_01P00A...
        self.entity_id = f"{DOMAIN}.{slugify(entry.title) or 'printer'}"

        self.roles: dict[Role, str] = {}
        self.alerts: list[str] = []
        self.units: list[FilamentUnit] = []
        self._unsub_states: CALLBACK_TYPE | None = None
        self._unsub_write: CALLBACK_TYPE | None = None
        self._written_state: str | None = None
        self._resolve()

    # ------------------------------------------------------------------ setup

    def _attach_to_device(self, entry: ConfigEntry) -> None:
        if self._source_device and (
            device := dr.async_get(self.hass).async_get(self._source_device)
        ):
            # Link to the printer's own device, so the entity shows up on its page
            # and inherits its area. Device info with its identifiers would make a
            # second device since Home Assistant 2026.
            self.device_entry = device
            return
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name=entry.title, model="3D printer"
        )

    def _resolve(self) -> None:
        found = discover(self.hass, self._source_device)
        if not self._auto:
            # The spools come and go with the device, so those are always looked up.
            found = Discovered(units=found.units)
        self.roles = {
            role: entity_id for role, entity_id in found.roles.items() if role not in self._excluded
        } | self._explicit_roles
        found_alerts = [] if CONF_ALERTS in self._excluded else found.alerts
        self.alerts = self._explicit_alerts or found_alerts
        self.units = found.units
        features = PrinterEntityFeature(0)
        for role, feature in (
            (Role.PAUSE, PrinterEntityFeature.PAUSE),
            (Role.RESUME, PrinterEntityFeature.RESUME),
            (Role.STOP, PrinterEntityFeature.STOP),
        ):
            if role in self.roles:
                features |= feature
        self._attr_supported_features = features

    def _tracked(self) -> set[str]:
        return {
            *self.roles.values(),
            *self.alerts,
            *(entity_id for unit in self.units for entity_id in unit.entities()),
        }

    async def async_added_to_hass(self) -> None:
        """Follow the underlying entities."""
        self._subscribe()
        self._written_state = self._effective_state()  # Home Assistant writes it next
        if self._source_device:
            self.async_on_remove(
                self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._entity_changed)
            )

    async def async_will_remove_from_hass(self) -> None:
        """Stop following."""
        for unsub in (self._unsub_states, self._unsub_write):
            if unsub:
                unsub()
        self._unsub_states = self._unsub_write = None

    def _subscribe(self) -> None:
        if self._unsub_states:
            self._unsub_states()
        self._unsub_states = async_track_state_change_event(
            self.hass, self._tracked(), self._state_changed
        )

    @callback
    def _write(self, _now: datetime | None = None) -> None:
        if self._unsub_write:
            self._unsub_write()
            self._unsub_write = None
        self._written_state = self._effective_state()
        self.async_write_ha_state()

    def _effective_state(self) -> str:
        return (self.state or STATE_UNKNOWN) if self.available else STATE_UNAVAILABLE

    @callback
    def _state_changed(self, _event: Event) -> None:
        """Pass on a new state at once, and collect everything else."""
        if self._effective_state() != self._written_state:
            self._write()
        elif self._unsub_write is None:
            self._unsub_write = async_call_later(self.hass, WRITE_INTERVAL, self._write_later)

    @callback
    def _write_later(self, now: datetime) -> None:
        self._unsub_write = None
        self._write(now)

    @callback
    def _entity_changed(self, event: Event) -> None:
        """Look again when the printer or its AMS gains, loses or renames an entity."""
        entity_id = event.data.get(ATTR_ENTITY_ID)
        entry = er.async_get(self.hass).async_get(entity_id) if entity_id else None
        if entity_id not in self._tracked():
            ours = {self._source_device, *(d.id for d in child_devices(self.hass, self._source_device))}
            if (
                event.data.get("old_entity_id") not in self._tracked()
                and (entry is None or entry.device_id not in ours)
            ):
                return
        before = (self.roles, self.alerts, self.units)
        self._resolve()
        if before != (self.roles, self.alerts, self.units):
            self._subscribe()
            self._write()

    # ---------------------------------------------------------------- helpers

    def _get(self, role: Role) -> State | None:
        """The state behind a role, if it says anything."""
        entity_id = self.roles.get(role)
        return _usable(self.hass.states.get(entity_id)) if entity_id else None

    def _number(self, role: Role) -> float | None:
        return _float(state.state) if (state := self._get(role)) else None

    def _time(self, role: Role) -> datetime | None:
        return dt_util.parse_datetime(state.state) if (state := self._get(role)) else None

    def _duration(self, role: Role) -> float | None:
        if (value := self._number(role)) is None:
            return None
        unit = self._get(role).attributes.get(ATTR_UNIT_OF_MEASUREMENT, "s")
        return value * _TIME_FACTORS.get(unit, 1)

    # ------------------------------------------------------------------ state

    @property
    def available(self) -> bool:
        """Available when the status is."""
        entity_id = self.roles.get(Role.STATUS)
        state = self.hass.states.get(entity_id) if entity_id else None
        return state is not None and state.state != STATE_UNAVAILABLE

    @property
    def state(self) -> str | None:
        """Return the normalised state."""
        status = self._get(Role.STATUS)
        return normalise_state(status.state) if status else None

    @property
    def icon(self) -> str:
        """The frontend does not pick up icons.json for a domain it doesn't know."""
        return _ICONS["state"].get(self.state or "", _ICONS["default"])

    @property
    def entity_picture(self) -> str | None:
        """A picture of what is being printed."""
        if self.state not in ACTIVE_STATES or not (image := self._get(Role.IMAGE)):
            return None
        return image.attributes.get(ATTR_ENTITY_PICTURE)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return everything a card or dialog needs."""
        attrs: dict[str, Any] = {}
        if status := self._get(Role.STATUS):
            attrs[ATTR_RAW_STATE] = status.state

        if name := self._get(Role.JOB_NAME):
            attrs[ATTR_JOB_NAME] = name.state
        if stage := self._get(Role.STAGE):
            attrs[ATTR_STAGE] = stage.state
        if (progress := self._number(Role.PROGRESS)) is not None:
            attrs[ATTR_PROGRESS] = round(progress)
        for role, attr in (
            (Role.CURRENT_LAYER, ATTR_CURRENT_LAYER),
            (Role.TOTAL_LAYERS, ATTR_TOTAL_LAYERS),
        ):
            if (layer := self._number(role)) is not None:
                attrs[attr] = int(layer)
        if start := self._time(Role.START_TIME):
            attrs[ATTR_START_TIME] = start.isoformat()
        attrs.update(self._finish())

        for role in TEMPERATURE_ROLES:
            if (temperature := self._number(role)) is not None:
                attrs[str(role)] = temperature
                attrs[ATTR_TEMP_UNIT] = self._get(role).attributes.get(ATTR_UNIT_OF_MEASUREMENT)

        if door := self._get(Role.DOOR):
            attrs[ATTR_DOOR] = "open" if door.state == STATE_ON else "closed"

        units = [self._unit(unit) for unit in self.units]
        attrs[ATTR_FILAMENT_UNITS] = units
        for slot in (slot for unit in units for slot in unit["slots"]):
            if slot["active"]:
                attrs[ATTR_ACTIVE_FILAMENT] = slot["name"]

        active = [
            alert
            for entity_id in self.alerts
            if (alert := self.hass.states.get(entity_id)) and alert.state == STATE_ON
        ]
        attrs[ATTR_ALERTS] = list(self.alerts)
        attrs[ATTR_ACTIVE_ALERTS] = [alert.entity_id for alert in active]
        attrs[ATTR_ALERT_MESSAGES] = [text for alert in active for text in _messages(alert)]
        attrs[ATTR_ENTITIES] = {str(role): entity_id for role, entity_id in self.roles.items()}
        attrs[ATTR_SOURCE_DEVICE] = self._source_device
        return attrs

    def _finish(self) -> dict[str, Any]:
        """When the print is ready: only while there is one."""
        if self.state not in ACTIVE_STATES:
            return {}
        now = dt_util.utcnow()
        finish = self._time(Role.FINISH_TIME)
        if finish is None:
            if (remaining := self._duration(Role.REMAINING_TIME)) is None:
                return {}
            # Whole minutes, or the finish time would creep with every update.
            finish = (now + timedelta(seconds=remaining + 30)).replace(second=0, microsecond=0)
        return {
            ATTR_FINISH_TIME: finish.isoformat(),
            ATTR_REMAINING_TIME: max(0, int((finish - now).total_seconds())),
        }

    def _unit(self, unit: FilamentUnit) -> dict[str, Any]:
        """An AMS as the dialog shows it."""

        def get(entity_id: str | None) -> State | None:
            return _usable(self.hass.states.get(entity_id)) if entity_id else None

        def number(entity_id: str | None) -> float | None:
            return _float(state.state) if (state := get(entity_id)) else None

        result: dict[str, Any] = {"name": unit.name, "external": unit.external}
        for key, value in (
            ("temperature", number(unit.temperature)),
            ("humidity", number(unit.humidity)),
            ("humidity_index", number(unit.humidity_index)),
        ):
            if value is not None:
                result[key] = value
        if (drying := get(unit.drying)) and drying.state == STATE_ON:
            result["drying"] = True
            if (left := number(unit.drying_remaining)) is not None:
                unit_of = get(unit.drying_remaining).attributes.get(ATTR_UNIT_OF_MEASUREMENT, "h")
                result["drying_remaining"] = int(left * _TIME_FACTORS.get(unit_of, 3600))
        result["slots"] = [
            _slot(entity_id, index, get(entity_id))
            for index, entity_id in enumerate(unit.slots, start=1)
        ]
        return result

    # --------------------------------------------------------------- services

    async def _press(self, role: Role) -> None:
        entity_id = self.roles.get(role)
        if not entity_id:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="role_missing",
                translation_placeholders={"role": str(role)},
            )
        domain = entity_id.split(".", 1)[0]
        await self.hass.services.async_call(
            domain,
            "press" if domain == "button" else "turn_on",
            {ATTR_ENTITY_ID: entity_id},
            blocking=True,
            context=self._context,
        )

    async def async_pause(self) -> None:
        """Pause the print."""
        await self._press(Role.PAUSE)

    async def async_resume(self) -> None:
        """Resume the print."""
        await self._press(Role.RESUME)

    async def async_stop(self) -> None:
        """Stop the print for good."""
        await self._press(Role.STOP)


def _slot(entity_id: str, index: int, state: State | None) -> dict[str, Any]:
    """One spool. The attributes are those of the Bambu Lab tray sensors."""
    attrs = state.attributes if state else {}
    empty = state is None or bool(attrs.get("empty"))
    slot: dict[str, Any] = {
        "entity_id": entity_id,
        "slot": attrs.get("slot", index),
        "empty": empty,
        "active": bool(attrs.get("active")),
    }
    if empty:
        return slot
    slot["name"] = attrs.get("name") or state.state
    slot["type"] = attrs.get("type") or slot["name"]
    slot["colors"] = attrs.get("cols") or ([attrs["color"]] if attrs.get("color") else [])
    # -1 for a spool without a Bambu tag: the printer doesn't know.
    if (remain := _float(attrs.get("remain"))) is not None and remain >= 0 and attrs.get("remain_enabled", True):
        slot["remaining"] = round(remain)
    return slot


def _messages(alert: State) -> list[str]:
    """What an alert says. Bambu Lab puts the text in "error" or "1-Error", "2-Error", ..."""
    texts = [
        str(value)
        for key, value in alert.attributes.items()
        if value and (key.lower() == "error" or key.endswith("-Error"))
    ]
    return texts or [alert.attributes.get(ATTR_FRIENDLY_NAME, alert.entity_id)]
