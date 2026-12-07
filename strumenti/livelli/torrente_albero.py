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
N, MS = 16, 70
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


SOPRA = 12                         # le righe di fiume prima del bordo che la cascata ridisegna (l'acqua che corre)


def cascata(larga, alta):
    """i fotogrammi della cascata: SOPRA righe di fiume prima del bordo, il velo alto 'alta' fino al lago, sotto la
    schiuma. Dagli esempi 147-148 (altri autori: solo la tecnica):
      - prima del bordo l'acqua accelera: riflessi bianchi corti che corrono verso il bordo, sempre piu' fitti;
      - il labbro: l'acqua si curva sul bordo, una fascia chiara ad arco con la cresta bianca rotta;
      - il velo a fasce verticali (larghe 2-4): ogni fascia chiara a sinistra e scura a destra, l'incavo scuro ai
        fianchi; pochi fili bianchi LUNGHI e continui (12-24 pixel) che scendono di 2 pixel a fotogramma (giro di 32
        righe, 16 fotogrammi); in alto piu' chiaro (l'aria), in basso piu' scuro (l'ombra della rupe);
      - in fondo la schiuma a palle col loro volume (bianche in alto a sinistra, celesti in basso a destra, l'orlo
        sotto), che si gonfiano e si sgonfiano; attorno l'acqua schiarita e gli archi che si allargano; gli spruzzi.
    Torna i fotogrammi e il piede (il mezzo, la riga in fondo)"""
    sotto, fuori = 14, 10
    S0 = SOPRA
    W_, H_ = larga + 2 * fuori, S0 + alta + sotto
    SCURO, LUCE_ROCCIA = (73, 106, 104), (191, 192, 186)
    cx = (W_ - 1) / 2.0
    yb = S0 + alta                                      # la riga dove il velo tocca il lago
    # i tratti del velo: scuri (tanti) e chiari (pochi), lunghi, che scendono (giro di 32 righe)
    tratti = []
    for x in range(1, larga - 1):
        if _h(x, 26) < 0.5:
            tratti.append((x, int(_h(x, 27) * 32), 8 + int(_h(x, 28) * 16), 1))
        if _h(x, 29) < 0.18:
            tratti.append((x, int(_h(x, 30) * 32), 5 + int(_h(x, 31) * 8), 3))
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))

        def px(y, x, c):
            if 0 <= y < H_ and 0 <= x < W_:
                a[y, x, :3] = c
                a[y, x, 3] = 255
        # prima del bordo: puntini e fili bianchi sempre piu' fitti verso il labbro (solo i chiari: sotto il fiume)
        for x in range(2, larga - 2):
            if _h(x, 72) > 0.5:
                continue
            i0, l = int(_h(x, 75) * 12), 1 + int(_h(x, 76) * 3)
            for y in range(S0):
                s_ = (y - f - i0) % 12
                if s_ < l and _h(x, (y - f - i0) // 12, 71) < 0.2 + 0.7 * (y + 1) / float(S0):
                    px(y, x + fuori, RAMPA[7] if s_ == l - 1 else RAMPA[6])
        # la roccia bagnata ai fianchi
        for y in range(S0 + 3, yb - 3):
            px(y, fuori + larga, SCURO)
            if _h(y // 3, 31) < 0.6:
                px(y, fuori + larga + 1, SCURO)
            px(y, fuori - 1, SCURO)
            if _h(y // 2, 32) < 0.35:
                px(y, fuori - 2, LUCE_ROCCIA)
        # il velo: blu calmo, piu' scuro a destra e in basso; il filo chiaro sul fianco sinistro
        for y in range(S0, yb):
            v = (y - S0) / float(alta)
            for x in range(larga):
                d = min(x, larga - 1 - x)
                t = 2
                if x > larga * 0.62 or v > 0.6 + 0.15 * _h(x // 3, 64):
                    t = 1
                if x == 1:
                    t = 4
                elif x == 2:
                    t = 3
                if d == 0:
                    t = 0
                px(y, x + fuori, RAMPA[t])
        for (x, i0, l, t) in tratti:
            for y in range(S0, yb):
                if (y - S0 - 2 * f - i0) % 32 < l:
                    base = 1 if (x > larga * 0.62 or (y - S0) > alta * 0.6) else 2
                    px(y, x + fuori, RAMPA[max(0, base - 1) if t == 1 else base + 1 + (1 if t == 3 else 0)])
        # il labbro: la fascia bianca dove l'acqua passa il bordo, e i ghiaccioli bianchi che pendono, lunghi diversi
        # (a gruppi), che si allungano e si accorciano; ogni tanto una goccia bianca si stacca e scende
        for x in range(larga):
            d = min(x, larga - 1 - x)
            if d == 0:
                continue
            gruppo = _h(x // 3, 81)
            l = 1 + int(gruppo * 5) + int(_h(x, 82) * 3) + (int(_h(x // 3, 87) * 10) if gruppo > 0.7 else 0)
            l = max(1, l + (1 if _h(x, f // 2, 83) < 0.3 else 0) - (1 if _h(x, f // 2, 84) < 0.3 else 0))
            # il ghiacciolo: bianco, con l'ombra azzurra-grigia sulla destra dove il vicino e' piu' corto
            lv = 1 + int(_h((x + 1) // 3, 81) * 5) + int(_h(x + 1, 82) * 3)
            for j in range(-1, 2 + l):
                y = S0 + j
                c = RAMPA[7] if j < 1 + l else RAMPA[6]
                if j == -1:
                    c = RAMPA[6]
                elif j > lv + 1 and j < 1 + l:
                    c = RAMPA[6] if j < l else RAMPA[5]
                px(y, x + fuori, c)
            if _h(x, 85) < 0.25:                        # la goccia che si stacca
                g = (f + int(_h(x, 86) * N)) % N
                if g < 8:
                    y = S0 + 3 + l + g * 3
                    if y < yb - 4:
                        px(y, x + fuori, RAMPA[6])
                        px(y + 1, x + fuori, RAMPA[5])
        # in fondo: l'acqua schiarita attorno e le onde chiare ad arco che si allargano
        for y in range(yb - 1, H_):
            for x in range(W_):
                e = ((x - cx) / (larga / 2.0 + fuori - 1)) ** 2 + ((y - yb) / (sotto - 3.0)) ** 2
                if e < 1 and y >= yb and _h(x // 3, y // 2, 74) < 1.15 - e:
                    px(y, x, RAMPA[4] if e < 0.55 else RAMPA[3])
        for j in range(3):
            r = ((f + j * N // 3) % N) / float(N)
            rx, ry = larga / 2.0 + 1 + r * (fuori + 1), 2 + r * (sotto - 5)
            for x in range(W_):
                e = (x - cx) / rx
                if abs(e) < 1:
                    y = int(round(yb + 2 + ry * np.sqrt(1 - e * e)))
                    if y < H_ and _h(x // 2, j, f, 35) < 0.95 - r * 0.6:
                        px(y, x, RAMPA[6] if r < 0.5 else RAMPA[5])
        # la schiuma dove cade: la fascia bianca, larga un po' piu' del velo, e le punte che salgono frastagliate
        for x in range(-3, larga + 3):
            for j in range(4):
                y = yb - 1 + j
                if (x < 0 or x >= larga) and (j == 0 or _h(x, j, 91) < 0.4):
                    continue
                px(y, x + fuori, RAMPA[7] if j < 2 or _h(x, j, f, 92) < 0.5 else RAMPA[6])
            if 0 <= x < larga:
                l = int(_h(x // 2, 93) * 5) + int(_h(x, f // 2, 94) * 3)
                for k in range(l):
                    px(yb - 2 - k, x + fuori, RAMPA[7] if k < l - 1 else RAMPA[6])
        for j in range(12):                                # gli spruzzi che salgono
            vita = (f + int(_h(j, 51) * N)) % N
            if vita > 7:
                continue
            gx = int(round(cx + (_h(j, 52) - 0.5) * (larga + 10) + vita * (1 if _h(j, 53) < 0.5 else -1) * 0.5))
            gy = int(round(yb - 7 - vita * 1.5 - _h(j, 54) * 3))
            px(gy, gx, RAMPA[7] if vita < 4 else RAMPA[6])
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
    bordo = min(next(y for y in range(200, C.shape[0]) if not acq[y, x]) for x in range(xs.min() + 2, xs.max() - 1))
    alta = pozza + 1 - bordo
    y0 = bordo - SOPRA
    fot, piede = cascata(larga, alta)
    nome = os.path.join(LIV, CASCATA)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    x0 = int(round(cx - (larga - 1) / 2.0)) - 10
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
