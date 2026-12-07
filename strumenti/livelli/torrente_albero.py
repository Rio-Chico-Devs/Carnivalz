"""Il torrente dell'albero sopra la rupe largo come quello sotto, e la cascata rifatta (Bru: "il fiume di sopra deve
essere grande come quello sotto, la cascata deve essere fatta meglio").

  - il torrente di sopra (largo 22-28 pixel) diventa largo LARGO come quello sotto: riga per riga, attorno al suo mezzo,
    il suo profilo (i tre pixel del bordo per parte restano, il mezzo si stira). Vicino al labbro della rupe si
    allarga solo sul prato e sull'acqua (la roccia resta); dove si stringe per cadere resta piu' stretto, in
    proporzione. Lo fa ombre_cose.rifai('albero') sulla mappa di base, prima delle ombre e dell'acqua (acque.statica);
    i passi si chiudono sull'acqua nuova;
  - la cascata: un pezzo nuovo a fotogrammi largo come il torrente: il labbro chiaro dove l'acqua si piega sul bordo,
    il velo a strisce che corrono giu' (piu' chiare a sinistra, la luce, e scure ai bordi), in fondo la schiuma che
    ribolle e si allarga sulla pozza, con qualche goccia che salta. Coi colori dell'acqua nuova (acque.py).

  python3 strumenti/livelli/torrente_albero.py      (la cascata nel foglio e nella zona, poi le ombre dell'albero)
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr      # noqa: E402
import ombre_nette as on           # noqa: E402

LIV = rr.LIV
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
OMBRE_DA = 'b1fddd1'
LARGO = 45                         # quanto e' largo il torrente sotto la rupe
BORDO = 3                          # i pixel del bordo per parte che restano com'erano
CONTORNI = [(55, 60, 82), (81, 87, 111)]   # il contorno scuro del torrente nella mappa di base
CASCATA = 'pezzi/pianure/cascata_albero.png'
N, MS = 8, 80
# la cascata: dal blu del fondo al bianco della schiuma (i colori dell'acqua nuova, acque.py)
RAMPA = np.array([(46, 115, 162), (60, 140, 186), (73, 168, 204), (98, 196, 214), (130, 222, 222), (184, 246, 236),
                  (212, 255, 242), (244, 255, 250)], float)


def _acqua(C):
    import scene_pianure as sp
    cols = [tuple(int(v) for v in c) for c in rr.AQ_NUOVA[1:]] + \
        [sp.ACQUA[k] for k in ('corpo', 'chiaro', 'bordo1', 'bordo0', 'orlo', 'schiuma')]
    m = np.zeros(C.shape[:2], bool)
    for c in cols:
        m |= np.all(C == np.array(c), -1)
    return m


def allarga(C):
    """il torrente di sopra largo LARGO (C: la mappa di base, RGB int); torna la mappa e l'acqua aggiunta"""
    C = C.copy()
    acq = _acqua(C)
    cont = np.zeros(acq.shape, bool)
    for c in CONTORNI:
        cont |= np.all(C == np.array(c), -1)
    fine = next(y for y in range(C.shape[0]) if not acq[y].any()) - 1     # l'ultima riga prima della rupe
    larghe = [np.ptp(np.nonzero(acq[y])[0]) + 1 for y in range(fine - 40, fine - 14)]
    rif = float(np.median(larghe))
    prato = on._indici(C) >= 0
    nuova = np.zeros(acq.shape, bool)
    for y in range(fine + 1):
        xs = np.nonzero(acq[y])[0]
        x0, x1 = xs.min(), xs.max()
        while x0 > 0 and cont[y, x0 - 1]:
            x0 -= 1
        while x1 < C.shape[1] - 1 and cont[y, x1 + 1]:
            x1 += 1
        w = x1 - x0 + 1
        lw = int(round(min(LARGO + 3, (xs.max() - xs.min() + 1) * (LARGO / rif) + (w - (xs.max() - xs.min() + 1)))))
        if lw <= w:
            continue
        vecchio = C[y, x0:x1 + 1].copy()
        dentro = vecchio[BORDO:w - BORDO]
        k = (np.arange(lw - 2 * BORDO) * len(dentro) // (lw - 2 * BORDO)).astype(int)
        riga = np.concatenate([vecchio[:BORDO], dentro[k], vecchio[w - BORDO:]])
        n0 = int(round((x0 + x1) / 2.0 - (lw - 1) / 2.0))
        vicino_rupe = y >= fine - 16
        for i, x in enumerate(range(n0, n0 + lw)):
            if vicino_rupe and not (acq[y, x] or cont[y, x] or prato[y, x]):
                continue
            if not acq[y, x]:
                nuova[y, x] = True
            C[y, x] = riga[i]
    return C, nuova


def chiudi_passi(nuova):
    """dove ora c'e' acqua (e un pixel attorno) non si cammina"""
    pj = json.load(open(os.path.join(LIV, 'albero.json'), encoding='utf-8'))
    fp = os.path.join(LIV, pj['passi'])
    a = np.asarray(Image.open(fp).convert('RGBA')).copy()
    m = nuova.copy()
    p = np.pad(m, 1)
    m |= p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    prima = int((a[..., 3] > 0).sum())
    a[m] = 0
    Image.fromarray(a, 'RGBA').save(fp)
    return prima - int((a[..., 3] > 0).sum())


def _h(*k):
    v = 0
    for q in k:
        v = ((v ^ (q + 0x9E3779B9)) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 15
    return (v * 2246822519 & 0xFFFFFFFF) / 4294967296.0


def cascata(larga, alta):
    """i fotogrammi della cascata: il velo largo 'larga' in cima (dal labbro alla pozza, alto 'alta'), che si apre di un
    pixel per parte nell'ultimo terzo; sotto la schiuma. Il velo e' fatto di nastri d'acqua larghi 2-4 colonne, ognuno
    col suo tono (piu' chiari a sinistra, la luce); su piu' di meta' delle colonne un filo chiaro lungo 4-9 pixel che
    corre giu' di 2 pixel a fotogramma (il disegno gira ogni 16 righe: il giro torna senza salti); fra un nastro e
    l'altro, a tratti, la piega scura. Torna i
    fotogrammi e il piede (il mezzo, la riga in fondo)"""
    sotto, fuori = 10, 3
    W_, H_ = larga + 2 * fuori, alta + sotto
    # i nastri: (prima colonna, ultima)
    nastri, x = [], 0
    while x < larga:
        w = 2 + int(_h(x, 11) * 3)
        nastri.append((x, min(larga, x + w) - 1))
        x += w
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))
        for k, (n0, n1) in enumerate(nastri):
            base = (4 if (n0 + n1) / 2.0 < larga * 0.45 else 3) - (1 if _h(k, 25) < 0.3 else 0)
            piega = _h(k, 24) < 0.5
            for y in range(alta):
                apre = 1 if y >= alta * 0.66 else 0
                for x in range(n0 - (apre if n0 == 0 else 0), n1 + 1 + (apre if n1 == larga - 1 else 0)):
                    d = min(x, larga - 1 - x) + apre
                    s_ = (y - 2 * f) % 16
                    t = base
                    # la striscia chiara di questa colonna (un filo d'acqua sottile che scende)
                    if _h(x, 26) < 0.55:
                        i0, l = int(_h(x, 27) * 16), 4 + int(_h(x, 28) * 6)
                        if (s_ - i0) % 16 < l:
                            t = 6 if (s_ - i0) % 16 == l - 1 else 5
                    if piega and x == n0 and t < 5:
                        t = 1
                    if d <= 0:
                        t = 1
                    elif d == 1:
                        t = min(t, 2)
                    if y == 0:
                        t = 6 if d >= 1 else 2
                    elif y == 1 and d >= 1:
                        t = 5
                    a[y, x + fuori, :3] = RAMPA[t]
                    a[y, x + fuori, 3] = 255
        # la schiuma dove cade: grumi tondi che ribollono (a ogni fotogramma cambiano, in giro di N)
        cx, cy = (W_ - 1) / 2.0, alta + 2.0
        for y in range(alta - 3, H_):
            for x in range(W_):
                e = ((x - cx) / (W_ / 2.0)) ** 2 + ((y - cy) / (sotto - 2.0)) ** 2
                if e > 1 or (y < alta and abs(x - cx) > larga / 2.0 + 0.5):
                    continue
                r = _h(x // 3, (y + f) // 3, f, 7) * 0.7 + _h(x, y, f, 8) * 0.3
                if e > 0.65 and r < 0.5:
                    continue
                t = 7 if r < 0.5 else (6 if r < 0.82 else 5)
                a[y, x, :3] = RAMPA[t]
                a[y, x, 3] = 255
        # qualche goccia che salta ai lati
        for k in range(4):
            fase = (f + k * 2) % N
            if fase < 5:
                lato = -1 if k % 2 else 1
                gx = int(round(cx + lato * (larga / 2.0 + fase * 0.8)))
                gy = int(round(alta + 1 - 3 * fase * (5 - fase) / 5.0))
                if 0 <= gx < W_ and 0 <= gy < H_:
                    a[gy, gx, :3] = RAMPA[7]
                    a[gy, gx, 3] = 255
        fot.append(a)
    return fot, (W_ // 2, H_ - 1)


def posa_cascata():
    """la cascata nella zona: largo quanto il torrente al labbro, dal labbro alla pozza; al posto della cascatella"""
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/albero.png' % OMBRE_DA], capture_output=True,
                       check=True)
    import io
    C = np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB')).astype(int)
    C, _ = allarga(C)
    import lago_albero as la
    C, via = la.lago(C)
    la.posa(C, via)
    acq = _acqua(C)
    fine = next(y for y in range(C.shape[0]) if not acq[y, 960:1060].any()) - 1
    xs = np.nonzero(acq[fine - 10, 960:1060])[0] + 960
    cx0 = int(round((xs.min() + xs.max()) / 2.0))
    pozza = next(y for y in range(fine + 1, C.shape[0]) if acq[y, cx0])
    # il velo comincia dove il torrente si stringe per cadere: largo quanto lui li'
    y0 = fine - 10
    xs = np.nonzero(acq[y0, 960:1060])[0] + 960
    cx = (xs.min() + xs.max()) / 2.0
    larga = int(np.clip(xs.max() - xs.min() + 1, 30, 44))
    alta = pozza + 2 - y0
    fot, piede = cascata(larga, alta)
    nome = os.path.join(LIV, CASCATA)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    x0 = int(round(cx - (larga - 1) / 2.0)) - 3
    fx, fy = x0 + piede[0], y0 + piede[1]
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if 'cascat' not in p[0]] + [[CASCATA, fx, fy, piede[0], piede[1]]]
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(pj, f, indent=1, ensure_ascii=False)
        f.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    an = {k: v for k, v in pz['animati'].items() if 'cascat' not in k}
    an[CASCATA] = {'file': CASCATA.replace('.png', '_fotogrammi.png'), 'n': N, 'ms': MS}
    pz['animati'] = an
    with open(fz, 'w', encoding='utf-8') as f:
        json.dump(pz, f, indent=1, ensure_ascii=False)
        f.write('\n')
    print('cascata', larga, 'x', alta, 'piede', fx, fy)


if __name__ == '__main__':
    posa_cascata()
    import ombre_cose as oc
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/albero.png' % OMBRE_DA], capture_output=True,
                       check=True)
    with open(os.path.join(LIV, 'albero.png'), 'wb') as f:
        f.write(r.stdout)
    oc.rifai('albero')
    import lago_albero as la
    la.posa_luci()
