# i colori del livello sui pezzi ricalcati (ogni colore della tavolozza vera al suo posto nelle rampe del gioco):
# - i verdi (foglie, liane, il contorno scuro) sulla rampa della chioma (strumenti/livelli/piante.py CHIOMA): la luce
#   in proporzione, dal piu' scuro al piu' chiaro; la tinta e l'intensita' del gioco a quella luce, piu' meta' dello
#   scarto di tinta che il colore aveva dai verdi vicini (i verdi-blu delle ombre restano piu' blu di quelli delle foglie)
# - i bruni del tronco sulla rampa del tronco (TRONCO), allungata in basso verso il viola scuro dell'ombra
# - i fiori rossi sulla rampa dei fiori delle liane (FIORE_LIANA)
#   python3 -I ricolora.py cartella_pulita cartella_uscita repo
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

cart, out, repo = sys.argv[1:4]
# le rampe del livello, lette dal file (senza importarlo)
testo = open(os.path.join(repo, 'strumenti', 'livelli', 'piante.py'), encoding='utf-8').read()


def rampa(nome):
    import re
    i = testo.index('\n' + nome + ' = [')
    j = testo.index(']', i)
    return [tuple(int(v) for v in t) for t in re.findall(r'\((\d+),\s*(\d+),\s*(\d+)\)', testo[i:j])]


CHIOMA, TRONCO, FIORE = rampa('CHIOMA'), rampa('TRONCO'), rampa('FIORE_LIANA')
_M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
                [0.0883024619, 0.2817188376, 0.6299787005]])
_M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
                [0.0259040371, 0.7827717662, -0.8086757660]])


def oklab(rgb):
    c = np.asarray(rgb, float) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return np.cbrt(lin @ _M1.T) @ _M2.T


def _lin(lab):
    return (np.asarray(lab) @ np.linalg.inv(_M2).T) ** 3 @ np.linalg.inv(_M1).T


def rgb(lab):
    L, a, b = lab
    C, h = np.hypot(a, b), np.arctan2(b, a)
    lo, hi = 0.0, C
    lin = _lin([L, a, b])
    if lin.min() < -1e-4 or lin.max() > 1 + 1e-4:           # fuori dai colori possibili: meno intensita', stessa tinta
        for _ in range(30):
            m = (lo + hi) / 2
            t = _lin([L, m * np.cos(h), m * np.sin(h)])
            if t.min() < -1e-4 or t.max() > 1 + 1e-4:
                hi = m
            else:
                lo = m
        lin = _lin([L, lo * np.cos(h), lo * np.sin(h)])
    lin = np.clip(lin, 0, 1)
    s = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return tuple(int(round(v)) for v in np.clip(s * 255, 0, 255))


def lch(lab):
    return lab[0], np.hypot(lab[1], lab[2]), np.degrees(np.arctan2(lab[2], lab[1])) % 360


def lungo(r, L):
    """la rampa r (in ordine di luce) letta alla luce L: (C, h) interpolati"""
    P = [lch(oklab(c)) for c in r]
    Ls = [p[0] for p in P]
    L = float(np.clip(L, Ls[0], Ls[-1]))
    k = int(np.searchsorted(Ls, L) - 1)
    k = max(0, min(len(P) - 2, k))
    t = (L - Ls[k]) / max(1e-6, Ls[k + 1] - Ls[k])
    C = P[k][1] + (P[k + 1][1] - P[k][1]) * t
    dh = ((P[k + 1][2] - P[k][2] + 180) % 360) - 180
    return C, (P[k][2] + dh * t) % 360


def da_lch(L, C, h):
    return rgb([L, C * np.cos(np.radians(h)), C * np.sin(np.radians(h))])


tav = json.load(open(cart + '/tavolozza.json'))
src = np.array(tav['oklab'])
S = [lch(c) for c in src]
mat = []
for (L, C, h) in S:
    if C >= 0.09 and (h < 45 or h > 330):
        mat.append('fiore')
    elif (h >= 300 or h < 70) and C < 0.09:
        mat.append('legno')
    else:
        mat.append('verde')
