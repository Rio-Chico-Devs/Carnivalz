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


SOPRA = 14                         # le righe di fiume prima del bordo che la cascata ridisegna
# quattro colori soli (Bru: "il bianco per riflesso, blu per l'acqua, blu scuro per la profondita' e un blu ancora
# piu' scuro per i bordi ... nell'immagine non vedi linee sottili")
# gli stessi blu del fiume e del lago (continuita' dell'acqua: la cascata e' il fiume che cade)
BIANCO, BLU, BLU_SCURO, ORLO = (238, 252, 250), (98, 181, 187), (70, 150, 175), (54, 131, 166)


def _blob(a, cx, cy, rx, ry, c):
    """una forma tonda piena (niente linee): l'ellisse cx, cy, rx, ry"""
    H_, W_ = a.shape[:2]
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(int(cx - rx) - 1, int(cx + rx) + 2):
            if 0 <= y < H_ and 0 <= x < W_ and ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1:
                a[y, x, :3] = c
                a[y, x, 3] = 255


def cascata(larga, alta, seme=0, sopra=SOPRA, schiuma=True, lago=(120, 200, 210)):
    """i fotogrammi di una cascata larga 'larga', alta 'alta' (dal bordo al lago), con 'sopra' righe prima del bordo.
    Come il riferimento 148, quattro colori a forme larghe (niente fili):
    - il labbro curvo e bianco, da cui pendono le strisce bianche lunghe (l'acqua che si gira sul bordo);
    - il corpo BLU attraversato da trattini larghi 3-4 pixel, tondi in cima e in fondo, che SCORRONO in giu' (la
      trama si sposta di 'pass' righe a fotogramma, e torna uguale dopo N): scuri in mezzo (la profondita'),
      qualche bianco;
    - la luce da in alto a sinistra: a destra la fascia d'ombra BLU_SCURO larga, a sinistra niente;
    - in fondo la nuvola di schiuma: palle bianche grosse che salgono e si gonfiano, sotto l'ORLO dove tocca il lago,
      e l'onda bianca che si allarga. Torna i fotogrammi e il piede"""
    sotto = max(6, larga // 3 + 3) if schiuma else 4
    fuori = max(3, larga // 4)
    W_, H_ = larga + 2 * fuori, sopra + alta + sotto
    cx = (W_ - 1) / 2.0
    yb = sopra + alta
    pass_ = 3
    P = N * pass_                                     # il periodo della trama
    # la trama che scorre: per ogni fascia di colonne, i trattini lungo il periodo
    trama = np.zeros((P, larga), int)
    x, k = 0, 0
    while x < larga:
        w = 3 + int(_h(seme, k, 1) * 2)
        y = int(_h(seme, k, 2) * P)
        fatto = 0
        while fatto < P:
            l = 10 + int(_h(seme, k, fatto, 3) * 16)
            r = _h(seme, k, fatto, 4)
            t = 1 if r < 0.4 else (2 if r < 0.46 else 0)
            for j in range(l):
                yy = (y + j) % P
                e = 1 if (j == 0 or j == l - 1) and w > 2 else 0     # tondo in cima e in fondo
                for xx in range(x + e, min(larga, x + w - e)):
                    trama[yy, xx] = t
            gap = 6 + int(_h(seme, k, fatto, 5) * 10)
            y += l + gap
            fatto += l + gap
        x += w
        k += 1
    lab, j = [0] * larga, 0                          # le strisce del labbro: a gruppi di 2-3 colonne, sfalsate
    while j < larga:
        w = 2 + int(_h(seme, j, 7) * 2)
        l = 2 + int(_h(seme, j, 6) * max(3, alta * 0.28)) if _h(seme, j, 8) < 0.55 else 1
        for q in range(j, min(larga, j + w)):
            lab[q] = l
        j += w
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))
        # il fiume prima del bordo: l'acqua accelera verso il labbro. Trattini bianchi (2-3 x 1) che scendono
        # veloci e diventano piu' fitti e piu' pieni avvicinandosi al bordo; l'ultima riga si schiarisce (si gonfia)
        for j in range(larga // 2):
            x = int(_h(seme, j, 4) * (larga - 2))
            y = (int(_h(seme, j, 5) * sopra * 2) + f * 2) % (sopra * 2) - sopra
            if 0 <= y < sopra:
                q = y / float(sopra)
                if _h(seme, j, 15) < 0.3 + 0.7 * q:
                    w = 2 + int(_h(seme, j, 16) * 2)
                    for xx in range(x, min(larga, x + w)):
                        a[y, xx + fuori, :3] = BIANCO
                        a[y, xx + fuori, 3] = int(110 + 145 * q)
        for x in range(larga):
            for y in (sopra - 2, sopra - 1):
                if a[y, x + fuori, 3] == 0:
                    a[y, x + fuori, :3] = BIANCO
                    a[y, x + fuori, 3] = 90 if y == sopra - 2 else 150
        for y in range(alta):
            v = y / float(max(1, alta))
            apre = int(round(v * v * 2))
            ms = int(_h(seme, y // 6, 9) < 0.3) - apre
            md = int(_h(seme, y // 7, 10) < 0.3) - apre
            ombra = max(2, larga // 7)
            for x in range(ms, larga - md):
                xx = min(larga - 1, max(0, x))
                c = trama[(y - f * pass_) % P, xx] if v > 0.12 else 0
                if c == 2 and v > 0.45:
                    c = 0
                l = lab[xx] + int(round(1.2 * np.sin(2 * np.pi * f / N + xx * 0.7)))
                if y < l:
                    c = 2
                d = larga - 1 - md - x
                if c != 2 and (d < ombra or x - ms == 0):
                    c = 1                              # l'ombra a destra, il filo a sinistra coperto dal blu
                px_ = x + fuori
                if 0 <= px_ < W_:
                    a[sopra + y, px_, :3] = (BLU, BLU_SCURO, BIANCO, ORLO)[c]
                    a[sopra + y, px_, 3] = 255
        # il labbro curvo: piu' alto in mezzo, sporge di un pixel
        for x in range(-1, larga + 1):
            e = (x - (larga - 1) / 2.0) / (larga / 2.0 + 1)
            h = 1 + int(round(1.4 * (1 - e * e)))
            for y in range(sopra - h + 1, sopra + 1):
                a[y, x + fuori, :3] = BIANCO
                a[y, x + fuori, 3] = 255
        if schiuma:
            # dove cade, l'acqua del lago rimescolata: una pozza chiara (il colore del lago vicino alla riva) che copre
            # il piede della rupe, e sopra veli bianchi trasparenti che sfumano verso il lago: nessun contorno
            for yy in range(yb - 2, H_):
                for xx in range(W_):
                    e = ((xx - cx) / (W_ / 2.0)) ** 2 + ((yy - (yb + 1)) / float(sotto)) ** 2
                    if e < 1:
                        a[yy, xx, :3] = lago
                        a[yy, xx, 3] = 255 if e < 0.55 else int(255 * (1 - e) / 0.45)
                    if e < 0.6:
                        b_ = a[yy, xx, :3] * 0 + np.array(BIANCO)
                        al = int(130 * (1 - e / 0.6))
                        a[yy, xx, :3] = (np.array(lago) * (255 - al) + b_ * al) / 255.0
            for j in range(2):                        # l'onda sul lago: bianca, si allarga e svanisce
                r = ((f + j * N // 2) % N) / float(N)
                rx, ry = larga / 2.0 + 2 + r * fuori, 3 + r * (sotto - 5)
                for xx in range(W_):
                    e = (xx - cx) / rx
                    if abs(e) < 1 and (abs(e) > 0.35 or r > 0.5):
                        y = int(round(yb + 2 + ry * np.sqrt(1 - e * e)))
                        if y < H_ and a[y, xx, 3] > 0:
                            al = int(220 * (1 - r))
                            a[y, xx, :3] = (a[y, xx, :3] * (255 - al) + np.array(BIANCO) * al) / 255.0
            # i pezzetti di schiuma che se ne vanno sul lago
            for j in range(6):
                fase = ((f / float(N)) + _h(seme, j, 17)) % 1.0
                ang = (_h(seme, j, 18) - 0.5) * 2.6
                dx = np.sin(ang) * (larga / 2.0 + fase * fuori)
                dy = np.cos(ang) * (2 + fase * (sotto - 3))
                x, y = int(round(cx + dx)), int(round(yb + 1 + dy))
                if 0 <= y < H_ and 0 <= x < W_ - 1 and fase < 0.8:
                    for xx in (x, x + 1):
                        a[y, xx, :3] = BIANCO
                        a[y, xx, 3] = 255
        # la nuvola di schiuma: palle che nascono in basso, salgono un poco e si gonfiano, poi spariscono
        n = max(3, larga // 4)
        for j in range(n):
            for g in range(2):
                fase = ((f / float(N)) + _h(seme, j, 12) + g * 0.5) % 1.0
                gx = cx - larga / 2.0 + (j + 0.5) * larga / float(n) + (_h(seme, j, g, 11) - 0.5) * 3
                r_ = max(1.2, larga / 10.0) * (0.5 + 0.6 * _h(seme, j, g, 13) + 0.5 * np.sin(np.pi * fase))
                gy = yb + 1 - fase * max(3, alta * 0.12) + _h(seme, j, g, 14) * 2
                _blob(a, gx, gy, r_ * 1.2, r_, BIANCO)
        if not schiuma:
            for j in range(2):
                fase = ((f / float(N)) + j * 0.5) % 1.0
                _blob(a, cx + (j - 0.5) * 3, yb - fase * 3, 1.5 + fase, 1.2 + fase * 0.6, BIANCO)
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
    for k, (a_, b_) in enumerate([(x0 + 2, x1 - 20), (x1 - 9, x1 - 2)]):
        xc = (a_ + b_) / 2.0
        larga = b_ - a_ + 1
        fine = next(y for y in range(175, C.shape[0]) if not acq[y, int(xc)])
        pozza = next(y for y in range(fine, C.shape[0]) if acq[y, int(xc)])
        alta = pozza + 1 - bordo
        zona = C[pozza + 3:pozza + 8, int(xc) - 6:int(xc) + 7].reshape(-1, 3)
        v_, n_ = np.unique(zona, axis=0, return_counts=True)
        lago_ = tuple(int(q) for q in v_[n_.argmax()])
        fot, piede = cascata(larga, alta, k, schiuma=(k == 0), lago=lago_)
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
