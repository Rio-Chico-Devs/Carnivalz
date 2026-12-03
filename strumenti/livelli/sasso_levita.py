"""Un sasso che levita (Bru: "un sasso che levita con piccole macerie autonome che levitano anche loro, tipo
floating"; poi: "deve essere tipo tutto maceria e geoidale", coi sassi dello studio 140).

Il sasso e' una goccia irregolare fatta tutta di macerie (rocce_blocchi.zolla_volante): sopra le cime chiare dei pezzi,
sotto la goccia che pende, scura. Sale e scende piano. Attorno le macerie piccole, pezzi veri fatti allo stesso modo,
che fluttuano ognuna per conto suo (altezza, ritmo e fase diversi) e girano su se stesse: si ridisegnano a ogni
fotogramma girate, cosi' la luce resta quella del mondo (da in alto a sinistra). Dal fondo cade qualche briciola. A
terra le ombre, spostate in basso a destra e piu' piccole quando le cose salgono; due toni, il mezzo piu' scuro e il
contorno piu' chiaro (docs/ambienti.md). Il giro dura 48 fotogrammi e ricomincia senza salti.

  python3 strumenti/livelli/sasso_levita.py cartella [ingrandimento]
      scrive sasso_levita.gif (ingrandita, 4 se non si dice) e sasso_levita_fotogrammi.png (la striscia a misura vera)
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ombre_nette as on           # noqa: E402
import rocce_blocchi as rb         # noqa: E402

RAMPA = np.array(on.RAMPA)
N = 48                     # fotogrammi del giro
MS = 70                    # millesimi di secondo per fotogramma
LARGO, ALTO = 136, 120     # la scena, a misura vera
PIEDE = (68, 100)          # il punto a terra sotto il sasso
SU = 46                    # quanto e' alto in aria il mezzo del sasso
LUCE = (0.20, 0.10)        # come le ombre delle zone: di quanto si sposta l'ombra per ogni pixel d'altezza


def gira(piani, centro, R):
    """i semispazi di un pezzo girato di R attorno al suo centro"""
    out = []
    for (n, c) in piani:
        n2 = R @ n
        out.append((n2, c - n @ centro + n2 @ centro))
    return out


def rotazione(asse, ang):
    a = np.asarray(asse, float)
    a = a / np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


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


def posa(img, spr, x0, y0):
    h, w = spr.shape[:2]
    for j in range(h):
        for i in range(w):
            y, x = y0 + j, x0 + i
            if 0 <= y < img.shape[0] and 0 <= x < img.shape[1] and spr[j, i, 3] > 0:
                img[y, x] = spr[j, i, :3]


def disegna_pezzo(piani, seme):
    d = rb.disegna([piani], terra=False, margine=1)
    return rb.colora(d, seme, crepe=False, sottili=False), d['origine']   # piccole: la cima chiara resta


def fotogrammi(seme=7):
    rng = np.random.default_rng(seme)
    prato = on.prato_rifatto('pasto', 800)[280:280 + ALTO, 860:860 + LARGO]
    kp = on._indici(prato)
    # il sasso: disegnato una volta, poi sale e scende
    d = rb.disegna(rb.zolla_volante(seme, 48), terra=False)
    sasso = rb.colora(d, seme, fessure=0.3)           # le fessure fra i pezzi: si vede che e' tutto maceria
    sox, soy = d['origine']                             # dove sta il mezzo del sasso nel disegno: (-sox, -soy)
    # le macerie: dov'e' il loro punto a terra, quanto sono alte, come salgono e scendono, come girano
    posti = [(34, 92, 44, 4.2), (100, 90, 50, 3.8), (46, 106, 22, 3.4), (92, 108, 26, 4.0), (58, 84, 62, 3.0),
             (82, 82, 66, 3.2), (24, 104, 30, 2.8), (112, 104, 34, 3.0)]
    macerie = []
    for (x, y, h, r) in posti:
        piani = rb.pezzo(rng, 0, 0, r, r * 0.75, z0=-r * 0.75)
        asse = rng.normal(0, 1, 3)
        asse[2] = abs(asse[2]) + 0.5
        macerie.append(dict(x=x, y=y, h=h, piani=piani, asse=asse, giri=int(rng.choice([-1, 1])),
                            su=int(rng.integers(2, 4)), ritmo=int(rng.choice([24, 48])), fase=rng.uniform(0, 1),
                            seme=int(rng.integers(1000))))
    briciole = [(int(rng.integers(PIEDE[0] - 8, PIEDE[0] + 9)), int(rng.integers(0, N))) for _ in range(4)]
    frames = []
    for f in range(N):
        giu = np.zeros((ALTO, LARGO), int)
        dz = int(np.floor(3 * np.sin(2 * np.pi * f / N) + 0.5))
        h = SU + dz
        scala = 1 - 0.03 * dz
        ombra(giu, PIEDE[0] + h * LUCE[0], PIEDE[1] + h * LUCE[1], 19 * scala, 7 * scala)
        stato = []
        for m in macerie:
            t = 2 * np.pi * (f / m['ritmo'] + m['fase'])
            hz = m['h'] + int(np.floor(m['su'] * np.sin(t) + 0.5))
            R = rotazione(m['asse'], 2 * np.pi * m['giri'] * f / N)
            spr, (ox, oy) = disegna_pezzo(gira(m['piani'], np.zeros(3), R), m['seme'])
            r = max(1.2, spr.shape[1] / 2.0 * (1 - 0.006 * hz))
            ombra(giu, m['x'] + hz * LUCE[0], m['y'] + hz * LUCE[1], r, max(1.0, r * 0.45))
            stato.append((m['y'], m['x'], hz, spr, ox, oy))
        img = RAMPA[np.clip(kp - giu, 0, 4)].astype(float)
        dietro = [s for s in stato if s[0] < PIEDE[1]]
        davanti = [s for s in stato if s[0] >= PIEDE[1]]
        for (yg, x, hz, spr, ox, oy) in sorted(dietro, key=lambda s: s[0]):
            posa(img, spr, int(round(x + ox)), int(round(yg - hz * rb.COS + oy)))
        posa(img, sasso, int(round(PIEDE[0] + sox)), int(round(PIEDE[1] - h * rb.COS + soy)))
        fondo_sasso = PIEDE[1] - h * rb.COS + soy + sasso.shape[0]
        for k_, (bx, b0) in enumerate(briciole):
            k = (f - b0) % N
            if k < 12:
                y = int(fondo_sasso - 6 + k * 2.5)
                if 0 <= y < PIEDE[1]:
                    img[y, bx] = rb.FIANCO[1] if k_ % 2 else rb.CIMA[1]
        for (yg, x, hz, spr, ox, oy) in sorted(davanti, key=lambda s: s[0]):
            posa(img, spr, int(round(x + ox)), int(round(yg - hz * rb.COS + oy)))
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
