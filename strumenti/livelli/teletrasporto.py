"""La sala teletrasporto (base_proiezione) spenta e accesa (Bru, dicembre 2026: "dobbiamo animare anche la sala
teletrasporto ora ha quel bagliore sulla piattaforma dobbiamo fare che parte spenta, interagendo col computer puoi
attivarla, se attiva emette quel bagliore animato, il computer con il quale si puo' interagire deve anche essere animato
lo schermo tipo brilla ... quando la tv e' accesa").

Uso: /usr/bin/python3 -I strumenti/livelli/teletrasporto.py [anteprime]   (dalle mappe, pochi secondi)

Il disegno ha la piattaforma accesa: resta in base_proiezione_accesa.png (la prima volta e' la mappa com'era; se
base.py riscrive la mappa dal disegno, questa la riprende). La mappa base_proiezione.png diventa la sala spenta:
  - la colonna di luce sopra la piattaforma via: sotto c'e' il pavimento col riflesso della porta, preso
    dall'infermeria (stessa porta allo stesso posto, stesso pavimento), coi colori della sala;
  - il disco della piattaforma spento: acciaio scuro a toni piatti, gli anelli incisi dove da accesa ci sono gli anelli
    di luce, l'ombra del bordo in alto;
  - l'oro dell'anello e degli artigli senza la luce (la rampa dell'oro dei muri), l'acciaio senza il riflesso crema.
Da accesa (pezzi/base/proiezione/): `disco_accensione.png` (dalla spenta al disegno: l'oro, poi il disco dal centro in
fuori) e `disco_giro.png` (il disco come nel disegno, con un anello di luce che si allarga dal centro, a gradini);
`colonna_*.png` la luce della colonna da sola (si somma con `screen`, sopra Lei: Lei dietro la piattaforma ci passa
dentro): gli anelli che salgono dal disco verso la porta e si spengono in alto, le scintille, l'alone. Il computer in
alto a sinistra: `schermo_giro.png`, lo schermo acceso che brilla (il chiaro che passa in diagonale e il guizzo).
Scrive art/livelli/teletrasporto.json; costruisci.py lo mette nella pagina, modello.html accende la piattaforma con
Invio/Spazio (o il tasto Usa sul telefono) davanti al computer e la spegne di nuovo allo stesso modo.
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = os.path.join(ART, 'pezzi', 'base', 'proiezione')
MAPPA = os.path.join(ART, 'base_proiezione.png')
ACCESA = os.path.join(ART, 'base_proiezione_accesa.png')
INFERMERIA = os.path.join(ART, 'base_infermeria.png')

PIATTAFORMA = (430, 255, 916, 566)          # il riquadro della piattaforma con gli artigli
CENTRO = (671.5, 416.5)                     # il centro del disco
COLONNA = (598, 191, 751)                   # la colonna di luce: x da, y in cima (sotto la soglia), x a
# il bordo alto della cornice della piattaforma, colonna per colonna (misurato: sopra c'e' la colonna di luce)
BORDO = [(598, 327), (606, 326), (612, 324), (618, 319), (636, 320), (660, 319), (684, 319), (708, 320),
         (726, 319), (732, 324), (740, 326), (751, 328)]
DISCO_SPENTO = [(87, 92, 93), (100, 107, 109), (112, 119, 127), (121, 127, 127)]   # scuro, base, chiaro, luce
ANELLI_INCISI = [0.30, 0.50, 0.70, 0.90]    # dove, da accesa, ci sono gli anelli di luce (raggio del disco = 1)
ORO_SPENTO = [(140, 116, 72), (168, 150, 107), (185, 158, 98), (203, 176, 111), (219, 184, 108)]
ARTIGLI_DAVANTI = [((560, 465), (500, 420, 605, 562)), ((786, 465), (740, 420, 850, 562))]   # seme, riquadro


def luce(m):
    return 0.3 * m[..., 0] + 0.59 * m[..., 1] + 0.11 * m[..., 2]


def bordo_alto(x):
    xs, ys = zip(*BORDO)
    return int(round(np.interp(x, xs, ys)))


def maschere(L):
    """il disco, l'oro della piattaforma, la colonna, l'acciaio tinto di crema"""
    H, W = L.shape[:2]
    r, g, b = (L[..., i].astype(int) for i in range(3))
    lu = luce(L.astype(float))
    oro = (r - b > 40) & (r > 120)
    crema = (r - b > 8) & (lu >= 170) & ~oro
    lab, _ = nd.label(crema)
    disco = nd.binary_fill_holes(lab == lab[int(CENTRO[1]), int(CENTRO[0])])
    # il bordo chiaro attorno agli artigli davanti e sotto l'oro: il disco anche li', fino al filo scuro
    chiaro = (lu >= 150) & ~oro
    for _ in range(2):
        disco |= nd.binary_dilation(disco) & chiaro
    rho, _ = ellisse(disco)
    disco &= rho <= 1.0
    box = np.zeros((H, W), bool)
    x0, y0, x1, y1 = PIATTAFORMA
    box[y0:y1, x0:x1] = True
    colonna = np.zeros((H, W), bool)
    cx0, cy0, cx1 = COLONNA
    for x in range(cx0, cx1):
        colonna[cy0:bordo_alto(x), x] = True
    oro &= box & ~colonna
    # l'oro vero: l'anello attorno al disco e le facce degli artigli (pezzi grandi); i puntini d'oro sulla cornice sono
    # l'acciaio tinto dalla luce
    rho, _ = ellisse(disco)
    lab, n = nd.label(oro)
    grandi = np.zeros(n + 1, bool)
    grandi[1:] = nd.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1)) >= 60
    # l'anello: tutta la fascia fra il disco e la cornice che ha colore (anche il crema della luce che ci cade sopra),
    # tranne gli artigli davanti (dentro il loro filo scuro); in alto, dove la luce cancella il filo fra l'anello e la
    # cornice, il bordo dell'anello e' la mediana delle colonne vicine (niente denti)
    anello = box & ~colonna & ~disco & (rho >= 0.97) & (rho <= 1.21) & (r - b > 12)
    # gli artigli davanti (il loro braccio, dentro il filo scuro: luce >= 100 dal seme) coprono l'anello: fuori
    # dall'anello; poi via i ritagli piccoli
    for (sx, sy), (bx0, by0, bx1, by1) in ARTIGLI_DAVANTI:
        ok = np.zeros((H, W), bool)
        ok[by0:by1, bx0:bx1] = lu[by0:by1, bx0:bx1] >= 100
        lab_c, _ = nd.label(ok)
        anello &= lab_c != lab_c[sy, sx]
    lab_a, n_a = nd.label(anello)
    if n_a:
        dim = nd.sum(np.ones_like(lab_a), lab_a, index=np.arange(1, n_a + 1))
        anello = np.isin(lab_a, 1 + np.nonzero(dim >= 30)[0])
    cy = int(CENTRO[1])
    xs = np.nonzero(anello[:cy].any(0))[0]
    cima = np.full(W, -1)
    for x in xs:
        cima[x] = np.nonzero(anello[:cy, x])[0].min()
    # il bordo in alto come una curva liscia: una parabola sulle cime delle colonne (dove la luce non le ha mangiate)
    usa = xs[(xs > xs.min() + 8) & (xs < xs.max() - 8)]
    coef = np.polyfit(usa - CENTRO[0], cima[usa], 2)
    liscia = np.full(W, -1)
    liscia[xs] = np.round(np.polyval(coef, xs - CENTRO[0])).astype(int)
    liscia[xs] = np.maximum(liscia[xs], cima[xs] - 2)          # verso i lati la cornice scende: non salire troppo
    for x in xs:
        if liscia[x] < 0: continue
        sopra = anello[:cy, x].copy()
        anello[:liscia[x], x] = False
        anello[liscia[x]:cy, x] |= ~disco[liscia[x]:cy, x] & (rho[liscia[x]:cy, x] >= 0.97) & ~colonna[liscia[x]:cy, x]
    oro = anello | (oro & grandi[lab] & (rho > 1.30))
    acciaio = box & ~disco & ~oro & ~colonna & (lu >= 70)
    return disco, oro, colonna, acciaio


def ellisse(disco):
    """il disco come ellisse: per ogni pixel il raggio (1 al bordo), dal centro"""
    ys, xs = np.nonzero(disco)
    cx, cy = CENTRO
    rx, ry = max(cx - xs.min(), xs.max() - cx) + 0.5, max(cy - ys.min(), ys.max() - cy) + 0.5
    H, W = disco.shape
    yy, xx = np.mgrid[0:H, 0:W]
    return np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2), (rx, ry)


def tavolozza_pavimento(L, escludi):
    """i colori del pavimento della sala (scuri), per riportarci quelli dell'infermeria"""
    lu = luce(L.astype(float))
    sel = (lu < 120) & ~escludi
    return np.unique(L[sel].reshape(-1, 3), axis=0).astype(int)


