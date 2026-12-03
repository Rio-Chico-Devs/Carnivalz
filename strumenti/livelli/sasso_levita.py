"""Un sasso che levita (Bru: "usa le rocce che gia' abbiamo, semplicemente allungale ai poli e falle fluttuare con
altre piccole vicino").

I sassi sono quelli delle zone (sassi.py: le stesse facce, il muschio, le crepe), con la sagoma allungata ai poli:
sopra la cima sale a cupola, sotto il fondo scende a punta come una goccia, di piu' nel mezzo e niente ai lati. Poi si
ridipingono con sassi.dipingi (senza i ciuffi d'erba: sono in aria) e il contorno diventa pieno (in aria non si fonde
col prato). Il masso grande sale e scende piano; attorno i sassolini, allungati anche loro, fluttuano ognuno per conto
suo (altezza, ritmo e fase diversi, un po' a destra e a sinistra); dal fondo del masso cade qualche briciola. A terra le
ombre, spostate in basso a destra e piu' piccole quando le cose salgono; due toni, il mezzo piu' scuro e il contorno piu'
chiaro (docs/ambienti.md). Il giro dura 48 fotogrammi e ricomincia senza salti.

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
import ruscello_radenna as rr      # noqa: E402
import sassi                       # noqa: E402
import ombre_nette as on           # noqa: E402

RAMPA = np.array(on.RAMPA)
N = 48                     # fotogrammi del giro
MS = 70                    # millesimi di secondo per fotogramma
LARGO, ALTO = 136, 120     # la scena, a misura vera
PIEDE = (68, 104)          # il punto a terra sotto il masso
SU = 40                    # quanto e' alto in aria il mezzo del masso
LUCE = (0.20, 0.10)        # come le ombre delle zone: di quanto si sposta l'ombra per ogni pixel d'altezza
# i sassolini vicino al masso: quale, dov'e' il loro punto a terra, quanto sono alti, specchiato, quanto piu' piccolo
SASSOLINI = [('sassolino_2', 44, 98, 50, False, 0.65), ('sassolino_1', 93, 100, 46, True, 0.6),
             ('sasso_2', 48, 110, 28, False, 0.5), ('sassolino_3', 90, 110, 26, True, 0.65),
             ('sassolino_1', 60, 96, 66, False, 0.55), ('sassolino_3', 80, 98, 64, False, 0.5),
             ('sassolino_2', 101, 104, 36, True, 0.5)]


def allunga(nome, su=0.35, giu=0.9, scala=1.0):
    """il sasso delle zone 'nome' con la sagoma allungata ai poli: la cima sale a cupola di su volte l'altezza, il fondo
    scende a punta di giu' volte (di piu' nel mezzo, niente ai lati); ridipinto, col contorno pieno. 'scala': la sagoma
    rimpicciolita prima (i sassolini piccoli). Torna l'immagine"""
    f, piede, misura = rr.pezzo(nome)
    a = np.asarray(Image.open(os.path.join(rr.LIV, f)).convert('RGBA'))
    S = a[..., 3] > 0
    if scala != 1.0:
        m = Image.fromarray(S.astype(np.uint8) * 255)
        S = np.asarray(m.resize((max(3, round(S.shape[1] * scala)), max(3, round(S.shape[0] * scala))),
                                Image.BILINEAR)) > 110
    h, w = S.shape
    cima = np.array([np.nonzero(S[:, x])[0].min() if S[:, x].any() else -1 for x in range(w)])
    fondo = np.array([np.nonzero(S[:, x])[0].max() if S[:, x].any() else -1 for x in range(w)])
    cols = np.nonzero(cima >= 0)[0]
    x0, x1 = cols.min(), cols.max()
    cx, mezza = (x0 + x1) / 2.0, max(1.0, (x1 - x0) / 2.0)
    alto = fondo.max() - cima[cols].min() + 1
    s_, g_ = int(round(su * alto)), int(round(giu * alto))
    M = np.zeros((h + s_ + g_, w), bool)
    for x in cols:
        t = max(0.0, 1 - ((x - cx) / mezza) ** 2)       # 1 nel mezzo, 0 ai lati
        M[cima[x] + s_ - int(round(s_ * t ** 1.5)):fondo[x] + s_ + int(round(g_ * t ** 2.2)) + 1, x] = True
    p = np.pad(M, 1)
    anello = M & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    img = np.zeros(M.shape + (4,))
    img[M, 3] = 255
    img[anello, :3] = rr.SCURO
    img[anello, 3] = 255 * rr.ALFA_CONTORNO               # come il contorno fuso: dipingi() lo lascia stare
    out = sassi.dipingi(img, nome, erba=False)
    out[anello, :3] = sassi.PIETRA[0]                      # in aria il contorno e' pieno
    out[anello, 3] = 255
    return out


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


