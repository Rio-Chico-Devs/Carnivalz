"""La grande casa: i pupazzi di Bru per i mucchi della stanza dei peluche (31 dicembre 2026: "aggiungi queste bambole nei
mucchi"). I quattro disegni non sono nel progetto.

  /usr/bin/python3 -I strumenti/livelli/casa_pupazzi.py CARAMELLA GATTO CAGNONE ORSO [cartella_prove]

Sono pixel art di 64 x 64 quadretti, ingrandita 16 volte: ogni quadretto torna un pixel (la mediana del suo interno), quindi
restano il disegno di Bru pixel per pixel, coi pixel della misura di Lei. Si toglie il fondo scuro dal bordo in dentro e si
uniscono i toni quasi uguali lasciati dalla compressione. I colori calano di un decimo, un filo piu' caldi (POLVERE): cosi' il
piu' chiaro e' come il gatto bianco della stanza, prima spiccavano sugli altri giochi impolverati. Il gatto e' disegnato nero su nero: il suo contorno, che nel disegno
si perde nel fondo, e' rimesso di un pixel, nel bruno di quello del cagnone, come i segni dentro (occhi, naso e bocca restano
neri). Scrive pezzi/casa/pupazzi/<nome>.png; poi casa_peluche.py li mette nei mucchi (PUPAZZI)."""
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_peluche as cp    # noqa: E402

ART = os.path.join(os.path.dirname(os.path.dirname(QUI)), 'art', 'livelli')
CART = 'pezzi/casa/pupazzi/'
NOMI = ['caramellona', 'gattone', 'cagnone', 'orso_cappuccio']
N, P = 64, 16                # quadretti per lato, pixel per quadretto
BRUNO = (62, 42, 38)         # il contorno del cagnone
POLVERE = (0.89, 0.875, 0.845)
CROCE = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)


def quadretti(a):
    b = a.reshape(N, P, N, P, 3)[:, 4:12, :, 4:12].transpose(0, 2, 1, 3, 4).reshape(N, N, 64, 3)
    q = np.median(b, 2)
    assert np.abs(b - q[:, :, None]).mean() < 2, 'non e\' fatto di quadretti da 16'
    return np.rint(q).astype(np.uint8), np.median(a[:40, :40], (0, 1))


def lab(c):
    return cv2.cvtColor((np.asarray(c, np.float32).reshape(-1, 1, 3) / 255), cv2.COLOR_RGB2LAB).reshape(-1, 3)


def toni(q, m, delta):
    """i toni quasi uguali diventano uno: si uniscono i due piu' vicini finche' distano meno di delta, vince il piu' comune"""
    u, k, n = np.unique(q[m], axis=0, return_inverse=True, return_counts=True)
    k = k.reshape(-1)
    v, n, capo = lab(u).astype(float), n.astype(float), np.arange(len(u))
    vivi = list(range(len(u)))
    while len(vivi) > 1:
        w = v[vivi]
        d = np.sqrt(((w[:, None] - w[None]) ** 2).sum(-1)) + np.eye(len(vivi)) * 1e6
        i, j = np.unravel_index(d.argmin(), d.shape)
        if d[i, j] >= delta:
            break
        a, b = (vivi[i], vivi[j]) if n[vivi[i]] >= n[vivi[j]] else (vivi[j], vivi[i])
        v[a] = (v[a] * n[a] + v[b] * n[b]) / (n[a] + n[b])
        n[a] += n[b]
        capo[capo == b] = a
        vivi.remove(b)
    out = q.copy()
    ris = np.zeros_like(u)
    for a in vivi:                                                     # il colore vero piu' comune del gruppo
        g = np.nonzero(capo == a)[0]
        c = np.bincount(k, minlength=len(u))[g]
        ris[g] = np.rint(np.average(u[g], axis=0, weights=c))
    out[m] = ris[k]
    return out, len(vivi)


def da_fuori(libero):
    """quello che si raggiunge dal bordo passando per 'libero', senza le diagonali"""
    m = np.pad(libero, 1, constant_values=True).astype(np.uint8)
    n, l = cv2.connectedComponents(m, connectivity=4)
    return (l == l[0, 0])[1:-1, 1:-1]


def pupazzo(nome, a):
    q, fondo = quadretti(a)
    d = np.abs(q.astype(int) - fondo).max(-1)
    if nome != 'gattone':
        m = ~da_fuori(d < 14)
        t, n = toni(q, m, 5.0)
        return cp.pezzo(t, m), n
    chiaro = q.astype(int).max(-1) > 90
    corpo = ~da_fuori(~(cv2.morphologyEx(chiaro.astype(np.uint8), cv2.MORPH_CLOSE, CROCE) > 0))
    t, n = toni(q, corpo & chiaro, 5.0)
    segni = corpo & ~chiaro
    faccia = np.zeros((N, N), bool)
    faccia[20:31, 20:39] = True                                        # occhi, naso e bocca
    t[segni & ~faccia] = BRUNO
    t[segni & faccia] = np.rint(fondo)
    orlo = (cv2.dilate(corpo.astype(np.uint8), CROCE) > 0) & ~corpo
    t[orlo] = BRUNO
    return cp.pezzo(t, corpo | orlo), n + 2


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    prove = sys.argv[5] if len(sys.argv) > 5 else None
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    fatti = []
    for nome, f in zip(NOMI, sys.argv[1:5]):
        t, n = pupazzo(nome, np.asarray(Image.open(f).convert('RGB')).astype(np.float32))
        ys, xs = np.nonzero(t[..., 3])
        t = np.ascontiguousarray(t[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        t[..., :3] = np.rint(t[..., :3] * np.array(POLVERE))
        Image.fromarray(t).save(os.path.join(ART, CART, nome + '.png'))
        fatti.append(t)
        print(nome, t.shape[1], 'x', t.shape[0], 'toni', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    if prove:
        os.makedirs(prove, exist_ok=True)
        o = Image.new('RGBA', (sum(t.shape[1] + 6 for t in fatti) + 6, 66), (112, 76, 50, 255))
        x = 6
        for t in fatti:
            o.alpha_composite(Image.fromarray(t), (x, 62 - t.shape[0]))
            x += t.shape[1] + 6
        o.resize((o.width * 7, o.height * 7), 0).convert('RGB').save(os.path.join(prove, 'pupazzi.png'))


if __name__ == '__main__':
    main()
