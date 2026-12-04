"""SEED-128 (KISA), ECB. Tabellen aus der Riley-App (seed_tables.json)."""
import json, os, struct
_T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "seed_tables.json")))
SS = [_T["Lcom/varram/riley/SEED_ECB;.SS%d" % i] for i in range(4)]
KC = [0x9e3779b9,0x3c6ef373,0x78dde6e6,0xf1bbcdcc,0xe3779b99,0xc6ef3733,0x8dde6e67,0x1bbcdccf,
      0x3779b99e,0x6ef3733c,0xdde6e678,0xbbcdccf1,0x779b99e3,0xef3733c6,0xde6e678d,0xbcdccf1b]
M = 0xffffffff
def _G(x): return SS[0][x & 255] ^ SS[1][(x >> 8) & 255] ^ SS[2][(x >> 16) & 255] ^ SS[3][(x >> 24) & 255]

class SEED:
    def __init__(self, key: bytes, endian=">"):
        self.e = endian
        A, B, C, D = struct.unpack(endian + "4I", key)
        K = []
        for i in range(16):
            K.append(_G((A + C - KC[i]) & M)); K.append(_G((B - D + KC[i]) & M))
            if i % 2 == 0:
                t = A; A = ((A >> 8) | (B << 24)) & M; B = ((B >> 8) | (t << 24)) & M
            else:
                t = C; C = ((C << 8) | (D >> 24)) & M; D = ((D << 8) | (t >> 24)) & M
        self.K = K

    @staticmethod
    def _F(R0, R1, k0, k1):
        T0 = R0 ^ k0; T1 = R1 ^ k1
        T1 = _G(T1 ^ T0); T0 = _G((T0 + T1) & M); T1 = _G((T1 + T0) & M); T0 = (T0 + T1) & M
        return T0, T1

    def _crypt(self, block, keys):
        L0, L1, R0, R1 = struct.unpack(self.e + "4I", block)
        for r in range(16):
            T0, T1 = self._F(R0, R1, keys[2*r], keys[2*r+1])
            L0, L1, R0, R1 = R0, R1, L0 ^ T0, L1 ^ T1
        return struct.pack(self.e + "4I", R0, R1, L0, L1)

    def encrypt(self, b): return self._crypt(b, self.K)
    def decrypt(self, b):
        K = self.K; rk = []
        for r in range(15, -1, -1): rk += [K[2*r], K[2*r+1]]
        return self._crypt(b, rk)
