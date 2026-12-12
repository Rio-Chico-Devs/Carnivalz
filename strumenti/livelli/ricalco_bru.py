"""Il ricalco del disegno 149 di Bru: il lago dell'albero "esattamente cosi'".

Bru ha ridisegnato il lago dell'albero, la scena vista da x 796 al bordo destro: la spiaggia a ponente, l'acqua bassa
trasparente coi sassi sul fondo, le canne, i massi col muschio, la parete con radici e muschio, l'uscita coi sassi a
gradini. Il disegno sta sulla scena con una scala sola: (570, 410) del disegno e' (1128, 226) della scena (il mezzo
del fiume sul labbro della cascata), 0.5835 pixel della scena per pixel del disegno; cosi' tornano anche il piede della
parete, le rive del fiume e l'uscita in basso.

Una volta, dal disegno (python3 strumenti/livelli/ricalco_bru.py DISEGNO.jpg):
- ogni pixel del disegno ha una classe dai suoi colori: acqua, schiuma, sabbia, pietra, erba, legno, giallo, rosa,
  acqua bassa sulla sabbia (lo scuro verde e' erba, lo scuro grigio pietra, lo scuro blu acqua);
- ogni pixel della scena prende la classe della maggioranza dei 4x4 punti del disegno sotto di lui, e il colore medio
  di quei punti;
- si ricalcano l'acqua, la schiuma e la sabbia, l'acqua bassa attaccata all'acqua; i sassi interi se toccano
  l'acqua, la sabbia o la parete (i massi della riva), col loro muschio; l'erba, il legno e i fiori solo vicino
  all'acqua e alla sabbia (i ciuffi, le canne) e nella parete; quello che resta chiuso fra le sue cose. L'erba
  lontana, gli alberi, i cespugli e i sassi sul prato restano i nostri (la mappa e i pezzi); i suoi punti e stelline
  sull'acqua aperta (li fanno le luci del lago) diventano acqua; i suoi trattini chiari restano, chiari;
- le sue ninfee (dove stavano le nostre) diventano pezzi a parte che lago_albero.py culla foglia per foglia: le foglie,
  il fiore coi petali; sotto, nella mappa, l'acqua in ombra; i gambi e i riflessi attorno restano nella mappa;
- i colori: l'acqua e tutto il suo i suoi (Bru, 166: "il lago deve essere esattamente cosi'"), una tavolozza per
  classe presa dal disegno; la nostra tavolozza dell'acqua nel labbro, la parete la pietra del lago, l'erba lontana
  dall'acqua la rampa del prato (continuano nel nostro).
Escono terreni/lago_bru.png (RGBA, trasparente dove resta il nostro), terreni/lago_bru_classi.png (la classe di ogni
pixel, per la forma del lago, i passi e i massi che non si attraversano) e le ninfee: terreni/ninfee_bru_K.png (la
ninfea K coi suoi colori), ninfee_bru_K_foglie.png (le foglie: 1, 2, ...; il fiore l'ultimo) e ninfee_bru.json (dove).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import acque                       # noqa: E402
import ombre_nette as on           # noqa: E402

LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
TERRENI = os.path.join(LIV, 'terreni')
W, H = 1280, 720
SCALA = 0.5835
ANCORA = ((570.0, 410.0), (1128.0, 226.0))         # (x, y) del disegno -> della scena
X0 = 796                                           # da qui a destra c'e' il disegno
SOTTO = 22                                         # il passo dei sassi lungo l'uscita, nel disegno: sotto la sua
                                                   # fine (le ultime 9 righe della scena) si ripete l'ultimo tratto
CASCATA = (1100, 226, 1156, 300)                   # la cascata resta la nostra (il pezzo animato ci sta sopra)
# il labbro (il fiume dove la cascata lo misura): la sua acqua solo nei colori della nostra tavolozza (PAL) e i due
# fili lungo le rive restano i nostri: cosi' la cascata trova il fiume largo uguale
LABBRO = (1100, 180, 1156, 226)
FILI_LABBRO = (1103, 1153)
CLASSI = ['nostro', 'acqua', 'schiuma', 'sabbia', 'pietra', 'erba', 'legno', 'giallo', 'rosa', 'bassa']
K = {n: i for i, n in enumerate(CLASSI)}
# i colori
ACQUA_SCURA = [(44, 92, 118), (36, 76, 100)]       # l'ombra sotto i sassi nell'acqua (col disegno 149)
ACQUA_COLORI = 16                                  # quanti colori ha l'acqua, presi dal disegno
SASSI_SOMMERSI = 10                                # e i sassi sul fondo che si vedono attraverso l'acqua
GAMBI = 16                                         # quanto scendono sotto le ninfee i loro gambi, nella scena
LUM = np.array([0.299, 0.587, 0.114])
# i pezzi nostri che restano dove lui ha disegnato la stessa cosa: li' il suo disegno diventa acqua (o resta nostro).
# Col 166 nessuno: il masso col muschio davanti alla parete e' il suo
SASSI_NOSTRI = []
# dove stavano le nostre ninfee (come lago_albero.NINFEE_LAGO: il pezzo, il suo piede nella scena); li' stanno le sue,
# che diventano i pezzi che si cullano (le nostre non si posano piu', ma la loro forma dice dove cercare le sue)
NINFEE_NOSTRE = [('pezzi/pianure/ninfee_lago_0.png', 1150, 420), ('pezzi/pianure/ninfee_lago_1.png', 1228, 592),
                 ('pezzi/pianure/ninfee_lago_2.png', 968, 540)]


def classi(im):
    """la classe di ogni pixel del disegno (RGB float)"""
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    lum = im @ LUM
    mx, mn = im.max(-1), im.min(-1)
    c = np.full(R.shape, K['nostro'])
    verde = (G - R >= 20) & (G - B >= 30)
    acqua = ((B - R >= 25) & (B >= G - 35)) | ((G > R + 15) & (G - B < 25) & (B - R >= 10) & (lum >= 100))
    sabbia = (R - B >= 60) & (R >= 170) & (G >= 130) & ~verde
    pietra = (mx - mn <= 50) & (G - R < 15) & ~acqua
    legno = (R - B >= 35) & (R > G + 12) & (lum < 150) & ~sabbia
    c[pietra] = K['pietra']
    c[legno] = K['legno']
    c[sabbia] = K['sabbia']
    c[verde] = K['erba']
    c[acqua] = K['acqua']
    c[(lum >= 210) & (mx - mn < 80)] = K['schiuma']
    c[(R > 200) & (G > 180) & (B < 110)] = K['giallo']
    c[(R > G + 30) & (B > G + 5)] = K['rosa']
    buio = lum < 45
    blu = (B > G + 5) & (B > R + 15)                    # il blu notte dell'acqua fonda (disegno 166) e' acqua
    c[buio & (G > R + 10) & ~blu] = K['erba']
    c[buio & ~(G > R + 10) & ~blu] = K['pietra']
    c[buio & blu] = K['acqua']
    # l'acqua bassa sulla sabbia (disegno 166): verdi grigi chiari, poco saturi, che non sono ne' prato ne' sabbia ne'
    # sassi (ricalca tiene solo quella attaccata all'acqua)
    bassa = (c == K['nostro']) & (lum >= 85) & (mx - mn <= 65) & (G - R >= 3) & (G - R <= 32) & (B - R >= -32) & \
        (G - B <= 42)
    c[bassa] = K['bassa']
    return c


def _per_colore(media):
    """la classe dei suoi pixel rimasti senza (le crepe fra i massi, il muschio in ombra, l'acqua bassa chiusa fra le
    sue cose), dal loro colore medio: la classe di quel colore; se non ne ha, lo scuro pietra, il resto acqua bassa"""
    c = classi(media)
    resto = c == K['nostro']
    c = np.where(resto & (media @ LUM < 70), K['pietra'], c)
    return np.where(resto & (media @ LUM >= 70), K['bassa'], c)


def _somma_box(f, r):
    """la somma di f nel quadrato (2r+1)x(2r+1) attorno a ogni pixel (fuori dall'immagine zero)"""
    for ax_ in (0, 1):
        c_ = np.cumsum(np.pad(f, [(r + 1, r) if i == ax_ else (0, 0) for i in (0, 1)]), axis=ax_)
        f = (c_[2 * r + 1:] - c_[:-2 * r - 1]) if ax_ == 0 else (c_[:, 2 * r + 1:] - c_[:, :-2 * r - 1])
    return f


def _raggiunti(m, semi):
    """i pixel di m raggiungibili dai semi (quattro vicini) senza uscire da m"""
    r = semi & m
    while True:
        P = np.pad(r, 1)
        n = (P[:-2, 1:-1] | P[2:, 1:-1] | P[1:-1, :-2] | P[1:-1, 2:] | r) & m
        if (n == r).all():
            return r
        r = n


def _riquadri(lab, n):
    """il riquadro (y0, y1, x0, x1, inclusi) e i pixel di ogni componente 1..n"""
    ys, xs = np.nonzero(lab)
    v = lab[ys, xs]
    y0 = np.full(n + 1, 1 << 30); y1 = np.full(n + 1, -1)
    x0 = np.full(n + 1, 1 << 30); x1 = np.full(n + 1, -1)
    np.minimum.at(y0, v, ys); np.maximum.at(y1, v, ys)
    np.minimum.at(x0, v, xs); np.maximum.at(x1, v, xs)
    return y0, y1, x0, x1, np.bincount(v, minlength=n + 1)


def _tavolozza(px, k, giri=20, seme=3):
    """i k colori che riassumono meglio px (k-medie, a partire da punti sparsi per luminosita')"""
    lum = px @ LUM
    ordine = np.argsort(lum)
    c = px[ordine[np.linspace(0, len(px) - 1, k).astype(int)]].copy()
    for _ in range(giri):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        j = d.argmin(1)
        for i in range(k):
            q = j == i
            if q.any():
                c[i] = px[q].mean(0)
    return np.round(c)


def _moda(c, n, minimo):
    """la moda 3x3 delle classi dove almeno 'minimo' vicini la pensano uguale"""
    h, w = c.shape
    P = np.pad(c, 1, mode='edge')
    vic = np.stack([P[dy:dy + h, dx:dx + w] for dy in range(3) for dx in range(3)], -1)
    cnt = np.stack([(vic == k).sum(-1) for k in range(n)], -1)
    return np.where(cnt.max(-1) >= minimo, cnt.argmax(-1), c)


def _entro(m, r):
    return acque._entro(m, r)


def _componenti(m):
    """le componenti (8-connesse) di m: etichette 1..n, 0 fuori"""
    lab = np.zeros(m.shape, int)
    n = 0
    ys, xs = np.nonzero(m)
    for y, x in zip(ys, xs):
        if lab[y, x]:
            continue
        n += 1
        pila = [(y, x)]
        lab[y, x] = n
        while pila:
            a, b = pila.pop()
            for da in (-1, 0, 1):
                for db in (-1, 0, 1):
                    p, q = a + da, b + db
                    if 0 <= p < m.shape[0] and 0 <= q < m.shape[1] and m[p, q] and not lab[p, q]:
                        lab[p, q] = n
                        pila.append((p, q))
    return lab, n


def _riempi(col, buco, fonte):
    """i pixel 'buco' prendono il colore dei pixel 'fonte' piu' vicini (a cerchi), il piu' frequente fra i vicini"""
    col = col.copy()
    ok = fonte & ~buco
    resta = buco.copy()
    for _ in range(60):
        if not resta.any():
            break
        P = np.pad(col, ((1, 1), (1, 1), (0, 0)))
        Po = np.pad(ok, 1)
        nuovo = resta & (Po[:-2, 1:-1] | Po[2:, 1:-1] | Po[1:-1, :-2] | Po[1:-1, 2:])
        for (dy, dx) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            src = Po[1 + dy:Po.shape[0] - 1 + dy, 1 + dx:Po.shape[1] - 1 + dx]
            m = nuovo & src & ~ok
            col[m] = P[1 + dy:P.shape[0] - 1 + dy, 1 + dx:P.shape[1] - 1 + dx][m]
            ok = ok | m
        resta &= ~ok
    return col


def _diffondi(col, buco, fonte, giri=160):
    """i pixel 'buco' prendono il colore dell'acqua 'fonte' attorno, sfumato (ogni buco la media dei vicini, piu'
    volte): niente righe stirate; poi la tavolozza lo fa a gradini"""
    col = col.copy()
    noto = fonte & ~buco
    ys, xs = np.nonzero(buco)
    if not len(ys):
        return col
    y0, y1 = max(0, ys.min() - 2), min(buco.shape[0], ys.max() + 3)
    x0, x1 = max(0, xs.min() - 2), min(buco.shape[1], xs.max() + 3)
    c = col[y0:y1, x0:x1].copy()
    b = buco[y0:y1, x0:x1]
    k = noto[y0:y1, x0:x1]
    peso = k.astype(float)
    c[~k] = 0
    for _ in range(giri):
        P = np.pad(c * peso[..., None], ((1, 1), (1, 1), (0, 0)))
        Q = np.pad(peso, 1)
        s_ = P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]
        n_ = Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]
        ok = b & (n_ > 0)
        nuovi = ok & (peso == 0)                     # i pixel che il colore raggiunge ora: la media dei vicini
        vecchi = ok & (peso > 0)                     # gli altri: meta' e meta' (cosi' non vanno a scacchiera)
        c[nuovi] = s_[nuovi] / n_[nuovi][:, None]
        c[vecchi] = 0.5 * c[vecchi] + 0.5 * s_[vecchi] / n_[vecchi][:, None]
        peso = np.where(ok, 1.0, peso)
    col[y0:y1, x0:x1][b] = c[b]
    return col


