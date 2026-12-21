"""La camminata di Yhvina come quella di Lei: 12 fotogrammi verso il basso (di fronte) e 12 verso l'alto (di spalle),
piu' una posa ferma per verso.

Bru (fogli 30 e 31, non nel repo) aveva disegnato 4 pose per verso; il ricalco (v145) era sporco e a scatti ("non
rende come la protagonista ... riusciresti ad aggiustare con i fotogrammi mancanti?"). Ora ogni fotogramma e'
composto da pezzi puliti, nelle pose dei disegni:
- di fronte: testa, busto, maniche, guanti e gonna della posa ferma (`yhvina.png`, ritoccata da Bru), la gonna
  accorciata di 8 righe ripetute fino all'orlo dei disegni (riga 62); gambe e scarpe disegnate qui (stinco di 5 toni
  di pelle, scarpa col cinturino e il collo del piede rosa). Il ginocchio che avanza spinge la gonna e ne esce
  davanti, come nei disegni.
- di spalle: testa e busto disegnati qui a pixel (la sagoma della testa e' quella di fronte specchiata, i capelli a
  ciocche col riflesso sulla corona, il fermaglio a sinistra e la ciocca lunga a destra come nel foglio di spalle;
  la pelliccia passa dietro le spalle, la cintura scura), gonna e guanti quelli della posa ferma. Il piede che resta
  indietro si alza verso di noi e mostra la suola, davanti all'orlo.
Il ciclo: passo destro (fotogramma 1), ginocchio sinistro su (5), passo sinistro (7), ginocchio destro su (11); le
braccia opposte alle gambe (il guanto in avanti sale fino al petto), il corpo sale di 1 pixel nel passaggio, l'orlo
ondeggia di 1 pixel verso la gamba che avanza. Le lettere dei pezzi disegnati sono i colori della posa ferma (il piu'
vicino, se Bru ne cambia uno).

Scrive art/livelli/pezzi/personaggi/yhvina_giu.png e yhvina_su.png (12 fotogrammi 40x74 in fila, piedi sulla riga
72) e yhvina_giu_ferma.png, yhvina_su_ferma.png.
uso: /usr/bin/python3 strumenti/protagonisti/yhvina_cammino.py [cartella_anteprime]
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
PERS = os.path.join(QUI, '..', '..', 'art', 'livelli', 'pezzi', 'personaggi')
W, H, PIEDI = 40, 74, 72

# le lettere dei pezzi disegnati: i 23 colori della posa ferma (dal piu' scuro)
LETTERE = {
    '0': (1, 1, 9), '1': (2, 6, 18), '2': (15, 3, 23), '3': (11, 17, 28), '4': (29, 5, 44), '5': (14, 28, 42),
    '6': (38, 16, 48), '7': (33, 36, 48), '8': (47, 54, 67), '9': (86, 28, 56), 'a': (71, 36, 81), 'b': (75, 54, 88),
    'c': (114, 38, 111), 'd': (100, 90, 108), 'e': (148, 83, 125), 'f': (225, 55, 149), 'g': (181, 121, 150),
    'h': (194, 97, 180), 'i': (181, 160, 195), 'j': (214, 163, 183), 'k': (204, 177, 222), 'l': (243, 233, 229),
    'm': (246, 240, 248),
}


def cambiato(c):
    """il colore c come l'ha cambiato Bru nell'editor (strumenti/protagonisti/tavolozze.json, 'personaggi-yhvina')"""
    f = os.path.join(QUI, 'tavolozze.json')
    reg = json.load(open(f)).get('personaggi-yhvina', {}) if os.path.exists(f) else {}
    for v in reg.values():
        if tuple(v['originale']) == tuple(c):
            return tuple(v['colore'])
    return tuple(c)


def segmenti(seg):
    t = np.full((H, W), '.', '<U1')
    for y, x, s in seg:
        for i, c in enumerate(s):
            if c != '.':
                t[y, x + i] = c
    return t


def schizzo(*righe):
    g = np.full((len(righe), max(len(r) for r in righe)), '.', '<U1')
    for y, r in enumerate(righe):
        for x, c in enumerate(r):
            g[y, x] = c
    return g


# --- di spalle: testa e busto (righe 4-46)
S7 = lambda n: '7' * n
TESTA_D = segmenti([
    (4, 13, '1' * 11),
    (5, 11, '11' + S7(11) + '11'),
    (6, 9, '11' + S7(15) + '11'),
    (7, 8, '1' + S7(19) + '1'),
    (8, 7, '17dd' + S7(18) + '1'),
    (9, 6, '17ddd7dd' + S7(16) + '1'),
    (10, 5, '17dd7ddd7ddd77d' + S7(10) + '1'),
    (11, 5, 'a1d7ddd7ddd7ddd7dd' + S7(8) + '1'),
    (12, 4, 'ah17d77d777d777d777d' + S7(7) + '1'),
    (13, 4, 'af1' + S7(24) + '31'),
    (14, 4, 'af1' + S7(24) + '31'),
    (15, 4, 'af1' + S7(25) + '31'),
    (16, 4, 'ah1' + S7(25) + '31'),
    (17, 4, 'aa1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '77777' + '31'),
    (18, 4, '1' + '777777' + '1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '77777' + '31'),
    (19, 4, '177' + '1' + '777' + '1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '77777' + '31'),
    (20, 4, '177' + '1' + '777' + '1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '77777' + '31'),
    (21, 4, '177' + '1' + '777' + '1' + '7777' + '1' + '7777' + '1' + '7777' + '1' + '777' + '1' + '7' + '31'),
    (22, 4, '173' + '1' + '773' + '1' + '7773' + '1' + '7773' + '1' + '7773' + '1' + '773' + '1' + '7' + '31'),
    (23, 4, '133' + '1' + '733' + '1' + '7733' + '1' + '7733' + '1' + '7733' + '1' + '733' + '1' + '31'),
    (24, 4, '133' + '1' + '333' + '1' + '7333' + '1' + '7333' + '1' + '7333' + '1' + '733' + '1' + '31'),
    (25, 4, '133' + '1' + '333' + '1' + '3333' + '1' + '3333' + '1' + '3333' + '1' + '333' + '1' + '31'),
    (26, 4, '113' + '1' + '131' + '1' + '1331' + '1' + '1331' + '1' + '1331' + '1' + '131' + '1' + '31'),
    (27, 5, '1'), (27, 9, '1'), (27, 13, '113311331133'), (27, 28, '11371'),
    (28, 15, '11311311'), (28, 29, '1371'),
    (29, 16, 'gjjjjg'), (29, 29, '1371'),
    (30, 16, 'jllllj'), (30, 29, '1371'),
    (31, 16, 'gllllg'), (31, 29, '131'),
    (32, 16, '0111110'), (32, 29, '131'),
])
BUSTO_D = segmenti([
    (33, 13, '9jllllllllllj9'),
    (34, 9, 'bmm9j' + 'l' * 12 + 'j9mmb'),
    (35, 8, 'b' + 'm' * 5 + 'j' + 'l' * 10 + 'j' + 'm' * 5 + 'b'),
    (36, 7, 'b' + 'm' * 7 + 'j' + 'l' * 8 + 'j' + 'm' * 7 + 'b'),
    (37, 7, 'b' + 'm' * 8 + 'j' * 8 + 'm' * 8 + 'b'),
    (38, 7, 'b' + 'm' * 22 + 'kib'),
    (39, 8, 'bk' + 'm' * 19 + 'kib'),
    (40, 8, '26ai' + 'k' * 16 + 'ia62'),
    (41, 7, '1aaa6' + '6' * 16 + '6aaa1'),
    (42, 7, '1aaa6' + 'a' * 14 + '66' + '6aaa1'),
    (43, 7, '1aaa6' + '2' * 16 + '6aaa1'),
    (44, 7, '0a6aa6' + 'a' * 13 + '66aa6a1'),
    (45, 10, 'a66' + 'a' * 12 + '6' + '066a'),
    (46, 11, '662' + 'a' * 8 + '666' + '2' + '166'),
    (33, 29, '131'), (34, 29, '11'),              # la ciocca destra sopra la pelliccia
])

# --- gambe e scarpe (lo stinco a 5 toni: bordo in luce, chiaro, chiaro, ombra, bordo)
STINCO = 'glljg'
SCARPE = {
    'appoggio': schizzo('00000.', '0gjj0.', '088551', '015510', '.0000.'),   # di fronte, a terra: cinturino, collo del piede, punta
    'alzata': schizzo('00000', '0gjj0', '05510', '.000.'),                   # di fronte, sollevata o dietro
    'tallone': schizzo('00000', '05510', '01110', '.000.'),                  # di spalle, il tallone
    'suola': schizzo('00000', '01110', '08770', '07770', '.000.'),           # di spalle, alzata dietro: la suola verso di noi
}
XA, XB = 14, 21           # colonna sinistra dello stinco delle due gambe (A a sinistra di chi guarda)

# per fotogramma (12): sobbalzo, ondeggio dell'orlo, guanto A (dx verso il centro, dy)
SOB = [0, 0, -1, -1, -1, 0, 0, 0, -1, -1, -1, 0]
OND = [1, 1, 0, -1, -1, -1, -1, -1, 0, 1, 1, 1]
GUA = [(2, -5), (2, -4), (1, -2), (0, 0), (-1, -1), (-1, -2), (-1, -2), (-1, -2), (-1, -1), (0, 0), (1, -2), (2, -4)]
# gamba B per fotogramma (A = B sei fotogrammi dopo): riga della suola, scarpa, ginocchio fuori dalla gonna (righe;
# di spalle: 1 = il piede alzato davanti all'orlo)
FRONTE = [(72, 'appoggio', 3), (72, 'appoggio', 2), (72, 'appoggio', 0), (72, 'appoggio', 0), (72, 'appoggio', 0),
          (72, 'appoggio', 0), (68, 'alzata', 0), (67, 'alzata', 0), (67, 'alzata', 0), (69, 'alzata', 2),
          (70, 'alzata', 4), (71, 'appoggio', 4)]
RETRO = [(72, 'tallone', 0), (72, 'tallone', 0), (72, 'tallone', 0), (72, 'suola', 0), (69, 'suola', 1), (67, 'suola', 1),
         (66, 'suola', 1), (67, 'tallone', 0), (68, 'tallone', 0), (70, 'tallone', 0), (72, 'tallone', 0), (72, 'tallone', 0)]
FERMA = {False: (72, 'appoggio', 0), True: (72, 'tallone', 0)}


class Pezzi:
    """la posa ferma in lettere e i suoi pezzi: busto, guanti, gonna accorciata"""

    def __init__(self, ferma):
        ok = ferma[..., 3] > 0
        self.P = np.unique(ferma[ok][:, :3], axis=0)
        lab = lambda c: cv2.cvtColor(np.asarray(c, np.uint8).reshape(1, -1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
        LP = lab(self.P)
        # ogni lettera al colore piu' vicino della posa ferma (identico finche' Bru non cambia la tavolozza); un colore
        # cambiato nell'editor (tavolozze.json, ambito della posa ferma) passa al suo nuovo colore prima del confronto
        self.col = {k: tuple(int(v) for v in self.P[((LP - lab([cambiato(c)])[0]) ** 2).sum(1).argmin()])
                    for k, c in LETTERE.items()}
        inv = {}
        for k, c in self.col.items():
            inv.setdefault(c, k)
        F = np.full((H, W), '.', '<U1')
        for y, x in zip(*np.nonzero(ok)):
            c = tuple(int(v) for v in ferma[y, x, :3])
            F[y, x] = inv.get(c) or min(inv.items(), key=lambda kv: sum((a - b) ** 2 for a, b in zip(kv[0], c)))[1]
        guanto = set('01578i')
        self.GA = np.full((H, W), '.', '<U1')
        self.GB = np.full((H, W), '.', '<U1')
        for y in range(45, 55):
            for x in range(W):
                if F[y, x] in guanto:
                    if x <= 11:
                        self.GA[y, x] = F[y, x]
                    elif x >= 28:
                        self.GB[y, x] = F[y, x]
        g = (self.GA != '.') | (self.GB != '.')
        self.busto = F.copy()
        self.busto[47:] = '.'
        self.busto[g] = '.'
        gonna = F.copy()
        gonna[:47] = '.'
        gonna[g] = '.'
        gonna[71:] = '.'
        # 8 righe ripetute in meno (il tratto dritto della gonna): l'orlo dei disegni, alla riga 62
        righe = [y for y in range(47, 71) if y not in {54, 56, 58, 59, 60, 62, 64, 66}]
        self.gonna = np.full((H, W), '.', '<U1')
        for i, y in enumerate(righe):
            self.gonna[47 + i] = gonna[y]
        self.orlo = 47 + len(righe) - 1


def incolla(t, s, dx=0, dy=0):
    for y, x in zip(*np.nonzero(s != '.')):
        if 0 <= y + dy < H and 0 <= x + dx < W:
            t[y + dy, x + dx] = s[y, x]


def posa(t, s, x0, y0):
    for y, x in zip(*np.nonzero(s != '.')):
        if 0 <= y0 + y < H and 0 <= x0 + x < W:
            t[y0 + y, x0 + x] = s[y, x]


def stinco(t, x0, y0, y1):
    for y in range(max(0, y0), y1):
        for i, c in enumerate(STINCO):
            t[y, x0 + i] = c


def apertura(t, x0, orlo, h):
    """il ginocchio che spinge la gonna davanti: la gamba sopra l'orlo per h righe (la cima arrotondata), il bordo
    della stoffa intorno nel tono piu' scuro"""
    for k in range(h):
        y = orlo - k
        cima = k == h - 1
        for i, c in enumerate(STINCO):
            if not (cima and i in (0, 4)):
                t[y, x0 + i] = 'j' if (cima and i == 3) else c
        for xx in (x0 - 1, x0 + 5):
            if t[y, xx] != '.':
                t[y, xx] = '2'
    for xx in range(x0, x0 + 5):
        if t[orlo - h, xx] != '.':
            t[orlo - h, xx] = '2'


