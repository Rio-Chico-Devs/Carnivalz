"""L'acqua trasparente col letto del fiume visibile e le sponde di sabbia (Bru, col disegno 142 di un altro autore, da cui
si prende solo la tecnica: "un letto del fiume visibile e l'acqua sopra trasparente con una tonalita' sul blu ...
aggiungendo anche leggere sponde sabbiose sempre intorno al fiume"; poi: "riduci il numero di ninfee, alcune finiscono
sotto la sponda e sono troppe, i sassi devono avere un contorno verde acqua se sull'acqua").

  - il letto: sabbia vicino alle rive, ghiaia piu' in la', sassi a gruppi, massi dove e' fondo e sassolini sparsi
    (ognuno con la luce in alto a sinistra e l'ombra sul letto in basso a destra); i granelli a gruppetti, mai pixel
    sparsi;
  - l'acqua sopra: cinque fasce di profondita' (quanto si e' lontani dalla riva, coi bordi mossi), ognuna una tinta
    che lascia vedere il letto tanto meno quanto e' piu' fonda: colore = letto * assorbimento * (1 - alfa) + acqua *
    alfa. Cinque fasce per quattro livelli del letto fanno venti colori, a fasce nette, senza sfumature ne' scacchiera.
    Sotto la riva di la' (quella in alto) una fascia piu' scura: la sua ombra;
  - alla riva una riga di schiuma rotta; i sassi che toccano l'acqua col contorno verde acqua dove la toccano;
  - le sponde di sabbia: il prato vicino alla riva (5-11 pixel, a bordo mosso; anche dietro i sassi della sponda),
    coi suoi gradini d'ombra; sul filo la sabbia bagnata, piu' scura. Sulla sabbia niente fiori e niente erba ai passi;
  - le luci sul fondo (caustiche): sull'acqua bassa i bordi delle celle di Worley, mossi dal rumore, linee chiare di un
    pixel che si spostano piano. Nella pagina le fa il disegno dell'acqua del ruscello (stessa formula: luci());
    nelle mappe non ci sono (l'acqua ferma dell'albero ha il letto e le fasce, senza luci).
  - le ninfee del ruscello: due gruppi invece di tre, ognuno ridotto (le foglie di dietro tolte: quelle davanti
    restano intere), messi dove non toccano la riva. Non sono nella mappa: sono pezzi a parte (ninfee_cullate) che la
    pagina disegna sopra l'acqua e culla piano, un pixel in qua e in la'.

  python3 strumenti/livelli/acque.py ninfee      le ninfee ridotte (pezzi/ruscello/ninfee_*_poche.png)
  python3 strumenti/livelli/acque.py ruscello    la mappa del ruscello con l'acqua nuova (dalla mappa del commit
                                                 BASE_RUSCELLO), la sabbia, le ninfee cullate; e il prato e i fiori
                                                 della zona (con le ombre nuove: ombre_ruscello.py)
  L'albero (acqua ferma): lo fa ombre_cose.py alla fine delle ombre (statica()).
"""
import io
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import prato as _prato             # noqa: E402
import ombre_nette as on           # noqa: E402

REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LIV = os.path.join(REPO, 'art', 'livelli')
NUOVI = os.path.join(LIV, 'pezzi', 'ruscello')
BASE_RUSCELLO = 'e91e689'          # la mappa del ruscello com'era prima dell'acqua nuova

