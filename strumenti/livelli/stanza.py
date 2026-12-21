"""La stanza della protagonista in Edge III headquarters, dal disegno di Bru (dicembre 2026: "questa e' la stanza della
protagonista, la porta fai uguale a quelle dei corridoi di acciaio col vetro nero, usa la stessa del corridoio"; ci si
entra dalla porta del corridoio a sinistra piu' vicina all'angolo).

Uso: /usr/bin/python3 -I strumenti/livelli/stanza.py DISEGNO [anteprime] (il disegno non e' nel repo; 1 min), o
stanza.py --passi [anteprime]: pezzi, passi e json dalla mappa gia' scritta (dopo aver importato ritocchi dell'editor).
Prove: --cache DISEGNO CACHE.npz (solo il ricalco), poi --da-cache CACHE.npz DISEGNO [anteprime].

Ricalco come le altre sale (base.ricalca); i colori vicini a quelli dei corridoi presi da loro (ali.aggancia). La porta
in basso e' quella del corridoio (base_ala_sinistra, la piu' vicina all'angolo) pixel per pixel, alla sua misura, al
posto di quella bianca del disegno; il tastierino accanto a lei come nel disegno; dove c'erano la porta bianca e il
tastierino il pavimento, l'orlo dorato e il muro continuano (collina.spostamenti). Letto, panca, tavolo e sgabello sono
pezzi (Lei ci passa dietro); il bagno dietro i vetri e' chiuso.
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as bs  # noqa: E402
import hall as hl  # noqa: E402
import ali  # noqa: E402
import collina  # noqa: E402

ART = bs.ART
W, H = bs.W, bs.H
SCENA = 'base_stanza'
FONTE = 'stanza.py'
NOTA = 'La stanza della protagonista in Edge III headquarters'
NOMI_IT = {SCENA: 'La stanza della protagonista'}
SEMI = {SCENA: [(672, 560)]}
VERSO = {SCENA: [0, 1]}
# i piedi di Lei: il marmo fino al piede del muro di fondo, 16 px dai muri di lato (in prospettiva), non nel bagno
# (dietro i vetri); in basso fino all'orlo dorato, e davanti alla porta un passo di piu' (l'uscita)
PAVIMENTO = {SCENA: [[(218, 270), (840, 270), (862, 448), (1197, 448), (1252, 665), (95, 665)],
                     [(638, 660), (706, 660), (706, 688), (638, 688)]]}
SPECCHIO = {SCENA: []}                       # il marmo bianco non e' il pavimento nero che riflette
COLONNE = {SCENA: []}
CAMPIONI = {SCENA: [(560, 290, 830, 440), (420, 480, 600, 640), (760, 470, 1180, 650), (170, 400, 330, 500)]}
MOBILI = {SCENA: {
    'letto': hl.M((214, 194, 500, 414), D=155),
    'panca': hl.M((398, 360, 532, 464), D=100),
    'tavolo': hl.M((250, 553, 348, 652), D=40),
    'sgabello': hl.M((198, 574, 243, 641), D=20),
    # la porta d'acciaio e il tastierino stanno nel muro davanti: coprono Lei quando ci passa dietro
    'porta': hl.M((620, 600, 750, 722), D=0),
}}
for _d, _h in ((NOMI_IT, hl.NOMI_IT), (SEMI, hl.SEMI), (VERSO, hl.VERSO), (PAVIMENTO, hl.PAVIMENTO),
               (SPECCHIO, hl.SPECCHIO), (COLONNE, hl.COLONNE), (CAMPIONI, hl.CAMPIONI), (MOBILI, hl.MOBILI)):
    _h.update(_d)

# la porta del corridoio (il riquadro fino al telaio; il tastierino del corridoio resta fuori) e dove va: centrata
# sulla porta bianca del disegno, col fondo dove il disegno ha il suo
PORTA = {'da': 'base_ala_sinistra', 'riq': (764, 93, 854, 199), 'centro': 672, 'fondo': 718}
VECCHIA = (604, 574, 740, 722)               # la porta bianca del disegno col suo telaio
TASTIERINO = (738, 628, 764, 667)            # il tastierino accanto, nel disegno a 5 px dalla porta
STACCO = 5
FASCIA_Y = 664                               # da qui in giu' l'orlo d'oro e il muro davanti: righe piatte
SCURO = 330                                  # il contorno: somma dei canali sotto questa


# il marmo: dove le venature si ridisegnano (il pavimento della stanza e del bagno, senza mobili, bagno, porta)
MARMO = [(205, 262), (1185, 262), (1268, 667), (77, 667)]
NO_MARMO = [(845, 90, 1240, 446)]


def marmo():
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    d.polygon(MARMO, fill=255)
    for x0, y0, x1, y1 in NO_MARMO + [VECCHIA, TASTIERINO]:
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=0)
    return np.asarray(m) > 0


def pota(v, giri=3):
    """via i rametti corti: per giri volte si tolgono le punte (un solo vicino); le linee lunghe perdono giri pixel
    per capo, i rametti di giri pixel spariscono"""
    v = v.copy()
    k = np.ones((3, 3), np.float32)
    for _ in range(giri):
        n = cv2.filter2D(v.astype(np.float32), -1, k, borderType=cv2.BORDER_CONSTANT) - v
        v &= ~(v & (n <= 1))
    return v


def perfetta(v):
    """via i pixel d'angolo delle linee (le L): restano linee di un pixel che si toccano in diagonale"""
    v = v.copy()
    for _ in range(2):
        p = np.pad(v, 1)
        n, e, s_, o = p[:-2, 1:-1], p[1:-1, 2:], p[2:, 1:-1], p[1:-1, :-2]
        tot = sum(np.roll(np.roll(p, dy, 0), dx, 1)[1:-1, 1:-1] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) - v
        ango = v & (tot == 2) & ((n & e) | (e & s_) | (s_ & o) | (o & n))
        ango &= ~np.roll(ango, 1, 1) & ~np.roll(ango, 1, 0)       # mai due vicini nello stesso giro
        v &= ~ango
    return v


