"""La cantina della grande casa: il labirinto di botti (31 dicembre 2026).

    /usr/bin/python3 -I strumenti/livelli/casa_cantina.py [cartella_prove]       (6 s; prima cantina_pezzi.py)

Bru: "dentro c'e' l'interno di un ascensore che porta alla cantina, la cantina e' un labirinto pieno di botti e altri
arnesi da cantine dei ricchi mi serve un prompt per crearti le botti in modo che tu le possa riutilizzare per creare
percorsi anche dead ends con botti rotte". La pianta e' nostra: NX x NY caselle di P pixel, le pareti sono file di botti
(pezzi/casa/cantina/, provvisorie: quando arrivano i disegni di Bru basta sostituire i file, stesse misure: vedi
guide/botti_cantina.txt), i vicoli ciechi finiscono con botti rotte, doghe e vino. Il labirinto nasce da SEME: ogni casella
si raggiunge (controllato). Pareti di pietra dallo scalone di Bru (casa_scalone.png, i blocchi sotto il pianerottolo,
accostati alle loro fughe), pavimento 'lastricato' dei suoi fogli, arnesi e casse dalle sue cucine e scale. Al buio, coi
candelabri sulle botti (fiamme blu) e la luce di Lei (json 'buio'). Le uscite in casa_collegamenti.json (casa_stanze.py)."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import cantina_pezzi as cp       # noqa: E402
import casa_interni as ci        # noqa: E402
import casa_scale as cs          # noqa: E402
import casa_stanze as st         # noqa: E402
import fiamme_spettro as fs      # noqa: E402

ZONA = 'casa_cantina'
CANT, INT, CUC, SOF = 'pezzi/casa/cantina/', 'pezzi/casa/interni/', 'pezzi/casa/cucina/', 'pezzi/casa/soffitta/'
P, NX, NY = 132, 12, 8                            # la casella: tre botti di fila (44 px), cinque una dietro l'altra
FASCIA = 54                                       # i muri ai lati e davanti
MURO = 158                                        # la riga del pavimento sotto la parete di fondo: 9 corsi di blocchi
W, H = FASCIA * 2 + NX * P, MURO + NY * P + FASCIA
SEME = 0                                          # 0: cerca il migliore
PARTENZA = (1, 0)                                 # la casella dell'ascensore
SALE = {'assaggi': (10, 6, 11, 7), 'mezzo': (5, 3, 6, 4), 'deposito': (0, 5, 1, 6)}      # gli slarghi (caselle, compresi gli estremi)
XA = FASCIA + PARTENZA[0] * P + P // 2            # l'arco dell'ascensore
LUCE = np.array([0.3, 0.59, 0.11])


def X(i):
    return FASCIA + i * P


def Y(j):
    return MURO + j * P


# ---------------------------------------------------------------- il labirinto
def labirinto(seme):
    """l'albero che cresce: quasi sempre dall'ultima casella (corridoi lunghi), ogni tanto da una a caso (bivi)"""
    rng = np.random.default_rng(seme)
    sala = {(i, j): n for n, (a, b, c, d) in SALE.items() for i in range(a, c + 1) for j in range(b, d + 1)}
    aperti, visti, vive = set(), set(), []

    def entra(c):
        q = [k for k in sala if sala[k] == sala[c]] if c in sala else [c]
        visti.update(q); vive.extend(q)
        for a in q:
            for b in q:
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1:
                    aperti.add(frozenset((a, b)))
    entra(PARTENZA)
    while vive:
        k = len(vive) - 1 if rng.random() < 0.72 else int(rng.integers(len(vive)))
        c = vive[k]
        v = [(c[0] + a, c[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        v = [q for q in v if 0 <= q[0] < NX and 0 <= q[1] < NY and q not in visti]
        if not v:
            vive.pop(k); continue
        d = v[int(rng.integers(len(v)))]
        aperti.add(frozenset((c, d)))
        entra(d)
    # qualche giro: muri aperti fra caselle vicine ma lontane a piedi
    for _ in range(4):
        D = distanze(aperti, PARTENZA)
        m = [frozenset(((i, j), q)) for i in range(NX) for j in range(NY) for q in ((i + 1, j), (i, j + 1))
             if q[0] < NX and q[1] < NY and frozenset(((i, j), q)) not in aperti and (i, j) not in sala and q not in sala]
        m.sort(key=lambda e: (-abs(D[tuple(e)[0]] - D[tuple(e)[1]]), sorted(e)))
        aperti.add(m[int(rng.integers(3, 9))])
    return aperti, sala


def distanze(aperti, da):
    D, coda = {da: 0}, [da]
    for c in coda:
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (c[0] + a, c[1] + b)
            if q not in D and frozenset((c, q)) in aperti:
                D[q] = D[c] + 1; coda.append(q)
    return D


def ciechi(aperti, sala):
    out = []
    for i in range(NX):
        for j in range(NY):
            v = [(a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if frozenset(((i, j), (i + a, j + b))) in aperti]
            if len(v) == 1 and (i, j) != PARTENZA and (i, j) not in sala:
                out.append(((i, j), v[0]))
    return out


def scegli():
    if SEME:
        return SEME
    meglio = None
    for s in range(1, 900):
        a, sala = labirinto(s)
        D = distanze(a, PARTENZA)
        assert len(D) == NX * NY
        n, lungo = len(ciechi(a, sala)), min(D[c] for c in sala if sala[c] == 'assaggi')
        voto = min(lungo, 34) + 1.6 * min(n, 17) - 2.0 * max(0, n - 20) + 0.4 * min(D[c] for c in sala if sala[c] == 'mezzo')
        if meglio is None or voto > meglio[0]:
            meglio = (voto, s, lungo, n)
    print('labirinto: seme %d, %d caselle fino alla sala degli assaggi, %d vicoli ciechi' % meglio[1:])
    return meglio[1]


# ---------------------------------------------------------------- le pietre
def blocchi():
    A = cs.leggi('casa_scalone')
    out = []
    for y, g in ((303, (827, 854, 885, 918, 948, 980, 1005)), (318, (870, 901, 931, 963, 995)), (333, (826, 854, 885, 917, 948, 980, 1007))):
        out += [A[y:y + 15, a:b] for a, b in zip(g, g[1:])]
    return A, out


def corsi(n, larga, B, rng):
    """n corsi di pietra larghi 'larga', le fughe mai in colonna"""
    M = np.zeros((15 * n, larga, 3), np.uint8)
    prima = set()
    for k in range(n):
        x, ora, ultimo = -int(rng.integers(2, 28)), set(), -1
        while x < larga:
            for _ in range(12):
                q = int(rng.integers(len(B)))
                fine = x + B[q].shape[1]
                if q != ultimo and not any(abs(fine - v) < 6 for v in prima):
                    break
            t = B[q]
            a, b = max(0, -x), min(t.shape[1], larga - x)
            M[15 * k:15 * k + 15, x + a:x + b] = t[:, a:b]
            x += t.shape[1]; ora.add(x); ultimo = q
        prima = ora
    return M


def righe(A, y0, y1, larga):
    """le righe di cornice o di zoccolo dello scalone, ripetute avanti e indietro (la fuga cade sul giro)"""
    q = A[y0:y1, 812:1004]
    q = np.concatenate([q, q[:, ::-1]], 1)
    return q[:, np.arange(larga) % q.shape[1]]


def selciato(M, el, rng):
    """le pietre del foglio (caselle di 38), girate a caso; quelle con la terra che affiora di rado; la fuga appena piu'
    scura delle pietre, cosi' non si legge la griglia"""
    s = np.asarray(Image.open(os.path.join(cs.ART, el['lastricato']['file'])).convert('RGB'))
    L, passo = el['lastricato']['lato'], el['lastricato']['passo']
    tutte = [s[:, k * L:(k + 1) * L] for k in range(s.shape[1] // L)]
    terra = np.array([((q[..., 0].astype(int) - q[..., 2]) > 34).mean() for q in tutte])
    peso = np.where(terra > 0.05, 0.12, 1.0); peso /= peso.sum()
    pix = s.reshape(-1, 3)
    M[MURO:] = pix[np.argsort(pix @ LUCE)[int(len(pix) * 0.11)]]
    prima = {}
    for j in range((H - MURO) // passo + 1):
        for i in range(W // passo + 1):
            k = int(rng.choice(len(tutte), p=peso))
            while k in (prima.get((i - 1, j)), prima.get((i, j - 1))):
                k = int(rng.choice(len(tutte), p=peso))
            prima[i, j] = k
            t = np.rot90(tutte[k], rng.integers(4))
            x, y = i * passo + (passo - L) // 2, MURO + j * passo + (passo - L) // 2
            M[y:y + L, x:x + L] = t[:max(0, min(L, H - y)), :max(0, min(L, W - x))]


def stanza(rng, el):
    A, B = blocchi()
    M = np.zeros((H, W, 3), np.uint8)
    selciato(M, el, rng)
    M[:12] = righe(A, 277, 289, W)
    M[12:MURO - 11] = corsi(9, W, B, rng)
    M[MURO - 11:MURO] = righe(A, 349, 360, W)
    pil = A[276:361, 786:809]                                          # il pilastro coi suoi due capi, allungato in mezzo
    alto = MURO + 1
    pil = np.concatenate([pil[:30], np.repeat(pil[30:31], alto - pil.shape[0], 0), pil[30:]])
    # la fascia dei muri di lato e davanti: la parete vista da sopra, dallo zoccolo in fuori
    lungo = max(W, H)
    F = np.concatenate([righe(A, 277, 289, lungo), corsi(2, lungo, B, rng), righe(A, 348, 360, lungo)])
    assert F.shape[0] == FASCIA
    return M, pil, F


def muri(M, F):
    import cv2
    p = np.zeros((H, W), bool); p[:H - FASCIA, FASCIA:W - FASCIA] = True
    d = cv2.distanceTransform((~p).astype(np.uint8), cv2.DIST_C, 3).astype(int)
    q = np.pad(d, 1, mode='edge')
    lato = np.abs(q[1:-1, 2:] - q[1:-1, :-2]) > np.abs(q[2:, 1:-1] - q[:-2, 1:-1])
    yy, xx = np.mgrid[:H, :W]
    lungo = np.where(lato, yy, xx)
    m = d > 0
    M[m] = F[F.shape[0] - np.minimum(d[m], FASCIA), lungo[m]]
    M[d == 1] = (M[d == 1] * 0.45).astype(np.uint8)
    # l'ombra dei muri per terra, a destra di quello di sinistra e sotto la parete di fondo
    for a, b, v in ((0, 5, 0.5), (5, 10, 0.72)):
        M[MURO + a:MURO + b, FASCIA:W - FASCIA] = (M[MURO + a:MURO + b, FASCIA:W - FASCIA] * v).astype(np.uint8)
        M[MURO:H - FASCIA, FASCIA + a:FASCIA + b] = (M[MURO:H - FASCIA, FASCIA + a:FASCIA + b] * (v + 0.1)).astype(np.uint8)


def pozza(M, x, y, rng, grande=1.0):
    """il vino per terra: macchia a tre toni piatti, i bordi storti; segue le fughe scure del pavimento"""
    w, h = 90, 60
    yy, xx = np.mgrid[:h, :w].astype(float)
    f = np.zeros((h, w))
    for k in range(7):
        a, r = rng.random() * 6.283, rng.random() ** 0.5
        cx, cy, q = w / 2 + 20 * grande * r * math.cos(a), h / 2 + 9 * grande * r * math.sin(a), (7 + 7 * rng.random()) * grande
        f += np.exp(-(((xx - cx) / q) ** 2 + ((yy - cy) / (q * 0.55)) ** 2))
    y0, x0 = y - h // 2, x - w // 2
    G = M[y0:y0 + h, x0:x0 + w]
    fuga = (G @ LUCE < 62) * 0.28
    m = ndimage.binary_opening(f + fuga > 0.62, iterations=1)
    dentro = ndimage.binary_erosion(m)
    G[m] = cp.VINO[0]; G[dentro] = cp.VINO[1]
    l = dentro & ndimage.shift(~m, (4, 3), order=0, cval=False) & ~ndimage.shift(~m, (2, 2), order=0, cval=False)
    G[ndimage.binary_opening(l, np.ones((1, 3)))] = cp.VINO[2]


# ---------------------------------------------------------------- le cose
class Cantina:
    def __init__(self, M):
        self.M, self.pezzi, self.chiusi, self.ombre, self.luci, self.spettri = M, [], [], np.zeros((H, W), bool), [], []
        self.misure = {}

    def apri(self, f):
        if f not in self.misure:
            self.misure[f] = Image.open(os.path.join(cs.ART, f)).size
        return self.misure[f]

    def metti(self, f, x, y, osta=None, ombra=True, su=0):
        """un pezzo col piede in (x, y); osta: (largo, fondo) quanto ingombra; su: quanto sta sopra il piede (sulle botti)"""
        w, h = self.apri(f)
        self.pezzi.append([f, int(x), int(y), w // 2, h - 1 + su])
        if osta:
            a, b = osta
            self.chiusi.append((int(x - a // 2), int(y - b), int(x + a // 2), int(y + 3)))
            if ombra:
                yy, xx = np.ogrid[:H, :W]
                self.ombre |= (((xx - x - 5) / (a / 2 + 3)) ** 2 + ((yy - y + b / 2 - 4) / (b / 2 + 4)) ** 2) <= 1

    def candela(self, x, y, su=0, r=118):
        """un candelabro in piedi o sopra una botte, le sue fiammelle blu e la sua luce"""
        f = INT + 'candelabro.png'
        w, h = self.apri(f)
        self.pezzi.append([f, int(x), int(y) + 1, w // 2, h + su])
        x0, y0 = int(x) - w // 2, int(y) + 1 - h - su
        cime = [[x0 + a, y0 + b, 'grande'] for a, b in CIME]
        self.spettri.append({'x': cime[1][0], 'y': cime[1][1], 'piede': int(y) + 1, 'cime': cime})
        self.luci.append({'x': int(x), 'y': int(y) - 6, 'r': r, 'colore': [120, 172, 255], 'fase': round(len(self.luci) * 0.37 % 1, 2)})


CIME = [(3, 7), (11, 0), (20, 7)]


def botte(rng):
    return CANT + ('botte', 'botte_2', 'botte_3', 'botte_aperta')[int(rng.choice(4, p=(0.46, 0.35, 0.14, 0.05)))] + '.png'


def pareti(C, aperti, rng):
    """le file di botti: un nodo dove passa un muro, e fra due nodi due botti di fila o quattro una dietro l'altra"""
    chiuso = lambda a, b: frozenset((a, b)) not in aperti              # noqa: E731
    nodi, file_ = set(), []
    for j in range(1, NY):
        for i in range(NX):
            if chiuso((i, j - 1), (i, j)):
                file_.append(('o', i, j)); nodi |= {(i, j), (i + 1, j)}
    for i in range(1, NX):
        for j in range(NY):
            if chiuso((i - 1, j), (i, j)):
                file_.append(('v', i, j)); nodi |= {(i, j), (i, j + 1)}
    wb, hb = C.apri(CANT + 'botte.png')
    passo = P / round(P / (wb * 0.999)); fondo = P / round(P / 26.5)
    dove = []
    for i, j in nodi:
        if 0 < i < NX and 0 < j < NY:
            dove.append((X(i), Y(j) + 8, 'nodo'))
        elif 0 < j < NY:                                               # contro i muri di lato
            dove.append((X(i) + (wb // 2 + 1 if i == 0 else -wb // 2), Y(j) - 3, 'lato'))   # mezza dietro la sua vicina
    for t, i, j in file_:
        if t == 'o':
            if rng.random() < 0.10 and 0 < i < NX - 1:                 # ogni tanto due casse invece delle botti
                for k in (0.335, 0.665):
                    C.metti(CUC + 'cassa.png', X(i) + P * k, Y(j) + 7, (46, 20))
                continue
            for k in range(1, int(round(P / passo))):
                dove.append((X(i) + k * passo, Y(j) + 8, 'fila'))
        else:
            for k in range(1, int(round(P / fondo))):
                if Y(j) + 8 + k * fondo > MURO + 20:
                    dove.append((X(i), Y(j) + 8 + k * fondo, 'fila'))
    for x, y, _ in dove:
        C.metti(botte(rng), round(x), round(y), (wb, 20))
    return [(round(x), round(y)) for x, y, q in dove if q == 'nodo'], hb


def sala(C, nome):
    a, b, c, d = SALE[nome]
    return (X(a) + X(c + 1)) // 2, (Y(b) + Y(d + 1)) // 2


def arreda(C, aperti, sale, rng):
    # la parete di fondo: le rastrelliere e le botti grandi, fra un muro e l'altro
    giro = ['rastrelliera', 'botte_grande', 'rastrelliera', None, 'botte_grande', 'rastrelliera', 'botte_grande', None, 'rastrelliera',
            'botte_grande', 'rastrelliera']
    k = 0
    for i in range(NX):
        if i == PARTENZA[0]:
            continue
        n = giro[k % len(giro)]; k += 1
        if n:
            C.metti(CANT + n + '.png', X(i) + P // 2, MURO + (12 if n == 'rastrelliera' else 24), (88, 12 if n == 'rastrelliera' else 30))
    # la sala di mezzo: quattro colonne e una botte aperta
    x, y = sala(C, 'mezzo')
    for dx in (-72, 72):
        for dy in (-62, 106):
            C.metti(INT + ('colonna.png' if (dx < 0) == (dy < 0) else 'colonna_2.png'), x + dx, y + dy, (34, 16))
    C.metti(CANT + 'botte_aperta.png', x, y + 26, (44, 20)); pozza(C.M, x + 24, y + 34, rng, 0.9)
    # la sala degli assaggi: la tavola col candelabro, le casse
    x, y = sala(C, 'assaggi')
    for d, n in ((-34, 'sedia_fondo_1'), (30, 'sedia_fondo_2')):
        C.metti(INT + n + '.png', x + d, y - 10, None)
    C.metti(CUC + 'tavolo_rotto.png', x, y + 26, (128, 30)); C.candela(x, y + 27, 40, 150)
    C.metti(INT + 'sedia_spalle_1.png', x + 16, y + 46, (22, 10), ombra=False)
    C.metti(SOF + 'casse_dx.png', X(NX) - 46, Y(NY) - 14, (76, 24)); C.metti(CUC + 'cassetta.png', X(NX) - 116, Y(NY) - 16, (38, 14))
    C.metti(CANT + 'botte_aperta.png', X(NX) - 28, Y(6) + 74, (44, 20))
    # il deposito: le casse e le botti coperte, i pentoloni di rame
    x, y = sala(C, 'deposito')
    C.metti(SOF + 'telo_botti.png', x - 34, y - 6, (142, 34)); C.metti(CUC + 'pentolone.png', x + 84, y + 60, (40, 16))
    C.metti(CUC + 'vaso_rame.png', x + 44, y + 74, (24, 10)); C.metti(SOF + 'casse.png', x - 66, y + 112, (120, 28)); C.candela(x + 20, y + 40, 0, 130)
    # i vicoli ciechi: in fondo una botte rotta, le doghe, il vino; qualcuno solo casse o un'armatura caduta
    fine = ciechi(aperti, sale)
    altri = {2: (SOF + 'casse_dx.png', (76, 24)), 7: (INT + 'armatura_rotta.png', (56, 18)), 11: (INT + 'baule.png', (46, 14))}
    for k, ((i, j), (a, b)) in enumerate(fine):
        # le botti davanti sono alte 60: quello che sta in fondo alla casella si vede solo fin li'
        x, y = X(i) + P // 2 - a * 16, Y(j) + (50 if b > 0 else 62)
        if k in altri and j > 0:
            f, o = altri[k]
            C.metti(f, x, y, o)
            continue
        lato = 1 if rng.random() < 0.5 else -1
        pozza(C.M, x + lato * 14, y + 2, rng, 1.0 if k % 3 else 1.25)
        C.metti(CANT + ('botte_rotta' if k % 2 else 'botte_rotta_2') + '.png', x - lato * 14, y - 6, (44, 20))
        if k % 3 != 1:
            C.metti(CANT + 'doghe.png', x + lato * 20, y + 13, (56, 14), ombra=False)
    return fine


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    seme = scegli()
    rng = np.random.default_rng(seme + 1000)
    aperti, sale = labirinto(seme)
    M, pil, F = stanza(rng, el)
    C = Cantina(M)
    for i in range(0, NX + 1, 3):                                      # i pilastri della parete, ogni tre caselle
        x = min(max(X(i), FASCIA + 12), W - FASCIA - 12)
        M[MURO + 1 - pil.shape[0]:MURO + 1, x - 11:x + 12] = pil
    muri(M, F)
    # l'arco dell'ascensore: dentro, la parete della cabina, al buio
    arco = ci._carica(el, 'arco_pietra')
    ah, aw = arco.shape[:2]
    cab = np.asarray(Image.open(os.path.join(cs.ART, 'casa_ascensore.png')).convert('RGB'))
    y1, cm = MURO + 3, json.load(open(os.path.join(cs.ART, 'casa_ascensore.json')))['interno']['muro']
    q = cab[cm - ah + 16:cm + 16, cab.shape[1] // 2 - 26:cab.shape[1] // 2 + 26]
    M[y1 - ah:y1, XA - 26:XA + 26] = (q * 0.42).astype(np.uint8)
    C.pezzi.append([INT + 'arco_pietra.png', XA, y1 - 1, aw // 2, ah - 1])
    nodi, hb = pareti(C, aperti, rng)
    fine = arreda(C, aperti, sale, rng)
    # i candelabri sulle botti dei nodi: lontani l'uno dall'altro, il primo accanto all'ascensore
    nodi.sort(key=lambda p: math.hypot(p[0] - XA, p[1] - MURO))
    messi = [(q['x'], q['y']) for q in C.luci]
    for x, y in nodi:
        if all(math.hypot(x - a, (y - b) * 1.15) > 268 for a, b in messi):
            for q in C.pezzi:                                          # sopra un coperchio, non dentro il vino
                if q[1:3] == [x, y] and q[0] == CANT + 'botte_aperta.png':
                    q[0] = CANT + 'botte.png'
            C.candela(x, y, hb - 9); messi.append((x, y))
    # dove si cammina: il pavimento meno gli ingombri; tutto raggiungibile dall'ascensore
    ok = np.zeros((H, W), bool)
    ok[MURO + 8:H - FASCIA - 4, FASCIA + 6:W - FASCIA - 6] = True
    ok[MURO - 12:MURO + 10, XA - 20:XA + 20] = True
    for a, b, c, d in C.chiusi:
        ok[max(0, b):d, max(0, a):c] = False
    lab, _ = ndimage.label(ok)
    ok = lab == lab[MURO + 40, XA]
    # Lei ha i piedi larghi: ogni casella si deve raggiungere anche cosi'
    stretto, _ = ndimage.label(ndimage.binary_erosion(ok, np.ones((13, 25))))
    qui = stretto[MURO + 50, XA]
    assert qui, 'la partenza e\' chiusa'
    for i in range(NX):
        for j in range(NY):
            assert (stretto[Y(j) + 12:Y(j + 1) - 8, X(i) + 24:X(i + 1) - 24] == qui).sum() > 200, ('casella chiusa', i, j)
    C.M[C.ombre] = (C.M[C.ombre] * 0.5).astype(np.uint8)
    M = ci.riduci_colori(C.M)
    Image.fromarray(M).save(os.path.join(cs.ART, ZONA + '.png'))
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(cs.ART, ZONA + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(cs.ART, ZONA + '_prato.png'))
    nota = 'Scritto da strumenti/livelli/casa_cantina.py: non toccare a mano.'
    json.dump({'_nota': nota, 'fiori': []}, open(os.path.join(cs.ART, ZONA + '_fiori.json'), 'w'))
    json.dump({'_nota': nota, 'pezzi': C.pezzi}, open(os.path.join(cs.ART, ZONA + '_pezzi.json'), 'w'))
    buio = {'ambiente': [58, 64, 98], 'schiaccia': 0.75, 'tinta': 0.55, 'anelli': [[0.53, 0.4], [0.74, 0.2]], 'morbida': True,
            'tremolio': {'forza': 0.16, 'freq': [0.11, 0.29, 0.7]}, 'cristallo': [0, 0], 'nebbia': None,
            'lei': {'r': 128, 'schiaccia': 0.68, 'anelli': [[0.5, 0.34], [0.74, 0.18]], 'corpo': 0.42, 'colore': [255, 236, 206]},
            'luci': C.luci, 'spettri': C.spettri}
    json.dump({'_nota': nota, 'nome': 'La cantina', 'mappa': ZONA + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
               'pezzi': ZONA + '_pezzi.json', 'passi': ZONA + '_passi.png', 'prato': ZONA + '_prato.png',
               'fiori': ZONA + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': [XA, MURO + 50], 'verso': [0, 1],
               'nuvole': False, 'grotta': True, 'fondo': list(cs.NERO), 'buio': buio,
               'labirinto': {'seme': seme, 'ciechi': [list(c) for c, _ in fine]},
               'stanze': [{'nome': 'La cantina', 'rett': [0, 0, W, H]}]},
              open(os.path.join(cs.ART, ZONA + '.json'), 'w'), indent=1, ensure_ascii=False)
    print(ZONA, (W, H), 'pezzi', len(C.pezzi), 'luci', len(C.luci), 'ciechi', len(fine), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
    if prove:
        s = Image.fromarray(M).convert('RGBA'); T = {}
        for f, x, y, px, py in sorted(C.pezzi, key=lambda p: p[2]):
            t = T.setdefault(f, Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
            s.alpha_composite(t, (max(0, x - px), max(0, y - py)))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        s.alpha_composite(lei, (XA - 20, MURO + 50 - 72))
        s.convert('RGB').save(os.path.join(prove, 'cantina.png'))


USCITE = {'ascensore': {'rett': [XA - 18, MURO - 12, XA + 18, MURO - 2], 'entrata': [XA, MURO + 34], 'verso': [0, 1]}}

if __name__ == '__main__':
    main()