def _specchio(col, buco, fonte):
    """i pixel 'buco' prendono il colore della riga a specchio dal lato del buco che ha piu' acqua 'fonte' di fila
    (l'acqua aperta, non quella bassa vicino alla riva): la trama dell'acqua (le righe mosse) continua"""
    col = col.copy()
    H_, W_ = buco.shape
    for y in range(H_):
        xs = np.nonzero(buco[y])[0]
        if not len(xs):
            continue
        tagli = np.nonzero(np.diff(xs) > 1)[0]
        for a, b in zip(np.r_[xs[0], xs[tagli + 1]], np.r_[xs[tagli], xs[-1]] + 1):
            sx = a - 1
            while sx >= 0 and fonte[y, sx]:
                sx -= 1
            dx_ = b
            while dx_ < W_ and fonte[y, dx_]:
                dx_ += 1
            lati = [('s', a - 1 - sx), ('d', dx_ - b)]
            lati.sort(key=lambda q: -q[1])
            for x in range(a, b):
                for lato, n in lati:
                    if lato == 's' and x - a < n:
                        col[y, x] = col[y, a - 1 - (x - a)]
                        break
                    if lato == 'd' and b - 1 - x < n:
                        col[y, x] = col[y, b + (b - 1 - x)]
                        break
    return col