mat = np.array(mat)
# i verdi: luce in proporzione fra il piu' scuro e il piu' chiaro; la tinta di riferimento dei verdi a ogni luce
# (media pesata dei vicini di luce) per misurare lo scarto
verdi = np.nonzero(mat == 'verde')[0]
Lv = np.array([S[j][0] for j in verdi])
L0, L1 = Lv.min(), Lv.max()
T0, T1 = lch(oklab(CHIOMA[0]))[0], lch(oklab(CHIOMA[-1]))[0]
nuovi = {}
for j in verdi:
    L, C, h = S[j]
    pesi = np.exp(-((Lv - L) / 0.06) ** 2)
    hs = np.array([S[q][2] for q in verdi])
    href = np.degrees(np.angle(np.sum(pesi * np.exp(1j * np.radians(hs))))) % 360
    cref = np.sum(pesi * np.array([S[q][1] for q in verdi])) / pesi.sum()
    Lt = T0 + (L - L0) / (L1 - L0) * (T1 - T0)
    Ct, ht = lungo(CHIOMA, Lt)
    dh = ((h - href + 180) % 360) - 180
    dh = float(np.clip(dh, -12, 12))
    nuovi[j] = da_lch(Lt, Ct * float(np.clip(C / max(cref, 1e-3), 0.7, 1.0)), ht + 0.5 * dh)
# il legno: la rampa del tronco con un passo in piu' in basso (verso il viola dell'ombra)
TR = [(40, 30, 46)] + list(TRONCO)
legno = np.nonzero(mat == 'legno')[0]
if len(legno):
    Ll = np.array([S[j][0] for j in legno])
    a0, a1 = lch(oklab(TR[0]))[0], lch(oklab(TR[-1]))[0]
    for j in legno:
        Lt = a0 + (S[j][0] - Ll.min()) / max(1e-6, Ll.max() - Ll.min()) * (a1 - a0)
        Ct, ht = lungo(TR, Lt)
        nuovi[j] = da_lch(Lt, Ct, ht)
fiori = np.nonzero(mat == 'fiore')[0]
if len(fiori):
    Lf = np.array([S[j][0] for j in fiori])
    a0, a1 = lch(oklab(FIORE[0]))[0], lch(oklab(FIORE[-1]))[0]
    for j in fiori:
        Lt = a0 + (S[j][0] - Lf.min()) / max(1e-6, Lf.max() - Lf.min()) * (a1 - a0)
        Ct, ht = lungo(FIORE, Lt)
        nuovi[j] = da_lch(Lt, Ct, ht)
NUOVA = np.array([nuovi[j] for j in range(len(src))], np.uint8)
print('tavolozza del livello:', len(set(map(tuple, NUOVA.tolist()))), 'colori')
for j in range(len(src)):
    print('  %-6s %s -> %s' % (mat[j], tuple(tav['rgb'][j]), tuple(int(v) for v in NUOVA[j])))
os.makedirs(out, exist_ok=True)
json.dump(dict(sorgente=tav['rgb'], livello=NUOVA.tolist(), materiale=mat.tolist()), open(out + '/tavolozza_livello.json', 'w'))
for f in sorted(glob.glob(cart + '/pezzo_*_indici.npy')):
    idx = np.load(f)
    i = int(os.path.basename(f).split('_')[1])
    if i < 9:
        # negli arbusti niente legno ne' fiori (pixel scappati dall'albero): al verde di luce piu' vicina
        for j in np.unique(idx[idx >= 0]):
            if mat[j] != 'verde':
                q = verdi[np.argmin(np.abs(Lv - S[j][0]))]
                idx[idx == j] = q
    h, w = idx.shape
    a = np.zeros((h, w, 4), np.uint8)
    a[idx >= 0, :3] = NUOVA[idx[idx >= 0]]
    a[..., 3] = (idx >= 0) * 255
    Image.fromarray(a).save('%s/pezzo_%d_livello.png' % (out, i))
    np.save('%s/pezzo_%d_indici.npy' % (out, i), idx)
