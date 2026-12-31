"""La grande casa: il giardino con la piscina (casa_giardino). Bru: "nel piano terra oltre le scale che portano su,
continuando a destra dobbiamo finire in un altro corridoio che pero' porta fuori in un grande giardino con piscina".

    /usr/bin/python3 -I strumenti/livelli/casa_giardino.py [cartella_anteprime] [--erba CACHE.npy]
    (3 minuti: quasi tutto il tempo e' il prato; con --erba lo tiene da parte e le volte dopo bastano 10 s)
    poi casa_stanze.py (le uscite), notte.py --zona casa_giardino

La pianta e' nostra, i pixel sono copiati dai disegni di Bru: la facciata coi blocchi della sala delle scale e le finestre
dell'interno, le lastre del marmo di casa, balaustre, statue, lampioni, vasi, siepi, salici, gazebo e fontana del foglio
del giardino; tutto nelle tinte di pietra di quel foglio. In alto la casa e la sua terrazza, una scalinata, il vialetto e la
piscina coi bordi di pietra e gli angoli rientranti: l'acqua ferma, scura, con le ninfee e la luna che ci si rompe dentro
(l'acqua che si muove la fa la pagina: 'vino' nel json, lo stesso posto della cantina allagata). In fondo la fontana e la
cancellata. Come nel giardino davanti (casa.py) di alberi c'e' solo il salice; niente radici, rovi, siepi a forma di animale.
"""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa as cg                 # noqa: E402
import casa_interni as ci         # noqa: E402

ART = cg.ART
ZONA = 'casa_giardino'
CART = 'pezzi/casa/giardino/'
W, H, SEME = 1920, 1480, 59
C = 38                                                             # il lato di una lastra
X0 = W // 2                                                        # l'asse: porta, scalinata, piscina, fontana
MURO = 250                                                         # il piede della facciata
TERRA_T = MURO + 4 * C                                             # la terrazza: quattro lastre, poi il suo cordolo
FACCIA = (TERRA_T + 16, TERRA_T + 16 + 56)                         # il muro che la regge: da qui a qui
SCALINI = (X0 - 126, FACCIA[1] - 78, X0 + 126)                     # la scalinata (x, y in alto a sinistra, x a destra)
VIALE = (X0 - 3 * C, FACCIA[1], X0 + 3 * C, FACCIA[1] + 4 * C)
BORDO = (X0 - 13 * C, VIALE[3], X0 + 13 * C, VIALE[3] + 14 * C)    # il lastricato attorno alla piscina
VASCA = (X0 - 11 * C, BORDO[1] + 2 * C, X0 + 11 * C, BORDO[3] - 2 * C)       # la piscina, bordo di pietra compreso
RIENTRO = 2 * C                                                    # gli angoli rientranti
CORDOLO = 16                                                       # quanto e' largo il bordo di pietra
PARETE = 31                                                        # quanto si vede della parete dentro, sopra l'acqua
VIALE_2 = (X0 - 3 * C, BORDO[3], X0 + 3 * C, BORDO[3] + 2 * C)
PIAZZA = (X0 - 5 * C, VIALE_2[3], X0 + 5 * C, VIALE_2[3] + 5 * C)
FONTANA = (X0, PIAZZA[1] + 146)

PIETRA = np.array([(37, 44, 42), (45, 51, 47), (53, 62, 57), (63, 71, 63), (73, 79, 74), (84, 90, 83), (96, 102, 92), (109, 114, 103),
                   (120, 125, 113), (131, 135, 122), (141, 145, 130), (150, 154, 139), (159, 163, 146), (166, 172, 159), (181, 185, 169)], float)
LUM = np.array([0.3, 0.59, 0.11])
ACQUA = [(22, 40, 46), (29, 51, 57), (37, 64, 69), (47, 79, 84), (62, 101, 104), (92, 138, 138), (140, 184, 180)]
CRESTE = [(47, 79, 84), (62, 101, 104), (104, 150, 150)]


def carica(nome, sotto='pezzi/casa/'):
    return np.asarray(Image.open(os.path.join(ART, sotto + nome + '.png')).convert('RGBA')).copy()


def in_pietra(im, k=1.0, piu=0.0):
    """i toni di un pezzo sulla rampa della pietra del giardino, dalla luminosita' (k, piu: piu' chiaro o piu' scuro)"""
    out = im.copy()
    l = im[..., :3].astype(float) @ LUM * k + piu
    i = np.abs(l[..., None] - (PIETRA @ LUM)[None, None, :]).argmin(-1)
    out[..., :3] = PIETRA[i].astype(np.uint8)
    return out


def metti(M, p, x, y):
    ci._metti(M, p, int(x), int(y))


# ---------------------------------------------------------------- i pezzi nuovi, coi pixel di quelli che ci sono
def finestra_alta():
    """la finestra ad arco con due file di vetri in piu' (le sue, girate): una finestra da galleria"""
    f = ci.senza_briciole(carica('finestra_arco', 'pezzi/casa/interni/'))
    g = f.copy(); g[:, 8:45] = f[:, 8:45][:, ::-1]                    # i vetri allo specchio, il telaio di pietra com'e'
    return np.concatenate([f[:45], g[45:62], g[29:45], f[45:]], 0)


