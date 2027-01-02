"""La pulizia dei pixel (v241, Bru, gennaio 2027, con un pannello della base cerchiato agli angoli e i fogli di Wario Land 4 come
metro: "facciamo un lavoro di pulizia dei pixel? ... ci sono davvero troppi pixel e troppi colori invece nelle altre immagini vedi la vera
pixel art e il vero uso degli sfumi di pixel e scale di colori").
  /usr/bin/python3 strumenti/livelli/pixel_puri.py base [cartella_anteprime] [stanza ...]      (un minuto e mezzo; serve numba)
Dalle mappe ricalcate (quelle del commit PARTENZA, cosi' si puo' rilanciare quante volte si vuole) a pixel messi uno per uno:
  1. i pixel di passaggio fra due colori (l'anti-alias del ricalco) vanno al piu' vicino dei due; lungo le righe il colore si uniforma;
  2. le macchie vicine si uniscono finche' restano le facce vere: piatte, e fra loro le righe (Mumford-Shah); i pixel di confine se li
     contendono le facce accanto, e i bordi vengono lisci;
  3. ogni faccia prende un tono delle SCALE: poche, fatte a mano, ombre verso il blu e luci verso la crema, gradini che si vedono. Una sola
     tavolozza per tutta la base;
  4. le righe lunghe sono di un tono solo e senza buchi, niente scacchiere, niente briciole; via gli aloni delle lampade;
  5. il pannello e la lampada, uguali in tutti i corridoi, sono disegnati a mano (TIMBRI).
I pezzi tagliati dalle mappe le seguono, gli altri della base si puliscono da soli. Dopo: teletrasporto.py, porte.py, bolle.py, base_stanze.py."""
import io
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from numba import njit
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.normpath(os.path.join(QUI, '..', '..'))
ART = os.path.join(RADICE, 'art', 'livelli')
PARTENZA = '9ad69c4'
BASE = ('base_corridoio base_combattimento base_proiezione base_infermeria base_degenza base_corridoi base_hall base_sotto base_ala_destra '
        'base_svolta base_porta_rossa base_ala_sinistra base_stanza').split()
SOLI = 'capsula_crio capsula_medica capsula_vuota carrello_flaconi carrello_teli cestino comodino flebo lampada_muro macchina monitor_cavi pannello_tubi porta terminale'.split()


def toni(s): return [tuple(int(w[i:i + 2], 16) for i in (0, 2, 4)) for w in s.split()]


SCALE = {'neutro': toni('01090e 0c151c 17232b 24323b 35444f 515f6e 7f8a98 a3acb3 bbbeb3 dadcd0 f5f6eb'), 'oro': toni('2c2013 5c4625 8f7140 bc9f65 e2cb94 fbf3cf'),
         'verde': toni('1b311f 335230 547c46 82ab6c'), 'bruno': toni('3a2419 6a4027 a0693a d9a05c'), 'rosso': toni('4a1a22 86262f c43a3a ee9a8c'),
         'giallo': toni('7a5520 b5832f e0b64f f9e08a'), 'ciano': toni('143f49 2b6670 4f9aa3 8cc8cc 5fe0da d2f0ee'), 'blu': toni('22384a 3d5a72 7396b0 a9d3e6'),
         'viola': toni('4a4668 7d78a6')}
TONI = np.array([c for v in SCALE.values() for c in v], np.uint8)
FAM = np.array([i for i, v in enumerate(SCALE.values()) for _ in v])
LUCE = (255, 253, 238)                                          # il bianco caldo dentro le lampade


# ---------------------------------------------------------------- i colori
def lab(c):
    c = np.asarray(c, np.float32) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    x = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]], np.float32) / np.array([0.9505, 1, 1.089], np.float32)
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype(np.float32)


def pesa(L):
    """la tinta conta piu' della luce, e nel buio le differenze piccole contano di piu'"""
    X = np.asarray(L, np.float32) * np.array([1, 1.5, 1.5], np.float32); l = X[..., 0]
    X[..., 0] = np.where(l < 25, l * 1.7, 42.5 + (l - 25) * 0.94)
    return X


PESI = pesa(lab(TONI))


def stacca(C, giri=3, salto=13.0):
    """un pixel in mezzo a due colori, e fatto di loro due, prende il piu' vicino"""
    for _ in range(giri):
        H, W = C.shape[:2]; p = np.pad(C, ((1, 1), (1, 1), (0, 0)), mode='edge'); q = lambda dy, dx: p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
        piu = np.full((H, W), salto * salto, np.float32); fuori = C.copy()
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a, b = q(-dy, -dx), q(dy, dx); v = b - a; n = (v * v).sum(2) + 1e-6; t = ((C - a) * v).sum(2) / n; r = ((C - a - t[..., None] * v) ** 2).sum(2)
            ok = (n > piu) & (t > 0.1) & (t < 0.9) & (r < (0.25 * np.sqrt(n) + 3) ** 2)
            piu = np.where(ok, n, piu); fuori = np.where(ok[..., None], np.where((t < 0.5)[..., None], a, b), fuori)
        if (fuori != C).any(2).sum() < 50: break
        C = fuori
    return C


def direzioni(R):
    o = []
    for g in sorted([k * 11.25 for k in range(16)] + [26.565, 63.435, 116.565, 153.435, 18.435, 71.565, 108.435, 161.565]):
        dx, dy = np.cos(np.pi * g / 180), np.sin(np.pi * g / 180); m = max(abs(dx), abs(dy))
        o.append([(int(np.floor(dy / m * i + 0.5)), int(np.floor(dx / m * i + 0.5))) for i in range(1, R + 1)])
    return np.array(o, np.int64)


