"""La grande casa di notte, fuori (Bru: "puoi mettere un effetto tetro nella parte esterna alla casa nella grande casa?
Come se fosse notte con luce di luna piena").

Uso: /usr/bin/python3 -I strumenti/livelli/notte.py [--zona casa_atrio] [anteprima_dir]   (dalla mappa e dai pezzi, 2 s)

Scrive art/livelli/casa_arrivo_notte.png: in alto, grande come la mappa, la luce della notte, che la pagina moltiplica
sopra tutto (mappa, pezzi, Lei): il blu della luna piena, piu' chiaro dove il prato e' aperto e sempre piu' scuro
verso i bordi della scena (v169, Bru: "serve che ci sia piu' atmosfera misteriosa ai confini delle scene piu' buio
mentre piu' chiaro verso il centro e dove ci sono le luci"). v170 (Bru: "hai questo grosso problema di far vedere i
confini del cambio di tonalita', lo odio tienilo a mente, le forme ovali che crei sono terribili e non si adattano alla
scena"): niente gradini e niente ovali, la luce sfuma senza confini e segue la scena: quanto e' aperto il prato
calpestabile attorno (la maschera dei passi sfocata larga: piu' buio verso la terrazza, la cancellata, i lati e
attorno a gazebo, mausoleo e alberi). I vetri accesi del lampione e delle due lanterne di pietra bianchi (restano
accesi), attorno la luce calda che sfuma (per terra schiacciata, attorno al vetro tonda). Sotto, una accanto
all'altra, la stessa luce calda in piu' (il tremolio) del lampione e di ognuna delle due lanterne: la pagina la somma
con 'lighter', ognuna col suo tempo. I numeri in casa_arrivo_notte.json
(costruisci.py li mette nella pagina; modello.html: `notte`).
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
ZONA = 'casa_arrivo'
FUORI = {'casa_arrivo': {}, 'casa_giardino': {'da': (474, 506)}}       # le scene all'aperto: 'da', le righe della nebbia

NOTTE = np.array([0.43, 0.51, 0.74])           # la luce della luna: quanto resta di ogni canale (e il blu)
ALZO = (9, 12, 22)                             # poi il buio alzato un poco (screen): le ombre blu, non nere
CALDA = np.array([1.0, 0.86, 0.58])            # la luce dei lumi
# la luce della scena: quanto e' aperto il prato attorno (la maschera dei passi sfocata, sigma px; fuori dalla mappa
# niente prato), da 'f0' (buio, 'lo') a 'f1' (chiaro, 'hi') con una curva liscia: nessun confine
LUCE = {'sigma': 85, 'f0': 0.12, 'f1': 0.82, 'lo': 0.42, 'hi': 1.18}
# i lumi accesi: il pezzo, (raggio per terra, forza), (raggio dell'alone, forza), quanto trema; la luce sfuma come una
# campana (a un raggio e' al 37%, a due quasi spenta)
LUMI = {
    'pezzi/casa/lampione_acceso.png': (80, 0.88, 22, 0.9, 0.16),
    'pezzi/casa/lanterna_pietra.png': (50, 0.8, 14, 0.82, 0.22),
    'pezzi/casa/lanterna_pietra_2.png': (50, 0.8, 14, 0.82, 0.22),
    'pezzi/casa/lanterna_muro_accesa.png': (74, 0.8, 18, 0.88, 0.18),
    'pezzi/casa/giardino/lanterna_muro_specchio.png': (74, 0.8, 18, 0.88, 0.18),
}
SCHIACCIA = 0.5                                # per terra le luci sono ellissi schiacciate (vista 3/4)
NEBBIA = {'lato': 256, 'semi': [7171, 9393], 'ottave': [[3, 14, 0.55], [6, 28, 0.3], [12, 56, 0.15]],
          'quanto': [0.5, 0.3, 0.14], 'veli': [0.07, 0.12, 0.19], 'colore': [176, 194, 218], 'morbida': True,
          # v171 (Bru: "rendi leggermente piu' evidente l'animazione della nebbiolina"): piu' svelta e un poco piu' fitta
          'vento': [[9.0, 0.6], [-6.5, 0.4]], 'da': (70, 96)}   # da: sopra la prima riga niente, fino alla seconda meta'


def vetro_di(p):
    """i pixel accesi di un lume: il giallo chiaro del vetro"""
    r, g, b = (p[..., i].astype(int) for i in range(3))
    return (p[..., 3] > 0) & (r >= 170) & (g >= 160) & ((r + g) / 2 - b >= 25)


def campana(dd, raggio, forza):
    """la luce di un lume alla distanza dd: sfuma senza confini"""
    return forza * np.exp(-(dd / raggio) ** 2)


def aperto(passi, sigma):
    """quanto e' aperto il prato attorno a ogni punto (0-1): la maschera dei passi sfocata, fuori dalla mappa niente"""
    from scipy.ndimage import gaussian_filter
    m = int(3 * sigma)
    p = np.pad(passi.astype(float), m)
    return gaussian_filter(p, sigma)[m:-m, m:-m]


# l'atrio della grande casa (v175, casa_interni.py): dentro, piu' buio; la luna entra dalle due finestre sulla parete
# di fondo: i vetri restano chiari e per terra davanti a ognuna cade una macchia di luce fredda, inclinata (la luna e'
# a sinistra), che sfuma senza bordi (sfocata, presa dalla forma della finestra, non un'ellisse); niente lumi, niente
# nebbia
ATRIO = {'luce': {'sigma': 70, 'f0': 0.12, 'f1': 0.85, 'lo': 0.26, 'hi': 0.56}, 'parete': 0.40, 'muri': 0.52, 'figura': 0.56,
         'finestre': ['pezzi/casa/interni/finestra_viola.png', 'pezzi/casa/interni/finestra_oro.png',
                      'pezzi/casa/interni/finestra_arco.png', 'pezzi/casa/interni/finestra_alta.png'],
         'luna': [0.80, 0.88, 1.0], 'lungo': 300, 'pende': 0.36, 'forza': 0.9, 'sfuma': 12}


