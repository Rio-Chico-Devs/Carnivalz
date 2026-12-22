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
    box = np.zeros((H, W), bool)
    x0, y0, x1, y1 = PIATTAFORMA
    box[y0:y1, x0:x1] = True
    disco = box & (rho <= 1.0)          # il disco e' l'ellisse intera: il bordo sotto l'oro netto, senza denti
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
    O = liscia_oro(O, oro & (rho <= 1.25), rho, (rx, ry))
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


def tono_oro(cols):
    """l'indice del tono d'oro (ORO_SPENTO) piu' vicino a ogni colore"""
    t = np.array(ORO_SPENTO, float)
    return ((cols.astype(float)[:, None, :] - t[None]) ** 2).sum(2).argmin(1)


def liscia_oro(O, anello, rho, raggi):
    """l'anello d'oro a fasce pulite (dalla luce del disegno veniva a macchie): ogni pixel prende il tono piu' comune
    fra quelli dell'anello alla stessa distanza dal disco (mezzo pixel) entro 10 px lungo l'ellisse"""
    rx, ry = raggi
    cx, cy = CENTRO
    ys, xs = np.nonzero(anello)
    t = tono_oro(O[ys, xs])
    u, v = (xs - cx) / rx, (ys - cy) / ry
    fi = np.arctan2(v, u)
    r = rho[ys, xs]
    radiale = np.sqrt((rx * np.cos(fi)) ** 2 + (ry * np.sin(fi)) ** 2)      # px per unita' di raggio
    lungo = r * np.sqrt((rx * np.sin(fi)) ** 2 + (ry * np.cos(fi)) ** 2)    # px per radiante
    nuovo = t.copy()
    for a in range(0, len(t), 400):
        b = min(len(t), a + 400)
        dr = np.abs(r[a:b, None] - r[None]) * radiale[a:b, None]
        df = np.abs((fi[a:b, None] - fi[None] + np.pi) % (2 * np.pi) - np.pi) * lungo[a:b, None]
        vicini = (dr <= 0.5) & (df <= 10)
        conta = np.stack([(vicini & (t[None] == k)).sum(1) for k in range(len(ORO_SPENTO))], 1)
        nuovo[a:b] = conta.argmax(1)
    O = O.copy()
    O[ys, xs] = np.array(ORO_SPENTO)[nuovo]
    return pulisci(O, nd.binary_dilation(anello, iterations=1))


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
ACC_MS, ACC_N = 60, 12                          # l'accensione: 12 fotogrammi da 60 ms
GIRO_N, GIRO_MS = 30, 50                        # il giro del disco e quello del fascio: insieme (stesso orologio)
COL_N, COL_MS = GIRO_N, GIRO_MS
# il portale acceso (Bru: "non devi farlo per forza uguale al mio esempio, fai qualcosa che ci stia bene"): non il
# bagliore crema del disegno ma energia azzurra, come gli schermi e l'ologramma, a toni netti. La luce si somma con
# screen: sul disco i solchi incisi si accendono, un'onda parte dal centro e quando passa l'anello del fascio un anello
# di luce sale; l'oro dell'anello si scalda e tre riflessi gli girano attorno
LUCE_DISCO = np.array([[0, 0, 0], [0.04, 0.12, 0.14], [0.08, 0.22, 0.25], [0.20, 0.52, 0.56], [0.36, 0.78, 0.80],
                       [0.70, 0.97, 0.98]])     # niente, alone lontano, alone vicino, solco, solco forte, lampo
LUCE_FASCIO = np.array([[0, 0, 0], [0.05, 0.15, 0.18], [0.09, 0.26, 0.30], [0.15, 0.40, 0.45], [0.26, 0.60, 0.64],
                        [0.50, 0.88, 0.90], [0.80, 1.0, 1.0]])
ORO_ACCESO = ORO_SPENTO + [(236, 206, 128), (250, 232, 168)]
FASCIO = 0.5                                    # il fascio sta sull'anello inciso a meta' disco
FASCIO_ALTO = (150, 182, 206, 222)              # dove il fascio cala di un tono (altezza sopra il centro del disco)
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


def schermo_su(base, luce_):
    """la luce (0-1) sommata con screen, come fa la pagina"""
    a = base.astype(float) / 255
    return ((1 - (1 - a) * (1 - luce_)) * 255).round().astype(np.uint8)


