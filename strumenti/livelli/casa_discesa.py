"""Sotto la grande casa: la lunga scala sotto la botola (1 gennaio 2027; Bru: "una lunga scala che si collega alla botola").

    /usr/bin/python3 -I strumenti/livelli/casa_discesa.py [cartella_prove]      (8 s, dai pezzi della casa)

Dalla botola della stanza dei peluche una scala di pietra scende a esse nel vuoto fino allo studio. In cima la scala di Bru fra i
suoi due muri (scala_pietra), la luce della stanza che cade dall'alto; poi i gradini, uno per uno: la pedata con le lastre, l'alzata coi
corsi di blocchi, e sotto il suo muro che si perde nel nero. Attorno, appese al buio coi fili rossi, le cose di casa."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_altare as al          # noqa: E402
import casa_cantina as cc         # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_sotto as so           # noqa: E402
import casa_sotto_pezzi as sp     # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
ZONA = 'casa_discesa'
W, H = 1060, 1900
MEZZO = 530
CIMA = 214                                        # il piede della scala di Bru
PIANO = 292                                       # dove finisce il pianerottolo
PEDATA, ALZATA, GRADINI = 9, 6, 102
LARGA = 126
PIETRA = [(0, (9, 9, 12)), (50, (28, 29, 33)), (90, (58, 60, 62)), (130, (94, 97, 96)), (170, (134, 136, 130)), (210, (176, 177, 166))]


def centro(i):
    return MEZZO + 176 * np.sin(2 * np.pi * i / GRADINI) + 16 * np.sin(i / 5.3)


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    el = json.load(open(os.path.join(ART, ci.CART, 'elementi.json')))['elementi']
    rng = np.random.default_rng(31)
    M = np.zeros((H, W, 3), np.uint8); M[:] = so.NERO
    A, B = cc.blocchi()
    corsi = cc.corsi(H // 15 + 2, W, B, rng)[0][:H]
    lis = np.asarray(Image.open(os.path.join(ART, ci.CART, 'lastre.png')).convert('RGB'))[:, :38 * 14]
    KL = df.ingrandisci(lis)
    terra = np.zeros((H, W), bool)                  # dove si posano i piedi
    sopra = np.zeros((H, W), bool)                  # quello che si vede (per la luce)

    def rampa(k):                                   # scendendo la pietra della casa diventa quella viola dell'altare
        k = float(np.clip((k - 0.25) / 0.7, 0, 1))
        return [(a, tuple((1 - k) * np.array(c) + k * np.array(v))) for (a, c), (_, v) in zip(PIETRA, al.VIOLA)]

    def corpo(x0, x1, y0, R, alto=340):
        """il muro sotto un gradino: i corsi fissi sulla mappa, sempre piu' scuri, fino al nero"""
        y1 = min(H, y0 + alto)
        x0, x1 = max(0, x0), min(W, x1)
        if y1 <= y0: return
        k = np.clip(1 - (np.arange(y0, y1) - y0 + 14) / float(alto), 0, 1) ** 1.7 * 0.74
        q = al.rampa(corsi[y0:y1, x0:x1], R) * k[:, None, None]
        q[:, :2] *= 1.25; q[:, -3:] *= 0.7
        M[y0:y1, x0:x1] = np.maximum((np.round(np.clip(q, 0, 255) / 6) * 6).astype(np.uint8), np.array(so.NERO, np.uint8))
        sopra[y0:y1, x0:x1] = True
    # ------------------------------------------------------------------------------------------ le cose appese nel buio
    for nome, x, y, lungo in APPESE:
        t = so.pezzo(nome); h, w = t.shape[:2]
        q = t.copy(); q[..., :3] = (q[..., :3] * 0.84).astype(np.uint8)
        xs = [x] if w < 50 else [x - w // 4, x + w // 4]
        for xf in xs:                                # il filo che sale e sparisce
            for j in range(lungo):
                v = 1 - j / float(lungo)
                if y - j >= 0 and v > 0.06:
                    M[y - j, xf] = np.maximum((np.array(df.FILO['chiaro' if j % 5 else 'medio']) * v).astype(np.uint8), M[y - j, xf])
                    sopra[y - j, max(0, xf - 1):xf + 2] = True
        ci._metti(M, q, x - w // 2, y)
        sopra[y:y + h, x - w // 2:x - w // 2 + w] |= t[..., 3] > 0
    # ------------------------------------------------------------------------------------------ in cima: il muro e la scala di Bru
    R = PIETRA
    larg = 236
    x0 = MEZZO - larg // 2
    muro_ = al.rampa(corsi[0:CIMA - 24, x0:x0 + larg], R)
    yy, xx = np.mgrid[0:CIMA - 24, 0:larg]
    M[0:CIMA - 24, x0:x0 + larg] = np.clip(muro_ * 0.72, 0, 255).astype(np.uint8)
    M[CIMA - 24 - 11:CIMA - 24, x0:x0 + larg] = np.clip(al.rampa(cc.righe(A, 349, 360, larg), R) * 0.8, 0, 255).astype(np.uint8)
    sopra[0:CIMA - 24, x0:x0 + larg] = True
    # i due orli del muro strappati a blocchi: niente taglio dritto
    for lato in (0, 1):
        for y in range(0, CIMA - 24, 15):
            d = int(rng.integers(0, 30))
            a, b = (x0, x0 + d) if lato == 0 else (x0 + larg - d, x0 + larg)
            M[y:y + 15, a:b] = so.NERO; sopra[y:y + 15, a:b] = False
    # il pianerottolo
    px0, px1 = MEZZO - 104, MEZZO + 104
    corpo(px0, px1, PIANO + 7, R)
    yy, xx = np.mgrid[CIMA - 24:PIANO, px0:px1]
    M[CIMA - 24:PIANO, px0:px1] = np.clip(al.rampa(df.campiona(KL, (xx - px0 + 171 * ((yy - CIMA + 24) // 30)) % (38 * 14), ((yy - CIMA + 24) % 30) / 30.0 * 38), R) * 0.92, 0, 255).astype(np.uint8)
    for j in range(CIMA - 24, PIANO, 30):            # le fughe fra una fila di lastre e l'altra
        M[j:j + 1, px0:px1] = al.tono(R, 30)
    M[PIANO:PIANO + 7, px0:px1] = np.clip(al.rampa(corsi[PIANO:PIANO + 7, px0:px1], R) * 0.72, 0, 255).astype(np.uint8)
    M[PIANO - 2:PIANO, px0:px1] = al.tono(R, 200); M[PIANO:PIANO + 1, px0:px1] = al.tono(R, 40)
    M[CIMA - 24:CIMA - 18, px0:px1] = (M[CIMA - 24:CIMA - 18, px0:px1] * 0.6).astype(np.uint8)
    terra[CIMA - 16:PIANO + 7, px0 + 12:px1 - 12] = True; sopra[CIMA - 24:PIANO + 7, px0:px1] = True
    t = so.pezzo('scala_pietra').copy(); h, w = t.shape[:2]
    sx, sy = MEZZO - w // 2, CIMA - h
    vuoto = (t[..., 3] == 0) & (np.arange(h)[:, None] < 44) & (np.arange(w)[None, :] > 15) & (np.arange(w)[None, :] < w - 15)
    for a, b, c in ((0, 10, (196, 208, 226)), (10, 18, (136, 152, 184)), (18, 27, (80, 94, 130)), (27, 44, (20, 22, 28))):     # la luce della stanza di sopra
        q = vuoto & (np.arange(h)[:, None] >= a) & (np.arange(h)[:, None] < b)
        t[q] = c + (255,)
    M[CIMA - 24:CIMA + 3, sx - 2:sx + w + 2] = (M[CIMA - 24:CIMA + 3, sx - 2:sx + w + 2] * 0.55).astype(np.uint8)
    ci._metti(M, t, sx, sy)
    g = np.zeros((H, W), np.uint8)
    cv2.fillPoly(g, [np.array([(sx + a, sy + b) for a, b in ((24, 36), (57, 36), (66, 141), (15, 141))], np.int32)], 1)
    terra |= g > 0
    terra[CIMA - 24:CIMA + 2, sx - 8:sx + 15] = False; terra[CIMA - 24:CIMA + 2, sx + 67:sx + w + 8] = False
    # ------------------------------------------------------------------------------------------ i gradini, dal piu' lontano
    alto = PEDATA + ALZATA
    for i in range(GRADINI):
        R = rampa(i / float(GRADINI))
        y = PIANO + 7 + alto * i
        c = int(round(centro(i))); larga = LARGA + int(10 * np.sin(i / 9.0))
        x0, x1 = c - larga // 2, c + larga // 2
        corpo(x0, x1, y + alto, R)
        xx, yy = np.meshgrid(np.arange(larga // 2 * 2), np.arange(PEDATA))
        q = al.rampa(df.campiona(KL, (xx + 97 * i) % (38 * 14), 4 + (i * 11) % 20 + yy / 0.8), R)
        M[y:y + PEDATA, x0:x1] = np.clip(q, 0, 255).astype(np.uint8)
        M[y, x0:x1] = al.tono(R, 62)
        M[y + PEDATA - 2, x0:x1] = al.tono(R, 176); M[y + PEDATA - 1, x0:x1] = al.tono(R, 206)
        M[y + PEDATA:y + alto, x0:x1] = np.clip(al.rampa(corsi[y + PEDATA:y + alto, x0:x1], R) * 0.62, 0, 255).astype(np.uint8)
        M[y + PEDATA, x0:x1] = al.tono(R, 26)
        M[y:y + alto, x0] = al.tono(R, 200); M[y:y + alto, x1 - 1] = al.tono(R, 46)
        for _ in range(int(rng.integers(0, 3))):       # qualche spigolo sbeccato
            a = int(rng.integers(x0 + 4, x1 - 8)); n = int(rng.integers(2, 6))
            M[y + PEDATA - 1, a:a + n] = al.tono(R, 90); M[y + PEDATA - 2, a + 1:a + n] = al.tono(R, 120)
        terra[y:y + alto, x0 + 13:x1 - 13] = True; sopra[y:y + alto, x0:x1] = True
    fondo_y = PIANO + 7 + alto * GRADINI
    # il filo rosso, dalla botola in giu'
    P = [(MEZZO + 3, sy + 40), (MEZZO - 5, CIMA - 40), (MEZZO + 9, CIMA + 20), (MEZZO + 24, PIANO - 20)]
    k = np.linspace(0, 1, 40)
    X, Y = [], []
    for (a, b), (c_, d) in zip(P[:-1], P[1:]):
        X += list(a + (c_ - a) * k); Y += list(b + (d - b) * k)
    ii = np.linspace(0, GRADINI - 1, 4000)
    X += list(centro(ii) + 24 * np.cos(ii / 4.1) * np.cos(ii / 19.0)); Y += list(PIANO + 7 + alto * ii)
    so.filo_per_terra(M, np.stack([X, Y], 1), terra)

    # ------------------------------------------------------------------------------------------ le cose sui gradini
    ok = terra.copy()
    E = so.sotto_json()
    pezzi, candele = [], []

    def sul(i, lato, d):
        return centro(i) + lato * (LARGA / 2.0 - d), PIANO + 7 + alto * i + PEDATA - 1
    for nome, i, lato, d in CANDELE:
        x, y = sul(i, lato, d)
        p, g_ = so.gruppo_candele(E, nome, x, y, accese=True)
        pezzi.append(p); candele.append(g_); so.ellisse_chiusa(ok, x, y - 1, E[nome]['w'] / 2 + 5, 9)
    for x, y, nome in ((MEZZO - 84, PIANO - 14, 'candele_05'), (MEZZO + 82, PIANO - 40, 'candele_03')):
        p, g_ = so.gruppo_candele(E, nome, x, y, accese=True)
        pezzi.append(p); candele.append(g_); so.ellisse_chiusa(ok, x, y - 1, E[nome]['w'] / 2 + 5, 9)
    for f, i, lato, d in GIOCATTOLI:
        x, y = sul(i, lato, d)
        t = so.pezzo('pezzi/casa/peluche/' + f); pezzi.append(['pezzi/casa/peluche/%s.png' % f, int(x), int(y), t.shape[1] // 2, t.shape[0]])
        so.ellisse_chiusa(ok, x, y - 3, t.shape[1] / 2 + 4, 8)
    USCITE.update(uscite_di(fondo_y))
    M, ok = so.scrivi_zona(ZONA, 'La scala sotto la botola', M, ok, pezzi, USCITE, (MEZZO, CIMA + 30), (0, 1), prove, candele=candele)
    notte(M, sopra, pezzi, candele, prove, fondo_y)


def notte(M, sopra, pezzi, candele, prove, fondo_y):
    from scipy.ndimage import gaussian_filter
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    livello = gaussian_filter(np.where(sopra, 0.58, 0.0), 6)
    livello *= 1 - al.liscio((yy - (fondo_y - 230)) / 220.0) * 0.96                   # in fondo scende nel buio
    d = np.hypot((xx - MEZZO) * 1.25, (yy - 80) * 0.72)
    luce = np.clip(0.95 / (1 + (d / 105.0) ** 2) ** 1.4, 0, 1) * np.clip(livello / 0.5, 0, 1)
    base = so.scrivi_notte(ZONA, livello, prove, luci=[(luce, (0.80, 0.90, 1.0))])
    if prove:
        o = so.anteprima(ZONA, M, pezzi, base, candele, prove, lei=(int(centro(40)), PIANO + 7 + 15 * 40 + 7))
        o.resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(prove, 'dis_np.png'))
        o.crop((200, 560, 1000, 1160)).save(os.path.join(prove, 'dis_nz.png'))


APPESE = [('ritratto_vecchia', 262, 330, 190), ('pendolo', 352, 520, 250), ('specchio', 180, 640, 210), ('ritratto_signore', 300, 770, 170),
          ('pezzi/casa/peluche/bambola_blu', 214, 480, 260), ('finestra_viola', 872, 380, 240), ('pezzi/casa/peluche/orso_vecchio', 800, 560, 230),
          ('ritratto_famiglia', 796, 1000, 260), ('porta_arco', 890, 1170, 300), ('pezzi/casa/peluche/bambola_ricci', 720, 1210, 240), ('ritratto_fanciulla', 800, 1400, 200),
          ('pendolo', 690, 1480, 190), ('pezzi/casa/peluche/bambola_marinara', 246, 1010, 280), ('sedia_fondo_1', 170, 880, 200), ('ritratto_vecchia', 130, 1290, 260),
          ('pezzi/casa/peluche/coniglio', 916, 1340, 190), ('specchio', 900, 800, 250)]
CANDELE = [('candele_02', 9, 1, 15), ('candele_01', 19, -1, 12), ('candele_04', 27, 1, 20), ('candele_02', 38, -1, 15), ('candele_03', 47, 1, 18), ('candele_05', 56, -1, 21),
           ('candele_01', 64, 1, 12), ('candele_02', 72, -1, 15), ('candele_04', 81, 1, 20), ('candele_01', 90, -1, 12)]
GIOCATTOLI = [('orso_miele', 14, -1, 20), ('bambola_fiocco', 33, 1, 19), ('gatto_nero', 52, 1, 18), ('bambola_viola', 68, -1, 18), ('orso_rosso', 86, -1, 18)]


def uscite_di(fondo_y):
    c = int(round(centro(GRADINI - 1)))
    return {'su': {'rett': [MEZZO - 17, CIMA - 105, MEZZO + 17, CIMA - 80], 'entrata': [MEZZO, CIMA - 62], 'verso': [0, 1]},
            'giu': {'rett': [c - 48, fondo_y - 18, c + 48, fondo_y], 'entrata': [c, fondo_y - 52], 'verso': [0, -1]}}


USCITE = uscite_di(PIANO + 7 + (PEDATA + ALZATA) * GRADINI)

if __name__ == '__main__':
    main()
