"""Dopo editor_pixel.py --importa: i ritocchi di Bru al primo fotogramma di un foglio passano agli altri fotogrammi, e
l'albero a specchio segue l'albero (Bru: "ho rifatto il primo frame del cinghiale e dei sassi, adatta gli altri frame
alla grafica proposta, anche l'albero e' stato rifatto, lo speculare deve riflettere i cambiamenti").

I fogli di prima si rifanno coi loro programmi (identici a quelli di prima dei ritocchi: controllato); ogni pixel che
Bru ha cambiato nel primo fotogramma va al pezzo che in quel punto sta sopra, e lo segue negli altri fotogrammi:
  - il cinghiale (pezzi/pasto/preda_fotogrammi.png, pasto_goblin.preda) e' fermo e scalcia nel 3 e nel 6: i pixel
    cambiati restano dove sono, tranne dove in quel fotogramma si muove una zampa;
  - i sassi volanti (pezzi/volante/volante_*_fotogrammi.png, sasso_levita) sono il masso e i sassolini che si spostano:
    il pixel cambiato si sposta col suo pezzo e si mette dove quel pezzo si vede (un pixel aggiunto fuori dai pezzi va
    col pezzo piu' vicino);
  - l'albero a specchio (piante138/albero_alto_138_specchio.png) e' l'albero ribaltato, con la luce da sinistra (specchia_luce.py);
  - preda.png, goblin.png e volante_*.png (il pezzo fermo) sono il primo fotogramma del loro foglio.
Il primo fotogramma rifatto e' identico a quello di Bru (controllato). Gli altri fotogrammi di questi fogli si rifanno:
se Bru ne ha ritoccato uno, si reimporta dopo.

  python3 strumenti/protagonisti/adatta_ritocchi.py
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(QUI, '..', 'livelli'))
import pasto_goblin as pg      # noqa: E402
import sasso_levita as sl      # noqa: E402
import sassi_volanti as sv     # noqa: E402

PEZZI = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi')


def leggi(p):
    return np.asarray(Image.open(os.path.join(PEZZI, p)).convert('RGBA'))


def scrivi(a, p):
    Image.fromarray(np.ascontiguousarray(a, np.uint8), 'RGBA').save(os.path.join(PEZZI, p))


def cinghiale():
    vecchi = [np.clip(np.rint(a), 0, 255).astype(np.uint8) for a in pg.preda()[0]]
    w = vecchi[0].shape[1]
    primo = leggi('pasto/preda_fotogrammi.png')[:, :w]
    cambiati = (primo != vecchi[0]).any(2)
    nuovi = []
    for v in vecchi:
        fermo = ~(v != vecchi[0]).any(2)            # qui il fotogramma e' come il primo: non e' una zampa che scalcia
        out = v.copy()
        out[cambiati & fermo] = primo[cambiati & fermo]
        nuovi.append(out)
        if (cambiati & ~fermo).any():
            print('  cinghiale: %d pixel ritoccati su una zampa che scalcia (restano quelli di prima)'
                  % (cambiati & ~fermo).sum())
    assert (nuovi[0] == primo).all()
    scrivi(np.concatenate(nuovi, 1), 'pasto/preda_fotogrammi.png')
    scrivi(primo, 'pasto/preda.png')
    print('cinghiale: %d pixel ritoccati, %d fotogrammi' % (cambiati.sum(), len(nuovi)))


def _sopra(strati, H, W):
    """per ogni pixel quale strato si vede (l'ultimo disegnato), -1 nessuno"""
    top = np.full((H, W), -1, int)
    for i, (_, m, x0, y0) in enumerate(strati):
        ys, xs = np.nonzero(m)
        yy, xx = ys + y0, xs + x0
        ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
        top[yy[ok], xx[ok]] = i
    return top


def porta(vecchi, strati, primo):
    """i fotogrammi di prima coi pixel che Bru ha cambiato nel primo, ognuno attaccato al suo pezzo. strati(k): i pezzi
    del fotogramma k nell'ordine in cui si disegnano, (nome, pixel pieni, x, y dell'angolo nel fotogramma)"""
    H, W = primo.shape[:2]
    st0 = strati(0)
    top0 = _sopra(st0, H, W)
    ritocchi = []
    for fy, fx in zip(*np.nonzero((primo != vecchi[0]).any(2))):
        i, dentro = top0[fy, fx], True
        if i < 0:                                       # aggiunto fuori dai pezzi: va col piu' vicino
            dentro = False
            i = min(range(len(st0)), key=lambda j: min(
                (ys + st0[j][3] - fy) ** 2 + (xs + st0[j][2] - fx) ** 2 for ys, xs in zip(*np.nonzero(st0[j][1]))))
        n, _, x0, y0 = st0[i]
        ritocchi.append((n, fy - y0, fx - x0, primo[fy, fx], dentro))
    nuovi = []
    for k, v in enumerate(vecchi):
        st = strati(k)
        top = _sopra(st, H, W)
        dove = {n: (i, x0, y0) for i, (n, _, x0, y0) in enumerate(st)}
        out = v.copy()
        for n, sy, sx, val, dentro in ritocchi:
            i, x0, y0 = dove[n]
            fy, fx = y0 + sy, x0 + sx
            if 0 <= fy < H and 0 <= fx < W and top[fy, fx] == (i if dentro else -1):
                out[fy, fx] = val
        nuovi.append(out)
    assert (nuovi[0] == primo).all()
    return nuovi, len(ritocchi)


def sassi(v):
    pezzi = sl.moti(variante=v)
    d = sv.FASI[v]
    mx, my = sl.MARGINE

    def strati(k):                                      # come sasso_levita.disegna
        stato = sl.posti(pezzi, (k + d) % sl.N)
        masso = stato[0]
        mezzo = masso[0]['y'] + masso[0]['spr'].shape[0] / 2.0
        dietro = [s for s in stato[1:] if s[2] + s[0]['spr'].shape[0] / 2.0 < mezzo]
        davanti = [s for s in stato[1:] if s[2] + s[0]['spr'].shape[0] / 2.0 >= mezzo]
        return [(p['nome'], p['spr'][..., 3] > 0, x + mx, y + my) for (p, x, y) in dietro + [masso] + davanti]

    vecchi = [sl.fotogramma(pezzi, (k + d) % sl.N) for k in range(sl.N)]
    f = 'volante/volante_%s_fotogrammi.png' % v
    primo = leggi(f)[:, :vecchi[0].shape[1]]
    nuovi, n = porta(vecchi, strati, primo)
    scrivi(np.concatenate(nuovi, 1), f)
    scrivi(primo, 'volante/volante_%s.png' % v)
    print('sasso volante %s: %d pixel ritoccati, %d fotogrammi' % (v, n, len(nuovi)))


def main():
    cinghiale()
    g = leggi('pasto/goblin_fotogrammi.png')
    scrivi(g[:, :leggi('pasto/goblin.png').shape[1]], 'pasto/goblin.png')
    for v in sl.VARIANTI:
        sassi(v)
    import specchia_luce as spl                  # ribaltato, ma con la luce ancora da sinistra (v239)
    scrivi(spl.soli(spl.albero(leggi('piante138/albero_alto_138.png'))), 'piante138/albero_alto_138_specchio.png')
    print('albero a specchio: ribaltato, la luce da sinistra')


if __name__ == '__main__':
    main()
