"""Il piano del pannello sotto l'entrata della palude (il cratere) da dare a Gemini: cosa c'e' e dove, inquadrato alla
misura giusta (672x378 pixel di gioco, ingranditi 4x). La strada entra in alto in mezzo, dove finisce il sentiero
dell'entrata, ed esce in basso a sinistra.   /usr/bin/python3 -I strumenti/livelli/piano_cratere.py USCITA.png"""
import os
import sys

import numpy as np
from PIL import Image

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'livelli')
W, H = 672, 378
m = np.asarray(Image.open(os.path.join(ART, 'masso.png')).convert('RGB'))
prato = m[90:90 + H, :462]
q = np.concatenate([prato, prato[:, ::-1]], 1)[:, :W].copy()                 # il prato, specchiato
t = np.arange(H) / H
xs = np.round(336 - 150 * t * t * (3 - 2 * t)).astype(int)                   # la strada, da in mezzo verso sinistra
for y in range(H):
    q[y, xs[y] - 40:xs[y] + 40] = m[(y + 100) % 700, 465:545]
c = m[150:480, 640:1128].astype(int)                                         # la terra e il cratere, senza l'erba
fuori = ~((c[..., 1] > c[..., 0] + 12) & (c[..., 1] > c[..., 2] + 25))
x0, y0 = 238, 34
h, w = min(c.shape[0], H - y0), min(c.shape[1], W - x0)
q[y0:y0 + h, x0:x0 + w][fuori[:h, :w]] = c[:h, :w][fuori[:h, :w]]
im = Image.fromarray(q).convert('RGBA')
P = 'pezzi/piante138/'
for f, x, y, px, py in sorted([
        ('pezzi/pianure/meteora_bru.png', 883 - 640 + x0, 290 - 150 + y0, None, None),
        (P + 'albero_alto_138.png', 646, 74, 104, 225), (P + 'albero_alto_138_specchio.png', 70, 66, 92, 225),
        (P + 'albero_alto_138.png', 40, 330, 104, 225), (P + 'albero_alto_138.png', 652, 392, 104, 225),
        (P + 'cespuglio_138_7.png', 176, 120, 30, 48), (P + 'cespuglio_138_6.png', 452, 372, 38, 55),
        (P + 'cespuglio_138_4.png', 508, 48, 32, 44)], key=lambda v: v[2]):
    g = Image.open(os.path.join(ART, f)).convert('RGBA')
    px, py = (g.width // 2, g.height - 1) if px is None else (px, py)
    s = Image.new('RGBA', im.size); s.paste(g, (x - px, y - py)); im.alpha_composite(s)
im.convert('RGB').resize((W * 4, H * 4), Image.NEAREST).save(sys.argv[1], optimize=True)
