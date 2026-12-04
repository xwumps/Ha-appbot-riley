"""Knoepfe: zur Ladestation fahren, abfahren, abbrechen, aufstehen."""
from __future__ import annotations

from homeassistant.components.button import ButtonEntity

from .entity import RoverEntity

BUTTONS = [
    ("dock", "Zur Ladestation", "mdi:home-import-outline"),
    ("undock", "Von Station abfahren", "mdi:home-export-outline"),
    ("cancel", "Andocken abbrechen", "mdi:close-octagon-outline"),
    ("standup", "Aufstehen", "mdi:arrow-up-bold-box-outline"),
]


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RoverButton(entry, *b) for b in BUTTONS])


class RoverButton(RoverEntity, ButtonEntity):
    _attr_should_poll = False

    def __init__(self, entry, cmd, name, icon):
        super().__init__(entry, cmd)
        self._cmd = cmd
        self._attr_name = name
        self._attr_icon = icon

    async def async_press(self) -> None:
        self.mgr.command(self._cmd, {})
