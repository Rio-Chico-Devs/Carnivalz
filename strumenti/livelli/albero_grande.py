"""Il grande albero della scena dell'albero, rifatto con la grafica degli altri alberi (Bru: "bisogna usare la grafica dei
nostri altri alberi, l'entrata semplicemente e' nascosta dal fogliame della cima dell'albero... fare in modo che la
chioma dell'albero nasconda completamente l'entrata alla grotta, i 3/4 superiori dell'albero sono attraversabili").

L'albero e' quello ricalcato dal disegno 138 di Bru (pezzi/piante138/albero_alto_138.png), fatto grande: la chioma sono
tre chiome del 138, due dietro (a sinistra e a destra) e una davanti, tutte dritte (la luce resta da in alto a
sinistra); sotto quella davanti il tronco del 138 col suo posto, le liane e i fiori. Largo 317, alto 276.

Nella scena sta davanti alla parete con la bocca della grotta, piu' in basso del vecchio quanto basta perche' la chioma
copra tutta la bocca e Lei quando ci entra (il rettangolo COPRE: la bocca, x 857-887, larga quanto Lei e alta fino alla
sua testa): il piede e' il piu' in alto (e a sinistra, lontano dalla cascatella) dove la chioma lo copre tutto. Lei ci
passa dietro: i passi sono
chiusi solo al piede, un ovale come quello degli altri alberi; quelli del vecchio piede si aprono. Chi ha il piede piu'
in alto del suo e' dietro, e la chioma lo copre. I coniglietti fra le radici scendono con lui (davanti al piede).
L'ombra la fa ombre_cose.py come per gli altri alberi.

  python3 strumenti/livelli/albero_grande.py
      scrive pezzi/piante138/albero_alto_grande_138.png (e .json), lo mette nella zona dell'albero (pezzi, passi) al
      posto di pezzi/pianure/albero_alto_gigante.png e rifa' le ombre della zona (ombre_cose.py, dalla mappa del commit
      b1fddd1 come le altre ombre). Si puo' rifare.
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LIV = os.path.join(REPO, 'art', 'livelli')
PIANTE = os.path.join(LIV, 'pezzi', 'piante138')
NOME = 'albero_alto_grande_138'
VECCHIO = 'pezzi/pianure/albero_alto_gigante.png'
NUOVO = 'pezzi/piante138/%s.png' % NOME
# le tre chiome (C) e il tronco (T) del 138: x, y dell'angolo nel disegno, dal fondo al davanti
SCHEMA = [('C', 0, 6), ('C', 120, 0), ('T', 60, 50), ('C', 60, 50)]
COPRE = (728, 205, 794, 306)            # x0, y0, x1, y1 (esclusi) che la chioma deve coprire tutto (la grotta e' a
CERCA = (648, 808)                      # ponente di 112 pixel, lago_albero.SPOSTO); dove puo' stare il piede in x
SOTTO = (18, 6)                         # l'ovale dei passi chiusi al piede (come gli altri alberi del 138)
CONIGLI = ('pezzi/pianure/coniglio_1.png', 'pezzi/pianure/coniglio_2.png')
OMBRE_DA = 'b1fddd1'


def parti():
    """l'albero del 138 diviso: la chioma (il verde attaccato alla massa in alto, fino alla riga 101) e il resto
    (il tronco, le radici, le liane e i fiori)"""
    A = np.asarray(Image.open(os.path.join(PIANTE, 'albero_alto_138.png')).convert('RGBA'))
    H, W = A.shape[:2]
    op = A[..., 3] > 0
    legno = op & (A[..., 0].astype(int) > A[..., 1].astype(int))
    verde = op & ~legno
    chioma = np.zeros((H, W), bool)
    pila = [(5, x) for x in range(W) if verde[5, x]]
    for y, x in pila:
        chioma[y, x] = True
    while pila:
        y, x = pila.pop()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy <= 101 and 0 <= xx < W and verde[yy, xx] and not chioma[yy, xx]:
                    chioma[yy, xx] = True
                    pila.append((yy, xx))
    C = A.copy()
    C[~chioma] = 0
    T = A.copy()
    T[chioma] = 0
    return {'C': C, 'T': T}


def albero():
    """il grande albero (RGBA) e il suo piede nel disegno: il mezzo del tronco poco sopra le radici, la riga di fondo"""
    P = parti()
    H, W = P['C'].shape[:2]
    X = max(x for _, x, _ in SCHEMA) + W
    Y = max(y for _, _, y in SCHEMA) + H
    a = np.zeros((Y, X, 4), np.uint8)
    for k, x, y in SCHEMA:
        m = P[k][..., 3] > 0
        a[y:y + H, x:x + W][m] = P[k][m]
    ys, xs = np.nonzero(a[..., 3] > 0)
    a = a[:ys.max() + 1, xs.min():xs.max() + 1]
    op = a[..., 3] > 0
    legno = op & (a[..., 0].astype(int) > a[..., 1].astype(int))
    fondo = int(np.nonzero(legno.any(1))[0].max())
    px = int(round(np.nonzero(legno[fondo - 14])[0].mean()))
    return a, (px, fondo)


def piede_nella_scena(a, piede):
    """il piede piu' in alto dove la chioma copre tutto COPRE; fra le x buone la piu' a sinistra (la chioma lascia
    libera la cascatella)"""
    x0, y0, x1, y1 = COPRE
    op = a[..., 3] > 0
    for fy in range(y1, y1 + 300):
        buone = []
        for fx in range(*CERCA):
            ox, oy = fx - piede[0], fy - piede[1]
            if y0 - oy >= 0 and x0 - ox >= 0 and y1 - oy <= op.shape[0] and x1 - ox <= op.shape[1] and \
                    op[y0 - oy:y1 - oy, x0 - ox:x1 - ox].all():
                buone.append(fx)
        if buone:
            return buone[0], fy
    raise SystemExit('la chioma non copre la bocca')


def _scrivi(percorso, dati):
    with open(percorso, 'w', encoding='utf-8') as f:
        json.dump(dati, f, indent=1, ensure_ascii=False)
        f.write('\n')


def metti(fx, fy, piede):
    pianta = json.load(open(os.path.join(LIV, 'albero.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pianta['pezzi'])
    pj = json.load(open(fp, encoding='utf-8'))
    vecchio = None
    for p in pj['pezzi']:
        if p[0] in (VECCHIO, NUOVO):
            vecchio = (p[1], p[2]) if p[0] == VECCHIO else vecchio
            p[0], p[1], p[2], p[3], p[4] = NUOVO, fx, fy, piede[0], piede[1]
    # i coniglietti fra le radici: davanti al piede nuovo (scendono insieme, il primo 8 righe sotto il piede)
    base = min(q[2] for q in pj['pezzi'] if q[0] in CONIGLI)
    if base <= fy + 8:
        for p in pj['pezzi']:
            if p[0] in CONIGLI:
                p[2] = fy + 8 + (p[2] - base)
    _scrivi(fp, pj)
    # i passi: aperti dove stava il piede vecchio (il blocco attaccato), chiusi all'ovale del piede nuovo
    fpa = os.path.join(LIV, pianta['passi'])
    a = np.asarray(Image.open(fpa).convert('RGBA')).copy()
    libero = a[..., 3] > 0
    aperti = 0
    if vecchio is not None:
        vx, vy = vecchio
        sy, sx = next((vy - d, vx) for d in range(0, 12) if not libero[vy - d, vx])
        blocco = np.zeros_like(libero)
        pila = [(sy, sx)]
        blocco[sy, sx] = True
        while pila:
            y, x = pila.pop()
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < a.shape[0] and 0 <= xx < a.shape[1] and not libero[yy, xx] and not blocco[yy, xx]:
                    blocco[yy, xx] = True
                    pila.append((yy, xx))
        assert blocco.sum() < 2000, 'il blocco del piede vecchio tocca altro'
        a[blocco] = 255
        aperti = int(blocco.sum())
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    chiusi = ((X - fx) / SOTTO[0]) ** 2 + ((Y - fy) / SOTTO[1]) ** 2 <= 1
    a[chiusi] = 0
    Image.fromarray(a, 'RGBA').save(fpa)
    print('albero: piede', (fx, fy), '- passi aperti', aperti, 'chiusi', int(chiusi.sum()))


if __name__ == '__main__':
    a, piede = albero()
    Image.fromarray(a, 'RGBA').save(os.path.join(PIANTE, NOME + '.png'))
    with open(os.path.join(PIANTE, NOME + '.json'), 'w') as f:
        json.dump({'piede': list(piede), 'misura': [int(a.shape[1]), int(a.shape[0])]}, f)
    fx, fy = piede_nella_scena(a, piede)
    metti(fx, fy, piede)
    import ombre_cose as oc
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/albero.png' % OMBRE_DA], capture_output=True,
                       check=True)
    with open(os.path.join(LIV, 'albero.png'), 'wb') as f:
        f.write(r.stdout)
    oc.rifai('albero')
