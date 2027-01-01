"""La grande casa: dall'atrio verso destra la stanza con lo scalone di pietra, oltre la sua porta il ballatoio, oltre l'altra
porta il corridoio di legno che va a sinistra (v225, Bru: "dalla sala grande a destra trovi le scale entrando nella porta
quella parte con l'altra porta entrando ancora nell'altra porta il corridoio verso sinistra"). Tre disegni di Bru, non nel
repo.

  /usr/bin/python3 -I strumenti/livelli/casa_scale.py SCALONE.jpg BALLATOIO.jpg CORRIDOIO.jpg [cartella_prove]     30 s
  /usr/bin/python3 -I strumenti/livelli/casa_scale.py --passi [cartella_prove]     pezzi, passi e json dalle mappe scritte

Poi casa_stanze.py (le uscite) e notte.py --zona per ognuna.

I primi due disegni sono a 1,25 volte il gioco (a 0,8 lastre, carta, finestre e strappi combaciano al pixel con l'atrio della
v215, da cui sono nati): li' si mettono i nostri pezzi, e dal disegno si ricalca solo quello che e' nuovo. Il terzo e' gia'
alla misura di Lei, tranne i quadrati del pavimento: al loro posto il parquet della casa (parquet()). Scale vere: Lei le sale di
fianco, dietro al corrimano ('rampe', modello.html)."""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs            # noqa: E402
import casa_interni as ci    # noqa: E402

ART = bs.ART
CART = 'pezzi/casa/scale/'
NOTA = 'Scritto da strumenti/livelli/casa_scale.py: non toccare a mano.'
NERO = (0, 2, 3)                  # il vuoto attorno alle stanze, come negli altri corridoi della casa


# ---------------------------------------------------------------- arnesi
def poligono(forme, H, W, dx=0, dy=0):
    """i pixel col centro dentro i poligoni"""
    k = 4
    m = np.zeros((H * k, W * k), np.uint8)
    for f in forme:
        cv2.fillPoly(m, [np.round((np.array(f, float) + (dx, dy)) * k - 0.5).astype(np.int32)], 1)
    return m.reshape(H, k, W, k).mean((1, 3)) >= 0.5


def ricalca(img, dentro, colori):
    """base.ricalca sul disegno, con tutta la tavolozza per quello che sta 'dentro' (il resto una tinta sola)"""
    t = img.copy()
    t[~dentro] = np.median(img[dentro], 0).astype(np.uint8)
    bs.H, bs.W = t.shape[:2]
    rare, bs.macchie_rare = bs.macchie_rare, lambda x, tav: tav      # i puntini rari qui sono grana del disegno
    R, _ = bs.ricalca(t, 'casa_scale')
    bs.macchie_rare = rare
    v = R[dentro].reshape(-1, 1, 3)
    R = R.copy(); R[dentro] = ci.riduci_colori(v, colori).reshape(-1, 3)
    return R


def lab(a):
    return cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2LAB).astype(int)


def salva(M, zona):
    M = ci.riduci_colori(M, 250)                                     # l'editor tiene 254 colori per scena
    Image.fromarray(M).save(os.path.join(ART, zona + '.png'))
    return M


# ---------------------------------------------------------------- lo scalone (coordinate dell'atrio; la mappa 32 px piu'
# larga per parte e piu' alta sotto: cosi' i muri con la carta, profondi 54, non coprono niente del disegno)
OX = 32
SCALONE = {'W': 1088, 'H': 672, 'muro': 240, 'terra': 360}
VARCHI_MURO = {'sinistra': (240, 540), 'destra': (360, 540)}
SAGOMA_SCALA = [(578, 208), (598, 208), (598, 215), (753, 140), (753, 130), (774, 130), (774, 178), (781, 178), (781, 108),
                (782, 100), (785, 90), (791, 82), (800, 75), (812, 71), (830, 71), (842, 75), (851, 82), (857, 91),
                (860, 101), (861, 108), (861, 177), (1002, 177), (1002, 362), (578, 362)]
VUOTI_LONTANI = [(598, 222), (753, 148), (753, 171), (598, 246)]     # fra i balaustri dietro si vede la nostra parete
# le casse accatastate contro il muro davanti: il contorno a mano, un filo largo (posate() lo stringe sul disegno)
CASSE = {
    'casse_sx': [(28, 507), (70, 507), (70, 545), (73, 545), (76, 530), (83, 514), (88, 504), (116, 503), (131, 501), (150, 502),
                 (165, 501), (172, 505), (181, 517), (205, 525), (214, 530), (214, 560), (218, 578), (214, 592), (214, 608),
                 (157, 608), (157, 602), (135, 602), (133, 611), (110, 611), (110, 614), (68, 614), (68, 598), (31, 598),
                 (31, 559), (28, 559)],
    'casse': [(218, 548), (229, 548), (229, 537), (268, 537), (268, 548), (276, 548), (276, 533), (287, 521), (320, 521),
              (321, 547), (350, 547), (350, 599), (314, 599), (314, 617), (271, 617), (271, 605), (218, 605)],
    'scatola_sx': [(355, 574), (378, 565), (400, 577), (400, 598), (378, 611), (355, 599)],
    'casse_dx': [(680, 576), (690, 561), (705, 563), (705, 543), (733, 543), (733, 528), (756, 528), (756, 544), (766, 544),
                 (766, 596), (724, 596), (724, 580), (721, 591), (710, 603), (680, 596)],
    'casse_alte': [(771, 517), (783, 517), (783, 497), (817, 497), (817, 517), (830, 517), (830, 575), (818, 575), (818, 600),
                   (796, 611), (772, 600), (772, 575), (771, 575)],
    'telo_botti': [(836, 533), (841, 530), (860, 525), (872, 518), (884, 507), (915, 504), (934, 504), (944, 520), (950, 526),
                   (960, 521), (972, 522), (981, 532), (983, 580), (978, 593), (970, 595), (960, 595), (960, 610), (835, 610),
                   (835, 598), (827, 588), (828, 577), (833, 569), (834, 552)]}


