# i pezzi dell'immagine 138 come etichette per pixel: 0 sfondo, 1..10 i pezzi (le componenti grandi, unite a 2 px
# come in pezzi.py); i frammenti piccoli (foglie e liane staccate) vanno al pezzo che raggiungono per primo
# allargandosi (fino a 14 px)
import json
import sys
from collections import deque

import numpy as np
from PIL import Image
src, pj, out = sys.argv[1:4]
a = np.asarray(Image.open(src).convert('RGB')).astype(int)
H, W = a.shape[:2]
m = np.abs(a - np.array([94, 150, 72])).sum(-1) > 45
lab = np.zeros((H, W), int)
comps = []
for y in range(H):
    for x in range(W):
        if m[y, x] and not lab[y, x]:
            k = len(comps) + 1
            q = deque([(y, x)]); lab[y, x] = k; pts = []
            while q:
                cy, cx = q.popleft(); pts.append((cy, cx))
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not lab[ny, nx]:
                            lab[ny, nx] = k; q.append((ny, nx))
            ys = [p[0] for p in pts]; xs = [p[1] for p in pts]
            comps.append(dict(k=k, n=len(pts), x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys)))
pezzi = json.load(open(pj))
finale = np.zeros((H, W), int)
for c in comps:
    for i, p in enumerate(pezzi):
        if (c['x0'], c['y0'], c['x1'], c['y1']) == (p['x0'], p['y0'], p['x1'], p['y1']):
            finale[lab == c['k']] = i + 1
# i frammenti: chi li raggiunge prima allargandosi
piccoli = [c for c in comps if c['n'] <= 400]
cresce = finale.copy()
for passo in range(14):
    p = np.pad(cresce, 1)
    vic = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    nuovo = (cresce == 0) & (vic.max(0) > 0)
    cresce = np.where(nuovo, vic.max(0), cresce)
for c in piccoli:
    sel = lab == c['k']
    v = cresce[sel]
    v = v[v > 0]
    if len(v):
        finale[sel] = np.bincount(v).argmax()
# le foglie al sole quasi del verde del prato (piu' vicine di 45, ma non dello stesso verde): ogni pezzo si allarga
# dentro i pixel che dal prato distano piu' di 22
m22 = np.abs(a - np.array([94, 150, 72])).sum(-1) > 22
for _ in range(60):
    p = np.pad(finale, 1)
    vic = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
    nuovo = (finale == 0) & m22 & (vic.max(0) > 0)
    if not nuovo.any():
        break
    finale = np.where(nuovo, vic.max(0), finale)
np.save(out, finale)
for i, p in enumerate(pezzi):
    print(i, 'pixel', int((finale == i + 1).sum()), 'di', p['n'])
print('frammenti', len(piccoli), 'pixel', sum(c['n'] for c in piccoli), 'assegnati', int(((finale > 0) & (lab > 0)).sum() - sum(p['n'] for p in pezzi)))
