"""Lei in posa JoJo, di fronte, dal disegno 107 di Bru ("animazione jojo posing aura farming menacing"): gambe larghe,
una mano sul fianco, l'altro braccio alzato accanto alla testa, lo sguardo minaccioso. La posa e' davanti_jojo_posa.png
(il disegno di Bru portato sulla griglia 40x74 e sulla tavolozza della ferma, con tre stelle e il braccio alzato piu'
corto, lungo come quello della ferma: Bru, "il braccio destro nella ref e' troppo lungo". Si accorcia in proporzione,
come nel disegno: l'avambraccio perde 3 righe, il braccio fra spalla e gomito 2, il gomito resta in fuori).
L'animazione, 16 fotogrammi da 90 ms (le ゴ "menacing" ai lati c'erano e Bru le ha tolte):
- l'aura: un alone viola intorno a lei, piu' chiaro attaccato al corpo, e fuori lingue di fiamma che salgono;
- il respiro: il corpo sale di 1 pixel e torna giu'; l'orlo e le gambe stanno fermi e il pixel in piu' si perde in una
  piega del pantaloncino scuro (v239: prima si ripeteva una riga della coscia e dello stivale);
- il ciuffo sventola nel vento dell'aura: le punte salgono di 1 pixel ogni due fotogrammi.
Tela 48x84: lei sta a x 4, y 10 (le suole alla riga 82), intorno c'e' posto per l'aura.
uso: jojo_davanti.py davanti_jojo_posa.png striscia.png anteprima.gif foglio.png"""
import math
import sys

import numpy as np
from PIL import Image

src = np.asarray(Image.open(sys.argv[1]).convert('RGBA')).copy()
H, W = src.shape[:2]
TW, TH, OX, OY = 48, 84, 4, 10
N = 16
DURATE = [90] * N
CORPO = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 0, 0, 0]
VENTO = [0, 1, 1, 0] * 4                      # le punte del ciuffo, sopra il respiro

LATTICE = {(6, 7, 15), (22, 37, 52), (49, 59, 70), (69, 79, 85)}


def lineare(r, r0, d0, r1, d1):
    t = min(max((r - r0) / float(r1 - r0), 0.0), 1.0)
    return d0 + (d1 - d0) * t


def laccio():
    op = src[..., 3] > 0
    cima = int(np.nonzero(op.any(axis=1))[0].min())
    for y in range(cima, cima + 30):
        if sum(1 for x in range(W) if op[y, x] and tuple(src[y, x, :3]) in LATTICE) >= 3:
            return y
    raise SystemExit('laccio non trovato')


def punte(regione, origine, frazione):
    # la distanza dal laccio camminando dentro i capelli: le punte sono i pixel piu' lontani (il confine segue la
    # forma di ogni ciocca)
    d = np.full((H, W), -1, int)
    coda = [tuple(q) for q in np.argwhere(origine & regione)]
    for q in coda:
        d[q] = 0
    i = 0
    while i < len(coda):
        y, x = coda[i]; i += 1
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and regione[yy, xx] and d[yy, xx] < 0:
                    d[yy, xx] = d[y, x] + 1
                    coda.append((yy, xx))
    return regione & (d >= frazione * d.max())


op = src[..., 3] > 0
Y, X = np.mgrid[0:H, 0:W]
TONI = {'S': (6, 7, 15), 'F': (22, 37, 52), 'G': (49, 59, 70), 'H': (69, 79, 85), 'Q': (160, 114, 107), 'V': (127, 86, 89)}
gambe = op & (Y >= 57) & ~((Y <= 58) & (X >= 24))      # la mano sul fianco finisce alla riga 56
T = laccio()
ciuffo = op & (Y < T)
punta = punte(ciuffo, ciuffo & (Y == T - 1), 0.5)
resto = op & ~gambe


