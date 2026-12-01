# i pezzi ricalcati nel livello: in art/livelli/pezzi/piante138/ gli arbusti (cespuglio_138_0..8) e l'albero
# (albero_alto_138, e lo stesso a specchio), coi loro piedi; nelle zone ogni cespuglio prende uno dei tre ricalchi
# della sua misura e ogni albero (a serpente o dritto) l'albero ricalcato, dritto o a specchio, scelti dal posto
#   python3 -I metti.py cartella_pezzi_finali repo
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

fin, repo = sys.argv[1:3]
LIV = os.path.join(repo, 'art', 'livelli')
DEST = os.path.join(LIV, 'pezzi', 'piante138')
os.makedirs(DEST, exist_ok=True)


def piede(a):
    op = a[..., 3] > 0
    ys, xs = np.nonzero(op)
    fondo = ys.max()
    basso = op[max(0, fondo - 2):fondo + 1]
    bx = np.nonzero(basso.any(0))[0]
    return int(round(bx.mean())), int(fondo)


nomi = {}
for k in range(9):
    a = np.asarray(Image.open('%s/pezzo_%d.png' % (fin, k)).convert('RGBA'))
    n = 'cespuglio_138_%d' % k
    Image.fromarray(a).save(os.path.join(DEST, n + '.png'))
    nomi[n] = piede(a)
a = np.asarray(Image.open('%s/pezzo_9.png' % fin).convert('RGBA'))
# il piede dell'albero: il mezzo del tronco dove tocca terra (le righe in fondo sono le radici aperte: si guarda
# poco piu' su, dove il tronco e' una colonna sola)
op = a[..., 3] > 0
ys, xs = np.nonzero(op)
fondo = ys.max()
riga = op[fondo - 14]
segm = np.nonzero(riga)[0]
px = int(round(np.median(segm)))
for n, im in (('albero_alto_138', a), ('albero_alto_138_specchio', a[:, ::-1])):
    Image.fromarray(np.ascontiguousarray(im)).save(os.path.join(DEST, n + '.png'))
nomi['albero_alto_138'] = (px, int(fondo))
nomi['albero_alto_138_specchio'] = (a.shape[1] - 1 - px, int(fondo))
for n, p in nomi.items():
    with open(os.path.join(DEST, n + '.json'), 'w') as f:
        json.dump({'piede': list(p), 'misura': list(Image.open(os.path.join(DEST, n + '.png')).size)}, f)
print({n: p for n, p in nomi.items()})
# le zone
CLASSI = {'cespuglio_1': [6, 3, 0], 'cespuglio_2': [7, 4, 1], 'cespuglietto_1': [8, 5, 2]}
for zona in sorted(glob.glob(os.path.join(LIV, '*_pezzi.json'))):
    if os.path.basename(zona) == 'pianure_pezzi.json':
        continue
    d = json.load(open(zona, encoding='utf-8'))
    cambiati = 0
    for p in d['pezzi']:
        base = os.path.splitext(os.path.basename(p[0]))[0]
        h = (int(p[1]) * 7 + int(p[2]) * 13) % 3
        if base in nomi:                                  # gia' ricalcato: solo il piede (se il disegno e' cambiato)
            n = base
        elif base in CLASSI:
            n = 'cespuglio_138_%d' % CLASSI[base][h]
        elif base.startswith('albero_alto_') and 'gigante' not in base and '138' not in base:
            n = 'albero_alto_138' + ('_specchio' if (int(p[1]) // 7 + int(p[2]) // 5) % 2 else '')
        else:
            continue
        p[0] = 'pezzi/piante138/%s.png' % n
        p[3], p[4] = nomi[n]
        cambiati += 1
    if cambiati:
        with open(zona, 'w', encoding='utf-8') as f:
            json.dump(d, f, indent=1, ensure_ascii=False)
            f.write('\n')
    print(os.path.basename(zona), 'pezzi cambiati:', cambiati)
