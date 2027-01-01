"""Sotto la grande casa: il cammino verso l'altare (1 gennaio 2027; Bru: "fai anche il cammino verso la stanza molto creepy
surreale e geometricamente strano").

    /usr/bin/python3 -I strumenti/livelli/casa_tunnel.py [cartella_prove]      (15 s, dai pezzi della casa)

Un corridoio della casa arrotolato a chiocciola nel buio: si cammina sempre avanti e le pareti girano attorno, di lato, a testa in
giu', fino alla porta accesa che sta in piedi da sola nel mezzo. Il corridoio dritto si compone coi pezzi dei disegni di Bru (le
pareti di casa_stanze.parete, i pavimenti dei fogli) in otto tratti cuciti col filo rosso: la casa com'era; i primi ritratti
cuciti; la parete a testa in giu'; la parete al posto del pavimento e il pavimento al posto della parete; solo porte; solo finestre;
la stessa ragazzina; la scacchiera. Poi si arrotola a pixel interi (deforma.py): la scala e' giusta dove la parete tocca il
pavimento. Dietro i vetri qualcuno guarda nella casa delle bambole: gli occhi (`occhi` nel json) si aprono quando Lei passa."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_altare as al          # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import casa_stanze as st          # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_tunnel'
W = H = 1830
CX, CY = 915, 925
R0 = 892.0
GIRI = 1.42                                       # quanti giri fa il corridoio prima di aprirsi nel mezzo
ALTA = 205
LARGO = 140                                       # il telo del pavimento


def orlo(g):   return R0 - 350.0 * g + 20.0 * g * g
def muro(g):   return 190.0 - 21.4 * g
def terra(g):  return 130.0 - 18.6 * g


def lunghezza():
    """quanto si e' camminato dopo g giri, misurato dove la parete tocca il pavimento"""
    g = np.linspace(0, GIRI + 1.2, 6000)
    r = orlo(g) - muro(g)
    s = np.concatenate([[0], np.cumsum(2 * np.pi * (r[1:] + r[:-1]) / 2 * np.diff(g))])
    return g, s


G_T, S_T = lunghezza()
LUNGO = int(np.interp(GIRI, G_T, S_T))


def righe_muro(w):
    """le righe della parete che si vedono quando e' alta w: si accorciano i pannelli, poi la carta sopra le finestre"""
    via = ALTA - w
    a = min(via, 38)
    return np.delete(np.arange(ALTA), np.concatenate([np.arange(150, 150 + a), np.arange(26, 26 + via - a)]))


def dove(xx, yy):
    """(tipo, s, riga) di ogni pixel: 1 la parete, 2 il pavimento, 3 il mezzo; s quanto lontano dall'inizio, riga del telo"""
    dx, dy = xx - CX, yy - CY
    r, a = np.hypot(dx, dy), ((np.arctan2(dy, dx) + np.pi / 2) % (2 * np.pi)) / (2 * np.pi)
    tipo = np.zeros(xx.shape, np.uint8); s = np.zeros(xx.shape); riga = np.zeros(xx.shape); gg = np.zeros(xx.shape)
    tab = {w: righe_muro(w) for w in range(150, 192)}
    for n in range(3):
        g = a + n
        v = orlo(g) - r
        q = (g < GIRI) & (v >= 0) & (v < muro(g) + terra(g)) & (tipo == 0)
        ss = np.interp(g, G_T, S_T)
        wi = np.floor(muro(g)).astype(int)
        m = q & (v < wi)
        vi = np.floor(v[m]).astype(int)
        rr = np.zeros(vi.shape)
        wm = wi[m]
        for w in np.unique(wm):
            k = wm == w
            rr[k] = tab[w][np.minimum(vi[k], w - 1)]
        tipo[m] = 1; s[m] = ss[m]; riga[m] = rr + (v[m] - vi); gg[m] = g[m]
        m = q & (v >= wi)
        tipo[m] = 2; s[m] = ss[m]; riga[m] = v[m] - wi[m]; gg[m] = g[m]
    # il mezzo: il pavimento si chiude a chiocciola
    for n in (1, 2):
        g = a + n
        k = np.clip((g - GIRI) / 1.0, 0, 1)
        ra = (orlo(GIRI) - muro(GIRI)) * (1 - k) + (orlo(GIRI + 1) + 14) * k
        m = (g >= GIRI) & (g < GIRI + 1) & (r < ra) & (tipo == 0)
        tipo[m] = 3; gg[m] = g[m]
    return tipo, s, riga, gg, r


