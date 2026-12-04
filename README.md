# Appbot Riley Rover für Home Assistant

Lokale Home-Assistant-Integration für den **Appbot Riley** Sicherheits-Rover von VARRAM
(auch verkauft als 7links NX-4319 / HSR-2.nv). Ohne Cloud, direkt im WLAN über UDP.

## Funktionen

- **Seitenleiste „Rover“**: Steuerung wie in der Riley-App
  - Live-Video (ca. 8 Bilder/s) in SD, HQ oder HD (640×360, 960×540, 1280×720)
  - Joystick zum Fahren (wie in der App: Totzone 10 %, Tempo 200–999)
  - Joystick für die Kamera (hoch/runter, nur solange gehalten)
  - Licht/Nachtsicht, Ton hören, Sprechen, Alarm, Aufstehen
  - Zur Ladestation fahren, abfahren, abbrechen
  - Foto speichern, Tastatur (WASD/Pfeile, Q/E, L, Leertaste)
- **Kamera-Entität** `camera.appbot_riley` – nutzbar wie eine Überwachungskamera
- **Sensoren**: Akku (%), Akkuspannung, Zustand an der Ladestation, lädt, Verbindung
- **Schalter**: Licht, Bewegungsalarm
- **Knöpfe**: Zur Ladestation, Von Station abfahren, Andocken abbrechen, Aufstehen
- **Auswahl**: Bildqualität

## Installation über den Marketplace

1. **Einstellungen → Marketplace → ⋮ → Benutzerdefinierte Repositories**
2. `https://github.com/xwumps/Ha-appbot-riley` mit Kategorie **Integration** hinzufügen
3. „Appbot Riley Rover“ herunterladen und Home Assistant neu starten
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Appbot Riley Rover**

Manuell: den Ordner `custom_components/appbot_riley` nach `/config/custom_components/` kopieren.

## Einrichtung

| Feld | Bedeutung |
|---|---|
| MAC-Adresse | MAC des Rovers (steht in der Router-Übersicht). Die IP wird darüber automatisch gefunden. |
| Login-Paket (Hex) | Das erste Paket, das die Riley-App beim Verbinden an UDP-Port 12321 sendet (297 Byte). Es enthält Geräte-ID und Zugang des Rovers. |
| IP-Adresse | Optional, falls die automatische Suche nicht klappt. |

**Login-Paket mitschneiden:** Handy und PC ins gleiche Netz, z. B. über einen Windows-Hotspot, und mit
Wireshark den Verkehr zum Rover (`udp.port == 12321`) aufzeichnen, während die App verbindet. Das erste
Paket mit Länge 297 als Hex kopieren. **Dieses Paket ist geheim** – es gehört zu deinem Rover, nicht ins Netz stellen.

Der Rover lässt sich immer nur von einer Stelle steuern: Die Riley-App sollte geschlossen sein, solange
Home Assistant verbunden ist.

## Hinweise

- Sprechen über das Mikrofon funktioniert nur, wenn Home Assistant über HTTPS geöffnet ist.
- Das Protokoll (Steuerpakete, Videoverpackung mit SEED-128) wurde zur Nutzung des eigenen Geräts
  aus der App nachgebaut. Kein offizielles Produkt, keine Verbindung zu VARRAM oder 7links.

## Protokoll (Kurzfassung)

- Steuerpaket: 25-Byte-Kopf + TLVs `[Typ][0xAA][Länge LE16][Daten]`, Typ `04 04`
- Bytes 16–17 quittieren Bytes 18–19 des letzten Rover-Pakets; Steuerpaket nach jedem 2. empfangenen Paket
- Byte 19: Andocken `0x80`, Abbrechen `0x40`, Abfahren `0x20`, Alarm `0x10`(+`0x08`), Bits 0–1 Bildqualität
- Bytes 20–23: linke/rechte Kette (Vorzeichen-Betrag, 0–999)
- Byte 24: Kopf (0 runter, 1 Stopp, 2 hoch), Licht `0x80`, Aufstehen `0x40`, Ton `0x20`, Sprechen `0x10`
- Video: JPEG in 1024-Byte-Paketen, 256-Byte-Blöcke permutiert, die ersten 16 Byte je Block SEED-128-ECB
