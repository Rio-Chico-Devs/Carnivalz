"""Le idle di Yhvina (ferma) di fronte, di spalle e verso destra e la sua levitazione di spalle (Bru, le loro strisce
76-78 e 80, con le GIF 79 e 81 a 90 ms: "implementiamo", poi "queste sono idle destra e sinistra"; la idle verso
sinistra e' la loro GIF 82, riportata a 1:1 da animazione_gif.py). Sono gia' alla scala del gioco, fotogrammi 48x91 come
la sua levitazione di fronte, e coi suoi colori: si tengono cosi' come sono. Le strisce non sono nel repo.

    /usr/bin/python3 -I strumenti/protagonisti/strisce_yhvina.py DAVANTI DIETRO LEVITA_DIETRO DESTRA

DAVANTI e DIETRO: 32 fotogrammi (di fronte, di spalle); LEVITA_DIETRO: 24 fotogrammi (fluttua di spalle, come la
levitazione di fronte); DESTRA: 32 fotogrammi rivolta a destra. Scrive in art/livelli/pezzi/personaggi/
yhvina_ferma_davanti.png, yhvina_ferma_dietro.png, yhvina_levita_dietro.png, yhvina_ferma_destra.png e stampa per
ognuna i piedi (il mezzo delle suole, la riga piu' bassa).

    /usr/bin/python3 -I strumenti/protagonisti/strisce_yhvina.py --lati IDLE_SX IDLE_DX CAMMINO_SX CAMMINO_DX

Le loro idle verso sinistra e destra (strisce 93 e 94, 32 fotogrammi) e le camminate verso sinistra e destra (91 e 92,
12 fotogrammi a 70 ms come la GIF 96), corrette da Bru ("ecco corrette anche per yhvina idle a destra e sinistra e in
movimento a destra e sinistra"): yhvina_ferma_sinistra.png, yhvina_ferma_destra.png, yhvina_cammina_sinistra.png,
yhvina_cammina_destra.png. Ogni verso e' un disegno suo: niente specchio.

    /usr/bin/python3 -I strumenti/protagonisti/strisce_yhvina.py --vola GIF

Il suo nuovo modo di muoversi nei quattro versi (dicembre 2026, Bru: "Implementiamo le modifiche a yhvina che si muova
a destra sinistra sotto e sopra"; la loro GIF a 4x coi quattro versi insieme, 12 fotogrammi a 70 ms, e due strisce
uguali alla GIF): a 1:1 la GIF e' 128x182, quattro riquadri 64x91: in alto a sinistra verso destra (scivola in avanti,
la gonna dietro), in alto a destra verso sinistra (un disegno suo, non lo specchio), in basso a sinistra di fronte, in
basso a destra di spalle. Scrive yhvina_vola_destra/sinistra/giu/su.png e stampa per ognuna il piede che tiene la testa
dov'e' nella idle dello stesso verso."""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
FW, FH = 48, 91
STRISCE = [('yhvina_ferma_davanti', 32), ('yhvina_ferma_dietro', 32), ('yhvina_levita_dietro', 24),
           ('yhvina_ferma_destra', 32)]
LATI = [('yhvina_ferma_sinistra', 32), ('yhvina_ferma_destra', 32), ('yhvina_cammina_sinistra', 12),
        ('yhvina_cammina_destra', 12)]


def main(percorsi, strisce=STRISCE):
    # i colori di confronto: la sua idle di fronte, se c'e' gia'
    rif = os.path.join(DEST, 'yhvina_ferma_davanti.png')
    attesa = np.asarray(Image.open(rif).convert('RGBA')) if os.path.exists(rif) else np.zeros((1, 1, 4), np.uint8)
    tav = set(map(tuple, attesa[attesa[..., 3] > 0][:, :3].tolist()))
    for (nome, n), p in zip(strisce, percorsi):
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


VOLA = [('yhvina_vola_destra', 0, 0, 'yhvina_ferma_destra', (21, 78)),
        ('yhvina_vola_sinistra', 64, 0, 'yhvina_ferma_sinistra', (26, 78)),
        ('yhvina_vola_giu', 0, 91, 'yhvina_ferma_davanti', (24, 78)),
        ('yhvina_vola_su', 64, 91, 'yhvina_ferma_dietro', (24, 78))]


def testa(a, fw, n):
    """dove sta la testa: la riga piu' alta della figura e il mezzo delle sue prime 16 righe (la mediana)"""
    cima, mezzo = [], []
    for i in range(n):
        f = a[:, i * fw:(i + 1) * fw, 3] > 0
        ys = np.nonzero(f.any(1))[0]
        xs = np.nonzero(f[ys.min():ys.min() + 16].any(0))[0]
        cima.append(ys.min()); mezzo.append((xs.min() + xs.max()) / 2)
    return float(np.median(mezzo)), float(np.median(cima))


def vola(p):
    g = Image.open(p)
    fr = []
    for k in range(g.n_frames):
        g.seek(k)
        fr.append(np.asarray(g.convert('RGBA')).copy())
    b = fr[0].shape[0] // 182
    assert fr[0].shape[:2] == (182 * b, 128 * b), fr[0].shape
    for f in fr:                                        # ogni blocco b x b tutto di un colore: torna 1:1 com'e'
        q = f.reshape(182, b, 128, b, 4)
        assert (q == q[:, :1, :, :1]).all(), 'blocchi non uniformi'
    uno = [f[::b, ::b] for f in fr]
    n = len(uno)
    for nome, x0, y0, idle, piede in VOLA:
        a = np.concatenate([f[y0:y0 + 91, x0:x0 + 64] for f in uno], axis=1).copy()
        a[a[..., 3] < 128] = 0
        a[a[..., 3] > 0, 3] = 255
        Image.fromarray(a).save(os.path.join(DEST, nome + '.png'))
        ri = np.asarray(Image.open(os.path.join(DEST, idle + '.png')).convert('RGBA'))
        hx, hy = testa(a, 64, n)
        ix, iy = testa(ri, FW, ri.shape[1] // FW)
        print(nome, n, 'fotogrammi 64 x 91, ms', g.info.get('duration'), 'piede', (round(piede[0] + hx - ix), round(piede[1] + hy - iy)),
              'colori', len(np.unique(a[a[..., 3] > 0][:, :3], axis=0)))


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--vola':
        vola(sys.argv[2])
    elif len(sys.argv) == 6 and sys.argv[1] == '--lati':
        main(sys.argv[2:], LATI)
    elif len(sys.argv) == 5:
        main(sys.argv[1:])
    else:
        sys.exit(__doc__)
