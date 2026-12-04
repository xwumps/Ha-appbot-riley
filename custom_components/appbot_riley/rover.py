#!/usr/bin/env python3
"""
Protokoll des Appbot Riley / 7links Sicherheits-Rovers (UDP-Port 12321), nachgebaut aus der Riley-App.

Ablauf: Login-Paket einmal senden, danach nach jedem 2. empfangenen Paket ein Steuerpaket
(wie die App). Bytes 16-17 quittieren die Nummer aus dem letzten Rover-Paket.

    r = Rover(ip, login_bytes); r.connect(); r.forward(); r.stop(); r.close()
"""
import socket, struct, sys, threading, time, os, re, subprocess
from concurrent.futures import ThreadPoolExecutor

PORT = 12321
SEND_HZ = 10  # nur Ersatztakt; wie die App: Steuerpaket nach jedem 2. empfangenen Paket (~150/s)
COUNTER_RATE = 500  # Startwert des Zaehlers = Zeit * 500 (schneller als wir je senden)

# MAC des Rovers (7links HSR-2.nv / Appbot Riley). IP darf sich aendern.
ROVER_MAC = ""   # in Home Assistant ueber die Einrichtung

# feste Teile des Steuerpakets (aus dem Mitschnitt)
PREFIX_TYPE = bytes.fromhex("0404")  # Bytes 12-13 Steuerpaket; Bytes 0-11 kommen aus dem Login (Geraete-ID/Zugang)
MIDFIX = bytes([0x01, 0x06, 0xaa, 0x04])                    # bytes 25..28 (0x01 ersetzt durch head-byte unten)

HEAD_NEUTRAL = 0x01  # = Kopfmotor STOPP (keine Mittelstellung)
HEAD_UP = 0x02       # Kopfmotor hoch, solange gesendet
HEAD_DOWN = 0x00     # Kopfmotor runter, solange gesendet
HEAD_UPRIGHT = 0x01  # alt; Aufrichten ist rover.standup()


def _sign_mag(v: int) -> int:
    """int16 Vorzeichen-Betrag: Bit 15 = negativ, Rest = Betrag 0..999."""
    v = max(-999, min(999, int(v)))
    return (0x8000 | (-v)) if v < 0 else v


# ---------------------------------------------------------------------------
# Rover an seiner MAC-Adresse finden (IP kann sich im Netz aendern)
# ---------------------------------------------------------------------------
def _norm_mac(m: str) -> str:
    return re.sub(r"[^0-9a-f]", "", m.lower())


def _is_mac(s: str) -> bool:
    return len(_norm_mac(s)) == 12 and bool(re.search(r"[-:]", s))


LINUX = os.path.exists("/proc/net/arp")


def _arp_table():
    """Liste (ip, mac_normalisiert) aus der ARP-Tabelle des Systems (Linux oder Windows)."""
    rows = []
    if LINUX:
        with open("/proc/net/arp") as f:
            for line in f.read().splitlines()[1:]:
                p = line.split()
                if len(p) >= 4 and p[2] == "0x2":          # 0x2 = vollstaendiger Eintrag
                    rows.append((p[0], _norm_mac(p[3])))
        return rows
    out = subprocess.run(["arp", "-a"], capture_output=True, text=True, errors="ignore").stdout
    for line in out.splitlines():
        m = re.search(r"(\d+\.\d+\.\d+\.\d+)\s+([0-9a-fA-F]{2}(?:[-:][0-9a-fA-F]{2}){5})", line)
        if m:
            rows.append((m.group(1), _norm_mac(m.group(2))))
    return rows


def _local_subnets():
    """Eigene IPv4-/24-Netze bestimmen."""
    nets = set()
    if not LINUX:
        try:
            out = subprocess.run(["arp", "-a"], capture_output=True, text=True, errors="ignore").stdout
            for m in re.finditer(r"(\d+\.\d+\.\d+)\.\d+\s*---", out):
                nets.add(m.group(1))
        except OSError:
            pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close()
        nets.add(ip.rsplit(".", 1)[0])
    except OSError:
        pass
    return nets


