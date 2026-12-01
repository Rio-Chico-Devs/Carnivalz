# gli ultimi ritocchi ai pezzi ricolorati:
# - la frangia: fuori dal contorno scuro degli arbusti, le celle chiare del giro esterno (al piu' 2 di profondita') vanno
#   via (sono la sfocatura fra il contorno e il prato);
# - i tagli del bordo dell'immagine (gli arbusti della colonna di sinistra, la chioma a destra): dove il pezzo finisce
#   con un tratto dritto, il contorno esce un poco in fuori, tondo, e le foglie lo seguono (copiate da quelle accanto,
#   a specchio)
#   python3 -I completa.py cartella_pulita cartella_livello cartella_uscita
import os
import sys

import numpy as np
from PIL import Image

pul, liv, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
L = np.array([0.299, 0.587, 0.114])


def frangia(a, s):
    """a: rgba del livello, s: rgba coi colori veri"""
    a, s = a.copy(), s.copy()
    for _ in range(2):
        op = a[..., 3] > 0
        p = np.pad(op, 1)
        bordo = op & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
        luce = s[..., :3].astype(float) @ L
        # chiaro, e con un vicino scuro (il contorno) verso l'interno
        ps = np.pad(np.where(op, luce, 999), 1, constant_values=999)
        vic_scuro = np.min(np.stack([ps[:-2, 1:-1], ps[2:, 1:-1], ps[1:-1, :-2], ps[1:-1, 2:]]), 0) < 40
        via = bordo & (luce > 55) & vic_scuro
        a[via, 3] = 0
        s[via, 3] = 0
    return a, s


def tratti(op, lato):
    """le righe dove il pezzo tocca il suo bordo sinistro ('sx') o destro ('dx') con un tratto dritto di almeno 6"""
    ys, xs = np.nonzero(op)
    x = xs.min() if lato == 'sx' else xs.max()
    righe = [y for y in range(op.shape[0]) if op[y, x]]
    gruppi, cur = [], []
    for y in righe:
        if cur and y != cur[-1] + 1:
            gruppi.append(cur); cur = []
        cur.append(y)
    if cur:
        gruppi.append(cur)
    return x, [g for g in gruppi if len(g) >= 6]


def gonfia(a, s, lato):
    op = a[..., 3] > 0
    x, gruppi = tratti(op, lato)
    if not gruppi:
        return a, s
    A = 2 if max(len(g) for g in gruppi) >= 14 else 1
    pad = ((0, 0), (A, 0), (0, 0)) if lato == 'sx' else ((0, 0), (0, A), (0, 0))
    a2, s2 = np.pad(a, pad), np.pad(s, pad)
    x2 = x + A if lato == 'sx' else x
    verso = -1 if lato == 'sx' else 1
    for g in gruppi:
        n = len(g)
        for k, y in enumerate(g):
            t = (k + 0.5) / n
            e = int(round(A * np.sin(np.pi * t) + (0.5 if (k // 3) % 2 == 0 and 0.15 < t < 0.85 else -0.2)))
            e = max(0, min(A, e))
            if e == 0:
                continue
            riga_a, riga_s = a2[y].copy(), s2[y].copy()
            # il contorno va in fuori di e; al suo posto le foglie accanto, a specchio
            a2[y, x2 + verso * e] = riga_a[x2]
            s2[y, x2 + verso * e] = riga_s[x2]
            for j in range(e):
                src = x2 - verso * (j + 1)
                dst = x2 + verso * (e - 1 - j)
                a2[y, dst] = riga_a[src]
                s2[y, dst] = riga_s[src]
    return a2, s2


for i in range(10):
    a = np.asarray(Image.open('%s/pezzo_%d_livello.png' % (liv, i)).convert('RGBA'))
    s = np.asarray(Image.open('%s/pezzo_%d_pulito.png' % (pul, i)).convert('RGBA'))
    if i < 9:
        a, s = frangia(a, s)
    if i in (0, 3, 6):
        a, s = gonfia(a, s, 'sx')
    if i == 9:
        a, s = gonfia(a, s, 'dx')
    # il taglio: niente righe o colonne vuote attorno
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    s = s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(a).save('%s/pezzo_%d.png' % (out, i))
    Image.fromarray(s).save('%s/pezzo_%d_veri.png' % (out, i))
    print(i, a.shape[1], 'x', a.shape[0])
