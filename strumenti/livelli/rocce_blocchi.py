"""Sassi a blocchi, con la tecnica dello studio di Bru (immagine 140; dello studio si prendono solo la tecnica, le
misure e i colori, i disegni no: sono di un altro autore).

La tecnica (guardata da vicino e rimpicciolita alla misura del gioco):
- un sasso e' fatto di pezzi spaccati, alti e spigolosi: un dente con accanto pezzi piu' bassi, una guglia di pezzi
  impilati, un mucchio di lastre spesse; attorno alla base le macerie, sassolini scuri con la cima chiara;
- ogni pezzo ha in cima un piano grande e chiaro, inclinato verso la luce (ovest) e verso chi guarda; le facce che
  guardano in su sono chiare e calde (grigio sabbia), i fianchi scuri e freddi (ardesia bluastra), quelli verso la luce
  un po' piu' chiari; qualche spigolo in alto smussato di sbieco (facce a meta' tono);
- fra la cima e il fianco dello stesso pezzo solo il salto di colore, niente linea; il contorno quasi nero sta attorno
  alla sagoma e nelle fessure fra un pezzo e l'altro;
- le cime all'ombra di un altro pezzo in grigio sabbia scuro; qualche crepa sottile che scende dallo spigolo.

Come si fa a pixel: ogni pezzo e' un poliedro convesso (prisma dall'impronta irregolare, piani in cima, schegge), in un
mondo con X a est, Y a sud (verso chi guarda) e Z in su; si guarda da sud, dall'alto, come nelle mappe (il terreno
schiacciato, le altezze quasi intere). Ogni pixel si guarda in 4 x 4 punti (raggio contro i semispazi dei poliedri) e
prende la faccia che ne copre di piu'; il colore viene dalla faccia e dalla luce, poi le ombre portate, i contorni e le
crepe. I piani chiari visti di taglio (strisce di un pixel) diventano fianchi.

  python3 strumenti/livelli/rocce_blocchi.py cartella     scrive un foglio di prova (massi, guglie, mucchi, gocce)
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


def pezzo(rng, cx, cy, r, h, z0=-1.0, lati=None, piani=None, schiaccia=0.8, pendenza=(18, 36)):
    """un pezzo come quelli dello studio: un prisma alto con l'impronta irregolare (cinque-sei lati, i fianchi quasi
    dritti) e la cima fatta di uno-tre piani. Il primo e' il piano grande che prende la luce: scende verso ovest (verso
    la luce) e un po' verso chi guarda, cosi' si vede; gli altri tagliano la parte lontana dalla luce, piu' ripidi
    (vengono piu' scuri)"""
    lati = lati or int(rng.integers(5, 7))
    t = (rng.uniform(0, 2 * np.pi) + (np.arange(lati) + rng.uniform(-0.3, 0.3, lati)) * 2 * np.pi / lati) % (2 * np.pi)
    t = np.sort(t)
    rr_ = r * rng.uniform(0.8, 1.05, lati)
    pts = _inviluppo(np.stack([cx + rr_ * np.cos(t), cy + schiaccia * rr_ * np.sin(t)], 1))
    out = []
    n_ = len(pts)
    for i in range(n_):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n_]
        nx, ny = by - ay, -(bx - ax)
        L = np.hypot(nx, ny)
        nx, ny = nx / L, ny / L
        if nx * (cx - ax) + ny * (cy - ay) > 0:
            nx, ny = -nx, -ny
        phi = np.radians(rng.uniform(0, 4))                # appena rastremati
        n = np.array([nx * np.cos(phi), ny * np.cos(phi), np.sin(phi)])
        out.append((n, n @ np.array([ax, ay, 0.0])))
    out.append((np.array([0, 0, -1.0]), -z0))
    piani = piani or (1 if r < 4.5 else 1 + int(rng.random() < 0.5) + int(rng.random() < 0.2))
    # il piano grande, verso la luce
    a = np.radians(rng.uniform(110, 190))                 # verso ovest e verso chi guarda
    phi = np.radians(rng.uniform(*pendenza))
    n = np.array([np.cos(a) * np.sin(phi), np.sin(a) * np.sin(phi), np.cos(phi)])
    out.append((n, n @ np.array([cx, cy, h])))
    # le schegge: gli spigoli in alto davanti smussati di sbieco (facce a meta' tono fra la cima e il fianco)
    for _ in range(int(rng.integers(0, 3)) if r >= 4.5 else 0):
        a3 = np.radians(rng.uniform(20, 160))
        phi3 = np.radians(rng.uniform(50, 70))
        n3 = np.array([np.cos(a3) * np.sin(phi3), np.sin(a3) * np.sin(phi3), np.cos(phi3)])
        f = rng.uniform(0.75, 0.95)
        q = np.array([cx + f * r * np.cos(a3), cy + f * r * schiaccia * np.sin(a3), z0 + (h - z0) * rng.uniform(0.6, 0.9)])
        out.append((n3, n3 @ q))
    # gli altri: tagliano la parte lontana dalla luce
    for _ in range(piani - 1):
        a2 = np.radians(rng.uniform(-70, 70) + (0 if rng.random() < 0.7 else 180) + rng.uniform(-20, 20))
        phi2 = np.radians(rng.uniform(25, 45))
        n2 = np.array([np.cos(a2) * np.sin(phi2), np.sin(a2) * np.sin(phi2), np.cos(phi2)])
        f = rng.uniform(0.3, 0.6)
        q = np.array([cx + f * r * np.cos(a2), cy + f * r * schiaccia * np.sin(a2), h])
        out.append((n2, n2 @ q))
    return out