# ------------------------------------------------------------------------------------------------------- i teli dritti
F, V, O, P = 'finestra_viola', 'porta_arco', 'pendolo', 'porta_doppia'
C = 'cucito:'
# ogni tratto: lungo, la carta (o 'pavimento:...'), capovolta, le cose alla parete (nome, x, riga; None = coi piedi per terra), il pavimento
TRATTI = [
    (560, 'carta_cella', False, [(F, 104, 34), ('ritratto_fanciulla', 214, 28), (O, 300, None), (F, 404, 34), ('ritratto_famiglia', 504, 28)], 'parquet'),
    (520, 'carta_damasco', False, [('ritratto_vecchia', 70, 28), (F, 176, 34), (C + 'signore', 280, 28), ('mini:' + V, 352, None), (F, 440, 34)], 'lastre'),
    (560, 'carta_vecchia', True, [(F, 90, 34), (C + 'famiglia', 190, 28), (V, 290, None), (O, 372, None), (F, 462, 34)], 'caselle'),
    (560, 'pavimento:parquet', False, [('sedia_fondo_1', 70, 62), ('tappeto_vecchia', 245, 48), ('sedia_spalle_1', 200, 96), ('sedia_fondo_2', 300, 52), ('baule', 450, 110),
                                       ('sedia_dondolo', 505, 48)], 'muro:carta_cella'),
    (520, 'carta_damasco', False, [(V, 48, 30), ('mini:' + V, 110, 58), (V, 170, None), (P, 250, 34), (V, 330, 38), ('mini:' + V, 388, None), (V, 438, None), ('mini:' + V, 490, 42)], 'tappeto'),
    (500, 'carta_cella', False, [(F, 50, 34), (F, 130, 34), (F, 210, 34), (F, 290, 34), (F, 370, 34), (F, 450, 34)], 'parquet_rotto'),
    (540, 'carta_vecchia', False, [('ritratto_fanciulla', 46, 28), (C + 'fanciulla', 118, 28), (C + 'fanciulla', 190, 28), ('pezzi/casa/sotto/foto', 262, 28), (F, 350, 34),
                                   ('pezzi/casa/sotto/foto', 430, 28), ('pezzi/casa/sotto/foto', 500, 28)], 'lastre'),
    (700, 'carta_damasco', False, [(F, 90, 34), (C + 'vecchia', 200, 28), (F, 300, 34), (C + 'famiglia', 400, 28), (F, 500, 34)], 'caselle')]


