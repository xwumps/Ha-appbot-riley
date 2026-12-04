"""Einrichtung ueber die Oberflaeche.

Einrichten: MAC, Geraete-Kennung, Rover-Passwort + WLAN des Rovers (Anmeldung wie die App).
Konfigurieren: Anmeldedaten aendern und das Rover-Passwort neu setzen.
"""
from __future__ import annotations

import asyncio
import re

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .const import (CONF_CURRENT_PASSWORD, CONF_HOST, CONF_LOGIN, CONF_MAC, CONF_NEW_PASSWORD,
                    CONF_PASSWORD, CONF_WIFI_PASSWORD, CONF_WIFI_SSID, DOMAIN)
from .login import LoginError, relay_login

_PW = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _norm_mac(mac: str) -> str:
    h = re.sub(r"[^0-9a-f]", "", mac.lower())
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""


def _norm_login(text: str) -> str:
    """Geraete-Kennung: 12 Byte (24 Hex-Zeichen) oder ein ganzes Paket der App an Port 12321."""
    h = re.sub(r"[^0-9a-f]", "", text.lower())
    if len(h) == 24:
        return h
    if len(h) % 2 or len(h) < 64 or h[24:28] != "0404":
        return ""
    return h


def _valid_pw(pw: str) -> bool:
    return 4 <= len(pw) <= 16 and all(33 <= ord(c) < 127 for c in pw)


def _verify(header_hex: str, password: str, ssid: str, wifi_pw: str) -> str:
    """Rover prueft Passwort + WLAN-Daten ("ok" auch wenn er gerade belegt ist)."""
    try:
        relay_login(bytes.fromhex(header_hex)[:12], password, ssid, wifi_pw, timeout=15)
        return "ok"
    except LoginError as err:
        return "ok" if err.code == "busy" else err.code
    except Exception:  # noqa: BLE001
        return "no_answer"


_ERR_FIELD = {"wrong_password": CONF_PASSWORD, "wrong_wifi": CONF_WIFI_SSID}


class RileyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return RileyOptionsFlow()

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            mac = _norm_mac(user_input[CONF_MAC])
            login = _norm_login(user_input[CONF_LOGIN])
            if not mac:
                errors[CONF_MAC] = "invalid_mac"
            elif not login:
                errors[CONF_LOGIN] = "invalid_login"
            elif len(login) == 24 and not user_input.get(CONF_PASSWORD):
                errors[CONF_PASSWORD] = "password_required"
            else:
                await self.async_set_unique_id(mac.replace(":", ""))
                self._abort_if_unique_id_configured()
                res = "ok"
                if user_input.get(CONF_PASSWORD):
                    res = await self.hass.async_add_executor_job(
                        _verify, login, user_input[CONF_PASSWORD],
                        user_input.get(CONF_WIFI_SSID, ""), user_input.get(CONF_WIFI_PASSWORD, ""))
                if res != "ok":
                    if res == "wrong_password":
                        await asyncio.sleep(1)
                    errors[_ERR_FIELD.get(res, "base")] = res
                    return self.async_show_form(step_id="user", data_schema=self._user_schema(user_input),
                                                errors=errors)
                data = {CONF_MAC: mac, CONF_LOGIN: login}
                for k in (CONF_PASSWORD, CONF_WIFI_SSID, CONF_WIFI_PASSWORD):
                    if user_input.get(k):
                        data[k] = user_input[k]
                if user_input.get(CONF_HOST):
                    data[CONF_HOST] = user_input[CONF_HOST].strip()
                return self.async_create_entry(title="Appbot Riley", data=data)
        return self.async_show_form(step_id="user", data_schema=self._user_schema(user_input), errors=errors)

    @staticmethod
    def _user_schema(u=None):
        u = u or {}
        sv = lambda k: {"suggested_value": u.get(k)}   # noqa: E731
        return vol.Schema({
            vol.Required(CONF_MAC, description=sv(CONF_MAC)): str,
            vol.Required(CONF_LOGIN, description=sv(CONF_LOGIN)): str,
            vol.Optional(CONF_PASSWORD): _PW,
            vol.Optional(CONF_WIFI_SSID, description=sv(CONF_WIFI_SSID)): str,
            vol.Optional(CONF_WIFI_PASSWORD): _PW,
            vol.Optional(CONF_HOST, description=sv(CONF_HOST)): str,
        })


class RileyOptionsFlow(OptionsFlow):
    """Anmeldedaten aendern und Rover-Passwort neu setzen.

    Jede Aenderung braucht das aktuelle Rover-Passwort, und das prueft der Rover selbst.
    Nichts wird vorausgefuellt, das gespeicherte Passwort wird nie angezeigt.
    """

    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        mgr = entry.runtime_data
        d = entry.data
        errors = {}
        if user_input is not None:
            cur = user_input.get(CONF_CURRENT_PASSWORD, "")
            ssid = user_input.get(CONF_WIFI_SSID) or d.get(CONF_WIFI_SSID, "")
            wpw = user_input.get(CONF_WIFI_PASSWORD) or d.get(CONF_WIFI_PASSWORD, "")
            new = user_input.get(CONF_NEW_PASSWORD, "")
            if mgr.pw_wait():
                errors["base"] = "blocked"
            elif new and not _valid_pw(new):
                errors[CONF_NEW_PASSWORD] = "invalid_new_password"
            else:
                res = await self.hass.async_add_executor_job(mgr.verify_with_rover, cur, ssid, wpw)
                if res == "wrong_password":
                    await asyncio.sleep(1)
                    errors["base" if mgr.pw_failed("Konfigurieren") else CONF_CURRENT_PASSWORD] = (
                        "blocked" if mgr.pw_wait() else "wrong_password")
                elif res != "ok":
                    errors[_ERR_FIELD.get(res, "base")] = res
                elif new:
                    if not await self.hass.async_add_executor_job(mgr.change_password, new):
                        errors["base"] = "not_connected"
                    else:
                        await asyncio.sleep(2)       # Rover das Paket ein paar Mal schicken lassen
                        cur = new
            if not errors:
                data = dict(d)
                data.update({CONF_PASSWORD: cur, CONF_WIFI_SSID: ssid, CONF_WIFI_PASSWORD: wpw})
                # neue Daten speichern -> Integration laedt neu und meldet sich damit an
                self.hass.config_entries.async_update_entry(entry, data=data)
                return self.async_create_entry(data={})
        schema = vol.Schema({
            vol.Required(CONF_CURRENT_PASSWORD): _PW,
            vol.Optional(CONF_WIFI_SSID, description={"suggested_value": d.get(CONF_WIFI_SSID)}): str,
            vol.Optional(CONF_WIFI_PASSWORD): _PW,
            vol.Optional(CONF_NEW_PASSWORD): _PW,
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
