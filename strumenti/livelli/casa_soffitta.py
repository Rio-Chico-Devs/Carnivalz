# La soffitta della grande casa (30 dicembre 2026). Bru: "dal corridoio destro alla fine si puo' andare su in soffitta".
#
#   /usr/bin/python3 -I strumenti/livelli/casa_soffitta.py [cartella_anteprime]      (dai pezzi e dalle mappe, 3 s)
#
# Composta coi materiali del ballatoio di Bru (casa_ballatoio.png, casa_scale.py), copiati 1:1: la parete a travi e
# mattoni (una campata di 148 px, dritta e specchiata, su due piani), la cornice del tetto che sale inclinata, le assi
# del pavimento corso per corso, i due angoli coi detriti e la ragnatela, le cornici scure attorno. In piedi i mobili dei
# fogli e i mucchi coperti. La pianta e l'arredo sono nostri. Si arriva da sinistra (casa_corridoio_dx, in cima alla
# scala). Poi casa_stanze.py (le uscite) e notte.py --zona casa_soffitta (la luna dalla finestra).
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import casa_peluche as cp_        # noqa: E402
import casa_scale as cs           # noqa: E402

ZONA = 'casa_soffitta'
CART = 'pezzi/casa/soffitta/'
W, H = 1024, 640
MURO = 300                                       # la riga del pavimento
X0, X1 = 135, 888                                # la stanza (cinque campate); a sinistra di X0 il passaggio
GIU, SOTTO = 575, 392                            # il fondo della stanza e quello del passaggio
CAMPATA = 148
CIMA, GRONDA = 71, 182                           # il tetto: in alto e ai lati
PASSO = 7.42                                     # i corsi delle assi
LUCE = np.array([0.3, 0.59, 0.11])


def corsi(B):
    """i corsi di assi puliti del ballatoio: (striscia con la riga scura in cima, le sue teste, quanto e' rotta)"""
    dove = [(521, 184, 500), (529, 262, 500), (536, 262, 440), (543, 262, 420), (551, 262, 400), (558, 262, 380), (566, 275, 380),
            (477, 262, 321), (484, 262, 321), (491, 262, 344), (499, 262, 345), (506, 262, 350), (514, 262, 352),
            (588, 264, 380), (595, 264, 380), (603, 264, 380), (610, 264, 380), (618, 264, 380), (625, 264, 380)]
    out = []
    for y, x0, x1 in dove:
        q = B[y:y + 7, x0:x1]
        L = q @ LUCE
        teste = [x for x in range(3, q.shape[1] - 3) if (L[1:, x] < 62).mean() > 0.7 and (L[1:, x - 2] > 62).mean() > 0.6]
        out.append((q, teste, float((L[1:] < 40).mean())))
    return out


