"""Schalter: Licht/Nachtsicht-LED und Bewegungsalarm."""
from __future__ import annotations

from homeassistant.components.switch import SwitchEntity

from .entity import RoverEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LightSwitch(entry), AlertSwitch(entry)])


class LightSwitch(RoverEntity, SwitchEntity):
    _attr_name = "Licht"
    _attr_icon = "mdi:car-light-high"
    _attr_should_poll = False

    def __init__(self, entry):
        super().__init__(entry, "light")

    @property
    def is_on(self):
        return self.mgr.light

    async def async_turn_on(self, **kwargs):
        self.mgr.command("light", {"on": True}); self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        self.mgr.command("light", {"on": False}); self.async_write_ha_state()


class AlertSwitch(RoverEntity, SwitchEntity):
    _attr_name = "Bewegungsalarm"
    _attr_icon = "mdi:motion-sensor"
    _attr_should_poll = False

    def __init__(self, entry):
        super().__init__(entry, "alert")

    @property
    def is_on(self):
        return self.mgr.alert

    async def async_turn_on(self, **kwargs):
        self.mgr.command("alert", {"on": True}); self.async_write_ha_state()

    async def async_turn_off(self, **kwargs):
        self.mgr.command("alert", {"on": False}); self.async_write_ha_state()