def disco_fotogrammi(L, O, mas):
    """il disco del portale sulla mappa spenta: l'accensione (dal centro i solchi si accendono uno alla volta, poi
    l'oro, un lampo) e il giro (l'onda dal centro, i riflessi che girano sull'oro)"""
    disco, oro, colonna, acciaio = mas
    rho, (rx, ry) = ellisse(disco)
    ys, xs = np.nonzero(nd.binary_dilation(disco | oro, iterations=1))
    x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    c_ = lambda a: a[y0:y1, x0:x1]
    O_, D, R, G = c_(O), c_(disco), c_(rho), c_(oro)
    H, W = D.shape
    yy, xx = np.mgrid[y0:y1, x0:x1]
    cx, cy = CENTRO
    v = (yy - cy) / ry
    ang = np.arctan2(v, (xx - cx) / rx)
    anello_oro = G & (R <= 1.25)
    t_oro = np.zeros((H, W), int)
    t_oro[G] = tono_oro(O_[G])
    solchi = {a: D & (R - a >= -0.012) & (R - a < 0.012) for a in ANELLI_INCISI}
    smussi = {a: D & (R - a >= 0.012) & (R - a < 0.03) & (v > 0) for a in ANELLI_INCISI}
    def componi(liv_solchi, tinta=0, emett=0, oro_piu=0, onda=None, giro=None):
        lv = np.zeros((H, W), int)
        if tinta >= 1: lv[D & (R >= 0.75)] = 1
        if tinta >= 1: lv[D & (R >= FASCIO) & (R < 0.75)] = tinta
        if onda is not None:                              # l'onda sull'acciaio: una riga, e una piu' tenue dietro
            lv[D & (np.abs(R - onda) < 0.014)] = np.maximum(lv[D & (np.abs(R - onda) < 0.014)], 3)
            dietro = D & (R < onda - 0.014) & (R > onda - 0.05)
            lv[dietro] = np.maximum(lv[dietro], 2)
        for a, l in liv_solchi.items():
            if l:
                lv[smussi[a]] = np.maximum(lv[smussi[a]], 2)
                lv[solchi[a]] = l
        if emett:                                         # la lente al centro
            if emett == 1: lv[D & (R < 0.04)] = 3
            else:
                lv[D & (R < 0.11)] = np.maximum(lv[D & (R < 0.11)], 3 if emett == 2 else 4)
                lv[D & (R < 0.065)] = 4 if emett == 2 else 5
        f = schermo_su(O_, LUCE_DISCO[lv])
        if oro_piu or giro is not None:
            piu = np.zeros((H, W), int)
            piu[G] = oro_piu
            if giro is not None:                          # tre riflessi che girano sull'anello
                for i in range(3):
                    d = np.abs((ang - giro - 2 * np.pi * i / 3 + np.pi) % (2 * np.pi) - np.pi)
                    piu[anello_oro & (d < 0.24)] += 1
                    piu[anello_oro & (d < 0.09)] += 1
            f[G] = np.array(ORO_ACCESO)[np.minimum(len(ORO_ACCESO) - 1, t_oro[G] + piu[G])]
        return f
    fermo = {0.30: 3, 0.50: 4, 0.70: 3, 0.90: 3}
    spenti = {a: 0 for a in ANELLI_INCISI}
    accensione = []
    for k in range(ACC_N):
        if k == 0: f = componi(spenti, emett=1)
        elif k == 1: f = componi(spenti, emett=2)
        elif k <= 5:                                      # i solchi dal centro in fuori, ognuno con un lampo
            liv = {a: (5 if i == k - 2 else (fermo[a] if i < k - 2 else 0)) for i, a in enumerate(ANELLI_INCISI)}
            f = componi(liv, tinta=0 if k < 4 else 1, emett=2)
        elif k == 6: f = componi(fermo, tinta=2, emett=2, oro_piu=2)
        elif k == ACC_N - 2: f = componi({a: 5 for a in ANELLI_INCISI}, tinta=2, emett=3, oro_piu=2)
        else: f = componi(fermo, tinta=2, emett=2, oro_piu=1)
        accensione.append(f)
    giro = []
    for k in range(GIRO_N):
        j = (k + 7) % 15                                  # due onde a giro: passano l'anello del fascio a k 0 e 15
        p = j / 15 * 1.1
        liv = {a: (5 if abs(a - p) < 0.06 else fermo[a]) for a in ANELLI_INCISI}
        giro.append(componi(liv, tinta=2, emett=3 if j < 2 else 2, oro_piu=2 if p >= 0.95 else 1, onda=p,
                            giro=2 * np.pi / 3 * k / GIRO_N))
    return (x0, y0), accensione, giro


