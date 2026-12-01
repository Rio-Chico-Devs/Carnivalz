# ricalco dell'immagine 138 ai suoi pixel veri: per ogni pezzo la griglia (non regolare: celle di 2-4 px, scelte dove
# il colore salta, vicino al passo stimato), il colore di ogni cella (la mediana dei suoi pixel interni), lo sfondo
# trasparente. Esce: per ogni pezzo il disegno ai pixel veri (coi colori dell'immagine) e il confronto
#   python3 -I ricalca.py immagine.webp pezzi.json cartella_uscita
import json
import sys

import numpy as np
from PIL import Image

src, pj, out, etj = sys.argv[1:5]
A = np.asarray(Image.open(src).convert('RGB')).astype(float)
ETI = np.load(etj)
H, W = A.shape[:2]
FONDO = np.array([94.0, 150.0, 72.0])
pezzi = json.load(open(pj))


def griglia(prof, p, lam):
    """i confini delle celle lungo un asse: 0 = b0 < b1 < ... = n, salti di 2, 3 o 4 px, dove il bordo e' forte e
    vicino al passo p. prof[i] = forza del bordo fra i e i+1"""
    n = len(prof) + 1
    E = np.concatenate([[0.0], prof / (prof.mean() + 1e-9), [0.0]])   # E[pos] = bordo appena prima di pos
    best = np.full(n + 1, -1e18)
    da = np.zeros(n + 1, int)
    best[0] = 0.0
    for pos in range(2, n + 1):
        for g in (2, 3, 4):
            if pos - g < 0 or best[pos - g] <= -1e17:
                continue
            s = best[pos - g] + E[pos] - lam * (g - p) ** 2
            if s > best[pos]:
                best[pos], da[pos] = s, g
    # l'ultimo confine puo' cadere poco prima della fine
    fine = max(range(max(2, n - 3), n + 1), key=lambda q: best[q])
    b = [fine]
    while b[-1] > 0:
        b.append(b[-1] - da[b[-1]])
    return b[::-1]


def passo(prof):
    pos = np.arange(len(prof)) + 0.5
    best = None
    for p in np.arange(2.55, 3.05, 0.0025):
        c = np.sum(prof * np.cos(2 * np.pi * pos / p)); s = np.sum(prof * np.sin(2 * np.pi * pos / p))
        f = np.hypot(c, s)
        if best is None or f > best[0]:
            best = (f, p)
    return best[1]


risultati = []
for i, c in enumerate(pezzi):
    M = 4
    x0, y0 = max(0, c['x0'] - M), max(0, c['y0'] - M)
    x1, y1 = min(W, c['x1'] + 1 + M), min(H, c['y1'] + 1 + M)
    b = A[y0:y1, x0:x1]
    e = ETI[y0:y1, x0:x1] == i + 1
    gx = np.abs(np.diff(b, axis=1)).sum(-1).sum(0)
    gy = np.abs(np.diff(b, axis=0)).sum(-1).sum(1)
    px, py = passo(gx), passo(gy)
    bx = griglia(gx, px, lam=1.5)
    by = griglia(gy, py, lam=1.5)
    h, w = len(by) - 1, len(bx) - 1
    img = np.zeros((h, w, 3))
    for j in range(h):
        for k in range(w):
            ya, yb, xa, xb = by[j], by[j + 1], bx[k], bx[k + 1]
            # i pixel interni (senza il primo e l'ultimo se la cella e' larga 3 o piu')
            if yb - ya >= 3:
                ya, yb = ya + 1, yb - 1
            if xb - xa >= 3:
                xa, xb = xa + 1, xb - 1
            img[j, k] = np.median(b[ya:yb, xa:xb].reshape(-1, 3), axis=0)
    # del pezzo: le celle coi pixel del pezzo per almeno meta'; poi i buchi chiusi si riempiono
    dentro = np.zeros((h, w), bool)
    for j in range(h):
        for k in range(w):
            dentro[j, k] = e[by[j]:by[j + 1], bx[k]:bx[k + 1]].mean() >= 0.5
    fuori = np.zeros((h + 2, w + 2), bool)
    pila = [(0, 0)]
    fuori[0, 0] = True
    pd = np.pad(dentro, 1)
    while pila:
        cy, cx = pila.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h + 2 and 0 <= nx < w + 2 and not fuori[ny, nx] and not pd[ny, nx]:
                fuori[ny, nx] = True
                pila.append((ny, nx))
    # i buchi chiusi: si riempiono solo se piccoli (al piu' 8 celle) e non del colore del prato; i vuoti grandi
    # (fra la chioma e il tronco) restano vuoti
    fondo = fuori[1:-1, 1:-1].copy()
    buco = ~fondo & ~dentro
    visto = np.zeros_like(buco)
    for (sy, sx) in zip(*np.nonzero(buco)):
        if visto[sy, sx]:
            continue
        pila, reg = [(sy, sx)], []
        visto[sy, sx] = True
        while pila:
            cy, cx = pila.pop()
            reg.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < h and 0 <= nx < w and buco[ny, nx] and not visto[ny, nx]:
                    visto[ny, nx] = True
                    pila.append((ny, nx))
        # il giro attorno: un vuoto vero (fra chioma e tronco) e' chiuso dal contorno scuro; una macchia di foglie
        # chiare (dello stesso verde del prato, nella chioma al sole) e' chiusa da altre foglie
        giro = set()
        for (y, x) in reg:
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and dentro[ny, nx]:
                    giro.add((ny, nx))
        luce = np.array([img[y, x] @ np.array([0.299, 0.587, 0.114]) for (y, x) in giro]) if giro else np.zeros(1)
        media = np.mean([img[y, x] for (y, x) in reg], 0)
        if len(reg) > 150 or (luce < 45).mean() > 0.45 or np.abs(media - FONDO).sum() < 25:
            for (y, x) in reg:
                fondo[y, x] = True
    rgba = np.zeros((h, w, 4), np.uint8)
    rgba[..., :3] = np.clip(np.round(img), 0, 255)
    rgba[..., 3] = np.where(fondo, 0, 255)
    Image.fromarray(rgba).save('%s/pezzo_%d_vero.png' % (out, i))
    # il confronto: l'originale e il ricalco rimesso sulla griglia trovata
    rif = b.astype(np.uint8)
    ric = np.zeros_like(rif)
    for j in range(h):
        for k in range(w):
            ric[by[j]:by[j + 1], bx[k]:bx[k + 1]] = rgba[j, k, :3] if rgba[j, k, 3] else FONDO.astype(np.uint8)
    errore = np.abs(ric.astype(float) - b).mean()
    conf = np.concatenate([rif, np.full((rif.shape[0], 6, 3), 20, np.uint8), ric], 1)
    Image.fromarray(conf).resize((conf.shape[1] * 3, conf.shape[0] * 3), Image.NEAREST).save('%s/confronto_%d.png' % (out, i))
    risultati.append(dict(pezzo=i, passo=[round(px, 3), round(py, 3)], misura=[w, h], celle_x=np.bincount(np.diff(bx)).tolist(),
                          celle_y=np.bincount(np.diff(by)).tolist(), errore=round(errore, 2), origine=[x0, y0]))
    print(risultati[-1])
json.dump(risultati, open(out + '/ricalco.json', 'w'), indent=1)
