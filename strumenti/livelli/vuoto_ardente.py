"""Il Vuoto Ardente, la campagna di Jerah: il livello finale (data/events.json, docs/mappe.md "Il Vuoto Ardente").
Rifatto a dicembre 2026 (Bru: "piatta e poco interessante, banale, senza sfida, poco strutturato, la sabbia e'
terribile, si vede troppo il fatto di usare un'immagine"). Ogni luogo e' una sagoma sospesa nell'abisso (vuoto_terra.py)
con dislivelli, strozzature e ponti; il vuoto attorno e' il colore di fuori mappa ('fondo' nella zona), come nella base.
Le sfide (modello.html, "le prove del Vuoto"): 'crolli' le lastre che cedono sotto i piedi, 'vampe' le bocche di fuoco a
ritmo, 'torce' da accendere passando e il 'cancello' che si apre quando ardono tutte; chi cade o si scotta riparte
dall'ultimo punto sicuro. Nella sala degli specchi certi specchi portano a un altro (uscite nella stessa zona).

  /usr/bin/python3 -I strumenti/livelli/vuoto_ardente.py [cartella_anteprime] [zona ...]       (circa 1 minuto)
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_stanze as cs                         # noqa: E402
import caverna as cv                             # noqa: E402
import meridia as md                             # noqa: E402
import vuoto_terra as vt                         # noqa: E402
from vuoto_scene import STANZE, LEGAMI, SEGNAPOSTO  # noqa: E402

NOTA = 'Scritto da strumenti/livelli/vuoto_ardente.py: non toccare a mano.'
ART = vt.ART
SEGN = 'pezzi/vuoto/segnaposto/'
cs.SEGNAPOSTO.update(SEGNAPOSTO)
TINTE = {'fuoco': [255, 140, 70], 'brace': [255, 92, 56], 'lume': [255, 206, 150]}
ALTA = 118                                       # quanto scende nel buio la parete sotto il bordo
CENERE = ('biglietteria', 'carro', 'escrescenza', 'cappello_palo')
TONI = {
    'osso': [(70, 52, 46), (128, 106, 86), (150, 126, 102), (166, 142, 114), (192, 168, 134)],
    'notte': [(24, 19, 24), (44, 36, 42), (54, 44, 50), (64, 53, 58), (86, 72, 74)],
    'palco': [(38, 20, 20), (78, 42, 34), (94, 52, 40), (108, 62, 46), (136, 82, 58)],
    'nere': [(18, 14, 18), (38, 31, 36), (47, 38, 43), (56, 46, 50), (78, 64, 66)],
}


def pavimento(nome, H, W, seme, calma=None):
    if nome == 'sabbia':
        return vt.sabbia(H, W, seme, calma)
    if nome == 'carbone':
        return vt.carbone(H, W, seme)
    if nome in ('osso', 'notte'):
        return vt.lastre(H, W, seme, TONI[nome])
    if nome in ('palco', 'nere'):
        return vt.tavole(H, W, seme, TONI[nome])
    if nome == 'grata':
        return vt.tessere(H, W, ('grata_1', 'grata_2'), 0.8, (92, 52, 34)) * 0.86
    if nome == 'scacchi':
        return vt.tessere(H, W, ('scacchi_vortice',), 0.5, (50, 24, 28))
    raise ValueError(nome)


def zona(arg):
    nome, prove = arg
    S = STANZE[nome]
    W, H, seme = S['W'], S['H'], S['seme'] * 100
    fuori = S.get('fuori', True)                         # all'aperto: isole di sabbia; se no una sala con le pareti
    M = vt.abisso(H, W, seme)
    col = vt.Colonne(seme + 7, W)
    terra = vt.sagoma(S['terra'], H, W)
    if fuori and not S.get('diritta'):
        terra = col.blocchi(vt.storta(terra, seme + 10, *S.get('mossa', (14, 5))))
    alti = []                                            # i rialzi: (maschera, altezza)
    for forme, h in S.get('rialzi', []):
        m = vt.sagoma(forme, H, W)
        m = col.blocchi(vt.storta(m, seme + 20 + len(alti), 9, 4) if fuori else m)
        alti.append((m & np.roll(terra, -h, 0) & terra, h))
    pieno = terra.copy()
    # ---- l'orizzonte e le mura stanno dietro alla terra
    if S.get('orizzonte'):
        t = vt.pz('orizzonte')[:156, 2:-2].copy(); hh, ww = t.shape[:2]
        t[:, 170:216] = t[:, 122:168]; t[:, 806:850] = t[:, 756:800]          # senza le punte delle guglie
        x0, y0 = S['orizzonte'][0] - ww // 2, S['orizzonte'][1]
        xs = np.abs(np.arange(ww) - ww / 2) / (ww / 2); ys = np.arange(hh)
        a = np.clip((1 - xs) / 0.42, 0, 1); b = np.clip(ys / 110.0, 0, 1)
        f = (a * a * (3 - 2 * a))[None, :] * (b * b * (3 - 2 * b))[:, None]
        lum = t[..., :3].mean(2); cil = np.zeros((hh, ww), bool); cil[40:, 410:610] = True
        t[..., :3] = (t[..., :3] * np.array([0.86, 0.62, 0.62])).astype(np.uint8)
        vt.incolla(M, t, x0, y0, forza=np.where(cil & (lum < 80), np.minimum(1, f * 1.6), f))
        pieno[:y0 + 150] = False; terra = terra & pieno
    # ---- la terra
    M0 = M.copy()
    if fuori:
        if not S.get('sospesa'):
            vt.faccia(M, terra, col, ALTA, perde=True)
    muro = np.zeros((H, W), bool)
    G = pavimento(S['pavimento'], H, W, seme + 30)
    for mat, forme in S.get('terreno', []):
        m = vt.sagoma(forme, H, W)
        if mat in ('carbone', 'sabbia'):
            m = vt.storta(m, seme + 41, 12, 5)
        G2 = pavimento(mat, H, W, seme + 31)
        G[m] = G2[m]
        if mat == 'carbone':                             # la sabbia che finisce sulla crosta: un filo d'ombra
            G[ndimage.binary_dilation(m, iterations=3) & ~m] *= 0.8
    for tap in S.get('tappeti', []):                     # i motivi dei fogli dentro una cornice, mai a tutta stanza
        nomi, (x0, y0, x1, y1), forza = tap[:3]
        t = vt.tessere(y1 - y0, x1 - x0, nomi, forza) * (tap[3] if len(tap) > 3 else 0.8)
        mm = np.ones((y1 - y0, x1 - x0), bool)
        if len(tap) > 4:                                 # tondo
            yy, xx = np.mgrid[0:y1 - y0, 0:x1 - x0]
            mm = ((xx - (x1 - x0) / 2) / ((x1 - x0) / 2)) ** 2 + ((yy - (y1 - y0) / 2) / ((y1 - y0) / 2)) ** 2 <= 1
        d = ndimage.distance_transform_edt(np.pad(mm, 1))[1:-1, 1:-1]
        t[d <= 9] = (74, 24, 26); t[d <= 6] = (176, 126, 66); t[d <= 4] = (120, 82, 46); t[d <= 2] = (40, 20, 20)
        G[y0:y1, x0:x1][mm] = t[mm]
    if S.get('ruedo'):
        cx, cy = S['ruedo']; q = vt.pz('ruedo_quarto')
        su = np.concatenate([q[:, ::-1], q], 1); t = np.concatenate([su, su[::-1]], 0).astype(float)
        m = t[..., 3] > 0; med = np.array([150, 70, 48])
        t[..., :3] = med + (t[..., :3] - med) * 0.62
        vt.incolla(G, t, cx - t.shape[1] // 2, cy - t.shape[0] // 2)
        g = vt.sabbia(H, W, seme + 33)                   # la sabbia ha coperto a chiazze il disegno del ruedo
        k = vt.rumore(seme + 34, H, W, 150, 90) > 0.56
        k = ndimage.binary_opening(k, iterations=3); G[k] = g[k] * 0.94
    if not fuori:                                        # le pareti prima, poi il pavimento
        muro = vt.pareti(M, terra, S.get('muro', 'muro_spine'))
        if S.get('gradinate'):
            gradinate(M, terra, muro, S)
    M[terra] = G[terra]
    if fuori:
        o = vt.orlo(M, terra, col, seme + 50, S.get('orlo', 11))
    else:
        cor = vt.cornice(M, terra, muro)
    cammina = terra.copy()
    for (x0, y0, x1, y1) in S.get('chiuso', []):
        cammina[y0:y1, x0:x1] = False
    if fuori:
        cammina &= ndimage.distance_transform_edt(np.pad(terra, 1, mode='edge'))[1:-1, 1:-1] > 9
    else:
        su = terra.copy()
        for i in range(1, 11):
            su &= np.vstack([np.ones((i, W), bool), terra[:-i]])
        cammina &= su & (ndimage.distance_transform_edt(np.pad(terra, 1, mode='edge'))[1:-1, 1:-1] > 8)
    # ---- i rialzi
    scale = [(x0, y0, x1, y1) for x0, y0, x1, y1 in S.get('scale', [])]
    for i, (m, h) in enumerate(alti):
        base = terra & ~m
        vt.ombra(M, m | (vt.sotto(m, h) > 0), 16, 10, 0.66, base)
        f = vt.faccia(M, m, col, h)
        g2 = pavimento(S.get('sopra', S['pavimento']), H, W, seme + 60 + i)
        M[m] = g2[m] * (1.05 if fuori else 1.0)
        vt.orlo(M, m, col, seme + 70 + i, 8)
        cammina[f | ndimage.binary_dilation(f, np.ones((9, 1)))] = False
        bordo = m & (ndimage.distance_transform_edt(m) <= 9)
        cammina[bordo] = False
        cammina[ndimage.binary_dilation(m, iterations=5) & ~m] = False
    for (x0, y0, x1, y1) in scale:
        vt.scala(M, x0, x1, y0, y1)
        cammina[y0 - 14:y1 + 12, x0 + 4:x1 - 4] = True
        cammina[y0 - 4:y1, x0 - 8:x0 + 4] = False; cammina[y0 - 4:y1, x1 - 4:x1 + 8] = False
    # ---- i ponti e le lastre che cedono
    for i, (x0, y0, x1, y1, v) in enumerate(S.get('ponti', [])):
        vt.ponte(M, (x0, y0, x1, y1), seme + 80 + i, v == 'v')
        pieno[y0:y1, x0:x1] = True
        if v == 'v':
            cammina[y0 - 14:y1 + 14, x0 + 7:x1 - 7] = True
        else:
            cammina[y0 + 7:y1 - 4, x0 - 14:x1 + 14] = True
    if S.get('travi'):
        travi(M, cammina, pieno, S)
    suolo = terra | pieno_travi(S, H, W)
    crolli = []
    for (xa, ya), (xb, yb) in S.get('vie', []):          # una fila di lastre da un punto a terra a un altro
        n = int(np.hypot(xb - xa, yb - ya)); P = [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n) for i in range(n + 1)]
        nel = [i for i, (x, y) in enumerate(P) if not suolo[int(y), int(x)]]
        a, b = max(0, nel[0] - 4), min(n, nel[-1] + 4)
        passo = 1 / max(abs(xb - xa) / n / 66, abs(yb - ya) / n / 46); q = max(1, int(np.ceil((b - a) / passo)))
        fila = [P[int(round(a + (b - a) * (j + 0.5) / q))] for j in range(q)]
        crolli += [[int(round(x)), int(round(y))] for x, y in fila]
        for x, y in fila:
            x, y = int(x), int(y); cammina[max(0, y - 25):y + 25, max(0, x - 35):x + 35] = True
        for i in range(max(0, a - 34), min(n, b + 34) + 1):
            x, y = int(P[i][0]), int(P[i][1]); cammina[y - 9:y + 9, x - 14:x + 14] = True
    S['crolli'] = crolli
    if crolli:                                           # dove, sotto la lastra, c'e' terra ferma: li' non si cade
        q = np.zeros((H, W, 4), np.uint8); q[ndimage.binary_erosion(suolo, iterations=4, border_value=1)] = 255
        Image.fromarray(q).save(os.path.join(ART, nome + '_solido.png')); S['solido'] = nome + '_solido.png'
    # ---- la luce che cala verso i bordi (sfumata, segue la sagoma)
    d = ndimage.distance_transform_edt(np.pad(terra | muro, 1, mode='edge'))[1:-1, 1:-1]
    k = np.clip(d / (S.get('sfuma', 80)), 0, 1); k = 0.66 + 0.34 * k * k * (3 - 2 * k)
    k = ndimage.gaussian_filter(k, 16)
    M[terra] = (M * k[..., None])[terra]
    if not fuori:                                        # ai piedi della parete l'ombra morbida
        g = ndimage.gaussian_filter(muro.astype(float), (10, 5))
        M[terra] = (M * (1 - 0.55 * np.clip(g, 0, 1))[..., None])[terra]
    # ---- le mura della plaza
    if S.get('mura'):
        x0, y0 = S['mura'][0] - 505, S['mura'][1]
        t = vt.pz('mura_porta'); a = np.clip(np.minimum(np.arange(1010), 1009 - np.arange(1010)) / 210.0, 0, 1)
        a = a * a * (3 - 2 * a)
        q = t.astype(float); q[..., :3] *= (0.16 + 0.84 * a)[None, :, None] * np.array([0.94, 0.84, 0.82])
        m = np.zeros((H, W), bool); m[y0:y0 + 362, x0:x0 + 1010] = t[..., 3] > 0
        vt.ombra(M, m, 10, 12, 0.6, terra & ~m)
        vt.incolla(M, q, x0, y0)
        cammina[ndimage.binary_dilation(m, iterations=9)] = False; pieno |= m
    # ---- gli oggetti
    pezzi, ostacoli = [], []
    os.makedirs(os.path.join(ART, SEGN), exist_ok=True)
    for num, x, y in S.get('segnaposto', []):
        w, h, dove = SEGNAPOSTO[num][2:5]
        f = SEGN + 'segnaposto_%03d.png' % num
        Image.fromarray(cs.blocco(num, w, h, dove)).save(os.path.join(ART, f))
        pezzi.append([f, x, y, w // 2, h - 1])
        ostacoli.append((x - w // 2 + 2, y - min(36, max(8, h // 3)), x + w // 2 - 2, y + 3))
    for item in S.get('oggetti', []):
        n, x, y = item[:3]; come = item[3] if len(item) > 3 else TIPI.get(n, 'in_piedi')
        t = vt.pz(n); h, w = t.shape[:2]
        if come == 'in_piedi':
            vt.ombra_pezzo(M, t[..., 3] > 0, x, y, terra)
            f = vt.GV + n + ('_s' if n in CENERE and fuori else '') + '.png'
            pezzi.append([f, x, y, w // 2, h - 1])
            ostacoli.append((x - int(w * 0.4), y - min(30, max(8, h // 4)), x + int(w * 0.4), y + 3))
        else:                                            # per terra o sulla parete
            if n == 'porta_membrana':                    # dietro la membrana il buio, non la barrera
                M[y - 90:y - 2, x - 66:x + 66] = (34, 18, 22)
            vt.incolla(M, t, x - w // 2, y - h)
    for x0, y0, x1, y1 in ostacoli:
        cammina[max(0, y0):y1, max(0, x0):x1] = False
    for (x, y) in [v[:2] for v in S.get('vampe', [])]:   # la bocca di fuoco: la bruciatura e la crepa accesa
        bocca(M, x, y)
    us = {kk: md.uscita(S, kk, u) for kk, u in S['uscite'].items()}
    for kk, u in us.items():
        if S['uscite'][kk][0] in ('porta', 'dentro'):
            x0, y0, x1, y1 = u['rett']; cammina[y0:y1 + 14, x0:x1] = True
    for r in S.get('portali', []):                       # uno specchio che porta a un altro
        x0, y0, x1, y1 = r['rett']; cammina[y0:y1 + 10, x0:x1] = True
    lab, n = ndimage.label(cammina)
    px, py = S['partenza']
    M = np.clip(np.round(M), 0, 255).astype(np.uint8)
    if prove:
        os.makedirs(prove, exist_ok=True)
        s = Image.fromarray(M).convert('RGBA')
        for (x, y) in S.get('crolli', []):
            t = Image.open(os.path.join(ART, vt.GV, 'lastra.png')); s.alpha_composite(t, (x - 32, y - 22))
        for p in sorted(pezzi + [[vt.GV + 'torcia.png', x, y, 8, 61] for x, y in S.get('torce', [])], key=lambda q: q[2]):
            t = Image.open(os.path.join(ART, p[0])).convert('RGBA')
            q = Image.new('RGBA', s.size); q.paste(t, (p[1] - p[3], p[2] - p[4])); s.alpha_composite(q)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        s.alpha_composite(lei.crop((0, 0, 40, 74)), (px - 20, py - 72))
        s.convert('RGB').save(os.path.join(prove, nome + '.png'))
        vv = np.asarray(s.convert('RGB')).copy(); c = cammina & (lab == lab[py, px])
        vv[c] = (vv[c] * 0.6 + np.array([0, 200, 90]) * 0.4).astype(np.uint8)
        for u in us.values():
            x0, y0, x1, y1 = u['rett']; vv[y0:y1, x0:x1] = (0, 220, 255)
        Image.fromarray(vv).save(os.path.join(prove, nome + '_passi.png'))
    guai = []
    if not lab[py, px]:
        guai.append('partenza chiusa')
    ok = lab == lab[py, px]
    for kk, u in us.items():
        x0, y0, x1, y1 = u['rett']; ex, ey = u['entrata']
        if not ok[y0:y1, x0:x1].any() and not S.get('portali'):
            guai.append(kk + ' irraggiungibile')
        if not cammina[ey, ex]:
            guai.append(kk + ' arrivo chiuso %s' % (u['entrata'],))
    for r in S.get('portali', []):
        ok = ok | (lab == lab[r['entrata'][1], r['entrata'][0]])
        if not cammina[r['entrata'][1], r['entrata'][0]]:
            guai.append('portale chiuso %s' % r['entrata'])
    for t in S.get('torce', []):
        x, y = t
        if not ok[max(0, y - 40):y + 40, max(0, x - 40):x + 40].any():
            guai.append('torcia lontana %s' % (t,))
    if guai:
        return nome, guai, None
    salva(nome, S, M, ok, pezzi, terra, muro)
    return nome, [], us


TIPI = {k: 'terra' for k in ('monete', 'merci', 'scala_terra', 'botola', 'cenere_1', 'cenere_2', 'petalo_1', 'petalo_2',
                             'sbarre', 'specchi_ingresso', 'arcate_nervi', 'porta_membrana', 'arco_balcone', 'finestra_lume')}


def bocca(M, x, y):
    """la bocca di fuoco per terra: il bruciato a chiazza e la crepa con la brace"""
    H, W = M.shape[:2]
    yy, xx = np.mgrid[-22:23, -40:41]
    r = np.random.default_rng(x * 31 + y)
    a = np.arctan2(yy / 0.55, xx); d = np.hypot(xx, yy / 0.55)
    raggio = 26 + 6 * np.sin(a * 3 + r.random() * 6) + 4 * np.sin(a * 7 + r.random() * 6)
    for m, c, f in ((d < raggio, vt.CARB[1], 0.72), (d < raggio * 0.72, vt.CARB[0], 0.9)):
        q = M[y - 22:y + 23, x - 40:x + 41]; q[m] = q[m] * (1 - f) + np.array(c) * f
    q = M[y - 22:y + 23, x - 40:x + 41]
    for i in range(5):
        an = i * 1.256 + r.random() * 0.6; px, py = 0.0, 0.0
        for s in range(int(raggio.mean() * 0.62)):
            px += np.cos(an); py += np.sin(an) * 0.55; an += (r.random() - 0.5) * 0.5
            iy, ix = int(22 + py), int(40 + px)
            q[iy, ix] = vt.BRACE[2 if s < 6 else 1 if s < 12 else 0]
    q[20:25, 36:45] = np.where((d[20:25, 36:45] < 5)[..., None], vt.BRACE[1], q[20:25, 36:45])


def pieno_travi(S, H, W):
    t = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in S.get('travi', []):
        t[y0:y1, x0:x1] = True
    for (x0, y0, x1, y1, v) in S.get('ponti', []):
        t[y0:y1, x0:x1] = True
    return t


FERRO = np.array([(16, 13, 17), (32, 27, 33), (48, 42, 49), (66, 58, 65), (104, 92, 98)], float)
RUGGINE = np.array([(58, 30, 26), (88, 44, 32), (124, 62, 40)], float)


def travi_lontane(M, S):
    """altre travi molto piu' giu', piu' piccole e quasi spente: si capisce quanto e' alto"""
    H, W = M.shape[:2]
    r = np.random.default_rng(S['seme'] + 7); yy, xx = np.mgrid[0:H, 0:W]
    b = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy))
    for i, (x0, y0, x1, y1) in enumerate(S.get('travi_lontane', [])):
        L = np.hypot(x1 - x0, y1 - y0); ux, uy = (x1 - x0) / L, (y1 - y0) / L
        lu = (xx - x0) * ux + (yy - y0) * uy; tr = (yy - y0) * ux - (xx - x0) * uy
        lungo = (lu > 0) & (lu < L)
        k = 0.62 * np.clip(b / 140.0, 0, 1) * np.clip(np.minimum(lu, L - lu) / 90.0, 0, 1)
        croce = np.abs((lu / 26.0) % 2 - 1) * 16                       # il traliccio, sotto l'ala
        for m, c in ((np.abs(tr) < 6, FERRO[1]), (np.abs(tr + 5) < 1.2, FERRO[3]), (np.abs(tr - 5) < 1, FERRO[0]),
                     ((tr > 6) & (tr < 24) & ((np.abs(tr - 7 - croce) < 1.3) | (np.abs(tr - 23 + croce) < 1.3)), FERRO[1]),
                     ((tr >= 22) & (tr < 25), FERRO[1])):
            q = (m & lungo) * k; M += (c - M) * q[..., None]


def travi(M, cammina, pieno, S):
    """le travi di ferro dell'ossatura: lamiere rivettate una dopo l'altra, l'ala alzata ai lati, la ruggine dove
    l'acqua e' colata, le piastre coi bulloni dove si incrociano; sotto il bordo davanti il traliccio che si perde"""
    H, W = M.shape[:2]; F, R = FERRO, RUGGINE
    travi_lontane(M, S)
    t = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in S['travi']:
        t[y0:y1, x0:x1] = True
    for (x0, y0, x1, y1) in S['travi']:                  # il traliccio, sotto il bordo davanti
        lar = x1 - x0 >= y1 - y0; alto = 46 if lar else 30
        for i in range(alto):
            if y1 + i >= H: break
            a = np.clip((alto - i) / 26.0, 0, 1); xs = np.arange(x0, x1)
            c = np.repeat(F[0][None], x1 - x0, 0); v = np.zeros(x1 - x0)
            if i < 5: c[:] = F[1] if i else F[0]; v[:] = 1
            elif lar:
                p = (xs - x0) % 56; d = abs(i - 5); g = d * 28 / 36.0
                z = (np.abs(p - g) < 1.8) | (np.abs(p - (56 - g)) < 1.8); v[z] = 1; c[z] = F[2]
                z = (np.abs(p - g + 2) < 0.9) | (np.abs(p - (56 - g) + 2) < 0.9); v[z] = 1; c[z] = F[3]
                z = p < 4; v[z] = 1; c[z] = F[1]; c[p == 0] = F[3]
                if 34 <= i < 40: v[:] = 1; c[:] = F[2] if i == 34 else F[1]
            else:
                p = xs - x0; z = (np.abs(p - (x1 - x0) / 2) < 5) | (i > 22); v[z] = 1; c[z] = F[1]
            f = t[y1 + i, x0:x1]; q = (v * a * ~f)[:, None]
            M[y1 + i, x0:x1] = M[y1 + i, x0:x1] * (1 - q) + c * q
    rug = vt.rumore(S['seme'] + 31, H, W, 26, 13) * 0.7 + vt.rumore(S['seme'] + 32, H, W, 7, 5) * 0.3
    for n, (x0, y0, x1, y1) in enumerate(sorted(S['travi'], key=lambda q: (q[2] - q[0] >= q[3] - q[1], q[3]))):
        lar = x1 - x0 >= y1 - y0; w, h = x1 - x0, y1 - y0
        r = np.random.default_rng(S['seme'] * 100 + n)
        yy, xx = np.mgrid[0:h, 0:w]
        u, v, L, D = (xx, yy, w, h) if lar else (yy, xx, h, w)          # u lungo la trave, v di traverso
        q = np.repeat(F[2][None], w * h, 0).reshape(h, w, 3)
        p = 0
        while p < L:                                                   # le lamiere
            l = int(r.integers(46, 84)); z = (u >= p) & (u < p + l)
            k = r.random()
            q[z] = F[2] + (F[3] - F[2]) * (0.0 if k < 0.55 else 0.35)
            if k > 0.82:                                               # la lamiera mandorlata
                q[z & ((u // 2 + v) % 7 == 0) & ((u // 2 - v) % 14 < 7)] = F[3]
            elif k < 0.18:                                             # la grata: sotto si vede il buio
                g = z & (v > 11) & (v < D - 12) & (u > p + 5) & (u < p + l - 6) & (u % 8 < 5)
                q[g] = F[0]; q[g & (u % 8 == 0)] = F[1]
            q[(u == p)] = F[0]; q[(u == p + 1)] = F[3]; p += l
        g = rug[y0:y1, x0:x1]                                           # la ruggine, a chiazze di tre toni
        for so, c in ((0.60, R[0]), (0.66, R[1]), (0.735, R[2])):
            q[(g > so) & (v > 8) & (v < D - 9)] = c
        for vv, c in ((0, F[4]), (1, F[3]), (7, F[1]), (8, F[3]), (D - 9, F[1]), (D - 8, F[3]), (D - 2, F[1]), (D - 1, F[0])):
            q[v == vv] = c
        for vv in (4, D - 5):                                          # i rivetti sulle due ali
            z = (np.abs(v - vv) <= 1) & (u % 14 < 3); q[z] = F[1]
            q[(v >= vv - 1) & (v <= vv) & (u % 14 < 2)] = F[4]
        M[y0:y1, x0:x1] = q; pieno[y0:y1, x0:x1] = True
    T = S['travi']
    for i, a in enumerate(T):                                          # le piastre dove due travi si toccano
        for b in T[i + 1:]:
            x0, y0, x1, y1 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
            if x1 - x0 < 20 or y1 - y0 < 20: continue
            w, h = x1 - x0, y1 - y0; yy, xx = np.mgrid[0:h, 0:w]
            taglio = np.minimum(xx, w - 1 - xx) + np.minimum(yy, h - 1 - yy)
            z = taglio > 6; q = M[y0:y1, x0:x1]
            q[z] = F[2] + (F[3] - F[2]) * 0.6
            q[z & ((yy == 1) | (xx == 1) | ((taglio <= 8) & (xx + yy < (w + h) / 2)))] = F[4]
            q[z & ((yy >= h - 2) | (xx >= w - 2) | ((taglio <= 8) & (xx + yy > (w + h) / 2)))] = F[0]
            for by in (9, h // 2, h - 11):
                for bx in (9, w // 2, w - 11):
                    if by == h // 2 and bx == w // 2: continue
                    q[by - 1:by + 3, bx - 1:bx + 3] = F[1]; q[by - 1:by + 2, bx - 1:bx + 2] = F[3]; q[by - 1:by + 1, bx - 1:bx + 1] = F[4]
    cammina |= ndimage.distance_transform_edt(np.pad(t, 1, mode='edge'))[1:-1, 1:-1] > 6


def gradinate(M, terra, muro, S):
    """sopra la barrera le gradinate dell'anello, file di arcate scure sempre piu' in alto, finche' il buio le
    prende; qualche brace fra i posti"""
    H, W = terra.shape
    piede = np.where(terra.any(0), terra.argmax(0), -1)
    cima = np.where((piede > 150) & muro.any(0), piede - 128, -1)
    f = np.where(cima >= 0, cima, 0).astype(float)
    r = np.random.default_rng(5)
    for x in range(W):
        if cima[x] < 0:
            continue
        for i in range(1, 262):
            y = int(f[x]) - i + 14
            if y < 0 or muro[y, x] or terra[y, x]:
                continue
            fila, u = divmod(i, 27); a = max(0.0, 1 - i / 258.0) ** 1.4
            c = (104, 46, 40) if u < 5 else (150, 80, 58) if u == 5 else (52, 24, 26)
            if u > 6 and (x + fila * 13) % 34 < 5: c = (74, 34, 32)
            if 9 < u < 12 and r.random() < 0.012: c = (232, 132, 62); a = min(1, a * 1.6)
            M[y, x] = M[y, x] * (1 - a) + np.array(c) * a


def salva(nome, S, M, ok, pezzi, terra, muro):
    H, W = ok.shape
    Image.fromarray(M).save(os.path.join(ART, nome + '.png'), optimize=True)
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    for f, v in (('_fiori', {'fiori': []}), ('_pezzi', {'pezzi': sorted(pezzi, key=lambda q: q[2])})):
        with open(os.path.join(ART, nome + f + '.json'), 'w') as g:
            json.dump(dict({'_nota': NOTA}, **v), g)
    meta = {'_nota': NOTA, 'nome': S['titolo'], 'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'partenza': list(S['partenza']),
            'verso': list(S['verso']), 'nuvole': False, 'fondo': list(vt.FONDO),
            'stanze': [{'nome': S['titolo'], 'rett': [0, 0, W, H]}],
            # le braci che salgono dall'abisso
            'aria': {'densita': 1.5, 'vento': [3, -15], 'colore': [255, 146, 70], 'base': 0.6, 'luce': 0.2,
                     'massimo': 0.85, 'seme': 11, 'grandi': True}}
    prova = {k: S[k] for k in ('crolli', 'solido', 'vampe', 'torce', 'cancello') if S.get(k)}
    if prova:
        meta['prove'] = prova
    if S.get('luci'):
        yy, xx = np.mgrid[0:H, 0:W]
        g = np.where(terra, 1.0, 0.0)
        d = vt.sotto(np.flipud(terra), 150)[::-1]         # sulla parete la luce sale dal pavimento e si spegne
        g = np.where(muro, np.clip(1 - d / 130.0, 0, 1), g)
        Image.fromarray(np.round(255 * g).astype(np.uint8), 'L').save(os.path.join(ART, nome + '_luce.png'))
        buio = dict(cv.BUIO, ambiente=S.get('ambiente', [150, 112, 104]), morbida=True,
                    anelli=[[0.6, 0.7], [1.0, 0.36]], tremolio={'forza': 0.16, 'freq': [1.1, 2.6, 4.9]})
        for k in ('giorno', 'nebbia'):
            buio.pop(k, None)
        buio['luci'] = [{'x': x, 'y': y, 'r': r, 'colore': TINTE[t], 'fase': round((i * 0.381) % 1, 3)}
                        for i, (x, y, r, t) in enumerate(S['luci'])]
        meta.update(luce=nome + '_luce.png', grotta=True, buio=buio)
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)


def figure():
    """le figure delle prove: la lastra che cede, la vampa (10 fotogrammi), la fiammella delle torce (6)"""
    r = np.random.default_rng(3)
    # la lastra: 64x44 la cima, 16 di spessore
    t = np.zeros((62, 64, 4))
    m = np.zeros((62, 64), bool)
    prof = np.round(2 + 1.5 * np.sin(np.arange(64) / 5.0) + r.integers(0, 2, 64)).astype(int)
    for x in range(64):
        a = max(prof[x], 6 - x, x - 57); m[a:44 - max(0, 5 - x, x - 58), x] = True
    col = vt.Colonne(12, 64)
    top = vt.lastre(62, 64, 8, [tuple(c) for c in vt.CARB], 30, 21, 0.3)
    t[..., :3] = top; t[m, 3] = 255
    f = np.zeros((62, 64, 3)); ff = vt.faccia(f, m, col, 16)
    t[ff, :3] = f[ff]; t[ff, 3] = 255
    d = ndimage.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    s = d > 7; t[s, :3] = vt.SABBIA[3]; yy, xx = np.mgrid[0:62, 0:64]
    for n, (y0, a, b) in enumerate(((13, 10, 40), (20, 22, 54), (27, 12, 34), (33, 30, 52))):
        z = s & (yy == y0 + np.round(1.6 * np.sin(xx / 9.0 + n)).astype(int)) & (xx > a) & (xx < b)
        t[z, :3] = vt.SABBIA[4]; t[np.roll(z, 1, 0) & s, :3] = vt.SABBIA[1]
    b = m & ~np.roll(m, 1, 0); t[b, :3] = vt.CARB[4]
    cr = [(20, 6), (22, 10), (21, 14), (25, 18), (30, 21), (31, 26), (36, 30), (35, 36), (38, 42)]
    for (x0, y0), (x1, y1) in zip(cr, cr[1:]):           # la crepa che avverte: questa lastra cede
        for i in range(8):
            t[y0 + (y1 - y0) * i // 8, x0 + (x1 - x0) * i // 8, :3] = vt.BRACE[1]
            t[y0 + (y1 - y0) * i // 8, x0 + (x1 - x0) * i // 8 + 1, :3] = vt.CARB[0]
    Image.fromarray(t.astype(np.uint8)).save(os.path.join(ART, vt.GV, 'lastra.png'))
    Image.fromarray(fuoco(44, 108, 10, 1.0, 0.74, 34, (235, 335), (0.24, 0.42), 6.6, 4.6)).save(os.path.join(ART, vt.GV, 'vampa.png'))
    Image.fromarray(fuoco(18, 26, 6, 0.6, None, 24, (46, 78), (0.22, 0.40), 3.3, 1.5)).save(os.path.join(ART, vt.GV, 'fiammella.png'))
    for n in CENERE:
        Image.fromarray(vt.insabbia(n)).save(os.path.join(ART, vt.GV, n + '_s.png'))
    guglie()


FUOCO = [(132, 30, 24), (206, 62, 28), (240, 124, 38), (252, 196, 84), (255, 243, 196)]


def fuoco(w, h, n, dura, spegne, quante, su, vita, raggio, sparso):
    """una fiamma a fotogrammi: le lingue nascono alla bocca, salgono, si stringono e si staccano; dal calore i cinque
    toni netti. spegne = a che punto smette di nascere (la vampata); None = gira in tondo (la torcia)"""
    r = np.random.default_rng(12)
    P = [(r.random() * (spegne or dura), r.normal(0, sparso), r.uniform(*su), r.uniform(*vita), r.uniform(0.7, 1.15) * raggio,
          r.random() * 6.28, r.uniform(0.5, 1.0)) for _ in range(quante * (3 if spegne else 1))]
    out = np.zeros((h, w * n, 4), np.uint8); yy, xx = np.mgrid[0:h, 0:w]
    for k in range(n):
        t = dura * (k + 0.5) / n; calore = np.zeros((h, w))
        for (t0, x0, v, vi, ra, fa, on) in P:
            for giro in ((0,) if spegne else (-dura, 0)):
                e = (t - t0 - giro) / vi
                if not 0 <= e <= 1: continue
                forte = min(1.0, 0.45 + (t0 / 0.16) * 0.55) if spegne else 1.0
                y = h - 3 - v * vi * forte * (e - 0.22 * e * e)
                x = w / 2 - 0.5 + x0 * (1 - 0.45 * e) + on * ra * 0.75 * np.sin(fa + e * 5.0 + t * 7.0) * e
                a = ra * (0.6 + 1.5 * e * (1 - e)) * (1 - e) ** 0.5 * (0.7 + 0.3 * forte)
                if a < 0.8: continue
                b = a * (1.7 + 1.3 * e)
                su_ = np.clip((y - yy) / (b * 2.1), 0, 1)                  # sotto tonda, sopra a punta: una lingua
                pend = on * 1.4 * np.sin(fa + t * 9.0 + (y - yy) / 7.0) * su_ * 2
                aa = np.maximum(a * (1 - su_) ** 0.8, 0.3)
                giu_ = np.clip((yy - y) / (b * 0.75), 0, 1)
                calore += np.clip(1 - ((xx - x - pend) / aa) ** 2, 0, 1) * (1 - su_) * (1 - giu_ ** 2) * (1.0 - 0.62 * e) * (su_ < 1)
        piede = raggio * 0.75 + (h - 1 - yy) * 0.95                       # stretta alla bocca, poi si apre
        calore *= np.clip((piede - np.abs(xx - w / 2 + 0.5)) / 2.5, 0, 1)
        for so, c in zip((0.10, 0.28, 0.85, 1.75, 3.1), FUOCO):
            m = calore > so
            out[:, k * w:(k + 1) * w][m] = c + (255,)
    return out


def guglie():
    """le guglie di carbone del foglio dell'orizzonte, staccate dalla sabbia: oggetti alla misura di Lei"""
    t = vt.pz('orizzonte'); c = t[..., :3].astype(int)
    scuro = (c.max(2) < 86) & (c.max(2) - c.min(2) < 26) & (t[..., 3] > 0)
    for n, (x0, y0, x1, y1) in {'guglia_1': (62, 222, 156, 342), 'guglia_2': (128, 110, 270, 272),
                                'guglia_3': (680, 218, 788, 292), 'guglia_4': (786, 136, 904, 252),
                                'guglia_5': (862, 190, 1002, 344), 'sasso_1': (258, 204, 314, 238),
                                'sasso_2': (632, 224, 676, 264)}.items():
        m = scuro[y0:y1, x0:x1]
        lab, k = ndimage.label(m, np.ones((3, 3)))
        gr = np.bincount(lab.ravel()); gr[0] = 0; big = lab == gr.argmax()
        vic = set(lab[ndimage.binary_dilation(big, iterations=5)].ravel()) - {0}
        m = np.isin(lab, [v for v in vic if gr[v] >= 6]); m = ndimage.binary_fill_holes(m)
        if m.shape[0] > 76:
            alto = ndimage.binary_opening(m, np.ones((21, 1))); q = int(m.shape[0] * 0.5); m[:q] = alto[:q]   # via le righe
            lab, k = ndimage.label(m, np.ones((3, 3))); gr = np.bincount(lab.ravel()); gr[0] = 0; m = gr[lab] >= 6
            m[:q] &= (lab == gr.argmax())[:q]
        ys, xs = np.nonzero(m)
        q = np.dstack([c[y0:y1, x0:x1], m * 255]).astype(np.uint8)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        Image.fromarray(q).save(os.path.join(ART, vt.GV, n + '.png'))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    solo = sys.argv[2:]
    figure()
    vt._P.clear()
    with Pool(4) as p:
        ris = p.map(zona, [(n, prove) for n in (solo or STANZE)], chunksize=1)
    uscite = {}
    for nome, guai, us in ris:
        print(nome, guai or 'ok')
        for k, u in (us or {}).items():
            uscite[(nome, k)] = u
    if any(g for _, g, _ in ris) or solo:
        return
    coll = {}
    for a, b in LEGAMI:
        for da, a_ in ((a, b), (b, a)):
            u, v = uscite[da], uscite[a_]
            coll.setdefault(da[0], []).append({'rett': u['rett'], 'zona': a_[0], 'entrata': list(v['entrata']),
                                               'verso': v['verso']})
    for n, S in STANZE.items():
        for r in S.get('portali', []):
            coll[n].append({'rett': r['rett'], 'zona': n, 'entrata': r['entrata'], 'verso': [0, 1]})
    with open(os.path.join(ART, 'vuoto_collegamenti.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' Le uscite, aggiunte a quelle di costruisci.py.', 'uscite': coll}, f, indent=1,
                  ensure_ascii=False)
    usati = {n: S['titolo'] for S in STANZE.values() for n, _, _ in S.get('segnaposto', [])}
    with open(os.path.join(ART, 'vuoto_segnaposto.json'), 'w') as f:
        json.dump({'_nota': NOTA + ' I segnaposto: gli elementi da procurare.', 'segnaposto': [
            {'numero': n, 'nome': SEGNAPOSTO[n][1], 'stanza': usati[n], 'larghezza': SEGNAPOSTO[n][2],
             'altezza': SEGNAPOSTO[n][3], 'dove': SEGNAPOSTO[n][4]} for n in sorted(usati)]}, f, indent=1,
            ensure_ascii=False)
    print('uscite', sum(len(v) for v in coll.values()))


if __name__ == '__main__':
    main()