def vetri_finestra(p):
    """i vetri di una finestra: i grigio-azzurri chiari dentro il telaio"""
    r, g, b = (p[..., i].astype(int) for i in range(3))
    return (p[..., 3] > 0) & (b >= r) & (b > 90) & (g > 80)


# quello che lascia passare la luna in una finestra con le tende: il vano fra le tende meno il telaio (anche i vetri rotti)
APERTURE = {'finestra_viola': {'vano': [(27, 19), (43, 19), (46, 35), (50, 50), (55, 63), (55, 68), (52, 84), (18, 84),
                                        (15, 68), (15, 63), (20, 50), (24, 35)],
                               'x': [(33, 37)], 'y': [(33, 36), (50, 54), (66, 69)]},
            'finestra_arco': {'vano': [(9, 77), (9, 24), (12, 17), (17, 12), (23, 8), (29, 8), (35, 11), (40, 17), (43, 24), (43, 77)],
                              'x': [(24, 29)], 'y': [(26, 30), (43, 46), (60, 63)]}}


def apertura(f, H, W, x0, y0):
    """la maschera della luce di una finestra di APERTURE messa in x0, y0; None se non c'e'"""
    A = APERTURE.get(os.path.splitext(os.path.basename(f))[0])
    if not A:
        return None
    T = pianta([(x + x0, y + y0) for x, y in A['vano']], H, W).astype(float)
    for a, b in A['x']:
        T[:, x0 + a:x0 + b] = 0
    for a, b in A['y']:
        T[y0 + a:y0 + b] = 0
    return T


def pianta(p, H, W, su=0, dx=0):
    """un poligono per terra, alzato di 'su' pixel"""
    import cv2
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(np.array([(x + dx, y - su) for x, y in p], float)).astype(np.int32)], 1)
    return m > 0


def proietta(T, muro, P, H, W, extra=()):
    """la luna attraverso una finestra grande (la cucina): quello che passa (T, grande come la mappa: 1 i vetri, 0 il
    telaio e le tende) cade per terra coi suoi riquadri. Un punto a h pixel sopra il pavimento, sulla parete, arriva a
    'lungo' x h davanti al muro, spostato di 'pende' per ogni pixel; i bordi si ammorbidiscono allontanandosi. I mobili
    ('cose': la pianta per terra e l'altezza) prendono la luce sul piano, piu' in alto nella finestra, hanno il davanti
    in ombra e fanno ombra per terra. Con extra: altre maschere proiettate allo stesso modo (le fronde)."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    k, p = P['lungo'], P['pende']
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    Z, G = np.zeros((H, W)), yy.copy()
    facce, ombra, corpi = (np.zeros((H, W), bool) for _ in range(3))
    for piede, alto in sorted(P['cose'], key=lambda c: max(y for _, y in c[0])):
        corpo = np.any([pianta(piede, H, W, s) for s in range(0, alto + 1)], 0)
        cima = pianta(piede, H, W, alto)
        facce[corpo] = True; facce[cima] = False
        Z[corpo] = 0; Z[cima] = alto
        G[corpo] = yy[corpo]; G[cima] = yy[cima] + alto
        corpi |= corpo
        for s in np.arange(0, alto + 0.1, 0.5):                  # l'ombra: la pianta trascinata lungo la luce
            ombra |= pianta([(x + p * k * s, y + k * s) for x, y in piede], H, W)
    d = G - muro
    h = Z + d / k
    yw, xw = muro - h, xx - p * d
    lib = np.clip(1 - 0.94 * gaussian_filter((ombra & ~corpi).astype(float), 1.3), 0, 1)
    lib[corpi] = 1
    out = []
    for M in (T,) + tuple(extra):
        sig = [0.7, 1.4, 2.4, 3.6]
        lev = [map_coordinates(gaussian_filter(M.astype(float), s), [yw, xw], order=1, cval=0.0) for s in sig]
        a = np.clip((0.7 + d * 0.0085 - sig[0]), 0, None)            # quanto e' sfocata, dalla distanza dal muro
        v = lev[0].copy()
        for i in range(3):
            t = np.clip((a + sig[0] - sig[i]) / (sig[i + 1] - sig[i]), 0, 1)
            v = v * (1 - t) + lev[i + 1] * t
        v[d < 0] = 0
        out.append(v)
    ys = np.nonzero(T.any(1))[0]
    h0, h1 = muro - ys.max(), muro - ys.min()
    lontano = np.clip((h - h0) / (h1 - h0), 0, 1)
    luce = out[0] * lib * (1 - P.get('cala', 0.45) * lontano * lontano * (3 - 2 * lontano))
    luce[facce] = 0
    return [gaussian_filter(luce, 0.5)] + out[1:]


def luna_lato(P, T, H, W):
    """la luna da una finestra sul muro di sinistra (la stanza dei peluche): il muro si vede di scorcio, la finestra coi suoi
    vetri (T, sulla mappa) cade per terra verso destra. Un punto a h px sopra il pavimento arriva a 'lungo' x h dal muro
    ('muro': la x del suo piede) e 'pende' x h piu' in basso; 'scala': quanti px d'altezza vale un px del muro di scorcio.
    I mobili ('cose') come in proietta: il piano prende la luce, il davanti poco, l'ombra va a destra"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    k, p, X0 = P['lungo'], P['pende'], P['muro']
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    Z, G = np.zeros((H, W)), yy.copy()
    facce, ombra, corpi = (np.zeros((H, W), bool) for _ in range(3))
    for piede, alto in sorted(P['cose'], key=lambda c: max(y for _, y in c[0])):
        corpo = np.any([pianta(piede, H, W, s) for s in range(0, alto + 1)], 0)
        cima = pianta(piede, H, W, alto)
        facce[corpo] = True; facce[cima] = False
        Z[corpo] = 0; Z[cima] = alto
        G[corpo] = yy[corpo]; G[cima] = yy[cima] + alto
        corpi |= corpo
        for s in np.arange(0, alto + 0.1, 0.5):
            ombra |= pianta([(x + k * s, y + p * s) for x, y in piede], H, W)
    d = xx - X0
    h = Z + d / k
    yw, xw = G - p * (h - Z), X0 - h / P['scala']
    lib = np.clip(1 - 0.94 * gaussian_filter((ombra & ~corpi).astype(float), 1.6), 0, 1)
    lib[corpi] = 1
    sig = [0.6, 1.2, 2.0, 3.0]
    lev = [map_coordinates(gaussian_filter(T.astype(float), s), [yw, xw], order=1, cval=0.0) for s in sig]
    a = np.clip(d * 0.008, 0, None)
    v = lev[0].copy()
    for i in range(3):
        t = np.clip((a + sig[0] - sig[i]) / (sig[i + 1] - sig[i]), 0, 1)
        v = v * (1 - t) + lev[i + 1] * t
    v[d < 0] = 0
    xs = np.nonzero(T.any(0))[0]
    h0, h1 = (X0 - xs.max()) * P['scala'], (X0 - xs.min()) * P['scala']
    lontano = np.clip((h - h0) / (h1 - h0), 0, 1)
    v = v * lib * (1 - P.get('cala', 0.45) * lontano * lontano * (3 - 2 * lontano))
    v[facce] *= 0.3
    return gaussian_filter(v, 0.6)


