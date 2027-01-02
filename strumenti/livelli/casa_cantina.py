"""La cantina della grande casa: il labirinto di botti (31 dicembre 2026). Quello di sotto: casa_cantina_sotto.py.

    /usr/bin/python3 -I strumenti/livelli/casa_cantina.py [cartella_prove]       (5 s; prima cantina_pezzi.py)

Bru: "dentro c'e' l'interno di un ascensore che porta alla cantina, la cantina e' un labirinto pieno di botti e altri
arnesi da cantine dei ricchi mi serve un prompt per crearti le botti in modo che tu le possa riutilizzare per creare
percorsi anche dead ends con botti rotte". La pianta e' nostra: NX x NY caselle di P pixel, le pareti sono file di botti
(pezzi/casa/cantina/, provvisorie: quando arrivano i disegni di Bru basta sostituire i file, stesse misure: vedi
guide/botti_cantina.txt), i vicoli ciechi finiscono con botti rotte, doghe e vino. Il labirinto nasce da SEME: ogni casella
si raggiunge (controllato). Pareti di pietra dallo scalone di Bru (casa_scalone.png, i blocchi sotto il pianerottolo,
accostati alle loro fughe), pavimento 'lastricato' dei suoi fogli, arnesi e casse dalle sue cucine e scale.

Poi (v232): "il labirinto deve portare a delle scale" (scale: la buca nel pavimento, gli scalini dello scalone di Bru che
scendono verso sinistra fin dentro il vino), "da qualche parte nel primo labirinto trovi un buco con un tavolo e un diario"
(buco: nella parete di fondo, in un vicolo cieco), "nel labirinto non c'e' luce e' buio pesto per ora lo renderemo visibile,
mettimi un pulsante con cui interagire vicino le scale di arrivo di entrambi i labirinti" (interruttore; nel json 'buio' con
la luce accesa e 'buio_pesto': tutto nero, solo la poca luce di Lei). Le uscite in casa_collegamenti.json (casa_stanze.py)."""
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

ZONA = 'casa_cantina'
CANT, INT, CUC, SOF = 'pezzi/casa/cantina/', 'pezzi/casa/interni/', 'pezzi/casa/cucina/', 'pezzi/casa/soffitta/'
P = 132                                           # la casella: tre botti di fila (44 px), cinque una dietro l'altra
FASCIA = 54                                       # i muri ai lati e davanti
SEME = 256                                        # il migliore di 900
XA = FASCIA + P + P // 2                          # l'arco dell'ascensore, nella casella (1, 0)
BUCO = (10, 0)                                    # il vicolo cieco contro la parete di fondo: li' c'e' il buco col diario
LUCE = np.array([0.3, 0.59, 0.11])


def imposta(nx, ny, muro, sale, partenza, chiuse=(), giri=4):
    """la misura del labirinto: caselle, la riga del pavimento sotto la parete di fondo (corsi di 15 piu' 23), gli slarghi
    (caselle, compresi gli estremi), la casella da cui si parte; le sale 'chiuse' hanno una porta sola; quanti giri si
    aprono fra corridoi lontani"""
    global NX, NY, MURO, W, H, SALE, PARTENZA, CHIUSE, GIRI
    NX, NY, MURO, SALE, PARTENZA, CHIUSE, GIRI = nx, ny, muro, sale, partenza, chiuse, giri
    W, H = FASCIA * 2 + NX * P, MURO + NY * P + FASCIA


imposta(12, 8, 158, {'scale': (10, 6, 11, 7), 'mezzo': (5, 3, 6, 4), 'deposito': (0, 5, 1, 6)}, (1, 0))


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
        visti.update(q)
        if sala.get(c) not in CHIUSE:
            vive.extend(q)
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
    for _ in range(GIRI):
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