def ricalca(fp):
    im = np.asarray(Image.open(fp).convert('RGB')).astype(float)
    hi, wi = im.shape[:2]
    ci = _moda(classi(im), len(CLASSI), 6)                  # via i pixel sparsi della jpeg
    # i 4x4 punti del disegno sotto ogni pixel della scena
    (ax, ay), (bx, by) = ANCORA
    yy, xx = np.mgrid[0:H, 0:W]
    voti = np.zeros((H, W, len(CLASSI)))
    somme = np.zeros((H, W, len(CLASSI), 3))
    for i in range(4):
        for j in range(4):
            px = ax + (xx + (j + 0.5) / 4 - 0.5 - bx) / SCALA
            py = ay + (yy + (i + 0.5) / 4 - 0.5 - by) / SCALA
            qx = np.clip(np.rint(px).astype(int), 0, wi - 1)
            # le ultime righe della scena stanno sotto la fine del disegno: li' il disegno continua ripetendo il suo
            # ultimo tratto (un sasso delle sponde, l'acqua che cade), invece di stirare la sua ultima riga
            qy = np.rint(py).astype(int)
            qy = np.clip(np.where(qy > hi - 1, qy - SOTTO, qy), 0, hi - 1)
            c = ci[qy, qx]
            v = im[qy, qx]
            np.add.at(voti, (yy, xx, c), 1)
            for k in range(len(CLASSI)):
                m = c == k
                somme[m, k] += v[m]
    cl = voti.argmax(-1)
    media = np.take_along_axis(somme, cl[..., None, None].repeat(3, -1), 2)[:, :, 0] / \
        np.maximum(np.take_along_axis(voti, cl[..., None], 2), 1)
    regione = xx >= X0
    a0, b0, a1, b1 = CASCATA
    regione &= ~((xx >= a0) & (xx < a1) & (yy >= b0) & (yy < b1))
    cl = np.where(regione, cl, K['nostro'])
    # le crepe scure fra i massi prese per acqua (il blu notte dell'acqua fonda): i pezzetti d'acqua staccati, piccoli
    # e scuri, sono pietra
    lab, n = _componenti((cl == K['acqua']) | (cl == K['schiuma']))
    if n:
        tot = np.bincount(lab[lab > 0], minlength=n + 1)
        lum_ = np.bincount(lab[lab > 0], weights=(media @ LUM)[lab > 0], minlength=n + 1) / np.maximum(tot, 1)
        crepe = (tot < 40) & (lum_ < 60)
        crepe[0] = False
        cl = np.where(crepe[lab], K['pietra'], cl)
    # l'acqua bassa sulla sabbia (166): solo quella attaccata all'acqua (i verdi grigi lontani sono il nostro)
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    lab, n = _componenti(cl == K['bassa'])
    att = np.unique(lab[_entro(acq, 1.5) & (lab > 0)])
    cl = np.where((lab > 0) & ~np.isin(lab, att), K['nostro'], cl)
    # cosa si ricalca: l'acqua (anche quella bassa), la schiuma, la sabbia; i sassi interi se toccano acqua, sabbia o
    # parete; vicino a loro (e nella parete) l'erba, il legno, i fiori
    acq = (cl == K['acqua']) | (cl == K['schiuma']) | (cl == K['bassa'])
    parete = regione & (yy >= 226) & (yy < 290)
    riva = _entro(acq | (cl == K['sabbia']), 6) | parete
    tocca = _entro(acq | (cl == K['sabbia']) | parete, 1.5)
    pie = cl == K['pietra']
    lab, n = _componenti(pie & ~parete)
    # i massi della riva: i sassi che toccano acqua, sabbia o parete, e quelli attaccati a loro (fra il muschio)
    sel = np.zeros(n + 1, bool)
    sel[np.unique(lab[tocca & (lab > 0)])] = True
    sel[0] = False
    for _ in range(2):
        sel[np.unique(lab[_entro((lab > 0) & sel[lab], 6) & (lab > 0)])] = True
    tenuti = (pie & parete) | ((lab > 0) & sel[lab])
    # il muschio sui massi: l'erba che i sassi tenuti hanno attorno per piu' di un terzo (5x5), e quella (anche il
    # muschio in ombra, senza classe) a 8 pixel dai massi della riva
    f = tenuti.astype(float)
    for ax_ in (0, 1):
        c_ = np.cumsum(np.pad(f, [(3, 2) if i == ax_ else (0, 0) for i in (0, 1)]), axis=ax_)
        f = (c_[5:] - c_[:-5]) if ax_ == 0 else (c_[:, 5:] - c_[:, :-5])
    vicino_massi = _entro(tenuti & ~parete, 8) & regione
    senza = (cl == K['nostro']) & vicino_massi
    cl = np.where(senza, _per_colore(media), cl)
    muschio = (cl == K['erba']) & ((f / 25.0 >= 0.35) | vicino_massi)
    tenuti |= (cl == K['pietra']) & senza
    resto = (cl != K['acqua']) & (cl != K['schiuma']) & (cl != K['sabbia']) & (cl != K['bassa'])
    tieni = ~resto | tenuti | muschio | (riva & (cl != K['pietra']))
    cl = np.where(tieni, cl, K['nostro'])
    # i buchi: il nostro chiuso fra le sue cose (l'acqua bassa fra i sassi e le canne): i suoi colori
    a0, b0, a1, b1 = CASCATA
    nos = (cl == K['nostro']) & ~((xx >= a0) & (xx < a1) & (yy >= b0) & (yy < b1))
    fuori = _raggiunti(nos, (xx < X0) | (yy == 0) | (yy == H - 1) | (xx == W - 1))
    chiusi = nos & regione & ~fuori
    cl = np.where(chiusi, _per_colore(media), cl)
    # (i riflessi chiari e verdini dell'acqua bassa presi per erba: chiari e poco saturi, attaccati all'acqua bassa)
    sat_ = media.max(-1) - media.min(-1)
    chiari_ = (cl == K['erba']) & (media @ LUM > 140) & (sat_ < 75) & _entro(cl == K['bassa'], 3)
    cl = np.where(chiari_, K['bassa'], cl)
    print('buchi chiusi fra le sue cose', int(chiusi.sum()), 'acqua bassa', int((cl == K['bassa']).sum()),
          'riflessi', int(chiari_.sum()))
    # le ninfee: le sue sono dove sono le nostre (le ha ricalcate dalla scena): attorno ai nostri pezzi delle ninfee
    # l'erba, i fiori e il legno che stanno nell'acqua diventano acqua (i nostri pezzi ci stanno sopra, cullati)
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    # le sue ninfee (foglie, fiore, i gambi che scendono nell'acqua) stanno dove ci sono le nostre, che si cullano: via
    # i pezzi del suo che stanno per piu' di meta' sotto le nostre (con 8 pixel attorno), coi gambi attaccati, e i
    # pezzetti nel riquadro sotto di loro; restano le canne, i sassi del fondo, l'acqua bassa, la sabbia
    acq_b = acq | (cl == K['bassa'])
    riva_ = _entro((cl == K['sabbia']) | ((cl == K['pietra']) & ~_entro(acq_b, 3)), 4)
    sotto_tutte = np.zeros((H, W), bool)
    box_tutti = np.zeros((H, W), bool)
    gruppi = []                                     # (quale ninfea, dove stanno le sue foglie)
    for k, (f, fx, fy) in enumerate(NINFEE_NOSTRE):
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        px_, py_ = (a.shape[1] - 2) // 2 + 1, a.shape[0] - 2
        ys_, xs_ = np.nonzero(a)
        y0, y1 = fy - py_ + ys_.min() - 14, fy - py_ + ys_.max() + 15 + GAMBI
        x0, x1 = fx - px_ + xs_.min() - 14, fx - px_ + xs_.max() + 15
        box_k = (yy >= y0) & (yy < y1) & (xx >= x0) & (xx < x1)
        box_tutti |= box_k
        sotto = np.zeros((H, W), bool)
        sy0, sx0 = fy - py_, fx - px_
        sotto[max(0, sy0):sy0 + a.shape[0], max(0, sx0):sx0 + a.shape[1]] = \
            a[max(0, -sy0):, max(0, -sx0):][:H - max(0, sy0), :W - max(0, sx0)]
        sotto_k = _entro(sotto, 8)
        sotto_tutte |= sotto_k
        gruppi.append((k, box_k | sotto_k))
    # (sotto le nostre anche le sue foglie chiare, prese per acqua: l'acqua verde)
    ninfee = sotto_tutte & acq & ~riva_ & (media[..., 1] >= media[..., 2] - 5)
    lab, n = _componenti(~acq & regione & (cl != K['sabbia']) & _entro(sotto_tutte | box_tutti, 3))
    salvi = np.zeros((H, W), bool)
    if n:
        v = lab > 0
        tot = np.bincount(lab[v], minlength=n + 1)
        dentro = np.bincount(lab[v & sotto_tutte], minlength=n + 1)
        nel_box = np.bincount(lab[v & box_tutti], minlength=n + 1)
        sassi_ = np.bincount(lab[v & ((cl == K['pietra']) | (cl == K['bassa']))], minlength=n + 1)
        via_ = (dentro > 0.5 * tot) | ((tot <= 24) & (nel_box > 0) & (sassi_ < 0.5 * tot))
        via_[0] = False
        ninfee |= v & via_[lab]
        salvi = v & ~via_[lab]
    zona = _entro(ninfee, 2) & regione & (_entro(ninfee, 0.5) | ~riva_) & ~salvi
    # le sue ninfee diventano i pezzi che si cullano (terreni/ninfee_bru_*): le foglie e il fiore. Le foglie: i pixel
    # che non sono acqua e quelli verdi presi per acqua; il fiore: attorno al rosa anche i petali azzurri e bianchi
    # (presi per acqua, ma lontani dal colore dell'acqua). I gambi (fili sottili che scendono nell'acqua), i riflessi
    # chiari e l'acqua attorno restano come li ha disegnati, fermi nella mappa
    R_, G_, B_ = media[..., 0], media[..., 1], media[..., 2]
    lum_m = media @ LUM
    verde = acq & (G_ >= B_ + 8) & (G_ >= R_)
    fiore = acq & _entro(cl == K['rosa'], 10) & (((lum_m > 70) & (R_ - G_ > -35)) | (lum_m > 140)) & \
        sotto_tutte & regione
    foglia = (zona & (~acq | verde)) | fiore
    pads = _entro(~_entro(~foglia, 1), 1) & foglia
    lab, n = _componenti(foglia & ~pads)
    if n:
        ly0, ly1, lx0, lx1, _ = _riquadri(lab, n)
        petali = np.bincount(lab[(lab > 0) & fiore], minlength=n + 1)
        filo = (ly1 - ly0 + 1 >= 4) & (lx1 - lx0 + 1 <= 3) & (petali * 2 < np.bincount(lab[lab > 0], minlength=n + 1))
        filo[0] = False
        pads |= (lab > 0) & ~filo[lab]
    # (i pezzetti staccati dalle foglie grandi restano nel disegno)
    lab, n = _componenti(pads)
    if n:
        tot = np.bincount(lab[lab > 0], minlength=n + 1)
        grandi = (lab > 0) & (tot >= 40)[lab]
        pads &= grandi | _entro(grandi, 3)
    # ogni foglia a una ninfea sola; sotto i pezzi l'acqua in ombra (si vede quando la foglia si sposta)
    pads_k = []
    presi = np.zeros((H, W), bool)
    for k, reg in gruppi:
        mk = pads & reg & ~presi
        presi |= mk
        pads_k.append((k, mk))
    ninfee = presi
    # il fiore: attorno al rosa quello che non e' verde
    petalo = presi & _entro(cl == K['rosa'], 10) & ~((G_ > R_ + 5) & (G_ > B_ + 5))
    # i sassi dove ci sono i nostri pezzi (il masso col muschio davanti alla parete): acqua
    sotto_pezzi = np.zeros((H, W), bool)
    for (f, fx, fy, px_, py_) in pz:
        if f in SASSI_NOSTRI:
            a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
            y0, x0 = fy - py_, fx - px_
            sotto_pezzi[max(0, y0):y0 + a.shape[0], max(0, x0):x0 + a.shape[1]] |= \
                a[max(0, -y0):, max(0, -x0):][:H - max(0, y0), :W - max(0, x0)]
    sassi_lab, ns = _componenti((cl == K['pietra']) & ~parete) if sotto_pezzi.any() else (None, 0)
    via_sassi = np.zeros((H, W), bool)
    for i in range(1, ns + 1):
        m = sassi_lab == i
        if (m & sotto_pezzi).sum() > 0.3 * m.sum():
            via_sassi |= _entro(m, 1.5) & ~parete & (cl != K['sabbia'])
    # i luccichii sull'acqua aperta (lontani da tutto quello che non e' acqua): li fanno le luci del lago
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    chiaro = (media @ LUM > 185) & (media.max(-1) - media.min(-1) < 100)
    cand = acq & ((cl == K['schiuma']) | chiaro) & ~_entro(~acq & regione, 8)
    # (i suoi trattini chiari, lunghi e bassi, restano: sono l'acqua come l'ha disegnata; via i punti e le stelline)
    lab, n = _componenti(cand)
    lucc = cand
    if n:
        ly0, ly1, lx0, lx1, _ = _riquadri(lab, n)
        lw, lh = lx1 - lx0 + 1, ly1 - ly0 + 1
        tratti_ = np.nonzero((lw >= 4) & (lw >= 2 * lh))[0]
        tratti_ = tratti_[tratti_ > 0]
        lucc = cand & ~np.isin(lab, tratti_)
        # (e il loro alone: fino a 3 pixel, i pixel piu' chiari dell'acqua attorno)
        lu = media @ LUM
        f_ = _somma_box(lu, 4) / _somma_box(np.ones_like(lu), 4)
        lucc = lucc | (_entro(lucc, 3) & acq & (lu > f_ + 6) & ~np.isin(lab, tratti_))
        print('suoi luccichii tolti', int(n - len(tratti_)), 'trattini tenuti', len(tratti_))
    # nel labbro, fra i due fili, solo acqua (il sasso in cima alla cascata e' il nostro pezzo)
    la0, lb0, la1, lb1 = LABBRO
    fra_fili = (xx > FILI_LABBRO[0]) & (xx < FILI_LABBRO[1]) & (yy >= lb0) & (yy < lb1)
    buchi = via_sassi | lucc | (fra_fili & (cl != K['acqua']))
    lab, n = _componenti(ninfee)
    for i in range(1, n + 1):
        ys_, xs_ = np.nonzero(lab == i)
        if len(ys_) >= 60:
            print('ninfee del disegno: mezzo', int(xs_.mean()), int(ys_.mean()), 'riquadro', int(xs_.min()),
                  int(ys_.min()), int(xs_.max()), int(ys_.max()))
    col = media.copy()
    col = _riempi(col, buchi, (cl == K['acqua']) & ~buchi & ~ninfee)
    # (dall'acqua un poco piu' in la': non dall'alone chiaro attorno alle sue foglie)
    alone = np.zeros((H, W), bool)
    col = _diffondi(col, ninfee, (cl == K['acqua']) & ~buchi & ~ninfee)
    cl = np.where(buchi | ninfee | (alone & (cl == K['acqua'])), K['acqua'], cl)
    # i colori. Ogni pixel prende, fra i colori della tavolozza della sua classe, quello piu' frequente fra i suoi 4x4
    # punti del disegno (contano i punti della sua classe; a pari voti il piu' vicino alla media): niente medie che
    # sfumano, i pixel restano netti. Quelli riempiti dai vicini (i suoi luccichii, le sue ninfee) il piu' vicino al
    # colore di riempimento
    lum = col @ LUM
    out = np.zeros((H, W, 3), int)
    la0, lb0, la1, lb1 = LABBRO
    labbro = (xx >= la0) & (xx < la1) & (yy >= lb0) & (yy < lb1)
    cl = np.where(labbro & (cl == K['schiuma']), K['acqua'], cl)
    rng = np.random.default_rng(7)
    riempiti = buchi | ninfee | alone

    def punti(ys, xs, i, j):
        qx = np.clip(np.rint(ax + (xs + (j + 0.5) / 4 - 0.5 - bx) / SCALA).astype(int), 0, wi - 1)
        qy = np.rint(ay + (ys + (i + 0.5) / 4 - 0.5 - by) / SCALA).astype(int)
        return np.clip(np.where(qy > hi - 1, qy - SOTTO, qy), 0, hi - 1), qx

    def tavolozza(q, k_, filtro=None):
        """k_ colori dai punti del disegno sotto i pixel q (della classe del pixel)"""
        ys, xs = np.nonzero(q & ~riempiti)
        v = []
        for i, j in ((1, 1), (2, 2), (1, 2), (2, 1)):
            qy, qx = punti(ys, xs, i, j)
            v.append(im[qy, qx][ci[qy, qx] == cl[ys, xs]])
        v = np.concatenate(v)
        if filtro is not None:
            v = v[filtro(v)]
        if len(v) < 1:
            return np.zeros((0, 3))
        v = v[rng.choice(len(v), min(len(v), 30000), replace=False)]
        return _tavolozza(v, min(k_, len(v)))

    def colora(q, P_):
        ys, xs = np.nonzero(q & ~riempiti)
        if len(ys):
            voti = np.zeros((len(ys), len(P_)))
            righe = np.arange(len(ys))
            for i in range(4):
                for j in range(4):
                    qy, qx = punti(ys, xs, i, j)
                    v = im[qy, qx]
                    peso = np.where(ci[qy, qx] == cl[ys, xs], 1.0, 0.05)
                    np.add.at(voti, (righe, ((v[:, None] - P_[None]) ** 2).sum(-1).argmin(1)), peso)
            d = ((col[ys, xs][:, None] - P_[None]) ** 2).sum(-1)
            out[ys, xs] = P_[(voti - 1e-6 * d).argmax(1)].astype(int)
        q2 = q & riempiti
        if q2.any():
            out[q2] = P_[((col[q2][:, None] - P_[None]) ** 2).sum(-1).argmin(1)].astype(int)

    # l'acqua: i suoi colori (Bru, 166: "il lago deve essere esattamente cosi'"), ACQUA_COLORI; i sassi sul fondo
    # (grigi caldi, poco saturi, pochi in mezzo a tanta acqua) i loro, e i chiari dei suoi trattini
    m = (cl == K['acqua']) & ~labbro
    P_ = np.concatenate([tavolozza(m, ACQUA_COLORI, lambda v: v.max(-1) - v.min(-1) >= 45),
                         tavolozza(m, SASSI_SOMMERSI, lambda v: v.max(-1) - v.min(-1) < 45),
                         tavolozza(m, 3, lambda v: (v @ LUM > 150) & (v[:, 2] >= v[:, 0]))])
    colora(m, P_)
    # i suoi trattini chiari (nel disegno alti due o tre pixel, qui uno: il colore piu' frequente li perdeva) restano
    # chiari come li ha disegnati: dove almeno 5 dei 16 punti sono chiari, il chiaro piu' vicino alla loro media
    ys, xs = np.nonzero(m & ~riempiti)
    n_ = np.zeros(len(ys))
    somma = np.zeros((len(ys), 3))
    for i in range(4):
        for j in range(4):
            q = im[punti(ys, xs, i, j)]
            c_ = q @ LUM > 170
            n_ += c_
            somma[c_] += q[c_]
    sel = n_ >= 5
    luce = P_[(P_ @ LUM) > 150]
    if sel.any() and len(luce):
        mm_ = somma[sel] / n_[sel, None]
        out[ys[sel], xs[sel]] = luce[((mm_[:, None] - luce[None]) ** 2).sum(-1).argmin(1)].astype(int)
        print('trattini chiari', int(sel.sum()), 'pixel')
    PP = acque.PAL.reshape(-1, 3).astype(float)
    m = (cl == K['acqua']) & labbro
    out[m] = PP[((col[m][:, None] - PP[None]) ** 2).sum(-1).argmin(1)].astype(int)
    cl = np.where(labbro & np.isin(xx, FILI_LABBRO), K['nostro'], cl)
    # e fuori dai fili (dove il suo fiume e' un poco piu' largo) le nostre rive
    fuori = (yy >= lb0) & (yy < lb1) & ((xx < FILI_LABBRO[0]) | (xx > FILI_LABBRO[1])) & \
        ((cl == K['acqua']) | (cl == K['schiuma']))
    cl = np.where(fuori, K['nostro'], cl)
    m = cl == K['schiuma']
    colora(m, tavolozza(m, 5, lambda v: v[:, 2] >= v[:, 0] - 10))       # (bianchi e azzurri, non i gialli)
    # i suoi punti chiari rimasti nell'acqua aperta (piccoli: la media non li vedeva, il colore piu' frequente si'):
    # via, col colore piu' frequente dell'acqua attorno; i trattini restano
    m = (cl == K['acqua']) & ~labbro
    lu = out @ LUM
    vicino_ = _somma_box(np.where(m, lu, 0.0), 4) / np.maximum(_somma_box(m.astype(float), 4), 1)
    punto = m & (lu > vicino_ + 40) & ~_entro(~m & regione, 4)
    lab, n = _componenti(punto)
    if n:
        ly0, ly1, lx0, lx1, _ = _riquadri(lab, n)
        lw, lh = lx1 - lx0 + 1, ly1 - ly0 + 1
        piccoli = (lw <= 4) & (lh <= 4) & ~((lw >= 4) & (lw >= 2 * lh))
        piccoli[0] = False
        via_p = _entro((lab > 0) & piccoli[lab], 1.5) & m & (lu > vicino_ + 15)
        for y, x in zip(*np.nonzero(via_p)):
            q = out[max(0, y - 3):y + 4, max(0, x - 3):x + 4][~via_p[max(0, y - 3):y + 4, max(0, x - 3):x + 4]]
            if len(q):
                v, c_ = np.unique(q, axis=0, return_counts=True)
                out[y, x] = v[c_.argmax()]
        print('suoi punti chiari rimasti, tolti', int(piccoli.sum()))
    # la parete e' la nostra (continua a ponente del disegno): la pietra del lago; il prato lontano dall'acqua la rampa
    # del prato (continua nel nostro)
    PL = acque.PIETRA_LAGO.astype(float)
    m = (cl == K['pietra']) & parete
    t = 52 + (lum[m] - 50) * 139.0 / 130.0
    out[m] = PL[np.abs((PL @ LUM)[None] - t[:, None]).argmin(1)].astype(int)
    RA = on.RAMPA.astype(float)
    acq_b = (cl == K['acqua']) | (cl == K['schiuma']) | (cl == K['bassa'])
    prato_ = (cl == K['erba']) & ~_entro(acq_b, 2) & ~muschio & ~parete & ~chiusi & ~senza
    out[prato_] = RA[np.abs((RA @ LUM)[None] - lum[prato_][:, None]).argmin(1)].astype(int)
    # il resto (la sabbia, i sassi, il muschio, le canne, il legno, i fiori, l'acqua bassa sulla sabbia): i suoi colori,
    # una tavolozza per classe dal disegno
    suoi = (cl != K['nostro']) & ~acq_b & ~prato_ & ~((cl == K['pietra']) & parete)
    suoi |= cl == K['bassa']
    quanti = {'sabbia': 8, 'pietra': 16, 'bassa': 12, 'erba': 12, 'legno': 4, 'giallo': 3, 'rosa': 3}
    for nome, k_ in quanti.items():
        m = suoi & (cl == K[nome])
        if m.any():
            P_ = tavolozza(m, k_)
            if len(P_):
                colora(m, P_)
            else:
                out[m] = np.rint(col[m]).astype(int)
    # sotto le sue foglie: il colore scuro dell'acqua attorno (il piu' frequente fra i piu' scuri)
    for k, mk in pads_k:
        if mk.any():
            giro = _entro(mk, 3) & ~mk & (cl == K['acqua'])
            v, c_ = np.unique(out[giro], axis=0, return_counts=True)
            scuri = (v @ LUM) <= np.percentile(out[giro] @ LUM, 25)
            out[mk] = v[scuri][c_[scuri].argmax()]
    ninfee_bru(im, pads_k, petalo, punti, rng)
    alfa = np.where(cl != K['nostro'], 255, 0).astype(np.uint8)
    rgba = np.dstack([out.clip(0, 255).astype(np.uint8), alfa])
    Image.fromarray(rgba, 'RGBA').save(os.path.join(TERRENI, 'lago_bru.png'))
    Image.fromarray(cl.astype(np.uint8), 'L').save(os.path.join(TERRENI, 'lago_bru_classi.png'))
    print('lago_bru.png', {n: int((cl == i).sum()) for i, n in enumerate(CLASSI)})


