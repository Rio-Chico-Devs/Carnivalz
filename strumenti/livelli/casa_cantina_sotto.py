"""La cantina allagata: il labirinto grande sotto la cantina (31 dicembre 2026).

    /usr/bin/python3 -I strumenti/livelli/casa_cantina_sotto.py [cartella_prove]      (15 s; prima cantina_pezzi.py)

Bru: "il labirinto deve portare a delle scale e le scale a un ultimo labirinto grande almeno il triplo di quello dal quale
si viene, ci sara' un nemico speciale in questo labirinto, lo chiameremo el rechazado, i piani della cantina di sotto sono
allagati nel vino ... nel secondo labirinto ci sono due tesori da raccogliere sceglieremo poi la grafica dei tesori".
330 caselle (quella di sopra 96), con gli strumenti di casa_cantina.py. Lei esce dall'arco dello scalone di Bru (ritagliato
da casa_scalone.png) e scende nel vino. Il vino: il pavimento di sopra in quattro toni rossi scuri, i riflessi nella mappa,
le creste che si muovono nella pagina (vino in modello.html); i pezzi hanno i piedi sotto (bagna). Attorno alla tana di El
Rechazado e alle due stanze dei tesori i muri sono di pietra (i blocchi dello scalone), altrove file di botti: chi vede la
pietra e' vicino. Segnaposto 191-193 (cantina_segnaposto.json): El Rechazado e i due tesori.

Poi (v233): "el rechazado insegue la protagonista, se la prende il combattimento inizia con 20% di vita in meno, lui e'
lento, puoi nasconderti in alcune botti speciali, mettine poche giustamente, lui e' piu' lento di lei, ma piu' la insegue
piu' diventa veloce". Qui i numeri (CACCIA), da dove parte e dove sono le botti (RIFUGI); si muove nella pagina (RECH e
RIPARO in modello.html)."""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import cantina_pezzi as cp  # noqa: E402
import casa_cella as ce  # noqa: E402
import casa_cantina as cc  # noqa: E402
import casa_interni as ci  # noqa: E402
import casa_scale as sc  # noqa: E402
import casa_stanze as cs  # noqa: E402
from casa_cantina import CANT, CUC, FASCIA, INT, LUCE, SOF, P, X  # noqa: E402

ZONA, NOME = 'casa_cantina_sotto', 'La cantina allagata'
NX, NY, MURO = 22, 15, 248
SALE = {'arrivo': (9, 0, 13, 1), 'tana': (9, 6, 12, 8), 'tesoro_1': (0, 13, 1, 14), 'tesoro_2': (20, 7, 21, 8),
        'tini': (3, 3, 5, 4), 'colonne': (16, 3, 18, 4), 'statue': (4, 9, 5, 10), 'deposito': (15, 11, 16, 12)}
PARTENZA = (10, 1)
SEME = 947                                        # il migliore di 1400: ai tesori 40 e 42 caselle, 66 fra loro, alla tana 16 (4 porte)
SX, SY = 849, 8                                   # dove va lo scalone: quanto si sposta dalla sua sala
ARCO = 853 + SX
CELLA = 1266                                      # la cella di contenimento distrutta (casa_cella.py), a sinistra della scala da cui si arriva
SEGNAPOSTO = {191: ('Rechazado', 'El Rechazado: il nemico del labirinto allagato', 62, 104, 'in_piedi'),
              192: ('tesoro', 'Il primo tesoro del labirinto allagato', 40, 34, 'in_piedi'),
              193: ('tesoro', 'Il secondo tesoro del labirinto allagato', 40, 34, 'in_piedi')}
# El Rechazado. Le velocita' sono parti di quella di Lei: in giro a cercarla, quando comincia a inseguirla, quanto cresce a ogni
# secondo di inseguimento, dove si ferma (pari a lei dopo 45 secondi, poi la riprende). 'vita': quanta ne toglie prendendola
CACCIA = {'ronda': 0.42, 'parte': 0.5, 'cresce': 0.0111, 'massimo': 1.15, 'vita': 20,
          'sveglia': 4,          # secondi che lei e' nel vino prima che si muova dalla tana
          'vede': 6 * P,         # da quanto lontano la vede, se non ci sono muri in mezzo
          'addosso': 2 * P,      # piu' vicino di cosi' la vede entrare nella botte
          'cerca': 2.4,          # quanto resta a guardarsi attorno dove l'ha persa
          'ritrova': 22}         # dopo quanto ritrova la traccia, se lei e' uscita
