"""Einrichtung ueber die Oberflaeche: MAC des Rovers, Login-Paket (hex), IP optional."""
from __future__ import annotations

import re

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow

from .const import CONF_HOST, CONF_LOGIN, CONF_MAC, DOMAIN


def _norm_mac(mac: str) -> str:
    h = re.sub(r"[^0-9a-f]", "", mac.lower())
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""


def _norm_login(text: str) -> str:
    h = re.sub(r"[^0-9a-f]", "", text.lower())
    # Login-Paket der App: Typ 04 04 an Byte 12, mindestens Kopf + Token-TLV
    if len(h) % 2 or len(h) < 64 or h[24:28] != "0404":
        return ""
    return h


class RileyConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            mac = _norm_mac(user_input[CONF_MAC])
            login = _norm_login(user_input[CONF_LOGIN])
            if not mac:
                errors[CONF_MAC] = "invalid_mac"
            elif not login:
                errors[CONF_LOGIN] = "invalid_login"
            else:
                await self.async_set_unique_id(mac.replace(":", ""))
                self._abort_if_unique_id_configured()
                data = {CONF_MAC: mac, CONF_LOGIN: login}
                if user_input.get(CONF_HOST):
                    data[CONF_HOST] = user_input[CONF_HOST].strip()
                return self.async_create_entry(title="Appbot Riley", data=data)
        schema = vol.Schema({
            vol.Required(CONF_MAC): str,
            vol.Required(CONF_LOGIN): str,
            vol.Optional(CONF_HOST): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)