# le candele accese della casa (fiamme_spettro.py: dove sono, 'forza' e 'raggio', i px a cui la luce e' meno della meta'),
# blu come fantasmi (Bru: "le fiamme delle candele sono blu in tutta la casa effetto spettro"; poi, v221: "la luce dei
# candelabri e' troppo forte e soffusa", "e densa": poca, vicino alla fiamma, niente velo blu sulla stanza). Il colore
# della loro luce, quanto respira, l'alone sul muro dietro la fiamma (raggio, forza), quanto sfuma per terra (px), fin
# dove arriva il respiro
SPETTRO = np.array([0.46, 0.64, 1.0])
CANDELE = {'trema': 0.22, 'alone': (9, 0.22), 'terra': 9, 'trema_fin': 130}
# dove il pavimento c'e' anche sopra la riga della parete (x0, y0, x1, y1): l'angolo dei corridoi
TERRE = {'casa_angolo': [(0, 0, 475, 240)]}


def candele(fonti, cose, pezzi, fondi, terre, muro, H, W):
    """la luce di ogni candelabro su tutta la stanza (una maschera a testa). Ogni pixel e' un punto della stanza: il pavimento, il piano dei tavoli, la parete, i pezzi in piedi (rivolti verso di noi: quelli
    oltre la candela prendono la luce, quelli davanti restano scuri). I tavoli fanno ombra per terra, molto sfumata
    (nessun confine). Niente ovali: la forma viene dalla stanza."""
    from scipy.ndimage import gaussian_filter, map_coordinates
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    Z = np.where(yy < muro, muro - yy, 0.0)
    G = np.where(yy < muro, muro, yy)
    su = yy >= muro                                 # guarda in alto (pavimento, piani); gli altri verso di noi
    piani, tavoli = [(np.array(p, float), alto) for p, alto in cose], []
    for piede, alto in piani:
        fy = piede[:, 1].max()
        corpo = np.any([pianta(piede, H, W, s) for s in range(0, alto + 1)], 0)
        cima = pianta(piede, H, W, alto)
        tavoli.append((corpo & ~cima, cima, fy, alto))
    for x0, y0, x1, y1 in [q['rett'] for q in fondi] + list(terre):     # oltre un arco il pavimento continua
        v = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < muro)
        Z[v] = 0; G[v] = yy[v]; su = su | v
    for f, x, y, px, py in sorted(pezzi, key=lambda q: q[2]):
        im = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))
        x0, y0 = x - px, y - py
        a = np.zeros((H, W), bool)
        ya, xa = max(0, y0), max(0, x0)
        q = im[ya - y0:H - y0, xa - x0:W - x0]
        a[ya:ya + q.shape[0], xa:xa + q.shape[1]] = q[..., 3] > 0
        if 'tavolata' in f or 'lampadario' in f:
            if 'lampadario' in f:
                continue
            sopra = a & (yy < y - 31 - 78)          # quello che sporge oltre il bordo in fondo
            G[sopra] = y - 40; Z[sopra] = y - 40 - yy[sopra]; su = su & ~sopra
            for fronte, cima, fy, alto in tavoli:
                Z[fronte] = fy - yy[fronte]; G[fronte] = fy; su = su & ~fronte
                Z[cima] = alto; G[cima] = yy[cima] + alto; su = su | cima
            continue
        G[a] = y; Z[a] = y - yy[a]; su = su & ~a
    out = []
    for q in fonti:
        xc, yc, zc, forza, R = q['x'], q['terra'], q['alto'], q['forza'], q['raggio']
        tot = np.zeros((H, W))
        prove = [(-8, 0, 0), (0, 0, 3), (8, 0, 0), (-3, 4, 1), (4, -4, 1)]
        for dx, dy, dz in prove:                     # le tre fiammelle: le ombre si ammorbidiscono da sole
            X, Y, Q = xc + dx, yc + dy, zc + dz
            d = np.sqrt((xx - X) ** 2 + (G - Y) ** 2 + (Q - Z) ** 2)
            cos = np.where(su, Q - Z, Y - G) / np.maximum(d, 1)
            v = np.clip(cos, 0, 1) / (1 + (d / R) ** 2) ** 2
            chiuso = np.zeros((H, W), bool)
            for piede, alto in piani:                # il tavolo fra la fiamma e il punto
                sotto = (Z < alto) & (Q > alto)
                k = np.where(sotto, (Q - alto) / np.maximum(Q - Z, 1e-6), 0)
                qx, qy = X + k * (xx - X), Y + k * (G - Y)
                y0, y1 = piede[:, 1].min(), piede[:, 1].max()
                xs = np.sort(piede[:, 0]); t = np.clip((qy - y0) / (y1 - y0), 0, 1)
                chiuso |= sotto & (qy > y0) & (qy < y1) & (qx > xs[1] + (xs[0] - xs[1]) * t) & (qx < xs[2] + (xs[3] - xs[2]) * t)
            tot += np.where(chiuso, 0, v)
        tot *= forza / len(prove)
        # le ombre per terra piu' morbide; i bordi degli oggetti restano netti
        terra = su & (Z == 0)
        s = CANDELE['terra']
        peso = gaussian_filter(terra.astype(float), s)
        mor = gaussian_filter(np.where(terra, tot, 0), s) / np.maximum(peso, 1e-6)
        tot = np.where(terra, mor, tot)
        r, fa = CANDELE['alone']
        tot += min(1.0, forza) * fa * np.exp(-(((xx - xc) ** 2 + (yy - (yc - zc)) ** 2) / r ** 2))
        out.append(tot)
    return out


