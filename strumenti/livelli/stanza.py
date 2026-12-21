"""La stanza della protagonista in Edge III headquarters, dal disegno di Bru (dicembre 2026: "questa e' la stanza della
protagonista, la porta fai uguale a quelle dei corridoi di acciaio col vetro nero, usa la stessa del corridoio"; ci si
entra dalla porta del corridoio a sinistra piu' vicina all'angolo).

Uso: /usr/bin/python3 -I strumenti/livelli/stanza.py DISEGNO [anteprime] (il disegno non e' nel repo; 1 min), o
stanza.py --passi [anteprime]: pezzi, passi e json dalla mappa gia' scritta (dopo aver importato ritocchi dell'editor);
--angolo [anteprime]: prima rifa' l'angolo in alto a sinistra del pavimento (angolo()) sulla mappa scritta.
Prove: --cache DISEGNO CACHE.npz (solo il ricalco), poi --da-cache CACHE.npz DISEGNO [anteprime].

Ricalco come le altre sale (base.ricalca); i colori vicini a quelli dei corridoi presi da loro (ali.aggancia). La porta
in basso e' quella del corridoio (base_ala_sinistra, la piu' vicina all'angolo) pixel per pixel, alla sua misura, al
posto di quella bianca del disegno; il tastierino accanto a lei come nel disegno; dove c'erano la porta bianca e il
tastierino il pavimento, l'orlo dorato e il muro continuano (collina.spostamenti). Letto, tavolo e sgabello sono
pezzi (Lei ci passa dietro); il bagno dietro i vetri e' chiuso. v151 (Bru nell'editor): via la panca e il tastierino;
l'angolo in alto a sinistra del pavimento piegato come quello destro (angolo()).
"""
import json
import os
import sys
from collections import Counter

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as bs  # noqa: E402
import hall as hl  # noqa: E402
import ali  # noqa: E402
import collina  # noqa: E402

ART = bs.ART
SCENA = 'base_stanza'
FONTE = 'stanza.py'
NOTA = 'La stanza della protagonista in Edge III headquarters'
# le proporzioni (Bru: "si dobbiamo aggiustare le proporzioni"): il disegno e' a circa 1,4 volte i corridoi (la porta
# bianca 126x140 contro 88x105, i muri alti 195 contro 132), cosi' tutto va a 0,72 e la mappa e' il disegno intero a
# quella scala, 968x544 (la stanza e il nero attorno; nella pagina le bande attorno come per la cima). Le misure qui
# sotto sono prese sul disegno (1344x756) e portate sulla mappa da _s, _p, _r. Letto e panca restavano grandi per Lei
# (il piano del letto a 43 px, la panca a 37): vanno ancora a 0,6 attorno all'angolo del letto sul muro (_g), il
# letto all'altezza della cintura di Lei, la panca del ginocchio.
SCALA = 0.72
DW, DH = 1344, 756
W, H = round(DW * SCALA), round(DH * SCALA)
bs.W = hl.W = ali.W = W
bs.H = hl.H = ali.H = H
GRUPPO = {'nomi': ('letto', 'panca'), 'ancora': (385, 265), 'scala': 0.6}
VIA = ('panca',)               # v151, Bru l'ha tolta nell'editor: si toglie dal disegno ma non torna, non e' un pezzo


def _s(v):
    return int(round(v * SCALA))


def _p(p):
    return (_s(p[0]), _s(p[1]))


def _r(r):
    return tuple(_s(v) for v in r)


def _gd(p):
    """un punto di letto e panca, rimpicciolito attorno all'ancora (ancora sul disegno)"""
    (ax, ay), k = GRUPPO['ancora'], GRUPPO['scala']
    return (ax + (p[0] - ax) * k, ay + (p[1] - ay) * k)


def _g(p):
    return _p(_gd(p))