# le botti dove nascondersi: vicoli ciechi a un passo dalle strade fra le scale e i due tesori; la casella e dove si apre
RIFUGI = [((8, 0), (0, 1)), ((8, 6), (0, 1)), ((15, 4), (0, 1)), ((21, 3), (0, 1)), ((1, 11), (-1, 0)), ((11, 12), (-1, 0))]
SEGNA = 'pezzi/casa/segnaposto/'
BAGNATI = CANT + 'vino/'
GIU = 7                                           # quanto sta sotto il vino (IMMERSA in modello.html: i piedi di Lei)
FONDO = [(47, 11, 21), (55, 14, 25), (61, 16, 28), (69, 19, 32)]         # le pietre sotto il vino
RIFLESSO = {'scuro': (36, 9, 17), 'medio': (76, 25, 32), 'chiaro': (100, 40, 44), 'fine': (66, 19, 29), 'ombra': (44, 11, 20)}


def Y(j):
    return MURO + j * P


# ---------------------------------------------------------------- i pezzi nel vino
_fatti = {}


def bagna(f):
    """il pezzo coi piedi nel vino, in BAGNATI"""
    if f in _fatti:
        return _fatti[f]
    a = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
    nome = BAGNATI + os.path.basename(f)
    cc.salva(nome, coi_piedi_nel_vino(a, f))
    _fatti[f] = nome
    return nome


def coi_piedi_nel_vino(a, f):
    """di ogni colonna che arriva in fondo non si vedono piu' le ultime GIU righe (le armature sedute: tutte tagliate alla
    stessa riga); dove entra, il filo chiaro del vino, che sporge un poco ai lati. Due pixel in piu' a destra e a sinistra"""
    a = np.pad(a, ((0, 0), (2, 2), (0, 0))).copy()
    a[a[..., 3] < 128] = 0; a[a[..., 3] > 0, 3] = 255
    h, w = a.shape[:2]
    op = a[..., 3] > 0
    ult = np.where(op.any(0), h - 1 - np.argmax(op[::-1], 0), -99)
    base = ult.max()
    riga = np.full(w, -1)
    piatto = base - GIU - 5 if 'armatura' in f else None
    for x in range(w):
        if ult[x] >= (piatto or base - 10):
            y = piatto or max(0, ult[x] - GIU)
            a[y + 1:, x] = 0
            if a[y, x, 3]:
                riga[x] = y + 1
    for x in range(w):
        y = riga[x]
        if y > 0 and y < h:
            a[y, x] = (*cp.SPECCHI[2 if (x * 7 + len(f)) % 11 < 2 else 1], 255)
        elif y < 0:
            v = [riga[q] for q in (x - 2, x - 1, x + 1, x + 2) if 0 <= q < w and riga[q] > 0]
            if v and not a[v[0], x, 3]:
                a[v[0], x] = (*cp.SPECCHI[0], 255)
    return a


class Allagata(cc.Cantina):
    """le cose hanno i piedi nel vino e il loro riflesso"""
    def __init__(self, M):
        super().__init__(M)
        self.specchi, self.rampe, self.immagini = [], [], {}

    def metti(self, f, x, y, osta=None, ombra=True, piede=None, asciutto=False, specchio=True):
        if not asciutto:
            f = bagna(cc.varia(f, x, y))
        super().metti(f, x, y, osta, False, piede)
        if specchio and not asciutto:
            p = self.pezzi[-1]
            self.specchi.append((y, f, p[1] - p[3], p[2] - p[4]))

    def rifletti(self, vino):
        """i riflessi nella mappa: il pezzo capovolto in tre toni piatti, che si spezza e finisce in 22 righe"""
        for y, f, x0, y0 in sorted(self.specchi, key=lambda s: s[0]):
            if f not in self.immagini:
                self.immagini[f] = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
            specchia(self.M, self.immagini[f], x0, y0, vino)


