"""Auswahl: Bildqualitaet (wie die 3 Stufen in der App)."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity

from .const import QUALITY_OPTIONS
from .entity import RoverEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([QualitySelect(entry)])


class QualitySelect(RoverEntity, SelectEntity):
    _attr_name = "Bildqualität"
    _attr_icon = "mdi:high-definition"
    _attr_options = QUALITY_OPTIONS
    _attr_should_poll = False

    def __init__(self, entry):
        super().__init__(entry, "quality")

    @property
    def available(self) -> bool:
        return True

    @property
    def current_option(self):
        return QUALITY_OPTIONS[self.mgr.quality]

    async def async_select_option(self, option: str) -> None:
        self.mgr.command("quality", {"q": QUALITY_OPTIONS.index(option)})
        self.async_write_ha_state()