def _poke(ip):
    """Ein leeres UDP-Paket (Port 9, discard) loest eine ARP-Anfrage aus - ohne ping."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sendto(b"", (ip, 9)); s.close()
    except OSError:
        pass


def _ping_sweep(prefix):
    if LINUX:
        for i in range(1, 255):
            _poke(f"{prefix}.{i}")
        time.sleep(2.0)
        return
    def ping(i):
        subprocess.run(["ping", "-n", "1", "-w", "350", f"{prefix}.{i}"],
                       capture_output=True)
    with ThreadPoolExecutor(max_workers=64) as ex:
        ex.map(ping, range(1, 255))


def _alive(ip: str) -> bool:
    if LINUX:
        _poke(ip); time.sleep(0.5)
        return any(a == ip for a, _ in _arp_table())
    r = subprocess.run(["ping", "-n", "1", "-w", "600", ip], capture_output=True, text=True, errors="ignore")
    return "TTL=" in r.stdout or "ttl=" in r.stdout


def _matches(target):
    """Alle erreichbaren IPs mit passender MAC (alte/tote Eintraege ausgefiltert)."""
    return [ip for ip, m in _arp_table() if m == target and _alive(ip)]


def find_rover(mac: str = ROVER_MAC, verbose: bool = True) -> str:
    """Aktuelle, erreichbare IP des Rovers ueber seine MAC finden."""
    target = _norm_mac(mac)
    # 1. vorhandene ARP-Tabelle, nur erreichbare Treffer
    hits = _matches(target)
    if hits:
        if verbose: print(f"Rover gefunden (ARP): {hits[0]}")
        return hits[0]
    # 2. Netz(e) absuchen, dann erneut pruefen
    for prefix in _local_subnets():
        if verbose: print(f"suche im Netz {prefix}.0/24 ...")
        _ping_sweep(prefix)
        hits = _matches(target)
        if hits:
            if verbose: print(f"Rover gefunden: {hits[0]}")
            return hits[0]
    raise RuntimeError(f"Rover (MAC {mac}) nicht im Netz gefunden. Ist er an und verbunden?")


# Byte 24: Kopf + Funktionen (aus der App, BOT.java)
B24_LIGHT = 0x80      # Licht / Nachtsicht-LED
B24_STANDUP = 0x40    # Aufrichten (Impuls, zusammen mit TLV 0x43)
B24_AUDIO = 0x20      # Ton vom Rover hoeren
B24_TALK = 0x10       # Sprechen (zusammen mit B24_AUDIO), Sprache als TLV 0x55
# Byte 19: Andocken & Alarm
B19_DOCK = 0x80       # zur Ladestation fahren
B19_CANCEL = 0x40     # Andocken abbrechen
B19_UNDOCK = 0x20     # von der Ladestation abfahren
B19_ALERT = 0x10      # Alarm-Einstellung senden, dazu 0x08 = an / 0x00 = aus
B19_ALERT_ON = 0x08

DOCK_STATES = {"n": "frei", "d": "sucht Ladestation", "D": "angedockt",
               "u": "faehrt von Station ab", "f": "Andocken fehlgeschlagen", "s": "Station gesucht"}
AUDIO_RX_RATE = 8000   # Rover-Mikrofon (gemessen)
AUDIO_TX_RATE = 11025  # so sendet die App (44100 / 4)


def _tlv(typ, data=b""):
    return bytes([typ, 0xAA]) + struct.pack("<H", len(data)) + data


class Rover:
    def __init__(self, ip: str, login: bytes, src_ip: str = "0.0.0.0"):
        self.ip = ip
        self.addr = (ip, PORT)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 21)
        except OSError:
            pass
        self.sock.bind((src_ip, 0))
        self.sock.settimeout(0.2)
        # Login-Paket (aus einem Mitschnitt der App): Bytes 0-11 = Geraete-ID/Zugang, am Ende TLV 0x06 = Token
        self.login = bytes(login)
        self.prefix = self.login[:12] + PREFIX_TYPE
        i = self.login.rfind(bytes.fromhex("06aa0400"))   # TLV 0x06 (Token)
        self.token = self.login[i + 4:i + 8] if i >= 0 else bytes(4)
        # zeitbasierter Start: steigt auch ueber neue Verbindungen hinweg weiter (Rover wartet sonst,
        # bis der Zaehler den Stand der letzten Sitzung ueberholt)
        self._counter = int(time.time() * COUNTER_RATE) & 0xffff
        self._send_lock = threading.Lock()
        self._last_send = 0.0
        self._rx_ack = 0
        self.ACK_EVERY = 2     # App: Steuerpaket nach jedem 2. empfangenen Paket
        self.quality = 0       # Byte 19 Bits 0-1: App-Stufe 1/2/3 = 0/1/2
        self.ECHO = True       # wie App: Bytes 16-17 = Bytes 18-19 des letzten Rover-Pakets
        self._echo = 0
        self._left = 0
        self._right = 0
        self._head = HEAD_NEUTRAL
        self._head_until = 0.0
        self.light = False
        self.listen = False
        self.talking = False
        self._pulse19 = 0; self._pulse19_until = 0.0    # Impuls-Befehle Byte 19
        self._standup_until = 0.0
        self._newpw = b""; self._newpw_until = 0.0      # Passwort aendern (TLV 0x02)
        self._talk_buf = bytearray(); self._talk_lock = threading.Lock()
        self._run = False
        self._send_thread = None
        self._recv_thread = None
        self.last_reply = None
        self.last_rx = 0.0
        self.reply_count = 0
        self.capture = None   # Liste [(t, bytes)], wenn Aufzeichnung aktiv
        self.on_packet = None  # Callback(bytes) fuer jedes empfangene Paket
        self.send_gaps = []    # Diagnose: [(zeit, sekunden)] Sendeaussetzer > 150 ms
        self.on_audio = None   # Callback(pcm16le bytes, 8000 Hz) fuer Ton vom Rover

    # --- Low-Level ---
    def _build(self) -> bytes:
        now = time.monotonic()
        # 16-Bit-Paketzaehler (Bytes 16-17, wie in der App). Frueher 8 Bit + feste 0x07:
        # beim Ueberlauf alle 256 Pakete lief er scheinbar rueckwaerts -> Rover setzte ~3 s aus.
        self._counter = (self._counter + 1) & 0xffff
        seq = self._echo if self.ECHO else self._counter
        b19 = (self._pulse19 if now < self._pulse19_until else 0) | (self.quality & 0x03)
        if self._head != HEAD_NEUTRAL and now >= self._head_until:
            self._head = HEAD_NEUTRAL          # automatischer Kopf-Stopp
        b24 = self._head & 0x03
        if self.light: b24 |= B24_LIGHT
        tlvs = b""
        if now < self._newpw_until:              # App: "SendRTCP: F_PW_Change"
            tlvs += _tlv(0x02, self._newpw)
        if now < self._standup_until:
            b24 |= B24_STANDUP; tlvs += _tlv(0x43)
        if self.listen or self.talking:
            b24 |= B24_AUDIO
        if self.talking:
            b24 |= B24_TALK
            with self._talk_lock:
                chunk = bytes(self._talk_buf[:1536]); del self._talk_buf[:len(chunk)]
            if chunk:
                tlvs = _tlv(0x55, chunk) + tlvs
        tlvs += _tlv(0x06, self.token)
        length = 25 + len(tlvs)
        return (self.prefix + struct.pack("<H", length)
                + struct.pack("<H", seq) + bytes([0x00, b19])
                + struct.pack("<HH", _sign_mag(self._left), _sign_mag(self._right))
                + bytes([b24]) + tlvs)

    def _send(self):
        with self._send_lock:
            try:
                self.sock.sendto(self._build(), self.addr)
            except OSError:
                pass
            now = time.perf_counter()
            if self._last_send and now - self._last_send > 0.15:   # Diagnose: Sendeloch
                self.send_gaps.append((time.time(), now - self._last_send))
            self._last_send = now

    def _send_loop(self):
        # Ersatztakt: nur wenn der Empfang nichts ausloest (wie die App: alle ~300 ms ohne Daten)
        interval = 1.0 / SEND_HZ
        while self._run:
            if time.perf_counter() - self._last_send >= interval:
                self._send()
            time.sleep(0.02)

    def _recv_loop(self):
        while self._run:
            try:
                d, _ = self.sock.recvfrom(65535)
            except OSError:
                continue
            self.last_reply = d
            self.last_rx = time.monotonic()
            self.reply_count += 1
            if d[12:14] == b"\x03\x04":
                self._echo = int.from_bytes(d[18:20], "little")
            if d[12:14] == b"\x03\x04":          # App (BOT.H): nach jedem 2. Paket ein Steuerpaket
                self._rx_ack += 1
                if self._rx_ack >= self.ACK_EVERY:
                    self._rx_ack = 0
                    self._send()
            if self.capture is not None:
                self.capture.append((time.perf_counter(), d))
            if len(d) > 32 and d[12:14] == b"\x03\x04" and d[20] == 0x01 and self.on_audio:
                try: self.on_audio(d[32:32 + int.from_bytes(d[26:28], "little")])
                except Exception: pass
            if self.on_packet is not None:
                try: self.on_packet(d)
                except Exception: pass

    # --- API ---
    def connect(self):
        for _ in range(3):
            # altes Mitschnitt-Paket wie bisher, sonst ein normales Steuerpaket mit dem Token
            self.sock.sendto(self.login if len(self.login) > 40 else self._build(), self.addr)
            time.sleep(0.1)
        self._run = True
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._send_thread = threading.Thread(target=self._send_loop, daemon=True)
        self._recv_thread.start()
        self._send_thread.start()
        for _ in range(20):
            if self.reply_count > 0:
                break
            time.sleep(0.1)
        return self.reply_count > 0

    def drive(self, left: int, right: int):
        changed = (left, right) != (self._left, self._right)
        self._left, self._right = left, right
        if changed and self._run:
            self._send()                       # sofort reagieren

    def forward(self, speed=999):  self.drive(speed, speed)
    def backward(self, speed=999): self.drive(-speed, -speed)
    def left(self, speed=999):     self.drive(-speed, speed)
    def right(self, speed=999):    self.drive(speed, -speed)
    def stop(self):                self.drive(0, 0)

    def head(self, where="stop", secs=1.5):
        """Kopfmotor: 'up'/'down' laeuft, bis 'stop' kommt (wie in der App: nur solange
        der Finger drauf ist). Sicherheitshalber stoppt er nach `secs` selbst, damit der
        Motor am Anschlag nicht weiterlaeuft und fiept. 'neutral' = 'stop'."""
        new = {"up": HEAD_UP, "down": HEAD_DOWN, "stop": HEAD_NEUTRAL,
               "neutral": HEAD_NEUTRAL, "upright": HEAD_NEUTRAL}[where]
        changed = new != self._head
        self._head = new
        self._head_until = time.monotonic() + secs if self._head != HEAD_NEUTRAL else 0.0
        if changed and self._run:
            self._send()                       # sofort reagieren (Start und Stopp)

    # --- Funktionen aus der App ---
    def set_light(self, on: bool):   self.light = bool(on)
    def change_password(self, new: str, secs=1.5):
        """Neues Rover-Passwort setzen (256-Byte-Feld, wie die App)."""
        self._newpw = new.encode()[:255].ljust(256, bytes(1))
        self._newpw_until = time.monotonic() + secs

    def standup(self, secs=1.5):     self._standup_until = time.monotonic() + secs
    def _pulse(self, bits, secs=2.0):
        self._pulse19 = bits; self._pulse19_until = time.monotonic() + secs
    def dock(self):                  self._pulse(B19_DOCK)
    def cancel_dock(self):           self._pulse(B19_CANCEL)
    def undock(self):                self._pulse(B19_UNDOCK)
    def set_alert(self, on: bool):   self._pulse(B19_ALERT | (B19_ALERT_ON if on else 0))
    def set_listen(self, on: bool):  self.listen = bool(on)

    def set_talk(self, on: bool):
        self.talking = bool(on)
        if not on:
            with self._talk_lock: self._talk_buf.clear()

    def talk_pcm(self, pcm16le: bytes):
        """Sprache an den Rover: PCM 16 Bit mono, 11025 Hz."""
        with self._talk_lock:
            self._talk_buf += pcm16le
            if len(self._talk_buf) > 44100:      # max. ~2 s Rueckstau
                del self._talk_buf[:len(self._talk_buf) - 44100]

    def close(self):
        self.stop(); self.set_talk(False); self.listen = False; time.sleep(0.2)
        self._run = False
        for th in (self._send_thread, self._recv_thread):
            if th: th.join(timeout=1)
        self.sock.close()


def battery_percent(mv: int) -> int:
    """grob wie die App: 3,60 V = leer, 3,96 V = voll"""
    return max(0, min(100, round((mv - 3600) * 100 / 360)))
