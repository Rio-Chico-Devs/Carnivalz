"""Come si disegna il Vuoto Ardente (dicembre 2026, Bru: "si vede troppo il fatto di usare un'immagine ... negli head
quarters non succede"): ogni luogo e' una sagoma sospesa nell'abisso, mai un rettangolo pieno; attorno il vuoto dello
stesso colore di quello che la pagina mette fuori dalla mappa ('fondo'), quindi il bordo dell'immagine non esiste.
Sagome (maschere) -> faccia di basalto che si perde nel buio, orlo di blocchi, sabbia a onde (come il foglio
dell'orizzonte di Bru: le onde seguono le dune), rialzi, scale, ponti; dentro: le pareti seguono la pianta."""
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'livelli')
GV = 'pezzi/vuoto/'
FONDO = (13, 8, 11)
# dal foglio dell'orizzonte: la sabbia dal fondo delle dune alla cresta, il carbone
SABBIA = np.array([(110, 50, 38), (140, 64, 44), (156, 74, 48), (170, 84, 54), (208, 108, 76)], float)
CARB = np.array([(20, 18, 23), (32, 29, 36), (46, 42, 50), (60, 54, 64), (84, 75, 86)], float)
BRACE = np.array([(96, 38, 26), (168, 74, 42), (232, 132, 62)], float)
_P = {}


def pz(nome):
    if nome not in _P:
        _P[nome] = np.asarray(Image.open(os.path.join(ART, GV + nome + '.png')).convert('RGBA')).copy()
    return _P[nome]


