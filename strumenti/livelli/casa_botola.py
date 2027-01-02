"""La grande casa: la botola della stanza dei peluche che si apre (gennaio 2027). Bru: "una lunga scala che si collega alla
botola".

  /usr/bin/python3 -I strumenti/livelli/casa_botola.py [cartella_prove]        1 s, dai pezzi e dalla mappa scritta

La botola e' quella del disegno di Bru (sta nella mappa, sotto il tappeto). Sollevato il tappeto, l'anta gira sui suoi cardini di
sinistra e cade aperta sul pavimento: di profilo e' una tavola che ruota, e ogni pixel dello schermo prende quello dell'anta che si
vede li' (niente pixel ammorbiditi), col suo spessore e, oltre la meta' del giro, il rovescio: le stesse assi con le due traverse.
Sotto, i gradini di pietra della scala di Bru scendono nel buio, col filo rosso. Nel gioco "La botola non ha maniglia: solo una
fessura sottile sul bordo, e sopra la fessura una spia": la fessura e' nella cornice, la spia la accende la pagina. Scrive
pezzi/casa/botola_apre.png e 'botola' in casa_peluche.json; casa_peluche.py lo chiama da se'."""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(os.path.dirname(os.path.dirname(QUI)), 'art', 'livelli')
FILE = 'pezzi/casa/botola_apre.png'
X0, Y0, LATO = 692, 461, 57                   # il vano dentro la cornice (57x57); i cardini stanno a cavallo del bordo sinistro
SX, SU, W, H = 66, 54, 130, 118               # quanto spazio serve attorno: a sinistra (l'anta aperta), in alto, e la striscia
SPESSO, ALTO = 4, 0.86                        # l'anta: quanto e' spessa; quanto conta l'altezza in questa vista
GIRI = [0, 5, 14, 27, 44, 64, 86, 110, 136, 161, 180, 176, 180]       # l'anta pesante: parte piano, cade, rimbalza appena
MS = 50
FESSURA = (752, 486)                          # nella cornice, a destra; la spia sta sopra
ROSSO, ROSSO_SCURO = (196, 52, 52), (110, 24, 30)


def gradini():
    """il pozzo: la tavola del pavimento in sezione, poi i gradini di Bru sempre piu' in basso e piu' bui, e il filo"""
    p = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/interni/scala_pietra.png')).convert('RGBA')).astype(float)
    o = np.zeros((LATO, LATO, 3))
    righe = [(80, 91), (91, 102), (102, 114), (113, 125), (91, 102)]                 # le alzate coi loro piani, intere nel foglio
    luce = [0.92, 0.68, 0.46, 0.28, 0.14]
    y = 6
    for (a, b), l in zip(righe, luce):
        r = p[a:b]
        pieno = np.nonzero((r[..., 3] > 127).all(0))[0]
        x0 = int(pieno.min()) + 8
        largo = 48
        for k in range(r.shape[0]):
            if y + k >= LATO: break
            riga = r[k, x0:x0 + largo, :3]
            n = min(largo, riga.shape[0])
            o[y + k, 5:5 + n] = riga[:n] * l
            if n < largo: o[y + k, 5 + n:5 + largo] = riga[::-1][:largo - n] * l
        y += r.shape[0]
    o[:, :5] = (17, 18, 21); o[:, 53:] = (17, 18, 21)                                # le spalle del pozzo
    o[:, 4] = (30, 31, 34); o[:, 53] = (30, 31, 34)
    legno = [(34, 20, 12), (88, 58, 36), (72, 46, 30), (50, 32, 22), (20, 14, 12), (12, 11, 13)]
    for k, c in enumerate(legno): o[k] = c
    o = np.round(o / 3) * 3
    x = 31.0                                                                         # il filo rosso scende di gradino in gradino
    for y in range(3, LATO - 6):
        x += 0.42 * math.sin(y * 0.33)
        l = 1 - 0.78 * max(0, y - 8) / (LATO - 8)
        o[y, int(x)] = np.array(ROSSO) * l
    return o.clip(0, 255).astype(np.uint8)


