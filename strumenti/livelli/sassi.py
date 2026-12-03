"""I sassi e i massi delle zone, ridipinti (Bru: "miglioriamo i sassi").

La sagoma resta quella del pezzo fuso (il contorno mezzo trasparente e l'erba che in fondo passa davanti), cosi' le
ombre nelle mappe e i passi non cambiano. Dentro, come dice lo studio (docs/ambienti.md, Le rocce):
- facce piatte e spigoli netti: la roccia e' un poliedro, una cima e attorno le facce che scendono, ogni faccia un
  colore solo. La cima sta in alto: dall'alto si vede la cima in alto e il fianco davanti in basso;
- la luce da in alto a sinistra: le facce in alto e a sinistra chiare come la cima, quelle in basso e a destra scure;
  lo spigolo della cima contro una faccia scura prende la luce;
- sui sassi grandi le crepe: scure, col lato verso la luce (a destra) piu' chiaro;
- il muschio sopra, verde, col bordo della roccia attorno schiarito, cosi' si stacca;
- in fondo e a destra il bordo un tono piu' scuro: la roccia poggia sul prato.
- piantati nel prato (Bru: "sembrano sollevati da terra"): niente buchi a pettine in fondo, davanti alla base i
  ciuffi d'erba (fili di un pixel, alti uno-quattro, a gruppi irregolari); l'ombra a terra stretta attorno alla
  base, che esce in basso a destra (ombre_cose.ombra_di).

  python3 strumenti/livelli/sassi.py [cartella]   rifa' le copie fuse dai pezzi del catalogo (o le scrive in
                                                  'cartella', per provare)
"""
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import tavolozza as _tav    # noqa: E402
import prato as _prato      # noqa: E402

LIV = os.path.join(QUI, '..', '..', 'art', 'livelli')
FUSI = ('pezzi/pasto/fusi', 'pezzi/ruscello/fusi')
_T = _tav.tavolozze()
PIETRA = np.rint(np.array(_T['pietra'])).astype(int)       # 0 il piu' scuro .. 5 il piu' chiaro
MUSCHIO = np.rint(np.array(_T['muschio'])).astype(int)     # 0 .. 4
LUCE = np.array([-1.0, -1.0, 1.3]) / np.linalg.norm([-1.0, -1.0, 1.3])
ERBA = {k: np.array(v) for k, v in _prato.TINTE['A'].items()}  # i verdi del prato (i ciuffi davanti alla base)

# seme; quante facce attorno alla cima; quanto muschio (parte della cima); quante crepe; la cima a due falde;
# quanti fili di muschio pendono sul fianco davanti
SASSI = {
    'sassolino_1': dict(seme=11, facce=5),
    'sassolino_2': dict(seme=12, facce=5),
    'sassolino_3': dict(seme=13, facce=5),
    'sasso_2': dict(seme=21, facce=6),
    'sasso_4': dict(seme=22, facce=6, muschio=0.4),
    'sasso_5': dict(seme=23, facce=6, crepe=1),
    'masso_basso_4': dict(seme=31, facce=7, muschio=0.3, crepe=1, falde=True),
    'masso_muschio_1': dict(seme=41, facce=8, muschio=0.75, crepe=1, falde=True, fili=0.35),
    'masso_muschio_3': dict(seme=42, facce=8, muschio=0.75, crepe=1, falde=True, fili=0.35),
    'masso_muschio_8': dict(seme=43, facce=8, muschio=0.7, crepe=2, falde=True, fili=0.35),
    'masso_muschio_9': dict(seme=44, facce=9, muschio=0.7, crepe=2, falde=True, fili=0.35),
}


def _vicini(m):
    """il vicino sopra, sotto, a sinistra, a destra di ogni pixel (fuori: False)"""
    p = np.pad(m, 1)
    return p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]


def _allarga(m):
    su, giu, sx, dx = _vicini(m)
    return m | su | giu | sx | dx


def _piena(m):
    """la sagoma senza i buchi dell'erba in fondo: ogni colonna piena dalla cima al fondo"""
    out = np.zeros_like(m)
    for x in range(m.shape[1]):
        ys = np.nonzero(m[:, x])[0]
        if len(ys):
            out[ys.min():ys.max() + 1, x] = True
    return out