PASSO_FIGURE = 8


def per_le_figure(base, finestre, P, scala_luna, luna, fonti, fondi, muro, H, W):
    """la luce addosso a chi cammina, per dove ha i piedi (una media ogni PASSO_FIGURE px): la notte dietro al corpo, la
    luna che lo prende fra i piedi e la testa, i candelabri (di piu' se gli stanno davanti, dalla nostra parte). La
    pagina la mette uguale su tutta la figura (modello.html, luceAddosso): coi soli pixel della stanza i bordi della luce
    sui tavoli le taglierebbero la testa. Torna [la luce, quella in piu' di ogni candelabro]."""
    from scipy.ndimage import gaussian_filter, map_coordinates, uniform_filter1d
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dietro = uniform_filter1d(base, 61, axis=0, origin=30, mode='nearest')
    d = np.clip(yy - muro, 0, None)
    lu = np.zeros((H, W)) if P else uniform_filter1d(luna, 61, axis=0, origin=30, mode='nearest') / scala_luna
    for T in finestre:
        t = gaussian_filter(T, 2.4)
        lu = np.maximum(lu, np.mean([map_coordinates(t, [muro - (z + d / P['lungo']), xx - P['pende'] * d], order=1, cval=0.0)
                                     for z in (4, 16, 30, 44, 58)], 0))
    lu = np.clip(gaussian_filter(lu, 5) * scala_luna, 0, 1)
    dietro = np.maximum(dietro, NOTTE[None, None, :] * ATRIO['figura'])         # anche nel buio chi cammina si legge
    luce = dietro + (np.array(ATRIO['luna'])[None, None, :] - dietro) * lu[..., None]
    lumi = []
    for q in fonti:
        xc, yc, zc, forza, R = q['x'], q['terra'], q['alto'], q['forza'], q['raggio']
        v = 0
        for z in (12, 34, 56):
            dd = np.sqrt((xx - xc) ** 2 + (yy - yc) ** 2 + (zc - z) ** 2)
            v = v + np.clip(0.5 + 0.5 * (yc - yy) / np.maximum(dd, 1), 0.12, 1) / (1 + (dd / R) ** 2) ** 2
        lumi.append(v / 3 * forza * 0.8)
    strati = []
    if lumi:
        tutta = 1 - np.exp(-sum(lumi))
        calda = SPETTRO[None, None, :] - luce
        strati = [calda * (CANDELE['trema'] * tutta * m / np.maximum(sum(lumi), 1e-6))[..., None] for m in lumi]
        luce = luce + calda * tutta[..., None]
    strati = [luce] + strati
    for q in fondi:                                  # sotto un arco: si perde nel buio con quello che ha attorno
        x0, y0, x1, y1 = q['rett']
        t = np.clip((yy - 36 - y0) / float(y1 - y0), 0, 1); t = t * t * (3 - 2 * t)
        t = np.where((xx >= x0) & (xx < x1) & (yy < y1 + 36), 0.04 + 0.96 * t, 1.0)
        strati = [m * t[..., None] for m in strati]
    k = PASSO_FIGURE
    h, w = -(-H // k), -(-W // k)
    out = []
    for m in strati:
        m = np.pad(m, ((0, h * k - H), (0, w * k - W), (0, 0)), mode='edge')
        out.append(np.round(np.clip(m.reshape(h, k, w, k, 3).mean((1, 3)), 0, 1) * 255).astype(np.uint8))
    return out


def piante(zona, P, H, W):
    """(foglie, legno): quanto le piante fuori dalla finestra (`<zona>_vento.png`) fermano la luna, 0-1, una maschera per
    chioma ('fronde': dove finiscono lungo la finestra) per le foglie, una sola per tronchi e rami"""
    from scipy.ndimage import gaussian_filter
    with open(os.path.join(ART, zona + '_vento.json'), encoding='utf-8') as f:
        V = json.load(f)
    q = np.asarray(Image.open(os.path.join(ART, V['file'])).convert('RGB'))
    q = q[:len(q) // 2]                                    # sotto c'e' quello che si vede quando le masse si scostano
    lum = np.array(V['toni'], float) @ np.array([0.3, 0.59, 0.11])
    verdi = lum[V['foglie_da']:]
    idx = q[..., 0].astype(int)
    fitta = np.where(idx >= V['foglie_da'], 1 - 0.75 * np.clip((lum[idx] - verdi.min()) / (np.percentile(verdi, 80) - verdi.min()), 0, 1), 0)
    legno = (q[..., 2] & 4) > 0
    xx = np.mgrid[0:H, 0:W][1]
    lati = [np.clip((xx - x0) / 14.0 + 0.5, 0, 1) * np.clip((x1 - xx) / 14.0 + 0.5, 0, 1) for x0, x1 in P['fronde']]
    out = []
    for m in (fitta * ~legno, fitta * legno):
        M = np.zeros((H, W)); M[V['y']:V['y'] + q.shape[0], V['x']:V['x'] + q.shape[1]] = m
        out.append(gaussian_filter(M, 1.1))
    return [out[0] * m for m in lati], np.clip(out[1] * sum(lati), 0, 1)


def fronde(zona, base, luna, dove, P, LUNA, forza, H, W, muro):
    """le ombre delle foglie nella luna per terra: per ogni chioma quanto resta della luce (la pagina le moltiplica sopra
    lo strato della notte e le muove con le masse di fuori fra 'da' e 'a'); quelle dei tronchi sono gia' nella luna, ferme"""
    parti = piante(zona, P, H, W)[0]
    om = proietta(dove, muro, P, H, W, extra=parti)[1:]
    voci, tele, x = [], [], 0
    piena = base + (LUNA[None, None, :] - base) * luna[..., None]
    for m, (da, a) in zip(om, P['fronde']):
        s = np.clip(m * P['forza_fronde'], 0, 0.95) * np.clip(luna / max(1e-6, forza) * 3, 0, 1)
        r = (base + (LUNA[None, None, :] - base) * (luna * (1 - s))[..., None]) / np.maximum(piena, 1e-6)
        r = np.round(np.clip(r, 0, 1) * 255).astype(np.uint8)
        yy_, xx_ = np.nonzero((r < 254).any(2))
        b = (max(0, xx_.min() - 6), max(0, yy_.min() - 6), min(W, xx_.max() + 7), min(H, yy_.max() + 7))
        t = r[b[1]:b[3], b[0]:b[2]]
        voci.append({'x': int(b[0]), 'y': int(b[1]), 'w': t.shape[1], 'h': t.shape[0], 'ax': x, 'ay': 0, 'da': da, 'a': a}); tele.append(t)
        x += t.shape[1]
    tela = np.full((max(t.shape[0] for t in tele), x, 3), 255, np.uint8)
    for v, t in zip(voci, tele):
        tela[:t.shape[0], v['ax']:v['ax'] + t.shape[1]] = t
    Image.fromarray(tela).save(os.path.join(ART, zona + '_fronde.png'), optimize=True)
    return {'file': zona + '_fronde.png', 'voci': voci}, om


def notte_atrio(zona, prove):
    from scipy.ndimage import gaussian_filter
    sys.path.insert(0, QUI)
    import casa_interni as ci
    C = ATRIO
    mappa = np.asarray(Image.open(os.path.join(ART, zona + '.png')).convert('RGB'))
    H, W = mappa.shape[:2]
    passi = np.asarray(Image.open(os.path.join(ART, zona + '_passi.png')).convert('RGBA'))[..., 3] > 127
    # la riga del pavimento e le finestre: dal json della stanza (casa_interni.py, casa_stanze.py, casa_corridoi.py)
    with open(os.path.join(ART, zona + '.json'), encoding='utf-8') as f:
        interno = json.load(f).get('interno')
    # 'chiaro': lo strato tante volte piu' chiaro (i corridoi: le loro piastrelle sono piu' scure del marmo dell'atrio)
    chiaro = interno.get('chiaro', 1.0) if interno else 1.0
    lo, hi = C['luce']['lo'] * chiaro, C['luce']['hi'] * chiaro
    F = aperto(passi, C['luce']['sigma'])
    t = np.clip((F - C['luce']['f0']) / (C['luce']['f1'] - C['luce']['f0']), 0, 1)
    livello = lo + (hi - lo) * t * t * (3 - 2 * t)
    if interno:
        muro, finestre = interno['muro'], interno['finestre']
    else:
        muro = ci.ATRIO['muro']
        finestre = [['pezzi/casa/interni/%s.png' % n, None, y, x] for n, x, y in ci.SUL_MURO]
    # la parete di fondo un poco piu' chiara del buio dei bordi (i quadri si leggono), raccordata col pavimento
    su = np.clip((muro + 40 - np.arange(H)) / 80.0, 0, 1)[:, None]
    su = su * su * (3 - 2 * su)
    livello = np.maximum(livello, C['parete'] * chiaro * su)
    # i muri ai lati e davanti (v216, casa_interni.muri_carta): anche il loro disegno si legge; la luce cresce entrando
    # nel muro, il pavimento resta com'era
    if interno and 'varchi' in interno:
        from scipy.ndimage import distance_transform_edt
        fuori = ~ci.dentro_muri(H, W, interno['varchi'])
        if interno.get('stanza'):                   # i muri disegnati di scorcio: il pavimento e' questo riquadro
            x0, y0, x1, y1 = interno['stanza']
            fuori = np.ones((H, W), bool); fuori[y0:y1, x0:x1] = False
            for v0, v1 in ([interno['varchi']['sotto']] if 'sotto' in interno['varchi'] else []):
                fuori[y1:, v0:v1] = False
        m = np.clip(distance_transform_edt(fuori) / 18.0, 0, 1)
        livello += (np.maximum(livello, C['muri'] * min(1.0, chiaro)) - livello) * m * m * (3 - 2 * m)
    # sotto un ballatoio (casa_rampa.py): piu' buio contro la parete, e sfuma andando avanti: [x0, x1, y0, y1, quanto]
    for x0, x1, y0, y1, k in (interno or {}).get('sotto', []):
        yy, xx = np.mgrid[0:H, 0:W]
        t = np.clip((yy - y0) / float(y1 - y0), 0, 1); t = t * t * (3 - 2 * t)
        v = np.clip((xx - x0) / 60.0 + 0.5, 0, 1) * np.clip((x1 - xx) / 60.0 + 0.5, 0, 1); v = v * v * (3 - 2 * v)
        livello = livello * (1 - (1 - k) * (1 - t) * v * (yy >= y0 - 80) * np.clip((yy - y0 + 80) / 30.0, 0, 1))
    base = NOTTE[None, None, :] * livello[..., None]
    luna = np.zeros((H, W))
    vetri = np.zeros((H, W), bool)
    aperte = []                                     # quello che lascia passare la luna, finestra per finestra
    yy, xx = np.mgrid[0:H, 0:W]
    for fin in finestre:
        terra, zona_luna = muro, None
        if fin[0] == 'mappa':                      # una finestra disegnata nella mappa (i corridoi): il suo riquadro
            bx0, by0, bx1, by1 = fin[1:5]        # e i suoi vetri dalla maschera che casa_corridoi.py ha scritto
            tutti = np.asarray(Image.open(os.path.join(ART, interno['vetri'])).convert('RGBA'))[..., 3] > 127
            v, x0, y = tutti[by0:by1, bx0:bx1], bx0, by0
        else:
            f, x0, y = fin[0], fin[1], fin[2]
            if f not in C['finestre']:
                continue
            if len(fin) > 3 and isinstance(fin[3], dict):   # una stanza a piu' piani (casa_scale.py): la riga del suo
                terra, zona_luna = fin[3]['muro'], fin[3]['zona']     # pavimento e fin dove arriva
            im = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))
            if x0 is None:
                x0 = fin[3] - im.shape[1] // 2
            v = vetri_finestra(im)
        vy, vx = np.nonzero(v)
        vetri[vy + y, vx + x0] = True
        gx0, gx1 = x0 + vx.min(), x0 + vx.max()
        # per terra: la finestra proiettata (inclinata a destra con la profondita'), piu' debole lontano dal muro
        if interno and interno.get('luna'):         # la finestra grande: coi suoi riquadri, i mobili le fanno ombra
            T = apertura(fin[0], H, W, x0, y)
            if T is None:
                T = np.zeros((H, W)); T[vy + y, vx + x0] = 1
            aperte.append(T)
            P = interno['luna']
            if P.get('fronde'):                     # i tronchi fuori fanno ombra anche loro, e non si muovono
                T = T * (1 - np.clip(piante(zona, P, H, W)[1] * P['forza_fronde'] * 1.5, 0, 0.95))
            luna = np.maximum(luna, proietta(T, muro, P, H, W)[0])
            alone = gaussian_filter(T, 14)
            luna = np.maximum(luna, interno['luna'].get('alone', 0.5) * alone / max(1e-6, alone.max()))
            continue
        d = yy - terra
        dentro = (d >= 0) & (d < C['lungo']) & (xx >= gx0 + C['pende'] * d) & (xx <= gx1 + C['pende'] * d)
        m = np.where(dentro, (1 - np.clip(d / C['lungo'], 0, 1)) ** 1.5, 0.0)
        m = gaussian_filter(m, C['sfuma'] * (1.5 if zona_luna else 1))      # corta com'e', coi lati netti pare un riquadro
        if zona_luna:                               # la luce si ferma dove finisce il piano (una ringhiera, un gradino)
            z = np.zeros((H, W), np.uint8)
            cv2.fillPoly(z, [np.array(zona_luna, np.int32)], 1)
            m *= gaussian_filter(z.astype(float), 5)
        luna = np.maximum(luna, m)
        alone = np.zeros((H, W)); alone[vy + y, vx + x0] = 1
        luna = np.maximum(luna, 0.7 * gaussian_filter(alone, 16) / max(1e-6, gaussian_filter(alone, 16).max()))
    if interno and interno.get('luna_lato'):        # la finestra sul muro di sinistra
        P = interno['luna_lato']
        T = (np.asarray(Image.open(os.path.join(ART, interno['vetri'])).convert('RGBA'))[..., 3] > 127).astype(float)
        vetri |= T > 0
        alone = gaussian_filter(T, 14)
        luna = np.maximum(luna_lato(P, T, H, W), P.get('alone', 0.45) * alone / alone.max())
    for x0, x1, k in (interno or {}).get('fuori', []):   # un'uscita all'aperto in basso: la notte entra dal varco e sfuma
        d = H - 1 - yy
        m = np.where((xx >= x0 - 0.22 * d) & (xx <= x1 - 0.08 * d), np.clip(1 - d / 190.0, 0, 1) ** 1.4, 0.0)
        luna = np.maximum(luna, k * gaussian_filter(m, 13, mode='nearest'))
    forza = interno.get('forza', C['forza']) if interno else C['forza']
    scala_luna = forza / max(1e-6, luna.max())
    luna = np.clip(luna * scala_luna, 0, 1)
    LUNA = np.array(C['luna'])
    luce = base + (LUNA[None, None, :] - base) * luna[..., None]
    # le candele accese: la luce blu sopra la luna
    import fiamme_spettro as fs
    with open(os.path.join(ART, zona + '_pezzi.json'), encoding='utf-8') as f:
        pz = json.load(f)['pezzi']
    fonti = fs.fonti(zona, pz)
    tremi = []
    if fonti:
        cose = interno.get('cose') or (interno.get('luna') or {}).get('cose', [])
        lumi = candele(fonti, cose, pz, interno.get('fondi', []), TERRE.get(zona, []), muro, H, W)
        tutta = 1 - np.exp(-sum(lumi))
        prima = luce
        # dove la luna e' gia' piu' chiara la candela non toglie niente
        blu = np.maximum(SPETTRO[None, None, :] - prima, 0)
        luce = prima + blu * tutta[..., None]
        for m, q in zip(lumi, fonti):                # quanto si alza la luce quando la fiamma e' piu' viva: attorno a
            v = np.clip(1 - np.hypot(xx - q['x'], yy - (q['terra'] - q['alto'])) / CANDELE['trema_fin'], 0, 1)   # lei,
            w = tutta * m / np.maximum(sum(lumi), 1e-6) * v * v * (3 - 2 * v)                 # e sfuma nel nulla
            tremi.append(blu * (CANDELE['trema'] * w)[..., None])
    # i passaggi chiusi (per ora) si perdono nel buio verso il bordo della mappa, sfumati: [x del bordo, x dove finisce
    # il buio, y0, y1 del vano]
    for xb, xf, y0, y1 in (interno or {}).get('chiusi', []):
        t = np.clip((xx - xb) / float(xf - xb), 0, 1); t = t * t * (3 - 2 * t)
        v = np.clip((yy - y0) / 16.0 + 1, 0, 1) * np.clip((y1 - yy) / 16.0 + 1, 0, 1); v = v * v * (3 - 2 * v)
        luce = luce * (1 - 0.93 * (1 - t) * v)[..., None]
    # i passaggi in fondo (sotto un arco): quello che si vede di la', dentro il vano, si perde nel buio verso l'alto;
    # l'arco (il pezzo coi suoi pixel) resta come la parete
    for q in (interno or {}).get('fondi', []):
        x0, y0, x1, y1 = q['rett']
        f, px, py = q['pezzo']
        a = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))[..., 3] > 0
        arco = np.zeros((H, W), bool); arco[py:py + a.shape[0], px:px + a.shape[1]] = a
        t = np.clip((yy - y0) / float(y1 - y0), 0, 1); t = t * t * (3 - 2 * t)
        v = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1) & ~arco
        luce = np.where(v[..., None], luce * (0.04 + 0.96 * t)[..., None], luce)
        tremi = [np.where(v[..., None], m * (0.04 + 0.96 * t)[..., None], m) for m in tremi]
    luce[vetri] = 1.0
    alto = np.round(np.clip(luce, 0, 1) * 255).astype(np.uint8)
    # sotto la luce, una accanto all'altra, quella in piu' di ogni candelabro (il tremolio), come i lumi del giardino
    voci, tele, ax, ay, alta = [], [], 0, H, 0
    for m in tremi:
        m[vetri] = 0
        m = np.round(np.clip(np.minimum(m, 1 - np.clip(luce, 0, 1)), 0, 1) * 255).astype(np.uint8)
        ys, xs = np.nonzero(m.max(2) >= 1)
        t = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        if ax + t.shape[1] > max(W, 1100):
            ax, ay, alta = 0, ay + alta, 0
        voci.append({'x': int(xs.min()), 'y': int(ys.min()), 'w': t.shape[1], 'h': t.shape[0], 'ax': ax, 'ay': ay})
        tele.append(t); ax += t.shape[1]; alta = max(alta, t.shape[0])
    # e in fondo, piccola, la luce addosso a chi cammina (le stanze coi mobili illuminati)
    figure, strisce = None, []
    if aperte or fonti or (interno and interno.get('figure')):
        strisce = per_le_figure(base, aperte, interno.get('luna'), scala_luna, luna, fonti, interno.get('fondi', []), muro, H, W)
        h, w = strisce[0].shape[:2]
        figure = {'ay': ay + alta, 'w': w, 'h': h, 'n': len(strisce), 'passo': PASSO_FIGURE}
        alta += h
    tela = np.zeros((ay + alta, max([W] + [v['ax'] + v['w'] for v in voci] + [m.shape[1] * len(strisce) for m in strisce]), 3),
                    np.uint8)
    for i, m in enumerate(strisce):
        tela[figure['ay']:figure['ay'] + m.shape[0], i * m.shape[1]:(i + 1) * m.shape[1]] = m
    tela[:H, :W] = alto
    for v, t in zip(voci, tele):
        tela[v['ay']:v['ay'] + v['h'], v['ax']:v['ax'] + v['w']] = t
    Image.fromarray(tela).save(os.path.join(ART, zona + '_notte.png'), optimize=True)
    ramo = None
    if interno and interno.get('luna', {}).get('fronde'):
        T = np.zeros((H, W)); T[vetri] = 1
        ramo, _ = fronde(zona, base, luna, T, interno['luna'], LUNA, forza, H, W, muro)
        a = np.asarray(Image.open(os.path.join(ART, ramo['file'])).convert('RGB')).astype(float) / 255
        for v in ramo['voci']:                      # per l'anteprima: le fronde ferme
            z = luce[v['y']:v['y'] + v['h'], v['x']:v['x'] + v['w']]
            z *= a[v['ay']:v['ay'] + v['h'], v['ax']:v['ax'] + v['w']]
    dati = {'_nota': 'Scritto da strumenti/livelli/notte.py: non toccare a mano.', 'file': zona + '_notte.png',
            'w': W, 'h': H, 'alzo': list(ALZO), 'lumi': voci, 'nebbia': None,
            'fuori': [int(v) for v in np.round(NOTTE * lo * 255)]}
    if ramo:
        dati['fronde'] = ramo
    if figure:
        dati['figure'] = figure
    if fonti:                                        # le fiammelle, candelabro per candelabro (uno per ogni voce di lumi)
        dati['spettri'] = [{'x': q['x'], 'y': int(round(q['terra'] - q['alto'])), 'piede': q['piede'], 'cime': q['cime']}
                           for q in fonti]
    with open(os.path.join(ART, zona + '_notte.json'), 'w') as f:
        json.dump(dati, f)
    L = alto.astype(int)
    salti = (np.abs(np.diff(L, axis=0)).max(2) * ~(vetri[1:] | vetri[:-1])).max(), \
        (np.abs(np.diff(L, axis=1)).max(2) * ~(vetri[:, 1:] | vetri[:, :-1])).max()
    print('notte', zona, alto.shape, 'salto massimo fra pixel vicini (righe, colonne):', salti)
    if prove:
        anteprima(np.clip(luce, 0, 1), prove, zona)


