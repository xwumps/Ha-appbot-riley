# 🤖 Appbot Riley Rover für Home Assistant

Steuere deinen **Appbot Riley** Sicherheits-Rover von VARRAM direkt aus Home Assistant –
mit zwei Joysticks, Live-Video und Nachtsicht. Auch verkauft als **7links NX-4319 / HSR-2.nv**.

Alles läuft lokal im WLAN über UDP. Nur die Anmeldung geht – wie in der App – kurz über den
VARRAM-Server, danach redet Home Assistant direkt mit dem Rover.

<!-- Badges -->
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.1%2B-41BDF5?logo=home-assistant&logoColor=white)
![HACS](https://img.shields.io/badge/HACS-Custom-41BDF5?logo=homeassistantcommunitystore&logoColor=white)
![Lokal](https://img.shields.io/badge/Cloud-fast%20nicht-success)

---

## ✨ Was du bekommst

| | |
|---|---|
| 🕹️ **Seitenleiste „Rover“** | Steuerung wie in der App: ein Joystick zum Fahren, einer für die Kamera |
| 📱 **Querformat** | Handy/Tablet quer: Vollbild-Video, Joysticks darüber, Knöpfe am Rand – wie in der App |
| 📹 **Live-Video** | ca. 8 Bilder/s in SD, HQ oder HD (640×360 · 960×540 · 1280×720) |
| 🎥 **Kamera-Entität** | `camera.appbot_riley` – nutzbar wie eine Überwachungskamera |
| 🔦 **Licht & Nachtsicht** | ein-/ausschalten |
| 🔊 **Ton** | zuhören und sprechen (Sprechen braucht HTTPS) |
| 🔋 **Sensoren** | Akku %, Spannung, Ladestation, lädt, Verbindung, Anmeldung |
| 🏠 **Ladestation** | andocken, abfahren, abbrechen |
| 🔑 **Anmeldung mit Passwort** | wie in der App; Rover-Passwort auch änderbar |
| 🔒 **Gesperrte Steuerung** | Seitenleiste fährt erst nach Eingabe des Rover-Passworts |
| 🤖 **Aktion `appbot_riley.kopf`** | Kopf hoch/runter für eine feste Zeit – für Automatisierungen |
| 🤖 **Aktion `appbot_riley.fahren`** | Kurz vor/zurück fahren oder drehen (max. 1 s), hält danach sicher an |
| ⌨️ **Tastatur** | WASD/Pfeile, Q/E, L, Leertaste |

---

## 🚀 Installation

### 1. Repository zum Marketplace hinzufügen

[![Zu Home Assistant hinzufügen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=xwumps&repository=Ha-appbot-riley&category=integration)

Ein Klick auf den Button öffnet den Marketplace (HACS) direkt bei diesem Repository.

<details>
<summary>… oder von Hand</summary>

**Einstellungen → Marketplace → ⋮ → Benutzerdefinierte Repositories** →
`https://github.com/xwumps/Ha-appbot-riley`, Kategorie **Integration**.

Ganz ohne Marketplace: den Ordner `custom_components/appbot_riley` nach `/config/custom_components/` kopieren.
</details>

### 2. Herunterladen und Home Assistant neu starten

„Appbot Riley Rover“ im Marketplace herunterladen, dann Home Assistant neu starten.

### 3. Integration einrichten

[![Integration einrichten](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=appbot_riley)

Oder: **Einstellungen → Geräte & Dienste → Integration hinzufügen → Appbot Riley Rover**.

---

## ⚙️ Einrichtung

| Feld | Bedeutung |
|---|---|
| **MAC-Adresse** | MAC des Rovers (steht in der Router-Übersicht). |
| **Geräte-Kennung (Hex)** | 24 Hex-Zeichen – die ersten 12 Byte eines App-Pakets, oder ein ganzes App-Paket. Siehe unten. |
| **Rover-Passwort** | Das Passwort, das du in der App beim Verbinden eingibst. |
| **WLAN-Name / -Passwort des Rovers** | Das WLAN, in dem der Rover hängt (der Rover prüft die ersten 10 Zeichen). |
| **IP-Adresse** | Optional. Sonst kommt sie vom VARRAM-Server oder wird über die MAC gesucht. |

> 💡 Die Riley-App sollte **geschlossen** sein, solange Home Assistant verbunden ist – der Rover
> lässt sich immer nur von einer Stelle steuern.

### 🔑 Anmeldung wie die App

Mit Passwort und WLAN-Daten meldet sich Home Assistant bei jedem Verbinden genau wie die Riley-App an:
verschlüsseltes Anmeldepaket über den VARRAM-Server an den Rover, der Rover prüft und schickt ein frisches
Sitzungs-Token. Gesteuert wird danach direkt im WLAN. Der Sensor **Anmeldung** zeigt das Ergebnis
(angemeldet · falsches Passwort · falsche WLAN-Daten · Rover belegt).

### 🔒 Seitenleiste gesperrt

Ist ein Rover-Passwort eingetragen, fragt die Seitenleiste **„Rover“** danach, bevor man fahren oder
steuern kann – so kann nicht jeder mit Home-Assistant-Zugang den Rover bewegen. Bild, Kamera-Entität und
Sensoren bleiben ohne Passwort sichtbar. Die Freischaltung gilt für den Browser-Tab (höchstens 12 Stunden),
oben rechts lässt sie sich mit **🔒 Sperren** sofort aufheben. Nach 5 falschen Versuchen ist 5 Minuten Pause.

### 🔁 Rover-Passwort ändern

**Geräte & Dienste → Appbot Riley → Konfigurieren → „Neues Rover-Passwort“**.
Der Rover muss dabei verbunden sein. Das neue Passwort gilt danach auch in der App.

Jede Änderung in „Konfigurieren“ verlangt das **aktuelle Rover-Passwort**, und das prüft der **Rover selbst**.
Wer es nicht kennt, kann es also auch nicht einfach ändern. Das gespeicherte Passwort wird nirgends angezeigt.
Falsche Versuche zählen zusammen mit denen in der Seitenleiste (5 falsche = 5 Minuten Pause).

> ℹ️ „Konfigurieren“ können nur Home-Assistant-**Admins** öffnen. Ganz abschotten lässt sich das Passwort
> vor Admins trotzdem nicht: Home Assistant speichert die Zugangsdaten seiner Integrationen auf der eigenen
> Festplatte, und wer Admin ist, kann dort hineinsehen. Gib die Admin-Rolle also nur Leuten, denen du traust.

---

## 🔎 Geräte-Kennung herausfinden

Die Kennung gehört zu deinem Rover und ändert sich nie – du brauchst sie nur **einmal**.

### Einfach: der Helfer (ohne Wireshark)

[![Helfer herunterladen](https://img.shields.io/badge/⬇%20Helfer%20herunterladen-finde__kennung.zip-2ea44f?style=for-the-badge)](https://github.com/xwumps/Ha-appbot-riley/raw/main/tools/finde_kennung.zip)

1. ZIP herunterladen und entpacken. Nötig ist [Python](https://www.python.org/downloads/) (3.10 oder neuer).
2. Handy und Rover über den **Windows-Hotspot** deines PCs laufen lassen.
3. **`Starten.bat`** doppelklicken (fragt nach Administratorrechten – die braucht das Mithören).
4. Die Riley-App öffnen und mit dem Rover verbinden.
5. Der Helfer zeigt die 24-stellige Kennung zum Einfügen – und beendet sich. Er **hört nur mit, sendet nichts**.

<sub>Quellcode ansehen: [`tools/finde_kennung.py`](tools/finde_kennung.py)</sub>

### Von Hand: mit Wireshark

Handy und PC ins gleiche Netz (z. B. Windows-Hotspot), mit Wireshark `udp.port == 12321` aufzeichnen,
während die App verbindet, und von einem Paket die ersten 12 Byte als Hex kopieren. Du kannst auch das
ganze Paket einfügen – die Integration schneidet sich die 24 Zeichen selbst heraus.

> 🔒 **Kennung, Passwort und WLAN-Daten sind geheim** – sie gehören zu deinem Rover, nicht ins Netz.
> Ohne Passwort funktioniert auch das alte Verfahren mit dem ganzen 297-Byte-Paket (Token aus dem Mitschnitt).

---

## 📡 Protokoll (Kurzfassung)

<details>
<summary>Aufklappen</summary>

- **Steuerpaket:** 25-Byte-Kopf + TLVs `[Typ][0xAA][Länge LE16][Daten]`, Typ `04 04`
- Bytes 16–17 quittieren Bytes 18–19 des letzten Rover-Pakets; Steuerpaket nach jedem 2. empfangenen Paket
- Byte 19: Andocken `0x80`, Abbrechen `0x40`, Abfahren `0x20`, Alarm `0x10`(+`0x08`), Bits 0–1 Bildqualität
- Bytes 20–23: linke/rechte Kette (Vorzeichen-Betrag, 0–999)
- Byte 24: Kopf (0 runter, 1 Stopp, 2 hoch), Licht `0x80`, Aufstehen `0x40`, Ton `0x20`, Sprechen `0x10`
- **Anmeldung:** Typ `07 04` (272 Byte, SEED-verschlüsselt: Passwort, WLAN-Name/-Passwort) über
  `varram.codns.com:34780`, Antwort `03 07` mit Status und Token
- **Passwort ändern:** TLV `02` mit 256 Byte neuem Passwort im Steuerpaket
- **Video:** JPEG in 1024-Byte-Paketen, 256-Byte-Blöcke permutiert, die ersten 16 Byte je Block SEED-128-ECB

</details>

---

## ℹ️ Hinweise

- Sprechen über das Mikrofon funktioniert nur, wenn Home Assistant über **HTTPS** geöffnet ist.
- Das Protokoll wurde zur Nutzung des **eigenen Geräts** aus der App nachgebaut.
  Kein offizielles Produkt, keine Verbindung zu VARRAM oder 7links.
