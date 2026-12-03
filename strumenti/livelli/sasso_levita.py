"""Il sasso che levita (Bru: "ecco come lo voglio", immagine 141), animato sul prato.

I pezzi sono quelli del disegno di Bru ricalcati pixel per pixel (sasso_volante.py -> art/livelli/pezzi/volante/): il
masso col muschio e i fili d'erba, e i sette sassolini attorno, ognuno al suo posto nel disegno. Il masso sale e scende
piano; i sassolini fluttuano ognuno per conto suo (altezza, ritmo e fase diversi, un po' a destra e a sinistra). A terra
le ombre, centrate sotto il corpo e piu' piccole quando le cose salgono; due toni, il mezzo piu' scuro e il contorno
piu' chiaro (docs/ambienti.md). Il giro dura 48 fotogrammi e ricomincia senza salti.

Gli stessi moti fanno i sassi che levitano nelle zone della demo (sassi_volanti.py).

Il contorno di fuori (Bru: "i contorni contrastano troppo con l'ambiente, devono blendare bene come i sassi per terra")
e' fuso come quello dei sassi per terra (ruscello_radenna.fondi): il blu scuro sul bordo diventa l'ombra del prato mezza
trasparente, sul prato prato scuro e sulla pietra pietra scura; le linee di dentro restano quelle di Bru.

Le varianti (Bru: "puoi creare delle varianti come per gli alberi... bastano altre due varianti"): lo stesso masso,
'tozzo' (la punta alta la meta', due righe in meno nel corpo dritto, due colonne doppie nel mezzo: largo e basso, i
fianchi della punta a 45 gradi) e 'lungo' (ogni riga della punta doppia, due colonne in meno: alto e stretto, i fianchi
della punta a un pixel ogni quattro righe); il contorno si rifa' sul bordo nuovo. I sassolini attorno ognuna a modo
suo. La luce resta da in alto a sinistra (niente specchio).

  python3 strumenti/livelli/sasso_levita.py cartella [ingrandimento] [variante]
      scrive sasso_levita[_variante].gif (ingrandita, 4 se non si dice) e ..._fotogrammi.png (la striscia a misura vera)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ombre_nette as on           # noqa: E402
import ruscello_radenna as rr      # noqa: E402

VOLANTE = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'volante')
RAMPA = np.array(on.RAMPA)
N = 48                     # fotogrammi del giro
MS = 70                    # millesimi di secondo per fotogramma
MARGINE = (1, 3)           # di quanto si spostano al piu' i pezzi: 1 a destra e a sinistra, 3 su e giu'
LARGO, ALTO = 136, 136     # la scena, a misura vera (piu' alta se il sasso non ci sta)
ORIGINE = (35, 14)         # dove sta l'angolo in alto a sinistra del disegno nella scena (x: in mezzo)
ARIA = 27                  # di quanto e' alto sul prato il fondo del masso
LUCE = (0.20, 0.10)        # come le ombre delle zone: di quanto si sposta l'ombra per ogni pixel d'altezza
CONTORNO = (44, 47, 63)    # il blu del contorno di Bru
MUSCHIO = {(164, 182, 90), (116, 147, 77), (72, 114, 75), (60, 103, 74), (52, 86, 67), (44, 74, 43)}
# le varianti: quali righe e quali colonne del masso di Bru (57 x 33) e dove stanno i pezzi nel disegno
FORME = {
    'tozzo': (lambda R: [r for r in R if not ((30 <= r <= 51 and r % 2 == 1) or r in (25, 27))],
              lambda C: sorted(C + [13, 15])),
    'lungo': (lambda R: sorted(R + list(range(30, 52))),
              lambda C: [c for c in C if c not in (13, 15)]),
}
POSTI = {
    'tozzo': {'masso': (15, 13), 'sassolino_4': (2, 27), 'sassolino_6': (54, 15), 'sassolino_5': (7, 2),
              'sassolino_7': (41, 2), 'sassolino_2': (52, 43), 'sassolino_3': (8, 50)},
    'lungo': {'masso': (15, 9), 'sassolino_1': (0, 26), 'sassolino_7': (41, 1), 'sassolino_6': (51, 31),
              'sassolino_3': (5, 62), 'sassolino_2': (45, 60), 'sassolino_4': (40, 84)},
}
VARIANTI = ('uno', 'tozzo', 'lungo')


def _contorno(a):
    """il contorno sul bordo (i pixel che toccano il fuori di lato o sopra e sotto) col blu di Bru; il muschio resta"""
    m = a[..., 3] > 0
    p = np.pad(m, 1)
    anello = m & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])
    a = a.copy()
    for y, x in zip(*np.nonzero(anello)):
        if tuple(int(v) for v in a[y, x, :3]) not in MUSCHIO:
            a[y, x] = CONTORNO + (255,)
    return a


def carica(variante='uno'):
    """i pezzi del disegno: [(nome, immagine, x, y)] coi posti nel disegno, il masso per primo"""
    with open(os.path.join(VOLANTE, 'volante.json'), encoding='utf-8') as f:
        posti = json.load(f)['pezzi']
    img = {n: np.asarray(Image.open(os.path.join(VOLANTE, n + '.png')).convert('RGBA')) for n in posti}
    if variante != 'uno':
        righe, colonne = FORME[variante]
        a = img['masso']
        img['masso'] = _contorno(a[np.array(righe(list(range(a.shape[0]))))]
                                 [:, np.array(colonne(list(range(a.shape[1]))))])
        posti = {n: list(xy) for n, xy in POSTI[variante].items()}
    return [(n, img[n], posti[n][0], posti[n][1]) for n in sorted(posti, key=lambda n: (n != 'masso', n))]


def moti(seme=7, variante='uno'):
    """i pezzi coi loro moti, il masso per primo: x, y nel disegno, di quanto sale e scende ('su'), in quanti fotogrammi
    ('ritmo'), da che punto del giro parte ('fase'), di quanto va a destra e a sinistra ('deriva')"""
    rng = np.random.default_rng(seme)
    pezzi = []
    for nome, spr, x, y in carica(variante):
        masso = nome == 'masso'
        pezzi.append(dict(nome=nome, spr=spr, x=x, y=y, masso=masso,
                          su=3 if masso else int(rng.integers(2, 4)),
                          ritmo=48 if masso else int(rng.choice([24, 48])),
                          fase=0.0 if masso else rng.uniform(0, 1),
                          deriva=0 if masso else int(rng.integers(0, 2))))
    return pezzi


def posti(pezzi, f):
    """dove sta ogni pezzo al fotogramma f (nel disegno): [(pezzo, x, y)]"""
    out = []
    for p in pezzi:
        dy = -int(np.floor(p['su'] * np.sin(2 * np.pi * (f / p['ritmo'] + p['fase'])) + 0.5))
        dx = int(np.floor(p['deriva'] * np.sin(2 * np.pi * f / N + p['fase'] * 6) + 0.5))
        out.append((p, p['x'] + dx, p['y'] + dy))
    return out


def impronte(stato, terra):
    """le impronte a terra (ellissi cx, cy, rx, ry) dei pezzi messi come in 'stato', col prato alla riga 'terra': sotto
    ognuno, piu' piccola piu' e' alto. Centrata sotto il corpo (Bru: "alcune ombre dei sassi levitanti non sono
    centrate bene col corpo e appaiono piu' a destra"): in mezzo ai suoi pixel, non spostata a destra di quanto e' alto;
    giu' solo di poco"""
    out = []
    for (p, x, y) in stato:
        h = p['spr'].shape[0]
        xs = np.nonzero(p['spr'][..., 3] > 0)[1]
        aria = terra - (y + h)                          # quanto e' alto il fondo del pezzo sul prato
        rx = (0.45 if p['masso'] else 0.5) * (xs.max() - xs.min() + 1) * (1 - 0.004 * aria)
        out.append((x + xs.mean(), terra + aria * LUCE[1], rx, max(1.0, rx * 0.4)))
    return out


