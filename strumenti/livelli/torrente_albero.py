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
CASCATELLA = 'pezzi/pianure/cascatella_albero_%d.png'
CASCATELLE = [(1222, 8), (1060, 6)]           # (x, larghezza) delle cascatelle che escono dalla rupe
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


SOPRA = 8                          # le righe di fiume prima del bordo che la cascata ridisegna
# quattro colori soli (Bru: "il bianco per riflesso, blu per l'acqua, blu scuro per la profondita' e un blu ancora
# piu' scuro per i bordi ... nell'immagine non vedi linee sottili")
BIANCO, BLU, BLU_SCURO, ORLO = (238, 252, 250), (64, 176, 218), (38, 120, 186), (26, 74, 128)


def _blob(a, cx, cy, rx, ry, c):
    """una forma tonda piena (niente linee): l'ellisse cx, cy, rx, ry"""
    H_, W_ = a.shape[:2]
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= y < H_ and 0 <= x < W_ and ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1:
                a[y, x, :3] = c
                a[y, x, 3] = 255


def cascata(larga, alta, seme=0, sopra=SOPRA, schiuma=True):
    """i fotogrammi di una cascata larga 'larga', alta 'alta' (dal bordo al lago), con 'sopra' righe prima del bordo.
    Come il riferimento 148 di Bru, quattro colori e forme larghe, niente linee sottili: il corpo BLU; dal labbro
    bianco scendono poche strisce BIANCHE larghe 2-3 pixel che si allungano e si accorciano; poche macchie
    BLU_SCURO lunghe che scorrono in giu' (la profondita'); l'ORLO solo ai fianchi, contro la roccia; in fondo la
    nuvola di schiuma bianca a palle e l'onda che si allarga sul lago. Torna i fotogrammi e il piede"""
    sotto = max(6, larga // 3 + 3) if schiuma else 3
    fuori = max(3, larga // 4)
    W_, H_ = larga + 2 * fuori, sopra + alta + sotto
    cx = (W_ - 1) / 2.0
    yb = sopra + alta
    # le fasce di colonne (2-3 pixel): bianca, scura o niente
    fasce, x, k = [], 1, 0
    while x < larga - 1:
        w = 3 + int(_h(seme, k, 1) * 3)
        r = _h(seme, k, 2)
        fasce.append((x, min(larga - 1, x + w), 'b' if r < 0.4 else ('s' if r < 0.7 and larga > 12 else ''), k))
        x += w
        k += 1
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))
        # prima del bordo: poche macchie bianche che corrono verso il labbro
        for j in range(max(1, larga // 8)):
            x = 2 + int(_h(seme, j, 4) * (larga - 5))
            y = (int(_h(seme, j, 5) * sopra) + f) % max(1, sopra)
            _blob(a, x + fuori + 0.5, y + 0.5, 1.2, 0.7, BIANCO)
        corpo = np.zeros((alta, larga), int)              # 0 blu, 1 scuro, 2 bianco, 3 orlo
        for (x0, x1, t, k) in fasce:
            if t == 'b':
                l = 3 + int(_h(seme, k, 6) * alta * 0.35) + int(round(1.5 * np.sin(2 * np.pi * f / N + k * 1.3)))
                for y in range(min(alta, max(1, l))):
                    # la coda si stringe: l'ultima riga solo il mezzo
                    if y >= l - 2 and x1 - x0 > 1:
                        corpo[y, x0 + 1:x1] = 2
                    else:
                        corpo[y, x0:x1] = 2
            elif t == 's':
                x1 = min(larga - 2, max(x1, x0 + 4))
                lung = max(4, int(alta * (0.3 + 0.25 * _h(seme, k, 7))))
                per = alta + lung
                y0 = int(_h(seme, k, 8) * per + f * per / float(N)) % per - lung
                for y in range(max(int(alta * 0.15), y0), min(alta, y0 + lung)):
                    corpo[y, x0:x1] = 1
        for y in range(alta):
            v = y / float(max(1, alta))
            apre = int(round(v * v * 2))
            ms = int(_h(seme, y // 6, 9) < 0.3) - apre
            md = int(_h(seme, y // 7, 10) < 0.3) - apre
            for x in range(ms, larga - md):
                c = corpo[y, min(larga - 1, max(0, x))]
                d = min(x - ms, larga - 1 - md - x)
                if c != 2 and (d == 0 or (d == 1 and larga > 12)):
                    c = 1                                  # i fianchi: una fascia scura, non un filo
                px_ = x + fuori
                if 0 <= px_ < W_:
                    a[sopra + y, px_, :3] = (BLU, BLU_SCURO, BIANCO, ORLO)[c]
                    a[sopra + y, px_, 3] = 255
        _blob(a, cx, sopra, larga / 2.0, 1.5, BIANCO)              # il labbro
        if schiuma:
            for j in range(2):                                    # l'onda sul lago
                r = ((f + j * N // 2) % N) / float(N)
                rx, ry = larga / 2.0 + 1 + r * fuori, 1.5 + r * (sotto - 4)
                for xx in range(W_):
                    e = (xx - cx) / rx
                    if abs(e) < 1 and (abs(e) > 0.3 or r > 0.4):
                        y = int(round(yb + 1 + ry * np.sqrt(1 - e * e)))
                        for dy in (0, 1):
                            if y + dy < H_:
                                a[y + dy, xx, :3] = BIANCO if r < 0.6 else BLU
                                a[y + dy, xx, 3] = 255
        n = max(2, larga // 5)                                     # la schiuma a palle
        for j in range(n):
            gx = cx - larga / 2.0 + (j + 0.5) * larga / float(n) + (_h(seme, j, 11) - 0.5) * 2
            r_ = max(1.3, larga / 9.0) * (0.9 + 0.5 * abs(np.sin(np.pi * (f / float(N) + _h(seme, j, 12)))))
            _blob(a, gx, yb - 1 - (j % 2), r_ * 1.1, r_, BIANCO)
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
    pezzi, an_ = [], {}

    def salva(nome, fot, piede, x0, y0):
        f_ = os.path.join(LIV, nome)
        rr._salva(fot[0], f_)
        rr._salva(np.concatenate(fot, 1), f_.replace('.png', '_fotogrammi.png'))
        pezzi.append([nome, x0 + piede[0], y0 + piede[1], piede[0], piede[1]])
        an_[nome] = {'file': nome.replace('.png', '_fotogrammi.png'), 'n': N, 'ms': MS}
    # la cascata grande in mezzo al fiume nuovo (lago_albero.FIUME), dove arriva al bordo della rupe; ai lati, divise
    # da due spuntoni di roccia, due cascatelle piccole (Bru: "qualche altra piccola cascata vicina")
    xs = np.nonzero(acq[175, 1040:1240])[0] + 1040
    x0, x1 = int(xs.min()), int(xs.max())
    cxm = (x0 + x1) // 2
    bordo = next(y for y in range(175, C.shape[0]) if not acq[y, cxm])
    for k, (a_, b_) in enumerate([(x0 + 15, x1 - 15), (x0 + 3, x0 + 9), (x1 - 9, x1 - 3)]):
        xc = (a_ + b_) / 2.0
        larga = b_ - a_ + 1
        fine = next(y for y in range(175, C.shape[0]) if not acq[y, int(xc)])
        pozza = next(y for y in range(fine, C.shape[0]) if acq[y, int(xc)])
        alta = pozza + 1 - bordo
        fot, piede = cascata(larga, alta, k, schiuma=(k == 0))
        nome = CASCATA if k == 0 else CASCATELLA % (k - 1)
        salva(nome, fot, piede, a_ - (fot[0].shape[1] - larga) // 2, bordo - SOPRA)
        print(nome, larga, 'x', alta, 'a', xc, 'bordo', bordo, x0, x1)
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if 'cascat' not in p[0]] + pezzi
    with open(fp, 'w', encoding='utf-8') as f:
        json.dump(pj, f, indent=1, ensure_ascii=False)
        f.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    an = {k: v for k, v in pz['animati'].items() if 'cascat' not in k}
    an.update(an_)
    pz['animati'] = an
    with open(fz, 'w', encoding='utf-8') as f:
        json.dump(pz, f, indent=1, ensure_ascii=False)
        f.write('\n')


def on_prato(C):
    import ombre_nette as on
    return on._indici(C) >= 0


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
