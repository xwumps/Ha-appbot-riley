"""Sensoren: Akku in %, Akkuspannung, Zustand an der Ladestation."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, UnitOfElectricPotential

from . import rover
from .entity import RoverEntity

SCAN_INTERVAL = timedelta(seconds=10)
DOCK = {"n": "frei", "d": "sucht Station", "D": "angedockt", "u": "faehrt ab",
        "f": "Andocken fehlgeschlagen", "s": "Station gesucht"}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([BatterySensor(entry), VoltageSensor(entry), DockSensor(entry)])


class _Poll(RoverEntity, SensorEntity):
    _attr_should_poll = True


class BatterySensor(_Poll):
    _attr_translation_key = "battery"
    _attr_name = "Akku"
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, entry):
        super().__init__(entry, "battery")

    @property
    def native_value(self):
        mv = (self.mgr.asm.status or {}).get("mv")
        return rover.battery_percent(mv) if mv else None


class VoltageSensor(_Poll):
    _attr_name = "Akkuspannung"
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_suggested_display_precision = 2
    _attr_entity_registry_enabled_default = True

    def __init__(self, entry):
        super().__init__(entry, "voltage")

    @property
    def native_value(self):
        mv = (self.mgr.asm.status or {}).get("mv")
        return round(mv / 1000, 3) if mv else None


class DockSensor(_Poll):
    _attr_name = "Ladestation"
    _attr_icon = "mdi:ev-station"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = list(dict.fromkeys(DOCK.values()))

    def __init__(self, entry):
        super().__init__(entry, "dock")

    @property
    def native_value(self):
        d = (self.mgr.asm.status or {}).get("dock")
        return DOCK.get(d) if d else None
