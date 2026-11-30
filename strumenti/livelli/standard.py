"""Il costruttore delle scene nello standard nuovo (dal riferimento 128 di Bru e dalle prove coi pezzi di Gemini).

Una scena si scrive come una piantina a caselle da 48 pixel: Lei e' alta una casella e mezza. Ogni riga di lettere e'
una riga di caselle (la legenda e' in LEGENDA). Il costruttore disegna:
- il prato: il verde pieno, le macchie un poco piu' scure col bordo a fili, i segni a tre toni (base scura, corpo,
  punta chiara), qualche trifoglio, sassolino e ciuffo. Sul prato calmo (',') i segni sono pochi: la terra si calma
  vicino alle cose importanti;
- il sentiero di sabbia: l'orlo scuro in alto (e' un poco incassato), i fili d'erba che ci sbordano sopra, pochi
  sassolini e graffi;
- l'acqua nuova (acqua_standard.py): scura al largo, azzurra verso la riva. I ponti di legno ci passano sopra;
- le lastre della piazza antica, mangiate dall'erba;
- le cose in piedi, ognuna col piede in fondo alla sua casella: querce, salici, cespugli, sassi, aiuole di fiori, erba
  alta. Il bosco ('#') e' fitto di alberi uno dietro l'altro, a scacchi e mai in fila, sul fondo scuro;
- la luce, una sola, da in alto a sinistra. 'aperto': sole dappertutto, e l'ombra del bosco che cade in basso a
  destra. 'bosco': ombra dappertutto, tranne le macchie di sole. Ogni cosa in piedi e' tutta al sole o tutta
  all'ombra, secondo dove ha il piede; Lei non si scurisce mai. Le ombre per terra hanno due toni: il cuore scuro e
  l'orlo piu' chiaro;
- dove si cammina, casella per casella: non nel bosco, non sulle caselle dei tronchi, dei cespugli e dei sassi, non
  nell'acqua (tranne sui ponti). Le chiome si passano da dietro.

modulo: scena(descrizione) -> Scena;  .scrivi(nome) scrive art/livelli/<nome>.png, _passi.png, _prato.png,
        _fiori.json, _pezzi.json, .json;  .anteprima() -> immagine con le cose in piedi e Lei
"""
import colorsys
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import acqua_standard as aq     # noqa: E402

REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
LIV = os.path.join(REPO, 'art', 'livelli')
LEI = os.path.join(REPO, 'strumenti', 'protagonisti', 'lei_chibi')
T = 48

# il prato (le rampe dello standard: ricolora2.py)
BASE, MEDIO, LUCE, SCURO, CONT = (124, 206, 90), (80, 170, 72), (182, 232, 120), (46, 128, 62), (30, 86, 58)
ERBA = [CONT, SCURO, MEDIO, BASE, LUCE]
SABBIA = [(108, 82, 58), (150, 122, 80), (180, 150, 98), (226, 202, 140), (246, 230, 178)]
LEGNO = [(48, 36, 48), (74, 52, 58), (104, 72, 66), (138, 96, 76), (172, 128, 90), (206, 164, 114)]
PIETRA = [(47, 41, 67), (55, 60, 82), (73, 106, 104), (124, 134, 122), (161, 162, 156), (191, 192, 186)]
FONDO_BOSCO = (20, 38, 40)

LEGENDA = {
    '.': 'prato', ',': 'prato calmo', '=': 'sentiero', '~': 'acqua', '#': 'bosco', ':': 'lastre antiche',
    'b': 'ponte (sull\'acqua)', 'T': 'quercia', 'W': 'salice', 'c': 'cespuglio', 'C': 'cespuglio grande',
    's': 'sasso', 'S': 'rocce', 'R': 'roccia alta', 'a': 'fiori arancio', 'w': 'fiori bianchi', 'r': 'fiori rosa',
    'f': 'fiori a caso', 'e': 'erba alta', '@': 'Lei (la partenza)',
    '^': 'altopiano (non ci si sale)', '|': 'parete di roccia', 'O': 'bocca della grotta (nella parete)',
    'V': 'cascatella (nella parete)', 'K': 'cespuglio fitto e scuro (nasconde qualcosa)', 'G': 'il grande albero',
    'F': 'tronco caduto', 'x': 'graffi nell\'erba (qualcosa trascinato)', 'o': 'sasso per passare l\'acqua',
}
# i pezzi: file (da art/livelli/), piede nel disegno (None: in fondo al centro), caselle dure in larghezza (0: si
# passa), dove sta la sua ombra per terra ('albero', 'basso' o None)
PEZZI = {
    'T': [('pezzi/standard/albero_grande.png', (85, 115), 1, 'albero')],
    'W': [('pezzi/standard/salice.png', None, 1, 'albero')],
    'c': [('pezzi/bru/cespuglio_tondo.png', None, 1, 'basso'), ('pezzi/bru/cespuglio_triplo.png', None, 1, 'basso')],
    'C': [('pezzi/bru/cespuglio_nuvola.png', None, 3, 'basso')],
    's': [('pezzi/bru/roccia_tonda.png', None, 1, 'basso')],
    'S': [('pezzi/bru/rocce_gruppo.png', None, 1, 'basso')],
    'R': [('pezzi/bru/roccia_alta.png', None, 1, 'basso')],
    'a': [('pezzi/standard/fiori_arancio_1.png', None, 0, None), ('pezzi/standard/fiori_arancio_2.png', None, 0, None)],
    'w': [('pezzi/standard/fiori_bianchi_1.png', None, 0, None), ('pezzi/standard/fiori_bianchi_2.png', None, 0, None)],
    'r': [('pezzi/standard/fiori_rosa_1.png', None, 0, None), ('pezzi/standard/fiori_rosa_2.png', None, 0, None)],
    'e': [('pezzi/standard/erba_alta.png', None, 0, None)],
    'K': [('pezzi/standard/cespuglio_fitto.png', None, 1, 'basso')],
    'G': [('pezzi/standard/albero_gigante.png', None, 3, 'gigante')],
    'F': [('pezzi/standard/tronco_caduto.png', None, 7, 'basso')],
}
BOSCO = [('pezzi/standard/albero_grande.png', (85, 115)), ('pezzi/standard/muro_di_bosco.png', None)]


