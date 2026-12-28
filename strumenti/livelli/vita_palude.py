"""La vita delle scene della palude (le pozze e le tre della palude): dalle loro mappe, gia' fatte, le parti che si
muovono nella pagina.

Bru: "ora tocca alle animazioni delle scene appena create, delle piante sull'acqua, della luce da sopra, delle
particelle nell'aria che rendono la scena piu' viva, del leggero muoversi della superficie dell'acqua".

Per ogni scena scrive:
  <zona>_fondo.png   la mappa senza le piante sull'acqua (sotto, l'acqua dei vicini): la pagina la usa come mappa
  <zona>_acqua.png   dove la superficie dell'acqua si muove
  <zona>_ninfee.png  le piante sull'acqua (foglie, fiori, canne), una per una, cullate nella pagina
  <zona>_raggi.png   i raggi di luce, uno per uno, un poco piu' chiari: nella pagina respirano
  <zona>_vita.json   i pezzi (dove stanno e dove sono nelle due tavole) e le particelle
e mette "vita" nel json della zona.

  /usr/bin/python3 strumenti/livelli/vita_palude.py [anteprime]

Da rifare dopo palude.py o pianura_salita.py (riscrivono le mappe).
"""
import json
import os
import sys
from collections import deque

import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import pozze as pz           # noqa: E402
import pianura_salita as ps  # noqa: E402

LIV = pz.LIV
LUM = pz.LUM
# le pozze le fa pozze_terra.py, che chiama fai() con le sue maschere
ZONE = ['pianura', 'palude_ingresso', 'palude_rane', 'palude_tartaruga']
BOSCHI = ('pozze', 'pianura')       # col bosco scuro sopra l'acqua (la pianura: la palude a sinistra, pianura_salita.py)


def etichette(m):
    """i pezzi connessi di m (8-vicini): la mappa coi numeri (da 1) e quanti sono"""
    h, w = m.shape
    lab = np.zeros((h, w), np.int32)
    n = 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        q = deque([(y0, x0)]); lab[y0, x0] = n
        while q:
            y, x = q.popleft()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not lab[ny, nx]:
                        lab[ny, nx] = n; q.append((ny, nx))
    return lab, n


def colori(c, scuro=False):
    """le classi dei colori: acqua (verde-azzurra), foglie verdi, bianchi (fiori), luce (i raggi, chiari e grigi)"""
    c = c.astype(int)
    R, G, B = c[..., 0], c[..., 1], c[..., 2]
    lum = c @ LUM
    acqua = (B - R >= 12) & (B >= G - 22)
    verde = (G - R >= 10) & (G - B >= 40) & (lum >= 55)
    if scuro:                                       # le foglie nell'ombra del bosco (le pozze)
        verde = (G - R >= 15) & (G - B >= 20) & (lum >= 55)
    bianco = lum >= 175
    luce = (lum >= 95) & (np.abs(R - G) <= 16) & (B < G) & (G - B >= 8)
    return acqua, verde, bianco, luce, lum


def onde_di(nome, img, acqua):
    """dove la superficie si muove: all'ingresso il contorno di Bru (<zona>_onde.png, dalla sua schermata: "ti ho
    anche delineato i confini per l'effetto wavy siccome hai sbagliato e va sopra a zone dove non dovrebbe esserci");
    nelle altre della palude la stessa regola che li' gli somiglia di piu': 8 pixel dentro dalle rive e via i sassi del
    guado (dove in media e' bruno); nelle pozze l'acqua un poco dentro dall'orlo"""
    f = os.path.join(LIV, nome + '_onde.png')
    if os.path.exists(f):
        return np.asarray(Image.open(f))[..., 3] > 0
    if nome.startswith('palude'):
        g = np.asarray(Image.open(os.path.join(LIV, nome + '_guado.png')))[..., 3] > 0
        a = np.asarray(Image.fromarray(img).filter(ImageFilter.BoxBlur(6))).astype(int)
        m = pz.stringi(g, 8) & ~pz.gonfia(a[..., 0] - a[..., 1] >= -10, 4)
        return m & ~pz.pezzetti(m, 800)
    return pz.stringi(acqua, 2)


