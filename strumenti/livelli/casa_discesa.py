"""Sotto la grande casa: la lunga scala sotto la botola (1 gennaio 2027; Bru: "una lunga scala che si collega alla botola"; poi v237:
"la scala verso giu dalla botola fatta meglio l'ingresso alla stanza non e' coerente con la botola").

    /usr/bin/python3 -I strumenti/livelli/casa_discesa.py [cartella_prove]      (15 s, dai pezzi e dalle mappe della casa)

In cima la casa e' tagliata come una casa di bambole: il pavimento della stanza dei peluche visto da fuori, con la stessa botola aperta,
il tappeto ripiegato e lo spessore delle travi. I gradini che si vedono nel vano escono da sotto il solaio; poi lo scalone di marmo
dei disegni di Bru (casa_scalone, ritagliato da casa_cantina_sotto.ritaglio), allungato ripetendo i suoi scalini dove combaciano, a
rampe che si incrociano nel vuoto. Scendendo la pietra diventa quella viola dell'altare. Appese al buio coi fili rossi, le cose di casa.
Le visioni (`visioni` nel json, casa_visioni.py) stanno dietro: <zona>_vuoto.png dice dove non c'e' niente davanti.
Ogni rampa si percorre tenendo premuto destra o sinistra (`rampe`). Poi casa_stanze.py (le uscite)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_altare as al          # noqa: E402
import casa_botola as cb          # noqa: E402
import casa_cantina as cc         # noqa: E402
import casa_cantina_sotto as cs   # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_visioni as vi         # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_discesa'
RAMPE = 6
W, H = 1400, 2070
XS, XD = 560, 841                                 # l'asse dei pilastrini a sinistra e a destra
LARGO = 140                                       # i pianerottoli
COPIE, PX, PY = 2, 53, 26                         # lo scalone si allunga di due tratti di quattro scalini
DX, DY = COPIE * PX, COPIE * PY
PASSO = 183 + DY                                  # quanto scende ogni rampa sulla mappa
VX = XD + 92                                      # l'asse della botola: la sua scala finisce contro l'angolo del pianerottolo
FILO_Y = 240                                      # il bordo davanti del solaio
SPESSORE = 18
ARRIVO = 382                                      # dove i gradini della botola toccano il primo pianerottolo
Y0 = ARRIVO + 4
ULTIMO = Y0 + PASSO * (RAMPE - 1) + 137 + DY      # il pianerottolo in fondo (il suo bordo dietro)
FONDO = ULTIMO + 132                              # e dove comincia la scala verso lo studio
CADE = 128                                        # in quanti pixel il muro sotto si perde nel buio
PIETRA = [(0, (9, 9, 12)), (50, (28, 29, 33)), (90, (58, 60, 62)), (130, (94, 97, 96)), (170, (134, 136, 130)), (210, (176, 177, 166))]
LEGNO = [(28, 18, 10), (41, 30, 21), (58, 41, 27), (78, 55, 37), (94, 66, 46), (107, 75, 50), (120, 87, 56), (120, 93, 71), (144, 104, 73)]


def tinta(rgb, t):
    """la pietra di Bru che scendendo diventa quella viola dell'altare"""
    if t <= 0: return rgb
    v = al.rampa(rgb, al.VIOLA)
    return np.clip(rgb * (1 - t) + v * t, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------------------------------------- lo scalone di Bru
class Scalone:
    """i pezzi dello scalone, ritagliati e allungati; le coordinate di una rampa (che scende a sinistra) partono da (600, 120) della
    sua sala, con la parte alta spostata di (DX, -DY)"""
    def __init__(self, el):
        A, m, _ = cs.ritaglio(el)
        self.A = A
        yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]]
        f = m & (xx >= 608) & (xx < 787) & (yy <= 361.0 - 0.4774 * (xx - 631.7))
        f |= m & (xx >= 608) & (xx < 632) & (yy < 363)
        rgba = np.dstack([A, np.where(f, 255, 0)]).astype(np.uint8)
        passi = np.asarray(Image.open(os.path.join(ART, 'casa_scalone_passi.png')))[..., 3] > 0
        p = passi & (yy >= 180) & (yy < 350) & (xx >= 600) & (xx < 836)
        ring = np.zeros(A.shape[:2] + (4,), np.uint8)
        for q, x, y, px, py in json.load(open(os.path.join(ART, 'casa_scalone_pezzi.json')))['pezzi']:
            if 'scalone/corrimano' in q:
                a = np.asarray(Image.open(os.path.join(ART, q)).convert('RGBA'))
                ring[y - py:y - py + a.shape[0], x - px:x - px + a.shape[1]] = a
        rgba = self.dietro_pulito(rgba, ring)
        c = self.giunta(A)
        self.rampa, self.passi, self.ringhiera = (self.allunga(v, c) for v in (rgba, np.dstack([p, p, p, p]).astype(np.uint8) * 255, ring))
        self.passi = self.passi[..., 3] > 0
        for x in range(30, 187 + DX):                                            # il filo scuro sotto lo zoccolo, intero
            y = np.nonzero(self.rampa[:, x, 3])[0].max()
            self.rampa[y - 1:y + 1, x, :3] = (58, 54, 46); self.rampa[y, x, :3] = (38, 35, 30)
        d = 'pezzi/casa/scale/scalone/'
        self.su, self.giu, self.dietro, self.angolo = (so.pezzo(d + n) for n in ('pilastrino_su', 'pilastrino_giu', 'pilastrino_dietro', 'pilastrino_dx'))
        self.balaustra = so.pezzo(d + 'balaustra')
        self.fascia = A[277:292, 830:1002]                                       # la cornice sotto la balaustra
        self.zampa = A[292:344, 787:806]                                         # il pilastro sotto il pilastrino
        b = np.asarray(Image.open(os.path.join(ART, 'casa_ballatoio.png')).convert('RGB'))
        self.fianco = b[352:428, 328:338]                                        # il corrimano visto di fianco

    def dietro_pulito(self, a, ring):
        """la ringhiera dietro nel ritaglio ha i vuoti sfrangiati (li' c'era la parete): al suo posto quella davanti, che e' la stessa"""
        m = ring[..., 3] > 127
        v = []
        for su in range(92, 110):
            q = np.roll(ring, -su, 0); k = np.roll(m, -su, 0) & (a[..., 3] > 127); k[:, 776:] = False
            alto = np.argmax(np.roll(m, -su, 0), 0)                               # solo il corrimano: le prime dieci righe
            yy = np.mgrid[0:a.shape[0], 0:a.shape[1]][0]; k &= (yy < alto + 10)
            v.append((np.abs(q[..., :3].astype(int) - a[..., :3])[k].mean(), su))
        su = min(v)[1]
        o = a.copy(); yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        orlo = 241.0 - 0.4774 * (xx - 660)                                         # dove cominciano gli scalini
        via = (xx >= 631) & (xx < 787) & (yy < orlo - 2)
        o[via] = 0
        q = np.roll(ring, -su, 0); k = np.roll(m, -su, 0) & (xx >= 631) & (xx < 787)
        for x in range(631, 787):                                                # dove la strisciolina non arriva (sotto il pilastrino)
            y = np.nonzero(k[:, x])[0]
            if len(y) and y.max() + 1 < orlo[0, x]:
                g = slice(y.max() + 1, int(orlo[0, x]) + 1); o[g, x] = a[g, x]; o[g, x, 3] = 255
        o[k] = q[k]
        print('ringhiera dietro: quella davanti, piu\' in alto di', su)
        return o

    def giunta(self, A):
        """la colonna dove gli scalini spostati di un tratto combaciano meglio"""
        v = []
        for c in range(700, 780):
            e = 0
            for i in range(-2, 2):
                y = int(262 - 0.4815 * (c + i - 632)); r = np.arange(y - 58, y + 110)
                e += np.abs(A[r, c + i].astype(int) - A[np.minimum(r + PY, A.shape[0] - 1), c + i - PX]).sum()
            v.append((e, c))
        return min(v)[1]

    def allunga(self, a, c):
        o = np.zeros((252 + DY, 240 + DX, a.shape[2]), np.uint8)
        q = np.pad(a, ((60, 60), (0, 0), (0, 0)))

        def metti(x0, x1, da, giu):                                              # colonne [x0, x1) della tela = sorgente da x - da, piu' in alto di 'giu'
            o[:, x0 - 600:x1 - 600] = q[60 + 120 - DY + giu:60 + 120 - DY + giu + o.shape[0], x0 - da:x1 - da]
        metti(600, c, 0, 0)
        for k in range(1, COPIE + 1): metti(c + PX * (k - 1), c + PX * k, PX * k, PY * k)
        metti(c + DX, 840 + DX, DX, DY)
        return o


