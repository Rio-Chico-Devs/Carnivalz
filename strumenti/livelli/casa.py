# La grande casa (dicembre 2026). Bru, col foglio 42 degli elementi ("ground tiles", "flora & overgrown trees",
# "elementi da giardini da ricchi - 300 anni di abbandono"): "implementiamo questi elementi e cominciamo a creare il
# livello della grande casa, prima la zona di atterraggio che ovviamente poi si deforma come per le pianure".
#
#   /usr/bin/python3 -I strumenti/livelli/casa.py FOGLIO [cartella_anteprime]
#   /usr/bin/python3 -I strumenti/livelli/casa.py --cache FOGLIO CACHE.npz      (solo il ricalco, un minuto)
#   /usr/bin/python3 -I strumenti/livelli/casa.py --da-cache CACHE.npz [cartella_anteprime]
#
# Il foglio e' gia' alla scala del gioco (una statua sul suo piedistallo e' alta 130 px, Lei 74; un lampione 150): si
# ricalca a 1:1 come le stanze della base (base.ricalca: niente sfocature, toni piatti, una tavolozza), poi ogni
# elemento si stacca dal fondo (il blu-grigio uniforme del foglio, tolto per colore) e diventa un pezzo in
# art/livelli/pezzi/casa/. Le piastrelle di terreno (erba col fango, ciuffi, lastre, sentiero, scale, stagno, vasca)
# restano quadrati pieni; la vasca tonda nel foglio e' in quattro quarti staccati: qui sono rimessi insieme.
# Il foglio non e' nel repository (e' di Bru): si committano solo i pezzi.
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                 # noqa: E402
import arrivo as ar               # noqa: E402  il prato torto dell'arrivo (lo stesso delle pianure)
import prato as _prato            # noqa: E402

ART = bs.ART
CART = 'pezzi/casa/'
FONDO = np.array([29, 39, 40])    # il fondo del foglio
SOGLIA_FONDO = 16                 # piu' vicino di cosi' al fondo (somma delle differenze) e' fondo

