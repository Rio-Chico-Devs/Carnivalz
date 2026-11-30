"""i pezzi fatti da Gemini (gia' ridotti alla misura vera) coi colori dello standard nuovo: ogni pixel nel suo
materiale (contorno, foglie, legno, sabbia, erba) dal colore; i toni di ogni materiale ritrovati (k-medie nella luce
e nel colore) e messi sui gradini della sua rampa nello stesso ordine di luce; via i pixel soli; il contorno attorno.
uso: ricolora2.py ridotta.png uscita.png tipo [variante]   (tipo: albero, terreno, erba_alta, fiori;
     variante dei fiori: bianco, rosa)"""
import colorsys
import sys

import numpy as np
from PIL import Image

CONTORNO = (47, 41, 67)
RAMPE = {
    'foglie': [(20, 38, 40), (30, 66, 58), (44, 98, 68), (70, 134, 76), (112, 170, 88), (166, 207, 114)],
    # il legno: marrone caldo; le ombre appena piu' fredde (verso il viola), le luci verso il giallo
    'legno': [(48, 36, 48), (74, 52, 58), (104, 72, 66), (138, 96, 76), (172, 128, 90), (206, 164, 114)],
    'sabbia': [(108, 82, 58), (150, 122, 80), (180, 150, 98), (226, 202, 140), (246, 230, 178)],
    'erba': [(30, 86, 58), (46, 128, 62), (80, 170, 72), (124, 206, 90), (182, 232, 120)],
    'petali': [(120, 40, 34), (206, 82, 40), (240, 132, 52), (252, 186, 84), (255, 214, 110)],
    'cuore': [(226, 170, 60), (255, 232, 120)],
}
VARIANTI = {   # i petali di un altro colore, stesse forme
    'bianco': [(96, 96, 128), (176, 176, 204), (222, 222, 236), (244, 244, 250), (255, 255, 255)],
    'rosa': [(122, 42, 90), (219, 95, 161), (254, 147, 164), (255, 190, 200), (255, 222, 228)],
}


def luce(c):
    c = np.asarray(c, float) / 255.0
    return c @ np.array([0.299, 0.587, 0.114])


def materiale(rgb, tipo):
    """il materiale di ogni pixel dal suo colore"""
    h = np.zeros(rgb.shape[:2]); s = np.zeros_like(h); v = np.zeros_like(h)
    flat = rgb.reshape(-1, 3) / 255.0
    hsv = np.array([colorsys.rgb_to_hsv(*p) for p in flat]).reshape(rgb.shape)
    h, s, v = hsv[..., 0] * 360, hsv[..., 1], hsv[..., 2]
    verde = (h > 62) & (h < 175) & (s > 0.12)
    # i pixel scuri hanno la tinta poco sicura: sono foglie se il verde vince sul rosso (le ombre della chioma sono
    # verde-azzurre), legno se vince il rosso (la corteccia scura e' bruna)
    R, G, B = (rgb[..., k].astype(int) for k in range(3))
    scuro = v < 0.36
    verde = np.where(scuro, (G > R + 3) & (G >= B - 12), verde)
    mat = np.full(rgb.shape[:2], '', object)
    if tipo == 'albero':
        mat[:] = 'legno'
        mat[verde] = 'foglie'
        mat[(v < 0.09)] = 'contorno'        # solo il nero vero: le ombre scure del tronco restano legno
    elif tipo == 'terreno':
        mat[:] = 'sabbia'
        mat[verde] = 'erba'
        mat[(v < 0.14)] = 'contorno'
    elif tipo == 'fiori':
        mat[:] = 'erba'
        mat[(h < 46) | (h > 340)] = 'petali'
        mat[(h >= 46) & (h < 70) & (s > 0.45) & (v > 0.75)] = 'cuore'
        mat[(v < 0.2)] = 'contorno'
    else:                                   # erba alta: tutto erba, il contorno scuro
        mat[:] = 'erba'
        mat[(v < 0.2)] = 'contorno'
    return mat


def kmedie(X, k, it=30):
    ordine = np.argsort(X[:, 0])
    cen = np.array([X[ordine[int((i + 0.5) / k * len(X))]] for i in range(k)], float)
    for _ in range(it):
        lab = ((X[:, None, :] - cen[None]) ** 2).sum(2).argmin(1)
        for j in range(k):
            if (lab == j).any():
                cen[j] = X[lab == j].mean(0)
    return lab, cen