# ---------------------------------------------------------------- i colori
LETTO = np.array([(236, 224, 180), (210, 192, 150), (170, 156, 126), (104, 96, 100)], float)   # chiaro .. scuro
ACQUA = np.array([(120, 230, 222), (88, 210, 220), (60, 182, 212), (42, 152, 200), (34, 124, 186)], float)
ALFA = np.array([0.42, 0.52, 0.60, 0.66, 0.72])                 # quanto copre l'acqua, fascia per fascia
ASS = np.array([0.74, 0.94, 1.0])                                # il rosso se ne va prima
PAL = np.rint(LETTO[None] * ASS * (1 - ALFA[:, None, None]) + ACQUA[:, None] * ALFA[:, None, None]).astype(int)
LUCI = np.array([(212, 255, 242), (184, 246, 236)])              # le luci sul fondo, nelle due fasce basse
SCHIUMA = np.array((200, 246, 236))
VERDE_ACQUA = np.array((104, 210, 182))                          # il contorno dei sassi dove toccano l'acqua
SABBIA = np.array([(92, 88, 92), (140, 126, 108), (186, 164, 124), (218, 198, 146), (236, 222, 170)])  # come il prato
# dove salta il pesciolino (Bru, foto 143: "perfettamente centrale nella conca d'acqua di fianco alle ninfee"): il
# mezzo dello stagno a sinistra delle ninfee, a 35 pixel dalla riva
PESCE = (366, 312)
SOGLIE = (4, 9, 16, 26)            # i bordi delle fasce (pixel dalla riva)
PASSO_LUCI, ONDA_LUCI, VEL_LUCI = 15, 9, 0.8      # le celle delle luci, quanto le storce il rumore, quanto vanno
# le ninfee
NINFEE_VECCHIE = [('ninfee_loto', 444, 346), ('ninfee_fiori', 340, 354), ('ninfee_fiori', 140, 588)]
TOGLI = {                          # le foglie di dietro da togliere: un punto dentro ognuna (nel disegno del gruppo)
    'ninfee_loto': [(28, 15), (14, 44), (84, 73), (90, 35), (95, 56)],
    'ninfee_fiori': [(30, 8), (10, 47), (8, 58), (19, 73), (48, 78), (87, 37), (84, 50), (26, 31)],
}


# ---------------------------------------------------------------- misure
def _passo(m, k):
    """un passo di allargamento (a ottagono: a croce e intero a passi alterni)"""
    p = np.pad(m, 1)
    n = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    if k % 2 == 0:
        n |= p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
    return n


def distanza(dentro, fino):
    """per ogni pixel dentro: a quanti passi (a ottagono) c'e' il fuori; 0 sul bordo, al piu' fino"""
    dist = np.where(dentro, fino, 0)
    fuori = ~dentro
    for k in range(1, fino + 1):
        fuori = _passo(fuori, k)
        dist[dentro & fuori & (dist == fino)] = k - 1
    return dist


def corsa_su(m):
    """per ogni pixel vero, quanti veri di fila ci sono sopra di lui, lui compreso"""
    d = np.zeros(m.shape, int)
    run = np.zeros(m.shape[1], int)
    for y in range(m.shape[0]):
        run = np.where(m[y], run + 1, 0)
        d[y] = run
    return d


def h32(a):
    """lo stesso miscuglio di numeri della pagina (modello.html, h32)"""
    a = np.asarray(a, np.uint64) & 0xFFFFFFFF
    a = ((a ^ 61) ^ (a >> 16)) & 0xFFFFFFFF
    a = (a + (a << 3)) & 0xFFFFFFFF
    a = (a ^ (a >> 4)) & 0xFFFFFFFF
    a = (a * 0x27d4eb2d) & 0xFFFFFFFF
    return (a ^ (a >> 15)) & 0xFFFFFFFF


def rnd(k, m, j):
    k, m, j = (np.asarray(v, np.int64) for v in (k, m, j))
    x = ((k * 73856093) & 0xFFFFFFFF) ^ ((m * 19349663) & 0xFFFFFFFF) ^ ((j * 83492791) & 0xFFFFFFFF)
    return h32(x) / 4294967296.0


