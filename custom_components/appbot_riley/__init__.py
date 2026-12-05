"""Appbot Riley / 7links Sicherheits-Rover (VARRAM) fuer Home Assistant.

- Kamera-Entitaet (MJPEG), Akku/Station als Sensoren, Licht/Alarm als Schalter,
  Andocken/Abfahren/Aufstehen als Knoepfe, Bildqualitaet als Auswahl.
- Seitenleiste "Rover": Steuerung wie in der App (2 Joysticks, Ton, Sprechen).
"""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

import voluptuous as vol
from aiohttp import web

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import (API, CONF_HOST, CONF_LOGIN, CONF_MAC, CONF_PASSWORD, CONF_WIFI_PASSWORD,
                    CONF_WIFI_SSID, DOMAIN, PANEL_URL, PANEL_VERSION, STATIC_URL)
from .manager import RoverManager

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.CAMERA, Platform.SENSOR, Platform.BINARY_SENSOR,
             Platform.SWITCH, Platform.BUTTON, Platform.SELECT]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


def _mgr(hass: HomeAssistant) -> RoverManager | None:
    return hass.data.get(DOMAIN, {}).get("manager")


async def async_setup(hass: HomeAssistant, config) -> bool:
    hass.data.setdefault(DOMAIN, {})
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_URL, str(Path(__file__).parent / "www"), False)]
    )
    for view in (StatusView, UnlockView, CmdView, StreamView, SnapshotView, AudioView, TalkView):
        hass.http.register_view(view(hass))

    async def _kopf(call: ServiceCall) -> None:
        """Kopf hoch/runter fuer eine feste Zeit (danach stoppt der Motor selbst)."""
        m = _mgr(hass)
        if m is None or m.rover is None:
            raise HomeAssistantError("Rover ist nicht verbunden")
        where = {"hoch": "up", "runter": "down", "stopp": "stop"}[call.data["richtung"]]
        m.rover.head(where, call.data["dauer"])

    hass.services.async_register(DOMAIN, "kopf", _kopf, schema=vol.Schema({
        vol.Required("richtung"): vol.In(["hoch", "runter", "stopp"]),
        vol.Optional("dauer", default=0.5): vol.All(vol.Coerce(float), vol.Range(min=0.05, max=3.0)),
    }))

    fahr_nr = {"n": 0}

    async def _fahren(call: ServiceCall) -> None:
        """Ein kurzes Stueck fahren und danach sicher anhalten. Der Aufruf kehrt erst nach dem
        Stopp zurueck. Zusaetzlich greift der Totmann im Manager (stoppt spaetestens nach 1 s)."""
        m = _mgr(hass)
        if m is None or m.rover is None:
            raise HomeAssistantError("Rover ist nicht verbunden")
        v = call.data["tempo"]
        l, r = {"vor": (v, v), "zurueck": (-v, -v), "links": (-v, v), "rechts": (v, -v)}[call.data["richtung"]]
        dauer = call.data["dauer"]
        fahr_nr["n"] += 1; nr = fahr_nr["n"]
        m.command("drive", {"l": l, "r": r, "ms": dauer * 1000 + 150})
        try:
            await asyncio.sleep(dauer)
        finally:
            if fahr_nr["n"] == nr and m.rover is not None:
                m.command("stop", {})

    hass.services.async_register(DOMAIN, "fahren", _fahren, schema=vol.Schema({
        vol.Required("richtung"): vol.In(["vor", "zurueck", "links", "rechts"]),
        vol.Optional("dauer", default=0.3): vol.All(vol.Coerce(float), vol.Range(min=0.05, max=1.0)),
        vol.Optional("tempo", default=999): vol.All(vol.Coerce(int), vol.Range(min=100, max=999)),
    }))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    d = entry.data
    creds = None
    if d.get(CONF_PASSWORD):    # Anmeldung wie die App, sonst altes Mitschnitt-Paket
        creds = (d[CONF_PASSWORD], d.get(CONF_WIFI_SSID, ""), d.get(CONF_WIFI_PASSWORD, ""))
    mgr = RoverManager(hass.loop, d[CONF_MAC], d.get(CONF_HOST), bytes.fromhex(d[CONF_LOGIN]), creds)
    hass.data[DOMAIN]["manager"] = mgr
    entry.runtime_data = mgr
    mgr.start()
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="appbot-riley-panel",
        sidebar_title="Rover",
        sidebar_icon="mdi:robot-mower",
        module_url=f"{STATIC_URL}/panel.js?v={PANEL_VERSION}",
        require_admin=False,
        config={},
    )
    return True


