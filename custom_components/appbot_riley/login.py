"""Anmeldung wie die Riley-App: Passwort -> Sitzungs-Token ueber den VARRAM-Vermittlungsserver.

Ablauf (aus dem Mitschnitt der iOS-App entschluesselt):
  1. 0x0002 an den Server: liefert u. a. die lokale IP des Rovers.
  2. 0x0704 (272 Byte, Bytes 16-255 SEED-verschluesselt): Rover-Passwort, WLAN-Name und
     WLAN-Passwort des Rovers (je die ersten 10 Zeichen). Der Server reicht es an den Rover weiter.
  3. 0x0703 vom Rover: Status + neues Sitzungs-Token (4 Byte).
  4. 0x0204 an den Server: meldet die Sitzung (wie die App, ohne Pruefung).
Danach laeuft die Steuerung wie gewohnt direkt im WLAN mit dem neuen Token.
"""
from __future__ import annotations

import socket
import struct
import time

from .videodec import _S as _SEED   # derselbe feste Schluessel wie fuer das Video

RELAY_HOSTS = ("varram.codns.com",)
RELAY_FALLBACK = "175.126.166.225"
RELAY_PORT = 34780
APP_TAG = b"I148"   # Kennung der App-Version, wie die iOS-App 1.4.8 sie sendet

T_LOOKUP, T_GETKEY, T_KEY, T_SESSION = 0x0002, 0x0704, 0x0703, 0x0204


class LoginError(Exception):
    """code: wrong_password, wrong_wifi, busy, no_answer"""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _relay() -> tuple[str, int]:
    for h in RELAY_HOSTS:
        try:
            return socket.gethostbyname(h), RELAY_PORT
        except OSError:
            pass
    return RELAY_FALLBACK, RELAY_PORT


def _addr_bytes(ip: str, port: int) -> bytes:
    a = [int(v) for v in ip.split(".")]
    return bytes([a[1], a[0], a[3], a[2]]) + struct.pack("<H", port)


def _addr_ip(b: bytes) -> str:
    return f"{b[1]}.{b[0]}.{b[3]}.{b[2]}"


def _local_ip(target: str) -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((target, RELAY_PORT))
        return s.getsockname()[0]
    finally:
        s.close()


def getkey_packet(header: bytes, password: str, wifi_ssid: str, wifi_password: str) -> bytes:
    plain = bytearray(240)                       # entspricht Paket-Bytes 16..255
    pw = password.encode()[:200]
    plain[0:len(pw)] = pw
    ssid = wifi_ssid.encode()[:10]
    plain[200:200 + len(ssid)] = ssid            # Paket-Byte 216
    wpw = wifi_password.encode()[:10]
    plain[210:210 + len(wpw)] = wpw              # Paket-Byte 226
    plain[220:224] = APP_TAG                     # Paket-Byte 236
    body = b"".join(_SEED.encrypt(bytes(plain[i:i + 16])) for i in range(0, 240, 16))
    pkt = bytearray(header[:12] + struct.pack("<HH", T_GETKEY, 272) + body + bytes(16))
    pkt[271] = 0xA2
    return bytes(pkt)


def relay_login(header: bytes, password: str, wifi_ssid: str, wifi_password: str,
                timeout: float = 25.0) -> tuple[bytes, str | None]:
    """Gibt (Token, lokale Rover-IP oder None) zurueck oder wirft LoginError."""
    relay = _relay()
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("", 0))
    sock.settimeout(0.15)
    try:
        me = _addr_bytes(_local_ip(relay[0]), sock.getsockname()[1])

        def ask(pkt: bytes, want: int, secs: float):
            end = time.monotonic() + secs
            while time.monotonic() < end:
                sock.sendto(pkt, relay)
                try:
                    while True:
                        d, _ = sock.recvfrom(4096)
                        if len(d) >= 16 and struct.unpack_from("<H", d, 12)[0] == want:
                            return d
                except (socket.timeout, OSError):
                    pass
            return None

        h = header[:12]
        info = ask(h + struct.pack("<HH", T_LOOKUP, 24) + me + b"\0\0", T_LOOKUP, 3)
        rover_ip = _addr_ip(info[16:20]) if info and len(info) >= 52 else None
        if rover_ip in ("0.0.0.0", None):
            rover_ip = None

        reply = ask(getkey_packet(header, password, wifi_ssid, wifi_password), T_KEY, timeout)
        if reply is None or len(reply) < 32:
            raise LoginError("no_answer")
        dec = _SEED.decrypt(reply[16:32])
        ok, busy, token = dec[0], dec[1], dec[2:6]
        if ok == 1 and busy == 1:
            raise LoginError("busy")
        if ok == 0:
            raise LoginError("wrong_password")
        if ok == 2:
            raise LoginError("wrong_wifi")
        if ok != 1 or token == bytes(4):
            raise LoginError("no_answer")

        if info and len(info) >= 52:             # Sitzung melden wie die App (ohne Pruefung)
            sess = bytearray(info[:52])
            sess[12:14] = struct.pack("<H", T_SESSION)
            sess[40:44] = token
            ask(bytes(sess), 0x0203, 1.0)
        return bytes(token), rover_ip
    finally:
        sock.close()