def acqua_di(nome, img):
    """dove c'e' acqua: nella palude quella del guado (che palude.py allarga di 2); nelle pozze l'acqua per colore
    sotto il bosco (la pozza in fondo e quella fra la terra a sinistra)"""
    if nome.startswith('palude'):
        g = np.asarray(Image.open(os.path.join(LIV, nome + '_guado.png')))[..., 3] > 0
        return pz.stringi(g, 2)
    acqua, verde, bianco, luce, lum = colori(img)
    H, W = acqua.shape
    sotto = np.zeros((H, W), bool)
    xs = np.arange(W)
    linea = ps.BOSCO if nome == 'pianura' else pz.BOSCO
    by = np.interp(xs, [p[0] for p in linea], [p[1] for p in linea])
    sotto[np.arange(H)[:, None] >= by[None, :] - 10] = True
    if nome == 'pianura':
        sotto[:, ps.PALUDE_X:] = False
    pozza = np.asarray(Image.open(os.path.join(LIV, nome + '_guado.png')))[..., 3] > 0
    m = (acqua & sotto & ~pz.gonfia(coperto(nome, H, W), 3)) | pozza
    m = pz.gonfia(pz.stringi(m, 1), 1)
    m &= ~pz.pezzetti(m, 300)
    return pz.stringi(pz.gonfia(m, 2), 2) & (acqua | pozza | luce)


def coperto(nome, H, W):
    """dove i pezzi della zona (gli alberelli, i cespugli) coprono la mappa: le loro ombre scure non sono acqua"""
    m = np.zeros((H, W), bool)
    for f, x, y, px, py in json.load(open(os.path.join(LIV, nome + '_pezzi.json'), encoding='utf-8'))['pezzi']:
        if any(f == b['file'] for b in BUCHI.values()):     # la roccia attorno al buco e' la mappa stessa
            continue
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        x0, y0 = int(x) - int(px), int(y) - int(py)
        h, w = a.shape
        ya, yb, xa, xb = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + w)
        if ya < yb and xa < xb:
            m[ya:yb, xa:xb] |= a[ya - y0:yb - y0, xa - x0:xb - x0]
    return m


def piante(img, acqua, nome):
    """le piante sull'acqua: le foglie verdi e i fiori bianchi che le toccano, dentro l'acqua o al suo orlo; ogni
    pezzo connesso e' una pianta. Le canne (alte e strette) si piegano invece di cullarsi"""
    _, verde, bianco, luce, lum = colori(img, nome in BOSCHI)
    vicino = pz.gonfia(acqua, 3)
    if nome in BOSCHI:                              # non il prato e i cespugli all'orlo dell'acqua
        H, W = acqua.shape
        prato = np.asarray(Image.open(os.path.join(LIV, nome + '_prato.png')).convert('RGBA'))[..., 3] > 0
        vicino &= ~pz.gonfia(prato | coperto(nome, H, W), 2)
    v = verde & vicino
    v = pz.stringi(pz.gonfia(v, 1), 1) & (verde | bianco | pz.gonfia(verde, 1))
    # la foglia intera: dal verde pieno si allarga ai suoi bordi, chiari al sole o scuri, ma sempre piu' verdi che
    # azzurri (non l'acqua) e non gialli-bruni (non i raggi)
    c = img.astype(int)
    simile = (c[..., 1] - c[..., 2] >= 26) & (c[..., 1] >= c[..., 0] - 5) & (lum >= 45) & vicino
    for _ in range(4):
        v |= pz.gonfia(v, 1) & simile
    chiari = pz.stringi(pz.gonfia(lum >= 150, 1), 1)    # i fiori, coi petali in ombra
    chiari &= pz.pezzetti(chiari, 1600)
    lab, n = etichette(chiari & vicino)                 # i fiori interi che toccano le foglie
    tocca = np.unique(lab[pz.gonfia(v, 2) & (lab > 0)])
    fiori = np.isin(lab, tocca[tocca > 0])
    m = v | fiori
    m = pz.stringi(pz.gonfia(m, 1), 1)
    m &= vicino
    m &= ~pz.pezzetti(m, 5)
    # solo quelle che galleggiano: per piu' di meta' dentro l'acqua coi suoi buchi chiusi (non il muschio
    # dell'orlo)
    dentro = acqua | pz.pezzetti(~acqua, 3000)
    lab, n = etichette(m)
    tot = np.bincount(lab.ravel(), minlength=n + 1)
    den = np.bincount(lab[dentro].ravel(), minlength=n + 1)
    ok = den >= 0.6 * np.maximum(tot, 1); ok[0] = False
    return ok[lab]


