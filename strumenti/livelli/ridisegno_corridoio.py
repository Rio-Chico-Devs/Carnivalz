# prova (Bru: "fai una prova di ridisegno solo su un corridoio"): il corridoio ridisegnato da pixel artist sulla
# struttura del disegno 69. Le parti regolari (soffitto, cornice, carta damascata, listello, boiserie a pannelli,
# piastrelle, bordi della passatoia) rifatte in toni piatti: 3-5 per materiale, luce da in alto a sinistra, il bordo e'
# il tono piu' scuro dello stesso materiale. Gli oggetti (finestre, mobili, applique) presi dal ricalco con la sagoma del
# disegno e ridotti a pochi toni loro; strappi, ragnatele e brandelli dal ricalco, a 2 toni chiari.
#   /usr/bin/python3 -I strumenti/livelli/ridisegno_corridoio.py art/livelli/casa_corridoio.png DISEGNO_69.jpg OUT_DIR
# Solo una prova (v182, dicembre 2026): il gioco usa ancora il ricalco di casa_corridoi.py; scrive in OUT_DIR.
import sys, os
import numpy as np, cv2
from PIL import Image
from scipy import ndimage

ricalco, disegno, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
R = np.asarray(Image.open(ricalco).convert('RGB')).astype(np.uint8)
D = np.asarray(Image.open(disegno).convert('RGB'))
H, W = R.shape[:2]
SC = 0.72
rng = np.random.default_rng(7)