NOMI_IT = {SCENA: 'La stanza della protagonista'}
SEMI = {SCENA: [_p((672, 560))]}
VERSO = {SCENA: [0, 1]}
# i piedi di Lei: il marmo fino al piede del muro di fondo, 16 px dai muri di lato (in prospettiva), non nel bagno
# (dietro i vetri); in basso fino all'orlo dorato, e davanti alla porta un passo di piu' (l'uscita)
PAVIMENTO = {SCENA: [[_p(q) for q in poli] for poli in (
    [(218, 270), (840, 270), (862, 448), (1197, 448), (1252, 665), (95, 665)],
    [(638, 660), (706, 660), (706, 688), (638, 688)])]}
SPECCHIO = {SCENA: []}                       # il marmo bianco non e' il pavimento nero che riflette
COLONNE = {SCENA: []}
CAMPIONI = {SCENA: [_r(r) for r in ((560, 290, 830, 440), (420, 480, 600, 640), (760, 470, 1180, 650),
                                     (170, 400, 330, 500))]}
# i mobili sul disegno (riquadro, righe d'appoggio); la porta d'acciaio e il tastierino stanno nel muro davanti:
# coprono Lei quando ci passa dietro
MOBILI_D = {'letto': ((214, 194, 500, 414), 155), 'panca': ((398, 360, 532, 464), 100),
            'tavolo': ((250, 553, 348, 652), 40), 'sgabello': ((198, 574, 243, 641), 20),
            'porta': ((620, 600, 750, 722), 0)}


def _mobile(nome, riq, d):
    if nome in GRUPPO['nomi']:
        return hl.M(_g(riq[:2]) + _g(riq[2:]), D=_s(d * GRUPPO['scala']))
    return hl.M(_r(riq), D=_s(d))


MOBILI = {SCENA: {n: _mobile(n, *v) for n, v in MOBILI_D.items() if n not in VIA}}
for _d, _h in ((NOMI_IT, hl.NOMI_IT), (SEMI, hl.SEMI), (VERSO, hl.VERSO), (PAVIMENTO, hl.PAVIMENTO),
               (SPECCHIO, hl.SPECCHIO), (COLONNE, hl.COLONNE), (CAMPIONI, hl.CAMPIONI), (MOBILI, hl.MOBILI)):
    _h.update(_d)

# la porta del corridoio (il riquadro fino al telaio, sul corridoio; il tastierino del corridoio resta fuori), alla
# sua misura, e dove va: centrata sulla porta bianca del disegno, col fondo dove il disegno ha il suo
PORTA = {'da': 'base_ala_sinistra', 'riq': (764, 93, 854, 199), 'centro': _s(672), 'fondo': _s(718)}
VECCHIA = _r((604, 574, 740, 722))           # la porta bianca del disegno col suo telaio
TASTIERINO = _r((738, 628, 764, 667))        # il tastierino del disegno (v151: Bru l'ha tolto, non torna)
STACCO = _s(5)
FASCIA_Y = _s(664)                           # da qui in giu' l'orlo d'oro e il muro davanti: righe piatte
SCURO = 330                                  # il contorno: somma dei canali sotto questa


# il marmo: dove le venature si ridisegnano (il pavimento della stanza e del bagno, senza mobili, bagno, porta)
MARMO_D = [(205, 262), (1185, 262), (1268, 667), (77, 667)]
# il pannello del muro di fondo dietro il letto: l'asse fra i suoi due pilastri e il filo dorato sul pavimento
MURO_D = {'asse': 353, 'filo': 276}
MARMO = [_p(q) for q in MARMO_D]
NO_MARMO = [_r((845, 90, 1240, 446))]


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
STRISCE = {'riq': _r((130, 330, 340, 530)), 'righe': (_s(400), _s(490)), 'pendenze': (-0.40, -0.10), 'y0': _s(350)}
VENA = (5, 6, 12, 18, 4, 10)    # nucleo del black-hat; soglia debole, forte, scura; pixel forti per tenerla; minimi
# il riflesso della finestra di fondo sul marmo: la cornice piu' chiara e il vetro piu' scuro, rettangoli netti
RIFLESSO = {k: _r(v) for k, v in {'area': (540, 262, 820, 346), 'cornice': (572, 266, 779, 334),
                                    'vetro': (575, 297, 776, 323)}.items()}