def main():
    args = sys.argv[1:]
    zona = ZONA
    if args[:1] == ['--zona']:
        zona, args = args[1], args[2:]
    prove = args[0] if args else None
    if zona not in FUORI:
        return notte_atrio(zona, prove)
    mappa = np.asarray(Image.open(os.path.join(ART, zona + '.png')).convert('RGB'))
    H, W = mappa.shape[:2]
    pezzi = json.load(open(os.path.join(ART, zona + '_pezzi.json')))['pezzi']
    yy, xx = np.mgrid[0:H, 0:W]
    # la luce della scena: chiara dove il prato e' aperto, buia verso i bordi, senza confini
    passi = np.asarray(Image.open(os.path.join(ART, zona + '_passi.png')).convert('RGBA'))[..., 3] > 127
    with open(os.path.join(ART, zona + '.json'), encoding='utf-8') as f:
        J = json.load(f)
    for x0, y0, x1, y1 in J.get('aperto', []):     # la piscina: non ci si cammina, ma la luna ci arriva
        passi[y0:y1, x0:x1] = True
    F = aperto(passi, LUCE['sigma'])
    t = np.clip((F - LUCE['f0']) / (LUCE['f1'] - LUCE['f0']), 0, 1)
    livello = LUCE['lo'] + (LUCE['hi'] - LUCE['lo']) * t * t * (3 - 2 * t)
    base = NOTTE[None, None, :] * livello[..., None]
    peso = np.zeros((H, W))
    tremi = []                                     # la luce in piu' di ogni lume, per il tremolio
    vetri = np.zeros((H, W), bool)
    lumi = []
    for p in pezzi:
        if p[0] not in LUMI: continue
        terra_r, terra_f, alone_r, alone_f, trema = LUMI[p[0]]
        im = np.asarray(Image.open(os.path.join(ART, p[0])).convert('RGBA'))
        x0, y0 = p[1] - p[3], p[2] - p[4]
        v = vetro_di(im)
        vy, vx = np.nonzero(v)
        gx, gy = x0 + vx.mean(), y0 + vy.mean()
        vetri[np.clip(vy + y0, 0, H - 1), np.clip(vx + x0, 0, W - 1)] = True
        dt = np.hypot(xx - p[1], (yy - p[2]) / SCHIACCIA)          # per terra, dal piede
        da = np.hypot(xx - gx, yy - gy)                              # l'alone, dal vetro
        w = np.maximum(campana(dt, terra_r, terra_f), campana(da, alone_r, alone_f))
        w[w < 0.004] = 0                       # oltre, la luce del lume non cambia neanche un livello
        peso = np.maximum(peso, w)
        R = 2.4 * max(terra_r, alone_r)
        bx0, by0 = int(max(0, min(p[1] - R, gx - R))), int(max(0, min(p[2] - R * SCHIACCIA, gy - R)))
        bx1, by1 = int(min(W, max(p[1] + R, gx + R) + 1)), int(min(H, max(p[2] + R * SCHIACCIA, gy + R) + 1))
        tremi.append((p[0], trema, (bx0, by0, bx1, by1), w))
        lumi.append({'pezzo': p[0], 'vetro': [round(float(gx), 1), round(float(gy), 1)], 'piede': [p[1], p[2]]})
    if J.get('luna_acqua'):                        # attorno alla luna riflessa l'acqua e' piu' chiara, e sfuma
        lx, ly = J['luna_acqua']
        k = campana(np.hypot((xx - lx) / 1.0, (yy - ly) / 1.2), 96, 1.0)[..., None]
        base = base + (np.array([0.80, 0.90, 1.0])[None, None, :] - base) * 0.42 * k
    # la luce calda dei lumi sopra la luna (dove si sovrappongono la piu' forte), i vetri bianchi
    luce = base + (CALDA[None, None, :] - base) * peso[..., None]
    luce[vetri] = 1.0
    alto = np.round(luce * 255).astype(np.uint8)
    # i tremolii: la luce calda in piu' (fino a 'trema' della distanza dal pieno), solo nel riquadro del lume
    pezzi_t, ws = [], 0
    for nome, trema, (bx0, by0, bx1, by1), w in tremi:
        piu = (CALDA[None, None, :] - luce[by0:by1, bx0:bx1]) * (trema * w[by0:by1, bx0:bx1] / w.max())[..., None]
        piu[vetri[by0:by1, bx0:bx1]] = 0
        pezzi_t.append((nome, (bx0, by0), np.round(np.clip(piu, 0, 1) * 255).astype(np.uint8)))
        ws += bx1 - bx0
    ht = max(t[2].shape[0] for t in pezzi_t)
    tela = np.zeros((H + ht, max(W, ws), 3), np.uint8)
    tela[:H, :W] = alto
    x = 0
    voci = []
    for (nome, (bx0, by0), t), lu in zip(pezzi_t, lumi):
        tela[H:H + t.shape[0], x:x + t.shape[1]] = t
        voci.append(dict(lu, x=bx0, y=by0, w=t.shape[1], h=t.shape[0], ax=x, ay=H, trema=LUMI[nome][4]))
        x += t.shape[1]
    Image.fromarray(tela).save(os.path.join(ART, zona + '_notte.png'), optimize=True)
    dati = {'_nota': 'Scritto da strumenti/livelli/notte.py: non toccare a mano.', 'file': zona + '_notte.png',
            'w': W, 'h': H, 'alzo': list(ALZO), 'lumi': voci, 'nebbia': dict(NEBBIA, **FUORI[zona], **({'meno': [q + [0.62] for q in J['vino']['rett']]} if J.get('vino') else {})),
            'fuori': [int(v) for v in np.round(NOTTE * LUCE['lo'] * 255)]}   # fuori dalla mappa
    with open(os.path.join(ART, zona + '_notte.json'), 'w') as f:
        json.dump(dati, f)
    print('notte', tela.shape, 'lumi', [(v['pezzo'].split('/')[-1], v['vetro']) for v in voci])
    # nessun confine: fuori dai vetri, fra due pixel vicini la luce cambia al massimo di pochi livelli
    L = alto.astype(int)
    salti = np.maximum(np.abs(np.diff(L, axis=0)).max(2)[:, :] * ~(vetri[1:] | vetri[:-1]), 0).max(), \
        (np.abs(np.diff(L, axis=1)).max(2) * ~(vetri[:, 1:] | vetri[:, :-1])).max()
    print('salto massimo fra pixel vicini (righe, colonne):', salti)
    if prove:
        anteprima(alto.astype(float) / 255, prove, zona)


