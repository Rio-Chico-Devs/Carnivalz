"""Deformare i disegni restando pixel art (1 gennaio 2027; le stanze storte sotto la grande casa).

Il disegno dritto si ingrandisce 4 volte alla maniera dei pixel (Scale2x due volte: niente mezzi toni, le diagonali restano righe) e
da li' si prende un pixel per ogni pixel della mappa storta: solo i colori del disegno, righe continue, un pixel resta un pixel.

  K = ingrandisci(rgb)            il disegno (H, W, 3) pronto da campionare
  campiona(K, u, v)               i colori nei punti (u, v) del disegno dritto (float); fuori dal disegno si ripete l'orlo
  campiona(K, u, v, gira=True)    u fa il giro (il disegno si ripete in orizzontale)
  filo(M, punti, ...)             una cucitura: il filo rosso a due toni, coi buchi dell'ago ai capi"""
import numpy as np

FILO = {'scuro': (62, 12, 20), 'medio': (128, 26, 36), 'chiaro': (186, 54, 56), 'buco': (16, 9, 14)}


def _pacco(rgb):
    q = rgb.astype(np.int32)
    return q[..., 0] << 16 | q[..., 1] << 8 | q[..., 2]


def _scale2x(a):
    p = np.pad(a, 1, mode='edge')
    P, U, D, L, R = p[1:-1, 1:-1], p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
    v = (U != D) & (L != R)
    o = np.empty((a.shape[0] * 2, a.shape[1] * 2), a.dtype)
    o[0::2, 0::2] = np.where(v & (L == U), L, P); o[0::2, 1::2] = np.where(v & (U == R), R, P)
    o[1::2, 0::2] = np.where(v & (L == D), L, P); o[1::2, 1::2] = np.where(v & (D == R), R, P)
    return o


def ingrandisci(rgb):
    return _scale2x(_scale2x(_pacco(rgb)))


def campiona(K, u, v, gira=False):
    """(N, 3) uint8 per i punti u (colonna), v (riga) del disegno dritto"""
    i = np.floor(np.asarray(u) * 4).astype(np.int64)
    j = np.clip(np.floor(np.asarray(v) * 4).astype(np.int64), 0, K.shape[0] - 1)
    i = i % K.shape[1] if gira else np.clip(i, 0, K.shape[1] - 1)
    c = K[j, i]
    return np.stack([c >> 16 & 255, c >> 8 & 255, c & 255], -1).astype(np.uint8)


def _linea(x0, y0, x1, y1):
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
    t = np.arange(n + 1) / n
    return np.round(x0 + (x1 - x0) * t).astype(int), np.round(y0 + (y1 - y0) * t).astype(int)


def _metti(M, x, y, c):
    ok = (x >= 0) & (y >= 0) & (x < M.shape[1]) & (y < M.shape[0])
    M[y[ok], x[ok]] = c


def punto(M, a, b, grosso=True):
    """un punto di cucitura da a a b: l'ombra sotto, il filo a due toni (chiaro dalla parte della luce), i due buchi"""
    (x0, y0), (x1, y1) = a, b
    x, y = _linea(x0, y0, x1, y1)
    orizz = abs(x1 - x0) >= abs(y1 - y0)
    dx, dy = (0, 1) if orizz else (1, 0)
    if grosso:
        _metti(M, x + 2 * dx, y + 2 * dy, FILO['buco'])
    _metti(M, x + dx, y + dy, FILO['medio'] if grosso else FILO['scuro'])
    _metti(M, x, y, FILO['chiaro'] if grosso else FILO['medio'])
    if grosso and len(x) > 6:                                    # il filo ritorto: un trattino scuro ogni quattro
        k = np.arange(len(x)) % 4 == 2
        _metti(M, x[k], y[k], FILO['medio'])
        _metti(M, x[k] + dx, y[k] + dy, FILO['scuro'])
    for px, py in ((x0, y0), (x1, y1)):
        for ox, oy in ((0, 0), (dx, dy)) + (((1 - dx) * (1 if (px, py) == (x1, y1) else -1), (1 - dy) * (1 if (px, py) == (x1, y1) else -1)),):
            _metti(M, np.array([px + ox]), np.array([py + oy]), FILO['buco'])
