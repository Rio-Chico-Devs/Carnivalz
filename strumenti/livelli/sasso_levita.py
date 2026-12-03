"""Il sasso che levita (Bru: "ecco come lo voglio", immagine 141), animato sul prato.

I pezzi sono quelli del disegno di Bru ricalcati pixel per pixel (sasso_volante.py -> art/livelli/pezzi/volante/): il
masso col muschio e i fili d'erba, e i sette sassolini attorno, ognuno al suo posto nel disegno. Il masso sale e scende
piano; i sassolini fluttuano ognuno per conto suo (altezza, ritmo e fase diversi, un po' a destra e a sinistra). A terra
le ombre, spostate in basso a destra e piu' piccole quando le cose salgono; due toni, il mezzo piu' scuro e il contorno
piu' chiaro (docs/ambienti.md). Il giro dura 48 fotogrammi e ricomincia senza salti.

Gli stessi moti fanno i sassi che levitano nelle zone della demo (sassi_volanti.py).

  python3 strumenti/livelli/sasso_levita.py cartella [ingrandimento]
      scrive sasso_levita.gif (ingrandita, 4 se non si dice) e sasso_levita_fotogrammi.png (la striscia a misura vera)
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

VOLANTE = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'volante')
RAMPA = np.array(on.RAMPA)
N = 48                     # fotogrammi del giro
MS = 70                    # millesimi di secondo per fotogramma
MARGINE = (1, 3)           # di quanto si spostano al piu' i pezzi: 1 a destra e a sinistra, 3 su e giu'
LARGO, ALTO = 136, 136     # la scena, a misura vera
ORIGINE = (35, 14)         # dove sta l'angolo in alto a sinistra del disegno nella scena
TERRA = 110                # la riga del prato sotto il sasso (le ombre)
LUCE = (0.20, 0.10)        # come le ombre delle zone: di quanto si sposta l'ombra per ogni pixel d'altezza


def carica():
    """i pezzi del disegno: [(nome, immagine, x, y)] coi posti nel disegno, il masso per primo"""
    with open(os.path.join(VOLANTE, 'volante.json'), encoding='utf-8') as f:
        posti = json.load(f)['pezzi']
    out = []
    for nome in sorted(posti, key=lambda n: (n != 'masso', n)):
        a = np.asarray(Image.open(os.path.join(VOLANTE, nome + '.png')).convert('RGBA'))
        out.append((nome, a, posti[nome][0], posti[nome][1]))
    return out


def moti(seme=7):
    """i pezzi coi loro moti, il masso per primo: x, y nel disegno, di quanto sale e scende ('su'), in quanti fotogrammi
    ('ritmo'), da che punto del giro parte ('fase'), di quanto va a destra e a sinistra ('deriva')"""
    rng = np.random.default_rng(seme)
    pezzi = []
    for nome, spr, x, y in carica():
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
    ognuno, spostata in basso a destra di quanto e' alto, piu' piccola piu' e' alto"""
    out = []
    for (p, x, y) in stato:
        h, w = p['spr'].shape[:2]
        aria = terra - (y + h)                          # quanto e' alto il fondo del pezzo sul prato
        rx = (0.45 if p['masso'] else 0.5) * w * (1 - 0.004 * aria)
        out.append((x + w / 2.0 + aria * LUCE[0], terra + aria * LUCE[1], rx, max(1.0, rx * 0.4)))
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


def fotogrammi(seme=7):
    prato = on.prato_rifatto('pasto', 800)[270:270 + ALTO, 860:860 + LARGO]
    kp = on._indici(prato)
    pezzi = moti(seme)
    frames = []
    for f in range(N):
        stato = posti(pezzi, f)
        giu = np.zeros((ALTO, LARGO), int)
        scena = [(p, x + ORIGINE[0], y + ORIGINE[1]) for (p, x, y) in stato]
        for (cx, cy, rx, ry) in impronte(scena, TERRA):
            ombra(giu, cx, cy, rx, ry)
        img = RAMPA[np.clip(kp - giu, 0, 4)].astype(float)
        disegna(img, stato, ORIGINE[0], ORIGINE[1])
        frames.append(np.clip(np.rint(img), 0, 255).astype(np.uint8))
    return frames


if __name__ == '__main__':
    fuori = sys.argv[1]
    z = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    os.makedirs(fuori, exist_ok=True)
    fr = fotogrammi()
    Image.fromarray(np.concatenate(fr, 1)).save(os.path.join(fuori, 'sasso_levita_fotogrammi.png'))
    # una tavolozza sola per tutti i fotogrammi (i colori sono pochi): niente sfarfallii
    tutti = np.concatenate([a.reshape(-1, 3) for a in fr])
    cols, inv = np.unique(tutti, axis=0, return_inverse=True)
    assert len(cols) <= 256, len(cols)
    tav = cols.astype(np.uint8).reshape(-1).tolist() + [0] * (768 - 3 * len(cols))
    grandi = []
    for k in range(len(fr)):
        idx = inv.reshape(-1)[k * LARGO * ALTO:(k + 1) * LARGO * ALTO].reshape(ALTO, LARGO).astype(np.uint8)
        im = Image.fromarray(idx, 'P')
        im.putpalette(tav)
        grandi.append(im.resize((LARGO * z, ALTO * z), Image.NEAREST))
    grandi[0].save(os.path.join(fuori, 'sasso_levita.gif'), save_all=True, append_images=grandi[1:], duration=MS,
                   loop=0, optimize=False)
    print('fotogrammi', len(fr), 'misura', LARGO, 'x', ALTO)