# le macerie piccole, a pixel come nello studio: scure, la cima chiara in alto a sinistra, il contorno
# (o contorno, L cima chiara, M cima, D fianco, d fianco scuro)
SASSOLINI = [
    [".ooo.", "oLLDo", "oDDdo", ".ooo."],
    [".oooo.", "oLLMDo", "oDDDdo", ".oooo."],
    [".oo.", "oLDo", "oDdo", ".oo."],
    [".ooo.", "oLLDo", "oLDDo", "oDDdo", ".ooo."],
    ["..ooo.", ".oLLDo", "oLMDDo", "oDDDdo", ".oooo."],
    [".ooo..", "oLLMo.", "oDDDdo", ".oooo."],
]


def sassolino(rng, largo=None, alto=None):
    """una maceria piccola (una delle SASSOLINI, a volte specchiata)"""
    righe = SASSOLINI[int(rng.integers(len(SASSOLINI)))]
    if rng.random() < 0.3:
        righe = [r[::-1].replace('L', 'x').replace('D', 'L').replace('x', 'D') for r in righe]
    col = {'o': CONTORNO, 'L': CIMA[2], 'M': CIMA[1], 'D': FIANCO[1], 'd': FIANCO[0]}
    img = np.zeros((len(righe), len(righe[0]), 4))
    for y, riga in enumerate(righe):
        for x, ch in enumerate(riga):
            if ch in col:
                img[y, x, :3] = col[ch]
                img[y, x, 3] = 255
    return img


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


def colora(d, seme=0, crepe=True, sottili=True):
    """i colori come nello studio: le facce in su chiare e calde, i fianchi scuri e freddi (quelli verso la luce un
    po' piu' chiari); fra cima e fianco solo il salto di colore, niente linea; il contorno quasi nero attorno alla
    sagoma e nelle fessure fra un pezzo e l'altro; le cime all'ombra di un altro pezzo piu' scure; qualche crepa
    sottile che entra dal bordo"""
    rng = np.random.default_rng(seme)
    quale, normale, prof = d['quale'], d['normale'], d['prof']
    H, W = quale.shape
    pieno = quale >= 0
    nz = normale[..., 2]
    cima = pieno & (nz > 0.5)
    # i piani chiari visti di taglio (meno di quattro pixel, o larghi uno): sono fianchi
    faccia = d['faccia']
    for k in (np.unique(faccia[cima]) if sottili else []):
        m = cima & (faccia == k)
        p_ = np.pad(m, 1)
        if m.sum() < 4 or (m & (p_[:-2, 1:-1] | p_[2:, 1:-1])).sum() < 0.5 * m.sum():
            cima &= ~m
    b = normale @ LUCE
    img = np.zeros((H, W, 4))
    tc = np.select([b > 0.9, b > 0.8, b > 0.65, b > 0.45], [3, 2, 1, 0], -1)
    tf = np.select([b > 0.3, b > 0.05, b > -0.2], [3, 2, 1], 0)
    cime = np.array(CIMA[:4] + [CIMA_OMBRA[1]])
    img[cima, :3] = cime[tc[cima]]
    img[pieno & ~cima, :3] = np.array(FIANCO)[tf[pieno & ~cima]]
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
        linea |= pieno & (q >= 0) & (q != quale) & (qp > prof + 0.5)     # la fessura dietro un altro pezzo
    # le crepe: linee sottili che scendono storte dallo spigolo fra la cima e il fianco (o salgono dal fondo)
    if crepe:
        fianchi = pieno & ~cima & ~linea
        stesso_su = vicino(quale, -1, 0, -1) == quale
        da_cima = fianchi & vicino(cima, -1, 0, False) & stesso_su
        da_fondo = fianchi & vicino(linea, 1, 0, False)
        for partenze, verso in ((da_cima, 1), (da_fondo, -1)):
            ys, xs = np.nonzero(partenze)
            quante = int(fianchi.sum() / (80 if verso == 1 else 160))
            for _ in range(quante):
                if not len(ys):
                    break
                i = int(rng.integers(len(ys)))
                y, x = ys[i], xs[i]
                lato = int(rng.choice([-1, 1]))
                for k in range(int(rng.integers(3, 7))):
                    if not (0 <= y < H and 0 <= x < W) or not fianchi[y, x] or quale[y, x] != quale[ys[i], xs[i]]:
                        break
                    linea[y, x] = True
                    y += verso
                    if k % 2 == 1 and rng.random() < 0.6:
                        x += lato
    img[linea, :3] = CONTORNO
    return img


