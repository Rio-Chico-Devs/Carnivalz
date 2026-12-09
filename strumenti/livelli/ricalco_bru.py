"""Il ricalco del disegno 149 di Bru: il lago dell'albero "esattamente cosi'".

Bru ha ridisegnato il lago dell'albero, la scena vista da x 796 al bordo destro: la spiaggia a ponente, l'acqua bassa
trasparente coi sassi sul fondo, le canne, i massi col muschio, la parete con radici e muschio, l'uscita coi sassi a
gradini. Il disegno sta sulla scena con una scala sola: (570, 410) del disegno e' (1128, 226) della scena (il mezzo
del fiume sul labbro della cascata), 0.5835 pixel della scena per pixel del disegno; cosi' tornano anche il piede della
parete, le rive del fiume e l'uscita in basso.

Una volta, dal disegno (python3 strumenti/livelli/ricalco_bru.py DISEGNO.jpg):
- ogni pixel del disegno ha una classe dai suoi colori: acqua, schiuma, sabbia, pietra, erba, legno, giallo, rosa
  (lo scuro verde e' erba, lo scuro grigio pietra);
- ogni pixel della scena prende la classe della maggioranza dei 4x4 punti del disegno sotto di lui, e il colore medio
  di quei punti;
- si ricalcano l'acqua, la schiuma e la sabbia; i sassi interi se toccano l'acqua, la sabbia o la parete (i massi
  della riva), col loro muschio; l'erba, il legno e i fiori solo vicino all'acqua e alla sabbia (i ciuffi, le canne)
  e nella parete. L'erba lontana, gli alberi, i cespugli e i sassi sul prato restano i nostri (la mappa e i pezzi);
  le ninfee (le nostre, spostate dove le ha messe lui), i sassi dove ci sono i nostri pezzi e i luccichii sull'acqua
  aperta (li fanno le luci del lago) diventano acqua;
- i colori sono quelli della scena, per luminosita' dentro ogni classe: l'acqua la nostra tavolozza (acque.PAL e due
  blu piu' scuri per l'ombra sotto i sassi), la schiuma la nostra, la sabbia calda del disegno, i sassi la pietra del
  lago, l'erba la rampa del prato, il legno i bruni dei tronchi.
Escono terreni/lago_bru.png (RGBA, trasparente dove resta il nostro) e terreni/lago_bru_classi.png (la classe di ogni
pixel, per la forma del lago, i passi e i massi che non si attraversano).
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
CLASSI = ['nostro', 'acqua', 'schiuma', 'sabbia', 'pietra', 'erba', 'legno', 'giallo', 'rosa']
K = {n: i for i, n in enumerate(CLASSI)}
# i colori
ACQUA_SCURA = [(44, 92, 118), (36, 76, 100)]       # l'ombra sotto i sassi nell'acqua
SCHIUMA_T = [(212, 255, 242), (200, 246, 236), (168, 230, 230)]
SABBIA_T = [(124, 104, 82), (166, 136, 98), (206, 170, 118), (232, 200, 140)]    # la sabbia calda del disegno
LEGNO = [(54, 32, 30), (84, 48, 38), (120, 70, 48), (156, 98, 62), (190, 130, 84)]
GIALLO = [(200, 168, 64), (240, 222, 112)]
LUM = np.array([0.299, 0.587, 0.114])
# i pezzi nostri che restano dove lui ha disegnato la stessa cosa: li' il suo disegno diventa acqua (o resta nostro)
SASSI_NOSTRI = ['pezzi/ruscello/fusi/masso_muschio_8.png']
NINFEE_NOSTRE = ['pezzi/pianure/ninfee_lago_0.png', 'pezzi/pianure/ninfee_lago_1.png', 'pezzi/pianure/ninfee_lago_2.png']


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
    c[buio & (G > R + 10)] = K['erba']
    c[buio & ~(G > R + 10)] = K['pietra']
    return c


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
    # cosa si ricalca: l'acqua, la schiuma, la sabbia; i sassi interi se toccano acqua, sabbia o parete; vicino a
    # loro (e nella parete) l'erba, il legno, i fiori
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    parete = regione & (yy >= 226) & (yy < 290)
    riva = _entro(acq | (cl == K['sabbia']), 6) | parete
    tocca = _entro(acq | (cl == K['sabbia']) | parete, 1.5)
    pie = cl == K['pietra']
    lab, n = _componenti(pie & ~parete)
    tenuti = pie & parete
    for i in range(1, n + 1):
        m = lab == i
        if (tocca & m).any():
            tenuti |= m
    # il muschio sui massi: l'erba che i sassi tenuti hanno attorno per piu' di un terzo (5x5)
    f = tenuti.astype(float)
    for ax_ in (0, 1):
        c_ = np.cumsum(np.pad(f, [(3, 2) if i == ax_ else (0, 0) for i in (0, 1)]), axis=ax_)
        f = (c_[5:] - c_[:-5]) if ax_ == 0 else (c_[:, 5:] - c_[:, :-5])
    muschio = (cl == K['erba']) & (f / 25.0 >= 0.35)
    resto = (cl != K['acqua']) & (cl != K['schiuma']) & (cl != K['sabbia'])
    tieni = ~resto | tenuti | muschio | (riva & (cl != K['pietra']))
    cl = np.where(tieni, cl, K['nostro'])
    # le ninfee: le sue sono dove sono le nostre (le ha ricalcate dalla scena): attorno ai nostri pezzi delle ninfee
    # l'erba, i fiori e il legno che stanno nell'acqua diventano acqua (i nostri pezzi ci stanno sopra, cullati)
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    sopra = (cl == K['erba']) | (cl == K['rosa']) | (cl == K['legno']) | (cl == K['giallo'])
    lab, n = _componenti(sopra)
    ninfee = np.zeros((H, W), bool)
    for (f, fx, fy, px_, py_) in pz:
        if f not in NINFEE_NOSTRE:
            continue
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        ys_, xs_ = np.nonzero(a)
        y0, y1 = fy - py_ + ys_.min() - 14, fy - py_ + ys_.max() + 15
        x0, x1 = fx - px_ + xs_.min() - 14, fx - px_ + xs_.max() + 15
        box = (yy >= y0) & (yy < y1) & (xx >= x0) & (xx < x1)
        for i in np.unique(lab[box & sopra]):
            m = lab == i
            bordo = _entro(m, 2) & ~m
            if i and bordo.any() and acq[bordo].mean() > 0.7:
                ninfee |= m
        # le sue foglie (coi bordi scuri), il fiore, le loro ombre e i riflessi: tutto il riquadro (e' nell'acqua
        # aperta) diventa la sua acqua attorno
        ninfee |= box
    # i sassi dove ci sono i nostri pezzi (il masso col muschio davanti alla parete): acqua
    sotto_pezzi = np.zeros((H, W), bool)
    for (f, fx, fy, px_, py_) in pz:
        if f in SASSI_NOSTRI:
            a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
            y0, x0 = fy - py_, fx - px_
            sotto_pezzi[max(0, y0):y0 + a.shape[0], max(0, x0):x0 + a.shape[1]] |= \
                a[max(0, -y0):, max(0, -x0):][:H - max(0, y0), :W - max(0, x0)]
    sassi_lab, ns = _componenti((cl == K['pietra']) & ~parete)
    via_sassi = np.zeros((H, W), bool)
    for i in range(1, ns + 1):
        m = sassi_lab == i
        if (m & sotto_pezzi).sum() > 0.3 * m.sum():
            via_sassi |= _entro(m, 1.5) & ~parete & (cl != K['sabbia'])
    # i luccichii sull'acqua aperta (lontani da tutto quello che non e' acqua): li fanno le luci del lago
    acq = (cl == K['acqua']) | (cl == K['schiuma'])
    lucc = acq & ((cl == K['schiuma']) | (media @ LUM > 170)) & ~_entro(~acq & regione, 8)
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
    col = _riempi(col, buchi, (cl == K['acqua']) & ~buchi)
    col = _specchio(col, ninfee, (cl == K['acqua']) & ~ninfee & ~buchi)
    cl = np.where(buchi | ninfee, K['acqua'], cl)
    # i colori della scena, classe per classe
    lum = col @ LUM
    out = np.zeros((H, W, 3), int)
    P_ = np.concatenate([acque.PAL.reshape(-1, 3), np.array(ACQUA_SCURA)]).astype(float)
    la0, lb0, la1, lb1 = LABBRO
    labbro = (xx >= la0) & (xx < la1) & (yy >= lb0) & (yy < lb1)
    cl = np.where(labbro & (cl == K['schiuma']), K['acqua'], cl)
    m = (cl == K['acqua']) & ~labbro
    out[m] = P_[((col[m][:, None] - P_[None]) ** 2).sum(-1).argmin(1)].astype(int)
    PP = acque.PAL.reshape(-1, 3).astype(float)
    m = (cl == K['acqua']) & labbro
    out[m] = PP[((col[m][:, None] - PP[None]) ** 2).sum(-1).argmin(1)].astype(int)
    cl = np.where(labbro & np.isin(xx, FILI_LABBRO), K['nostro'], cl)
    # e fuori dai fili (dove il suo fiume e' un poco piu' largo) le nostre rive
    fuori = (yy >= lb0) & (yy < lb1) & ((xx < FILI_LABBRO[0]) | (xx > FILI_LABBRO[1])) & \
        ((cl == K['acqua']) | (cl == K['schiuma']))
    cl = np.where(fuori, K['nostro'], cl)
    m = cl == K['schiuma']
    out[m] = np.array(SCHIUMA_T)[np.digitize(-lum[m], (-240, -222))]
    m = cl == K['sabbia']
    out[m] = np.array(SABBIA_T)[np.digitize(lum[m], (120, 160, 192))]
    PL = acque.PIETRA_LAGO.astype(float)
    m = cl == K['pietra']
    t = 52 + (lum[m] - 50) * 139.0 / 130.0
    out[m] = PL[np.abs((PL @ LUM)[None] - t[:, None]).argmin(1)].astype(int)
    RA = on.RAMPA.astype(float)
    m = cl == K['erba']
    out[m] = RA[np.abs((RA @ LUM)[None] - lum[m][:, None]).argmin(1)].astype(int)
    LE = np.array(LEGNO, float)
    m = cl == K['legno']
    out[m] = LE[np.abs((LE @ LUM)[None] - lum[m][:, None]).argmin(1)].astype(int)
    m = (cl == K['giallo']) | (cl == K['rosa'])
    out[m] = np.array(GIALLO)[(lum[m] > 175).astype(int)]
    alfa = np.where(cl != K['nostro'], 255, 0).astype(np.uint8)
    rgba = np.dstack([out.clip(0, 255).astype(np.uint8), alfa])
    Image.fromarray(rgba, 'RGBA').save(os.path.join(TERRENI, 'lago_bru.png'))
    Image.fromarray(cl.astype(np.uint8), 'L').save(os.path.join(TERRENI, 'lago_bru_classi.png'))
    print('lago_bru.png', {n: int((cl == i).sum()) for i, n in enumerate(CLASSI)})


if __name__ == '__main__':
    ricalca(sys.argv[1])
