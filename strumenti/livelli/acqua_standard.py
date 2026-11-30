"""L'acqua dello standard nuovo, dal riferimento 135 di Bru: "l'acqua del ruscello la vorrei cosi', dove le parti piu'
profonde sono piu' scure e quelle verso la riva piu' chiare e tendenti al colore che vedi".

- La profondita' e' la distanza dalla riva. Vicino alla riva c'e' l'azzurro acceso. Poi, a fasce sempre piu' larghe,
  si scende al blu pieno e nel profondo al blu notte. Le fasce sono masse coi bordi mossi: niente retino, niente pixel
  soli. Un ruscello stretto arriva al blu medio, uno stagno largo al blu notte.
- Sopra c'e' la rete dei riflessi, le linee chiare che la luce disegna sul fondo: un tono piu' chiare dell'acqua
  sotto, a tratti, fitte vicino alla riva e rade nel profondo.
- Contro la riva c'e' la schiuma a trattini; qua e la' qualche scintilla.
- La sponda e' vista di tre quarti. Dove la terra sta sopra l'acqua si vede la parete di terra che scende nell'acqua,
  chiara in cima e scura in fondo. Dappertutto c'e' il bordo dell'erba col contorno scuro, e lungo la riva i sassi,
  mezzi nell'acqua, con la schiuma attorno.
- Le ninfee sono piatte e si dipingono sull'acqua ferma: tonde con la tacca, la luce da in alto a sinistra, l'ombra
  sull'acqua e due punti di schiuma.

modulo: dipingi(acqua, seme) -> (rgb, dipinto, info);  ninfee(rgb, info, posti, seme)
uso: acqua_standard.py anteprima.png   (uno stagno con un ruscello che ci entra, sul prato liscio)
"""
import sys

import numpy as np
from PIL import Image

# i toni dell'acqua, dal piu' profondo a quello della riva (riferimento 135)
TONI = [(10, 34, 70), (8, 48, 92), (6, 64, 114), (4, 84, 142), (4, 106, 172), (6, 130, 204), (12, 158, 236),
        (38, 186, 250)]
RIFLESSO = (112, 218, 255)          # le linee dei riflessi sull'azzurro della riva
SCHIUMA = (200, 242, 255)
BIANCO = (248, 252, 255)
# a quanti pixel dalla riva l'acqua scende di un tono: fasce strette vicino alla riva, larghe nel profondo
SOGLIE = [12, 28, 48, 72, 100, 132, 170]
TERRA = [(58, 40, 50), (84, 58, 60), (116, 80, 68), (150, 108, 80)]      # la parete della sponda, dal fondo in su
# i sassi della riva: bagnati, piu' scuri di quelli del prato, grigio viola come nel riferimento
PIETRA = [(47, 41, 67), (60, 56, 80), (80, 78, 100), (106, 104, 122), (136, 134, 150), (170, 168, 180)]
CONTORNO_ERBA = (30, 86, 58)
NINFEA = [(24, 62, 54), (44, 98, 68), (70, 134, 76), (112, 170, 88), (166, 207, 114)]


