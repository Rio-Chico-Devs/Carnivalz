#!/usr/bin/env python3
"""Riempire un buco di una mappa con pezzi interi di disegno vero (roccia, erba) presi altrove e cuciti dove si
somigliano. Niente e' dipinto: ogni pixel nuovo e' copiato, e i pixel vicini restano vicini finche' non c'e' una
cucitura; le cuciture corrono dove i due pezzi hanno lo stesso colore (di solito le crepe scure fra i sassi).

    riempi(M, buco, guida, F, buono, classi, seme=1)

M la mappa (H, W, 3); buco i pixel da rifare; guida la classe voluta di ogni pixel (0 = libera, 1 erba, 2 roccia, ...);
F il foglio delle sorgenti (h, w, 3) coi colori gia' della mappa, buono dove si puo' copiare, classi la classe di ogni
suo pixel. Uno spostamento e' (dx, dy): il pixel (x, y) della mappa prende F[y + dy, x + dx].
"""
import numpy as np, cv2, maxflow
from scipy import ndimage

ANELLO = 7            # quanto la cucitura puo' entrare nel disegno attorno al buco
FUORI = 60.0          # il costo di un confronto con un pixel che non c'e'
VIETATO = 1e5


def lab(a):
    return cv2.cvtColor((np.asarray(a, np.float32) / 255).reshape(1, -1, 3), cv2.COLOR_RGB2LAB).reshape(a.shape)


