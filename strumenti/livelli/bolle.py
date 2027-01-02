# Le bollicine nei tubi criogenici della base (dicembre 2026). Bru: "Bisogna animare quei tubi di vetro con bollicine
# dentro, in modo che sembrino piu vivi, le bollicine vanno su".
#
#   /usr/bin/python3 -I strumenti/livelli/bolle.py [cartella_anteprime]      (dal pezzo, 2 s)
#
# Il tubo (pezzi/base/capsula_crio.png, dagli elementi della degenza) ha le sue bollicine disegnate, ferme: si staccano
# (i pixel piu' chiari della colonna di liquido in cui stanno, a gruppetti) e diventano le bollicine che salgono; dove
# erano torna il tono della colonna. Ogni bollicina sale dal fondo del liquido alla superficie e li' sparisce, ondeggia
# di un pixel; il giro torna su se stesso (N fotogrammi da MS ms). La striscia e' pezzi/base/capsula_crio_bolle.png; le
# zone coi tubi (la degenza, il laboratorio) la ricevono nei loro 'animati', sfasata per tubo ('sfasa': ogni tubo parte
# da un fotogramma diverso, preso dalla sua x). Rifallo dopo degenza.py e base_stanze.py (riscrivono i json delle zone)
# e dopo un ritocco del tubo nell'editor.
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
TUBO = 'pezzi/base/capsula_crio.png'
STRISCIA = 'pezzi/base/capsula_crio_bolle.png'
ZONE = ['base_degenza', 'base_laboratorio']
N, MS = 32, 90                   # il giro: 2,88 s
LIQUIDO = (58, 137)              # le righe del liquido dove salgono (sopra la superficie in fondo, sotto il bordo in cima)
SEME = 7
# le bollicine: quante, e quante volte salgono in un giro (le piccole piu' svelte)
QUANTE = 12


def liquido(t):
    r, g, b, a = (t[..., i].astype(int) for i in range(4))
    return (a > 0) & (b - r > 40) & (g - r > 30)


# le bollicine: anelli come quelli disegnati nel tubo, netti, nei toni del liquido (R un tono piu' chiaro del liquido
# sotto, H il riflesso chiaro in alto a sinistra: la luce viene da li')
FORME = [["..HR..", ".H..R.", "H....R", "R....R", ".R..R.", "..RR.."],
         [".HR.", "H..R", "R..R", ".RR."],
         [".H.", "H.R", ".R."],
         ["HR", "RR"],
         ["H"]]
# per ogni bollicina: la forma, quante volte sale in un giro (le piccole piu' svelte)
BOLLE = [(0, 1), (1, 1), (1, 1), (2, 2), (2, 1), (3, 2), (3, 2), (4, 2), (4, 2), (1, 1), (3, 2), (4, 2)]
CHIARO = (210, 240, 238)         # il tono piu' chiaro dei ciano della base (pixel_puri.py)


def tavolozza(t, L):
    v = np.unique(t[L][:, :3].astype(int), axis=0)
    return v


def piu_chiaro(base, P):
    """il tono del liquido un poco piu' chiaro di base (verso le bollicine disegnate)"""
    lum = P @ np.array([0.3, 0.59, 0.11])
    bl = np.array(base) @ np.array([0.3, 0.59, 0.11])
    target = np.array(base) * 0.62 + np.array(CHIARO) * 0.38
    ok = lum > bl + 6
    if not ok.any():
        return tuple(CHIARO)
    q = P[ok]
    return tuple(int(c) for c in q[np.argmin(((q - target) ** 2).sum(1))])


