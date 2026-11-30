"""I pezzi dello standard fatti coi pezzi dello standard (cosi' hanno le stesse foglie e lo stesso legno):
- il cespuglio fitto: la chioma della quercia, bassa per terra e piu' scura (e' il cespuglio diverso dagli altri, che
  nasconde la grotta);
- il grande albero: un tronco largo con le radici e due rami, disegnato coi colori del legno, e sopra una cupola di
  chiome della quercia, messe una sull'altra dal fondo in avanti (fra una chioma e l'altra si vedono i rami);
- il tronco caduto e il ceppo della scena di prima, coi colori del legno nuovo.
uso: pezzi_standard.py   (scrive in art/livelli/pezzi/standard/)
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import standard as st     # noqa: E402

STD = os.path.join(st.LIV, 'pezzi', 'standard')
FOGLIE = [(20, 38, 40), (30, 66, 58), (44, 98, 68), (70, 134, 76), (112, 170, 88), (166, 207, 114)]
LEGNO = st.LEGNO
CONTORNO = (47, 41, 67)


def salva(nome, a, piede):
    Image.fromarray(a).save(os.path.join(STD, nome + '.png'))
    with open(os.path.join(STD, nome + '.json'), 'w') as f:
        json.dump({'piede': [int(piede[0]), int(piede[1])]}, f)
    print(nome, a.shape[1], 'x', a.shape[0], 'piede', piede)


def chioma(legno_in=None):
    """la chioma della quercia senza il tronco: dove c'era il legno, trasparente (o il colore 'legno_in')"""
    a = st.carica('pezzi/standard/albero_grande.png')
    a = a[:96].copy()
    rgb = a[..., :3]
    legno = np.zeros(a.shape[:2], bool)
    for c in LEGNO:
        legno |= np.all(rgb == np.array(c), axis=-1)
    if legno_in is None:
        a[legno, 3] = 0
    else:
        a[legno, :3] = legno_in
    # il contorno di nuovo sull'orlo
    op = a[..., 3] > 0
    a[st.bordo_di(op), :3] = FOGLIE[0]
    a[~op] = 0
    return a


def cespuglio_fitto():
    a = chioma(legno_in=FOGLIE[1])
    op = a[..., 3] > 0
    ys = np.nonzero(op.any(1))[0]
    a = a[ys.min():ys.max() + 1]
    op = a[..., 3] > 0
    b = a.copy()
    b[..., :3] = st.scurisci(a[..., :3], np.where(op, 0.5, 0.0))
    b[~op] = 0
    salva('cespuglio_fitto', b, (b.shape[1] // 2, b.shape[0] - 1))


def albero_gigante():
    W, H = 400, 350
    fx, fy = 200, H - 4
    tela = np.zeros((H, W, 4), np.uint8)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    rng = np.random.default_rng(4)
    # il tronco: largo 66 in basso, 50 in alto (dove entra nella chioma), le radici che si allargano in fondo
    forma = np.zeros((H, W), bool)
    centro = np.zeros((H, W))
    larga = np.zeros((H, W))
    for y in range(150, H):
        t = (y - 150) / (H - 150)
        c = fx + 6 * np.sin(t * 2.5)
        w = 50 + 16 * t
        if y > H - 40:                                  # le radici
            k = (y - (H - 40)) / 40.0
            w += 70 * k ** 1.6 * (1 + 0.25 * np.sin(xx[y] / 9.0))
        forma[y] |= np.abs(xx[y] - c) <= w / 2
        centro[y] = c
        larga[y] = w
    # i rami: due, verso in alto a sinistra e a destra
    for (x1, y1, w0) in ((118, 120, 24), (290, 112, 22), (205, 70, 18)):
        for t in np.linspace(0, 1, 140):
            x = fx + (x1 - fx) * t + 10 * np.sin(t * 3)
            y = 250 + (y1 - 250) * t
            w = w0 * (1 - 0.45 * t)
            m = (xx - x) ** 2 + (yy - y) ** 2 <= (w / 2) ** 2
            forma |= m
            nuovo = m & (larga == 0)
            centro[nuovo] = x
            larga[nuovo] = w
    # la luce da sinistra: chiaro a sinistra, scuro a destra, le venature scure in verticale
    u = np.where(larga > 0, (xx - centro) / np.maximum(larga, 1), 0)
    k = np.where(u < -0.32, 4, np.where(u < -0.08, 3, np.where(u < 0.22, 2, 1)))
    ven = (st.aq.rumore(H, W, 3, 7, 22) > 0.62) & (u > -0.3)
    k = np.where(ven, np.maximum(1, k - 1), k)
    k = np.where(u < -0.42, 5, k)
    tela[forma, :3] = np.array(LEGNO, np.uint8)[k[forma]]
    tela[forma, 3] = 255
    tela[st.bordo_di(forma), :3] = LEGNO[0]
    # la cupola di chiome: dal fondo (in alto) in avanti (in basso); qualche chioma tagliata a meta', perche' non
    # sembrino tutte uguali
    c = chioma()
    ch, cw = c.shape[:2]
    posti = [(120, 0), (34, 34), (206, 30), (0, 92), (120, 66), (240, 92), (60, 128), (180, 130), (122, 146)]
    im = Image.fromarray(tela)
    for (x, y) in posti:
        im.alpha_composite(Image.fromarray(c), (x, y))
    a = np.asarray(im).copy()
    salva('albero_gigante', a, (fx, fy))


def ricolora_legno(nome_vecchio, nome):
    """un pezzo di legno della scena di prima coi colori del legno nuovo: ogni colore va al gradino con la stessa luce
    (in ordine), il piu' scuro al contorno"""
    a = st.carica('pezzi/pianure/' + nome_vecchio + '.png')
    with open(os.path.join(st.LIV, 'pezzi', 'pianure', nome_vecchio + '.json')) as f:
        piede = json.load(f)['piede']
    op = a[..., 3] > 0
    cols = np.unique(a[op][:, :3], axis=0)
    luce = cols @ np.array([0.299, 0.587, 0.114])
    ordine = np.argsort(luce)
    b = a.copy()
    n = len(cols)
    for r, i in enumerate(ordine):
        g = int(round(r / max(1, n - 1) * (len(LEGNO) - 1)))
        m = op & np.all(a[..., :3] == cols[i], axis=-1)
        b[m, :3] = LEGNO[g]
    b[st.bordo_di(op), :3] = LEGNO[0]
    salva(nome, b, piede)


if __name__ == '__main__':
    cespuglio_fitto()
    albero_gigante()
    ricolora_legno('tronco_caduto', 'tronco_caduto')
    ricolora_legno('ceppo_1', 'ceppo')