# ---------------------------------------------------------------- i sassi
def masso(seme, largo=24):
    """un masso come nello studio, un dente spaccato: il pezzo grande alto, accanto uno-due pezzi piu' bassi appoggiati;
    alla base le macerie (si posano a parte, sassolino())"""
    rng = np.random.default_rng(seme)
    r = largo * 0.3
    h = r * rng.uniform(1.2, 1.7)
    blocchi = [pezzo(rng, 0, 0, r, h)]
    lati = rng.permutation([-1, 1])
    for k in range(int(rng.integers(1, 3))):
        r2 = r * rng.uniform(0.55, 0.75)
        cx = lati[k % 2] * (r + r2 * 0.55)
        cy = rng.uniform(-0.2, 0.6) * r
        blocchi.append(pezzo(rng, cx, cy, r2, h * rng.uniform(0.45, 0.75)))
    if rng.random() < 0.6:                                 # un pezzo caduto davanti
        r3 = r * rng.uniform(0.35, 0.5)
        blocchi.append(pezzo(rng, rng.uniform(-0.6, 0.6) * r, r * 0.95 + r3 * 0.4, r3, r3 * rng.uniform(0.9, 1.3)))
    return blocchi


def guglia(seme, largo=26):
    """una guglia: pezzi uno sopra l'altro, sempre piu' stretti, un po' storti; alla base due-tre pezzi"""
    rng = np.random.default_rng(seme)
    r = largo * 0.3
    blocchi = []
    z = -1.0
    cx = cy = 0.0
    for k in range(int(rng.integers(2, 4))):
        h = r * rng.uniform(1.1, 1.6)
        blocchi.append(pezzo(rng, cx, cy, r, z + h, z0=z))
        z += h * rng.uniform(0.75, 0.9)
        cx += rng.uniform(-0.25, 0.25) * r
        cy += rng.uniform(-0.2, 0.1) * r
        r *= rng.uniform(0.7, 0.85)
    r0 = largo * 0.3
    for k in range(int(rng.integers(2, 4))):
        a = rng.uniform(0.2, np.pi - 0.2) if k else rng.uniform(np.pi, 2 * np.pi)
        r2 = r0 * rng.uniform(0.45, 0.7)
        blocchi.append(pezzo(rng, np.cos(a) * r0 * 1.05, np.sin(a) * r0 * 0.8, r2, r2 * rng.uniform(1.0, 1.6)))
    return blocchi


def mucchio(seme, largo=28):
    """un mucchio di lastre come nello studio: tre-cinque lastre spesse con la cima quasi piana, una sopra l'altra quasi
    in colonna, un po' spostate e girate; la piu' larga sotto"""
    rng = np.random.default_rng(seme)
    r = largo * 0.4
    blocchi = []
    z = -1.0
    cx = cy = 0.0
    for k in range(int(rng.integers(3, 6))):
        h = r * rng.uniform(0.5, 0.75)
        blocchi.append(pezzo(rng, cx, cy, r, z + h, z0=z, piani=1, pendenza=(4, 14)))
        z += h * rng.uniform(0.85, 0.97)
        cx += rng.uniform(-0.2, 0.2) * r
        cy -= rng.uniform(0.2, 0.35) * r                   # quella sopra piu' indietro: si vede la cima di sotto
        r *= rng.uniform(0.75, 0.9)
    return blocchi


