"""Konstanten fuer die Appbot-Riley-Integration."""

DOMAIN = "appbot_riley"
CONF_MAC = "mac"
CONF_HOST = "host"
CONF_LOGIN = "login"

API = "/api/appbot_riley"
STATIC_URL = "/appbot_riley_static"
PANEL_URL = "rover"
PANEL_VERSION = "4"

QUALITY_OPTIONS = ["SD 640x360", "HQ 960x540", "HD 1280x720"]
CONF_PASSWORD = "password"          # Rover-Passwort (wie in der App)
CONF_WIFI_SSID = "wifi_ssid"        # WLAN, in dem der Rover eingerichtet ist
CONF_WIFI_PASSWORD = "wifi_password"
CONF_NEW_PASSWORD = "new_password"
CONF_CURRENT_PASSWORD = "current_password"

LOGIN_STATES = ["ok", "recorded", "wrong_password", "wrong_wifi", "busy", "no_answer", "connecting"]
