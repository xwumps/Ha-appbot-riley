# Appbot Riley Rover für Home Assistant

Lokale Home-Assistant-Integration für den **Appbot Riley** Sicherheits-Rover von VARRAM
(auch verkauft als 7links NX-4319 / HSR-2.nv). Steuerung, Bild und Ton direkt im WLAN über UDP; nur die Anmeldung läuft wie in der App über den VARRAM-Server.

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
- **Anmeldung** mit dem Rover-Passwort wie in der App, Passwort ändern über „Konfigurieren“

## Installation über den Marketplace

1. **Einstellungen → Marketplace → ⋮ → Benutzerdefinierte Repositories**
2. `https://github.com/xwumps/Ha-appbot-riley` mit Kategorie **Integration** hinzufügen
3. „Appbot Riley Rover“ herunterladen und Home Assistant neu starten
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Appbot Riley Rover**

Manuell: den Ordner `custom_components/appbot_riley` nach `/config/custom_components/` kopieren.

## Einrichtung

| Feld | Bedeutung |
|---|---|
| MAC-Adresse | MAC des Rovers (steht in der Router-Übersicht). |
| Geräte-Kennung (Hex) | Die ersten 12 Byte (24 Hex-Zeichen) eines Pakets der Riley-App an UDP-Port 12321, oder das ganze Paket. |
| Rover-Passwort | Das Passwort, das du in der App beim Verbinden eingibst. |
| WLAN-Name / WLAN-Passwort des Rovers | Das WLAN, in dem der Rover eingerichtet ist (der Rover prüft die ersten 10 Zeichen). |
| IP-Adresse | Optional. Sonst kommt sie vom VARRAM-Server oder wird über die MAC gesucht. |

**Anmeldung wie die App:** Mit Passwort und WLAN-Daten meldet sich Home Assistant bei jedem Verbinden genau
wie die Riley-App an: verschlüsseltes Anmeldepaket über den VARRAM-Server an den Rover, der Rover prüft und
schickt ein neues Sitzungs-Token. Gesteuert wird danach direkt im WLAN. Der Sensor **Anmeldung** zeigt das
Ergebnis (angemeldet, falsches Passwort, falsche WLAN-Daten, Rover belegt …).

**Passwort ändern:** Einstellungen → Geräte & Dienste → Appbot Riley → **Konfigurieren** → „Neues Rover-Passwort“.
Der Rover muss dabei verbunden sein. Das neue Passwort gilt danach auch in der App.

**Einfacher mit dem Helfer (ohne Wireshark):** `tools/finde_kennung.py` auf dem PC als Administrator
starten, während Handy und Rover über den Windows-Hotspot des PCs laufen. Dann die Riley-App öffnen und
verbinden – das Skript zeigt die 24-stellige Kennung zum Einfügen an und beendet sich. Es sendet nichts.

**Geräte-Kennung mitschneiden:** Handy und PC ins gleiche Netz, z. B. über einen Windows-Hotspot, und mit
Wireshark den Verkehr zum Rover (`udp.port == 12321`) aufzeichnen, während die App verbindet. Von einem Paket
die ersten 12 Byte als Hex kopieren. **Kennung, Passwort und WLAN-Daten sind geheim** – nicht ins Netz stellen.
Ohne Passwort funktioniert auch noch das alte Verfahren mit dem ganzen 297-Byte-Paket (Token aus dem Mitschnitt).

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
- Anmeldung: Typ `07 04` (272 Byte, SEED-verschlüsselt: Passwort, WLAN-Name/-Passwort) über `varram.codns.com:34780`, Antwort `03 07` mit Status und Token
- Passwort ändern: TLV `02` mit 256 Byte neuem Passwort im Steuerpaket
- Video: JPEG in 1024-Byte-Paketen, 256-Byte-Blöcke permutiert, die ersten 16 Byte je Block SEED-128-ECB
