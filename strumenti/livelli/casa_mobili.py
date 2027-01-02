"""I mobili storti della grande casa (Bru, 2 gennaio 2027, cinque immagini, non nel repo: "ecco anche altri oggetti da inserire
nella grande casa"): l'armadio; il pendolo, la poltrona a righe, lo scrittoio, la libreria; il divano a righe; il pianoforte di
marmo nero col suo sgabello; il comodino col vaso. Su fondo trasparente, tratto fine, circa sette volte piu' grandi di Lei.
    /usr/bin/python3 -I strumenti/livelli/casa_mobili.py ARMADIO QUATTRO DIVANO PIANO COMODINO [cartella_anteprime]
Ognuno alla scala di Lei, da capo in pixel art (niente medie sfocate):
  - le linee scure del disegno ridotte al loro asse e riportate una per una, larghe un pixel e senza salti; attorno alla sagoma e ai
    buchi il contorno di un pixel, nel tono piu' scuro del materiale;
  - fra le linee tinte piatte, pochi toni per materiale (TINTE: quelle del disegno; la notte della casa le scurisce);
  - a mano quello che a questa misura non si leggerebbe: il quadrante, i tasti, le maniglie, le cerniere (RIFINITURE).
Scrive pezzi/casa/interni/<nome>.png e li aggiunge a elementi.json. Poi casa_stanze.py (le stanze) e notte.py."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402

ART, CART = ci.ART, ci.CART
LUCE = np.array([0.3, 0.59, 0.11])
# le tinte, dal contorno alla luce
TINTE = {'legno': [(42, 25, 20), (76, 45, 31), (110, 67, 42), (144, 91, 56), (176, 117, 73), (206, 149, 98)],
         'marmo': [(15, 16, 21), (33, 36, 43), (50, 54, 62), (69, 74, 83), (98, 104, 113), (146, 152, 158)],
         'chiaro': [(36, 22, 19), (112, 107, 104), (158, 152, 144), (196, 190, 178), (222, 216, 202)],
         'nero': [(16, 15, 18), (28, 27, 31), (41, 41, 45), (56, 56, 60)],
         'oro': [(52, 34, 18), (112, 78, 34), (164, 122, 54), (212, 172, 92)],
         'velluto': [(42, 20, 33), (86, 38, 60), (120, 56, 84), (152, 78, 106)]}
# nome: immagine, riquadro, altezza, da quale luce in giu' e' linea scura, materiali
OGGETTI = {'armadio_onda': (0, (171, 83, 847, 942), 118, 46, ('legno',)),
           'pendolo_onda': (1, (58, 54, 267, 704), 104, 42, ('legno', 'chiaro', 'oro')),
           'poltrona_righe': (1, (312, 334, 537, 704), 59, 34, ('legno', 'chiaro', 'nero')),
           'scrittoio_onda': (1, (573, 352, 962, 704), 58, 42, ('legno',)),
           'libreria_onda': (1, (997, 90, 1293, 704), 98, 42, ('legno',)),
           'divano_righe': (2, (60, 149, 1188, 747), 67, 30, ('legno', 'chiaro', 'nero')),
           'pianoforte': (3, (108, 115, 915, 942), 98, 17, ('marmo', 'chiaro', 'oro', 'velluto')),
           'comodino_onda': (4, (233, 117, 791, 925), 62, 46, ('legno',))}


def materiale(a, quali):
    """di che cosa e' fatto ogni pixel del disegno"""
    r, g, b = [a[..., k].astype(int) for k in range(3)]; su = a.max(-1).astype(int); giu = a.min(-1).astype(int); croma = su - giu
    o = np.full(a.shape[:2], 0, np.int8)                                          # indice in `quali`
    for k, q in enumerate(quali):
        if q == 'chiaro': o[(su > 105) & (croma < 62) & (r - b < 62)] = k
        elif q == 'nero': o[(su <= 105) & (croma < 20)] = k
        elif q == 'oro': o[(r - b > 62) & (g - b > 34) & (su > 120) & (g * 1.0 > r * 0.66)] = k
        elif q == 'velluto': o[(r - g > 22) & (b - g > 4)] = k
    return o