def metti(M, S, a, x, y, t=0.0, s=1.0):
    """un pezzo RGBA sulla mappa con l'angolo in (x, y); in S quanto e' pieno"""
    h, w = a.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    q = a[y0 - y:y1 - y, x0 - x:x1 - x]; m = q[..., 3] > 127
    M[y0:y1, x0:x1][m] = tinta(q[..., :3], t)[m]; S[y0:y1, x0:x1][m] = s


def muro(M, S, sotto, x0, x1, corsi, t):
    """il muro di blocchi sotto un orlo: sotto[x] e' la riga da cui parte (per x in x0..x1); si perde in CADE pixel"""
    yy = np.arange(H)[:, None]; y = np.asarray(sotto)[None, :]
    d = yy - y
    m = (d >= 0) & (d < CADE)
    q = tinta(corsi[:, x0:x1], t); v = np.where(d < 10, 0.55, np.where(d < 14, 0.78, 1.0))[..., None]
    M[:, x0:x1][m] = (q * v)[m].astype(np.uint8)
    k = 1 - np.clip(d / float(CADE), 0, 1)
    S[:, x0:x1][m] = (0.94 * k * k * (3 - 2 * k))[m]


def zampa(M, S, sc, x, y, t):
    """il pilastro sotto un pilastrino d'angolo, che sparisce col muro"""
    z = np.concatenate([sc.zampa, sc.zampa[::-1], sc.zampa, sc.zampa[::-1]])[:CADE]
    k = 1 - np.arange(CADE) / float(CADE)
    M[y:y + CADE, x:x + z.shape[1]] = tinta(z, t); S[y:y + CADE, x:x + z.shape[1]] = (k * k * (3 - 2 * k))[:, None]