def rumore(seme, H, W, px, py=None):
    """un campo morbido da 0 a 1 (medio 0.5), grande px x py"""
    py = py or px
    g = np.random.default_rng(seme).random((H // py + 5, W // px + 5))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = ndimage.map_coordinates(ndimage.gaussian_filter(g, 0.6), [yy / py + 1, xx / px + 1], order=3)
    return np.clip((v - v.mean()) / (v.std() * 4 + 1e-6) + 0.5, 0, 1)


def sagoma(forme, H, W):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for f in forme:
        t, v = f[0], 1
        if t[0] == '-':
            t, v = t[1:], 0
        if t == 'p':
            d.polygon([tuple(q) for q in f[1]], fill=v)
        elif t == 'r':
            d.rectangle((f[1], f[2], f[3] - 1, f[4] - 1), fill=v)
        elif t == 'e':
            d.ellipse((f[1] - f[3], f[2] - f[4], f[1] + f[3], f[2] + f[4]), fill=v)
        elif t == 'l':                                   # un sentiero: la linea larga f[2]
            d.line([tuple(q) for q in f[1]], fill=v, width=f[2], joint='curve')
            for x, y in f[1]:
                d.ellipse((x - f[2] // 2, y - f[2] // 2, x + f[2] // 2, y + f[2] // 2), fill=v)
    return np.asarray(im) > 0


def storta(m, seme, a=14, b=5):
    """la sagoma mossa a mano: i bordi ondeggiano"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (rumore(seme, H, W, 90) - 0.5) * 2 * a + (rumore(seme + 1, H, W, 24) - 0.5) * 2 * b
    dy = (rumore(seme + 2, H, W, 90) - 0.5) * 2 * a + (rumore(seme + 3, H, W, 24) - 0.5) * 2 * b
    return ndimage.map_coordinates(m.astype(np.float32), [yy + dy, xx + dx], order=1, mode='nearest') > 0.5


class Colonne:
    """le colonne di basalto: larghe 7-17, ognuna col suo salto e i suoi tagli; la stessa griglia per gli orli e le
    facce"""
    def __init__(self, seme, W):
        r = np.random.default_rng(seme)
        self.id = np.zeros(W, int); self.u = np.zeros(W, int); self.l = np.zeros(W, int)
        x = k = 0
        while x < W:
            w = int(r.integers(7, 18)); e = min(W, x + w)
            self.id[x:e] = k; self.u[x:e] = np.arange(e - x); self.l[x:e] = e - x
            x = e; k += 1
        self.n = k
        self.tono = r.integers(0, 3, k); self.salto = r.integers(0, 6, k); self.lungo = r.random(k)
        self.tagli = r.integers(14, 40, k); self.brace = r.random(k)
        self.tagli_off = r.integers(0, 40, k)

    def blocchi(self, m):
        """la sagoma a gradini di colonne"""
        out = m.copy()
        for k in range(self.n):
            xs = np.nonzero(self.id == k)[0]
            out[:, xs] = (m[:, xs].mean(1) > 0.5)[:, None]
        return out


def sotto(m, h):
    """per ogni pixel sotto un bordo di m: quanti pixel sotto (1..h), 0 altrove"""
    d = np.zeros(m.shape, int)
    prima = np.zeros(m.shape[1], int); vivo = np.zeros(m.shape[1], bool)
    for y in range(m.shape[0]):
        vivo = m[y] | (vivo & (prima < h))
        prima = np.where(m[y], 0, np.where(vivo, prima + 1, 0))
        d[y] = prima
    return d


def faccia(M, m, col, h, perde=False):
    """la parete di basalto sotto il bordo di m; 'perde': svanisce nel vuoto"""
    H, W = m.shape
    lung = (h * (0.72 + 0.28 * col.lungo[col.id])).astype(int) if perde else np.full(W, h)
    d = sotto(m, h)
    f = (d > 0) & (d <= lung[None, :])
    u, l, k = col.u[None, :], col.l[None, :], col.id
    idx = np.full((H, W), 1)
    idx[:, :] = np.where(col.tono[k] == 2, 2, 1)[None, :]
    idx = np.where(u < 2, 3, idx); idx = np.where((u >= l - 3), 0, idx)
    t = (d + col.tagli_off[k][None, :]) % col.tagli[k][None, :]
    idx = np.where((t == 0) & (u >= 1), 0, idx); idx = np.where((t == 1) & (u < l - 3), np.minimum(idx + 1, 4), idx)
    idx = np.where(d <= 2, 4, idx); idx = np.where(d == 3, 0, idx)
    c = CARB[idx]
    # le crepe di brace fra una colonna e l'altra
    q = rumore(int(col.salto.sum()) + 77, H, W, 46, 26)
    cr = (u == 0) & (col.brace[k][None, :] > 0.45) & (q > 0.56) & (d > 5)
    c = np.where(cr[..., None], BRACE[np.where(q > 0.7, 2, 1)], c)
    if perde:
        a = np.clip(1 - d / np.maximum(lung[None, :], 1), 0, 1)[..., None]
        a = a * a * (3 - 2 * a); q = np.clip(a * 3.2, 0, 1)      # prima si spegne, solo in fondo lascia vedere l'abisso
        c = (c * a + np.array(FONDO, float) * (1 - a)) * q + M * (1 - q)
    M[f] = c[f]
    return f


def orlo(M, m, col, seme, largo=11, solo=None):
    """l'orlo di blocchi scuri attorno alla terra, di pianta: largo a caso, con la luce in alto a sinistra"""
    H, W = m.shape
    dd = ndimage.distance_transform_edt(np.pad(m, 1, mode='edge'))[1:-1, 1:-1]
    r = largo * (0.55 + 0.9 * rumore(seme, H, W, 38))
    ry = np.zeros(m.shape, int)
    yy = np.arange(H)[:, None]
    hb = 9 + (col.tagli[col.id] % 6)
    b = (yy + col.tagli_off[col.id][None, :]) // hb[None, :]
    v = (yy + col.tagli_off[col.id][None, :]) % hb[None, :]
    # un blocco intero o niente: la media della distanza nel blocco
    chiave = b * 4096 + col.id[None, :]
    lab = np.unique(chiave, return_inverse=True)[1].reshape(m.shape)
    media = ndimage.mean((dd < r).astype(float), lab, np.arange(lab.max() + 1))
    o = m & ((media[lab] > 0.5) | (dd < 4))
    if solo is not None:
        o &= solo
    tono = ((lab * 7919) % 5 < 2).astype(int) + 2
    idx = np.where((v == 0) | (col.u[None, :] == 0), 4, tono)
    idx = np.where((v == hb[None, :] - 1) | (col.u[None, :] == col.l[None, :] - 1), 1, idx)
    M[o] = CARB[idx][o]
    su = o & ~np.roll(o, 1, 0) & np.roll(m, 1, 0)        # la sabbia che finisce contro i blocchi, e la loro ombra
    M[ndimage.binary_dilation(o, iterations=2) & m & ~o] *= 0.72
    q = rumore(seme + 5, H, W, 30)
    cr = o & ((v == 0) | (col.u[None, :] == 0)) & (q > 0.74)
    M[cr] = BRACE[1]
    return o


def pulisci(idx, giri=1):
    """via i pixel soli: prende il tono dei quattro vicini quando e' diverso da tutti"""
    for _ in range(giri):
        n = np.stack([np.roll(idx, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))])
        solo = (n != idx).sum(0) >= 4
        idx = np.where(solo, np.sort(n, 0)[1], idx)
    return idx


def sabbia(H, W, seme, calma=None):
    """le dune: il pendio a tre toni con la cresta netta, e le onde del vento che seguono la duna, si assottigliano e
    si spengono (niente tessere)"""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g1, g2, g3 = rumore(seme, H, W, 210, 130), rumore(seme + 1, H, W, 90, 60), rumore(seme + 2, H, W, 420, 260)
    piega = (g1 - 0.5) * 118 + (g2 - 0.5) * 20 + (g3 - 0.5) * 130
    # le dune grandi: un dente di sega largo, la cresta chiara, sottovento l'ombra che si apre e sfuma
    D = (yy * 0.82 + xx * 0.34 + (g3 - 0.5) * 420 + (g1 - 0.5) * 90) / 235.0
    f = D - np.floor(D)
    forza = np.clip((rumore(seme + 3, H, W, 170, 120) - 0.42) * 3.2, 0, 1)
    idx = np.full((H, W), 3)
    idx[(f < 0.30 * forza)] = 1
    idx[(f > 1 - 0.10 * forza) & (forza > 0.12)] = 4
    # le onde: una riga chiara e la sua ombra sotto, spezzate da un rumore allungato
    fase = (yy + piega) / 11.5
    s = fase - np.floor(fase)
    lun = rumore(seme + 4, H, W, 74, 13)
    amp = np.clip((rumore(seme + 6, H, W, 200, 140) - 0.30) * 2.6, 0, 1)
    gy, gx = np.gradient(ndimage.gaussian_filter(fase, 3))         # dove le onde si stringono troppo si spengono
    amp = amp * np.clip((0.140 - np.hypot(gx, gy)) / 0.035, 0, 1)
    if calma is not None:
        amp = amp * calma
    in_ombra = idx == 1
    lc = 0.30 * amp * np.clip((lun - 0.28) * 3.2, 0, 1.2); ls = 0.42 * amp * np.clip((lun - 0.22) * 2.6, 0, 1)
    chiara = (s < lc) & (lc > 0.15)                       # sotto i due pixel la riga si spezzerebbe in puntini
    scura = (s > 0.52) & (s < 0.52 + ls) & (ls > 0.17)
    idx = np.where(scura, np.where(in_ombra, 0, 2), idx)
    idx = np.where(chiara, np.where(in_ombra, 2, 4), idx)
    idx = pulisci(idx, 2)
    return SABBIA[idx]


def celle(seme, H, W, passo, sch=0.7):
    """zolle: i bordi delle celle attorno a punti sparsi; (larghezza del bordo in pixel dal confine, etichette)"""
    r = np.random.default_rng(seme)
    ny, nx = int(H / (passo * sch)) + 3, W // passo + 3
    py = ((np.arange(ny)[:, None] + r.random((ny, nx)) * 0.86) * passo * sch - passo).ravel()
    px = ((np.arange(nx)[None, :] + r.random((ny, nx)) * 0.86) * passo - passo).ravel()
    from scipy.spatial import cKDTree
    yy, xx = np.mgrid[0:H, 0:W]
    w = (rumore(seme + 9, H, W, 26) - 0.5) * passo * 0.35
    d, i = cKDTree(np.c_[px, py / sch]).query(np.c_[(xx + w).ravel(), ((yy + w) / sch).ravel()], k=2, workers=4)
    return (d[:, 1] - d[:, 0]).reshape(H, W), i[:, 0].reshape(H, W)


def carbone(H, W, seme):
    """la crosta di carbone: zolle a tre toni, la luce sul bordo in alto a sinistra, le fughe con la brace"""
    d, l = celle(seme, H, W, 38)
    idx = 1 + (l * 7919 % 7 < 3).astype(int)
    c = CARB[idx].copy()
    fuga = d < 2.6
    sotto_ = np.roll(np.roll(fuga, 1, 0), 1, 1) & ~fuga
    c[sotto_] = CARB[3]
    c[fuga] = CARB[0]
    q = rumore(seme + 3, H, W, 70)
    c[fuga & (q > 0.52)] = BRACE[0]; c[(d < 1.6) & (q > 0.6)] = BRACE[1]; c[(d < 1.2) & (q > 0.74)] = BRACE[2]
    return c


def abisso(H, W, seme):
    """il vuoto che arde: lontanissima sotto, la crosta con le vene accese che affiora dal buio e si spegne prima del
    bordo della mappa (tutto sfumato, il bordo e' FONDO puro)"""
    M = np.ones((H, W, 3)) * np.array(FONDO, float)
    d, l = celle(seme + 50, H, W, 74)
    q = np.clip((rumore(seme + 51, H, W, 240) - 0.44) * 2.4, 0, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    b = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)) / 150.0
    b = np.clip(b, 0, 1); b = b * b * (3 - 2 * b)
    q = q * b
    vena = np.where(d < 2.2, 0.95, np.where(d < 4.6, 0.5, 0)) + np.clip(1 - d / 26.0, 0, 1) ** 2 * 0.24
    M += (np.array([150, 46, 22]) * (vena * q)[..., None]) + np.array([20, 5, 4]) * q[..., None]
    return M


def ombra(M, m, dx, dy, k, solo=None):
    """l'ombra portata: la sagoma spostata in basso a destra, un tono netto"""
    s = np.zeros_like(m)
    for i in range(1, max(dx, dy) + 1, 2):
        s |= np.roll(np.roll(m, i * dy // max(dx, dy), 0), i * dx // max(dx, dy), 1)
    s &= ~m
    if solo is not None:
        s &= solo
    M[s] *= k


def ombra_pezzo(M, a, x, y, terra, k=0.66):
    """l'ombra di un oggetto: la sua sagoma schiacciata e coricata verso destra"""
    h, w = a.shape
    H, W = terra.shape
    for i in range(h):                                   # i: righe dal piede in su
        riga = a[h - 1 - i]
        yy = y - int(i * 0.30); off = int(i * 0.62)
        if i and int((i - 1) * 0.30) == int(i * 0.30):
            continue
        for g in (0,):
            if 0 <= yy < H:
                xs = np.nonzero(riga)[0] + x - w // 2 + off
                xs = xs[(xs >= 0) & (xs < W)]
                xs = xs[terra[yy, xs]]
                M[yy, xs] *= k


def incolla(M, t, x0, y0, solo=None, forza=None):
    H, W = M.shape[:2]
    h, w = t.shape[:2]
    a0, b0, a1, b1 = max(0, y0), max(0, x0), min(H, y0 + h), min(W, x0 + w)
    if a1 <= a0 or b1 <= b0:
        return
    q = t[a0 - y0:a1 - y0, b0 - x0:b1 - x0]
    al = (q[..., 3:4] / 255.0) if q.shape[2] == 4 else np.ones(q.shape[:2] + (1,))
    if forza is not None:
        al = al * forza[a0 - y0:a1 - y0, b0 - x0:b1 - x0, None]
    if solo is not None:
        al = al * solo[a0:a1, b0:b1, None]
    M[a0:a1, b0:b1] = M[a0:a1, b0:b1] * (1 - al) + q[..., :3] * al


LEGNO = np.array([(52, 30, 26), (84, 50, 38), (106, 64, 46), (128, 80, 56), (156, 102, 70)], float)


def ponte(M, r, seme, verticale):
    """un ponte di assi: di traverso al passo, storte e consumate, le travi ai lati, sotto il buio"""
    x0, y0, x1, y1 = r
    g = np.random.default_rng(seme)
    H, W = M.shape[:2]
    L, A = (y1 - y0, x1 - x0) if verticale else (x1 - x0, y1 - y0)
    t = np.zeros((L, A + 12, 4))
    p = 0
    while p < L:
        s = int(g.integers(7, 12)); e = min(L, p + s)
        a, b = int(g.integers(0, 6)), A + 12 - int(g.integers(0, 6))
        k = int(g.integers(1, 4))
        t[p:e, a:b, :3] = LEGNO[k]; t[p:e, a:b, 3] = 255
        t[p, a:b, :3] = LEGNO[min(4, k + 1)]; t[e - 1, a:b, :3] = LEGNO[0]
        for c in (a + 5, b - 7):
            t[min(L - 1, p + 3), c:c + 2, :3] = LEGNO[0]
        if g.random() < 0.3 and s > 7 and p + 4 < L:
            v = int(g.integers(a + 10, b - 18)); t[p + 4, v:v + int(g.integers(6, 14)), :3] = LEGNO[k - 1]
        p = e
    if verticale:
        incolla(M, t, x0 - 6, y0)
    else:
        q = t.transpose(1, 0, 2)
        for i in range(12):                              # il fianco davanti, che si perde nel buio
            yy = y1 + 6 + i
            if yy < H:
                a = (1 - i / 12.0) * 0.8
                M[yy, x0:x1] = M[yy, x0:x1] * (1 - a) + LEGNO[0] * a
        incolla(M, q, x0, y0 - 6)


def scala(M, x0, x1, y0, y1):
    """gradini di basalto col filo d'ottone, fra due cosciali"""
    n = max(3, round((y1 - y0) / 8)); hs = (y1 - y0) / n
    for i in range(n):
        a, b = int(y0 + i * hs), int(y0 + (i + 1) * hs)
        M[a:b, x0:x1] = CARB[3] + 8
        M[a, x0:x1] = (176, 122, 76)
        M[b - 3:b, x0:x1] = CARB[1]
    for x in (x0 - 7, x1):
        M[y0 - 4:y1 + 2, x:x + 7] = CARB[2]; M[y0 - 4:y1 + 2, x:x + 2] = CARB[4]
        M[y0 - 4:y0 - 2, x:x + 7] = CARB[4]; M[y0 - 4:y1 + 2, x + 6] = CARB[0]; M[y1 - 1:y1 + 2, x:x + 7] = CARB[0]


def lastre(H, W, seme, toni, lw=54, lh=34, rotte=0.12):
    """un lastricato: file sfalsate di pietre di larghezza diversa, quattro toni vicini, il filo di luce, la fuga, le
    scheggiature"""
    r = np.random.default_rng(seme)
    T = np.array(toni, float)                           # fuga, scuro, medio, chiaro, filo
    c = np.zeros((H, W, 3)); c[:] = T[0]
    y = -int(r.integers(0, lh))
    while y < H:
        h = lh + int(r.integers(-4, 5)); x = -int(r.integers(0, lw))
        while x < W:
            w = int(lw * r.choice([0.7, 1, 1, 1.4])); k = int(r.choice([1, 2, 2, 2, 3]))
            a, b, d, e = max(0, y), min(H, y + h - 2), max(0, x), min(W, x + w - 2)
            if b > a and e > d:
                c[a:b, d:e] = T[k]
                if y >= 0: c[a, d:e] = T[4] if k > 1 else T[3]
                if x >= 0: c[a:b, d] = T[min(4, k + 1)]
                c[b - 1, d:e] = T[k - 1]
                if r.random() < rotte and w > 30:        # una crepa a zigzag
                    px, py = d + int(r.integers(8, max(9, e - d - 8))), a
                    while py < b:
                        c[py, min(W - 1, px):min(W, px + 2)] = T[0]; py += 1
                        px = int(np.clip(px + r.integers(-1, 2), d + 1, e - 2))
                if r.random() < rotte * 1.5:             # l'angolo scheggiato
                    n = int(r.integers(4, 9))
                    for i in range(n):
                        if b - 1 - i >= a: c[b - 1 - i, max(d, e - (n - i)):e] = T[0]
            x += w
        y += h
    return c


def tavole(H, W, seme, toni, lh=13):
    """assi lunghe per terra: teste sfalsate, venature corte, chiodi"""
    r = np.random.default_rng(seme); T = np.array(toni, float)
    c = np.zeros((H, W, 3)); y = 0
    while y < H:
        x = -int(r.integers(0, 150))
        while x < W:
            w = int(r.integers(90, 210)); k = int(r.choice([1, 2, 2, 3])); d, e = max(0, x), min(W, x + w)
            if e > d:
                c[y:y + lh, d:e] = T[k]; c[y, d:e] = T[min(4, k + 1)]; c[min(H - 1, y + lh - 1), d:e] = T[0]
                c[y:y + lh, e - 1] = T[0]
                for _ in range(int(w / 45)):
                    vx, vy = int(r.integers(d, e)), y + int(r.integers(3, lh - 3))
                    if vy < H: c[vy, vx:min(e - 2, vx + int(r.integers(8, 26)))] = T[k - 1]
                for nx in (d + 4, e - 6):
                    if y + 6 < H and d < nx < e: c[y + 5:y + 7, nx:nx + 2] = T[0]
            x += w
        y += lh
    return c


def tessere(H, W, nomi, forza=1.0, tinta=None, x0=0, y0=0):
    """un pavimento dalle tessere di Bru (solo dove il motivo serve: tappeti, medaglioni, la scacchiera), col
    contrasto abbassato"""
    c = np.zeros((H, W, 3)); n = len(nomi)
    for j in range(-(-H // 60)):
        for i in range(-(-W // 60)):
            t = pz(nomi[(i + j) % n])[:60, :60, :3]
            q = c[j * 60:j * 60 + 60, i * 60:i * 60 + 60]; q[:] = t[:q.shape[0], :q.shape[1]]
    m = c.reshape(-1, 3).mean(0) if tinta is None else np.array(tinta, float)
    return m + (c - m) * forza


def striscia(nome, W):
    """la parete del foglio ripetuta dalla sua cucitura migliore"""
    p, mg = {'muro_spine': (102, 55), 'muro_cuoio': (251, 40), 'muro_tende': (341, 40)}[nome]
    t = pz(nome); q = t.astype(int)
    d = [np.abs(q[:, c] - q[:, c + p]).sum() for c in range(mg, t.shape[1] - mg - p)]
    c = mg + int(np.argmin(d))
    return np.concatenate([t[:, c:c + p]] * (W // p + 2), 1)[:, :W]


def pareti(M, pav, nome, alta=150):
    """le pareti di fondo seguono la pianta: ogni colonna sta in piedi sul bordo in alto del pavimento; i tratti
    obliqui piu' scuri"""
    H, W = pav.shape
    s = striscia(nome, W); hs = s.shape[0]
    inizio = pav & ~np.vstack([np.zeros((1, W), bool), pav[:-1]])
    muro = np.zeros((H, W), bool)
    for y in np.nonzero(inizio.any(1))[0]:
        for x in np.nonzero(inizio[y])[0]:
            if y < 4:
                continue
            v = [inizio[max(0, y - 40):y + 41, min(W - 1, max(0, x + d))] for d in (-16, 16)]
            m0 = min(y, 40)
            a, b = (int(q.argmax()) - m0 if q.any() else 0 for q in v)
            pend = float(np.clip((b - a) / 32.0, -1.2, 1.2))        # verso destra in ombra, verso sinistra mezza luce
            k = 1 - (0.22 * -pend if pend < 0 else 0.36 * pend)
            y0 = y - hs
            col = s[:, x]
            for i in range(max(0, -y0), hs):
                yy = y0 + i
                if col[i, 3] and not pav[yy, x]:
                    M[yy, x] = col[i, :3] * k; muro[yy, x] = True
    return muro


def cornice(M, dentro, muro):
    """il bordo dei muri visto dall'alto, come nella base: un filo d'ottone e il velluto scuro, poi il vuoto"""
    fuori = ~(dentro | muro)
    d = ndimage.distance_transform_edt(~dentro)
    H, W = dentro.shape
    r = np.zeros((H, W, 3))
    for a, b, c in ((0, 2, (44, 16, 18)), (2, 4, (198, 146, 78)), (4, 11, (104, 28, 30)), (11, 12, (138, 44, 40)),
                    (12, 14, (150, 104, 56)), (14, 17, (34, 14, 17))):
        r[(d > a) & (d <= b)] = c
    m = fuori & (d <= 17)
    M[m] = r[m]
    return m


def insabbia(nome):
    """la cenere grigia ai piedi degli oggetti dei fogli prende i toni della sabbia"""
    t = pz(nome).astype(int)
    h = t.shape[0]
    c = t[..., :3]; sat = c.max(2) - c.min(2); lum = c.mean(2)
    g = (t[..., 3] > 0) & (sat < 22) & (lum > 70) & (lum < 165)
    g[:int(h * 0.72)] = False
    lab, n = ndimage.label(g, np.ones((3, 3)))
    base = set(lab[int(h * 0.86):].ravel()) - {0}
    g = np.isin(lab, [k for k in base if (lab == k).sum() > 24])
    k = np.clip(((lum - 74) / 16).astype(int), 0, 4)
    out = pz(nome).copy(); out[g, :3] = SABBIA[k][g]
    return out
