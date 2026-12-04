"""Kamera-Entitaet: Live-Bild des Rovers (MJPEG, ca. 8 Bilder/s)."""
from __future__ import annotations

from datetime import timedelta

from homeassistant.components.camera import Camera

from . import mjpeg_response
from .entity import RoverEntity

SCAN_INTERVAL = timedelta(seconds=5)   # Verfuegbarkeit regelmaessig pruefen


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([RoverCamera(entry)])


class RoverCamera(RoverEntity, Camera):
    _attr_name = None            # Entitaet heisst wie das Geraet: camera.appbot_riley
    _attr_should_poll = True

    def __init__(self, entry):
        RoverEntity.__init__(self, entry, "camera")
        Camera.__init__(self)

    @property
    def frame_interval(self) -> float:
        return 0.1

    @property
    def is_streaming(self) -> bool:
        return self.mgr.connected

    async def async_camera_image(self, width=None, height=None) -> bytes | None:
        return self.mgr.jpg

    async def handle_async_mjpeg_stream(self, request):
        return await mjpeg_response(self.mgr, request)
