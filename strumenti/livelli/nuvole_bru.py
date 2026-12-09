"""Le forme delle nuvole dall'immagine 150 di Bru ("le nuvole vanno migliorate ... mi piacerebbe le ombre fossero
simili"): quattro cumuli con la cupola grande, le gobbe sul giro e il fondo quasi piatto; dentro, i lobi con la cima
bianca e il sotto azzurro.

Una volta, dall'immagine (python3 -I strumenti/livelli/nuvole_bru.py IMMAGINE):
- via la scacchiera dello sfondo (i due grigi neutri), poi le quattro nuvole piu' grandi, piene, senza i fili e le
  punte sparse sul giro;
- dentro, la classe di ogni pixel per luminosita': 1 bianco (la cima dei lobi), 2 azzurro, 3 blu (le pieghe fra i
  lobi e il sotto); il bordo grigio sfumato dell'immagine prende la classe di dentro piu' vicina (niente contorno);
- esce terreni/nuvole_forme.png: le quattro nuvole in fila dalla piu' grande, staccate da colonne vuote, alla misura
  dell'immagine (le mette in scala luci.py).
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
TERRENI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'terreni')
LUM = np.array([0.299, 0.587, 0.114])
SOGLIE = (222, 236)          # luminosita': sotto 222 blu, fino a 236 azzurro, sopra bianco
STACCO = 3                   # colonne vuote fra una nuvola e l'altra
BORDO = 6                    # quanto e' largo il bordo grigio sfumato dell'immagine (non e' la nuvola)


def _disco(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return [(dy, dx) for dy, dx in zip(yy.ravel(), xx.ravel()) if dy * dy + dx * dx <= r * r + r]


def _sposta(a, dy, dx, riempi):
    o = np.full_like(a, riempi)
    h, w = a.shape
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    o[yd, xd] = a[ys, xs]
    return o


def allarga(m, r):
    o = np.zeros_like(m)
    for dy, dx in _disco(r):
        o |= _sposta(m, dy, dx, False)
    return o


def stringi(m, r):
    o = np.ones_like(m)
    for dy, dx in _disco(r):
        o &= _sposta(m, dy, dx, False)
    return o


def _etichette(m):
    h, w = m.shape
    lab = np.zeros((h, w), int)
    n = 0
    for y0, x0 in zip(*np.nonzero(m)):
        if lab[y0, x0]:
            continue
        n += 1
        lab[y0, x0] = n
        q = deque([(y0, x0)])
        while q:
            y, x = q.popleft()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    q.append((yy, xx))
    return lab, n


def _piena(m):
    # dentro e' tutto quello che lo sfondo raggiungibile dal bordo non tocca
    lab, n = _etichette(~m)
    bordo = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    return m | ((lab > 0) & ~np.isin(lab, list(bordo)))


def _moda(c, dove, giri=1):
    # ogni pixel di dove prende la classe piu' frequente fra i 3x3 attorno (solo le classi 1..3)
    for _ in range(giri):
        conti = np.stack([sum(_sposta((c == v).astype(int), dy, dx, 0) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
                          for v in (1, 2, 3)])
        c = np.where(dove, conti.argmax(0) + 1, 0)
    return c


def forme(fp):
    a = np.asarray(Image.open(fp).convert('RGB')).astype(float)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    lum = a @ LUM
    neutro = (np.abs(R - G) < 7) & (np.abs(G - B) < 7)
    fondo = neutro & ((np.abs(lum - 252) < 6) | (np.abs(lum - 212) < 6))
    m = _piena(allarga(stringi(~fondo, 1), 1))
    lab, n = _etichette(m)
    sz = np.bincount(lab.ravel())
    sz[0] = 0
    nuvole = []
    for k in np.argsort(-sz)[:4]:
        mk = allarga(stringi(lab == k, 2), 2)                    # via i fili e le punte sparse sul giro
        l2, n2 = _etichette(mk)                                   # e i pezzetti staccati
        mk = _piena(l2 == np.bincount(l2.ravel())[1:].argmax() + 1)
        dentro = stringi(mk, BORDO)                               # senza il bordo grigio sfumato
        c = np.where(dentro, 3 - np.digitize(lum, SOGLIE), 0)    # 1 bianco, 2 azzurro, 3 blu
        # il bordo prende la classe di dentro piu' vicina, un giro alla volta
        while (mk & (c == 0)).any():
            conti = np.stack([sum(_sposta((c == v).astype(int), dy, dx, 0) for dy, dx in _disco(1))
                              for v in (1, 2, 3)])
            nuovo = mk & (c == 0) & (conti.sum(0) > 0)
            if not nuovo.any():
                break
            c = np.where(nuovo, conti.argmax(0) + 1, c)
        c = _moda(c, mk, 2)
        ys, xs = np.nonzero(mk)
        nuvole.append(c[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        print('nuvola', len(nuvole), 'larga', xs.max() - xs.min() + 1, 'alta', ys.max() - ys.min() + 1,
              'bianco/azzurro/blu %', [round(100 * (nuvole[-1] == v).sum() / max(1, (nuvole[-1] > 0).sum()))
                                       for v in (1, 2, 3)])
    H = max(c.shape[0] for c in nuvole)
    W = sum(c.shape[1] for c in nuvole) + STACCO * (len(nuvole) - 1)
    out = np.zeros((H, W), np.uint8)
    x = 0
    for c in nuvole:
        out[H - c.shape[0]:, x:x + c.shape[1]] = c           # tutte col fondo sulla stessa riga
        x += c.shape[1] + STACCO
    Image.fromarray(out, 'L').save(os.path.join(TERRENI, 'nuvole_forme.png'))
    print('nuvole_forme.png', out.shape)


if __name__ == '__main__':
    forme(sys.argv[1])