@njit(cache=True)
def lungo(X, D, T):
    """ogni pixel prende la media del tratto dritto piu' lungo che gli somiglia, in qualunque direzione vada"""
    H, W, _ = X.shape; O = X.copy(); nd, R = D.shape[0], D.shape[1]; T2 = T * T
    for y in range(H):
        for x in range(W):
            p0, p1, p2 = X[y, x, 0], X[y, x, 1], X[y, x, 2]; bn = 0; b0 = b1 = b2 = 0.0; bv = 1e18
            for k in range(nd):
                n = 1; s0, s1, s2 = p0 * 1.0, p1 * 1.0, p2 * 1.0; v = 0.0
                for s in (1, -1):
                    for i in range(R):
                        a, b = y + s * D[k, i, 0], x + s * D[k, i, 1]
                        if a < 0 or a >= H or b < 0 or b >= W: break
                        d = (X[a, b, 0] - p0) ** 2 + (X[a, b, 1] - p1) ** 2 + (X[a, b, 2] - p2) ** 2
                        if d > T2: break
                        n += 1; s0 += X[a, b, 0]; s1 += X[a, b, 1]; s2 += X[a, b, 2]; v += d
                v /= n
                if n > bn or (n == bn and v < bv): bn = n; bv = v; b0, b1, b2 = s0 / n, s1 / n, s2 / n
            if bn >= 4: O[y, x, 0] = b0; O[y, x, 1] = b1; O[y, x, 2] = b2
    return O


# ---------------------------------------------------------------- le regioni
def componenti(X, uguali=1.6):
    """i pixel vicini quasi uguali; in diagonale solo dove sono una riga"""
    H, W = X.shape[:2]; idx = np.arange(H * W).reshape(H, W); r, c = [], []
    for a, b, d in ((idx[:, :-1], idx[:, 1:], ((X[:, :-1] - X[:, 1:]) ** 2).sum(-1)), (idx[:-1], idx[1:], ((X[:-1] - X[1:]) ** 2).sum(-1))):
        k = d < uguali ** 2; r.append(a[k]); c.append(b[k])
    A, B, C, D = X[:-1, :-1], X[1:, 1:], X[:-1, 1:], X[1:, :-1]; dist = lambda u, v: np.sqrt(((u - v) ** 2).sum(-1)); d1, d2 = dist(A, B), dist(C, D)
    m1 = (d1 < 9) & (np.minimum(dist(A, C), dist(A, D)) > d1 + 8) & (d2 >= d1); m2 = (d2 < 9) & (np.minimum(dist(C, A), dist(C, B)) > d2 + 8) & (d1 > d2)
    r, c = np.concatenate(r + [idx[:-1, :-1][m1], idx[:-1, 1:][m2]]), np.concatenate(c + [idx[1:, 1:][m1], idx[1:, :-1][m2]])
    n, l = connected_components(coo_matrix((np.ones(len(r), bool), (r, c)), shape=(H * W, H * W)), directed=False)
    return l.reshape(H, W), n


def radici(p):
    while True:
        q = p[p]
        if (q == p).all(): return p
        p = q


def unisci(X, l, n, nu, passo=4.0, salto=13.0, testa=13.0, punte=3):
    """le regioni vicine si uniscono finche' conviene. nu: quanto vale un pixel di confine; passo: sotto questo scalino non e' un confine ma
    una sfumatura; testa: due righe sottili che si toccano in punta sono una riga sola"""
    H, W = l.shape; xf = X.reshape(-1, 3); x = xf.astype(np.float64); idx = np.arange(H * W).reshape(H, W)
    E = [(a.ravel(), b.ravel()) for a, b in ((idx[:, :-1], idx[:, 1:]), (idx[:-1], idx[1:]), (idx[:-1, :-1], idx[1:, 1:]), (idx[:-1, 1:], idx[1:, :-1]))]
    P, Q = np.concatenate([e[0] for e in E]), np.concatenate([e[1] for e in E]); G = np.arange(len(P)) >= len(E[0][0]) + len(E[1][0])
    f = l.ravel().copy(); k = f[P] != f[Q]; P, Q, G = P[k], Q[k], G[k]; D = np.sqrt(((xf[P] - xf[Q]) ** 2).sum(-1))
    for _ in range(200):
        a = np.bincount(f, minlength=n).astype(np.float64); m = np.stack([np.bincount(f, x[:, i], minlength=n) for i in range(3)], 1) / np.maximum(a, 1)[:, None]
        u, v = f[P], f[Q]; k = u != v; P, Q, D, G, u, v = P[k], Q[k], D[k], G[k], u[k], v[k]
        per = np.bincount(np.r_[u[~G], v[~G]], minlength=n); largo = a / np.maximum(per / 2, 1); lunga = (largo < 2.1) & (per > 24)
        key = np.minimum(u, v).astype(np.int64) * n + np.maximum(u, v); o = np.argsort(key, kind='stable'); ks = key[o]; st = np.r_[0, np.nonzero(np.diff(ks))[0] + 1]
        dr = (~G[o]).astype(np.float64); L = np.add.reduceat(dr, st); Lt = np.diff(np.r_[st, len(ks)]); loc = np.where(L > 0, np.add.reduceat(D[o] * dr, st) / np.maximum(L, 1), 1e9)
        A, B = ks[st] // n, ks[st] % n; dc = ((m[A] - m[B]) ** 2).sum(1); c = np.where(L > 0, a[A] * a[B] / (a[A] + a[B]) * dc / np.maximum(L, 1), 1e9)
        c = np.where((loc < passo) & (dc < salto ** 2), np.minimum(c, loc * 0.01), c)
        fila = (largo[A] < 2.1) & (largo[B] < 2.1) & (a[A] >= 3) & (a[B] >= 3) & (Lt <= 5) & (dc < testa ** 2); c = np.where(fila, np.minimum(c, np.sqrt(dc) * 0.5), c)
        pochi = np.minimum(a[A], a[B]) <= punte; c = np.where(pochi & (dc < 26 ** 2), np.minimum(c, nu * 0.5 * dc / 26 ** 2), c)
        foglia = (m[:, 1] < -10) & (m[:, 2] > 9); c = np.where(foglia[A] & foglia[B] & (c > 0.05), c * 2.5, c)
        c = np.where((lunga[A] ^ lunga[B]) & (dc > 25) & (c > 0.05), c * 4, c)              # le righe lunghe, anche deboli, sono disegno
        ok = c < nu
        if not ok.any(): break
        A, B, c = A[ok], B[ok], c[ok]; best = np.full(n, np.inf); np.minimum.at(best, A, c); np.minimum.at(best, B, c)
        mut = (c <= best[A] + 1e-12) & (c <= best[B] + 1e-12); p = np.arange(n); p[B[mut]] = A[mut]; f = radici(p)[f]
        nn, f = np.unique(f, return_inverse=True); n = len(nn); f = f.ravel()
    return f.reshape(H, W), n


