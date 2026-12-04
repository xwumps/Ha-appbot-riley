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

from .const import (CONF_HOST, CONF_LOGIN, CONF_MAC, CONF_NEW_PASSWORD, CONF_PASSWORD,
                    CONF_WIFI_PASSWORD, CONF_WIFI_SSID, DOMAIN)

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
                data = {CONF_MAC: mac, CONF_LOGIN: login}
                for k in (CONF_PASSWORD, CONF_WIFI_SSID, CONF_WIFI_PASSWORD):
                    if user_input.get(k):
                        data[k] = user_input[k]
                if user_input.get(CONF_HOST):
                    data[CONF_HOST] = user_input[CONF_HOST].strip()
                return self.async_create_entry(title="Appbot Riley", data=data)
        schema = vol.Schema({
            vol.Required(CONF_MAC): str,
            vol.Required(CONF_LOGIN): str,
            vol.Optional(CONF_PASSWORD): _PW,
            vol.Optional(CONF_WIFI_SSID): str,
            vol.Optional(CONF_WIFI_PASSWORD): _PW,
            vol.Optional(CONF_HOST): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)


class RileyOptionsFlow(OptionsFlow):
    """Anmeldedaten aendern, Rover-Passwort neu setzen."""

    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        errors = {}
        if user_input is not None:
            data = dict(entry.data)
            for k in (CONF_PASSWORD, CONF_WIFI_SSID, CONF_WIFI_PASSWORD):
                if user_input.get(k):
                    data[k] = user_input[k]
                else:
                    data.pop(k, None)
            new = user_input.get(CONF_NEW_PASSWORD, "")
            if len(data[CONF_LOGIN]) == 24 and not data.get(CONF_PASSWORD):
                errors[CONF_PASSWORD] = "password_required"     # ohne Mitschnitt kein Token
            elif new:
                mgr = entry.runtime_data
                if not _valid_pw(new):
                    errors[CONF_NEW_PASSWORD] = "invalid_new_password"
                elif not data.get(CONF_PASSWORD):
                    errors[CONF_PASSWORD] = "password_required"
                elif not await self.hass.async_add_executor_job(mgr.change_password, new):
                    errors["base"] = "not_connected"
                else:
                    await asyncio.sleep(2)       # Rover das Paket ein paar Mal schicken lassen
                    data[CONF_PASSWORD] = new
            if not errors:
                # neue Daten speichern -> Integration laedt neu und meldet sich damit an
                self.hass.config_entries.async_update_entry(entry, data=data)
                return self.async_create_entry(data={})
        d = entry.data
        schema = vol.Schema({
            vol.Optional(CONF_PASSWORD, description={"suggested_value": d.get(CONF_PASSWORD)}): _PW,
            vol.Optional(CONF_WIFI_SSID, description={"suggested_value": d.get(CONF_WIFI_SSID)}): str,
            vol.Optional(CONF_WIFI_PASSWORD,
                         description={"suggested_value": d.get(CONF_WIFI_PASSWORD)}): _PW,
            vol.Optional(CONF_NEW_PASSWORD): _PW,
        })
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