def fotogramma(pz, retro, f=None):
    """f None = la posa ferma"""
    t = np.full((H, W), '.', '<U1')
    tab = RETRO if retro else FRONTE
    if f is None:
        dy, ond, ga, gb = 0, 0, (0, 0), (0, 0)
        gambe = [(XA, FERMA[retro]), (XB, FERMA[retro])]
    else:
        dy, ond, ga, gb = SOB[f], OND[f], GUA[f], GUA[(f + 6) % 12]
        gambe = [(XA, tab[(f + 6) % 12]), (XB, tab[f])]
    orlo = pz.orlo + dy
    # gambe sotto la gonna (la piu' lontana prima)
    for x0, (yp, tipo, h) in sorted(gambe, key=lambda g: g[1][0]):
        if retro and h:
            continue
        s = SCARPE[tipo]
        stinco(t, x0, 50, yp - s.shape[0] + 1)
        posa(t, s, x0, yp - s.shape[0] + 1)
    # la gonna, l'orlo che ondeggia (0 alla vita, 1 pixel in fondo); di spalle senza l'ombra della gemma
    g = np.full((H, W), '.', '<U1')
    for y in range(47, pz.orlo + 1):
        s = round(ond * max(0, y - 53) / (pz.orlo - 53))
        for x in range(W):
            c = pz.gonna[y, x]
            if c != '.' and 0 <= x + s < W:
                g[y, x + s] = 'a' if (retro and y <= 48 and c == '1') else c
    incolla(t, g, 0, dy)
    for x0, (yp, tipo, h) in gambe:
        if retro and h:          # il piede alzato dietro: davanti all'orlo, col polpaccio sotto la gonna
            s = SCARPE[tipo]
            stinco(t, x0, orlo - 1, yp - s.shape[0] + 1)
            posa(t, s, x0, yp - s.shape[0] + 1)
        elif h:
            apertura(t, x0, orlo, h)
    if not retro:
        incolla(t, pz.busto, 0, dy)
        incolla(t, pz.GA, ga[0], ga[1] + dy)
        incolla(t, pz.GB, -gb[0], gb[1] + dy)
        return t
    incolla(t, BUSTO_D, 0, dy)
    incolla(t, TESTA_D, 0, dy)
    # di spalle: il guanto che va avanti finisce dentro e dietro il busto, quello che va indietro sale verso di noi
    sopra = t.copy()
    for G, (dx, dyy), verso in ((pz.GA, ga, 1), (pz.GB, gb, -1)):
        v = np.full((H, W), '.', '<U1')
        if dx > 0:
            incolla(v, G, verso * (dx + 1), dyy - 1 + dy)
            m = (v != '.') & (sopra == '.')
        else:
            incolla(v, G, verso * dx, dyy + dy)
            m = v != '.'
        t[m] = v[m]
    return t