def fotogrammi(seme=7):
    rng = np.random.default_rng(seme)
    prato = on.prato_rifatto('pasto', 800)[280:280 + ALTO, 860:860 + LARGO]
    kp = on._indici(prato)
    masso = allunga('masso_muschio_8')
    mh, mw = masso.shape[:2]
    piccoli = []
    for (nome, x, y, h, specchio, scala) in SASSOLINI:
        # ognuno allungato a modo suo: qualcuno quasi tondo, qualcuno a punta
        spr = allunga(nome, su=rng.uniform(0.1, 0.4), giu=rng.uniform(0.25, 0.85), scala=scala)
        if specchio:
            spr = spr[:, ::-1]
        piccoli.append(dict(spr=spr, x=x, y=y, h=h, su=int(rng.integers(2, 4)), ritmo=int(rng.choice([24, 48])),
                            fase=rng.uniform(0, 1), deriva=int(rng.integers(0, 2))))
    briciole = [(int(rng.integers(-3, 4)), int(rng.integers(0, N))) for _ in range(3)]
    frames = []
    for f in range(N):
        giu = np.zeros((ALTO, LARGO), int)
        dz = int(np.floor(3 * np.sin(2 * np.pi * f / N) + 0.5))
        h = SU + dz
        scala = 1 - 0.03 * dz
        ombra(giu, PIEDE[0] + h * LUCE[0], PIEDE[1] + h * LUCE[1], 0.5 * mw * scala, 0.2 * mw * scala)
        stato = []
        for p in piccoli:
            t = 2 * np.pi * (f / p['ritmo'] + p['fase'])
            hz = p['h'] + int(np.floor(p['su'] * np.sin(t) + 0.5))
            dx = int(np.floor(p['deriva'] * np.sin(2 * np.pi * f / N + p['fase'] * 6) + 0.5))
            r = max(1.2, p['spr'].shape[1] / 2.0 * (1 - 0.006 * hz))
            ombra(giu, p['x'] + dx + hz * LUCE[0], p['y'] + hz * LUCE[1], r, max(1.0, r * 0.45))
            stato.append((p['y'], p['x'] + dx, hz, p['spr']))
        img = RAMPA[np.clip(kp - giu, 0, 4)].astype(float)
        dietro = [s for s in stato if s[0] < PIEDE[1]]
        davanti = [s for s in stato if s[0] >= PIEDE[1]]
        for (yg, x, hz, spr) in sorted(dietro, key=lambda s: s[0]):
            posa(img, spr, x - spr.shape[1] // 2, yg - hz - spr.shape[0] // 2)
        x0, y0 = PIEDE[0] - mw // 2, PIEDE[1] - h - mh // 2
        posa(img, masso, x0, y0)
        for (bx, b0) in briciole:                          # dalla punta di sotto cade qualche briciola
            k = (f - b0) % N
            if k < 10:
                y = y0 + mh - 2 + k * 2
                if 0 <= y < PIEDE[1]:
                    img[y, PIEDE[0] + bx] = sassi.PIETRA[2] if k % 2 else sassi.PIETRA[1]
        for (yg, x, hz, spr) in sorted(davanti, key=lambda s: s[0]):
            posa(img, spr, x - spr.shape[1] // 2, yg - hz - spr.shape[0] // 2)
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
