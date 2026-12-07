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
    """i fotogrammi della cascata (larga quanto il fiume, alta dal bordo della rupe al lago, piu' la schiuma sotto).
    La tecnica delle cascate buone (Bru, esempi 147-148 di altri autori: solo la tecnica):
      - il velo non e' un rettangolo: i fianchi sono mossi (un pixel dentro o fuori, a tratti) e in basso si apre;
      - in alto l'acqua che si piega sul bordo prende aria: quasi bianca, a fili bianchi fitti (il primo terzo);
        poi azzurra coi fili chiari che corrono giu' (2 pixel a fotogramma, giro di 16 righe), piu' scura ai fianchi
        (l'incavo, all'ombra) e piu' chiara a sinistra (la luce);
      - il labbro: una riga bianca mossa dove il fiume passa il bordo;
      - in fondo la gonna di schiuma bianca che si allarga sul lago, a grumi che si gonfiano; attorno gli archi bianchi
        che si allargano sull'acqua e gli spruzzi che salgono; ai fianchi la roccia bagnata.
    Torna i fotogrammi e il piede (il mezzo, la riga in fondo)"""
    sotto, fuori = 14, 10
    W_, H_ = larga + 2 * fuori, alta + sotto
    SCURO, LUCE_ROCCIA = (73, 106, 104), (191, 192, 186)
    cx = (W_ - 1) / 2.0
    # i fianchi mossi: di quanto rientra (o esce, in basso) il velo a ogni riga, per parte
    sx = [int(_h(y // 4, 61) < 0.3) - (1 if y > alta * 0.8 else 0) for y in range(alta)]
    dx = [int(_h(y // 5, 62) < 0.3) - (1 if y > alta * 0.8 else 0) for y in range(alta)]
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))

        def px(y, x, c):
            if 0 <= y < H_ and 0 <= x < W_:
                a[y, x, :3] = c
                a[y, x, 3] = 255
        for y in range(3, alta - 3):                        # la roccia bagnata ai fianchi
            px(y, fuori + larga - dx[y], SCURO)
            if _h(y // 3, 31) < 0.6:
                px(y, fuori + larga - dx[y] + 1, SCURO)
            if _h(y // 2, 32) < 0.5:
                px(y, fuori - 1 + sx[y], LUCE_ROCCIA)
        for y in range(alta):
            for x in range(sx[y], larga - dx[y]):
                # la parte in alto, piena d'aria: finisce a altezze diverse colonna per colonna (niente riga dritta)
                aria = y < alta * (0.18 + 0.22 * _h(x // 2, 63))
                d = min(x - sx[y], larga - 1 - dx[y] - x)
                luce = x < larga * 0.42
                t = (4 if luce else 3) if not aria else 5
                if d <= 1:
                    t = 1 if d == 0 else 2
                elif d == 2:
                    t = min(t, 3)
                s_ = (y - 2 * f) % 16
                i0 = int(_h(x, 27) * 16)
                l = (6 if aria else 3) + int(_h(x, 28) * 4) + (2 if y > alta * 0.5 else 0)
                if d >= 2 and _h(x, 26) < (0.85 if aria else 0.55) and (s_ - i0) % 16 < l:
                    t = 7 if aria or (s_ - i0) % 16 == l - 1 else 6
                elif d >= 2 and _h(x, 29) < 0.15 and not aria:
                    t = 2
                onda = 1 if _h(x // 3, (f // 2) % 4, 33) < 0.35 else 0
                if y <= onda and d >= 1:
                    t = 7
                elif y == onda + 1 and d >= 1:
                    t = 6 if _h(x, f // 2, 34) < 0.5 else 7
                px(y, x + fuori, RAMPA[t])
        # gli archi bianchi che si allargano sul lago (tre, sfalsati; la meta' davanti)
        for j in range(3):
            r = ((f + j * N // 3) % N) / float(N)
            rx, ry = larga / 2.0 + 3 + r * (fuori + 1), 3 + r * 6
            for x in range(W_):
                e = (x - cx) / rx
                if abs(e) < 1:
                    y = int(round(alta + 2 + ry * np.sqrt(1 - e * e)))
                    if y < H_ and _h(x // 2, j, f, 35) < 0.9 - r * 0.5:
                        px(y, x, RAMPA[7] if r < 0.4 else (RAMPA[6] if r < 0.75 else RAMPA[5]))
        # la gonna di schiuma: da larga in cima a larga + 2*fuori-4 in fondo, a grumi che si gonfiano
        for y in range(alta - 5, alta + 5):
            t_ = (y - (alta - 5)) / 9.0
            mezza = larga / 2.0 + t_ * (fuori - 2)
            for x in range(int(cx - mezza), int(cx + mezza) + 1):
                bordo = abs(x - cx) > mezza - 1.5 or y == alta + 4
                if bordo and _h(x, y, f, 44) < 0.4:
                    continue
                px(y, x, RAMPA[7] if _h(x // 2, y // 2, f, 45) < 0.7 else RAMPA[6])
        for j in range(16):
            gx = cx - (larga + 6) / 2.0 + (j % 8) * (larga + 6) / 7.0 + (_h(j, 41) - 0.5) * 3
            gy = alta - 4 + (j // 8) * 5 + (_h(j, 42) - 0.5) * 3
            rr_ = 1.6 + 2.4 * abs(np.sin(np.pi * (f / float(N) + _h(j, 43))))
            for y in range(int(gy - rr_) - 1, int(gy + rr_) + 2):
                for x in range(int(gx - rr_) - 1, int(gx + rr_) + 2):
                    dd = np.hypot(x - gx, (y - gy) * 1.2)
                    if dd <= rr_:
                        px(y, x, RAMPA[7] if dd < rr_ - 1.0 else RAMPA[6])
        for j in range(12):                                # gli spruzzi che salgono
            vita = (f + int(_h(j, 51) * N)) % N
            if vita > 5:
                continue
            gx = int(round(cx + (_h(j, 52) - 0.5) * (larga + 10) + vita * (1 if _h(j, 53) < 0.5 else -1) * 0.6))
            gy = int(round(alta - 5 - vita * 2 - _h(j, 54) * 3))
            px(gy, gx, RAMPA[7] if vita < 3 else RAMPA[6])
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