def zolla_volante(seme, largo=48, pezzi=22, facce=30):
    """un sasso che levita come lo vuole Bru, "tutto maceria e geoidale": una goccia irregolare (un uovo con la parte di
    sopra corta e quella di sotto lunga: sopra quasi piana, sotto pende) fatta a facce, e incastrati sulla sua pelle i
    pezzi spaccati di maceria, grandi sopra e piu' piccoli sotto, qualcuno che pende. In aria: niente terreno"""
    rng = np.random.default_rng(seme)
    RX, RY = largo / 2.0, largo * 0.34
    SU, GIU = largo * 0.24, largo * 0.55

    def pelle(u):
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
        nucleo.append((n, n @ P - rng.uniform(0.5, 1.5)))
    blocchi = [nucleo]
    for u in direzioni(pezzi):
        P, n = pelle(u)
        su = (P[2] + GIU) / (SU + GIU)
        r = largo * rng.uniform(0.12, 0.17) * (0.6 + 0.5 * su)
        h = r * rng.uniform(1.0, 1.6)
        c = P - n * r * rng.uniform(0.1, 0.4)
        blocchi.append(pezzo(rng, c[0], c[1], r, c[2] + h / 2, z0=c[2] - h / 2))
    for k_ in range(5):                                   # sotto, i pezzi che pendono, sparsi e lunghi diversi
        x = (k_ / 4.0 - 0.5) * 0.9 * RX + rng.uniform(-0.08, 0.08) * RX
        y = rng.uniform(-0.3, 0.6) * RY
        r = largo * rng.uniform(0.05, 0.085)
        k = np.sqrt(max(0.0, 1 - (x / RX) ** 2 - (y / RY) ** 2))
        fondo = -GIU * k ** 1.3
        blocchi.append(pezzo(rng, x, y, r, fondo + r * 1.5, z0=fondo - r * rng.uniform(0.6, 2.0)))
    return blocchi


def _posa(fondo, p, x, y):
    h, w = p.shape[:2]
    al = p[..., 3:4] / 255.0
    fondo[y:y + h, x:x + w] = fondo[y:y + h, x:x + w] * (1 - al) + p[..., :3] * al


def sasso(blocchi, seme, macerie=0, terra=True):
    """disegna i blocchi e posa davanti le macerie piccole; torna l'immagine e l'origine"""
    rng = np.random.default_rng(seme + 1000)
    d = disegna(blocchi, terra=terra, margine=4)
    img = colora(d, seme)
    if macerie:
        H, W = img.shape[:2]
        ys, xs = np.nonzero(img[..., 3] > 0)
        fondo = ys.max()
        for _ in range(macerie):
            m = sassolino(rng)
            x = int(rng.uniform(xs.min() - 2, xs.max() - m.shape[1] + 3))
            y = int(fondo - m.shape[0] + 1 + rng.integers(-1, 2))
            if x < 0 or y < 0 or x + m.shape[1] > W or y + m.shape[0] > H:
                continue
            sotto = img[y:y + m.shape[0], x:x + m.shape[1]]
            vuoto = sotto[..., 3] == 0
            dove = (m[..., 3] > 0) & vuoto
            sotto[dove] = m[dove]
    return img, d['origine']


def foglio(uscita):
    righe = []
    for fam, f, larghi in (('masso', masso, (16, 20, 24, 28, 32)), ('guglia', guglia, (18, 22, 26)),
                           ('mucchio', mucchio, (20, 26, 30))):
        righe += [sasso(f(seme, l), seme, macerie=int(2 + l / 12))[0] for seme, l in enumerate(larghi, start=len(righe))]
    zv = [sasso(zolla_volante(s, 48), s, terra=False)[0] for s in (7, 8)]
    Hm = max(p.shape[0] for p in righe) + 6
    Wt = sum(p.shape[1] + 4 for p in righe) + 6
    H2 = max(p.shape[0] for p in zv) + 6
    W2 = sum(p.shape[1] + 6 for p in zv) + 6
    W_ = max(Wt, W2)
    fondo = np.zeros((Hm + H2, W_, 3)) + np.array([133, 194, 100])
    x = 4
    for p in righe:
        _posa(fondo, p, x, Hm - 3 - p.shape[0]); x += p.shape[1] + 4
    x = 6
    for p in zv:
        _posa(fondo, p, x, Hm + 3); x += p.shape[1] + 6
    Image.fromarray(np.clip(fondo, 0, 255).astype(np.uint8)).resize((W_ * 4, (Hm + H2) * 4), Image.NEAREST).save(uscita)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    foglio(os.path.join(sys.argv[1], 'foglio_massi.png'))
