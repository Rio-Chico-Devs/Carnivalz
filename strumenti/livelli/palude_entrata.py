"""L'entrata della palude (zona 'pozze') dal disegno di Bru del 28 dicembre 2026 (non nel repo: "proviamo questa e
rifacciamo i pannelli di sotto"): il bosco allagato coi salici, il sentiero di terra coi lastroni e le assi che dal fondo
sale fra i due grandi alberi e si perde nella luce, un altro che esce a destra.

Il disegno diventa pixel art coi pixel di Lei (pixel_vera.py): la mappa e' 672x378, meta' delle altre, e la pagina la
mostra ingrandita 2x ('vista'), cosi' riempie lo schermo. Le lucciole disegnate spariscono (le fa la pagina, vive). I
salici, le felci, il tronco e le canne sono pezzi tagliati dalla mappa nello stesso punto: Lei ci passa dietro. Si guadano
le due pozze dove la riva e' bassa. Il buio del bosco chiude i bordi.

  /usr/bin/python3 -I strumenti/livelli/palude_entrata.py DISEGNO [cartella_anteprime]      (30 s)
  /usr/bin/python3 -I strumenti/livelli/palude_entrata.py --mappa [cartella_anteprime]      (dalla mappa scritta, 10 s)
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import pixel_vera as pv      # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
NOME = 'pozze'
W, H = pv.LARGO, pv.ALTO
FONDO = (6, 17, 15)
# le lucciole disegnate (sul disegno a 1344): centro
LUCCIOLE = [(473, 57), (547, 226), (955, 206), (1088, 273), (995, 376), (530, 430), (335, 672), (677, 117)]

# la terra dove si cammina (sulla mappa): in senso orario dal sentiero in basso
TERRA = [(290, 378), (284, 362), (284, 345), (272, 333), (248, 327), (222, 326), (200, 317), (184, 312), (178, 302),
         (168, 294), (150, 291), (118, 292), (108, 298), (95, 300), (84, 306), (66, 313), (48, 318), (20, 321), (0, 321),
         (0, 300), (26, 300), (28, 268), (24, 246), (52, 246), (84, 246), (108, 249), (127, 256), (133, 263), (150, 265),
         (172, 263), (177, 257), (190, 251), (205, 249), (225, 248), (243, 242), (255, 236), (260, 230), (258, 222),
         (249, 218), (244, 212), (250, 206), (262, 200), (272, 196), (262, 190), (240, 183), (222, 181), (204, 180),
         (200, 172), (210, 166), (222, 162), (250, 163), (258, 161), (282, 160), (290, 152), (302, 150), (306, 136),
         (314, 122), (322, 108), (327, 96), (345, 96), (352, 108), (360, 120), (367, 134), (372, 150), (384, 156),
         (390, 161), (412, 162), (430, 160), (440, 163), (462, 165), (480, 161), (498, 158), (480, 164), (460, 169),
         (440, 175), (428, 181), (434, 190), (446, 196), (456, 200), (470, 212), (482, 222), (497, 227), (503, 233),
         (520, 237), (545, 236), (556, 231), (575, 228), (590, 224), (672, 222), (672, 316), (650, 314), (630, 315),
         (612, 308), (603, 300), (596, 290), (598, 284), (600, 272), (588, 270), (572, 268), (562, 266), (545, 267),
         (520, 267), (505, 270), (490, 278), (470, 281), (450, 284), (440, 290), (425, 298), (416, 304), (414, 308),
         (430, 318), (436, 324), (450, 338), (470, 342), (488, 352), (486, 358), (440, 362), (436, 378)]
# l'acqua bassa dove Lei entra, dalla riva piana delle due pozze in mezzo
GUADO = [[(104, 168), (145, 178), (170, 182), (198, 186), (222, 194), (243, 200), (249, 206), (243, 213), (249, 219),
          (259, 224), (261, 231), (256, 238), (243, 244), (225, 250), (205, 251), (190, 253), (177, 259), (172, 266),
          (150, 268), (133, 266), (126, 258), (108, 251), (100, 240), (90, 210), (92, 180)],
         [(484, 214), (482, 200), (500, 188), (530, 184), (592, 184), (590, 226), (575, 231), (556, 234), (545, 239),
          (520, 240), (503, 236), (497, 230), (486, 224)]]
# quello che ferma i piedi di Lei
OSTACOLI = [
    [(0, 290), (8, 285), (25, 270), (30, 262), (52, 262), (60, 280), (76, 290), (72, 297), (60, 306), (15, 306), (0, 302)],
    [(616, 278), (628, 268), (640, 262), (664, 262), (672, 268), (672, 290), (640, 290), (620, 284)],    # i salici
    [(401, 206), (430, 209), (470, 217), (482, 222), (479, 233), (464, 241), (445, 233), (420, 224), (401, 217)],  # il tronco
    [(208, 310), (238, 310), (240, 322), (224, 326), (208, 322)], [(186, 308), (199, 308), (199, 316), (186, 316)],
    [(418, 340), (452, 340), (454, 360), (434, 367), (418, 362)],                                        # le felci
    [(110, 175), (125, 173), (160, 189), (152, 198), (112, 184)], [(110, 246), (131, 246), (131, 258), (110, 258)],
    [(538, 188), (582, 176), (584, 184), (548, 197)], [(560, 220), (577, 220), (577, 230), (560, 230)],
    [(486, 212), (503, 212), (503, 224), (486, 224)],
]
# i pezzi che coprono Lei: nome, contorno di massima, piede (x, y), classi di colore da togliere dal contorno
PEZZI = [
    ('salice_sx', [(0, 176), (12, 170), (40, 162), (66, 163), (78, 174), (90, 187), (101, 196), (107, 214), (107, 248),
                   (100, 268), (92, 270), (84, 266), (72, 264), (62, 256), (56, 262), (60, 278), (76, 290), (72, 296),
                   (60, 306), (15, 306), (4, 294), (24, 272), (28, 256), (0, 262)], (40, 304), 'erba'),
    ('salice_dx', [(587, 188), (592, 178), (603, 168), (612, 154), (628, 148), (656, 147), (672, 152), (672, 292),
                   (630, 290), (616, 280), (636, 262), (644, 244), (640, 226), (634, 222), (622, 240), (612, 250),
                   (600, 248), (588, 232), (586, 208)], (648, 288), 'erba'),
    ('tronco', [(401, 206), (403, 196), (410, 189), (420, 192), (426, 186), (432, 196), (446, 201), (456, 205),
                (470, 211), (481, 216), (482, 227), (475, 235), (465, 241), (455, 237), (440, 229), (425, 223),
                (412, 220), (401, 215)], (440, 226), 'erba'),
    ('felce_sx', [(198, 292), (238, 290), (250, 306), (248, 318), (236, 328), (212, 324), (198, 318)], (223, 322), 'erba'),
    ('felce_dx', [(396, 330), (408, 316), (428, 318), (440, 326), (458, 314), (474, 334), (474, 346), (458, 366),
                  (434, 370), (404, 366), (396, 346)], (435, 362), 'erba'),
    ('canne_sx', [(108, 222), (118, 212), (134, 218), (136, 240), (132, 258), (110, 258)], (121, 257), 'acqua'),
    ('canne_dx', [(555, 206), (582, 206), (580, 229), (560, 230)], (568, 229), 'acqua'),
]
USCITE = {'giu': (300, 380), 'su': (326, 346), 'destra': (236, 262)}


def dolce(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def area(poligoni):
    im = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in poligoni:
        d.polygon(p, fill=255)
    return np.asarray(im) > 0


def classi(a):
    """i toni per materiale: acqua (verde azzurra), foglie (verde pieno), erba (oliva), il resto (terra, pietra, legno)"""
    L = pv.lab(a)
    l, x, y = L[..., 0], L[..., 1], L[..., 2]
    acqua = (y < 4) & (x < 0) & (l < 66)
    foglia = (x < -12) & (y >= 14)
    erba = ~acqua & ~foglia & (x < -1.5) & (y > 24) & (l > 30)
    return acqua, foglia, erba


def salva(m, nome):
    q = np.zeros((H, W, 4), np.uint8)
    q[m] = 255
    Image.fromarray(q).save(os.path.join(ART, NOME + '_' + nome + '.png'), optimize=True)


def pezzo(a, nome, contorno, via):
    """il pezzo dalla mappa: dentro il contorno, senza i colori che gli stanno sotto; solo le parti grandi"""
    m = area([contorno])
    acqua, foglia, erba = classi(a)
    terra = ~acqua & ~foglia & ~erba & (pv.lab(a)[..., 0] > 44)
    m &= ~(acqua if via == 'acqua' else erba | terra)
    m = ndimage.binary_closing(np.pad(m, 2), iterations=1)[2:-2, 2:-2] & area([contorno])
    lb, n = ndimage.label(m, np.ones((3, 3)))
    if n > 1:
        dim = np.bincount(lb.ravel())
        dim[0] = 0
        m = np.isin(lb, np.nonzero(dim >= max(12, .04 * dim.max()))[0]) & m
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    t = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
    t[m[y0:y1, x0:x1], :3] = a[y0:y1, x0:x1][m[y0:y1, x0:x1]]
    t[m[y0:y1, x0:x1], 3] = 255
    f = 'pezzi/pozze/%s.png' % nome
    Image.fromarray(t).save(os.path.join(ART, f), optimize=True)
    return f, x0, y0, m


def velo(terra_e_acqua):
    """il buio del bosco dai bordi in dentro, sfumato, piu' profondo dove non si passa; ai passaggi solo l'ultimo tratto"""
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    onda = 16 * ndimage.zoom(np.random.default_rng(4).random((H // 40 + 3, W // 40 + 3)), 40, order=3)[:H, :W]
    apre = np.maximum(np.exp(-((xx - 340) / 62.) ** 2) * (yy > H / 2), np.exp(-((yy - 250) / 26.) ** 2) * (xx > W / 2))
    d = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy + 6, H - 1 - yy))
    alfa = dolce(((30 + onda) * (1 - .72 * apre) - d) / ((30 + onda) * (1 - .72 * apre)))
    alfa = ndimage.gaussian_filter(alfa, 2.5, mode='nearest')
    q = np.zeros((H // 2, W // 2, 4), np.uint8)
    q[..., :3] = FONDO
    q[..., 3] = np.round(255 * np.clip(ndimage.uniform_filter(alfa, 2)[1::2, 1::2] * 1.03, 0, 1))
    q[0, :, 3] = q[-1, :, 3] = q[:, 0, 3] = q[:, -1, 3] = 255
    Image.fromarray(q).save(os.path.join(ART, NOME + '_velo.png'))
    return alfa


def main():
    arg = [v for v in sys.argv[1:] if v != '--mappa']
    fm = os.path.join(ART, NOME + '.png')
    if '--mappa' in sys.argv:
        a = np.asarray(Image.open(fm).convert('RGB'))
    else:
        im = np.asarray(Image.open(arg.pop(0)).convert('RGB'))
        k = im.shape[1] / 1344.
        m = np.zeros(im.shape[:2], np.uint8)
        for x, y in LUCCIOLE:
            cv2.circle(m, (round(x * k), round(y * k)), round(13 * k), 255, -1)
        a, l, toni = pv.converti(cv2.inpaint(im, m, 5 * k, cv2.INPAINT_TELEA))
        print('toni', len(toni))
        Image.fromarray(a).save(fm, optimize=True)
    assert a.shape[:2] == (H, W)
    acqua_c, foglia, erba = classi(a)
    # i pezzi
    pezzi = []
    sag = np.zeros((H, W), bool)
    for nome, contorno, (px, py), via in PEZZI:
        f, x0, y0, m = pezzo(a, nome, contorno, via)
        pezzi.append([f, int(px), int(py), int(px - x0), int(py - y0)])
        sag |= m
    # si cammina
    guado = area(GUADO)
    terra = area([TERRA])
    ok = (terra | guado) & ~area(OSTACOLI)
    lb, n = ndimage.label(ok)
    ok = lb == lb[300, 340]
    acqua = guado & ~terra & ok
    print('passi', int(ok.sum()), 'guado', int(acqua.sum()), 'uscite', bool(ok[376, 340]), bool(ok[100, 336]), bool(ok[250, 669]))
    salva(ok, 'passi'); salva(acqua, 'guado'); salva(np.zeros((H, W), bool), 'prato')
    alfa = velo(terra | guado)
    # l'acqua che si muove: tutta quella del disegno (per colore), via il bosco lontano e i pezzi
    lontano = np.zeros((H, W), bool); lontano[:84] = True; lontano[:128, 170:480] = True
    specchi = ndimage.binary_opening(ndimage.binary_closing(acqua_c & ~lontano, iterations=2) & ~lontano, iterations=3)
    specchi = ndimage.binary_propagation(specchi, mask=ndimage.binary_closing(acqua_c, iterations=1) & ~lontano)
    lb, n = ndimage.label(specchi)
    dim = np.bincount(lb.ravel()); dim[0] = 0
    specchi = np.isin(lb, np.nonzero(dim > 500)[0])
    dentro = ndimage.binary_fill_holes(ndimage.binary_closing(specchi, iterations=3))
    ninfee = foglia & dentro & ~sag & (pv.lab(a)[..., 0] > 38)
    ninfee = ndimage.binary_opening(ninfee, iterations=1)
    ninfee = ndimage.binary_dilation(ninfee, np.ones((3, 3))) & foglia & dentro & ~sag
    lb, n = ndimage.label(ninfee, np.ones((3, 3)))
    dim = np.bincount(lb.ravel()); dim[0] = 0
    ninfee = np.isin(lb, np.nonzero((dim >= 14) & (dim < 260))[0])
    onde = ndimage.binary_erosion(specchi | ninfee, iterations=2) & acqua_c
    # sotto le ninfee, che la pagina culla, l'acqua piu' vicina
    buco = ndimage.binary_dilation(ninfee, iterations=1) & ~(acqua_c & ~ninfee)
    i = ndimage.distance_transform_edt(~(acqua_c & ~buco & specchi), return_distances=False, return_indices=True)
    sotto = a.copy()
    sotto[ninfee] = a[i[0], i[1]][ninfee]
    with open(os.path.join(ART, NOME + '_fiori.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/palude_entrata.py.', 'fiori': []}, f)
    with open(os.path.join(ART, NOME + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/palude_entrata.py: non toccare a mano.',
                   'pezzi': sorted(pezzi, key=lambda q: q[2])}, f, indent=1)
    meta = {'_nota': "L'entrata della palude, dal disegno di Bru (strumenti/livelli/palude_entrata.py): pixel art coi pixel "
                     "di Lei, meta' delle altre mappe: la pagina la mostra a 2x ('vista').",
            'nome': "L'entrata della palude", 'mappa': NOME + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2, 'vista': 2,
            'pezzi': NOME + '_pezzi.json', 'passi': NOME + '_passi.png', 'prato': NOME + '_prato.png',
            'fiori': NOME + '_fiori.json', 'guado': NOME + '_guado.png',
            'prospettiva': {'y0': 150, 'y1': 96, 's1': 0.5}, 'limiti': [0, 0, W, H], 'partenza': [340, 364],
            'verso': [0, -1], 'stanze': [{'nome': "L'entrata della palude", 'rett': [0, 0, W, H]}],
            'velo': NOME + '_velo.png', 'fondo': list(FONDO), 'nuvole': False}
    with open(os.path.join(ART, NOME + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    import vita_palude as vp
    vp.fai(NOME, dati=dict(acqua=specchi | ninfee, piante=ninfee, onde=onde, fondo=sotto))
    fv = os.path.join(ART, NOME + '_vita.json')
    v = json.load(open(fv)); v['lucciole'] = 9
    json.dump(v, open(fv, 'w'), separators=(',', ':'))
    if arg:
        os.makedirs(arg[0], exist_ok=True)
        p = a.astype(float)
        p[~ok] = p[~ok] * .5 + np.array([200, 0, 0]) * .25
        p[acqua] = p[acqua] * .6 + np.array([0, 220, 255]) * .4
        Image.fromarray(p.astype(np.uint8)).resize((W * 2, H * 2), 0).save(os.path.join(arg[0], 'passi.png'))
        p = a.astype(float) * .45
        for q in pezzi:
            t = np.asarray(Image.open(os.path.join(ART, q[0])))
            y, x = q[2] - q[4], q[1] - q[3]
            s = p[y:y + t.shape[0], x:x + t.shape[1]]
            s[t[..., 3] > 0] = t[t[..., 3] > 0][:, :3]
        p[onde] = p[onde] * .5 + np.array([0, 120, 255]) * .5
        p[ninfee] = (255, 0, 200)
        Image.fromarray(p.astype(np.uint8)).resize((W * 2, H * 2), 0).save(os.path.join(arg[0], 'pezzi.png'))
        s = a * (1 - alfa[..., None]) + np.array(FONDO) * alfa[..., None]
        Image.fromarray(s.astype(np.uint8)).resize((W * 2, H * 2), 0).save(os.path.join(arg[0], 'velo.png'))


if __name__ == '__main__':
    main()
