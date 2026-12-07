"""Il lago sotto la cascata, nella scena dell'albero (Bru, con due immagini di altri autori da cui si prendono solo
l'impostazione e la tecnica: "siccome a destra non si va, fai che tutta la parte a destra e' occupata da un lago ...
il laghetto sotto la cascata"; "rifacciamo proprio il fiume e la cascata sopra").

  - la rupe a destra (da x RUPE_X0 al bordo) rifatta piu' alta, di massi tondi accatastati: ogni masso la luce in
    alto a sinistra, l'ombra in basso a destra, le crepe scure fra un masso e l'altro, il muschio sopra quelli in
    cima; sul bordo in alto l'erba del ripiano che pende sulla roccia a ciuffi;
  - sotto la rupe il lago: dalla riva di sinistra (mossa) fino al bordo della mappa a destra e giu' fino alla riva in
    basso, dove l'acqua esce nel ruscello che va al ruscello di Radenna (com'era). L'acqua, il letto, le fasce e la
    sabbia li fa acque.statica come per tutta l'acqua ferma; qui solo dove c'e' acqua (e il prato dove c'era il
    torrente vecchio fuori dal lago);
  - sul lago le luci del fondo che si muovono e i luccichii del sole: un pezzo a fotogrammi sopra la mappa (le linee
    delle celle, piu' chiare dove l'acqua e' bassa);
  - i pezzi: via quelli che finiscono nell'acqua o nella roccia; sulle rive sassi e cespugli, sull'acqua ninfee.

Lo chiama ombre_cose.rifai('albero') sulla mappa di base (lago()); i pezzi e le luci torrente_albero.py (posa()).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr      # noqa: E402
import ombre_nette as on           # noqa: E402

LIV = rr.LIV
W = 1280
RUPE_X0 = 984                      # da qui a destra la rupe nuova (a sinistra resta: la bocca della grotta)
FONDO_RUPE = 300                   # la riga dove la rupe entra nel lago
CORPO = (103, 196, 199)            # l'acqua nella mappa di base (acque.statica la riconosce e la rifa')
# la pietra dei massi (i colori della rupe di prima): luce .. ombra, e le crepe
PIETRA = [(222, 223, 216), (191, 192, 186), (161, 162, 156), (124, 134, 122), (73, 106, 104)]
CREPA = (55, 60, 82)
MUSCHIO = [(159, 228, 129), (133, 194, 100), (93, 155, 85), (59, 121, 67)]
LUCI_LAGO = 'pezzi/pianure/lago_luci.png'
N_LUCI, MS_LUCI = 8, 130


def _h(*k):
    v = 0
    for q in k:
        v = ((v ^ (int(q) + 0x9E3779B9)) * 2654435761 + 12345) & 0xFFFFFFFF
    v ^= v >> 15
    return (v * 2246822519 & 0xFFFFFFFF) / 4294967296.0


def riva_sinistra(y):
    """la riva di sinistra del lago alla riga y (fino a dove esce il ruscello)"""
    x = 998 + 10 * np.sin(y / 37.0) + 5 * np.sin(y / 13.0 + 1.0)
    if y > 600:                                   # in fondo si stringe verso il ruscello che esce
        x += (y - 600) * 0.75
    return x


def riva_sotto(x):
    """la riva in basso del lago alla colonna x"""
    return 628 + 9 * np.sin(x / 31.0) + 4 * np.sin(x / 11.0 + 2.0)


def maschere(C):
    """la rupe nuova (dalla cima della rupe di prima, colonna per colonna, fino a FONDO_RUPE) e il lago"""
    H = C.shape[0]
    import torrente_albero as ta
    acq = ta._acqua(C)
    roccia = np.zeros(acq.shape, bool)              # solo la pietra della rupe (non il contorno del torrente)
    for c in PIETRA:
        roccia |= np.all(C == np.array(c), -1)
    cima = np.zeros(W, int)
    for x in range(W):
        ys = np.nonzero(roccia[150:FONDO_RUPE, x])[0]
        cima[x] = 150 + ys.min() if len(ys) else FONDO_RUPE
    # la cima lisciata (niente denti di un pixel); dove passa il torrente quella dei vicini
    c = cima.astype(float)
    vicino = np.zeros(W, bool)
    for x in range(RUPE_X0 - 8, W):
        if acq[150:FONDO_RUPE, max(0, x - 6):x + 7].any():
            vicino[x] = True
    c[vicino] = np.nan
    ok = ~np.isnan(c)
    c = np.interp(np.arange(W), np.nonzero(ok)[0], c[ok])
    k = np.ones(7) / 7
    c = np.convolve(np.pad(c, 3, mode='edge'), k, 'valid')
    cima = np.rint(c).astype(int)
    yy, xx = np.mgrid[0:H, 0:W]
    fondo = FONDO_RUPE + np.rint(3 * np.sin(np.arange(W) / 17.0)).astype(int)
    rupe = (xx >= RUPE_X0) & (yy >= cima[None, :]) & (yy < fondo[None, :])
    sx = np.array([riva_sinistra(y) for y in range(H)])
    sotto = np.array([riva_sotto(x) for x in range(W)])
    lago = (xx >= sx[:, None]) & (yy >= fondo[None, :]) & (yy <= sotto[None, :]) & (xx >= RUPE_X0)
    # il ruscello che esce in basso: quello di prima, dove c'era, sotto il lago
    lago |= acq & (yy > 560) & (xx > 990)
    return rupe, lago, cima, fondo


def massi(H, rupe, cima, fondo):
    """i massi della rupe: [(cx, cy, rx, ry, fila)] a file accatastate, sfalsate, di misure diverse (i piu' grossi in
    basso)"""
    out = []
    y = int(cima[RUPE_X0:].min()) - 4
    fila = 0
    while y < FONDO_RUPE + 10:
        x = RUPE_X0 - 16 + int(_h(fila, 1) * 18)
        while x < W + 30:
            g = 1.0 + 0.25 * (y - 200) / 100.0
            rx = (13 + _h(x, fila, 2) * 12) * g
            ry = (10 + _h(x, fila, 3) * 7) * g
            out.append((x + rx, y + ry * 0.9 + (_h(x, fila, 4) - 0.5) * 6, rx, ry, fila))
            x += int(rx * 1.75)
        y += int(15 * (1.0 + 0.25 * (y - 200) / 100.0))
        fila += 1
    return out


def dipingi_rupe(C, rupe, cima, fondo):
    """la rupe di massi tondi: per ogni pixel il masso piu' vicino (distanza a ellisse); la crepa dove due massi si
    toccano; dentro, i toni dalla luce (in alto a sinistra) all'ombra; il muschio sopra i massi della cima"""
    H = C.shape[0]
    M = massi(H, rupe, cima, fondo)
    ys, xs = np.nonzero(rupe)
    best = np.full(len(ys), 9e9)
    sec = np.full(len(ys), 9e9)
    idx = np.zeros(len(ys), int)
    for i, (cx, cy, rx, ry, _) in enumerate(M):
        d = np.sqrt(((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2)
        nuovo = d < best
        sec = np.where(nuovo, best, np.minimum(sec, d))
        idx = np.where(nuovo, i, idx)
        best = np.where(nuovo, d, best)
    out = C.copy()
    for k, (y, x) in enumerate(zip(ys, xs)):
        cx, cy, rx, ry, fila = M[idx[k]]
        u, v = (x - cx) / rx, (y - cy) / ry
        if sec[k] - best[k] < 0.12 or best[k] > 1.1:
            out[y, x] = CREPA if sec[k] - best[k] < 0.06 or best[k] > 1.18 else PIETRA[4]
            continue
        luce = -0.55 * u - 0.83 * v                     # verso in alto a sinistra
        giu = (y - cima[x]) / max(1.0, fondo[x] - cima[x])     # verso il lago la rupe e' all'ombra
        if best[k] > 0.84:
            t = 0 if luce > 0.5 else (4 if luce < -0.15 else 3)
        else:
            t = 1 if luce > 0.35 else (2 if luce > -0.3 else 3)
        if giu > 0.72 and t < 4:
            t += 1
        out[y, x] = PIETRA[t]
        # il muschio sopra i massi (fitto in cima, a chiazze piu' giu')
        if v < -0.45 and best[k] < 1.0 and (y - cima[x] < 22 or _h(idx[k], 5) < 0.35) and \
                _h(x // 3, y // 2, 9) < 0.9:
            out[y, x] = MUSCHIO[1] if luce > 0.55 else (MUSCHIO[2] if luce > 0.1 else MUSCHIO[3])
    # l'erba del ripiano che pende sul bordo: ciuffi di 1-4 pixel sotto la cima
    for x in range(RUPE_X0, W):
        n = int(_h(x // 2, 21) * 5) - 1
        for d in range(max(0, n)):
            y = cima[x] + d
            if rupe[y, x]:
                out[y, x] = MUSCHIO[1] if d == 0 else (MUSCHIO[2] if d < n - 1 else MUSCHIO[3])
    return out


def lago(C):
    """sulla mappa di base (RGB int): la rupe nuova e il lago; il prato dove c'era il torrente vecchio fuori dal lago.
    Torna la mappa e il lago (per i passi)"""
    import torrente_albero as ta
    H = C.shape[0]
    rupe, lag, cima, fondo = maschere(C)
    acq = ta._acqua(C)
    cont = np.zeros(acq.shape, bool)
    for c in ta.CONTORNI:
        cont |= np.all(C == np.array(c), -1)
    yy, xx = np.mgrid[0:H, 0:W]
    # il torrente vecchio sotto la rupe, fuori dal lago (e i sassolini della sua riva), torna prato (il prato del
    # seme della zona)
    prato = on._indici(C) >= 0
    vecchio = (acq | cont) & (yy >= FONDO_RUPE - 12) & ~lag & (xx > 960)
    for _ in range(2):
        q = np.pad(vecchio, 1)
        vecchio |= (q[:-2, 1:-1] | q[2:, 1:-1] | q[1:-1, :-2] | q[1:-1, 2:]) & ~prato & ~lag & ~rupe
    R = on.prato_rifatto('albero', H)
    C = C.copy()
    C[vecchio] = np.rint(R[vecchio]).astype(int)
    C = dipingi_rupe(C, rupe, cima, fondo)
    C[lag] = CORPO
    return C, lag | rupe


def luci(img, n=N_LUCI):
    """le luci del fondo e i luccichii sul lago: i fotogrammi (RGBA, grandi come il riquadro del lago) e l'angolo"""
    import acque
    m = np.zeros(img.shape[:2], bool)
    for c in acque.PAL.reshape(-1, 3):
        m |= np.all(img == c, -1)
    yy, xx = np.mgrid[0:img.shape[0], 0:W]
    m &= (xx >= RUPE_X0) & (yy >= FONDO_RUPE - 4) & (yy < 640)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    mm = m[y0:y1, x0:x1]
    prof = acque.distanza(mm, 40)
    Hh, Ww = mm.shape
    Y, X = np.mgrid[0:Hh, 0:Ww].astype(float)
    P = 16.0
    rw = (np.asarray(__import__('prato').liscio(Hh, Ww, 20, 20, 61)) - 0.5) * 10
    fot = []
    for f in range(n):
        tt = 2 * np.pi * f / n
        xw = X + rw + 2.0 * np.cos(tt + Y / 19.0)
        yw = Y - rw + 2.0 * np.sin(tt + X / 23.0)
        cx0, cy0 = np.floor(xw / P).astype(int), np.floor(yw / P).astype(int)
        f1 = np.full(mm.shape, 1e9)
        f2 = np.full(mm.shape, 1e9)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                cx, cy = cx0 + dx, cy0 + dy
                h1 = ((cx * 73856093) ^ (cy * 19349663)) & 0xFFFF
                fa = h1 / 65536.0 * 6.283
                jx = (((cx * 83492791) ^ (cy * 2654435)) & 0xFFFF) / 65536.0 - 0.5
                jy = (((cx * 2971215) ^ (cy * 9737333)) & 0xFFFF) / 65536.0 - 0.5
                px = (cx + 0.5 + 0.35 * np.cos(fa * 1.3 + tt) + jx * 0.6) * P
                py = (cy + 0.5 + 0.35 * np.sin(fa + tt) + jy * 0.6) * P
                d = np.hypot(xw - px, yw - py)
                f2 = np.where(d < f1, f1, np.minimum(f2, d))
                f1 = np.minimum(f1, d)
        linea = (f2 - f1 < 0.9) & mm
        a = np.zeros((Hh, Ww, 4))
        col = np.where((prof < 9)[..., None], np.array([212, 255, 242]),
                       np.where((prof < 20)[..., None], np.array([150, 222, 230]), np.array([92, 160, 204])))
        a[linea, :3] = col[linea]
        a[linea, 3] = 255
        # i luccichii: punti, trattini e stelle (come nel ruscello), a fotogrammi
        for k in range(70):
            T = 3 + int(_h(k, 1) * 5)
            fase = (f + int(_h(k, 2) * n)) % n
            if fase >= T or fase >= 4:
                continue
            giro = (f + int(_h(k, 2) * n)) // n
            gy, gx = int(_h(k, giro, 3) * Hh), int(_h(k, giro, 4) * Ww)
            if not mm[gy, gx] or prof[gy, gx] < 6:
                continue
            forma = [(0, 0)] if fase in (0, 3) else ([(0, 0), (-1, 0), (1, 0)] if _h(k, 5) < 0.6 else
                                                      [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)])
            for (dx, dy) in forma:
                yv, xv = gy + dy, gx + dx
                if 0 <= yv < Hh and 0 <= xv < Ww and mm[yv, xv]:
                    a[yv, xv, :3] = (255, 255, 246) if (dx, dy) == (0, 0) and fase in (1, 2) else (214, 255, 244)
                    a[yv, xv, 3] = 255
        fot.append(a)
    return fot, (int(x0), int(y0))
