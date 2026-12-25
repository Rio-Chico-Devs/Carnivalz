"""Meridia coi pezzi di Bru (meridia_pezzi.py): i pavimenti a tessere, i cordoli, le facciate a moduli impilate fino in
cima alla mappa (i palazzi escono dallo schermo: sembrano enormi), i tetti visti dall'alto, gli oggetti; e di notte le
luci (lampioni, finestre accese, insegne) e il vapore dai tombini. Usato da meridia.py.
"""
import json
import os

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
GM = 'pezzi/meridia/'
_PZ = {}
_EL = {}


def el(n):
    if not _EL:
        _EL.update(json.load(open(os.path.join(ART, GM, 'elementi.json')))['elementi'])
    return _EL[n]


def pz(n):
    if n not in _PZ:
        _PZ[n] = np.asarray(Image.open(os.path.join(ART, GM + n + '.png')).convert('RGBA'))
    return _PZ[n]


def incolla(M, t, x0, y0, m=None):
    """t (RGBA) su M (RGB) con l'angolo in alto a sinistra in (x0, y0), tagliato ai bordi; con m solo dove e' vera"""
    H, W = M.shape[:2]
    h, w = t.shape[:2]
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if a1 <= a0 or b1 <= b0:
        return
    q = t[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
    al = q[..., 3:4].astype(np.float32) / 255
    if m is not None:
        al = al * m[b0:b1, a0:a1, None]
    M[b0:b1, a0:a1] = np.round(M[b0:b1, a0:a1] * (1 - al) + q[..., :3] * al).astype(np.uint8)


def caso(*v):
    k = 2166136261
    for x in v:
        k = ((k ^ (int(x) & 0xffffffff)) * 16777619) & 0xffffffff
    return k


def riempi(M, m, nomi, seme=0, pesi=None):
    """le tessere sulla griglia della mappa (tutte grandi come la piu' piccola): in ogni cella una, scelta col caso
    fisso della cella; solo dove m e' vera"""
    ts = [pz(n) for n in nomi]
    th, tw = min(t.shape[0] for t in ts), min(t.shape[1] for t in ts)
    p = np.array(pesi if pesi else [1] * len(ts), float)
    cum = np.cumsum(p / p.sum())
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    for gy in range(ys.min() // th * th, ys.max() + 1, th):
        for gx in range(xs.min() // tw * tw, xs.max() + 1, tw):
            if not m[gy:gy + th, gx:gx + tw].any():
                continue
            r = (caso(gx // tw, gy // th, seme) % 10000) / 10000
            i = min(int(np.searchsorted(cum, r)), len(ts) - 1)
            incolla(M, ts[i][:th, :tw], gx, gy, m)


def lungo_x(M, t, x0, x1, y, m=None):
    """una striscia ripetuta in orizzontale da x0 a x1, la cima in y"""
    w = t.shape[1]
    for x in range(x0, x1, w):
        incolla(M, t[:, :min(w, x1 - x)], x, y, m)


def lungo_y(M, t, y0, y1, x, m=None):
    h = t.shape[0]
    for y in range(y0, y1, h):
        incolla(M, t[:min(h, y1 - y)], x, y, m)


# ---------------------------------------------------------------- le facciate a moduli
KITS = ('pietra', 'mattoni', 'cemento')
TAGLIO = {'pietra': 0, 'mattoni': 52, 'cemento': 0}      # i mattoni: in cima al piano terra le finestre di sopra
BASE = {'pietra': 224, 'mattoni': 236, 'cemento': 229}   # il piano terra senza i gradini dell'ingresso
PIANI_NOTTE = {'buio': 0.46, 'luce': 0.2, 'rotto': 0.14, 'tenda': 0.12, 'balcone': 0.08}
PIANI_GIORNO = {'buio': 0.5, 'rotto': 0.26, 'tenda': 0.16, 'balcone': 0.08}


def _col(t, cw):
    """un modulo ritagliato al centro alla larghezza della colonna"""
    w = t.shape[1]
    a = (w - cw) // 2
    return t[:, a:a + cw]


def larghezza(kit):
    return min(pz('%s_%s' % (kit, n)).shape[1] for n in
               ('terra_saracinesca', 'terra_vetrina', 'terra_ingresso', 'piano_buio', 'piano_luce', 'piano_rotto',
                'piano_tenda', 'piano_balcone'))


_LUCE = {}


def finestra_accesa(kit):
    """dove sta la finestra accesa nel modulo 'luce' (il centro dei pixel caldi e chiari)"""
    if kit not in _LUCE:
        t = _col(pz(kit + '_piano_luce'), larghezza(kit)).astype(int)
        r, g, b = t[..., 0], t[..., 1], t[..., 2]
        m = (r > 150) & (r - b > 50) & (g > 100) & (t[..., 3] > 0)
        ys, xs = np.nonzero(m)
        _LUCE[kit] = (int(xs.mean()), int(ys.mean())) if len(ys) else None
    return _LUCE[kit]


def edificio(kit, terra, piani, seme=0, notte=False, scale=(), cornicione=True, scelte=None):
    """un palazzo: i piani terra (in fila, da sinistra), `piani` piani sopra e il cornicione; scale: le colonne con la
    scala antincendio. Ritorna l'immagine e: la riga della linea di terra, le porte (x), le finestre accese (x, y)"""
    cw = larghezza(kit)
    terre = [_col(pz('%s_terra_%s' % (kit, n)), cw)[TAGLIO[kit]:] for n in terra]
    hs = pz(kit + '_piano_buio').shape[0]
    hc = pz(kit + '_cornicione').shape[0] if cornicione else 0
    hb = BASE[kit] - TAGLIO[kit]
    sotto = max(t.shape[0] for t in terre) - hb
    W, H = cw * len(terra), hc + piani * hs + hb + sotto
    im = np.zeros((H, W, 4), np.uint8)
    linea = hc + piani * hs + hb
    tipi = PIANI_NOTTE if notte else PIANI_GIORNO
    nomi, pesi = list(tipi), np.array(list(tipi.values()))
    cum = np.cumsum(pesi / pesi.sum())
    luci, porte = [], []
    for c, n in enumerate(terra):
        x = c * cw
        _incolla4(im, terre[c], x, linea - hb)
        if n == 'ingresso':
            porte.append(x + cw // 2)
        for k in range(piani):                          # k = 0 il piano piu' basso
            y = linea - hb - (k + 1) * hs
            if scelte and (c, k) in scelte:
                tipo = scelte[(c, k)]
            else:
                r = (caso(seme, c, k, 77) % 10000) / 10000
                tipo = nomi[min(int(np.searchsorted(cum, r)), len(nomi) - 1)]
            _incolla4(im, _col(pz('%s_piano_%s' % (kit, tipo)), cw), x, y)
            if tipo == 'luce' and finestra_accesa(kit):
                fx, fy = finestra_accesa(kit)
                luci.append((x + fx, y + fy))
            if c in scale:
                f = pz('scala_fuoco_fondo' if k == 0 else 'scala_fuoco')
                _incolla4(im, f, x + (cw - f.shape[1]) // 2, y + hs - f.shape[0])
        if cornicione:
            _incolla4(im, _col(pz(kit + '_cornicione'), cw), x, 0)
    return im, {'linea': linea, 'porte': porte, 'luci': luci, 'w': W}


def _incolla4(D, t, x0, y0):
    """RGBA su RGBA (sopra quello che c'e')"""
    H, W = D.shape[:2]
    h, w = t.shape[:2]
    a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if a1 <= a0 or b1 <= b0:
        return
    q = t[b0 - y0:b1 - y0, a0 - x0:a1 - x0].astype(np.float32)
    d = D[b0:b1, a0:a1].astype(np.float32)
    a = q[..., 3:4] / 255
    ad = d[..., 3:4] / 255
    ao = a + ad * (1 - a)
    rgb = (q[..., :3] * a + d[..., :3] * ad * (1 - a)) / np.maximum(ao, 1e-6)
    D[b0:b1, a0:a1, :3] = np.round(rgb).astype(np.uint8)
    D[b0:b1, a0:a1, 3] = np.round(ao[..., 0] * 255).astype(np.uint8)


# i palazzi grandi: quanti pixel stanno sotto la linea di terra (i gradini, il marciapiede davanti)
SOTTO = {'banca': 26, 'grattacielo': 4, 'cinema': 6, 'hotel': 4, 'tavola_calda': 16, 'jazz': 0}


def fila(M, y_f, voci, x0=0):
    """i palazzi uno accanto all'altro da x0 con la linea di terra in y_f, cotti nella mappa (tagliati in cima: escono
    dallo schermo). voci: ('edificio', kit, terra, piani, opzioni) | ('pezzo', nome) | ('vuoto', w).
    Ritorna le porte [(x, y)], le finestre accese [(x, y)], i tratti [(x0, x1, voce)]"""
    porte, luci, tratti = [], [], []
    x = x0
    for v in voci:
        if v[0] == 'vuoto':
            tratti.append((x, x + v[1], v)); x += v[1]
            continue
        if v[0] == 'edificio':
            _, kit, terra, piani = v[:4]
            op = v[4] if len(v) > 4 else {}
            im, inf = edificio(kit, terra, piani, **op)
            y0 = y_f - inf['linea']
            incolla(M, im, x, y0)
            porte += [(x + p, y_f) for p in inf['porte']]
            luci += [(x + a, y0 + b) for a, b in inf['luci']]
            w = inf['w']
        else:
            t = pz(v[1])
            h, w = t.shape[:2]
            y0 = y_f + SOTTO.get(v[1], 0) - h
            op = v[2] if len(v) > 2 else {}
            if op.get('sopra') and y0 > 0:              # sopra un palazzo basso, i piani di quello dietro
                luci += sopra(M, op['sopra'], x, w, y0, op.get('seme', 0), op.get('notte', False))
            incolla(M, t, x, y0)
        tratti.append((x, x + w, v))
        x += w
    return porte, luci, tratti


def sopra(M, kit, x, w, y0, seme, notte):
    """i piani di un palazzo (kit) impilati da y0 in su fino a fuori dalla mappa, larghi w: ritorna le finestre accese"""
    cw = larghezza(kit)
    hs = pz(kit + '_piano_buio').shape[0]
    tipi = PIANI_NOTTE if notte else PIANI_GIORNO
    nomi, pesi = list(tipi), np.array(list(tipi.values()))
    cum = np.cumsum(pesi / pesi.sum())
    luci = []
    for c in range((w + cw - 1) // cw):
        for k in range((y0 + hs - 1) // hs):
            r = (caso(seme, c, k, 91) % 10000) / 10000
            tipo = nomi[min(int(np.searchsorted(cum, r)), len(nomi) - 1)]
            t = _col(pz('%s_piano_%s' % (kit, tipo)), cw)[:, :max(0, min(cw, w - c * cw))]
            yy = y0 - (k + 1) * hs
            incolla(M, t, x + c * cw, yy)
            if tipo == 'luce' and finestra_accesa(kit) and finestra_accesa(kit)[0] < t.shape[1]:
                fx, fy = finestra_accesa(kit)
                luci.append((x + c * cw + fx, yy + fy))
    return luci


# ---------------------------------------------------------------- i tetti visti dall'alto
def tetto(W, D, lati, oggetti=(), seme=0):
    """un tetto W x D: il catrame dentro, il parapetto sui lati in `lati` ('su', 'giu', 'sx', 'dx'), gli angoli dove
    due s'incontrano; sopra, cotti, i pezzi del tetto [(nome, x, y del piede)]"""
    T = np.zeros((D, W, 3), np.uint8)
    od = pz('tetto_orlo_dx')
    cat = od[:, :44]                                    # il catrame (la parte del pezzo lontana dal parapetto)
    for y in range(0, D, cat.shape[0]):
        for x in range(0, W, cat.shape[1]):
            incolla(T, cat, x, y)
    if 'sx' in lati:
        lungo_y(T, pz('tetto_orlo_sx'), 0, D, 0)
    if 'dx' in lati:
        lungo_y(T, od, 0, D, W - od.shape[1])
    if 'su' in lati:
        ne = pz('tetto_angolo_ne')
        lungo_x(T, ne[:, :56], 0, W, 0)
    if 'giu' in lati:
        og = pz('tetto_orlo_giu')
        lungo_x(T, og, 0, W, D - og.shape[0])
    for a, b, n in (('su', 'sx', 'no'), ('su', 'dx', 'ne'), ('giu', 'sx', 'so'), ('giu', 'dx', 'se')):
        if a in lati and b in lati:
            t = pz('tetto_angolo_' + n)
            incolla(T, t, 0 if b == 'sx' else W - t.shape[1], 0 if a == 'su' else D - t.shape[0])
    for nome, x, y in oggetti:
        t = pz(nome)
        incolla(T, t, x - t.shape[1] // 2, y - t.shape[0] + 1)
    return T


# ---------------------------------------------------------------- le luci della notte
CALDA = [255, 196, 128]           # i lampioni
FINESTRA = [255, 184, 104]
NEON = {'neon_cocktail': [96, 232, 222], 'neon_stella': [255, 196, 80], 'neon_freccia': [255, 84, 84],
        'insegna_verticale': [255, 214, 150], 'neon_rotto': [96, 220, 214]}


def luci_pezzo(nome, x, y):
    """le luci di un pezzo messo col piede in (x, y): [(x, y, r, colore)]"""
    if nome == 'lampione':
        return [(x, y - 128, 190, CALDA)]
    if nome == 'lampione_rotto':
        return [(x - 20, y - 126, 120, CALDA)]
    if nome == 'lampada_muro':
        return [(x, y - 20, 110, CALDA)]
    if nome in NEON:
        h = pz(nome).shape[0]
        return [(x, y - h // 2, 90 if nome != 'insegna_verticale' else 130, NEON[nome])]
    return []