@njit(cache=True)
def _contende(X, l, m, fino, s2, beta, tetto, sottile):
    H, W = l.shape; n = 0; cand = np.zeros(9, np.int64); w8 = (0.7, 1.0, 0.7, 1.0, 1.0, 0.7, 1.0, 0.7)
    for par in (0, 1):
        for y in range(H):
            for x in range((y + par) % 2, W, 2):
                io = l[y, x]; nc = 1; cand[0] = io
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    a, b = y + dy, x + dx
                    if 0 <= a < H and 0 <= b < W and l[a, b] != io:
                        r = l[a, b]; gia = False
                        for i in range(nc):
                            if cand[i] == r: gia = True
                        if not gia: cand[nc] = r; nc += 1
                if nc == 1: continue
                be = 1e18; br = io
                for i in range(nc):
                    r = cand[i]; d = (X[y, x, 0] - m[r, 0]) ** 2 + (X[y, x, 1] - m[r, 1]) ** 2 + (X[y, x, 2] - m[r, 2]) ** 2; e = min(d, tetto) / s2; k = 0; v = 0.0
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            if dy == 0 and dx == 0: continue
                            a, b = y + dy, x + dx
                            if 0 <= a < H and 0 <= b < W and l[a, b] != r: v += w8[k]
                            k += 1
                    e += beta * v * (sottile if fino[r] else 1.0)
                    if r == io: e -= 0.05
                    if e < be: be = e; br = r
                if br != io: l[y, x] = br; n += 1
    return n


def vicini(l):
    u = np.concatenate([l[:, :-1].ravel(), l[:-1].ravel()]); v = np.concatenate([l[:, 1:].ravel(), l[1:].ravel()]); k = u != v
    return np.r_[u[k], v[k]], np.r_[v[k], u[k]]


def contende(X, l, n, giri=8):
    """i pixel di confine vanno alla faccia accanto che somiglia di piu' al disegno di partenza e che ne ha di piu' attorno: bordi lisci"""
    l = l.astype(np.int64).copy(); x = X.reshape(-1, 3).astype(np.float64)
    for _ in range(giri):
        f = l.ravel(); a = np.bincount(f, minlength=n).astype(float); m = np.stack([np.bincount(f, x[:, i], minlength=n) for i in range(3)], 1) / np.maximum(a, 1)[:, None]
        per = np.bincount(vicini(l)[0], minlength=n); fino = (a / np.maximum(per / 2, 1) < 2.1) & (per > 24)
        if _contende(X.astype(np.float64), l, m, fino, 55.0, 1.0, 700.0, 0.45) < 60: break
    nn, l2 = np.unique(l, return_inverse=True)
    return l2.reshape(l.shape), len(nn)


def regioni(M, nu=45.0):
    L = lab(M); X = pesa(stacca(L)); D = direzioni(10)
    for _ in range(3): X = lungo(X, D, 11.0).astype(np.float32)
    X = stacca(X, 2).astype(np.float32); l, n = componenti(X)
    for v, p in ((nu / 8, 0), (nu / 3, 1), (nu, 3)): l, n = unisci(X, l, n, v, punte=p)
    return contende(pesa(L), l, n)


# ---------------------------------------------------------------- i toni
def assegna(M, l, n):
    """ogni regione un tono delle scale"""
    L = lab(M); X = pesa(L).reshape(-1, 3); f = l.ravel(); a = np.bincount(f, minlength=n).astype(float); m = np.stack([np.bincount(f, X[:, i], minlength=n) for i in range(3)], 1) / a[:, None]
    ch = np.hypot(m[:, 1], m[:, 2]) / 1.5; luce = np.bincount(f, L[..., 0].ravel(), minlength=n) / a; d = ((m[:, None] - PESI[None]) ** 2).sum(-1)
    pena = np.where(FAM[None] > 0, np.clip(11 - ch, 0, 11)[:, None] * 26.0, 0.0); pena[:, np.nonzero(FAM == 1)[0][-1]] *= 0.4; t = (d + pena).argmin(1); F = FAM[t]
    u, v = vicini(l); per = np.bincount(u, minlength=n); largo = a / np.maximum(per / 2, 1)
    # i contorni scuri accanto all'oro sono bruni, gli altri blu notte
    oro = np.bincount(u, (F[v] == 1) & (luce[v] > 35), minlength=n) / np.maximum(per, 1)
    for g in np.nonzero((luce < 34) & (ch < 16) & (F <= 1) & (largo < 4) & (a < 900))[0]:
        q = 1 if oro[g] > 0.4 or (oro[g] > 0.2 and ch[g] > 9) else (0 if oro[g] < 0.2 else F[g]); t[g] = np.where(FAM == q, d[g], 1e9).argmin()
    # il primo tono e' il vuoto fuori dalla stanza, e solo quello
    orlo = np.zeros(n, bool); orlo[np.r_[l[0], l[-1], l[:, 0], l[:, -1]]] = True; vuoto = (luce < 4.6) & (a > 1500) & orlo; t[(t == 0) & ~vuoto & (a > 60)] = 1; t[vuoto] = 0
    # una riga che prenderebbe il tono della faccia attorno prende il primo che stacca
    for g in np.nonzero((largo < 2.1) & (per > 24))[0]:
        w = np.bincount(v[u == g], minlength=n); i = np.nonzero(w)[0]; fuori = i[largo[i] > 2.5]
        if not len(fuori): continue
        q = fuori[w[fuori].argmax()]
        if t[q] == t[g] and abs(m[g, 0] - m[q, 0]) > 3.5:
            ca = np.nonzero((FAM == FAM[t[g]]) & ((PESI[:, 0] - PESI[t[g], 0]) * np.sign(m[g, 0] - m[q, 0]) > 0))[0]
            if len(ca): t[g] = ca[np.abs(PESI[ca, 0] - PESI[t[g], 0]).argmin()]
    # una cornice e' di un tono solo: due pezzi sottili in fila, a un gradino di distanza, prendono quello del piu' lungo
    kk, q = np.unique(np.minimum(u, v).astype(np.int64) * n + np.maximum(u, v), return_counts=True); A, B = kk // n, kk % n
    fila = (largo[A] < 5) & (largo[B] < 5) & (q / 2 <= np.maximum(largo[A], largo[B]) * 1.3 + 1.5) & (per[A] > 20) & (per[B] > 20)
    for _ in range(4):
        fatti = 0
        for g, h in zip(A[fila], B[fila]):
            if t[g] != t[h] and FAM[t[g]] == FAM[t[h]] and abs(int(t[g]) - int(t[h])) == 1:
                if a[g] < a[h]: t[g] = t[h]; a[g] = a[h]
                else: t[h] = t[g]; a[h] = a[g]
                fatti += 1
        if not fatti: break
    return t[l].astype(np.int64)