def guscio_scalone(el):
    """l'atrio senza niente (gli stessi pezzi, le stesse lastre), allargato, col muro del passaggio a destra"""
    W, H = SCALONE['W'], SCALONE['H']
    muro, terra = SCALONE['muro'], SCALONE['terra']
    # attorno: un altro atrio con le lastre sulla stessa griglia; in mezzo quello del disegno
    M, toni = ci.guscio(el, dict(ci.ATRIO, W=W, H=H, lato=(OX + ci.ATRIO['lato']) % 40, seme=12))
    A, toni = ci.guscio(el, ci.ATRIO)
    M[:640, OX:OX + 1024] = A
    cella, la, lb, bois = (ci._carica(el, n)[..., :3] for n in ('carta_cella', 'listello_alto', 'listello', 'boiserie'))

    def parete(x0, x1, base):                                         # la parete dell'atrio, con la riga di terra a 'base'
        su = base - muro
        for x in range(x0, x1):
            u = x - OX
            col = A[:muro, 0].copy()                                  # cornice e fasce
            y0c, y_lb = ci.CORNICE + la.shape[0], muro - bois.shape[0] - lb.shape[0]
            col[ci.CORNICE:y0c] = la[:, u % la.shape[1]]
            col[y0c:y_lb] = cella[np.arange(y_lb - y0c) % cella.shape[0], u % cella.shape[1]]
            col[y_lb:y_lb + lb.shape[0]] = lb[:, u % lb.shape[1]]
            col[muro - bois.shape[0]:] = bois[:, u % bois.shape[1]]
            M[su:base, x] = col
            M[:su, x] = toni[0]
    parete(0, OX, muro)
    parete(OX + 1002, W, terra)                                       # il muro di fondo del passaggio, piu' avanti
    M[:terra, OX + 1002:OX + 1004] = toni[0]
    return M, toni


