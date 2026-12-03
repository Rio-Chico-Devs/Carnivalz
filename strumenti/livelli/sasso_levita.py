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


MEZZO = (98, 120, 113)     # fra il grigio di mezzo e il verde-blu scuro della pietra: la faccia di mezzo del sotto


def allunga(nome, su=0.25, giu=0.9, scala=1.0, q=None, seme=0, schegge=0, muschio_cima=0.0):
    """il sasso delle zone 'nome' allungato ai poli e ridipinto con le sue facce (sassi.dipingi), poi rifinito:
    - la cima sale a cupola tonda (su volte l'altezza), il fondo scende a punta (giu' volte), rotto a gradini e non
      liscio, con la punta larga almeno tre pixel;
    - il sotto (quello che stava nel terreno) guarda in giu': tre facce che vanno alla punta, chiara a sinistra (verso la
      luce), di mezzo, scura a destra, e una crepa;
    - il contorno pieno (in aria non si fonde col prato), piu' chiaro dove tocca le parti in luce (in alto a sinistra);
    - 'scala': la sagoma rimpicciolita prima (i sassolini); 'schegge': tagli dritti sulla sagoma (sassolini spigolosi);
    - 'muschio_cima': altro muschio a ciuffi sulla cupola (questa parte della cupola), col bordo della roccia attorno
      schiarito come in sassi.dipingi"""
    rng = np.random.default_rng(seme)
    f, piede, misura = rr.pezzo(nome)
    a = np.asarray(Image.open(os.path.join(rr.LIV, f)).convert('RGBA'))
    S = a[..., 3] > 0
    if scala != 1.0:
        m = Image.fromarray(S.astype(np.uint8) * 255)
        S = np.asarray(m.resize((max(3, round(S.shape[1] * scala)), max(3, round(S.shape[0] * scala))),
                                Image.BILINEAR)) > 110
    h, w = S.shape
    if schegge:
        Y, X = np.mgrid[0:h, 0:w].astype(float)
        ys, xs = np.nonzero(S)
        c = np.array([xs.mean(), ys.mean()])
        for _ in range(schegge):
            t = rng.uniform(0, 2 * np.pi)
            d = np.array([np.cos(t), np.sin(t)])
            r = np.max((xs - c[0]) * d[0] + (ys - c[1]) * d[1])
            S &= (X - c[0]) * d[0] + (Y - c[1]) * d[1] <= r * rng.uniform(0.6, 0.8)
    cima = np.array([np.nonzero(S[:, x])[0].min() if S[:, x].any() else -1 for x in range(w)])
    fondo = np.array([np.nonzero(S[:, x])[0].max() if S[:, x].any() else -1 for x in range(w)])
    cols = np.nonzero(cima >= 0)[0]
    x0, x1 = cols.min(), cols.max()
    cx, mezza = (x0 + x1) / 2.0, max(1.0, (x1 - x0) / 2.0)
    alto = fondo.max() - cima[cols].min() + 1
    s_, g_ = int(round(su * alto)), int(round(giu * alto))
    # il fondo rotto a gradini: ogni due-quattro colonne un passo diverso
    rotto = np.ones(w)
    x = x0
    while x <= x1:
        k = int(rng.integers(2, 5))
        rotto[x:x + k] = rng.uniform(0.82, 1.08)
        x += k
    giu_x = np.zeros(w, int)
    for x in cols:
        t = max(0.0, 1 - ((x - cx) / mezza) ** 2)       # 1 nel mezzo, 0 ai lati
        giu_x[x] = int(round(g_ * t ** 1.8 * rotto[x]))
    punta = int(np.argmax(giu_x))
    for x in range(max(x0, punta - 1), min(x1, punta + 1) + 1):   # la punta larga almeno tre pixel
        giu_x[x] = max(giu_x[x], giu_x[punta] - 1)
    M = np.zeros((h + s_ + g_ + 2, w), bool)
    for x in cols:
        t = max(0.0, 1 - ((x - cx) / mezza) ** 2)
        M[cima[x] + s_ - int(round(s_ * t ** 0.6)):fondo[x] + s_ + giu_x[x] + 1, x] = True
    p = np.pad(M, 1)
    anello = M & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    img = np.zeros(M.shape + (4,))
    img[M, 3] = 255
    img[anello, :3] = rr.SCURO
    img[anello, 3] = 255 * rr.ALFA_CONTORNO               # come il contorno fuso: dipingi() lo lascia stare
    out = sassi.dipingi(img, nome, erba=False, q=q)
    # il sotto: tre facce dalla punta, divise da due rette che vanno dalla punta al vecchio fondo
    ys, xs = np.nonzero(M)
    yt = ys.max()
    xt = xs[ys == yt].mean()
    sotto = np.zeros(M.shape, bool)
    for x in cols:
        sotto[fondo[x] + s_ + 1:, x] = True
    sotto &= M & ~anello
    if sotto.any():
        tagli = [x0 + 0.36 * (x1 - x0), x0 + 0.68 * (x1 - x0)]
        yb = fondo[cols].max() + s_
        Y, X = np.mgrid[0:M.shape[0], 0:w].astype(float)
        faccia = np.zeros(M.shape, int)
        for tx in tagli:
            faccia += ((tx - xt) * (Y - yt) - (yb - yt) * (X - xt) < 0).astype(int)
        toni = np.array([sassi.PIETRA[2], MEZZO, sassi.PIETRA[1]])
        out[sotto, :3] = toni[np.clip(faccia[sotto], 0, 2)]
        # la crepa: dal vecchio fondo giu' nella faccia di mezzo, scura, col bordo a destra chiaro
        cm = sotto & (faccia == 1)
        ys_, xs_ = np.nonzero(cm)
        if len(ys_) > 6:
            y, x = ys_.min() + 1, int(np.round(xs_.mean()))
            for _ in range(int(min(6, (ys_.max() - ys_.min()) * 0.6))):
                if not (0 <= y < M.shape[0] and cm[y, x]):
                    break
                out[y, x, :3] = sassi.PIETRA[0]
                if x + 1 < w and cm[y, x + 1]:
                    out[y, x + 1, :3] = sassi.PIETRA[2]
                y += 1
                x += int(rng.choice([0, 0, 1, -1]))
    # altro muschio sulla cupola: i ciuffi di sassi._muschio, cresciuti nella parte alta del sasso
    if muschio_cima > 0:
        ys0 = np.nonzero(M.any(1))[0]
        cupola = M & ~anello & (np.arange(M.shape[0])[:, None] < ys0.min() + 0.33 * (ys0.max() - ys0.min()))
        mc = sassi._muschio(M & ~anello, cupola, dict(muschio=muschio_cima, fili=0.3), rng)
        mm = mc >= 0
        out[mm, :3] = sassi.MUSCHIO[mc[mm]]
        pietra_ = {tuple(int(v) for v in c): i for i, c in enumerate(sassi.PIETRA)}
        pm = np.pad(mm, 1)
        bordo = (pm[:-2, 1:-1] | pm[2:, 1:-1] | pm[1:-1, :-2] | pm[1:-1, 2:]) & ~mm & M & ~anello
        for y_, x_ in zip(*np.nonzero(bordo)):               # il bordo della roccia contro il muschio, schiarito
            i = pietra_.get(tuple(int(v) for v in out[y_, x_, :3]))
            if i is not None:
                out[y_, x_, :3] = sassi.PIETRA[min(5, i + 1)]
    # il contorno: pieno, piu' chiaro dove tocca la luce (le parti chiare in alto a sinistra e il muschio)
    pietra = {tuple(int(v) for v in c): i for i, c in enumerate(sassi.PIETRA)}
    chiaro = np.zeros(M.shape, bool)
    for y_, x_ in zip(*np.nonzero(M & ~anello)):
        i = pietra.get(tuple(int(v) for v in out[y_, x_, :3]))
        chiaro[y_, x_] = i is None and not sotto[y_, x_] or (i is not None and i >= 4)
    pc = np.pad(chiaro, 1)
    vicino_chiaro = pc[:-2, 1:-1] | pc[2:, 1:-1] | pc[1:-1, :-2] | pc[1:-1, 2:]
    alto_sx = (Y_ := np.mgrid[0:M.shape[0], 0:w][0]) < (ys.min() + ys.max()) / 2.0
    out[anello, :3] = sassi.PIETRA[0]
    out[anello & vicino_chiaro & alto_sx, :3] = sassi.PIETRA[1]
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
    # il masso: piu' facce (allungato, le facce sarebbero grandi e piatte), piu' muschio e i fili che pendono, piu' crepe
    masso = allunga('masso_muschio_8', q=dict(facce=12, muschio=0.9, fili=0.55, crepe=3), seme=seme, muschio_cima=0.55)
    mh, mw = masso.shape[:2]
    piccoli = []
    for (nome, x, y, h, specchio, scala) in SASSOLINI:
        # ognuno allungato a modo suo: qualcuno quasi tondo, qualcuno a punta
        spr = allunga(nome, su=rng.uniform(0.1, 0.3), giu=rng.uniform(0.35, 0.85), scala=scala,
                      seme=int(rng.integers(1000)), schegge=int(rng.integers(1, 3)))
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