def specchia(M, a, x0, y0, vino):
    h, w = a.shape[:2]
    op = a[..., 3] > 0
    ult = np.where(op.any(0), h - 1 - np.argmax(op[::-1], 0), -99)
    base = ult.max()
    col = np.nonzero(ult >= base - 12)[0]
    L = a[..., :3] @ LUCE
    for k in range(22):
        dy = ult[col] + 1 + k
        sy = ult[col] - 1 - k
        dx = int(round(1.2 * math.sin(k * 0.8 + x0 * 0.7)))
        gx, gy = x0 + col + dx, y0 + dy
        v = (sy >= 0) & (gx >= 0) & (gx < M.shape[1]) & (gy < M.shape[0])
        v[v] &= vino[gy[v], gx[v]] & op[sy[v], col[v]]
        l = np.where(v, L[np.maximum(sy, 0), col], 0)
        for nome, m in (('scuro', l < 52), ('medio', (l >= 52) & (l < 104)), ('chiaro', l >= 104)):
            if k >= 16 and (k % 4 > 1 or nome == 'scuro'):
                continue
            t = nome if k < 8 else {'scuro': 'ombra', 'medio': 'fine', 'chiaro': 'medio'}[nome] if k < 16 else 'fine'
            m = m & v
            M[gy[m], gx[m]] = RIFLESSO[t]


# ---------------------------------------------------------------- i muri di pietra
def muretti(A, B, rng):
    """un muro basso coi blocchi dello scalone: di fronte la cima chiara, due corsi e lo zoccolo; di fianco solo la cima, a
    tratti di un quarto di casella; nei nodi il pilastrino dello scalone, piu' alto"""
    ORLO = (44, 40, 34)
    def cima(n):
        return np.minimum(255, cc.corsi(1, n, B, rng)[0] * 1.3).astype(np.uint8)
    nomi = {'o': [], 'v': []}
    for k in range(4):
        a = np.full((62, P, 4), 255, np.uint8)
        a[0, :, :3] = ORLO; a[1:16, :, :3] = cima(P); a[16, :, :3] = (96, 89, 76); a[17, :, :3] = ORLO
        a[18:48, :, :3] = cc.corsi(2, P, B, rng)[0]; a[18:21, :, :3] = (a[18:21, :, :3] * 0.7).astype(np.uint8)
        a[48:62, :, :3] = cc.righe(A, 346, 360, P)
        cc.salva(CANT + 'muro_%d.png' % k, a); nomi['o'].append(CANT + 'muro_%d.png' % k)
    for k in range(4):
        t = np.rot90(cima(P + 60)).copy()
        for j in range(4):
            a = np.full((33, 17, 4), 255, np.uint8)
            a[:, 1:16, :3] = t[33 * j:33 * j + 33]; a[:, 0, :3] = a[:, 16, :3] = ORLO
            a[:, 15, :3] = (a[:, 15, :3] * 0.8).astype(np.uint8)
            cc.salva(CANT + 'muro_lato_%d%d.png' % (k, j), a); nomi['v'].append(CANT + 'muro_lato_%d%d.png' % (k, j))
    p = np.asarray(Image.open(os.path.join(cs.ART, 'pezzi/casa/scale/scalone/pilastrino_su.png')).convert('RGBA'))[:53]
    p = np.concatenate([p[:28], np.repeat(p[28:29], 16, 0), p[28:]])
    cc.salva(CANT + 'muro_pilastro.png', p)
    return nomi


