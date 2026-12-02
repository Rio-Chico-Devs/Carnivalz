"""Un sasso che levita (Bru: "un esempio di un sasso che levita con piccole macerie autonome che levitano anche loro,
tipo floating").

Il masso col muschio delle zone (sassi.py), strappato da terra: sotto si vede la parte che stava nel terreno (roccia
scura a strati, la terra rimasta attaccata, le radici che pendono). Attorno le macerie, schegge, sassolini e zolle, che
fluttuano ognuna per conto suo (altezza, ritmo e fase diversi; le schegge girano piano); qualche briciola di terra
cade dal fondo. A terra le ombre del masso e delle macerie, spostate in basso a destra (la luce viene da in alto a
sinistra) e piu' piccole quando salgono; due toni, il mezzo piu' scuro e il contorno piu' chiaro (docs/ambienti.md).
Il giro dura 48 fotogrammi e ricomincia senza salti.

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
import scene_pianure as sp         # noqa: E402
import tavolozza as _tav           # noqa: E402

PIETRA = sassi.PIETRA
TERRA = np.array(sp.TERRA)
OMBRA = np.array(_tav.tavolozze()['ombra'][0])   # il piu' scuro, per i contorni di sotto
RAMPA = np.array(on.RAMPA)
N = 48                     # fotogrammi del giro
MS = 70                    # millesimi di secondo per fotogramma
LARGO, ALTO = 112, 88      # la scena, a misura vera
PIEDE = (56, 64)           # dove il masso stava a terra
SU = 20                    # quanto e' alto in aria
LUCE = (0.20, 0.10)        # come le ombre delle zone: di quanto si sposta l'ombra per ogni pixel d'altezza


def _vicini(m):
    p = np.pad(m, 1)
    return p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]


# ---------------------------------------------------------------- il masso
def masso(rng):
    """il masso col muschio, col contorno pieno (in aria non si fonde col prato) e sotto la parte strappata da terra;
    torna l'immagine e il piede (dove toccava terra, nel disegno)"""
    n = 'masso_muschio_8'
    f, (px, py), _ = rr.pezzo(n)
    a = np.asarray(Image.open(os.path.join(rr.LIV, f)).convert('RGBA'))
    a = _tav.ricolora(a, sostituisci=rr._fatto_di(n)).astype(float)
    a = sassi.dipingi(rr.fondi(a, False), n, erba=False)
    anello = (a[..., 3] > 0) & (a[..., 3] < 255)
    a[anello, :3] = PIETRA[0]
    a[anello, 3] = 255
    h, w = a.shape[:2]
    S = a[..., 3] > 0
    fondo = np.array([np.nonzero(S[:, x])[0].max() if S[:, x].any() else -1 for x in range(w)])
    xs = np.nonzero(fondo >= 0)[0]
    x0, x1 = xs.min(), xs.max()
    cx, mezza = (x0 + x1) / 2.0, (x1 - x0) / 2.0
    # la parte di sotto: un cono a strati, piu' fondo nel mezzo, con due o tre punte
    D = 9
    giu = np.zeros(w, int)
    for x in range(x0 + 2, x1 - 1):
        t = 1 - abs(x - cx) / mezza
        giu[x] = int(round(D * t ** 1.4 + rng.uniform(-0.8, 0.8)))
    for _ in range(3):
        k = int(rng.integers(x0 + 6, x1 - 5))
        giu[k] += int(rng.integers(2, 4))
        giu[k + 1] += 1
    for x in range(1, w - 1):                          # niente colonne sole
        if giu[x] > max(giu[x - 1], giu[x + 1]) + 2:
            giu[x] = max(giu[x - 1], giu[x + 1]) + 2
    extra = int(giu.max()) + 6
    b = np.zeros((h + extra, w, 4))
    b[:h] = a
    sotto = np.zeros(b.shape[:2], bool)
    for x in range(w):
        if giu[x] > 0 and fondo[x] >= 0:
            sotto[fondo[x] + 1:fondo[x] + giu[x] + 1, x] = True
    # la roccia di sotto: tre facce che scendono verso la punta (come le facce di sopra: piatte, un colore ciascuna);
    # guarda in giu', quindi e' scura: la faccia a sinistra prende un po' di luce, quella a destra e' la piu' scura
    ys_, xs_ = np.nonzero(sotto)
    punta = xs_[ys_ == ys_.max()].mean(), ys_.max()
    tagli = [x0 + 0.36 * (x1 - x0), x0 + 0.68 * (x1 - x0)]
    Y, X = np.mgrid[0:b.shape[0], 0:w].astype(float)
    base_y = fondo[np.clip(np.rint(tagli).astype(int), 0, w - 1)]
    faccia = np.zeros(sotto.shape, int)
    for k, (tx, ty) in enumerate(zip(tagli, base_y)):
        # da che parte della linea dalla punta al taglio sulla base
        lato = (tx - punta[0]) * (Y - punta[1]) - (ty - punta[1]) * (X - punta[0])
        faccia += (lato < 0).astype(int)
    col = np.choose(np.clip(faccia, 0, 2), [2, 1, 0])
    su, gi, sx, dx = _vicini(sotto)
    b[sotto, :3] = PIETRA[col[sotto]]
    b[sotto & (~gi | ~dx) & (col > 0), :3] = OMBRA            # il contorno in basso e a destra
    b[sotto & ~gi & (col == 0), :3] = OMBRA
    b[sotto, 3] = 255
    # una crepa: dal taglio di destra giu' verso la punta, scura, col lato verso la luce chiaro
    tx, ty = tagli[1], base_y[1]
    for t in np.linspace(0.15, 0.7, 7):
        cy_ = int(round(ty + t * (punta[1] - ty))); cx_ = int(round(tx + t * (punta[0] - tx))) - 1
        if 0 <= cy_ < b.shape[0] and 0 <= cx_ < w and sotto[cy_, cx_]:
            b[cy_, cx_, :3] = OMBRA
    # la terra rimasta attaccata: una fascia sotto la base, a zolle
    for x in range(w):
        if giu[x] > 0 and fondo[x] >= 0:
            spessa = 1 + int(rng.random() < 0.6) + int(rng.random() < 0.25)
            for k in range(spessa):
                y = fondo[x] + 1 + k
                if sotto[y, x] and y < fondo[x] + giu[x]:
                    b[y, x, :3] = TERRA[1] if k == 0 else TERRA[0]
            if rng.random() < 0.3 and sotto[fondo[x] + 1, x]:
                b[fondo[x] + 1, x, :3] = TERRA[2]          # una zolla che prende luce
    # le radici che pendono
    for _ in range(4):
        x = int(rng.integers(x0 + 4, x1 - 3))
        if giu[x] <= 0:
            continue
        y = fondo[x] + giu[x] + 1
        for k in range(int(rng.integers(3, 7))):
            if y >= b.shape[0]:
                break
            b[y, x, :3] = TERRA[0] if k else TERRA[1]
            b[y, x, 3] = 255
            y += 1
            if rng.random() < 0.35:
                x += int(rng.choice([-1, 1]))
    return b, (px, py)


