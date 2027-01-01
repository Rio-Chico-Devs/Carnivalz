"""Sotto la grande casa: i pezzi delle stanze che scendono dalla botola (1 gennaio 2027; Bru: "creiamo la stanza del boss ... la
bambola che non si muove ancora, metti anche il resto degli oggetti che sai ... la stanza piena di tavoli da studio libri e
pannelli di ricerca").

    /usr/bin/python3 -I strumenti/livelli/casa_sotto_pezzi.py [cartella_prove]      (3 s)

Scrive pezzi/casa/sotto/<nome>.png e sotto.json (misure, piede, le cime delle candele). Le cose piccole sono fatte a mano pixel
per pixel alla misura di Lei (candele, lettere, bottiglia, fogli, la bambola: quella che la fanciulla tiene in braccio nel ritratto
di Bru, stessi colori); i ritratti sono quelli di Bru con gli occhi cuciti dal filo rosso."""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
CART = 'pezzi/casa/sotto/'
LUCE = np.array([.3, .59, .11])
CERA = {'k': (70, 54, 50), '1': (118, 98, 84), '2': (162, 142, 116), '3': (202, 186, 152), '4': (232, 222, 194), 'w': (34, 26, 30)}


def carica(nome):
    return np.asarray(Image.open(os.path.join(ART, ci.CART, nome + '.png')).convert('RGBA')).copy()


def mappa(righe, toni):
    righe = [r for r in righe.strip('\n').split('\n')]
    w = max(len(r) for r in righe)
    a = np.zeros((len(righe), w, 4), np.uint8)
    for j, r in enumerate(righe):
        for i, c in enumerate(r):
            if c not in '. ':
                a[j, i] = (*toni[c], 255)
    return a


def sopra(a, b, x, y):
    """b sopra a, pixel pieni, tagliato ai bordi"""
    h, w = b.shape[:2]
    X0, Y0, X1, Y1 = max(0, x), max(0, y), min(a.shape[1], x + w), min(a.shape[0], y + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    q = b[Y0 - y:Y1 - y, X0 - x:X1 - x]
    m = q[..., 3] > 127
    a[Y0:Y1, X0:X1][m] = q[m]


# ------------------------------------------------------------------------------------------------------- le candele
def candela(w, h, rng):
    """una candela di cera: larga w, alta h, il bordo sciolto, le colature; torna (RGBA, x dello stoppino, y della cima)"""
    a = np.zeros((h + 5, w + 6, 4), np.uint8)
    x0, y0 = 3, 3
    def p(x, y, c):
        if 0 <= y < a.shape[0] and 0 <= x < a.shape[1]:
            a[y, x] = (*CERA[c], 255)
    toni = {3: '432', 4: '4332', 5: '43321', 6: '433221', 7: '4333221'}[w]
    for y in range(y0, y0 + h):
        p(x0 - 1, y, 'k'); p(x0 + w, y, 'k')
        for i, c in enumerate(toni):
            p(x0 + i, y, c)
    for i in range(w):                                     # la cima sciolta: un ovale chiaro col suo labbro
        p(x0 + i, y0, '4'); p(x0 + i, y0 - 1, 'k' if i in (0, w - 1) else '4')
        if w > 3:
            p(x0 + i, y0 + 1, '3' if 0 < i < w - 1 else '4')
    cx = x0 + w // 2
    p(cx, y0 - 1, 'w'); p(cx, y0 - 2, 'w')
    if rng.random() < 0.5:                                # un lato del labbro piu' basso
        s = 0 if rng.random() < 0.5 else w - 1
        a[y0 - 1, x0 + s] = 0; p(x0 + s, y0, 'k')
    for _ in range(int(rng.integers(1, 3)) if h > 7 else 0):    # le colature, che si fermano in una goccia
        lato = -1 if rng.random() < 0.5 else 1
        x = x0 - 1 if lato < 0 else x0 + w
        l = int(rng.integers(3, max(4, min(h - 2, 11))))
        for y in range(y0 + 1, y0 + 1 + l):
            p(x, y, '4' if lato < 0 else '2'); p(x + lato, y, 'k')
        p(x, y0 + 1 + l, 'k')
    for d in (-1, w):                                     # la base che si allarga
        p(x0 + d, y0 + h - 1, '3' if d < 0 else '1'); p(x0 + d + (1 if d > 0 else -1), y0 + h - 1, 'k')
    return a, cx, y0 - 1


def pozza_cera(a, x, y, rx, ry, rng):
    """la cera colata per terra: piatta, due toni, il bordo scuro; torna la maschera"""
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W]
    t = np.arctan2(yy - y, xx - x)
    f = 1 + 0.16 * np.sin(3 * t + rng.random() * 6) + 0.1 * np.sin(5 * t + rng.random() * 6)
    d = np.hypot((xx - x) / rx, (yy - y) / ry) / f
    for s, c in ((1.0, 'k'), (0.84, '2'), (0.6, '3')):
        m = d <= s
        if c != 'k':
            m &= np.roll(d <= 1.0, 1, 0) & np.roll(d <= 1.0, -1, 0)
        a[m] = (*CERA[c], 255)