# i raggi di luce dei disegni, letti a occhio: (y0, y1, x sinistra e destra a y0, quanto vanno a destra per ogni
# pixel in giu', a sinistra e a destra). Ingresso e rane hanno la stessa cima (gli stessi tre raggi); la pozza
# della tartaruga, sotto la roccia, nessuno
RAGGI_INGRESSO = [(0, 290, 512, 548, 0.27, 0.29), (0, 300, 560, 632, 0.40, 0.29), (0, 210, 660, 712, 0.40, 0.25)]
RAGGI = {'pozze': [(60, 152, 603, 622, 0.45, 0.47), (55, 147, 628, 648, 0.47, 0.47)],
         'palude_ingresso': RAGGI_INGRESSO, 'palude_rane': RAGGI_INGRESSO, 'palude_tartaruga': [], 'pianura': []}
LUCE = (255, 244, 205)                              # il colore della luce che scende
FORZA = [0, 22, 38, 56]                             # quanto copre (su 255), a gradini: coda, meta', pieno


def raggio(H, W, y0, y1, xl0, xr0, sl, sr):
    """un raggio: il ritaglio (x0, y0, RGBA) a gradini di forza, pieno nel mezzo e in alto, piu' debole ai lati e
    verso il fondo, dove sfuma"""
    ys = np.arange(y0, y1)
    xl = np.rint(xl0 + sl * (ys - y0)).astype(int); xr = np.rint(xr0 + sr * (ys - y0)).astype(int)
    x0, x1 = int(xl.min()), int(xr.max()) + 1
    a = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    a[..., :3] = LUCE
    for i, y in enumerate(ys):
        t = (y - y0) / max(1, y1 - y0)
        liv = 3 if t < 0.5 else 2 if t < 0.78 else 1
        w = xr[i] - xl[i]
        for x in range(xl[i], xr[i]):
            u = (x - xl[i]) / max(1, w)
            lato = u < 0.2 or u > 0.8
            a[i, x - x0, 3] = FORZA[max(1, liv - 1) if lato else liv]
    return x0, int(y0), a


def tavola(pezzi, larga=1024):
    """mette i ritagli uno accanto all'altro a ripiani: (ax, ay) di ognuno e la misura della tavola"""
    x = y = alto = 0
    dove = []
    for (h, w) in pezzi:
        if x + w > larga:
            x, y, alto = 0, y + alto + 1, 0
        dove.append((x, y))
        x += w + 1; alto = max(alto, h)
    return dove, (y + alto, larga)


def riempi_rgb(img, buco, acqua):
    """il buco preso dai vicini, dall'orlo verso dentro (riempi() di pozze, sui numeri dei colori), ma solo dai
    colori dell'acqua: l'orlo che non lo e' (l'ombra della foglia) si rifa' anche lui, fino a 3 pixel"""
    cols, inv = np.unique(img.reshape(-1, 3), axis=0, return_inverse=True)
    q = inv.reshape(img.shape[:2]).astype(np.int32)
    tinta = colori(cols)[0]
    orlo = pz.gonfia(buco, 3) & ~buco & ~tinta[q]
    q = pz.riempi(q, buco | orlo)
    out = cols[q]
    out[orlo] = img[orlo]                             # l'orlo resta com'era nella mappa: serviva solo a non copiarlo
    return out


def chiaro(c, k=0.22, verso=(255, 246, 214)):
    """il colore un gradino piu' chiaro, verso la luce calda"""
    return np.clip(np.rint(c + (np.array(verso, float) - c) * k), 0, 255).astype(np.uint8)


# Bru: "possiamo mettere una leggerissima nebbiolina come nella caverna ma meno e piu' a modo di nebbiolina del lago
# nelle scene della palude? anche all'entrata". I veli della grotta (modello.html, velo), piu' schiacciati (lunghi e
# bassi, come la nebbia sull'acqua), piu' radi e piu' leggeri, che scorrono piano in orizzontale; solo sull'acqua e a
# gradini poco sulle rive (<zona>_nebbia.png)
FOSCHIA = {'lato': 256, 'semi': [5151, 8282], 'ottave': [[3, 14, 0.55], [6, 28, 0.3], [12, 56, 0.15]],
           'quanto': [0.5, 0.3, 0.14], 'veli': [0.05, 0.085, 0.12], 'colore': [198, 214, 208],
           'vento': [[6.0, 0.4], [-4.0, 0.25]]}
RIVA = [(8, 150), (18, 70)]          # fuori dall'acqua: fino a 8 pixel la nebbiolina a 150/255, fino a 18 a 70/255