def sposta(m, dy, dx):
    """m spostata di (dy, dx): out[y, x] = m[y - dy, x - dx]; quello che entra da fuori e' False (o 0)"""
    h, w = m.shape[:2]
    out = np.zeros_like(m)
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
        m[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def distanza(m, fino):
    """quanti passi dal pixel piu' vicino di m, fino a 'fino'; alternando 4 e 8 vicini il giro e' quasi un cerchio"""
    d = np.full(m.shape, fino + 1, np.int32)
    d[m] = 0
    b = m.copy()
    for k in range(1, fino + 1):
        g = b.copy()
        g[1:] |= b[:-1]; g[:-1] |= b[1:]; g[:, 1:] |= b[:, :-1]; g[:, :-1] |= b[:, 1:]
        if k % 2 == 0:
            g[1:, 1:] |= b[:-1, :-1]; g[:-1, :-1] |= b[1:, 1:]; g[1:, :-1] |= b[:-1, 1:]; g[:-1, 1:] |= b[1:, :-1]
        d[g & (d > fino)] = k
        b = g
        if b.all():
            break
    return d


def rumore(h, w, passo, seme, passo_y=None):
    """rumore liscio fra 0 e 1, a grana 'passo' (in x) e 'passo_y' (in y)"""
    py = passo_y or passo
    g = np.random.default_rng(seme).random((h // py + 4, w // passo + 4))
    big = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // passo + 4) * passo, (h // py + 4) * py),
                                                             Image.BICUBIC)
    return np.asarray(big)[py:py + h, passo:passo + w] / 255.0


def rete(h, w, passo, seme, allunga=1.4):
    """la rete dei riflessi: per ogni pixel, quanto e' lontano dal confine fra due celle (celle storte, un po' larghe)"""
    rng = np.random.default_rng(seme)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    yy = yy + (rumore(h, w, 16, seme + 1) - 0.5) * 6
    xx = (xx + (rumore(h, w, 16, seme + 2) - 0.5) * 6) / allunga
    gh, gw = int(h / passo) + 4, int(w / allunga / passo) + 4
    py = (np.arange(gh)[:, None] - 1 + rng.random((gh, gw))) * passo
    px = (np.arange(gw)[None, :] - 1 + rng.random((gh, gw))) * passo
    cy = np.floor(yy / passo).astype(int) + 1
    cx = np.floor(xx / passo).astype(int) + 1
    d1 = np.full((h, w), 1e9, np.float32)
    d2 = d1.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j = np.clip(cy + dy, 0, gh - 1)
            i = np.clip(cx + dx, 0, gw - 1)
            d = np.hypot(yy - py[j, i], xx - px[j, i])
            d2 = np.where(d < d1, d1, np.minimum(d2, d))
            d1 = np.minimum(d1, d)
    return d2 - d1


def soli(m, volte=2):
    """via i pixel di m che non hanno nessun vicino (in 8) in m"""
    for _ in range(volte):
        p = np.pad(m, 1)
        vic = (p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:] | p[1:-1, :-2] | p[1:-1, 2:] | p[2:, :-2] | p[2:, 1:-1]
               | p[2:, 2:])
        m = m & vic
    return m


def lisci_toni(t, dove, volte=3):
    """un pixel che non ha nessuno dei quattro vicini col suo tono prende il tono piu' comune fra i vicini"""
    t = t.copy()
    for _ in range(volte):
        p = np.pad(t, 1, mode='edge')
        vic = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
        solo = dove & ~np.any(vic == t[None], axis=0)
        if not solo.any():
            break
        for y, x in zip(*np.nonzero(solo)):
            v = list(vic[:, y, x])
            t[y, x] = max(set(v), key=v.count)
    return t


def sasso(r, seme):
    """un sasso tondo della riva (RGBA): la luce da in alto a sinistra, il contorno scuro"""
    rng = np.random.default_rng(seme)
    rx, ry = r, max(3, int(round(r * 0.72)))
    hh, ww = 2 * ry + 3, 2 * rx + 3
    yy, xx = np.mgrid[0:hh, 0:ww].astype(float) + 0.5
    cx, cy = ww / 2, hh / 2
    ang = np.arctan2(yy - cy, xx - cx)
    bozzi = 1 + 0.07 * np.sin(3 * ang + rng.uniform(0, 6)) + 0.05 * np.sin(5 * ang + rng.uniform(0, 6))
    e = np.hypot((xx - cx) / rx, (yy - cy) / ry) / bozzi
    dentro = e <= 1
    lx, ly = (xx - cx) / rx, (yy - cy) / ry
    l = -(lx * 0.55 + ly * 0.85)
    idx = np.where(l > 0.5, 5, np.where(l > 0.1, 4, np.where(l > -0.35, 3, np.where(l > -0.75, 2, 1))))
    a = np.zeros((hh, ww, 4), np.uint8)
    a[dentro, :3] = np.array(PIETRA)[idx[dentro]]
    a[dentro, 3] = 255
    p = np.pad(dentro, 1)
    bordo = dentro & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])
    a[bordo, :3] = PIETRA[0]
    return a