# le strisce di luce della finestra sinistra sul pavimento: barre chiare e barre d'ombra inclinate
STRISCE = {'riq': (130, 330, 340, 530), 'righe': (400, 490), 'pendenze': (-0.40, -0.10), 'y0': 350}
VENA = (7, 6, 12, 18, 4, 14)    # nucleo del black-hat; soglia debole, forte, scura; pixel forti per tenerla; minimi
# il riflesso della finestra di fondo sul marmo: la cornice piu' chiara e il vetro piu' scuro, rettangoli netti
RIFLESSO = {'area': (540, 262, 820, 346), 'cornice': (572, 266, 779, 334), 'vetro': (575, 297, 776, 323)}
FASCE = (9, 17)                 # di quanto la luce del marmo cala per le due fasce d'ombra
LISCIA = (7.0, 8.0)             # le pareti: il fruscio sotto 7 va via, una faccia con meno di 8 di luce e' piatta
DEBUG = {}


def poligono(pt):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon(pt, fill=255)
    return np.asarray(m) > 0


def media_mascherata(v, m, sigma):
    num = cv2.GaussianBlur(np.where(m, v, 0).astype(np.float32), (0, 0), sigma)
    den = cv2.GaussianBlur(m.astype(np.float32), (0, 0), sigma)
    return num / np.maximum(den, 1e-6)


def componenti(m, minimi, conn=8):
    n, et, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=conn)
    return np.isin(et, [k for k in range(1, n) if st[k, cv2.CC_STAT_AREA] >= minimi])


def togli_piccole(idx, zona, minimi):
    """le macchie di un tono piu' piccole di minimi prendono il tono piu' comune attorno"""
    for _ in range(4):
        cambi = 0
        for t in np.unique(idx[zona]):
            n, et, st, _ = cv2.connectedComponentsWithStats(((idx == t) & zona).astype(np.uint8), connectivity=4)
            for k in range(1, n):
                if st[k, cv2.CC_STAT_AREA] >= minimi:
                    continue
                c = et == k
                bordo = (cv2.dilate(c.astype(np.uint8), np.ones((3, 3))) > 0) & ~c & zona
                if bordo.any():
                    idx[c] = np.bincount(idx[bordo]).argmax()
                    cambi += 1
        if not cambi:
            break
    return idx