def gruppo(seme, n, rx, ry, alte, libri=None, caduta=False):
    """n candele sparse in un'ellisse rx x ry: (RGBA, le cime [[x, y, forma]] dal piede, il piede)"""
    rng = np.random.default_rng(seme)
    W, H = 2 * rx + 30, 2 * ry + 62
    a = np.zeros((H, W, 4), np.uint8)
    cx, cy = W // 2, H - ry - 6
    cime, base = [], 0
    if libri is not None:                                # le candele in cima a una pila di libri
        L = carica('libri')
        sopra(a, L, cx - L.shape[1] // 2, cy - L.shape[0] + 6)
        base = 19
    posti = []
    for _ in range(4000):
        if len(posti) == n: break
        u, v = rng.uniform(-1, 1, 2)
        if u * u + v * v > 1: continue
        x, y = cx + u * rx * (0.34 if base else 1), cy + v * ry * (0.3 if base else 1)
        if all(abs(x - q[0]) > 6.5 or abs(y - q[1]) > 3.2 for q in posti): posti.append((x, y))
    if not base:
        for x, y in posti:
            if rng.random() < 0.75:
                pozza_cera(a, x, y, rng.uniform(5, 8.5), rng.uniform(2.4, 3.6), rng)
    for x, y in sorted(posti, key=lambda q: q[1]):
        w = int(rng.choice([3, 4, 4, 5, 5, 6]))
        h = int(rng.integers(alte[0], alte[1] + 1))
        c, fx, fy = candela(w, h, rng)
        X, Y = int(round(x)) - fx, int(round(y)) - base - c.shape[0] + 3
        sopra(a, c, X, Y)
        cime.append([X + fx, Y + fy, 'grande' if w >= 5 and h > 9 else 'piccola'])
    if caduta:                                            # una candela caduta, spenta
        c, _, _ = candela(4, 13, rng)
        c = np.rot90(c, 1 if rng.random() < 0.5 else -1)
        sopra(a, c, cx + int(rng.integers(-rx, rx - 8)), cy + ry - 4)
    ys, xs = np.nonzero(a[..., 3])
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    piede = [int(cx - x0), int(cy + 2 - y0)]
    return a[y0:y1, x0:x1], [[int(x - x0), int(y - y0), f] for x, y, f in cime], piede


GRUPPI = {'candele_01': (1, 1, 2, 2, (9, 15)), 'candele_02': (2, 2, 9, 3, (6, 17)), 'candele_03': (3, 3, 11, 5, (5, 20)),
          'candele_04': (14, 3, 13, 4, (4, 11)), 'candele_05': (5, 5, 17, 7, (5, 21)), 'candele_06': (6, 5, 22, 6, (4, 14), None, True),
          'candele_07': (7, 7, 24, 9, (5, 24)), 'candele_08': (8, 8, 30, 8, (4, 18), None, True), 'candele_09': (9, 11, 32, 12, (5, 26)),
          'candele_10': (10, 14, 40, 13, (4, 25)), 'candele_11': (11, 4, 14, 6, (16, 27)), 'candele_12': (12, 3, 9, 4, (5, 13), 1),
          'candele_13': (13, 4, 10, 4, (6, 17), 1), 'candele_14': (4, 1, 2, 2, (3, 5))}


# ------------------------------------------------------------------------------------------------------- i ritratti cuciti
OCCHI = {'vecchia': ([(22, 41), (30, 41)], (22, 51, 30)), 'signore': ([(20, 35), (29, 35)], (20, 48, 28)),
         'fanciulla': ([(24, 40), (34, 40)], (25, 50, 32)),
         'famiglia': ([(19, 33), (22, 33), (31, 25), (36, 25), (37, 59), (42, 59), (24, 64), (29, 64)], None)}


def cucito(nome):
    """il ritratto di Bru con gli occhi e la bocca chiusi dal filo rosso"""
    a = carica('ritratto_' + nome)
    occhi, bocca = OCCHI[nome]
    F = df.FILO
    def p(x, y, c): a[y, x, :3] = F[c]
    grandi = nome != 'famiglia'
    for x, y in occhi:
        r = 2 if grandi else 1
        for d in range(-r, r + 1):
            p(x + d, y + d + 1 if y + d + 1 < a.shape[0] else y, 'scuro') if grandi else None
        for d in range(-r, r + 1):
            p(x + d, y - d, 'medio'); p(x + d, y + d, 'chiaro')
        if grandi:
            for sx, sy in ((-r - 1, -r - 1), (r + 1, r + 1), (-r - 1, r + 1), (r + 1, -r - 1)):
                p(x + sx, y + sy, 'buco')
    if bocca:
        x0, y, x1 = bocca
        for x in range(x0, x1 + 1):
            p(x, y, 'scuro')
        for x in range(x0, x1 + 1, 2):
            p(x, y - 1, 'chiaro'); p(x, y, 'chiaro'); p(x, y + 1, 'medio')
    return a


def seppia(a, dentro):
    """la fotografia: i colori della figura in seppia, la cornice com'e'"""
    R = [(0, (22, 15, 12)), (50, (58, 42, 32)), (100, (112, 88, 64)), (150, (166, 140, 104)), (200, (214, 194, 154)), (240, (238, 226, 194))]
    x0, y0, x1, y1 = dentro
    q = a[y0:y1, x0:x1, :3].astype(float) @ LUCE * 1.06
    a[y0:y1, x0:x1, :3] = np.stack([np.interp(q, [v for v, _ in R], [c[k] for _, c in R]) for k in range(3)], -1)
    return a


# ------------------------------------------------------------------------------------------------------- lettere, bottiglia
CARTA = {'k': (74, 58, 46), '1': (132, 112, 84), '2': (176, 156, 120), '3': (208, 190, 152), '4': (230, 216, 182), 'r': (124, 26, 36), 'R': (176, 50, 54),
         't': (104, 88, 72)}
BUSTE = ['''
kkkkkkkkkkkkk
k44444444433k
k4k33333332kk
k43kk333kk32k
k4333kRk3332k
k433rRRr3332k
k4333rr33322k
kkkkkkkkkkkkk''', '''
....kkkkkk...
.kkk444433kk.
k444tttt4333k
k44444444333k
.k444tttttk2k
.k44444433322k
..kk333333kkk
...kkkkkkk...''', '''
..kk.........
.k44kkk......
k444444kkk...
k4tt444444kk.
.k44ttt44443k
.k34444ttt3k.
..kkk33443k..
.....kkk3k...
........k....''', '''
kkkkkkkkkkk
k444444443k
k4ttttt443k
k444444433k
k4tttttt43k
k444444433k
k4ttt44433k
k333333332k
kkkkkkkkkkk''']


def lettere(seme, n, rx, ry):
    rng = np.random.default_rng(seme)
    a = np.zeros((2 * ry + 30, 2 * rx + 30, 4), np.uint8)
    B = [mappa(b, CARTA) for b in BUSTE]
    B += [b[:, ::-1] for b in B]
    posti = sorted([(rng.normal(0, 0.42), rng.normal(0, 0.42)) for _ in range(n)], key=lambda q: q[1] + rng.normal(0, 0.2))
    for u, v in posti:
        b = B[int(rng.integers(len(B)))]
        u, v = np.clip([u, v], -1, 1)
        s = 7 * max(0, 1 - np.hypot(u, v))                       # in mezzo il mucchio e' piu' alto
        sopra(a, b, int(a.shape[1] / 2 + u * rx - b.shape[1] / 2), int(a.shape[0] / 2 + v * ry - b.shape[0] / 2 - s))
    ys, xs = np.nonzero(a[..., 3])
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


VETRO = {'k': (16, 24, 22), '1': (26, 42, 36), '2': (40, 66, 52), '3': (72, 110, 84), '4': (150, 190, 156), 'c': (96, 30, 40), 'C': (146, 52, 58),
         'p': (206, 192, 156), 'q': (168, 150, 116), 't': (110, 92, 70)}
BOTTIGLIA = '''
...kkk...
...kCck..
...kCck..
...kcck..
...k32k..
...k32k..
..k4321k.
.k432211k
.k432211k
.k432211k
.kpppppqk
.kptttpqk
.kpppppqk
.kpttppqk
.kpppppqk
.k432211k
.k422211k
.k322111k
..kkkkkk.'''


# ------------------------------------------------------------------------------------------------------- la bambola
# quella che la fanciulla tiene in braccio nel ritratto: stoffa chiara, tonda la testa, gli occhi rossi infossati, la bocca cucita
STOFFA = {'k': (58, 42, 44), '1': (104, 82, 76), '2': (148, 126, 108), '3': (188, 168, 142), '4': (216, 202, 172), '5': (236, 226, 200),
          'o': (40, 14, 20), 'r': (96, 28, 38), 'R': (146, 52, 58), 'P': (186, 110, 108), 'f': (128, 26, 36), 'F': (186, 54, 56), 'n': (16, 9, 14),
           's': (122, 96, 70), 'S': (92, 70, 52), 't': (72, 54, 52), 'v': (74, 46, 78), 'w': (104, 66, 104), 'V': (134, 92, 130)}
'''le lettere: k l'orlo, 1-5 la stoffa dal buio alla luce, o r R P gli occhi, f F il filo rosso, n il buio dentro lo strappo,
s S la terra, t i punti scuri della bocca, v w V la toppa viola'''
BAMBOLA = '''
...................................kkk......................
.................................kk544k.....................
................................k554443k....................
...............................k5544433k....................
.............................kk55444332k..............kkk...
.........kkkkkkkk...........k554444332k.............kk554kk.
......kkk55544444kkk.......k554443322k...........kkk555444k.
.....k52kkk254444443k.....k554443321k..........kk5555444433k
...kk52koook344444443kk..k54444332kk.........kk555544444432k
..k555korrrok44444t4333k.k44kkkkkkkkkkk....kk5554444444Ss32k
..k555korRrok4444FfF333k.kkt55t55t44444kkkk5554444444Sss22k.
.k5555koRPRok44444t43332kk5555555544t44t44tk4444443333221kk.
.k55552koook444444t33332k5555555554444444433k4443333221kk...
.k455554kkk4444444FfF332k55555554444444444333k333222kkk.....
kFkFkFk444444444443t33322k555554F4444f4444333k3221kk........
kkvwwvF444444444443t33222k55544kFkkkkFkk433332kkkk..........
kFwVvwk44444444443FfF3221k444kknFnnnnFnnk33322k.............
kkvwvvF444444444333t32221k444k5nfnnnnfnnFk3322k.............
kFkFkFk444444433333t22211k4444knFnn5nFnnkFk221k.............
k344442kkk24333333FfF2211k44444kFkk5kFkkkk5kkkk.............
.k3332koook3333333t22211k3333333F3333F3k554444kk............
.k333korrrok333333t22211kkk333333333333k54444444kk..........
.k333korRrok33332FfF2111k44k3333333333k44444444444kk........
..k33koRPRok332222t2111k4443k222222222Sks44444444444kk......
..k222koook4222222t1111k4433k2222222Sssks3334444444444kk....
...kk24kkk42222211111kk44432kk1111111111k233334444444444kk..
.....k2SssS211SssS11kk44433k..kkkkkkkkkkkkk233344444444444k.
......kkkSssSs111kkkk544432k...............kk33334444444443k
.........kkkkkkkk..k544433k..................k2333344444433k
...................k544432k...................kk23333444432k
..................k544433k......................kk2333SssS2k
..................k544432k........................kksSs3321k
..................k444332k..........................k22221k.
..................k4Sss2k............................kkkkk..
..................k33321k...................................
...................kkkkk....................................'''


# ------------------------------------------------------------------------------------------------------- le colonne storte
COLONNE = [(13, 10, False), (-11, -16, True), (16, -6, True), (-15, 12, False)]


def colonna(piega, pende, specchio):
    """la colonna di Bru che si piega come una candela molle: ogni riga spostata di pixel interi, la base ferma"""
    a = carica('colonna')
    if specchio:
        a = a[:, ::-1]
    h, w = a.shape[:2]
    k = np.clip((h - 22 - np.arange(h)) / float(h - 22), 0, 1)                 # 0 alla base, 1 in cima
    dx = np.round(piega * np.sin(np.pi * 1.25 * k) * np.minimum(1, k * 3) + pende * k ** 1.4).astype(int)
    m = max(abs(dx.min()), abs(dx.max())) + 1
    o = np.zeros((h, w + 2 * m, 4), np.uint8)
    for y in range(h):
        o[y, m + dx[y]:m + dx[y] + w] = a[y]
    return o


def gabbia():
    """la gabbia di Bru con dentro una bambola: si vede fra le sbarre (i pixel scuri fra una sbarra e l'altra)"""
    g, b = carica('gabbia').copy(), np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/peluche/bambola_viola.png')).convert('RGBA'))
    l = g[..., :3].astype(float) @ LUCE
    x0, y0 = 0, 9
    for y in range(b.shape[0]):
        for x in range(3, 21):
            Y, X = y + y0, x + x0
            if b[y, x, 3] > 127 and 3 <= X <= 21 and Y < 36 and g[Y, X, 3] > 127 and (l[Y, X] < 52 or Y > 24 and l[Y, X] < 92):
                g[Y, X, :3] = b[y, x, :3]
    return g


def scrivi(nome, a, **dati):
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    Image.fromarray(a).save(os.path.join(ART, CART, nome + '.png'), optimize=True)
    return dict({'file': CART + nome + '.png', 'w': int(a.shape[1]), 'h': int(a.shape[0]), 'piede': [int(a.shape[1] // 2), int(a.shape[0])]}, **dati)


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    E = {}
    for nome, q in GRUPPI.items():
        a, cime, piede = gruppo(*q)
        E[nome] = scrivi(nome, a, piede=piede, cime=cime)
    for n in OCCHI:
        E['ritratto_%s_cucito' % n] = scrivi('ritratto_%s_cucito' % n, cucito(n))
    E['foto'] = scrivi('foto', seppia(carica('ritratto_fanciulla'), (9, 9, 50, 90)))
    E['lettere'] = scrivi('lettere', lettere(7, 16, 22, 8))
    E['lettere_2'] = scrivi('lettere_2', lettere(21, 5, 16, 7))
    for k, b in enumerate(BUSTE[:3]):
        E['lettera_%d' % (k + 1)] = scrivi('lettera_%d' % (k + 1), mappa(b, CARTA))
    E['gabbia_bambola'] = scrivi('gabbia_bambola', gabbia())
    E['bambola'] = scrivi('bambola', mappa(BAMBOLA, STOFFA))
    for k, (piega, pende, spec) in enumerate(COLONNE):
        E['colonna_storta_%d' % (k + 1)] = scrivi('colonna_storta_%d' % (k + 1), colonna(piega, pende, spec))
    E['bottiglia_vino'] = scrivi('bottiglia_vino', mappa(BOTTIGLIA, VETRO))
    with open(os.path.join(ART, CART, 'sotto.json'), 'w', encoding='utf-8') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa_sotto_pezzi.py: non toccare a mano.', 'elementi': E}, f, ensure_ascii=False, indent=1)
    print(len(E), 'pezzi')
    if prove:
        k, W = 5, 1900
        o = Image.new('RGBA', (W, 2400), (40, 38, 46, 255)); x = y = 8; h = 0
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        for im in [lei] + [Image.open(os.path.join(ART, q['file'])) for q in E.values()]:
            z = im.resize((im.width * k, im.height * k), 0)
            if x + z.width > W: x, y, h = 8, y + h + 10, 0
            o.alpha_composite(z, (x, y)); x += z.width + 12; h = max(h, z.height)
        o.crop((0, 0, W, min(2400, y + h + 8))).convert('RGB').save(os.path.join(prove, 'pezzi_sotto.png'))


if __name__ == '__main__':
    main()