def posa(out, parte, dy):
    # ogni colonna della parte sale di dy(riga, colonna); dove si allunga, la riga sopra si ripete
    for x in range(W):
        rr = np.nonzero(parte[:, x])[0]
        prima = None
        for r in rr:
            dest = r - int(np.floor(dy(r, x) + 0.5)) + OY
            if prima is not None and prima[0] == r - 1 and dest - prima[1] == 2:
                out[dest - 1, x + OX] = src[r - 1, x]
            if 0 <= dest < TH:
                out[dest, x + OX] = src[r, x]
            prima = (r, dest)


# ---------------------------------------------------------------- l'aura
AURA = [(196, 128, 255, 200),      # attaccata al corpo
        (160, 84, 240, 130),       # le fiamme vicine
        (128, 60, 224, 80)]        # le punte delle fiamme


def distanze(m, fino):
    # quanti pixel (anche in diagonale) mancano al corpo, fino a 'fino'
    d = np.full(m.shape, 99, int)
    d[m] = 0
    bordo = m.copy()
    for k in range(1, fino + 1):
        g = bordo.copy()
        g[1:] |= bordo[:-1]; g[:-1] |= bordo[1:]
        g[:, 1:] |= bordo[:, :-1]; g[:, :-1] |= bordo[:, 1:]
        g[1:, 1:] |= bordo[:-1, :-1]; g[:-1, :-1] |= bordo[1:, 1:]
        g[1:, :-1] |= bordo[:-1, 1:]; g[:-1, 1:] |= bordo[1:, :-1]
        d[g & (d == 99)] = k
        bordo = g
    return d


def aura(out, k):
    m = out[..., 3] > 0
    d = distanze(m, 4)
    yy, xx = np.mgrid[0:TH, 0:TW]
    # lingue di fiamma che salgono: un'onda che scorre verso l'alto (4 onde per giro, cosi' il giro si chiude)
    onda = np.sin(0.62 * yy + 2 * math.pi * 4 * k / N + 1.4 * np.sin(0.9 * xx)) + 0.35 * np.sin(1.7 * xx)
    alta = yy < OY + 14                       # sopra la testa le fiamme vanno piu' su
    strati = [d == 1,
              (d == 2) & (onda > -0.2),
              ((d == 3) & (onda > 0.55)) | ((d == 4) & alta & (onda > 0.9))]
    sotto = out.copy()
    for s, c in zip(strati, AURA):
        out[s] = c
    out[m] = sotto[m]


fot = []
for k in range(N):
    b = CORPO[k]
    p = b + VENTO[k]
    out = np.zeros((TH, TW, 4), np.uint8)
    # dalla riga dell'orlo in giu' sta tutto fermo; la fibbia (x 24-27) sale intera e scopre l'orlo e un po' di coscia
    posa(out, op & (Y >= 57) & ~((Y <= 58) & (X >= 24)), lambda r, x: 0)
    if b:
        for y, x, toni in ((56, 10, 'SSSGHHGFFGGGGG'), (58, 24, 'SSQV')):
            for i, c in enumerate(toni): out[y + OY, x + i + OX] = TONI[c] + (255,)
    else: posa(out, op & (Y >= 57), lambda r, x: 0)
    posa(out, resto, lambda r, x: p if punta[r, x] else b)
    aura(out, k)
    fot.append(out)
striscia = np.concatenate(fot, axis=1)
Image.fromarray(striscia, 'RGBA').save(sys.argv[2])
z = 5
gif = []
for f in fot:
    im = Image.new('RGBA', (TW, TH), (60, 96, 62, 255))
    im.alpha_composite(Image.fromarray(f, 'RGBA'))
    gif.append(im.convert('RGB').resize((TW * z, TH * z), Image.NEAREST))
gif[0].save(sys.argv[3], save_all=True, append_images=gif[1:], duration=DURATE, loop=0)
fg = Image.new('RGB', (4 * (TW * 3 + 6), 4 * (TH * 3 + 6)), (40, 40, 48))
for k, im in enumerate(gif):
    fg.paste(im.resize((TW * 3, TH * 3), Image.NEAREST), ((k % 4) * (TW * 3 + 6), (k // 4) * (TH * 3 + 6)))
fg.save(sys.argv[4])
print('fatto', striscia.shape, 'laccio alla riga', T, 'punte', int(punta.sum()))
