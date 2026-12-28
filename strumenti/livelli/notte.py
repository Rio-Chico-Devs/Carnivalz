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

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
ZONA = 'casa_arrivo'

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
ATRIO = {'luce': {'sigma': 70, 'f0': 0.12, 'f1': 0.85, 'lo': 0.26, 'hi': 0.56}, 'parete': 0.40, 'muri': 0.52,
         'finestre': ['pezzi/casa/interni/finestra_viola.png', 'pezzi/casa/interni/finestra_oro.png',
                      'pezzi/casa/interni/finestra_arco.png'],
         'luna': [0.80, 0.88, 1.0], 'lungo': 300, 'pende': 0.36, 'forza': 0.9, 'sfuma': 12}


def vetri_finestra(p):
    """i vetri di una finestra: i grigio-azzurri chiari dentro il telaio"""
    r, g, b = (p[..., i].astype(int) for i in range(3))
    return (p[..., 3] > 0) & (b >= r) & (b > 90) & (g > 80)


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


def fronde(zona, base, luna, dove, P, LUNA, forza, H, W, muro):
    """le ombre delle chiome nella luna per terra: per ognuna quanto resta della luce (la pagina le moltiplica sopra
    lo strato della notte e le muove col vento di fuori)"""
    from scipy.ndimage import gaussian_filter
    with open(os.path.join(ART, zona + '_vento.json'), encoding='utf-8') as f:
        V = json.load(f)
    q = np.asarray(Image.open(os.path.join(ART, V['file'])).convert('RGB'))
    lum = np.array(V['toni'], float) @ np.array([0.3, 0.59, 0.11])
    verdi = lum[V['foglie_da']:]
    idx = q[..., 0].astype(int)
    fitta = np.where(idx >= V['foglie_da'], 1 - 0.75 * np.clip((lum[idx] - verdi.min()) / (np.percentile(verdi, 80) - verdi.min()), 0, 1), 0)
    M = np.zeros((H, W)); M[V['y']:V['y'] + q.shape[0], V['x']:V['x'] + q.shape[1]] = fitta
    M = gaussian_filter(M, 1.1)
    xx = np.mgrid[0:H, 0:W][1]
    lati = P['fronde']                              # dove finisce ogni chioma lungo la finestra
    parti = []
    for x0, x1 in lati:
        m = np.clip((xx - x0) / 14.0 + 0.5, 0, 1) * np.clip((x1 - xx) / 14.0 + 0.5, 0, 1)
        parti.append(M * m)
    om = proietta(dove, muro, P, H, W, extra=parti)[1:]
    voci, tele, x = [], [], 0
    piena = base + (LUNA[None, None, :] - base) * luna[..., None]
    for m in om:
        s = np.clip(m * P['forza_fronde'], 0, 0.95) * np.clip(luna / max(1e-6, forza) * 3, 0, 1)
        r = (base + (LUNA[None, None, :] - base) * (luna * (1 - s))[..., None]) / np.maximum(piena, 1e-6)
        r = np.round(np.clip(r, 0, 1) * 255).astype(np.uint8)
        yy_, xx_ = np.nonzero((r < 254).any(2))
        b = (max(0, xx_.min() - 6), max(0, yy_.min() - 6), min(W, xx_.max() + 7), min(H, yy_.max() + 7))
        t = r[b[1]:b[3], b[0]:b[2]]
        voci.append({'x': int(b[0]), 'y': int(b[1]), 'w': t.shape[1], 'h': t.shape[0], 'ax': x, 'ay': 0}); tele.append(t)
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
        m = np.clip(distance_transform_edt(~ci.dentro_muri(H, W, interno['varchi'])) / 18.0, 0, 1)
        livello += (np.maximum(livello, C['muri']) - livello) * m * m * (3 - 2 * m)
    base = NOTTE[None, None, :] * livello[..., None]
    luna = np.zeros((H, W))
    vetri = np.zeros((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W]
    for fin in finestre:
        if fin[0] == 'mappa':                      # una finestra disegnata nella mappa (i corridoi): il suo riquadro
            bx0, by0, bx1, by1 = fin[1:5]        # e i suoi vetri dalla maschera che casa_corridoi.py ha scritto
            tutti = np.asarray(Image.open(os.path.join(ART, interno['vetri'])).convert('RGBA'))[..., 3] > 127
            v, x0, y = tutti[by0:by1, bx0:bx1], bx0, by0
        else:
            f, x0, y = fin[0], fin[1], fin[2]
            if f not in C['finestre']:
                continue
            im = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))
            if x0 is None:
                x0 = fin[3] - im.shape[1] // 2
            v = vetri_finestra(im)
        vy, vx = np.nonzero(v)
        vetri[vy + y, vx + x0] = True
        gx0, gx1 = x0 + vx.min(), x0 + vx.max()
        # per terra: la finestra proiettata (inclinata a destra con la profondita'), piu' debole lontano dal muro
        if interno and interno.get('luna'):         # la finestra grande: coi suoi riquadri, i mobili le fanno ombra
            T = np.zeros((H, W)); T[vy + y, vx + x0] = 1
            luna = np.maximum(luna, proietta(T, muro, interno['luna'], H, W)[0])
            alone = gaussian_filter(T, 14)
            luna = np.maximum(luna, interno['luna'].get('alone', 0.5) * alone / max(1e-6, alone.max()))
            continue
        d = yy - muro
        dentro = (d >= 0) & (d < C['lungo']) & (xx >= gx0 + C['pende'] * d) & (xx <= gx1 + C['pende'] * d)
        m = np.where(dentro, (1 - np.clip(d / C['lungo'], 0, 1)) ** 1.5, 0.0)
        luna = np.maximum(luna, gaussian_filter(m, C['sfuma']))
        alone = np.zeros((H, W)); alone[vy + y, vx + x0] = 1
        luna = np.maximum(luna, 0.7 * gaussian_filter(alone, 16) / max(1e-6, gaussian_filter(alone, 16).max()))
    forza = interno.get('forza', C['forza']) if interno else C['forza']
    luna = np.clip(luna * forza / max(1e-6, luna.max()) * 1.0, 0, 1)
    LUNA = np.array(C['luna'])
    luce = base + (LUNA[None, None, :] - base) * luna[..., None]
    # i passaggi chiusi (per ora) si perdono nel buio verso il bordo della mappa, sfumati: [x del bordo, x dove finisce
    # il buio, y0, y1 del vano]
    for xb, xf, y0, y1 in (interno or {}).get('chiusi', []):
        t = np.clip((xx - xb) / float(xf - xb), 0, 1); t = t * t * (3 - 2 * t)
        v = np.clip((yy - y0) / 16.0 + 1, 0, 1) * np.clip((y1 - yy) / 16.0 + 1, 0, 1); v = v * v * (3 - 2 * v)
        luce = luce * (1 - 0.93 * (1 - t) * v)[..., None]
    luce[vetri] = 1.0
    alto = np.round(np.clip(luce, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(alto).save(os.path.join(ART, zona + '_notte.png'), optimize=True)
    ramo = None
    if interno and interno.get('luna', {}).get('fronde'):
        T = np.zeros((H, W)); T[vetri] = 1
        ramo, _ = fronde(zona, base, luna, T, interno['luna'], LUNA, forza, H, W, muro)
        a = np.asarray(Image.open(os.path.join(ART, ramo['file'])).convert('RGB')).astype(float) / 255
        for v in ramo['voci']:                      # per l'anteprima: le fronde ferme
            z = luce[v['y']:v['y'] + v['h'], v['x']:v['x'] + v['w']]
            z *= a[v['ay']:v['ay'] + v['h'], v['ax']:v['ax'] + v['w']]
    dati = {'_nota': 'Scritto da strumenti/livelli/notte.py: non toccare a mano.', 'file': zona + '_notte.png',
            'w': W, 'h': H, 'alzo': list(ALZO), 'lumi': [], 'nebbia': None,
            'fuori': [int(v) for v in np.round(NOTTE * lo * 255)]}
    if ramo:
        dati['fronde'] = ramo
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
    if zona != ZONA:
        return notte_atrio(zona, prove)
    mappa = np.asarray(Image.open(os.path.join(ART, ZONA + '.png')).convert('RGB'))
    H, W = mappa.shape[:2]
    pezzi = json.load(open(os.path.join(ART, ZONA + '_pezzi.json')))['pezzi']
    yy, xx = np.mgrid[0:H, 0:W]
    # la luce della scena: chiara dove il prato e' aperto, buia verso i bordi, senza confini
    passi = np.asarray(Image.open(os.path.join(ART, ZONA + '_passi.png')).convert('RGBA'))[..., 3] > 127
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
    Image.fromarray(tela).save(os.path.join(ART, ZONA + '_notte.png'), optimize=True)
    dati = {'_nota': 'Scritto da strumenti/livelli/notte.py: non toccare a mano.', 'file': ZONA + '_notte.png',
            'w': W, 'h': H, 'alzo': list(ALZO), 'lumi': voci, 'nebbia': NEBBIA,
            'fuori': [int(v) for v in np.round(NOTTE * LUCE['lo'] * 255)]}   # fuori dalla mappa
    with open(os.path.join(ART, ZONA + '_notte.json'), 'w') as f:
        json.dump(dati, f)
    print('notte', tela.shape, 'lumi', [(v['pezzo'].split('/')[-1], v['vetro']) for v in voci])
    # nessun confine: fuori dai vetri, fra due pixel vicini la luce cambia al massimo di pochi livelli
    L = alto.astype(int)
    salti = np.maximum(np.abs(np.diff(L, axis=0)).max(2)[:, :] * ~(vetri[1:] | vetri[:-1]), 0).max(), \
        (np.abs(np.diff(L, axis=1)).max(2) * ~(vetri[:, 1:] | vetri[:, :-1])).max()
    print('salto massimo fra pixel vicini (righe, colonne):', salti)
    if prove:
        anteprima(alto.astype(float) / 255, prove)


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
