"""La camminata di Yhvina, verso il basso (di fronte) e verso l'alto (di spalle), dai due fogli di Bru (disegni 30 e
31, non nel repo): 4 figure per foglio su una griglia di pixel finti (di fronte passo ~8.5, di spalle ~7.3).

Ogni figura: passo e fase della griglia per varianza minima dentro le celle, poi la fase fine a blocchi di 6x6 celle;
ogni cella la mediana del suo centro; lo sfondo e' il quasi bianco collegato al bordo (la pelliccia e la pelle chiara
restano). I colori sono i 23 della posa ferma (`yhvina.png`, Lab con la tinta pesata 1.6), i piedi sulla riga 72 di
un fotogramma 40x74 come Lei. Di fronte la testa e' quella della posa ferma (righe 4-35: il viso non cambia mai); di
spalle una sola testa per i quattro (il colore piu' frequente delle quattro teste allineate), coi capelli nei toni
di quelli di fronte. Poi via i pixel
isolati, il busto reso stabile fra i fotogrammi (stesso materiale -> il colore piu' frequente) e gli aloni chiari
sul contorno (il bianco del foglio rimasto attaccato).

Scrive art/livelli/pezzi/personaggi/yhvina_giu.png e yhvina_su.png (4 fotogrammi 40x74 in fila).
uso: /usr/bin/python3 -I strumenti/protagonisti/yhvina_cammino.py FRONTE RETRO [cartella_anteprime]
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
PERS = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
W, H, PIEDI = 40, 74, 72
TESTA = (4, 36)                 # righe della testa della posa ferma (di fronte)
PASSO = {'giu': (8.3, 8.7), 'su': (7.33, 7.41)}   # di spalle la griglia e' irregolare: ~0.866 di quella di fronte (le altezze delle figure)
PESO = np.array([1, 1.6, 1.6], np.float32)


def figure(foglio):
    """i riquadri delle 4 figure: colonne con qualcosa di non bianco, piu' 8 px di margine"""
    a = np.asarray(foglio).astype(int)
    pieno = a.min(-1) < 225
    col = pieno.any(0)
    out, x = [], 0
    while x < len(col):
        if col[x]:
            x0 = x
            while x < len(col) and col[x]:
                x += 1
            if x - x0 > 20:
                r = np.nonzero(pieno[:, x0:x].any(1))[0]
                out.append((max(x0 - 8, 0), max(r.min() - 8, 0), min(x + 8, a.shape[1]), min(r.max() + 9, a.shape[0])))
        else:
            x += 1
    assert len(out) == 4, out
    return out