def assegna(lc, lr):
    """i toni (luci lc, crescenti) sui gradini (luci lr, crescenti): in ordine, la luce piu' vicina (prog. dinamica);
    piu' toni possono finire sullo stesso gradino se sono di piu' dei gradini"""
    k, n = len(lc), len(lr)
    D = np.full((k + 1, n), 1e9)
    prev = np.zeros((k + 1, n), int)
    for j in range(n):
        D[1, j] = abs(lc[0] - lr[j])
    for i in range(2, k + 1):
        for j in range(n):
            jj = int(np.argmin(D[i - 1, :j + 1]))
            D[i, j] = D[i - 1, jj] + abs(lc[i - 1] - lr[j])
            prev[i, j] = jj
    j = int(np.argmin(D[k]))
    out = [0] * k
    for i in range(k, 0, -1):
        out[i - 1] = j
        j = prev[i, j]
    return out


def pulisci(idx, m, volte=3):
    """un pixel che non ha nessuno dei quattro vicini col suo colore prende quello piu' comune fra i vicini"""
    h, w = idx.shape
    for _ in range(volte):
        p = np.pad(idx, 1, constant_values=-9)
        vic = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
        solo = m & ~np.any(vic == idx[None], axis=0)
        if not solo.any():
            break
        for y, x in zip(*np.nonzero(solo)):
            v = [int(t) for t in vic[:, y, x] if t >= 0]
            if v:
                idx[y, x] = max(set(v), key=v.count)
    return idx


if __name__ == '__main__':
    src, out, tipo = sys.argv[1:4]
    variante = sys.argv[4] if len(sys.argv) > 4 else None
    a = np.asarray(Image.open(src).convert('RGBA')).copy()
    op = a[..., 3] > 0
    rgb = a[..., :3].astype(float)
    mat = materiale(a[..., :3], tipo)
    tav = [CONTORNO]
    idx = np.full(op.shape, -1)
    idx[op & (mat == 'contorno')] = 0
    for nome, rampa in RAMPE.items():
        sel = op & (mat == nome)
        if sel.sum() < 4:
            continue
        X = rgb[sel]
        if nome == 'legno':
            # il legno: la luce di ogni pixel stirata sulla luce della rampa e messa sul gradino piu' vicino (cosi'
            # restano le venature, anche se Gemini ha fatto il tronco tutto scuro)
            Lx = luce(X)
            p0, p1 = np.percentile(Lx, [5, 95])
            lr = np.array([luce(c) for c in rampa])
            t = np.clip((Lx - p0) / max(1e-3, p1 - p0), 0, 1)
            Lt = lr[0] + t * (lr[-2] - lr[0])            # il chiaro massimo sul penultimo: un tronco, non sabbia
            base = len(tav)
            tav += list(rampa)
            idx[sel] = base + np.abs(Lt[:, None] - lr[None, :]).argmin(1)
            continue
        X3 = np.c_[luce(X) * 3, X / 255.0]           # la luce conta di piu' del colore
        k = min(len(rampa) + 1, max(2, len(np.unique(X.astype(int), axis=0)) // 3))
        lab, cen = kmedie(X3, k)
        lc = cen[:, 0] / 3
        ordine = np.argsort(lc)
        lr = [luce(c) for c in rampa]
        dove = assegna(list(lc[ordine]), lr)
        gradino = np.zeros(k, int)
        for pos, j in zip(ordine, dove):
            gradino[pos] = j
        base = len(tav)
        # una variante dei fiori: stessi gradini (la stessa luce sui petali), colori dell'altra rampa
        tav += list(VARIANTI[variante]) if (nome == 'petali' and variante) else list(rampa)
        ii = np.full(sel.sum(), 0)
        ii[:] = base + gradino[lab]
        idx[sel] = ii
    idx = pulisci(idx, op)
    # il contorno: dove il disegno tocca il trasparente, il gradino piu' scuro del suo materiale (o il contorno)
    if tipo in ('albero', 'erba_alta', 'fiori'):
        p = np.pad(op, 1)
        bordo = op & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])
        idx[bordo] = 0
    res = np.zeros_like(a)
    tav = np.array(tav, np.uint8)
    res[op, :3] = tav[idx[op]]
    res[op, 3] = 255
    Image.fromarray(res, 'RGBA').save(out)
    print(out, a.shape[1], 'x', a.shape[0], '- colori', len(np.unique(res[op][:, :3], axis=0)))
