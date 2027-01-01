"""Sotto la grande casa: la stanza del boss (1 gennaio 2027; Bru: "creiamo la stanza del boss, lungo cammino verso l'altare, al
passaggio si accendono le candele sparte ai lati della stanza sono sparse in modo disordinato come in un luogo di culto, poi
l'altare a tre piani di strana forma geometrica tutta la stanza e' strana bizzarra e deforme, per terra sui primi gradini
dell'altare il boss, la bambola che non si muove ancora, metti anche il resto degli oggetti che sai").

    /usr/bin/python3 -I strumenti/livelli/casa_altare.py [cartella_prove]      (25 s, dai pezzi della casa)

La stanza e' una casa delle bambole smontata: il pavimento in mezzo, le pareti aperte attorno, cucite fra loro col filo rosso
come la bambola. La navata ondeggia, la scacchiera gira a vortice sotto l'altare. Le pareti e i pavimenti si compongono dritti coi
pezzi dei disegni di Bru, poi si piegano a pixel interi (deforma.py). L'altare: tre girandole di pietra (sette, cinque e tre lame)
girate una sull'altra, coi blocchi e le lastre di Bru su tre rampe di colore. In fondo la porta enorme del gioco, incassata nella
roccia, col suo meccanismo circolare fermo. Le candele: gruppi sparsi (casa_sotto_pezzi.py), spente; la pagina le accende quando Lei
passa. Poi casa_stanze.py (le uscite) e casa_sotto_notte.py."""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_cantina as cc         # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_altare'
LUCE = sp.LUCE
W, H = 1480, 2760
CX, CY = 748, 716                                 # il centro dell'altare
# il pavimento dell'abside: sette lati, tutti diversi; in alto quello della porta enorme, in basso l'angolo dove entra la navata
VERTICI = np.array([(505, 332), (975, 332), (1226, 596), (1136, 930), (760, 1136), (334, 962), (240, 588)], float)
FONDO_SU = 300                                    # quanto e' alta la parete della porta enorme
ALTA = 205                                        # e le altre
Y0, FINE = 1136, 2604                             # dove comincia la navata, e dove finisce (la porta da cui si arriva)
VIOLA = [(0, (9, 6, 13)), (50, (26, 20, 34)), (90, (50, 40, 62)), (130, (80, 68, 92)), (170, (116, 102, 126)), (210, (158, 146, 164))]
MALVA = [(0, (12, 9, 14)), (50, (36, 30, 40)), (90, (70, 60, 72)), (130, (108, 96, 106)), (170, (148, 136, 142)), (210, (190, 180, 180))]
OSSO = [(0, (16, 12, 12)), (50, (50, 42, 40)), (90, (96, 84, 74)), (130, (142, 128, 110)), (170, (184, 172, 148)), (210, (222, 214, 190))]
ROCCIA = [(0, (6, 5, 9)), (50, (18, 15, 24)), (90, (36, 31, 44)), (130, (58, 51, 66)), (170, (84, 75, 92)), (210, (118, 107, 124))]
FERRO = [(0, (5, 5, 8)), (40, (17, 16, 22)), (70, (33, 31, 41)), (100, (54, 51, 64)), (140, (88, 83, 100)), (200, (140, 133, 150))]
SCH = 0.68                                        # quanto il piano dell'altare e' schiacciato (vista di tre quarti)
PIANO = 42                                        # quanto e' alto ogni piano


def rampa(rgb, R):
    l = rgb.astype(float) @ LUCE
    return np.stack([np.interp(l, [a for a, _ in R], [c[k] for _, c in R]) for k in range(3)], -1)


def tono(R, v):
    return tuple(int(round(float(np.interp(v, [a for a, _ in R], [c[k] for _, c in R])))) for k in range(3))