# ---------------------------------------------------------------- la rifinitura
@njit(cache=True)
def corsa(J, dy, dx, mx):
    """quanto e' lunga la corsa dello stesso tono in quella direzione, fino a mx"""
    H, W = J.shape; R = np.ones((H, W), np.int32)
    for y in range(H):
        for x in range(W):
            k = J[y, x]; n = 1
            for s in (1, -1):
                a, b = y + s * dy, x + s * dx
                while 0 <= a < H and 0 <= b < W and J[a, b] == k and n < mx: n += 1; a += s * dy; b += s * dx
            R[y, x] = n
    return R


@njit(cache=True)
def righe(J, K, L, dy, dx, sotto, win, minimo):
    """lungo i tratti sottili chi e' in minoranza, fra due pixel del tono di tutti, prende quel tono: la riga non ha buchi e non si allunga"""
    H, W = J.shape; T = corsa(J, dx, dy, sotto + 2); O = J.copy(); c = np.zeros(K, np.int64)
    for y0 in range(H):
        for x0 in range(W):
            if T[y0, x0] > sotto or (0 <= y0 - dy and 0 <= x0 - dx and T[y0 - dy, x0 - dx] <= sotto): continue
            n = 0; a, b = y0, x0
            while a < H and b < W and T[a, b] <= sotto: n += 1; a += dy; b += dx
            if n < minimo: continue
            for i in range(n):
                lo, hi = max(0, i - win), min(n, i + win + 1); c[:] = 0
                for j in range(lo, hi): c[J[y0 + j * dy, x0 + j * dx]] += 1
                k = J[y0 + i * dy, x0 + i * dx]; q = c.argmax(); t = hi - lo
                if q != k and c[q] >= 0.5 * t and c[k] <= 0.4 * t and (L[q, 0] - L[k, 0]) ** 2 + (L[q, 1] - L[k, 1]) ** 2 + (L[q, 2] - L[k, 2]) ** 2 < 34.0 ** 2:
                    prima = False; dopo = False
                    for j in range(lo, i): prima = prima or J[y0 + j * dy, x0 + j * dx] == q
                    for j in range(i + 1, hi): dopo = dopo or J[y0 + j * dy, x0 + j * dx] == q
                    if prima and dopo: O[y0 + i * dy, x0 + i * dx] = q
    return O


@njit(cache=True)
def scacchi(J):
    """i pixel che si toccano solo in punta, a scacchiera"""
    H, W = J.shape; O = J.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            k = J[y, x]; q = J[y - 1, x]
            if q == k or J[y + 1, x] == k or J[y, x - 1] == k or J[y, x + 1] == k: continue
            d = (J[y - 1, x - 1] == k) + (J[y - 1, x + 1] == k) + (J[y + 1, x - 1] == k) + (J[y + 1, x + 1] == k); s = (J[y + 1, x] == q) + (J[y, x - 1] == q) + (J[y, x + 1] == q) + 1
            if d != 2 and (s >= 3 or d >= 3): O[y, x] = q if s >= 2 else J[y, x - 1]
            elif d == 2 and s >= 3 and J[y - 1, x - 1] == J[y - 1, x + 1]: O[y, x] = q
    return O


@njit(cache=True)
def briciole(J, L, minimo, stacco):
    """le macchie piu' piccole di 'minimo' che non staccano davvero prendono il tono di chi le circonda"""
    H, W = J.shape; visto = np.zeros((H, W), np.int32); O = J.copy(); pila = np.zeros((minimo + 2, 2), np.int64); g = 0
    for y0 in range(H):
        for x0 in range(W):
            if visto[y0, x0]: continue
            g += 1; k = J[y0, x0]; pila[0, 0] = y0; pila[0, 1] = x0; m = 1; i = 0; visto[y0, x0] = g; grande = False
            while i < m and not grande:
                y, x = pila[i]; i += 1
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        a, b = y + dy, x + dx
                        if 0 <= a < H and 0 <= b < W and J[a, b] == k and visto[a, b] != g:
                            if visto[a, b] or m >= minimo: grande = True
                            else: visto[a, b] = g; pila[m, 0] = a; pila[m, 1] = b; m += 1
            if grande: continue
            c = np.zeros(len(L), np.int64)
            for i in range(m):
                y, x = pila[i]
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    a, b = y + dy, x + dx
                    if 0 <= a < H and 0 <= b < W and J[a, b] != k: c[J[a, b]] += 1
            if c.sum() == 0: continue
            q = c.argmax()
            if ((L[q] - L[k]) ** 2).sum() < stacco ** 2:
                for i in range(m): O[pila[i, 0], pila[i, 1]] = q
    return O


def rifinisci(J):
    L = PESI.astype(np.float64); K = len(L)
    for _ in range(3):
        J = scacchi(J)
        for dy, dx in ((0, 1), (1, 0)):
            for sotto, win, minimo in ((1, 30, 14), (2, 40, 16), (3, 60, 24), (5, 110, 50)): J = righe(J, K, L, dy, dx, sotto, win, minimo)
        J = briciole(briciole(J, L, 3, 40.0), L, 6, 16.0)
    return J


# ---------------------------------------------------------------- il pavimento nero: le fughe diritte, i riflessi a forme grandi
PROSPETTIVA = ('base_infermeria', 'base_proiezione', 'base_combattimento')
NON_FUGHE = {'base_corridoi': (332, 197), 'base_ala_destra': (332,), 'base_combattimento': (228, 203), 'base_corridoio': (550,)}


