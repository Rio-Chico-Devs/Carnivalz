"""I corridoi a destra e a sinistra dei corridoi di Edge III headquarters, dai quattro disegni di Bru (dicembre 2026:
"ecco sezioni verso destra e sinistra del corridoio con le piante").

Uso: /usr/bin/python3 -I strumenti/livelli/ali.py PORTA_ROSSA SVOLTA DESTRA SINISTRA [anteprime] (i disegni non
sono nel repo; 4 min), o ali.py --passi [anteprime]: pezzi, passi, specchio e json dalle mappe gia' scritte (dopo
aver importato ritocchi dell'editor nelle mappe).

- base_ala_destra, "Il corridoio a destra": dritto, dal bordo destro dei corridoi (base_corridoi) alla svolta;
- base_svolta, "La svolta": il corridoio gira in su;
- base_porta_rossa, "La porta rossa": il corridoio sale alla porta con l'occhio rosso (chiusa);
- base_ala_sinistra, "Il corridoio a sinistra": dal bordo sinistro dei corridoi, scende di un gradino e continua a
  sinistra (per ora chiuso).

Si ricalcano insieme come le altre sale (base.ricalca), poi ogni colore vicino a uno dei corridoi e delle due hall
(hall.py) prende quello, cosi' muri, pavimento, oro e piante sono gli stessi toni; le facce lisce (pavimento lucido,
pareti sfumate) a fasce nette (`liscia`). Pezzi, passi e specchio come in hall.py. Prove: --cache D32 D33 D34 D35
CACHE.npz (solo il ricalco), poi --da-cache CACHE.npz D32 D33 D34 D35 [anteprime].
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as bs  # noqa: E402
import hall as hl  # noqa: E402

ART = bs.ART
W, H = bs.W, bs.H
SCENE = ['base_porta_rossa', 'base_svolta', 'base_ala_destra', 'base_ala_sinistra']   # i disegni, in ordine
FONTE = 'ali.py'
NOTA = 'Ai lati dei corridoi di Edge III headquarters'
NOMI_IT = {'base_porta_rossa': 'La porta rossa', 'base_svolta': 'La svolta', 'base_ala_destra': 'Il corridoio a destra',
           'base_ala_sinistra': 'Il corridoio a sinistra'}
SEMI = {'base_porta_rossa': [(672, 600)], 'base_svolta': [(300, 420)], 'base_ala_destra': [(672, 420)],
        'base_ala_sinistra': [(300, 530)]}
VERSO = {n: [0, 1] for n in SCENE}
# dove Lei cammina (i piedi): fino al piede dei muri di fondo, 16 px dai muri di lato
PAVIMENTO = {
    'base_porta_rossa': [[(536, 256), (810, 256), (810, 756), (536, 756)]],
    'base_svolta': [[(0, 327), (951, 327), (1022, 300), (1022, 0), (1160, 0), (1160, 499), (0, 499)]],
    'base_ala_destra': [[(0, 327), (1344, 327), (1344, 499), (0, 499)]],
    'base_ala_sinistra': [[(0, 474), (550, 474), (603, 446), (603, 203), (1344, 203), (1344, 292), (790, 292),
                           (741, 318), (741, 595), (200, 595), (200, 575), (0, 575)]],
}
# il pavimento intero, per lo specchio (fino ai muri)
SPECCHIO = {
    'base_porta_rossa': [[(507, 247), (837, 247), (837, 292), (827, 300), (827, 756), (520, 756), (520, 300),
                          (507, 292)]],
    'base_svolta': [[(0, 325), (951, 325), (1005, 299), (1005, 0), (1176, 0), (1176, 502), (0, 502)]],
    'base_ala_destra': [[(0, 325), (1344, 325), (1344, 502), (0, 502)]],
    'base_ala_sinistra': [[(0, 470), (552, 470), (587, 447), (587, 197), (1344, 197), (1344, 295), (790, 295),
                           (757, 320), (757, 597), (200, 597), (200, 577), (0, 577)]],
}
# i piedi delle colonne sui muri di fondo
COLONNE = {
    'base_porta_rossa': [],
    'base_svolta': [[172, 318, 206, 338], [427, 318, 461, 338], [917, 318, 951, 338]],
    'base_ala_destra': [[172, 318, 206, 338], [427, 318, 461, 338], [884, 318, 919, 338], [1139, 318, 1176, 338]],
    'base_ala_sinistra': [[172, 462, 206, 488], [427, 462, 461, 488], [884, 188, 919, 210], [1139, 188, 1176, 210]],
}
# dove il pavimento e' libero (i suoi colori non sono dei mobili)
CAMPIONI = {
    'base_porta_rossa': [(560, 260, 790, 460), (570, 600, 780, 745)],
    'base_svolta': [(220, 345, 480, 495), (620, 350, 900, 495), (1030, 30, 1150, 300)],
    'base_ala_destra': [(220, 345, 480, 495), (620, 350, 1300, 495)],
    'base_ala_sinistra': [(220, 495, 450, 590), (630, 380, 700, 590), (800, 215, 1150, 290)],
}
M = hl.M
MOBILI = {
    'base_porta_rossa': {'pianta_sx': M((521, 468, 564, 576), D=26), 'pianta_dx': M((780, 468, 827, 576), D=26)},
    'base_svolta': {'fioriera': M((503, 284, 600, 350), D=20, pezzo=False)},
    'base_ala_destra': {'fioriera': M((503, 284, 600, 350), D=20, pezzo=False),
                        'panca': M((756, 302, 840, 342), D=14, pezzo=False)},
    'base_ala_sinistra': {'fioriera_1': M((68, 430, 165, 498), D=20, pezzo=False),
                          'panca': M((463, 448, 547, 490), D=14, pezzo=False),
                          'fioriera_2': M((646, 156, 744, 221), D=20, pezzo=False),
                          'fioriera_3': M((1178, 156, 1276, 221), D=20, pezzo=False),
                          'fioriera_sx': M((588, 246, 626, 362), h=40, D=66),
                          'fioriera_dx': M((717, 398, 757, 515), h=40, D=66)},
}
for _d, _h in ((NOMI_IT, hl.NOMI_IT), (SEMI, hl.SEMI), (VERSO, hl.VERSO), (PAVIMENTO, hl.PAVIMENTO),
               (SPECCHIO, hl.SPECCHIO), (COLONNE, hl.COLONNE), (CAMPIONI, hl.CAMPIONI), (MOBILI, hl.MOBILI)):
    _h.update(_d)
# l'occhio rosso della porta (base_porta_rossa, il primo disegno: in cima alla pila del ricalco): la sua tavolozza fine
# come la colonna di luce della sala proiezione (base.LUCI), il riflesso sul pavimento ridisegnato a fasce
OCCHIO = ([(672, 183, 23, 17)], [[688, 176, 720, 192]])
# il riflesso: il centro, i raggi delle fasce con quanto rosso (misurati sul disegno: rosso 24, 18-16, 14-10, 5 dal
# centro), la striscia del raggio riflesso (righe, x)
RIFLESSO = {'centro': (673, 289.5), 'fasce': ((2.5, 0.2), (4.5, 0.13), (6.5, 0.07), (8, 0.035)),
            'striscia': ((288, 291), (676, 707), 0.08), 'rosso': (220, 60, 60)}
# i toni a cui avvicinarsi: le mappe ricalcate da hall.py
VICINI = ['base_corridoi', 'base_hall', 'base_sotto']
SOGLIA = 6.0


def aggancia(mappe):
    """ogni colore delle mappe nuove vicino (Lab pesato) a uno di VICINI prende quello"""
    vic = np.unique(np.concatenate([np.asarray(Image.open(os.path.join(ART, n + '.png')).convert('RGB')).reshape(-1, 3)
                                    for n in VICINI]), axis=0)
    tutte = np.concatenate([m.reshape(-1, 3) for m in mappe])
    nuovi = np.unique(tutte, axis=0)
    a = bs.lab(nuovi[None])[0]
    b = bs.lab(vic[None])[0]
    i = bs.piu_vicino(a, b)
    d = np.sqrt(((a - b[i]) ** 2).sum(-1))
    tabella = {tuple(c): (tuple(vic[j]) if dd < SOGLIA else tuple(c)) for c, j, dd in zip(nuovi.tolist(), i, d)}
    print('  colori', len(nuovi), 'presi dai corridoi', int((d < SOGLIA).sum()))
    out = []
    for m in mappe:
        k = hl.chiave(m)
        v, inv = np.unique(k.reshape(-1), return_inverse=True)
        col = np.array([[c >> 16, c >> 8 & 255, c & 255] for c in v.tolist()], np.uint8)
        nuova = np.array([tabella[tuple(c)] for c in col.tolist()], np.uint8)
        out.append(nuova[inv].reshape(m.shape))
    return out


def facce(disegno):
    """le linee del disegno (fughe, bordi, dettagli) come in base.ricalca, e il disegno ripulito"""
    dn = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(disegno), None, 3, 3, 5, 15)
    L = bs.lab(dn)
    det = np.sqrt(((L - cv2.GaussianBlur(L, (0, 0), 3)) ** 2).sum(-1)) > 4
    return L, cv2.dilate(det.astype(np.uint8), np.ones((3, 3))) > 0


def piano(x, y, v, giri=3):
    """il piano a + b x + c y (per canale) che regge la faccia; i pixel lontani (strisce, aloni) via a ogni giro"""
    A = np.stack([np.ones_like(x), x, y], 1).astype(np.float64)
    tieni = np.ones(len(v), bool)
    for _ in range(giri):
        coef = np.linalg.lstsq(A[tieni], v[tieni], rcond=None)[0]
        r = np.sqrt(((v - A @ coef) ** 2).sum(-1))
        tieni = r <= max(2.0, 2.5 * np.median(r))
    return A @ coef


def liscia(mappe, file, sigma=4, soglia=3.0, netto=14, nomi=SCENE, piatte=0.0):
    """i pavimenti lucidi e le pareti sfumate: il ricalco le lascia a chiazze (le strisce di luce del disegno sono
    deboli, la sfumatura lenta). Ogni faccia chiusa dalle linee del disegno (fughe, bordi) prende il suo piano di
    luce (le fasce del tono vengono dritte) piu' quello che il disegno ha di diverso e netto (strisce, aloni,
    riflessi), sfumato poco e senza il fruscio sotto la soglia; poi ogni pixel il tono piu' vicino fra quelli che la
    faccia gia' usa. Le facce sono chiuse dai salti netti del ricalco (un vicino a distanza >= netto: fughe, bordi,
