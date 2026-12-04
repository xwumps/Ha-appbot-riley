#!/usr/bin/env python3
"""Findet die Geraete-Kennung des Appbot Riley, ohne Wireshark.

So geht's:
  1. Dein PC spannt ein WLAN auf (Windows: Mobiler Hotspot). Das Handy geht in DIESES WLAN.
  2. Dieses Skript starten: python finde_kennung.py
  3. Die Riley-App auf dem Handy oeffnen und mit dem Rover verbinden.
  4. Sobald ein Paket durchlaeuft, zeigt das Skript die 24-Hex-Zeichen-Kennung
     zum Einfuegen in Home Assistant an und beendet sich.

Es sendet nichts, es hoert nur mit. Gefunden wird die Kennung in jedem Paket
an oder von UDP-Port 12321 (die festen Bytes 0-3 = 6034bd1c kennzeichnen es).
"""
import socket
import sys

MAGIC = bytes.fromhex("6034bd1c")   # feste Kennung aller Riley-Pakete (Bytes 0-3)
PORT = 12321


def kennung_aus(paket: bytes) -> str | None:
    if len(paket) >= 12 and paket[0:4] == MAGIC:
        return paket[0:12].hex()
    return None


def main():
    # Variante 1: roher Mitschnitt auf dem Hotspot-Adapter (Windows: Adminrechte noetig)
    try:
        raw = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_UDP)
        raw.bind((_hotspot_ip(), 0))
        raw.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
        raw.ioctl(socket.SIO_RCVALL, socket.RCVALL_ON)
        print("Hoere auf dem Hotspot mit. Jetzt die Riley-App oeffnen und verbinden ...")
        while True:
            data = raw.recvfrom(65535)[0]
            ihl = (data[0] & 0x0F) * 4
            udp = data[ihl:]
            if len(udp) < 8:
                continue
            sport = int.from_bytes(udp[0:2], "big")
            dport = int.from_bytes(udp[2:4], "big")
            if PORT in (sport, dport):
                k = kennung_aus(udp[8:])
                if k:
                    _fertig(k)
    except (PermissionError, OSError) as err:
        print(f"Roher Mitschnitt nicht moeglich ({err}).")
        print("Bitte das Skript als Administrator starten (Rechtsklick -> Als Administrator),")
        print("oder die Kennung wie bisher mit Wireshark auslesen.")
        sys.exit(1)


def _hotspot_ip() -> str:
    # IP des Adapters, ueber den der Rover/das Handy haengt. Meist der Hotspot (192.168.137.1).
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.137.1", 1))
        return s.getsockname()[0]
    except OSError:
        return "0.0.0.0"
    finally:
        s.close()


def _fertig(kennung: str):
    print("\n=== Geraete-Kennung gefunden ===")
    print(kennung)
    print("In Home Assistant beim Einrichten als \"Geraete-Kennung (Hex)\" einfuegen.")
    sys.exit(0)


if __name__ == "__main__":
    main()