def _spartiacque(m, h=2):
    """le foglie di una macchia di foglie: ogni pixel la sua distanza dal bordo; dai massimi si scende, e due foglie che
    si toccano restano due se fra i loro mezzi la macchia si stringe di almeno h (se no sono la stessa foglia)"""
    d = np.zeros(m.shape, int)
    cur = m.copy()
    while cur.any():
        d += cur
        P = np.pad(cur, 1)
        cur = cur & P[:-2, 1:-1] & P[2:, 1:-1] & P[1:-1, :-2] & P[1:-1, 2:]
    ys, xs = np.nonzero(m)
    ordine = np.lexsort((xs, ys, -d[ys, xs]))
    lab = np.zeros(m.shape, int)
    padre, cima = [0], [0]

    def radice(a):
        while padre[a] != a:
            padre[a] = padre[padre[a]]
            a = padre[a]
        return a
    for o in ordine:
        y, x = ys[o], xs[o]
        vic = set()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                p, q = y + dy, x + dx
                if 0 <= p < m.shape[0] and 0 <= q < m.shape[1] and lab[p, q]:
                    vic.add(radice(lab[p, q]))
        if not vic:
            padre.append(len(padre)); cima.append(d[y, x])
            lab[y, x] = len(padre) - 1
            continue
        vic = sorted(vic, key=lambda a: -cima[a])
        for b in vic[1:]:
            a = radice(vic[0]); b = radice(b)
            if a != b and d[y, x] >= min(cima[a], cima[b]) - h:
                padre[b] = a
                cima[a] = max(cima[a], cima[b])
        lab[y, x] = radice(vic[0])
    for y, x in zip(ys, xs):
        lab[y, x] = radice(lab[y, x])
    return lab


