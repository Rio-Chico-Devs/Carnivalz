"""Il sasso che levita del disegno di Bru (immagine 141, "ecco come lo voglio"), ricalcato pixel per pixel.

Il disegno e' pixel art ingrandita: ogni pixel vero e' un quadrato di circa 11,5 pixel (11,495 in orizzontale, 11,525
in verticale, misurati sui salti di colore). Si prende il colore nel mezzo di ogni quadrato (la mediana di 5 x 5, per
togliere lo sporco del JPEG), lo sfondo chiaro diventa trasparente, i colori si puliscono (22 gruppi, poi uniti quelli
quasi uguali: ne restano 18, quelli del disegno). Poi si separano i pezzi: il masso col muschio e i fili d'erba, e i
sette sassolini attorno, ognuno col suo posto nel disegno.

  python3 strumenti/livelli/sasso_volante.py      scrive art/livelli/pezzi/volante/ (il disegno intero, i pezzi e
                                                  volante.json coi posti)
"""
import json
import os

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
FOGLIO = os.path.join(QUI, 'fogli', 'sasso_volante.jpg')
DOVE = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'volante')
GRIGLIA = (11.495, 10.25, 11.525, 5.0)          # passo e fase in orizzontale, passo e fase in verticale


def celle(a, px, fx, py, fy):
    """il colore di ogni pixel vero: la mediana di 5 x 5 nel mezzo del suo quadrato"""
    H, W = a.shape[:2]
    xs = [fx + (k + 0.5) * px + 0.5 for k in range(int(np.floor(-fx / px)) - 1, int(W / px) + 2)]
    ys = [fy + (k + 0.5) * py + 0.5 for k in range(int(np.floor(-fy / py)) - 1, int(H / py) + 2)]
    xs = [x for x in xs if 2 <= x < W - 2]
    ys = [y for y in ys if 2 <= y < H - 2]
    out = np.zeros((len(ys), len(xs), 3))
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            y0, x0 = int(round(y)), int(round(x))
            out[j, i] = np.median(a[y0 - 2:y0 + 3, x0 - 2:x0 + 3].reshape(-1, 3), 0)
    return np.rint(out)


def colori_puliti(c, K=22, soglia=12):
    """lo sfondo chiaro trasparente; gli altri al piu' vicino di K colori (kmeans), poi i quasi uguali uniti"""
    fondo = c.min(2) > 225
    px = c[~fondo]
    rng = np.random.default_rng(0)
    cen = px[rng.choice(len(px), K, replace=False)]
    for _ in range(60):
        lab = ((px[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        cen = np.array([px[lab == k].mean(0) if (lab == k).any() else cen[k] for k in range(K)])
    cen = np.rint(cen)
    lab = ((px[:, None] - cen[None]) ** 2).sum(2).argmin(1)
    cnt = np.bincount(lab, minlength=K)
    gruppo = {}
    tenuti = []
    for i in np.argsort(-cnt):
        for t in tenuti:
            if np.linalg.norm(cen[i] - cen[t]) < soglia:
                gruppo[i] = t
                break
        else:
            tenuti.append(i)
            gruppo[i] = i
    img = np.zeros(c.shape[:2] + (4,), np.uint8)
    img[~fondo, :3] = np.array([cen[gruppo[k]] for k in lab]).astype(np.uint8)
    img[~fondo, 3] = 255
    return img


def pezzi(img):
    """i pezzi separati (8 vicini): torna [(immagine, x, y)] col masso (il piu' grande) per primo"""
    m = img[..., 3] > 0
    H, W = m.shape
    lab = np.zeros((H, W), int)
    n = 0
    for y in range(H):
        for x in range(W):
            if m[y, x] and lab[y, x] == 0:
                n += 1
                lab[y, x] = n
                pila = [(y, x)]
                while pila:
                    cy, cx = pila.pop()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            yy, xx = cy + dy, cx + dx
                            if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and lab[yy, xx] == 0:
                                lab[yy, xx] = n
                                pila.append((yy, xx))
    out = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        p = img[y0:y1, x0:x1].copy()
        p[lab[y0:y1, x0:x1] != k] = 0
        out.append((p, int(x0), int(y0)))
    out.sort(key=lambda q: -int((q[0][..., 3] > 0).sum()))
    return out


def ricalca():
    a = np.asarray(Image.open(FOGLIO).convert('RGB')).astype(float)
    img = colori_puliti(celle(a, *GRIGLIA))
    ys, xs = np.nonzero(img[..., 3] > 0)
    return img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


if __name__ == '__main__':
    os.makedirs(DOVE, exist_ok=True)
    img = ricalca()
    Image.fromarray(img, 'RGBA').save(os.path.join(DOVE, 'sasso_volante.png'))
    posti = {}
    for k, (p, x, y) in enumerate(pezzi(img)):
        nome = 'masso' if k == 0 else 'sassolino_%d' % k
        Image.fromarray(p, 'RGBA').save(os.path.join(DOVE, nome + '.png'))
        posti[nome] = [x, y, int(p.shape[1]), int(p.shape[0])]
    with open(os.path.join(DOVE, 'volante.json'), 'w', encoding='utf-8') as f:
        json.dump({"_nota": "Scritto da strumenti/livelli/sasso_volante.py: il disegno 141 di Bru ricalcato. Ogni pezzo: "
                            "[x, y dell'angolo in alto a sinistra nel disegno, largo, alto].", "pezzi": posti}, f,
                  indent=1, ensure_ascii=False)
        f.write('\n')
    cols = np.unique(img[img[..., 3] > 0][:, :3], axis=0)
    print('disegno', img.shape[1], 'x', img.shape[0], '- colori', len(cols), '- pezzi', len(posti))
