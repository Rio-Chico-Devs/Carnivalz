"""Le idle di Yhvina (ferma) di fronte, di spalle e verso destra e la sua levitazione di spalle (Bru, le loro strisce
76-78 e 80, con le GIF 79 e 81 a 90 ms: "implementiamo", poi "queste sono idle destra e sinistra"; la idle verso
sinistra e' la loro GIF 82, riportata a 1:1 da animazione_gif.py). Sono gia' alla scala del gioco, fotogrammi 48x91 come
la sua levitazione di fronte, e coi suoi colori: si tengono cosi' come sono. Le strisce non sono nel repo.

    /usr/bin/python3 -I strumenti/protagonisti/strisce_yhvina.py DAVANTI DIETRO LEVITA_DIETRO DESTRA

DAVANTI e DIETRO: 32 fotogrammi (di fronte, di spalle); LEVITA_DIETRO: 24 fotogrammi (fluttua di spalle, come la
levitazione di fronte); DESTRA: 32 fotogrammi rivolta a destra. Scrive in art/livelli/pezzi/personaggi/
yhvina_ferma_davanti.png, yhvina_ferma_dietro.png, yhvina_levita_dietro.png, yhvina_ferma_destra.png e stampa per
ognuna i piedi (il mezzo delle suole, la riga piu' bassa)."""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
FW, FH = 48, 91
STRISCE = [('yhvina_ferma_davanti', 32), ('yhvina_ferma_dietro', 32), ('yhvina_levita_dietro', 24),
           ('yhvina_ferma_destra', 32)]


def main(percorsi):
    attesa = np.asarray(Image.open(os.path.join(DEST, 'yhvina_attesa_fotogrammi.png')).convert('RGBA'))
    tav = set(map(tuple, attesa[attesa[..., 3] > 0][:, :3].tolist()))
    for (nome, n), p in zip(STRISCE, percorsi):
        a = np.asarray(Image.open(p).convert('RGBA')).copy()
        assert a.shape[:2] == (FH, FW * n), (nome, a.shape, 'atteso', (FH, FW * n))
        assert set(np.unique(a[..., 3]).tolist()) <= {0, 255}, (nome, 'trasparenze a meta')
        a[a[..., 3] == 0] = 0
        fuori = set(map(tuple, a[a[..., 3] > 0][:, :3].tolist())) - tav
        basso, larg = [], []
        for i in range(n):
            f = a[:, i * FW:(i + 1) * FW, 3] > 0
            ys = np.nonzero(f.any(1))[0]
            basso.append(int(ys.max()))
            xs = np.nonzero(f[ys.max() - 2:ys.max() + 1].any(0))[0]
            larg.append((int(xs.max() - xs.min() + 1), (xs.min() + xs.max()) / 2))
        Image.fromarray(a).save(os.path.join(DEST, nome + '.png'))
        k = int(np.argmin([w for w, _ in larg]))
        print(nome, n, 'fotogrammi', FW, 'x', FH, 'colori fuori dalla tavolozza dell\'attesa', len(fuori),
              'riga piu\' bassa', max(basso), 'mezzo dei piedi', float(np.median([c for _, c in larg])),
              'piedi piu\' vicini nel fotogramma', k + 1)


if __name__ == '__main__':
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(sys.argv[1:])