# nome -> (punti dentro l'elemento, riquadro x0, y0, x1, y1 nel foglio, tipo). Tipo 'terreno': una piastrella piena
# (il piede in alto a sinistra, ci si cammina sopra); 'in_piedi': un pezzo staccato dal fondo, col piede in basso nel
# mezzo; 'acceso': come in_piedi, ma senza l'alone di luce che nel foglio ha attorno (la luce la fa il gioco)
ELEMENTI = {
    # il terreno
    'erba_fango': ([(100, 130)], (20, 48, 188, 220), 'terreno'),
    'ciuffi_1': ([(228, 90)], (193, 52, 265, 126), 'terreno'),
    'ciuffi_2': ([(312, 90)], (276, 53, 348, 128), 'terreno'),
    'ciuffi_3': ([(228, 178)], (192, 139, 264, 216), 'terreno'),
    'ciuffi_4': ([(312, 178)], (272, 141, 351, 216), 'terreno'),
    'lastre': ([(480, 130)], (392, 47, 568, 220), 'terreno'),
    'sentiero_incrocio': ([(694, 130)], (585, 47, 803, 220), 'terreno'),
    'scale_fronte': ([(860, 90)], (818, 45, 907, 131), 'in_piedi'),
    'scale_lato': ([(950, 90)], (908, 45, 991, 131), 'in_piedi'),
    'scale_fronte_2': ([(860, 178)], (818, 134, 906, 222), 'in_piedi'),
    'scale_lato_2': ([(950, 178)], (908, 134, 994, 222), 'in_piedi'),
    'stagno': ([(1080, 130)], (1010, 48, 1152, 220), 'terreno'),
    # la flora
    'albero_viola': ([(110, 360)], (17, 263, 201, 462), 'in_piedi'),
    'salice': ([(280, 370)], (206, 275, 354, 460), 'in_piedi'),
    'siepe_gatto': ([(440, 320)], (390, 267, 494, 370), 'in_piedi'),
    'siepe_cervo': ([(540, 320)], (490, 270, 590, 370), 'in_piedi'),
    'siepe_gatto_seduto': ([(434, 420)], (390, 370, 478, 462), 'in_piedi'),
    'siepe_quadrata': ([(508, 430)], (478, 395, 539, 462), 'in_piedi'),
    'siepe_spirale': ([(600, 430), (625, 330)], (540, 282, 660, 462), 'in_piedi'),
    'roseto_spine': ([(744, 330)], (678, 278, 810, 368), 'in_piedi'),
    'rose': ([(864, 332)], (822, 294, 906, 370), 'in_piedi'),
    'roseto': ([(744, 420)], (678, 376, 809, 461), 'in_piedi'),
    'pianta_larga': ([(958, 330)], (910, 283, 1006, 370), 'in_piedi'),
    'felce': ([(864, 420)], (813, 374, 914, 462), 'in_piedi'),
    'pianta_larga_2': ([(958, 422)], (911, 380, 1004, 462), 'in_piedi'),
    'radici_1': ([(1080, 335)], (1013, 290, 1147, 379), 'in_piedi'),
    'radici_2': ([(1080, 420)], (1015, 374, 1148, 464), 'in_piedi'),
    'radici_3': ([(1247, 330)], (1177, 274, 1317, 378), 'in_piedi'),
    # i giardini da ricchi
    'cancellata': ([(120, 590)], (18, 506, 234, 620), 'in_piedi'),
    'cancello_pilastro': ([(312, 560)], (258, 506, 366, 620), 'in_piedi'),
    'cancellata_cancello': ([(130, 700)], (18, 622, 254, 745), 'in_piedi'),
    'cancello_aperto': ([(316, 690)], (265, 622, 366, 742), 'in_piedi'),
    'lampione': ([(411, 600)], (391, 510, 431, 666), 'in_piedi'),
    'lampione_edera': ([(463, 600)], (443, 510, 483, 666), 'in_piedi'),
    'lampione_acceso': ([(511, 600)], (490, 510, 538, 666), 'acceso'),
    'lampione_acceso_verde': ([(560, 620)], (540, 510, 584, 666), 'sagoma'),
    'lanterna_muro_accesa': ([(625, 565), (593, 540)], (588, 513, 656, 588), 'acceso'),
    'lanterna_muro': ([(600, 615)], (588, 589, 656, 666), 'in_piedi'),
    'lanterna_pietra': ([(412, 705)], (395, 670, 430, 741), 'in_piedi'),
    'lanterna_pietra_2': ([(463, 705)], (444, 670, 482, 742), 'in_piedi'),
    'balaustra_vasi': ([(568, 710)], (498, 670, 637, 742), 'in_piedi'),
    'statua_donna': ([(696, 600)], (670, 511, 722, 646), 'in_piedi'),
    'statua_uomo': ([(756, 600)], (729, 514, 782, 646), 'in_piedi'),
    'statua_angelo': ([(818, 600)], (782, 514, 854, 646), 'in_piedi'),
    'statua_caduta': ([(700, 715)], (670, 655, 730, 739), 'in_piedi'),
    'statua_caduta_2': ([(767, 715)], (737, 656, 798, 739), 'in_piedi'),
    'fontana': ([(895, 690)], (804, 554, 986, 742), 'in_piedi'),
    'balaustra': ([(1018, 535)], (942, 506, 1094, 562), 'in_piedi'),
    'vaso': ([(972, 615)], (942, 569, 1002, 646), 'in_piedi'),
    'vaso_alto': ([(1128, 580)], (1095, 511, 1162, 610), 'in_piedi'),
    'panchina': ([(1050, 590)], (1010, 566, 1090, 610), 'in_piedi'),
    'panchina_rotta': ([(1050, 650)], (1003, 621, 1097, 671), 'in_piedi'),
    'panchina_ferro': ([(1043, 710)], (994, 674, 1092, 738), 'in_piedi'),
    'obelisco': ([(1127, 690)], (1106, 622, 1148, 741), 'in_piedi'),
    'gazebo': ([(1243, 560)], (1161, 394, 1326, 601), 'in_piedi'),
    'mausoleo': ([(1245, 700)], (1162, 606, 1329, 742), 'in_piedi'),
}
LUME = (255, 232, 160)                          # la luce dei lumi accesi (l'alone nel foglio)
LUMI = {'lampione_acceso': (512, 548, 40), 'lanterna_muro_accesa': (625, 565, 36)}   # il vetro acceso, l'alone
# la vasca tonda: i quattro quarti del foglio (x0, y0, x1, y1), rimessi accostati
VASCA = [(1161, 49, 1238, 129), (1247, 49, 1323, 129), (1161, 138, 1238, 217), (1247, 138, 1323, 217)]
# la lanterna verde: il suo metallo ha i colori della sua luce, quindi la testa e' presa dentro la sua sagoma (il
# cappello, la tettoia, la gabbia del vetro, l'anello sotto, l'inizio del palo), il resto come gli altri pezzi
SAGOMA_VERDE = [(558, 512), (562, 512), (563, 520), (571, 522), (576, 529), (577, 534), (573, 535), (572, 554),
                (575, 557), (575, 565), (567, 567), (567, 592), (555, 592), (555, 567), (547, 565), (546, 557),
                (549, 554), (548, 535), (544, 534), (545, 529), (550, 522), (557, 520)]


