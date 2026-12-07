"""Il lago sotto la cascata, nella scena dell'albero (Bru, con due immagini di altri autori da cui si prendono solo
l'impostazione e la tecnica: "siccome a destra non si va, fai che tutta la parte a destra e' occupata da un lago ...
il laghetto sotto la cascata"; "rifacciamo proprio il fiume e la cascata sopra").

  - la rupe a destra (da x RUPE_X0 al bordo) piu' alta (FACCIA), con la stessa roccia di tutte le nostre rupi
    (scene_pianure.rupe), coerente col resto della scena;
  - sotto la rupe il lago: dalla riva di sinistra (mossa) fino al bordo della mappa a destra e giu' fino alla riva in
    basso, dove l'acqua esce nel ruscello che va al ruscello di Radenna (com'era). L'acqua, il letto, le fasce e la
    sabbia li fa acque.statica come per tutta l'acqua ferma; qui solo dove c'e' acqua (e il prato dove c'era il
    torrente vecchio fuori dal lago);
  - sul lago le luci del fondo che si muovono e i luccichii del sole: un pezzo a fotogrammi sopra la mappa (le linee
    delle celle, piu' chiare dove l'acqua e' bassa);
  - i pezzi: via quelli che finiscono nell'acqua o nella roccia (e l'albero in basso a destra, la chioma sul lago);
    sulle rive sassi e cespugli, sull'acqua le ninfee del ruscello (gli stessi gruppi, coi loro colori).

Lo chiama ombre_cose.rifai('albero') sulla mappa di base (lago()); i pezzi e le luci torrente_albero.py (posa()).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr      # noqa: E402
import ombre_nette as on           # noqa: E402

LIV = rr.LIV
W = 1280
# la parete: una sola, dritta sull'asse x (Bru: "la parete della cascata deve essere lineare, seguire l'asse x ...
# non ci devono essere cose oblique, fine"), da dove comincia il ripiano (a ponente finisce dritto) fino al bordo
# della mappa; alta FACCIA, col piede dov'era davanti alla bocca della grotta (ci si entra da li')
RUPE_X0 = 700                      # da qui a destra la parete
CIMA = 226                         # la riga della cima: una sola
FACCIA = 64                        # quanto e' alta: il piede a CIMA + FACCIA, dappertutto
# il lago tondeggiante (Bru: "creare figure rotondeggianti ... che rispettino i quadranti della griglia"; poi:
# "eliminiamo gli spigoli"): un rettangolo coi lati dritti sugli assi e gli angoli tondi, ogni angolo un quarto di
# cerchio vero, a pixel (non piu' a scalini di celle), col centro su un nodo della GRIGLIA e il raggio in celle.
# In alto lo taglia il piede della parete; a destra esce dalla mappa
GRIGLIA = 16
# il rettangolo del lago (sinistra, cima, destra fuori dalla mappa, fondo) e i raggi degli angoli tondi, in celle: in
# alto a sinistra contro la parete piccolo, in basso a sinistra grande (verso il ruscello che esce)
LAGO_RETT = (960, 288, 1296, 624)
LAGO_RAGGI = (4, 8)
# il ruscello che esce in basso: dritto, fra queste colonne (da, a esclusa); dove si attacca al lago, e dove il lago
# tocca il piede della parete, gli spigoli rimasti si arrotondano con un raccordo di RACCORDO pixel
USCITA = (1028, 1083)
RACCORDO = 16
GROTTA = (872, 32, 30)             # la bocca della grotta nella parete: mezzo, larghezza, altezza
FONDO_RUPE = 300                   # le luci del lago: da qui in giu'
CORPO = (103, 196, 199)            # l'acqua nella mappa di base (acque.statica la riconosce e la rifa')
# la pietra della rupe di prima (per trovarne la cima)
PIETRA = [(222, 223, 216), (191, 192, 186), (161, 162, 156), (124, 134, 122), (73, 106, 104)]
LUCI_LAGO = 'pezzi/pianure/lago_luci.png'
# il fiume sul ripiano (Bru: la cascata "e' troppo attaccata alla riva, mettila piu' in la'"): entra dall'alto dove
# entrava e curva verso il mezzo della rupe, dove cade nel lago lontano dalle rive
# (Bru: "niente obliquo, tutto a percorsi squadrati"): il fiume scende dritto dall'alto fino al bordo, largo uguale
FIUME = [(1128, -12), (1128, 300)]
LARGO_FIUME = 50
# i pezzi da spostare per il fiume dritto: l'albero alto che stava sulla sua strada, piu' a destra
SPOSTA = {'pezzi/piante138/albero_alto_138_specchio.png': (1212, 150)}
N_LUCI, MS_LUCI = 16, 130     # le linee girano due volte per giro; la schiuma sulle spiaggette una
GIRI_LUCI = 2
TRATTO_RIVA = 12             # la schiuma che lambisce le spiaggette: a tratti di tanti pixel, ognuno col suo tempo


def _h(*k):
    v = 0
    for q in k:
        v = ((v ^ (int(q) + 0x9E3779B9)) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 15
    return (v * 2246822519 & 0xFFFFFFFF) / 4294967296.0


def riva_sinistra(y):
    """la riva di sinistra del lago alla riga y (fino a dove esce il ruscello)"""
    x = 998 + 10 * np.sin(y / 37.0) + 5 * np.sin(y / 13.0 + 1.0)
    if y > 600:                                   # in fondo si stringe verso il ruscello che esce
        x += (y - 600) * 0.75
    return x


def riva_sotto(x):
    """la riva in basso del lago alla colonna x"""
    return 628 + 9 * np.sin(x / 31.0) + 4 * np.sin(x / 11.0 + 2.0)


def maschere(C, altro=None):
    """la parete dritta (da RUPE_X0, dalla riga CIMA, alta FACCIA) e il lago sotto (LAGO_RETT con gli angoli tondi,
    il ruscello d'uscita dritto, i raccordi tondi)"""
    H = C.shape[0]
    cima = np.full(W, CIMA, int)
    fondo = cima + FACCIA
    yy, xx = np.mgrid[0:H, 0:W]
    rupe = (xx >= RUPE_X0) & (yy >= CIMA) & (yy < CIMA + FACCIA)
    G = GRIGLIA
    x0, y0, x1, y1 = LAGO_RETT
    rt, rb = LAGO_RAGGI[0] * G, LAGO_RAGGI[1] * G
    px, py = xx + 0.5, yy + 0.5                     # il mezzo dei pixel
    lago = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    for (ax_, ay_, r_, su) in ((x0 + rt, y0 + rt, rt, True), (x0 + rb, y1 - rb, rb, False)):
        angolo = (px < ax_) & ((py < ay_) if su else (py > ay_))
        lago &= ~angolo | ((px - ax_) ** 2 + (py - ay_) ** 2 <= r_ * r_)
    lago &= yy >= CIMA + FACCIA + 1
    lago |= (xx >= USCITA[0]) & (xx < USCITA[1]) & (yy >= y1 - rb)      # il ruscello che esce in basso, dritto
    return rupe, tondo(lago, RACCORDO), cima, fondo


def tondo(m, r):
    """gli spigoli di m arrotondati col raggio r: chiusa (le punte di terra fra l'acqua) e aperta (le punte d'acqua);
    ai bordi della mappa niente (la forma continua di la')"""
    import acque
    k = 4 * r + 4
    p = np.pad(m, k, mode='edge')
    p = ~acque._entro(~acque._entro(p, r), r)
    p = acque._entro(~acque._entro(~p, r), r)
    return p[k:-k, k:-k]


def bocca():
    """dove si apre la bocca della grotta nella parete (come scene_pianure.rupe la disegna)"""
    cx, larga, alta = GROTTA
    yy, xx = np.mgrid[0:720, 0:W]
    yb = CIMA + FACCIA - 1
    dx = (xx - cx) / (larga / 2.0)
    dy = (yb - yy) / float(alta)
    return (yy >= CIMA) & (yy <= yb) & (dy >= 0) & (dx * dx + np.maximum(0, dy - 0.45) ** 2 / 0.55 ** 2 <= 1.0)


def dipingi_rupe(C, cima):
    """la parete con la stessa roccia di tutte le nostre rupi (scene_pianure.rupe: le cenge chiare, le crepe in
    verticale, chiara in cima e scura in fondo, l'erba che pende dal bordo, la bocca della grotta), dritta"""
    import scene_pianure as sp
    H = C.shape[0]
    M = 12                                          # colonne in piu' a destra: niente orlo scuro sul bordo della mappa
    out = np.concatenate([C, np.repeat(C[:, -1:], M, 1)], 1).astype(float)
    c = np.concatenate([cima, np.repeat(cima[-1:], M)])
    yy = np.arange(H)[:, None]
    alto = yy < c[None, :]
    alto[:, :RUPE_X0] = False                       # a ponente il ripiano finisce dritto
    sp.rupe(out, alto, FACCIA, np.random.default_rng(71), caverne=[GROTTA], seme=71)
    C = C.copy()
    C[:, RUPE_X0:] = np.rint(out[:, RUPE_X0:W]).astype(int)
    return C


def lago(C):
    """sulla mappa di base (RGB int): la rupe nuova e il lago; il prato dove c'era il torrente vecchio fuori dal lago.
    Torna la mappa e il lago (per i passi)"""
    import torrente_albero as ta
    import scene_pianure as sp
    H = C.shape[0]
    fiume = sp.maschera_ruscello(H, FIUME, (LARGO_FIUME, LARGO_FIUME))
    rupe, lag, cima, fondo = maschere(C, fiume)
    acq = ta._acqua(C)
    cont = np.zeros(acq.shape, bool)
    for c in ta.CONTORNI:
        cont |= np.all(C == np.array(c), -1)
    yy, xx = np.mgrid[0:H, 0:W]
    # il torrente vecchio (sul ripiano e sotto la rupe, fuori dal lago e dal fiume nuovo), coi sassolini della sua
    # riva, torna prato (il prato del seme della zona)
    prato = on._indici(C) >= 0
    vecchio = (acq | cont) & ~lag & ~rupe & ~fiume & (xx > 960)
    for _ in range(2):
        q = np.pad(vecchio, 1)
        vecchio |= (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & ~prato & ~lag & ~rupe & ~fiume
    R = on.prato_rifatto('albero', H)
    C = C.copy()
    C[vecchio] = np.rint(R[vecchio]).astype(int)
    # la pietra della rupe di prima (e la sua bocca scura) fuori dalla parete nuova torna prato: sopra la cima e,
    # davanti alla grotta, sotto il piede
    roccia = np.zeros((H, W), bool)
    for c in PIETRA + [(24, 22, 36)]:
        roccia |= np.all(C == np.array(c), -1)
    su = roccia & ~rupe & ~lag & (yy >= 140) & (yy < 340) & (xx >= RUPE_X0 - 4)
    C[su] = np.rint(R[su]).astype(int)
    # il fiume nuovo fino al bordo della rupe
    C[fiume & (yy < cima[None, :])] = CORPO
    C = dipingi_rupe(C, cima)
    C[lag] = CORPO
    return C, lag | (rupe & ~bocca())


def _lumi(X, Y):
    """dove l'acqua fonda lascia vedere le luci: chiazze larghe (fisse)"""
    return 0.5 + 0.25 * np.sin(X / 23.0 + 0.7) * np.sin(Y / 19.0) + 0.25 * np.sin((X + Y) / 41.0)


def luci(img, n=N_LUCI):
    """le luci del fondo e i luccichii sul lago: i fotogrammi (RGBA, grandi come il riquadro del lago) e l'angolo"""
    import acque
    m = np.zeros(img.shape[:2], bool)
    for c in acque.PAL.reshape(-1, 3):
        m |= np.all(img == c, -1)
    yy, xx = np.mgrid[0:img.shape[0], 0:W]
    m &= (xx >= RUPE_X0) & (yy >= FONDO_RUPE - 4) & (yy < 640)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    mm = m[y0:y1, x0:x1]
    prof = acque.distanza(mm, 40)
    Hh, Ww = mm.shape
    Y, X = np.mgrid[0:Hh, 0:Ww].astype(float)
    P = 16.0
    rw = (np.asarray(__import__('prato').liscio(Hh, Ww, 20, 20, 61)) - 0.5) * 10
    # la schiuma che lambisce le spiaggette: gli anelli d'acqua (anche la schiuma ferma) a 1, 2, 3 pixel dalla sabbia
    sab = np.zeros(img.shape[:2], bool)
    for c in acque.SABBIA[2:]:
        sab |= np.all(img == c, -1)
    bagna = (m | np.all(img == acque.SCHIUMA, -1)) & (xx >= RUPE_X0) & (yy >= FONDO_RUPE - 4) & (yy < 640)
    e1, e2, e3 = (acque._entro(sab, r)[y0:y1, x0:x1] & bagna[y0:y1, x0:x1] for r in (1, 2, 3))
    r1, r2, r3 = e1, e2 & ~e1, e3 & ~e2
    cy, cx = np.arange(y0, y1) // TRATTO_RIVA, np.arange(x0, x1) // TRATTO_RIVA
    tc = {(a, b): int(_h(a, b, 77) * n) for a in set(cy.tolist()) for b in set(cx.tolist())}
    tempo = np.array([[tc[(a, b)] for b in cx] for a in cy])
    fot = []
    for f in range(n):
        tt = 2 * np.pi * GIRI_LUCI * f / n
        xw = X + rw + 2.0 * np.cos(tt + Y / 19.0)
        yw = Y - rw + 2.0 * np.sin(tt + X / 23.0)
        cx0, cy0 = np.floor(xw / P).astype(int), np.floor(yw / P).astype(int)
        f1 = np.full(mm.shape, 1e9)
        f2 = np.full(mm.shape, 1e9)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cx, cy = cx0 + dx, cy0 + dy
                h1 = ((cx * 73856093) ^ (cy * 19349663)) & 0xFFFF
                fa = h1 / 65536.0 * 6.283
                jx = (((cx * 83492791) ^ (cy * 2654435)) & 0xFFFF) / 65536.0 - 0.5
                jy = (((cx * 2971215) ^ (cy * 9737333)) & 0xFFFF) / 65536.0 - 0.5
                px = (cx + 0.5 + 0.35 * np.cos(fa * 1.3 + tt) + jx * 0.6) * P
                py = (cy + 0.5 + 0.35 * np.sin(fa + tt) + jy * 0.6) * P
                d = np.hypot(xw - px, yw - py)
                f2 = np.where(d < f1, f1, np.minimum(f2, d))
                f1 = np.minimum(f1, d)
        linea = (f2 - f1 < 0.9) & mm & ((prof < 20) | (_lumi(X, Y) > 0.55))
        a = np.zeros((Hh, Ww, 4))
        col = np.where((prof < 9)[..., None], np.array([212, 255, 242]),
                       np.where((prof < 20)[..., None], np.array([150, 222, 230]), np.array([74, 138, 186])))
        a[linea, :3] = col[linea]
        a[linea, 3] = 255
        # l'onda sale sulla sabbia (due pixel bianchi, poi il bordo chiaro piu' in la') e torna giu'
        fase = (f + tempo) % n
        bianca = (r1 & (fase <= 2)) | (r2 & (fase == 0))
        chiara = (r2 | r3) & (fase == 1)
        a[chiara, :3], a[chiara, 3] = (176, 236, 230), 255
        a[bianca, :3], a[bianca, 3] = acque.SCHIUMA, 255
        # i luccichii: punti, trattini e stelle (come nel ruscello), a fotogrammi
        for k in range(70):
            T = 3 + int(_h(k, 1) * 5)
            fase = (f + int(_h(k, 2) * n)) % n
            if fase >= T or fase >= 4:
                continue
            giro = (f + int(_h(k, 2) * n)) // n
            gy, gx = int(_h(k, giro, 3) * Hh), int(_h(k, giro, 4) * Ww)
            if not mm[gy, gx] or prof[gy, gx] < 6:
                continue
            forma = [(0, 0)] if fase in (0, 3) else ([(0, 0), (-1, 0), (1, 0)] if _h(k, 5) < 0.6 else
                                                      [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)])
            for (dx, dy) in forma:
                yv, xv = gy + dy, gx + dx
                if 0 <= yv < Hh and 0 <= xv < Ww and mm[yv, xv]:
                    a[yv, xv, :3] = (255, 255, 246) if (dx, dy) == (0, 0) and fase in (1, 2) else (214, 255, 244)
                    a[yv, xv, 3] = 255
        fot.append(a)
    return fot, (int(x0), int(y0))


# ---------------------------------------------------------------- i pezzi e le luci
NINFEE_LAGO = [('ninfee_loto_poche', 1150, 420), ('ninfee_fiori_poche', 1230, 560), ('ninfee_fiori_poche', 1080, 520)]
RIVA = [('pezzi/ruscello/fusi/masso_muschio_1.png', 1050, 214),
        ('pezzi/ruscello/fusi/masso_muschio_9.png', 1180, 200), ('pezzi/pianure/masso_bagnato.png', 1140, 232),
        ('pezzi/pianure/sporgenza_bagnata_1.png', 1104, 268),
        ('pezzi/pianure/sporgenza_bagnata_2.png', 1139, 282),
        ('pezzi/ruscello/fusi/masso_muschio_8.png', 1056, 324),
        ('pezzi/piante138/cespuglio_138_7.png', 950, 396), ('pezzi/pasto/fusi/masso_basso_4.png', 928, 318), ('pezzi/piante138/cespuglio_138_2.png', 968, 600),
        ('pezzi/pasto/fusi/sasso_5.png', 944, 452), ('pezzi/pasto/fusi/sassolino_3.png', 938, 470),
        ('pezzi/pasto/fusi/masso_basso_4.png', 1012, 646), ('pezzi/pasto/fusi/sasso_4.png', 1104, 650)]


# i sassi nell'acqua della cascata: gli stessi sassi fusi, ma il contorno e' il blu piu' scuro del lago (non il verde
# del prato), l'erba ai piedi diventa l'acqua chiara che li bagna, e in cima a sinistra (la luce) il muschio dei massi
# della riva (masso_muschio_1): verde chiaro sopra, verde medio, due luci, sotto l'ombra del muschio
BAGNATI = {'pezzi/pianure/masso_bagnato.png': ('pezzi/pasto/fusi/sasso_2.png', True, True),
           # i sassi che sporgono dalla parete sui fianchi della cascata (l'acqua ci sbatte e li gira attorno): ai
           # piedi non hanno l'acqua ma l'ombra della roccia
           'pezzi/pianure/sporgenza_bagnata_1.png': ('pezzi/pasto/fusi/sassolino_3.png', True, False),
           'pezzi/pianure/sporgenza_bagnata_2.png': ('pezzi/pasto/fusi/sassolino_2.png', False, False)}
OMBRA_ROCCIA = (73, 106, 104)
CONTORNO_PRATO, CONTORNO_LAGO = (30, 84, 53), (46, 115, 162)
ERBA = [(59, 121, 67), (133, 194, 100), (93, 155, 85)]
ACQUA_CHIARA = (120, 196, 186)
MUSCHIO = [(209, 218, 123), (164, 189, 98), (109, 160, 103), (73, 106, 104)]   # luce, chiaro, medio, ombra


def sassi_bagnati():
    for dst, (src, muschio, in_acqua) in BAGNATI.items():
        a = np.asarray(Image.open(os.path.join(LIV, src)).convert('RGBA')).copy()
        H_, W_ = a.shape[:2]
        rgb = a[..., :3].astype(int)
        pieno = a[..., 3] > 0
        cont = pieno & np.all(rgb == CONTORNO_PRATO, -1)
        erba = pieno & np.any([np.all(rgb == e, -1) for e in ERBA], 0)
        a[cont, :3] = CONTORNO_LAGO
        a[erba, :3] = ACQUA_CHIARA if in_acqua else OMBRA_ROCCIA
        roccia = pieno & ~cont & ~erba
        ys, xs = np.nonzero(roccia)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        hh, ww = y1 - y0 + 1, x1 - x0 + 1
        for x in range(x0, x1 + 1):
            col = np.nonzero(roccia[:, x])[0]
            if not len(col):
                continue
            u = (x - x0) / float(max(1, ww - 1))
            # quanto scende il muschio: di piu' a sinistra, niente all'ultimo terzo a destra
            giu = int(round(hh * 0.42 * (1 - u / 0.72))) + (1 if _h(x, 41) < 0.4 else 0)
            if u > 0.72 or giu < 1 or not muschio:
                continue
            top = col[0]
            for k, y in enumerate(range(top, min(top + giu, y1 + 1))):
                if not roccia[y, x]:
                    break
                c = MUSCHIO[1] if k == 0 else MUSCHIO[2]
                if k == 0 and u < 0.35 and _h(x, 42) < 0.5:
                    c = MUSCHIO[0]
                a[y, x, :3] = c
            yo = top + giu
            if yo <= y1 and roccia[yo, x] and _h(x, 43) < 0.6:
                a[yo, x, :3] = MUSCHIO[3]
        Image.fromarray(a, 'RGBA').save(os.path.join(LIV, dst))
        with open(os.path.join(LIV, dst.replace('.png', '.json')), 'w') as f:
            json.dump({'piede': _piede(src)}, f)


def _piede(f):
    j = os.path.join(LIV, f.replace('.png', '.json'))
    if os.path.exists(j):
        return json.load(open(j))['piede']
    for z in ('comparsa', 'pasto', 'ruscello'):
        for p in json.load(open(os.path.join(LIV, z + '_pezzi.json'), encoding='utf-8'))['pezzi']:
            if p[0] == f:
                return [p[3], p[4]]
    raise KeyError(f)


N_CULLA, MS_CULLA = 40, 210


def culla(k, x, y, t):
    """come culla() della pagina: lo spostamento (dx, dy) della foglia k col mezzo in x, y, al tempo t (secondi)"""
    T = 4.2
    f = x * 0.03 + y * 0.045 + _h(k, 41) * 0.5
    sx = np.sin(2 * np.pi * t / T - f)
    sy = np.sin(2 * np.pi * t / (2 * T) - f * 1.3 + 1.1)
    return int(round(sx)), (1 if sy > 0.6 else 0)


def posa(C, via):
    """i pezzi della zona: via quelli nel lago o nella parete; le ninfee (fuse col contorno mezzo trasparente),
    i sassi e i cespugli sulla riva. C: la mappa col lago (per sapere dove), via: lago e parete"""
    R = rr
    sassi_bagnati()
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    tieni = []
    for p in pj['pezzi']:
        if p[0] in SPOSTA:
            p[1], p[2] = SPOSTA[p[0]]
        x, y = int(p[1]), int(p[2])
        if 'cascat' in p[0] or 'lago' in p[0]:
            continue
        if 0 <= y < via.shape[0] and 0 <= x < W and via[min(via.shape[0] - 1, y), x] and 'volante' not in p[0]:
            continue
        if p[0] in [r[0] for r in RIVA] or (x > 1100 and y > 600):      # la chioma finirebbe sul lago
            continue
        tieni.append(p)
    # le ninfee: gli stessi gruppi del ruscello, coi colori e il contorno fuso di la' (i pezzi di ninfee_cullate,
    # ricomposti: il gruppo del loto e quello dei fiori)
    tav = np.asarray(Image.open(os.path.join(LIV, 'pezzi', 'ruscello', 'ninfee_cullate.png')).convert('RGBA'))
    cul = json.load(open(os.path.join(LIV, 'pezzi', 'ruscello', 'ninfee_cullate.json'), encoding='utf-8'))['pezzi']
    gruppi = []
    for scelta in (lambda q: q[1] < 370, lambda q: q[1] >= 370):
        qq = [q for q in cul if scelta(q)]
        gx0, gy0 = min(q[0] for q in qq), min(q[1] for q in qq)
        gx1, gy1 = max(q[0] + q[2] for q in qq), max(q[1] + q[3] for q in qq)
        gruppi.append((qq, gx0, gy0, gx1 - gx0, gy1 - gy0))
    # cullate come nel ruscello (Bru: "fai muovere le ninfee cosi' come abbiamo fatto sotto"): ogni foglia e ogni
    # fiore del gruppo un pixel in qua e in la' e ogni tanto giu', piano, le vicine quasi insieme; la stessa culla
    # della pagina (culla(): un giro ogni 4,2 secondi), qui a fotogrammi (il giro in giu' lungo il doppio, cosi' i
    # fotogrammi tornano uguali)
    an = {}
    for k, (n, fx, fy) in enumerate(NINFEE_LAGO):
        qq, gx0, gy0, Wg, Hg = gruppi[0 if 'loto' in n else 1]
        nome = 'pezzi/pianure/ninfee_lago_%d.png' % k
        X0, Y0 = fx - Wg // 2, fy - (Hg - 1)           # dove sta il gruppo nella mappa
        fot = []
        for f in range(N_CULLA):
            t = f * MS_CULLA / 1000.0
            a = np.zeros((Hg + 1, Wg + 2, 4), np.uint8)
            for j, (x, y, w, h, ax) in enumerate(qq):
                dx, dy = culla(k * 100 + j, X0 + x - gx0 + w / 2.0, Y0 + y - gy0 + h / 2.0, t)
                sub = tav[:h, ax:ax + w]
                m = sub[..., 3] > 0
                a[y - gy0 + dy:y - gy0 + dy + h, x - gx0 + 1 + dx:x - gx0 + 1 + dx + w][m] = sub[m]
            fot.append(a)
        Image.fromarray(fot[0], 'RGBA').save(os.path.join(LIV, nome))
        Image.fromarray(np.concatenate(fot, 1), 'RGBA').save(os.path.join(LIV, nome.replace('.png', '_fotogrammi.png')))
        tieni.append([nome, fx, fy, Wg // 2 + 1, Hg - 1])
        an[nome] = {'file': nome.replace('.png', '_fotogrammi.png'), 'n': N_CULLA, 'ms': MS_CULLA}
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    pz['animati'] = {kk: v for kk, v in pz['animati'].items() if 'ninfee_lago' not in kk}
    pz['animati'].update(an)
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    for (f, x, y) in RIVA:
        px, py = _piede(f)
        tieni.append([f, x, y, px, py])
    pj['pezzi'] = tieni
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')


def posa_luci():
    """le luci del lago, dalla mappa fatta: un pezzo a fotogrammi, sotto tutti gli altri (il piede in cima)"""
    img = np.asarray(Image.open(os.path.join(LIV, 'albero.png')).convert('RGB')).astype(int)
    fot, (x0, y0) = luci(img)
    nome = os.path.join(LIV, LUCI_LAGO)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if p[0] != LUCI_LAGO] + [[LUCI_LAGO, x0, y0, 0, 0]]
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    pz['animati'][LUCI_LAGO] = {'file': LUCI_LAGO.replace('.png', '_fotogrammi.png'), 'n': N_LUCI, 'ms': MS_LUCI}
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
