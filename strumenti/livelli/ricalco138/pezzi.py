# i pezzi dell'immagine 138: tutto cio' che non e' sfondo, componenti connesse grandi, con i rettangoli
import json
import sys
import numpy as np
from PIL import Image
src, out = sys.argv[1:3]
a = np.asarray(Image.open(src).convert('RGB')).astype(int)
H, W = a.shape[:2]
fondo = np.array([94, 150, 72])
d = np.abs(a - fondo).sum(-1)
m = d > 45
# chiusura leggera per unire i pezzi (le foglie staccate dell'albero)
from collections import deque
seen = np.zeros_like(m)
comps = []
for y in range(H):
    for x in range(W):
        if m[y, x] and not seen[y, x]:
            q = deque([(y, x)]); seen[y, x] = True; pts = []
            while q:
                cy, cx = q.popleft(); pts.append((cy, cx))
                for dy in (-2, -1, 0, 1, 2):
                    for dx in (-2, -1, 0, 1, 2):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < H and 0 <= nx < W and m[ny, nx] and not seen[ny, nx]:
                            seen[ny, nx] = True; q.append((ny, nx))
            if len(pts) > 400:
                ys = [p[0] for p in pts]; xs = [p[1] for p in pts]
                comps.append(dict(x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys), n=len(pts)))
comps.sort(key=lambda c: (c['x0'] > 450, c['y0'] // 120, c['x0']))
for i, c in enumerate(comps):
    print(i, c, 'misura', c['x1'] - c['x0'] + 1, 'x', c['y1'] - c['y0'] + 1)
json.dump(comps, open(out, 'w'), indent=1, default=int)
