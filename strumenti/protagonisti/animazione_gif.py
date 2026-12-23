# Un'animazione di Bru da una GIF ingrandita (dicembre 2026: "ecco le altre animazioni da implementare per i personaggi
# quando restano troppo tempo fermi"): la riporta a 1:1 cosi' com'e' (il lato dei blocchi dalle corse di colore, ogni
# blocco controllato uniforme, il centro di ogni blocco), pixel pieni o vuoti.
#
#   /usr/bin/python3 -I strumenti/protagonisti/animazione_gif.py GIF NOME
#
# Scrive art/livelli/pezzi/personaggi/NOME.png (i fotogrammi in fila) e NOME.json (quanti, misura, la durata di ogni
# fotogramma in ms, il piede: il mezzo delle suole, la riga piu' bassa di tutti i fotogrammi). La GIF non e' nel
# repository: e' di Bru.
import json
import os
import sys

import numpy as np
from PIL import Image, ImageSequence

QUI = os.path.dirname(os.path.abspath(__file__))
PERS = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')


def blocco(fr):
    """il lato dei blocchi: il massimo comun divisore delle corse di colore uguale, su tutti i fotogrammi"""
    pos = []
    for a in fr:
        r = a.astype(int)
        for ax in (0, 1):
            d = np.abs(np.diff(r, axis=ax)).sum(-1) > 0
            pos.append(np.nonzero(d.any(1 - ax))[0] + 1)
    return int(np.gcd.reduce(np.concatenate(pos + [[fr[0].shape[0], fr[0].shape[1]]])))


def main():
    g = Image.open(sys.argv[1])
    nome = sys.argv[2]
    fr, tempi = [], []
    for f in ImageSequence.Iterator(g):
        fr.append(np.asarray(f.convert('RGBA')))
        tempi.append(int(f.info.get('duration') or g.info.get('duration') or 100))
    k = blocco(fr)
    H, W = fr[0].shape[:2]
    assert H % k == 0 and W % k == 0, (H, W, k)
    out = []
    for f in fr:
        b = f.reshape(H // k, k, W // k, k, 4)
        assert (b == b[:, :1, :, :1]).all(), 'blocchi non uniformi'
        n = f[k // 2::k, k // 2::k].copy()
        n[n[..., 3] < 128] = 0
        n[n[..., 3] >= 128, 3] = 255
        out.append(n)
    fh, fw = out[0].shape[:2]
    Image.fromarray(np.concatenate(out, 1)).save(os.path.join(PERS, nome + '.png'))
    # il piede: la riga piu' bassa di tutti i fotogrammi, e il mezzo delle suole (le ultime quattro righe) la' dove
    # i piedi toccano terra (la mediana dei fotogrammi)
    basso = max(int(np.nonzero(o[..., 3].any(1))[0].max()) for o in out)
    mezzi = []
    for o in out:
        a = o[..., 3] > 0
        b = int(np.nonzero(a.any(1))[0].max())
        xs = np.nonzero(a[b - 3:b + 1].any(0))[0]
        mezzi.append((xs.min() + xs.max()) / 2)
    piede = [int(round(float(np.median(mezzi)))), basso]
    cols = np.unique(np.concatenate([o[o[..., 3] > 0][:, :3] for o in out]), axis=0)
    dati = {'_nota': 'Scritto da strumenti/protagonisti/animazione_gif.py dalla GIF di Bru.', 'file': nome + '.png',
            'n': len(out), 'fw': fw, 'fh': fh, 'tempi': tempi, 'piede': piede}
    with open(os.path.join(PERS, nome + '.json'), 'w') as f:
        json.dump(dati, f)
    print(nome, 'blocco', k, 'fotogrammi', len(out), fw, 'x', fh, 'colori', len(cols), 'durata', sum(tempi), 'ms',
          'tempi', sorted(set(tempi)), 'piede', piede)


if __name__ == '__main__':
    main()
