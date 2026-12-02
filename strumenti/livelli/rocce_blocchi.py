"""Sassi a blocchi, con la tecnica dello studio di Bru (immagine 140; dello studio si prendono solo la tecnica, le
misure e i colori, i disegni no: sono di un altro autore).

La tecnica:
- un sasso e' fatto di blocchi spigolosi (anche un masso solo: una massa grande e qualche blocco appoggiato), e attorno
  alla base le macerie, blocchetti piccoli fatti allo stesso modo;
- le facce che guardano in su sono chiare e calde (grigio sabbia), i fianchi scuri e freddi (ardesia bluastra): il
  salto fra le due e' grande, e' quello che fa leggere la forma; fra i fianchi, quelli a sinistra (verso la luce) un
  po' piu' chiari, quelli a destra piu' scuri;
- un contorno quasi nero attorno a tutto, fra un blocco e l'altro e sullo spigolo fra la cima e il fianco; lo spigolo
  della cima davanti prende la luce;
- qualche crepa scura sui fianchi.

Come si fa a pixel: ogni blocco e' un poliedro convesso (fianchi dritti, una o due facce in cima, qualche smusso sugli
spigoli), in un mondo con X a est, Y a sud (verso chi guarda) e Z in su; si guarda da sud, dall'alto, come nelle mappe
(il terreno schiacciato, le altezze quasi intere). Per ogni pixel si cerca il blocco piu' vicino e la sua faccia
(raggio contro i semispazi del poliedro); il colore viene dalla faccia, poi i contorni.

  python3 strumenti/livelli/rocce_blocchi.py cartella     scrive un foglio di prova
"""
import os
import sys

import numpy as np
from PIL import Image

SEN, COS = 0.55, 0.835     # la vista: il terreno schiacciato (seno), le altezze (coseno)

# i colori dello studio (misurati: le cime chiare e calde, i fianchi scuri e freddi, il contorno quasi nero)
CONTORNO = (38, 40, 44)
FIANCO = [(56, 59, 63), (64, 69, 76), (71, 76, 84), (82, 86, 93)]          # dal piu' scuro (a destra) al piu' chiaro
CIMA = [(132, 129, 117), (148, 145, 129), (159, 155, 138), (170, 166, 148), (184, 179, 161)]
CIMA_OMBRA = [(100, 98, 88), (117, 115, 104)]                              # le cime all'ombra di un altro pezzo
FIANCO_OMBRA = (49, 52, 56)
MUSCHIO = [(77, 121, 116), (109, 160, 103), (164, 189, 98)]
LUCE = np.array([-0.55, -0.3, 0.78]) / np.linalg.norm([-0.55, -0.3, 0.78])   # da in alto a sinistra