def nebbia_di(nome, img, acqua):
    """dove sta la nebbiolina: sull'acqua (nella palude anche le pozze profonde, per colore), e a gradini sulle rive"""
    m = acqua.copy()
    if nome.startswith('palude'):                   # le pozze profonde: chiuse dentro l'acqua del guado
        m |= pz.pezzetti(~acqua, 20000)
    m = pz.gonfia(pz.stringi(m, 2), 2)
    m &= ~pz.pezzetti(m, 400)
    a = np.where(m, 255, 0).astype(np.uint8)
    d = m.copy()
    fatto = 0
    for passi, val in RIVA:
        for _ in range(passi - fatto):
            d = pz.gonfia(d, 1)
        fatto = passi
        a[d & (a == 0)] = val
    return a


# il buco in fondo alla pozza della tartaruga (Bru: "passando dentro il buco lo sprite del pg non si veda sopra la
# parte superiore del buco, se si entra deve dare l'idea che vai dentro un buco"): la roccia attorno all'apertura,
# ritagliata dalla mappa, e' un pezzo col piede sul bordo del buco. Lei dentro (piu' su del piede) ci passa dietro:
# si vede solo nell'apertura buia e nell'acqua, l'arco e le pareti la coprono
BUCHI = {'palude_tartaruga': {'riquadro': (540, 30, 760, 214), 'piede': (642, 214),
                              'file': 'pezzi/palude/buco_tartaruga.png',
                              # l'apertura disegnata (2-3 px larga): sopra, l'arco resta roccia anche nelle fessure scure
                              'apertura': [(591, 214), (591, 196), (594, 178), (597, 160), (601, 148), (605, 137),
                                           (609, 127), (613, 120), (620, 117), (640, 117), (652, 118), (660, 121),
                                           (668, 129), (675, 137), (681, 146), (685, 157), (687, 175), (689, 195),
                                           (691, 214)]}}


def buco(nome, fondo, acqua):
    """il pezzo della roccia attorno al buco: tutto il riquadro tranne l'acqua (quella dove si guada e quella che si
    muove) e il buio dell'apertura sopra l'acqua, fino all'arco"""
    b = BUCHI[nome]
    x0, y0, x1, y1 = b['riquadro']
    H, W = acqua.shape
    guado = np.asarray(Image.open(os.path.join(LIV, nome + '_guado.png')).convert('RGBA'))[..., 3] > 127
    apertura = Image.new('L', (W, H), 0)
    ImageDraw.Draw(apertura).polygon(b['apertura'], fill=1)
    apertura = np.asarray(apertura) > 0
    # il buio dell'apertura e' verde-azzurro; l'ombra bruna della roccia dell'arco e le radici appese no: restano
    # davanti a Lei, che si vede tra una radice e l'altra
    buio = (fondo[..., 1] > fondo[..., 0] + 12) & ((fondo @ LUM) < 60)
    dentro = (acqua | buio) & apertura
    lab, n = ndimage.label(~dentro)                         # i puntini scuri isolati nel buio (1-2 px): aperti
    dentro |= np.isin(lab, 1 + np.nonzero(ndimage.sum(~dentro, lab, range(1, n + 1)) <= 2)[0])
    lab, n = ndimage.label(dentro)                          # i buchini verdi nella roccia (1-3 px): chiusi
    dentro &= ~np.isin(lab, 1 + np.nonzero(ndimage.sum(dentro, lab, range(1, n + 1)) <= 3)[0])
    a = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    tieni = ~dentro[y0:y1, x0:x1]
    a[tieni, :3] = fondo[y0:y1, x0:x1][tieni]
    a[tieni, 3] = 255
    os.makedirs(os.path.dirname(os.path.join(LIV, b['file'])), exist_ok=True)
    pz.rr._salva(a, os.path.join(LIV, b['file']))
    fx, fy = b['piede']
    with open(os.path.join(LIV, nome + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": "Scritto da strumenti/livelli/vita_palude.py: non toccare a mano. La roccia attorno al "
                            "buco, ritagliata dalla mappa: Lei dentro il buco ci passa dietro.",
                   "pezzi": [[b['file'], fx, fy, fx - x0, fy - y0]]}, f)
        f.write('\n')
    return a