def _fino_al_bordo(S, cx, cy, t):
    h, w = S.shape
    d = 0.0
    while True:
        x, y = int(round(cx + d * np.cos(t))), int(round(cy + d * np.sin(t)))
        if not (0 <= x < w and 0 <= y < h and S[y, x]):
            return d
        d += 0.25


def _facce(S, q, rng):
    """le facce del poliedro: per ogni pixel quale faccia (0, e 1 con due falde, e' la cima) e quanta luce prende"""
    h, w = S.shape
    ys, xs = np.nonzero(S)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    lungo, alto = x1 - x0 + 1, y1 - y0 + 1
    cx = (x0 + x1) / 2.0 + rng.uniform(-0.05, 0.05) * lungo
    cy = y0 + 0.42 * alto
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    Z, N = [], []
    if q.get('falde'):
        # due falde: quella verso la luce e quella che le volta le spalle, con lo spigolo di traverso
        a = np.pi / 4 + rng.uniform(-0.35, 0.35)
        t = 0.2
        v = (X - cx) * np.cos(a) + (Y - cy) * np.sin(a)
        for s in (1, -1):
            Z.append(s * t * v)
            n = np.array([-s * t * np.cos(a), -s * t * np.sin(a), 1.0])
            N.append(n / np.linalg.norm(n))
    else:
        Z.append(np.zeros((h, w)))
        N.append(np.array([0, 0, 1.0]))
    cime = len(Z)
    K = q['facce']
    th = 2 * np.pi * (np.arange(K) + rng.uniform(-0.25, 0.25, K)) / K + rng.uniform(0, 2 * np.pi)
    R = np.array([_fino_al_bordo(S, cx, cy, t) for t in th])
    giu = np.sin(th)                                   # +1 verso il basso (davanti), -1 verso l'alto (dietro)
    r = (0.52 - 0.24 * giu + rng.uniform(-0.06, 0.06, K)) * R
    m = 0.95 + 0.45 * giu                             # dietro falde dolci, davanti pareti ripide
    for k in range(K):
        u = (X - cx) * np.cos(th[k]) + (Y - cy) * np.sin(th[k])
        Z.append(-m[k] * (u - r[k]))
        n = np.array([m[k] * np.cos(th[k]), m[k] * np.sin(th[k]), 1.0])
        N.append(n / np.linalg.norm(n))
    f = np.argmin(np.array(Z), 0)
    b = np.array([n @ LUCE for n in N])[f]
    return f, b, f < cime


def _livello(b):
    return np.select([b >= 0.93, b >= 0.62, b >= 0.33, b >= -0.12], [5, 4, 3, 2], 1)


def _crepa(liv, B, cima, rng, passi, parte=(0.25, 0.75)):
    """dalla cima giu' per lo spigolo e il fianco davanti, a scalini sempre dalla stessa parte: scura, e il suo lato
    destro (la parete che guarda la luce) piu' chiaro"""
    su, _, _, _ = _vicini(cima)
    labbro = B & ~cima & su                            # la prima riga del fianco sotto la cima
    ys, xs = np.nonzero(labbro)
    if not len(xs):
        return
    x0, x1 = xs.min(), xs.max()
    ok = (xs >= x0 + (x1 - x0) * parte[0]) & (xs <= x0 + (x1 - x0) * parte[1])
    if not ok.any():
        return
    i = rng.choice(np.nonzero(ok)[0])
    y, x = ys[i] - 2, xs[i]
    verso = int(rng.choice([-1, 1]))
    fondo = np.nonzero(B.any(1))[0].max()
    crepa = []
    for _ in range(passi):
        if not (0 <= y < B.shape[0] and 0 <= x < B.shape[1]) or not B[y, x] or y >= fondo - 1:
            break
        crepa.append((y, x))
        if rng.random() < 0.45:
            x += verso
        y += 1
    for (y, x) in crepa:
        liv[y, x] = 1
    for (y, x) in crepa:
        if x + 1 < B.shape[1] and B[y, x + 1] and (y, x + 1) not in crepa:
            liv[y, x + 1] = min(5, liv[y, x + 1] + 1)