def anteprima(luce, out, zona=ZONA):
    """la scena (mappa e pezzi, come scena.py) col giorno a sinistra e la notte a destra"""
    os.makedirs(out, exist_ok=True)
    m = Image.open(os.path.join(ART, zona + '.png')).convert('RGBA')
    pezzi = json.load(open(os.path.join(ART, zona + '_pezzi.json')))['pezzi']
    for p in sorted(pezzi, key=lambda q: q[2]):
        im = Image.open(os.path.join(ART, p[0])).convert('RGBA')
        m.alpha_composite(im, (p[1] - p[3], p[2] - p[4]))
    g = np.asarray(m.convert('RGB')).astype(float) / 255
    A = np.array(ALZO) / 255
    n = g * luce
    n = 1 - (1 - n) * (1 - A)
    notte = np.round(n * 255).astype(np.uint8)
    Image.fromarray(notte).save(os.path.join(out, 'notte.png'))
    o = Image.new('RGB', (g.shape[1] * 2 + 8, g.shape[0]), (255, 255, 255))
    o.paste(m.convert('RGB'), (0, 0)); o.paste(Image.fromarray(notte), (g.shape[1] + 8, 0))
    o.save(os.path.join(out, 'giorno_notte.png'))


if __name__ == '__main__':
    main()
