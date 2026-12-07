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


def _mischia(a, y, x, c, al):
    """il colore c sopra il pixel (y, x) di a, con l'opacita' al (0-255); su un pixel vuoto resta mezzo trasparente"""
    H_, W_ = a.shape[:2]
    if not (0 <= y < H_ and 0 <= x < W_) or al <= 0:
        return
    A, B = min(255.0, al) / 255.0, a[y, x, 3] / 255.0
    o = A + B * (1 - A)
    a[y, x, :3] = (np.array(c, float) * A + a[y, x, :3] * B * (1 - A)) / o
    a[y, x, 3] = o * 255


RIVA_COL = (130, 210, 201)          # l'acqua bassa del fiume che si gonfia sul bordo (acque.PAL, la fascia chiara)
# la cascata come le cadute della fontana di pietra (le vasche a gradini, strumenti/livelli/acqua/pezzi_anim.py, che a
# Bru piaceva): gli stessi cinque toni d'acqua (dal riflesso al piu' scuro) e il contorno scuro della pietra, coi blu
# del nostro fiume
LUCE, CHIARO = (212, 255, 242), (130, 210, 201)
TONI = [LUCE, CHIARO, BLU, BLU_SCURO, ORLO]
CONTORNO = (73, 106, 104)            # lo scuro della rupe: il contorno dell'acqua contro la pietra (come la fontana)
PASSO_TRAMA = 2                      # quanto scende la trama a fotogramma (la fontana: 1, ma era alta 10 pixel)
# le fasce del flusso (Slynyrd, "Pixelblog 10 - Water in Motion": "bands that sag and darken as they move downward.
# Eventually the bands break apart as they reach the bottom"): una ogni D_FASCE righe, scendono di VEL_FASCE pixel a
# fotogramma (N * VEL_FASCE e' un multiplo di D_FASCE: il giro torna); ogni volta che una fascia arriva in fondo, lo
# spruzzo salta ("make sure it loops in sync with the flow")
D_FASCE, VEL_FASCE = 12, 3