async def _async_reload(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    frontend.async_remove_panel(hass, PANEL_URL)
    mgr: RoverManager = entry.runtime_data
    await hass.async_add_executor_job(mgr.stop)
    hass.data[DOMAIN].pop("manager", None)
    return ok


# ----------------------------------------------------------------------------
# HTTP-Schnittstelle fuer die Seitenleiste (alles mit HA-Anmeldung)
# ----------------------------------------------------------------------------
class _Base(HomeAssistantView):
    requires_auth = True

    def __init__(self, hass: HomeAssistant):
        self.hass = hass


TOKEN_HEADER = "X-Rover-Token"


def _unlocked(m: RoverManager, request) -> bool:
    return m.token_ok(request.headers.get(TOKEN_HEADER))


class StatusView(_Base):
    url = f"{API}/status"
    name = "api:appbot_riley:status"

    async def get(self, request):
        m = _mgr(self.hass)
        if m is None:
            return self.json({"connected": False})
        s = m.status()
        s["locked"] = m.panel_locked
        s["unlocked"] = _unlocked(m, request)
        return self.json(s)


class UnlockView(_Base):
    """Seitenleiste entsperren: Rover-Passwort -> Token fuer Steuerbefehle."""
    url = f"{API}/unlock"
    name = "api:appbot_riley:unlock"

    async def post(self, request):
        m = _mgr(self.hass)
        if m is None:
            return self.json({"ok": False, "err": "nicht eingerichtet"})
        try:
            q = await request.json()
        except (ValueError, json.JSONDecodeError):
            q = {}
        if q.get("lock"):
            m.lock(request.headers.get(TOKEN_HEADER))
            return self.json({"ok": True})
        r = m.unlock(str(q.get("password", "")))
        if not r["ok"] and r.get("err") == "wrong":
            await asyncio.sleep(1)          # Raten verlangsamen
            user = request.get("hass_user")
            _LOGGER.warning("Rover-Seitenleiste: falsches Passwort (Benutzer %s)", user.name if user else "?")
        return self.json(r)


class CmdView(_Base):
    url = f"{API}/cmd"
    name = "api:appbot_riley:cmd"

    async def post(self, request):
        m = _mgr(self.hass)
        if m is None:
            return self.json({"ok": False, "err": "nicht eingerichtet"})
        if not _unlocked(m, request):
            return self.json({"ok": False, "err": "locked"}, status_code=403)
        try:
            q = await request.json()
        except (ValueError, json.JSONDecodeError):
            q = {}
        return self.json(m.command(str(q.get("c", "")), q))


class TalkView(_Base):
    url = f"{API}/talk"
    name = "api:appbot_riley:talk"

    async def post(self, request):
        m = _mgr(self.hass)
        if m and not _unlocked(m, request):
            return web.Response(status=403, text="gesperrt")
        body = await request.read()
        if m:
            m.talk(body[:8192])
        return web.Response(text="ok")


class SnapshotView(_Base):
    url = f"{API}/snapshot.jpg"
    name = "api:appbot_riley:snapshot"

    async def get(self, request):
        m = _mgr(self.hass)
        if not m or not m.jpg:
            return web.Response(status=503, text="noch kein Bild")
        return web.Response(body=m.jpg, content_type="image/jpeg", headers={"Cache-Control": "no-cache"})


async def mjpeg_response(mgr: RoverManager, request) -> web.StreamResponse:
    """MJPEG-Strom, jedes Bild sofort (Trenner direkt nach dem Bild, damit der Browser nicht wartet)."""
    resp = web.StreamResponse(headers={
        "Content-Type": "multipart/x-mixed-replace; boundary=frame",
        "Cache-Control": "no-cache",
    })
    await resp.prepare(request)
    await resp.write(b"--frame\r\n")
    ev = asyncio.Event()
    mgr.frame_events.add(ev)
    n = -1
    try:
        while True:
            ev.clear()
            if mgr.n == n or mgr.jpg is None:
                try:
                    await asyncio.wait_for(ev.wait(), 10)
                except TimeoutError:
                    continue
            j, n = mgr.jpg, mgr.n
            if j:
                await resp.write(b"Content-Type: image/jpeg\r\nContent-Length: " + str(len(j)).encode()
                                 + b"\r\n\r\n" + j + b"\r\n--frame\r\n")
    except (ConnectionResetError, ConnectionError):
        pass
    finally:
        mgr.frame_events.discard(ev)
    return resp


class StreamView(_Base):
    url = f"{API}/stream.mjpg"
    name = "api:appbot_riley:stream"

    async def get(self, request):
        m = _mgr(self.hass)
        if m is None:
            return web.Response(status=503)
        return await mjpeg_response(m, request)


class AudioView(_Base):
    """Endloser roher PCM-Strom vom Rover-Mikrofon (16 Bit LE, 8000 Hz, mono)."""
    url = f"{API}/audio"
    name = "api:appbot_riley:audio"

    async def get(self, request):
        m = _mgr(self.hass)
        if m is None:
            return web.Response(status=503)
        resp = web.StreamResponse(headers={"Content-Type": "application/octet-stream",
                                           "Cache-Control": "no-cache"})
        await resp.prepare(request)
        ev = asyncio.Event()
        m.audio_events.add(ev)
        pos = m.audio_seq
        try:
            while True:
                ev.clear()
                if m.audio_seq == pos:
                    try:
                        await asyncio.wait_for(ev.wait(), 5)
                    except TimeoutError:
                        continue
                with m.audio_lock:
                    new = m.audio_seq - pos
                    chunk = bytes(m.audio[-new:]) if 0 < new <= len(m.audio) else b""
                    pos = m.audio_seq
                if chunk:
                    await resp.write(chunk)
        except (ConnectionResetError, ConnectionError):
            pass
        finally:
            m.audio_events.discard(ev)
        return resp
