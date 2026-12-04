"""
Video-Decoder fuer 7links HSR-2.nv / Appbot Riley (aus der App com.varram.riley rekonstruiert).

Antwortpakete Typ 03 04, 32-Byte-Kopf:
  20      0x00 = Bilddaten
  21      (b & 6) >> 1 = Permutation der vier 256-Byte-Bloecke
  22-25   Offset im Bild (LE)
  26-27   Nutzlastlaenge (LE)
  28-31   Gesamtlaenge des Bildes (LE)
Volle Pakete (1024 Byte): Bloecke umsortieren, dann die ersten 16 Byte jedes
256er-Blocks mit SEED-128-ECB entschluesseln. Kuerzeres letztes Paket: Klartext.
"""
from .seed import SEED

KEY = bytes.fromhex("113471a4b5981cbadd340e3a7ec5985e")
_S = SEED(KEY)
# Ziel-Reihenfolge: welcher Quellblock landet an Position 0..3
PERM = {0: (0, 1, 2, 3), 1: (3, 2, 1, 0), 2: (1, 0, 3, 2), 3: (2, 3, 0, 1)}
_SOI, _EOI = b"\xff\xd8", b"\xff\xd9"


def unpack_payload(pkt: bytes, decrypt: bool = True) -> bytes:
    p = pkt[32:32 + int.from_bytes(pkt[26:28], "little")]
    if len(p) != 1024:
        return p
    mode = (pkt[21] & 6) >> 1
    ch = [p[i * 256:(i + 1) * 256] for i in range(4)]
    out = bytearray(b"".join(ch[i] for i in PERM[mode]))
    if decrypt:
        for o in (0, 256, 512, 768):
            out[o:o + 16] = _S.decrypt(bytes(out[o:o + 16]))
    return bytes(out)


class FrameAssembler:
    """Pakete einfuettern; liefert fertige JPEG-Bytes, sobald ein Bild komplett ist."""

    def __init__(self, decrypt=None):
        self.decrypt = decrypt  # None = automatisch erkennen
        self.buf = None; self.total = 0; self.got = 0; self.seen = set()
        self.status = None  # dict aus der 8-Byte-Statuszeile am Bildende

    def _auto(self, pkt):
        # Hotspot-Modus ist unverschluesselt: erster Block beginnt dann mit SOI
        if self.decrypt is None and int.from_bytes(pkt[22:26], "little") == 0:
            plain = unpack_payload(pkt, decrypt=False)
            self.decrypt = not plain.startswith(_SOI)

    def feed(self, pkt: bytes):
        if len(pkt) < 32 or pkt[12:14] != b"\x03\x04" or pkt[20] != 0x00:
            return None
        off = int.from_bytes(pkt[22:26], "little")
        total = int.from_bytes(pkt[28:32], "little")
        if off == 0:
            self._auto(pkt)
            self.buf = bytearray(total); self.total = total; self.got = 0; self.seen = set()
        if self.buf is None or total != self.total or off in self.seen:
            return None
        data = unpack_payload(pkt, decrypt=bool(self.decrypt))
        self.buf[off:off + len(data)] = data[:max(0, self.total - off)]
        self.seen.add(off); self.got += len(data)
        if self.got >= self.total:
            b = bytes(self.buf); self.buf = None
            self._parse_status(b[-8:])
            e = b.rfind(_EOI)
            if b.startswith(_SOI) and e > 0:
                return b[:e + 2]
        return None

    def _parse_status(self, t: bytes):
        # z. B. b"M3756n1n": Akku mV, Ladezeichen, ?, Andock-Zustand (BOT.java)
        if len(t) == 8 and t[0:1] == b"M" and t[1:5].isdigit():
            mv = int(t[1:5])
            if 0 < mv < 5000:
                self.status = {"mv": mv, "charge": chr(t[5]), "x": chr(t[6]), "dock": chr(t[7]),
                               "charging": chr(t[5]) in "cC", "raw": t.decode("latin1")}