def _muschio(B, cima, q, rng):
    """il muschio a ciuffi tondi: parte dal bordo dietro della cima (cresce sopra e scende da dietro), ogni ciuffo
    preso dalla luce come una pallina (chiaro in alto a sinistra, scuro in basso a destra), quelli davanti coprono
    quelli dietro; sul bordo davanti qualche filo che pende di un pixel. Torna l'indice in MUSCHIO di ogni pixel
    (-1: niente muschio)"""
    col = np.full(B.shape, -1)
    quanto = q.get('muschio', 0)
    if not quanto:
        return col
    h, w = B.shape
    dove = B & _allarga(cima)
    Y, X = np.mgrid[0:h, 0:w].astype(float)
    voglio = quanto * cima.sum()
    ys, xs = np.nonzero(cima)
    x0, x1 = xs.min(), xs.max()
    cx = int(round(rng.uniform(x0 + 0.25 * (x1 - x0), x1 - 0.25 * (x1 - x0))))
    cy = np.nonzero(cima[:, cx])[0].min() + 1
    M = np.zeros_like(B)
    ciuffi = []
    for _ in range(20):
        r = rng.uniform(2.4, 3.6)
        disco = ((Y - cy) ** 2 + (X - cx) ** 2 <= r * r) & dove
        if disco.sum() >= 4:
            ciuffi.append((cy, cx, r, disco))
            M |= disco
        if M.sum() >= voglio:
            break
        by, bx = np.nonzero(M if M.any() else cima)
        j = rng.integers(len(by))
        cy, cx = by[j] + int(rng.integers(-2, 3)), bx[j] + int(rng.integers(-2, 3))
    for (cy, cx, r, disco) in sorted(ciuffi, key=lambda c: c[0]):
        nx, ny = (X - cx) / r, (Y - cy) / r
        nz = np.sqrt(np.maximum(1 - nx * nx - ny * ny, 0.05))
        b = (nx * LUCE[0] + ny * LUCE[1] + nz * LUCE[2]) / np.sqrt(nx * nx + ny * ny + nz * nz)
        c = np.select([b >= 0.95, b >= 0.45, b >= 0.0], [4, 3, 2], 1)
        col[disco] = c[disco]
    # niente pixel soli
    su, giu, sx, dx = _vicini(col >= 0)
    col[(col >= 0) & (su.astype(int) + giu + sx + dx <= 1)] = -1
    # i fili che pendono sul fianco davanti
    M = col >= 0
    sotto = np.pad(B & ~M & ~cima, 1)[2:, 1:-1]
    for y, x in zip(*np.nonzero(M & sotto)):
        if rng.random() < q.get('fili', 0.0) and y + 1 < h:
            col[y + 1, x] = 1
    return col


# i ciuffi d'erba davanti alla base: fili (dx, dy dal piede del ciuffo, in su), dal piede alla punta
CIUFFI = [
    [[(0, 0), (0, -1)], [(1, 0), (1, -1), (1, -2)], [(2, 0)]],
    [[(1, 0), (1, -1), (0, -2)], [(2, 0)], [(3, 0), (3, -1)]],
    [[(0, 0), (0, -1), (-1, -2)], [(1, 0), (2, -1), (2, -2)]],
    [[(0, 0), (0, -1), (0, -2), (-1, -3)], [(1, 0), (1, -1)], [(2, 0), (3, -1)]],
    [[(0, 0), (0, -1)]],
    [[(0, 0), (-1, -1)], [(1, 0), (1, -1), (1, -2)]],
]