def fai(nome, anteprime=None, dati=None):
    """dati: acqua, piante, onde (maschere) e fondo (la mappa senza piante), se chi disegna la scena li sa gia'"""
    img = np.asarray(Image.open(os.path.join(LIV, nome + '.png')).convert('RGB'))
    H, W = img.shape[:2]
    if dati:
        acqua, pia, onde = dati['acqua'], dati['piante'], dati['onde']
    else:
        acqua = acqua_di(nome, img)
        pia = piante(img, acqua, nome)
        onde = onde_di(nome, img, acqua)
    # le piante: ritagliate col margine di un pixel, e sotto l'acqua
    lab, n = etichette(pia)
    ritagli = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        h, w = y1 - y0, x1 - x0
        canna = h >= 8 and h >= 1.6 * w
        a = np.zeros((h, w, 4), np.uint8)
        a[ys - y0, xs - x0, :3] = img[ys, xs]; a[ys - y0, xs - x0, 3] = 255
        ritagli.append((int(x0), int(y0), a, 1 if canna else 0))
    dove, (TH, TW) = tavola([r[2].shape[:2] for r in ritagli])
    tav = np.zeros((max(1, TH), TW, 4), np.uint8)
    pezzi = []
    for (x0, y0, a, tipo), (ax, ay) in zip(ritagli, dove):
        h, w = a.shape[:2]
        tav[ay:ay + h, ax:ax + w] = a
        pezzi.append([x0, y0, w, h, ax, ay, tipo])
    fondo = dati['fondo'] if dati else riempi_rgb(img, pia, acqua)
    # i raggi: ognuno un ritaglio
    rr_ = [raggio(H, W, *r) for r in RAGGI[nome]]
    nr = len(rr_)
    dove, (RH, RW) = tavola([r[2].shape[:2] for r in rr_], 2048)
    tr = np.zeros((max(1, RH), RW, 4), np.uint8)
    lampi = []
    for (x0, y0, a), (ax, ay) in zip(rr_, dove):
        h, w = a.shape[:2]
        tr[ay:ay + h, ax:ax + w] = a
        lampi.append([x0, y0, w, h, ax, ay])
    pz_ = pz
    pz_.rr._salva(np.dstack([fondo, np.full((H, W), 255, np.uint8)]), os.path.join(LIV, nome + '_fondo.png'))
    if nome in BUCHI:
        sasso = buco(nome, fondo, acqua)
        if anteprime:
            Image.fromarray(sasso).save(os.path.join(anteprime, nome + '_buco.png'))
    m = np.zeros((H, W, 4), np.uint8); m[onde & ~pz.gonfia(pia, 1)] = 255
    pz_.rr._salva(m, os.path.join(LIV, nome + '_acqua.png'))
    pz_.rr._salva(tav, os.path.join(LIV, nome + '_ninfee.png'))
    pz_.rr._salva(tr, os.path.join(LIV, nome + '_raggi.png'))
    nb = nebbia_di(nome, img, acqua)
    pz_.rr._salva(np.dstack([np.full((H, W, 3), 255, np.uint8), nb]), os.path.join(LIV, nome + '_nebbia.png'))
    vita = {"_nota": "Scritto da strumenti/livelli/vita_palude.py: non toccare a mano.",
            "fondo": nome + "_fondo.png", "acqua": nome + "_acqua.png",
            "ninfee": nome + "_ninfee.png", "piante": pezzi,
            "raggi": nome + "_raggi.png", "lampi": lampi, "nebbia": nome + "_nebbia.png", "foschia": FOSCHIA}
    with open(os.path.join(LIV, nome + '_vita.json'), 'w') as f:
        json.dump(vita, f, separators=(',', ':')); f.write('\n')
    fp = os.path.join(LIV, nome + '.json')
    pianta = json.load(open(fp, encoding='utf-8'))
    pianta['vita'] = nome + '_vita.json'
    with open(fp, 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False); f.write('\n')
    print(nome, 'acqua', int(acqua.sum()), 'piante', n, '(canne %d)' % sum(p[6] for p in pezzi),
          'raggi', nr, 'tavole', tav.shape[:2], tr.shape[:2])
    if anteprime:
        v = img.astype(float).copy()
        v[onde] = v[onde] * 0.6 + np.array([0, 60, 255]) * 0.4
        for x0, y0, a in rr_:
            h, w = a.shape[:2]
            k = a[..., 3:4] / 255.0 * 3
            v[y0:y0 + h, x0:x0 + w] = v[y0:y0 + h, x0:x0 + w] * (1 - k) + np.array([255, 255, 0]) * k
        v[pia] = np.array([255, 0, 200])
        Image.fromarray(v.astype(np.uint8)).save(os.path.join(anteprime, nome + '_vita.png'))
        Image.fromarray(fondo.astype(np.uint8)).save(os.path.join(anteprime, nome + '_fondo.png'))


if __name__ == '__main__':
    for z in ZONE:
        fai(z, sys.argv[1] if len(sys.argv) > 1 else None)