# ---------------------------------------------------------------- le pietre
def blocchi():
    A = cs.leggi('casa_scalone')
    out = []
    for y, g in ((303, (827, 854, 885, 918, 948, 980, 1005)), (318, (870, 901, 931, 963, 995)), (333, (826, 854, 885, 917, 948, 980, 1007))):
        out += [A[y:y + 15, a:b] for a, b in zip(g, g[1:])]
    return A, out


def corsi(n, larga, B, rng):
    """n corsi di pietra larghi 'larga', le fughe mai in colonna; e dove cadono, corso per corso"""
    M = np.zeros((15 * n, larga, 3), np.uint8)
    prima, fughe = set(), []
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
            if b > a:                                       # il primo puo' cadere tutto fuori a sinistra
                M[15 * k:15 * k + 15, x + a:x + b] = t[:, a:b]
            x += t.shape[1]; ora.add(x); ultimo = q
        prima = ora; fughe.append(sorted(ora))
    return M, fughe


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


def pulito(a):
    """l'arco del foglio senza i puntini neri attorno: la pietra e un orlo scuro di un pixel, sempre uguale"""
    a = a.copy()
    a[(a[..., 0].astype(int) - a[..., 1] > 14) & (a[..., :3] @ LUCE < 80)] = 0        # il filo rosso in cima
    chiaro = (a[..., 3] > 127) & (a[..., :3] @ LUCE > 58) & (a[..., 0].astype(int) - a[..., 2] < 40)
    chiaro = ndimage.binary_opening(chiaro, np.ones((2, 2)))
    lab, n = ndimage.label(chiaro, np.ones((3, 3)))
    chiaro = lab == 1 + int(np.argmax(ndimage.sum(chiaro, lab, range(1, n + 1))))
    dentro = ndimage.binary_closing(np.pad(chiaro, 6), np.ones((5, 5)))[6:-6, 6:-6] & (a[..., 3] > 127) | chiaro
    orlo = ndimage.binary_dilation(dentro) & ~dentro
    a[~dentro] = 0
    a[orlo] = (45, 46, 41, 255)
    return a


