"""Il rammendo: un buco in una mappa a tavolozza riempito 'secondo il contenuto' (PatchMatch, dal grosso al fine), in
numpy. Ogni pezzetto lato x lato attorno al buco diventa uguale a un pezzetto vero della mappa, preso fra le fonti
della sua zona; ogni pixel del buco prende il valore dal pezzetto piu' simile che lo copre (mai una media), e alla fine
l'indice di tavolozza di quel pezzetto: i pixel restano quelli della mappa. Si parte da pezzetti a caso (non da una
media dei vicini, che darebbe macchie piatte). Usato da pozze.py per i pezzi tolti."""
import numpy as np


def _giu(a, f):
    h, w = a.shape[:2]
    return f(a.reshape(h // 2, 2, w // 2, 2, *a.shape[2:]), axis=(1, 3))


def _stringi(m, r):
    p = np.pad(m, r, mode='constant')
    h, w = m.shape
    out = np.ones_like(m)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out &= p[dy:dy + h, dx:dx + w]
    return out


def _gonfia(m, r):
    p = np.pad(m, r, mode='constant')
    h, w = m.shape
    out = np.zeros_like(m)
    for dy in range(2 * r + 1):
        for dx in range(2 * r + 1):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def rammenda(q, colori, buco, contesto, zona, fonti, lato=7, livelli=4, giri=(4, 5, 6, 8), seme=7, dice=None):
    """q: indici di tavolozza (H, W); colori: la tavolozza; buco: da rifare; contesto: i pixel noti che contano nel
    confronto (non quelli sotto i pezzi); zona: (H, W) 0..Z-1, la zona di ogni pixel; fonti: (Z, H, W) dove puo'
    stare il centro di un pezzetto preso per un pixel di quella zona (il pezzetto intero deve stare in 'contesto').
    Torna q col buco rifatto"""
    rng = np.random.default_rng(seme)
    r = lato // 2
    oy, ox = [a.ravel() for a in np.mgrid[-r:r + 1, -r:r + 1]]
    img = colori[q].astype(np.float32)
    Z = len(fonti)
    # la piramide
    I_, B_, C_, Zn_, F_ = [img], [buco], [contesto], [zona], [fonti]
    for _ in range(livelli - 1):
        b, c = B_[-1], C_[-1]
        noto = (~b).astype(np.float32)[..., None]
        s = _giu(I_[-1] * noto, np.sum); n = _giu(noto, np.sum)
        I_.append(s / np.maximum(n, 1))
        B_.append(_giu(b, np.any)); C_.append(_giu(c, np.all))
        Zn_.append(Zn_[-1][::2, ::2]); F_.append(np.stack([_giu(f, np.all) for f in F_[-1]]))
    f_prec = None
    for l in reversed(range(livelli)):
        I, B, C, Zn, F = I_[l].copy(), B_[l], C_[l], Zn_[l], F_[l]
        Hl, Wl = B.shape
        # i centri buoni: il pezzetto intero nel contesto, dentro l'immagine
        dentro = np.zeros((Hl, Wl), bool); dentro[r:Hl - r, r:Wl - r] = True
        ok = F & (_stringi(C & ~B, r) & dentro)[None]
        cz = [np.argwhere(ok[z]) for z in range(Z)]
        T = _gonfia(B, r)
        ty, tx = np.nonzero(T)
        N = len(ty)
        tz = Zn[ty, tx]
        idx = np.full((Hl, Wl), -1, np.int64); idx[ty, tx] = np.arange(N)
        peso = (C | B).astype(np.float32)          # nel confronto contano il noto buono e il buco

        def a_caso(sel):
            out = np.zeros((sel.sum(), 2), np.int64)
            zz = tz[sel]
            for z in range(Z):
                m = zz == z
                if m.any():
                    out[m] = cz[z][rng.integers(0, len(cz[z]), m.sum())]
            return out
        if f_prec is None:
            f = a_caso(np.ones(N, bool))
        else:
            gf, gidx = f_prec
            cyx = np.stack([ty // 2, tx // 2], 1)
            cyx[:, 0] = np.minimum(cyx[:, 0], gidx.shape[0] - 1); cyx[:, 1] = np.minimum(cyx[:, 1], gidx.shape[1] - 1)
            j = gidx[cyx[:, 0], cyx[:, 1]]
            f = np.where(j[:, None] >= 0, gf[np.maximum(j, 0)] * 2 + np.stack([ty % 2, tx % 2], 1), -1)
            f[:, 0] = np.clip(f[:, 0], 0, Hl - 1); f[:, 1] = np.clip(f[:, 1], 0, Wl - 1)
            male = (j < 0) | ~ok[tz, f[:, 0], f[:, 1]]
            f[male] = a_caso(male)

        def voto(I, f, d):
            # d: la distanza di ogni pezzetto; ogni pixel del buco prende il valore dal pezzetto piu' simile
            py = ty[:, None] + oy[None]; px = tx[:, None] + ox[None]
            dentro_ = (py >= 0) & (py < Hl) & (px >= 0) & (px < Wl)
            py = np.clip(py, 0, Hl - 1); px = np.clip(px, 0, Wl - 1)
            m = dentro_ & B[py, px]
            vy = f[:, 0:1] + oy[None]; vx = f[:, 1:2] + ox[None]
            flat = (py * Wl + px)[m]
            dd = np.broadcast_to(d[:, None], m.shape)[m] + rng.uniform(0, 1e-3, m.sum())
            vals = I[vy, vx][m]
            o = np.lexsort((dd, flat))
            primo = np.ones(len(o), bool); primo[1:] = flat[o][1:] != flat[o][:-1]
            J = I.copy().reshape(-1, 3)
            J[flat[o][primo]] = vals[o][primo]
            return J.reshape(Hl, Wl, 3)
        I = voto(I, f, np.zeros(N, np.float32))
        for g in range(giri[l]):
            P = np.pad(I, ((r, r), (r, r), (0, 0)), mode='edge')
            Wp = np.pad(peso, r)
            pt = P[ty[:, None] + r + oy[None], tx[:, None] + r + ox[None]]          # N, lato^2, 3
            wt = Wp[ty[:, None] + r + oy[None], tx[:, None] + r + ox[None]]

            ps = I[f[:, 0:1] + oy[None], f[:, 1:2] + ox[None]]
            D = (wt * ((pt - ps) ** 2).sum(-1)).sum(-1)

            def prova(c, sel=None):
                nonlocal f, D
                v = (c[:, 0] >= r) & (c[:, 0] < Hl - r) & (c[:, 1] >= r) & (c[:, 1] < Wl - r)
                if sel is not None:
                    v &= sel
                v[v] = ok[tz[v], c[v, 0], c[v, 1]]
                if not v.any():
                    return
                d = np.full(N, np.inf, np.float32)
                cc = c[v]
                ps = I[cc[:, 0:1] + oy[None], cc[:, 1:2] + ox[None]]
                d[v] = (wt[v] * ((pt[v] - ps) ** 2).sum(-1)).sum(-1)
                meglio = d < D
                f[meglio] = c[meglio]; D[meglio] = d[meglio]
            for giro in range(2):
                for k in (1, 3, 9):
                    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                        ny, nx = ty - dy * k, tx - dx * k
                        sel = (ny >= 0) & (ny < Hl) & (nx >= 0) & (nx < Wl)
                        j = np.full(N, -1); j[sel] = idx[ny[sel], nx[sel]]
                        sel = j >= 0
                        c = f.copy(); c[sel] = f[j[sel]] + np.array([dy * k, dx * k])
                        prova(c, sel)
                R = max(Hl, Wl) / 2
                while R >= 1:
                    c = f + np.rint(rng.uniform(-1, 1, (N, 2)) * R).astype(np.int64)
                    prova(c)
                    R /= 2
            I = voto(I, f, D)
        f_prec = (f, idx)
        if dice:
            dice('livello %d: %d pezzetti, distanza media %.0f' % (l, N, float(np.mean(D))))
    # alla fine: ogni pixel l'indice di tavolozza del pezzetto piu' simile
    py = ty[:, None] + oy[None]; px = tx[:, None] + ox[None]
    dentro_ = (py >= 0) & (py < buco.shape[0]) & (px >= 0) & (px < buco.shape[1])
    py = np.clip(py, 0, buco.shape[0] - 1); px = np.clip(px, 0, buco.shape[1] - 1)
    m = dentro_ & buco[py, px]
    vy = f[:, 0:1] + oy[None]; vx = f[:, 1:2] + ox[None]
    flat = (py * buco.shape[1] + px)[m]
    dd = np.broadcast_to(D[:, None], m.shape)[m]
    vals = q[vy, vx][m]
    o = np.lexsort((dd, flat))
    primo = np.ones(len(o), bool); primo[1:] = flat[o][1:] != flat[o][:-1]
    out = q.copy().ravel()
    out[flat[o][primo]] = vals[o][primo]
    return out.reshape(q.shape)