def fondo_del_foglio(F):
    d = np.abs(F.astype(int) - FONDO).sum(2)
    pieno = cv2.morphologyEx((d >= SOGLIA_FONDO).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    return ~pieno, d


def ricalca_foglio(percorso):
    F = np.asarray(Image.open(percorso).convert('RGB'))
    assert F.shape[:2] == (bs.H, bs.W), F.shape
    R, n = bs.ricalca(F, 'casa_foglio')
    return F, R


def maschere(F):
    """nome -> maschera dell'elemento nel foglio (componenti che toccano i suoi punti, nel suo riquadro)"""
    fondo, d = fondo_del_foglio(F)
    n, et = cv2.connectedComponents((~fondo).astype(np.uint8), connectivity=8)
    out = {}
    for nome, (semi, (x0, y0, x1, y1), tipo) in ELEMENTI.items():
        r = np.zeros(fondo.shape, bool)
        r[y0:y1, x0:x1] = True
        if tipo == 'terreno':
            m = r & ~fondo
            ys, xs = np.nonzero(m)
            m = np.zeros_like(r)
            m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True       # la piastrella piena
        else:
            pieno = ~fondo
            if tipo == 'sagoma':
                sg = Image.new('L', (F.shape[1], F.shape[0]), 0)
                ImageDraw.Draw(sg).polygon(SAGOMA_VERDE, fill=255)
                sotto = np.zeros(fondo.shape, bool); sotto[592:, :] = True
                pieno = ~fondo & ((np.asarray(sg) > 0) | sotto)
                nn, ee = cv2.connectedComponents(pieno.astype(np.uint8), connectivity=8)
            elif tipo.startswith('acceso'):               # l'alone del lume: il fondo piu' un poco della luce
                luce_ = np.array(LUME, float) - FONDO
                u = luce_ / np.linalg.norm(luce_)
                v = F.astype(float) - FONDO
                t = v @ u
                resto = np.linalg.norm(v - t[..., None] * u, axis=-1)
                t = t / np.linalg.norm(luce_)
                cx, cy, ra = LUMI[nome]
                yy, xx = np.mgrid[0:F.shape[0], 0:F.shape[1]]
                cand = (resto < 13) & (t > 0.02) & (t < 0.55) & ((xx - cx) ** 2 + (yy - cy) ** 2 < ra * ra)
                # l'alone e' solo quello che si raggiunge dal fondo passando per l'alone: il metallo dentro il filo
                # scuro del lume (che sulla lanterna verde ha i colori della luce) resta
                alone = ndimage.binary_propagation(fondo & ~cand, mask=fondo | cand) & cand
                pieno = ~fondo & ~alone
                pieno = cv2.morphologyEx(pieno.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)) > 0
                nn, ee = cv2.connectedComponents(pieno.astype(np.uint8), connectivity=8)
            else:
                nn, ee = n, et
            ids = set()
            for x, y in semi:                           # il punto, o il pieno piu' vicino entro 8 px
                fin = ee[y - 8:y + 9, x - 8:x + 9]
                ys_, xs_ = np.nonzero(fin)
                if len(ys_):
                    k = np.argmin((ys_ - 8) ** 2 + (xs_ - 8) ** 2)
                    ids.add(int(fin[ys_[k], xs_[k]]))
            assert ids, nome
            m = np.isin(ee, list(ids)) & r
            # i pezzetti staccati vicini (foglie, edera che pende) entrano se stanno nel riquadro e attaccati a 3 px
            vicino = cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            nn2, ee2, st2, _ = cv2.connectedComponentsWithStats((pieno & r & ~m).astype(np.uint8), connectivity=8)
            for i in range(1, nn2):
                parte = ee2 == i
                if st2[i][4] <= 120 and (parte & vicino).any():
                    m |= parte
            m = np.asarray(m)
        out[nome] = m
    return out