# ---------------------------------------------------------------- piccoli attrezzi
def ombra_di(c, quanto=1.0):
    """il colore c all'ombra: la tinta gira un poco verso il blu, piu' intenso, piu' scuro"""
    h, s, v = colorsys.rgb_to_hsv(*(x / 255.0 for x in c))
    h = (h + 0.02 * quanto) % 1.0
    s = min(1.0, s * (1 + 0.3 * quanto) + 0.04 * quanto)
    v = v * (1 - 0.44 * quanto)
    return tuple(int(round(x * 255)) for x in colorsys.hsv_to_rgb(h, s, v))


def scurisci(img, v):
    """ogni pixel di img (h, w, 3) all'ombra di quanto dice v (h, w): un colore per coppia (colore, ombra)"""
    h, w = v.shape
    q = np.rint(v * 20).astype(np.int64)
    k = (img[..., 0].astype(np.int64) << 16 | img[..., 1].astype(np.int64) << 8 | img[..., 2]) * 64 + q
    u, inv = np.unique(k.ravel(), return_inverse=True)
    tab = np.zeros((len(u), 3), np.uint8)
    for i, kk in enumerate(u):
        c = ((kk // 64) >> 16 & 255, (kk // 64) >> 8 & 255, (kk // 64) & 255)
        qq = (kk % 64) / 20.0
        tab[i] = ombra_di(c, qq) if qq > 0 else c
    return tab[inv].reshape(h, w, 3)


def carica(rel):
    return np.asarray(Image.open(os.path.join(LIV, rel)).convert('RGBA')).copy()


def piede_di(rel, piede):
    if piede is not None:
        return piede
    j = os.path.join(LIV, os.path.splitext(rel)[0] + '.json')
    if os.path.exists(j):
        with open(j) as f:
            return tuple(json.load(f)['piede'])
    a = carica(rel)
    return (a.shape[1] // 2, a.shape[0] - 1)


def organica(m, seme, raggio=9, mossa=0.18):
    """una maschera a caselle fatta tonda e mossa: sfocata, poi tagliata a meta' con un poco di rumore"""
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(raggio))
    f = np.asarray(im) / 255.0
    n = aq.rumore(m.shape[0], m.shape[1], 24, seme) - 0.5
    return f + n * mossa * 2 > 0.5


def timbra(img, forma, x0, y0, colori, dove=None):
    h, w = img.shape[:2]
    for j, riga in enumerate(forma):
        for i, ch in enumerate(riga):
            if ch == '.':
                continue
            y, x = y0 + j, x0 + i
            if 0 <= y < h and 0 <= x < w and (dove is None or dove[y, x]):
                img[y, x] = colori[ch]


def bordo_di(m):
    p = np.pad(m, 1)
    return m & (~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:])


# ---------------------------------------------------------------- il prato torto (dove appare Lei)
SQ = 0.72
TORSIONE, L_TORSIONE, RISUCCHIO, L_RISUCCHIO = 3.6, 160.0, 0.9, 80.0
ONDE, L_ONDE = ((0.07, 3, 0.8), (0.04, 2, -1.1)), 110.0


def torci(m, c):
    """la maschera m presa da dove stava prima che lo spazio si torcesse attorno a c (strumenti/livelli/arrivo.py)"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dx, dy = xx - c[0], (yy - c[1]) / SQ
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    g = np.exp(-(r / L_TORSIONE) ** 2)
    w = np.exp(-(r / L_ONDE) ** 2)
    eps = w * sum(a * np.sin(k * th + f) for a, k, f in ONDE)
    rho = r * (1 + eps) * (1 + RISUCCHIO * np.exp(-(r / L_RISUCCHIO) ** 2))
    phi = th - TORSIONE * g
    sx = np.clip(np.rint(c[0] + rho * np.cos(phi)), 0, W - 1).astype(int)
    sy = np.clip(np.rint(c[1] + SQ * rho * np.sin(phi)), 0, H - 1).astype(int)
    return m[sy, sx]


# ---------------------------------------------------------------- il prato
SEGNI = [['.L..L.', 'L.M.M.', 'M.MS.M', '.MSSM.'], ['L.L', 'M.M', '.S.'], ['..L..', '.LM.L', 'M.SM.', '.SS..'],
         ['L..', 'M.L', 'SM.'], ['.L.L.L', 'L.M.M.', 'MS.SM.'], ['L.L.', 'MLM.', 'SMS.']]
TRIFOGLIO = ['.LM.', 'MSMM', '.MS.', '..S.']
SASSOLINO = ['GG.', 'gGG', '.gg']
COL_SEGNI = {'M': MEDIO, 'L': LUCE, 'S': SCURO, 'G': (191, 192, 186), 'g': (124, 134, 122)}


def macchie(H, W, rng, extra=()):
    """le macchie del prato: ovali un poco piu' scuri, col bordo a fili (ogni colonna e ogni riga finisce a un'altezza
    sua), come quelle del prato di Gemini"""
    m = np.zeros((H, W), bool)
    n = int(W * H / (T * T * 14))
    posti = [(int(rng.integers(0, W)), int(rng.integers(0, H)), 1.0) for _ in range(n)] + list(extra)
    for (cx, cy, s) in posti:
        rx = int(rng.integers(26, 48) * s); ry = int(rng.integers(11, 19) * s)
        for x in range(max(0, cx - rx - 2), min(W, cx + rx + 3)):
            t = (x - cx) / rx
            if abs(t) >= 1:
                continue
            hy = ry * np.sqrt(1 - t * t) + rng.integers(-2, 2)
            y0, y1 = int(cy - hy), int(cy + hy)
            m[max(0, y0):max(0, min(H, y1)), x] = True
    return m


def prato(H, W, rng, calmo, torsione=None):
    img = np.zeros((H, W, 3), np.uint8)
    img[:] = BASE
    extra = []
    if torsione is not None:      # attorno a dove appare Lei le macchie sono fitte: torte, diventano bracci a spirale
        cx, cy = torsione
        for k in range(10):
            a = rng.uniform(0, 2 * np.pi); r = rng.uniform(30, 170)
            extra.append((int(cx + r * np.cos(a)), int(cy + r * np.sin(a) * SQ), 1.1))
    m = macchie(H, W, rng, extra)
    if torsione is not None:
        m = torci(m, torsione)
        m = aq.soli(m) | (m & ~bordo_di(m))
    img[m] = MEDIO
    for y in range(0, H, 11):
        for x in range(0, W, 14):
            yy, xx = min(H - 1, y + 5), min(W - 1, x + 7)
            if rng.random() < (0.18 if calmo[yy, xx] else 0.55):
                timbra(img, SEGNI[int(rng.integers(len(SEGNI)))], x + int(rng.integers(0, 8)),
                       y + int(rng.integers(0, 7)), COL_SEGNI)
    for _ in range(int(W * H / (T * T * 4))):
        x, y = int(rng.integers(0, W - 4)), int(rng.integers(0, H - 4))
        if not calmo[y, x]:
            timbra(img, TRIFOGLIO, x, y, COL_SEGNI)
    for _ in range(int(W * H / (T * T * 7))):
        x, y = int(rng.integers(0, W - 3)), int(rng.integers(0, H - 3))
        if not calmo[y, x]:
            timbra(img, SASSOLINO, x, y, COL_SEGNI)
    return img


# ---------------------------------------------------------------- il sentiero
def traccia(g, H, W, seme, larga=38):
    """il sentiero dalle sue caselle: un tratto largo da un centro all'altro delle caselle vicine (anche in diagonale,
    quando non c'e' un'altra casella del sentiero a fare l'angolo), le punte tonde; ai bordi della mappa continua fuori.
    Poi sfocato e mosso un poco, perche' non sia tirato col righello"""
    R, C = g.shape
    im = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(im)
    centro = lambda i, j: (i * T + T / 2, j * T + T / 2)
    for j in range(R):
        for i in range(C):
            if not g[j, i]:
                continue
            cx, cy = centro(i, j)
            dr.ellipse([cx - larga / 2, cy - larga / 2, cx + larga / 2, cy + larga / 2], fill=255)
            for (di, dj) in ((1, 0), (0, 1), (1, 1), (-1, 1)):
                ii, jj = i + di, j + dj
                if not (0 <= ii < C and 0 <= jj < R and g[jj, ii]):
                    continue
                if di and dj and (g[j, ii] or g[jj, i]):
                    continue
                dr.line([centro(i, j), centro(ii, jj)], fill=255, width=larga)
            fuori = [(0, -1)] if j == 0 else ([(0, 1)] if j == R - 1 else [])
            fuori += [(-1, 0)] if i == 0 else ([(1, 0)] if i == C - 1 else [])
            for (di, dj) in fuori:
                dr.line([centro(i, j), centro(i + di * 2, j + dj * 2)], fill=255, width=larga)
    # sfocato tanto (gli angoli diventano curve) e mosso piano (i tratti dritti si piegano un poco)
    f = np.asarray(im.filter(ImageFilter.GaussianBlur(11))) / 255.0
    n = (aq.rumore(H, W, 36, seme) - 0.5) * 0.36 + (aq.rumore(H, W, 12, seme + 1) - 0.5) * 0.12
    return f + n > 0.46