T = {
    'soffitto': [(12, 11, 18)],
    'B': [(23, 24, 35), (37, 42, 59), (56, 64, 86), (80, 92, 118)],          # cornice e listello
    'P': [(19, 16, 33), (27, 22, 45), (34, 28, 56)],                         # carta da parati
    'W': [(9, 8, 9), (18, 16, 16), (28, 24, 23), (41, 35, 32)],              # boiserie
    'M': [(22, 27, 39), (37, 46, 64), (51, 63, 86), (65, 79, 104), (84, 100, 127)],   # marmo
    'R': [(18, 12, 30), (32, 23, 51), (44, 33, 68)],                         # passatoia
    'G': [(70, 50, 30), (118, 88, 48), (164, 128, 72)],                      # oro
    'S': [(64, 70, 92), (100, 108, 130)],                                    # intonaco, ragnatele, brandelli
}
M = np.zeros((H, W, 3), np.uint8)
lab = lambda c: cv2.cvtColor(np.asarray(c, np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)

# ------------------------------------------------------------------ geometria (dal disegno, x 0,72)
Y_CORN, Y_CARTA, Y_LIST, Y_BOIS, Y_PAV = 10, 16, 169, 175, 242
FUGA_X0, PASSO_X = 24, 41
RIGHE = [242, 282, 323, 363, 403, 444, 484, 524, 564]
PY0, PY1 = 322, 402

# --- pavimento: piastrelle smussate, fuga di 2 px, luce in alto a sinistra; macchie e crepe dal disegno
m0, m1, m2, m3, m4 = T['M']
M[Y_PAV:] = m2
Dl = D.astype(float) @ np.array([0.3, 0.59, 0.11])
def pd(x, y):                                   # dalla mappa al disegno
    return int(x / SC), int(y / SC)
for i in range(len(RIGHE) - 1):
    y0, y1 = RIGHE[i], RIGHE[i + 1]
    for x0 in range(FUGA_X0 - PASSO_X, W, PASSO_X):
        x1 = x0 + PASSO_X
        X0, X1, Y0, Y1 = max(0, x0), min(W, x1), max(Y_PAV, y0), min(H, y1)
        if X0 >= X1 or Y0 >= Y1:
            continue
        M[Y0:Y1, X0:X1] = m2
        M[y0:y0 + 2, X0:X1] = m0                               # fuga in alto
        if 0 <= x0 < W: M[Y0:Y1, x0:x0 + 2] = m0               # fuga a sinistra
        M[y0 + 2, max(0, x0 + 2):X1 - 1] = m4 if (i + x0 // PASSO_X) % 3 == 0 else m3   # lo smusso chiaro in alto
        if 0 <= x0 + 2 < W: M[y0 + 2:Y1 - 1, x0 + 2] = m3        # e a sinistra
        if Y1 - 1 > y0 + 2: M[Y1 - 1, max(0, x0 + 3):X1] = m1    # lo smusso scuro in basso
        if X1 - 1 >= 0 and X1 == x1: M[y0 + 3:Y1, X1 - 1] = m1    # e a destra
fuga = np.all(M == m0, -1)
# macchie: dove il disegno e' scuro su un'area (non una linea), un tono sotto, pulite
fondo = cv2.GaussianBlur(Dl, (0, 0), 9)
mac = cv2.GaussianBlur(Dl, (0, 0), 3) < fondo - 6
mac = ndimage.binary_opening(mac, structure=np.ones((5, 5)))
ms = cv2.resize(mac.astype(np.uint8) * 255, (W, H), interpolation=cv2.INTER_AREA) > 140
ms[:Y_PAV + 4] = False; ms[PY0 - 3:PY1 + 3] = False
ms = ndimage.binary_opening(ms, structure=np.ones((3, 3)))
lab_, n = ndimage.label(ms)
if n:
    dim = ndimage.sum(ms, lab_, np.arange(1, n + 1))
    ms = np.isin(lab_, 1 + np.nonzero(dim >= 20)[0])
ms &= ~ndimage.binary_dilation(fuga, iterations=2)
M[ms & np.all(M == m2, -1)] = m1
# crepe: linee scure sottili del disegno, a 1 px, con un filo di luce a destra e sotto
crepe = Dl < cv2.GaussianBlur(Dl, (0, 0), 6) - 12
crepe[:336 + 6] = False; crepe[440:566] = False
lab_, n = ndimage.label(crepe, structure=np.ones((3, 3)))
if n:
    dim = ndimage.sum(crepe, lab_, np.arange(1, n + 1))
    crepe = np.isin(lab_, 1 + np.nonzero(dim >= 40)[0])
cs = cv2.resize(crepe.astype(np.uint8) * 255, (W, H), interpolation=cv2.INTER_AREA) > 70
cs = cv2.ximgproc.thinning(cs.astype(np.uint8) * 255) > 0
cs[:Y_PAV + 4] = False; cs[PY0 - 3:PY1 + 3] = False
cs &= ~ndimage.binary_dilation(fuga, iterations=2)
lab_, n = ndimage.label(cs, structure=np.ones((3, 3)))
if n:
    dim = ndimage.sum(cs, lab_, np.arange(1, n + 1))
    cs = np.isin(lab_, 1 + np.nonzero(dim >= 6)[0])
luce = np.zeros_like(cs)
luce[1:, 1:] = cs[:-1, :-1]
luce &= ~cs & ~fuga & ~ndimage.binary_dilation(fuga, iterations=1)
M[luce & np.all(M == m2, -1)] = m3
M[cs] = m0

# --- passatoia: bordi a greca d'oro, campo, filo chiaro
r0, r1, r2 = T['R']
g0, g1, g2 = T['G']
M[PY0:PY1] = r1
def greca(y):
    """8 righe: un'onda d'oro spessa 2 px (la luce sulle creste, l'ombra sotto), un ricciolo dentro ogni cavo e ogni
    cresta, sul fondo scuro (il tralcio del disegno, semplificato)"""
    M[y:y + 8] = r0
    P = 16
    for x in range(W):
        f = 2 * np.pi * x / P
        yy = y + 3 + int(round(1.8 * np.sin(f)))
        M[yy:yy + 2, x] = g1
        M[yy + 2, x] = g0
        if np.sin(f) < -0.7:
            M[yy, x] = g2                        # le creste (in alto) prendono la luce
        k = x % P
        if k in (11, 12):                        # sotto la cresta, il ricciolo
            M[y + 6, x] = g1
        if k in (3, 4):                          # sopra il cavo, il ricciolo
            M[y + 1, x] = g2 if k == 3 else g1
for y, s in ((PY0, 1), (PY1 - 13, -1)):
    if s == 1:
        M[PY0] = r0; M[PY0 + 1] = r2; M[PY0 + 2:PY0 + 3] = r0
        greca(PY0 + 3)
        M[PY0 + 11] = r0; M[PY0 + 12] = r2
    else:
        M[PY1 - 13] = r2; M[PY1 - 12] = r0
        greca(PY1 - 11)
        M[PY1 - 3:PY1 - 2] = r0; M[PY1 - 2] = r2; M[PY1 - 1] = r0
M[PY0 - 1] = m0
M[PY1] = m1

# --- parete
b0, b1, b2, b3 = T['B']
p0, p1, p2 = T['P']
w0, w1, w2, w3 = T['W']
M[0:Y_CORN] = T['soffitto'][0]
M[Y_CORN] = b2; M[Y_CORN + 1:Y_CORN + 4] = b1; M[Y_CORN + 4] = b0; M[Y_CORN + 5] = p0
M[Y_CARTA:Y_LIST] = p1
ros = ['...#...', '..#.#..', '.#...#.', '#..#..#', '.#...#.', '..#.#..', '...#...']
for j, y in enumerate(range(Y_CARTA + 4, Y_LIST - 7, 14)):
    for x0 in range(-8 + (8 if j % 2 else 0), W, 16):
        for dy, riga in enumerate(ros):
            for dx, ch in enumerate(riga):
                if ch == '#' and 0 <= x0 + dx < W:
                    M[y + dy, x0 + dx] = p2
M[Y_LIST - 1] = p0
M[Y_LIST] = b3; M[Y_LIST + 1:Y_LIST + 4] = b1; M[Y_LIST + 4] = b0; M[Y_LIST + 5] = w0
# boiserie (righe del disegno x 0,72): fascia alta, pannelli alti, traversa, pannelli bassi, zoccolo
M[Y_BOIS:Y_PAV] = w1
M[175:178] = w0; M[178:180] = w3; M[180] = w0; M[181:185] = w2; M[185] = w0
M[218] = w0; M[219] = w3; M[220:222] = w2; M[222:224] = w2; M[224:227] = w0; M[227] = w3
M[238:242] = w0; M[238] = w2
PASSO_P, X0_P = 27, 6
def pannello(x0, y0, x1, y1):
    if x1 - x0 < 6:
        return
    M[y0:y1, x0:x1] = w2                              # il montante
    M[y0:y1, x0] = w3                                 # la luce a sinistra
    a0, a1, b0_, b1_ = x0 + 3, x1 - 2, y0 + 1, y1 - 1
    M[b0_:b1_, a0:a1] = w1                            # l'incasso
    M[b0_, a0:a1] = w0; M[b0_:b1_, a0] = w0           # in ombra in alto e a sinistra
    M[b1_ - 1, a0 + 1:a1] = w3; M[b0_ + 1:b1_, a1 - 1] = w3     # in luce in basso e a destra
for x0 in range(X0_P - PASSO_P, W, PASSO_P):
    pannello(max(0, x0), 186, min(W, x0 + PASSO_P), 218)
    pannello(max(0, x0), 228, min(W, x0 + PASSO_P), 238)

# ------------------------------------------------------------------ gli oggetti
# sagome: 'poli' poligoni/rettangoli disegnati sul disegno (orologio, tavolini), 'diff' i pixel del ricalco lontani dalla
# carta (applique), altrimenti GrabCut sul riquadro del disegno; colori dal ricalco a k toni
OGG = {
    'finestra_1': {'riq': (82, 55, 190, 203), 'k': 8, 'diff': 7}, 'finestra_2': {'riq': (622, 55, 728, 203), 'k': 8, 'diff': 7},
    'finestra_3': {'riq': (1157, 55, 1260, 203), 'k': 8, 'diff': 7},
    'applique_1': {'riq': (522, 145, 568, 200), 'k': 4, 'diff': True},
    'applique_2': {'riq': (778, 145, 824, 200), 'k': 4, 'diff': True},
    'orologio': {'riq': (232, 205, 290, 350), 'k': 6,
                 'poli': [[(242, 211), (278, 211), (282, 228), (281, 330), (285, 334), (285, 347), (236, 347),
                           (236, 334), (240, 330), (239, 228)]]},
    'tavolino_1': {'riq': (296, 290, 356, 360), 'k': 4,
                   'poli': [[(300, 295), (352, 295), (352, 320), (300, 320)], [(302, 318), (309, 318), (309, 358), (302, 358)],
                            [(343, 318), (350, 318), (350, 358), (343, 358)]]},
    'tavolino_2': {'riq': (766, 290, 830, 360), 'k': 4,
                   'poli': [[(770, 295), (826, 295), (826, 320), (770, 320)], [(772, 318), (779, 318), (779, 358), (772, 358)],
                            [(817, 318), (824, 318), (824, 358), (817, 358)]]},
    'vaso_1': {'riq': (530, 292, 588, 366), 'k': 4, 'poli': [[(548, 298), (569, 298), (566, 306), (578, 318), (582, 330), (576, 345), (566, 352), (568, 362), (549, 362), (551, 352), (541, 345), (535, 330), (539, 318), (551, 306)]]}, 'libri': {'riq': (712, 314, 764, 362), 'k': 4},
    'vaso_2': {'riq': (944, 292, 1000, 366), 'k': 4, 'poli': [[(961, 298), (982, 298), (979, 306), (991, 318), (995, 330), (989, 345), (979, 352), (981, 362), (962, 362), (964, 352), (954, 345), (948, 330), (952, 318), (964, 306)]]}, 'baule': {'riq': (1024, 310, 1100, 368), 'k': 5},
}
Rl = lab(R.reshape(-1, 3)).reshape(H, W, 3)
carta_tipica = np.median(Rl[Y_CARTA + 20:Y_LIST - 10, 300:500].reshape(-1, 3), 0)
oggetti = np.zeros((H, W), bool)
toni = 0
for nome, o in OGG.items():
    x0, y0, x1, y1 = o['riq']
    X0, Y0, X1, Y1 = int(x0 * SC), int(y0 * SC), int(round(x1 * SC)), int(round(y1 * SC))
    if 'poli' in o:
        big = np.zeros(D.shape[:2], np.uint8)
        for pol in o['poli']:
            cv2.fillPoly(big, [np.array(pol, np.int32)], 1)
        ogg = cv2.resize(big.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)[Y0:Y1, X0:X1] > 0.45
    elif o.get('diff'):
        dd = np.sqrt(((Rl[Y0:Y1, X0:X1] - carta_tipica) ** 2).sum(-1))
        ogg = dd > (o['diff'] if o['diff'] is not True else 9)
        ogg = ndimage.binary_closing(ogg, structure=np.ones((2, 2)))
    else:
        mg = 8
        gx0, gy0, gx1, gy1 = max(0, x0 - mg), max(0, y0 - mg), min(D.shape[1], x1 + mg), min(D.shape[0], y1 + mg)
        crop = np.ascontiguousarray(D[gy0:gy1, gx0:gx1])
        gm = np.zeros(crop.shape[:2], np.uint8)
        bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(crop, gm, (x0 - gx0, y0 - gy0, x1 - x0, y1 - y0), bg, fg, 6, cv2.GC_INIT_WITH_RECT)
        big = np.zeros(D.shape[:2], np.float32)
        big[gy0:gy1, gx0:gx1] = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD))
        ogg = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA)[Y0:Y1, X0:X1] > 0.5
        ogg = ndimage.binary_opening(ogg, structure=np.ones((2, 2)))
    lab_, n = ndimage.label(ogg, structure=np.ones((3, 3)))
    if n:
        dim = ndimage.sum(ogg, lab_, np.arange(1, n + 1))
        ogg = np.isin(lab_, 1 + np.nonzero(dim >= max(3, 0.04 * dim.max()))[0])
    if not ogg.any():
        continue
    pix = Rl[Y0:Y1, X0:X1][ogg].astype(np.float32)
    kk = min(o['k'], len(np.unique(pix, axis=0)))
    _, lbl, cen = cv2.kmeans(pix, kk, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 5,
                             cv2.KMEANS_PP_CENTERS)
    idx = np.full(ogg.shape, -1); idx[ogg] = lbl.reshape(-1)
    for _ in range(2):                                   # i pixel soli prendono il tono piu' comune attorno
        nuovo = idx.copy()
        for yy, xx in zip(*np.nonzero(ogg)):
            q = idx[max(0, yy - 1):yy + 2, max(0, xx - 1):xx + 2].reshape(-1)
            q = q[q >= 0]
            if (q == idx[yy, xx]).sum() - 1 < 2:
                v, c = np.unique(q, return_counts=True)
                nuovo[yy, xx] = v[np.argmax(c)]
        idx = nuovo
    M[Y0:Y1, X0:X1][ogg] = R[Y0:Y1, X0:X1][ogg]
    oggetti[Y0:Y1, X0:X1] |= ogg
    toni += kk
