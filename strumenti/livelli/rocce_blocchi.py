"""Sassi a blocchi, con la tecnica dello studio di Bru (immagine 140; dello studio si prendono solo la tecnica, le
misure e i colori, i disegni no: sono di un altro autore).

La tecnica (guardata a misura vera e rimpicciolita alla misura del gioco, misurando quanta parte del sasso prende ogni
tono: linee ~11%, fianchi ~65%, cime chiare ~15-20%, mezzi toni pochi):
- un sasso e' fatto di pezzi spaccati, alti e spigolosi: una torre di colonne che sale a gradini (la piu' alta al piu'
  una volta e mezza la seconda: niente dita), un masso tozzo con un secondo pezzo grande attaccato e pezzi bassi
  appoggiati, un mucchio di lastre spesse; attorno alla base pezzi caduti grossi e sassolini sparsi (non in fila);
- i fianchi sono ardesia blu-grigia media (non quasi nera), divisi in facce verticali da linee sottili; in cima a ogni
  pezzo e su ogni sporgenza un piano chiaro grigio sabbia, inclinato verso la luce; qualche spigolo smussato;
- fra la cima e il fianco dello stesso pezzo solo il salto di colore; il contorno di fuori quasi nero, le linee di
  dentro (fessure fra i pezzi, spigoli fra le facce, crepe che scendono dallo spigolo) piu' leggere e piu' rade;
- niente ombre portate sui fianchi (restano ardesia uniforme); le cime all'ombra di un altro pezzo a mezzo tono.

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
# i colori misurati sullo studio (guglia e massi: quanta parte del sasso prende ogni tono): contorno e linee ~11%,
# fianco scuro ~25%, fianco ~40%, fianco chiaro ~3%, mezzo tono ~4%, cima ~13%, cima chiara ~3%
CONTORNO = (36, 37, 39)                       # il contorno di fuori, quasi nero
FESSURA = (50, 54, 60)                        # le linee di dentro, piu' leggere: fessure, spigoli, crepe
FIANCO = [(62, 67, 74), (68, 74, 81), (80, 84, 90), (94, 95, 94)]          # l'ardesia, dal piu' scuro al piu' chiaro
CIMA = [(124, 124, 116), (140, 137, 124), (152, 149, 135), (163, 159, 145), (180, 176, 166)]
CIMA_OMBRA = [(124, 124, 116), (140, 137, 124)]                            # le cime all'ombra di un altro pezzo
FIANCO_OMBRA = (62, 67, 74)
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
    a = np.radians(rng.uniform(125, 200))                 # verso ovest, un po' verso chi guarda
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


def colora(d, seme=0, crepe=True, sottili=True, fessure=1.5):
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
    tc = np.select([b > 0.94, b > 0.8, b > 0.6, b > 0.42], [4, 3, 2, 1], 0)
    tf = np.select([b > 0.4, b > 0.1, b > -0.4], [3, 2, 1], 0)
    cime = np.array(CIMA)
    img[cima, :3] = cime[tc[cima]]
    img[pieno & ~cima, :3] = np.array(FIANCO)[tf[pieno & ~cima]]
    om = d.get('ombra', np.zeros((H, W), bool))
    img[cima & om, :3] = np.array(CIMA_OMBRA)[(tc[cima & om] >= 3).astype(int)]
    img[pieno, 3] = 255

    def vicino(a, dy, dx, riempi):
        p = np.pad(a, 1, constant_values=riempi)
        return p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W]
    contorno = np.zeros((H, W), bool)
    linea = np.zeros((H, W), bool)                                       # le linee di dentro
    for (dy, dx) in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        q = vicino(quale, dy, dx, -1)
        qp = vicino(prof, dy, dx, -np.inf)
        contorno |= pieno & (q < 0)                                      # il bordo della sagoma
        linea |= pieno & (q >= 0) & (q != quale) & (qp > prof + fessure)  # la fessura dietro un altro pezzo
    # gli spigoli fra due fianchi dello stesso pezzo (le colonne dello studio): dove le facce girano di piu' di 30 gradi
    fa = d['faccia']
    for (dy, dx) in ((0, 1), (0, -1)):
        q = vicino(quale, dy, dx, -1)
        qf = vicino(fa, dy, dx, -1)
        qn = np.stack([vicino(normale[..., k], dy, dx, 0.0) for k in range(3)], -1)
        qc = vicino(cima, dy, dx, False)
        gira_ = (normale[..., :2] * qn[..., :2]).sum(-1) < np.cos(np.radians(45))
        scuro = (normale @ LUCE) < (qn @ LUCE)                           # la linea sulla faccia piu' scura
        linea |= pieno & ~cima & ~qc & (q == quale) & (qf != fa) & gira_ & scuro
    # le crepe: linee sottili che scendono storte dallo spigolo fra la cima e il fianco (o salgono dal fondo)
    if crepe:
        fianchi = pieno & ~cima & ~linea & ~contorno
        stesso_su = vicino(quale, -1, 0, -1) == quale
        da_cima = fianchi & vicino(cima, -1, 0, False) & stesso_su
        for partenze, verso in ((da_cima, 1),):            # dal fondo no: farebbero un pettine lungo la base
            ys, xs = np.nonzero(partenze)
            quante = int(fianchi.sum() / (150 if verso == 1 else 320))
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
    img[linea, :3] = FESSURA
    img[contorno, :3] = CONTORNO
    return img


# ---------------------------------------------------------------- i sassi
def macerie_grosse(rng, largo, quante, y0=0.0):
    """i pezzi di maceria grossi alla base, davanti e ai lati (fanno parte della scena 3D: si incastrano)"""
    out = []
    for _ in range(quante):
        a = rng.uniform(0.1, np.pi - 0.1)
        rr_ = largo * rng.uniform(0.07, 0.12)
        x = np.cos(a) * largo * rng.uniform(0.45, 0.62)
        y = np.sin(a) * largo * rng.uniform(0.28, 0.4) + y0
        out.append(pezzo(rng, x, y, rr_, rr_ * rng.uniform(0.8, 1.3), piani=1))
    return out


def masso(seme, largo=24):
    """un masso come nello studio: un pezzo grande e tozzo con due-tre piani chiari in cima, un secondo pezzo grande
    attaccato, uno-due piu' bassi appoggiati; davanti un pezzo caduto e le macerie"""
    rng = np.random.default_rng(seme)
    r = largo * 0.34
    h = r * rng.uniform(1.3, 1.7)
    blocchi = [pezzo(rng, 0, 0, r, h, piani=int(rng.integers(2, 4)))]
    lato = int(rng.choice([-1, 1]))
    r2 = r * rng.uniform(0.7, 0.85)                        # il secondo pezzo grande, attaccato
    blocchi.append(pezzo(rng, lato * r * 0.75, r * rng.uniform(0.1, 0.35), r2, h * rng.uniform(0.6, 0.85),
                         piani=int(rng.integers(1, 3))))
    for k in range(int(rng.integers(1, 3))):              # i pezzi bassi appoggiati dall'altra parte e davanti
        r3 = r * rng.uniform(0.4, 0.55)
        blocchi.append(pezzo(rng, -lato * (r + r3 * 0.45) * rng.uniform(0.8, 1.0), rng.uniform(0.1, 0.6) * r, r3,
                             h * rng.uniform(0.35, 0.6)))
    if rng.random() < 0.7:                                 # un pezzo caduto davanti
        r4 = r * rng.uniform(0.3, 0.42)
        blocchi.append(pezzo(rng, rng.uniform(-0.6, 0.6) * r, r * 0.95 + r4 * 0.4, r4, r4 * rng.uniform(0.9, 1.3)))
    return blocchi + macerie_grosse(rng, largo, int(rng.integers(1, 3)))