def _ciuffi(a, rng):
    """i ciuffi d'erba davanti alla base: fili di un pixel, alti uno-quattro, a gruppi irregolari; scuri al piede
    (all'ombra del sasso), la punta chiara se il filo guarda la luce"""
    S = a[..., 3] > 0
    h, w = S.shape
    fondo = np.full(w, -1)
    for x in range(w):
        ys = np.nonzero(S[:, x])[0]
        if len(ys):
            fondo[x] = ys.max()
    xs = np.nonzero(fondo >= 0)[0]
    x0, x1 = xs.min(), xs.max()
    x = x0 + int(rng.integers(0, 3))
    while x <= x1:
        if rng.random() < 0.8:
            forma = CIUFFI[int(rng.integers(len(CIUFFI)))]
            for filo in forma:
                xp = x + filo[0][0]
                if not (0 <= xp < w) or fondo[xp] < 0:
                    continue
                for j, (dx, dy) in enumerate(filo):
                    xx, y = x + dx, fondo[xp] + dy
                    if not (x0 <= xx <= x1) or y < 0 or not S[y, xx]:
                        break
                    if j == 0:
                        col = ERBA['scuro']
                    elif j == len(filo) - 1 and dx <= 1:
                        col = ERBA['base']
                    else:
                        col = ERBA['medio']
                    a[y, xx, :3] = col
                    a[y, xx, 3] = 255
            x += 1 + max(d for filo in forma for (d, _) in filo)
        x += int(rng.integers(2, 6))


def dipingi(a, nome, erba=True, q=None):
    """a: il pezzo col contorno fuso (rr.fondi); erba: i ciuffi davanti alla base (no per i sassi nell'acqua);
    q: cambia qualcosa dei parametri del sasso (le facce, il muschio, le crepe...), il resto resta quello di SASSI"""
    q = dict(SASSI[nome], **(q or {}))
    rng = np.random.default_rng(q['seme'])
    a = np.array(a, dtype=float)
    B = a[..., 3] >= 255                               # il corpo (il contorno fuso, mezzo trasparente, resta)
    S = _piena(a[..., 3] > 0)
    f, b, cima = _facce(S, q, rng)
    liv = _livello(b)
    # lo spigolo della cima contro una faccia scura prende la luce
    scure = B & ~cima & (liv <= 2)
    su, giu, sx, dx = _vicini(scure)
    liv[B & cima & (su | giu | sx | dx)] += 1
    # il bordo in fondo e a destra un tono piu' scuro: poggia sul prato
    su, giu, sx, dx = _vicini(B)
    liv[B & (~giu | ~dx)] -= 1
    n = q.get('crepe', 0)
    for k in range(n):
        # due crepe: una per meta', lontane
        parte = (0.25, 0.75) if n == 1 else ((0.15, 0.4) if k == 0 else (0.6, 0.85))
        _crepa(liv, B, cima, rng, int(rng.integers(4, 7)), parte)
    mc = _muschio(B, cima, q, rng)
    M = mc >= 0
    # il bordo della roccia contro il muschio, schiarito: il muschio si stacca
    su, giu, sx, dx = _vicini(M)
    liv[B & ~M & (su | giu | sx | dx)] += 1
    liv = np.clip(liv, 1, 5)
    out = a.copy()
    out[B, :3] = PIETRA[liv[B]]
    out[M, :3] = MUSCHIO[mc[M]]
    if erba:
        _ciuffi(out, np.random.default_rng(q['seme'] + 500))
    return out


def dal_catalogo(nome):
    """il sasso fatto dal pezzo del catalogo: i colori nuovi, il contorno fuso senza buchi in fondo, ridipinto"""
    import ruscello_radenna as rr
    f, piede, misura = rr.pezzo(nome)
    a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))
    a = _tav.ricolora(a, sostituisci=rr._fatto_di(nome)).astype(float)
    return dipingi(rr.fondi(a, False), nome)


if __name__ == '__main__':
    fuori = sys.argv[1] if len(sys.argv) > 1 else None
    for cartella in FUSI:
        for nome in SASSI:
            f = os.path.join(LIV, cartella, nome + '.png')
            if not os.path.exists(f):
                continue
            n = dal_catalogo(nome)
            dest = os.path.join(fuori, cartella.replace('/', '_') + '_' + nome + '.png') if fuori else f
            Image.fromarray(np.clip(n, 0, 255).astype(np.uint8), 'RGBA').save(dest)
            print(cartella, nome)