def anta(M):
    """le due facce dell'anta: di sopra il disegno; di sotto le stesse assi senza anello ne' bandelle, piu' scure, con le traverse"""
    sopra = M[Y0:Y0 + LATO, X0:X0 + LATO].copy()
    sotto = sopra.copy()
    ferro = (sopra.max(2).astype(int) - sopra.min(2) < 16) & (sopra.sum(2) > 120)
    m = np.zeros((LATO, LATO), bool)
    m[6:20, :21] = True; m[38:52, :21] = True; m[21:39, 40:54] = True
    for y in range(LATO):                                                            # dove c'e' ferro: la stessa asse, righe accanto
        for x in range(LATO):
            if m[y, x] or ferro[y, x]:
                for d in range(1, LATO):
                    for v in (y - d, y + d):
                        if 1 < v < LATO - 2 and not m[v, x] and not ferro[v, x]:
                            sotto[y, x] = sopra[v, x]; break
                    else: continue
                    break
    sotto = (sotto * np.array([0.72, 0.70, 0.72])).astype(np.uint8)
    for a in (9, 40):                                                                # le traverse, fatte con un'asse girata
        t = np.rot90(sopra[3:53, 22:30])[:, :50]
        sotto[a:a + 8, 3:3 + t.shape[1]] = (t * 0.94).astype(np.uint8)
        sotto[a, 3:53] = np.clip(sotto[a, 3:53].astype(int) + 14, 0, 255); sotto[a + 7, 3:53] = (48, 30, 20); sotto[a + 8, 3:53] = (34, 22, 16)
        sotto[a:a + 8, 2] = (48, 30, 20); sotto[a:a + 8, 53] = (48, 30, 20)
        for x in (7, 48): sotto[a + 3, x] = (150, 148, 142); sotto[a + 4, x] = (40, 38, 38)
    return sopra, sotto


def fotogramma(M, vano, sopra, sotto, gradi):
    """l'anta a 'gradi' dal pavimento (0 chiusa, 180 aperta), sul vano"""
    o = np.zeros((H, W, 4), np.uint8)
    ox, oy = X0 - SX, Y0 - SU                                                        # l'angolo della striscia nella stanza
    def metti(y, x, c):
        if 0 <= y < H and 0 <= x < W: o[y, x, :3] = c; o[y, x, 3] = 255
    a = math.radians(gradi); c, s = math.cos(a), math.sin(a)
    if gradi == 0:
        o[SU:SU + LATO, SX:SX + LATO, :3] = sopra; o[SU:SU + LATO, SX:SX + LATO, 3] = 255
        return o
    o[SU:SU + LATO, SX:SX + LATO, :3] = vano; o[SU:SU + LATO, SX:SX + LATO, 3] = 255
    if gradi < 90:                                                                   # l'ombra dell'anta sui gradini
        n = int(LATO * c)
        o[SU:SU + LATO, SX:SX + n, :3] = (o[SU:SU + LATO, SX:SX + n, :3] * 0.45).astype(np.uint8)
    else:                                                                            # e sul pavimento dove cade
        pav = M[oy:oy + H, ox:ox + W]
        n = int(-LATO * c)
        for y in range(SU + 3, SU + LATO + 4):
            for x in range(SX - n - 3, SX): metti(y, x, pav[y, x] * 0.55)
    faccia, cn = (sopra, 1) if gradi < 90 else (sotto, -1)
    # un punto dell'anta: u dal cardine, v in profondita', n dentro lo spessore. Dal fondo: la faccia, poi il lato davanti e la costa
    passi = LATO * 3
    for v in range(LATO):
        for k in range(passi):
            u = k / 3.0
            for q in ((SPESSO,) if gradi < 90 else (0,)):
                x = u * c - q * s; z = u * s + q * c
                if gradi >= 90: z += SPESSO if gradi > 170 else SPESSO * (gradi - 90) / 90.0
                metti(int(SU + v - ALTO * z), int(math.floor(SX + x)), faccia[v, int(u)])
    bordo = [(112, 76, 48), (92, 60, 38), (70, 45, 30), (46, 30, 22)]
    for k in range(passi):                                                           # il lato davanti: lo spessore
        u = k / 3.0
        for q in range(SPESSO):
            x = u * c - q * s; z = u * s + q * c
            if gradi >= 90: z += SPESSO if gradi > 170 else SPESSO * (gradi - 90) / 90.0
            metti(int(SU + LATO - 1 - ALTO * z + (1 if gradi > 170 else 0)), int(math.floor(SX + x)), bordo[min(3, (SPESSO - 1 - q) if gradi < 90 else q)])
    if 40 < gradi < 150:                                                             # la costa libera, in cima
        for v in range(LATO):
            for q in range(SPESSO):
                x = LATO * c - q * s; z = LATO * s + q * c
                metti(int(SU + v - ALTO * z), int(math.floor(SX + x)), bordo[0] if v % 9 else bordo[1])
    return o