# ---------------------------------------------------------------- l'acqua
def acqua(acq, seme=142):
    """il letto e l'acqua sopra: le fasce, i livelli del letto, i colori fermi (con la schiuma alla riva), e per le luci
    della pagina: dove ci sono (1 fascia 0, 2 fascia 1, 0 niente) e il rumore che le storce (wx, wy, 0..1)"""
    H, W = acq.shape
    rng = np.random.default_rng(seme)
    prof = distanza(acq, 40)
    rumore = _prato.liscio(H, W, 18, 14, seme + 1)
    rumore2 = _prato.liscio(H, W, 7, 6, seme + 2)
    pp = prof + (rumore - 0.5) * 6
    fascia = np.digitize(pp, SOGLIE)
    fascia = np.where(acq & (corsa_su(acq) <= 3), np.minimum(fascia + 1, 4), fascia)   # l'ombra della riva di la'
    # il letto: 0 chiaro, 1 sabbia, 2 ghiaia e limo, 3 scuro
    liv = np.where(pp < 9 + rumore2 * 6, 1, 2)
    liv = np.where((pp > 20) & (rumore2 > 0.62), 3, liv)
    gr = _prato.liscio(H, W, 3, 3, seme + 3)
    liv = np.where((liv == 1) & (gr > 0.80), 0, liv)
    liv = np.where((liv == 2) & (gr < 0.16), 3, liv)
    liv = np.where((liv == 2) & (gr > 0.86), 1, liv)

    def sasso(cy, cx, r):
        ry = r * rng.uniform(0.6, 0.85)
        y0, y1, x0, x1 = int(cy - ry - 3), int(cy + ry + 4), int(cx - r - 3), int(cx + r + 4)
        if y0 < 0 or x0 < 0 or y1 > H or x1 > W or prof[cy, cx] < r + 2:
            return
        Y, X = np.mgrid[y0:y1, x0:x1]
        e = ((X - cx) / r) ** 2 + ((Y - cy) / ry) ** 2
        sub = liv[y0:y1, x0:x1]
        sub[(((X - cx - 1.5) / r) ** 2 + ((Y - cy - 1.2) / ry) ** 2 <= 1) & (e > 1)] = 3     # l'ombra sul letto
        corpo = e <= 1
        luce = corpo & (((X - cx + r * 0.35) / (r * 0.7)) ** 2 + ((Y - cy + ry * 0.35) / (ry * 0.7)) ** 2 <= 1)
        scuro = corpo & ((X - cx) + (Y - cy) * 1.3 > r * 0.45)
        sub[corpo] = 1
        sub[luce] = 0
        sub[scuro & ~luce] = 2

    ys, xs = np.nonzero(acq & (prof >= 6))
    if len(ys):
        quanti = max(1, int(len(ys) / 1500))
        for _ in range(quanti):                                  # i gruppi
            i = rng.integers(len(ys))
            for _k in range(int(rng.integers(2, 6))):
                sasso(int(ys[i] + rng.normal(0, 5)), int(xs[i] + rng.normal(0, 7)), rng.uniform(2.0, 4.5))
        ys2, xs2 = np.nonzero(acq & (prof >= 14))
        for _ in range(int(len(ys2) / 2600)):                    # i massi nel fondo
            i = rng.integers(len(ys2))
            sasso(int(ys2[i]), int(xs2[i]), rng.uniform(6.0, 9.5))
        for _ in range(int(len(ys) / 600)):                      # i sassolini sparsi
            i = rng.integers(len(ys))
            sasso(int(ys[i]), int(xs[i]), rng.uniform(1.4, 2.2))
    colore = PAL[np.clip(fascia, 0, 4), liv]
    schiuma = acq & (prof == 0) & (rumore2 > 0.35)
    colore[schiuma] = SCHIUMA
    rumore3 = _prato.liscio(H, W, 9, 9, seme + 4)
    luci = np.where(acq & (fascia <= 1) & (rumore3 > 0.42) & ~schiuma, fascia + 1, 0)
    return dict(prof=prof, fascia=fascia, liv=liv, colore=colore, schiuma=schiuma, luci=luci,
                wx=_prato.liscio(H, W, 12, 12, seme + 5), wy=_prato.liscio(H, W, 12, 12, seme + 6))


def luci(A, t, box=None):
    """le luci sul fondo al tempo t (secondi): dove sono accese (come le fa la pagina)"""
    H, W = A['luci'].shape
    y0, x0, y1, x1 = box if box else (0, 0, H, W)
    Y, X = np.mgrid[y0:y1, x0:x1].astype(float)
    tt = t * VEL_LUCI
    Xw = X + (A['wx'][y0:y1, x0:x1] - 0.5) * ONDA_LUCI + 2.0 * np.cos(tt + Y / 19.0)
    Yw = Y + (A['wy'][y0:y1, x0:x1] - 0.5) * ONDA_LUCI + 2.0 * np.sin(tt + X / 23.0)
    cx0, cy0 = np.floor(Xw / PASSO_LUCI).astype(int), np.floor(Yw / PASSO_LUCI).astype(int)
    f1 = np.full(X.shape, 1e9)
    f2 = np.full(X.shape, 1e9)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = cx0 + dx, cy0 + dy
            fa = rnd(cx, cy, 1) * 6.283
            px = (cx + 0.5 + 0.35 * np.cos(fa * 1.3 + tt) + (rnd(cx, cy, 2) - 0.5) * 0.6) * PASSO_LUCI
            py = (cy + 0.5 + 0.35 * np.sin(fa + tt) + (rnd(cx, cy, 3) - 0.5) * 0.6) * PASSO_LUCI
            d = np.hypot(Xw - px, Yw - py)
            f2 = np.where(d < f1, f1, np.minimum(f2, d))
            f1 = np.minimum(f1, d)
    return ((f2 - f1) < 0.9) & (A['luci'][y0:y1, x0:x1] > 0)