def colonna(rng, cx, cy, r, h, z0=-1.0):
    """una colonna spaccata in due-tre tronchi uno sopra l'altro (i giunti orizzontali dello studio): ogni tronco un po'
    piu' stretto e spostato, cosi' sul giunto resta una sporgenza chiara"""
    pezzi = []
    k = max(1, int((h - z0) / (1.3 * r)))
    tagli = np.sort(rng.uniform(0.25, 0.85, k - 1)) * (h - z0) + z0
    basi = [z0] + list(tagli)
    cime = list(tagli + rng.uniform(0.6, 1.2, k - 1)) + [h]
    for i in range(k):
        pezzi.append(pezzo(rng, cx, cy, r, cime[i], z0=basi[i], pendenza=(8, 22) if i < k - 1 else (12, 30)))
        cx += rng.uniform(-0.12, 0.12) * r
        cy -= rng.uniform(0.0, 0.12) * r
        r *= rng.uniform(0.88, 0.97)
    return pezzi


def colonne(seme, largo=40, alto=None):
    """come le guglie dello studio: un mazzo di colonne spaccate, la piu' alta nel mezzo un po' indietro, le altre sempre
    piu' basse verso i lati e verso chi guarda: si vedono le cime a gradini, ognuna chiara; piu' largo alla base"""
    rng = np.random.default_rng(seme)
    R = largo / 2.0
    alto = alto if alto is not None else largo * rng.uniform(1.6, 1.9)
    pts = [(rng.uniform(-0.1, 0.1) * R, -0.15 * R)]       # la colonna di mezzo, un po' indietro
    prove = 0
    quante = int(6 + largo / 12)                         # le guglie grandi hanno piu' colonne
    while len(pts) < quante and prove < 1500:
        prove += 1
        x, y = rng.uniform(-R, R), rng.uniform(-0.7 * R, 0.7 * R)
        if (x / R) ** 2 + (y / (0.7 * R)) ** 2 > 1:
            continue
        if any((x - a) ** 2 + (y - b) ** 2 < (0.36 * R) ** 2 for a, b in pts):
            continue
        pts.append((x, y))
    alti = []
    for (x, y) in pts:
        d = np.sqrt((x / R) ** 2 + ((y + 0.2 * R) / (0.85 * R)) ** 2)
        alti.append(alto * max(0.1, 1 - d) ** 1.3 * rng.uniform(0.8, 1.0))
    # niente dita: la colonna piu' alta al piu' una volta e mezza la seconda (la torre sale a gradini)
    ordine = np.argsort(alti)[::-1]
    if len(alti) > 1:
        alti[ordine[0]] = min(alti[ordine[0]], 1.5 * alti[ordine[1]])
    blocchi = []
    for k, (x, y) in enumerate(pts):
        h = alti[k]
        # quella di mezzo larga; le altre piu' strette quanto piu' sono basse (alla base pezzi, non piani grandi)
        r = R * (rng.uniform(0.5, 0.6) if k == 0 else (0.26 + 0.24 * h / alto) * rng.uniform(0.9, 1.1))
        blocchi += colonna(rng, x, y, r, max(h, r * 0.8))
    return blocchi + macerie_grosse(rng, largo, int(rng.integers(2, 4)))