def campiona(foglio, box, passi):
    A = np.asarray(foglio.crop(box)).astype(np.float64)
    h, w = A.shape[:2]
    I1 = np.zeros((h + 1, w + 1, 3)); I1[1:, 1:] = A.cumsum(0).cumsum(1)
    I2 = np.zeros((h + 1, w + 1, 3)); I2[1:, 1:] = (A ** 2).cumsum(0).cumsum(1)

    def costo(p, fx, fy, i0=0, i1=None, j0=0, j1=None):
        nx, ny = int((w - fx) // p), int((h - fy) // p)
        i1 = nx if i1 is None else min(i1, nx)
        j1 = ny if j1 is None else min(j1, ny)
        ii, jj = np.arange(i0, i1), np.arange(j0, j1)
        if not len(ii) or not len(jj):
            return 1e9
        xa = np.clip(np.round(fx + ii * p + 1).astype(int), 0, w); xb = np.clip(np.round(fx + (ii + 1) * p - 1).astype(int), 0, w)
        ya = np.clip(np.round(fy + jj * p + 1).astype(int), 0, h); yb = np.clip(np.round(fy + (jj + 1) * p - 1).astype(int), 0, h)
        Ya, Xa = np.meshgrid(ya, xa, indexing='ij'); Yb, Xb = np.meshgrid(yb, xb, indexing='ij')
        n = ((Yb - Ya) * (Xb - Xa))[..., None].astype(float)
        ok = n[..., 0] > 0
        s1 = I1[Yb, Xb] - I1[Ya, Xb] - I1[Yb, Xa] + I1[Ya, Xa]
        s2 = I2[Yb, Xb] - I2[Ya, Xb] - I2[Yb, Xa] + I2[Ya, Xa]
        n = np.maximum(n, 1)
        m = s1 / n
        v = (s2 / n - m ** 2).sum(-1)
        pieno = ok & (m.min(-1) < 230)
        return v[pieno].mean() if pieno.any() else 1e9

    best = None
    for p in np.arange(passi[0], passi[1] + 1e-9, 0.02):
        for fx in np.arange(0, p, 0.5):
            for fy in np.arange(0, p, 0.5):
                c = costo(p, fx, fy)
                if best is None or c < best[0]:
                    best = (c, p, fx, fy)
    _, P, FX, FY = best
    for fx in np.arange(FX - 0.5, FX + 0.51, 0.1):
        for fy in np.arange(FY - 0.5, FY + 0.51, 0.1):
            c = costo(P, fx % P, fy % P)
            if c < best[0]:
                best = (c, P, fx % P, fy % P)
    _, P, FX, FY = best
    nx, ny = int((w - FX) // P), int((h - FY) // P)
    o = np.zeros((ny, nx, 4), np.uint8)
    B = 6
    for bj in range(0, ny, B):
        for bi in range(0, nx, B):
            mb = None
            for dx in np.arange(-2, 2.01, 0.25):
                for dy in np.arange(-2, 2.01, 0.25):
                    c = costo(P, FX + dx, FY + dy, i0=bi, i1=bi + B, j0=bj, j1=bj + B)
                    if mb is None or c < mb[0]:
                        mb = (c, dx, dy)
            _, dx, dy = mb
            for j in range(bj, min(bj + B, ny)):
                for i in range(bi, min(bi + B, nx)):
                    xa, xb = int(round(FX + dx + i * P + 1.5)), int(round(FX + dx + (i + 1) * P - 1.5))
                    ya, yb = int(round(FY + dy + j * P + 1.5)), int(round(FY + dy + (j + 1) * P - 1.5))
                    xa, ya = max(xa, 0), max(ya, 0)
                    if xb <= xa or yb <= ya:
                        continue
                    o[j, i, :3] = np.median(A[ya:yb, xa:xb].reshape(-1, 3), axis=0)
                    o[j, i, 3] = 255
    quasi = (o[..., :3].min(-1) >= 236) | (o[..., 3] == 0)
    n, et = cv2.connectedComponents(quasi.astype(np.uint8), connectivity=4)
    bordo = set(et[0].tolist()) | set(et[-1].tolist()) | set(et[:, 0].tolist()) | set(et[:, -1].tolist())
    bordo.discard(0)
    o[np.isin(et, list(bordo)) & quasi] = 0
    ys, xs = np.nonzero(o[..., 3])
    return o[ys.min():ys.max() + 1, xs.min():xs.max() + 1], P


class Tavolozza:
    def __init__(self, ferma):
        ok = ferma[..., 3] > 0
        self.P = np.unique(ferma[ok][:, :3], axis=0)
        self.L = self.lab(self.P)
        self.lum = self.P.astype(int).sum(1)
        self.fam = np.array([self.famiglia(c) for c in self.P])
        self.ferma = np.full((H, W), -1, int)
        self.ferma[ok] = [np.where((self.P == c).all(1))[0][0] for c in ferma[ok][:, :3]]

    @staticmethod
    def lab(c):
        c = np.ascontiguousarray(np.asarray(c).reshape(1, -1, 3), dtype=np.uint8)
        return cv2.cvtColor(c, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32) * PESO

    @staticmethod
    def famiglia(c):
        """0 neri (capelli, guanti, scarpe), 1 viola (vestito), 2 bianchi e lilla (pelliccia), 3 pelle, 4 rosa"""
        r, g, b = (int(v) for v in c)
        if r + g + b < 160:
            return 0
        if r > 200 and g < 120:
            return 4
        if r > 200 and g > 200:
            return 2 if b > 235 else 3
        if r > 200 and g > 140 and r > b:
            return 3
        if b > r and g > 140:
            return 2
        return 1

    def indici(self, rgba):
        o = np.full(rgba.shape[:2], -1, int)
        m = rgba[..., 3] > 0
        o[m] = ((self.lab(rgba[m][:, :3])[:, None] - self.L[None]) ** 2).sum(-1).argmin(1)
        return o

    def rgba(self, t):
        o = np.zeros((H, W, 4), np.uint8)
        m = t >= 0
        o[m, :3] = self.P[t[m]]
        o[m, 3] = 255
        return o

    def dist(self, a, b):
        return float(np.sqrt(((self.L[a] - self.L[b]) ** 2).sum()))


def tela(idx, ox, oy):
    t = np.full((H, W), -1, int)
    h, w = idx.shape
    ys, xs = np.mgrid[0:h, 0:w]
    Y, X = ys + oy, xs + ox
    m = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
    t[Y[m], X[m]] = idx[m]
    return t


def allinea(idx, rif, righe, oxs, dys):
    h = idx.shape[0]
    best = None
    for ox in oxs:
        for dy in dys:
            t = tela(idx, ox, PIEDI - (h - 1) + dy)
            a, b = t[righe[0]:righe[1]], rif[righe[0]:righe[1]]
            m = (a >= 0) | (b >= 0)
            c = (a[m] != b[m]).mean() if m.any() else 1
            if best is None or c < best[0]:
                best = (c, ox, dy)
    return best


def pulisci(tv, t, giri=3, soglia=45, minimo=2):
    """un pixel con meno di `minimo` vicini del suo colore prende il colore piu' frequente intorno (se e' vicino)"""
    t = t.copy()
    for _ in range(giri):
        n = t.copy()
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                v = t[y, x]
                if v < 0:
                    continue
                q = [t[y + a, x + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if (a or b) and t[y + a, x + b] >= 0]
                if not q or q.count(v) >= minimo:
                    continue
                vals, cnt = np.unique(q, return_counts=True)
                m = vals[cnt.argmax()]
                if cnt.max() >= 3 and tv.dist(v, m) < soglia:
                    n[y, x] = m
        t = n
    return t


def aloni(tv, t, giri=2):
    """sul contorno, un pixel molto piu' chiaro dei suoi vicini e' il bianco del foglio: fuori se e' quasi staccato,
    se no il colore piu' frequente intorno"""
    t = t.copy()
    for _ in range(giri):
        n = t.copy()
        for y in range(H):
            for x in range(W):
                v = t[y, x]
                if v < 0:
                    continue
                q8 = [t[y + a, x + b] if 0 <= y + a < H and 0 <= x + b < W else -1
                      for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
                q4 = [t[y + a, x + b] if 0 <= y + a < H and 0 <= x + b < W else -1
                      for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))]
                if -1 not in q4:
                    continue
                pieni = [u for u in q8 if u >= 0]
                if not pieni:
                    n[y, x] = -1
                    continue
                if tv.fam[v] not in (2, 3) or tv.lum[v] - np.median(tv.lum[pieni]) < 150:
                    continue
                vuoti = q8.count(-1)
                if vuoti >= 5:
                    n[y, x] = -1
                else:
                    vals, cnt = np.unique(pieni, return_counts=True)
                    n[y, x] = vals[cnt.argmax()]
        t = n
    return t


def stabile(tv, frames, r0, r1):
    """dove i quattro fotogrammi hanno lo stesso materiale, il colore piu' frequente fra loro"""
    F = np.array(frames)
    for y in range(r0, r1):
        for x in range(W):
            v = F[:, y, x]
            if (v < 0).any():
                continue
            f = tv.fam[v]
            if (f != f[0]).any():
                continue
            vals, cnt = np.unique(v, return_counts=True)
            if cnt.max() >= 2:
                F[:, y, x] = vals[cnt.argmax()]
    return list(F)


def main():
    fronte, retro = sys.argv[1], sys.argv[2]
    prev = sys.argv[3] if len(sys.argv) > 3 else None
    tv = Tavolozza(np.asarray(Image.open(os.path.join(PERS, 'yhvina.png')).convert('RGBA')))
    fogli = {'giu': Image.open(fronte).convert('RGB'), 'su': Image.open(retro).convert('RGB')}
    grezzi = {}
    for k, f in fogli.items():
        grezzi[k] = []
        for box in figure(f):
            o, p = campiona(f, box, PASSO[k])
            grezzi[k].append(tv.indici(o))
            print(k, 'riquadro', box, 'passo %.2f' % p, 'figura %dx%d' % (o.shape[1], o.shape[0]))
    # di fronte: la testa della posa ferma
    giu = []
    for i, idx in enumerate(grezzi['giu']):
        c, ox, _ = allinea(idx, tv.ferma, TESTA, range(-2, 12), (0,))
        t = tela(idx, ox, PIEDI - (idx.shape[0] - 1))
        t[TESTA[0]:TESTA[1]] = tv.ferma[TESTA[0]:TESTA[1]]
        giu.append(pulisci(tv, t))
        print('giu', i + 1, 'x', ox, 'testa diversa dalla posa ferma %.0f%%' % (100 * c))
    giu = stabile(tv, giu, TESTA[1], 50)
    giu = [aloni(tv, pulisci(tv, t, giri=1)) for t in giu]
    for t in giu:
        t[TESTA[0]:TESTA[1]] = tv.ferma[TESTA[0]:TESTA[1]]
    # di spalle: il primo centrato come la testa della posa ferma, gli altri allineati sul primo, una testa sola
    cs = np.nonzero((tv.ferma[8:28] >= 0).any(0))[0]
    i0 = grezzi['su'][0]
    ci = np.nonzero((i0[4:24] >= 0).any(0))[0]
    ox0 = int(round((cs.min() + cs.max()) / 2 - (ci.min() + ci.max()) / 2))
    su = [tela(i0, ox0, PIEDI - (i0.shape[0] - 1))]
    teste, alzo = [su[0]], [0]
    for i, idx in enumerate(grezzi['su'][1:]):
        c, ox, dy = allinea(idx, su[0], (4, 32), range(ox0 - 4, ox0 + 5), (-2, -1, 0, 1, 2))
        su.append(tela(idx, ox, PIEDI - (idx.shape[0] - 1)))           # i piedi sulla riga 72
        teste.append(tela(idx, ox, PIEDI - (idx.shape[0] - 1) + dy))   # la testa allineata sul primo
        alzo.append(-dy)
        print('su', i + 2, 'x', ox, 'testa %+d' % -dy, 'diversa dal primo %.0f%%' % (100 * c))
    F = np.array(teste)
    testa = np.full((34, W), -1, int)
    for y in range(34):
        for x in range(W):
            vals, cnt = np.unique(F[:, y, x], return_counts=True)
            testa[y, x] = vals[cnt.argmax()]
    for t, a in zip(su, alzo):      # la stessa testa, all'altezza della sua (il saliscendi del disegno)
        y0 = max(0, a)
        t[y0:34 + a] = testa[y0 - a:34]
    su = stabile(tv, [pulisci(tv, t) for t in su], 34, 50)
    su = [aloni(tv, pulisci(tv, t, giri=1)) for t in su]
    # i capelli di spalle nei toni di quelli di fronte: nel foglio di spalle sono piu' chiari (mediana 42,44,58 contro
    # 32,32,48) e verrebbero un gradino sopra (la base 47,54,67 invece di 33,36,48): girandosi cambierebbero colore
    idx = {tuple(int(v) for v in c): i for i, c in enumerate(tv.P)}
    for da, a in (((47, 54, 67), (33, 36, 48)), ((14, 28, 42), (2, 6, 18))):
        for t in su:
            t[:40][t[:40] == idx[da]] = idx[a]
    for k, fr in (('giu', giu), ('su', su)):
        for t in fr:
            assert (t[PIEDI] >= 0).any() and not (t[PIEDI + 1:] >= 0).any(), k
        Image.fromarray(np.concatenate([tv.rgba(t) for t in fr], axis=1)).save(os.path.join(PERS, 'yhvina_%s.png' % k))
        print(k, 'colori', len(np.unique(np.concatenate([t[t >= 0] for t in fr]))))
    if prev:
        os.makedirs(prev, exist_ok=True)
        z = 6
        o = Image.new('RGBA', (5 * (W * z + 10), 2 * H * z + 10), (60, 62, 70, 255))
        ferma = Image.fromarray(tv.rgba(tv.ferma)).resize((W * z, H * z), Image.NEAREST)
        for r, fr in enumerate((giu, su)):
            o.alpha_composite(ferma, (0, r * (H * z + 10)))
            for i, t in enumerate(fr):
                o.alpha_composite(Image.fromarray(tv.rgba(t)).resize((W * z, H * z), Image.NEAREST),
                                  ((i + 1) * (W * z + 10), r * (H * z + 10)))
        o.convert('RGB').save(os.path.join(prev, 'yhvina_cammino.png'))


if __name__ == '__main__':
    main()