# ---------------------------------------------------------------- le macerie
def scheggia(rng, lungo, alto, angolo, terra=False):
    """una scheggia del masso: un ovale con due tagli dritti (le facce rotte), girato di 'angolo' e poi colorato con la
    luce da in alto a sinistra (cosi' quando gira la luce resta dov'e'): il contorno scuro, la parte in alto a sinistra
    chiara, quella in basso a destra scura; a volte sotto un po' di terra"""
    tagli = [(rng.uniform(0, 2 * np.pi), rng.uniform(0.35, 0.6)) for _ in range(2)]
    m = int(np.ceil(max(lungo, alto) / 2)) + 1
    Y, X = np.mgrid[-m:m + 1, -m:m + 1].astype(float)
    c, s_ = np.cos(angolo), np.sin(angolo)
    U, V = c * X + s_ * Y, -s_ * X + c * Y                # le coordinate della scheggia, girata
    dentro = (U / (lungo / 2)) ** 2 + (V / (alto / 2)) ** 2 <= 1
    for (t, d) in tagli:
        dentro &= U * np.cos(t) + V * np.sin(t) <= d * max(lungo, alto) / 2
    su, gi, sx, dx = _vicini(dentro)
    bordo = dentro & ~(su & gi & sx & dx)
    interno = dentro & ~bordo
    img = np.zeros(X.shape + (4,))
    ys, xs = np.nonzero(interno)
    cx, cy = (xs.mean(), ys.mean()) if len(xs) else (m, m)
    luce = -((np.arange(X.shape[1])[None, :] - cx) + (np.arange(X.shape[0])[:, None] - cy))
    liv = np.where(luce > 0.5, 4, np.where(luce > -1.5, 3, 2))
    img[interno, :3] = PIETRA[liv[interno]]
    su2, gi2, sx2, dx2 = _vicini(interno)
    img[interno & (~gi2 | ~dx2) & (liv < 4), :3] = PIETRA[1]   # il bordo in basso e a destra all'ombra
    img[bordo, :3] = PIETRA[0]
    if terra:
        img[interno & ~gi2, :3] = TERRA[1]
    img[dentro, 3] = 255
    ys, xs = np.nonzero(dentro)
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def sassolino(chiaro, mezzo, scuro, contorno, alto=4):
    """quattro per quattro (o per tre), tondo: il contorno, dentro la luce in alto a sinistra"""
    img = np.zeros((alto, 4, 4))
    img[..., :3] = contorno
    img[..., 3] = 255
    for (y, x) in ((0, 0), (0, 3), (alto - 1, 0), (alto - 1, 3)):
        img[y, x, 3] = 0
    if alto == 4:
        img[1, 1, :3], img[1, 2, :3], img[2, 1, :3], img[2, 2, :3] = chiaro, mezzo, mezzo, scuro
    else:
        img[1, 1, :3], img[1, 2, :3] = chiaro, scuro
    return img