def mini(a):
    """un pezzo grande la meta': ogni quadretto 2x2 prende il suo pixel piu' scuro o il piu' comune (le righe restano)"""
    h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
    q = a[:h, :w].reshape(h // 2, 2, w // 2, 2, 4).transpose(0, 2, 1, 3, 4).reshape(h // 2, w // 2, 4, 4)
    l = q[..., :3].astype(float) @ sp.LUCE + (q[..., 3] < 128) * 999
    k = np.argsort(l, -1)[..., 1]
    o = np.take_along_axis(q, k[..., None, None], 2)[:, :, 0]
    o[..., 3] = ((q[..., 3] > 127).sum(-1) >= 2) * 255
    return o


def cosa(nome):
    return mini(so.pezzo(nome[5:])) if nome.startswith('mini:') else so.pezzo(nome)


def piastrelle(el, che, larga, alta, rng):
    """un pavimento dritto"""
    if che.startswith('caselle'):
        M = al.scacchiera(larga // 30 + 2, alta // 30 + 2, rng)[:alta, :larga]
        q = M.astype(float)
        return np.clip(np.where((q @ sp.LUCE > 110)[..., None], q * [0.80, 0.77, 0.74], q * [1.0, 0.94, 1.06]), 0, 255).astype(np.uint8)
    if che == 'tappeto':
        t = so.pezzo('tappeto_vecchia')[30:110, 40:250, :3]
        T = np.concatenate([np.concatenate([t, t[:, ::-1]], 1), np.concatenate([t[::-1], t[::-1, ::-1]], 1)])
        return np.tile(T, (alta // 160 + 1, larga // 420 + 1, 1))[:alta, :larga].copy()
    rotto = che.endswith('_rotto'); che = che.split('_')[0]
    lato, passo = (36, 36) if che == 'parquet' else (38, el[che]['passo'])
    sani = [0, 1, 2, 4, 5, 8, 14, 15] if che == 'parquet' else list(range(14))
    s = np.asarray(Image.open(os.path.join(ART, ci.CART, che + '.png')).convert('RGB'))
    tutti = [k for k in range(s.shape[1] // lato) if k not in sani] or sani
    M = np.zeros((alta + passo, larga + passo, 3), np.uint8); M[:] = (62, 54, 48)
    for y in range(0, alta, passo):
        for x in range(0, larga, passo):
            k = tutti[int(rng.integers(len(tutti)))] if rng.random() < (0.5 if rotto else 0.06) else sani[int(rng.integers(len(sani)))]
            M[y:y + lato, x:x + lato] = s[:, k * lato:(k + 1) * lato][:alta + passo - y, :larga + passo - x]
    if che == 'lastre':                                              # il marmo un poco piu' spento della scacchiera
        M = np.clip(M * np.array([0.78, 0.77, 0.78]), 0, 255).astype(np.uint8)
    return M[:alta, :larga]


def teli(el):
    """la parete e il pavimento dritti, tutti i tratti in fila, e dove sono le finestre: [(tipo, s, riga, capovolta)]"""
    rng = np.random.default_rng(12)
    lung = sum(t[0] for t in TRATTI)
    assert lung >= LUNGO + 20, (lung, LUNGO)
    P_, T_ = np.zeros((ALTA, lung, 3), np.uint8), np.zeros((LARGO, lung, 3), np.uint8)
    finestre, x = [], 0
    for i, (larga, carta, su, cose, pav) in enumerate(TRATTI):
        if carta.startswith('pavimento:'):
            M = piastrelle(el, carta[10:], larga, ALTA, rng)
            M = (M * 0.92).astype(np.uint8)
            M[:3] = (34, 24, 20); M[-3:] = (34, 24, 20)
        else:
            M = np.zeros((ALTA, larga, 3), np.uint8)
            st.parete(M, {'W': larga, 'muro': ALTA, 'lato': 20, 'carta': carta, 'strappi': 2 + i // 2}, el, np.random.default_rng(70 + i))
        for nome, cx, y in cose:
            t = cosa(nome); y = ALTA - 3 - t.shape[0] if y is None else y
            ci._metti(M, t, cx - t.shape[1] // 2, y)
            if nome == F:
                finestre.append((1, x + cx - 35, ALTA - 100 - y if su else y, su))
        P_[:, x:x + larga] = M[::-1] if su else M
        if pav.startswith('muro:'):
            Q = np.zeros((ALTA, larga, 3), np.uint8)
            st.parete(Q, {'W': larga, 'muro': ALTA, 'lato': 20, 'carta': pav[5:], 'strappi': 2}, el, np.random.default_rng(90 + i))
            for nome, cx in ((C + 'fanciulla', 60), (F, 165), (C + 'signore', 270), (F, 385), ('ritratto_famiglia', 490)):
                t = so.pezzo(nome); ci._metti(Q, t, cx - t.shape[1] // 2, 27)
                if nome == F: finestre.append((2, x + cx - 35, 27 - 8, False))
            T_[:, x:x + larga] = Q[8:8 + LARGO]
        else:
            T_[:, x:x + larga] = piastrelle(el, pav, larga, LARGO, rng)
        x += larga
    # la passatoia della casa, che si interrompe
    c = so.corsia(el, 760); mez = 62
    T_[mez - 37:mez + 37, 0:760] = np.rot90(c, 1)[:, :760]
    fine = 748 + np.round(8 * np.sin(np.arange(74) / 5.0) + rng.integers(-5, 6, 74)).astype(int)
    R = np.random.default_rng(12); resto = piastrelle(el, 'lastre', 520, LARGO, R)
    for k in range(74):
        T_[mez - 37 + k, fine[k]:760] = resto[mez - 37 + k, fine[k] - 560:200]
    # le cuciture fra un tratto e l'altro
    x = 0
    for larga, *_ in TRATTI[:-1]:
        x += larga
        for M, alto in ((P_, ALTA), (T_, LARGO)):
            M[:, x - 2:x + 2] = (9, 6, 9)
            so.cucitura_dritta(M, x, 2, alto, rng)
    return P_, T_, finestre


# ------------------------------------------------------------------------------------------------------- gli occhi
def vetri(w):
    """i vetri di finestra_viola: dentro le tende, senza i listelli"""
    r, g, b = (w[..., k].astype(int) for k in range(3))
    yy, xx = np.mgrid[0:w.shape[0], 0:w.shape[1]]
    m = (w[..., 3] > 127) & (yy >= 19) & (yy <= 84) & (xx >= 14) & (xx <= 56) & ~((r - g > 9) & (r > 30))
    for a0, a1 in ((34, 37),):
        m &= ~((xx >= a0) & (xx <= a1) & (yy >= 19))
    for a0, a1 in ((35, 36), (52, 54), (67, 69)):
        m &= ~((yy >= a0) & (yy <= a1))
    lb_n, lb = cv2.connectedComponents(m.astype(np.uint8), connectivity=4)
    for k in range(1, lb_n):
        if (lb == k).sum() < 24: m &= lb != k
    return m


PELLE = [(34, 24, 32), (52, 37, 46), (76, 54, 62)]                 # le palpebre
BIANCO = [(98, 92, 104), (146, 139, 146), (190, 184, 180)]
IRIDE = [(30, 8, 14), (92, 20, 30), (150, 40, 44), (202, 86, 70)]
STADI = 6                                                          # buio, fessura, mezzo, aperto: guarda a sinistra, dritto, a destra


def occhio(apre, guarda):
    """la finestra 70x100 con l'occhio dietro: 'apre' 0-1, 'guarda' di quanti pixel e' spostata l'iride. Tinte piatte."""
    yy, xx = np.mgrid[0:100, 0:70].astype(float)
    cx, cy = 35.5, 54.0
    o = np.zeros((100, 70, 3), np.uint8)
    # le palpebre: due archi che si aprono; sopra piu' scuro (la piega)
    su = cy - 27 * apre * np.sqrt(np.clip(1 - ((xx - cx) / 27.0) ** 2, 0, 1)) + 1
    giu = cy + 21 * apre * np.sqrt(np.clip(1 - ((xx - cx) / 27.0) ** 2, 0, 1)) - 1
    o[:] = PELLE[1]
    o[yy < su - 7 - 6 * apre] = PELLE[0]
    o[(yy >= su - 4) & (yy < su)] = PELLE[2]; o[(yy > giu) & (yy <= giu + 3)] = PELLE[2]; o[yy > giu + 15] = PELLE[0]
    dentro = (yy >= su) & (yy <= giu) & (apre > 0.02)
    o[dentro] = BIANCO[2]
    o[dentro & (np.hypot((xx - cx) / 1.15, yy - cy) > 17)] = BIANCO[1]
    o[dentro & (yy < su + 4)] = BIANCO[0]
    for a0, l, storto in ((0.35, 9, 0.5), (2.5, 10, -0.6), (3.5, 8, 0.4), (5.8, 9, -0.4), (0.0, 7, 0.9), (3.1, 8, -0.8)):           # le vene
        for k in range(l):
            q = 24 - k
            x, y = int(round(cx + 1.1 * q * np.cos(a0) + storto * k * 0.5)), int(round(cy + q * np.sin(a0) * 0.9 + storto * ((k // 3) % 2)))
            if 0 <= x < 70 and 0 <= y < 100 and dentro[y, x]: o[y, x] = (150, 74, 78)
    d = np.hypot(xx - cx - guarda, (yy - cy) / 1.04)
    o[dentro & (d < 13.2)] = IRIDE[0]
    o[dentro & (d < 11.8)] = IRIDE[1]
    a = np.arctan2(yy - cy, xx - cx - guarda)
    o[dentro & (d < 11.2) & (d > 6) & ((np.floor((a + np.pi) / (2 * np.pi) * 22) % 2) == 0)] = IRIDE[2]
    o[dentro & (d < 8.4) & (d > 6.2)] = IRIDE[3]
    o[dentro & (d < 6.2)] = (7, 4, 8)
    o[dentro & (np.abs(xx - cx - guarda + 5) < 2) & (np.abs(yy - cy + 6) < 2)] = (232, 230, 226)
    o[dentro & (yy < su + 2)] = (16, 10, 16)                                                  # l'ombra delle ciglia
    o[(yy >= su - 1) & (yy < su + 1) & (np.abs(xx - cx) < 27)] = (16, 10, 16)
    return o


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(8)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    tipo, s, riga, gg, r = dove(xx + 0.5, yy + 0.5)
    P_, T_, finestre = teli(el)
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    # l'inizio e la fine non sono tagliati dritti: uno strappo
    strappo = np.interp(riga + np.where(tipo == 2, 205, 0), np.arange(0, 360, 9), np.random.default_rng(4).uniform(0, 17, 40))
    fine = np.interp(riga + np.where(tipo == 2, 205, 0), np.arange(0, 360, 9), np.random.default_rng(9).uniform(0, 19, 40))
    via = ((tipo == 1) | (tipo == 2)) & (s < strappo) | (tipo == 1) & (s > LUNGO - fine)
    orlo_str = (((tipo == 1) | (tipo == 2)) & (s < strappo + 2.2) | (tipo == 1) & (s > LUNGO - fine - 2.2)) & ~via
    tipo[via] = 0
    m = tipo == 1; M[m] = df.campiona(df.ingrandisci(P_), s[m], riga[m])
    m = tipo == 2; M[m] = df.campiona(df.ingrandisci(T_), s[m], riga[m])
    M[orlo_str] = (M[orlo_str] * 0.35).astype(np.uint8)
    # il mezzo: la scacchiera che gira su se stessa, come sotto l'altare
    K = df.ingrandisci(al.scacchiera(44, 44, rng))
    dx, dy = xx + 0.5 - CX, yy + 0.5 - CY
    g = np.exp(-(r / 150.0) ** 2)
    a, k = 2.6 * g + 0.5, 1 + 0.35 * g
    m = tipo == 3
    q = df.campiona(K, (660 + k * (dx * np.cos(a) - dy * np.sin(a)))[m], (660 + k * (dx * np.sin(a) + dy * np.cos(a)))[m], True).astype(float)
    M[m] = np.clip(np.where((q @ sp.LUCE > 110)[:, None], q * [0.80, 0.77, 0.74], q * [1.0, 0.94, 1.06]), 0, 255).astype(np.uint8)
    pav = (tipo == 2) | (tipo == 3)
    # dove la parete tocca il pavimento: il filo scuro, l'ombra; sull'orlo di dentro il pavimento ha uno spessore
    w_g, f_g = np.floor(muro(gg)), terra(gg)
    basso = (tipo == 1) & (orlo(gg) - r > w_g - 1)
    M[basso] = (14, 10, 12)
    for largo, v_ in ((12, 0.80), (5, 0.66)):
        m = (tipo == 2) & (riga < largo); M[m] = (M[m] * v_).astype(np.uint8)
    da = f_g - riga
    for a0, a1, c in ((0, 2, (24, 15, 13)), (2, 4, (58, 38, 27)), (4, 6, (104, 70, 46)), (6, 7, (20, 13, 12))):
        m = (tipo == 2) & (da >= a0) & (da < a1); M[m] = c
    bordo3 = cv2.distanceTransform(np.pad(((tipo == 3) | (tipo == 2)).astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    for a0, a1, c in ((0, 2, (24, 15, 13)), (2, 4, (58, 38, 27)), (4, 6, (104, 70, 46)), (6, 7, (20, 13, 12))):
        m = (tipo == 3) & (bordo3 > a0) & (bordo3 <= a1); M[m] = c
    # dove il corridoio si apre nel mezzo: cucito
    ag = 2 * np.pi * (GIRI % 1) - np.pi / 2
    ca, sa = np.cos(ag), np.sin(ag)
    r0, r1 = orlo(GIRI) - muro(GIRI) - terra(GIRI), orlo(GIRI) - muro(GIRI)
    for q_ in np.arange(r0 - 2, r1, 0.5):
        x, y = int(CX + q_ * ca), int(CY + q_ * sa)
        if pav[y, x]: M[y, x] = (9, 6, 9); M[y, x + 1] = (9, 6, 9)
    for q_ in np.arange(r0 + 8, r1 - 4, 11):
        c = np.array([CX + q_ * ca, CY + q_ * sa]); n = np.array([-sa, ca]) * 5.5
        df.punto(M, tuple(np.round(c - n).astype(int)), tuple(np.round(c + n).astype(int)))
    # il filo rosso per terra, da un capo all'altro
    t = np.linspace(0, 1, 9000)
    gf = t * GIRI
    rf = orlo(gf) - muro(gf) - terra(gf) * (0.52 + 0.20 * np.sin(t * 61) * np.sin(t * 17 + 1))
    af = 2 * np.pi * gf - np.pi / 2
    X, Y = CX + rf * np.cos(af), CY + rf * np.sin(af)
    t2 = np.linspace(0, 1, 600)
    xe, ye = X[-1], Y[-1]
    arco_x = xe + (CX - 4 - xe) * t2 + 46 * np.sin(np.pi * t2); arco_y = ye + (CY + 26 - ye) * t2 + 62 * np.sin(np.pi * t2)
    so.filo_per_terra(M, np.stack([np.concatenate([X, arco_x]), np.concatenate([Y, arco_y])], 1), pav)

    # ------------------------------------------------------------------------------------------ dove si cammina
    lontano = cv2.distanceTransform(np.pad(pav.astype(np.uint8), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
    ok = pav & (lontano > 13) & ~((tipo == 2) & (riga < 22))
    ok |= (tipo == 2) & (s < 40) & (riga > 24) & (da > 14)
    E = so.sotto_json()
    pezzi, candele = [], []

    def sul(s_, k):
        """il punto del pavimento a s_ dall'inizio, k 0 (alla parete) - 1 (all'orlo)"""
        g_ = float(np.interp(s_, S_T, G_T)); r_ = orlo(g_) - muro(g_) - terra(g_) * k; a_ = 2 * np.pi * g_ - np.pi / 2
        return CX + r_ * np.cos(a_), CY + r_ * np.sin(a_)

    def candela(nome, x, y, **q):
        p, g_ = so.gruppo_candele(E, nome, x, y, **q)
        pezzi.append(p); candele.append(g_)
        w = E[nome]['w']
        so.ellisse_chiusa(ok, x, y - 1, w / 2 + 6, 9)
    for nome, s_, k in CANDELE:
        x, y = sul(s_, k); candela(nome, x, y, accese=True)
    for f, s_, k in GIOCATTOLI:
        x, y = sul(s_, k); t_ = so.pezzo('pezzi/casa/peluche/' + f); h, w = t_.shape[:2]
        pezzi.append(['pezzi/casa/peluche/%s.png' % f, int(x), int(y), w // 2, h]); so.ellisse_chiusa(ok, x, y - 3, w / 2 + 4, 8)
    for nome, dx_, dy_ in CANDELE_MEZZO:
        candela(nome, CX + dx_, CY + dy_, accese=True)
    porta = porta_accesa()
    sp.scrivi('porta_accesa', porta)
    pezzi.append(['pezzi/casa/sotto/porta_accesa.png', CX, CY + 8, porta.shape[1] // 2, porta.shape[0]])
    ok[CY - 6:CY + 8, CX - 40:CX + 40] = False
    uscite = USCITE
    # ------------------------------------------------------------------------------------------ gli occhi
    fin = so.pezzo(F); vt = vetri(fin)
    disegni = [occhio(0.0, 0), occhio(0.25, -5), occhio(0.62, -5), occhio(1.0, -7), occhio(1.0, 0), occhio(1.0, 7)]
    occhi = []
    for i, (ti, s0, r0_, su) in enumerate(finestre):
        if s0 + 70 > LUNGO - 20: continue
        m = (tipo == ti) & (s >= s0) & (s < s0 + 70) & (riga >= r0_) & (riga < r0_ + 100)
        if m.sum() < 900: continue
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
        foglio = np.zeros((y1 - y0, (x1 - x0) * STADI, 4), np.uint8)
        for j, d in enumerate(disegni):
            base = np.zeros((100, 70, 3), np.uint8)
            base[vt] = np.maximum(d[vt], 1)
            if su: base = base[::-1]
            c = df.campiona(df.ingrandisci(base), s[ys, xs] - s0, riga[ys, xs] - r0_)
            pieno = c.any(1)
            foglio[ys[pieno] - y0, xs[pieno] - x0 + j * (x1 - x0), :3] = c[pieno]
            foglio[ys[pieno] - y0, xs[pieno] - x0 + j * (x1 - x0), 3] = 255
        nome = 'occhio_%02d' % (i + 1)
        sp.scrivi(nome, foglio)
        # il centro, e da che parte e' la sua destra
        g_ = float(np.interp(s0 + 35, S_T, G_T)); a_ = 2 * np.pi * g_ - np.pi / 2
        xc, yc = float(xs.mean()), float(ys.mean())
        occhi.append({'file': 'pezzi/casa/sotto/%s.png' % nome, 'x': int(x0), 'y': int(y0), 'w': int(x1 - x0), 'n': STADI, 'cx': round(xc), 'cy': round(yc),
                      'dx': round(-np.sin(a_), 3), 'dy': round(np.cos(a_), 3), 'r': 64 if ti == 2 else 205})
    x, y = sul(60, 0.55)
    M, ok = so.scrivi_zona(ZONA, 'Il cammino', M, ok, pezzi, uscite, (int(x), int(y)), (1, 0), prove, candele=candele, occhi=occhi)
    print('lungo', LUNGO, 'occhi', len(occhi), 'finestre', len(finestre))
    notte(M, tipo, riga, gg, r, pezzi, candele, prove)


def porta_accesa():
    """la porta che sta in piedi da sola, aperta: dentro c'e' solo luce, a tinte piatte"""
    a = so.pezzo(V).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    cx, rag = (w - 1) / 2.0, 20.5
    def arco(stretto):
        R = rag - stretto
        alto = 30 - 1
        return (np.abs(xx - cx) <= R) & (((yy >= alto) & (yy < h - 2)) | (np.hypot(xx - cx, yy - alto) <= R))
    a[arco(-2)] = (20, 13, 14, 255)
    for st_, c in ((0, (72, 92, 138)), (4, (118, 146, 190)), (9, (172, 198, 226)), (14, (226, 238, 246))):
        a[arco(st_)] = c + (255,)
    return a


def notte(M, tipo, riga, gg, r, pezzi, candele, prove):
    """buio: il pavimento si intuisce, le pareti si perdono salendo; in fondo la luce della porta"""
    from scipy.ndimage import gaussian_filter
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    su = np.where(tipo == 1, np.clip((ALTA - riga) / 205.0, 0, 1), 0)
    livello = np.where((tipo == 2) | (tipo == 3), 0.46, 0.0)
    livello = np.where(tipo == 1, 0.60 * (1 - 0.40 * su), livello)
    livello = gaussian_filter(livello, 8)
    dx, dy = xx - CX, yy - (CY + 6)
    avanti = 0.35 + 0.65 * al.liscio((dy + 50) / 90.0)                   # la luce esce dalla porta verso di noi
    luce = np.clip(1.10 * avanti / (1 + (dx * dx + (1.25 * dy) ** 2) / 104.0 ** 2) ** 1.5, 0, 1)
    luce = gaussian_filter(luce * (0.25 + 0.75 * np.clip(livello / 0.40, 0, 1)), 3)
    vano = np.zeros((H, W)); vano[CY - 66:CY + 7, CX - 21:CX + 21] = 1; vano[CY - 90:CY - 66, CX - 14:CX + 14] = 1
    luce = np.maximum(luce, gaussian_filter(vano, 1.2))
    base = so.scrivi_notte(ZONA, livello, prove, luci=[(luce, (0.74, 0.88, 1.0))])
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(CX + 30, CY + 110))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'tun_np.png'))
        o.crop((CX - 420, CY - 330, CX + 420, CY + 330)).save(os.path.join(prove, 'tun_nz.png'))


CANDELE = [('candele_02', 130, 0.90), ('candele_01', 420, 0.14), ('candele_03', 700, 0.90), ('candele_04', 985, 0.16), ('candele_02', 1230, 0.90), ('candele_05', 1480, 0.17),
           ('candele_01', 1700, 0.90), ('candele_03', 1905, 0.15), ('candele_04', 2175, 0.90), ('candele_02', 2420, 0.16), ('candele_01', 2650, 0.90), ('candele_05', 2890, 0.17),
           ('candele_02', 3120, 0.90), ('candele_04', 3330, 0.16), ('candele_03', 3560, 0.90), ('candele_02', 3800, 0.18), ('candele_05', 4010, 0.88)]
CANDELE_MEZZO = [('candele_07', -150, -30), ('candele_05', -96, 92), ('candele_04', 128, -66), ('candele_03', -70, -112), ('candele_02', 52, -128), ('candele_02', -152, 44)]
GIOCATTOLI = [('orso_blu', 560, 0.13), ('bambola_ricci', 1350, 0.12), ('coniglio', 2040, 0.88), ('bambola_marinara', 2760, 0.13), ('orsetto', 3240, 0.88), ('bambola_rossa', 3700, 0.14)]
_x, _y = CX, CY + 12
USCITE = {'inizio': {'rett': [CX - 2, int(CY - R0 + 190 + 24), CX + 32, int(CY - R0 + 190 + 118)], 'entrata': [CX + 58, None], 'verso': [1, 0]},
          'porta': {'rett': [CX - 19, CY + 8, CX + 19, CY + 24], 'entrata': [CX, CY + 48], 'verso': [0, 1]}}

if __name__ == '__main__':
    main()