def colonna_fotogrammi(L, O, mas):
    """il fascio di luce sul disco, da sommare con screen sopra tutto (Lei dietro la piattaforma ci cammina dentro):
    tre fasce a gradini che in cima calano a scalini tondi, i filamenti che salgono veloci, due anelli a giro che
    partono dall'anello del fascio quando ci passa l'onda del disco, e i granelli che salgono dal disco"""
    disco = mas[0]
    rho, (rx, ry) = ellisse(disco)
    cx, cy = CENTRO
    rb, qb = FASCIO * rx, FASCIO * ry
    x0, x1, y0, y1 = int(cx - rb) - 2, int(cx + rb) + 3, 186, int(cy + qb) + 3
    yy, xx = np.mgrid[y0:y1, x0:x1]
    dx = xx - cx
    fondo = cy + qb * np.sqrt(np.clip(1 - (dx / rb) ** 2, 0, 1))      # il bordo davanti della base del fascio
    dentro = (np.abs(dx) <= rb) & (yy <= fondo)
    h = cy - yy
    cala = sum((h >= a).astype(int) for a in FASCIO_ALTO)
    # le fasce del fascio: quattro cupole una dentro l'altra (mezza larghezza, cima, quanto e' tonda in cima): la luce
    # piu' forte sta in basso e in mezzo, verso l'alto si stringe e finisce tonda
    cupole = [(rb, 228, 64), (42, 206, 52), (20, 182, 40), (2, 160, 26)]
    def corpo(k, scala=1.0, extra=0):
        respiro = 2 * np.sin(2 * np.pi * k / GIRO_N)
        lv = np.zeros(dentro.shape, int)
        for i, (w, T, R) in enumerate(cupole):
            q = np.clip((T * scala + respiro * scala - h) / (R * scala), 0, 1)
            lv[dentro & (np.abs(dx) <= w * np.sqrt(q))] = i + 1
        return np.clip(lv + extra * (lv > 0), 0, 6)
    rng = np.random.default_rng(11)
    filamenti, usati = [], []
    while len(filamenti) < 12:
        o = int(rng.integers(-int(rb) + 6, int(rb) - 6))
        if all(abs(o - u) >= 5 for u in usati):
            usati.append(o)
            filamenti.append((o, int(rng.integers(14, 27)), int(rng.integers(0, 240))))
    granelli = [(int(rng.integers(-int(rb) + 8, int(rb) - 8)), int(rng.integers(0, 120)), int(rng.integers(0, 6)),
                 i % 3 == 0) for i in range(14)]
    def cala_a(y, x):
        return int(cala[y - y0, x - x0])
    def giro_fot(k):
        lv = corpo(k)
        for i in range(2):                                # gli anelli: partono dall'anello del fascio, salgono e
            hh = (8 * k + 120 * i) % 240                  # nella cupola in cima si stringono con lei
            w0, T0, R0 = cupole[0]
            stretto = np.sqrt(np.clip((T0 - hh) / R0, 0, 1))
            if hh > FASCIO_ALTO[-1] or stretto < 0.25: continue
            yc = cy - hh
            a_, b_ = rb * stretto + 1, qb * stretto
            fx, fy = (xx - cx) / a_, (yy - yc) / b_
            fval = fx ** 2 + fy ** 2 - 1
            grad = np.sqrt((2 * (xx - cx) / a_ ** 2) ** 2 + (2 * (yy - yc) / b_ ** 2) ** 2) + 1e-6
            riga = np.abs(fval / grad) <= 0.5
            giu = sum(hh >= a for a in FASCIO_ALTO[:3])
            lv[riga & (yy >= yc)] = np.maximum(lv[riga & (yy >= yc)], 5 - giu)
            lv[riga & (yy < yc)] = np.maximum(lv[riga & (yy < yc)], 4 - giu)
        for o, n, fase in filamenti:                      # i filamenti: 8 px a fotogramma
            x = int(round(cx + o)) - (1 if o < 0 else 0)
            testa = int(fondo[0, x - x0]) - ((fase + 8 * k) % 240)
            for t in range(n):
                y = testa + t
                if y < y0 or y >= y1 or not dentro[y - y0, x - x0]: continue
                l = (6 if t < 3 else (5 if t < n * 0.4 else 4)) - cala_a(y, x)
                if l > 0: lv[y - y0, x - x0] = max(lv[y - y0, x - x0], l)
        for o, fase, tw, largo in granelli:               # i granelli: 4 px a fotogramma, brillano a turno
            if (k + tw) % 6 >= 4: continue
            x = int(round(cx + o))
            salita = (fase + 4 * k) % 120
            y = int(fondo[0, x - x0]) - 6 - salita
            l = (6 if (k + tw) % 6 == 0 else 5) - (1 if salita > 80 else 0) - cala_a(y, x)
            for xx_ in ((x, x + 1) if largo else (x,)):
                if l > 0 and dentro[y - y0, xx_ - x0]: lv[y - y0, xx_ - x0] = max(lv[y - y0, xx_ - x0], l)
        return lv
    a8 = lambda lv: (LUCE_FASCIO[lv] * 255).round().astype(np.uint8)
    giro = [a8(giro_fot(k)) for k in range(GIRO_N)]
    accensione = []
    for k in range(ACC_N):
        if k < 6: lv = np.zeros_like(dentro, dtype=int)
        elif k < ACC_N - 2:                               # il fascio sale dal disco
            lv = corpo(0, scala=(k - 5) / 4.0)
        elif k == ACC_N - 2: lv = corpo(0, extra=1)         # il lampo
        else: lv = giro_fot(0)
        accensione.append(a8(lv))
    return (x0, y0), accensione, giro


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
            'tempi': {'ologramma': OLO_AP_N * OLO_AP_MS / 1000, 'disco': ACC_N * ACC_MS / 1000, 'computer': 0.08},
            'disco': {'x': dx, 'y': dy, 'w': wd, 'h': hd, 'accensione': 'pezzi/base/proiezione/disco_accensione.png',
                      'giro': 'pezzi/base/proiezione/disco_giro.png', 'n_acc': ACC_N, 'ms_acc': ACC_MS,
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
        anteprima_portale(np.asarray(Image.open(MAPPA).convert('RGB')), (dx, dy), d_acc, d_giro, (cx_, cy_), c_acc,
                          c_giro, prove)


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


def anteprima_portale(O, dxy, d_acc, d_giro, cxy, c_acc, c_giro, out):
    """il portale sulla mappa spenta: l'accensione e due giri, e un foglio di fotogrammi"""
    os.makedirs(out, exist_ok=True)
    X0, Y0, X1, Y1 = 420, 160, 930, 580
    def compon(d, c):
        m = O.copy()
        dx, dy = dxy
        m[dy:dy + d.shape[0], dx:dx + d.shape[1]] = d
        x, y = cxy
        m[y:y + c.shape[0], x:x + c.shape[1]] = schermo_su(m[y:y + c.shape[0], x:x + c.shape[1]], c / 255.0)
        return m[Y0:Y1, X0:X1]
    fr = [compon(O[dxy[1]:dxy[1] + d_acc[0].shape[0], dxy[0]:dxy[0] + d_acc[0].shape[1]], c_acc[0] * 0)] * 4
    fr += [compon(d_acc[k], c_acc[k]) for k in range(ACC_N)] + [compon(d_giro[k % GIRO_N], c_giro[k % GIRO_N])
                                                                for k in range(2 * GIRO_N)]
    durate = [200] * 4 + [ACC_MS] * ACC_N + [GIRO_MS] * (2 * GIRO_N)
    ims = [Image.fromarray(f).resize((f.shape[1] * 2, f.shape[0] * 2), Image.NEAREST) for f in fr]
    pal = [i.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for i in ims]
    pal[0].save(os.path.join(out, 'portale.gif'), save_all=True, append_images=pal[1:], duration=durate, loop=0,
                disposal=1, optimize=False)
    sel = [0, 5, 7, 9, 12, 14, 16, 20, 25, 30]
    w, hh = fr[0].shape[1], fr[0].shape[0]
    o = Image.new('RGB', (5 * (w + 4), 2 * (hh + 4)), (255, 255, 255))
    for i, k in enumerate(sel):
        o.paste(Image.fromarray(fr[k]), ((i % 5) * (w + 4), (i // 5) * (hh + 4)))
    o.save(os.path.join(out, 'portale_foglio.png'))


if __name__ == '__main__':
    main()