# ---------------------------------------------------------------- la sabbia e i sassi
def sabbia(img, acq, zona, escludi=None, seme=143):
    """le sponde di sabbia sul prato vicino alla riva (l'acqua e, attaccati, i sassi e le pareti della sponda), coi
    gradini d'ombra del prato (quanto la mappa e' piu' scura del prato rifatto); torna dove"""
    H, W = acq.shape
    R = on.prato_rifatto(zona, H)
    kC, kR = on._indici(img), on._indici(R)
    prato = kC >= 0
    per_riva = ~prato & ~acq if escludi is None else ~prato & ~acq & ~escludi
    riva = acq.copy()
    for k in range(1, 15):
        riva |= _passo(riva, k) & per_riva
    d = distanza(~riva, 14)
    largo = 5 + _prato.liscio(H, W, 18, 14, seme) * 6
    dove = prato & ~riva & (d < largo)
    ombra = np.where(kR >= kC, kR - kC, 0)
    gs = _prato.liscio(H, W, 3, 3, seme + 1)
    grana = np.where(gs > 0.80, 4, np.where(gs < 0.17, 2, 3))
    grana = np.where(d == 0, 2, grana)                           # sul filo: bagnata
    img[dove] = SABBIA[np.clip(grana - ombra, 0, 4)[dove]]
    return dove


def verde_acqua(img, acq, sassi, posato=None, escludi=None):
    """il contorno verde acqua dei sassi dove toccano l'acqua: l'anello dei sassi nell'acqua (i pixel che toccano
    l'acqua libera, non il sasso ne' le ninfee) e i sassi e le pareti della sponda sul filo dell'acqua"""
    libera = acq & ~sassi & (np.zeros(acq.shape, bool) if posato is None else ~posato)
    p = np.pad(libera, 1)
    tocca = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    kC = on._indici(img)
    sab = np.zeros(acq.shape, bool)
    for c in SABBIA:
        sab |= np.all(img == c, -1)
    dove = (sassi & tocca) | (~acq & tocca & (kC < 0) & ~sab)
    if escludi is not None:
        dove &= ~escludi
    img[dove] = VERDE_ACQUA
    return dove