def vicino(cols, tav):
    d = ((cols[:, None, :].astype(int) - tav[None, :, :]) ** 2 * np.array([3, 4, 2])).sum(2)
    return tav[d.argmin(1)]


def spenta(L, I):
    disco, oro, colonna, acciaio = maschere(L)
    O = L.copy()
    # la colonna: il pavimento dell'infermeria coi colori della sala
    tav = tavolozza_pavimento(L, colonna | disco | oro | acciaio)
    ys, xs = np.nonzero(colonna)
    O[ys, xs] = vicino(I[ys, xs], tav)
    # il disco spento: acciaio scuro, piu' chiaro in alto a sinistra (la luce della sala), gli anelli incisi, l'ombra
    # del bordo in alto
    rho, (rx, ry) = ellisse(disco)
    H, W = disco.shape
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy = CENTRO
    u, v = (xx - cx) / rx, (yy - cy) / ry
    tono = np.full((H, W), 1)
    tono[(u + v < -0.55) & (rho > 0.55)] = 2                   # la fascia chiara in alto a sinistra
    tono[(u + v > 0.75) & (rho > 0.7)] = 0                    # e quella scura in basso a destra
    for a in ANELLI_INCISI:                                    # gli anelli incisi: una riga scura, sotto una chiara
        d = rho - a
        tono[(d >= -0.012) & (d < 0.012)] = 0
        tono[(d >= 0.012) & (d < 0.03) & (v > 0)] = 2
    alto = disco & ~nd.binary_erosion(disco, iterations=1, structure=np.array([[0, 1, 0], [0, 1, 0], [0, 0, 0]]))
    tono[alto] = 0                                             # l'ombra dell'oro sul bordo in alto
    O[disco] = np.array(DISCO_SPENTO)[tono[disco]]
    # l'oro senza luce: per luminosita' sulla rampa dell'oro dei muri
    lu = luce(L.astype(float))
    passi = np.digitize(lu[oro], [130, 175, 205, 235])
    O[oro] = np.array(ORO_SPENTO)[passi]
    # l'acciaio tinto di crema dalla luce: il grigio neutro piu' vicino della stessa luminosita'
    r, g, b = (L[..., i].astype(int) for i in range(3))
    neutri = acciaio & (np.abs(r - b) <= 6)
    grigi = np.unique(L[neutri].reshape(-1, 3), axis=0).astype(int)
    tinti = acciaio & ((r - b > 6) | ((r - b > 40) & (r > 120)))
    if tinti.any():
        lg = luce(grigi.astype(float))
        ty, tx = np.nonzero(tinti)
        O[ty, tx] = grigi[np.abs(lu[ty, tx][:, None] - lg[None, :]).argmin(1)]
    # i puntini soli (un colore che non ha uguali fra gli 8 vicini) nella parte cambiata: il colore piu' comune attorno
    cambiato = (O != L).any(2)
    O = pulisci(O, nd.binary_dilation(cambiato, iterations=1))
    return O, (disco, oro, colonna, acciaio)