# strappi della carta e ragnatele (chiari sulla carta), brandelli e schegge (chiari su passatoia e marmo): 2 toni
lu = R.astype(float) @ np.array([0.3, 0.59, 0.11])
s0, s1 = T['S']
carta = np.zeros((H, W), bool); carta[Y_CARTA:Y_LIST] = True
dentro_finestre = np.zeros((H, W), bool)
for nome, o in OGG.items():
    if nome.startswith('finestra'):
        x0, y0, x1, y1 = o['riq']
        dentro_finestre[int(y0 * SC) - 2:int(y1 * SC) + 2, int(x0 * SC) - 2:int(x1 * SC) + 2] = True
chiaro = carta & (lu > 46) & ~oggetti & ~dentro_finestre
pav = np.zeros((H, W), bool); pav[Y_PAV + 3:] = True
soglia = np.where((np.arange(H) >= PY0) & (np.arange(H) < PY1), 58, 92)[:, None]
chiaro |= pav & (lu > soglia) & ~oggetti
lab_, n = ndimage.label(chiaro, structure=np.ones((3, 3)))
if n:
    dim = ndimage.sum(chiaro, lab_, np.arange(1, n + 1))
    chiaro = np.isin(lab_, 1 + np.nonzero(dim >= 4)[0])
alto = chiaro & (lu >= np.percentile(lu[chiaro], 55))
M[chiaro & ~alto] = s0
M[alto] = s1
Image.fromarray(M).save(out + '/corridoio_ridisegnato.png')
print('colori', len(np.unique(M.reshape(-1, 3), axis=0)), '(oggetti', toni, ') prima', len(np.unique(R.reshape(-1, 3), axis=0)))