def tende_dietro(f, vetro, k=(1.12, 1.12, 1.22)):
    """le tende viola di tutta la casa viste da fuori, dietro i vetri di f (v235, Bru: "metti tende a tutte"): le due meta'
    della finestra viola strette nel vano; listelli e telaio restano davanti"""
    t = carica('finestra_viola', 'pezzi/casa/interni/')
    c = t[..., :3].astype(int)
    stoffa = (t[..., 3] > 127) & (((c[..., 0] - c[..., 1] >= 12) & (c[..., 2] - c[..., 1] >= 5)) | (c[..., 0] - c[..., 2] >= 22))
    stoffa[:6] = False                                                 # il bastone
    n, lab, st, _ = cv2.connectedComponentsWithStats(stoffa.astype(np.uint8), connectivity=8)
    stoffa = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 60])
    o = f.copy()
    h, w = f.shape[:2]
    x0, x1 = np.nonzero(vetro.any(0))[0][[0, -1]]
    y0, y1 = np.nonzero(vetro.any(1))[0][[0, -1]]
    for y in range(y0, y1 + 1):
        v = 6 + (y - y0) * 90 // (y1 - y0 + 1)
        for x in range(x0, x1 + 1):
            u = 6 + int((x - x0 + 0.5) * 58 / (x1 - x0 + 1))
            if vetro[y, x] and stoffa[v, u]:
                o[y, x, :3] = np.clip(c[v, u] * np.array(k), 0, 255).astype(np.uint8)
    return o