def pavimento(B, w, righe, y0, rng):
    """'righe' corsi larghi w: ogni corso e' fatto di tratti presi da corsi diversi, accostati testa a testa. Le righe
    seguono il passo dei corsi del disegno (y0: dove cade una riga scura)"""
    C = corsi(B)
    peso = np.array([0.12 if r > 0.05 else 1.0 for _, _, r in C]) * [min(1.0, q.shape[1] / 120) for q, _, _ in C]
    peso /= peso.sum()
    alto = [int(round(y0 + PASSO * k)) for k in range(righe + 1)]
    out = np.zeros((alto[-1] - alto[0], w, 3), np.uint8)
    for r in range(righe):
        y, h = alto[r] - alto[0], alto[r + 1] - alto[r]
        x, prima = -int(rng.integers(0, 40)), -1
        while x < w:
            k = int(rng.choice(len(C), p=peso))
            if k == prima:
                continue
            q, teste, _ = C[k]
            if rng.random() < 0.5:
                q, teste = q[:, ::-1], [q.shape[1] - 1 - t for t in teste][::-1]
            a = 0 if len(teste) < 2 else teste[int(rng.integers(0, len(teste) // 2 + 1))]
            fine = [t for t in teste if t - a > 70]
            b = fine[int(rng.integers(len(fine)))] if fine else min(q.shape[1], a + int(rng.integers(90, 170)))
            t = q[:, a:b].copy()
            if h == 8:                                                 # un corso da 8: una riga dell'asse in piu'
                t = np.insert(t, 4, t[4], axis=0)
            t[1:, 0] = np.minimum(t[1:, 0], B[523:523 + 1, 181])       # la testa dell'asse, scura
            c0, c1 = max(0, -x), min(t.shape[1], w - x)
            if c1 > c0:
                out[y:y + h, x + c0:x + c1] = t[:h, c0:c1]
            x += t.shape[1]
            prima = k
    return out


def falda(B):
    """la cornice inclinata del tetto (il disegno: da (306, 117) a (430, 5)): solo la trave scura, senza il listello grigio.
    Torna i pixel e quanto e' alta a ogni colonna"""
    x0, x1 = 308, 428
    su = np.array([np.nonzero((B[:125, x] @ LUCE) > 12)[0][0] for x in range(x0, x1)])
    k, q = np.polyfit(np.arange(x0, x1), su, 1)
    return x0, x1, k, q


def tetto(M, B, x, y, verso):
    """una falda che sale da (x, y) verso destra (verso 1) o verso sinistra (-1) fino a CIMA; torna la x dove arriva"""
    x0, x1, k, q = falda(B)
    n = int(round((y - CIMA) / -k))
    passo = 93                                                         # il tratto che si ripete: 93 x 84 (la pendenza torna)
    for i in range(-10, n + 12):
        sx = x0 + 2 + (i % passo)
        yy = int(round(k * sx + q))
        giu = int(round(y + k * i))
        for d in range(-1, 12):
            a, b = giu + d, yy + d
            if CIMA <= a < H and 0 <= b and (B[b, sx] @ LUCE) > 12:
                M[a, x + verso * i] = B[b, sx]
    return x + verso * n


def componi(B, el):
    rng = np.random.default_rng(31)
    M = np.zeros((H, W, 3), np.uint8); M[:] = cs.NERO
    B = B.copy()
    B[234:237, 0:60] = B[234:237, 60:120]                               # la cassa davanti alla parete del disegno
    dritta, girata = B[:, 21:169], B[:, 34:182][:, ::-1]
    dentro = np.zeros((H, W), bool)                                    # il piano alto: sotto le due falde
    k = falda(B)[2]
    for x in range(X0, X1 + 1):
        dentro[max(CIMA + 4, int(round(GRONDA + k * min(x - X0, X1 + 10 - x))) + 5):190, x] = True
    P = M.copy()
    for i in range(-1, 6):                                             # due piani di campate, alternate
        x = X0 + CAMPATA * i
        for y0, (a, b), gira in ((79, (126, 237), i % 2 == 0), (190, (126, 237), i % 2 == 1)):
            q = (girata if gira else dritta)[a:b]
            if i == 5:
                q = q[:, :13]
            c0, c1 = max(0, -x), min(q.shape[1], W - x)
            P[y0:y0 + q.shape[0], x + c0:x + c1] = q[:, c0:c1]
    M[dentro] = P[dentro]
    M[190:MURO, :X1] = P[190:MURO, :X1]
    trave = np.concatenate([B[126:137, 0:182], B[126:137, 0:182][:, ::-1]], 1)
    for x in range(0, X1, trave.shape[1]):                             # la trave in basso, dove la parete tocca terra
        n = min(trave.shape[1], X1 - x)
        M[MURO - 11:MURO, x:x + n] = trave[:, :n]
    # le cornici scure: sopra il passaggio, la cima, le falde, i lati, il fondo
    orlo = np.concatenate([B[118:129, 60:160], B[118:129, 60:160][:, ::-1]], 1)
    def sopra(xa, xb, y):
        for x in range(xa, xb, 200):
            n = min(200, xb - x)
            M[y:y + 11, x:x + n] = orlo[:, :n]
    sopra(0, X0 + 2, GRONDA)
    a = tetto(M, B, X0, GRONDA, 1)
    b = tetto(M, B, X1 + 10, GRONDA, -1)
    sopra(a, b + 1, CIMA)
    # il pavimento: le righe scure dei corsi cadono come negli angoli copiati (521 -> 516)
    righe = int(np.ceil((GIU - MURO) / PASSO)) + 2
    primo = 516 - PASSO * 30
    F = pavimento(B, X1, righe + 1, primo, rng)
    su = MURO - int(round(primo))
    M[MURO:GIU, X0:X1] = F[su:su + GIU - MURO, X0:X1]
    M[MURO:SOTTO, :X0] = F[su:su + SOTTO - MURO, :X0]
    # i due angoli del disegno: a sinistra la ragnatela e le assi rotte, a destra i calcinacci e la scatola. Ogni corso
    # finisce alla sua colonna, su una testa d'asse: nessun taglio dritto
    M[471:516, X0:X0 + 80] = B[476:521, 182:262]
    riga = [521, 529, 536, 543, 551, 558, 566, 573, 580]
    for y0, y1, a, b in zip(riga, riga[1:], (250, 238, 258, 262, 262, 254, 247, 249), (384, 372, 392, 377, 388, 370, 366, 368)):
        M[y0 - 5:y1 - 5, X0:X0 + a - 182] = B[y0:y1, 182:a]
        M[y0 - 5:y1 - 5, X1 - 502 + b:X1] = B[y0:y1, b:502]
        for x in (X0 + a - 182, X1 - 502 + b):
            M[y0 - 4:y1 - 5, x] = B[523, 181]
    # i bordi: il lato sinistro, l'angolo col passaggio, il destro, il fondo
    lato = B[500:578, 169:182]
    for y in range(SOTTO, GIU, 78):
        n = min(78, GIU - y)
        M[y:y + n, X0 - 13:X0] = lato[:n]
    for y in range(GRONDA + 8, GIU, 78):
        n = min(78, GIU - y)
        M[y:y + n, X1:X1 + 13] = lato[:n, ::-1]
    fondo = B[580:592, 186:246]
    for x in range(X0, X1, 60):
        n = min(60, X1 - x)
        M[GIU:GIU + 12, x:x + n] = fondo[:, :n]
    for x in range(0, X0 - 14, 60):
        n = min(60, X0 - 14 - x)
        M[SOTTO:SOTTO + 12, x:x + n] = fondo[:, :n]
    M[SOTTO:SOTTO + 40, X0 - 14:X0] = B[580:620, 248:262]
    M[GIU:GIU + 12, X0 - 13:X0] = B[580:592, 169:182]
    M[GIU:GIU + 12, X1:X1 + 13] = B[580:592, 169:182][:, ::-1]
    # l'ombra della parete per terra
    for y0, y1, v in ((MURO, MURO + 4, 0.55), (MURO + 4, MURO + 8, 0.78)):
        M[y0:y1, :X1] = (M[y0:y1, :X1] * v).astype(np.uint8)
    return M


FINESTRA = ('finestra_viola', 512, 86)                             # fra la trave del tetto e quella di mezzo
# in piedi: il pezzo, il piede (x, y), l'ostacolo per terra (largo, fondo), specchiato
INT, SCALE, PELUCHE = ci.CART, 'pezzi/casa/scale/', 'pezzi/casa/peluche/'
ARREDO = [(INT + 'libreria_vecchia.png', 206, 316, (52, 12)), (INT + 'quadro_famiglia.png', 304, 306, None),
          (INT + 'armadio.png', 388, 318, (56, 14)), (SCALE + 'scalone/telo_botti.png', 700, 344, (142, 34)),
          (PELUCHE + 'telo_sgabello.png', 830, 336, (46, 20)), (INT + 'sedia_dondolo.png', 634, 486, (36, 10)),
          (INT + 'baule.png', 452, 336, (46, 12)), (INT + 'gabbia.png', 500, 330, (24, 8)),
          (INT + 'libri.png', 250, 330, (24, 8)), (SCALE + 'scalone/casse.png', 330, 556, (120, 30)),
          (SCALE + 'scalone/casse_dx.png', 700, 562, (76, 24)), (INT + 'mappamondo.png', 836, 446, (30, 10))]


# la luna dalla finestra in alto cade in mezzo alla stanza, accanto alla sedia a dondolo (notte.py, proietta)
LUNA = {'lungo': 1.12, 'pende': 0.34, 'cala': 0.3, 'alone': 0.42, 'cose': []}


def ombra(M, a, x, y, giu):
    """l'ombra per terra: la parte bassa della sagoma, spostata in basso a destra (come nella stanza dei peluche)"""
    h, w = a.shape[:2]
    q = a[max(0, h - giu):, :, 3] > 127
    m = np.zeros((H, W), bool)
    for d in range(1, 5):
        yy, xx = np.nonzero(q)
        yy, xx = yy + y - q.shape[0] + 1 + (d + 1) // 2, xx + x - w // 2 + d
        ok = (yy >= MURO) & (yy < GIU) & (xx >= X0) & (xx < X1)
        m[yy[ok], xx[ok]] = True
    return m


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    B = cs.leggi('casa_ballatoio')
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    M = componi(B, el)
    t = ci._carica(el, FINESTRA[0])
    ci._metti(M, t, FINESTRA[1] - t.shape[1] // 2, FINESTRA[2])
    pezzi, chiusi, scuro = [], [], np.zeros((H, W), bool)
    os.makedirs(os.path.join(cs.ART, CART), exist_ok=True)
    for f, x, y, osta in ARREDO:
        a = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGBA'))
        if f.startswith(SCALE):                                        # le casse vengono dal marmo chiaro della sala delle
            a = cp_.orlo(a.copy())                                     # scale: il filo chiaro attorno via, l'orlo scuro
            f = CART + os.path.basename(f)
            Image.fromarray(a).save(os.path.join(cs.ART, f))
        pezzi.append([f, x, y, a.shape[1] // 2, a.shape[0] - 1])
        scuro |= ombra(M, a, x, y, 14)
        if osta:
            chiusi.append(cs.rett(x - osta[0] // 2, y - osta[1], x + osta[0] // 2, y + 3))
    with open(os.path.join(cs.ART, 'casa_ballatoio_pezzi.json')) as f:  # la scatola dell'angolo: anche pezzo
        q = [p for p in json.load(f)['pezzi'] if p[0].endswith('/scatola.png')][0]
    pezzi.append([q[0], q[1] + X1 - 502, q[2] - 5, q[3], q[4]])
    chiusi.append(cs.rett(X1 - 48, 545, X1, GIU))
    M[scuro] = (M[scuro] * 0.55).astype(np.uint8)
    M = cs.salva(M, ZONA)
    fin = [[ci.CART + FINESTRA[0] + '.png', FINESTRA[1] - t.shape[1] // 2, FINESTRA[2]]]
    cs.STANZE[ZONA] = {'nome': 'La soffitta', 'dx': 0, 'ringhiere': {}, 'pezzi': {}, 'cose': {}, 'rampe': [], 'finestre': [],
                       'pavimento': [cs.rett(0, MURO + 8, X0 + 6, SOTTO - 6), cs.rett(X0 + 5, MURO + 8, X1 - 6, GIU - 5)],
                       'chiusi_passi': chiusi, 'altri': pezzi, 'partenza': (60, 350), 'verso': (1, 0),
                       'interno': {'muro': MURO, 'chiaro': 1.25, 'forza': 0.88, 'luna': LUNA}, 'uscite': USCITE}
    cs.scrivi(ZONA, M, {}, prove)
    f = os.path.join(cs.ART, ZONA + '.json')                           # la finestra e' piu' in basso: la luna di 'interno'
    with open(f, encoding='utf-8') as g:
        j = json.load(g)
    j['interno']['finestre'] = fin
    with open(f, 'w', encoding='utf-8') as g:
        json.dump(j, g, indent=1, ensure_ascii=False)
    if prove:
        s = Image.fromarray(M).convert('RGBA')
        for f, x, y, px, py in sorted(pezzi, key=lambda p: p[2]):
            s.alpha_composite(Image.open(os.path.join(cs.ART, f)).convert('RGBA'), (x - px, y - py))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        s.alpha_composite(lei.crop((0, 0, 40, 74)), (500, 380))
        s.convert('RGB').save(os.path.join(prove, 'mappa.png'))


USCITE = {'sinistra': {'rett': [0, MURO + 8, 16, SOTTO - 6], 'entrata': [28, None], 'verso': [1, 0]}}


if __name__ == '__main__':
    main()