def assi(D):
    """l'asse delle linee scure, largo un pixel"""
    return cv2.ximgproc.thinning(D.astype(np.uint8) * 255) > 0


def riporta(S, w, h):
    """l'asse nella griglia piccola: ogni quadretto attraversato davvero, poi via gli angoli di troppo (linee a un pixel)"""
    H, W = S.shape; fx, fy = W / w, H / h
    ys, xs = np.nonzero(S); n = np.zeros((h, w), int)
    np.add.at(n, (np.minimum((ys / fy).astype(int), h - 1), np.minimum((xs / fx).astype(int), w - 1)), 1)
    o = n >= 0.42 * min(fx, fy)
    for y, x in np.argwhere(o):
        su, giu, sx, dx = (0 < y and o[y - 1, x]), (y < h - 1 and o[y + 1, x]), (0 < x and o[y, x - 1]), (x < w - 1 and o[y, x + 1])
        if (su or giu) and (sx or dx) and su + giu + sx + dx == 2 and n[y, x] < 0.95 * min(fx, fy):
            o[y, x] = False                                       # un gomito: la linea passa in diagonale
    return o


def pezzo(a, m, alto, scuro, quali, unisci=0.5):
    H, W = m.shape; h = alto; w = int(round(alto * W / H)); fx, fy = W / w, H / h
    L = a @ LUCE; D = m & (L < scuro); mat = materiale(a, quali)
    fuori = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]                       # quanto dista dalla sagoma
    c = int(round(unisci * fx)); yy, xx = np.ogrid[-c:c + 1, -c:c + 1]                         # due linee a meno di un pixel: una sola
    D2 = ndi.binary_closing(np.pad(D, c + 1), xx * xx + yy * yy <= c * c)[c + 1:-c - 1, c + 1:-c - 1] & m
    linee = assi(D2 & (ndi.distance_transform_edt(D2) < (0.6 + unisci) * fx)) & (fuori > 1.1 * fx)
    lin = riporta(linee, w, h)
    A = lambda v: cv2.resize(v.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)      # noqa: E731
    sag = A(m) > 0.5
    o = np.zeros((h, w, 4), np.uint8); buono = m & ~D
    cop = np.stack([A(buono & (mat == k)) for k in range(len(quali))], -1); q = cop.argmax(-1)
    vuoti = sag & (cop.max(-1) < 0.02); i = ndi.distance_transform_edt(vuoti, return_distances=False, return_indices=True); q = q[i[0], i[1]]
    for k, nome in enumerate(quali):
        T = np.array(TINTE[nome], np.uint8); mk = buono & (mat == k)
        if mk.sum() < 30: continue
        g = lambda u: ndi.gaussian_filter(A(u), 0.55)                            # i quadretti quasi tutti linea prendono la luce dai vicini   # noqa: E731
        v = g(np.where(mk, L, 0)) / np.maximum(g(mk), 1e-4); v = v[i[0], i[1]]
        z = sag & (q == k)
        # i livelli: i toni del disegno divisi in parti, il contorno escluso
        liv = np.percentile(L[mk], SOGLIE[nome]); t = 1 + np.searchsorted(liv, v)
        t = piatto(t, z & ~lin); o[z, :3] = T[np.clip(t[z], 1, len(T) - 1)]; o[lin & z, :3] = T[0 if nome in ('marmo', 'nero') else 1]
    o[sag, 3] = 255
    orlo = sag & ~ndi.binary_erosion(sag, border_value=0)
    for k, nome in enumerate(quali): o[orlo & (q == k), :3] = TINTE[nome][0]
    return o


# dove cambiano i toni (percentili della luce di ogni materiale, senza le linee)
SOGLIE = {'legno': (7, 24, 62, 93), 'marmo': (18, 50, 84, 96), 'chiaro': (6, 22, 55), 'nero': (45, 85), 'oro': (25, 70), 'velluto': (25, 75)}


