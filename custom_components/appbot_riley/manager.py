"""Verbindung zum Rover: findet ihn an der MAC, haelt die Verbindung, sammelt Bild/Ton/Status.

Laeuft in einem eigenen Thread (das Rover-Protokoll ist blockierend). Neue Bilder und Ton werden
thread-sicher an die Home-Assistant-Eventschleife gemeldet.
"""
from __future__ import annotations

import asyncio
import hmac
import logging
import secrets
import threading
import time

from . import rover
from .login import LoginError, relay_login
from .videodec import FrameAssembler

_LOGGER = logging.getLogger(__name__)
AUDIO_KEEP = 64000  # Bytes Ton-Puffer (4 s bei 8000 Hz)


class RoverManager:
    def __init__(self, loop: asyncio.AbstractEventLoop, mac: str, host: str | None, login: bytes,
                 creds: tuple[str, str, str] | None = None):
        self.loop = loop
        self.mac = mac
        self.host = host or None
        self.login = login          # Geraete-Kennung (Bytes 0-11), ggf. altes Mitschnitt-Paket
        self.creds = creds          # (Rover-Passwort, WLAN-Name, WLAN-Passwort) -> Anmeldung wie die App
        self.login_state = "connecting" if creds else "recorded"
        # Sperre der Seitenleiste: Steuerung nur nach Eingabe des Rover-Passworts
        self.panel_pw = creds[0] if creds else None
        self._tokens: dict[str, float] = {}       # Token -> Ablaufzeit (monotonic)
        self._fails: list[float] = []             # Zeitpunkte falscher Eingaben
        self._locked_until = 0.0
        self.rover: rover.Rover | None = None
        self.ip: str | None = None
        self.asm = FrameAssembler()
        # Bild
        self.jpg: bytes | None = None
        self.n = 0
        self.frame_events: set[asyncio.Event] = set()
        self._fps_n0, self._fps_t0, self.fps = 0, time.time(), 0.0
        # Ton vom Rover (PCM16 LE mono 8000 Hz)
        self.audio = bytearray()
        self.audio_seq = 0
        self.audio_lock = threading.Lock()
        self.audio_events: set[asyncio.Event] = set()
        # Einstellungen, die eine neue Verbindung uebernimmt
        self.quality = 0
        self.alert = False
        self.light = False
        self.listen = False
        # Totmann fuer Fahrbefehle aus der Oberflaeche
        self.drive_until = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._online = False
        self.listeners: list = []   # Callbacks bei Statusaenderung (Entitaeten)

    # ---------- Lebenszyklus ----------
    def start(self):
        self._thread = threading.Thread(target=self._loop, name="appbot_riley", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        r = self.rover
        if r is not None:
            try:
                r.close()
            except Exception:  # noqa: BLE001
                pass
        if self._thread:
            self._thread.join(timeout=3)

    @property
    def connected(self) -> bool:
        r = self.rover
        return r is not None and bool(r.last_rx) and time.monotonic() - r.last_rx < 3

    # ---------- Thread ----------
    def _loop(self):
        while not self._stop.is_set():
            login, relay_ip = self.login, None
            if self.creds:
                try:
                    token, relay_ip = relay_login(self.login[:12], *self.creds)
                    login = self.login[:12] + bytes.fromhex("06aa0400") + token
                    self._set_login_state("ok")
                except LoginError as err:
                    _LOGGER.warning("Anmeldung am Rover fehlgeschlagen: %s", err.code)
                    self._set_login_state(err.code)
                    wait = {"wrong_password": 300, "wrong_wifi": 300, "busy": 20}.get(err.code, 30)
                    self._stop.wait(wait)
                    continue
                except Exception as err:  # noqa: BLE001
                    _LOGGER.warning("Anmeldung am Rover fehlgeschlagen: %s", err)
                    self._set_login_state("no_answer")
                    self._stop.wait(30)
                    continue
            try:
                ip = self.host or relay_ip or rover.find_rover(self.mac, verbose=False)
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Rover nicht gefunden: %s", err)
                self._stop.wait(10)
                continue
            r = rover.Rover(ip, login)
            r.on_packet = self._on_packet
            r.on_audio = self._on_audio
            r.quality = self.quality
            r.light = self.light
            r.listen = self.listen
            self.rover, self.ip = r, ip
            ok = r.connect()
            _LOGGER.info("Rover %s verbunden: %s", ip, ok)
            self._notify_listeners()
            t0 = time.monotonic()
            while not self._stop.is_set():
                self._stop.wait(0.1)
                if self.drive_until and time.monotonic() > self.drive_until:
                    r.stop()                      # Totmann: Oberflaeche sendet nicht mehr
                    self.drive_until = 0.0
                if time.monotonic() - (r.last_rx or t0) > 6:
                    _LOGGER.info("Rover-Verbindung verloren, neuer Versuch")
                    break
            try:
                r.close()
            except Exception:  # noqa: BLE001
                pass
            self.rover = None
            self._online = False
            self._notify_listeners()

    def _on_packet(self, d: bytes):
        if not self._online:            # erstes Paket einer Verbindung: Entitaeten sofort melden
            self._online = True
            self._notify_listeners()
        j = self.asm.feed(d)
        if j:
            self.jpg = j
            self.n += 1
            now = time.time()
            if now - self._fps_t0 >= 2:
                self.fps = (self.n - self._fps_n0) / (now - self._fps_t0)
                self._fps_n0, self._fps_t0 = self.n, now
            self.loop.call_soon_threadsafe(self._wake, self.frame_events)

    def _on_audio(self, pcm: bytes):
        with self.audio_lock:
            self.audio += pcm
            if len(self.audio) > AUDIO_KEEP:
                del self.audio[: len(self.audio) - AUDIO_KEEP]
            self.audio_seq += len(pcm)
        self.loop.call_soon_threadsafe(self._wake, self.audio_events)

    @staticmethod
    def _wake(events):
        for ev in list(events):
            ev.set()

    # ---------- Sperre der Seitenleiste ----------
    TOKEN_TTL = 12 * 3600
    MAX_FAILS, FAIL_WINDOW, LOCKOUT = 5, 300, 300

    @property
    def panel_locked(self) -> bool:
        return bool(self.panel_pw)

    def token_ok(self, tok: str | None) -> bool:
        if not self.panel_pw:
            return True
        now = time.monotonic()
        for k in [k for k, exp in self._tokens.items() if exp < now]:
            del self._tokens[k]
        return bool(tok) and tok in self._tokens

    def pw_wait(self) -> int:
        """Sekunden, die nach zu vielen falschen Passwoertern noch gewartet werden muss (0 = frei)."""
        rest = self._locked_until - time.monotonic()
        return int(rest) + 1 if rest > 0 else 0

    def pw_failed(self, where: str) -> bool:
        """Falsches Passwort merken. True, wenn jetzt gesperrt wird (gilt fuer Seitenleiste und Dialog)."""
        now = time.monotonic()
        self._fails = [f for f in self._fails if now - f < self.FAIL_WINDOW] + [now]
        if len(self._fails) >= self.MAX_FAILS:
            self._fails.clear()
            self._locked_until = now + self.LOCKOUT
            _LOGGER.warning("Rover (%s): zu viele falsche Passwoerter, 5 Minuten gesperrt", where)
            return True
        return False

    def unlock(self, password: str) -> dict:
        """Passwort pruefen. Bei Erfolg ein Token, sonst Fehler (mit Sperre gegen Raten)."""
        if not self.panel_pw:
            return {"ok": True, "token": ""}
        if self.pw_wait():
            return {"ok": False, "err": "blocked", "wait": self.pw_wait()}
        if hmac.compare_digest(password.encode(), self.panel_pw.encode()):
            self._fails.clear()
            tok = secrets.token_urlsafe(24)
            self._tokens[tok] = time.monotonic() + self.TOKEN_TTL
            return {"ok": True, "token": tok}
        if self.pw_failed("Seitenleiste"):
            return {"ok": False, "err": "blocked", "wait": self.LOCKOUT}
        return {"ok": False, "err": "wrong"}

    def verify_with_rover(self, password: str, ssid: str, wifi_pw: str) -> str:
        """Passwort und WLAN-Daten vom Rover selbst pruefen lassen (blockierend, bis ~15 s).

        "ok" auch dann, wenn der Rover gerade belegt ist: er prueft das Passwort trotzdem
        und meldet nur zusaetzlich "belegt".
        """
        try:
            relay_login(self.login[:12], password, ssid, wifi_pw, timeout=15)
            return "ok"
        except LoginError as err:
            return "ok" if err.code == "busy" else err.code
        except Exception:  # noqa: BLE001
            return "no_answer"

    def lock(self, tok: str | None):
        self._tokens.pop(tok or "", None)

    def _set_login_state(self, s: str):
        if s != self.login_state:
            self.login_state = s
            self._notify_listeners()

    def change_password(self, new: str) -> bool:
        """Neues Rover-Passwort senden. True, wenn eine Verbindung bestand."""
        r = self.rover
        if r is None or not self.connected:
            return False
        r.change_password(new)
        return True

    def _notify_listeners(self):
        for cb in list(self.listeners):
            self.loop.call_soon_threadsafe(cb)

    # ---------- Status / Befehle ----------
    def status(self) -> dict:
        s = self.asm.status or {}
        r = self.rover
        mv = s.get("mv")
        return {
            "connected": self.connected, "ip": self.ip, "fps": round(self.fps, 1),
            "battery_mv": mv, "battery_pct": rover.battery_percent(mv) if mv else None,
            "charging": s.get("charging"), "dock": s.get("dock"),
            "dock_text": rover.DOCK_STATES.get(s.get("dock"), s.get("dock")), "raw": s.get("raw"),
            "light": self.light, "listen": bool(r and r.listen), "talk": bool(r and r.talking),
            "alert": self.alert, "quality": self.quality, "login": self.login_state,
        }

    def command(self, c: str, q: dict) -> dict:
        r = self.rover
        # Einstellungen auch ohne Verbindung merken
        if c == "quality":
            self.quality = max(0, min(2, int(q.get("q", 0))))
            if r: r.quality = self.quality
            self._notify_listeners(); return {"ok": True}
        if c == "light":
            self.light = bool(q.get("on", not self.light))
            if r: r.set_light(self.light)
            self._notify_listeners(); return {"ok": True}
        if r is None:
            return {"ok": False, "err": "nicht verbunden"}
        if c == "drive":
            r.drive(int(q.get("l", 0)), int(q.get("r", 0)))
            self.drive_until = time.monotonic() + min(float(q.get("ms", 400)), 1000) / 1000.0
        elif c == "stop":
            r.stop(); self.drive_until = 0.0
        elif c == "head":
            r.head(q.get("where", "stop"), min(float(q.get("ms", 1000)), 1500) / 1000.0)
        elif c == "standup": r.standup()
        elif c == "dock": r.dock()
        elif c == "undock": r.undock()
        elif c == "cancel": r.cancel_dock()
        elif c == "alert":
            self.alert = bool(q.get("on", not self.alert)); r.set_alert(self.alert)
        elif c == "listen":
            self.listen = bool(q.get("on", not r.listen)); r.set_listen(self.listen)
        elif c == "talk": r.set_talk(bool(q.get("on", False)))
        else:
            return {"ok": False, "err": "unbekannter Befehl " + str(c)}
        self._notify_listeners()
        return {"ok": True}

    def talk(self, pcm: bytes):
        r = self.rover
        if r and r.talking and pcm:
            r.talk_pcm(pcm)