def dipingi(acqua, seme=1, faccia=7, sassi=True):
    """l'acqua dove 'acqua' e' vera, e la sponda attorno. Ritorna rgb (h, w, 3) uint8, la maschera di quello che ha
    dipinto (l'acqua, la parete, il contorno dell'erba, i sassi: fuori resta il terreno) e le info per le ninfee"""
    h, w = acqua.shape
    rng = np.random.default_rng(seme)
    terra = ~acqua
    rgb = np.zeros((h, w, 3), np.uint8)
    # 1. la parete: sotto la terra che sta sopra l'acqua, alta 'faccia' pixel (un poco mossa)
    alta = np.clip(np.rint(faccia + (rumore(h, w, 12, seme + 3) - 0.5) * 5), faccia - 2, faccia + 2).astype(int)
    su = np.zeros((h, w), np.int32)
    for k in range(1, faccia + 3):
        nuovo = acqua & sposta(terra, k, 0) & (su == 0)
        su[nuovo] = k
    parete = acqua & (su > 0) & (su <= alta)
    liquido = acqua & ~parete
    # 2. la profondita': la distanza dalla riva (dalla terra o dal piede della parete), mossa
    d0 = distanza(~liquido, SOGLIE[-1] + 24)
    # i confini fra i toni non corrono paralleli alla riva (sembrerebbe una cartina): ondeggiano di tanto quanto e'
    # larga la fascia, a lingue e a golfi, cosi' si leggono come masse d'acqua
    larga = 10 + 0.3 * d0
    d = d0 + larga * (rumore(h, w, 38, seme + 4) - 0.5) * 1.6 + (rumore(h, w, 13, seme + 5) - 0.5) * 7
    tono = np.clip(7 - np.searchsorted(np.array(SOGLIE), d, side='right'), 0, 7)
    tono[liquido & (d0 <= 3)] = 7
    tono = lisci_toni(tono, liquido)
    # 3. la rete dei riflessi: un tono piu' chiara, a tratti; fitta vicino alla riva, rada nel profondo, mai nel blu
    #    notte
    r = rete(h, w, 24, seme + 6)
    tratti = rumore(h, w, 9, seme + 7)
    soglia = np.array([9.0, 0.8, 0.72, 0.64, 0.57, 0.51, 0.46, 0.42])[tono]
    linee = soli(liquido & (r < 0.9) & (tratti > soglia) & (d0 > 3))
    colori = np.array(TONI + [RIFLESSO], np.uint8)
    rgb[liquido] = colori[(tono + linee)[liquido]]
    # 4. la schiuma contro la riva, a trattini, e qualche punto bianco
    tr = rumore(h, w, 6, seme + 8)
    schiuma = liquido & (((d0 == 1) & (tr > 0.44)) | ((d0 == 2) & (tr > 0.7)))
    rgb[schiuma] = SCHIUMA
    rgb[schiuma & (tr > 0.8)] = BIANCO
    # 5. le scintille: trattini e stelline chiare, piu' fitte sull'azzurro
    forme = [['SWS'], ['SW'], ['S.S'], ['.S.', 'SWS', '.S.']]
    ys, xs = np.nonzero(liquido & (d0 > 5))
    if len(ys):
        for i in rng.choice(len(ys), int(len(ys) / 1500) + 1):
            y, x = ys[i], xs[i]
            if rng.random() > 0.35 + 0.08 * tono[y, x]:
                continue
            f = forme[int(rng.integers(0, 3))] if rng.random() > 0.15 or tono[y, x] < 5 else forme[3]
            for j, riga in enumerate(f):
                for k, ch in enumerate(riga):
                    yy, xx = y + j, x + k
                    if ch != '.' and 0 <= yy < h and 0 <= xx < w and liquido[yy, xx]:
                        rgb[yy, xx] = BIANCO if ch == 'W' else SCHIUMA
    # 6. la parete: la riga di cima chiara (il ciglio), poi la terra che scurisce in giu', qualche striscia; in fondo,
    #    contro l'acqua, la riga scura
    f = su / np.maximum(alta, 1)
    liv = np.where(su >= alta, 0, np.where(f > 0.62, 1, np.where(f > 0.3, 2, 3)))
    strisce = rumore(h, w, 3, seme + 9, 14) > 0.64
    liv = np.where(strisce & (liv >= 2) & (su > 1), liv - 1, liv)
    rgb[parete] = np.array(TERRA, np.uint8)[liv[parete]]
    # 7. il bordo dell'erba: il contorno scuro dove la terra tocca l'acqua o la parete
    bordo = terra & (sposta(acqua, 1, 0) | sposta(acqua, -1, 0) | sposta(acqua, 0, 1) | sposta(acqua, 0, -1))
    rgb[bordo] = CONTORNO_ERBA
    dipinto = acqua | bordo
    # 8. i sassi della riva, a gruppetti, mezzi nell'acqua, con la schiuma attorno alla parte bagnata
    if sassi:
        ys, xs = np.nonzero(bordo)
        centri = []
        n = max(1, int(len(ys) / 110))
        for i in rng.permutation(len(ys)):
            if len(centri) >= n:
                break
            y, x = int(ys[i]), int(xs[i])
            if all((y - cy) ** 2 + (x - cx) ** 2 > 70 ** 2 for cy, cx in centri):
                centri.append((y, x))
        for (cy, cx) in centri:
            for k in range(int(rng.integers(1, 4))):
                rr_ = int(rng.integers(9, 16)) if k == 0 else int(rng.integers(5, 10))
                y = cy + int(rng.integers(-5, 6)) + 3
                x = cx + (0 if k == 0 else int(rng.choice([-1, 1])) * int(rng.integers(12, 20)))
                s = sasso(rr_, seme * 31 + k + cy)
                sh, sw = s.shape[:2]
                y0, x0 = y - sh // 2, x - sw // 2
                if y0 < 0 or x0 < 0 or y0 + sh > h or x0 + sw > w:
                    continue
                op = s[..., 3] > 0
                bagnato = liquido[y0:y0 + sh, x0:x0 + sw]
                # la schiuma: un pixel attorno alla parte del sasso che sta nell'acqua, sotto la meta'
                p = np.pad(op, 1)
                giro = ~op & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
                giro[:sh // 2] = False
                reg = rgb[y0:y0 + sh, x0:x0 + sw]
                reg[giro & bagnato] = SCHIUMA
                reg[op] = s[..., :3][op]
                dipinto[y0:y0 + sh, x0:x0 + sw] |= op
    info = {'liquido': liquido, 'tono': tono, 'd': d0, 'parete': parete}
    return rgb, dipinto, info


def ninfea(r, seme):
    """una ninfea (RGBA), vista un poco di sbieco: tonda con la tacca, la luce da in alto a sinistra"""
    rng = np.random.default_rng(seme)
    rx, ry = r, max(3, int(round(r * 0.78)))
    hh, ww = 2 * ry + 3, 2 * rx + 3
    yy, xx = np.mgrid[0:hh, 0:ww].astype(float) + 0.5
    cx, cy = ww / 2, hh / 2
    lx, ly = (xx - cx) / rx, (yy - cy) / ry
    e = np.hypot(lx, ly)
    dentro = e <= 1
    a = rng.uniform(0, 2 * np.pi)
    phi = np.arctan2(ly, lx)
    diff = np.abs((phi - a + np.pi) % (2 * np.pi) - np.pi)
    tacca = (diff < 0.3) & (e > 0.12)
    foglia = dentro & ~tacca
    l = -(lx * 0.6 + ly * 0.8)
    idx = np.where(l > 0.45, 3, np.where(l > -0.5, 2, 1))
    idx = np.where((e > 0.72) & (l > 0.3), 4, idx)            # l'orlo in alto a sinistra, al sole
    out = np.zeros((hh, ww, 4), np.uint8)
    out[foglia, :3] = np.array(NINFEA)[idx[foglia]]
    out[foglia, 3] = 255
    p = np.pad(foglia, 1)
    bordo = foglia & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])
    out[bordo, :3] = NINFEA[0]
    return out