def _prato_e_fiori(zona, via):
    """dove ora e' sabbia (o acqua): non piu' erba ai passi, e i fiori in piedi tolti"""
    pianta = json.load(open(os.path.join(LIV, zona + '.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pianta['prato'])
    pr = np.asarray(Image.open(fp).convert('RGBA')).copy()
    pr[via] = 0
    Image.fromarray(pr).save(fp)
    ff = os.path.join(LIV, pianta['fiori'])
    fj = json.load(open(ff, encoding='utf-8'))
    H, W = via.shape
    prima = len(fj['fiori'])
    fj['fiori'] = [f for f in fj['fiori'] if not (0 <= f[1] < H and 0 <= f[0] < W and via[f[1], f[0]])]
    with open(ff, 'w', encoding='utf-8') as f:
        json.dump(fj, f, ensure_ascii=False)
        f.write('\n')
    return prima - len(fj['fiori'])


# ---------------------------------------------------------------- le ninfee
def _zone(dentro):
    """le zone a quattro vicini: etichette"""
    H, W = dentro.shape
    lab = np.zeros((H, W), int)
    n = 0
    for y in range(H):
        for x in range(W):
            if dentro[y, x] and not lab[y, x]:
                n += 1
                lab[y, x] = n
                pila = [(y, x)]
                while pila:
                    cy, cx = pila.pop()
                    for yy, xx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                        if 0 <= yy < H and 0 <= xx < W and dentro[yy, xx] and not lab[yy, xx]:
                            lab[yy, xx] = n
                            pila.append((yy, xx))
    return lab


def ninfee_poche():
    """i gruppi di ninfee ridotti: le zone dentro i contorni scuri sono le foglie; si tolgono quelle di dietro (TOGLI)
    col loro contorno, se non tocca una foglia che resta (quelle davanti restano intere); via i pezzetti rimasti soli"""
    import ruscello_radenna as R
    for nome, togli in TOGLI.items():
        f, piede, _ = R.pezzo(nome)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).copy()
        a[R._e_acqua_del_pezzo_v(a.astype(float))] = 0           # la sua acqua (l'alone) no: e' la nostra
        op = a[..., 3] > 0
        lum = a[..., :3].astype(float) @ np.array([0.3, 0.55, 0.15])
        bordo = op & (lum < 60)
        lab = _zone(op & ~bordo)
        via = np.zeros(op.shape, bool)
        for (x, y) in togli:
            assert lab[y, x] > 0, (nome, x, y)
            via |= lab == lab[y, x]
        tenuti = op & ~bordo & ~via
        p = np.pad(tenuti, 1)
        vicino = tenuti.copy()
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                vicino |= p[dy:dy + op.shape[0], dx:dx + op.shape[1]]
        a[via | (bordo & ~vicino)] = 0
        resto = _zone(a[..., 3] > 0)
        for k in range(1, resto.max() + 1):
            if (resto == k).sum() < 30:
                a[resto == k] = 0
        Image.fromarray(a).save(os.path.join(NUOVI, nome + '_poche.png'))
        with open(os.path.join(NUOVI, nome + '_poche.json'), 'w') as fj:
            json.dump({'piede': list(piede)}, fj)
        print(nome, 'pixel', int(op.sum()), '->', int((a[..., 3] > 0).sum()))


def cullate(strato, bordi):
    """le foglie delle ninfee (strato: RGBA grande come la mappa) a pezzi, per la pagina che le culla: ogni foglia (e
    ogni petalo del fiore) e' la zona dentro i suoi contorni scuri (bordi); i contorni e i pezzetti piccoli vanno alla
    zona grande piu' vicina (a ondate, un pixel per volta). In art/livelli/pezzi/ruscello/ninfee_cullate.png i pezzi in
    fila, nel .json [x, y nella mappa, largo, alto, x nella fila]"""
    op = strato[..., 3] > 0
    lab = _zone(op & ~bordi)
    n = lab.max()
    conti = np.bincount(lab.ravel(), minlength=n + 1)
    grandi = [k for k in range(1, n + 1) if conti[k] >= 20]
    lab = np.where(np.isin(lab, grandi), lab, 0)
    while (op & (lab == 0)).any():
        p = np.pad(lab, 1)
        vicino = np.zeros_like(lab)
        for v in (p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]):
            vicino = np.where(vicino == 0, v, vicino)
        nuovi = op & (lab == 0) & (vicino > 0)
        if not nuovi.any():                       # pezzetti staccati: al pezzo grande col mezzo piu' vicino
            centri = {k: np.argwhere(lab == k).mean(0) for k in grandi}
            for y, x in np.argwhere(op & (lab == 0)):
                lab[y, x] = min(grandi, key=lambda g: ((centri[g] - (y, x)) ** 2).sum())
            break
        lab[nuovi] = vicino[nuovi]
    pezzi, fila, x = [], [], 0
    for k in grandi:
        ys, xs = np.nonzero(lab == k)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        a = np.where((lab[y0:y1, x0:x1] == k)[..., None], strato[y0:y1, x0:x1], 0)
        fila.append(a)
        pezzi.append([int(x0), int(y0), int(x1 - x0), int(y1 - y0), x])
        x += int(x1 - x0) + 1
    tav = np.zeros((max(a.shape[0] for a in fila), x, 4))
    for a, p in zip(fila, pezzi):
        tav[:a.shape[0], p[4]:p[4] + a.shape[1]] = a
    Image.fromarray(np.clip(np.rint(tav), 0, 255).astype(np.uint8), 'RGBA').save(
        os.path.join(NUOVI, 'ninfee_cullate.png'))
    with open(os.path.join(NUOVI, 'ninfee_cullate.json'), 'w', encoding='utf-8') as f:
        json.dump({'_nota': "Scritto da strumenti/livelli/acque.py: le foglie delle ninfee del ruscello, a pezzi, che la "
                            "pagina culla sull'acqua. Ogni pezzo: [x, y nella mappa, largo, alto, x in "
                            "ninfee_cullate.png]. pesce: dove salta il pesciolino.", 'pezzi': pezzi,
                   'pesce': list(PESCE)}, f, ensure_ascii=False)
        f.write('\n')
    print('ninfee cullate: pezzi', len(pezzi))


def posto_ninfea(nome, vicino_a, prof, margine=4):
    """dove mettere il gruppo vicino a vicino_a perche' tutte le foglie stiano nell'acqua, lontane dalla riva"""
    import ruscello_radenna as R
    f, (px, py), _ = R.pezzo(nome)
    a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))
    ys, xs = np.nonzero(a[..., 3] > 0)
    H, W = prof.shape
    migliore = None
    for r in range(0, 80):
        for dy in range(-r, r + 1):
            for dx in (-r, r) if abs(dy) != r else range(-r, r + 1):
                fx, fy = vicino_a[0] + dx, vicino_a[1] + dy
                yy, xx = ys + fy - py, xs + fx - px
                if yy.min() < 0 or xx.min() < 0 or yy.max() >= H or xx.max() >= W:
                    continue
                if (prof[yy, xx] >= margine).all():
                    migliore = (fx, fy)
                    break
            if migliore:
                break
        if migliore:
            break
    return migliore