def fai(prove=None):
    M = np.asarray(Image.open(os.path.join(ART, 'casa_peluche.png')).convert('RGB'))
    vano = gradini(); sopra, sotto = anta(M)
    F = [fotogramma(M, vano, sopra, sotto, g) for g in GIRI]
    fx, fy = FESSURA[0] - X0 + SX, FESSURA[1] - Y0 + SU                               # la fessura: nella cornice, sempre li'
    for f in F:
        f[fy:fy + 9, fx] = (18, 14, 14, 255); f[fy:fy + 9, fx + 1] = (150, 112, 78, 255)
        f[fy - 1, fx] = (60, 40, 28, 255); f[fy + 9, fx] = (60, 40, 28, 255)
        f[fy - 7:fy - 3, fx - 1:fx + 2] = (26, 20, 20, 255); f[fy - 6:fy - 4, fx] = (64, 20, 22, 255)
    o = np.zeros((H, W * len(F), 4), np.uint8)
    for i, f in enumerate(F): o[:, i * W:(i + 1) * W] = f
    Image.fromarray(o).save(os.path.join(ART, FILE), optimize=True)
    # 'via': dove Lei non puo' stare mentre l'anta gira; 'lati': dove si sposta (il piu' vicino): a sinistra, a destra, davanti
    voce = {'file': FILE, 'n': len(F), 'w': W, 'h': H, 'x': X0 - SX, 'y': Y0 - SU, 'ms': MS, 'spia': [FESSURA[0], FESSURA[1] - 6],
            'via': [610, 405, 770, 532], 'lati': [603, 779, 541],
            # la discesa: 'orlo' dove Lei ci mette piede e comincia a scendere da se', 'alto' il punto in cima ai gradini (dietro), i due
            # fianchi da cui ci gira attorno, 'filo' l'orlo davanti che la copre, 'fondo' dove hanno i piedi quando non si vede piu'
            'scende': {'orlo': [X0 - 3, Y0 - 3, X0 + LATO + 3, Y0 + LATO + 3], 'alto': [X0 + LATO // 2, Y0 - 9], 'fianchi': [X0 - 10, X0 + LATO + 10],
                       'filo': Y0 + LATO, 'fondo': Y0 + LATO + 82}}
    print('botola', len(F), 'fotogrammi', o.shape)
    if prove:
        v = Image.new('RGB', (4 * (W * 3 + 8), 4 * (H * 3 + 8)))
        for i, f in enumerate(F):
            b = M[Y0 - SU:Y0 - SU + H, X0 - SX:X0 - SX + W].copy(); m = f[..., 3] > 0; b[m] = f[m][:, :3]
            v.paste(Image.fromarray(b).resize((W * 3, H * 3), 0), ((i % 4) * (W * 3 + 8), (i // 4) * (H * 3 + 8)))
        v.save(os.path.join(prove, 'botola.png'))
    return voce


if __name__ == '__main__':
    V = fai(sys.argv[1] if len(sys.argv) > 1 else None)
    J = os.path.join(ART, 'casa_peluche.json')
    with open(J, encoding='utf-8') as fh: D = json.load(fh)
    D['botola'] = V
    with open(J, 'w', encoding='utf-8') as fh: json.dump(D, fh, ensure_ascii=False, indent=1)