def stanza(rng, el):
    A, B = blocchi()
    M = np.zeros((H, W, 3), np.uint8)
    selciato(M, el, rng)
    M[:12] = righe(A, 277, 289, W)
    M[12:MURO - 11], fughe = corsi((MURO - 23) // 15, W, B, rng)
    M[MURO - 11:MURO] = righe(A, 349, 360, W)
    pil = A[276:361, 786:809]                                          # il pilastro coi suoi due capi, allungato in mezzo
    alto = MURO + 1
    pil = np.concatenate([pil[:30], np.repeat(pil[30:31], alto - pil.shape[0], 0), pil[30:]])
    # la fascia dei muri di lato e davanti: la parete vista da sopra, dallo zoccolo in fuori
    lungo = max(W, H)
    F = np.concatenate([righe(A, 277, 289, lungo), corsi(2, lungo, B, rng)[0], righe(A, 348, 360, lungo)])
    assert F.shape[0] == FASCIA
    return M, pil, F, fughe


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
        self.M, self.pezzi, self.chiusi, self.ombre, self.misure = M, [], [], np.zeros(M.shape[:2], bool), {}

    def apri(self, f):
        if f not in self.misure:
            self.misure[f] = Image.open(os.path.join(cs.ART, f)).size
        return self.misure[f]

    def ombra(self, x, y, a, b):
        """l'ombra per terra, un filo a destra e sotto"""
        rx, ry, cx, cy = a / 2 + 3, b / 2 + 4, x + 5, y - b / 2 + 4
        x0, y0 = max(0, int(cx - rx)), max(0, int(cy - ry))
        q = self.ombre[y0:int(cy + ry) + 2, x0:int(cx + rx) + 2]
        yy, xx = np.ogrid[y0:y0 + q.shape[0], x0:x0 + q.shape[1]]
        q |= ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1

    def metti(self, f, x, y, osta=None, ombra=True, piede=None):
        """un pezzo col piede in (x, y); osta: (largo, fondo) quanto ingombra; piede: la riga del pezzo che tocca terra"""
        w, h = self.apri(f)
        f = varia(f, x, y)
        self.pezzi.append([f, int(x), int(y), w // 2, h - 1 if piede is None else piede])
        if osta:
            a, b = osta
            self.chiusi.append((int(x - a // 2), int(y - b), int(x + a // 2), int(y + 3)))
            if ombra:
                self.ombra(x, y, a, b)


def varia(f, x, y):
    """botti e rastrelliere non tutte uguali (v239): quale, lo decide il posto"""
    if f.startswith(CANT) and f.count('/') == CANT.count('/'):
        return CANT + cp.variante(f[len(CANT):-4], int(x), int(y)) + '.png'
    return f


def botte(rng):
    return CANT + ('botte', 'botte_2', 'botte_3', 'botte_aperta')[int(rng.choice(4, p=(0.46, 0.35, 0.14, 0.05)))] + '.png'


def muri_chiusi(aperti):
    """i muri che restano: ('o', i, j) sopra la casella (i, j), ('v', i, j) alla sua sinistra; e i nodi che toccano"""
    chiuso = lambda a, b: frozenset((a, b)) not in aperti              # noqa: E731
    nodi, muri_ = set(), []
    for j in range(1, NY):
        for i in range(NX):
            if chiuso((i, j - 1), (i, j)):
                muri_.append(('o', i, j)); nodi |= {(i, j), (i + 1, j)}
    for i in range(1, NX):
        for j in range(NY):
            if chiuso((i - 1, j), (i, j)):
                muri_.append(('v', i, j)); nodi |= {(i, j), (i, j + 1)}
    return muri_, nodi


def file_di_botti(C, muri_, nodi, rng, casse=0.10):
    """le file di botti: una su ogni nodo dove passa un muro, e fra due nodi due botti di fila o quattro una dietro l'altra"""
    wb, hb = C.apri(CANT + 'botte.png')
    passo = P / round(P / (wb * 0.999)); fondo = P / round(P / 26.5)
    dove = []
    for i, j in sorted(nodi):
        if 0 < i < NX and 0 < j < NY:
            dove.append((X(i), Y(j) + 8))
        elif 0 < j < NY:                                               # contro i muri di lato, mezza dietro la sua vicina
            dove.append((X(i) + (wb // 2 + 1 if i == 0 else -wb // 2), Y(j) - 3))
    for t, i, j in muri_:
        if t == 'o':
            if rng.random() < casse and 0 < i < NX - 1:                # ogni tanto due casse invece delle botti
                for k in (0.335, 0.665):
                    C.metti(CUC + 'cassa.png', X(i) + P * k, Y(j) + 7, (46, 20))
                continue
            dove += [(X(i) + k * passo, Y(j) + 8) for k in range(1, int(round(P / passo)))]
        else:
            dove += [(X(i), Y(j) + 8 + k * fondo) for k in range(1, int(round(P / fondo))) if Y(j) + 8 + k * fondo > MURO + 20]
    for x, y in dove:
        C.metti(botte(rng), round(x), round(y), (wb, 20))


def sala(nome):
    a, b, c, d = SALE[nome]
    return (X(a) + X(c + 1)) // 2, (Y(b) + Y(d + 1)) // 2


# ---------------------------------------------------------------- le scale che scendono, il buco nella parete
# gli scalini dello scalone di Bru (casa_scalone.png), da sinistra a destra: dove comincia ognuno, la sua riga in cima
SCALINI_X = (629, 642, 655, 668, 681, 694, 707, 720, 734, 747, 760, 773, 786)
SCALINI_Y = (254, 247, 241, 234, 228, 222, 215, 208, 202, 195, 189, 182)
ALZATA = 6.55
PENDE = ALZATA / 13.1
SCALE = {'x': 1572, 'y': 1056, 'lunga': 132, 'larga': 60}                   # l'angolo in alto a destra della buca


def scale_giu(C, A, B, rng):
    """la buca nel pavimento: in fondo la parete di blocchi, gli scalini che vanno giu' verso sinistra, ognuno piu' scuro,
    fino al nero. Attorno la balaustra dello scalone; si entra da destra"""
    M, xr, yf, lunga, larga = C.M, SCALE['x'], SCALE['y'], SCALE['lunga'], SCALE['larga']
    xl, yn = xr - lunga, yf + larga
    Q = np.zeros((larga, lunga, 3), np.float32)
    Q[:12] = righe(A, 277, 289, lunga)
    Q[12:] = corsi(4, lunga, B, rng)[0][:larga - 12]
    for y0, y1, v in ((0, 12, 0.92), (12, 27, 0.7), (27, 42, 0.46), (42, 60, 0.24)):
        Q[y0:y1] *= v
    x = lunga
    for k in range(12):
        i = 11 - k
        w, giu = SCALINI_X[i + 1] - SCALINI_X[i], int(round(ALZATA * (k + 1)))
        if giu >= larga or x - w < 0:
            break
        x -= w
        Q[giu:, x:x + w] = A[SCALINI_Y[i]:SCALINI_Y[i] + larga - giu, SCALINI_X[i]:SCALINI_X[i + 1]] * (1 - 0.1 * k)
        Q[max(0, giu - 3):giu, x:x + w] *= 0.6                        # l'ombra dello scalino contro la parete
    Q[44:, :x] = cs.NERO; Q[36:44, :x] *= 0.55
    M[yf:yn, xl:xr] = Q.astype(np.uint8)
    # il cordolo davanti e a sinistra, il filo d'ombra in cima agli scalini
    M[yn:yn + 10, xl - 8:xr + 2] = righe(A, 348, 358, lunga + 10); M[yn + 10:yn + 13, xl - 8:xr + 2] = (M[yn + 10:yn + 13, xl - 8:xr + 2] * 0.55).astype(np.uint8)
    M[yf - 4:yn, xr:xr + 2] = (M[yf - 4:yn, xr:xr + 2] * 0.6).astype(np.uint8)
    # la balaustra dietro e a sinistra
    b = np.asarray(Image.open(os.path.join(cs.ART, 'pezzi/casa/scale/scalone/balaustra.png')).convert('RGBA'))[:44]
    p = np.asarray(Image.open(os.path.join(cs.ART, 'pezzi/casa/scale/scalone/pilastrino_su.png')).convert('RGBA'))[:53]
    salva(CANT + 'balaustra.png', b[:, 2:2 + lunga - 6]); salva(CANT + 'pilastrino.png', p)
    lato = np.rot90(b[:9, 20:20 + larga + 4]).copy()                 # il corrimano di lato, visto da sopra
    salva(CANT + 'corrimano.png', lato)
    C.metti(CANT + 'balaustra.png', xl + lunga // 2 + 1, yf + 1)
    C.metti(CANT + 'pilastrino.png', xl - 8, yf + 4); C.metti(CANT + 'pilastrino.png', xr + 7, yf + 4)
    C.metti(CANT + 'corrimano.png', xl - 8, yn + 8, piede=larga + 3 + 40)
    C.metti(CANT + 'pilastrino.png', xl - 8, yn + 10)
    C.chiusi += [(xl - 20, yf - 9, xr + 19, yf + 5), (xl - 20, yf - 9, xl, yn + 13), (xl - 20, yf, xr, yn + 13)]
    # dove si scende: una striscia inclinata come gli scalini
    C.passaggi = [[(xr + 12, yf + 5), (xr + 12, yf + 36), (xr, yf + 36), (xr - round((yn - 1 - yf - 36) / PENDE), yn - 1), (xl + 40, yn - 1),
                   (xl + 40, yf + 5 + PENDE * (lunga - 40)), (xr, yf + 5)]]
    C.rampe = [{'x0': xl, 'x1': xr, 'alto': round(yf + 8 + PENDE * lunga), 'basso': round(yf + 32 + PENDE * lunga), 'pende': -round(PENDE, 3)}]


def buco(C, A, B, fughe, rng):
    """un buco nella parete di fondo: mancano dei blocchi interi, dentro un rientro buio col tavolino e il diario; per terra
    i blocchi caduti"""
    M, cx = C.M, X(BUCO[0]) + P // 2
    m = np.zeros(M.shape[:2], bool)
    for k, q in {3: 24, 4: 38, 5: 46, 6: 48, 7: 54, 8: 50}.items():
        a, b = (min(fughe[k], key=lambda v: abs(v - (cx + s * q))) for s in (-1, 1))
        if k == 8:                                                    # la fila in basso: non piu' larga di quella sopra
            a, b = max(a, prima[0]), min(b, prima[1])
        prima = (a, b)
        m[12 + 15 * k:27 + 15 * k, a:b] = True
    m[MURO - 11:MURO, prima[0]:prima[1]] = True
    prof, D = 42, M.copy()
    a, b = cx - 70, cx + 70
    D[MURO - prof - 105:MURO - prof, a:b] = corsi(7, b - a, B, rng)[0] * 0.34
    D[MURO - prof:MURO, a:b] = M[MURO + 40:MURO + 40 + prof, a:b] * 0.5
    D[MURO - prof - 2:MURO - prof + 5, a:b] = D[MURO - prof - 2:MURO - prof + 5, a:b] * 0.5
    D = D.astype(np.float32)
    giu = np.zeros_like(m); giu[7:] = m[:-7]
    dx = np.zeros_like(m); dx[:, 5:] = m[:, :-5]
    D[m & ~giu] *= 0.45; D[m & ~dx] *= 0.6                            # lo spessore del muro: l'ombra in alto e a sinistra
    M[m] = D[m].astype(np.uint8)
    # i blocchi caduti: due per terra e uno sopra, con la faccia di sopra chiara
    def blocco(q):
        t = np.zeros((q.shape[0] + 5, q.shape[1], 4), np.uint8); t[..., 3] = 255
        t[5:, :, :3] = q; t[1:5, :, :3] = np.minimum(255, np.median(q[2:6], 0) * 1.22)
        t[0, :, :3] = t[-1, :, :3] = t[:, 0, :3] = t[:, -1, :3] = (46, 42, 36)
        t[0, 0, 3] = t[0, -1, 3] = t[-1, 0, 3] = t[-1, -1, 3] = 0
        return t
    g = np.zeros((38, 62, 4), np.uint8)
    for q, x, y in ((B[1], 0, 18), (B[4], 32, 17), (B[7], 12, 3)):
        t = blocco(q[:, :min(q.shape[1], 62 - x)]); k = t[..., 3] > 0
        g[y:y + t.shape[0], x:x + t.shape[1]][k] = t[k]
    salva(CANT + 'blocchi.png', g); salva(CANT + 'blocco.png', blocco(B[9]))
    C.metti(CANT + 'blocchi.png', cx - 74, MURO + 24, (60, 16)); C.metti(CANT + 'blocco.png', cx + 66, MURO + 15, (30, 10))
    C.metti(CANT + 'blocco.png', cx + 34, MURO + 9, (30, 10), ombra=False)
    C.metti(CANT + 'tavolino_diario.png', cx - 2, MURO - 14, (54, 30), ombra=False)
    C.passaggi.append([(cx - 42, MURO - 16), (cx + 16, MURO - 16), (cx + 16, MURO + 10), (cx - 42, MURO + 10)])
    return {'zona': [cx - 46, MURO - 16, cx + 40, MURO + 30], 'testo': ['[Qui il testo del diario.]']}


BOTTE_LUCE = (1610, 1186)                         # la botte col pulsante, dove si esce dalle scale


def pulsante(x, y, piede, zona):
    """il pulsante 'LUCE' per le prove, col centro in x e la cima in y; piede: davanti a quello che ci sta dietro"""
    return {'x': x - 9, 'y': y, 'piede': piede, 'zona': zona}


def salva(f, a):
    Image.fromarray(a).save(os.path.join(cs.ART, f))


def arreda(C, aperti, sale, rng):
    # la parete di fondo: le rastrelliere e le botti grandi, fra un muro e l'altro
    giro = ['rastrelliera', 'botte_grande', 'rastrelliera', None, 'botte_grande', 'rastrelliera', 'botte_grande', None, 'rastrelliera',
            'botte_grande', 'rastrelliera']
    k = 0
    for i in range(NX):
        if i in (PARTENZA[0], BUCO[0]):
            continue
        n = giro[k % len(giro)]; k += 1
        if n:
            C.metti(CANT + n + '.png', X(i) + P // 2, MURO + (12 if n == 'rastrelliera' else 24), (88, 12 if n == 'rastrelliera' else 30))
    # la sala di mezzo: quattro colonne e la tavola degli assaggi
    x, y = sala('mezzo')
    for dx in (-86, 86):
        for dy in (-62, 106):
            C.metti(INT + ('colonna.png' if (dx < 0) == (dy < 0) else 'colonna_2.png'), x + dx, y + dy, (34, 16))
    for d, n in ((-34, 'sedia_fondo_1'), (30, 'sedia_fondo_2')):
        C.metti(INT + n + '.png', x + d, y - 1, piede=C.apri(INT + n + '.png')[1] + 24)
    C.metti(CUC + 'tavolo_rotto.png', x, y + 24, (128, 30)); C.metti(INT + 'candelabro.png', x - 6, y + 25, piede=68)
    C.metti(INT + 'sedia_spalle_1.png', x + 16, y + 44, (22, 10), ombra=False)
    # la sala delle scale: accanto la botte col pulsante, le casse in fondo, una botte aperta
    C.metti(CANT + 'botte.png', *BOTTE_LUCE, (44, 20))
    C.metti(SOF + 'casse_dx.png', X(NX) - 118, Y(NY) - 14, (76, 24))
    C.metti(CANT + 'botte_aperta.png', X(10) + 52, Y(7) + 96, (44, 20)); pozza(C.M, X(10) + 78, Y(7) + 104, rng, 0.9)
    # il deposito: le casse e le botti coperte, i pentoloni di rame
    x, y = sala('deposito')
    C.metti(SOF + 'telo_botti.png', x - 34, y - 6, (142, 34)); C.metti(CUC + 'pentolone.png', x + 84, y + 60, (40, 16))
    C.metti(CUC + 'vaso_rame.png', x + 44, y + 74, (24, 10)); C.metti(SOF + 'casse.png', x - 66, y + 112, (120, 28))
    # i vicoli ciechi: in fondo una botte rotta, le doghe, il vino; qualcuno solo casse o un'armatura caduta
    fine = ciechi(aperti, sale)
    altri = {2: (SOF + 'casse_dx.png', (76, 24)), 7: (INT + 'armatura_rotta.png', (56, 18)), 11: (INT + 'baule.png', (46, 14))}
    for k, ((i, j), (a, b)) in enumerate(fine):
        if (i, j) == BUCO:
            continue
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


# ---------------------------------------------------------------- la luce (il pulsante per le prove) e il json
TREMA = {'forza': 0.0, 'freq': [0.11, 0.29, 0.7]}
# Bru: "nel labirinto non c'e' luce e' buio pesto per ora lo renderemo visibile": con la luce accesa si vede tutto, uguale
# dappertutto; spenta, tutto nero e "emetti una leggera luce come nella caverna delle pianure, solo che qui e' proprio buio pesto"
BUIO = {'ambiente': [234, 229, 238], 'schiaccia': 0.75, 'tinta': 0.6, 'anelli': [[0.53, 0.4], [0.74, 0.2]], 'morbida': True,
        'tremolio': TREMA, 'cristallo': [0, 0], 'nebbia': None, 'lei': None, 'luci': []}
PESTO = dict(BUIO, ambiente=[0, 0, 0], tinta=0.8, lei={'r': 176, 'schiaccia': 0.74, 'anelli': [[0.5, 0.4], [0.78, 0.18]], 'corpo': 0.34,
                                                       'colore': [255, 222, 184]})
INTERRUTTORE = {'file': CANT + 'interruttore.png', 'w': 19, 'h': 20}
ONDE = {'file': CANT + 'onde_vino.png', 'w': cp.ONDE[0], 'h': cp.ONDE[1], 'n': cp.ONDE[2], 'ms': 210}


def scrivi(C, zona, nome, partenza, casella, prove, **altro):
    """dove si cammina (il pavimento meno gli ingombri, tutto raggiungibile), la mappa, i pezzi e il json"""
    from PIL import ImageDraw
    ok = np.zeros((H, W), bool)
    ok[MURO + 8:H - FASCIA - 4, FASCIA + 6:W - FASCIA - 6] = True
    for a, b, c, d in C.chiusi:
        ok[max(0, b):d, max(0, a):c] = False
    p = Image.new('1', (W, H), 0)
    for q in getattr(C, 'passaggi', []):
        ImageDraw.Draw(p).polygon([tuple(v) for v in q], fill=1)
    ok |= np.asarray(p)
    if getattr(C, 'maschera', None):                                   # un pezzo di stanza coi suoi passi (lo scalone)
        x, y, m = C.maschera
        ok[y:y + m.shape[0], x:x + m.shape[1]] = m
    lab, _ = ndimage.label(ok)
    ok = lab == lab[casella[1], casella[0]]
    # Lei ha i piedi larghi: ogni casella si deve raggiungere anche cosi'
    stretto, _ = ndimage.label(ndimage.binary_erosion(ok, np.ones((13, 25))))
    qui = stretto[casella[1], casella[0]]
    assert qui, 'la partenza e\' chiusa'
    for i in range(NX):
        for j in range(NY):
            assert (stretto[Y(j) + 12:Y(j + 1) - 8, X(i) + 24:X(i + 1) - 24] == qui).sum() > 200, ('casella chiusa', i, j)
    M = ci.riduci_colori(C.M)
    salva(zona + '.png', M)
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    salva(zona + '_passi.png', im)
    salva(zona + '_prato.png', np.zeros((H, W, 4), np.uint8))
    nota = 'Scritto da strumenti/livelli/%s.py: non toccare a mano.' % zona
    json.dump({'_nota': nota, 'fiori': []}, open(os.path.join(cs.ART, zona + '_fiori.json'), 'w'))
    json.dump({'_nota': nota, 'pezzi': C.pezzi}, open(os.path.join(cs.ART, zona + '_pezzi.json'), 'w'))
    json.dump(dict({'_nota': nota, 'nome': nome, 'mappa': zona + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
                    'pezzi': zona + '_pezzi.json', 'passi': zona + '_passi.png', 'prato': zona + '_prato.png',
                    'fiori': zona + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': partenza, 'verso': [0, 1],
                    'nuvole': False, 'grotta': True, 'fondo': list(cs.NERO), 'rampe': C.rampe, 'buio': BUIO, 'buio_pesto': PESTO,
                    'stanze': [{'nome': nome, 'rett': [0, 0, W, H]}]}, **altro),
              open(os.path.join(cs.ART, zona + '.json'), 'w'), indent=1, ensure_ascii=False)
    print(zona, (W, H), 'pezzi', len(C.pezzi), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))
    if prove:
        s = Image.fromarray(M).convert('RGBA'); T = {}
        for f, x, y, px, py in sorted(C.pezzi, key=lambda p: p[2]):
            t = T.setdefault(f, Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
            s.alpha_composite(t, (max(0, x - px), max(0, y - py)))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        s.alpha_composite(lei, (partenza[0] - 20, partenza[1] - 72))
        s.convert('RGB').save(os.path.join(prove, zona + '.png'))
        v = np.asarray(s.convert('RGB')).copy(); v[~ok] = (v[~ok] * 0.5 + np.array([200, 0, 0]) * 0.4).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, zona + '_passi.png'))
    return ok


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(SEME + 1000)
    aperti, sale = labirinto(SEME)
    D = distanze(aperti, PARTENZA)
    print('labirinto: %d caselle fino alle scale, %d fino al buco' % (min(D[c] for c in sale if sale[c] == 'scale'), D[BUCO]))
    M, pil, F, fughe = stanza(rng, el)
    A, B = blocchi()
    C = Cantina(M)
    for i in range(0, NX + 1, 3):                                      # i pilastri della parete, ogni tre caselle
        x = min(max(X(i), FASCIA + 12), W - FASCIA - 12)
        M[MURO + 1 - pil.shape[0]:MURO + 1, x - 11:x + 12] = pil
    muri(M, F)
    # l'arco dell'ascensore: dentro, la parete della cabina, al buio
    arco = pulito(ci._carica(el, 'arco_pietra'))
    salva(CANT + 'arco.png', arco)
    ah, aw = arco.shape[:2]
    cab = np.asarray(Image.open(os.path.join(cs.ART, 'casa_ascensore.png')).convert('RGB'))
    y1, cm = MURO + 3, json.load(open(os.path.join(cs.ART, 'casa_ascensore.json')))['interno']['muro']
    q = cab[cm - ah + 16:cm + 16, cab.shape[1] // 2 - 26:cab.shape[1] // 2 + 26]
    M[y1 - ah:y1, XA - 26:XA + 26] = (q * 0.42).astype(np.uint8)
    C.pezzi.append([CANT + 'arco.png', XA, y1 - 1, aw // 2, ah - 1])
    file_di_botti(C, *muri_chiusi(aperti), rng)
    fine = arreda(C, aperti, sale, rng)
    M[C.ombre] = (M[C.ombre] * 0.5).astype(np.uint8)
    scale_giu(C, A, B, rng)
    diario = buco(C, A, B, fughe, rng)
    C.passaggi.append([(XA - 20, MURO - 12), (XA + 19, MURO - 12), (XA + 19, MURO + 9), (XA - 20, MURO + 9)])
    scrivi(C, ZONA, 'La cantina', [XA, MURO + 50], (XA, MURO + 50), prove, diario=diario, luce_prova=dict(INTERRUTTORE, posti=[
               pulsante(XA + 55, MURO - 62, MURO, [XA + 16, MURO, XA + 98, MURO + 46]),
               pulsante(BOTTE_LUCE[0], BOTTE_LUCE[1] - 36, BOTTE_LUCE[1] + 0.5, [BOTTE_LUCE[0] - 60, BOTTE_LUCE[1] - 60, BOTTE_LUCE[0] + 40, BOTTE_LUCE[1] + 34])]),
           labirinto={'seme': SEME, 'ciechi': [list(c) for c, _ in fine]})


USCITE = {'ascensore': {'rett': [XA - 18, MURO - 12, XA + 18, MURO - 2], 'entrata': [XA, MURO + 34], 'verso': [0, 1]},
          'scale': {'rett': [SCALE['x'] - 80, SCALE['y'], SCALE['x'] - 62, SCALE['y'] + 70],
                    'entrata': [SCALE['x'] - 46, round(SCALE['y'] + 20 + PENDE * 46)], 'verso': [1, 0]}}

if __name__ == '__main__':
    main()