FILI = [['S', 'M', 'L'], ['.S', 'SM', 'ML'], ['S.', 'MS', 'LM'], ['S.S', 'MSM', 'L.L']]


def sentiero(img, m, rng):
    """la sabbia dove m, l'orlo scuro dove sopra c'e' l'erba, i fili d'erba che sbordano sui lati, pochi sassolini e
    graffi"""
    H, W = m.shape
    img[m] = SABBIA[3]
    sopra1 = m & aq.sposta(~m, 1, 0)
    sopra2 = m & aq.sposta(~m, 2, 0) & ~sopra1
    sopra3 = m & aq.sposta(~m, 3, 0) & ~sopra1 & ~sopra2
    n = aq.rumore(H, W, 3, int(rng.integers(1e6))) > 0.5
    img[sopra1] = SABBIA[0]
    img[sopra2] = SABBIA[1]
    img[sopra3 & n] = SABBIA[2]
    # lungo il bordo, sul lato del prato, i fili che sbordano sulla sabbia
    fuori = ~m & (aq.sposta(m, 1, 0) | aq.sposta(m, -1, 0) | aq.sposta(m, 0, 1) | aq.sposta(m, 0, -1))
    ys, xs = np.nonzero(fuori)
    col = {'S': SCURO, 'M': MEDIO, 'L': BASE}
    for i in rng.permutation(len(ys))[:len(ys) // 3]:
        f = FILI[int(rng.integers(len(FILI)))]
        y, x = int(ys[i]), int(xs[i])
        su = y > 0 and m[y - 1, x]          # la sabbia e' sopra: i fili salgono sulla sabbia
        if su:
            timbra(img, f[::-1], x - len(f[0]) // 2, y - len(f) + 1, {'S': BASE, 'M': MEDIO, 'L': SCURO})
        else:
            timbra(img, f, x - len(f[0]) // 2, y, col)
    # pochi sassolini e graffi, mai vicino all'orlo
    dentro = m & (aq.distanza(~m, 8) > 6)
    ys, xs = np.nonzero(dentro)
    sassi = ['.ab.', 'abbc', '.cc.']
    graffio = ['..dd', 'dd..']
    cs = {'a': SABBIA[4], 'b': SABBIA[2], 'c': SABBIA[1], 'd': SABBIA[2]}
    for i in rng.permutation(len(ys))[:max(1, len(ys) // 900)]:
        timbra(img, sassi if rng.random() < 0.5 else graffio, int(xs[i]), int(ys[i]), cs, dentro)


# ---------------------------------------------------------------- le lastre antiche e il ponte
def lastre(img, m, rng):
    """la piazza antica: lastre larghe di pietra a file sfalsate, ognuna un poco diversa (piu' chiara, piu' scura,
    qualcuna rotta), la luce in alto a sinistra e le fughe scure; verso l'orlo ne mancano sempre di piu', e nelle fughe
    e nei buchi cresce l'erba"""
    H, W = m.shape
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    dist = aq.distanza(~m, 60)
    erba_fughe = np.zeros((H, W), bool)
    Lx, Ly = 34, 26
    for y0 in range(ys.min() - 2, ys.max() + 1, Ly):
        sfasa = int(rng.integers(0, Lx))
        for x0 in range(xs.min() - sfasa, xs.max() + 1, Lx):
            cy, cx = min(H - 1, y0 + Ly // 2), min(W - 1, max(0, x0 + Lx // 2))
            if not m[cy, cx]:
                continue
            orlo = 1 - min(1.0, dist[cy, cx] / 50.0)
            if rng.random() < 0.1 + 0.55 * orlo:
                continue
            tono = int(rng.choice([4, 4, 4, 3, 5]))
            rotta = rng.random() < 0.2
            for y in range(y0, y0 + Ly - 2):
                for x in range(x0, x0 + Lx - 2):
                    if 0 <= y < H and 0 <= x < W and m[y, x]:
                        u, v = (x - x0) / (Lx - 2), (y - y0) / (Ly - 2)
                        c = PIETRA[tono]
                        if v < 0.1 or u < 0.07:
                            c = PIETRA[min(5, tono + 1)]
                        elif v > 0.88 or u > 0.93:
                            c = PIETRA[tono - 1]
                        if rotta and abs((u - 0.2) - (v * 0.8)) < 0.035:
                            c = PIETRA[1]
                        img[y, x] = c
            # la fuga sotto e a destra: scura, e qua e la' l'erba
            for x in range(x0, x0 + Lx):
                for y in (y0 + Ly - 2, y0 + Ly - 1):
                    if 0 <= y < H and 0 <= x < W and m[y, x]:
                        img[y, x] = PIETRA[1] if y == y0 + Ly - 2 else PIETRA[2]
                        erba_fughe[y, x] = True
            for y in range(y0, y0 + Ly):
                for x in (x0 + Lx - 2, x0 + Lx - 1):
                    if 0 <= y < H and 0 <= x < W and m[y, x]:
                        img[y, x] = PIETRA[1] if x == x0 + Lx - 2 else PIETRA[2]
                        erba_fughe[y, x] = True
    ys, xs = np.nonzero(erba_fughe)
    for i in rng.permutation(len(ys))[:len(ys) // 40]:
        timbra(img, SEGNI[int(rng.integers(len(SEGNI)))], int(xs[i]) - 2, int(ys[i]) - 3, COL_SEGNI)


def ponte(img, m, rng, liquido=None):
    """le assi di legno di traverso, la luce in alto, i due correnti scuri ai lati; a destra, l'ombra sull'acqua"""
    H, W = m.shape
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    if liquido is not None:
        sotto = aq.sposta(m, 2, 5) & ~m & liquido
        img[sotto] = (6, 64, 114)
    for y in range(ys.min(), ys.max() + 1):
        k = (y - ys.min()) % 9
        c = LEGNO[4] if k == 0 else (LEGNO[1] if k == 8 else (LEGNO[3] if k < 5 else LEGNO[2]))
        riga = m[y]
        img[y, riga] = c
    sx = m & ~aq.sposta(m, 0, 1)
    dx = m & ~aq.sposta(m, 0, -1)
    for k in range(3):
        img[aq.sposta(sx, 0, k) & m] = LEGNO[1] if k < 2 else LEGNO[2]
        img[aq.sposta(dx, 0, -k) & m] = LEGNO[0] if k < 2 else LEGNO[1]


# ---------------------------------------------------------------- rupi, grotta, cascatella, sassi, graffi
def parete(img, g_parete, g_alto, rng):
    """la parete di roccia sotto l'altopiano, alta quante caselle di parete ci sono una sotto l'altra: fatta a facce
    dritte (ognuna chiara a sinistra, dove batte la luce, e scura a destra, con la riga scura fra l'una e l'altra), piu'
    chiara in cima e piu' scura in fondo, qualche cengia chiara di traverso; in cima l'erba dell'altopiano che sporge
    col suo contorno; i capi della parete girano (a sinistra al sole, a destra in ombra)"""
    R, C = g_parete.shape
    H, W = img.shape[:2]
    for i in range(C):
        j = 0
        while j < R:
            if not g_parete[j, i]:
                j += 1
                continue
            j0 = j
            while j < R and g_parete[j, i]:
                j += 1
            y0, y1 = j0 * T, j * T
            x0 = i * T
            alta = y1 - y0
            sx = i == 0 or not g_parete[j0:j, i - 1].any()
            dx = i == C - 1 or not g_parete[j0:j, i + 1].any()
            # le facce: larghe 9-17 pixel, tagliate a caso (ma uguali per tutta l'altezza della parete)
            bordi = [x0]
            r2 = np.random.default_rng(i * 131 + j0)
            while bordi[-1] < x0 + T:
                bordi.append(bordi[-1] + int(r2.integers(9, 18)))
            # ogni faccia ha il suo tono e le sue fasce (piu' chiara in cima, piu' scura in fondo, a altezze sue)
            facce = [(int(r2.integers(-1, 2)), 0.2 + r2.uniform(-0.1, 0.1), 0.56 + r2.uniform(-0.14, 0.12))
                     for _ in range(len(bordi))]
            for y in range(y0, y1):
                v = (y - y0) / alta
                for k in range(len(bordi) - 1):
                    f0, f1 = bordi[k], min(bordi[k + 1], x0 + T)
                    off, c1, c2 = facce[k]
                    base = int(np.clip((4 if v < c1 else (3 if v < c2 else 2)) + off, 2, 5))
                    for x in range(f0, f1):
                        c = base
                        if x - f0 < 2:
                            c = min(5, base + 1)
                        elif f1 - x <= 2:
                            c = max(1, base - 1)
                        if x == f1 - 1 and f1 < x0 + T:
                            c = 1
                        if sx and x - x0 < 5:
                            c = min(5, c + 1)
                        if dx and x0 + T - 1 - x < 6:
                            c = max(1, c - 2)
                        if y >= y1 - 3:
                            c = 1
                        img[y, x] = PIETRA[c]
            # le cenge: righe chiare di traverso, con l'ombra sotto
            for _ in range(max(1, alta // 40)):
                cy = y0 + int(r2.integers(12, alta - 10))
                a0 = x0 + int(r2.integers(0, T // 2)); a1 = min(x0 + T, a0 + int(r2.integers(14, 34)))
                img[cy, a0:a1] = PIETRA[5]
                img[cy + 1, a0:a1] = PIETRA[1]
            # in cima l'erba che sporge, piu' o meno (a onde e a dentini), col contorno sotto
            if j0 > 0 and g_alto[j0 - 1, i]:
                for x in range(x0, x0 + T):
                    h = 4 + int(3 * np.sin(x / 7.0 + i) + 2 * np.sin(x / 2.3)) // 2 + (x % 3 == 0)
                    h = max(2, h)
                    img[y0:y0 + h, x] = MEDIO
                    img[y0 + h, x] = CONT
                    img[y0 + h + 1, x] = PIETRA[5]
            # ai piedi qualche masso caduto, mezzo nell'erba
            for _ in range(int(r2.integers(0, 3))):
                cx = x0 + int(r2.integers(6, T - 6)); cy = y1 - int(r2.integers(0, 4))
                rx, ry = int(r2.integers(6, 12)), int(r2.integers(5, 8))
                for y in range(cy - ry, cy + ry + 1):
                    for x in range(cx - rx, cx + rx + 1):
                        e = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                        if e <= 1 and 0 <= y < H and 0 <= x < W:
                            l = -((x - cx) / rx * 0.6 + (y - cy) / ry * 0.8)
                            c = 5 if l > 0.45 else (4 if l > 0 else (3 if l > -0.45 else 2))
                            img[y, x] = PIETRA[0] if e > 0.8 else PIETRA[c]


def grotta(img, x0, y0):
    """la bocca della grotta nella parete: un arco buio, l'orlo di roccia scura attorno, la luce che entra appena dal
    basso"""
    w, h = 34, 44
    cx = x0 + T // 2
    for y in range(y0 + T - h, y0 + T):
        for x in range(cx - w // 2 - 2, cx + w // 2 + 2):
            t = (y - (y0 + T - h)) / h
            mezza = (w / 2) * min(1.0, np.sqrt(max(0.0, t * 2.2)))
            dentro = abs(x - cx) <= mezza
            orlo = abs(x - cx) <= mezza + 2
            if dentro:
                img[y, x] = (18, 16, 28) if y < y0 + T - 4 else (34, 30, 44)
            elif orlo:
                img[y, x] = PIETRA[0]


def cascata(img, x0, y0, rng, in_fondo=True):
    """la cascatella sulla casella di parete: l'acqua che scende dritta a righe (azzurro, chiaro, bianco), un poco piu'
    stretta della casella; sotto, la schiuma che sbuffa nella pozza"""
    H, W = img.shape[:2]
    l0, l1 = x0 + 8, x0 + T - 8
    righe = [aq.TONI[6], aq.TONI[7], aq.RIFLESSO, aq.TONI[7], aq.SCHIUMA, aq.TONI[6], aq.TONI[5]]
    for x in range(l0, l1):
        c = righe[(x * 7 + int(rng.integers(0, 2))) % len(righe)]
        img[y0 - 4:y0 + T + 6, x] = c
        for k in range(int(rng.integers(0, 3))):
            y = y0 + int(rng.integers(0, T))
            img[y:y + 3, x] = aq.SCHIUMA
    img[y0 - 4:y0 + T + 6, l0] = aq.TONI[4]
    img[y0 - 4:y0 + T + 6, l1 - 1] = aq.TONI[3]
    # gli sbuffi di schiuma in fondo
    for _ in range(26 if in_fondo else 0):
        x = int(rng.integers(l0 - 6, l1 + 6)); y = y0 + T + int(rng.integers(0, 12))
        r = int(rng.integers(2, 5))
        for yy in range(y - r, y + r):
            for xx in range(x - r, x + r):
                if 0 <= yy < H and 0 <= xx < W and (xx - x) ** 2 + (yy - y) ** 2 <= r * r:
                    img[yy, xx] = aq.BIANCO if (xx - x) + (yy - y) < 0 else aq.SCHIUMA


def sasso_piatto(img, cx, cy, rng):
    """un sasso piatto e largo nell'acqua, per passare: tondo, la luce in alto a sinistra, la schiuma attorno"""
    a = aq.sasso(17, int(rng.integers(1e6)))
    h, w = a.shape[:2]
    y0, x0 = cy - h // 2, cx - w // 2
    op = a[..., 3] > 0
    p = np.pad(op, 1)
    giro = ~op & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
    reg = img[y0:y0 + h, x0:x0 + w]
    reg[giro] = aq.SCHIUMA
    reg[op] = a[..., :3][op]


def graffi(img, cx, cy, rng):
    """tre solchi paralleli nell'erba, un poco storti, scuri col bordo chiaro di sopra: qualcosa trascinato di qui"""
    ang = rng.uniform(-0.5, 0.5) - 0.6
    for k in (-5, 0, 5):
        for t in range(-20, 21):
            x = int(round(cx + t * np.cos(ang) - k * np.sin(ang)))
            y = int(round(cy + t * np.sin(ang) * 0.6 + k * np.cos(ang) * 0.6))
            if abs(t) > 17 and rng.random() < 0.5:
                continue
            img[y, x] = CONT
            img[y - 1, x] = SCURO


# ---------------------------------------------------------------- la scena
class Scena:
    def __init__(self, d):
        self.d = d
        self.g = [list(r) for r in d['mappa']]
        self.R, self.C = len(self.g), len(self.g[0])
        assert all(len(r) == self.C for r in self.g), [len(r) for r in self.g]
        self.H, self.W = self.R * T, self.C * T
        self.rng = np.random.default_rng(d.get('seme', 1))
        self.cose = []         # (file, x, y del piede nel mondo, piede nel disegno, ombra, luce: None = dal piede)
        self.dure = np.zeros((self.R, self.C), bool)
        self.fatto = False

    def caselle(self, lettere):
        m = np.zeros((self.R, self.C), bool)
        for j in range(self.R):
            for i in range(self.C):
                m[j, i] = self.g[j][i] in lettere
        return np.kron(m, np.ones((T, T), bool)), m

    def dove(self, lettera):
        return [(i, j) for j in range(self.R) for i in range(self.C) if self.g[j][i] == lettera]

    def disegna(self):
        d, rng, H, W = self.d, self.rng, self.H, self.W
        calmo, _ = self.caselle(',@')
        par = self.dove('@')
        self.partenza = (par[0][0] * T + T // 2, par[0][1] * T + T - 8) if par else (W // 2, H - 60)
        torsione = self.partenza if d.get('torto') else None
        img = prato(H, W, rng, calmo, torsione)
        # l'altopiano: piu' chiaro e piu' giallo, perche' sta piu' in alto, al sole
        m_alto, _ = self.caselle('^')
        img[m_alto] = np.rint(img[m_alto] * 0.7 + np.array(LUCE) * 0.3).astype(np.uint8)
        # il sentiero, le lastre
        m_sent = traccia(self.caselle('=')[1], H, W, d.get('seme', 1) + 1)
        self.m_sent = m_sent
        sentiero(img, m_sent, rng)
        m_lastre, _ = self.caselle(':')
        m_lastre = organica(m_lastre, d.get('seme', 1) + 2, 12, 0.3)
        lastre(img, m_lastre, rng)
        # l'acqua (sotto i ponti c'e' acqua)
        m_acqua = organica(self.caselle('~bo')[0], d.get('seme', 1) + 3, 10, 0.18)
        self.m_acqua = m_acqua
        if m_acqua.any():
            rgb, dip, info = aq.dipingi(m_acqua, d.get('seme', 1) + 4)
            liq = info['liquido']
            posti = []
            for (x, y, r) in d.get('ninfee', []):
                posti.append((x, y, r))
            aq.ninfee(rgb, info, posti, d.get('seme', 1) + 5)
            img[dip] = rgb[dip]
            self.liquido = liq
        self.m_ponte = self.caselle('b')[0]
        if self.m_ponte.any():
            ponte(img, self.m_ponte, rng, getattr(self, 'liquido', None))
        # i sassi per passare l'acqua: piatti, sull'acqua, con la schiuma attorno
        for (i, j) in self.dove('o'):
            sasso_piatto(img, i * T + T // 2, j * T + T // 2, rng)
        # i graffi nell'erba: qualcosa di pesante trascinato (tre solchi paralleli, verso la casella dopo)
        for (i, j) in self.dove('x'):
            graffi(img, i * T + T // 2, j * T + T // 2, rng)
        # le pareti di roccia sotto l'altopiano, la grotta, la cascatella
        self.m_parete = self.caselle('|OV')[0]
        if self.m_parete.any():
            parete(img, self.caselle('|OV')[1], self.caselle('^')[1], rng)
            for (i, j) in self.dove('O'):
                grotta(img, i * T, j * T)
            for (i, j) in self.dove('V'):
                cascata(img, i * T, j * T, rng, in_fondo=not (j + 1 < self.R and self.g[j + 1][i] == 'V'))
        # il bosco: il fondo scuro sotto le chiome
        m_bosco, g_bosco = self.caselle('#')
        dentro = organica(m_bosco, d.get('seme', 1) + 6, 12, 0.2) & (aq.distanza(~m_bosco, 24) > 18)
        img[dentro] = FONDO_BOSCO
        self.terra = img
        # le cose in piedi
        for (i, j) in [(i, j) for j in range(self.R) for i in range(self.C)]:
            ch = self.g[j][i]
            if ch == 'f':
                ch = 'awr'[int(rng.integers(3))]
            if ch not in PEZZI:
                continue
            rel, piede, dure, ombra = PEZZI[ch][int(rng.integers(len(PEZZI[ch])))]
            x, y = i * T + T // 2, j * T + T - 4
            if not dure:
                x += int(rng.integers(-5, 6)); y += int(rng.integers(-3, 3))
            self.cose.append((rel, x, y, piede_di(rel, piede), ombra, None))
            for k in range(-(dure // 2), dure // 2 + 1) if dure else []:
                if 0 <= i + k < self.C:
                    self.dure[j, i + k] = True
        # le creature e le cose messe a mano (in pixel): le creature non si scuriscono mai, come Lei (e le loro pose
        # restano quelle del file)
        for (rel, x, y, piede) in d.get('cose', []):
            self.cose.append((rel, x, y, piede_di(rel, piede), 'basso', 0.0))
        self.bosco(g_bosco)
        self.dure |= g_bosco | self.caselle('^|V')[1]
        self.luce()
        self.fatto = True
        return self

    def bosco(self, g):
        """gli alberi del bosco: a scacchi (ogni riga spostata), un poco mossi, la quercia e il muro di bosco; quelli
        con la chioma tutta sopra il bosco vanno nella mappa, gli altri in piedi (Lei ci puo' passare dietro)"""
        rng = self.rng
        sotto = np.zeros((self.H, self.W, 4), np.uint8)
        posti = []
        for j in range(self.R):
            for i in range(self.C):
                orlo = g[j, i] and not (g[max(0, j - 1):j + 2, max(0, i - 1):i + 2].all())
                if g[j, i] and ((i + j) % 2 == 0 or orlo):
                    posti.append((i, j))
        im_sotto = Image.fromarray(sotto)
        for (i, j) in posti:
            rel, piede = BOSCO[0] if rng.random() < 0.7 else BOSCO[1]
            piede = piede_di(rel, piede)
            a = carica(rel)
            x = i * T + T // 2 + int(rng.integers(-10, 11))
            y = j * T + T - 4 + int(rng.integers(-6, 4))
            # le caselle che la chioma copre: se sono tutte bosco (o fuori dalla mappa) l'albero va nella mappa
            x0, x1 = (x - piede[0]) // T, (x - piede[0] + a.shape[1]) // T
            y0 = (y - piede[1]) // T
            tutte = True
            for jj in range(max(0, y0), min(self.R, j + 2)):
                for ii in range(max(0, x0), min(self.C, x1 + 1)):
                    if not g[jj, ii]:
                        tutte = False
            if tutte:
                self._incolla(im_sotto, a, x - piede[0], y - piede[1])
            else:
                self.cose.append((rel, x, y, piede, None, 1.0))
        self.bosco_sotto = np.asarray(im_sotto).copy()

    def _incolla(self, im, a, x0, y0):
        h, w = a.shape[:2]
        b0, a0 = max(0, -x0), max(0, -y0)
        b1, a1 = min(w, im.width - x0), min(h, im.height - y0)
        if b1 > b0 and a1 > a0:
            im.alpha_composite(Image.fromarray(a[a0:a1, b0:b1]), (x0 + b0, y0 + a0))

    def luce(self):
        d, H, W = self.d, self.H, self.W
        yy, xx = np.mgrid[0:H, 0:W].astype(float)
        m_bosco, _ = self.caselle('#')
        m_alto = self.caselle('|OV')[0]
        if d.get('luce', 'aperto') == 'aperto':
            # l'ombra del bosco e delle pareti cade in basso a destra (la luce viene da in alto a sinistra)
            om = m_bosco | m_alto
            for k in range(1, 5):
                om |= aq.sposta(m_bosco | m_alto, 10 * k, 7 * k)
            om = (organica(om, d.get('seme', 1) + 7, 14, 0.22) | organica(m_bosco, d.get('seme', 1) + 8, 8, 0.2)) \
                & ~m_alto
            q = np.where(om, 1.0, 0.0)
            anello = np.zeros_like(om)
            for (dy, dx) in ((5, 3), (3, 5), (5, 0), (0, 5)):
                anello |= ~om & aq.sposta(om, dy, dx)
            q[anello] = 0.55
        else:
            sole = np.zeros((H, W))
            for (cx, cy, r) in d.get('sole', []):
                ang = np.arctan2(yy - cy, xx - cx)
                bordo = r * (1 + 0.08 * np.sin(5 * ang + cx) + 0.05 * np.sin(11 * ang + cy))
                sole = np.maximum(sole, 1 - np.hypot(xx - cx, (yy - cy) * 1.3) / bordo)
            q = np.where(sole <= 0, 1.0, np.where(sole < 0.10, 0.55, 0.0))
        self.q = q
        # le ombre per terra delle cose in piedi: il cuore e l'orlo
        giu = np.zeros((H, W), bool)
        for (rel, x, y, piede, ombra, luce) in self.cose:
            if ombra == 'albero':
                w = carica(rel).shape[1]
                giu |= ((xx - x - 6) / (w * 0.42)) ** 2 + ((yy - y + 3) / 15.0) ** 2 <= 1
            elif ombra == 'gigante':
                giu |= ((xx - x - 10) / 150.0) ** 2 + ((yy - y + 6) / 34.0) ** 2 <= 1
            elif ombra == 'basso':
                w = min(60, carica(rel).shape[1])
                giu |= ((xx - x - 3) / (w * 0.42)) ** 2 + ((yy - y) / 6.0) ** 2 <= 1
        giu &= ~self.caselle('#')[0]
        largo = giu.copy()
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if dx * dx + dy * dy <= 16:
                    largo |= aq.sposta(giu, dy, dx)
        orlo = largo & ~giu
        v = q + np.where(giu, 0.45, np.where(orlo, 0.2, 0.0))
        terra = self.terra.copy()
        # il bosco che sta nella mappa (le chiome di dentro) e' sempre all'ombra, sopra il fondo scuro
        bs = self.bosco_sotto
        opb = bs[..., 3] > 0
        terra[opb] = bs[..., :3][opb]
        v = np.where(opb, 1.0, v)
        self.mappa = scurisci(terra, v)
        self.sole_mask = (v == 0)

    # ------------------------------------------------------------ le uscite
    def pezzi_luce(self, cartella_rel='pezzi/standard/luce'):
        """i pezzi in piedi come vanno nella mappa: all'ombra quelli col piede all'ombra (un file per ogni ombra)"""
        out = []
        cache = {}
        for (rel, x, y, piede, ombra, luce) in self.cose:
            q = luce if luce is not None else float(self.q[min(self.H - 1, max(0, int(y))),
                                                           min(self.W - 1, max(0, int(x)))])
            q = round(q, 2)
            if q <= 0:
                out.append((rel, x, y, piede)); continue
            nome = '%s_q%d.png' % (os.path.splitext(os.path.basename(rel))[0], int(q * 100))
            nuovo = cartella_rel + '/' + nome
            if nuovo not in cache:
                a = carica(rel)
                op = a[..., 3] > 0
                b = a.copy()
                b[..., :3] = scurisci(a[..., :3], np.where(op, q, 0.0))
                os.makedirs(os.path.join(LIV, cartella_rel), exist_ok=True)
                Image.fromarray(b).save(os.path.join(LIV, nuovo))
                cache[nuovo] = True
            out.append((nuovo, x, y, piede))
        return sorted(out, key=lambda t: (t[2], t[1]))

    def passi(self):
        ok = np.ones((self.H, self.W), bool)
        ok &= ~np.kron(self.dure, np.ones((T, T), bool))
        if hasattr(self, 'liquido'):
            acqua = self.m_acqua.copy()
            for k in range(1, 5):
                acqua |= aq.sposta(self.m_acqua, k, 0) | aq.sposta(self.m_acqua, -k, 0) | \
                    aq.sposta(self.m_acqua, 0, k) | aq.sposta(self.m_acqua, 0, -k)
            sul_ponte = self.m_ponte | self.caselle('o')[0]
            for k in range(1, 9):
                sul_ponte |= aq.sposta(self.m_ponte, k, 0) | aq.sposta(self.m_ponte, -k, 0)
            ok &= ~acqua | sul_ponte
        ok[:, :22] = ok[:, -22:] = False
        ok[:76] = False
        for u in self.d.get('aperte', []):          # i varchi in cima e in fondo dove si passa alla zona vicina
            x0, y0, x1, y1 = u
            ok[y0:y1, x0:x1] = ~np.kron(self.dure, np.ones((T, T), bool))[y0:y1, x0:x1]
        m = np.zeros((self.H, self.W, 4), np.uint8)
        m[ok] = (255, 255, 255, 255)
        return m

    def scrivi(self, nome):
        assert self.fatto
        Image.fromarray(self.mappa).save(os.path.join(LIV, nome + '.png'))
        Image.fromarray(self.passi()).save(os.path.join(LIV, nome + '_passi.png'))
        erba = np.zeros((self.H, self.W), bool)
        for c in (BASE, MEDIO, LUCE, SCURO):
            erba |= np.all(self.mappa == np.array(c, np.uint8), axis=-1)
        pr = np.zeros((self.H, self.W, 4), np.uint8)
        pr[erba] = (255, 255, 255, 255)
        Image.fromarray(pr).save(os.path.join(LIV, nome + '_prato.png'))
        nota = "Scritto da strumenti/livelli/zone_pianure.py (con standard.py): non toccare a mano."
        with open(os.path.join(LIV, nome + '_fiori.json'), 'w') as f:
            json.dump({"_nota": nota + " Nello standard nuovo i fiori sono aiuole in piedi (nei pezzi).",
                       "fiori": []}, f, ensure_ascii=False)
            f.write('\n')
        pezzi = self.pezzi_luce()
        with open(os.path.join(LIV, nome + '_pezzi.json'), 'w') as f:
            json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del "
                                       "piede nel disegno].",
                       "pezzi": [[p[0], int(p[1]), int(p[2]), int(p[3][0]), int(p[3][1])] for p in pezzi]},
                      f, indent=1, ensure_ascii=False)
            f.write('\n')
        d = self.d
        pianta = {
            "_nota": d.get('nota', nota),
            "nome": d['nome'],
            "mappa": nome + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2,
            "pezzi": nome + "_pezzi.json", "passi": nome + "_passi.png", "prato": nome + "_prato.png",
            "fiori": nome + "_fiori.json",
            "limiti": [0, 0, self.W, self.H],
            "partenza": list(d.get('partenza', self.partenza)), "verso": d.get('verso', [0, 1]),
            "stanze": d['stanze'] + [{"nome": d.get('tutta', d['nome']), "rett": [0, 0, self.W, self.H]}],
            "uscite": d.get('uscite', []),
            "standard": True,
        }
        if d.get('animati'):
            pianta['animati'] = d['animati']
        with open(os.path.join(LIV, nome + '.json'), 'w') as f:
            json.dump(pianta, f, indent=1, ensure_ascii=False)
            f.write('\n')
        return pezzi

    def anteprima(self, pezzi=None, lei=True):
        pezzi = pezzi or self.pezzi_luce()
        a = Image.fromarray(self.mappa).convert('RGBA')
        tutte = [(p[0], p[1], p[2], p[3]) for p in pezzi]
        if lei:
            tutte.append(('LEI', self.partenza[0], self.partenza[1], (20, 72)))
        for (rel, x, y, piede) in sorted(tutte, key=lambda t: (t[2], t[1])):
            im = carica(rel) if rel != 'LEI' else np.asarray(
                Image.open(os.path.join(LEI, 'davanti_ferma.png')).convert('RGBA'))
            self._incolla(a, im, int(x - piede[0]), int(y - piede[1]))
        return a.convert('RGB')


def scena(d):
    return Scena(d).disegna()
