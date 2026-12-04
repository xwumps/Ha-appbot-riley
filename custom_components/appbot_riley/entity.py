"""Gemeinsame Basis fuer alle Rover-Entitaeten."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .manager import RoverManager


class RoverEntity(Entity):
    _attr_has_entity_name = True

    def __init__(self, entry: ConfigEntry, key: str):
        self.mgr: RoverManager = entry.runtime_data
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id or entry.entry_id)},
            name="Appbot Riley",
            manufacturer="VARRAM / 7links",
            model="Riley Sicherheits-Rover",
        )

    async def async_added_to_hass(self):
        self.mgr.listeners.append(self.async_write_ha_state)

    async def async_will_remove_from_hass(self):
        if self.async_write_ha_state in self.mgr.listeners:
            self.mgr.listeners.remove(self.async_write_ha_state)

    @property
    def available(self) -> bool:
        return self.mgr.connected