def pulisci(O, dove):
    O = O.copy()
    H, W = O.shape[:2]
    chiave = O[..., 0].astype(np.int64) * 65536 + O[..., 1].astype(np.int64) * 256 + O[..., 2]
    ys, xs = np.nonzero(dove)
    for y, x in zip(ys, xs):
        if y == 0 or x == 0 or y == H - 1 or x == W - 1: continue
        intorno = chiave[y - 1:y + 2, x - 1:x + 2].ravel()
        vicini = np.delete(intorno, 4)
        if (vicini == chiave[y, x]).sum() == 0:
            v, c = np.unique(vicini, return_counts=True)
            k = v[c.argmax()]
            O[y, x] = (k // 65536, (k // 256) % 256, k % 256)
    return O


# ---------------------------------------------------------------- i fotogrammi
CREMA_MS, GIRO_N, GIRO_MS = 60, 16, 90          # l'accensione (12 fotogrammi da 60 ms), il giro del disco
ACC_N = 12
COL_N, COL_MS = 30, 50                          # il giro della colonna: 30 fotogrammi, gli anelli salgono di 1 px
CONSOLI = [(130, 225, 225, 335), (90, 340, 185, 450), (80, 555, 160, 670), (1120, 245, 1230, 355),
           (1160, 340, 1255, 475), (1185, 550, 1265, 670)]      # i sei computer: si accendono con tutto il resto
SCH_N, SCH_MS = 8, 110
# l'ologramma: la mappa stellare del gioco (Proiezione.gd, i quattro inchiostri di data/stile.json) che esce dal
# cilindro sulla parete in fondo a sinistra
CILINDRO = [246, 218, 338, 262]                 # davanti al cilindro (i piedi di Lei): li' Invio accende tutto
OLO = (246, 82, 336, 184)                       # il riquadro dell'ologramma
LENTE_C, PIANO_C = (290, 171), (291, 121)       # la lente in cima al cilindro, il centro della mappa
OLO_AP_N, OLO_AP_MS, OLO_N, OLO_MS = 12, 50, 24, 80
INCH, INCH_S, CARTA, CARTA_L, SEGN, SEGN_S = (74, 122, 168), (48, 82, 120), (239, 216, 178), (252, 244, 224), \
    (242, 154, 46), (196, 104, 32)
LENTE = (268, 160, 312, 182)                    # da spento la lente pulsa (si puo' usare)
LENTE_N, LENTE_MS = 4, 260


def ologramma(k, fase):
    """un fotogramma dell'ologramma (RGBA, nel riquadro OLO): fase 'apre' (k da 0 a OLO_AP_N - 1) o 'giro'"""
    x0, y0, x1, y1 = OLO
    W, H = x1 - x0, y1 - y0
    f = np.zeros((H, W, 4), np.uint8)
    lx, ly = LENTE_C[0] - x0, LENTE_C[1] - y0
    px, py = PIANO_C[0] - x0, PIANO_C[1] - y0
    RX, RY = 34.0, 10.0
    def metti(x, y, c, a=255):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            if a == 255 or f[y, x, 3] == 0:
                f[y, x, :3] = c; f[y, x, 3] = a
    # i tempi dell'apertura: la lente, il fascio che sale, la mappa che si apre, i pianeti
    if fase == 'apre':
        alto = ly - (ly - py) * min(1.0, max(0.0, (k - 0) / 3.0))
        scala = min(1.0, max(0.0, (k - 3) / 5.0))
        pianeti = 0.0 if k < 9 else (0.5 if k == 9 else 1.0)
        piccoli = k >= 10
        g = 0
    else:
        alto, scala, pianeti, piccoli, g = py, 1.0, 1.0, True, k
    # il fascio: dalla lente in su, piu' largo in alto, a due gradini di trasparenza
    for y in range(int(round(alto)), ly + 1):
        t = (ly - y) / max(1.0, ly - py)
        mezzo = 7 + (RX * max(scala, 0.15) - 7) * t
        for x in range(int(lx - mezzo), int(lx + mezzo) + 1):
            d = abs(x - lx) / max(1.0, mezzo)
            metti(x, y, (120, 170, 214), 92 if d < 0.55 else 46)
    if fase == 'apre' and k <= 1:                   # il lampo della lente
        for y in range(ly - 4, ly + 5):
            for x in range(lx - 11, lx + 12):
                if ((x - lx) / 11.0) ** 2 + ((y - ly) / 4.0) ** 2 <= 1:
                    metti(x, y, CARTA_L if k == 0 else CARTA)
    if scala <= 0:
        return f
    rx, ry = RX * scala, RY * scala
    D = (6 + round(np.sin(2 * np.pi * g / OLO_N))) * scala      # il pozzo del Carnivalz, respira di un pixel
    def piano(u, v):
        h = D * np.exp(-(u * u + v * v) / 0.18)
        return px + u * rx, py + v * ry + h
    # la griglia: righe e colonne sul piano, piegate nel pozzo, dentro il cerchio
    passi = np.linspace(-1, 1, 241)
    for q in (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75):       # le linee verso di noi
        for t in passi:
            if q * q + t * t <= 1:
                metti(*piano(q, t), INCH)
    for q in (-0.66, -0.33, 0.0, 0.33, 0.66):                 # e quelle di traverso (poche: il piano e' basso)
        for t in passi:
            if q * q + t * t <= 1:
                metti(*piano(t, q), INCH)
    for a in np.linspace(0, 2 * np.pi, 360, endpoint=False):     # il bordo del piano, piu' scuro
        x, y = piano(np.cos(a), np.sin(a))
        metti(x, y, INCH_S)
    # i pianeti piccoli che girano (le risorse), dietro o davanti al Carnivalz secondo dove sono sul piano
    orbite = [(0.48, 2, 0.0, 2.0), (0.72, 1, 2.1, 1.0), (0.9, 1, 4.2, -1.0)]
    def piccolo(r, raggio, fase0, giri):
        a = fase0 + giri * 2 * np.pi * g / OLO_N
        u, v = r * np.cos(a), r * np.sin(a)
        x, y = piano(u, v)
        y -= 2
        for yy in range(-raggio, raggio + 1):
            for xx in range(-raggio, raggio + 1):
                if xx * xx + yy * yy <= raggio * raggio + 0.5:
                    c = CARTA_L if (xx + yy) < 0 else (CARTA if (xx + yy) == 0 else INCH_S)
                    metti(x + xx, y + yy, c)
        return v
    davanti = []
    if piccoli:
        for o in orbite:
            a = o[2] + o[3] * 2 * np.pi * g / OLO_N
            if np.sin(a) < 0: piccolo(*o)
            else: davanti.append(o)
    # il Carnivalz: una sfera arancio (il segnale) a tre toni, la luce in alto a sinistra, l'anello attorno
    if pianeti > 0:
        cx, cy = px, py - 15
        R = 6 * pianeti
        def anello(dietro):
            for a in np.linspace(0, 2 * np.pi, 120, endpoint=False):
                if (np.sin(a) < 0) != dietro: continue
                metti(cx + 11 * pianeti * np.cos(a), cy + 1 + 3 * pianeti * np.sin(a), CARTA)
        anello(True)
        for yy in range(-7, 8):
            for xx in range(-7, 8):
                d2 = xx * xx + yy * yy
                if d2 <= R * R:
                    luce_ = -(xx + yy) / (R * 1.41)
                    c = CARTA_L if luce_ > 0.45 else (SEGN if luce_ > -0.35 else SEGN_S)
                    if d2 > (R - 1) ** 2 and luce_ <= 0.45: c = SEGN_S
                    metti(cx + xx, cy + yy, c)
        if fase == 'giro' and g % 6 == 0:          # il luccichio
            metti(cx - 3, cy - 4, (255, 255, 255))
        anello(False)
    for o in davanti:
        piccolo(*o)
    if fase == 'giro':
        # la riga di scansione che scende (meta' giro), e un guizzo
        if g < OLO_N // 2:
            ys = int(py - 24 + (g / (OLO_N / 2)) * 38)
            if 0 <= ys < H:
                riga = f[ys, :, 3] == 255
                f[ys, riga, :3] = CARTA_L
        if g == 17:
            f[:py - 6] = np.roll(f[:py - 6], 1, axis=1)
    return f


def lente_fotogrammi(L):
    """da spento la lente del cilindro pulsa: i suoi chiari un tono piu' su, due, uno"""
    x0, y0, x1, y1 = LENTE
    m = L[y0:y1, x0:x1].copy()
    lu = luce(m.astype(float))
    cx, cy = LENTE_C[0] - x0, LENTE_C[1] - y0
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    dentro = (((xx - cx) / 17.0) ** 2 + ((yy - cy) / 6.0) ** 2 <= 1) & (lu > 170)
    fot = []
    for k in range(LENTE_N):
        f = np.dstack([m, np.full(m.shape[:2], 255, np.uint8)])
        passo = (0, 1, 2, 1)[k]
        if passo:
            c = f[..., :3].astype(int)
            c[dentro] = np.minimum(255, c[dentro] + (14 * passo, 13 * passo, 10 * passo))
            f[..., :3] = c.astype(np.uint8)
        fot.append(f)
    return (x0, y0), fot


def rampa_crema(L, disco):
    """i toni del disco acceso, dal piu' scuro al piu' chiaro"""
    cols, cnt = np.unique(L[disco].reshape(-1, 3), axis=0, return_counts=True)
    r, g, b = cols[:, 0].astype(int), cols[:, 1].astype(int), cols[:, 2].astype(int)
    cols = cols[(cnt >= 50) & (r - b >= 8) & (np.abs(r - g) <= 6)]
    return cols[np.argsort(luce(cols.astype(float)))]


def schiarisci(cols, rampa, passi=1):
    """ogni colore della rampa di passi toni piu' chiaro (i colori fuori rampa restano)"""
    chiave = lambda c: (c[..., 0].astype(np.int64) << 16) | (c[..., 1].astype(np.int64) << 8) | c[..., 2]
    kr = chiave(rampa)
    k = chiave(cols)
    i = np.searchsorted(np.sort(kr), k)
    ordine = np.argsort(kr)
    pos = {int(kr[j]): n for n, j in enumerate(range(len(kr)))}
    out = cols.copy()
    lr = luce(rampa.astype(float))
    for n, kk in enumerate(k):
        if int(kk) in pos:
            out[n] = rampa[min(len(rampa) - 1, pos[int(kk)] + passi)]
        else:                       # un colore fuori rampa: il tono di rampa con la luce piu' vicina, poi su
            j = int(np.abs(lr - luce(cols[n:n + 1].astype(float))[0]).argmin())
            out[n] = rampa[min(len(rampa) - 1, j + passi)]
    return out


def disco_fotogrammi(L, O, mas):
    """la regione della piattaforma (dove spenta e accesa sono diverse): accensione e giro"""
    disco, oro, colonna, acciaio = mas
    diverso = (O != L).any(2) & ~colonna
    ys, xs = np.nonzero(diverso)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    rho, _ = ellisse(disco)
    rampa = rampa_crema(L, disco)
    r_ = lambda a: a[y0:y1, x0:x1]
    accensione = []
    for k in range(ACC_N):
        f = O.copy()
        if k >= 1:                                        # l'oro e l'acciaio si accendono subito, in due passi
            parte = diverso & ~disco
            if k == 1:
                f[parte] = ((O[parte].astype(int) + L[parte].astype(int)) // 2)
            else:
                f[parte] = L[parte]
        if k >= 3:                                        # il disco dal centro in fuori, col fronte piu' chiaro
            raggio = min(1.0, (k - 2) / 7.0)
            dentro = disco & (rho <= raggio)
            f[dentro] = L[dentro]
            fronte = disco & (rho > raggio - 0.07) & (rho <= raggio)
            if raggio < 1.0:
                f[fronte] = schiarisci(L[fronte], rampa, 2)
        if k == ACC_N - 2:                                # il lampo quando e' tutto acceso
            f[disco] = schiarisci(L[disco], rampa, 1)
        accensione.append(r_(f).copy())
    giro = []
    for k in range(GIRO_N):
        f = L.copy()
        raggio = k / GIRO_N * 1.1                        # un anello di luce che si allarga dal centro
        anello = disco & (np.abs(rho - raggio) < 0.035)
        f[anello] = schiarisci(L[anello], rampa, 2)
        alone = disco & (np.abs(rho - raggio) >= 0.035) & (np.abs(rho - raggio) < 0.08)
        f[alone] = schiarisci(L[alone], rampa, 1)
        giro.append(r_(f).copy())
    return (int(x0), int(y0)), accensione, giro


def schermo_luce(L, O):
    """la luce della colonna da sola (L = O schiarito con screen): b = 1 - (1 - L) / (1 - O)"""
    l = L.astype(float) / 255
    o = O.astype(float) / 255
    b = 1 - (1 - l) / np.maximum(1e-3, 1 - o)
    return np.clip(b, 0, 1)


def colonna_fotogrammi(L, O, mas):
    """la luce della colonna, da sommare con screen: l'alone (dal disegno, a tre gradini) e gli anelli che salgono"""
    disco, oro, colonna, acciaio = mas
    ys, xs = np.nonzero(colonna)
    x0, y0, x1, y1 = xs.min() - 2, ys.min(), xs.max() + 3, ys.max() + 8
    H, W = L.shape[:2]
    cx = 677
    basso, alto = 318, 196                     # dove nasce un anello (sul disco) e dove si spegne (sotto la porta)
    # l'alone: la colonna di luce larga quanto gli anelli, piu' forte vicino al disco; a gradini in altezza e ai lati
    yy0, xx0 = np.mgrid[0:H, 0:W]
    lato = np.abs(xx0 - cx) / 60.0
    su0 = np.clip((basso - yy0) / (basso - alto), 0, 1) + 0.35 * lato ** 2    # i gradini curvi: piu' alti in mezzo
    forza0 = np.where(su0 < 0.3, 3, np.where(su0 < 0.62, 2, np.where(su0 < 0.9, 1, 0)))
    forza0 = forza0 - (lato > 0.82).astype(int) - (lato > 0.94).astype(int)
    forza0[(lato > 1.0) | ~colonna] = 0
    toni = np.array([[0, 0, 0], [0.09, 0.09, 0.06], [0.17, 0.17, 0.12], [0.27, 0.26, 0.18]])
    alone_q = toni[np.clip(forza0, 0, 3)]
    corsa = basso - alto
    P = COL_N                                  # distanza fra due anelli = i fotogrammi del giro (1 px a fotogramma)
    rng = np.random.default_rng(7)
    scintille = [(int(rng.integers(cx - 52, cx + 52)), int(rng.integers(0, corsa)), int(rng.integers(0, 4))) for _ in range(16)]
    giro = []
    yy, xx = np.mgrid[0:H, 0:W]
    for k in range(COL_N):
        f = alone_q.copy()
        for i in range(corsa // P + 1):
            cy = basso - ((k + i * P) % (corsa + 1))
            su = (basso - cy) / corsa                       # 0 in basso, 1 in alto
            forza = 1.0 if su < 0.75 else (0.66 if su < 0.88 else 0.33)
            if su < 0.06: forza = 0.5
            rx, ry = 57, 15
            d = np.abs(np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) - 1)
            anello = (d < 0.035) & colonna
            davanti = anello & (yy >= cy)                    # l'arco davanti piu' chiaro di quello dietro
            dietro = anello & (yy < cy)
            f[davanti] = np.maximum(f[davanti], np.array([0.78, 0.76, 0.55]) * forza)
            f[dietro] = np.maximum(f[dietro], np.array([0.45, 0.44, 0.30]) * forza)
            # i punti piu' chiari dell'anello: a sinistra e a destra davanti, e in mezzo davanti
            for ang in (0.25, 0.5, 0.75, 1.9, 2.6):
                px, py = int(round(cx + rx * np.cos(ang))), int(round(cy + ry * np.sin(ang)))
                if colonna[py, px]:
                    f[py, px] = np.maximum(f[py, px], np.array([1.0, 0.98, 0.8]) * forza)
        for sx, sy, fase in scintille:              # le scintille salgono di 2 px a fotogramma e brillano a turno
            y = basso - ((sy + 2 * k * corsa // (2 * P) * 2) % corsa) if False else basso - ((sy + 4 * k) % corsa)
            if (k + fase) % 4 == 0 or not colonna[y, sx]: continue
            c = np.array([0.95, 0.93, 0.75]) if (k + fase) % 4 == 1 else np.array([0.55, 0.54, 0.40])
            f[y, sx] = np.maximum(f[y, sx], c)
        giro.append(f[y0:y1, x0:x1].copy())
    # l'accensione: l'alone e gli anelli del primo giro salgono dal disco (il fronte da basso ad alto)
    accensione = []
    for k in range(ACC_N):
        f = np.zeros_like(giro[0])
        if k >= 6:
            fronte = basso - (k - 5) / (ACC_N - 6) * (basso - alto + 6)
            sotto = (np.arange(y0, y1)[:, None] >= fronte)
            f = giro[0] * sotto[..., None]
        accensione.append(f)
    a8 = lambda f: (np.clip(f, 0, 1) * 255).round().astype(np.uint8)
    return (int(x0), int(y0)), [a8(f) for f in accensione], [a8(f) for f in giro]


def schermo_fotogrammi(L, box):
    """lo schermo di un computer acceso che brilla: il vetro scuro diventa chiaro, il chiaro che passa in diagonale e
    il guizzo (come una tv accesa); l'ultimo fotogramma e' il lampo quando si accende"""
    x0, y0, x1, y1 = box
    m = L[y0:y1, x0:x1].astype(int)
    r, g, b = m[..., 0], m[..., 1], m[..., 2]
    lu = luce(m.astype(float))
    vetro = (lu < 85) & (b >= r) & (lu > 25)
    lab, n = nd.label(vetro)
    dim = nd.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
    # gli schermi: i vetri scuri chiusi dalla cornice del computer (non toccano il bordo del riquadro: il pavimento si')
    bordo_r = np.zeros_like(vetro); bordo_r[0, :] = bordo_r[-1, :] = bordo_r[:, 0] = bordo_r[:, -1] = True
    toccano = set(np.unique(lab[bordo_r & vetro]).tolist())
    buoni = [i for i in range(1, n + 1) if dim[i - 1] >= 60 and i not in toccano]
    schermi = np.isin(lab, buoni)
    lab2, n2 = nd.label(schermi)
    BASE, CHIARO, ORLO, BRILLO, SCURO = (104, 145, 157), (140, 182, 194), (175, 221, 229), (240, 250, 252), (84, 125, 137)
    H, W = schermi.shape
    yy, xx = np.mgrid[0:H, 0:W]
    fot = []
    for k in range(SCH_N + 1):
        f = np.zeros((H, W, 4), np.uint8)
        for j in range(1, n2 + 1):
            s_ = lab2 == j
            ys, xs = np.nonzero(s_)
            sx0, sy0 = xs.min(), ys.min()
            u = (xx - sx0) + (yy - sy0)                   # la diagonale dall'alto a sinistra
            umax = u[s_].max()
            col = np.zeros((H, W, 3), int)
            col[:] = CHIARO if k in (5, 7) else BASE      # il guizzo
            col[(u <= umax * 0.35)] = CHIARO              # piu' chiaro in alto a sinistra
            bordo = s_ & ~nd.binary_erosion(s_)
            col[bordo & ((yy - sy0) <= (xx - sx0) + 2)] = ORLO
            col[bordo & ((yy - sy0) > (xx - sx0) + 2)] = SCURO
            if k < 4:                                     # il chiaro che passa: una banda diagonale di 2 px
                c = umax * (0.15 + 0.25 * k)
                col[(u >= c) & (u < c + 2)] = BRILLO
                col[(u >= c + 2) & (u < c + 3)] = ORLO
            if k == SCH_N:                                # il lampo dell'accensione
                col[:] = BRILLO
                col[bordo] = ORLO
            f[s_, :3] = col[s_]
            f[s_, 3] = 255
        fot.append(f)
    return (x0, y0), fot, int(schermi.sum())


def striscia(fot):
    return np.concatenate(fot, axis=1)


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    # la mappa accesa: se la mappa ha il disco acceso (base.py l'ha appena riscritta dal disegno) e' lei
    m = np.asarray(Image.open(MAPPA).convert('RGB'))
    if not os.path.exists(ACCESA) or luce(m[int(CENTRO[1]), int(CENTRO[0])].astype(float)) > 200:
        shutil.copy(MAPPA, ACCESA)
    L = np.asarray(Image.open(ACCESA).convert('RGB'))
    I = np.asarray(Image.open(INFERMERIA).convert('RGB'))
    O, mas = spenta(L, I)
    # la mappa spenta: solo dove cambia (fuori resta la mappa com'e', coi ritocchi dell'editor)
    attuale = np.asarray(Image.open(MAPPA).convert('RGB')).copy()
    cambia = (O != L).any(2)
    attuale[cambia] = O[cambia]
    Image.fromarray(attuale).save(MAPPA)
    os.makedirs(CART, exist_ok=True)
    (dx, dy), d_acc, d_giro = disco_fotogrammi(L, O, mas)
    (cx_, cy_), c_acc, c_giro = colonna_fotogrammi(L, O, mas)
    Image.fromarray(striscia(d_acc)).save(os.path.join(CART, 'disco_accensione.png'))
    Image.fromarray(striscia(d_giro)).save(os.path.join(CART, 'disco_giro.png'))
    Image.fromarray(striscia(c_acc)).save(os.path.join(CART, 'colonna_accensione.png'))
    Image.fromarray(striscia(c_giro)).save(os.path.join(CART, 'colonna_giro.png'))
    consoli = []
    for i, box in enumerate(CONSOLI):
        (sx, sy), sch, npx = schermo_fotogrammi(L, box)
        Image.fromarray(striscia(sch)).save(os.path.join(CART, 'schermo_%d.png' % (i + 1)))
        consoli.append({'x': sx, 'y': sy, 'w': sch[0].shape[1], 'h': sch[0].shape[0], 'n': SCH_N, 'ms': SCH_MS,
                        'file': 'pezzi/base/proiezione/schermo_%d.png' % (i + 1)})
        print('computer', i + 1, 'schermi px', npx)
    ap = [ologramma(k, 'apre') for k in range(OLO_AP_N)]
    giro = [ologramma(k, 'giro') for k in range(OLO_N)]
    Image.fromarray(striscia(ap)).save(os.path.join(CART, 'ologramma_apre.png'))
    Image.fromarray(striscia(giro)).save(os.path.join(CART, 'ologramma_giro.png'))
    (lx_, ly_), lente = lente_fotogrammi(L)
    Image.fromarray(striscia(lente)).save(os.path.join(CART, 'lente.png'))
    for vecchio in ('schermo_giro.png',):
        if os.path.exists(os.path.join(CART, vecchio)): os.remove(os.path.join(CART, vecchio))
    hd, wd = d_acc[0].shape[:2]
    hc, wc = c_acc[0].shape[:2]
    ox, oy, ox1, oy1 = OLO
    dati = {'_nota': 'Scritto da strumenti/livelli/teletrasporto.py: non toccare a mano.', 'zona': 'base_proiezione',
            # l'ordine: l'ologramma si apre, poi il disco e la colonna si accendono, e i computer uno dopo l'altro
            'tempi': {'ologramma': OLO_AP_N * OLO_AP_MS / 1000, 'disco': ACC_N * CREMA_MS / 1000, 'computer': 0.08},
            'disco': {'x': dx, 'y': dy, 'w': wd, 'h': hd, 'accensione': 'pezzi/base/proiezione/disco_accensione.png',
                      'giro': 'pezzi/base/proiezione/disco_giro.png', 'n_acc': ACC_N, 'ms_acc': CREMA_MS,
                      'n_giro': GIRO_N, 'ms_giro': GIRO_MS},
            'colonna': {'x': cx_, 'y': cy_, 'w': wc, 'h': hc, 'accensione': 'pezzi/base/proiezione/colonna_accensione.png',
                        'giro': 'pezzi/base/proiezione/colonna_giro.png', 'n_giro': COL_N, 'ms_giro': COL_MS},
            'consoli': consoli,
            'ologramma': {'x': ox, 'y': oy, 'w': ox1 - ox, 'h': oy1 - oy, 'piede': 216,
                          'apre': 'pezzi/base/proiezione/ologramma_apre.png', 'n_ap': OLO_AP_N, 'ms_ap': OLO_AP_MS,
                          'giro': 'pezzi/base/proiezione/ologramma_giro.png', 'n_giro': OLO_N, 'ms_giro': OLO_MS},
            'lente': {'x': lx_, 'y': ly_, 'w': lente[0].shape[1], 'h': lente[0].shape[0], 'n': LENTE_N, 'ms': LENTE_MS,
                      'file': 'pezzi/base/proiezione/lente.png'},
            # davanti al cilindro (i piedi di Lei): li' Invio/Spazio accende e spegne
            'cilindro': CILINDRO}
    with open(os.path.join(ART, 'teletrasporto.json'), 'w') as f:
        json.dump(dati, f)
    print('disco', (dx, dy, wd, hd), 'colonna', (cx_, cy_, wc, hc), 'ologramma', OLO)
    if prove:
        anteprima_olo(L, O, ap, giro, prove)


def anteprima_olo(L, O, ap, giro, out):
    os.makedirs(out, exist_ok=True)
    x0, y0, x1, y1 = OLO
    fr = []
    for f in ap + giro + giro:
        m = O[y0 - 10:y1 + 50, x0 - 20:x1 + 20].copy()
        a = f[..., 3:].astype(float) / 255
        sub = m[10:10 + f.shape[0], 20:20 + f.shape[1]].astype(float)
        m[10:10 + f.shape[0], 20:20 + f.shape[1]] = (sub * (1 - a) + f[..., :3] * a).round().astype(np.uint8)
        fr.append(Image.fromarray(m).resize((m.shape[1] * 4, m.shape[0] * 4), Image.NEAREST))
    dur = [OLO_AP_MS] * len(ap) + [OLO_MS] * (2 * len(giro))
    pal = [i.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for i in fr]
    pal[0].save(os.path.join(out, 'ologramma.gif'), save_all=True, append_images=pal[1:], duration=dur, loop=0,
                disposal=1, optimize=False)
    o = Image.new('RGB', (6 * (fr[0].width + 6), fr[0].height), (255, 255, 255))
    for i, k in enumerate((2, 5, 8, 11, 18, 30)):
        o.paste(fr[k], (i * (fr[0].width + 6), 0))
    o.save(os.path.join(out, 'ologramma_foglio.png'))


def schermo_su(base, luce_):
    a = base.astype(float) / 255
    b = luce_.astype(float) / 255
    return ((1 - (1 - a) * (1 - b)) * 255).round().astype(np.uint8)


def anteprime(L, O, dxy, d_acc, d_giro, cxy, c_acc, c_giro, sxy, sch, out):
    """i fotogrammi messi sulla mappa: l'accensione, il giro, e lo schermo"""
    os.makedirs(out, exist_ok=True)
    X0, Y0, X1, Y1 = 420, 180, 930, 580
    def compon(k_d, k_c, fase):
        m = O.copy()
        dx, dy = dxy
        d = (d_acc if fase == 'acc' else d_giro)[k_d]
        m[dy:dy + d.shape[0], dx:dx + d.shape[1]] = d
        cx, cy = cxy
        c = (c_acc if fase == 'acc' else c_giro)[k_c]
        m[cy:cy + c.shape[0], cx:cx + c.shape[1]] = schermo_su(m[cy:cy + c.shape[0], cx:cx + c.shape[1]], c)
        return m[Y0:Y1, X0:X1]
    fr = [compon(k, k, 'acc') for k in range(ACC_N)] + [compon(k % GIRO_N, k % COL_N, 'giro') for k in range(48)]
    durate = [CREMA_MS] * ACC_N + [50] * 48
    k = 2
    ims = [Image.fromarray(f).resize((f.shape[1] * k, f.shape[0] * k), Image.NEAREST) for f in fr]
    pal = [i.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for i in ims]
    pal[0].save(os.path.join(out, 'accensione.gif'), save_all=True, append_images=pal[1:], duration=durate, loop=0,
                disposal=1, optimize=False)
    # lo schermo
    sx, sy = sxy
    fr = []
    for f in sch:
        m = L[sy:sy + f.shape[0], sx:sx + f.shape[1]].copy()
        a = f[..., 3] > 0
        m[a] = f[..., :3][a]
        fr.append(Image.fromarray(m).resize((m.shape[1] * 5, m.shape[0] * 5), Image.NEAREST))
    pal = [i.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for i in fr]
    pal[0].save(os.path.join(out, 'schermo.gif'), save_all=True, append_images=pal[1:], duration=SCH_MS, loop=0,
                disposal=1, optimize=False)


if __name__ == '__main__':
    main()