def rette(z, sp):
    """dove passano le fughe, dai buchi che lasciano nello specchio: righe (y, x0, x1) e colonne (a, b, y0, y1), x = a + b*y.
    Nei corridoi le colonne stanno ogni 84 pixel da 671, nelle sale grandi vanno verso il fondo"""
    from scipy import ndimage as ndi
    H, W = sp.shape; F = ndi.binary_closing(np.pad(sp, 8), np.ones((7, 7)))[8:-8, 8:-8]; G = F & ~sp; lunghe = np.zeros_like(G); O, V = [], []
    k = ndi.binary_opening(G, np.ones((1, 13))); conta = k.sum(1).astype(float); riga = ndi.uniform_filter1d(conta, 3)
    while riga.max() >= 22:
        y = int(riga.argmax()); y0, y1 = max(0, y - 3), min(H, y + 4); c = int(round((np.arange(y0, y1) * conta[y0:y1]).sum() / max(1, conta[y0:y1].sum()))); xs = np.nonzero(k[y0:y1].any(0))[0]
        if c not in NON_FUGHE.get(z, ()): O += [(c, int(q[0]), int(q[-1])) for q in np.split(xs, np.nonzero(np.diff(xs) > 260)[0] + 1) if len(q) > 30]
        riga[max(0, y - 6):y + 7] = 0; conta[y0:y1] = 0; lunghe[max(0, y - 4):y + 5] = True
    if z in PROSPETTIVA: return F, O, [(671 + s * a, s * b, 190, 755) for s in (-1, 1) for a, b in ((155, .0205), (295, .064), (431.5, .110))] + [(671, 0, 190, 755)]
    ys, xs = np.nonzero(ndi.binary_opening(G & ~lunghe, np.ones((5, 1))))
    for i in range(-8, 9):
        x = 671 + 84 * i; yy = np.unique(ys[np.abs(xs - x) < 4])
        for t in np.split(yy, np.nonzero(np.diff(yy) > 230)[0] + 1):
            if len(t) > 22: V.append((x, 0, int(t[0]) - 26, int(t[-1]) + 26))
    return F, O, V


def apri_chiudi(J, m, lati):
    """via i chiari e gli scuri piu' stretti di 'lati', con gli angoli che restano squadrati; solo dentro m"""
    from scipy import ndimage as ndi
    giu = lambda q: np.where(m, ndi.minimum_filter(np.where(m, q, 99), lati), q); su = lambda q: np.where(m, ndi.maximum_filter(np.where(m, q, -1), lati), q)
    return giu(su(su(giu(J))))


def pavimento(J, suolo, minima=420):
    """le macchie piccole prendono il tono che le circonda"""
    from scipy import ndimage as ndi
    for _ in range(4):
        cambiati = 0
        for k in range(1, 6):
            l, n = ndi.label((J == k) & suolo); a = np.bincount(l.ravel(), minlength=n + 1)
            for g, riq in enumerate(ndi.find_objects(l), 1):
                if riq is None or a[g] >= minima: continue
                r = tuple(slice(max(0, q.start - 1), q.stop + 1) for q in riq); q = l[r] == g; t = J[r][ndi.binary_dilation(q) & ~q]; t = t[(t >= 1) & (t <= 5)]
                if len(t) < 3: continue
                c = np.bincount(t, minlength=6); c[k] = 0
                if c.max() > 0: J[r][q] = c.argmax(); cambiati += 1
        if not cambiati: break
    return J


def suolo_nero(z, J):
    """J coi toni della mappa -> J col pavimento ridisegnato, e la maschera dello specchio (le fughe restano sopra il riflesso)"""
    from scipy import ndimage as ndi
    file = os.path.join(ART, z + '_specchio.png')
    if not os.path.exists(file): return J, None
    sp = np.asarray(di_prima(z + '_specchio.png').convert('RGBA'))[..., 3] > 0; F, O, V = rette(z, sp); H, W = sp.shape; J = J.copy(); centro, largo = np.zeros((H, W), bool), np.zeros((H, W), bool)
    # i resti di riflessi bruni o chiari in mezzo al pavimento
    scuro = (J <= 5) & F; pieno = ndi.binary_closing(np.pad(scuro, 40), np.ones((3, 3)))[40:-40, 40:-40]; l, n = ndi.label(~pieno, np.ones((3, 3))); a = np.bincount(l.ravel(), minlength=n + 1)
    for g, riq in enumerate(ndi.find_objects(l), 1):
        if a[g] > 1000: continue
        r = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in riq); q = l[r] == g; fam = FAM[np.minimum(J[r][q], len(FAM) - 1)]
        if scuro[r][ndi.binary_dilation(q, iterations=2) & ~q].mean() > 0.93 and (((fam == 1) | (fam == 3)).mean() > 0.6 or a[g] < 130):
            F[r] |= q; pezzo = J[r].copy(); pezzo[q] = 99; iy, ix = ndi.distance_transform_edt(pezzo > 5, return_distances=False, return_indices=True); J[r] = np.where(q, pezzo[iy, ix], J[r])
    resti = F & pieno & (J > 5); iy, ix = ndi.distance_transform_edt(~(F & (J <= 5)), return_distances=False, return_indices=True); J[resti] = J[iy[resti], ix[resti]]
    # le macchie brune accanto ai mobili (il loro riflesso nel disegno) sono ombra
    l, n = ndi.label((J == np.nonzero(FAM == 1)[0][0]) | (J == np.nonzero(FAM == 3)[0][0])); a = np.bincount(l.ravel(), minlength=n + 1)
    for g, riq in enumerate(ndi.find_objects(l), 1):
        if not 25 <= a[g] <= 1000 or min(q.stop - q.start for q in riq) < 5 or riq[0].start < 260: continue
        r = tuple(slice(max(0, q.start - 1), q.stop + 1) for q in riq); q = l[r] == g
        if (J[r][ndi.binary_dilation(q) & ~q] <= 5).mean() > 0.45: J[r][q] = 1; F[r] |= q
    for y, x0, x1 in O:
        a, b = x0, x1; buono = lambda x: ((J[max(0, y - 3):y + 4, x] <= 5) & F[max(0, y - 3):y + 4, x]).any()
        while a > 0 and x0 - a < 90 and buono(a - 1): a -= 1
        while b < W - 1 and b - x1 < 90 and buono(b + 1): b += 1
        centro[y, a:b + 1] = True; largo[max(0, y - 3):y + 4, a:b + 1] = True
    for a, b, y0, y1 in V:
        for y in range(max(0, y0), min(H, y1 + 1)):
            x = int(round(a + b * y))
            if 0 <= x < W: centro[y, x] = True; largo[y, max(0, x - 3):x + 4] = True
    suolo = F & (J <= 5) & (sp | largo | ndi.binary_dilation(sp, iterations=2)); iy, ix = ndi.distance_transform_edt(~(suolo & ~largo), return_distances=False, return_indices=True); st = suolo & largo; J[st] = J[iy[st], ix[st]]
    J = pavimento(apri_chiudi(pavimento(J, suolo), suolo, (7, 9)), suolo)
    c = centro & suolo; lato = ndi.binary_dilation(c, np.ones((3, 3))) & ~c & suolo & largo; T = J.copy(); T[lato] = np.minimum(5, J[lato] + 1); T[c] = np.maximum(0, J[c] - 1)
    return T, (suolo | sp) & ~c & ~lato