# ---------------------------------------------------------------- le zone
def _geometria_ruscello():
    import ruscello_radenna as R
    t, F = R.pianta()
    _, G = R.disegna(t, F)
    tipo, Mb = G['tipo'], G['m']
    return (tipo == 1) & (Mb == R.ACQUA), np.isin(Mb, [R.STRADA, R.PONTE, R.SPALLA, R.SCALA, R.PALO])


def sassi_in_acqua(acq):
    """i pixel dei sassi nella corrente (come in dati_acqua.py)"""
    import ruscello_radenna as R
    H, W = acq.shape
    m = np.zeros((H, W), bool)
    for (n, fx, fy) in R.SASSI_ACQUA:
        f, (px, py), _ = R.pezzo(n)
        a = R.fondi(np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float), True)
        for j, i in zip(*np.nonzero(a[..., 3] > 0)):
            y, x = fy - py + j, fx - px + i
            if 0 <= y < H and 0 <= x < W and acq[y, x]:
                m[y, x] = True
    return m


def ruscello(base=None):
    """l'acqua nuova sulla mappa del ruscello; base: la mappa senza l'acqua nuova (se non si da', quella di
    BASE_RUSCELLO; ombre_ruscello.py la da' con le ombre nuove)"""
    import ruscello_radenna as R
    if base is None:
        r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/ruscello.png' % BASE_RUSCELLO],
                           capture_output=True, check=True)
        base = np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB')).astype(int)
    acq, strada = _geometria_ruscello()
    H, W = acq.shape
    A = acqua(acq)
    sassi = sassi_in_acqua(acq)
    # i colori delle ninfee nella mappa di prima (le tavolozze nuove): colore del pezzo -> colore della mappa
    tinte = {}
    for (n, fx, fy) in NINFEE_VECCHIE:
        f, (px, py), _ = R.pezzo(n)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float)
        a[R._e_acqua_del_pezzo_v(a), 3] = 0
        a = R.fondi(a, False)
        for j, i in zip(*np.nonzero(a[..., 3] >= 255)):
            y, x = fy - py + j, fx - px + i
            if 0 <= y < H and 0 <= x < W and acq[y, x]:
                tinte.setdefault(tuple(int(v) for v in a[j, i, :3]), tuple(int(v) for v in base[y, x]))
    out = base.copy()
    out[acq & ~sassi] = A['colore'][acq & ~sassi]
    # le ninfee nuove (R.NINFEE): non piu' nella mappa (Bru: "bisogna muovere leggermente le ninfee come cullate
    # dall'acqua"): sotto c'e' l'acqua; le foglie, coi colori della mappa di prima e il contorno fuso (mezzo
    # trasparente), sono pezzi a parte che la pagina disegna sopra l'acqua e culla (ninfee_cullate)
    ninfee = np.zeros((H, W), bool)
    strato = np.zeros((H, W, 4))
    bordi = np.zeros((H, W), bool)               # i contorni scuri (dai colori del pezzo): dividono le foglie
    for (n, fx, fy) in R.NINFEE:
        f, (px, py), _ = R.pezzo(n)
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA')).astype(float)
        a[R._e_acqua_del_pezzo_v(a), 3] = 0
        a = R.fondi(a, False)
        for j, i in zip(*np.nonzero(a[..., 3] > 0)):
            y, x = fy - py + j, fx - px + i
            if not (0 <= y < H and 0 <= x < W and acq[y, x]):
                continue
            ninfee[y, x] = True
            bordi[y, x] = a[j, i, 3] < 255 or a[j, i, :3] @ np.array([0.3, 0.55, 0.15]) < 60
            if a[j, i, 3] >= 255:
                c = tinte.get(tuple(int(v) for v in a[j, i, :3]))
                strato[y, x] = tuple(c if c is not None else a[j, i, :3]) + (255,)
            else:
                strato[y, x] = a[j, i]
    cullate(strato, bordi)
    # la pozza coi sassi: la sua acqua (i colori della scala dell'acqua) sulle fasce nuove, chiara
    nuovi = [PAL[4, 3], PAL[3, 2], PAL[3, 1], PAL[2, 1], PAL[1, 1], PAL[1, 1], PAL[0, 1], PAL[0, 0], LUCI[1], LUCI[0]]
    for (n, fx, fy) in R.POZZE:
        f, (px, py), (w, h) = R.pezzo(n)
        sub = out[fy - py:fy - py + h, fx - px:fx - px + w]
        m_ = ~acq[fy - py:fy - py + h, fx - px:fx - px + w]
        for k, c in enumerate(R.AQ_NUOVA.astype(int)):
            sub[m_ & np.all(sub == c, -1)] = nuovi[k]
    via = sabbia(out, acq, 'ruscello', escludi=strada)
    verde_acqua(out, acq, sassi, posato=ninfee, escludi=strada)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(LIV, 'ruscello.png'))
    tolti = _prato_e_fiori('ruscello', via | acq)
    print('ruscello: acqua', int(acq.sum()), '- ninfee', int(ninfee.sum()), '- sabbia', int(via.sum()), '- fiori tolti',
          tolti)
    return A