def macerie(rng):
    """ogni maceria: i suoi disegni (le schegge girano), dov'e' a terra (x, y), quanto e' alta, di quanto sale e
    scende, il ritmo (fotogrammi: divide il giro) e la fase"""
    out = []
    posti = [(33, 62, 24, 'scheggia', 8.5, 6.0), (80, 60, 28, 'scheggia', 7.5, 5.5), (46, 72, 12, 'scheggia', 6.5, 5.0),
             (69, 70, 15, 'scheggia', 6.0, 4.5), (40, 54, 36, 'sassolino', 0, 0), (75, 52, 40, 'sassolino', 0, 0),
             (86, 68, 18, 'zolla', 0, 0), (26, 70, 16, 'zolla', 0, 0), (60, 76, 8, 'sassolino', 0, 0)]
    for (x, y, h, che, lungo, alto) in posti:
        if che == 'scheggia':
            terra = rng.random() < 0.5
            seme = int(rng.integers(1 << 30))
            disegni = [scheggia(np.random.default_rng(seme), lungo, alto, a0, terra)
                       for a0 in np.linspace(0, np.pi, 4, endpoint=False)]
        elif che == 'zolla':
            disegni = [sassolino(TERRA[2], TERRA[1], TERRA[0], OMBRA, alto=3)]
        else:
            disegni = [sassolino(PIETRA[4], PIETRA[3], PIETRA[2], PIETRA[0])]
        out.append(dict(x=x, y=y, h=h, su=int(rng.integers(2, 4)), ritmo=int(rng.choice([24, 48])),
                        fase=rng.uniform(0, 1), deriva=int(rng.integers(0, 2)), disegni=disegni,
                        giro=int(rng.choice([1, 2]))))
    return out