def ninfee(rgb, info, posti, seme=1):
    """le ninfee nei 'posti' [(x, y, raggio)], sull'acqua: prima l'ombra sull'acqua (due toni piu' scura, un poco in
    basso a destra), poi la foglia, e un paio di punti di schiuma contro l'orlo in basso"""
    h, w = rgb.shape[:2]
    liq, tono = info['liquido'], info['tono']
    for k, (x, y, r) in enumerate(posti):
        f = ninfea(r, seme * 17 + k)
        sh, sw = f.shape[:2]
        y0, x0 = int(y) - sh // 2, int(x) - sw // 2
        if y0 < 0 or x0 < 0 or y0 + sh + 2 > h or x0 + sw + 2 > w:
            continue
        op = f[..., 3] > 0
        ombra = np.zeros((sh + 2, sw + 2), bool)
        ombra[2:, 1:-1] = op
        reg = rgb[y0:y0 + sh + 2, x0:x0 + sw + 2]
        bag = liq[y0:y0 + sh + 2, x0:x0 + sw + 2]
        t = tono[y0:y0 + sh + 2, x0:x0 + sw + 2]
        dove = ombra & bag
        reg[dove] = np.array(TONI, np.uint8)[np.maximum(0, t[dove] - 2)]
        reg[:sh, :sw][op] = f[..., :3][op]
        # due punti di schiuma contro l'orlo in basso a sinistra
        sotto = np.zeros_like(op)
        sotto[1:] = op[:-1] & ~op[1:]
        ys, xs = np.nonzero(sotto[:, :sw // 2])
        for i in range(min(2, len(ys))):
            j = int(len(ys) * (0.3 + 0.4 * i))
            if j < len(ys) and bag[ys[j], xs[j]]:
                reg[ys[j], xs[j]] = SCHIUMA
    return rgb


if __name__ == '__main__':
    out = sys.argv[1]
    h, w = 384, 672
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    ang = np.arctan2(yy - 250, xx - 470)
    stagno = np.hypot((xx - 470) / 210, (yy - 250) / 135) <= 1 + 0.06 * np.sin(4 * ang) + 0.04 * np.sin(7 * ang + 1)
    t = np.clip((yy + 10) / 200, 0, 1)
    cx = 255 + 140 * t ** 1.6
    ruscello = (np.abs(xx - cx) < 55) & (yy < 210)
    acqua = stagno | ruscello
    rgb, dip, info = dipingi(acqua, 3)
    ninfee(rgb, info, [(560, 160, 16), (592, 182, 11), (532, 186, 9), (618, 148, 13), (330, 318, 12),
                       (352, 336, 7)], 3)
    img = np.zeros((h, w, 3), np.uint8)
    img[:] = (124, 206, 90)
    img[dip] = rgb[dip]
    Image.fromarray(img).resize((w * 2, h * 2), Image.NEAREST).save(out)
    print(out)