def pulito(M):
    l, n = regioni(M)
    return rifinisci(assegna(M, l, n))


# ---------------------------------------------------------------- i timbri: le cose piccole che si ripetono, disegnate a mano
LETTERE = {'n': '17232b', 'K': '24323b', 'e': '35444f', 'd': '515f6e', 's': '7f8a98', 'g': 'a3acb3', 'm': 'bbbeb3', 'l': 'dadcd0', 'w': 'f5f6eb',
           'a': '2c2013', 'b': '5c4625', 'c': '8f7140', 'o': 'bc9f65', 'y': 'e2cb94', 'f': 'fbf3cf', 't': '4f9aa3', 'W': 'fffdee'}


PANNELLO = """
...KKKKKKKKKKKKKKKKKKKKKKKKKKKKK...
.KKwwwwwwwwwwwwwwwwwwwwwwwwwwwwwKK.
.KwlllllllllllllllllllllllllllllgK.
KwllllllllllllllllllllllllllllllmgK
KwlmmmmmmmmmmmmmmmmmmmmmmmmmmmmmmgK
KwlmnnnnnnnnnnnnnnnnnnnnnnnnnnnlgsK
KwlmneeeeeeeeddddeeeenKKKKKKKKnlgsK
KwlmneeeeeeeddddeeeeenKssKssKKnlgsK
KwlmneeeeeeddddeeeeeenKddKddKKnlgsK
KwlmneeeeeddddeeedeeenKKKKKKKKnlgsK
KwlmneeeeddddeeedeeeenKssKssKKnlgsK
KwlmneeeddddeeedeeeeenKddKddKKnlgsK
KwlmneeddddeeedeeeeeenKKKKKKKKnlgsK
KwlmneddddeeedeeeeeeenKssKssKKnlgsK
KwlmnddddeeedeeeeeeeenKddKddKKnlgsK
KwlmnKKKKKKKKKKKKKKKKnKKKKKKKKnlgsK
KwlmnnnnnnnnnnnnnnnnnnnnnnnnnnnlgsK
KwlmlllllllllllllllllllllllllllmgsK
KwlmmmmmmmmmmmmmmmmmmmmmmmmmmmmmgsK
KwlmdwwwwwwwwwwwwwwwwdlllllllllmgsK
KwlmdllllllllllllllllddmmmmmmmdmgsK
KwlmddddddddddddddddddddddddddddgsK
KwlmmmmmmmmmmmmmmmmmmmmmmmmmmmmmgsK
KlmmggggggggggggggggggggggggggggssK
.KmgggggggggggggggggggggggggggggsK.
.KKssssssssssssssssssssssssssssssK.
...KKKKKKKKKKKKKKKKKKKKKKKKKKKKK...
"""
LAMPADA = """
.....bbbbb.....
...bbcooccbb...
..bcoyyooocbb..
.bcoyyoooccbbb.
.bcoyoooocccbb.
bcoyyoooooccbbb
bccoooooooccbbb
bbcccccccccbbbb
byyyyyyyyyyyoob
bbbbbbbbbbbbbbb
coyyyyyyyyyyyoc
coyfffffffffyoc
VETRO
coyfffffffffyoc
coyyyyyyyyyyyoc
bbbbbbbbbbbbbbb
byyyyyyyyyyyoob
bcoooooooooccbb
.bcooooooccbbb.
.bccoooocccbbb.
..bccccccbbbb..
...bbccbbbbb...
.....bbbbb.....
""".replace('VETRO', '\n'.join(['coyfWWWWWWffyoc'] * 17))
SPENTA = {'b': 'a', 'c': 'b', 'o': 'b', 'y': 'b', 'f': 'c', 'W': 'c'}                      # la lampada riflessa sul pavimento nero


def disegno(righe, giro=None):
    """lettere -> RGBA"""
    r = [q for q in righe.strip('\n').split('\n')]; o = np.zeros((len(r), len(r[0]), 4), np.uint8)
    for y, q in enumerate(r):
        assert len(q) == len(r[0]), (y, len(q), q)
        for x, c in enumerate(q):
            if c != '.': o[y, x] = (*toni(LETTERE[(giro or {}).get(c, c)])[0], 255)
    return o


# nome: (stanza, x, y: dove sta nel disegno; i timbri; quanto puo' essere diverso chi gli somiglia)
TIMBRI = {'pannello': ('base_corridoi', 378, 281, disegno(PANNELLO), 45.0), 'lampada': ('base_corridoi', 225, 232, disegno(LAMPADA), 42.0),
          'riflesso': ('base_corridoi', 225, 379, disegno(LAMPADA, SPENTA)[::-1], 13.0)}