# ---------------------------------------------------------------- le ombre a terra
def ombra(giu, cx, cy, rx, ry):
    """un'ombra a terra a due toni: il contorno un gradino, il mezzo due (dove si sovrappongono vince la piu' scura)"""
    H, W = giu.shape
    Y, X = np.mgrid[0:H, 0:W]
    e = ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2
    m = e <= 1
    if rx >= 2.5 and ry >= 1.5:
        p = np.pad(m, 1)
        mezzo = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
        g = np.where(mezzo, 2, np.where(m, 1, 0))
    else:
        g = np.where(m, 1, 0)
    np.maximum(giu, g, out=giu)


def posa(img, spr, x0, y0):
    h, w = spr.shape[:2]
    for j in range(h):
        for i in range(w):
            y, x = y0 + j, x0 + i
            if 0 <= y < img.shape[0] and 0 <= x < img.shape[1] and spr[j, i, 3] > 0:
                al = spr[j, i, 3] / 255.0
                img[y, x] = img[y, x] * (1 - al) + spr[j, i, :3] * al


def fotogrammi(seme=7):
    rng = np.random.default_rng(seme)
    prato = on.prato_rifatto('pasto', 800)[300:300 + ALTO, 880:880 + LARGO]
    kp = on._indici(prato)
    roccia, (px, py) = masso(rng)
    pezzi = macerie(rng)
    rw = roccia.shape[1]
    briciole = [(int(rng.integers(PIEDE[0] - 6, PIEDE[0] + 7)), int(rng.integers(0, N))) for _ in range(3)]
    frames = []
    for f in range(N):
        giu = np.zeros((ALTO, LARGO), int)
        # il masso: sale e scende piano (un giro intero), l'ombra piu' piccola quando e' su
        dz = int(np.floor(2.5 * np.sin(2 * np.pi * f / N) + 0.5))
        h = SU + dz
        scala = 1 - 0.035 * dz
        ombra(giu, PIEDE[0] + h * LUCE[0] + 1, PIEDE[1] + h * LUCE[1] - 1, 0.72 * rw / 2 * scala, 0.24 * rw / 2 * scala)
        stato = []
        for p in pezzi:
            t = 2 * np.pi * (f / p['ritmo'] + p['fase'])
            hz = p['h'] + int(np.floor(p['su'] * np.sin(t) + 0.5))
            dxp = int(np.floor(p['deriva'] * np.sin(2 * np.pi * f / N + p['fase'] * 6) + 0.5))
            d = p['disegni'][(f * p['giro'] * len(p['disegni']) // N) % len(p['disegni'])]
            r = max(1.0, d.shape[1] / 2.0 * (1 - 0.01 * hz))
            ombra(giu, p['x'] + dxp + hz * LUCE[0], p['y'] + hz * LUCE[1], r, max(0.8, r * 0.45))
            stato.append((p['y'], p['x'] + dxp, hz, d))
        img = RAMPA[np.clip(kp - giu, 0, 4)].astype(float)
        # le briciole di terra che cadono dal fondo del masso (otto fotogrammi, poi spariscono nell'erba)
        dietro = [s for s in stato if s[0] < PIEDE[1]]
        davanti = [s for s in stato if s[0] >= PIEDE[1]]
        for (yg, x, hz, d) in sorted(dietro):
            posa(img, d, x - d.shape[1] // 2, yg - hz - d.shape[0] + 1)
        posa(img, roccia, PIEDE[0] - px, PIEDE[1] - h - py)
        for (bx, b0) in briciole:
            k = (f - b0) % N
            if k < 10:
                y = PIEDE[1] - h - py + roccia.shape[0] - 6 + k * 2
                if 0 <= y < ALTO:
                    img[y, bx] = TERRA[1]
        for (yg, x, hz, d) in sorted(davanti):
            posa(img, d, x - d.shape[1] // 2, yg - hz - d.shape[0] + 1)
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
