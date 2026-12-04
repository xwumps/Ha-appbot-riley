"""Binaersensoren: laedt gerade, Verbindung zum Rover."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory

from .entity import RoverEntity

SCAN_INTERVAL = timedelta(seconds=10)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ChargingSensor(entry), ConnectedSensor(entry)])


class ChargingSensor(RoverEntity, BinarySensorEntity):
    _attr_name = "Lädt"
    _attr_device_class = BinarySensorDeviceClass.BATTERY_CHARGING
    _attr_should_poll = True

    def __init__(self, entry):
        super().__init__(entry, "charging")

    @property
    def is_on(self):
        return bool((self.mgr.asm.status or {}).get("charging"))


class ConnectedSensor(RoverEntity, BinarySensorEntity):
    _attr_name = "Verbindung"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = True

    def __init__(self, entry):
        super().__init__(entry, "connected")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self):
        return self.mgr.connected

    @property
    def extra_state_attributes(self):
        return {"ip": self.mgr.ip, "bilder_pro_sekunde": round(self.mgr.fps, 1)}
