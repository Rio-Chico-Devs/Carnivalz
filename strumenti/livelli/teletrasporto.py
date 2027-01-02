"""La sala teletrasporto (base_proiezione) spenta e accesa (Bru, dicembre 2026: "dobbiamo animare anche la sala
teletrasporto ora ha quel bagliore sulla piattaforma dobbiamo fare che parte spenta, interagendo col computer puoi
attivarla, se attiva emette quel bagliore animato, il computer con il quale si puo' interagire deve anche essere animato
lo schermo tipo brilla ... quando la tv e' accesa").

Uso: /usr/bin/python3 strumenti/livelli/teletrasporto.py --puri [anteprime]   dopo pixel_puri.py (v241: cosi' d'ora in poi)
     /usr/bin/python3 -I strumenti/livelli/teletrasporto.py [anteprime]   dal ricalco di base.py (dalle mappe, pochi secondi)

Il disegno ha la piattaforma accesa: resta in base_proiezione_accesa.png (la prima volta e' la mappa com'era; se
base.py riscrive la mappa dal disegno, questa la riprende). La mappa base_proiezione.png diventa la sala spenta:
  - la colonna di luce sopra la piattaforma via: sotto c'e' il pavimento col riflesso della porta, preso
    dall'infermeria (stessa porta allo stesso posto, stesso pavimento), coi colori della sala;
  - il disco della piattaforma spento: acciaio scuro a toni piatti, gli anelli incisi dove da accesa ci sono gli anelli
    di luce, l'ombra del bordo in alto;
  - l'oro dell'anello e degli artigli senza la luce (la rampa dell'oro dei muri), l'acciaio senza il riflesso crema.
Da accesa (pezzi/base/proiezione/): `disco_accensione.png` (dalla spenta al disegno: l'oro, poi il disco dal centro in
fuori) e `disco_giro.png` (il disco come nel disegno, con un anello di luce che si allarga dal centro, a gradini);
niente colonna di luce sopra il disco (v168, Bru: "elimina il fascio luminoso che va verso su"). Il computer in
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
DISCO_SPENTO = [(53, 68, 79), (81, 95, 110), (127, 138, 152), (127, 138, 152)]   # scuro, base, chiaro, luce (SCALE['neutro'])
ANELLI_INCISI = [0.30, 0.50, 0.70, 0.90]    # dove, da accesa, ci sono gli anelli di luce (raggio del disco = 1)
ORO_SPENTO = [(92, 70, 37), (143, 113, 64), (188, 159, 101), (226, 203, 148)]      # SCALE['oro']
ARTIGLI_DAVANTI = [((560, 465), (500, 420, 605, 562)), ((786, 465), (740, 420, 850, 562))]   # seme, riquadro
# i quattro artigli come pezzi (v174, Bru: "dovresti poter salire sul portale ma solo da dietro"): il contorno tracciato
# a mano sul loro filo scuro (dalla parte dell'anello, dove il filo non c'e', taglia la sagoma); il pezzo e' quello che
# c'e' dentro, chiaro (luce >= 62), coi buchi chiusi e il filo scuro di un pixel attorno. Col piede in fondo a ciascuno:
# Lei sul disco passa dietro i due davanti e davanti ai due dietro; Lei sul pavimento dietro la pedana passa dietro quelli
# di dietro. I due davanti sono anche ostacoli (base.py): i loro piedistalli stanno sul pavimento
ARTIGLI = {
    'davanti_sx': [(533, 447), (539, 435), (547, 435), (559, 452), (559, 477), (556, 486), (555, 502), (563, 511),
                   (572, 514), (570, 519), (556, 533), (544, 545), (533, 557), (529, 557), (496, 524), (496, 519),
                   (509, 512), (512, 498), (516, 481), (521, 467)],
    'davanti_dx': [(780, 459), (796, 436), (804, 436), (811, 447), (821, 461), (826, 473), (828, 485), (831, 498),
                   (835, 521), (847, 529), (847, 532), (812, 557), (808, 557), (785, 522), (792, 508), (789, 502),
                   (790, 490), (788, 478)],
    'dietro_sx': [(509, 358), (509, 330), (522, 316), (528, 288), (545, 268), (587, 266), (587, 322), (580, 330),
                  (580, 360), (520, 360)],
    'dietro_dx': [(759, 266), (802, 266), (822, 298), (837, 320), (837, 350), (824, 360), (768, 360), (766, 322),
                  (759, 300)],
    'lato_sx': [(436, 453), (436, 418), (440, 400), (450, 378), (462, 360), (478, 347), (500, 342), (509, 344),
                (511, 360), (504, 365), (491, 373), (484, 386), (482, 400), (488, 412), (500, 420), (502, 440),
                (500, 453)],
    'lato_dx': [(907, 453), (907, 418), (903, 400), (893, 378), (881, 360), (865, 347), (843, 342), (834, 344),
                (832, 360), (839, 365), (852, 373), (859, 386), (861, 400), (855, 412), (843, 420), (841, 440),
                (843, 453)],
}
STRISCIA = 4        # ogni artiglio a strisce verticali, ognuna col suo piede (il suo pixel piu' basso): il piedistallo
                    # e' di sbieco, e un piede solo per tutto metteva Lei dietro anche davanti alla sua faccia di lato


def artiglio(M, poli):
    """la maschera di un artiglio sulla mappa M: dentro la sagoma, il chiaro coi buchi chiusi e il filo scuro attorno"""
    from PIL import ImageDraw
    H, W = M.shape[:2]
    lu = luce(M.astype(float))
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(poli, fill=255)
    p = np.asarray(m) > 0
    core = p & (lu >= 62)
    lab, k = nd.label(core)
    dim = nd.sum(np.ones_like(lab), lab, index=np.arange(1, k + 1))
    core = nd.binary_fill_holes(np.isin(lab, 1 + np.nonzero(dim >= 40)[0]))
    return (core | (nd.binary_dilation(core, iterations=1) & (lu < 62))) & p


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
    for a in ANELLI_INCISI:                                    # gli anelli incisi: una riga scura, sotto una chiara
        d = rho - a
        tono[(d >= -0.012) & (d < 0.012)] = 0
        tono[(d >= 0.012) & (d < 0.03) & (v > 0)] = 2
    alto = disco & ~nd.binary_erosion(disco, iterations=1, structure=np.array([[0, 1, 0], [0, 1, 0], [0, 0, 0]]))
    tono[alto] = 0                                             # l'ombra dell'oro sul bordo in alto
    O[disco] = np.array(DISCO_SPENTO)[tono[disco]]
    # l'oro senza luce: per luminosita' sulla rampa dell'oro dei muri
    lu = luce(L.astype(float))
    passi = np.digitize(lu[oro], [130, 175, 215])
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
# v166 (Bru: "un semplice bagliore continuo di luce tipo flusso di luce soave e morbido"): giri lenti e senza lampi
GIRO_N, GIRO_MS = 24, 120                       # il disco: un anello largo di luce che va piano verso l'orlo (2.9 s)
# il portale acceso (Bru: "non devi farlo per forza uguale al mio esempio, fai qualcosa che ci stia bene"): non il
# bagliore crema del disegno ma energia azzurra, come gli schermi e l'ologramma, a toni netti. La luce si somma con
# screen: sul disco i solchi incisi si accendono, un'onda parte dal centro e quando passa l'anello del fascio un anello
# di luce sale; l'oro dell'anello si scalda e tre riflessi gli girano attorno
LUCE_DISCO = np.array([[0, 0, 0], [0.04, 0.12, 0.14], [0.08, 0.22, 0.25], [0.20, 0.52, 0.56], [0.36, 0.78, 0.80],
                       [0.70, 0.97, 0.98]])     # niente, alone lontano, alone vicino, solco, solco forte, lampo
ORO_ACCESO = ORO_SPENTO + [(249, 224, 138), (251, 243, 207)]
FASCIO = 0.5                                    # l'anello inciso a meta' disco: da qui all'orlo il disco e' tinto
# v168 (Bru: "Dal portale elimina il fascio luminoso che va verso su e' cringe l'animazione per terra lasciala"): niente
# piu' colonna di luce sopra il disco, resta solo la luce per terra
# v172 (Bru: "nel teletrasporto non puoi fare un effetto cono di luce sfumato che va verso su con piccole particelle?"):
# un cono di luce che sfuma senza confini (niente gradini: Bru li odia), dalla piattaforma verso l'alto, un poco piu'
# stretto in cima, con un flusso morbido che sale e piccole particelle che salgono e si spengono; lo fa la pagina
# (`luceTele` in modello.html) con questi numeri: la base a 'base' del raggio del disco, la cima alla riga 'alto', in
# cima largo 1 - 'stringe' della base, il colore, quante particelle
CONO = {'base': 0.8, 'alto': 140, 'stringe': 0.6, 'colore': [96, 210, 222], 'forza': 0.82, 'particelle': 60,
        'nucleo': 0.3, 'sfuma': 0.9, 'sul_disco': 0.45}   # nucleo pieno, quanto sfuma in alto, la luce sul disco
CONSOLI = [(130, 225, 225, 335), (90, 340, 185, 450), (80, 555, 160, 670), (1120, 245, 1230, 355),
           (1160, 340, 1255, 475), (1185, 550, 1265, 670)]      # i sei computer: si accendono con tutto il resto
SCH_N, SCH_MS = 8, 110
# l'ologramma: la mappa stellare del gioco (Proiezione.gd, i quattro inchiostri di data/stile.json) che esce dal
# cilindro sulla parete in fondo a sinistra
CILINDRO = [246, 218, 338, 262]                 # davanti al cilindro (i piedi di Lei): li' Invio accende tutto
OLO = (222, 46, 360, 184)                       # il riquadro dell'ologramma (v174: piu' grande)
LENTE_C, PIANO_C = (290, 171), (291, 110)       # la lente in cima al cilindro, il centro della mappa
OLO_AP_N, OLO_AP_MS, OLO_N, OLO_MS = 12, 50, 24, 80
INCH, INCH_S, CARTA, CARTA_L, SEGN, SEGN_S = (74, 122, 168), (48, 82, 120), (239, 216, 178), (252, 244, 224), \
    (242, 154, 46), (196, 104, 32)
LENTE = (268, 160, 312, 182)                    # da spento la lente pulsa (si puo' usare)
LENTE_N, LENTE_MS = 4, 260


def ologramma(k, fase):
    """un fotogramma dell'ologramma (RGBA, nel riquadro OLO): fase 'apre' (k da 0 a OLO_AP_N - 1) o 'giro'.
    v174 (Bru: "migliora la mappa olografica"): la luce (il fascio dalla lente, il piano, l'alone) sfuma senza confini;
    sopra, a pixel netti, la mappa stellare del gioco: la griglia piegata nel pozzo del Carnivalz (piu' tenue dietro),
    due orbite tratteggiate, il Carnivalz arancio a quattro toni con l'anello, tre lune che girano, stelline che
    brillano; una banda di scansione morbida che scende e un guizzo di una riga per giro"""
    x0, y0, x1, y1 = OLO
    W, H = x1 - x0, y1 - y0
    lx, ly = LENTE_C[0] - x0, LENTE_C[1] - y0
    px, py = PIANO_C[0] - x0, PIANO_C[1] - y0
    RX, RY = 50.0, 14.0
    sm = lambda a, b, v: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))
    rgb = np.zeros((H, W, 3)); al = np.zeros((H, W))
    def velo(colore, a):                      # la luce morbida: si somma in trasparenza (la piu' forte vince)
        nonlocal rgb, al
        a = np.clip(a, 0, 1)
        nuovo = al + a * (1 - al)
        w = np.where(nuovo > 0, a / np.maximum(nuovo, 1e-6), 0)[..., None]
        rgb = rgb * (1 - w) + np.array(colore, float)[None, None, :] * w
        al = nuovo
    def metti(x, y, c, a=1.0):                # un pixel netto
        x, y = int(round(x)), int(round(y))
        if 0 <= x < W and 0 <= y < H:
            rgb[y, x] = c; al[y, x] = max(al[y, x], a)
    # i tempi
    if fase == 'apre':
        sale = sm(0, 4, k)                    # il fascio sale dalla lente
        scala = sm(3, 9, k)                   # il piano si apre
        pianeta = sm(7, 10, k)
        lune = 1.0 if k >= 10 else 0.0
        g = 0
    else:
        sale, scala, pianeta, lune, g = 1.0, 1.0, 1.0, 1.0, k
    T = g / OLO_N
    respiro = 0.92 + 0.08 * np.sin(2 * np.pi * T)                       # tutto respira piano
    yy, xx = np.mgrid[0:H, 0:W]
    # il fascio: dalla lente al piano, si allarga salendo, piu' chiaro vicino alla lente; sfuma senza bordi
    alto = ly - (ly - py) * sale
    t = np.clip((ly - yy) / max(1.0, ly - py), 0, 1)
    mezzo = 4 + (RX * 0.9 * max(scala, 0.12) - 4) * t ** 0.85
    dentro = sm(alto - 9, alto + 5, yy) * (1 - sm(ly - 3, ly + 2, yy))   # in cima e in fondo sfuma, senza tagli
    a_f = 0.5 * (1 - sm(0.25, 1.0, np.abs(xx - lx) / mezzo)) * (0.45 + 0.55 * (1 - t)) * dentro * respiro
    velo((64, 168, 230), a_f)
    # la lente accesa: un alone morbido
    d_l = np.hypot((xx - lx) / 13.0, (yy - ly) / 5.0)
    velo((190, 236, 250), (0.55 if fase == 'apre' and k <= 1 else 0.35) * (1 - sm(0.2, 1.0, d_l)))
    if scala <= 0:
        f = np.zeros((H, W, 4), np.uint8); f[..., :3] = np.round(rgb); f[..., 3] = np.round(al * 255); return f
    rx, ry = RX * scala, RY * scala
    # il piano: una lastra di luce dentro l'ellisse, piu' chiara verso il bordo davanti, che sfuma fuori
    e = np.hypot((xx - px) / rx, (yy - py) / ry)
    velo((44, 112, 186), 0.42 * (1 - sm(0.82, 1.08, e)) * (0.75 + 0.25 * np.clip((yy - py) / ry, -1, 1)) * respiro)
    velo((96, 196, 244), 0.28 * (1 - sm(0.0, 1.35, np.abs(e - 1.0) * 6)) * respiro)        # l'alone del bordo
    D = (8 + round(np.sin(2 * np.pi * T))) * scala                      # il pozzo del Carnivalz, respira di un pixel
    def piano(u, v):
        h = D * np.exp(-(u * u + v * v) / 0.16)
        return px + u * rx, py + v * ry + h
    LINEA = (126, 206, 248)
    for q in (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75):               # la griglia: le linee verso di noi
        for tt in np.linspace(-1, 1, 361):
            if q * q + tt * tt <= 0.98:
                x, y = piano(q, tt)
                metti(x, y, LINEA, 0.7 + 0.3 * (tt + 1) / 2)            # piu' tenue dietro
    for q in (-0.66, -0.33, 0.0, 0.33, 0.66):                           # e quelle di traverso
        for tt in np.linspace(-1, 1, 481):
            if q * q + tt * tt <= 0.98:
                x, y = piano(tt, q)
                metti(x, y, LINEA, 0.7 + 0.3 * (q + 1) / 2)
    for a in np.linspace(0, 2 * np.pi, 720, endpoint=False):            # il bordo del piano, netto
        x, y = piano(np.cos(a), np.sin(a))
        metti(x, y, (176, 230, 252), 0.95 if np.sin(a) > 0 else 0.75)
    for r in (0.55, 0.85):                                              # le orbite tratteggiate
        for i, a in enumerate(np.linspace(0, 2 * np.pi, 400, endpoint=False)):
            if (i // 6) % 2: continue
            x, y = piano(r * np.cos(a), r * np.sin(a))
            metti(x, y, CARTA, 0.7 if np.sin(a) > 0 else 0.45)
    # le stelline sopra il piano (nel fascio): si accendono e si spengono a turno
    rng = np.random.default_rng(31)
    for i in range(16):
        sx, sy = rng.uniform(-0.95, 0.95) * RX, rng.uniform(-30, 4)
        ph = rng.uniform(0, 1)
        b = 0.5 + 0.5 * np.sin(2 * np.pi * (T * (1 + i % 3) + ph))
        if b > 0.45 and scala >= 1:
            metti(px + sx, py + sy, CARTA_L if b > 0.85 else (170, 220, 245), 0.4 + 0.6 * b)
    # le lune (dietro il Carnivalz se sono dietro sul piano)
    orbite = [(0.55, 1, 0.0, 2.0), (0.85, 1, 2.1, 1.0), (0.85, 0, 4.2, -1.0)]
    def luna(r, grande, fase0, giri):
        a = fase0 + giri * 2 * np.pi * T
        x, y = piano(r * np.cos(a), r * np.sin(a))
        y -= 3
        pts = [(0, 0), (1, 0), (0, 1), (1, 1)] if grande else [(0, 0), (1, 0), (0, 1)]
        for dx, dy in pts:
            metti(x + dx, y + dy, CARTA_L if (dx, dy) == (0, 0) else CARTA, lune)
        return np.sin(a)
    davanti = []
    for o in orbite:
        a = o[2] + o[3] * 2 * np.pi * T
        if lune and np.sin(a) < 0: luna(*o)
        elif lune: davanti.append(o)
    # il Carnivalz: la sfera arancio a quattro toni (luce in alto a sinistra), l'orlo scuro in basso a destra; l'anello
    if pianeta > 0:
        cx, cy, R = px, py - 15, 7.0 * pianeta
        def anello(dietro):
            for a in np.linspace(0, 2 * np.pi, 240, endpoint=False):
                if (np.sin(a) < 0) != dietro: continue
                metti(cx + 13.5 * pianeta * np.cos(a), cy + 1 + 3.5 * pianeta * np.sin(a), CARTA, 0.95)
        anello(True)
        for dy in range(-8, 9):
            for dx in range(-8, 9):
                d2 = dx * dx + dy * dy
                if d2 > R * R: continue
                nz = np.sqrt(max(0.0, 1 - d2 / (R * R)))
                lu = (-dx * 0.55 - dy * 0.6) / R + nz * 0.6               # la luce da in alto a sinistra
                c = CARTA_L if lu > 0.95 else ((250, 196, 120) if lu > 0.62 else (SEGN if lu > 0.2 else SEGN_S))
                if d2 > (R - 1) ** 2 and dx + dy > 0: c = SEGN_S
                metti(cx + dx, cy + dy, c)
        velo((250, 170, 80), 0.16 * pianeta * (1 - sm(0.0, 1.0, np.hypot(xx - cx, yy - cy) / (R + 7))))   # l'alone
        if fase == 'giro' and g % 8 == 0:                                # il luccichio
            metti(cx - 3, cy - 4, (255, 255, 255))
        anello(False)
    for o in davanti:
        luna(*o)
    f = np.zeros((H, W, 4), np.uint8)
    if fase == 'giro':
        # la banda di scansione: morbida, scende in mezzo giro, schiarisce quello che trova
        yb = py - 34 + (g / (OLO_N / 2)) * 60
        if g < OLO_N // 2:
            sc = 0.35 * np.exp(-((yy - yb) / 3.0) ** 2) * (al > 0.05)
            rgb = rgb + (255 - rgb) * sc[..., None]
        if g == 17:                                                      # il guizzo: tre righe spostate di un pixel
            r0 = int(py - 6)
            rgb[r0:r0 + 3] = np.roll(rgb[r0:r0 + 3], 1, axis=1); al[r0:r0 + 3] = np.roll(al[r0:r0 + 3], 1, axis=1)
    f[..., :3] = np.round(np.clip(rgb, 0, 255)); f[..., 3] = np.round(np.clip(al, 0, 1) * 255)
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
        if onda is not None:                              # la luce che scorre: una fascia larga, un gradino in piu'
            fascia = D & (np.abs(R - onda) < 0.06) & (lv < 3)
            lv[fascia] = np.minimum(3, lv[fascia] + 1)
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
    for k in range(ACC_N):                                # i solchi dal centro in fuori, ognuno a due gradini
        if k == 0: f = componi(spenti, emett=1)
        elif k == 1: f = componi(spenti, emett=2)
        elif k <= 6:
            liv = {}
            for i, a in enumerate(ANELLI_INCISI):
                j = k - 2 - i                                 # da quanti fotogrammi e' acceso questo solco
                liv[a] = 0 if j < 0 else (2 if j == 0 else fermo[a])
            f = componi(liv, tinta=0 if k < 4 else 1, emett=2, oro_piu=1 if k >= 6 else 0)
        else: f = componi(fermo, tinta=2, emett=2, oro_piu=1)
        accensione.append(f)
    giro = []
    for k in range(GIRO_N):                               # la luce che scorre: una fascia larga, piano, fino all'orlo
        p = k / GIRO_N * 1.2
        liv = {a: (min(4, fermo[a] + 1) if abs(a - p) < 0.07 else fermo[a]) for a in ANELLI_INCISI}
        giro.append(componi(liv, tinta=2, emett=2, oro_piu=1, onda=p))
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


def pulita(L, N):
    """la sala spenta dopo pixel_puri.py (v241): N e' la mappa pulita; il disco coi suoi anelli incisi e l'oro a fasce, coi toni della base"""
    mas = maschere(L); disco, oro = mas[:2]; rho, raggi = ellisse(disco); H, W = disco.shape; yy, xx = np.mgrid[0:H, 0:W]; v = (yy - CENTRO[1]) / raggi[1]; N = N.copy(); tono = np.full((H, W), 1)
    for a in ANELLI_INCISI:
        d = rho - a; tono[(d >= -0.012) & (d < 0.012)] = 0; tono[(d >= 0.012) & (d < 0.03) & (v > 0)] = 2
    tono[disco & ~nd.binary_erosion(disco, structure=np.array([[0, 1, 0], [0, 1, 0], [0, 0, 0]]), iterations=2)] = 0
    N[disco] = np.array(DISCO_SPENTO)[tono[disco]]; anello = oro & (rho <= 1.25); N[anello] = np.array(ORO_SPENTO)[np.digitize(luce(L.astype(float))[anello], [130, 175, 235])]
    return liscia_oro(N, anello, rho, raggi), mas


def main():
    puri = '--puri' in sys.argv
    if puri: sys.argv.remove('--puri')
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    # la mappa accesa: se la mappa ha il disco acceso (base.py l'ha appena riscritta dal disegno) e' lei
    m = np.asarray(Image.open(MAPPA).convert('RGB'))
    if puri: pass
    elif not os.path.exists(ACCESA) or luce(m[int(CENTRO[1]), int(CENTRO[0])].astype(float)) > 200:
        shutil.copy(MAPPA, ACCESA)
    L = np.asarray(Image.open(ACCESA).convert('RGB'))
    I = np.asarray(Image.open(INFERMERIA).convert('RGB'))
    O, mas = pulita(L, m) if puri else spenta(L, I)
    _, (rx, ry) = ellisse(mas[0])                   # i raggi del disco (per il cono di luce della pagina)
    # la mappa spenta: solo dove cambia (fuori resta la mappa com'e', coi ritocchi dell'editor)
    attuale = np.asarray(Image.open(MAPPA).convert('RGB')).copy()
    cambia = (O != (m if puri else L)).any(2)
    attuale[cambia] = O[cambia]
    Image.fromarray(attuale).save(MAPPA)
    os.makedirs(CART, exist_ok=True)
    (dx, dy), d_acc, d_giro = disco_fotogrammi(L, O, mas)
    Image.fromarray(striscia(d_acc)).save(os.path.join(CART, 'disco_accensione.png'))
    Image.fromarray(striscia(d_giro)).save(os.path.join(CART, 'disco_giro.png'))
    # v174 (Bru: "non far accendere i computer lasciali come erano"): i sei computer restano come nel disegno
    consoli = []
    artigli = []
    for nome, poli in ARTIGLI.items():
        if puri:                                  # la sagoma e' quella di prima, misurata sul ricalco
            import pixel_puri as pp
            pz_ = artiglio(pp.mappa('base_proiezione'), poli)
        else: pz_ = artiglio(attuale, poli)
        ys, xs = np.nonzero(pz_)
        ax0, ay0, ax1, ay1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        t = np.dstack([attuale[ay0:ay1, ax0:ax1], np.where(pz_[ay0:ay1, ax0:ax1], 255, 0).astype(np.uint8)])
        f = 'pezzi/base/proiezione/artiglio_%s.png' % nome
        Image.fromarray(t).save(os.path.join(ART, f))
        piedi = []
        for k in range(0, ax1 - ax0, STRISCIA):
            col = pz_[ay0:ay1, ax0 + k:min(ax1, ax0 + k + STRISCIA)].any(1)
            piedi.append(int(ay0 + np.nonzero(col)[0].max() + 1) if col.any() else 0)
        artigli.append({'nome': nome, 'x': ax0, 'y': ay0, 'w': ax1 - ax0, 'h': ay1 - ay0, 'striscia': STRISCIA,
                        'piedi': piedi, 'file': f})
        print('artiglio', nome, (ax0, ay0, ax1, ay1), 'pixel', int(pz_.sum()))
    ap = [ologramma(k, 'apre') for k in range(OLO_AP_N)]
    giro = [ologramma(k, 'giro') for k in range(OLO_N)]
    Image.fromarray(striscia(ap)).save(os.path.join(CART, 'ologramma_apre.png'))
    Image.fromarray(striscia(giro)).save(os.path.join(CART, 'ologramma_giro.png'))
    (lx_, ly_), lente = lente_fotogrammi(attuale if puri else L)
    Image.fromarray(striscia(lente)).save(os.path.join(CART, 'lente.png'))
    for vecchio in ['schermo_giro.png', 'colonna_accensione.png', 'colonna_giro.png'] + \
            ['schermo_%d.png' % i for i in range(1, 7)] + ['fronte.png']:
        if os.path.exists(os.path.join(CART, vecchio)): os.remove(os.path.join(CART, vecchio))
    hd, wd = d_acc[0].shape[:2]
    ox, oy, ox1, oy1 = OLO
    dati = {'_nota': 'Scritto da strumenti/livelli/teletrasporto.py: non toccare a mano.', 'zona': 'base_proiezione',
            # l'ordine: l'ologramma si apre, poi il disco si accende, e i computer uno dopo l'altro
            'tempi': {'ologramma': OLO_AP_N * OLO_AP_MS / 1000, 'disco': ACC_N * ACC_MS / 1000, 'computer': 0.08},
            'disco': {'x': dx, 'y': dy, 'w': wd, 'h': hd, 'accensione': 'pezzi/base/proiezione/disco_accensione.png',
                      'giro': 'pezzi/base/proiezione/disco_giro.png', 'n_acc': ACC_N, 'ms_acc': ACC_MS,
                      'n_giro': GIRO_N, 'ms_giro': GIRO_MS},
            'consoli': consoli,
            'ologramma': {'x': ox, 'y': oy, 'w': ox1 - ox, 'h': oy1 - oy, 'piede': 216,
                          'apre': 'pezzi/base/proiezione/ologramma_apre.png', 'n_ap': OLO_AP_N, 'ms_ap': OLO_AP_MS,
                          'giro': 'pezzi/base/proiezione/ologramma_giro.png', 'n_giro': OLO_N, 'ms_giro': OLO_MS},
            'lente': {'x': lx_, 'y': ly_, 'w': lente[0].shape[1], 'h': lente[0].shape[0], 'n': LENTE_N, 'ms': LENTE_MS,
                      'file': 'pezzi/base/proiezione/lente.png'},
            # davanti al cilindro (i piedi di Lei): li' Invio/Spazio accende e spegne
            'cilindro': CILINDRO,
            'cono': dict(CONO, cx=CENTRO[0], cy=CENTRO[1], rx=float(rx), ry=float(ry)),
            'artigli': artigli}
    with open(os.path.join(ART, 'teletrasporto.json'), 'w') as f:
        json.dump(dati, f)
    print('disco', (dx, dy, wd, hd), 'ologramma', OLO)
    if prove:
        anteprima_olo(L, O, ap, giro, prove)
        anteprima_portale(np.asarray(Image.open(MAPPA).convert('RGB')), (dx, dy), d_acc, d_giro, prove)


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


def anteprima_portale(O, dxy, d_acc, d_giro, out):
    """il portale sulla mappa spenta: l'accensione e due giri, e un foglio di fotogrammi"""
    os.makedirs(out, exist_ok=True)
    X0, Y0, X1, Y1 = 420, 160, 930, 580
    def compon(d):
        m = O.copy()
        dx, dy = dxy
        m[dy:dy + d.shape[0], dx:dx + d.shape[1]] = d
        return m[Y0:Y1, X0:X1]
    fr = [compon(O[dxy[1]:dxy[1] + d_acc[0].shape[0], dxy[0]:dxy[0] + d_acc[0].shape[1]])] * 4
    fr += [compon(d_acc[k]) for k in range(ACC_N)]
    passo = 60
    giri = [compon(d_giro[(t // GIRO_MS) % GIRO_N]) for t in range(0, 6000, passo)]
    fr += giri
    durate = [200] * 4 + [ACC_MS] * ACC_N + [passo] * len(giri)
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
