"""Constants for the 3D Printer integration."""

from __future__ import annotations

from enum import IntFlag, StrEnum
from typing import Final

DOMAIN: Final = "3d_printer"

FRONTEND_URL: Final = "/3d_printer_static/3d_printer.js"

CONF_NAME: Final = "name"
CONF_SOURCE_DEVICE: Final = "source_device"
CONF_AUTO_DISCOVER: Final = "auto_discover"
CONF_ALERTS: Final = "alerts"
CONF_EXCLUDED: Final = "excluded"


class PrinterState(StrEnum):
    """Normalised states of a 3D printer."""

    OFFLINE = "offline"
    IDLE = "idle"
    PREPARING = "preparing"
    PRINTING = "printing"
    PAUSED = "paused"
    ATTENTION = "attention"
    FINISHED = "finished"
    CANCELLED = "cancelled"
    FAILED = "failed"
    ERROR = "error"


# A print is on the bed and not done yet.
ACTIVE_STATES: Final = {
    PrinterState.PREPARING,
    PrinterState.PRINTING,
    PrinterState.PAUSED,
    PrinterState.ATTENTION,
}


class PrinterEntityFeature(IntFlag):
    """Supported features, derived from which entities are mapped."""

    PAUSE = 1
    RESUME = 2
    STOP = 4


class Role(StrEnum):
    """What an underlying entity tells about, or does for, the printer."""

    STATUS = "status"
    STAGE = "stage"
    DOOR = "door"

    JOB_NAME = "job_name"
    IMAGE = "image"
    PROGRESS = "progress"
    START_TIME = "start_time"
    FINISH_TIME = "finish_time"
    REMAINING_TIME = "remaining_time"
    CURRENT_LAYER = "current_layer"
    TOTAL_LAYERS = "total_layers"
    WEIGHT = "weight"
    LENGTH = "length"

    NOZZLE = "nozzle_temperature"
    NOZZLE_TARGET = "nozzle_target_temperature"
    NOZZLE_LEFT = "left_nozzle_temperature"
    NOZZLE_LEFT_TARGET = "left_nozzle_target_temperature"
    NOZZLE_RIGHT = "right_nozzle_temperature"
    NOZZLE_RIGHT_TARGET = "right_nozzle_target_temperature"
    BED = "bed_temperature"
    BED_TARGET = "bed_target_temperature"
    CHAMBER = "chamber_temperature"
    CHAMBER_TARGET = "chamber_target_temperature"

    CAMERA = "camera"
    LIGHT = "light"
    SPEED = "speed"
    PAUSE = "pause"
    RESUME = "resume"
    STOP = "stop"

    NOZZLE_SIZE = "nozzle_size"
    NOZZLE_TYPE = "nozzle_type"
    TOTAL_TIME = "total_time"


TEMPERATURE_ROLES: Final = (
    Role.NOZZLE,
    Role.NOZZLE_TARGET,
    Role.NOZZLE_LEFT,
    Role.NOZZLE_LEFT_TARGET,
    Role.NOZZLE_RIGHT,
    Role.NOZZLE_RIGHT_TARGET,
    Role.BED,
    Role.BED_TARGET,
    Role.CHAMBER,
    Role.CHAMBER_TARGET,
)

_BUTTON: Final = ["button", "script"]
_TARGET: Final = ["sensor", "number"]

# Which entity domains may fill a role (used by the config flow selectors).
# Everything that is not listed is a sensor.
ROLE_DOMAINS: Final[dict[Role, list[str]]] = {role: ["sensor"] for role in Role} | {
    Role.DOOR: ["binary_sensor"],
    Role.IMAGE: ["image", "camera"],
    Role.NOZZLE_TARGET: _TARGET,
    Role.NOZZLE_LEFT_TARGET: _TARGET,
    Role.NOZZLE_RIGHT_TARGET: _TARGET,
    Role.BED_TARGET: _TARGET,
    Role.CHAMBER_TARGET: _TARGET,
    Role.CAMERA: ["camera"],
    Role.LIGHT: ["light", "switch"],
    Role.SPEED: ["select", "sensor", "number"],
    Role.PAUSE: _BUTTON,
    Role.RESUME: _BUTTON,
    Role.STOP: _BUTTON,
}

ATTR_JOB_NAME: Final = "job_name"
ATTR_STAGE: Final = "stage"
ATTR_PROGRESS: Final = "progress"
ATTR_START_TIME: Final = "start_time"
ATTR_FINISH_TIME: Final = "finish_time"
ATTR_REMAINING_TIME: Final = "remaining_time"
ATTR_CURRENT_LAYER: Final = "current_layer"
ATTR_TOTAL_LAYERS: Final = "total_layers"
ATTR_TEMP_UNIT: Final = "temperature_unit"
ATTR_DOOR: Final = "door"
ATTR_ACTIVE_FILAMENT: Final = "active_filament"
ATTR_FILAMENT_UNITS: Final = "filament_units"
ATTR_RAW_STATE: Final = "raw_state"
ATTR_ENTITIES: Final = "entities"
ATTR_ALERTS: Final = "alerts"
ATTR_ACTIVE_ALERTS: Final = "active_alerts"
ATTR_ALERT_MESSAGES: Final = "alert_messages"
ATTR_SOURCE_DEVICE: Final = "source_device"