def ninfee_bru(im, pads_k, petalo, punti, rng):
    """le sue ninfee per i pezzi che si cullano: per ogni nostra ninfea l'immagine delle sue foglie e del fiore coi
    suoi colori (una tavolozza per le foglie e una per il fiore, il colore piu' frequente fra i 4x4 punti di ogni
    pixel) e quella delle foglie una per una (1, 2, ...; il fiore per ultimo, sopra), per cullarle; e dove stanno"""
    info = []
    tutte = np.zeros((H, W), bool)
    for _, mk in pads_k:
        tutte |= mk
    colN = np.zeros((H, W, 3), int)
    for parte, k_ in ((tutte & ~petalo, 16), (tutte & petalo, 10)):
        ys, xs = np.nonzero(parte)
        if not len(ys):
            continue
        v = np.concatenate([im[punti(ys, xs, i, i)] for i in (1, 2)])
        PN = _tavolozza(v[rng.choice(len(v), min(len(v), 30000), replace=False)], min(k_, len(v)))
        voti = np.zeros((len(ys), len(PN)))
        for i in range(4):
            for j in range(4):
                q = im[punti(ys, xs, i, j)]
                np.add.at(voti, (np.arange(len(ys)), ((q[:, None] - PN[None]) ** 2).sum(-1).argmin(1)), 1)
        colN[ys, xs] = PN[voti.argmax(1)].astype(int)
    if tutte.any():
        for k, mk in pads_k:
            if not mk.any():
                continue
            ys, xs = np.nonzero(mk)
            y0, x0 = int(ys.min()), int(xs.min())
            hh, ww = int(ys.max()) + 1 - y0, int(xs.max()) + 1 - x0
            spr = np.zeros((hh, ww, 4), np.uint8)
            spr[ys - y0, xs - x0, :3] = colN[ys, xs]
            spr[ys - y0, xs - x0, 3] = 255
            loc = np.zeros((hh, ww), bool)
            loc[ys - y0, xs - x0] = True
            # il fiore a parte; le foglie a spartiacque; i pezzetti alla vicina
            fiore = np.zeros((hh, ww), bool)
            fiore[ys - y0, xs - x0] = petalo[ys, xs]
            et = _spartiacque(loc & ~fiore)
            for _ in range(3):
                ids, tot = np.unique(et[et > 0], return_counts=True)
                piccoli = ids[tot < 15]
                if not len(piccoli):
                    break
                for a in piccoli:
                    m_ = et == a
                    P = np.pad(et, 1)
                    bordo = np.concatenate([P[1 + dy:hh + 1 + dy, 1 + dx:ww + 1 + dx][m_]
                                            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1))])
                    bordo = bordo[(bordo != a) & (bordo > 0)]
                    if len(bordo):
                        et[m_] = np.bincount(bordo).argmax()
                    else:
                        oy, ox = np.nonzero((et > 0) & ~m_ & ~np.isin(et, piccoli))
                        if len(oy):
                            py_, px_ = np.nonzero(m_)
                            d_ = (oy[None] - py_[:, None]) ** 2 + (ox[None] - px_[:, None]) ** 2
                            et[m_] = et[oy[d_.min(0).argmin()], ox[d_.min(0).argmin()]]
            # numerate dall'alto in basso (quelle sotto si disegnano dopo, davanti); il fiore per ultimo
            ids = [a for a in np.unique(et[et > 0])]
            ids.sort(key=lambda a: np.nonzero(et == a)[0].max())
            fog = np.zeros((hh, ww), np.uint8)
            for n_, a in enumerate(ids):
                fog[et == a] = n_ + 1
            if fiore.any():
                fog[fiore] = len(ids) + 1
            Image.fromarray(spr, 'RGBA').save(os.path.join(TERRENI, 'ninfee_bru_%d.png' % k))
            Image.fromarray(fog, 'L').save(os.path.join(TERRENI, 'ninfee_bru_%d_foglie.png' % k))
            info.append({'k': int(k), 'x0': x0, 'y0': y0, 'foglie': int(fog.max())})
    with open(os.path.join(TERRENI, 'ninfee_bru.json'), 'w', encoding='utf-8') as fo:
        json.dump(info, fo, indent=1)
        fo.write('\n')
    print('le sue ninfee:', info)


if __name__ == '__main__':
    ricalca(sys.argv[1])