FASCE = (9, 17)                 # di quanto la luce del marmo cala per le due fasce d'ombra
LISCIA = (7.0, 8.0)             # le pareti: il fruscio sotto 7 va via, una faccia con meno di 8 di luce e' piatta
DEBUG = {}


def poligono(pt, w=None, h=None):
    m = Image.new('L', (w or W, h or H), 0)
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


def venature(mappa, dis, prima=None, forme=None):
    """il marmo come lo farebbe un pixel artist: un bianco piatto con la luce in poche fasce larghe (il disegno senza
    venature, molto sfumato), le strisce della finestra come barre chiare e d'ombra, e sopra le venature del disegno
    come linee di un pixel in due toni. Mobili, ombre, orli e riflessi restano quelli del ricalco. Colori del ricalco."""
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
    chiare, ombre = strisce(g if prima is None else prima.astype(np.float32).mean(2))
    # non marmo: scuro, o colorato e non chiaro (i riflessi caldi e la luce della finestra sono marmo)
    altro = componenti(pav & ((g5 < 212) | ((c5 >= 16) & (g5 < 232))) & ~chiare & ~ombre, 62)
    # i mobili bianchi (letto, panca, tavolo, sgabello): tutto quello che il loro contorno scuro chiude
    for mob in MOBILI[SCENA].values():
        x0, y0, x1, y1 = mob['riq'][0]
        q = (altro | (g < 150))[y0:y1, x0:x1].astype(np.uint8)
        q = np.pad(q, 1)
        cv2.floodFill(q, np.zeros((q.shape[0] + 2, q.shape[1] + 2), np.uint8), (0, 0), 1)
        altro[y0:y1, x0:x1] |= q[1:-1, 1:-1] == 0
    for m in (forme or {}).values():
        altro |= m
    zona = pav & ~(cv2.dilate(altro.astype(np.uint8), np.ones((3, 3))) > 0)
    g2 = np.where(zona, g5, np.median(g5[zona])).astype(np.uint8)
    fondo = media_mascherata(cv2.medianBlur(g2, 23).astype(np.float32), zona, 7)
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
    toni = {}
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
        toni[f] = tuple(int(x) for x in cols[j])
        print('  fascia', f, int(q.sum()), 'px, tono', tuple(int(x) for x in cols[j]), 'nuovo' if j in nuovi else '')
    idx = togli_piccole(idx, zona & (fascia < 3), 1300)
    DEBUG.update(zona=zona, fascia=fascia, altro=altro, toni=toni)
    # le venature: piu' scure della mediana 7 (fili fino a 3 px), con isteresi, a un pixel, lontano dai bordi
    k, debole, forte, scura, nforti, minimi = VENA
    vs = cv2.morphologyEx(np.clip(g, 0, 255).astype(np.uint8), cv2.MORPH_BLACKHAT,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32)
    dentro = cv2.erode((zona & (fascia < 3)).astype(np.uint8), np.ones((7, 7))) > 0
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
TAGLIO_D = {
    'letto': [(214, 250), (228, 240), (260, 222), (300, 204), (330, 199), (355, 200), (370, 207), (380, 222),
              (386, 240), (392, 258), (500, 300), (500, 358), (470, 368), (400, 398), (400, 414), (214, 414)],
    'panca': [(396, 402), (468, 372), (500, 360), (536, 370), (536, 466), (396, 466)],
}
TAGLIO = {n: [_g(q) for q in poli] for n, poli in TAGLIO_D.items()}
# tavolo e sgabello: il loro contorno sul disegno (dal ricalco a grandezza piena; nel ricalco piccolo il bordo chiaro
# del piano non chiude piu' il mobile)
SAGOME_D = {
    'tavolo': [(256, 558), (254, 560), (250, 576), (250, 587), (280, 611), (289, 612), (282, 613), (279, 616),
               (277, 631), (281, 634), (281, 636), (284, 636), (295, 644), (317, 644), (322, 640), (322, 623),
               (320, 622), (319, 618), (312, 616), (308, 612), (340, 610), (344, 605), (343, 597), (345, 580),
               (315, 558)],
    'sgabello': [(205, 577), (201, 585), (198, 599), (205, 611), (213, 611), (217, 614), (210, 615), (208, 622),
                 (204, 624), (202, 636), (204, 638), (209, 638), (210, 636), (211, 638), (232, 638), (235, 636),
                 (235, 629), (239, 626), (238, 617), (236, 615), (226, 615), (225, 613), (236, 610), (241, 596),
                 (241, 587), (239, 583), (218, 584), (211, 577)],
}
FORME = {}                     # letto e panca sulla mappa, come li ha messi disegno()