def candidati(L, cl, noto, buco, F, buono, clF, quanti, mezzo, rng, vicino=36, solo=None):
    """gli spostamenti che continuano bene il disegno attorno al buco: per punti sull'orlo e dentro, la finestra che
    somiglia di piu' (colori dove si conoscono, classe dove la guida la dice)"""
    H, W = buco.shape
    h, w = buono.shape
    n = 2 * mezzo + 1
    # un centro di sorgente e' buono se la sua finestra lo e' quasi tutta
    pieno = cv2.boxFilter(buono.astype(np.float32), -1, (n, n), borderType=cv2.BORDER_CONSTANT)
    orlo = buco & (ndimage.distance_transform_edt(buco) <= mezzo * 0.8)
    dentro = buco & ~orlo
    punti = []
    for m, q in ((orlo, quanti * 2 // 3), (dentro, quanti // 3)):
        ys, xs = np.nonzero(m)
        if not len(ys):
            continue
        # sparsi: uno per volta, lontano dagli altri
        k = rng.permutation(len(ys))
        presi = []
        for i in k:
            if len(presi) >= q:
                break
            if all((ys[i] - y) ** 2 + (xs[i] - x) ** 2 > (mezzo * 0.6) ** 2 for y, x in presi):
                presi.append((ys[i], xs[i]))
        punti += presi
    FC = (clF * 40).astype(np.float32)
    PL = np.pad(L, ((mezzo, mezzo), (mezzo, mezzo), (0, 0)))
    PN = np.pad(noto, mezzo)
    PC = np.pad(cl, mezzo)
    fuori = {}
    for y, x in punti:
        t = PL[y:y + n, x:x + n].astype(np.float32)
        mn = PN[y:y + n, x:x + n]
        c = PC[y:y + n, x:x + n]
        r = np.zeros((h - n + 1, w - n + 1), np.float32)
        if mn.sum() > 20:
            m3 = np.repeat(mn[..., None].astype(np.float32), 3, 2)
            r += cv2.matchTemplate(F, t, cv2.TM_SQDIFF, mask=m3) / max(1, mn.sum())
        mc = (c > 0).astype(np.float32)
        if mc.sum() > 20:
            r += cv2.matchTemplate(FC, (c * 40).astype(np.float32), cv2.TM_SQDIFF, mask=mc) / mc.sum()
        r += rng.random(r.shape).astype(np.float32) * 6
        q = pieno[mezzo:h - mezzo, mezzo:w - mezzo]
        r[q < 0.80] = np.inf
        r += (1 - q) * 300
        if solo is None:                                     # non la zona accanto a se' stessa
            y0, y1 = max(0, y - mezzo - vicino), max(0, y - mezzo + vicino)
            x0, x1 = max(0, x - mezzo - vicino), max(0, x - mezzo + vicino)
            r[y0:y1, x0:x1] = np.inf
        for _ in range(3):
            j = int(np.argmin(r))
            sy, sx = divmod(j, r.shape[1])
            if not np.isfinite(r[sy, sx]):
                break
            s = (sx + mezzo - x, sy + mezzo - y)
            fuori.setdefault(s, float(r[sy, sx]))
            r[max(0, sy - 12):sy + 13, max(0, sx - 12):sx + 13] = np.inf
    return list(fuori)


def cuci(M, buco, guida, F, buono, clF, spost, giri=2, peso_classe=14.0, cucitura=2.0, intoccabile=None, posati=(), pura=None,
         dice=None):
    """sceglie per ogni pixel del buco (e dell'anello attorno) da quale spostamento copiarlo: energia = classe
    sbagliata + differenza di colore lungo le cuciture, a tagli minimi (alpha-expansion). posati = [(maschera, (dx,
    dy))]: i pixel che vengono per forza da quello spostamento. pura = la classe che lontano dal confine della guida
    non ammette altro (l'erba: niente fili di terra o di roccia)"""
    H, W = buco.shape
    h, w = buono.shape
    L = lab(M)
    zona = buco | (ndimage.distance_transform_cdt(~buco, 'chessboard') <= ANELLO)
    if intoccabile is not None:
        zona &= buco | ~intoccabile
    ys, xs = np.nonzero(zona)
    n = len(ys)
    num = -np.ones((H, W), int)
    num[ys, xs] = np.arange(n)
    b = buco[ys, xs]
    # chi tocca il disegno che resta sta fermo; quanto pesa la classe: poco vicino al confine della guida
    P = np.pad(zona, 1, constant_values=True)
    bordo = zona & ~(P[:-2, 1:-1] & P[2:, 1:-1] & P[1:-1, :-2] & P[1:-1, 2:])
    fermo = bordo[ys, xs] & ~b
    g = guida[ys, xs]
    dist = np.zeros((H, W))
    for k in np.unique(guida[guida > 0]):                     # quanto e' lontana un'altra classe (non l'orlo del buco)
        altra = (guida > 0) & (guida != k)
        dist = np.where(guida == k, ndimage.distance_transform_edt(~altra) if altra.any() else 99, dist)
    pc = np.where(g > 0, peso_classe * np.clip((dist[ys, xs] - 3) / 6, 0, 1), 0)
    sp = [(0, 0)] + [q for q in spost if q not in [s_ for _, s_ in posati]] + [s_ for _, s_ in posati]
    K = len(sp)
    forza = np.zeros(n, int)
    for m_, s_ in posati:
        forza[(m_ & buco)[ys, xs]] = sp.index(s_)
    sporco = F[..., 1] > -1                    # non verde (Lab): i fili bruni dentro l'erba
    solo_pura = (g == pura) & (dist[ys, xs] >= 9) if pura else np.zeros(n, bool)

    def pixel(k, iy, ix):
        """il colore (Lab) che lo spostamento k mette nei pixel (iy, ix), e se c'e'"""
        if k == 0:
            return L[iy, ix], ~buco[iy, ix]
        dx, dy = sp[k]
        y, x = iy + dy, ix + dx
        ok = (y >= 0) & (y < h) & (x >= 0) & (x < w)
        yc, xc = np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)
        return F[yc, xc], ok & buono[yc, xc]

    def dati(k):
        if k == 0:
            return np.where(b, VIETATO, 0.0)
        dx, dy = sp[k]
        y, x = ys + dy, xs + dx
        ok = (y >= 0) & (y < h) & (x >= 0) & (x < w)
        yc, xc = np.clip(y, 0, h - 1), np.clip(x, 0, w - 1)
        d = np.where((g > 0) & (clF[yc, xc] != g), pc, 0.0)
        d = np.where(b, d, d + 0.3)
        d[~(ok & buono[yc, xc])] = VIETATO
        d[solo_pura & ((clF[yc, xc] != g) | sporco[yc, xc])] = VIETATO
        d[fermo] = VIETATO
        d[(forza > 0) & (forza != k)] = VIETATO
        return d

    # le coppie di vicini
    a1, a2 = [], []
    for dy, dx in ((0, 1), (1, 0)):
        q = np.full((H, W), -1)
        q[:H - dy, :W - dx] = num[dy:, dx:]
        v = q[ys, xs]
        m = v >= 0
        a1.append(np.nonzero(m)[0])
        a2.append(v[m])
    p, q = np.concatenate(a1), np.concatenate(a2)
    yp, xp, yq, xq = ys[p], xs[p], ys[q], xs[q]

    def costo(A, okA, B, okB, uguali):
        d = np.sqrt(((A - B) ** 2).sum(-1))
        d = np.where(okA & okB, d, FUORI)
        return np.where(uguali, 0, d)

    # si parte dallo spostamento che copre meglio, poi si riempie il resto
    e = np.where(b, -1, 0)
    D0 = np.where(b, VIETATO, 0.0)
    ordine = []
    for k in range(1, K):
        d = dati(k)
        ordine.append(((d[b] < 1).sum(), k))
    for _, k in sorted(ordine, reverse=True):
        d = dati(k)
        m = (e < 0) & (d < VIETATO)
        e[m] = k
        D0[m] = d[m]
        if not (e < 0).any():
            break
    assert not (e < 0).any(), 'pixel senza sorgente: %d' % (e < 0).sum()

    def stato():
        A1, B1 = np.empty((len(p), 3), np.float32), np.empty((len(p), 3), np.float32)
        A2, B2 = A1.copy(), A1.copy()
        o = [np.zeros(len(p), bool) for _ in range(4)]
        for k in np.unique(e):
            m = e[p] == k
            A1[m], o[0][m] = pixel(k, yp[m], xp[m])
            A2[m], o[1][m] = pixel(k, yq[m], xq[m])
            m = e[q] == k
            B1[m], o[2][m] = pixel(k, yp[m], xp[m])
            B2[m], o[3][m] = pixel(k, yq[m], xq[m])
        return A1, A2, B1, B2, o

    A1, A2, B1, B2, o = stato()
    for giro in range(giri):
        cambi = 0
        for k in rng_ordine(K, giro):
            d = dati(k)
            if not ((d < VIETATO) & (e != k)).any():
                continue
            X1, x1 = pixel(k, yp, xp)
            X2, x2 = pixel(k, yq, xq)
            ep, eq = e[p], e[q]
            sep = cucitura
            E00 = np.where(ep == eq, 0, costo(A1, o[0], B1, o[2], False) + costo(A2, o[1], B2, o[3], False) + sep)
            E01 = np.where(ep == k, 0, costo(A1, o[0], X1, x1, False) + costo(A2, o[1], X2, x2, False) + sep)
            E10 = np.where(eq == k, 0, costo(X1, x1, B1, o[2], False) + costo(X2, x2, B2, o[3], False) + sep)
            u1 = d + np.bincount(p, E10 - E00, n) - np.bincount(q, E10, n)
            u0 = D0.astype(float)
            cap = np.maximum(0, E01 + E10 - E00)
            G = maxflow.GraphFloat(n, len(p))
            nodi = G.add_nodes(n)
            m = np.minimum(u0, u1)
            G.add_grid_tedges(nodi, u1 - m, u0 - m)
            G.add_edges(p, q, cap, np.zeros(len(p)))
            G.maxflow()
            nuovo = G.get_grid_segments(nodi) & (d < VIETATO)
            nuovo &= e != k
            if not nuovo.any():
                continue
            vecchia = D0.sum() + E00.sum()
            e2 = np.where(nuovo, k, e)
            D2 = np.where(nuovo, d, D0)
            np_, nq_ = nuovo[p], nuovo[q]
            e_, e = e, e2
            s_ = (A1.copy(), A2.copy(), B1.copy(), B2.copy(), [t.copy() for t in o])
            A1[np_], A2[np_], o[0][np_], o[1][np_] = X1[np_], X2[np_], x1[np_], x2[np_]
            B1[nq_], B2[nq_], o[2][nq_], o[3][nq_] = X1[nq_], X2[nq_], x1[nq_], x2[nq_]
            nuova = D2.sum() + np.where(e[p] == e[q], 0, costo(A1, o[0], B1, o[2], False) +
                                        costo(A2, o[1], B2, o[3], False) + sep).sum()
            if nuova < vecchia - 1e-3:
                D0 = D2
                cambi += int(nuovo.sum())
            else:
                e = e_
                A1, A2, B1, B2, o = s_
        if dice:
            print(dice, 'giro', giro, 'energia', int(D0.sum() + np.where(e[p] == e[q], 0, costo(
                A1, o[0], B1, o[2], False) + costo(A2, o[1], B2, o[3], False) + cucitura).sum()), 'cambi', cambi,
                'pezzi', len(np.unique(e)), flush=True)
        if cambi < 50:
            break
    out = np.zeros((H, W), int)
    out[ys, xs] = e
    return out, sp, zona


def rng_ordine(K, giro):
    return np.random.default_rng(77 + giro).permutation(K)


def copia(M, et, sp, zona, FRGB):
    """la mappa coi pixel copiati e le cuciture (pixel accanto a un pezzo diverso)"""
    R = M.copy()
    for k in np.unique(et[zona]):
        if k == 0:
            continue
        ys, xs = np.nonzero(zona & (et == k))
        dx, dy = sp[k]
        R[ys, xs] = FRGB[ys + dy, xs + dx]
    cuc = np.zeros(et.shape, bool)
    e = np.where(zona, et, 0)
    d = e[:, 1:] != e[:, :-1]
    cuc[:, 1:] |= d; cuc[:, :-1] |= d
    d = e[1:] != e[:-1]
    cuc[1:] |= d; cuc[:-1] |= d
    return R, cuc