def posa(img, spr, x0, y0):
    """il pezzo nell'immagine (RGB o RGBA) col suo angolo in x0, y0, dove non e' trasparente"""
    h, w = spr.shape[:2]
    H, W = img.shape[:2]
    ya, yb, xa, xb = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + w)
    if ya >= yb or xa >= xb:
        return
    s = spr[ya - y0:yb - y0, xa - x0:xb - x0]
    m = s[..., 3] > 0
    img[ya:yb, xa:xb][m] = s[m][:, :img.shape[2]]


def disegna(img, stato, ox=0, oy=0):
    """i pezzi nell'immagine, spostati di ox, oy: i sassolini piu' in alto del mezzo del masso stanno dietro di lui, gli
    altri davanti"""
    masso = stato[0]
    mezzo = masso[0]['y'] + masso[0]['spr'].shape[0] / 2.0
    dietro = [s for s in stato[1:] if s[2] + s[0]['spr'].shape[0] / 2.0 < mezzo]
    davanti = [s for s in stato[1:] if s[2] + s[0]['spr'].shape[0] / 2.0 >= mezzo]
    for (p, x, y) in dietro + [masso] + davanti:
        posa(img, p['spr'], x + ox, y + oy)


def misura(pezzi):
    """quanto e' grande il disegno (largo, alto) coi pezzi fermi"""
    return (max(p['x'] + p['spr'].shape[1] for p in pezzi), max(p['y'] + p['spr'].shape[0] for p in pezzi))


