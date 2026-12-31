"""La grande casa: i mobili della stanza della vecchia (31 dicembre 2026; Bru: "la stanza della vecchia, qui c'e' una scrivania con
un libro, il suo letto di lusso il suo bagno personale e librerie").

    /usr/bin/python3 -I strumenti/livelli/casa_vecchia.py [cartella_prove]      (8 s, dai pezzi della casa)

Rimontati dai pezzi dei fogli di Bru, stessi pixel: il letto a baldacchino dei genitori (allargato raddoppiando le file che si
notano meno, casa_peluche.allarga) in velluto rosso cupo, mogano e oro; la scrivania dai due fianchi della credenza, col piano di
pelle, il libro aperto, il calamaio e il candelabro; il tappeto col metodo di casa_tappeto.py; la carta damascata della sala da
pranzo in verde scuro. In pezzi/casa/interni/ e nel suo elementi.json (casa_interni.ALTRI). La stanza e il bagno li compone
casa_stanze.py; poi notte.py --zona casa_vecchia e casa_bagno_vecchia."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import casa_peluche as cp         # noqa: E402
import casa_tappeto as ct         # noqa: E402
from casa_pranzo import senza_fiamma  # noqa: E402
from casa_scale import ART        # noqa: E402

LUCE = np.array([.3, .59, .11])
VELLUTO = [(0, (20, 8, 13)), (24, (44, 14, 22)), (44, (76, 24, 34)), (64, (108, 36, 44)), (84, (138, 54, 56)), (104, (164, 78, 72)),
           (140, (190, 112, 98))]
CARTA = [(0, (13, 18, 17)), (26, (22, 31, 29)), (40, (31, 45, 40)), (54, (42, 60, 51)), (68, (62, 77, 57)), (84, (94, 98, 64)),
         (120, (126, 122, 82))]
ORO = [(74, 48, 24), (118, 82, 38), (164, 122, 58), (206, 168, 92), (236, 210, 142)]
NERO = (22, 14, 12)


def carica(nome):
    return np.asarray(Image.open(os.path.join(ART, ci.CART, nome + '.png')).convert('RGBA')).copy()


def rampa(rgb, R):
    L = rgb.astype(float) @ LUCE
    return np.stack([np.interp(L, [a for a, _ in R], [c[k] for _, c in R]) for k in range(3)], -1)


def tinta(a, dove, R):
    a[..., :3] = np.where(dove[..., None], np.round(rampa(a[..., :3], R)), a[..., :3]).astype(np.uint8)


def viola(a):
    q = a[..., :3].astype(int)
    return (a[..., 3] > 0) & (q[..., 2] > q[..., 1] + 9) & (q[..., 0] > q[..., 1] + 9)


def mogano(a, dove):
    q = a[..., :3].astype(float) * [0.93, 0.76, 0.74]
    a[..., :3] = np.where(dove[..., None], np.clip(q, 0, 255), a[..., :3]).astype(np.uint8)


def disegna(a, x, y, righe, toni):
    for j, r in enumerate(righe):
        for i, c in enumerate(r):
            if c != '.':
                a[y + j, x + i] = (*toni[c], 255)


TONI = {'k': NERO, '0': ORO[0], '1': ORO[1], '2': ORO[2], '3': ORO[3], '4': ORO[4], 'r': (120, 24, 34), 'R': (190, 62, 62), 'b': (92, 26, 32),
        'p': (214, 203, 170), 'P': (188, 176, 142), 'q': (150, 138, 108), 't': (112, 98, 78), 's': (44, 52, 62), 'S': (86, 100, 116),
        'w': (222, 224, 220)}
POMO = [".k3k.", "k343k", "k232k", ".k1k.", "..0.."]
STEMMA = ["......k3k......", "..k..k343k..k..", ".k3k.k232k.k3k.", ".k23k2rRr2k32k.", "..k223rrr322k..", "...k1223221k...", "....k11111k....", ".....kkkkk....."]
LIBRO = ["..kkkkkkkkk.kkkkkkkkk..", ".kpppppppPqkpppppppPPk.", ".kpttttpPPqkpttttttPPk.", ".kpppppppPqkpppppppPPk.", ".kptttttpPqkptttttpPPk.",
         "kpppppppPPqkppppppppPPk", "kpttttttPPqkptttttpPPPk", "kpppppppPPqkppppppppPPk", "kPPPPPPPqqqkqqPPPPPPPPk", "kbbbbbbbbbbkbbbbbbbbbbk",
         ".kkkkkkkkkkkkkkkkkkkkk."]
CALAMAIO = ["......ww", ".....wS.", "....wS..", "...wS...", "..kSk...", ".kssSk..", "ksssSSk.", "ksssssk.", ".kkkkk.."]


def letto():
    a = cp.allarga(carica('letto_grande'), 30)
    h, w = a.shape[:2]
    v = panno = viola(a)
    v = cv2.morphologyEx(v.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    v &= (a[..., 3] > 0) & (np.arange(h)[:, None] < 132)
    grigio = (a[..., :3].astype(int).max(-1) - a[..., :3].astype(int).min(-1) < 34) & (a[..., :3] @ LUCE > 92)      # lenzuola e cuscini
    trave = np.zeros((h, w), bool); trave[45:54] = True
    dentro = (np.arange(w) > 8) & (np.arange(w) < w - 9)
    mogano(a, (a[..., 3] > 0) & ~v & ~grigio)
    tinta(a, v & ~(trave & dentro[None]), VELLUTO)
    # la trave del baldacchino, dorata, con le sue rosette
    for y, c in ((45, 3), (46, 3), (47, 2), (48, 2), (49, 2), (50, 1), (51, 1), (52, 0)):
        a[y, dentro, :3] = ORO[c]
    for x in range(14, w - 12, 9):
        disegna(a, x, 46, ["010", "141", "010"], TONI)
    # la frangia d'oro sotto le mantovane: dove il velluto chiaro finisce sul buio
    m = v.copy(); m[:54] = False; m[70:] = False
    fine = m & ~np.roll(m, -1, 0)
    L = a[..., :3] @ LUCE
    for y, x in zip(*np.nonzero(fine)):
        if L[y + 1, x] < 46 and L[y - 1, x] > 50:
            a[y, x, :3] = ORO[3 if x % 3 else 2]
            if x % 3 != 2:
                a[y + 1, x, :3] = ORO[1]
    # il profilo della pediera
    q = a[..., :3].astype(int)
    chiaro = (np.arange(h)[:, None] > 121) & (np.arange(h)[:, None] < 135) & ((q @ LUCE) > 84) & (q[..., 0] > q[..., 2] + 22) & dentro[None] & \
        ~panno
    a[chiaro, :3] = ORO[3]
    sotto = np.roll(chiaro, 1, 0) & ~chiaro & (np.arange(h)[:, None] < 137)
    a[sotto, :3] = ORO[1]
    n, lb, st, _ = cv2.connectedComponentsWithStats(chiaro.astype(np.uint8), connectivity=8)
    c = w // 2
    disegna(a, c - 7, 137, STEMMA, TONI)
    # i pomi in cima alle quattro colonne e al centro
    a = np.pad(a, ((3, 0), (0, 0), (0, 0)))
    for x0, x1 in ((0, 7), (9, 30), (w // 2 - 8, w // 2 + 8), (w - 30, w - 9), (w - 7, w)):
        s = a[:, x0:x1, 3] > 0
        y = int(np.argmax(s.any(1)))
        x = x0 + int(np.round(np.nonzero(s[y + 1])[0].mean()))
        disegna(a, int(np.clip(x - 2, 0, w - 5)), max(0, y - 3), POMO, TONI)
    return a


def scrivania():
    c = carica('credenza')
    fronte = np.delete(c[37:80], [15, 16, 17, 18, 26, 27, 28, 29, 30], axis=0)                      # le ante piu' basse
    h = fronte.shape[0]
    sx, dx = fronte[:, 1:32].copy(), fronte[:, 29:60].copy()
    W, buco, TOP = 100, 34, 23
    a = np.zeros((TOP + h, W, 4), np.uint8)
    a[TOP:, 2:33] = sx
    a[TOP:, W - 33:W - 2] = dx
    # in mezzo: il cassetto, e sotto il posto per le gambe
    cas = cp.allarga(fronte[:10, 5:29], buco - 24)
    x0 = 33
    a[TOP:TOP + 10, x0:x0 + buco] = cas
    a[TOP + 10:TOP + h - 5, x0:x0 + buco] = (*NERO, 255)
    a[TOP + 12:TOP + h - 7, x0 + 5:x0 + buco - 5] = (38, 25, 19, 255)
    a[TOP + 12, x0 + 5:x0 + buco - 5] = (30, 19, 15, 255)
    a[TOP + h - 5:, x0:x0 + buco] = 0
    legno = a[..., 3] > 0
    # il piano: il legno della credenza, piu' profondo, con la pelle incorniciata d'oro
    piano = np.concatenate([c[33:34, 28:40]] * 1)
    base, luce, scuro = (142, 112, 90), (156, 126, 102), (118, 86, 62)
    a[:TOP, 0:W] = (*base, 255)
    a[0, :] = a[TOP - 1, :] = (*NERO, 255); a[:, 0][:TOP] = a[:, W - 1][:TOP] = (*NERO, 255)
    a[TOP - 4:TOP - 1, 1:W - 1] = (*scuro, 255); a[TOP - 4, 1:W - 1] = (*luce, 255)
    for y, x1, x2 in ((1, 30, 58), (2, 6, 20), (17, 60, 88), (18, 8, 26)):                         # le venature
        a[y, x1:x2, :3] = scuro
    mogano(a, a[..., 3] > 0)
    a[3:18, 6:W - 6] = (*ORO[1], 255)
    a[4:17, 7:W - 7] = (62, 26, 32, 255); a[4, 7:W - 7] = (48, 19, 25, 255); a[16, 7:W - 7] = (78, 34, 40, 255)
    a[TOP - 1, 1:W - 1] = (*ORO[0], 255)
    # le maniglie d'ottone
    q = a[..., :3].astype(int)
    for y0, y1, xs in ((TOP + 3, TOP + 7, (12, 23)), (TOP + 3, TOP + 7, (W - 24, W - 12)), (TOP + 3, TOP + 7, (x0 + 6, x0 + buco - 6))):
        t = a[y0:y1, xs[0]:xs[1]]
        m = (t[..., :3] @ LUCE) > 96
        t[m] = (*ORO[3], 255)
    # le cose sul piano
    su = 30                                                             # quanto sale il candelabro
    a = np.pad(a, ((su, 0), (0, 0), (0, 0)))
    disegna(a, 39, su + 5, LIBRO, TONI)
    disegna(a, 27, su + 5, CALAMAIO, TONI)
    k = senza_fiamma(carica('candelabro'))
    y, x = su + 13 - k.shape[0], 70
    t = a[y:y + k.shape[0], x:x + k.shape[1]]
    ombra = np.zeros(a.shape[:2], bool); ombra[su + 11:su + 14, x + 6:x + 21] = True
    a[ombra & (a[..., 3] > 0), :3] = (a[ombra & (a[..., 3] > 0), :3] * 0.6).astype(np.uint8)
    t[k[..., 3] > 0] = k[k[..., 3] > 0]
    return a


def tappeto(L, P):
    ct.L, ct.P = L, P
    t = np.dstack([ct.dritto(), np.full((P, L), 255, np.uint8)])
    yy, xx = np.mgrid[0:P, 0:L]
    d = np.minimum.reduce([yy, P - 1 - yy, xx, L - 1 - xx])
    l = t[..., :3] @ LUCE
    campo = d >= ct.BORDO
    segni = campo & (np.abs(t[..., :3].astype(int) - ct.STOFFA).sum(2) > 24)
    tinta(t, viola(t) & campo, VELLUTO)
    # il campo: il disegno del damasco, appena piu' chiaro e piu' scuro della stoffa, centrato
    c = carica('carta_damasco')
    m = (c[..., :3] @ LUCE)[(yy - P // 2 + 29 + 59 * 9) % 59, (xx - L // 2 + 40 + 80 * 9) % 80]
    for soglia, col in ((0, (88, 28, 37)), (46, (100, 33, 41)), (62, (114, 40, 46)), (74, (126, 48, 51))):
        t[campo & ~segni & (m >= soglia), :3] = col
    tinta(t, d < ct.BORDO, VELLUTO)                                     # il fregio: rosso cupo, il rilievo d'oro
    fregio = (d > 0) & (d < ct.BORDO)
    for soglia, k in ((76, 0), (92, 1), (108, 2), (128, 3)):
        t[fregio & (l > soglia), :3] = ORO[k]
    return t


def carte():
    """la cella (per i muri attorno) e la parete larga 1120: un tratto sano di quella rossa, 80 px che si ripetono, e a sinistra
    la sua ragnatela"""
    out = {}
    c = carica('carta_damasco')
    tinta(c, c[..., 3] > 0, CARTA)
    out['carta_vecchia'] = c
    m = carica('carta_damasco_muro')
    x = np.arange(1120)
    q = m[:, 640 + x % 80].copy()
    rag = m[:, 20:140]
    q[:, 20:140] = rag
    rosso = q[..., 0].astype(int) > q[..., 1] + 11
    rosso = cv2.morphologyEx(rosso.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    chiaro = (q[..., :3] @ LUCE) > 92
    rosa = chiaro & (q[..., 0].astype(int) > q[..., 1] + 24)              # il rosso rimasto negli strappi: intonaco
    q[rosa, :3] = np.stack([(q[rosa, :3] @ LUCE) * k for k in (1.04, 0.98, 0.84)], -1).clip(0, 255).astype(np.uint8)
    tinta(q, rosso & ~chiaro, CARTA)
    out['carta_vecchia_muro'] = q
    return out


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    P = {'letto_vecchia': letto(), 'scrittoio': scrivania(), 'tappeto_vecchia': tappeto(286, 128), **carte()}
    pe = os.path.join(ART, ci.CART, 'elementi.json')
    with open(pe) as f:
        tutto = json.load(f)
    for nome, a in P.items():
        Image.fromarray(a).save(os.path.join(ART, ci.CART, nome + '.png'))
        tutto['elementi'][nome] = {'file': ci.CART + nome + '.png', 'w': a.shape[1], 'h': a.shape[0], 'tipo': 'in_piedi' if nome in ('letto_vecchia', 'scrittoio') else 'parete'}
    with open(pe, 'w') as f:
        json.dump(tutto, f, indent=1)
    print({n: a.shape[1::-1] for n, a in P.items()}, {n: len(np.unique(a[a[..., 3] > 0][:, :3], axis=0)) for n, a in P.items()})
    if prove:
        o = Image.new('RGBA', (1660, 1330), (92, 66, 44, 255))
        for nome, k, x, y in (('letto_vecchia', 6, 0, 0), ('scrittoio', 7, 900, 10), ('tappeto_vecchia', 3, 0, 1010), ('carta_vecchia_muro', 2, 900, 700),
                              ('carta_vecchia', 4, 900, 1010)):
            im = Image.fromarray(P[nome]); im = im.resize((im.width * k, im.height * k), Image.NEAREST)
            o.alpha_composite(im.crop((0, 0, min(im.width, 1660 - x), min(im.height, 1330 - y))), (x, y))
        o.convert('RGB').save(os.path.join(prove, 'mobili_vecchia.png'))


if __name__ == '__main__':
    main()