def rgba(pz, t):
    o = np.zeros((H, W, 4), np.uint8)
    for y, x in zip(*np.nonzero(t != '.')):
        o[y, x, :3] = pz.col[t[y, x]]
        o[y, x, 3] = 255
    return o


def main():
    prev = sys.argv[1] if len(sys.argv) > 1 else None
    pz = Pezzi(np.asarray(Image.open(os.path.join(PERS, 'yhvina.png')).convert('RGBA')))
    uscite = {}
    for k, retro in (('giu', False), ('su', True)):
        fr = [rgba(pz, fotogramma(pz, retro, f)) for f in range(12)]
        ferma = rgba(pz, fotogramma(pz, retro))
        for a in fr + [ferma]:
            assert a[PIEDI, :, 3].any() and not a[PIEDI + 1:, :, 3].any(), k
        Image.fromarray(np.concatenate(fr, axis=1)).save(os.path.join(PERS, 'yhvina_%s.png' % k))
        Image.fromarray(ferma).save(os.path.join(PERS, 'yhvina_%s_ferma.png' % k))
        uscite[k] = (fr, ferma)
        colori = {tuple(c) for a in fr + [ferma] for c in a[a[..., 3] > 0][:, :3].tolist()}
        print(k, '12 fotogrammi + ferma, colori', len(colori))
    if prev:
        os.makedirs(prev, exist_ok=True)
        z = 5
        o = Image.new('RGBA', (13 * (W * z + 8), 2 * H * z + 8), (60, 62, 70, 255))
        for r, k in enumerate(('giu', 'su')):
            fr, ferma = uscite[k]
            for i, a in enumerate([ferma] + fr):
                o.alpha_composite(Image.fromarray(a).resize((W * z, H * z), Image.NEAREST), (i * (W * z + 8), r * (H * z + 8)))
        o.convert('RGB').save(os.path.join(prev, 'yhvina_cammino.png'))


if __name__ == '__main__':
    main()