def muro_pietra(w, alto, rng, k=0.80):
    """la facciata: i corsi di blocchi dei quattro muri di Bru, uno sopra l'altro; in basso lo zoccolo"""
    m = [in_pietra(carica('cantina/muro_%d' % i), k)[..., :3] for i in range(4)]
    corsi, y = [], 0
    while y < alto:
        riga = np.concatenate([m[i][18:49] for i in rng.integers(0, 4, w // 132 + 2)], 1)[:, :w]
        corsi.append(riga); y += riga.shape[0]
    M = np.concatenate(corsi, 0)[-alto:]
    zoc = np.concatenate([in_pietra(carica('cantina/muro_%d' % i), k * 1.06)[..., :3] for i in rng.integers(0, 4, w // 132 + 2)], 1)[:, :w]
    M[-28:-11] = zoc[:17]; M[-11:] = zoc[51:62]
    return M


def cordolo(n, rng, k=0.94):
    """n pixel di bordo: i blocchi chiari in cima ai muri di Bru, per il lungo (16 righe)"""
    m = [in_pietra(carica('cantina/muro_%d' % i), k)[..., :3] for i in range(4)]
    return np.concatenate([m[i][:CORDOLO] for i in rng.integers(0, 4, n // 132 + 2)], 1)[:, :n]


# ---------------------------------------------------------------- il lastricato
def celle(rng):
    """le lastre del marmo di casa nelle tinte del giardino: le prime 14 quasi sane, poi le rotte"""
    s = in_pietra(carica('lastre', 'pezzi/casa/interni/'), 0.76)[..., :3]
    return [s[:, i * C:(i + 1) * C] for i in range(s.shape[1] // C)]


def lastrica(M, dove, rng, L, vuote=(), rotte=0.3):
    """'dove': una maschera di celle (righe, colonne) da riempire, dal punto x0, y0"""
    x0, y0, cel = dove
    fatto = np.zeros(M.shape[:2], bool)
    prima = -1
    for j, i in zip(*np.nonzero(cel)):
        if (j, i) in vuote:
            continue
        k = int(rng.integers(14, len(L)) if rng.random() < rotte else rng.integers(0, 14))
        if k == prima:
            k = (k + 5) % len(L)
        prima = k
        q = L[k]
        if rng.random() < 0.5:
            q = q[:, ::-1]
        y, x = y0 + j * C, x0 + i * C
        M[y:y + C, x:x + C] = q; fatto[y:y + C, x:x + C] = True
    return fatto


def bordi_erba(M, fatto, erba, rng):
    """le lastre nell'erba: l'erba ne mangia un poco il bordo, a ciuffi, e sotto si vede lo spessore della pietra; nelle
    fughe, qua e la', l'erba e' cresciuta"""
    from prato import liscio
    n1, n2 = liscio(H, W, 9, 9, 5), liscio(H, W, 26, 26, 6)
    n1 = (n1 - n1.min()) / (n1.max() - n1.min()); n2 = (n2 - n2.min()) / (n2.max() - n2.min())
    d = ndimage.distance_transform_cdt(np.pad(fatto, 1), metric='chessboard')[1:-1, 1:-1]
    via = fatto & (d <= np.clip((n1 - 0.42) * 9, 0, 4))
    M[via] = erba[via]
    resta = fatto & ~via
    for k, c in ((3, (45, 51, 47)), (2, (63, 71, 63)), (1, (63, 71, 63))):       # lo spessore, sotto
        q = np.zeros_like(resta); q[k:] = resta[:-k]
        q &= ~fatto
        M[q] = c
    # l'erba nelle fughe (le linee fra una lastra e l'altra): tratti, piu' larghi dove la macchia e' piu' forte
    return resta


def giunti(M, resta, erba, x0s, y0s, rng):
    from prato import liscio
    n = liscio(H, W, 16, 16, 9); n = (n - n.min()) / (n.max() - n.min())
    m = liscio(H, W, 4, 4, 11); m = (m - m.min()) / (m.max() - m.min())
    q = np.zeros((H, W), bool)
    for x in x0s:
        for k, s in ((0, 0.62), (-1, 0.66), (1, 0.74), (-2, 0.78)):
            if 0 <= x + k < W:
                q[:, x + k] |= n[:, x + k] + 0.25 * (m[:, x + k] - 0.5) > s
    for y in y0s:
        for k, s in ((0, 0.62), (-1, 0.66), (1, 0.74), (-2, 0.78)):
            q[y + k] |= n[y + k] + 0.25 * (m[y + k] - 0.5) > s
    q &= resta
    v = np.array([cg.PRATO_CASA['scuro'], cg.PRATO_CASA['medio'], cg.PRATO_CASA['base']], np.uint8)
    M[q] = v[np.clip(((m - 0.3) * 6).astype(int), 0, 2)][q]


# ---------------------------------------------------------------- la facciata
FINESTRE = (210, 450, 690, 930)                                    # quanto distano dall'asse
COLONNE = (92, 330, 570, 810)
CORNICE = 78                                                       # la riga della cornice, sotto il piano di sopra


def facciata(M, rng):
    M[:MURO] = muro_pietra(W, MURO, rng)
    f = finestra_alta(); g = in_pietra(f, 0.95)
    vetro = (f[..., 2].astype(int) > f[..., 0].astype(int) + 8) | (f[..., :3].astype(int).sum(-1) < 120)
    vano = np.zeros(vetro.shape, np.uint8)                             # solo dentro l'arco di pietra
    cv2.fillPoly(vano, [np.array([(8, 111), (8, 24), (11, 17), (17, 11), (23, 8), (29, 8), (36, 11), (41, 17), (44, 24), (44, 111)])], 1)
    vetro &= vano > 0
    buio = f.copy(); buio[..., :3] = (f[..., :3] * np.array([0.52, 0.62, 0.66])).astype(np.uint8)     # da fuori: dentro e' buio
    g[vetro] = tende_dietro(buio, vetro)[vetro]
    h, w = g.shape[:2]
    for d in FINESTRE:
        for x in (X0 - d, X0 + d):
            metti(M, g if (d // 240) % 2 else specchia_vetri(g), x - w // 2, MURO - 24 - h)
            metti(M, g[-46:], x - w // 2, 0)                        # sopra la cornice, il fondo di quelle del primo piano
    # la cornice: i blocchi chiari, con l'ombra sotto
    M[CORNICE:CORNICE + CORDOLO] = cordolo(W, rng, 0.92)
    M[CORNICE + CORDOLO:CORNICE + CORDOLO + 5] = scala_toni(M[CORNICE + CORDOLO:CORNICE + CORDOLO + 5], 0.62)
    c = in_pietra(carica('colonna', 'pezzi/casa/interni/'), 0.92)
    for d in COLONNE:
        for x in (X0 - d, X0 + d):
            q = np.zeros((MURO, W), bool); q[CORNICE + 18:MURO, x + 18:x + 23] = True          # la sua ombra sul muro
            M[:MURO][q] = scala_toni(M[:MURO], 0.66)[q]
            metti(M, c, x - 18, MURO + 3 - c.shape[0])
    # la porta: l'arco di pietra, dentro il buio della galleria col suo pavimento
    a = in_pietra(carica('arco_pietra', 'pezzi/casa/interni/'), 1.0)
    ah, aw = a.shape[:2]
    x, y = X0 - aw // 2, MURO + 3 - ah
    lab, _ = ndimage.label(a[..., 3] == 0)
    vano = lab == lab[ah - 20, aw // 2]
    q = np.zeros((ah, aw, 3), np.uint8); q[:] = (14, 16, 20)
    p = celle(rng)
    for k in range(-1, 2):
        z = scala_toni(np.concatenate([p[3 + k], p[7 + k]], 0)[:, :], 0.5)
        xx = aw // 2 - C // 2 + k * C
        b0, b1 = max(0, xx), min(aw, xx + C)
        q[ah - 26:, b0:b1] = z[:26, b0 - xx:b1 - xx]
    for r, k in ((ah - 26, 0.35), (ah - 21, 0.55), (ah - 15, 0.8)):
        q[r:min(ah, r + 6)] = (q[r:min(ah, r + 6)] * k).astype(np.uint8)
    M[y:y + ah, x:x + aw][vano] = q[vano]
    metti(M, a, x, y)
    return x + aw // 2


def specchia_vetri(g):
    o = g.copy(); o[8:, 8:45] = g[8:, 8:45][:, ::-1]
    return o


def scala_toni(a, k):
    """piu' scuro (o piu' chiaro) restando sui toni della pietra"""
    b = np.zeros(a.shape[:2] + (4,), np.uint8); b[..., :3] = a
    return in_pietra(b, k)[..., :3]


def terrazza(M, rng):
    """il cordolo della terrazza, il muro che la regge, la scalinata"""
    M[TERRA_T:TERRA_T + CORDOLO] = cordolo(W, rng)
    h = FACCIA[1] - FACCIA[0]
    f = muro_pietra(W, h, rng, 0.66)
    f[:4] = scala_toni(f[:4], 0.7)
    M[FACCIA[0]:FACCIA[1]] = f
    s, s2 = carica('scale_fronte'), carica('scale_fronte_2')
    lato, m1, m2 = s[:, :58], s[:, 24:58], s2[:, 24:58]
    s = np.concatenate([lato, m1[:, ::-1], m2, m2[:, ::-1], m1, lato[:, ::-1]], 1)
    s[..., :3] = np.clip(np.rint(s[..., :3] * 0.92), 0, 255).astype(np.uint8)
    s[s[..., 3] > 0, 3] = 255
    metti(M, s, SCALINI[0], SCALINI[1])


# ---------------------------------------------------------------- la piscina
def croce(x0, y0, x1, y1, r):
    """il rettangolo con gli angoli rientranti di r"""
    m = np.zeros((H, W), bool)
    m[y0 + r:y1 - r, x0:x1] = True; m[y0:y1, x0 + r:x1 - r] = True
    return m


def vasca(M, rng):
    """il bordo di pietra, la parete dentro, l'acqua coi suoi toni; rende la maschera dell'acqua"""
    x0, y0, x1, y1 = VASCA
    r, b = RIENTRO, CORDOLO
    fuori = croce(x0, y0, x1, y1, r)
    dentro = croce(x0 + b, y0 + b, x1 - b, y1 - b, r)
    # il bordo: i pezzi orizzontali e quelli in piedi (gli stessi blocchi girati: la luce resta in alto a sinistra)
    oriz = [(x0 + r, x1 - r, y0), (x0, x0 + r + b, y0 + r), (x1 - r - b, x1, y0 + r)]
    oriz_giu = [(x0 + r, x1 - r, y1 - b), (x0, x0 + r + b, y1 - r - b), (x1 - r - b, x1, y1 - r - b)]
    vert = [(x0, y0 + r, y1 - r), (x0 + r, y0, y0 + r + b), (x0 + r, y1 - r - b, y1)]
    vert_dx = [(x1 - b, y0 + r, y1 - r), (x1 - r - b, y0, y0 + r + b), (x1 - r - b, y1 - r - b, y1)]
    for xa, ya, yb in vert:
        q = np.rot90(cordolo(yb - ya, rng), 1)
        M[ya:yb, xa:xa + b] = q
    for xa, ya, yb in vert_dx:
        q = np.rot90(cordolo(yb - ya, rng), 1)[:, ::-1]
        M[ya:yb, xa:xa + b] = q
    for xa, xb, ya in oriz + oriz_giu:
        M[ya:ya + b, xa:xb] = cordolo(xb - xa, rng)
    # la parete dentro, sotto ogni bordo che guarda verso di noi
    acqua = dentro.copy()
    par = np.zeros((H, W), bool)
    for xa, xb, ya in ((x0 + r + b, x1 - r - b, y0 + b), (x0 + b, x0 + r + b, y0 + r + b), (x1 - r - b, x1 - b, y0 + r + b)):
        q = muro_pietra(xb - xa, PARETE + 28, rng, 0.52)[:PARETE]
        q[:5] = scala_toni(q[:5], 0.62)
        M[ya:ya + PARETE, xa:xb] = q
        par[ya:ya + PARETE, xa:xb] = True
    acqua &= ~par
    # l'acqua: ferma e scura, piu' fonda in mezzo, a fasce larghe che seguono la vasca
    d = ndimage.distance_transform_edt(np.pad(acqua, 1))[1:-1, 1:-1]
    from prato import liscio
    n = liscio(H, W, 40, 10, 21); n = (n - n.mean()) / n.std()
    e = d + 7 * n
    t = np.zeros((H, W), int); t[e < 74] = 1; t[e < 34] = 2
    A = np.array(ACQUA, np.uint8)
    M[acqua] = A[t[acqua]]
    return acqua, fuori


def ninfee():
    """i gruppi di ninfee dello stagno e della vasca di Bru, staccati dall'acqua (il verde e il fiore)"""
    out = {}
    for n, f, (x0, y0, x1, y1), minimo in (('ninfee_1', 'stagno', (73, 48, 131, 95), 30), ('ninfee_2', 'stagno', (32, 93, 67, 122), 60),
                                           ('ninfee_3', 'vasca_tonda', (82, 52, 115, 75), 30), ('ninfee_4', 'vasca_tonda', (84, 84, 116, 107), 60),
                                           ('ninfea_5', 'stagno', (90, 48, 108, 61), 60)):
        p = carica(f)[y0:y1, x0:x1]
        q = p[..., :3].astype(int)
        verde = (q[..., 1] - q[..., 2] > 13) & (q[..., 1] > 40)
        fiore = (q[..., 0] > 120) & (q[..., 2] > 125)
        m = ndimage.binary_closing(np.pad(verde | fiore, 2), iterations=1)[2:-2, 2:-2]
        lab, k = ndimage.label(m)
        dim = ndimage.sum(m, lab, np.arange(1, k + 1))
        m = np.isin(lab, 1 + np.nonzero(dim >= minimo)[0])
        p[..., 3] = np.where(m, 255, 0); p[~m, :3] = 0
        out[n] = p
    return out


# gli zampilli della fontana: (x0, x1, y0, y1) di ognuno nel pezzo, dall'orlo alla conca di sotto
ZAMPILLI = [(76, 79, 19, 38), (101, 104, 19, 40), (63, 67, 42, 77), (73, 77, 48, 78), (103, 107, 48, 78), (113, 117, 42, 77),
            (47, 51, 77, 126), (57, 62, 88, 121), (88, 93, 91, 140), (117, 122, 88, 134), (129, 133, 77, 127)]
FONTANA_N = 8


def fontana():
    """la fontana di Bru con l'acqua che scende: lungo ogni zampillo i tratti chiari e quelli scuri scivolano in giu', ai
    piedi l'acqua si increspa, in cima lo spruzzo trema. Otto fotogrammi che girano"""
    p = carica('fontana')
    h, w = p.shape[:2]
    q = p[..., :3].astype(int)
    m = (p[..., 3] > 0) & (q[..., 2] - q[..., 0] > 14)
    CH, SC = (176, 198, 198), (72, 104, 104)
    out = []
    for f in range(FONTANA_N):
        g = p.copy()
        for i, (x0, x1, y0, y1) in enumerate(ZAMPILLI):
            for y in range(y0, y1):
                k = (y - 3 * f + 9 * i) % 24
                riga = m[y, x0:x1]
                if not riga.any():
                    continue
                if k < 5 or 13 <= k < 16:
                    z = np.nonzero(riga)[0]; z = z[: max(1, len(z) - 1)] if k in (0, 4) else z
                    g[y, x0 + z, :3] = CH
                elif 8 <= k < 11:
                    g[y, x0 + np.nonzero(riga)[0][-1:], :3] = SC
            cx, a = (x0 + x1) // 2, (f + 3 * i) % FONTANA_N         # l'increspatura: due trattini che si allargano
            l = 3 + a if a < 5 else 0
            for v in (-1, 1):
                for b in range(l, l + 3 if l else 0):
                    x, y = cx + v * b, y1 + (a > 2)
                    if y < h and 0 <= x < w and m[y, x]:
                        g[y, x, :3] = CH if a < 3 else (134, 158, 158)
        if f % 4 in (1, 2):                                        # lo spruzzo in cima
            z = g[:13, 84:98].copy(); g[:13, 84:98] = 0
            g[1:14, 84:98][z[..., 3] > 0] = z[z[..., 3] > 0]
        out.append(g)
    return np.concatenate(out, 1)


def luna_acqua():
    """la luna nell'acqua ferma: un disco spezzato in righe che scivolano piano, sopra e sotto trattini sempre piu' radi.
    16 fotogrammi che girano senza stacchi, tre toni"""
    w, h, n, R = LUNA_T
    out = np.zeros((h, w * n, 4), np.uint8)
    rng = np.random.default_rng(3)
    riga = [(rng.random() * 6.283, rng.random() * 6.283, rng.random(), int(rng.choice((-1, 1)))) for _ in range(h)]
    cx, cy = w / 2 - 0.5, h * 0.42
    for t in range(n):
        a = 6.28318 * t / n
        for y in range(0, h):
            k = y // 2                                             # le righe a coppie: i tratti sono alti due pixel
            f1, f2, u, verso = riga[k]
            dy = k * 2 + 0.5 - cy
            d = abs(dy) / R
            onda = math.sin(a + 0.9 * k + f1 * 0.3)
            dx = onda * min(5.0, 0.8 + 2.4 * d)
            if d < 1:                                              # il disco
                l = R * math.sqrt(1 - d * d)
                if d > 0.35 and math.sin(2.1 * k + 0.4) > 0.78:
                    continue
                tratti = [(cx + dx - l, cx + dx + l, 2 if d < 0.8 else 1)]
            else:                                                  # la scia
                lim = 3.4 if dy < 0 else 6.2
                if d > lim:
                    continue
                forza = 1 - (d - 1) / (lim - 1)
                vivo = 0.5 + 0.5 * math.sin(a * verso + f2)
                if u > 0.25 + 0.65 * forza or vivo < 0.30:
                    continue
                l = (2 + 11 * forza * (0.4 + 0.6 * math.sin(f1) ** 2)) * (0.55 + 0.45 * vivo)
                c = cx + dx + (u - 0.5) * 16 * (1.2 - forza)
                tratti = [(c - l, c + l, 1 if forza * vivo > 0.45 else 0)]
            for x0, x1, tono in tratti:
                x0, x1 = int(round(x0)), int(round(x1))
                if x1 - x0 < 2:
                    continue
                o = out[y, t * w:(t + 1) * w]
                o[max(0, x0):min(w, x1)] = (*LUNA_TONI[tono], 255)
                if tono == 2:                                      # i capi del disco un tono sotto
                    o[max(0, x0):max(0, x0) + 2] = (*LUNA_TONI[1], 255); o[min(w, x1) - 2:min(w, x1)] = (*LUNA_TONI[1], 255)
    return out


LUNA_T = (112, 190, 16, 16)                                        # larga, alta, fotogrammi, raggio della luna
LUNA_TONI = [(92, 138, 138), (166, 204, 200), (236, 246, 236)]
LUNA_QUI = (X0 - 170, VASCA[1] + 118)                              # l'angolo in alto a sinistra della sua tessera


def riflessi(M, acqua, cose, el):
    """quello che sta sulla riva, capovolto nell'acqua: la parete e le cose in piedi sul lastricato a nord ('cose': nome, x,
    y del piede). Un punto alto z sopra il lastricato si vede a piede + 2 x PARETE + z; i toni diventano quelli dell'acqua,
    piu' spenti in fondo, e le righe si spostano di un pixel qua e la'"""
    R = np.zeros((H, W, 3), int); q = np.zeros((H, W), bool)
    A = np.array(ACQUA, int)
    x0, y0, x1, y1 = VASCA
    r, b = RIENTRO, CORDOLO
    for xa, xb, ya in ((x0 + r + b, x1 - r - b, y0 + b), (x0 + b, x0 + r + b, y0 + r + b), (x1 - r - b, x1 - b, y0 + r + b)):
        yw = ya + PARETE
        for k in range(PARETE):
            l = M[yw - 1 - k, xa:xb].astype(float) @ LUM
            R[yw + k, xa:xb] = A[np.where(l > 66, 2, np.where(l > 44, 1, 0))]
            q[yw + k, xa:xb] = True
    onda = np.array([int(round(1.2 * math.sin(k * 0.55) * min(1, k / 20))) for k in range(400)])
    for nome, fx, fy in sorted(cose, key=lambda c: c[2]):
        p = np.asarray(Image.open(os.path.join(ART, el[nome]['file'])).convert('RGBA'))
        h, w = p.shape[:2]
        px, py = el[nome]['piede']
        base = fy + 2 * PARETE
        for k in range(h):
            y = base + k
            if y >= H or py - k < 0:
                continue
            fila = p[py - k]
            if k > 24 and (k * 7) % 11 < (k - 24) // 26:             # piu' in alto la figura e' piu' rotta
                continue
            for x in np.nonzero(fila[:, 3] > 127)[0]:
                X = fx - px + x + onda[k]
                if 0 <= X < W and acqua[y, X]:
                    c = fila[x, :3].astype(float); l = c @ LUM
                    if c[0] > 170 and c[0] - c[2] > 25:              # il vetro acceso di un lampione
                        R[y, X] = (232, 214, 146) if l > 205 else (176, 150, 92)
                    else:
                        t = 1 + l / 185 * (3.3 - 1.4 * k / h)
                        R[y, X] = A[int(np.clip(round(t), 0, 4))]
                    q[y, X] = True
    q &= acqua
    M[q] = R[q].astype(np.uint8)


def filo(M, acqua):
    """dove l'acqua tocca la pietra: un filo chiaro sotto la parete, scuro lungo gli altri bordi"""
    su = acqua & ~np.roll(acqua, 1, 0)
    M[su] = ACQUA[4]
    k = np.zeros((H, W), bool)
    k |= acqua & ~np.roll(acqua, 1, 1); k |= acqua & ~np.roll(acqua, -1, 1); k |= acqua & ~np.roll(acqua, -1, 0)
    k2 = np.roll(k, 1, 1) | np.roll(k, -1, 1) | np.roll(k, -1, 0)
    M[acqua & k2 & ~su] = ACQUA[0]
    M[k & ~su] = ACQUA[3]


# ---------------------------------------------------------------- le cose in piedi
def fila_balaustre(xa, xb, y, el, verso=1):
    """le balaustre dal bordo della scalinata verso il lato della mappa, l'ultima esce dal quadro"""
    out, x, i = [], xa, 0
    while (x < xb) if verso > 0 else (x > xb):
        n = 'balaustra' if i % 2 == 0 else 'balaustra_vasi'
        w = el[n]['w'] - 1
        out.append((n, x + verso * w // 2, y)); x += verso * w; i += 1
    return out


def pezzi_giardino(el):
    """(nome, x, y del piede) di tutto quello che sta in piedi"""
    xa, ya, xb, yb = VASCA
    p = fila_balaustre(SCALINI[0] - 2, -80, TERRA_T + 13, el, -1) + fila_balaustre(SCALINI[2] + 1, W + 80, TERRA_T + 13, el, 1)
    # la terrazza
    for d, n in ((150, 'vaso_alto'), (390, 'vaso_alto'), (630, 'vaso_alto'), (870, 'vaso_alto')):
        p += [(n, X0 - d, MURO + 26), (n, X0 + d, MURO + 26)]
    p += [('panchina_ferro', X0 - 210, MURO + 34), ('panchina_ferro', X0 + 450, MURO + 34), ('panchina', X0 + 210, MURO + 34),
          ('statua_donna', X0 - 510, MURO + 40), ('statua_uomo', X0 + 750, MURO + 40)]
    # ai piedi della scalinata e lungo il vialetto: due lanterne di pietra, le siepi
    p += [('lanterna_pietra', SCALINI[0] - 16, FACCIA[1] + 20), ('lanterna_pietra_2', SCALINI[2] + 16, FACCIA[1] + 20)]
    for v, n in ((-1, 6), (1, 4)):                                  # vicine: si legge una siepe sola, lunga
        p += [('siepe_quadrata', X0 + v * (3 * C + 34), VIALE[1] + 66 + i * 17) for i in range(n)]
    # contro il muro della terrazza
    p += [('rose', 62, 506), ('felce', 246, 502), ('pianta_larga_2', 500, 508), ('rose', 640, 504), ('roseto', 1296, 508), ('felce', 1450, 504),
          ('rose', 1718, 506), ('pianta_larga', 1880, 510)]
    # la piscina: l'angelo in capo, i lampioni negli angoli rientranti, i vasi
    p += [('statua_angelo', X0, ya - 6)]
    p += [('lampione_acceso', xa + 34, ya + RIENTRO - 14), ('lampione_edera', xb - 34, ya + RIENTRO - 14),
          ('lampione_edera', xa + 34, yb - 10), ('lampione_acceso', xb - 34, yb - 10)]
    p += [('vaso_alto', X0 - 236, ya - 10), ('vaso_alto', X0 + 236, ya - 10)]
    p += [('panchina', BORDO[0] + 34, ya + 206), ('panchina', BORDO[2] - 34, ya + 206), ('panchina_rotta', X0 + 250, BORDO[3] - 20),
          ('panchina_ferro', X0 - 250, BORDO[3] - 16)]
    # in fondo la fontana
    p += [('fontana', *FONTANA), ('vaso_alto', X0 - 168, PIAZZA[3] - 24), ('vaso_alto', X0 + 168, PIAZZA[3] - 24)]
    # a sinistra il gazebo fra i salici, a destra le rose attorno alla statua caduta
    p += [('salice', 150, 672), ('salice', 372, 628), ('gazebo', 214, 930), ('salice', 84, 1070), ('salice', 330, 1180), ('salice', 560, 1356),
          ('rose', 366, 800), ('pianta_larga', 96, 812), ('felce', 420, 1060), ('panchina_ferro', 214, 1010), ('rose', 128, 1290),
          ('pianta_larga_2', 700, 1330), ('statua_uomo', 420, 1330)]
    p += [('salice', 1600, 640), ('salice', 1806, 700), ('salice', 1580, 1190), ('salice', 1820, 1120), ('salice', 1400, 1360),
          ('statua_caduta', 1690, 860), ('roseto', 1610, 900), ('rose', 1778, 896), ('rose', 1700, 960), ('obelisco', 1860, 880),
          ('panchina_ferro', 1560, 800), ('pianta_larga', 1500, 1090), ('felce', 1700, 1270), ('statua_donna', 1510, 1330),
          ('pianta_larga_2', 1236, 1340), ('rose', 1690, 1360)]
    # la cancellata in fondo
    x, y = X0, H - 4
    while x > -200:
        p.append(('cancellata', x, y)); x -= el['cancellata']['w']
    x = X0 + el['cancellata']['w']
    while x < W + 200:
        p.append(('cancellata', x, y)); x += el['cancellata']['w']
    return p


def ombre(M, pezzi, el, erba_m):
    """le ombre ai piedi: sul prato i gradini di casa.py, sulle lastre un tono sotto"""
    q = [(n, x, y) for n, x, y in pezzi if not n.startswith('balaustra')]
    giu = cg.ombre_arrivo(H, W, q, el)
    out = cg._scendi(M.astype(float), giu * erba_m)
    M[:] = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    p = (giu > 0) & ~erba_m
    p[:MURO] = False; p[TERRA_T:FACCIA[1]] = False
    M[p] = scala_toni(M, 0.72)[p]


def impronte(pezzi, el, acqua, vasca_m):
    ok = np.zeros((H, W), bool)
    ok[MURO + 8:TERRA_T - 2, 30:W - 30] = True                     # la terrazza
    ok[TERRA_T - 2:FACCIA[1] + 14, SCALINI[0] + 10:SCALINI[2] - 10] = True     # la scalinata
    ok[FACCIA[1] + 12:H - 20, 40:W - 40] = True                    # il prato
    ok[MURO - 12:MURO + 8, X0 - 18:X0 + 18] = True                 # la porta
    ok &= ~ndimage.binary_dilation(vasca_m, iterations=3)
    yy, xx = np.mgrid[0:H, 0:W]
    for n, fx, fy in pezzi:
        w = el[n]['w']
        if n.startswith('balaustra'):
            continue
        rx, ry = {'salice': (14, 6), 'gazebo': (0.47 * w, 24), 'fontana': (0.49 * w, 40), 'lampione_edera': (7, 4),
                  'lampione_acceso': (7, 4), 'obelisco': (0.42 * w, 6), 'siepe_quadrata': (0.5 * w, 14)}.get(n, (0.4 * w, 7))
        if n == 'cancellata':
            ok[fy - 14:, :] = False
            continue
        dy = {'fontana': 40}.get(n, 3)
        ok &= ((xx - fx) / rx) ** 2 + ((yy - (fy - dy)) / ry) ** 2 > 1
    lab, _ = ndimage.label(ok)
    return lab == lab[MURO + 60, X0]


def main():
    a = sys.argv[1:]
    cache = None
    if '--erba' in a:
        i = a.index('--erba'); cache = a[i + 1]; del a[i:i + 2]
    prove = a[0] if a else None
    rng = np.random.default_rng(SEME)
    el = json.load(open(os.path.join(ART, 'pezzi/casa/elementi.json'), encoding='utf-8'))['elementi']
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    if cache and os.path.exists(cache):
        erba = np.load(cache)
    else:
        erba = cg._prato.prato(H, W, seme=SEME, tav=cg.PRATO_CASA, fiori=[])[0][3]
        if cache:
            np.save(cache, erba)
    erba = erba.astype(np.uint8)
    M = erba.copy()

    # -------------------------------------------------- il lastricato
    L = celle(rng)
    fatto = np.zeros((H, W), bool)
    bordo = np.ones((14, 26), bool)
    bordo[2:12, 2:24] = False
    bordo[2:4, 2:4] = bordo[2:4, 22:24] = bordo[10:12, 2:4] = bordo[10:12, 22:24] = True
    via = {(0, 0), (0, 1), (1, 0), (13, 25), (12, 25), (5, 0), (0, 21), (13, 7), (13, 8), (9, 25), (13, 17)}
    fatto |= lastrica(M, (BORDO[0], BORDO[1], bordo), rng, L, via, 0.35)
    fatto |= lastrica(M, (VIALE[0], VIALE[1], np.ones((4, 6), bool)), rng, L, {(1, 0), (3, 5)}, 0.4)
    fatto |= lastrica(M, (VIALE_2[0], VIALE_2[1], np.ones((2, 6), bool)), rng, L, {(1, 5)}, 0.4)
    pz = np.ones((5, 10), bool); pz[0, 0] = pz[0, 9] = pz[4, 0] = pz[4, 9] = False
    fatto |= lastrica(M, (PIAZZA[0], PIAZZA[1], pz), rng, L, {(3, 0), (1, 9)}, 0.4)
    for x, y in PASSI:                                              # i passi di pietra verso il gazebo e verso le rose
        q = L[int(rng.integers(0, len(L)))]
        M[y:y + C, x:x + C] = q; fatto[y:y + C, x:x + C] = True
    resta = bordi_erba(M, fatto, erba, rng)
    giunti(M, resta, erba, range(BORDO[0] % C, W, C), range(BORDO[1], H, C), rng)
    fatto2 = riempi(M, 0, MURO, W, TERRA_T, rng, L)
    giunti(M, fatto2, erba, range((X0 - C // 2) % C, W, C), range(MURO, TERRA_T, C), rng)
    facciata(M, rng)
    terrazza(M, rng)
    acqua, vasca_m = vasca(M, rng)
    pezzi = pezzi_giardino(el)
    erba_m = np.zeros((H, W), bool)
    for c in cg.RAMPA_CASA.astype(int):
        erba_m |= np.all(M.astype(int) == c, -1)
    ombre(M, pezzi, el, erba_m)
    riflessi(M, acqua, [c for c in pezzi if BORDO[1] < c[2] < VASCA[1] + RIENTRO], el)
    filo(M, acqua)
    scrivi(M, pezzi, el, acqua, vasca_m, erba_m, prove)


PASSI = [(BORDO[0] - 54, 850), (BORDO[0] - 104, 862), (BORDO[0] - 152, 856), (BORDO[2] + 14, 912), (BORDO[2] + 62, 900), (BORDO[2] + 112, 908)]


def riempi(M, x0, y0, x1, y1, rng, L):
    """una striscia di lastre larga quanto la mappa, con una lastra a cavallo dell'asse"""
    fatto = np.zeros(M.shape[:2], bool)
    for y in range(y0, y1, C):
        for x in range(X0 - C // 2 - ((X0 - x0) // C + 1) * C, x1, C):
            q = L[int(rng.integers(14, len(L)) if rng.random() < 0.22 else rng.integers(0, 14))]
            if rng.random() < 0.5:
                q = q[:, ::-1]
            a, b = max(x0, x), min(x1, x + C)
            if a < b:
                M[y:y + C, a:b] = q[:, a - x:b - x]; fatto[y:y + C, a:b] = True
    return fatto


USCITE = {'casa': {'rett': [X0 - 18, MURO - 12, X0 + 18, MURO], 'entrata': [X0, MURO + 30], 'verso': [0, 1]}}
NOTA = 'Scritto da strumenti/livelli/casa_giardino.py: non toccare a mano.'
GALLEGGIA = [('ninfee_1', 150, 214), ('ninfee_2', 356, 262), ('ninfee_3', 640, 128), ('ninfee_4', 722, 236), ('ninfea_5', 560, 300),
             ('ninfee_2', 88, 178), ('ninfea_5', 300, 316), ('ninfee_3', 470, 330)]


def scrivi(M, pezzi, el, acqua, vasca_m, erba_m, prove):
    import cantina_pezzi as cp
    P = ninfee()
    vecchie, cp.CRESTE = cp.CRESTE, CRESTE
    P['onde_acqua'] = cp.onde_vino()
    cp.CRESTE = vecchie
    P['luna_acqua'] = luna_acqua()
    P['fontana_acqua'] = fontana()
    a = carica('lanterna_muro_accesa')
    P['lanterna_muro_specchio'] = a[:, ::-1]
    for n, q in P.items():
        Image.fromarray(q).save(os.path.join(ART, CART, n + '.png'))
    M = ci.riduci_colori(M)
    Image.fromarray(M).save(os.path.join(ART, ZONA + '.png'))
    ok = impronte(pezzi, el, acqua, vasca_m)
    for nome, m in (('_passi', ok), ('_prato', erba_m)):
        im = np.zeros((H, W, 4), np.uint8); im[m] = 255
        Image.fromarray(im).save(os.path.join(ART, ZONA + nome + '.png'))
    with open(os.path.join(ART, ZONA + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    elenco = [[el[n]['file'], int(x), int(y), el[n]['piede'][0], el[n]['piede'][1]] for n, x, y in pezzi]
    # le lanterne ai lati della porta: appese al muro (il piede per terra, il disegno 58 pixel piu' su)
    for n, x in (('pezzi/casa/lanterna_muro_accesa.png', X0 + 128), (CART + 'lanterna_muro_specchio.png', X0 - 128)):
        elenco.append([n, x, MURO + 4, 25, 62 + 62])
    elenco.sort(key=lambda t: t[2])
    with open(os.path.join(ART, ZONA + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': elenco}, f)
    x0, y0, x1, y1 = VASCA
    r, b = RIENTRO, CORDOLO
    giu = b + PARETE
    onde = cp.ONDE
    meta = {'_nota': NOTA, 'nome': 'Il giardino con la piscina', 'mappa': ZONA + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': ZONA + '_pezzi.json', 'passi': ZONA + '_passi.png', 'prato': ZONA + '_prato.png', 'fiori': ZONA + '_fiori.json',
            'limiti': [0, 0, W, H], 'partenza': [X0, MURO + 40], 'verso': [0, 1], 'nuvole': False,
            'animati': {'pezzi/casa/fontana.png': {'file': CART + 'fontana_acqua.png', 'n': FONTANA_N, 'ms': 80}},
            'aperto': [[x0, y0, x1, y1]],                          # la piscina conta come spazio aperto (notte.py)
            'luna_acqua': [LUNA_QUI[0] + LUNA_T[0] // 2, LUNA_QUI[1] + int(LUNA_T[1] * 0.42)],
            'vino': {'file': CART + 'onde_acqua.png', 'w': onde[0], 'h': onde[1], 'n': onde[2], 'ms': 270,
                     'rett': [[x0 + r + b, y0 + giu, x1 - r - b, y1 - b], [x0 + b, y0 + r + giu, x0 + r + b, y1 - r - b],
                              [x1 - r - b, y0 + r + giu, x1 - b, y1 - r - b]],
                     'galleggia': [[CART + n + '.png', x0 + x, y0 + y] for n, x, y in GALLEGGIA],
                     'sotto': '#0e1c20', 'tinta': 'rgba(34, 70, 80, 0.42)', 'riva': 2 * PARETE,
                     'luna': {'file': CART + 'luna_acqua.png', 'x': LUNA_QUI[0], 'y': LUNA_QUI[1], 'w': LUNA_T[0], 'n': LUNA_T[2], 'ms': 190}},
            'stanze': [{'nome': 'Il giardino con la piscina', 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, ZONA + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        s = Image.fromarray(M).convert('RGBA')
        for n, x, y in GALLEGGIA:
            q = Image.fromarray(P[n]); s.alpha_composite(q, (x0 + x, y0 + y))
        s.alpha_composite(Image.fromarray(P['luna_acqua'][:, :LUNA_T[0]].copy()), LUNA_QUI)
        for t in elenco:
            q = Image.open(os.path.join(ART, t[0])).convert('RGBA')
            z = Image.new('RGBA', (W, H)); z.paste(q, (int(t[1] - t[3]), int(t[2] - t[4]))); s.alpha_composite(z)
        s.convert('RGB').save(os.path.join(prove, ZONA + '.png'))
        v = np.asarray(s.convert('RGB')).copy(); v[~ok] = (v[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, ZONA + '_passi.png'))
    print(ZONA, (W, H), len(elenco), 'pezzi, passi', int(ok.sum()), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)))


if __name__ == '__main__':
    main()