oro, linee), cosi' le sfumature fra toni vicini si lisciano e le linee restano. L'occhio rosso resta com'e'.
    Con piatte, una faccia la cui luce varia meno di piatte (L del piano) prende un tono solo."""
    out = []
    for nome, m, f in zip(nomi, mappe, file):
        L, _ = facce(f if isinstance(f, np.ndarray) else np.asarray(Image.open(f).convert('RGB')))
        cols, inv = np.unique(m.reshape(-1, 3), axis=0, return_inverse=True)
        idx = inv.reshape(H, W)
        tl = bs.lab(cols[None])[0]
        D = np.sqrt(((tl[:, None] - tl[None]) ** 2).sum(-1))
        salto = D[idx[..., None], bs.pz._vicini(idx)].max(-1)
        libero = salto < netto
        if nome == 'base_porta_rossa':
            yy, xx = np.mgrid[0:H, 0:W]
            for cx, cy, rx, ry in OCCHIO[0]:
                libero &= ((xx - cx) / (rx + 6)) ** 2 + ((yy - cy) / (ry + 6)) ** 2 > 1
            for x0, y0, x1, y1 in OCCHIO[1]:
                libero[y0 - 4:y1 + 4, x0 - 4:x1 + 4] = False
        n, et = cv2.connectedComponents(libero.astype(np.uint8), connectivity=4)
        et = et.reshape(-1)
        ordine = np.argsort(et, kind='stable')
        confini = np.searchsorted(et[ordine], np.arange(n + 1))
        Lv = L.reshape(-1, 3).astype(np.float64)
        base = Lv.copy()
        grandi = []
        lisce = set()
        for k in range(1, n):
            pix = ordine[confini[k]:confini[k + 1]]
            if len(pix) < 150:
                continue
            base[pix] = piano((pix % W).astype(np.float64), (pix // W).astype(np.float64), Lv[pix])
            if np.ptp(base[pix, 0]) < piatte:
                lisce.add(len(grandi))
            grandi.append(pix)
        mk = libero.astype(np.float32)
        r = (Lv - base).reshape(H, W, 3).astype(np.float32) * mk[..., None]
        den = cv2.GaussianBlur(mk, (0, 0), sigma) + 1e-6
        r = cv2.GaussianBlur(r, (0, 0), sigma) / den[..., None]
        mod = np.sqrt((r ** 2).sum(-1, keepdims=True))
        r = r * np.maximum(mod - soglia, 0) / (mod + 1e-6)
        campo = base + r.reshape(-1, 3)
        nuovo = idx.reshape(-1).copy()
        cambiati = 0
        for i, pix in enumerate(grandi):
            uso = np.bincount(nuovo[pix], minlength=len(cols))
            cand = np.nonzero(uso >= max(20, 0.02 * len(pix)))[0]
            if len(cand) < 2:
                continue
            if i in lisce:
                v = cand[bs.piu_vicino(campo[pix].mean(0, keepdims=True).astype(np.float32), tl[cand])]
                cambiati += int((v != nuovo[pix]).sum())
                nuovo[pix] = v
                continue
            v = cand[bs.piu_vicino(campo[pix].astype(np.float32), tl[cand])]
            cambiati += int((v != nuovo[pix]).sum())
            nuovo[pix] = v
        nuovo = bs.moda_vicini(nuovo.reshape(H, W), D, 12, 2, libero)
        print('  ', nome, 'facce lisciate: pixel cambiati', cambiati)
        out.append(cols[nuovo])
    return out


def riflesso(mappa):
    """il riflesso dell'occhio: il ricalco lo lascia a rombo; qui il fondo (ogni pixel tinto prende il colore non tinto
    piu' vicino sulla sua riga) e sopra il rosso a fasce tonde piu' la striscia del raggio"""
    m = mappa.astype(np.float32).copy()
    cx, cy = RIFLESSO['centro']
    y0, y1, x0, x1 = int(cy) - 14, int(cy) + 15, int(cx) - 22, int(cx) + 42
    b = m[y0:y1, x0:x1]
    rosso = b[..., 0] - (b[..., 1] + b[..., 2]) / 2
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.hypot(xx - cx, yy - cy)
    tinto = (rosso > 4) & ((d < 13) | ((yy >= RIFLESSO['striscia'][0][0] - 2) & (yy <= RIFLESSO['striscia'][0][1] + 1)))
    fondo = b.copy()
    for r in range(b.shape[0]):
        liberi = np.nonzero(~tinto[r])[0]
        for c in np.nonzero(tinto[r])[0]:
            fondo[r, c] = b[r, liberi[np.abs(liberi - c).argmin()]]
    a = np.zeros(b.shape[:2], np.float32)
    for rr, al in reversed(RIFLESSO['fasce']):
        a[d < rr] = al
    (ya, yb), (xa, xb), al = RIFLESSO['striscia']
    s = (yy >= ya) & (yy < yb) & (xx >= xa) & (xx < xb)
    a[s] = np.maximum(a[s], al)
    R = np.array(RIFLESSO['rosso'], np.float32)
    m[y0:y1, x0:x1] = np.round(fondo * (1 - a[..., None]) + R * a[..., None])
    print('  riflesso dell\'occhio: pixel tinti nel ricalco', int(tinto.sum()), 'ridisegnati', int((a > 0).sum()))
    return m.astype(np.uint8)


def ricalca(file, cache=None):
    R = [np.asarray(Image.open(f).convert('RGB')) for f in file]
    assert all(r.shape[:2] == (H, W) for r in R)
    bs.LUCI['base_ali'] = OCCHIO
    bs.H = len(R) * H
    try:
        tutto, n = bs.ricalca(np.vstack(R), 'base_ali')
    finally:
        bs.H = H
    print('colori', n)
    mappe = [np.ascontiguousarray(tutto[i * H:(i + 1) * H]) for i in range(len(R))]
    if cache:
        np.savez_compressed(cache, *mappe)
    return mappe


def main():
    solo = sys.argv[1] == '--passi'
    if sys.argv[1] == '--cache':                       # prova: il ricalco salvato, senza scrivere nulla
        ricalca(sys.argv[2:6], sys.argv[6])
        return
    if sys.argv[1] == '--da-cache':                    # il giro intero dal ricalco salvato con --cache
        z = np.load(sys.argv[2])
        mappe = liscia(aggancia([z['arr_%d' % i] for i in range(len(SCENE))]), sys.argv[3:7])
        mappe[0] = riflesso(mappe[0])
        prove = sys.argv[7] if len(sys.argv) > 7 else None
        for nome, mappa in zip(SCENE, mappe):
            hl.scrivi(nome, np.ascontiguousarray(mappa), prove, FONTE, NOTA)
        return
    prove = sys.argv[2 if solo else 5] if len(sys.argv) > (2 if solo else 5) else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    if solo:
        mappe = [np.asarray(Image.open(os.path.join(ART, n + '.png')).convert('RGB')) for n in SCENE]
    else:
        mappe = liscia(aggancia(ricalca(sys.argv[1:5])), sys.argv[1:5])
        mappe[0] = riflesso(mappe[0])
    for nome, mappa in zip(SCENE, mappe):
        hl.scrivi(nome, np.ascontiguousarray(mappa), prove, FONTE, NOTA)


if __name__ == '__main__':
    main()