def trova(M, modello, soglia):
    """dove la mappa somiglia al modello (scarto medio per pixel), una volta sola per posto"""
    r = cv2.matchTemplate(M.astype(np.float32), modello.astype(np.float32), cv2.TM_SQDIFF); r = np.sqrt(np.maximum(r, 0) / modello.size); h, w = modello.shape[:2]; o = []
    while True:
        y, x = np.unravel_index(r.argmin(), r.shape)
        if r[y, x] > soglia: return o
        o.append((int(x), int(y), round(float(r[y, x]), 1))); r[max(0, y - h // 2):y + h // 2 + 1, max(0, x - w // 2):x + w // 2 + 1] = 1e9


def senza_alone(N, x, y, h, w, m, verde=False):
    """l'alone dipinto attorno alla lampada: macchie gialle, brune o piu' chiare che la toccano. Prendono il tono vero piu' vicino"""
    from scipy import ndimage as ndi
    H, W = N.shape[:2]; X0, X1, Y0, Y1 = max(0, x - 32), min(W, x + w + 32), max(0, y - 30), min(H, y + h + 30); q = N[Y0:Y1, X0:X1]; k = (q[..., None, :] == TONI[None, None]).all(-1).argmax(-1); fam = FAM[k]
    dentro = np.zeros(q.shape[:2], bool); a, b = y - Y0, x - X0; dentro[a:a + h, b:b + w] = m; giallo = (fam == 1) | (fam == 3) | (fam == 5) | ((fam == 2) & verde) | ((fam == 0) & (k >= 9))
    for passo in range(2):
        l, n = ndi.label((giallo) & ~dentro, np.ones((3, 3))); vic = ndi.binary_dilation(dentro, np.ones((3, 3)), 2); via = np.zeros_like(dentro)
        for g in np.unique(l[vic]):
            if g == 0: continue
            z = l == g; ys, xs = np.nonzero(z)
            if ys.min() > 0 and xs.min() > 0 and ys.max() < z.shape[0] - 1 and xs.max() < z.shape[1] - 1: via |= z
        if not via.any(): break
        buono = ~via & ~dentro & ~giallo; iy, ix = ndi.distance_transform_edt(~buono, sampling=(6, 1), return_distances=False, return_indices=True); q[via] = q[iy[via], ix[via]]; giallo &= ~via
    return N


def timbra(z, M, N, partenza):
    """i timbri sulla mappa pulita N, dove stavano nella mappa di partenza M"""
    fatti = {}
    for nome, (stanza, x, y, T, soglia) in TIMBRI.items():
        if nome == 'pannello' and z == 'base_degenza': continue               # li' sono monitor coi loro cavi
        h, w = T.shape[:2]; m = T[..., 3] > 0; modello = partenza(stanza)[y:y + h, x:x + w]
        for X, Y, s in trova(M, modello, soglia):
            if nome == 'lampada': N = senza_alone(N, X, Y, h, w, m)
            if nome == 'pannello': N[max(0, Y - 2):Y + h + 3, max(0, X - 3):X + w + 3] = attorno(N, X, Y, w, h)
            q = N[Y:Y + h, X:X + w]; q[m] = T[..., :3][m]; fatti.setdefault(nome, []).append((X, Y, s))
    return N, fatti


def attorno(N, X, Y, w, h):
    """la parete dietro al pannello, riga per riga, da quello che ha a sinistra"""
    r = N[max(0, Y - 2):Y + h + 3, max(0, X - 9):max(0, X - 4)]; c = np.stack([np.median(r[..., i], 1) for i in range(3)], -1); d = np.abs(r.astype(int) - c[:, None]).sum(-1).argmin(1)
    return np.repeat(r[np.arange(len(r)), d][:, None], w + 6, 1)


# ---------------------------------------------------------------- le stanze e i pezzi
def di_prima(file):
    """un'immagine com'era nel commit di partenza"""
    b = subprocess.run(['git', '-C', RADICE, 'show', PARTENZA + ':art/livelli/' + file], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(b))


_MAPPE = {}


def mappa(z):
    if z not in _MAPPE: _MAPPE[z] = np.asarray(di_prima(z + '.png').convert('RGB'))
    return _MAPPE[z]


def stanza_bianca(M):
    """la stanza della protagonista e' bianca su bianco: qui i toni sono quelli del disegno, i vicini fusi, senza pixel soli; la porta d'acciaio
    e' quella degli altri corridoi, pulita come loro"""
    import pulizia as pz
    I, T, n = pz.indici(M); va, k = pz.fondi(T, n, 5.0); J, _ = pz.spazza(va[I], pz.lab(T), np.zeros(I.shape, bool)); N = T[J].copy(); N[(N.astype(int).sum(-1) < 45)] = TONI[0]
    p = di_prima('pezzi/base/stanza/porta.png'); x, y = 439, 518 - 105; m = np.asarray(p)[..., 3] > 0; r = (slice(y, y + p.height), slice(x, x + p.width)); m = m[:M.shape[0] - y]; N[r][m] = TONI[pulito(M)][r][m]
    return N


# la porta rossa: le quattro lampade ai lati e l'occhio col suo raggio
LUNGHE = [(520, 363), (809, 363), (520, 616), (809, 616)]
OCCHIO = (672, 184)


def porta_rossa(N):
    lunga = disegno(LAMPADA.replace('coyfWWWWWWffyoc', 'coyfWWWWWWffyoc', 1).replace('\ncoyfffffffffyoc\ncoyyyyyyyyyyyoc\nbbb', '\n' + 'coyfWWWWWWffyoc\n' * 6 + 'coyfffffffffyoc\ncoyyyyyyyyyyyoc\nbbb')); h, w = lunga.shape[:2]; m = lunga[..., 3] > 0
    for x, y in LUNGHE: N = senza_alone(N, x, y, h, w, m, True); N[y:y + h, x:x + w][m] = lunga[..., :3][m]
    q = lambda v: toni(v)[0]; cx, cy = OCCHIO
    for y in range(cy - 24, cy + 25):
        for x in range(cx - 24, cx + 25):
            d = np.hypot(x - cx + 0.5, y - cy + 0.5); luce = (x - cx + y - cy) / max(1.0, d)
            if d > 21.2: continue
            c = q('0c151c') if d > 20.2 else (q('f5f6eb') if luce < -0.8 else q('a3acb3') if luce < 0.5 else q('7f8a98')) if d > 16.4 else q('0c151c') if d > 15.2 else q('4a1a22') if d > 12.6 else q('86262f') if d > 8.2 else q('c43a3a') if d > 4.4 else q('e0b64f') if d > 2.6 else q('f9e08a')
            if 9.5 < d < 12.2 and luce < -1.15: c = q('ee9a8c')
            N[y, x] = c
    N[cy - 7:cy + 8, cx + 21:cx + 47] = N[cy - 7:cy + 8, cx - 47:cx - 21][:, ::-1]; N[cy - 2:cy + 2, cx + 21:cx + 43] = q('86262f'); N[cy - 1:cy + 1, cx + 21:cx + 42] = q('c43a3a'); N[cy - 1, cx + 21:cx + 36] = q('ee9a8c'); N[cy - 1:cy + 1, cx + 5:cx + 21] = q('c43a3a')
    return N


def solo_la_stanza(N):
    """nel vuoto fuori dalla stanza niente pixel sparsi"""
    from scipy import ndimage as ndi
    l, n = ndi.label((N != TONI[0]).any(-1), np.ones((3, 3))); a = np.bincount(l.ravel(), minlength=n + 1); N[(a < 400)[l] & (l > 0)] = TONI[0]
    return N


def stanza(z):
    M = mappa(z); J, sp = suolo_nero(z, pulito(M)) if z != 'base_stanza' else (None, None); N, fatti = timbra(z, M, TONI[J].copy(), mappa) if J is not None else (stanza_bianca(M), {})
    if z == 'base_porta_rossa': N = porta_rossa(N)
    N = solo_la_stanza(N)
    if sp is not None: im = np.zeros((*sp.shape, 4), np.uint8); im[sp] = 255; Image.fromarray(im).save(os.path.join(ART, z + '_specchio.png'))
    Image.fromarray(N).save(os.path.join(ART, z + '.png'))
    return '%-20s colori %3d -> %2d  pezzi %3d  timbri %s' % (z, len(np.unique(M.reshape(-1, 3), axis=0)), len(np.unique(N.reshape(-1, 3), axis=0)), seguono(z), {k: len(v) for k, v in fatti.items()})


def seguono(z):
    """i pezzi tagliati dalla mappa prendono i pixel della mappa pulita"""
    M = mappa(z); N = np.asarray(Image.open(os.path.join(ART, z + '.png')).convert('RGB')); pezzi = json.load(open(os.path.join(ART, z + '_pezzi.json'), encoding='utf-8')); quanti = 0
    for file, x, y, px, py in {tuple(p[:5]) for p in (pezzi['pezzi'] if isinstance(pezzi, dict) else pezzi)}:
        if (os.path.dirname(file) == 'pezzi/base' and os.path.basename(file)[:-4] in SOLI) or 'specchio' in file or 'segnaposto' in file: continue
        P = np.asarray(di_prima(file).convert('RGBA')).copy(); h, w = P.shape[:2]; x0, y0 = x - px, y - py; sx, sy = max(0, -x0), max(0, -y0); ex, ey = min(w, M.shape[1] - x0), min(h, M.shape[0] - y0)
        q = P[sy:ey, sx:ex]; r = (slice(y0 + sy, y0 + ey), slice(x0 + sx, x0 + ex)); op = q[..., 3] > 0; u = op & (q[..., :3] == M[r]).all(-1)
        if u.sum() > 0.5 * max(1, op.sum()): q[op, :3] = N[r][op]; Image.fromarray(P).save(os.path.join(ART, file)); quanti += 1
    return quanti


def tubo_crio(P, t):
    """il vetro del tubo ridisegnato: un cilindro a fasce diritte, il riflesso lungo a sinistra, l'ombra sotto il coperchio, il fondo"""
    t = t.astype(int); L = (t[..., 3] > 0) & (t[..., 2] - t[..., 0] > 40) & (t[..., 1] - t[..., 0] > 30); q = lambda h: toni(h)[0]
    A, B, C, D = q('56aab2'), q('66cfca'), q('3f8894'), q('2b6670'); alto = {}
    for x in range(13, 75):
        ys = np.nonzero(L[46:150, x])[0] + 46
        if not len(ys): continue
        y0 = 53 + int(round(8 * np.sqrt(max(0.0, 1 - ((x - 43.5) / 31) ** 2)))); alto[x] = y0; y1 = 128 + int(round(15 * np.sqrt(max(0.0, 1 - ((x - 43.5) / 31.5) ** 2)))); arco = 128 - int(round(13 * np.sqrt(max(0.0, 1 - ((x - 43.5) / 29) ** 2))))
        for y in range(y0, y1 + 1):
            if P[y, x, 3] == 0: continue
            c = B if 33 <= x <= 57 else A
            if 24 <= x <= 29 and 68 - (x - 24) // 2 <= y <= 120 - (x - 24): c = q('d2f0ee') if x < 26 else q('a9d3e6')
            if y > arco: c = C
            elif y == arco and 15 <= x <= 72: c = D
            if y < y0 + 2: c = D
            elif y < y0 + 6: c = C
            if y >= y1 - 1: c = q('8cc8cc')
            if x <= 14: c = q('8cc8cc')
            if x >= 73: c = q('5fe0da')
            P[y, x, :3] = c
    P[157:164, 36:51, :3] = D; P[158:163, 37:50, :3] = q('5fe0da'); P[158, 37:50, :3] = q('d2f0ee')
    return P


def solo(nome):
    """un pezzo che non viene da una mappa: su un fondo che non c'entra, e il fondo poi non entra nel pezzo"""
    from scipy import ndimage as ndi
    file = 'pezzi/base/%s.png' % nome; P = np.asarray(di_prima(file).convert('RGBA')).copy(); op = P[..., 3] > 0; M = np.zeros((P.shape[0] + 12, P.shape[1] + 12, 3), np.uint8); M[:] = (255, 0, 255); M[6:-6, 6:-6][op] = P[op, :3]
    l, n = regioni(M, 30.0); fuori = np.zeros(n, bool); f = l[6:-6, 6:-6]; fuori[np.unique(l[0])] = True; via = op & fuori[f]
    if via.any(): iy, ix = ndi.distance_transform_edt(~(op & ~fuori[f]), return_distances=False, return_indices=True); f[via] = f[iy[via], ix[via]]
    J = rifinisci(assegna(M, l, n))[6:-6, 6:-6]; prima = len(np.unique(P[op, :3], axis=0)); P[op, :3] = TONI[J][op]; Image.fromarray(P).save(os.path.join(ART, file))
    if nome == 'capsula_crio': Image.fromarray(tubo_crio(P, np.asarray(di_prima(file).convert('RGBA')))).save(os.path.join(ART, file))
    if nome == 'capsula_medica': Image.fromarray(P[:, ::-1]).save(os.path.join(ART, 'pezzi/base/capsula_medica_specchio.png'))
    return 'pezzo %-18s colori %3d -> %2d' % (nome, prima, len(np.unique(P[op, :3], axis=0)))


def _fa(v): return stanza(v) if v in BASE else solo(v)


if __name__ == '__main__':
    from multiprocessing import Pool
    a = sys.argv[1:]; cosa = [v for v in a[1:] if v in BASE or v in SOLI] or (list(BASE) + SOLI)
    if not a or a[0] != 'base': sys.exit(__doc__)
    lungo(np.zeros((12, 12, 3), np.float32), direzioni(10), 11.0); cosa.sort(key=lambda v: v in SOLI)
    with Pool(min(4, os.cpu_count() or 1)) as p:
        for r in p.imap_unordered(_fa, cosa): print(r, flush=True)