def muri_di_pietra(C, muri_, nodi, nomi, rng):
    for t, i, j in muri_:
        if t == 'o':
            f = nomi['o'][int(rng.integers(len(nomi['o'])))]
            C.metti(f, X(i) + P // 2, Y(j) + 8)
            C.chiusi.append((X(i) - 8, Y(j) - 16, X(i + 1) + 8, Y(j) + 12))
        else:
            k = int(rng.integers(4))
            y0 = Y(j) + 8 if j else MURO
            for q in range(4):
                g = y0 + (Y(j + 1) + 8 - y0) * (q + 1) // 4
                C.metti(nomi['v'][4 * k + q], X(i), g, piede=33 + 44, asciutto=True)
            if j == NY - 1:                                            # contro il muro davanti la cima arriva in fondo
                C.metti(nomi['v'][4 * k], X(i), Y(NY) + 1, piede=33, asciutto=True)
                C.metti(nomi['v'][4 * k + 1], X(i), Y(NY) + 2, piede=33 + 14, asciutto=True)
            C.chiusi.append((X(i) - 20, y0 - 20, X(i) + 20, Y(j + 1) + 10))
    for i, j in sorted(nodi):
        if 0 < i < NX and 0 < j < NY:
            C.metti(CANT + 'muro_pilastro.png', X(i), Y(j) + 10, (40, 24))


# ---------------------------------------------------------------- lo scalone di Bru
def ringhiera_dietro(A, m):
    """dietro i balaustri in alto restavano la cornice e il filo nero della loro sala: il vuoto fra il corrimano e lo zoccolo si
    libera e i balaustri si ripetono da uno pulito (quello a x 714); il viola rimasto sui contorni diventa pietra"""
    A, m = A.copy(), m.copy()
    x = np.arange(A.shape[1])
    su, giu = np.round(172 - 0.49 * (x - 740)).astype(int), np.round(193 - 0.48 * (x - 743)).astype(int)
    modello = {i: (A[su[714 + i]:giu[714 + i], 714 + i].copy(), m[su[714 + i]:giu[714 + i], 714 + i].copy()) for i in range(-6, 7)}
    for k in range(721, 786):
        m[su[k]:giu[k], k] = False
    for asse in (727, 740, 752, 765, 778):
        for i, (colori, dentro) in modello.items():
            k = asse + i
            if k >= 786:
                continue
            n = min(len(colori), giu[k] - su[k])
            A[su[k]:su[k] + n, k][dentro[:n]] = colori[:n][dentro[:n]]
            m[su[k]:su[k] + n, k] |= dentro[:n]
    q = A[120:200, 700:808]
    tinto = q[..., 0].astype(int) - q[..., 1] > 9
    pietra = np.array([(48, 45, 38), (60, 58, 49), (81, 77, 66), (97, 93, 80), (125, 118, 102), (146, 140, 123), (167, 162, 146)])
    q[tinto] = pietra[np.abs((q[tinto] @ LUCE)[:, None] - (pietra @ LUCE)[None]).argmin(1)]
    return A, m


def ritaglio(el):
    """la scala, il pianerottolo e l'arco ritagliati dalla loro sala: l'immagine e dove sono pieni (anche per casa_discesa.py)"""
    A = sc.leggi('casa_scalone')
    G, _ = sc.guscio_scalone(el)
    dentro = np.zeros(A.shape[:2], np.uint8)
    cv2.fillPoly(dentro, [np.array([(x + sc.OX, y) for x, y in sc.SAGOMA_SCALA], np.int32)], 1)
    d = np.abs(A.astype(int) - G).max(2)
    viola = (A[..., 0].astype(int) - A[..., 1] > 22)                    # la parete e il legno fra i balaustri dietro
    m = (dentro > 0) & (d > 10) & ~viola
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    m &= (dentro > 0) & ~viola
    pieno = np.zeros_like(dentro)                                       # la pietra piena: gli scalini, il pianerottolo, sotto
    cv2.fillPoly(pieno, [np.array([(630, 262), (786, 188), (786, 178), (1031, 178), (1031, 362), (612, 362), (612, 268)], np.int32)], 1)
    m |= (pieno > 0) & ~viola
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    m = np.isin(lb, [k for k in range(1, n) if st[k, 4] > 60])
    su = np.zeros_like(m); su[:178, 808:900] = True
    m &= ~(su & (A[..., 0].astype(int) - A[..., 1] > 10))
    m = np.where(su, cv2.morphologyEx((m & su).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0, m)
    m[260:311, 600:614] = False                                         # il marmo della sua sala accanto ai due pilastrini
    m[255:, 600:614] &= A[255:, 600:614] @ LUCE < 150
    A, m = ringhiera_dietro(A, m)
    return A, m, su


def scalone(C, el):
    """lo scalone nella cantina; il primo gradino e' sotto il vino. La mappa, le ringhiere (i pezzi) e dove si cammina"""
    M = C.M
    A, m, su = ritaglio(el)
    ys, xs = np.nonzero(m)
    acqua = 362 - GIU                                                   # la riga del vino sulla faccia davanti
    v = ys < acqua
    M[ys[v] + SY, xs[v] + SX] = A[ys[v], xs[v]]
    orlo = cv2.dilate((m & su).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    ys, xs = np.nonzero(orlo & ~m & su)
    M[ys + SY, xs + SX] = (44, 42, 36)
    # i due gradini in fondo si vedono sotto il vino, il piu' basso appena
    for x0, x1, y0, y1, chiaro, scuro in ((629, 643, 251, acqua, (104, 40, 50), (80, 26, 38)), (614, 629, 260, 311, (74, 23, 35), (60, 16, 28))):
        q = A[y0:y1, x0:x1]
        M[y0 + SY:y1 + SY, x0 + SX:x1 + SX] = np.where(m[y0:y1, x0:x1, None], np.where(q @ LUCE > 128, 1, 0)[..., None] * (np.array(chiaro) - scuro) + scuro, M[y0 + SY:y1 + SY, x0 + SX:x1 + SX])
    cc.salva(BAGNATI + 'scalone.png', np.dstack([A[178:acqua, 612:1031], np.where(m[178:acqua, 612:1031], 255, 0)]).astype(np.uint8))
    C.specchi.append((acqua + SY, BAGNATI + 'scalone.png', 612 + SX, 178 + SY))
    for x in range(610 + SX, 1033 + SX):
        M[acqua + SY, x] = cp.SPECCHI[2 if (x * 7) % 23 < 3 else 1]
    for f, x, y, px, py in json.load(open(os.path.join(cs.ART, 'casa_scalone_pezzi.json')))['pezzi']:
        nome = os.path.basename(f)
        if 'scale/scalone' not in f or not nome.startswith(('corrimano', 'balaustra', 'pilastrino')):
            continue
        a = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGBA')).copy()
        sotto = acqua - (y - py)
        prima = a.copy()
        a[max(0, sotto):] = 0
        if nome.startswith('pilastrino'):                               # il marmo della sua sala rimasto sui fianchi
            for c in (0, a.shape[1] - 1):
                b = a[:, c] @ np.append(LUCE, 0) > 150
                a[b, c, :3] = (98, 91, 78)
        if (a != prima).any():
            f = BAGNATI + 'scalone_' + nome
            cc.salva(f, a)
        C.pezzi.append([f, x + SX, y + SY, px, py])
    passi = np.asarray(Image.open(os.path.join(cs.ART, 'casa_scalone_passi.png')))[..., 3] > 0
    C.maschera = (606 + SX, 150 + SY, passi[150:376, 606:1040])
    C.rampe = [dict(r, x0=r['x0'] + SX, x1=r['x1'] + SX, alto=r['alto'] + SY, basso=r['basso'] + SY)
               for r in json.load(open(os.path.join(cs.ART, 'casa_scalone.json')))['rampe']]
    asciutto = np.zeros(M.shape[:2], bool)
    asciutto[150 + SY:376 + SY, 643 + SX:1040 + SX] = passi[150:376, 643:1040]
    asciutto[350 + SY:, :] = False
    return asciutto


# ---------------------------------------------------------------- le stanze
def sala(nome):
    a, b, c, d = SALE[nome]
    return (X(a) + X(c + 1)) // 2, (Y(b) + Y(d + 1)) // 2


def segnaposto(num):
    f = SEGNA + 'segnaposto_%d.png' % num
    cc.salva(f, cs.blocco(num, *SEGNAPOSTO[num][2:]))
    return f


def piedistallo(A, B, rng):
    """il blocco dove sta il tesoro: la lastra chiara, un corso di pietre, lo zoccolo nel vino"""
    w = 66
    a = np.full((52, w, 4), 255, np.uint8)
    a[1:21, :, :3] = np.minimum(255, np.concatenate([cc.corsi(1, w, B, rng)[0], cc.corsi(1, w, B, rng)[0][:5]]) * 1.34).astype(np.uint8)
    a[21:27, :, :3] = np.minimum(255, cc.righe(A, 348, 354, w) * 1.12).astype(np.uint8)
    a[27:42, 3:-3, :3] = cc.corsi(1, w - 6, B, rng)[0]; a[27:29, 3:-3, :3] = (a[27:29, 3:-3, :3] * 0.62).astype(np.uint8)
    a[42:52, :, :3] = cc.righe(A, 350, 360, w)
    a[27:42, :3] = a[27:42, -3:] = 0
    for m in ((0, slice(None)), (slice(0, 27), 0), (slice(0, 27), -1), (slice(42, 52), 0), (slice(42, 52), -1)):
        a[m[0], m[1], :3] = (44, 40, 34)
    a[27:42, 3, :3] = a[27:42, -4, :3] = (44, 40, 34)
    cc.salva(CANT + 'piedistallo.png', a)
    return CANT + 'piedistallo.png'


def rifugi(C):
    """le botti dove nascondersi: le disegna la pagina (il coperchio si muove); qui dove stanno, l'ingombro e il riflesso"""
    q, f = cp.RIFUGIO, CANT + 'botte_rifugio.png'
    a = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
    n = a.shape[1] // q.w
    a = [a[:, k * q.w:(k + 1) * q.w] for k in range(n)]
    a = np.concatenate([coi_piedi_nel_vino(b, f) for b in a[:-1]] + [np.pad(a[-1], ((0, 0), (2, 2), (0, 0)))], 1)
    cc.salva(BAGNATI + 'botte_rifugio.png', a)
    w, h = q.w + 4, q.h
    C.immagini['rifugio'] = a[:, :w]
    posti = []
    for (i, j), (dx, dy) in RIFUGI:
        x, y = X(i) + P // 2 - 14 * dx, Y(j) + 62
        posti.append([x, y])
        C.chiusi.append((x - 26, y - 24, x + 26, y + 3))
        C.specchi.append((y, 'rifugio', x - w // 2, y - h + 1))
    return {'file': BAGNATI + 'botte_rifugio.png', 'w': w, 'h': h, 'n': n, 'px': w // 2, 'py': h - 1, 'posti': posti,
            # la bocca dal piede: quanto sopra sta il centro, quanto e' larga e alta (meta'); quanto si alza il coperchio
            'bocca': [h - 1 - q.yt, q.bocca, q.ry], 'alza': cp.ALZA}


def arreda(C, aperti, sale, A, B, rng):
    # la parete di fondo: rastrelliere e botti grandi, coi piedi nel vino
    giro = ['rastrelliera', 'botte_grande', None, 'rastrelliera', 'rastrelliera', None, 'botte_grande', 'botte_grande', 'rastrelliera', None]
    for k, i in enumerate(i for i in range(NX) if not 10 <= i <= 13):
        n = giro[k % len(giro)]
        if n:
            C.metti(CANT + n + '.png', X(i) + P // 2, MURO + (12 if n == 'rastrelliera' else 24), (88, 12 if n == 'rastrelliera' else 30))
    # la tana: quattro colonne, botti sfasciate attorno, El Rechazado in mezzo
    x, y = sala('tana')
    for dx in (-196, 196):
        for dy in (-104, 132):
            C.metti(INT + ('colonna.png' if (dx < 0) == (dy < 0) else 'colonna_2.png'), x + dx, y + dy, (34, 16))
    for dx, dy, n in ((-112, -120, 'botte_rotta'), (108, -106, 'botte_rotta_2'), (-104, 128, 'botte_rotta_2'), (122, 112, 'botte_rotta')):
        C.metti(CANT + n + '.png', x + dx, y + dy, (44, 20))
        for _ in range(3):
            C.galleggia.append([CANT + 'doga_%d.png' % rng.integers(1, 3), int(x + dx + rng.integers(-46, 46)), int(y + dy + rng.integers(14, 40))])
    # le stanze dei tesori: il piedistallo in mezzo, due colonne dietro
    ped, tesori = piedistallo(A, B, rng), []
    for n, num in (('tesoro_1', 192), ('tesoro_2', 193)):
        x, y = sala(n)
        for dx in (-74, 74):
            C.metti(INT + ('colonna.png' if dx < 0 else 'colonna_2.png'), x + dx, y - 34, (34, 16))
        C.metti(ped, x, y + 26, (66, 26))
        w, h = SEGNAPOSTO[num][2:4]
        tesori.append({'file': segnaposto(num), 'x': x - w // 2, 'y': y + 26 - 38 - h, 'w': w, 'h': h, 'piede': y + 26.5,
                       'zona': [x - 62, y - 26, x + 62, y + 62]})
    # i tini: tre botti grandi in fila; il colonnato; le due statue; il deposito
    x, y = sala('tini')
    for k in (-1, 0, 1):
        C.metti(CANT + 'botte_grande.png', x + 100 * k, y + 14, (88, 30))
    x, y = sala('colonne')
    for dx in (-110, 0, 110):
        for dy in (-40, 74):
            C.metti(INT + ('colonna.png' if (dx + dy) % 4 else 'colonna_2.png'), x + dx, y + dy, (34, 16))
    x, y = sala('statue')
    C.metti(INT + 'statua_stella.png', x - 46, y + 8, (34, 18)); C.metti(INT + 'statua_anelli.png', x + 46, y + 8, (34, 18))
    x, y = sala('deposito')
    C.metti(SOF + 'telo_botti.png', x - 16, y + 4, (142, 34)); C.metti(SOF + 'casse_dx.png', x + 84, y - 60, (76, 24))
    # i vicoli ciechi: botti sfasciate, casse, armature, un pentolone
    fine = cc.ciechi(aperti, sale)
    altri = [None, None, (SOF + 'casse_dx.png', (76, 24)), None, (INT + 'armatura_rotta.png', (56, 18)), None, (CUC + 'pentolone.png', (40, 16)), None,
             (INT + 'baule.png', (46, 14)), None, None, (SOF + 'casse_dx.png', (76, 24)), None, (INT + 'armatura.png', (30, 14))]
    for k, ((i, j), (a, b)) in enumerate(fine):
        x, y = X(i) + P // 2 - a * 16, Y(j) + (50 if b > 0 else 62)
        if ((i, j), (a, b)) in RIFUGI:
            continue
        c = altri[k % len(altri)]
        if c and j > 0:
            C.metti(c[0], x, y, c[1])
            continue
        lato = 1 if rng.random() < 0.5 else -1
        C.metti(CANT + ('botte_rotta' if k % 2 else 'botte_rotta_2') + '.png', x - lato * 14, y - 6, (44, 20))
        for _ in range(2):
            C.galleggia.append([CANT + 'doga_%d.png' % rng.integers(1, 3), int(x + lato * 22 + rng.integers(-10, 10)), int(y + rng.integers(2, 26))])
    return fine, tesori


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(os.path.join(cs.ART, BAGNATI), exist_ok=True)
    cc.imposta(NX, NY, MURO, SALE, PARTENZA, ('tesoro_1', 'tesoro_2'), 4)
    cs.SEGNAPOSTO.update(SEGNAPOSTO)
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(SEME + 1000)
    aperti, sale = cc.labirinto(SEME)
    D = cc.distanze(aperti, PARTENZA)
    print('labirinto', SEME, {n: min(D[c] for c in sale if sale[c] == n) for n in SALE}, 'vicoli ciechi', len(cc.ciechi(aperti, sale)))
    M, pil, F, fughe = cc.stanza(rng, el)
    H, W = M.shape[:2]
    # il pavimento sotto il vino: le stesse pietre, quattro toni vicini
    g = cv2.medianBlur((M[MURO:] @ LUCE).astype(np.uint8), 5)
    M[MURO:] = np.array(FONDO, np.uint8)[np.digitize(g, np.percentile(g[::7, ::7], (12, 45, 86)))]
    vino = np.zeros((H, W), bool); vino[MURO:H - FASCIA, FASCIA:W - FASCIA] = True
    A, B = cc.blocchi()
    C = Allagata(M); C.galleggia = []
    for i in range(0, NX + 1, 3):
        x = min(max(X(i), FASCIA + 12), W - FASCIA - 12)
        M[MURO + 1 - pil.shape[0]:MURO + 1, x - 11:x + 12] = pil
    ci._metti(M, ce.cella(), CELLA, MURO - GIU + 1 - ce.A)
    # la parete di fondo nel vino: le ultime righe sotto, il filo chiaro, il riflesso
    M[MURO - GIU + 1:MURO] = FONDO[0]
    muro = np.dstack([M[MURO - 30:MURO - GIU + 1], np.full((31 - GIU, W), 255)]).astype(np.uint8)
    vino[MURO - GIU + 1:MURO] = True
    specchia(M, muro, 0, MURO - 30, vino)
    M[MURO - GIU + 1] = [cp.SPECCHI[2 if (x * 7) % 31 < 3 else 1] for x in range(W)]
    M[MURO - GIU + 1, CELLA + 72:CELLA + 124] = FONDO[0]               # dal davanzale rotto il vino entra nella cella
    fermo = M.copy()                                                   # i muri di lato non prendono le ombre sul vino
    cc.muri(M, F)
    M[MURO - GIU:H - FASCIA, FASCIA:W - FASCIA] = fermo[MURO - GIU:H - FASCIA, FASCIA:W - FASCIA]
    asciutto = scalone(C, el)
    C.chiusi.append((628 + SX, MURO, 1034 + SX, 372 + SY))
    # di pietra attorno alla tana e alle stanze dei tesori, di botti altrove
    muri_, nodi = cc.muri_chiusi(aperti)
    vicino = set()
    for n, q in (('tana', 2), ('tesoro_1', 1), ('tesoro_2', 1)):
        a, b, c, d = SALE[n]
        vicino |= {(i, j) for i in range(a - q, c + q + 1) for j in range(b - q, d + q + 1)}
    def pietra(m):
        t, i, j = m
        return (i, j) in vicino and ((i, j - 1) if t == 'o' else (i - 1, j)) in vicino
    di_pietra = [m for m in muri_ if pietra(m)]
    np_ = {n for t, i, j in di_pietra for n in ((i, j), (i + 1, j) if t == 'o' else (i, j + 1))}
    cc.file_di_botti(C, [m for m in muri_ if not pietra(m)], nodi - np_, rng, casse=0.12)
    muri_di_pietra(C, di_pietra, np_, muretti(A, B, rng), rng)
    fine, tesori = arreda(C, aperti, sale, A, B, rng)
    assert all(q in fine for q in RIFUGI), 'una botte per nascondersi non e\' piu\' in un vicolo cieco'
    nascondigli, tana = rifugi(C), sala('tana')
    # davanti alla cella: la porta strappata, stesa nel vino, e il vetro scoppiato in fuori
    C.metti(CANT + 'cella_porta.png', CELLA + 66, MURO + 58, (72, 26), asciutto=True)
    for k, x, y in ((1, 24, 24), (2, 150, 18), (3, 130, 40)):
        C.metti(CANT + 'cella_vetro_%d.png' % k, CELLA + x, MURO + y, None, asciutto=True)
    # quello che galleggia nei corridoi
    for _ in range(95):
        i, j = int(rng.integers(NX)), int(rng.integers(NY))
        if (i, j) in sale and sale[i, j] in ('arrivo', 'tana', 'deposito', 'tini'):
            continue
        C.galleggia.append([CANT + str(rng.choice(['bottiglia', 'bottiglia', 'doga_1', 'doga_2'])) + '.png', X(i) + int(rng.integers(34, P - 34)), Y(j) + int(rng.integers(46, P - 26))])
    sc_ = np.zeros((H, W), bool); sc_[:371 + SY - GIU, 612 + SX:1031 + SX] = True
    C.rifletti(vino & ~sc_)
    px = [ARCO, 202 + SY]
    ok = cc.scrivi(C, ZONA, NOME, px, (px[0], px[1] + 6), prove, guado=ZONA + '_guado.png', tesori=tesori,
                   vino=dict(cc.ONDE, rett=[[FASCIA, MURO - GIU + 2, 612 + SX, 363 + SY], [1031 + SX, MURO - GIU + 2, W - FASCIA, 363 + SY], [FASCIA, 363 + SY, W - FASCIA, H - FASCIA]],
                             galleggia=C.galleggia),
                   luce_prova=dict(cc.INTERRUTTORE, posti=[cc.pulsante(ARCO + 56, 116 + SY, 178 + SY, [ARCO - 30, 170 + SY, ARCO + 110, 270 + SY])]),
                   nascondigli=nascondigli,
                   rechazado=dict(CACCIA, file=bagna(segnaposto(191)), x=tana[0], y=tana[1] + 24,
                                  altrove=[list(sala(n)) for n in ('statue', 'deposito', 'colonne', 'tini')]), labirinto={'seme': SEME, 'ciechi': [list(c) for c, _ in fine]})
    im = np.zeros((H, W, 4), np.uint8); im[ok & ~asciutto] = 255
    cc.salva(ZONA + '_guado.png', im)
    with open(os.path.join(cs.ART, 'cantina_segnaposto.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa_cantina_sotto.py: non toccare a mano. I segnaposto: gli elementi da procurare.',
                   'segnaposto': [{'numero': n, 'nome': v[1], 'stanza': NOME, 'larghezza': v[2], 'altezza': v[3], 'dove': v[4]}
                                  for n, v in SEGNAPOSTO.items()]}, f, indent=1, ensure_ascii=False)


USCITE = {'scale': {'rett': [835 + SX, 156 + SY, 871 + SX, 172 + SY], 'entrata': [ARCO, 202 + SY], 'verso': [0, 1]}}

if __name__ == '__main__':
    main()
