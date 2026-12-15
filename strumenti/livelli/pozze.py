"""Le pozze: la scena dopo il masso, ricalcata dal disegno di Bru ("l'esatta immagine che vorrei vedere per il
passaggio verso le pozze d'acqua"). In fondo il bosco scuro coi grandi alberi a radici e la pozza che ci entra coi
raggi di luce; a sinistra l'acqua scura fra la terra bagnata; a destra il prato.

Il disegno sta sulla scena con una scala sola, 1280/1408 (1408x704 -> 1280x640): cosi' i suoi alberelli a serpente e i
cespugli sono esattamente i nostri (piante138), che diventano pezzi in piedi negli stessi posti (Lei ci passa dietro).
La mappa e' il disegno a toni piatti: il prato nei cinque toni del nostro (lo stesso del masso), il resto in una
tavolozza presa dal disegno; i puntini isolati vanno via; sotto i pezzi la terra attorno.

  /usr/bin/python3 strumenti/livelli/pozze.py DISEGNO.jpg [anteprima.png]

Scrive art/livelli/pozze.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json. Il disegno non va nel repo.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import pasto_goblin as pg         # noqa: E402

LIV = rr.LIV
NOME = 'pozze'
BOSCO_Y = 300            # sopra, nel ricalco, il bosco in fondo
W, H = 1280, 640
LUM = np.array([0.299, 0.587, 0.114])
RAMPA = np.asarray(rr.PRATO_RAMPA, float)          # profondo, scuro, medio, base, luce
SFUMA = 0.7                                       # quanto si leva il rumore del disegno, prima
COLORI = 64                                       # la tavolozza del resto (terra, acqua, bosco), dal disegno
P = 'pezzi/piante138/'
# le piante del disegno, trovate confrontando i nostri pezzi col disegno in scala (l'angolo in alto a sinistra)
PIANTE = [('albero_alto_138', 16, 403, 1), ('albero_alto_138', -42, 195, 1), ('albero_alto_138', 212, 74, 1),
          ('albero_alto_138', 854, 50, 1), ('albero_alto_138_specchio', 898, 409, 0),
          ('albero_alto_138_specchio', 1078, 405, 0), ('albero_alto_138_specchio', 1134, 155, 1),
          ('albero_alto_138_specchio', 208, 411, 1),
          ('cespuglio_138_4', 348, 582, 1), ('cespuglio_138_4', 204, 246, 1), ('cespuglio_138_5', 876, 594, 0),
          ('cespuglio_138_6', 1022, 235, 1), ('cespuglio_138_5', 856, 188, 1)]
# l'ultimo numero: 1 se la pianta sta sulla terra scura. Le punte chiare delle foglie sull'orlo, che sul prato si
# fondono, li' farebbero un alone: si usa una copia senza (pezzi/pozze/<nome>_scuro.png)
SCURI = 'pezzi/pozze/'


def _vicini(a, r=1):
    """gli spostamenti (2r+1)^2 di un array 2D, col bordo ripetuto"""
    p = np.pad(a, r, mode='edge')
    h, w = a.shape
    return np.stack([p[dy:dy + h, dx:dx + w] for dy in range(2 * r + 1) for dx in range(2 * r + 1)], -1)


def moda(q, quanti=2, volte=2):
    """i pixel con al piu' 'quanti' uguali nel 3x3 (lui compreso) prendono il colore piu' frequente attorno"""
    for _ in range(volte):
        v = _vicini(q)
        conta = (v[..., :, None] == v[..., None, :]).sum(-1)
        meglio = np.take_along_axis(v, conta.argmax(-1)[..., None], -1)[..., 0]
        solo = conta[..., 4] <= quanti
        q = np.where(solo, meglio, q)
    return q


def kmeans(x, k, giri=25, seme=3):
    """k-means++ (i colori rari ma lontani, come i fiori bianchi, hanno il loro posto)"""
    rng = np.random.default_rng(seme)
    c = [x[rng.integers(len(x))]]
    d = ((x - c[0]) ** 2).sum(-1)
    for _ in range(k - 1):
        c.append(x[rng.choice(len(x), p=d / d.sum())])
        d = np.minimum(d, ((x - c[-1]) ** 2).sum(-1))
    c = np.array(c, float)
    for _ in range(giri):
        d = ((x[:, None, :] - c[None]) ** 2).sum(-1)
        e = d.argmin(1)
        for i in range(k):
            if (e == i).any():
                c[i] = x[e == i].mean(0)
    return c


def vicino(a, tav):
    """l'indice del colore della tavolozza piu' vicino, a pezzi per la memoria"""
    out = np.empty(a.shape[:2], int)
    f = a.reshape(-1, 3); o = out.reshape(-1)
    for i in range(0, len(f), 65536):
        o[i:i + 65536] = ((f[i:i + 65536, None, :] - tav[None]) ** 2).sum(-1).argmin(1)
    return out


def scuro(n):
    """la copia di un pezzo senza le punte chiare che escono dall'orlo (sulla terra scura)"""
    a = np.asarray(Image.open(os.path.join(LIV, P + n + '.png')).convert('RGBA')).copy()
    op = a[..., 3] > 0
    p = np.pad(op, 1)
    vuoti = (~p[2:, 1:-1]).astype(int) + ~p[:-2, 1:-1] + ~p[1:-1, 2:] + ~p[1:-1, :-2]
    punte = op & (vuoti >= 2) & (a[..., :3].astype(float) @ LUM > 100)
    a[punte] = 0
    os.makedirs(os.path.join(LIV, SCURI), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(os.path.join(LIV, SCURI + n + '_scuro.png'))
    return SCURI + n + '_scuro.png', int(punte.sum())


def pezzi():
    """(nome, file, x, y del piede, piede nel disegno, impronta), come scene_pianure.impiedi"""
    tutte = []
    for (n, x, y, sc) in PIANTE:
        f = scuro(n)[0] if sc else P + n + '.png'
        with open(os.path.join(LIV, P + n + '.json')) as fj:
            j = json.load(fj)
        piede, (w, h) = tuple(j['piede']), tuple(j['misura'])
        tutte.append((n, f, x + piede[0], y + piede[1], piede, rr.impronta(n, w, h)))
    return tutte


def coperto(tutte):
    """dove i pezzi coprono la mappa"""
    m = np.zeros((H, W), bool)
    for (n, f, fx, fy, piede, _) in tutte:
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        h, w = a.shape
        x0, y0 = fx - piede[0], fy - piede[1]
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        m[ya:yb, xa:xb] |= a[ya - y0:yb - y0, xa - x0:xb - x0]
    return m


def ricalca(disegno):
    """la mappa a toni piatti: si ricalca sui pixel del disegno (i colori della tavolozza, via i puntini), poi si
    scala prendendo il pixel piu' vicino, senza mescolare i colori"""
    d = Image.open(disegno).convert('RGB')
    DW, DH = d.size
    a = np.asarray(d.filter(ImageFilter.GaussianBlur(SFUMA))).astype(float)    # via il rumore del jpeg
    lum = a @ LUM
    # il prato: vicino alla rampa del nostro, verde, sotto il bosco, e intorno quasi tutto prato
    dist = np.sqrt(((a[..., None, :] - RAMPA[None, None]) ** 2).sum(-1)).min(-1)
    verde = (dist < 30) & (a[..., 1] - a[..., 0] > 30) & (lum > 72)
    intorno = _vicini(verde.astype(np.uint8), 4).mean(-1)
    prato = verde & (intorno > 0.55)
    prato[:int(140 * DH / H)] = False
    # i toni del prato: la rampa per luminosita' (le soglie a meta' fra i toni)
    soglie = (RAMPA[1:] @ LUM + RAMPA[:-1] @ LUM) / 2
    tono = np.searchsorted(soglie, lum)
    # il resto: la tavolozza dal disegno (fuori dai pezzi)
    tutte = pezzi()
    cop = coperto(tutte)
    ys = ((np.arange(H) + 0.5) * DH / H).astype(int)
    xs = ((np.arange(W) + 0.5) * DW / W).astype(int)
    cop_d = np.zeros((DH, DW), bool)
    cop_d[np.ix_(ys, xs)] = cop
    resto = ~prato & ~cop_d
    rng = np.random.default_rng(5)
    campione = a[resto][rng.choice(resto.sum(), 50000, replace=False)]
    tav = kmeans(campione, COLORI)
    q = vicino(a, tav) + len(RAMPA)
    q[prato] = tono[prato]
    q = moda(q, 3)
    q = moda(q[np.ix_(ys, xs)], 1, 1)
    prato = prato[np.ix_(ys, xs)]
    a = a[np.ix_(ys, xs)]
    colori = np.concatenate([RAMPA, tav])
    return q, colori, prato, tutte, cop, a


def gonfia(m, r=1):
    return _vicini(m.astype(np.uint8), r).max(-1) > 0


def stringi(m, r=1):
    return _vicini(m.astype(np.uint8), r).min(-1) > 0


def pezzetti(m, minimo):
    """i pezzi connessi di m (4-vicini) piu' piccoli di 'minimo' pixel"""
    from collections import deque
    h, w = m.shape
    vis = np.zeros_like(m)
    via = np.zeros_like(m)
    for y0, x0 in zip(*np.nonzero(m)):
        if vis[y0, x0]:
            continue
        q = deque([(y0, x0)]); vis[y0, x0] = True; pezzo = []
        while q:
            y, x = q.popleft(); pezzo.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not vis[ny, nx]:
                    vis[ny, nx] = True; q.append((ny, nx))
        if len(pezzo) < minimo:
            ys, xs = zip(*pezzo); via[list(ys), list(xs)] = True
    return via


def riempi(q, buco):
    """i pixel nel buco prendono, dall'orlo verso dentro, il colore piu' frequente fra i vicini gia' fatti"""
    q = q.copy(); buco = buco.copy()
    while buco.any():
        v = _vicini(np.where(buco, -1, q))
        noti = v >= 0
        if not (noti.any(-1) & buco).any():
            break
        conta = ((v[..., :, None] == v[..., None, :]) & noti[..., None, :]).sum(-1) * noti
        meglio = np.take_along_axis(v, conta.argmax(-1)[..., None], -1)[..., 0]
        ora = buco & noti.any(-1)
        q[ora] = meglio[ora]; buco[ora] = False
    return q


# il bosco in fondo: sopra questa linea non si va (sotto le radici dei grandi alberi)
BOSCO = [(0, 215), (120, 228), (200, 242), (300, 222), (400, 212), (560, 205), (700, 205), (880, 212), (1000, 222),
         (1080, 240), (1160, 250), (1280, 250)]
ENTRATA = (503, 630)                              # dal masso (la sua strada esce in cima a x 503)
# il passaggio verso la palude: la pozza in fondo fra i due grandi alberi, coi raggi di luce; Lei la guada fino in
# cima (y 100-112), di la' l'ingresso della palude (palude.py). Fuori dalle ninfee
POZZA = [(530, 272), (530, 190), (570, 140), (590, 100), (700, 100), (730, 150), (770, 200), (770, 272)]


def main(disegno, anteprima=None):
    q, colori, prato, tutte, cop, a = ricalca(disegno)
    # sotto i pezzi: l'orlo attorno a ognuno (dove il disegno ha ancora un po' del suo albero) prende la terra attorno
    q = riempi(q, gonfia(cop, 2) & ~cop)
    # l'acqua: i colori verde-azzurri scuri sotto il bosco, con le ninfee e le foglioline che ci galleggiano
    c = colori.astype(int)
    teal = (c[:, 2] - c[:, 0] >= 6) & (c[:, 1] - c[:, 2] < 9)
    teal[:len(RAMPA)] = False
    acqua = teal[q]
    acqua = stringi(gonfia(acqua, 2), 2)              # le ninfee e le foglioline dentro
    acqua = gonfia(stringi(acqua, 1), 1)              # via i fili sottili (i bordi scuri della terra)
    acqua &= ~pezzetti(acqua, 60)
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = zip(*BOSCO)
    bosco = yy < np.interp(xx, bx, by)
    # le ombre ai piedi delle piante: sul prato lungo la sua rampa, sul resto un tono piu' scuro della tavolozza
    out = colori[q]
    giu = np.zeros((H, W), int)
    for (n, f, fx, fy, piede, imp) in tutte:
        w = Image.open(os.path.join(LIV, f)).size[0]
        rx = max(5.0, 0.32 * w); ry = max(2.5, rx * 0.32); cx, cy = fx + 3, fy - 1
        if 'albero_alto' in n:
            rx, ry = max(13.0, 0.13 * w), 6.0
        e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        giu += np.where(e < 0.55, 2, np.where(e <= 1, 1, 0))
    out = pg.scendi(out, giu)
    lum = colori @ LUM
    scuro = np.array([int(np.argmin(np.where(lum < lum[i] - 6, ((colori - colori[i] * 0.78) ** 2).sum(-1), 1e9)))
                      if lum[i] > lum.min() + 6 else i for i in range(len(colori))])
    fuori = (giu > 0) & (q >= len(RAMPA))
    q2 = q.copy()
    for _ in range(2):
        q2 = np.where(fuori & (giu > _), scuro[q2], q2)
    out[fuori] = colori[q2][fuori]
    rr._salva(out, os.path.join(LIV, NOME + '.png'))
    # dove si cammina: sotto il bosco, fuori dall'acqua e dalle impronte; solo il pezzo che tocca l'entrata
    cammino = pg.passi(tutte, misura=(H, W))
    ok = (cammino[..., 3] > 0) & ~acqua & ~bosco
    ok[H - 40:, 450:560] = ~acqua[H - 40:, 450:560]            # l'entrata dal masso, fino al bordo
    from PIL import ImageDraw
    pol = Image.new('L', (W, H), 0)
    ImageDraw.Draw(pol).polygon(POZZA, fill=1)
    pol = np.asarray(pol) > 0
    lum_ = colori @ LUM
    vivo = ((c[:, 1] - c[:, 0] >= 20) & (lum_ >= 55)) | (lum_ >= 150)       # le foglie verdi e i fiori bianchi
    ninfee = pol & stringi(gonfia(vivo[q], 2), 2)
    ninfee &= pezzetti(ninfee, 600)                 # non i raggi di luce, lunghi
    ninfee[:135] = False                            # lassu' solo i raggi
    ninfee &= ~pezzetti(ninfee, 15)
    pozza = pol & acqua & ~gonfia(ninfee, 3)
    ok |= pozza & stringi(pozza | ok, 2)
    ok &= ~pezzetti(ok, 20000)
    cammino[:] = 0
    cammino[ok] = (255, 255, 255, 255)
    rr._salva(cammino, os.path.join(LIV, NOME + '_passi.png'))
    gu = np.zeros((H, W, 4), np.uint8)
    gu[gonfia(pol & acqua, 2)] = (255, 255, 255, 255)
    rr._salva(gu, os.path.join(LIV, NOME + '_guado.png'))
    pr = np.zeros((H, W, 4), np.uint8)
    pr[prato & ~cop] = (255, 255, 255, 255)
    rr._salva(pr, os.path.join(LIV, NOME + '_prato.png'))
    nota = "Scritto da strumenti/livelli/pozze.py: non toccare a mano."
    with open(os.path.join(LIV, NOME + '_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": []}, f)
        f.write('\n')
    with open(os.path.join(LIV, NOME + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede "
                                   "nel disegno].",
                   "pezzi": [[t[1], int(t[2]), int(t[3]), int(t[4][0]), int(t[4][1])]
                             for t in sorted(tutte, key=lambda t: t[3])]}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    pianta = {
        "_nota": "Le pozze, ricalcate dal disegno di Bru da strumenti/livelli/pozze.py: dopo il masso; in fondo il "
                 "bosco scuro e la pozza con le ninfee, a sinistra l'acqua fra la terra bagnata, a destra il prato "
                 "(di la' la pianura vuota, poi la salita alla collina).",
        "nome": "Le pozze",
        "mappa": NOME + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2,
        "pezzi": NOME + "_pezzi.json", "passi": NOME + "_passi.png", "prato": NOME + "_prato.png",
        "fiori": NOME + "_fiori.json", "guado": NOME + "_guado.png",
        # salendo nella pozza in fondo Lei rimpicciolisce (da 1 a y0 fino a s1 a y1), l'illusione della prospettiva
        "prospettiva": {"y0": 215, "y1": 100, "s1": 0.5},
        "limiti": [0, 0, W, H], "partenza": [ENTRATA[0], ENTRATA[1]], "verso": [0, -1],
        "stanze": [{"nome": "Dal masso", "rett": [400, 520, 640, 640]},
                   {"nome": "Verso la palude", "rett": [530, 60, 770, 272]},
                   {"nome": "L'acqua fra la terra", "rett": [0, 230, 560, 640]},
                   {"nome": "Verso la pianura", "rett": [1100, 360, 1280, 640]},
                   {"nome": "Le pozze", "rett": [0, 0, W, H]}],
    }
    with open(os.path.join(LIV, NOME + '.json'), 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if anteprima:
        im = Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).convert('RGBA')
        for t in sorted(tutte, key=lambda t: t[3]):
            p_ = Image.open(os.path.join(LIV, t[1])).convert('RGBA')
            im.paste(p_, (int(t[2] - t[4][0]), int(t[3] - t[4][1])), p_)
        im.convert('RGB').save(anteprima)
    print('%s: %dx%d, %d pezzi, %d pixel dove si cammina' % (NOME, W, H, len(tutte), ok.sum()))
    togli()


# Bru: "togli l'albero e l'arbusto che sono dentro le pozze dell'entrata che stonano": in basso, vicino all'entrata
# dal masso (i piedi nel mondo)
VIA = [('albero_alto_138_specchio', 300, 636), ('cespuglio_138_4', 380, 626),      # Bru: "togli l'albero e l'arbusto"
       ('albero_alto_138', 62, 420), ('albero_alto_138', 316, 299), ('cespuglio_138_4', 236, 290)]   # "non devono esserci"


def etichette(m):
    """pezzi connessi (8-vicini) di m: (etichette, quanti)"""
    lab = np.zeros(m.shape, np.int32); n = 0
    h, w = m.shape
    for y, x in zip(*np.nonzero(m)):
        if lab[y, x]:
            continue
        n += 1; pila = [(y, x)]; lab[y, x] = n
        while pila:
            cy, cx = pila.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; pila.append((ny, nx))
    return lab, n


def togli():
    """leva i pezzi in VIA e, sotto, il loro ricalco del disegno: ci mette l'acqua, la terra o il prato dei vicini
    (ogni pixel prende la specie che gli arriva dall'orlo; poi pezzi grandi copiati da poco piu' in la' dove la
    specie e' la stessa, cosi' la trama resta quella del disegno); rifa' dove si cammina e il prato li'"""
    fp = os.path.join(LIV, NOME + '_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    via = [p for p in pj['pezzi'] if any(n in p[0] and (p[1], p[2]) == (x, y) for n, x, y in VIA)]
    if not via:
        return
    img = np.asarray(Image.open(os.path.join(LIV, NOME + '.png')).convert('RGB'))

    def coperto(pezzi):
        m = np.zeros((H, W), bool)
        for f, x, y, px, py in pezzi:
            a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
            x0, y0 = x - px, y - py; h, w = a.shape
            ya, yb, xa, xb = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + w)
            m[ya:yb, xa:xb] |= a[ya - y0:yb - y0, xa - x0:xb - x0]
        return m
    resto = [p for p in pj['pezzi'] if p not in via]
    buco = gonfia(coperto(via), 3)
    altri = coperto(resto)
    prato = np.asarray(Image.open(os.path.join(LIV, NOME + '_prato.png')))[..., 3] > 0
    c = img.astype(int); R, G, B = c[..., 0], c[..., 1], c[..., 2]; lum = (R * 3 + G * 6 + B) / 10
    acqua = (B - R >= 6) & (G - B < 9) & ~prato & (lum < 95)
    terra = ~prato & ~acqua & (R >= G - 4) & (R - B >= 8) & (lum < 105)
    specie = np.full((H, W), 3, np.int32)                 # 0 terra, 1 acqua, 2 prato, 3 altro (chiome, tronchi)
    specie[terra] = 0; specie[acqua] = 1; specie[prato] = 2
    yy = np.arange(H)[:, None] * np.ones((1, W), int)
    specie[(specie == 3) & (yy < BOSCO_Y)] = 4         # 4 il bosco in fondo (tronchi e buio)
    cl = riempi(specie, buco | ((specie == 3) & gonfia(buco, 40)))
    for _ in range(3):                                # orli tondi: ogni pixel la specie piu' presente nei 15x15
        conta = np.stack([np.asarray(Image.fromarray((cl == k).astype(np.uint8) * 255).filter(
            ImageFilter.BoxBlur(7))) for k in range(5)], -1)
        cl = np.where(buco, conta.argmax(-1), cl)
    poca = buco & (cl == 1) & pezzetti(buco & (cl == 1), 2500)      # pozzette sole nel buco: erano ombre
    cl = np.where(poca, 0, cl)
    sorgente = ~buco & ~gonfia(altri, 2)
    sorgente[:260, 400:900] = False                   # non la pozza in fondo col bosco aperto: non va ripetuta
    bosco = sorgente & (yy < BOSCO_Y)                 # il bosco si copia solo dal bosco, alla stessa altezza
    sorgente &= yy >= 280                             # il resto sotto il bosco: niente tronchi da copiare
    out = img.copy(); im = img.astype(np.float64)
    F = lambda a: np.fft.rfft2(a.astype(np.float64), s=(H, W))     # noqa: E731
    Fbad = F(~sorgente); Fbad_b = F(~bosco); Fq = F((im ** 2).sum(-1)); Fc = [F(im[..., k]) for k in range(3)]
    Fdiv = [F((specie != k) & (specie != 3)) for k in range(5)]; F3 = F(specie == 3)
    # come un timbro, a riquadri di 40 dall'orlo verso dentro: per ogni riquadro un pezzo della stessa specie preso
    # altrove (sotto il bosco, lontano dai pezzi), quello che attorno somiglia di piu' a cio' che c'e' gia'
    noto = ~buco; usato = np.zeros((H, W), bool)
    dist = np.zeros((H, W), np.int32); m = noto.copy(); d = 0
    while not m.all():
        d += 1; g = gonfia(m, 1); dist[g & ~m] = d; m = g
    T = 40
    pezzi = []
    for k in (0, 1, 2, 4):
        t = 400 if k == 1 else T                      # l'acqua scura, quasi piatta, tutta d'un pezzo: a riquadri
        for y0 in range(0, H, t):                     # si vedeva la quadrettatura
            for x0 in range(0, W, t):
                b = np.zeros((H, W), bool); b[y0:y0 + t, x0:x0 + t] = True; b &= buco & (cl == k)
                if b.any():
                    pezzi.append((dist[b].min(), k, b))
    pezzi.sort(key=lambda t: t[0])
    for _, k, b in pezzi:
        tutto = gonfia(b, 4)
        ty, tx = np.nonzero(tutto)
        y0, y1, x0, x1 = ty.min(), ty.max() + 1, tx.min(), tx.max() + 1
        h, w = y1 - y0, x1 - x0
        corr = lambda Fa, m: np.fft.irfft2(Fa * np.conj(F(m)), s=(H, W))[:H - h + 1, :W - w + 1]  # noqa: E731
        bb = gonfia(b, 2)[y0:y1, x0:x1]
        costo = (1e9 * (corr(Fbad_b if k == 4 else Fbad, tutto[y0:y1, x0:x1]) > 0.5) + 3000 * corr(Fdiv[k], bb)
                 + 300 * corr(F3, bb) + 40 * corr(F(usato), bb))   # lo stesso pezzo una volta sola
        if k == 4:
            costo[np.abs(np.arange(H - h + 1) - y0) > 24] = np.inf
        orlo = (tutto & ~b & noto)[y0:y1, x0:x1].astype(np.float64)
        if orlo.sum() > 10:
            ssd = corr(Fq, orlo)
            for ch in range(3):
                ssd -= 2 * corr(Fc[ch], orlo * out[y0:y1, x0:x1, ch].astype(np.float64))
            costo += ssd / orlo.sum()
        ty0, tx0 = np.unravel_index(np.argmin(costo), costo.shape)
        dy, dx = ty0 - y0, tx0 - x0
        ys, xs = np.nonzero(b)
        out[ys, xs] = img[ys + dy, xs + dx]; noto[ys, xs] = True; usato[ys + dy, xs + dx] = True
    cols, inv = np.unique(out.reshape(-1, 3), axis=0, return_inverse=True)       # via le giunture sottili
    q = inv.reshape(H, W).astype(np.int32)
    q = np.where(buco, moda(q, 3, 3), q)
    out = cols[q].astype(np.uint8)
    rr._salva(out, os.path.join(LIV, NOME + '.png'))
    pj['pezzi'] = resto
    with open(fp, 'w') as f:
        json.dump(pj, f, indent=1, ensure_ascii=False)
        f.write('\n')
    ps = np.asarray(Image.open(os.path.join(LIV, NOME + '_passi.png'))).copy()
    ok = ps[..., 3] > 0
    ok = np.where(buco, (cl == 0) | (cl == 2), ok)    # sulla terra e sul prato si cammina, nell'acqua e nel bosco no
    ok &= ~pezzetti(ok, 20000)
    ps[:] = 0; ps[ok] = 255
    rr._salva(ps, os.path.join(LIV, NOME + '_passi.png'))
    pr = np.zeros((H, W, 4), np.uint8)
    pr[np.where(buco, cl == 2, prato)] = 255
    rr._salva(pr, os.path.join(LIV, NOME + '_prato.png'))
    print('tolti', len(via), 'pezzi; rifatti', int(buco.sum()), 'pixel')


if __name__ == '__main__':
    if sys.argv[1] == '--togli':
        togli()
    else:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