def racchiuso(img, dentro):
    """quello che il contorno scuro chiude dentro la maschera: il chiaro che dal bordo arriva senza passare il
    contorno e' fuori, il resto e' il mobile (la parte piu' grande), con un pixel attorno"""
    ys, xs = np.nonzero(dentro)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    chiaro = (dentro & (img.max(2) >= SCURO_MOBILI))[box]
    q = np.pad(chiaro, 1).astype(np.uint8)
    q[0, :] = q[-1, :] = q[:, 0] = q[:, -1] = 1
    cv2.floodFill(q, np.zeros((q.shape[0] + 2, q.shape[1] + 2), np.uint8), (0, 0), 2)
    m = np.zeros(dentro.shape, bool)
    m[box] = q[1:-1, 1:-1] != 2
    m &= dentro
    n, et, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    m = et == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))       # il mobile: la parte piu' grande
    return (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & dentro


def sagoma_mobile(mappa, pav, riq):
    """il mobile della stanza: quello che il suo contorno scuro chiude (il letto, la panca, il tavolo e lo sgabello
    sono bianchi come il marmo, e dietro il letto c'e' la parete: i colori non bastano a separarli). Letto e panca
    rimpiccioliti: la sagoma con cui disegno() li ha messi (o, ridisegnando solo i passi, quella dei loro pezzi)"""
    dentro = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in riq:
        dentro[y0:y1, x0:x1] = True
    nome = [k for k, d in MOBILI[SCENA].items() if d['riq'] == [list(r) for r in riq]][0]
    if nome == 'porta':
        return maschera_porta(mappa)
    if nome in SAGOME_D:
        return poligono([_p(q) for q in SAGOME_D[nome]])
    if nome in GRUPPO['nomi']:
        if not FORME:
            FORME.update(forme_dai_pezzi())
        if nome in FORME:
            return FORME[nome]
    if nome in TAGLIO:
        dentro &= poligono(TAGLIO[nome])
    return racchiuso(mappa, dentro)


def forme_dai_pezzi():
    """letto e panca come li ha lasciati l'ultimo ricalco: l'alfa dei loro pezzi, dove stanno"""
    f = os.path.join(ART, SCENA + '_pezzi.json')
    out = {}
    if not os.path.exists(f):
        return out
    for nf, x, y, px, py in json.load(open(f))['pezzi']:
        n = os.path.splitext(os.path.basename(nf))[0]
        if n in GRUPPO['nomi']:
            a = np.asarray(Image.open(os.path.join(ART, nf)).convert('RGBA'))[..., 3] > 0
            m = np.zeros((H, W), bool)
            X, Y = x - px, y - py
            m[Y:Y + a.shape[0], X:X + a.shape[1]] = a
            out[n] = m
    return out


def maschera_porta(mappa):
    """dove stanno la porta del corridoio e il tastierino nella stanza (come li mette porta())"""
    m = np.asarray(Image.open(os.path.join(ART, PORTA['da'] + '.png')).convert('RGB'))
    x0, y0, x1, y1 = PORTA['riq']
    pa = sagoma_scura(m[y0:y1 + 1, x0:x1])
    h, w = pa.shape
    X, Y = PORTA['centro'] - w // 2, PORTA['fondo'] - h + 1
    out = np.zeros((H, W), bool)
    out[Y:Y + h, X:X + w] = pa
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
    # via la porta bianca e il tastierino: il pavimento, l'orlo e il muro continuano dal resto della fascia in basso
    colori, inv = np.unique(mappa.reshape(-1, 3), axis=0, return_inverse=True)
    q = inv.reshape(H, W)
    buco = np.zeros((H, W), bool)
    vx0, vy0, vx1, vy1 = VECCHIA
    buco[vy0:vy1, vx0:vx1] = True
    buco[ty0:ty1, tx0:tx1] = True
    fonte = np.zeros((H, W), bool)
    fonte[_s(530):H, _s(380):_s(1240)] = True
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
    print('  porta del corridoio %dx%d in x %d-%d, y %d-%d' % (w, h, X, X + w, Y, Y + h))
    return out


def forma_disegno(D, nome):
    """letto o panca sul disegno (alla sua scala): quello che il contorno scuro chiude nel riquadro e nel taglio"""
    x0, y0, x1, y1 = MOBILI_D[nome][0]
    dentro = np.zeros((DH, DW), bool)
    dentro[y0:y1, x0:x1] = True
    dentro &= poligono(TAGLIO_D[nome], DW, DH)
    return racchiuso(cv2.medianBlur(D, 3), dentro)


def fuori_nero(R):
    """il nero attorno alla stanza: il quasi nero che tocca il bordo dell'immagine"""
    nero = (R.max(2) < 40).astype(np.uint8)
    n, et = cv2.connectedComponents(nero, connectivity=8)
    bordo = np.unique(np.concatenate([et[0], et[-1], et[:, 0], et[:, -1]]))
    return np.isin(et, bordo[bordo > 0])


def disegno(file):
    """il disegno alla scala della mappa (BOX), con letto e panca a GRUPPO['scala'] attorno all'ancora (BOX coi colori
    premoltiplicati): dove erano, e sul pavimento fino a 20 px attorno (la loro ombra nel disegno), il muro e il
    marmo continuano dal resto della stanza (shift-map). Torna il disegno cosi' fatto, la stanza com'era (le strisce
    di luce si cercano li', dove il letto grande le copre come nel disegno) e le sagome di letto e panca sulla mappa"""
    D = np.asarray(Image.open(file).convert('RGB'))
    assert D.shape[:2] == (DH, DW), D.shape
    R = np.asarray(Image.fromarray(D).resize((W, H), Image.BOX)).copy()
    prima = R.copy()
    forme_d = {n: forma_disegno(D, n) for n in GRUPPO['nomi']}
    sil = np.zeros((DH, DW), bool)
    for m in forme_d.values():
        sil |= m
    s8 = sil.astype(np.uint8)
    buco_d = cv2.dilate(s8, np.ones((5, 5), np.uint8)) > 0
    buco_d |= (cv2.dilate(s8, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0) & poligono(MARMO_D, DW, DH)
    buco = np.asarray(Image.fromarray(buco_d.astype(np.uint8) * 255).resize((W, H), Image.BOX)) > 2
    # il muro di fondo dietro la testiera e' simmetrico (giunti, luci, fasce d'oro, lo zoccolo e il filo dorato del
    # pavimento): fino al filo ogni pixel del buco prende il suo speculare oltre l'asse del pannello; dove anche quello
    # e' nel buco (al centro, dove il muro e' a righe dritte), il primo pixel buono a destra nella stessa riga
    asse, filo = _s(MURO_D['asse']), _s(MURO_D['filo'])
    alto = buco.copy()
    alto[filo:] = False
    ys, xs = np.nonzero(alto)
    xm = 2 * asse - xs
    ok = (xm >= 0) & (xm < W)
    ok[ok] &= ~buco[ys[ok], xm[ok]]
    R[ys[ok], xs[ok]] = R[ys[ok], xm[ok]]
    resto = np.zeros((H, W), bool)
    resto[ys[~ok], xs[~ok]] = True
    for y in np.nonzero(resto.any(1))[0]:
        for x in np.nonzero(resto[y])[0][::-1]:
            R[y, x] = R[y, x + 1]
    # sul pavimento il marmo piatto, il colore del marmo attorno (le fasce, le strisce di luce, le venature e l'ombra
    # li rifa' venature())
    basso = buco & ~alto
    anello = (cv2.dilate(buco.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0) & ~buco
    anello &= poligono(MARMO) & ~fuori_nero(R)
    gr = R.astype(np.float32).mean(2)
    anello &= np.abs(gr - np.median(gr[anello])) < 6
    R[basso] = np.median(R[anello], 0).astype(np.uint8)
    # letto e panca piccoli al loro posto
    ys, xs = np.nonzero(sil)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    k = SCALA * GRUPPO['scala']
    X, Y = _g((bx0, by0))
    w, h = int(round((bx1 - bx0) * k)), int(round((by1 - by0) * k))
    resta = np.zeros((DH, DW), bool)
    for n, f in forme_d.items():
        if n not in VIA:
            resta |= f
    al = resta[by0:by1, bx0:bx1].astype(np.float32)
    pm = D[by0:by1, bx0:bx1].astype(np.float32) * al[..., None]
    rid = lambda v: cv2.resize(v, (w, h), interpolation=cv2.INTER_AREA)
    al_r = rid(al)
    pm_r = rid(pm)
    zona = R[Y:Y + h, X:X + w].astype(np.float32)
    R[Y:Y + h, X:X + w] = np.clip(np.rint(pm_r + zona * (1 - al_r[..., None])), 0, 255).astype(np.uint8)
    forme = {}
    for n, f in forme_d.items():
        if n in VIA:
            continue
        fa = rid(f[by0:by1, bx0:bx1].astype(np.float32))
        mm = np.zeros((H, W), bool)
        mm[Y:Y + h, X:X + w] = fa > 0.2
        forme[n] = mm
    forme.update({n: poligono([_p(q) for q in v]) for n, v in SAGOME_D.items()})
    print('  letto e panca %dx%d in x %d-%d, y %d-%d; buco %d px' % (w, h, X, X + w, Y, Y + h, int(buco.sum())))
    DEBUG.update(buco=buco)
    return R, prima, forme


def ombra(mappa, forme):
    """l'ombra di letto e panca sul marmo (la luce viene da in alto a sinistra): due fasce piatte, i toni delle fasce
    d'ombra del marmo, spostate in basso a destra; le venature restano"""
    toni = DEBUG['toni']
    sil = np.zeros((H, W), bool)
    for n in GRUPPO['nomi']:
        if n in forme:
            sil |= forme[n]
    k = hl.chiave(mappa)
    marmo_ = {f: k == hl.chiave(np.array(toni[f])) for f in toni}
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    out = mappa.copy()
    for n, (dx, dy), f, sotto in ((9, (3, 2), 1, (0, 3)), (5, (2, 1), 2, (0, 1, 3, 4))):
        o = cv2.dilate(sil.astype(np.uint8), el(n)) > 0
        o = np.roll(np.roll(o, dy, 0), dx, 1) & ~sil
        dove = o & np.any([marmo_[t] for t in sotto if t in marmo_], 0)
        out[dove] = toni[f]
    return out


def pulisci(mappa, forme, nomi=('tavolo', 'sgabello'), minimi=20):
    """i piani bianchi di tavolo e sgabello: via le macchioline chiare che il ricalco lascia dai bordi del riflesso
    lucido del disegno (le linee scure restano)"""
    cols, inv = np.unique(mappa.reshape(-1, 3), axis=0, return_inverse=True)
    idx = inv.reshape(H, W).copy()
    zona = np.zeros((H, W), bool)
    for n in nomi:
        zona |= cv2.erode(forme[n].astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    zona &= mappa.min(2) >= 200
    return cols[togli_piccole(idx, zona, minimi)].astype(np.uint8)


def ricalca(R, cache=None):
    assert R.shape[:2] == (H, W)
    mappa, n = bs.ricalca(R, SCENA)
    print('colori', n)
    if cache:
        np.savez_compressed(cache, mappa)
    return mappa


def angolo(mappa):
    """l'angolo in alto a sinistra del pavimento (Bru: "la linea deve essere uguale all'altro angolo"): la linea dorata
    lungo il muro di fondo si piega a 2:1 come nell'angolo in alto a destra e con una curva disegnata a mano entra nella
    linea del muro di sinistra; fra il piedistallo e la linea la fascia chiara, sotto il marmo; via i resti del vecchio
    gradino. Il profilo della linea e' quello vicino all'angolo (x 158-163)"""
    m = mappa.copy()
    P = {y: Counter(map(tuple, m[y, 158:164].tolist())).most_common(1)[0][0] for y in range(186, 196)}
    C = {'a': (242, 245, 238), 'd': (236, 231, 216), 'g': (222, 222, 216), 'x': (184, 173, 148), 't': P[188],
         'y': P[189], 'm': P[190], 'G': P[191], 'k': P[192]}
    lo = {189: 148, 190: 147, 191: 145, 192: 144, 193: 142, 194: 139, 195: 138, 196: 136, 197: 136}
    for x in range(138, 158):                          # la piega 2:1: ogni colonna col profilo s righe piu' giu'
        s = (159 - x) // 2
        for y in range(189, 204):
            if y in lo and x < lo[y]:
                continue
            pr = y - s
            m[y, x] = (C['d'] if y <= 195 else C['g']) if pr < 188 else P[pr] if pr <= 193 else C['a']
    curva = {196: (136, 'gg'), 197: (136, 'gg'), 198: (132, 'ggggggttyymmGGkkdd'), 199: (132, 'ggggttyymmGGkkdd'),
             200: (132, 'gggtyymmGGkkdd'), 201: (132, 'ggtymmGGkkdd'), 202: (132, 'gtymGGkkdd'), 203: (132, 'gtyxGkdd')}
    for y, (x0, t) in curva.items():
        for j, ch in enumerate(t):
            m[y, x0 + j] = C[ch]
        if y >= 200:
            for x in range(x0 + len(t), 150):
                if int(m[y, x].sum()) < 720:
                    m[y, x] = C['a']
    for y in range(202, 207):                          # i resti del vecchio gradino nel marmo
        if int(m[y, 142].sum()) < 700:
            m[y, 142] = C['a']
    return m


def fai(mappa, dis, prove):
    R, prima, forme = dis
    FORME.clear()
    FORME.update(forme)
    mappa = ali.aggancia([mappa])[0]
    mappa = ali.liscia([mappa], [R], soglia=LISCIA[0], piatte=LISCIA[1], nomi=[SCENA])[0]
    mappa = venature(mappa, R, prima, forme)
    mappa = ombra(mappa, forme)
    mappa = pulisci(mappa, forme)
    mappa = porta(mappa)
    mappa = angolo(mappa)
    hl.scrivi(SCENA, np.ascontiguousarray(mappa), prove, FONTE, NOTA)


def main():
    a = sys.argv[1:]
    if a[0] == '--cache':
        ricalca(disegno(a[1])[0], a[2])
        return
    if a[0] == '--da-cache':
        prove = a[3] if len(a) > 3 else None
        if prove:
            os.makedirs(prove, exist_ok=True)
        fai(np.load(a[1])['arr_0'], disegno(a[2]), prove)
        return
    if a[0] == '--angolo':
        f = os.path.join(ART, SCENA + '.png')
        Image.fromarray(angolo(np.asarray(Image.open(f).convert('RGB')))).save(f)
        a = ['--passi'] + a[1:]
    if a[0] == '--passi':
        prove = a[1] if len(a) > 1 else None
        if prove:
            os.makedirs(prove, exist_ok=True)
        FORME.clear()                                  # le sagome di letto (e panca) dai pezzi, prima che scrivi() li tolga
        FORME.update(forme_dai_pezzi())
        hl.scrivi(SCENA, np.asarray(Image.open(os.path.join(ART, SCENA + '.png')).convert('RGB')), prove, FONTE, NOTA)
        return
    prove = a[1] if len(a) > 1 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    dis = disegno(a[0])
    fai(ricalca(dis[0]), dis, prove)


if __name__ == '__main__':
    main()