def taglia(R, m):
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    im = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    mm = m[y0:y1, x0:x1]
    im[..., :3][mm] = R[y0:y1, x0:x1][mm]
    im[..., 3][mm] = 255
    return im, (int(x0), int(y0))


# Bru (v162): "le statue e i vari elementi vanno rifiniti meglio per farli blendare meglio con l'ambiente". Attorno ai
# pezzi restava il fondo del foglio, un bordo scuro blu-grigio frastagliato: si toglie (i pixel del bordo color fondo,
# tre giri). Poi i colori verso il giardino: un poco piu' scuri e verdi (la luce sotto il cielo coperto), tranne le
# luci accese dei lumi
GRADO = (0.86, 0.06)              # quanto restano i colori e quanto prendono del verde del prato


def rifinisci(im):
    a = im[..., 3] > 0
    rgb = im[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = np.abs(rgb - FONDO).sum(-1)
    lu = rgb @ np.array([0.3, 0.59, 0.11])
    simile = (d < 34) & (lu < 75) & (g - r >= 4) & (b - r >= 2)       # blu-grigio scuro come il fondo (non il ferro)
    for _ in range(3):
        fuori = np.pad(~a, 1, constant_values=True)
        tocca = ndimage.binary_dilation(fuori, structure=np.ones((3, 3)))[1:-1, 1:-1]
        via = a & tocca & simile
        if not via.any():
            break
        a &= ~via
    lab, n = ndimage.label(a, structure=np.ones((3, 3)))
    if n > 1:
        dim = ndimage.sum(a, lab, np.arange(1, n + 1))
        a &= np.isin(lab, 1 + np.nonzero(dim >= 6)[0])
    out = np.zeros_like(im)
    luce = ((r > 190) & (g > 168) & (r - b > 25)) | ((g > 200) & (g - b > 18))     # il vetro acceso dei lumi
    k, t = GRADO
    verde = np.array(PRATO_CASA['base'], float)
    gr = np.clip(np.rint(rgb * k + verde * t), 0, 255).astype(np.uint8)
    out[..., :3] = np.where(luce[..., None], im[..., :3], gr)
    out[..., 3] = np.where(a, 255, 0)
    out[~a, :3] = 0
    return out


def vasca(R):
    parti = [R[y0:y1, x0:x1] for x0, y0, x1, y1 in VASCA]
    su = np.concatenate([parti[0], parti[1]], 1)
    giu = np.concatenate([parti[2], parti[3]], 1)
    t = np.concatenate([su, giu], 0)
    return np.dstack([t, np.full(t.shape[:2], 255, np.uint8)])


def scrivi_pezzi(F, R):
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    ms = maschere(F)
    elenco = {}
    for nome, m in ms.items():
        im, (x, y) = taglia(R, m)
        tipo = ELEMENTI[nome][2]
        if tipo != 'terreno':
            im = rifinisci(im)
            ys, xs = np.nonzero(im[..., 3])
            im = im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            x, y = x + int(xs.min()), y + int(ys.min())
        h, w = im.shape[:2]
        piede = [0, 0] if tipo == 'terreno' else [w // 2, h - 1]
        Image.fromarray(im).save(os.path.join(ART, CART + nome + '.png'))
        elenco[nome] = {'file': CART + nome + '.png', 'w': w, 'h': h, 'piede': piede, 'tipo': tipo, 'foglio': [x, y]}
    im = vasca(R)
    Image.fromarray(im).save(os.path.join(ART, CART + 'vasca_tonda.png'))
    elenco['vasca_tonda'] = {'file': CART + 'vasca_tonda.png', 'w': im.shape[1], 'h': im.shape[0], 'piede': [0, 0],
                             'tipo': 'terreno', 'foglio': list(VASCA[0][:2])}
    with open(os.path.join(ART, CART + 'elementi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa.py: non toccare a mano. Gli elementi del foglio della '
                            'grande casa: file, misura, piede (nel disegno), tipo, dove stava nel foglio.',
                   'elementi': elenco}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    return elenco


def foglio_pezzi(elenco, out):
    """tutti i pezzi su un foglio grigio, per guardarli"""
    nomi = list(elenco)
    ims = [Image.open(os.path.join(ART, elenco[n]['file'])).convert('RGBA') for n in nomi]
    L, x, y, riga, pos = 1400, 6, 6, 0, []
    for im in ims:
        if x + im.width + 6 > L:
            x, y, riga = 6, y + riga + 6, 0
        pos.append((x, y)); x += im.width + 6; riga = max(riga, im.height)
    tela = Image.new('RGBA', (L, y + riga + 6), (118, 128, 98, 255))
    for im, p in zip(ims, pos):
        tela.alpha_composite(im, p)
    tela.convert('RGB').save(out)


# ---------------------------------------------------------------- l'arrivo alla grande casa
# Il giardino davanti alla casa, abbandonato da 300 anni. In mezzo il prato dove appare Lei, torto attorno ai suoi
# piedi come nelle pianure (arrivo.deforma_macchie, la stessa torsione; apparizione.py ne fa i fotogrammi); il prato
# e' il nostro (prato.py) nei verdi scuri del foglio. In alto la terrazza della casa: le lastre, le balaustre e la
# scala che sale (verso la casa: per ora chiusa); ai piedi della scala due lampioni. Attorno le statue, il mausoleo
# e l'albero viola a sinistra, il gazebo e il salice a destra, siepi, rose, radici; in fondo la cancellata col
# cancello aperto (fuori, per ora, non si va).
ARRIVO = {'nome': 'casa_arrivo', 'H': 720, 'W': 1280, 'seme': 47, 'warp': (640, 420)}
PRATO_CASA = {'base': (74, 102, 77), 'medio': (55, 82, 61), 'scuro': (42, 66, 51), 'profondo': (29, 46, 38),
              'luce': (96, 130, 89), 'petalo': (176, 160, 206), 'cuore': (230, 204, 128)}
RAMPA_CASA = np.array([PRATO_CASA[k] for k in ('profondo', 'scuro', 'medio', 'base', 'luce')], float)
TERRAZZA = 70                     # la terrazza della casa: dal bordo in alto fin qui, le lastre; poi il prato
LASTRE_RIGHE = (3, 73)            # le righe della piastrella delle lastre che fanno la terrazza


def _fila(nomi, x0, x1, y, el):
    """i pezzi in fila da x0 a x1 (ognuno accanto all'altro, il piede in basso nel mezzo)"""
    out, x, i = [], x0, 0
    while True:
        n = nomi[i % len(nomi)]
        w = el[n]['w']
        if x + w > x1 + 2:
            break
        out.append((n, x + w // 2, y)); x += w; i += 1
    return out


def pezzi_arrivo(el):
    """(nome, x, y del piede) delle cose in piedi del giardino"""
    p = []
    p += _fila(['balaustra_vasi', 'balaustra'], 10, 596, TERRAZZA + 6, el)
    p += _fila(['balaustra', 'balaustra_vasi'], 684, 1272, TERRAZZA + 6, el)
    p += [('scale_fronte', 640, 150), ('lampione_edera', 574, 160), ('lampione_acceso', 707, 160)]
    p += [('statua_donna', 404, 238), ('statua_uomo', 878, 238), ('lanterna_pietra', 318, 196),
          ('lanterna_pietra_2', 962, 196)]
    # Bru (v162): "alcuni elementi stonano usa solo il salice piangente, togli quelle radici anche gli arbusti animali e
    # i rovi, terremo le altre piante usate e le rose"
    # Bru (v173): "togli quell'entrata a pezzi nel giardino e mettici un altro salice": niente mausoleo, un terzo salice
    p += [('salice', 126, 268), ('felce', 46, 300)]
    p += [('gazebo', 1150, 290), ('rose', 1010, 300), ('pianta_larga', 1250, 330)]
    p += [('salice', 150, 506), ('statua_caduta', 290, 590), ('rose', 104, 606), ('pianta_larga_2', 400, 620)]
    p += [('salice', 1138, 520), ('panchina_rotta', 960, 600), ('roseto', 1196, 620),
          ('vaso_alto', 860, 610), ('obelisco', 1248, 446)]
    # la cancellata in fondo: il cancello aperto nel mezzo (le due ante), la recinzione ai lati
    gx, y = 640, 716
    p += [('cancellata_cancello', gx - el['cancellata_cancello']['w'] // 2, y),
          ('cancello_aperto', gx + el['cancello_aperto']['w'] // 2, y)]
    x = gx - el['cancellata_cancello']['w']
    while x > -200:
        p.append(('cancellata', x - el['cancellata']['w'] // 2, y)); x -= el['cancellata']['w']
    x = gx + el['cancello_aperto']['w']
    while x < 1480:
        p.append(('cancellata', x + el['cancellata']['w'] // 2, y)); x += el['cancellata']['w']
    return p


def _scendi(out, giu):
    """i pixel del prato scendono di 'giu' gradini lungo la sua rampa (le ombre); gli altri colori restano"""
    q = np.rint(out).astype(int)
    idx = np.full(out.shape[:2], -1)
    for i, c in enumerate(RAMPA_CASA.astype(int)):
        idx[np.all(q == c, -1)] = i
    m = (idx >= 0) & (giu > 0)
    out = out.copy()
    out[m] = RAMPA_CASA[np.maximum(0, idx[m] - giu[m])]
    return out


def ombre_arrivo(H, W, pezzi, el):
    """i gradini d'ombra delle cose in piedi sul prato: un ovale schiacciato al piede (piu' scuro nel mezzo), un poco
    in basso a destra (la luce viene da in alto a sinistra); gli alberi anche l'ombra della chioma"""
    giu = np.zeros((H, W), int)
    yy, xx = np.mgrid[0:H, 0:W]
    for n, fx, fy in pezzi:
        w = el[n]['w']
        if n in ('albero_viola', 'salice'):
            rx, ry, cx, cy = 0.5 * w, 0.2 * w, fx + 6, fy - 2          # l'ombra della chioma
            e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
            giu[e <= 0.8] += 1
        if n.startswith('cancell') or n.startswith('balaustra'):
            rx, ry = 0.5 * w + 2, 4.0
        elif n in ('gazebo', 'mausoleo', 'fontana'):
            rx, ry = 0.47 * w, 0.1 * w
        else:
            rx = max(5.0, 0.34 * w); ry = max(2.5, rx * 0.3)
        cx, cy = fx + 3, fy - 1
        e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        giu[e <= 1] += 1
        giu[e < 0.55] += 1
    return np.minimum(giu, 3)


def impronte_arrivo(H, W, pezzi, el):
    """dove non si passa: le impronte delle cose (ovali al piede; la cancellata e la terrazza a fasce)"""
    ok = np.ones((H, W), bool)
    yy, xx = np.mgrid[0:H, 0:W]
    for n, fx, fy in pezzi:
        w = el[n]['w']
        if n.startswith('cancell'):
            ok[fy - 14:, :] = False
            continue
        if n.startswith('balaustra') or n == 'scale_fronte':
            continue
        rx, ry = {'albero_viola': (16, 7), 'salice': (14, 6), 'gazebo': (0.47 * w, 24), 'mausoleo': (0.46 * w, 26),
                  'lampione_edera': (7, 4), 'lampione_acceso': (7, 4), 'obelisco': (0.42 * w, 6),
                  'radici_3': (0.28 * w, 6)}.get(n, (0.4 * w, 7))
        ok &= ((xx - fx) / rx) ** 2 + ((yy - (fy - 3)) / ry) ** 2 > 1
    ok[:TERRAZZA + 84] = False                    # la terrazza e la scala (verso la casa: per ora chiusa)
    ok[:, :22] = ok[:, -22:] = False
    return ok


def terrazza(W):
    """la striscia delle lastre in alto: le righe di lastre della piastrella, una copia diritta e una a specchio"""
    t = np.asarray(Image.open(os.path.join(ART, CART + 'lastre.png')).convert('RGB'))
    r0, r1 = LASTRE_RIGHE
    fila = t[r0:r1, 3:-3]
    pezzi_, x, i = [], 0, 0
    while x < W:
        pezzi_.append(fila if i % 2 == 0 else fila[:, ::-1]); x += fila.shape[1]; i += 1
    t = np.concatenate(pezzi_, 1)[:, :W].astype(float)
    k, g = GRADO                                   # la pietra come i pezzi: piu' scura e verde
    return np.clip(np.rint(t * k + np.array(PRATO_CASA['base'], float) * g), 0, 255)


def arrivo(el, prove=None):
    z = ARRIVO
    H, W, nome = z['H'], z['W'], z['nome']
    pezzi = pezzi_arrivo(el)
    p4, _ = _prato.prato(H, W, seme=z['seme'], tav=PRATO_CASA, fiori=[], deforma=ar.deforma_macchie(z['warp']))
    erba = p4[3].astype(float)
    out = _scendi(erba, ombre_arrivo(H, W, pezzi, el))
    T = terrazza(W)
    out[:TERRAZZA] = T[-TERRAZZA:] if T.shape[0] >= TERRAZZA else out[:TERRAZZA]
    mappa = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    Image.fromarray(mappa).save(os.path.join(ART, nome + '.png'))
    ok = impronte_arrivo(H, W, pezzi, el)
    m = np.zeros((H, W, 4), np.uint8); m[ok] = 255
    Image.fromarray(m).save(os.path.join(ART, nome + '_passi.png'))
    q = mappa.astype(int)
    e = np.zeros((H, W), bool)
    for c in RAMPA_CASA.astype(int):
        e |= np.all(q == c, -1)
    pr = np.zeros((H, W, 4), np.uint8); pr[e] = 255
    Image.fromarray(pr).save(os.path.join(ART, nome + '_prato.png'))
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa.py: nel giardino abbandonato niente fiori in piedi.',
                   'fiori': []}, f)
        f.write('\n')
    elenco = sorted(((el[n]['file'], int(x), int(y), el[n]['piede'][0], el[n]['piede'][1]) for n, x, y in pezzi),
                    key=lambda t: t[2])
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa.py: non toccare a mano. Ogni pezzo e\' [file (da '
                            'art/livelli/), x, y del piede nel mondo, x, y del piede nel disegno].',
                   'pezzi': [list(t) for t in elenco]}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    pj = os.path.join(ART, nome + '.json')
    vecchio = json.load(open(pj, encoding='utf-8')) if os.path.exists(pj) else {}
    pianta = {
        '_nota': "Il giardino davanti alla grande casa, fatto da strumenti/livelli/casa.py: dove appare Lei il prato e' "
                 "torto come nelle pianure; in alto la terrazza e la scala verso la casa, in fondo la cancellata.",
        'nome': "Il giardino della grande casa",
        'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
        'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
        'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H],
        'partenza': list(z['warp']), 'verso': [0, 1],
        'nuvole': False,          # il cielo coperto sopra il giardino: le ombre delle nuvole sul prato scuro erano macchie
        'stanze': [{'nome': 'Dove appare Lei', 'rett': [500, 320, 780, 520]},
                   {'nome': 'La scala verso la casa', 'rett': [540, 60, 740, 200]},
                   {'nome': 'La cancellata', 'rett': [0, 600, W, H]},
                   {'nome': 'Il giardino della grande casa', 'rett': [0, 0, W, H]}],
    }
    if 'apparizione' in vecchio:                  # i fotogrammi dell'apparizione (apparizione.py): da rifare dopo
        pianta['apparizione'] = vecchio['apparizione']
    with open(pj, 'w', encoding='utf-8') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if prove:
        a = Image.fromarray(mappa).convert('RGBA')
        for t in elenco:
            im = Image.open(os.path.join(ART, t[0])).convert('RGBA')
            a.alpha_composite(im, (int(t[1] - t[3]), int(t[2] - t[4])))
        a.convert('RGB').save(os.path.join(prove, nome + '.png'))
        v = np.asarray(a.convert('RGB')).copy()
        v[~ok] = (v[~ok] * 0.5 + np.array([255, 0, 0]) * 0.5).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, nome + '_passi_vista.png'))
    print(nome, len(pezzi), 'pezzi')


def main():
    a = sys.argv[1:]
    if a and a[0] == '--cache':
        F, R = ricalca_foglio(a[1])
        np.savez_compressed(a[2], F=F, R=R)
        return
    if a and a[0] == '--da-cache':
        z = np.load(a[1]); F, R = z['F'], z['R']
        prove = a[2] if len(a) > 2 else None
    else:
        F, R = ricalca_foglio(a[0])
        prove = a[1] if len(a) > 1 else None
    elenco = scrivi_pezzi(F, R)
    print(len(elenco), 'pezzi')
    if prove:
        os.makedirs(prove, exist_ok=True)
        foglio_pezzi(elenco, os.path.join(prove, 'pezzi.png'))
        Image.fromarray(R).save(os.path.join(prove, 'ricalco.png'))
    arrivo(elenco, prove)


if __name__ == '__main__':
    main()