def bolle(t):
    """il pezzo senza le bollicine disegnate: i gruppetti piccoli (non le strisce lunghe del vetro) dei toni piu' chiari
    del liquido; ogni loro pixel prende il tono piu' comune della sua colonna li' vicino"""
    L = liquido(t)
    h, w = L.shape
    rgb = t[..., :3].astype(int)
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    pulito = t.copy()
    # il tono di ogni colonna (la moda del liquido) e i pixel piu' chiari di lui
    chiaro = np.zeros_like(L)
    for x in range(w):
        ys = np.nonzero(L[:, x])[0]
        if len(ys) < 10:
            continue
        for y in ys:                              # il tono della colonna li' vicino (in fondo il liquido e' piu' scuro)
            vic = [yy for yy in ys if abs(yy - y) <= 12]
            v, c = np.unique(lum[vic, x], return_counts=True)
            chiaro[y, x] = lum[y, x] > v[c.argmax()] + 8
    lab, n = ndimage.label(chiaro, structure=np.ones((3, 3)))
    via = np.zeros_like(L)
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if hh <= 9 and ww <= 9 and (lab[sl] == k).sum() <= 40:
            via[sl] |= lab[sl] == k
    for y, x in zip(*np.nonzero(via)):
        ys = [yy for yy in range(max(0, y - 7), min(h, y + 8)) if L[yy, x] and not via[yy, x]]
        if ys:
            v, c = np.unique(rgb[ys, x], axis=0, return_counts=True)
            pulito[y, x, :3] = v[c.argmax()]
    return pulito, L, int(via.sum())


def striscia(t, prove=None):
    pulito, L, tolti = bolle(t)
    h, w = L.shape
    y0, y1 = LIQUIDO
    P = tavolozza(t, L)
    xs = [x for x in range(w) if L[y0:y1, x].sum() > (y1 - y0) * 0.8]
    xa, xb = min(xs) + 2, max(xs) - 2
    rng = np.random.default_rng(SEME)
    quali = []
    for forma, giri in BOLLE[:QUANTE]:
        F = FORME[forma]
        quali.append({'f': F, 'x': int(rng.integers(xa, xb - len(F[0]))), 'fase': float(rng.random()), 'giri': giri,
                      'onda': float(rng.random()), 'ampio': int(rng.integers(0, 2))})
    fr = []
    corsa = (y1 - 2) - (y0 + 2)
    for f in range(N):
        q = pulito.copy()
        for b in quali:
            u = (f / N * b['giri'] + b['fase']) % 1.0
            F = b['f']
            yb = int(round((y1 - 2) - u * corsa)) - len(F) + 1
            xo = b['x'] + int(round(b['ampio'] * np.sin(2 * np.pi * (u * 2 + b['onda']))))
            for dy, riga in enumerate(F):
                for dx, ch in enumerate(riga):
                    y, x = yb + dy, xo + dx
                    if ch == '.' or not (y0 <= y < y1 and 0 <= x < w and L[y, x]):
                        continue
                    q[y, x, :3] = CHIARO if ch == 'H' else piu_chiaro(pulito[y, x, :3], P)
        fr.append(q)
    s = np.concatenate(fr, axis=1)
    Image.fromarray(s.astype(np.uint8)).save(os.path.join(ART, STRISCIA))
    print('pixel delle bollicine disegnate tolti', tolti, 'bollicine che salgono', len(quali), 'fotogrammi', N, s.shape)
    if prove:
        os.makedirs(prove, exist_ok=True)
        k = 4
        ims = [Image.fromarray(x.astype(np.uint8)).convert('RGB').resize((w * k, h * k), Image.NEAREST) for x in fr]
        ims[0].save(os.path.join(prove, 'bolle.gif'), save_all=True, append_images=ims[1:], duration=MS, loop=0)
        o = Image.new('RGB', (w * k * 4 + 24, h * k), (255, 255, 255))
        for i, j in enumerate((0, 8, 16, 24)):
            o.paste(ims[j], (i * (w * k + 8), 0))
        o.save(os.path.join(prove, 'bolle_foglio.png'))
    return s


def zone():
    for z in ZONE:
        f = os.path.join(ART, z + '.json')
        if not os.path.exists(f):
            continue
        meta = json.load(open(f, encoding='utf-8'))
        meta.setdefault('animati', {})[TUBO] = {'file': STRISCIA, 'n': N, 'ms': MS, 'sfasa': True}
        with open(f, 'w', encoding='utf-8') as g:
            json.dump(meta, g, indent=1, ensure_ascii=False)
        print(z, 'animati', list(meta['animati']))


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    t = np.asarray(Image.open(os.path.join(ART, TUBO)).convert('RGBA'))
    striscia(t, prove)
    zone()


if __name__ == '__main__':
    main()