def trama_fontana(larga, P, seme, fasce=True):
    """la trama della caduta, alta P righe (si ripete): i trattini verticali chiari, scuri e piu' scuri uno accanto
    all'altro, spezzati (come la caduta della fontana), piu' scuri a destra (l'ombra) e piu' chiari a sinistra (la luce);
    una fascia chiara di due righe, mossa di un pixel, con le schegge chiare sopra e sotto (l'acqua che si rompe e
    scende); mezzo giro dopo una fascia piu' debole. Indici in TONI"""
    T = np.full((P, larga), 2, int)
    x, k = 0, 0
    while x < larga:
        u = x / float(max(1, larga - 1))
        if fasce:
            w = 1 if _h(seme, k, 1) < 0.55 else 2
            r = _h(seme, k, 2)
            pl, pd, px = max(0.0, 0.34 - 0.4 * u), 0.22 + 0.33 * u, 0.06 + 0.2 * u
        else:
            # sotto le fasce di Slynyrd il corpo e' calmo: niente trattini chiari, scuri radi e larghi due pixel
            w = 2
            r = _h(seme, k, 2)
            pl, pd, px = 0.0, 0.16 + 0.3 * u, 0.03 + 0.1 * u
        t = 1 if r < pl else 3 if r < pl + pd else 4 if r < pl + pd + px else 2
        if t != 2:
            y, fatto = int(_h(seme, k, 3) * P), 0
            while fatto < P:
                l = 6 + int(_h(seme, k, fatto, 4) * 12)
                g = 2 + int(_h(seme, k, fatto, 5) * 6)
                for j in range(l):
                    T[(y + j) % P, x:x + w] = t
                y += l + g
                fatto += l + g
        x += w + (1 if _h(seme, k, 6) < 0.45 else 0)
        k += 1
    if not fasce:
        return T
    # le fasce non sono righe dritte: un po' curve (in mezzo l'acqua scende prima) e spezzate a gruppi di colonne,
    # ogni gruppo un pixel piu' su o piu' giu'
    gruppi, x, k = [], 0, 0
    while x < larga:
        w = 2 + int(_h(seme, k, 14) * 3)
        gruppi.append((x, min(larga, x + w), k))
        x += w
        k += 1
    b = int(_h(seme, 7) * P)
    b2 = (b + P // 2) % P
    for (x0, x1, k) in gruppi:
        e = ((x0 + x1 - 1) / 2.0 - (larga - 1) / 2.0) / (larga / 2.0 + 1)
        curva = int(round((1.6 if larga > 12 else 0.0) * (1 - e * e)))
        o = curva + (1 if _h(seme, k, 8) < 0.3 else 0) - (1 if _h(seme, k, 15) < 0.15 else 0)
        rotta = _h(seme, k, 16) < 0.12                 # qui la fascia si rompe: solo il chiaro
        for x in range(x0, x1):
            yy = (b + o) % P
            if _h(seme, x, 9) < 0.5:
                T[(yy - 1) % P, x] = 1
            T[yy, x] = 1 if rotta or _h(seme, x, 10) > 0.85 else 0
            T[(yy + 1) % P, x] = 1 if rotta or _h(seme, x, 11) > 0.7 else 0
            if T[(yy + 2) % P, x] not in (3, 4):
                T[(yy + 2) % P, x] = 1
            if _h(seme, x, 12) < 0.6:
                T[(b2 + o + (1 if _h(seme, x, 13) < 0.3 else 0)) % P, x] = 1
    return T


def cascata(larga, alta, seme=0, sopra=SOPRA, schiuma=True, lago=(120, 200, 210)):
    """i fotogrammi di una cascata larga 'larga', alta 'alta' (dal bordo al lago), con 'sopra' righe prima del bordo.
    Come le cadute della fontana di pietra (Bru: "prendi esempio dall'animazione che avevi fatto sulla fontana di
    pietra"): la trama dei trattini verticali e delle fasce chiare SCORRE in giu' (le fasce scendono come ondate), il
    contorno scuro della pietra ai fianchi, in fondo la fascia chiara piu' larga della caduta e gli spruzzi che
    tremano di un pixel (ogni pixel prende quello accanto, a destra o a sinistra, e cambia ogni due fotogrammi).
    La sagoma resta quella di prima (Bru: "troppo squadrata"): la lingua del fiume sul bordo, le spalle tonde, i
    fianchi che ondeggiano e si aprono a ventaglio. Prima del bordo il fiume accelera; la roccia accanto e' bagnata;
    sul lago la pozza rimescolata, la schiuma, la nebbiolina, l'onda e i pezzetti di schiuma. Torna fotogrammi e piede"""
    sotto = max(6, larga // 3 + 3) if schiuma else 4
    fuori = max(5, larga // 3)
    W_, H_ = larga + 2 * fuori, sopra + alta + sotto
    cx = (W_ - 1) / 2.0
    yb = sopra + alta
    P = N * PASSO_TRAMA
    T = trama_fontana(larga, P, seme, fasce=False)
    bocca = 3 if larga > 12 else 1
    fi_s, fi_d = 2 * np.pi * _h(seme, 24), 2 * np.pi * _h(seme, 25)
    grande = larga > 12

    def fianchi(y, f):
        """di quanto rientra il velo a sinistra e a destra (negativo: esce) alla riga y, al fotogramma f"""
        v = y / float(max(1, alta))
        apre = (3.5 if grande else 1.5) * v ** 1.6
        A = (0.5 + 1.1 * v) if grande else (0.3 + 0.6 * v)
        ms = int(round(-apre + A * np.sin(2 * np.pi * (y / 13.0 - f / float(N)) + fi_s)))
        md = int(round(-apre + A * np.sin(2 * np.pi * (y / 11.0 - f / float(N)) + fi_d)))
        if y < 3:                                    # le spalle tonde
            ms, md = max(ms, (2, 1, 0)[y]), max(md, (2, 1, 0)[y])
        return ms, md

    def lingua(x):
        """quante righe sotto lo spigolo arriva ancora la superficie del fiume (piu' in mezzo)"""
        e = (x - (larga - 1) / 2.0) / ((larga + 1) / 2.0)
        return int(round((2.6 if grande else 1.0) * max(0.0, 1 - e * e)))

    def fascia(x, y, f):
        """il tono della fascia che passa per (x, y) al fotogramma f, o None: si incurva di piu' scendendo (le punte
        restano su), si scurisce (il riflesso, poi il chiaro) e in fondo si rompe a pezzi e poi a puntini; i pezzi
        rotti restano gli stessi mentre la fascia scende (dipendono dalla fascia, non dalla riga)"""
        v = y / float(max(1, alta))
        e = (x - (larga - 1) / 2.0) / (larga / 2.0 + 1)
        sag = int(round(((1.4 + 4.2 * v) if grande else 0.4 + 1.0 * v) * (1 - e * e)))
        q = (y - sag) - f * VEL_FASCE
        p, idb = q % D_FASCE, q // D_FASCE
        if v < 0.3:
            return 0 if p == 0 else 1 if p == 1 else None
        if v < 0.6:
            return 1 if p == 0 else None
        if v < 0.82:
            return 1 if p == 0 and _h(seme, idb, x // 2, 29) < 0.75 else None
        return 1 if p == 0 and _h(seme, idb, x // 3, 30) < 0.3 else None
    # gli spruzzi in fondo (la fontana: SPRUZZI): un disegno fermo di chiari, e ogni fotogramma ogni pixel prende il
    # vicino a destra o a sinistra; piu' largo della caduta, piu' fitto di luce in mezzo
    alto_s = (6 if grande else 3)
    largo_s = larga + (2 * 4 + 4 if grande else 4)
    sx0 = int(round(cx - largo_s / 2.0))
    spr = np.full((alto_s + 3, largo_s), -1, int)
    for yy in range(alto_s + 3):
        for xx in range(largo_s):
            e = abs((xx - (largo_s - 1) / 2.0) / (largo_s / 2.0))
            q = yy / float(alto_s)                      # 0 in alto, 1 al pelo dell'acqua
            if e > 0.55 + 0.45 * min(1.0, q) or (q > 1 and e > 0.95 - 0.15 * (q - 1) * 3):
                continue
            r = _h(seme, xx, yy, 26)
            spr[yy, xx] = 0 if r < 0.35 + 0.3 * (1 - e) else 1 if r < 0.75 else 2
    fot = []
    for f in range(N):
        a = np.zeros((H_, W_, 4))
        # il fiume prima del bordo: l'acqua accelera verso il labbro
        for j in range(larga // 2):
            x = int(_h(seme, j, 4) * (larga - 2))
            y = (int(_h(seme, j, 5) * sopra * 2) + f * 2) % (sopra * 2) - sopra
            if 0 <= y < sopra:
                q = y / float(sopra)
                if _h(seme, j, 15) < 0.3 + 0.7 * q:
                    w = 2 + int(_h(seme, j, 16) * 2)
                    for xx in range(x, min(larga, x + w)):
                        _mischia(a, y, xx + fuori, BIANCO, 110 + 145 * q)
        for x in range(larga):
            _mischia(a, sopra - 2, x + fuori, BIANCO, 70)
            _mischia(a, sopra - 1, x + fuori, BIANCO, 120)
        for y in range(alta):
            v = y / float(max(1, alta))
            ms, md = fianchi(y, f)
            for dx, al in ((1, 90), (2, 45), (3, 18)):            # la roccia bagnata ai lati
                for x in (ms - dx, larga - md - 1 + dx):
                    _mischia(a, sopra + y, x + fuori, ORLO, al * (0.55 + 0.45 * v))
            for x in range(ms, larga - md):
                xx = min(larga - 1, max(0, x))
                lt = lingua(xx)
                if y < lt:
                    col = RIVA_COL                         # la superficie che si gonfia oltre lo spigolo
                elif y == lt:
                    col = BIANCO                           # il labbro, curvo
                elif y == lt + 1:
                    col = LUCE
                else:
                    t = T[(y - f * PASSO_TRAMA) % P, xx]
                    dd = larga - 1 - md - x
                    if dd < max(2, larga // 10) and t in (0, 1, 2):
                        t = 3                              # l'ombra a destra (la luce viene da sinistra)
                    if y - lt - 2 < bocca:
                        # la bocca (Slynyrd: "brighter with lots of reflections"): riflessi che brillano
                        r = _h(seme, xx, y, f // 2, 28)
                        t = 0 if r < 0.35 else 1 if r < 0.8 else t
                    else:
                        fb = fascia(xx, y, f)
                        if fb is not None:
                            t = fb
                    col = TONI[t]
                if (x == ms or x == larga - md - 1) and y > lt:
                    col = CONTORNO                         # il contorno contro la pietra, come la fontana
                px_ = x + fuori
                if 0 <= px_ < W_:
                    a[sopra + y, px_, :3] = col
                    a[sopra + y, px_, 3] = 255
        # la cresta di schiuma sul labbro: piccoli ciuffi bianchi che si accendono e si spengono
        for j in range(max(1, larga // 4)):
            x = int(_h(seme, j, f // 2, 32) * larga)
            y = sopra + lingua(min(larga - 1, x)) - 1
            r_ = 0.7 + 0.6 * _h(seme, j, f // 2, 33)
            _blob(a, x + fuori, y, r_ * 1.3, r_, BIANCO)
        if schiuma:
            # la pozza rimescolata, del colore del lago, coi veli bianchi che sfumano: nessun contorno
            for yy in range(yb - 2, H_):
                for xx in range(W_):
                    e = ((xx - cx) / (W_ / 2.0)) ** 2 + ((yy - (yb + 1)) / float(sotto)) ** 2
                    if e < 1:
                        a[yy, xx, :3] = lago
                        a[yy, xx, 3] = 255 if e < 0.55 else int(255 * (1 - e) / 0.45)
                    if e < 0.6:
                        al = int(110 * (1 - e / 0.6))
                        a[yy, xx, :3] = (np.array(lago) * (255 - al) + np.array(BIANCO) * al) / 255.0
            for j in range(2):                        # l'onda sul lago: bianca, si allarga e svanisce
                r = ((f + j * N // 2) % N) / float(N)
                rx, ry = largo_s / 2.0 + r * fuori, 3 + r * (sotto - 5)
                for xx in range(W_):
                    e = (xx - cx) / rx
                    if abs(e) < 1 and (abs(e) > 0.35 or r > 0.5):
                        y = int(round(yb + 2 + ry * np.sqrt(1 - e * e)))
                        if y < H_ and a[y, xx, 3] > 0:
                            _mischia(a, y, xx, BIANCO, 220 * (1 - r))
            for j in range(6):                        # i pezzetti di schiuma che se ne vanno sul lago
                fase = ((f / float(N)) + _h(seme, j, 17)) % 1.0
                ang = (_h(seme, j, 18) - 0.5) * 2.6
                dx = np.sin(ang) * (largo_s / 2.0 + fase * fuori)
                dy = np.cos(ang) * (2 + fase * (sotto - 3))
                x, y = int(round(cx + dx)), int(round(yb + 1 + dy))
                if 0 <= y < H_ and 0 <= x < W_ - 1 and fase < 0.8:
                    for xx in (x, x + 1):
                        a[y, xx, :3] = BIANCO
                        a[y, xx, 3] = 255
        # gli spruzzi che tremano (come la fontana): ogni pixel prende il vicino, a destra o a sinistra
        f2 = f // 2
        for yy in range(spr.shape[0]):
            for xx in range(largo_s):
                if spr[yy, xx] < 0:
                    continue
                xs = xx + ((xx * 7 + yy * 3 + f2) % 3) - 1
                t = spr[yy, xs] if 0 <= xs < largo_s and spr[yy, xs] >= 0 else spr[yy, xx]
                y, x = yb - alto_s + yy, sx0 + xx
                if 0 <= y < H_ and 0 <= x < W_:
                    a[y, x, :3] = TONI[t]
                    a[y, x, 3] = 255
        # la fascia chiara al pelo dell'acqua, piu' larga della caduta (la fontana: la riga chiara sotto la caduta)
        for xx in range(largo_s + 2):
            e = abs((xx - (largo_s + 1) / 2.0) / ((largo_s + 2) / 2.0))
            if e < 0.95 and _h(seme, xx, 27) < 0.9 - 0.4 * e:
                y, x = yb + 1, sx0 - 1 + xx
                if 0 <= y < H_ and 0 <= x < W_:
                    a[y, x, :3] = LUCE
                    a[y, x, 3] = 255
        # un po' di schiuma che sale dagli spruzzi: poche palle piccole che si gonfiano e spariscono
        n = max(3, largo_s // 5) if schiuma else 1
        for j in range(n):
            u = (j + 0.5) / float(n)
            campana = 1 - (2 * u - 1) ** 2
            fase = ((f / float(N)) + _h(seme, j, 12)) % 1.0
            gx = sx0 + u * largo_s + (_h(seme, j, 11) - 0.5) * 2
            r_ = (1.0 + 1.2 * campana) * (0.6 + 0.5 * np.sin(np.pi * fase)) if grande else 0.9
            gy = yb - alto_s + 1 - fase * (3 + 3 * campana)
            _blob(a, gx, gy, r_ * 1.2, r_, BIANCO)
        # la nebbiolina: sbuffi bianchi trasparenti che salgono dalla base, si allargano e svaniscono
        for j in range(max(3, larga // 4)):
            fase = ((f / float(N)) + _h(seme, j, 20)) % 1.0
            gx = cx + (_h(seme, j, 21) - 0.5) * (larga + fuori)
            gy = yb - 2 - fase * max(4, alta * 0.3)
            r_ = 1.5 + fase * max(2.0, larga / 7.0)
            al = 70 * (1 - fase) * min(1.0, fase * 5)
            for y in range(int(gy - r_), int(gy + r_) + 1):
                for x in range(int(gx - r_ * 1.3), int(gx + r_ * 1.3) + 1):
                    if ((x - gx) / (r_ * 1.3)) ** 2 + ((y - gy) / r_) ** 2 <= 1:
                        _mischia(a, y, x, BIANCO, al)
        # gli spruzzi a tempo col flusso: ogni volta che una fascia arriva in fondo (ogni D_FASCE / VEL_FASCE
        # fotogrammi) saltano su delle gocce, che volano di lato e ricadono
        giro = D_FASCE // VEL_FASCE
        b_, eta = f // giro, f % giro
        for j in range(4 if schiuma else 2):
            lato = -1 if j % 2 == 0 else 1
            x0_ = cx + lato * (0.15 + 0.35 * _h(seme, b_, j, 31)) * largo_s
            x = int(round(x0_ + lato * (1 + eta * (1.0 + _h(seme, b_, j, 34)))))
            alto_ = 3 + 3 * _h(seme, b_, j, 23) if schiuma else 2
            y = int(round(yb - alto_s + 1 - alto_ * np.sin(np.pi * (eta + 0.5) / giro)))
            if 0 <= y < H_ and 0 <= x < W_:
                a[y, x, :3] = BIANCO
                a[y, x, 3] = 255
                if schiuma and eta < giro - 1 and x + 1 < W_:
                    a[y, x + 1, :3] = LUCE
                    a[y, x + 1, 3] = 255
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
    # i massi sul bordo e il sassolino in fondo (lago_albero.RIVA) stanno davanti alla cascata: dove sono pieni,
    # la cascata non si vede (l'acqua esce da dietro i massi, come nel riferimento 147)
    davanti = np.zeros(C.shape[:2], bool)
    sasso = None
    for (f_, x_, y_) in la.RIVA:
        if 1060 <= x_ <= 1200 and 195 <= y_ <= 300:
            m = np.asarray(Image.open(os.path.join(LIV, f_)).convert('RGBA'))[..., 3] > 0
            px, py = la._piede(f_)
            Y0, X0 = y_ - py, x_ - px
            davanti[Y0:Y0 + m.shape[0], X0:X0 + m.shape[1]] |= m
            if 'masso_bagnato' in f_:
                sasso = (m, Y0, X0, y_)

    def taglia(fot, x0, y0):
        """dove i sassi stanno davanti la cascata non si vede; sul velo (sotto il bordo) l'acqua che sbatte sulla cima
        di un sasso schizza bianca (tremola), e appena sotto il sasso, dove l'acqua gli gira attorno, c'e' la sua ombra"""
        h_, w_ = fot[0].shape[:2]
        cut = np.zeros((h_, w_), bool)
        c_ = davanti[y0:y0 + h_, x0:x0 + w_]
        cut[:c_.shape[0], :c_.shape[1]] = c_
        sotto_ = np.zeros_like(cut)
        for d in (1, 2, 3):
            sotto_[d:] |= cut[:-d]
        velo = np.zeros_like(cut)
        velo[SOPRA + 10:] = True                       # sotto il labbro e le spalle dei massi del bordo
        for f, a in enumerate(fot):
            acqua = (a[..., 3] > 200) & ~cut & velo
            # le cime dei sassi che l'acqua colpisce: a gruppi (un sasso per gruppo), e sopra ognuna un ciuffo di
            # schiuma a palle che tremano, non un contorno
            cime = []
            for xx in range(w_):
                col = np.nonzero(cut[:, xx] & velo[:, xx])[0]
                if len(col) and col[0] > 0 and acqua[col[0] - 1, xx]:
                    cime.append((xx, col[0]))
            gruppi = []
            for (xx, yy) in cime:
                if gruppi and xx - gruppi[-1][-1][0] <= 1 and abs(yy - gruppi[-1][-1][1]) <= 3:
                    gruppi[-1].append((xx, yy))
                else:
                    gruppi.append([(xx, yy)])
            for g_ in gruppi:
                gx = (g_[0][0] + g_[-1][0]) / 2.0
                gy = min(q[1] for q in g_)
                b = np.zeros(a.shape)
                for k in range(3):
                    r_ = 0.9 + 0.5 * abs(np.sin(np.pi * (f / float(N) + 0.33 * k)))
                    _blob(b, gx + (k - 1) * 1.8, gy - 1 - (k % 2), r_ * 1.2, r_, BIANCO)
                m_ = (b[..., 3] > 0) & acqua
                a[m_, :3] = BIANCO
            for (yy, xx) in zip(*np.nonzero(acqua & sotto_)):
                if not np.all(a[yy, xx, :3] == BIANCO):
                    a[yy, xx, :3] = BLU_SCURO
            a[cut, 3] = 0
        return fot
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
        X, Y = a_ - (fot[0].shape[1] - larga) // 2, bordo - SOPRA
        salva(nome, taglia(fot, X, Y), piede, X, Y)
        print(nome, larga, 'x', alta, 'a', xc, 'bordo', bordo, x0, x1)
    # dove il fiume urta il masso che divide la cascata: la schiuma attorno (un anello bianco che tremola, sul fiume
    # prima del bordo), sotto il masso (il piede un pixel sopra il suo)
    if sasso is not None:
        m, Y0, X0, yp = sasso
        pad = 3
        M = np.pad(m, pad)

        def gonfia(q, n):
            for _ in range(n):
                z = np.pad(q, 1)
                q = q | z[:-2, 1:-1] | z[2:, 1:-1] | z[1:-1, :-2] | z[1:-1, 2:]
            return q
        # solo a monte (sopra il mezzo del masso) e a ciuffi: macchie 2x2 piene che nascono e spariscono, non un
        # contorno; l'acqua si gonfia contro il masso
        cy_ = np.nonzero(M.any(1))[0].mean()
        anello = gonfia(M, 2) & ~M
        fot = []
        for f in range(N):
            a = np.zeros(M.shape + (4,))
            for k in range(7):
                fase = ((f / float(N)) + _h(k, 32)) % 1.0
                cand = [(yy, xx) for (yy, xx) in zip(*np.nonzero(anello)) if yy < cy_]
                yy, xx = cand[int(_h(k, 33) * len(cand))]
                Ym, Xm = Y0 - pad + yy, X0 - pad + xx
                if fase > 0.75 or Ym >= bordo or not acq[Ym, Xm]:
                    continue
                r_ = 0.9 + 0.6 * np.sin(np.pi * fase / 0.75)
                _blob(a, xx + 0.5, yy + 0.5 - fase * 1.5, r_ * 1.2, r_, BIANCO)
            a[M] = 0
            fot.append(a)
        piede = (M.shape[1] // 2, yp - 1 - (Y0 - pad))
        salva(CASCATA.replace('.png', '_masso.png'), fot, piede, X0 - pad, Y0 - pad)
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


# la corrente del fiume di sopra (Bru: "pensa alla continuita' del flusso dell'acqua"): nel gioco il fiume dell'albero
# era fermo e si muoveva solo la cascata. Un pezzo a fotogrammi sopra il fiume, sotto tutti gli altri: le creste come
# nel ruscello (nascono da un punto, si aprono ad arco con le punte indietro, si rompono e spariscono) che vanno a valle
# lungo il filo del fiume (lago_albero.FIUME) e corrono piu' veloci verso il bordo; qualche luccichio del sole
CORRENTE = 'pezzi/pianure/lago_luci_fiume.png'
N_COR, MS_COR = 20, 90
CRESTA = [[(0, 0, 2)],
          [(-1, 0, 1), (0, 0, 2), (1, 0, 1)],
          [(-2, -1, 1), (-1, 0, 2), (0, 0, 2), (1, 0, 2), (2, -1, 1)],
          [(-3, -1, 1), (-2, -1, 1), (2, -1, 1), (3, -1, 1)],
          [(-3, -2, 0), (3, -2, 0)]]
COL_COR = [(130, 210, 201), (184, 246, 236), (212, 255, 242)]


def corrente():
    import acque
    import lago_albero as la
    img = np.asarray(Image.open(os.path.join(LIV, 'albero.png')).convert('RGB')).astype(int)
    H = img.shape[0]
    acq = np.zeros(img.shape[:2], bool)
    for c in acque.PAL.reshape(-1, 3):
        acq |= np.all(img == c, -1)
    lin, u = rr.curva(la.FIUME)
    tg = np.gradient(lin, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    D, S, V = rr.campo(lin, u, 45, H, 0)
    xc = int(round(la.FIUME[-1][0]))
    bordo = next(y for y in range(175, H) if not acq[y, xc])
    yy = np.mgrid[0:H, 0:img.shape[1]][0]
    m = acq & (D < 40) & (yy < bordo - 6)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    prof = np.zeros(m.shape, int)
    prof[y0:y1, x0:x1] = acque.distanza(m[y0:y1, x0:x1], 12)
    smax = S[m].max()
    cand = list(zip(*np.nonzero(m & (prof >= 4))))
    K = int(m.sum()) // 100
    fot = [np.zeros((y1 - y0, x1 - x0, 4)) for _ in range(N_COR)]

    def punto(ss, dd):
        k_ = int(min(len(lin) - 1, max(0, round(ss))))
        return (int(round(lin[k_, 0] - tg[k_, 1] * dd)), int(round(lin[k_, 1] + tg[k_, 0] * dd)))
    for k in range(K):
        y, x = cand[int(_h(k, 51) * len(cand))]
        s0, d0 = S[y, x], V[y, x]
        nasce = int(_h(k, 52) * N_COR)
        vel = 1.2 + 0.6 * _h(k, 53)                                  # pixel a fotogramma: come il ruscello
        vel *= 1 + 1.6 * max(0.0, (s0 - (smax - 45)) / 45.0)          # verso il bordo corre come la cascata
        for f in range(N_COR):
            eta = (f - nasce) % N_COR
            fase = eta // 2
            if fase >= len(CRESTA):
                continue
            ss = s0 + vel * eta
            for (a, w, c) in CRESTA[fase]:
                px, py = punto(ss + w, d0 + a)
                if 0 <= py < H and 0 <= px < img.shape[1] and m[py, px] and prof[py, px] >= 1:
                    fot[f][py - y0, px - x0, :3] = COL_COR[c]
                    fot[f][py - y0, px - x0, 3] = 255
    # i luccichii del sole: punti, trattini e stelle, dove l'acqua e' fonda
    fondi = list(zip(*np.nonzero(m & (prof >= 6))))
    for k in range(14):
        y, x = fondi[int(_h(k, 54) * len(fondi))]
        nasce = int(_h(k, 55) * N_COR)
        forma = [(0, 0)] if _h(k, 56) < 0.4 else [(0, 0), (-1, 0), (1, 0)] if _h(k, 56) < 0.75 else \
            [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]
        for f in range(N_COR):
            eta = (f - nasce) % N_COR
            if eta >= 4:
                continue
            for (dx, dy) in (forma if eta in (1, 2) else [(0, 0)]):
                if m[y + dy, x + dx]:
                    fot[f][y + dy - y0, x + dx - x0, :3] = (255, 255, 246) if (dx, dy) == (0, 0) else (214, 255, 244)
                    fot[f][y + dy - y0, x + dx - x0, 3] = 255
    nome = os.path.join(LIV, CORRENTE)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if p[0] != CORRENTE] + [[CORRENTE, int(x0), int(y0), 0, 0]]
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz = json.load(open(fz, encoding='utf-8'))
    pz['animati'][CORRENTE] = {'file': CORRENTE.replace('.png', '_fotogrammi.png'), 'n': N_COR, 'ms': MS_COR}
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    print('corrente: creste', K, 'riquadro', x0, y0, x1, y1)


# l'acqua del lago attorno alla cascata che ondeggia, come le vasche della fontana di pietra e la pozza coi sassi
# (strumenti/livelli/acqua/pezzi_anim.py: ondeggia): ogni riga dell'acqua si sposta di -1, 0 o +1 pixel, un'onda che
# scende piano; un pezzo a fotogrammi presa dalla mappa finita, sotto tutti gli altri
ONDE = 'pezzi/pianure/lago_luci_onde.png'
N_ONDE, MS_ONDE = 24, 110


def onde():
    import acque
    img = np.asarray(Image.open(os.path.join(LIV, 'albero.png')).convert('RGB')).astype(int)
    acq = np.zeros(img.shape[:2], bool)
    for c in acque.PAL.reshape(-1, 3):
        acq |= np.all(img == c, -1)
    pz = json.load(open(os.path.join(LIV, 'albero_pezzi.json'), encoding='utf-8'))['pezzi']
    c_ = [p for p in pz if p[0] == CASCATA][0]
    cx, cy = c_[1], c_[2] - 6                         # il piede della cascata: in fondo al suo pezzo
    yy, xx = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    zona = acq & (((xx - cx) / 46.0) ** 2 + ((yy - cy) / 18.0) ** 2 < 1)
    ys, xs = np.nonzero(zona)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    dentro = zona[y0:y1, x0:x1]
    src = img[y0:y1, x0:x1]
    H_, W_ = dentro.shape
    fot = []
    for f in range(N_ONDE):
        o = np.zeros((H_, W_, 4))
        o[..., :3] = src
        o[..., 3] = np.where(dentro, 255, 0)
        for y in range(H_):
            d = int(np.floor(np.sin(2 * np.pi * (y / 5.0 - f / float(N_ONDE))) + 0.5))
            if d == 0:
                continue
            for x in range(W_):
                xs_ = x + d
                if dentro[y, x] and 0 <= xs_ < W_ and dentro[y, xs_]:
                    o[y, x, :3] = src[y, xs_]
        fot.append(o)
    nome = os.path.join(LIV, ONDE)
    rr._salva(fot[0], nome)
    rr._salva(np.concatenate(fot, 1), nome.replace('.png', '_fotogrammi.png'))
    fp = os.path.join(LIV, 'albero_pezzi.json')
    pj = json.load(open(fp, encoding='utf-8'))
    pj['pezzi'] = [p for p in pj['pezzi'] if p[0] != ONDE] + [[ONDE, int(x0), int(y0), 0, 0]]
    with open(fp, 'w', encoding='utf-8') as fo:
        json.dump(pj, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    fz = os.path.join(LIV, 'albero.json')
    pz_ = json.load(open(fz, encoding='utf-8'))
    pz_['animati'][ONDE] = {'file': ONDE.replace('.png', '_fotogrammi.png'), 'n': N_ONDE, 'ms': MS_ONDE}
    with open(fz, 'w', encoding='utf-8') as fo:
        json.dump(pz_, fo, indent=1, ensure_ascii=False)
        fo.write('\n')
    print('onde: riquadro', x0, y0, x1, y1)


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
    corrente()
    onde()
    # i fiori solo sul prato: quelli rimasti dove ora c'e' la rupe (o l'acqua) se ne vanno
    C_ = np.asarray(Image.open(os.path.join(LIV, 'albero.png')).convert('RGB')).astype(int)
    pr = on._indici(C_) >= 0
    ff = os.path.join(LIV, 'albero_fiori.json')
    fj = json.load(open(ff, encoding='utf-8'))
    fj['fiori'] = [f for f in fj['fiori'] if pr[f[1], f[0]]]
    with open(ff, 'w') as f:
        json.dump(fj, f)