def piatto(t, z, giri=3):
    """tinte piatte: via i pixel soli e le file a scacchi; ognuno prende il tono piu' comune attorno, nello stesso materiale"""
    for _ in range(giri):
        p = np.pad(np.where(z, t, -1), 1, constant_values=-1); N = np.stack([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
                                                                             for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
        uguali = (N == t).sum(0); diritti = (N[[1, 3, 4, 6]] == t).sum(0); conta = np.stack([(N == k).sum(0) for k in range(0, 8)]); piu = conta.argmax(0)
        t = np.where(z & ((uguali <= 2) | (diritti == 0)) & (conta.max(0) > uguali), piu, t)
    return t


# il vaso sul comodino e il quadrante del pendolo, a mano: k il contorno, 1-5 il legno dall'ombra alla luce, '.' il vuoto, '-' resta
VASO = (".kkkkkkk.", "k5443321k", ".kkkkkkk.", "..k432k..", "..k432k..", ".k54321k.", ".k5kk31k.", "k54k.k31k", "k54k.k31k", "k544kk21k", "k5443321k",
        ".k43321k.", "..kkkkk..")


def rifinisci(nome, o):
    L, M, C, O, V = [[(*c, 255) for c in TINTE[k]] for k in ('legno', 'marmo', 'chiaro', 'oro', 'velluto')]
    if nome == 'pianoforte':
        ch = (o[..., :3] @ LUCE > 90) & (o[..., 0] > o[..., 2] + 6)               # il chiaro sta solo sui tasti, le vene sono del marmo
        y0, y1 = TASTI[:2]; f = ch.copy(); f[y0 - 3:y1 + 2, TASTI[2]:TASTI[3]] = False
        oro = (o[..., 0].astype(int) - o[..., 2] > 40)
        o[f & ~oro] = M[4]
        for (x0, v0), (x1, v1) in VENE:                                             # le vene del marmo
            n = max(abs(x1 - x0), abs(v1 - v0))
            for k in range(n + 1):
                x, y = x0 + round((x1 - x0) * k / n), v0 + round((v1 - v0) * k / n) + (k % 5 == 3)
                if o[y, x, 3] and o[y, x, :3].sum() > 90: o[y, x] = M[5 if k % 7 == 2 else 4]
        for x in (42, 47, 52):                                                    # i tre pedali
            o[84:88, x - 1:x + 3] = M[0]; o[85:87, x:x + 2] = O[2]; o[85, x] = O[3]; o[87, x:x + 2] = O[1]
        for x in range(TASTI[2], TASTI[3]):                                       # la fila d'ottone sopra i tasti, i tasti neri a due e a tre
            o[y0 - 3, x] = O[2 if x % 9 else 1]
            o[y0 - 2, x] = M[0]
            for y in range(y0, y1): o[y, x] = C[4 if y < y1 - 1 else 2]
            o[y1, x] = M[0]
            if (x - TASTI[2]) % 14 in (1, 3, 7, 9, 11):
                for y in range(y0, y0 + 3): o[y, x] = M[0]
    if nome == 'pendolo_onda':
        cx, cy, R = QUADRANTE; yy, xx = np.mgrid[0:o.shape[0], 0:o.shape[1]]; d = np.hypot(xx - cx, yy - cy)
        o[d < R + 1.4] = O[1]; o[(d < R + 1.4) & (xx + yy < cx + cy)] = O[3]; o[(d < R + 1.4) & (np.abs(xx + yy - cx - cy) < 5)] = O[2]
        o[d < R + 0.3] = C[4]; o[(d < R + 0.3) & (xx + yy > cx + cy + 5)] = C[3]
        for k in range(12):
            a = k * np.pi / 6; x, y = int(round(cx + (R - 1.2) * np.sin(a))), int(round(cy - (R - 1.2) * np.cos(a))); o[y, x] = L[1]
            if k % 3 == 0: o[int(round(cy - (R - 2.2) * np.cos(a))), int(round(cx + (R - 2.2) * np.sin(a)))] = L[1]
        for dx, dy in ((-1, -1), (-2, -1), (-3, -2), (-4, -3), (1, -1), (2, -2), (3, -2), (4, -3)): o[cy + dy, cx + dx] = L[0]
        o[cy, cx] = O[2]
        giu = (yy > cy + R + 6) & (xx > 10) & (xx < 19) & (o[..., 0].astype(int) - o[..., 2] > 20) & (o[..., 1] > o[..., 0] * 0.6) & (o[..., 3] > 0) & (o[..., 0] < 60)
        o[giu & (yy < 62)] = O[2]                                          # l'asta
        o[(d < R + 2.2) & (d >= R + 0.3) & (np.abs(o[..., 0].astype(int) - o[..., 2]) < 20)] = O[1]
    if nome == 'armadio_onda':
        o[56:69, 42:51] = L[4]; o[60:69, 48:51] = L[3]; o[56:69, 46] = L[1]                    # le maniglie, ai lati della fessura
        for x in (43, 48):
            for y in range(56, 67): o[y, x + (1 if 58 < y < 64 else 0) * (-1 if x < 46 else 1)] = L[1 if y in (56, 66) else 5]; o[y, x + 1 + (1 if 58 < y < 64 else 0) * (-1 if x < 46 else 1)] = L[1]
        for x, y in ((17, 36), (17, 88), (75, 36), (75, 88)): o[y:y + 6, x:x + 2] = L[5]; o[y:y + 6, x + 1] = L[2]; o[y + 5, x:x + 2] = L[1]     # le cerniere
    if nome == 'comodino_onda':
        x0 = VASO_X; o[:12, x0 - 2:x0 + 12] = 0
        o = np.pad(o, ((1, 0), (0, 0), (0, 0)))
        for j, riga in enumerate(VASO):
            for i, ch in enumerate(riga):
                if ch in 'k12345': o[j, x0 + i] = L[0 if ch == 'k' else int(ch)]
                elif j > 9: pass
    return o


TASTI = (47, 53, 8, 88)
VENE = [((34, 37), (42, 29)), ((42, 29), (46, 30)), ((52, 36), (59, 30)), ((12, 39), (21, 35)), ((70, 41), (79, 36)), ((20, 10), (28, 15)), ((56, 7), (64, 9)),
        ((86, 9), (91, 19)), ((3, 20), (7, 28)), ((14, 83), (21, 80)), ((74, 82), (80, 79)), ((60, 56), (72, 57)), ((84, 84), (89, 88))]
QUADRANTE = (16, 23, 8)
VASO_X = 26


def main():
    if len(sys.argv) < 6: sys.exit(__doc__)
    fogli = [np.asarray(Image.open(p).convert('RGBA')) for p in sys.argv[1:6]]; prove = sys.argv[6] if len(sys.argv) > 6 else None
    elenco = json.load(open(os.path.join(ART, CART, 'elementi.json'), encoding='utf-8'))['elementi']; fatti = {}
    for nome, (k, (x0, y0, x1, y1), alto, scuro, quali) in OGGETTI.items():
        im = fogli[k][y0:y1, x0:x1]
        o = rifinisci(nome, pezzo(im[..., :3], im[..., 3] > 128, alto, scuro, quali, 0.95 if nome == 'armadio_onda' else 0.5)); fatti[nome] = o; h, w = o.shape[:2]
        Image.fromarray(o).save(os.path.join(ART, CART, nome + '.png'))
        elenco[nome] = {'file': CART + nome + '.png', 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': 'in_piedi'}
        print('%-16s %3d x %3d  colori %d' % (nome, w, h, len(np.unique(o[o[..., 3] > 0][:, :3], axis=0))))
    ci.scrivi_elenco(elenco)
    if prove:
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        o = Image.new('RGBA', (1630, 1110), (70, 62, 70, 255)); x, y, alta = 4, 4, 0
        for q in [Image.fromarray(t) for t in fatti.values()] + [lei]:
            z = q.resize((q.width * 4, q.height * 4), 0)
            if x + z.width > 1625: x, y, alta = 4, y + alta + 8, 0
            o.alpha_composite(z, (x, y)); x += z.width + 10; alta = max(alta, z.height)
        o.convert('RGB').save(os.path.join(prove, 'mobili.png'))


if __name__ == '__main__':
    main()