def fotogramma(pezzi, f):
    """il sasso al fotogramma f, coi margini per i moti (MARGINE): RGBA, col contorno di fuori fuso come i sassi per
    terra (mezzo trasparente: prende il colore di quello che c'e' dietro)"""
    W, H = misura(pezzi)
    mx, my = MARGINE
    a = np.zeros((H + 2 * my, W + 2 * mx, 4), np.uint8)
    disegna(a, posti(pezzi, f), mx, my)
    return np.clip(np.rint(rr.fondi(a.astype(float), False)), 0, 255).astype(np.uint8)


def ombra(giu, cx, cy, rx, ry):
    """un'ombra a terra a due toni: il contorno un gradino, il mezzo due (dove si sovrappongono vince la piu' scura)"""
    H, W = giu.shape
    Y, X = np.mgrid[0:H, 0:W]
    m = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1
    if rx >= 2.5 and ry >= 1.5:
        p = np.pad(m, 1)
        mezzo = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        g = np.where(mezzo, 2, np.where(m, 1, 0))
    else:
        g = m.astype(int)
    np.maximum(giu, g, out=giu)


def fotogrammi(seme=7, variante='uno'):
    pezzi = moti(seme, variante)
    W, H = misura(pezzi)
    mx, my = MARGINE
    m = pezzi[0]
    ox, oy = (LARGO - W) // 2, ORIGINE[1]
    terra = oy + m['y'] + m['spr'].shape[0] + ARIA
    alto = max(ALTO, terra + 26)
    prato = on.prato_rifatto('pasto', 800)[270:270 + alto, 860:860 + LARGO]
    kp = on._indici(prato)
    frames = []
    for f in range(N):
        giu = np.zeros((alto, LARGO), int)
        scena = [(p, x + ox, y + oy) for (p, x, y) in posti(pezzi, f)]
        for (cx, cy, rx, ry) in impronte(scena, terra):
            ombra(giu, cx, cy, rx, ry)
        img = RAMPA[np.clip(kp - giu, 0, 4)].astype(float)
        s = fotogramma(pezzi, f).astype(float)
        al = s[..., 3:] / 255.0
        y0, x0 = oy - my, ox - mx
        img[y0:y0 + s.shape[0], x0:x0 + s.shape[1]] = (s[..., :3] * al + img[y0:y0 + s.shape[0], x0:x0 + s.shape[1]]
                                                       * (1 - al))
        frames.append(np.clip(np.rint(img), 0, 255).astype(np.uint8))
    return frames


if __name__ == '__main__':
    fuori = sys.argv[1]
    z = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    variante = sys.argv[3] if len(sys.argv) > 3 else 'uno'
    nome = 'sasso_levita' + ('' if variante == 'uno' else '_' + variante)
    os.makedirs(fuori, exist_ok=True)
    fr = fotogrammi(variante=variante)
    alto = fr[0].shape[0]
    Image.fromarray(np.concatenate(fr, 1)).save(os.path.join(fuori, nome + '_fotogrammi.png'))
    # una tavolozza sola per tutti i fotogrammi (i colori sono pochi): niente sfarfallii
    tutti = np.concatenate([a.reshape(-1, 3) for a in fr])
    cols, inv = np.unique(tutti, axis=0, return_inverse=True)
    assert len(cols) <= 256, len(cols)
    tav = cols.astype(np.uint8).reshape(-1).tolist() + [0] * (768 - 3 * len(cols))
    grandi = []
    for k in range(len(fr)):
        idx = inv.reshape(-1)[k * LARGO * alto:(k + 1) * LARGO * alto].reshape(alto, LARGO).astype(np.uint8)
        im = Image.fromarray(idx, 'P')
        im.putpalette(tav)
        grandi.append(im.resize((LARGO * z, alto * z), Image.NEAREST))
    grandi[0].save(os.path.join(fuori, nome + '.gif'), save_all=True, append_images=grandi[1:], duration=MS,
                   loop=0, optimize=False)
    print(variante, 'fotogrammi', len(fr), 'misura', LARGO, 'x', alto)