def scalone(D, el):
    W, H = SCALONE['W'], SCALONE['H']
    M, toni = guscio_scalone(el)
    for x in (110, 334, 690, 917):                                    # le finestre: tutte viola, come nel resto della casa
        t = ci._carica(el, 'finestra_viola')
        ci._metti(M, t, OX + x - t.shape[1] // 2, 44)
    nostro = M[:640, OX:OX + 1024].copy()
    a = np.asarray(D.resize((1024, 640), Image.BOX))
    # la scala, il pianerottolo e l'arco
    dentro = poligono([SAGOMA_SCALA], 640, 1024)
    lontani = poligono([VUOTI_LONTANI], 640, 1024)
    d = np.sqrt(((lab(a) - lab(nostro)) ** 2).sum(-1))
    L, r_b = lab(a)[..., 0], a[..., 0].astype(int) - a[..., 2]
    parete = lontani & (r_b > 26)                                     # viola e legno, non pietra
    parete = cv2.morphologyEx(parete.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    x0, y0, x1, y1 = 560, 60, 1010, 370
    R = ricalca(a[y0:y1, x0:x1], (dentro & ~parete)[y0:y1, x0:x1], 26)
    m = (dentro & ~parete)[y0:y1, x0:x1]
    M[y0:y1, OX + x0:OX + x1][m] = R[m]
    # le casse, coi loro bordi veri
    x0, y0, x1, y1 = 20, 490, 992, 620
    forme = {n: posata(a, nostro, poligono([p], 640, 1024)) for n, p in CASSE.items()}
    q = np.any(list(forme.values()), 0)[y0:y1, x0:x1]
    R = ricalca(a[y0:y1, x0:x1], q, 40)
    M[y0:y1, OX + x0:OX + x1][q] = R[q]
    # la passatoia dell'atrio finisce qui, col suo capo strappato (era nel salotto, prima di queste stanze)
    p = np.rot90(ci._carica(el, 'passatoia'), -1)[:, ::-1][:, -150:]
    ci._metti(M, p, 0, ci.RACCORDO - p.shape[0] // 2)
    ci.muri_carta(M, VARCHI_MURO, el, 'carta_cella', toni)
    M[:SCALONE['terra'], OX + 1002:OX + 1004] = toni[0]
    M = salva(M, 'casa_scalone')
    return M, forme


def posata(a, nostro, grezza):
    """una cosa posata sul nostro pavimento: dal bordo grezzo in dentro finche' il disegno e' come il pavimento, poi via i
    pixel chiari rimasti sull'orlo (il contorno del disegno e' scuro)"""
    d = np.sqrt(((lab(a) - lab(nostro)) ** 2).sum(-1))
    L = lab(a)[..., 0]
    fuori = ~grezza
    croce = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
    for _ in range(6):
        n = (cv2.dilate(fuori.astype(np.uint8), croce) > 0) & ((d < 11) | (L > 178)) & ~fuori
        if not n.any():
            break
        fuori |= n
    s = ~fuori
    for _ in range(2):
        orlo = s & ~(cv2.erode(s.astype(np.uint8), croce, borderValue=0) > 0)
        s &= ~(orlo & (L > 150))
    n, lb, st, _ = cv2.connectedComponentsWithStats(s.astype(np.uint8), connectivity=4)
    s = np.isin(lb, [k for k in range(1, n) if st[k, 4] >= 60])
    f = cv2.connectedComponentsWithStats((~s).astype(np.uint8), connectivity=4)       # i buchi dentro si chiudono
    return ~np.isin(f[1], [k for k in range(1, f[0]) if f[2][k, 4] >= 400])


# ---------------------------------------------------------------- il ballatoio (il disegno a 0,8: 1024x640)
FINESTRE_9 = [(472, 44), (655, 44), (882, 44), (202, 160)]            # l'angolo in alto a sinistra della finestra viola
CARTA_DRITTA = (183, 136, 293, 236)
CARTA_SCALA = [(306, 136), (430, 27), (430, 121), (306, 235)]         # la carta lungo la scala, inclinata come lei
STRAPPI_SCALA = [[(364, 129), (376, 112), (374, 100), (384, 80), (390, 86), (391, 122), (380, 122), (372, 130)],
                 [(326, 206), (327, 184), (334, 168), (339, 168), (338, 184), (331, 206)]]
ARCO_9 = [(781, 178), (781, 108), (785, 92), (792, 82), (800, 75), (812, 71), (830, 71), (842, 75), (851, 82), (858, 92),
          (862, 108), (862, 178)]


def ballatoio(D, el):
    W, H = 1024, 640
    a = np.asarray(D.resize((W, H), Image.BOX))
    A, toni = ci.guscio(el, ci.ATRIO)
    arco = poligono([ARCO_9], H, W)
    vuoto = a.max(2) < 22
    n, lb, st, _ = cv2.connectedComponentsWithStats(vuoto.astype(np.uint8), connectivity=4)
    vuoto = np.isin(lb, [k for k in range(1, n) if st[k, 4] >= 700]) & ~arco
    vuoto[5:, 1013:] = True                                            # a destra un avanzo del muro dell'atrio, senza senso
    # la parete del ballatoio e' quella dell'atrio (stesse righe, stessi strappi)
    muro = np.zeros((H, W), bool); muro[14:118, 443:1002] = True; muro &= ~arco
    dritta = np.zeros((H, W), bool); x0, y0, x1, y1 = CARTA_DRITTA; dritta[y0:y1, x0:x1] = True
    strappi = poligono(STRAPPI_SCALA, H, W)
    inclinata = poligono([CARTA_SCALA], H, W)
    fin = ci._carica(el, 'finestra_viola')
    finestre = np.zeros((H, W), bool)
    for x, y in FINESTRE_9:
        finestre[y:y + fin.shape[0], x:x + fin.shape[1]] |= fin[..., 3] > 127
    dentro = ~(muro | dritta | (inclinata & ~strappi) | vuoto | finestre)
    M = ricalca(a, dentro, 150)
    # il giallo delle tende che sporge da quelle viola: la boiserie di fianco (si ripete ogni 20 px)
    for x0, x1, y0, y1, da in ((472, 490, 118, 148, -20), (524, 543, 118, 148, 20), (882, 900, 118, 148, -20),
                               (934, 953, 118, 148, 20), (203, 222, 236, 261, -20), (250, 270, 236, 261, 20)):
        M[y0:y1, x0:x1] = M[y0:y1, x0 + da:x1 + da]
    M[muro] = A[:H][muro]
    cella = ci._carica(el, 'carta_cella')[..., :3]
    yy, xx = np.mgrid[:H, :W]
    M[dritta] = cella[(yy[dritta] - 136) % 16, xx[dritta] % 16]
    # la carta che sale con la scala: la stessa cella, ogni colonna alzata col pendio, scurita come nel disegno
    q = inclinata & ~strappi
    ombra = np.median(a[q], 0) / np.median(a[dritta & ~finestre], 0)
    su = np.round((xx - 306) * (235 - 121) / (430.0 - 306)).astype(int)
    M[q] = np.round(cella[(yy + su)[q] % 16, xx[q] % 16] * ombra).astype(np.uint8)
    # la carta staccata lungo la scala: dove il disegno e' ancora viola, la carta
    r, g, b = (a[..., i].astype(int) for i in range(3))
    carta = strappi & (r - g > 24) & (b - g > 4)
    M[carta] = np.round(cella[(yy + su)[carta] % 16, xx[carta] % 16] * ombra).astype(np.uint8)
    for x, y in FINESTRE_9:
        ci._metti(M, fin, x, y)
    # il capo destro: la cornice di legno scende fino in fondo, oltre c'e' il vuoto
    M[124:360, 1002:1013] = M[60:61, 1002:1013]
    M[vuoto] = NERO
    M = salva(M, 'casa_ballatoio')
    return M


# ---------------------------------------------------------------- il corridoio di legno (il disegno com'e': 1344x756), col
# pavimento delle altre stanze: i quadrati del disegno erano quasi il doppio (v226, Bru: "puoi mettere le stesse mattonelle di
# legno nel corridoio invece di uelle grandi?"). Rettangoli: (riga, fino a, colonna, fino a)
TERRA_7 = {'sopra': [(212, 278, 0, 603), (278, 282, 259, 603), (282, 285, 519, 603), (285, 291, 525, 603), (291, 332, 540, 603)],
           'sotto': [(421, 487, 269, 377), (487, 560, 269, 1208), (560, 756, 1076, 1208)]}
# i pilastrini (e il primo gradino) col loro contorno scuro, riga per riga: restano del disegno
PILASTRINI_7 = [(231, 244, 260, 276), (244, 271, 261, 275), (271, 274, 260, 277), (274, 282, 259, 277),
                (231, 243, 502, 519), (243, 244, 502, 518), (244, 271, 502, 517), (271, 273, 502, 518), (273, 277, 502, 519),
                (277, 284, 502, 520), (284, 287, 502, 527), (287, 291, 502, 525),
                (291, 308, 525, 542), (308, 330, 525, 540), (330, 332, 525, 541), (332, 347, 525, 543),
                (420, 431, 375, 400), (431, 434, 376, 400), (434, 475, 377, 400), (475, 483, 375, 400), (483, 487, 374, 400),
                (487, 489, 375, 399), (489, 490, 375, 398)]
CORRIMANI_7 = [(237, 239, 276, 502), (297, 299, 542, 603)]            # il filo scuro sopra i due corrimani diritti
# dove cade una fuga: di sopra due caselle intere accanto al muro, di sotto il ramo che scende tagliato uguale ai due lati
FUGHE_7 = {'sopra': (568, 211, 5), 'sotto': (1088, 487, 6)}           # x, y, seme
SANE_7 = {0: 4, 1: 4, 2: 4, 4: 4, 5: 3, 15: 3, 8: 1}                  # le caselle intere del parquet, e quanto spesso
BUCO_7 = 8                                                           # quella col nodo scuro: mai due vicine
# l'ombra dei muri di lato (e di quello sotto le scale) misurata sul disegno: quanto scurisce contro il muro; a 45 px finisce
OMBRE_7 = [((268, 418), (268, 560), 0.25), ((1209, 485), (1209, 756), 0.25), ((1074, 600), (1074, 756), 0.1),
           ((604, 210), (604, 332), 0.22), ((268, 420), (376, 420), 0.2)]


def zone(l, H, W):
    m = np.zeros((H, W), bool)
    for y0, y1, x0, x1 in l:
        m[y0:y1, x0:x1] = True
    return m


def parquet(M, el):
    """i quadrati grandi del disegno diventano quelli del parquet della casa, anche fra i balaustri"""
    H, W = M.shape[:2]
    M, L = M.copy(), lum(M)
    ringhiere = STANZE['casa_corridoio_alto']['ringhiere']
    fermo = zone(PILASTRINI_7 + CORRIMANI_7, H, W)
    for R in ringhiere.values():
        fermo |= sagoma(R, L)
    p = el['parquet']; P = p['passo']
    strip = np.asarray(Image.open(os.path.join(ART, p['file'])).convert('RGB'))
    # l'ombra dei muri, e quella piu' leggera dietro le ringhiere (nel disegno 0,89), a gradini del 4%: non si vedono
    luce = np.ones((H, W))
    for a, b, quanto in OMBRE_7:
        muro = np.ones((H, W), np.uint8)
        cv2.line(muro, a, b, 0)
        d = np.clip(cv2.distanceTransform(muro, cv2.DIST_L2, 5) / 45.0, 0, 1)
        luce *= 1 - quanto * (1 - d * d * (3 - 2 * d))
    luce[zone([(247, 272, 276, 502), (307, 333, 540, 604)], H, W)] *= 0.89
    luce = np.maximum(np.round(luce / 0.04) * 0.04, 0.64)[..., None] ** np.array([0.88, 1.06, 1.0])      # l'ombra tira al rosso
    for nome, (x0, y0, seme) in FUGHE_7.items():
        rng = np.random.default_rng(seme)
        T, prima = np.zeros_like(M), {}
        for j in range(-(y0 // P) - 1, (H - y0) // P + 1):
            for i in range(-(x0 // P) - 1, (W - x0) // P + 1):
                scelta = [k for k in SANE_7 if k not in (prima.get((i - 1, j)), prima.get((i, j - 1)))
                          and (k != BUCO_7 or all(abs(i - a) + abs(j - b) > 8 for (a, b), v in prima.items() if v == k))]
                peso = np.array([SANE_7[k] for k in scelta], float)
                k = prima[i, j] = int(rng.choice(scelta, p=peso / peso.sum()))
                x, y = x0 + i * P, y0 + j * P
                a, b, c, e = max(0, y), min(H, y + P), max(0, x), min(W, x + P)
                if a < b and c < e:
                    T[a:b, c:e] = strip[a - y:b - y, k * P + c - x:k * P + e - x]
        if nome == 'sotto':                                            # contro i muri la riga scura c'e' gia': e' la loro
            T[487, 398:] = T[488, 398:]
            T[559, :1076] = T[558, :1076]
        q = zone(TERRA_7[nome], H, W) & ~fermo
        M[q] = np.round(T[q] * luce[q])
    return M


def corridoio(D, el):
    a = np.asarray(D)
    vuoto = a.max(2) < 22
    n, lb, st, _ = cv2.connectedComponentsWithStats(vuoto.astype(np.uint8), connectivity=4)
    vuoto = np.isin(lb, [k for k in range(1, n) if st[k, 4] >= 3000])
    M = ricalca(a, ~vuoto, 120)
    M[vuoto] = NERO
    M = salva(parquet(M, el), 'casa_corridoio_alto')
    return M


# ---------------------------------------------------------------- le ringhiere: fra i balaustri si vede dietro
# il mezzo di ogni balaustro e la riga della base; 'fianchi': quanto sporge a sinistra e a destra del mezzo, riga per riga
# dalla prima indicata (letti sulla mediana di tutti i balaustri); il contorno vero si cerca li' attorno, scuro sotto 'soglia'
def _righe(testo):
    return [tuple(int(v) for v in q.split(',')) for q in testo.split()]


BAL_PIETRA = (-24, _righe('4,3 4,2 3,2 3,2 3,2 2,2 2,1 3,1 3,2 3,2 4,2 4,2 4,3 4,3 4,3 4,2 3,2 3,2 3,2'))
BAL_SCALONE = (-26, _righe('4,2 4,2 4,2 4,2 4,2 3,1 3,1 2,1 2,1 3,1 3,1 3,2 4,2 4,3 4,3 4,3 4,3 4,3 3,2 3,2 4,2 5,3 5,3 5,3 5,2 4,1'))
BAL_SCALA_9 = (-28, _righe('4,3 4,3 4,3 4,3 4,3 4,3 4,3 4,2 3,3 2,1 2,1 2,1 2,2 2,2 3,3 3,3 4,3 4,3 4,3 3,3 3,3 2,3 2,3 3,3 4,3 4,3 4,2 4,1'))
BAL_BALCONE = (-24, _righe('5,3 5,3 4,2 3,2 3,1 3,1 3,1 3,1 3,1 3,2 4,2 4,3 4,3 4,3 4,3 4,3 3,2 3,2 4,2'))
BAL_LEGNO = (-34, _righe('4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 4,1 '
                          '4,1 4,2 5,2 5,2 5,2 5,2 5,2 5,2'))
BAL_SOPRA = (-27, _righe('3,4 3,4 3,4 2,4 2,4 1,3 1,3 1,3 1,3 1,4 1,4 1,4 1,4 1,4 1,4 1,4 1,4 1,4 2,4 2,4 2,4 2,4 2,4'))
BAL_CIMA = (-27, _righe('4,3 4,3 4,3 4,3 3,3 3,2 3,2 2,2 2,2 3,2 3,2 3,2 3,2 3,2 3,2 3,3 3,3 3,3 3,3 3,2 3,2 3,3 3,3 3,3'))


def vuoti(L, bal, posti, soglia, righe=None, scala=None, scuri=0, tranne=()):
    """i pixel fra i balaustri. righe: (dalla riga, alla riga) della ringhiera dritta. scala: (sotto il corrimano: x, y,
    pendio; il fondo: ('gradini', quanto sopra la base, da, a) o ('linea', x, y, pendio)). scuri: sotto questa luminosita' un
    pixel e' il bordo del gradino, non un vuoto. tranne: le colonne dei pilastrini in mezzo"""
    H, W = L.shape
    yy, xx = np.mgrid[:H, :W]
    x0, x1 = posti[0][0] - 7, posti[-1][0] + 7
    if righe:
        m = (yy >= righe[0]) & (yy <= righe[1])
        x0, x1 = righe[2], righe[3]
    else:
        (sx, sy, sp), fondo = scala
        m = yy >= sy + sp * (xx - sx)
        if fondo[0] == 'linea':
            m &= yy < fondo[2] + fondo[3] * (xx - fondo[1])
        else:
            g = np.zeros((H, W), bool)
            for (x, y), dopo in zip(posti, [q[0] + fondo[2] for q in posti[1:]] + [posti[-1][0] + fondo[3]]):
                g[:y - fondo[1], x + fondo[2]:dopo] = True
            m &= g
    m &= (xx >= x0) & (xx <= x1)
    da, fianchi = bal
    for x, y in posti:
        for i, lati in enumerate(fianchi):
            r = y + da + i
            fin = []
            for verso, k in zip((-1, 1), lati):
                v = [q for q in (k + 1, k, k - 1) if L[r, x + verso * q] < soglia]
                fin.append(v[0] if v else k)
            m[r, x - fin[0]:x + fin[1] + 1] = False
    m &= L >= scuri
    for p0, p1 in tranne:
        m[:, p0:p1] = False
    # i puntini rimasti in mezzo al vuoto, e i vuoti di pochi pixel
    n, lb, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), connectivity=4)
    m |= np.isin(lb, [k for k in range(1, n) if st[k, 4] < 8])
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
    return np.isin(lb, [k for k in range(1, n) if st[k, 4] >= 6])


def dal_contorno(m, L, soglia):
    """sopra il corrimano resta un filo di quello che c'e' dietro: ogni colonna comincia dal contorno, scuro, che corre
    diritto (una riga scura del pavimento che lo tocca non e' sua)"""
    m = m.copy()
    xs = np.nonzero(m.any(0))[0]
    ys = []
    for x in xs:
        y = int(np.nonzero(m[:, x])[0][0])
        scuro = [k for k in range(6) if L[y + k, x] < soglia]
        ys.append(y + (scuro[0] if scuro else 0))
    ys = np.array(ys, float)
    buone = np.ones(len(xs), bool)
    for _ in range(6):                                                 # la retta del contorno, senza quelle fuori posto
        p = np.polyfit(xs[buone], ys[buone], 1)
        q = ys - np.polyval(p, xs)
        buone = np.abs(q - np.median(q[buone])) < 1.0
    for x, y, d in zip(xs, ys, np.polyval(p, xs)):
        m[:int(y if abs(y - d) <= 0.8 else round(d)), x] = False
    return m


def lum(M):
    return M.astype(float) @ np.array([.3, .59, .11])


def sagoma(R, L, dx=0):
    """una ringhiera di STANZE senza i vuoti fra i balaustri; L = la luminosita' della mappa"""
    m = poligono(sposta([R['forma']], dx), *L.shape)
    if 'vuoti' in R:
        V = dict(R['vuoti'])
        V['posti'] = [(x + dx, y) for x, y in V['posti']]
        if V.get('righe'):
            a, b, c, d = V['righe']; V['righe'] = (a, b, c + dx, d + dx)
        if V.get('scala'):
            (x, y, p), g = V['scala']
            V['scala'] = ((x + dx, y, p), g if g[0] == 'gradini' else (g[0], g[1] + dx) + tuple(g[2:]))
        V['tranne'] = [(a + dx, b + dx) for a, b in V.get('tranne', ())]
        m = dal_contorno(m & ~vuoti(L, **V), L, V['soglia'])
    return m


# ---------------------------------------------------------------- i pezzi, i passi, le rampe
def rett(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def sposta(forme, dx):
    return [[(x + dx, y) for x, y in f] for f in forme]


def linea(x, y, p):
    return lambda q: y + p * (q - x)


STANZE = {}
STANZE['casa_scalone'] = {
    'nome': 'La sala dello scalone', 'dx': OX,
    # le ringhiere (dove sta, i vuoti) a strisce o intere, con la riga di terra
    'ringhiere': {
        'corrimano': {'forma': [(598, 316), (754, 241), (754, 288), (598, 362)],
                      'vuoti': dict(bal=BAL_SCALONE, soglia=90, posti=[(604, 350), (617, 343), (630, 337), (643, 330), (656, 324), (669, 318), (682, 311), (696, 304), (709, 298), (722, 292), (735, 285), (748, 279)],
                                    scala=((604, 325.8, -0.493), ('gradini', 5, -7, 6))),
                      'strisce': (linea(598, 361, -0.47), 0.47, 362)},
        'balaustra': {'forma': rett(774, 237, 980, 290), 'piede': 281,
                      'vuoti': dict(bal=BAL_PIETRA, soglia=130, posti=[(780 + d, 272) for d in (0, 13, 27, 41, 55, 69, 82, 96, 110, 124, 137, 151, 165, 179, 193)],
                                    righe=(248, 266, 774, 979))}},
    'pezzi': {'pilastrino_giu': (rett(579, 311, 600, 362), 361), 'pilastrino_su': (rett(754, 229, 774, 290), 281),
              'pilastrino_dx': (rett(979, 229, 999, 290), 281), 'pilastrino_dietro': (rett(579, 208, 598, 259), 259)},
    'cose': {'casse_sx': 604, 'casse': 606, 'scatola_sx': 602, 'casse_dx': 594, 'casse_alte': 602, 'telo_botti': 603},
    'pavimento': [[(-32, 248), (579, 248), (579, 366), (1056, 366), (1056, 536), (998, 536), (998, 612), (26, 612), (26, 536), (-32, 536)],
                  [(576, 262), (598, 262), (755, 187), (755, 270), (600, 345), (576, 345)],          # la scala
                  rett(752, 187, 995, 264), rett(804, 158, 838, 190)],                                 # in cima, la porta
    'chiusi_passi': [rett(577, 348, 602, 366), rett(576, 200, 600, 262), rett(752, 170, 776, 184), rett(752, 266, 776, 292),
                     # le casse: dietro ci si passa solo finche' si vede la testa
                     [(26, 550), (66, 550), (88, 546), (182, 546), (214, 566), (220, 580), (278, 566), (352, 566), (352, 620), (26, 620)],
                     [(354, 588), (378, 580), (402, 588), (402, 602), (378, 612), (354, 602)],
                     [(680, 586), (702, 574), (770, 574), (770, 540), (832, 540), (832, 576), (846, 552), (936, 550), (984, 566), (984, 612), (680, 612)]],
    'rampe': [(598, 754, 254, 348, -0.48)],
    'partenza': (100, 420), 'verso': (1, 0),
    'finestre': [(110, 240, None), (334, 240, None), (690, 205, [(598, 256), (754, 182), (754, 262), (598, 340)]), (917, 177, rett(754, 170, 1002, 268))],
    'interno': {'muro': 240, 'varchi': VARCHI_MURO},
    'uscite': {'sinistra': {'rett': [0, 248, 16, 536], 'entrata': [28, None], 'verso': [1, 0]},
               'destra': {'rett': [1072, 368, 1088, 536], 'entrata': [1060, None], 'verso': [-1, 0]},
               'porta': {'rett': [835, 156, 871, 172], 'entrata': [853, 202], 'verso': [0, 1]}}}
STANZE['casa_ballatoio'] = {
    'nome': 'Il ballatoio', 'dx': 0,
    'ringhiere': {
        'corrimano': {'forma': [(342, 313), (430, 240), (430, 297), (342, 369)],
                      'vuoti': dict(bal=BAL_SCALA_9, soglia=72, posti=[(347, 345), (357, 336), (368, 327), (379, 318), (390, 308), (401, 299), (412, 289), (423, 280)],
                                    scala=((347, 322.2, -0.855), ('linea', 347, 338.7, -0.855))),
                      'strisce': (linea(342, 368, -0.82), 0.86, 380)},
        'balaustra': {'forma': rett(449, 237, 981, 290), 'piede': 281,
                      'vuoti': dict(bal=BAL_BALCONE, soglia=62, posti=[(x, 272) for x in (455, 468, 482, 496, 510, 524, 537, 551, 565, 579, 610, 624, 638, 652, 665, 679, 693, 706, 720, 734, 748, 780, 794, 808, 822, 835, 849, 863, 877, 890, 904, 918, 932, 945, 959, 973)],
                                    righe=(248, 266, 450, 979), tranne=((586, 606), (754, 774)))},
        # il corrimano davanti scende verso di noi: a fasce, ognuna col suo punto a terra
        'mano': {'forma': rett(329, 335, 337, 441), 'fasce': (8, 28, 45)}},
    'pezzi': {'pilastrino_giu': (rett(323, 310, 343, 363), 363), 'pilastrino_1': (rett(430, 230, 450, 290), 281),
              'pilastrino_2': (rett(586, 230, 606, 290), 281), 'pilastrino_3': (rett(754, 230, 774, 290), 281), 'pilastrino_4': (rett(980, 230, 1000, 290), 281),
              'pilastrino_davanti': (rett(322, 439, 343, 490), 490),
              'scatola': ([(454, 547), (475, 537), (498, 548), (498, 570), (476, 580), (454, 569)], 572)},
    'cose': {},
    'pavimento': [rett(34, 322, 329, 358), rett(222, 300, 329, 358),                                    # il piano di mezzo
                  [(327, 284), (345, 270), (431, 196), (431, 264), (345, 338), (327, 344)],             # la scala
                  rett(428, 188, 998, 264), rett(804, 158, 838, 190),                                   # il ballatoio, la porta
                  rett(187, 356, 322, 484), rett(187, 480, 498, 574), rett(268, 570, 374, 640)],        # i gradini, sotto
    'chiusi_passi': [rett(320, 348, 345, 378), rett(318, 474, 346, 494), rett(345, 400, 502, 523),
                     [(451, 560), (475, 549), (500, 560), (500, 572), (476, 582), (451, 572)],
                     rett(556, 160, 706, 201), rett(512, 213, 532, 236), rett(610, 218, 646, 237),      # le casse, i buchi
                     rett(212, 314, 252, 334), rett(108, 344, 132, 356)],
    'rampe': [(330, 430, 272, 350, -0.86)],
    'partenza': (321, 596), 'verso': (0, -1),
    'finestre': [(507, 177, rett(434, 170, 1002, 268)), (690, 177, rett(434, 170, 1002, 268)), (917, 177, rett(434, 170, 1002, 268)),
                 (237, 296, [(0, 290), (329, 290), (329, 476), (502, 476), (502, 580), (380, 580), (380, 640), (261, 640), (261, 580), (181, 580), (181, 361), (0, 361)])],
    'interno': {'muro': 296, 'chiaro': 1.4, 'chiusi': [[0, 90, 118, 425]]},
    'uscite': {'sotto': {'rett': [262, 624, 380, 640], 'entrata': [321, 604], 'verso': [0, -1]},
               'porta': {'rett': [803, 156, 839, 172], 'entrata': [821, 202], 'verso': [0, 1]}}}
STANZE['casa_corridoio_alto'] = {
    'nome': 'Il corridoio di legno', 'dx': 0,
    'ringhiere': {
        'corrimano': {'forma': [(396, 417), (525, 296), (525, 364), (396, 490)],
                      'vuoti': dict(bal=BAL_LEGNO, soglia=45, scuri=60, posti=[(401, 459), (414, 447), (427, 434), (440, 422), (453, 409), (466, 397), (479, 384), (492, 372), (505, 359), (518, 347)],
                                    scala=((401, 430, -0.955), ('gradini', 1, -7, 6))),
                      'strisce': (linea(396, 489, -0.96), 0.96, 490)},
        'balaustra': {'forma': rett(276, 236, 503, 281), 'piede': 281,
                      'vuoti': dict(bal=BAL_SOPRA, soglia=45, posti=[(x, 275) for x in (287, 304, 320, 336, 353, 369, 385, 401, 418, 434, 450, 466, 482, 497)],
                                    righe=(248, 270, 276, 502))},
        'balaustra_cima': {'forma': rett(541, 296, 605, 341), 'piede': 340,
                           'vuoti': dict(bal=BAL_CIMA, soglia=45, posti=[(556, 335), (572, 335), (589, 335)], righe=(308, 331, 541, 603))}},
    'pezzi': {'pilastrino_giu': ([(376, 417), (396, 417), (396, 431), (395, 431), (395, 474), (398, 480), (398, 490), (374, 490), (374, 480), (377, 474), (377, 431), (376, 431)], 490),
              'pilastrino_sx': ([(260, 231), (276, 231), (276, 244), (275, 244), (275, 270), (277, 272), (277, 280), (260, 280)], 280),
              'pilastrino_dx': ([(502, 231), (519, 231), (519, 244), (517, 244), (517, 273), (520, 276), (520, 287), (502, 287)], 286),
              'pilastrino_cima': (rett(525, 291, 542, 347), 346)},
    'cose': {},
    'pavimento': [rett(0, 218, 258, 274), rett(256, 218, 520, 266), rett(516, 218, 599, 327),          # sopra, in cima
                  [(372, 424), (384, 420), (525, 294), (545, 294), (545, 330), (524, 333), (401, 450), (398, 468), (372, 470)],
                  rett(276, 426, 376, 556), rett(276, 496, 1202, 555), rett(1083, 496, 1202, 756)],     # sotto, il passaggio
    'chiusi_passi': [rett(371, 473, 401, 494), rett(500, 268, 522, 288), rett(523, 334, 544, 350)],
    'rampe': [(384, 525, 406, 475, -0.945)],
    'partenza': (1142, 700), 'verso': (0, -1),
    'finestre': [],
    'interno': {'muro': 487, 'chiaro': 1.75},
    'uscite': {'sotto': {'rett': [1076, 740, 1210, 756], 'entrata': [1142, 716], 'verso': [0, -1]},
               'sinistra': {'rett': [0, 212, 16, 278], 'entrata': [28, None], 'verso': [1, 0]}}}


def scrivi(zona, M, forme, prove):
    """i pezzi (con la terra dietro che si vede fra i balaustri), dove si cammina, il json"""
    S = STANZE[zona]
    H, W = M.shape[:2]
    dx, L = S['dx'], lum(M)
    cart = CART + zona[5:] + '/'
    os.makedirs(os.path.join(ART, cart), exist_ok=True)
    pezzi, usati = [], set()

    def taglia(nome, m, piede, x0=None, x1=None):
        ys, xs = np.nonzero(m)
        X0, X1, Y0, Y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        q = np.zeros((Y1 - Y0, X1 - X0, 4), np.uint8)
        q[..., :3], q[..., 3] = M[Y0:Y1, X0:X1], m[Y0:Y1, X0:X1] * 255
        q[q[..., 3] == 0] = 0
        Image.fromarray(q).save(os.path.join(ART, cart, nome + '.png')); usati.add(nome + '.png')
        px = (X1 - X0) // 2
        pezzi.append([cart + nome + '.png', int(X0 + px), int(piede), int(px), int(piede - Y0)])

    if forme is None:                                                  # --passi: le sagome delle casse dai pezzi scritti
        with open(os.path.join(ART, zona + '_pezzi.json')) as f:
            vecchi = {os.path.basename(p[0])[:-4]: p for p in json.load(f)['pezzi']}
        forme = {}
        for n in S['cose']:
            f, x, y, px, py = vecchi[n]
            a = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))[..., 3] > 127
            m = np.zeros((H, W), bool); m[y - py:y - py + a.shape[0], x - px:x - px + a.shape[1]] = a
            forme[n] = m
    else:
        forme = {n: np.pad(m, ((0, H - m.shape[0]), (dx, W - m.shape[1] - dx))) for n, m in forme.items()}
    veduta = {}
    for nome, R in S['ringhiere'].items():
        m = veduta[nome] = sagoma(R, L, dx)
        if 'strisce' in R:
            bordo, pendio, fine = R['strisce']
            xs = np.nonzero(m.any(0))[0]
            for i, x in enumerate(range(xs.min(), xs.max() + 1, 4)):
                q = np.zeros_like(m); q[:, x:x + 4] = m[:, x:x + 4]
                taglia('%s_%02d' % (nome, i), q, min(fine, int(round(bordo(x + 2 - dx) + pendio * 24 + 3))))
        elif 'fasce' in R:
            passo, h0, h1 = R['fasce']
            ys = np.nonzero(m.any(1))[0]
            for i, y in enumerate(range(ys.min(), ys.max() + 1, passo)):
                q = np.zeros_like(m); q[y:y + passo] = m[y:y + passo]
                k = (y - ys.min()) / float(ys.max() - ys.min())
                taglia('%s_%02d' % (nome, i), q, int(round(y + passo + h0 + (h1 - h0) * k)))
        else:
            taglia(nome, m, R['piede'])
    for nome, (f, piede) in S['pezzi'].items():
        veduta[nome] = poligono(sposta([f], dx), H, W)
        taglia(nome, veduta[nome], piede)
    for nome, piede in S['cose'].items():
        veduta[nome] = forme[nome]
        taglia(nome, forme[nome], piede)
    pezzi += S.get('altri', [])                                         # pezzi non ritagliati dalla mappa (i lampadari)
    for f in os.listdir(os.path.join(ART, cart)):                       # i ritagli di prima che non servono piu'
        if f.endswith('.png') and f not in usati:
            os.remove(os.path.join(ART, cart, f))
    ok = poligono(sposta(S['pavimento'], dx), H, W) & ~poligono(sposta(S['chiusi_passi'], dx), H, W)
    n, lb = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4)
    ok = lb == lb[S['partenza'][1], S['partenza'][0]]
    for u in S['uscite'].values():
        x0, y0, x1, y1 = u['rett']
        assert ok[y0:y1, x0:x1].any(), (zona, u)
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, zona + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, zona + '_prato.png'))
    for coda, voce in (('fiori', []), ('pezzi', pezzi)):
        with open(os.path.join(ART, '%s_%s.json' % (zona, coda)), 'w') as f:
            json.dump({'_nota': NOTA, coda: voce}, f)
    fin = [['pezzi/casa/interni/finestra_viola.png', x + dx - 35, y, {'muro': terra, 'zona': sposta([z], dx)[0] if z else None}]
           for (x, terra, z), y in zip(S['finestre'], S.get('alte', [44] * 9))]
    meta = {'_nota': NOTA + ' Dal disegno di Bru.', 'nome': S['nome'], 'mappa': zona + '.png', 'scala': 1, 'pixel': 1,
            'ingrandimento': 2, 'pezzi': zona + '_pezzi.json', 'passi': zona + '_passi.png', 'prato': zona + '_prato.png',
            'fiori': zona + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']), 'verso': list(S['verso']),
            'nuvole': False, 'grotta': True,
            'rampe': [{'x0': x0 + dx, 'x1': x1 + dx, 'alto': a, 'basso': b, 'pende': p} for x0, x1, a, b, p in S['rampe']],
            'interno': dict(S['interno'], finestre=fin, figure=True),
            'stanze': [{'nome': S['nome'], 'rett': [0, 0, W, H]}]}
    if zona != 'casa_scalone':
        meta['fondo'] = list(NERO)
    if S.get('botola'):                                                 # l'anta della botola che si apre (casa_botola.py)
        meta['botola'] = S['botola'](prove)
    if S.get('tappeto'):                                                # quello sopra la botola (casa_tappeto.py)
        meta['tappeto'] = S['tappeto']()
    with open(os.path.join(ART, zona + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    print(zona, (W, H), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)), 'pezzi', len(pezzi), 'passi', int(ok.sum()))
    if prove:
        v = M.copy()
        v[~ok] = (v[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        for u in S['uscite'].values():
            x0, y0, x1, y1 = u['rett']
            v[y0:y1, x0:x1] = (v[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, zona + '_passi.png'))
        v = np.full_like(M, (255, 0, 255))
        for m in veduta.values():
            v[m] = M[m]
        Image.fromarray(v).save(os.path.join(prove, zona + '_pezzi.png'))


STANZE['casa_ballatoio']['alte'] = [44, 44, 44, 160]


def leggi(zona):
    return np.asarray(Image.open(os.path.join(ART, zona + '.png')).convert('RGB'))


def main():
    if sys.argv[1] == '--passi':
        prove = sys.argv[2] if len(sys.argv) > 2 else None
        if prove:
            os.makedirs(prove, exist_ok=True)
        for zona in STANZE:
            scrivi(zona, leggi(zona), None, prove)
        return
    prove = sys.argv[4] if len(sys.argv) > 4 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    D8, D9, D7 = (Image.open(p).convert('RGB') for p in sys.argv[1:4])
    assert D8.size == D9.size == (1280, 800) and D7.size == (1344, 756), (D8.size, D9.size, D7.size)
    with ProcessPoolExecutor(3) as esegui:                              # i tre ricalchi insieme
        a, b, c = esegui.submit(scalone, D8, el), esegui.submit(ballatoio, D9, el), esegui.submit(corridoio, D7, el)
        scrivi('casa_scalone', *a.result(), prove)
        scrivi('casa_ballatoio', b.result(), {}, prove)
        scrivi('casa_corridoio_alto', c.result(), {}, prove)


if __name__ == '__main__':
    main()