# ---------------------------------------------------------------- i blocchi
def _inviluppo(p):
    """l'inviluppo convesso di punti 2D, in senso antiorario (X a est, Y a sud)"""
    p = sorted(map(tuple, p))
    if len(p) <= 2:
        return p

    def giro(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    sotto, sopra = [], []
    for q in p:
        while len(sotto) >= 2 and giro(sotto[-2], sotto[-1], q) <= 0:
            sotto.pop()
        sotto.append(q)
    for q in reversed(p):
        while len(sopra) >= 2 and giro(sopra[-2], sopra[-1], q) <= 0:
            sopra.pop()
        sopra.append(q)
    return sotto[:-1] + sopra[:-1]


def blocco(rng, cx, cy, rx, ry, z0, z1, lati=6, pendenza=0.25, cresta=0.5, smussi=2):
    """un blocco: l'impronta un poligono convesso attorno a (cx, cy) largo rx, ry; da z0 a z1; la cima inclinata (a
    volte due facce con una cresta); qualche spigolo in cima smussato. Torna i semispazi n.P <= c"""
    t = np.sort(rng.uniform(0, 2 * np.pi, lati) + np.arange(lati) * 2 * np.pi / lati) % (2 * np.pi)
    r = rng.uniform(0.85, 1.0, lati)
    pts = _inviluppo(np.stack([cx + rx * r * np.cos(t), cy + ry * r * np.sin(t)], 1))
    piani = []
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        nx, ny = by - ay, -(bx - ax)
        L = np.hypot(nx, ny)
        nx, ny = nx / L, ny / L
        if nx * (cx - ax) + ny * (cy - ay) > 0:           # verso fuori
            nx, ny = -nx, -ny
        piani.append((np.array([nx, ny, 0.0]), nx * ax + ny * ay))
    piani.append((np.array([0, 0, -1.0]), -z0))
    # la cima: una faccia inclinata, o due con la cresta in mezzo
    g = rng.uniform(-pendenza, pendenza, 2)
    piani.append((np.array([-g[0], -g[1], 1.0]), z1 - g[0] * cx - g[1] * cy))
    if rng.random() < cresta:
        a = rng.uniform(0, 2 * np.pi)
        k = rng.uniform(0.15, 0.35)
        d = np.array([np.cos(a), np.sin(a)])
        # dall'altra parte della cresta la cima scende
        piani.append((np.array([k * d[0], k * d[1], 1.0]), z1 + k * (d[0] * cx + d[1] * cy) + rng.uniform(-0.5, 0.5)))
    # gli smussi: spigoli fra la cima e un fianco tagliati di sbieco
    for _ in range(smussi):
        a = rng.uniform(0.2, np.pi - 0.2)                 # davanti (verso sud), dove si vede
        d = np.array([np.cos(a), np.sin(a)])
        raggio = np.hypot(rx * d[0], ry * d[1])
        k = rng.uniform(1.3, 2.6)
        sp = rng.uniform(0.7, 0.92)                       # dove comincia lo smusso, verso il bordo
        piani.append((np.array([k * d[0], k * d[1], 1.0]), z1 + k * (d[0] * cx + d[1] * cy + sp * raggio)))
    return piani


def pietra(rng, cx, cy, rx, ry, alto, z0=-1.0, fianchi=5, spalle=4, cima=True):
    """una pietra come quelle dello studio: i fianchi quasi dritti tutt'intorno (appena rastremati verso l'alto), le
    spalle (facce di sbieco fra i fianchi e la cima, prendono la luce), la cima quasi piana. Torna i semispazi n.P <= c"""
    piani = []
    t0 = rng.uniform(0, 2 * np.pi)
    for i in range(fianchi):
        t = t0 + 2 * np.pi * (i + rng.uniform(-0.35, 0.35)) / fianchi
        j = rng.uniform(0.75, 1.0)
        px_, py_ = cx + rx * j * np.cos(t), cy + ry * j * np.sin(t)
        nx, ny = np.cos(t) / rx, np.sin(t) / ry
        L = np.hypot(nx, ny)
        phi = np.radians(rng.uniform(0, 3))                # quanto si rastrema verso l'alto
        n = np.array([nx / L * np.cos(phi), ny / L * np.cos(phi), np.sin(phi)])
        piani.append((n, n @ np.array([px_, py_, 0.0])))
    t1 = rng.uniform(0, 2 * np.pi)
    for i in range(spalle):
        t = t1 + 2 * np.pi * (i + rng.uniform(-0.3, 0.3)) / spalle
        phi = np.radians(rng.uniform(30, 50))              # la pendenza della spalla (dalla verticale della normale)
        n = np.array([np.cos(t) * np.sin(phi), np.sin(t) * np.sin(phi), np.cos(phi)])
        f = rng.uniform(0.5, 0.8)                           # dove comincia: verso il bordo
        q = np.array([cx + f * rx * np.cos(t), cy + f * ry * np.sin(t), alto])
        piani.append((n, n @ q))
    if cima:
        # la cima scende un po' verso chi guarda (come nello studio: la si vede di piu')
        g = np.array([rng.uniform(-0.2, 0.2), rng.uniform(-0.35, -0.05)])
        n = np.array([-g[0], -g[1], 1.0])
        piani.append((n, n @ np.array([cx, cy, alto])))
    piani.append((np.array([0, 0, -1.0]), -z0))
    return piani


# ---------------------------------------------------------------- il disegno
def disegna(blocchi, terra=True, margine=2, ss=4):
    """i blocchi visti dall'alto: per ogni pixel il blocco piu' vicino, la sua faccia e la sua normale. 'terra': i
    blocchi sono tagliati dal terreno (Z >= 0), cosi' poggiano. Ogni pixel si guarda in ss x ss punti e prende la
    faccia che ne copre di piu' (bordi puliti, niente pixel soli)"""
    xs, ys = [], []
    for piani in blocchi:
        P = _vertici(piani)
        if terra:
            P = P[P[:, 2] >= -1e-6] if (P[:, 2] >= -1e-6).any() else P
            P = np.concatenate([P, P * np.array([1, 1, 0])])
        xs += list(P[:, 0])
        ys += list(P[:, 1] * SEN - P[:, 2] * COS)
    x0, x1 = int(np.floor(min(xs))) - margine, int(np.ceil(max(xs))) + margine
    y0, y1 = int(np.floor(min(ys))) - margine, int(np.ceil(max(ys))) + margine
    W, H = x1 - x0 + 1, y1 - y0 + 1
    SY, SX = np.mgrid[0:H * ss, 0:W * ss].astype(float)
    sx, sy = (SX + 0.5) / ss + x0, (SY + 0.5) / ss + y0
    A = np.stack([sx, sy * SEN, -sy * COS], -1)
    B = np.array([0.0, COS, SEN])
    prof = np.full(sx.shape, -np.inf)
    ident = np.full(sx.shape, -1)                        # blocco * 100 + piano
    normali = {}
    for b, piani in enumerate(blocchi):
        tutti = list(piani) + ([(np.array([0, 0, -1.0]), 0.0)] if terra else [])
        su = np.full(sx.shape, np.inf)
        giu = np.full(sx.shape, -np.inf)
        chi = np.full(sx.shape, -1)
        for k, (n, c) in enumerate(tutti):
            normali[b * 100 + k] = n / np.linalg.norm(n)
            nA = A @ n
            nB = n @ B
            if abs(nB) < 1e-9:
                su[nA > c] = -np.inf
                continue
            v = (c - nA) / nB
            if nB > 0:
                meglio = v < su
                su = np.where(meglio, v, su)
                chi = np.where(meglio, k, chi)
            else:
                giu = np.maximum(giu, v)
        dentro = (su >= giu) & np.isfinite(su)
        vince = dentro & (su > prof)
        prof[vince] = su[vince]
        ident[vince] = b * 100 + chi[vince]
    # da ss x ss a un pixel: la faccia che copre di piu' (vuoto se e' vuota piu' di meta')
    blocchi_id = ident.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    prof_b = prof.reshape(H, ss, W, ss).transpose(0, 2, 1, 3).reshape(H, W, ss * ss)
    out = np.full((H, W), -1)
    pr = np.full((H, W), -np.inf)
    for y in range(H):
        for x in range(W):
            v = blocchi_id[y, x]
            pieni = v[v >= 0]
            if len(pieni) * 2 < len(v):
                continue
            vals, cnt = np.unique(pieni, return_counts=True)
            out[y, x] = vals[cnt.argmax()]
            pr[y, x] = prof_b[y, x][v == out[y, x]].mean()
    quale = np.where(out >= 0, out // 100, -1)
    normale = np.zeros((H, W, 3))
    for k, n in normali.items():
        normale[out == k] = n
    # le ombre portate: dal punto della faccia verso la luce, c'e' un altro blocco in mezzo?
    gy_, gx_ = np.mgrid[0:H, 0:W].astype(float)
    sxc, syc = gx_ + x0 + 0.5, gy_ + y0 + 0.5
    d_ = np.where(np.isfinite(pr), pr, 0.0)
    P = np.stack([sxc, syc * SEN + d_ * COS, -syc * COS + d_ * SEN], -1)
    ombra = np.zeros((H, W), bool)
    for b, piani in enumerate(blocchi):
        tmin = np.full((H, W), 0.6)
        tmax = np.full((H, W), np.inf)
        for (n, c) in piani:
            nL = n @ LUCE
            nP = P @ n
            if abs(nL) < 1e-9:
                tmax[nP > c] = -np.inf
                continue
            v = (c - nP) / nL
            if nL > 0:
                tmax = np.minimum(tmax, v)
            else:
                tmin = np.maximum(tmin, v)
        ombra |= (tmax > tmin) & (out >= 0) & (quale != b)
    return dict(prof=pr, quale=quale, faccia=out, normale=normale, ombra=ombra, origine=(x0, y0))


def _vertici(piani):
    """i vertici del poliedro (le intersezioni di tre piani che stanno dentro tutti)"""
    P = []
    m = len(piani)
    N = np.array([p[0] for p in piani])
    C = np.array([p[1] for p in piani])
    for i in range(m):
        for j in range(i + 1, m):
            for k in range(j + 1, m):
                M = N[[i, j, k]]
                if abs(np.linalg.det(M)) < 1e-9:
                    continue
                v = np.linalg.solve(M, C[[i, j, k]])
                if (N @ v <= C + 1e-6).all():
                    P.append(v)
    return np.array(P) if P else np.zeros((1, 3))


def colora(d, seme=0, crepe=True, muschio=0):
    """i colori: le cime chiare e calde, i fianchi scuri e freddi (a sinistra piu' chiari); il contorno attorno, fra
    i blocchi e sullo spigolo cima-fianco; la luce sullo spigolo davanti della cima; le crepe sui fianchi"""
    rng = np.random.default_rng(seme)
    quale, faccia, normale, prof = d['quale'], d['faccia'], d['normale'], d['prof']
    H, W = quale.shape
    pieno = quale >= 0
    nz = normale[..., 2]
    cima = pieno & (nz > 0.45)
    b = normale @ LUCE
    img = np.zeros((H, W, 4))
    tc = np.select([b > 0.97, b > 0.9, b > 0.8, b > 0.68], [4, 3, 2, 1], 0)
    tf = np.select([b > 0.25, b > 0.02, b > -0.25], [3, 2, 1], 0)
    img[cima, :3] = np.array(CIMA)[tc[cima]]
    img[pieno & ~cima, :3] = np.array(FIANCO)[tf[pieno & ~cima]]
    # all'ombra di un altro pezzo: le cime grigio sabbia scuro, i fianchi piu' scuri
    om = d.get('ombra', np.zeros((H, W), bool))
    img[cima & om, :3] = np.array(CIMA_OMBRA)[(tc[cima & om] >= 2).astype(int)]
    img[pieno & ~cima & om, :3] = FIANCO_OMBRA
    img[pieno, 3] = 255

    def vicino(a, dy, dx, riempi):
        p = np.pad(a, 1, constant_values=riempi)
        return p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
    linea = np.zeros((H, W), bool)
    for (dy, dx) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        q = vicino(quale, dy, dx, -1)
        qp = vicino(prof, dy, dx, -np.inf)
        linea |= pieno & (q < 0)                                         # il bordo della sagoma
        linea |= pieno & (q >= 0) & (q != quale) & (qp > prof)           # dietro un altro blocco
    # lo spigolo fra la cima e il fianco: la linea sul fianco, sotto la cima
    su_cima = vicino(cima, -1, 0, False) & (vicino(quale, -1, 0, -1) == quale)
    linea |= pieno & ~cima & su_cima
    # lo spigolo davanti della cima prende la luce (il pixel di cima sopra la linea)
    luce = cima & vicino(linea, 1, 0, False) & ~linea & ~om
    img[luce, :3] = CIMA[4]
    # le crepe sui fianchi: corte, quasi dritte in giu', col bordo a sinistra chiaro
    if crepe:
        fianchi = pieno & ~cima & ~linea
        ys, xs = np.nonzero(fianchi)
        for _ in range(max(0, int(len(ys) / 60))):
            i = int(rng.integers(len(ys)))
            y, x = ys[i], xs[i]
            for _ in range(int(rng.integers(2, 5))):
                if not (0 <= y < H and 0 <= x < W) or not fianchi[y, x]:
                    break
                linea[y, x] = True
                if x - 1 >= 0 and fianchi[y, x - 1]:
                    img[y, x - 1, :3] = FIANCO[3]
                y += 1
                x += int(rng.choice([0, 0, 0, 1, -1]))
    img[linea, :3] = CONTORNO
    return img


# ---------------------------------------------------------------- i sassi
def masso(seme, largo=24, alto=None):
    """un masso come nello studio: spaccato in due-tre pezzi in piedi, uno accanto all'altro, con le cime ad altezze
    diverse; davanti un blocco caduto o due, e attorno alla base le macerie"""
    rng = np.random.default_rng(seme)
    alto = alto if alto is not None else largo * rng.uniform(0.45, 0.6)
    n = 2 if largo < 20 else 3
    a = rng.uniform(-0.35, 0.35)
    d = np.array([np.cos(a), np.sin(a)])
    blocchi = []
    alti = rng.uniform(0.65, 0.85, n)
    alti[int(rng.integers(n))] = 1.0
    for i in range(n):
        t = ((i + 0.5) / n * 2 - 1) * (largo / 2) * (1 - 1.0 / n)
        cx, cy = t * d[0], t * d[1] + rng.uniform(-1.5, 1.5)
        r = largo / (2 * n) * 1.35
        h = alto * alti[i]
        blocchi.append(pietra(rng, cx, cy, r, max(3.0, 0.42 * h), h))
    for _ in range(int(rng.integers(1, 3))):              # i blocchi caduti davanti
        t = rng.uniform(-0.45, 0.45) * largo
        r = rng.uniform(0.14, 0.2) * largo + 1
        h = r * rng.uniform(1.0, 1.4)
        blocchi.append(pietra(rng, t, 0.42 * alto + r * 0.6, r, r * 0.75, h, spalle=3))
    for _ in range(int(rng.integers(2, 4))):              # le macerie
        t = rng.uniform(-0.6, 0.6) * largo
        r = rng.uniform(1.8, 2.6)
        blocchi.append(pietra(rng, t, 0.42 * alto + rng.uniform(2, 5), r, r * 0.8, r * rng.uniform(1.0, 1.4),
                              fianchi=5, spalle=2))
    return blocchi


def zolla_volante(seme, largo=48, pezzi=26, facce=30):
    """un sasso che levita come lo vuole Bru, "tutto maceria e geoidale": una goccia irregolare (un uovo con la parte di
    sopra corta e quella di sotto lunga: sopra quasi piana, sotto pende) fatta a facce, e incastrati sulla sua pelle i
    pezzi spaccati di maceria, grandi sopra e piu' piccoli sotto. In aria: niente terreno"""
    rng = np.random.default_rng(seme)
    RX, RY = largo / 2.0, largo * 0.34
    SU, GIU = largo * 0.26, largo * 0.55

    def pelle(u):
        """il punto della goccia nella direzione u, e la sua normale"""
        rz = SU if u[2] > 0 else GIU
        R = 1.0 / np.sqrt((u[0] / RX) ** 2 + (u[1] / RY) ** 2 + (u[2] / rz) ** 2)
        P = R * u
        n = np.array([P[0] / RX ** 2, P[1] / RY ** 2, P[2] / rz ** 2])
        return P, n / np.linalg.norm(n)

    def direzioni(k):
        i = np.arange(k) + 0.5
        z = 1 - 2 * i / k
        t = np.pi * (1 + 5 ** 0.5) * i + rng.uniform(0, 2 * np.pi)
        r = np.sqrt(1 - z * z)
        u = np.stack([r * np.cos(t), r * np.sin(t), z], 1) + rng.normal(0, 0.08, (k, 3))
        return u / np.linalg.norm(u, axis=1)[:, None]
    nucleo = []
    for u in direzioni(facce):
        P, n = pelle(u)
        nucleo.append((n, n @ P - rng.uniform(0.3, 1.2)))   # appena dentro la pelle: i pezzi la coprono
    blocchi = [nucleo]
    for u in direzioni(pezzi):
        P, n = pelle(u)
        su = (P[2] + GIU) / (SU + GIU)                     # 0 in fondo, 1 in cima
        r = largo * rng.uniform(0.1, 0.15) * (0.65 + 0.5 * su)
        h = r * rng.uniform(0.9, 1.4)
        c = P - n * r * rng.uniform(0.0, 0.3)              # sporge: la sagoma a bozzi
        blocchi.append(pietra(rng, c[0], c[1], r, r * 0.8, c[2] + h / 2, z0=c[2] - h / 2, fianchi=5, spalle=3))
    # sotto, qualche pezzo che pende piu' giu' (la goccia non finisce liscia)
    for _ in range(4):
        x, y = rng.uniform(-0.35, 0.35) * RX, rng.uniform(-0.2, 0.5) * RY
        r = largo * rng.uniform(0.06, 0.09)
        k = np.sqrt(max(0.0, 1 - (x / RX) ** 2 - (y / RY) ** 2))
        fondo = -GIU * k
        blocchi.append(pietra(rng, x, y, r, r * 0.8, fondo + r, z0=fondo - r * rng.uniform(1.0, 1.8), fianchi=5,
                              spalle=2))
    return blocchi


def _posa(fondo, p, x, y):
    h, w = p.shape[:2]
    al = p[..., 3:4] / 255.0
    fondo[y:y + h, x:x + w] = fondo[y:y + h, x:x + w] * (1 - al) + p[..., :3] * al


def foglio(uscita):
    pezzi = [colora(disegna(masso(seme, largo)), seme) for seme, largo in
             [(1, 14), (2, 18), (3, 22), (4, 26), (5, 30), (6, 34)]]
    zv = colora(disegna(zolla_volante(7, 48), terra=False), 7)
    Hm = max(max(p.shape[0] for p in pezzi), zv.shape[0]) + 8
    Wt = sum(p.shape[1] + 8 for p in pezzi) + zv.shape[1] + 16
    fondo = np.zeros((Hm, Wt, 3)) + np.array([133, 194, 100])
    x = 8
    for p in pezzi:
        _posa(fondo, p, x, Hm - 4 - p.shape[0])
        x += p.shape[1] + 8
    _posa(fondo, zv, x + 4, 4)
    Image.fromarray(np.clip(fondo, 0, 255).astype(np.uint8)).resize((Wt * 5, Hm * 5), Image.NEAREST).save(uscita)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    foglio(os.path.join(sys.argv[1], 'foglio_massi.png'))