def mucchio(seme, largo=28):
    """un mucchio di lastre come nello studio: tre-cinque lastre spesse con la cima quasi piana, una sopra l'altra,
    spostate e girate a caso (non a pagoda), di misure diverse"""
    rng = np.random.default_rng(seme)
    r = largo * 0.4
    blocchi = []
    z = -1.0
    cx = cy = 0.0
    for k in range(int(rng.integers(3, 6))):
        h = r * rng.uniform(0.45, 0.75)
        blocchi.append(pezzo(rng, cx, cy, r, z + h, z0=z, piani=1, pendenza=(4, 16), lati=int(rng.integers(4, 7))))
        z += h * rng.uniform(0.85, 0.97)
        cx += rng.uniform(-0.4, 0.4) * r
        cy -= rng.uniform(0.05, 0.35) * r
        r *= rng.uniform(0.7, 1.02)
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


def sasso(blocchi, seme, macerie=0, terra=True, fessure=1.5):
    """disegna i blocchi e posa davanti i sassolini, sparsi (non in fila): attorno al piede, a distanze diverse,
    qualcuno davanti alla base; torna l'immagine e l'origine"""
    rng = np.random.default_rng(seme + 1000)
    d = disegna(blocchi, terra=terra, margine=7)
    img = colora(d, seme, fessure=fessure)
    if macerie:
        H, W = img.shape[:2]
        ys, xs = np.nonzero(img[..., 3] > 0)
        fondo = ys.max()
        larga = xs.max() - xs.min()
        for _ in range(macerie):
            m = sassolino(rng)
            cx = (xs.min() + xs.max()) / 2.0 + rng.normal(0, 0.38) * larga
            y = int(fondo - m.shape[0] + 1 + rng.integers(-2, 6))
            x = int(cx - m.shape[1] / 2)
            if x < 0 or y < 0 or x + m.shape[1] > W or y + m.shape[0] > H:
                continue
            sotto = img[y:y + m.shape[0], x:x + m.shape[1]]
            dove = m[..., 3] > 0
            sotto[dove] = m[dove]
    return img, d['origine']


def foglio(uscita, zoom=3):
    """massi, guglie, mucchi e gocce alla misura dello studio rimpicciolito di un terzo, sul suo sfondo"""
    pezzi = [sasso(colonne(21, 64), 21, macerie=9)[0], sasso(masso(3, 52), 3, macerie=7)[0],
             sasso(masso(12, 46), 12, macerie=6)[0], sasso(mucchio(10, 44), 10, macerie=5)[0],
             sasso(colonne(23, 52), 23, macerie=8)[0]]
    zv = [sasso(zolla_volante(s_, 72), s_, terra=False, fessure=0.3)[0] for s_ in (7, 8)]
    righe = [pezzi, zv]
    H = sum(max(p.shape[0] for p in r) + 8 for r in righe)
    W = max(sum(p.shape[1] + 8 for p in r) + 8 for r in righe)
    fondo = np.zeros((H, W, 3)) + np.array([196, 192, 183])
    y = 4
    for r in righe:
        hm = max(p.shape[0] for p in r)
        x = 8
        for p in r:
            _posa(fondo, p, x, y + hm - p.shape[0]); x += p.shape[1] + 8
        y += hm + 8
    Image.fromarray(np.clip(fondo, 0, 255).astype(np.uint8)).resize((W * zoom, H * zoom), Image.NEAREST).save(uscita)


if __name__ == '__main__':
    os.makedirs(sys.argv[1], exist_ok=True)
    foglio(os.path.join(sys.argv[1], 'foglio_massi.png'))