def strisce(g):
    """le barre di luce delle tende: la pendenza che le rende piu' nette, le colonne chiare del profilo lungo le
    barre, l'alto e il basso di ogni barra rettificati in due rette; fra le barre, dentro le stesse rette, l'ombra"""
    x0, y0_, x1, y1_ = STRISCE['riq']
    r0, r1 = STRISCE['righe']
    ya = STRISCE['y0']
    xs = np.arange(x0, x1)
    best = None
    for pend in np.arange(*STRISCE['pendenze'], 0.005):
        u = np.rint(xs[None, :] - pend * (np.arange(r0, r1)[:, None] - ya)).astype(int)
        prof = np.bincount(u.ravel() - x0 + 200, weights=g[r0:r1, x0:x1].ravel(), minlength=600)
        cnt = np.bincount(u.ravel() - x0 + 200, minlength=600)
        ok = cnt > 0.7 * (r1 - r0)
        v = (prof[ok] / cnt[ok]).var()
        if best is None or v > best[0]:
            best = (v, pend, prof / np.maximum(cnt, 1), ok)
    _, pend, prof, ok = best
    barra = ok & (prof >= 236)
    corse = []
    i = 0
    while i < len(barra):
        if barra[i]:
            j = i
            while j + 1 < len(barra) and barra[j + 1]:
                j += 1
            if j - i >= 2:
                corse.append((i, j))
            i = j + 1
        else:
            i += 1
    # alto e basso di ogni barra: le righe dove la sua mediana e' chiara
    ys = np.arange(y0_, y1_)
    cime, fondi, centri = [], [], []
    for a, b in corse:
        uc = np.arange(a, b + 1) + x0 - 200
        vals = []
        for y in ys:
            x = np.rint(uc - (-pend) * (y - ya)).astype(int)
            x = x[(x >= 0) & (x < W)]
            vals.append(np.median(g[y, x]) if len(x) else 0)
        chiaro = np.nonzero(np.array(vals) >= 240)[0]
        if len(chiaro) < 20:
            continue
        cime.append(ys[chiaro[0]]); fondi.append(ys[chiaro[-1]]); centri.append((a + b) / 2 + x0 - 200)
    ca = np.polyfit(centri, cime, 1)
    fa = np.polyfit(centri, fondi, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    u = np.rint(xx - pend * (yy - ya)).astype(int)
    dentro = (yy >= np.polyval(ca, u)) & (yy <= np.polyval(fa, u))
    dentro &= (u >= corse[0][0] + x0 - 200) & (u <= corse[-1][1] + x0 - 200)
    col = np.zeros(800, bool)
    for a, b in corse:
        col[a + x0 - 200 + 200:b + x0 - 200 + 201] = True
    chiare = dentro & col[np.clip(u + 200, 0, 799)]
    print('  strisce: pendenza %.3f, %d barre, cime %s' % (pend, len(corse), np.round(ca, 2)))
    return chiare, dentro & ~chiare


def venature(mappa, file):
    """il marmo come lo farebbe un pixel artist: un bianco piatto con la luce in poche fasce larghe (il disegno senza
    venature, molto sfumato), le strisce della finestra come barre chiare e d'ombra, e sopra le venature del disegno
    come linee di un pixel in due toni. Mobili, ombre, orli e riflessi restano quelli del ricalco. Colori del ricalco."""
    dis = np.asarray(Image.open(file).convert('RGB'))
    g = dis.astype(np.float32).mean(2)
    cols, inv = np.unique(mappa.reshape(-1, 3), axis=0, return_inverse=True)
    idx = inv.reshape(H, W).copy()
    cf = cols.astype(np.float32)

    def tono(c):
        return int(np.argmin(((cf - c) ** 2).sum(1)))

    m5 = cv2.medianBlur(dis, 5)
    g5 = m5.astype(np.float32).mean(2)
    c5 = m5.max(2).astype(np.int16) - m5.min(2)
    pav = marmo()
    # il marmo: chiaro e senza colore (le venature sottili la mediana le toglie); il resto (mobili, ombre, orli,
    # riflessi) resta del ricalco, con un pixel di margine
    chiare, ombre = strisce(g)
    # non marmo: scuro, o colorato e non chiaro (i riflessi caldi e la luce della finestra sono marmo)
    altro = componenti(pav & ((g5 < 212) | ((c5 >= 16) & (g5 < 232))) & ~chiare & ~ombre, 120)
    # i mobili bianchi (letto, panca, tavolo, sgabello): tutto quello che il loro contorno scuro chiude
    for mob in MOBILI[SCENA].values():
        x0, y0, x1, y1 = mob['riq'][0]
        q = (altro | (g < 150))[y0:y1, x0:x1].astype(np.uint8)
        q = np.pad(q, 1)
        cv2.floodFill(q, np.zeros((q.shape[0] + 2, q.shape[1] + 2), np.uint8), (0, 0), 1)
        altro[y0:y1, x0:x1] |= q[1:-1, 1:-1] == 0
    zona = pav & ~(cv2.dilate(altro.astype(np.uint8), np.ones((3, 3))) > 0)
    g2 = np.where(zona, g5, np.median(g5[zona])).astype(np.uint8)
    fondo = media_mascherata(cv2.medianBlur(g2, 31).astype(np.float32), zona, 10)
    mf = float(np.median(fondo[zona]))
    fascia = np.zeros((H, W), np.int8)
    fascia[zona & (fondo < mf - FASCE[0])] = 1
    fascia[zona & (fondo < mf - FASCE[1])] = 2
    x0, y0, x1, y1 = RIFLESSO['area']
    fascia[y0:y1, x0:x1] = 0
    x0, y0, x1, y1 = RIFLESSO['cornice']
    fascia[y0:y1, x0:x1] = 1
    x0, y0, x1, y1 = RIFLESSO['vetro']
    fascia[y0:y1, x0:x1] = 2
    fascia[~zona] = 0
    chiare &= zona
    ombre &= zona
    fascia[chiare] = 3
    fascia[ombre] = 4
    # i toni: i colori del disegno nelle fasce (senza le venature); uno del ricalco se e' quasi uguale
    nuovi = []
    for f in range(5):
        q = (fascia == f) & zona
        if not q.sum():
            continue
        if f < 3:
            c = m5[q & (np.abs(g - g5) < 4)].astype(np.float32).mean(0)
        else:                                   # le barre sono strette: il colore vero, senza i bordi
            c = np.median(dis[cv2.erode(q.astype(np.uint8), np.ones((3, 3))) > 0].astype(np.float32), 0)
        j = tono(c)
        if np.abs(cf[j] - c).max() > 3:
            cols = np.vstack([cols, np.round(c).astype(cols.dtype)])
            cf = cols.astype(np.float32)
            j = len(cols) - 1
            nuovi.append(j)
        idx[q] = j
        print('  fascia', f, int(q.sum()), 'px, tono', tuple(int(x) for x in cols[j]), 'nuovo' if j in nuovi else '')
    idx = togli_piccole(idx, zona & (fascia < 3), 2500)
    DEBUG.update(zona=zona, fascia=fascia, altro=altro)
    # le venature: piu' scure della mediana 7 (fili fino a 3 px), con isteresi, a un pixel, lontano dai bordi
    k, debole, forte, scura, nforti, minimi = VENA
    vs = cv2.morphologyEx(np.clip(g, 0, 255).astype(np.uint8), cv2.MORPH_BLACKHAT,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    dentro = cv2.erode((zona & (fascia < 3)).astype(np.uint8), np.ones((9, 9))) > 0
    w = (vs > debole) & dentro
    n, et, sta, _ = cv2.connectedComponentsWithStats(w.astype(np.uint8), connectivity=8)
    conta = np.bincount(et[(vs > forte) & dentro], minlength=n)
    w = np.isin(et, [k for k in range(1, n) if conta[k] >= nforti])
    v = cv2.ximgproc.thinning(w.astype(np.uint8) * 255) > 0
    v = perfetta(componenti(pota(v), minimi))
    duro = v & (cv2.dilate(vs, np.ones((3, 3))) > scura)
    for parte, pct in ((v & ~duro, 6), (duro, 2)):
        if parte.any():
            # un filo di un pixel: il grigio del cuore della venatura del disegno, non la sua media
            vicini = cv2.dilate(parte.astype(np.uint8), np.ones((3, 3))) > 0
            c = np.percentile(dis[vicini].astype(np.float32), pct, axis=0)
            j = tono(c)
            if np.abs(cf[j] - c).max() > 4:
                cols = np.vstack([cols, np.round(c).astype(cols.dtype)])
                cf = cols.astype(np.float32)
                j = len(cols) - 1
            idx[parte] = j
            print('  venature', int(parte.sum()), 'px, tono', tuple(int(x) for x in cols[j]), 'disegno', c.astype(int))
    return cols[idx].astype(np.uint8)


SCURO_MOBILI = 190             # il contorno dei mobili: il canale piu' alto sotto questo
# dove finisce un mobile quando il contorno non basta: la parete dietro la testiera, la panca davanti al letto
TAGLIO = {
    'letto': [(214, 250), (228, 240), (260, 222), (300, 204), (330, 199), (355, 200), (370, 207), (380, 222),
              (386, 240), (392, 258), (500, 300), (500, 358), (470, 368), (400, 398), (400, 414), (214, 414)],
    'panca': [(396, 402), (468, 372), (500, 360), (536, 370), (536, 466), (396, 466)],
}


def sagoma_mobile(mappa, pav, riq):
    """il mobile della stanza: quello che il suo contorno scuro chiude (il letto, la panca, il tavolo e lo sgabello
    sono bianchi come il marmo, e dietro il letto c'e' la parete: i colori non bastano a separarli)"""
    dentro = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in riq:
        dentro[y0:y1, x0:x1] = True
    nome = [k for k, d in MOBILI[SCENA].items() if d['riq'] == [list(r) for r in riq]][0]
    if nome == 'porta':
        return maschera_porta(mappa)
    if nome in TAGLIO:
        dentro &= poligono(TAGLIO[nome])
    ys, xs = np.nonzero(dentro)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    # fuori: il chiaro che dal bordo arriva senza passare il contorno scuro; il resto e' il mobile
    chiaro = (dentro & (mappa.max(2) >= SCURO_MOBILI))[box]
    q = np.pad(chiaro, 1).astype(np.uint8)
    q[0, :] = q[-1, :] = q[:, 0] = q[:, -1] = 1
    cv2.floodFill(q, np.zeros((q.shape[0] + 2, q.shape[1] + 2), np.uint8), (0, 0), 2)
    m = np.zeros((H, W), bool)
    m[box] = q[1:-1, 1:-1] != 2
    m &= dentro
    n, et, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    m = et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))       # il mobile: la parte piu' grande
    return (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & dentro


def maschera_porta(mappa):
    """dove stanno la porta del corridoio e il tastierino nella stanza (come li mette porta())"""
    m = np.asarray(Image.open(os.path.join(ART, PORTA['da'] + '.png')).convert('RGB'))
    x0, y0, x1, y1 = PORTA['riq']
    pa = sagoma_scura(m[y0:y1 + 1, x0:x1])
    h, w = pa.shape
    X, Y = PORTA['centro'] - w // 2, PORTA['fondo'] - h + 1
    out = np.zeros((H, W), bool)
    out[Y:Y + h, X:X + w] = pa
    ty0, ty1 = TASTIERINO[1], TASTIERINO[3]
    kx = X + w + 2
    out[ty0:ty1, kx:kx + 30] |= sagoma_scura(mappa[ty0:ty1, kx:kx + 30])
    return out


hl.sagoma = sagoma_mobile


def sagoma_scura(p):
    """riga per riga, fra il primo e l'ultimo pixel scuro (il contorno di porta e tastierino)"""
    scuro = p.astype(int).sum(-1) < SCURO
    a = np.zeros(p.shape[:2], bool)
    for r in range(p.shape[0]):
        xs = np.nonzero(scuro[r])[0]
        if len(xs) >= 2:
            a[r, xs[0]:xs[-1] + 1] = True
    return a


def porta(mappa):
    m = np.asarray(Image.open(os.path.join(ART, PORTA['da'] + '.png')).convert('RGB'))
    x0, y0, x1, y1 = PORTA['riq']
    pp = m[y0:y1 + 1, x0:x1]
    pa = sagoma_scura(pp)
    tx0, ty0, tx1, ty1 = TASTIERINO
    tp = mappa[ty0:ty1, tx0:tx1].copy()
    ta = sagoma_scura(tp)
    # via la porta bianca e il tastierino: il pavimento, l'orlo e il muro continuano dal resto della fascia in basso
    colori, inv = np.unique(mappa.reshape(-1, 3), axis=0, return_inverse=True)
    q = inv.reshape(H, W)
    buco = np.zeros((H, W), bool)
    vx0, vy0, vx1, vy1 = VECCHIA
    buco[vy0:vy1, vx0:vx1] = True
    buco[ty0:ty1, tx0:tx1] = True
    fonte = np.zeros((H, W), bool)
    fonte[530:H, 380:1240] = True
    q = collina.spostamenti(q, colori.astype(np.float64), buco, fonte & ~buco)
    out = colori[q].astype(np.uint8)
    # l'orlo d'oro e il muro davanti sono righe dritte: ogni riga del buco prende il pixel della stessa riga appena
    # fuori (a sinistra per la meta' sinistra, a destra per l'altra), senza le macchie del riempimento
    xs = np.nonzero(buco[FASCIA_Y:].any(0))[0]
    sx, dx = xs.min() - 1, xs.max() + 1
    for y in range(FASCIA_Y, H):
        r = np.nonzero(buco[y])[0]
        if len(r):
            met = (sx + dx) // 2
            out[y, r[r <= met]] = mappa[y, sx]
            out[y, r[r > met]] = mappa[y, dx]
    h, w = pa.shape
    X, Y = PORTA['centro'] - w // 2, PORTA['fondo'] - h + 1
    out[Y:Y + h, X:X + w][pa] = pp[pa]
    tx = X + w + STACCO - np.nonzero(ta.any(0))[0].min()
    out[ty0:ty1, tx:tx + (tx1 - tx0)][ta] = tp[ta]
    print('  porta del corridoio %dx%d in x %d-%d, y %d-%d; tastierino da x %d a %d' % (w, h, X, X + w, Y, Y + h, tx0, tx))
    return out


def ricalca(file, cache=None):
    R = np.asarray(Image.open(file).convert('RGB'))
    assert R.shape[:2] == (H, W)
    mappa, n = bs.ricalca(R, SCENA)
    print('colori', n)
    if cache:
        np.savez_compressed(cache, mappa)
    return mappa


def fai(mappa, file, prove):
    mappa = ali.aggancia([mappa])[0]
    mappa = ali.liscia([mappa], [file], soglia=LISCIA[0], piatte=LISCIA[1], nomi=[SCENA])[0]
    mappa = venature(mappa, file)
    mappa = porta(mappa)
    hl.scrivi(SCENA, np.ascontiguousarray(mappa), prove, FONTE, NOTA)


def main():
    a = sys.argv[1:]
    if a[0] == '--cache':
        ricalca(a[1], a[2])
        return
    if a[0] == '--da-cache':
        prove = a[3] if len(a) > 3 else None
        if prove:
            os.makedirs(prove, exist_ok=True)
        fai(np.load(a[1])['arr_0'], a[2], prove)
        return
    if a[0] == '--passi':
        prove = a[1] if len(a) > 1 else None
        if prove:
            os.makedirs(prove, exist_ok=True)
        hl.scrivi(SCENA, np.asarray(Image.open(os.path.join(ART, SCENA + '.png')).convert('RGB')), prove, FONTE, NOTA)
        return
    prove = a[1] if len(a) > 1 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    fai(ricalca(a[0]), a[0], prove)


if __name__ == '__main__':
    main()