# una tavolozza sola: i toni quasi uguali (deltaE < 6) diventano quello piu' usato, coppia per coppia
def unisci(M, soglia=6.0):
    """i toni disegnati (T) restano tutti: si uniscono solo quelli venuti dagli oggetti, al piu' vicino"""
    cols, inv, cnt = np.unique(M.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    fissi = {tuple(c) for v in T.values() for c in v}
    L = lab(cols); L[:, 0] *= 100 / 255; L[:, 1:] -= 128
    D_ = np.sqrt(((L[:, None] - L[None]) ** 2).sum(-1)); np.fill_diagonal(D_, 1e9)
    cnt = cnt.astype(float); dove = np.arange(len(cols)); vivi = list(range(len(cols)))
    while True:
        sub = D_[np.ix_(vivi, vivi)]
        i, j = np.unravel_index(np.argmin(sub), sub.shape)
        if sub[i, j] >= soglia:
            break
        a, b = vivi[i], vivi[j]
        fa, fb = tuple(cols[a]) in fissi, tuple(cols[b]) in fissi
        if fa and fb:
            D_[a, b] = D_[b, a] = 1e9            # due toni disegnati: restano entrambi
            continue
        if fa or (not fb and cnt[a] > cnt[b]):
            a, b = b, a
        cnt[b] += cnt[a]; dove[dove == a] = b; vivi.remove(a)
    return cols[dove[inv.reshape(-1)]].reshape(M.shape).astype(np.uint8)
M2 = unisci(M, 5.0)
Image.fromarray(M2).save(out + '/corridoio_ridisegnato.png')
print('dopo l\'unione: colori', len(np.unique(M2.reshape(-1, 3), axis=0)))
