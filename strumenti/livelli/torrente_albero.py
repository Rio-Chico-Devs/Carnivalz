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
N, MS = 8, 90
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
    """i fotogrammi della cascata (larga quanto il fiume, alta dal bordo della rupe al lago, piu' la schiuma sotto):
      - in cima il labbro: l'acqua si piega sul bordo, due righe chiare e una riga quasi bianca, mosse;
      - il velo: nastri di 2-4 colonne, piu' chiari a sinistra (la luce) e ai bordi scuri; fili chiari che corrono giu'
        di 2 pixel a fotogramma (giro di 16 righe: torna senza salti), piu' lunghi in basso dove l'acqua corre di piu';
        nella meta' di sotto un gradino piu' scuro (l'ombra della rupe);
      - ai lati la roccia bagnata: a destra una striscia scura, a sinistra un filo di luce;
      - in fondo la schiuma: grumi tondi che si gonfiano e si sgonfiano (ognuno a modo suo), bianchi in mezzo e
        celesti fuori, piu' larghi del velo; sotto, i cerchi che si allargano sul lago; sopra, gli spruzzi che salgono.
    Torna i fotogrammi e il piede (il mezzo, la riga in fondo)"""
    sotto, fuori = 12, 8
    W_, H_ = larga + 2 * fuori, alta + sotto
    nastri, x = [], 0
    while x < larga:
        w = 2 + int(_h(x, 11) * 3)
        nastri.append((x, min(larga, x + w) - 1))
        x += w
    SCURO, LUCE_ROCCIA = (73, 106, 104), (191, 192, 186)
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))

        def px(y, x, c):
            if 0 <= y < H_ and 0 <= x < W_:
                a[y, x, :3] = c
                a[y, x, 3] = 255
        # la roccia bagnata ai lati del velo
        for y in range(3, alta - 2):
            px(y, fuori + larga, SCURO)
            if _h(y // 3, 31) < 0.6:
                px(y, fuori + larga + 1, SCURO)
            if _h(y // 2, 32) < 0.5:
                px(y, fuori - 1, LUCE_ROCCIA)
        for k, (n0, n1) in enumerate(nastri):
            base = (4 if (n0 + n1) / 2.0 < larga * 0.45 else 3) - (1 if _h(k, 25) < 0.3 else 0)
            piega = _h(k, 24) < 0.5
            for y in range(alta):
                for x in range(n0, n1 + 1):
                    d = min(x, larga - 1 - x)
                    t = base - (1 if y > alta * 0.55 else 0)
                    s_ = (y - 2 * f) % 16
                    if _h(x, 26) < 0.6:
                        i0 = int(_h(x, 27) * 16)
                        l = 3 + int(_h(x, 28) * 4) + (3 if y > alta * 0.5 else 0)
                        if (s_ - i0) % 16 < l:
                            t = 6 if (s_ - i0) % 16 == l - 1 else 5
                    if piega and x == n0 and t < 5:
                        t = 1
                    if d == 0:
                        t = 1
                    elif d == 1:
                        t = min(t, 2)
                    # il labbro: dove l'acqua si piega sul bordo (mosso: si sposta di un pixel coi fotogrammi)
                    onda = 1 if _h(x // 3, (f // 2) % 4, 33) < 0.35 else 0
                    if y <= onda + 1 and d >= 1:
                        t = 7 if y >= onda or _h(x, f // 2, 34) < 0.5 else 6
                    elif y == onda + 2 and d >= 1:
                        t = 6 if _h(x, f // 2, 36) < 0.7 else 7
                    elif y == onda + 3 and d >= 1:
                        t = max(t, 6 if _h(x, 37) < 0.4 else 5)
                    elif y == onda + 4 and d >= 1 and _h(x, 38) < 0.5:
                        t = max(t, 5)
                    px(y, x + fuori, RAMPA[t])
        # i cerchi sul lago che si allargano dalla schiuma (due, sfalsati)
        cx = (W_ - 1) / 2.0
        for j in range(2):
            r = ((f + j * N // 2) % N) / float(N)
            rx, ry = larga / 2.0 + 2 + r * (fuori + 2), 3 + r * 4
            for x in range(W_):
                e = (x - cx) / rx
                if abs(e) < 1:
                    y = int(round(alta + 3 + ry * np.sqrt(1 - e * e)))
                    if y < H_ and (abs(e) > 0.35 or r > 0.5) and _h(x, j, f, 35) < 0.8 - r * 0.4:
                        px(y, x, RAMPA[5] if r < 0.5 else RAMPA[4])
        # la schiuma: grumi tondi che si gonfiano e si sgonfiano
        for j in range(22):
            gx = cx - (larga + 4) / 2.0 + (j % 11) * (larga + 4) / 10.0 + (_h(j, 41) - 0.5) * 3
            gy = alta - 2 + (_h(j, 42) - 0.6) * 7 + (0 if j < 11 else 3)
            rr_ = 2.2 + 3.0 * abs(np.sin(np.pi * (f / float(N) + _h(j, 43))))
            for y in range(int(gy - rr_) - 1, int(gy + rr_) + 2):
                for x in range(int(gx - rr_) - 1, int(gx + rr_) + 2):
                    dd = np.hypot(x - gx, (y - gy) * 1.25)
                    if dd <= rr_:
                        px(y, x, RAMPA[7] if dd < rr_ - 1.2 else RAMPA[6])
        # gli spruzzi che salgono: gocce chiare che si alzano dalla schiuma e spariscono
        for j in range(10):
            vita = (f + int(_h(j, 51) * N)) % N
            if vita > 5:
                continue
            gx = int(round(cx + (_h(j, 52) - 0.5) * (larga + 6) + (vita * (1 if _h(j, 53) < 0.5 else -1)) * 0.5))
            gy = int(round(alta - 2 - vita * 2 - _h(j, 54) * 3))
            px(gy, gx, RAMPA[7] if vita < 3 else RAMPA[6])
            if vita < 2:
                px(gy, gx + 1, RAMPA[6])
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
    # il fiume: le sue colonne sopra la rupe; il bordo dove finisce, il lago sotto
    xs = np.nonzero(acq[200, 960:1080])[0] + 960
    cx0 = int(round((xs.min() + xs.max()) / 2.0))
    fine = next(y for y in range(200, C.shape[0]) if not acq[y, cx0]) - 1
    pozza = next(y for y in range(fine + 1, C.shape[0]) if acq[y, cx0])
    xs = np.nonzero(acq[fine - 20, 960:1080])[0] + 960          # largo quanto il fiume prima del bordo
    cx = (xs.min() + xs.max()) / 2.0
    larga = int(xs.max() - xs.min() + 1)
    y0 = min(next(y for y in range(200, C.shape[0]) if not acq[y, x]) for x in range(xs.min() + 2, xs.max() - 1)) - 2
    alta = pozza + 2 - y0
    fot, piede = cascata(larga, alta)
    nome = os.path.join(LIV, CASCATA)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    x0 = int(round(cx - (larga - 1) / 2.0)) - 8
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