def liscio(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------------------------- la navata che ondeggia
def asse(y):
    t = liscio((np.asarray(y, float) - 1080) / 320.0)
    return 760 - 12 * liscio((1100 - np.asarray(y, float)) / 200.0) + t * (108 * np.sin((y - 1136) / 232.0) + 30 * np.sin((y - 1136) / 97.0 + 0.9))


def mezza(y, lato):
    y = np.asarray(y, float)
    k = np.clip((y - Y0) / (FINE - Y0), 0, 1)
    b = 196 - 84 * k
    return b + (17 * np.sin(y / 118.0 + 0.6) + 9 * np.sin(y / 41.0) if lato < 0 else 19 * np.sin(y / 141.0 + 2.4) + 8 * np.sin(y / 53.0 + 1)) * (1 - 0.45 * k)


def profonda(y):
    return 205 - 78 * np.clip((np.asarray(y, float) - Y0) / (FINE - Y0), 0, 1)


# --------------------------------------------------------------------------------------------- i teli dritti
def scacchiera(nx, ny, rng):
    """i quadri bianchi e neri del foglio (solo quelli col bordo pulito), un poco piu' sporchi"""
    c = np.asarray(Image.open(os.path.join(ART, ci.CART, 'caselle.png')).convert('RGB'))
    T = [c[:, k * 30:(k + 1) * 30] for k in range(84)]

    def sana(t):
        l = t @ LUCE
        return abs(l[:, :3].mean() - l[:, 8:22].mean()) < 9 and abs(l[:, -3:].mean() - l[:, 8:22].mean()) < 9
    B, N = [t for t in T[:42] if sana(t)], [t for t in T[42:] if sana(t)]
    P = np.zeros((ny * 30, nx * 30, 3), np.uint8)
    for j in range(ny):
        for i in range(nx):
            q = B if (i + j) % 2 == 0 else N
            P[j * 30:j * 30 + 30, i * 30:i * 30 + 30] = np.rot90(q[rng.integers(len(q))], rng.integers(4))
    return P


def telo(el, larga, alta, carta, cose, seme, strappi=3):
    M = np.zeros((alta, larga, 3), np.uint8)
    st.parete(M, {'W': larga, 'muro': alta, 'lato': 20, 'carta': carta, 'strappi': strappi}, el, np.random.default_rng(seme))
    for n, x, y in cose:
        t = so.pezzo(n)
        ci._metti(M, t, x - t.shape[1] // 2, y)
    return M


def ruota():
    """il meccanismo circolare: la ruota della turbina dello Squarcio, intera (sotto il piedistallo la copriva)"""
    a = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/turbina.png')).convert('RGBA')).copy()
    cx, cy, r = RUOTA
    q = a[cy - r:cy + r + 1, cx - r:cx + r + 1].copy()
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    sotto = yy > 0.52 * r                          # la parte coperta dal piedistallo: quella di sopra, capovolta
    q[sotto] = q[::-1][sotto]
    q[np.hypot(xx, yy) > r + 0.4, 3] = 0
    q[..., :3] = np.where(q[..., 3:] > 127, np.clip(rampa(q[..., :3], FERRO) * 1.12, 0, 255), 0).astype(np.uint8)
    q[..., 3] = (q[..., 3] > 127) * 255
    return q


RUOTA = (126, 91, 82)


def porta_enorme(el, rng):
    """la parete di fondo: la carta strappata, la roccia, la porta enorme con la ruota in mezzo; 640 x FONDO_SU"""
    w, h = 640, FONDO_SU
    M = telo(el, w, h, 'carta_cella', [], 21, 0)
    A, B = cc.blocchi()
    R, _ = cc.corsi(h // 15 + 1, w, B, rng)
    R = np.clip(rampa(R[:h], ROCCIA), 0, 255).astype(np.uint8)
    # lo strappo nella carta: un contorno a denti, piu' largo in basso
    yy, xx = np.mgrid[0:h, 0:w]
    lati = []
    for s in (-1, 1):
        y, p = -6, []
        x = 176
        while y < h + 20:
            p.append((w / 2 + s * (x + rng.integers(-15, 16)), y)); y += int(rng.integers(13, 27)); x += rng.integers(-5, 9)
        lati.append(p)
    buco = np.zeros((h, w), np.uint8)
    cv2.fillPoly(buco, [np.array(lati[0] + lati[1][::-1], np.int32)], 1)
    b = buco > 0
    orlo = (cv2.dilate(buco, np.ones((3, 3), np.uint8)) > 0) & ~b
    M[b] = R[b]
    M[orlo] = (176, 158, 132)                     # la carta che si arriccia: il rovescio chiaro
    ombra = (cv2.dilate((~b).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & b
    M[ombra] = (M[ombra] * 0.55).astype(np.uint8)
    # la porta: stipiti e architrave di pietra, due ante di lamiera coi chiodi
    dw, dh = 262, 276
    x0, y0 = w // 2 - dw // 2, h - dh
    S = np.clip(rampa(cc.corsi(dh // 15 + 1, 30, B, rng)[0][:dh], VIOLA) * 1.05, 0, 255).astype(np.uint8)
    M[y0:h, x0 - 30:x0], M[y0:h, x0 + dw:x0 + dw + 30] = S, S[:, ::-1]
    M[y0:h, x0 - 31] = M[y0:h, x0 + dw + 30] = tono(VIOLA, 20)
    arc = np.clip(rampa(cc.righe(A, 277, 289, dw + 76), VIOLA) * 1.15, 0, 255).astype(np.uint8)
    M[y0 - 12:y0, x0 - 38:x0 + dw + 38] = arc
    m = np.asarray(Image.open(os.path.join(ART, 'pezzi/squarcio/muro.png')).convert('RGB'))
    lastra = m[13:69]                             # le lastre coi chiodi
    for lato in (0, 1):
        a = np.zeros((dh, dw // 2, 3), np.uint8)
        for j in range(dh // 56 + 1):
            q = lastra[:, 12 + (j * 78 + lato * 41) % 130:][:, :dw // 2][:max(0, dh - j * 56)]
            a[j * 56:j * 56 + q.shape[0], :q.shape[1]] = q
        a = np.clip(rampa(a, FERRO), 0, 255)
        a[:, :5] *= 1.25; a[:, 5] = tono(FERRO, 10); a[:, -6:-1] *= 1.18; a[:, -7] = tono(FERRO, 10); a[:5] *= 1.25; a[5] = tono(FERRO, 10)
        a = np.clip(a, 0, 255).astype(np.uint8)
        M[y0:h, x0 + lato * (dw // 2):x0 + lato * (dw // 2) + dw // 2] = a
    M[y0:h, w // 2 - 1:w // 2 + 1] = (3, 3, 5)                                       # dove le ante si toccano
    M[y0:y0 + 7, x0:x0 + dw] = (M[y0:y0 + 7, x0:x0 + dw] * 0.5).astype(np.uint8)     # l'ombra dell'architrave
    M[y0:h, x0:x0 + 5] = (M[y0:h, x0:x0 + 5] * 0.55).astype(np.uint8)
    r = ruota()
    ci._metti(M, np.dstack([np.full(r.shape[:2] + (3,), 4, np.uint8), r[..., 3:]]), w // 2 - r.shape[1] // 2 + 3, y0 + 52 + 4)
    ci._metti(M, r, w // 2 - r.shape[1] // 2, y0 + 52)
    return M


# --------------------------------------------------------------------------------------------- l'altare
def girandola(n, fuori, dentro, giro, storta, cx, cy):
    """n lame: le valli a 'dentro', le punte a 'fuori', spostate di 'storta' (frazione del passo)"""
    p, s = [], 360.0 / n
    for k in range(n):
        a, b = np.deg2rad(giro + s * k), np.deg2rad(giro + s * (k + storta))
        p += [(cx + dentro * np.cos(a), cy + SCH * dentro * np.sin(a)), (cx + fuori * np.cos(b), cy + SCH * fuori * np.sin(b))]
    return np.array(p)


PIANI = [(girandola(7, 292, 196, 90 - 360 / 7 * 0.34, 0.68, CX, CY), VIOLA, 20),
         (girandola(5, 202, 124, 90 - 72 * 0.62, 0.30, CX - 3, CY - 4), MALVA, -24),
         (girandola(3, 136, 84, 90 - 60 + 8, 0.66, CX + 2, CY - 12), OSSO, 9)]


class Altare:
    def __init__(self, M, el, rng):
        self.M, self.el, self.rng = M, el, rng
        self.H, self.W = M.shape[:2]
        self.yy, self.xx = np.mgrid[0:self.H, 0:self.W].astype(float)
        self.sagoma = np.zeros((self.H, self.W), bool)      # quello che l'altare copre
        self.ripiani = []                                 # dove si cammina, piano per piano
        self.A, self.B = cc.blocchi()
        ls = np.asarray(Image.open(os.path.join(ART, ci.CART, 'lastre.png')).convert('RGB'))
        L, passo, N = 38, el['lastre']['passo'], 22
        S = np.zeros((N * passo, N * passo, 3), np.uint8); S[:] = (96, 90, 84)
        for j in range(N):
            for i in range(N):
                q = int(rng.integers(14))
                S[j * passo + 1:j * passo + 1 + L, i * passo + 1:i * passo + 1 + L] = np.rot90(ls[:, q * L:(q + 1) * L], rng.integers(4))
        self.KS, self.lato = df.ingrandisci(S), N * passo

    def piano(self, k):
        P, R, giro = PIANI[k]
        P = P - [0, PIANO * k]
        larga, h = 1600, PIANO
        F = np.concatenate([cc.righe(self.A, 277, 289, larga), cc.corsi(h // 15 + 1, larga, self.B, self.rng)[0]])[:h]
        KF = df.ingrandisci(F)
        M, xx, yy = self.M, self.xx, self.yy
        area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
        Q = P if area > 0 else P[::-1]
        facce, da = [], 0
        for i in range(len(Q)):
            a, b = Q[i], Q[(i + 1) % len(Q)]
            e = b - a
            facce.append((max(a[1], b[1]), a, b, e[1], -e[0], np.hypot(e[0], e[1] / SCH), da)); da += facce[-1][5] + 37
        # l'ombra sul piano di sotto, attaccata alla pietra
        base = np.zeros(self.sagoma.shape, np.uint8)
        cv2.fillPoly(base, [np.round(P).astype(np.int32)], 1)
        for s, v in ((13, 0.80), (6, 0.66)):
            o = cv2.dilate(base, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * s + 1, s + 1)), anchor=(s - s // 3, s // 2 - 1)) > 0
            o &= ~(base > 0)
            M[o] = (M[o] * v).astype(np.uint8)
        for _, a, b, nx, ny, lung, da in sorted(facce, key=lambda f: f[0]):
            if ny <= 0 or abs(b[0] - a[0]) < 1:
                continue
            t = (xx - a[0]) / (b[0] - a[0]); v = a[1] + t * (b[1] - a[1]) - yy
            m = (t >= 0) & (t <= 1) & (v >= 0) & (v < h)
            d = nx / np.hypot(nx, ny / SCH)
            luce = 1.02 if d < -0.5 else 0.88 if d < 0.15 else 0.72 if d < 0.6 else 0.58
            M[m] = np.clip(rampa(df.campiona(KF, (da + t[m] * lung) % larga, h - 1 - v[m]), R) * luce, 0, 255).astype(np.uint8)
            self.sagoma |= m
        T = P - [0, h]
        m = np.zeros(self.sagoma.shape, np.uint8); cv2.fillPoly(m, [np.round(T).astype(np.int32)], 1); m = m > 0
        c, g = T.mean(0), np.deg2rad(giro)
        dx, dy = xx - c[0], (yy - c[1]) / SCH
        u, v = dx * np.cos(g) + dy * np.sin(g) + self.lato / 2, -dx * np.sin(g) + dy * np.cos(g) + self.lato / 2
        M[m] = np.clip(rampa(df.campiona(self.KS, u[m], v[m]), R) * 0.95, 0, 255).astype(np.uint8)
        d = cv2.distanceTransform(np.pad(m.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
        M[m & (d <= 7)] = tono(R, 150); M[m & (d <= 2)] = tono(R, 215); M[m & (d > 7) & (d <= 8.2)] = tono(R, 40)
        self.sagoma |= m
        self.ripiani.append(m)
        return m

    def scala(self, k, cx, larga, y_alto, gradini, pedate):
        """una rampa di gradini davanti al piano k: dall'orlo di sopra (y_alto) scende di PIANO; torna il rettangolo"""
        R = PIANI[k][1]
        alzata = [int(round(PIANO * (i + 1) / (gradini + 1))) - int(round(PIANO * i / (gradini + 1))) for i in range(gradini + 1)]
        y = y_alto
        F = cc.corsi(3, larga + 120, self.B, self.rng)[0]
        ls = df.ingrandisci(np.asarray(Image.open(os.path.join(ART, ci.CART, 'lastre.png')).convert('RGB'))[:, :38 * 14])
        M = self.M
        for i, al in enumerate(alzata):
            w = larga + 2 * sum(pedate[j][1] for j in range(i))           # i gradini in basso sono piu' larghi
            x0 = cx - w // 2
            r = np.clip(rampa(F[2 + (15 * (i % 3)):][:al, 7 * i:7 * i + w], R) * 0.80, 0, 255).astype(np.uint8)
            M[y:y + al, x0:x0 + w] = r
            M[y, x0:x0 + w] = tono(R, 54); M[y + al - 1, x0:x0 + w] = tono(R, 24)
            self.sagoma[y:y + al, x0:x0 + w] = True
            y += al
            if i < gradini:
                p, piu = pedate[i]
                w2 = w + 2 * piu; x0 = cx - w2 // 2
                xx, yy = np.meshgrid(np.arange(w2), np.arange(p))
                t = np.clip(rampa(df.campiona(ls, (xx + 131 * i + 17) % (38 * 14), 4 + yy / SCH), R), 0, 255).astype(np.uint8)
                M[y:y + p, x0:x0 + w2] = t
                M[y:y + p, x0] = M[y:y + p, x0 + w2 - 1] = tono(R, 60)
                M[y + p - 1, x0:x0 + w2] = tono(R, 215); M[y + p - 2, x0:x0 + w2] = tono(R, 150)
                M[y:y + 2, x0:x0 + w2] = tono(R, 70)
                self.sagoma[y:y + p, x0:x0 + w2] = True
                y += p
        return [int(cx - w // 2), int(y_alto), int(cx + w // 2), int(y)]


def orlo_davanti(m, cx, larga):
    """la riga piu' bassa del ripiano su tutta la larghezza della scala: da li' parte la rampa"""
    q = m[:, cx - larga // 2:cx + larga // 2]
    return int(min(np.nonzero(q[:, i])[0].max() for i in range(q.shape[1])))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(5)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    # dove c'e' pavimento
    ax, mL, mR, pr = asse(yy), mezza(yy, -1), mezza(yy, 1), profonda(yy)
    nav = (xx > ax - mL) & (xx < ax + mR) & (yy > Y0 - 130) & (yy < FINE)
    dentro = np.ones((H, W), bool)
    lati = []
    for k in range(7):
        a, b = VERTICI[k], VERTICI[(k + 1) % 7]
        e = b - a; l = np.hypot(*e); e = e / l
        n = np.array([e[1], -e[0]])
        if n @ (np.array([CX, CY]) - a) > 0: n = -n
        h = (xx - a[0]) * n[0] + (yy - a[1]) * n[1]
        q = (xx - a[0]) * e[0] + (yy - a[1]) * e[1]
        dentro &= h < 0
        lati.append((a, b, e, n, l, h, q))
    pav = dentro | nav
    # la scacchiera: dritta, poi col vortice attorno all'altare, le onde, e la navata che la porta con se'
    K = df.ingrandisci(scacchiera(72, 122, rng))
    dx, dy = xx - CX, (yy - CY - 30) / 0.80
    g = np.exp(-(np.hypot(dx, dy) / 335.0) ** 2)
    al, s = 2.15 * g, 1 + 0.5 * g
    u = CX + 400 + s * (dx * np.cos(al) - dy * np.sin(al)) - np.where(yy > 1000, ax - asse(1000.0), 0)
    v = CY + 320 + s * (dx * np.sin(al) + dy * np.cos(al))
    v = v + 9 * np.sin(u / 70.0) + 7 * np.sin(v / 90.0); u = u + 10 * np.sin(v / 80.0)
    q = df.campiona(K, u[pav], v[pav], True).astype(float)
    M[pav] = np.clip(np.where((q @ LUCE > 110)[:, None], q * [0.80, 0.77, 0.74], q * [1.0, 0.94, 1.06]), 0, 255).astype(np.uint8)
    so.toppe(M, el, TOPPE, pav, rng)
    # le pareti: ogni pixel fuori dal pavimento va alla parete piu' vicina
    vicina, quale = np.full((H, W), 1e9), np.full((H, W), -1)
    alte = [FONDO_SU] + [ALTA] * 6
    teli = [porta_enorme(el, rng)] + [telo(el, 900, ALTA, c, cose, 30 + i) for i, (c, cose) in enumerate(PARETI)]
    dati = []
    for k, (a, b, e, n, l, h, q) in enumerate(lati):
        sv = SVASO[k]
        m = (h >= 0) & (h < alte[k]) & (q > -h * sv[0]) & (q < l + h * sv[1]) & ~pav & ~((k in (3, 4)) & (yy > Y0 + 190))
        m &= h < vicina
        vicina[m] = h[m]; quale[m] = k
        verso = 1 if e[0] * n[1] - e[1] * n[0] < 0 else -1
        w = teli[k].shape[1]
        dati.append((w / 2 + verso * (q - l / 2), alte[k] - 1 - h))
    lungo = FINE - Y0 + 260
    for k, lato, pezzi_ in ((7, -1, NAVATA_SX), (8, 1, NAVATA_DX)):
        # la parete e' fatta di teli diversi cuciti uno all'altro; quella che si abbassa perde la carta, non la boiserie
        T, x = np.zeros((ALTA, lungo, 3), np.uint8), 0
        for i, (larga, carta, cose) in enumerate(pezzi_):
            T[:, x:x + larga] = telo(el, larga, ALTA, carta, cose, 50 + 10 * k + i, 2)[:, :max(0, lungo - x)]
            x += larga
            if x < lungo - 20:
                so.cucitura_dritta(T, x, 8, ALTA - 4, rng)
        teli.append(T)
        h = (xx - ax - mR) if lato > 0 else (ax - mL - xx)
        m = (h >= 0) & (h < pr) & (yy > Y0 - 200) & (yy < FINE) & ~pav & (h < vicina)
        # contro le pareti dell'abside la cucitura sta a mezza strada
        vicina[m] = h[m]; quale[m] = k
        c = (yy - Y0 + 200) if lato > 0 else lungo - 1 - (yy - Y0 + 200)
        # la riga del telo: dal pavimento la boiserie intera, poi la carta; in cima sempre il cornicione
        r = np.where(h < 78, ALTA - 1 - h, np.where(pr - h < 24, pr - h - 1, ALTA - 1 - h))
        dati.append((c, r))
    # la parete in fondo alla navata, aperta verso il basso, con la porta capovolta da cui si arriva
    x_fine = int(round(float(asse(FINE))))
    T = telo(el, 420, 124, 'carta_vecchia', [], 91, 1)
    p = so.pezzo('porta_arco'); ci._metti(T, p, 210 - p.shape[1] // 2, 124 - p.shape[0])
    teli.append(T)
    hh = yy - FINE
    m = (hh >= 0) & (hh < 124) & (xx > x_fine - mL - 0.12 * hh) & (xx < x_fine + mR + 0.12 * hh)
    quale[m] = 9; vicina[m] = hh[m]
    dati.append((210 - (xx - x_fine), 123 - hh))
    for k, (c, r) in enumerate(dati):
        m = quale == k
        if m.any():
            M[m] = df.campiona(df.ingrandisci(teli[k]), c[m], r[m])
    # il filo scuro dove le pareti toccano il pavimento, e l'ombra di pietra sul pavimento contro le pareti di sopra
    M[(quale >= 0) & (vicina < 1)] = (14, 10, 12)
    fuori = (~pav).astype(np.uint8)
    for s, v_ in ((11, 0.78), (5, 0.60)):
        o = (cv2.dilate(fuori, np.ones((s, s), np.uint8), anchor=(s // 2, s // 2)) > 0) & pav
        M[o] = (M[o] * v_).astype(np.uint8)
    so.cuciture_pareti(M, quale, pav, vicina, rng)
    # dove due pareti si aprono a ventaglio, i lacci
    for k in range(7):
        p, prima, dopo = VERTICI[k], lati[k - 1], lati[k]
        so.lacci(M, quale, [(p, prima[3] + prima[2] * SVASO[k - 1][1], dopo[3] - dopo[2] * SVASO[k][0], min(alte[k - 1], alte[k]) - 6)])
    # l'altare
    A = Altare(M, el, rng)
    R1 = A.piano(0)
    y1 = orlo_davanti(R1, CX, 120)
    s1 = A.scala(0, CX, 120, y1, 4, [(8, 3), (9, 5), (18, 15), (28, 22)])
    visto1 = R1.copy(); prima = A.sagoma.copy()
    A.sagoma[:] = False
    R2 = A.piano(1)
    x2 = CX + 30
    s2 = A.scala(1, x2, 74, orlo_davanti(R2, x2, 74), 3, [(7, 0), (8, 3), (9, 4)])
    visto1 &= ~A.sagoma; sopra1 = A.sagoma.copy()
    visto2 = R2.copy(); A.sagoma[:] = False
    R3 = A.piano(2)
    x3 = CX - 18
    s3 = A.scala(2, x3, 58, orlo_davanti(R3, x3, 58), 3, [(7, 0), (7, 2), (8, 3)])
    visto2 &= ~A.sagoma; visto1 &= ~A.sagoma
    sagoma = prima | sopra1 | A.sagoma
    # la passatoia, dalla porta ai gradini
    KP = df.ingrandisci(so.corsia(el, 2000))
    y_fine = s1[3]
    m = (np.abs(xx - ax) < 37) & (yy < FINE) & (yy >= y_fine)
    M[m] = df.campiona(KP, xx[m] - ax[m] + 37, yy[m] - y_fine)
    filo_rosso(M, pav, y_fine)
    M[y_fine:y_fine + 7, CX - 124:CX + 124][pav[y_fine:y_fine + 7, CX - 124:CX + 124]] = (M[y_fine:y_fine + 7, CX - 124:CX + 124][
        pav[y_fine:y_fine + 7, CX - 124:CX + 124]] * 0.62).astype(np.uint8)            # l'ombra del primo gradino

    # ------------------------------------------------------------------------------------------ dove si cammina
    lontano = cv2.distanceTransform(pav.astype(np.uint8), cv2.DIST_L2, 5)
    ok = pav & (lontano > 11) & (cv2.dilate(sagoma.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0)
    ok |= (np.abs(xx - asse(FINE)) < 40) & (yy > FINE - 40) & (yy < FINE - 2)                 # la soglia della porta
    for v, (x0, y0, x1, y1_), fondo_y in ((visto1, s1, None), (visto2, s2, None), (R3, s3, None)):
        d = cv2.distanceTransform(np.pad(v.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
        ok |= d > 10
        ok[y0 - 13:y1_ + 8, x0 + 9:x1 - 9] = True                                           # la sua rampa
    x0, _, x1, y1_ = s3                                                                     # i piedi dell'ultima: li' il ripiano e' stretto
    ok[y1_:y1_ + 18, x0 + 30:x1 - 2] |= visto2[y1_:y1_ + 18, x0 + 30:x1 - 2]
    # ------------------------------------------------------------------------------------------ le cose
    E = so.sotto_json()
    pezzi, candele = [], []

    def metti(f, x, y, rx=0, ry=0, piede=None):
        t = so.pezzo(f); h, w = t.shape[:2]
        px, py = piede or (w // 2, h)
        pezzi.append([f if f.endswith('.png') else ci.CART + f + '.png', int(x), int(y), int(px), int(py)])
        if rx:
            so.ellisse_chiusa(ok, x, y - ry * 0.4, rx, ry)

    def candela(nome, x, y, **q):
        p, g = so.gruppo_candele(E, nome, x, y, **q)
        pezzi.append(p); candele.append(g)
        w = E[nome]['w']
        so.ellisse_chiusa(ok, x, y - 1, w / 2 + 7, 9 if w < 40 else 13)
    sotto = 'pezzi/casa/sotto/'
    # la bambola, buttata su un fianco sui primi gradini
    metti(sotto + 'bambola.png', CX - 6, s1[3] - 12, 38, 13, (30, 33))
    boss = [CX - 6, s1[3] - 12]
    # sull'altare: la fotografia, le lettere mai spedite, la bottiglia, le candele consumate
    xa, ya = CX + 8, int(np.nonzero(R3[:, CX + 8])[0].min())
    metti(sotto + 'foto.png', xa, ya + 30, 34, 9)
    metti(sotto + 'lettere.png', xa + 6, ya + 60, 30, 9)
    metti(sotto + 'bottiglia_vino.png', xa + 47, ya + 44, 9, 6)
    foto = [xa, ya + 30]
    for i, (nome, x, y) in enumerate(ALTARE_CANDELE):                       # si accendono tutte insieme, un giro dal basso in alto
        candela(nome, CX + x, CY + y)
        candele[-1]['da'], candele[-1]['dopo'], candele[-1]['r'] = ALTARE_DA, round(0.17 * max(0, i - 1), 2), 0
    for f, x, y in ALTARE_STATUE:
        metti(f, CX + x, CY + y, 26, 10)
    # le colonne storte: agli angoli dell'abside e lungo la navata
    for k, x, y in COLONNE + [(k, int(asse(y)) + l * (int(mezza(y, l)) - 27), y) for k, l, y in COLONNE_NAVATA]:
        metti(sotto + 'colonna_storta_%d.png' % k, x, y, 24, 11)
    for f, x, y in GIOCATTOLI + [(f, int(asse(y)) + l * (int(mezza(y, l)) - d), y) for f, l, y, d in GIOCATTOLI_NAVATA]:
        f = 'pezzi/casa/peluche/%s.png' % f
        t = so.pezzo(f); metti(f, x, y, t.shape[1] // 2 + 4, 8)
    # le candele sparse ai lati, in disordine: piu' fitte verso l'altare
    r2 = np.random.default_rng(23)
    posti = [(p[1], p[2], 30) for p in pezzi]

    def libero(x, y, rx, aria=10):
        return all(abs(x - a) > rx + c * 0.62 + aria or abs(y - b) > 22 + aria * 0.5 for a, b, c in posti)
    misure = {n: E[n]['w'] for n in sp.GRUPPI}
    for lato in (-1, 1):
        y = FINE - 46
        while y > Y0 + 26:
            k = (FINE - y) / (FINE - Y0)
            spazio = float(mezza(y, lato)) - 36 - 30                                # fra la passatoia e la parete
            scelte = [n for n in misure if misure[n] < spazio - 8]
            pesi = np.array([0.4 + (misure[n] / 70.0) * (0.3 + 1.6 * k) for n in scelte])
            n = str(r2.choice(scelte, p=pesi / pesi.sum())); w = misure[n]
            d = r2.uniform(w / 2 + 13, max(w / 2 + 14, spazio - w / 2 + 6))         # quanto e' lontano dalla parete
            x = float(asse(y)) + lato * (float(mezza(y, lato)) - d)
            if libero(x, y, w / 2):
                candela(n, x, y); posti.append((x, y, w))
            y -= r2.uniform(26, 74) * (1.25 - 0.5 * k)
    prove_, fatti = 0, 0
    while prove_ < 6000 and fatti < 34:
        prove_ += 1
        x, y = r2.uniform(250, 1220), r2.uniform(345, 1130)
        d = lontano[int(y), int(x)]
        if not dentro[int(y), int(x)] or not 20 < d < 78 or abs(x - float(asse(y))) < 120 and y > CY: continue
        if abs(x - 740) < 150 and y < 420: continue                            # davanti alla porta enorme si passa
        n = str(r2.choice(list(misure))); w = misure[n]
        if w / 2 + 9 > d or not libero(x, y, w / 2, 4): continue
        if cv2.dilate(sagoma.astype(np.uint8), np.ones((1, 1), np.uint8))[int(y) - 40:int(y) + 40, int(x) - int(w / 2) - 44:int(x) + int(w / 2) + 44].any(): continue
        candela(n, x, y); posti.append((x, y, w)); fatti += 1
        # si accendono passandoci vicino, o dopo quelle dell'altare: un'onda che da li' si allarga fino alle pareti
        candele[-1]['da'], candele[-1]['dopo'] = ALTARE_DA, round(1.7 + max(0, math.hypot(x - CX, y - CY) - 280) / 150 + float(r2.uniform(0, 0.35)), 2)
    print('candele: gruppi', len(candele), 'fiamme', sum(len(g['cime']) for g in candele), 'attorno', fatti)
    x_f = float(asse(FINE))
    uscite = USCITE
    partenza = (int(x_f), FINE - 44)
    leggere = [{'x': foto[0], 'y': foto[1] + 26, 'r': 46, 'cosa': 'la fotografia', 'testo': ['La stessa ragazzina delle altre foto. Stringe la bambola contro il fianco.']},
               {'x': foto[0] + 4, 'y': foto[1] + 46, 'r': 34, 'cosa': 'le lettere', 'testo': LETTERE},
               {'x': boss[0], 'y': boss[1], 'r': 58, 'cosa': 'la bambola', 'testo': ['Una bambola cucita a mano. Non ha un bel aspetto ma sembra essere stata amata.', 'Qualcosa di oscuro si annida tra le cuciture.']},
               {'x': 740, 'y': 346, 'r': 74, 'cosa': 'la porta enorme', 'testo': PORTA}]
    M, ok = so.scrivi_zona(ZONA, "L'altare", M, ok, pezzi, uscite, partenza, (0, -1), prove, candele=candele, leggere=leggere,
                           alza=[CY + 690, CY + 300, 210])                  # la vista sale verso l'altare: da che y, fin dove, quanto
    notte(M, pav, quale, vicina, pezzi, candele, prove)


def filo_rosso(M, pav, y0):
    """il filo che si e' sfilato dalla bambola: dalla porta ai gradini, molle per terra, un pixel e la sua ombra"""
    y = np.arange(y0, FINE - 2)
    k = (y - y0) / float(FINE - y0)
    x = asse(y) + 30 * np.sin(y / 61.0 + 0.4) * (0.35 + 0.65 * np.minimum(1, k * 5)) + 17 * np.sin(y / 23.0) * np.sin(y / 170.0)
    so.filo_per_terra(M, np.stack([x, y], 1), pav)


def notte(M, pav, quale, vicina, pezzi, candele, prove):
    """quasi buio: il pavimento si intuisce, le pareti si perdono salendo; il resto lo fanno le candele"""
    from scipy.ndimage import gaussian_filter
    livello = np.where(pav, 0.46, 0.0)
    livello = np.where(quale >= 0, 0.60 * (1 - 0.42 * np.clip(vicina / 205.0, 0, 1)), livello)
    livello = gaussian_filter(livello, 9)
    base = so.scrivi_notte(ZONA, livello, prove)
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(int(asse(1500)), 1500))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'alt_np.png'))
        o.crop((330, 420, 1170, 1120)).save(os.path.join(prove, 'alt_nz.png'))
        o.crop((400, 1180, 1100, 1700)).save(os.path.join(prove, 'alt_nn.png'))


ALTARE_DA = [CX, CY + 205, 178]                    # da dove si accendono quelle dell'altare: x, y, quanto vicino
ALTARE_CANDELE = [('candele_02', -92, 208), ('candele_04', 98, 210),                   # le prime due, ai lati della bambola
                  ('candele_04', -98, 92), ('candele_05', 132, 96), ('candele_07', -226, 30), ('candele_03', 226, -4), ('candele_02', 262, -32),
                  ('candele_08', -208, -116), ('candele_06', 172, -158), ('candele_02', -58, -214), ('candele_11', -132, -8), ('candele_03', 92, -24),
                  ('candele_04', -150, -112), ('candele_02', 158, -66), ('candele_02', 52, -196),
                  ('candele_01', -44, -84), ('candele_03', 92, -138), ('candele_02', -54, -134), ('candele_11', -50, -186), ('candele_04', 74, -168)]
ALTARE_STATUE = [('statua_anelli', -176, -6), ('pezzi/casa/sotto/gabbia_bambola.png', 192, -84)]
COLONNE = [(1, 522, 352), (2, 962, 352), (3, 1196, 606), (4, 268, 600), (2, 1106, 918), (1, 366, 950)]
COLONNE_NAVATA = [(4, -1, 1150), (3, 1, 1152), (1, -1, 1462), (2, 1, 1606), (3, -1, 1866), (4, 1, 2040), (2, -1, 2290), (1, 1, 2440)]
GIOCATTOLI = [('orso_grande', 612, 936), ('bambola_blu', 884, 930), ('coniglio', 914, 944), ('bambola_viola', 580, 950), ('gatto_nero', 430, 700),
              ('orso_vecchio', 1076, 764), ('bambola_rossa', 436, 880), ('orso_rosso', 1010, 884)]
GIOCATTOLI_NAVATA = [('bambola_marinara', -1, 1250, 40), ('orso_miele', 1, 1330, 46), ('bambola_ricci', 1, 1700, 42), ('orso_blu', -1, 1580, 40),
                     ('cagnolino', -1, 1990, 36), ('bambola_fiocco', 1, 1880, 40), ('orsetto', 1, 2200, 34), ('bambola_oliva', -1, 2420, 32)]
# il testo del gioco (data/vuoti/casa_gigante.json)
LETTERE = ['Lettere mai spedite, scritte dai genitori. Riesci a leggere solo alcune parole: «Alla mia piccola Lylloh...»',
           '«Se solo non avessimo preteso così tanto da te», dice una. Un\'altra si interrompe a metà frase.']
PORTA = ['Una porta enorme, sproporzionata perfino per questa casa, incassata nella roccia.',
         'Nessuna maniglia, solo un meccanismo circolare al centro, coperto di polvere e fermo da chissà quanto.']
USCITE = {'porta': {'rett': [int(round(float(asse(FINE)))) - 34, FINE - 18, int(round(float(asse(FINE)))) + 34, FINE - 2], 'entrata': [int(round(float(asse(FINE)))), FINE - 44],
                    'verso': [0, -1]}}
F_V, F_S, F_F, F_FA = 'cucito:vecchia', 'cucito:signore', 'cucito:fanciulla', 'cucito:famiglia'
FIN = 'finestra_viola'
# le pareti dell'abside dopo quella della porta enorme, in senso orario: la carta e le cose (nome, x nel telo largo 900, riga)
PARETI = [('carta_damasco', [(FIN, 450, 34), (F_V, 350, 26), (F_S, 550, 26)]),
          ('carta_vecchia', [(F_FA, 450, 26), (FIN, 545, 34), (FIN, 355, 34)]),
          ('carta_cella', [(FIN, 380, 34), (F_F, 490, 26), (FIN, 600, 34), (F_S, 300, 26)]),
          ('carta_damasco', [(FIN, 530, 34), (F_V, 430, 26), (FIN, 320, 34), (F_FA, 620, 26)]),
          ('carta_vecchia', [(F_S, 450, 26), (FIN, 355, 34), (FIN, 545, 34)]),
          ('carta_cella', [(FIN, 450, 34), (F_F, 350, 26), (F_FA, 550, 26)])]
SVASO = [(0.10, 0.10), (0.20, 0.22), (0.20, 0.16), (0.20, 0.0), (0.0, 0.20), (0.16, 0.22), (0.2, 0.2)]
NAVATA_DX = [(430, 'carta_vecchia', [(FIN, 300, 34)]),
             (330, 'carta_cella', [(F_V, 90, 26), (FIN, 220, 34)]), (400, 'carta_damasco', [(F_S, 80, 26), (FIN, 200, 34), (F_F, 320, 26)]),
             (360, 'carta_vecchia', [(FIN, 110, 34), (F_FA, 250, 26)]), (420, 'carta_cella', [(F_V, 90, 26), (FIN, 230, 34)])]
NAVATA_SX = [(390, 'carta_damasco', [(FIN, 150, 34), (F_S, 300, 26)]), (350, 'carta_cella', [(F_F, 90, 26), (FIN, 230, 34)]),
             (410, 'carta_vecchia', [(F_V, 80, 26), (FIN, 210, 34), (F_FA, 340, 26)]), (340, 'carta_damasco', [(FIN, 110, 34), (F_S, 240, 26)]),
             (500, 'carta_cella', [(FIN, 120, 34)])]
# le toppe cucite sul pavimento: centro, raggio, quanti lati, di che cosa, quanto e' girata la stoffa
TOPPE = [((610, 1330), 58, 6, 'parquet', 24), ((985, 1500), 52, 5, 'tappeto', -18), ((560, 1735), 46, 5, 'lastre', 31), ((800, 1905), 50, 6, 'parquet', -28),
         ((585, 2120), 44, 5, 'tappeto', 14), ((795, 2330), 40, 5, 'lastre', -22), ((330, 760), 60, 6, 'parquet', -16), ((1120, 690), 56, 5, 'lastre', 20),
         ((470, 425), 50, 6, 'tappeto', -30), ((1010, 1010), 54, 6, 'parquet', 37), ((1020, 430), 46, 5, 'parquet', 12)]

if __name__ == '__main__':
    main()