def statica(zona):
    """l'acqua ferma di una zona che non ha l'acqua animata (l'albero): dai colori dell'acqua nella mappa"""
    import ruscello_radenna as rr
    import scene_pianure as sp
    fm = os.path.join(LIV, zona + '.png')
    img = np.asarray(Image.open(fm).convert('RGB')).astype(int)
    cols = [tuple(int(v) for v in c) for c in rr.AQ_NUOVA[1:]] + \
        [sp.ACQUA[k] for k in ('corpo', 'chiaro', 'bordo1', 'bordo0', 'orlo', 'schiuma')]
    acq = np.zeros(img.shape[:2], bool)
    for c in cols:
        acq |= np.all(img == np.array(c), -1)
    if not acq.any():
        return
    # i buchi d'acqua chiusi (un pixel d'altro colore in mezzo) sono acqua; i pezzetti soli no
    p = np.pad(acq, 1)
    acq |= p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    A = acqua(acq, seme=97)
    img[acq] = A['colore'][acq]
    escludi = None
    import strada_zone as szn
    if zona in szn.ZONE:
        escludi = szn.corridoio(zona, img)
    via = sabbia(img, acq, zona, escludi=escludi)
    verde_acqua(img, acq, np.zeros(acq.shape, bool), escludi=escludi)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(fm)
    tolti = _prato_e_fiori(zona, via | acq)
    print(zona, 'acqua ferma', int(acq.sum()), '- sabbia', int(via.sum()), '- fiori tolti', tolti)


if __name__ == '__main__':
    cosa = sys.argv[1] if len(sys.argv) > 1 else ''
    if cosa == 'ninfee':
        ninfee_poche()
    elif cosa == 'ruscello':
        ruscello()
    elif cosa == 'posti':
        acq, _ = _geometria_ruscello()
        prof = distanza(acq, 40)
        for n, v in (('ninfee_loto_poche', (430, 360)), ('ninfee_fiori_poche', (150, 590))):
            print(n, posto_ninfea(n, v, prof))
    else:
        print(__doc__)