def pianerottolo(M, S, sc, el, rng, corsi, lato, asse, dietro, davanti, t, apre=None, scende=None):
    """il piano di lastre fra due rampe, con la balaustra dietro, di fianco e davanti; lato -1 a sinistra, 1 a destra. 'apre' e
    'scende': (x0, x1) dove la balaustra dietro o davanti manca per una scala. Torna i pezzi davanti [(rgba, x, y piede, px, py)]"""
    x0, x1 = (asse - LARGO, asse + 11) if lato < 0 else (asse - 10, asse + LARGO)
    fuori = x0 if lato < 0 else x1 - 20
    L = al.lastre_(el, x1 - x0, davanti - dietro, rng, (0 if lato < 0 else 10, 6))
    M[dietro:davanti, x0:x1] = tinta((L * 0.94).astype(np.uint8), t); S[dietro:davanti, x0:x1] = 1
    M[dietro:dietro + 2, x0:x1] = (M[dietro:dietro + 2, x0:x1] * 0.45).astype(np.uint8)
    f = np.concatenate([sc.fascia, sc.fascia[:, ::-1]], 1)[:, :x1 - x0]
    M[davanti:davanti + f.shape[0], x0:x1] = tinta(f, t); S[davanti:davanti + f.shape[0], x0:x1] = 1
    muro(M, S, np.full(x1 - x0, davanti + f.shape[0]), x0, x1, corsi, t)
    zampa(M, S, sc, fuori + (0 if lato < 0 else 1), davanti + f.shape[0] - 1, t)
    # di fianco: il corrimano visto da sopra, fra i due pilastrini; fuori dal corrimano la costa della pietra
    fx = fuori + 5
    for x, c in zip(range(fuori, fuori + 5) if lato < 0 else range(fuori + 19, fuori + 14, -1), ((46, 43, 37), (126, 119, 103), (112, 105, 90), (98, 92, 79), (70, 65, 56))):
        M[dietro:davanti, x] = tinta(np.array(c, np.uint8)[None, None], t)
    n = davanti - dietro
    b = np.concatenate([sc.fianco, sc.fianco[::-1]] * (n // 76 + 1))[:n]
    b = b if lato < 0 else b[:, ::-1]
    M[dietro - 34:dietro - 34 + n - 8, fx:fx + 10] = tinta(b[:n - 8], t); S[dietro - 34:dietro - 34 + n - 8, fx:fx + 10] = 1
    M[dietro - 34:dietro - 34 + n - 8, [fx - 1, fx + 10]] = tinta(np.full((1, 1, 3), (46, 43, 37), np.uint8), t)

    def ringhiera(a, b, y):                                                       # balaustri interi fra due pilastrini
        larga = b - a
        if larga < 14: return None
        k = int(round((larga - 2) / 13.75)); s = max(0, int(round((k * 13.75 - larga) / 2)))
        q = sc.balaustra[:, s:s + larga].copy()
        return q if q.shape[1] == larga else None
    # dietro: sta nella mappa
    buchi = [apre] if apre else []
    tratti, a = [], x0 + 20
    fine = x1 - 21 if lato < 0 else x1 - 20
    for g in buchi: tratti.append((a, g[0])); a = g[1]
    tratti.append((a, fine))
    for a, b in tratti:
        q = ringhiera(a, b, dietro)
        if q is not None: metti(M, S, q, a, dietro + 2 - 43, t)
    if not apre: metti(M, S, sc.angolo[:51], fuori, dietro + 2 - 50, t)
    # davanti: pezzi, che coprono le gambe di chi sta dietro
    fuori_ = []
    tratti, a = [], x0 + 20
    if scende: tratti.append((a, scende[0])); a = scende[1]
    tratti.append((a, fine))
    for a, b in tratti:
        q = ringhiera(a, b, davanti)
        if q is not None: fuori_.append((q, a, davanti + 11, 0, 43))
    fuori_.append((sc.angolo, fuori, davanti + 11, 0, 52))
    return fuori_


def gradini(n, larga, rng):
    """gradini di fronte, interi: quelli di Bru (scala_pietra, gli stessi del vano della botola), larghi quanto serve"""
    p = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/interni/scala_pietra.png')).convert('RGBA'))
    righe = [(80, 91), (91, 102), (102, 114), (113, 125)]
    o, tagli, y = [], [0], 0
    for i in range(n):
        a, b = righe[(i * 3 + i // 4) % 4]
        x0 = int(np.nonzero((p[a:b, :, 3] > 127).all(0))[0].min()) + 9
        r = p[a:b, x0:x0 + 46, :3]
        r = np.concatenate([r, r[:, ::-1], r, r[:, ::-1]], 1)[:, int(rng.integers(0, 60)):]
        o.append(r[:, :larga]); y += b - a; tagli.append(y)
    return np.concatenate(o), tagli


def scala_dritta(M, S, sc, cx, y0, y1, larga, rng, t, luce=None):
    """una rampa che scende verso di noi, coi corrimano ai due lati; torna dove si cammina (x0, y0, x1, y1)"""
    g, tagli = gradini((y1 - y0) // 11 + 2, larga, rng)
    g = tinta(g[:y1 - y0], t)
    if luce is not None: g = (g * luce[:y1 - y0, None, None]).astype(np.uint8)
    x0 = cx - larga // 2
    M[y0:y1, x0:x0 + larga] = g; S[y0:y1, x0:x0 + larga] = 1
    b = np.concatenate([sc.fianco, sc.fianco[::-1]] * 4)[:y1 - y0]
    for x, q in ((x0 - 12, b), (x0 + larga + 2, b)):
        M[y0:y1, x:x + 10] = tinta(q, t); M[y0:y1, [x - 1, x + 10]] = tinta(np.full((1, 1, 3), (46, 43, 37), np.uint8), t)
        S[y0:y1, x - 1:x + 11] = 1
    M[y0:y1, [x0 - 1, x0 + larga]] = (22, 21, 20)
    return x0 + 9, y0, x0 + larga - 9, y1


# ------------------------------------------------------------------------------------------------- il solaio con la botola
def solaio():
    """il pavimento della stanza dei peluche tagliato davanti: le sue mattonelle, la botola aperta e il tappeto ripiegato come nella
    stanza; davanti il bordo, le travi in testa. (RGBA, la x della botola, la y del taglio, quanto si vede 0-1)"""
    G, gx, gy = 36, 595, 547                                                      # la griglia di la'
    nx, ny = 11, 6
    x0, y0 = gx - 2 * G, gy - ny * G                                              # l'angolo nella stanza
    s = np.asarray(Image.open(os.path.join(ART, ci.CART, 'parquet.png')).convert('RGB'))
    sani = [0, 1, 2, 4, 5, 8, 14, 15]; rng = np.random.default_rng(12)
    o = np.zeros((ny * G + SPESSORE, nx * G, 4), np.uint8)
    for j in range(ny):
        for i in range(nx):
            k = sani[int(rng.integers(8))]; o[j * G:(j + 1) * G, i * G:(i + 1) * G, :3] = s[:, k * G:(k + 1) * G]
    P = np.asarray(Image.open(os.path.join(ART, 'casa_peluche.png')).convert('RGB'))
    a, b, c, d = 683, 452, 759, 528                                               # la cornice della botola, quella vera
    o[b - y0:d - y0, a - x0:c - x0, :3] = P[b:d, a:c]
    o[..., 3] = 255
    J = json.load(open(os.path.join(ART, 'casa_peluche.json'), encoding='utf-8'))
    for q in (J['tappeto'], J['botola']):
        f = np.asarray(Image.open(os.path.join(ART, q['file'])).convert('RGBA'))[:, (q['n'] - 1) * q['w']:q['n'] * q['w']]
        for v in range(f.shape[0]):
            y = q['y'] + v - y0
            if not 0 <= y < ny * G: continue
            x = q['x'] - x0; m = f[v, :, 3] > 127
            o[y, x:x + f.shape[1], :3][m] = f[v, :, :3][m]
    # il taglio: l'asse in luce, le tavole, le teste delle travi
    y = ny * G
    for a, b, c in ((0, 1, LEGNO[0]), (1, 3, LEGNO[8]), (3, 5, LEGNO[5]), (5, 6, LEGNO[0]), (6, SPESSORE, (10, 8, 9))): o[y + a:y + b, :, :3] = c
    for i in range(nx):
        x = i * G + 11
        o[y + 6:y + 17, x:x + 14, :3] = LEGNO[3]; o[y + 6:y + 17, [x, x + 13], :3] = LEGNO[0]; o[y + 16, x:x + 14, :3] = LEGNO[0]
        o[y + 7:y + 15, x + 1, :3] = LEGNO[6]; o[y + 9:y + 13, x + 4:x + 10, :3] = LEGNO[2]; o[y + 10:y + 12, x + 5:x + 9, :3] = LEGNO[4]
    return o, cb.X0 + cb.LATO // 2 - x0, ny * G


# ------------------------------------------------------------------------------------------------- cosa c'e' e dove
APPESE = [('ritratto_vecchia', 330, 300, 190), ('pendolo', 222, 440, 260), ('pezzi/casa/peluche/bambola_blu', 372, 470, 250), ('finestra_viola', 1262, 500, 250),
          ('pezzi/casa/peluche/orso_vecchio', 1336, 690, 230), ('ritratto_signore', 1254, 800, 230), ('specchio', 250, 842, 230), ('porta_arco', 1180, 1030, 300),
          ('pezzi/casa/peluche/bambola_marinara', 358, 1030, 260), ('ritratto_famiglia', 250, 1180, 240), ('sedia_fondo_1', 1062, 1096, 210),
          ('pezzi/casa/peluche/bambola_ricci', 1176, 1390, 260), ('ritratto_fanciulla', 1110, 1540, 200), ('pendolo', 156, 1470, 220), ('specchio', 1226, 1610, 230),
          ('pezzi/casa/peluche/coniglio', 168, 1700, 240), ('ritratto_vecchia', 330, 1800, 200)]
# (gruppo, rampa, pixel dal pilastrino in basso, 0 dietro - 1 davanti); rampa -1: un punto della mappa
CANDELE = [('candele_03', -1, XD + 26, ARRIVO + 30), ('candele_01', 0, 196, -0.13), ('candele_02', 0, 92, -0.13), ('candele_05', -1, XS - 106, Y0 + 338), ('candele_02', 1, 170, -0.13), ('candele_01', 1, 66, -0.13),
           ('candele_04', -1, XD + 104, Y0 + PASSO + 338), ('candele_02', 2, 204, -0.13), ('candele_01', 2, 118, -0.13), ('candele_03', -1, XS - 108, Y0 + PASSO * 2 + 338), ('candele_02', 3, 150, -0.13),
           ('candele_01', 3, 60, -0.13), ('candele_05', -1, XD + 104, Y0 + PASSO * 3 + 338), ('candele_01', 4, 190, -0.13), ('candele_02', 4, 84, -0.13), ('candele_04', -1, XS - 106, Y0 + PASSO * 4 + 338),
           ('candele_02', 5, 176, -0.13), ('candele_01', 5, 70, -0.13), ('candele_03', -1, XD + 32, ULTIMO + 92)]
COSE = [('pendolo', XS - 100, Y0 + 137 + DY + 24, True), ('statua_anelli', XD + 102, Y0 + PASSO + 137 + DY + 30, True), ('sedia_spalle_1', XS - 92, Y0 + PASSO * 2 + 137 + DY + 44, True),
        ('pezzi/casa/peluche/orso_miele', XD + 100, Y0 + PASSO * 3 + 137 + DY + 30, True), ('pezzi/casa/peluche/bambola_fiocco', XD + 76, Y0 + PASSO * 3 + 137 + DY + 22, True),
        ('pezzi/casa/peluche/gatto_nero', XD + 104, ARRIVO + 128, True), ('gabbia', XS - 98, Y0 + PASSO * 4 + 137 + DY + 30, True), ('pezzi/casa/peluche/bambola_viola', XS - 104, Y0 + PASSO * 2 + 150 + DY + 90, True)]
_CX = VX                                          # l'ultima scala, sullo stesso asse della botola
assert RAMPE % 2 == 0
USCITE = {'su': {'rett': [VX - 24, FILO_Y + SPESSORE, VX + 24, FILO_Y + SPESSORE + 20], 'entrata': [VX, FILO_Y + SPESSORE + 44], 'verso': [0, 1]},
          'giu': {'rett': [_CX - 24, H - 34, _CX + 24, H - 6], 'entrata': [_CX, H - 78], 'verso': [0, -1]}}


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(31)
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    S = np.zeros((H, W))                                                          # quanto c'e' davanti al buio
    _, B = cc.blocchi()
    corsi = cc.corsi(H // 15 + 2, W, B, rng)[0][:H]
    sc = Scalone(el)
    ok = np.zeros((H, W), bool)
    pezzi, rampe, file = [], [], {}

    def tono(k): return float(np.clip((k - 0.6) / 4.6, 0, 1)) * 0.92             # quanto viola al numero di rampa k

    def posa(nome, a, x, y, px, py):                                              # un pezzo: il file (uno per disegno) e dove sta
        chiave = a.tobytes()
        if chiave not in file:
            file[chiave] = 'scala_%s_%02d' % (nome, len(file)); sp.scrivi(file[chiave], a)
        pezzi.append(['pezzi/casa/sotto/%s.png' % file[chiave], int(x), int(y), int(px), int(py)])

    for f in os.listdir(os.path.join(ART, 'pezzi/casa/sotto')):
        if f.startswith('scala_'): os.remove(os.path.join(ART, 'pezzi/casa/sotto', f))
    # ------------------------------------------------------------------------------------------ le cose appese nel buio
    for nome, x, y, lungo in APPESE:
        t = so.pezzo(nome); h, w = t.shape[:2]
        q = t.copy(); q[..., :3] = (q[..., :3] * 0.84).astype(np.uint8)
        for xf in ([x] if w < 50 else [x - w // 4, x + w // 4]):                  # il filo che sale e sparisce
            for j in range(lungo):
                v = 1 - j / float(lungo)
                if y - j >= 0 and v > 0.06:
                    M[y - j, xf] = np.maximum((np.array(df.FILO['chiaro' if j % 5 else 'medio']) * v).astype(np.uint8), M[y - j, xf])
                    S[y - j, xf] = max(S[y - j, xf], v)
        metti(M, S, q, x - w // 2, y)
    # ------------------------------------------------------------------------------------------ dal vano al primo pianerottolo
    taglio = FILO_Y + SPESSORE
    giu = 0.20 + 0.80 * al.liscio((np.arange(ARRIVO - taglio + 10) - 4) / 62.0)
    davanti = Y0 + 150
    P = pianerottolo(M, S, sc, el, rng, corsi, 1, XD, ARRIVO, davanti, 0, apre=(XD + 44, XD + LARGO))
    a, b, c, d = scala_dritta(M, S, sc, VX, taglio - 8, ARRIVO + 2, 62, rng, 0, giu)
    ok[b:d + 20, a:c] = True
    ok[ARRIVO + 11:davanti - 7, XD + 14:XD + LARGO - 18] = True
    b = np.concatenate([sc.fianco, sc.fianco[::-1]])[:60]                        # il corrimano dall'angolo alla prima rampa
    M[ARRIVO - 34:ARRIVO + 20, XD - 5:XD + 5] = b[:54]; M[ARRIVO - 34:ARRIVO + 20, [XD - 6, XD + 5]] = (46, 43, 37); S[ARRIVO - 34:ARRIVO + 20, XD - 6:XD + 6] = 1
    for x in (XD - 10, XD + 44, XD + LARGO - 20): metti(M, S, sc.angolo[:51], x, ARRIVO + 2 - 50, 0)
    for q, x, y, px, py in P: posa('ringhiera', q, x, y, px, py)
    # ------------------------------------------------------------------------------------------ le rampe e i pianerottoli
    for k in range(RAMPE):
        y = Y0 + PASSO * k; t = tono(k); sin = k % 2 == 0                         # la prima scende a sinistra
        larga = sc.rampa.shape[1]
        ox = XS - 21 if sin else XD + 21 - larga + 1                              # dove va la colonna 0 della tela

        def vol(a): return a if sin else a[:, ::-1]
        asse_giu, asse_su = (XS, XD) if sin else (XD, XS)
        # il piano d'arrivo, prima della rampa che ci scende sopra
        t2 = tono(k + 1); dietro = y + 137 + DY
        if k < RAMPE - 1:
            davanti = y + PASSO + 150
            P = pianerottolo(M, S, sc, el, rng, corsi, -1 if sin else 1, asse_giu, dietro, davanti, t2)
        else:
            davanti = FONDO; cx = _CX
            P = pianerottolo(M, S, sc, el, rng, corsi, 1, asse_giu, dietro, davanti, t2, scende=(XD + 44, XD + LARGO))
            b = np.concatenate([sc.fianco, sc.fianco[::-1]])[:davanti - (y + 241 + DY)]        # dal pilastrino della rampa all'angolo
            M[y + 212 + DY:y + 212 + DY + len(b), XD - 5:XD + 5] = tinta(b, t2); M[y + 212 + DY:y + 212 + DY + len(b), [XD - 6, XD + 5]] = tinta(np.full((1, 1, 3), (46, 43, 37), np.uint8), t2)
            P += [(sc.angolo, x, davanti + 11, 0, 52) for x in (XD - 10, XD + 44)]
            zampa(M, S, sc, XD - 9, davanti + 14, t2)
        a, b = (asse_giu - LARGO + 18, asse_giu - 14) if sin else (asse_giu + 14, asse_giu + LARGO - 18)
        ok[dietro + 11:davanti - 7, a:b] = True
        # il muro sotto la rampa, poi la rampa
        x = np.arange(632, 788 + DX)
        sotto = y + 361.0 - 120 + DY - 0.4774 * (x - 631.7) - np.clip((x - 632) / float(155 + DX), 0, 1) * (DY - 0.4774 * DX)
        X = ox + (x - 600) if sin else ox + larga - 1 - (x - 600)
        o = np.argsort(X); muro(M, S, np.round(sotto[o] - 5), int(X.min()), int(X.max()) + 1, corsi, t)
        zampa(M, S, sc, asse_su - 9, y + 161 + 9, t)
        metti(M, S, vol(sc.rampa), ox, y, t)
        metti(M, S, sc.angolo[:51], asse_su - 10, y + 58 - 50, t)                  # i pilastrini in alto: dietro, e davanti (pezzo)
        posa('pilastro', np.dstack([tinta(sc.su[..., :3], t), sc.su[..., 3]]), asse_su, y + 161, 10, 52)
        posa('pilastro', np.dstack([tinta(sc.giu[..., :3], t), sc.giu[..., 3]]), asse_giu, y + 241 + DY, 10, 50)
        metti(M, S, sc.giu, asse_giu - 10, y + 241 + DY - 50, t)
        for q, xx_, yy_, px, py in P: posa('ringhiera', np.dstack([tinta(q[..., :3], t2), q[..., 3]]), xx_, yy_, px, py)
        # il corrimano davanti, a strisce col loro piede
        r = vol(sc.ringhiera); r = np.dstack([tinta(r[..., :3], t), r[..., 3]])
        for a in range(0, larga, 13):
            q = r[:, a:a + 13]; rr = np.nonzero((q[..., 3] > 127).any(1))[0]
            if not len(rr): continue
            f = int(np.nonzero(q[:, q.shape[1] // 2, 3] > 127)[0].max()) if (q[:, q.shape[1] // 2, 3] > 127).any() else int(rr.max())
            posa('corrimano', q[rr.min():rr.max() + 1], ox + a, y + f, 0, f - rr.min())
        p = vol(sc.passi)
        ok[y:y + p.shape[0], ox:ox + larga] |= p
        # le rampe per i tasti: dove si sale di lato
        pende = -(75.0 + DY) / (154 + DX)
        if sin: rampe.append({'x0': ox + 30, 'x1': ox + 186 + DX, 'alto': y + 134 + DY, 'basso': y + 228 + DY, 'pende': round(pende, 4)})
        else: rampe.append({'x0': ox + larga - 1 - (186 + DX), 'x1': ox + larga - 1 - 30, 'alto': round(y + 134 + DY + pende * (156 + DX)), 'basso': round(y + 228 + DY + pende * (156 + DX)), 'pende': round(-pende, 4)})
    # ------------------------------------------------------------------------------------------ l'ultima scala, verso lo studio
    a, b, c, d = scala_dritta(M, S, sc, cx, FONDO, H, 62, rng, tono(RAMPE))
    ok[FONDO - 20:H - 6, a:c] = True
    # il solaio: un pezzo, che copre chi ci passa sotto
    tav, bx, by = solaio()
    sp.scrivi('solaio', tav)
    pezzi.append(['pezzi/casa/sotto/solaio.png', VX, FILO_Y + SPESSORE + 54, bx, by + SPESSORE + 54])
    v = np.ones(tav.shape[:2]); n = tav.shape[1]
    xx, yy = np.meshgrid(np.arange(n), np.arange(tav.shape[0]))
    v = al.liscio(np.minimum(xx, n - 1 - xx) / 120.0) * al.liscio(yy / 96.0)        # quanto si vede: i lati si perdono nel buio
    sol = np.zeros((H, W)); sol[FILO_Y - by:FILO_Y - by + tav.shape[0], VX - bx:VX - bx + n] = v
    # ------------------------------------------------------------------------------------------ il filo rosso, dalla botola in giu'
    def sul(k, u, v):
        """un punto sulla rampa k: u pixel dal pilastrino in basso, v da dietro (0) a davanti (1)"""
        sin = k % 2 == 0; x = 21 + u
        y = Y0 + PASSO * k + 142 + DY + 75 * v - max(0, x - 32) * (75.0 + DY) / (154 + DX)
        return ((XS + u) if sin else (XD - u)), y
    lungo = 166 + DX
    P = [(VX + 4, taglio), (VX - 3, ARRIVO - 60), (VX + 6, ARRIVO), (VX - 10, ARRIVO + 60), (XD + 40, Y0 + 100)]
    for k in range(RAMPE):
        w = -1 if k % 2 == 0 else 1; x = XS if k % 2 == 0 else XD
        P += [sul(k, lungo * (1 - q / 9.0), 0.5 + 0.20 * np.sin(q * 1.3 + k)) for q in range(10)]
        d = Y0 + PASSO * k + 137 + DY
        P += [(x + w * 34, d + 62), (x + w * 62, d + 96), (x + w * 50, d + 128), (x + w * 24, d + 146)] if k < RAMPE - 1 else [(cx + 10, d + 70), (cx - 6, d + 110), (cx + 5, FONDO + 30), (cx - 3, H - 8)]
    P = np.array(P, float); q = np.linspace(0, len(P) - 1.001, 9000); i = q.astype(int); u = (q - i)[:, None]
    p0, p1, p2, p3 = (P[np.clip(i + a, 0, len(P) - 1)] for a in (-1, 0, 1, 2))
    C = 0.5 * (2 * p1 + (p2 - p0) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * u ** 3)      # una curva che passa per tutti
    so.filo_per_terra(M, C, S > 0.99)
    # ------------------------------------------------------------------------------------------ le candele, i giochi, le cose sui piani
    E = so.sotto_json(); candele = []
    for nome, k, u, v in CANDELE:
        x, y = sul(k, u, v) if k >= 0 else (u, v)
        p, g_ = so.gruppo_candele(E, nome, int(x), int(y), accese=True)
        pezzi.append(p); candele.append(g_)
    for f, x, y, chiude in COSE:
        a = so.pezzo(f); g_ = a.shape[1] // 2
        pezzi.append([('pezzi/casa/' + f[2:] if f.startswith('./') else f if '/' in f else ci.CART + f) + ('' if f.endswith('.png') else '.png'), x, y, g_, a.shape[0]])
        if chiude: so.ellisse_chiusa(ok, x, y - 4, g_ + 7, 12)
    for g_ in candele: so.ellisse_chiusa(ok, g_['x'], g_['y'] - 2, 15, 8)
    u = {'su': {'rett': [VX - 24, taglio, VX + 24, taglio + 20], 'entrata': [VX, taglio + 44], 'verso': [0, 1]},
         'giu': {'rett': [cx - 24, H - 34, cx + 24, H - 6], 'entrata': [cx, H - 78], 'verso': [0, -1]}}
    assert u == USCITE, u
    # cosa copre il buio: per le visioni, che stanno dietro a tutto
    V = np.maximum(S, sol)
    for f, x, y, px, py in pezzi:
        if f.endswith('solaio.png'): continue
        a = so.pezzo(f)[..., 3] > 127; x0, y0 = x - px, y - py
        b = V[max(0, y0):y0 + a.shape[0], max(0, x0):x0 + a.shape[1]]; b[a[max(0, -y0):, max(0, -x0):][:b.shape[0], :b.shape[1]]] = 1
    o = np.zeros((H, W, 4), np.uint8); o[..., 3] = np.round(V * 255)
    Image.fromarray(o).save(os.path.join(ART, ZONA + '_vuoto.png'), optimize=True)
    vi.quanto_si_vede(V)
    M, ok = so.scrivi_zona(ZONA, 'La scala sotto la botola', M, ok, pezzi, USCITE, (VX, ARRIVO + 40), (0, 1), prove, candele=candele, rampe=rampe,
                          visioni=vi.dati(ZONA + '_vuoto.png'), sbuca=[VX, ARRIVO + 24])
    notte(M, S, sol, pezzi, candele, prove)


def notte(M, S, sol, pezzi, candele, prove):
    from scipy.ndimage import gaussian_filter
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    livello = np.maximum(0.65 * S, 0.68 * sol)
    livello *= 1 - 0.14 * np.clip(yy / H, 0, 1)
    livello *= 1 - al.liscio((yy - (FONDO + 20)) / 150.0) * 0.97                     # in fondo scende nel buio
    livello = gaussian_filter(livello, 2.5)
    # la luce della stanza: dal vano cade sui gradini e sul primo pianerottolo
    d = np.hypot((xx - VX) * 1.15, (yy - (ARRIVO - 30)) * 0.8)
    luce = 0.62 / (1 + (d / 120.0) ** 2) ** 1.5 * np.clip(livello / 0.5, 0, 1)
    base = so.scrivi_notte(ZONA, livello, prove, luci=[(luce, (0.80, 0.90, 1.0))])
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(XS - 60, Y0 + PASSO + 250))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'dis_np.png')); o.save(os.path.join(prove, 'dis_n.png'))


if __name__ == '__main__':
    main()
