"""La cantina della grande casa (31 dicembre 2026): le botti provvisorie, alla misura delle vere.

    /usr/bin/python3 -I strumenti/livelli/cantina_pezzi.py [cartella_prove]            (1 s)

Bru: "la cantina e' un labirinto pieno di botti e altri arnesi da cantine dei ricchi mi serve un prompt per crearti le
botti in modo che tu le possa riutilizzare per creare percorsi anche dead ends con botti rotte". Finche' non arrivano i
suoi disegni (guide/botti_cantina.txt) ci sono queste, stesse misure e stesso piede: a toni piatti, luce dall'alto a
sinistra, senza sfumature. Quando arrivano si sostituiscono i file (pezzi/casa/cantina/) e si rifa' casa_cantina.py."""
import math
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = 'pezzi/casa/cantina/'
ORLO = (35, 24, 19)
LEGNO = [(56, 38, 28), (79, 54, 38), (103, 72, 49), (130, 93, 62), (158, 118, 79)]
FERRO = [(33, 33, 38), (54, 54, 60), (82, 82, 86), (122, 120, 116)]
DENTRO = [(24, 17, 16), (38, 26, 21), (55, 38, 28)]
OTTONE = [(74, 50, 22), (124, 86, 34), (176, 130, 54), (222, 184, 98)]
VINO = [(62, 14, 28), (94, 24, 40), (126, 36, 54)]
RUGGINE = [(44, 27, 24), (72, 42, 32), (104, 62, 42), (142, 92, 62)]


class Forma:
    """la sagoma di una botte in piedi: la tela, il centro, le ellissi di sopra e di sotto (yt, yb, alte ry), quanto e' larga
    alla bocca e quanto in piu' nella pancia; i cerchi: da che altezza, quanto alti"""
    def __init__(self, w, h, cx, yt, yb, ry, bocca, pancia, cerchi):
        self.w, self.h, self.cx, self.yt, self.yb, self.ry, self.bocca, self.pancia = w, h, cx, yt, yb, ry, bocca, pancia
        self.cerchi = [((yt if d >= 0 else yb) + d, q) for d, q in cerchi]

    def mezza(self, v):
        u = min(1.0, max(0.0, (v - self.yt) / (self.yb - self.yt)))
        return self.bocca + self.pancia * math.sin(math.pi * u) ** 0.75

    def superficie(self, x, y, dietro=False):
        """il punto della botte sotto il pixel: (angolo da -90 a 90, altezza sull'asse) o None"""
        v = y
        for _ in range(8):
            q = (x - self.cx) / self.mezza(v)
            if abs(q) > 1:
                return None
            v = y + (self.ry if dietro else -self.ry) * math.sqrt(1 - q * q)
        return math.asin(q), v


SOLITA = Forma(44, 60, 21.5, 8.0, 51.5, 6.4, 17.2, 4.0, ((3.6, 3.2), (12.5, 2.8), (-14.5, 2.8), (-5.4, 3.2)))
DOGHE = np.array([-90, -66, -44, -24, -5, 15, 34, 53, 71, 90]) * math.pi / 180
TONI = {1: [1, 3, 3, 2, 3, 2, 2, 1, 0], 2: [1, 2, 3, 3, 2, 2, 1, 1, 0], 3: [0, 2, 2, 1, 2, 1, 1, 0, 0],
        4: [1, 3, 2, 3, 3, 1, 2, 1, 0], 5: [1, 2, 3, 2, 3, 3, 1, 1, 0], 6: [0, 1, 2, 2, 1, 2, 1, 0, 0], 7: [1, 3, 3, 3, 2, 3, 1, 1, 0]}


def ferro(v, a, da, h, F=FERRO):
    k = v - da
    base = 2 if a < 0.1 else 1 if a < 0.95 else 0
    if k < 1.0:
        return F[min(3, base + 1)]
    return F[max(0, base - 1)] if k > h - 1.0 else F[base]


def botte(alto=None, vino=False, toni=1, assi=1, F=FERRO, vene=(), forma=SOLITA, LEGNO=LEGNO, bocca=None):
    """la botte in piedi; alto: per ogni doga da che altezza c'e' (la botte rotta), None intera; assi: da che parte vanno
    le assi del coperchio; vene: (doga, riga, lunga) i nodi del legno; bocca: che cosa c'e' in cima al posto del coperchio
    (una funzione di (x, y, e): il colore)"""
    q = forma
    a = np.zeros((q.h, q.w, 4), np.uint8)
    for y in range(q.h):
        for x in range(q.w):
            px = None
            e = ((x - q.cx) / q.bocca) ** 2 + ((y - q.yt) / q.ry) ** 2
            s = q.superficie(x, y)
            if alto is not None:
                d = q.superficie(x, y, True)                    # dentro: la parete di dietro, poi il fondo al buio
                if d is not None and s is not None and s[1] <= q.yb:
                    k = min(8, int(np.searchsorted(DOGHE, -d[0], 'right')) - 1)
                    su = alto[(k + 5) % 9]
                    if d[1] >= su:
                        px = LEGNO[2] if d[1] < su + 1.2 else DENTRO[2] if d[1] < su + 7 and k % 2 else DENTRO[1] if d[1] < q.yb - 20 else DENTRO[0]
                        if d[1] >= su + 1.2 and abs(-d[0] - DOGHE[k]) < 0.05:
                            px = DENTRO[0]
            elif e <= 1:
                px = bocca(x, y, e) if bocca else coperchio(x - q.cx, y - q.yt, e, vino, assi, q, LEGNO)
            if s is not None and q.yt <= s[1] <= q.yb and (e > 1 or alto is not None):
                k = min(8, int(np.searchsorted(DOGHE, s[0], 'right')) - 1)
                if alto is None or s[1] >= alto[k]:
                    t = TONI[toni][k]
                    px = LEGNO[t]
                    if s[0] - DOGHE[k] < 0.055 and k:          # la fuga fra le doghe
                        px = LEGNO[max(0, t - 2)] if t > 1 else ORLO
                    for kv, yv, n in vene:
                        if k == kv and yv <= y < yv + n and abs(s[0] - DOGHE[k] - 0.19) < 0.05:
                            px = LEGNO[max(0, t - 1)]
                    for da, h in q.cerchi:
                        if da <= s[1] < da + h and (alto is None or da > alto[k] + 1):
                            px = ferro(s[1], s[0], da, h, F)
                        elif da + h <= s[1] < da + h + 1:        # la sua ombra sul legno
                            px = LEGNO[max(0, t - 2)]
                    if alto is not None and s[1] < alto[k] + 1.2:
                        px = LEGNO[4]                              # il legno spezzato, chiaro
            if px is not None:
                a[y, x] = (*px, 255)
    return contorno(a)


def coperchio(x, y, e, vino, assi, q=SOLITA, LEGNO=LEGNO):
    """x e y dal centro della bocca"""
    dx, dy = x / q.bocca, y / q.ry
    if e > 0.79:                                                 # la testa delle doghe
        return LEGNO[4] if dx + dy < -0.35 else LEGNO[3] if dx + dy < 0.75 else LEGNO[2]
    if e > 0.66:
        return LEGNO[0] if dx + dy < 0.3 else LEGNO[1]             # l'incavo: in ombra in alto a sinistra
    if vino:
        return VINO[0] if e > 0.5 and dx + dy < 0 else VINO[2] if -0.5 < dx + 0.3 * dy < -0.18 and dy > -0.2 else VINO[1]
    u = x + q.cx + assi * 0.45 * y
    if u % 6.0 < 1.0:
        return LEGNO[0]
    return LEGNO[2 if int(math.floor(u / 6.0)) % 3 == 1 else 3]


def contorno(a, col=ORLO):
    """l'orlo: il pixel piu' esterno della sagoma nel tono piu' scuro del legno"""
    m = np.pad(a[..., 3] > 0, 1)
    orlo = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    a[orlo[1:-1, 1:-1], :3] = col
    return a


# ------------------------------------------------------------------------- la botte dove ci si nasconde
# Bru: "puoi nasconderti in alcune botti speciali, mettine poche giustamente". Piu' alta delle altre, di ciliegio chiaro coi
# cerchi d'ottone, e il coperchio alzato: si riconosce da lontano. Fotogrammi: aperta, il coperchio che scende, chiusa, il
# coperchio appena sollevato (dalla fessura Lei guarda fuori: la faccia la disegna la pagina), la sola fessura
CILIEGIO = [(70, 34, 26), (102, 52, 34), (138, 76, 44), (174, 106, 58), (208, 146, 86)]
RIFUGIO = Forma(56, 98, 27.5, 31.0, 87.5, 7.4, 21.4, 4.4, ((4.2, 3.6), (15.5, 3.2), (-17.0, 3.2), (-6.2, 3.6)))
ALZA = 13                                                        # quanto si solleva il coperchio sopra la testa di Lei


def tondo(a, cy, ry, taglio, q=RIFUGIO):
    """il coperchio visto un po' da sopra: assi, il bordo chiaro, il taglio di sotto alto 'taglio'"""
    rx = q.bocca + 0.6
    for y in range(q.h):
        for x in range(q.w):
            dx = (x - q.cx) / rx
            if abs(dx) >= 1:
                continue
            m = ry * math.sqrt(1 - dx * dx)
            if cy - m <= y <= cy + m:
                e = dx * dx + ((y - cy) / ry) ** 2
                u = x + 0.5
                px = CILIEGIO[1] if (u % 7.0) < 1.0 else CILIEGIO[2 if int(u // 7) % 3 == 1 else 3]
                if e > 0.80:
                    px = CILIEGIO[4] if dx + (y - cy) / ry < -0.3 else CILIEGIO[3] if dx + (y - cy) / ry < 0.8 else CILIEGIO[2]
                a[y, x] = (*px, 255)
            elif cy < y <= cy + m + taglio:
                a[y, x] = (*CILIEGIO[1 if y > cy + m + taglio - 1 or dx > 0.55 else 2], 255)


def rifugio():
    q = RIFUGIO

    def buio(x, y, e):                                             # la bocca aperta: la testa delle doghe, poi il nero
        dx, dy = (x - q.cx) / q.bocca, y - q.yt
        if e > 0.83 or dx * dx + ((abs(dy) + 2.0) / q.ry) ** 2 > 1:
            return CILIEGIO[4 if dx < 0.15 else 3]
        return CILIEGIO[0] if dy < 0 and dx * dx + ((abs(dy) + 4.6) / q.ry) ** 2 > 1 else DENTRO[0]
    vene = ((2, 60, 7), (4, 50, 6), (6, 66, 5), (1, 48, 5))
    vuota = botte(forma=q, LEGNO=CILIEGIO, F=OTTONE, vene=vene, bocca=buio, toni=1)
    chiusa = botte(forma=q, LEGNO=CILIEGIO, F=OTTONE, vene=vene, toni=1)
    out = []
    for cy, ry, dietro in ((14.0, 13.0, True), (19.5, 9.4, True), (None, 0, False), (q.yt - ALZA, q.ry + 0.4, False)):
        a = np.zeros((q.h, q.w, 4), np.uint8)
        if cy is None:
            a = chiusa.copy()
        elif dietro:                                             # il coperchio sta dietro la bocca
            tondo(a, cy, ry, 2)
            a = contorno(a)
            m = vuota[..., 3] > 0
            a[m] = vuota[m]
        else:
            tondo(a, cy, ry, 4)
            a = contorno(a)
            m = (vuota[..., 3] > 0) & (a[..., 3] == 0)
            a[m] = vuota[m]
        out.append(a)
    fessura = np.zeros_like(a)
    fessura[(a[..., 3] > 0) & (a[..., :3] == DENTRO[0]).all(-1)] = 255
    return np.concatenate(out + [fessura], 1)


# ------------------------------------------------------------------------- la botte grande, sdraiata col fondo verso di noi
def botte_grande():
    """88 x 104: il fondo tondo davanti, la pancia che va indietro (in su), i cerchi, il cavalletto, il rubinetto"""
    w, h, cx, cy = 88, 104, 43.5, 62.0
    R0, D = 35.0, 46
    a = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[:h, :w]
    for d in range(D, -1, -1):                                   # dal fondo in avanti: chi e' davanti copre
        r = R0 + 6.5 * math.sin(math.pi * d / D) ** 0.8
        c = cy - 0.56 * d
        q = (xx - cx) ** 2 + (yy - c) ** 2
        m = q <= r * r
        th = np.arctan2(xx - cx, -(yy - c))                      # 0 in alto, positivo a destra
        k = np.floor((th + math.pi) / (math.pi / 9)).astype(int)
        fuga = ((th + math.pi) % (math.pi / 9)) * r < 1.0
        luce = np.cos(th + 0.75)
        t = np.where(luce > 0.72, 3, np.where(luce > 0.2, 2, np.where(luce > -0.35, 1, 0)))
        t = np.clip(t - (k % 3 == 1), 0, 3)
        px = np.array(LEGNO, np.uint8)[t]
        px[fuga] = LEGNO[0]
        cerchio = next((j for j, (d0, d1) in enumerate(((1, 5), (12, 15), (31, 34), (41, 45))) if d0 <= d <= d1), None)
        if cerchio is not None:
            d0, d1 = ((1, 5), (12, 15), (31, 34), (41, 45))[cerchio]
            f = np.where(luce > 0.6, 2, np.where(luce > -0.1, 1, 0))
            f = np.clip(f + (1 if d == d1 else 0) - (1 if d == d0 else 0), 0, 3)
            px = np.array(FERRO, np.uint8)[f]
        a[m, :3] = px[m]; a[m, 3] = 255
    q = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    diag = (xx - cx) + (yy - cy)
    a[(q <= 35) & (q > 31.6), :3] = LEGNO[3]                       # la testa delle doghe
    a[(q <= 35) & (q > 31.6) & (diag < -18), :3] = LEGNO[4]
    a[(q <= 35) & (q > 31.6) & (diag > 26), :3] = LEGNO[2]
    ang = np.arctan2(yy - cy, xx - cx)
    a[(q <= 35) & (q > 31.6) & ((ang * 35) % 7.3 < 1.0), :3] = LEGNO[1]
    a[(q <= 31.6) & (q > 28.6), :3] = LEGNO[1]                     # l'incavo
    a[(q <= 31.6) & (q > 28.6) & (diag < 6), :3] = LEGNO[0]
    fondo = q <= 28.6
    asse = np.floor((xx - 15) / 8.0).astype(int)
    a[fondo, :3] = np.array(LEGNO, np.uint8)[np.where(asse % 3 == 1, 2, 3)][fondo]
    a[fondo & ((xx - 15) % 8 == 0), :3] = LEGNO[0]
    for x, y, n in ((20, 50, 6), (29, 74, 5), (36, 44, 7), (53, 52, 5), (60, 70, 6), (68, 57, 5)):
        a[y:y + n, x, :3] = LEGNO[1]                              # le vene
    tr = fondo & (yy >= 57) & (yy < 66)                           # la traversa, il chiodo, il rubinetto d'ottone
    a[tr, :3] = LEGNO[2]; a[tr & (yy == 57), :3] = LEGNO[4]; a[tr & (yy == 65), :3] = LEGNO[0]; a[fondo & (yy == 66), :3] = LEGNO[1]
    for x in (21, 66):
        a[60:62, x:x + 2, :3] = FERRO[0]; a[60, x, :3] = FERRO[2]
    ott = [(74, 50, 22), (124, 86, 34), (176, 130, 54), (222, 184, 98)]
    a[72:82, 40:48, :3] = ott[0]; a[73:81, 41:47, :3] = ott[1]; a[73:76, 41:45, :3] = ott[2]; a[73, 41:44, :3] = ott[3]
    a[69:72, 42:46, :3] = ott[1]; a[67:69, 39:49, :3] = ott[0]; a[67, 40:48, :3] = ott[2]; a[82:87, 42:46, :3] = ott[0]; a[82:86, 43:45, :3] = ott[1]
    # il cavalletto: due ceppi scavati e la trave
    for x0, x1 in ((6, 25), (63, 82)):
        for x in range(x0, x1):
            alto = cy + math.sqrt(max(0.0, 36.5 ** 2 - (x - cx) ** 2)) if abs(x - cx) < 36.5 else cy + 8
            y0 = int(alto) + 1
            a[y0:h, x] = (*LEGNO[2 if x - x0 > 1 else 3], 255); a[y0:y0 + 1, x, :3] = LEGNO[3]; a[y0 + 1:y0 + 3, x, :3] = LEGNO[1]
        a[h - 1, x0:x1, :3] = ORLO
    y0, y1 = h - 7, h - 1
    a[y0:y1, 25:63] = (*LEGNO[1], 255); a[y0, 25:63, :3] = LEGNO[3]; a[y1 - 1, 25:63, :3] = LEGNO[0]
    return contorno(a)


# v239: prima ogni casella aveva la stessa bottiglia, pixel per pixel. I fondi visti di faccia, la luce in alto a sinistra:
# 0-3 i toni del vetro (3 il riflesso), d D la polvere, c C la ceralacca, s il sughero
FONDI = [["..111..", ".12221.", "1232221", "1220021", "1220021", ".12221.", "..111.."],
         ["..111..", ".13321.", "1322221", "1320012", "1220011", ".12221.", "..111.."],
         ["..111..", ".12211.", "1233221", "1230021", "1120021", ".11221.", "..111.."],
         ["..dDd..", ".dDDdd.", "1ddd221", "1220021", "1220021", ".12221.", "..111.."],
         ["..dd1..", ".dDD21.", "1Dd2221", "12d0021", "1220021", ".12221.", "..111.."],
         ["..111..", ".12221.", "13cCc21", "12Cc.21", "12c..21", ".12221.", "..111.."],
         ["..111..", ".13221.", "12sss21", "12sSs21", "12sss21", ".12221.", "..111.."],
         [".......", "..111..", ".13221.", ".12021.", ".12221.", "..111..", "......."]]
GROSSA = ["..1111..", ".133221.", "13322221", "12300221", "12200221", "12222221", ".122221.", "..1111.."]
VETRI = [[(20, 34, 26), (34, 58, 42), (56, 88, 62), (150, 186, 150)], [(38, 18, 24), (66, 28, 38), (98, 40, 52), (196, 140, 146)],
         [(26, 26, 34), (44, 44, 58), (68, 70, 88), (160, 166, 184)], [(36, 34, 18), (62, 58, 30), (94, 86, 46), (186, 178, 124)],
         [(44, 28, 16), (78, 50, 26), (116, 78, 40), (206, 168, 110)]]
CERA = [((92, 26, 32), (140, 48, 48)), ((104, 78, 34), (160, 126, 60)), ((30, 32, 40), (60, 62, 72)), ((44, 66, 54), (78, 106, 84))]
TELA = [(0, 0), (1, 0), (2, 0), (4, 0), (0, 1), (1, 1), (3, 1), (0, 2), (2, 2), (0, 3), (1, 3), (0, 5)]


def rastrelliera(seme=0, larga=88):
    """la rastrelliera delle bottiglie, 88 x 104: un telaio a caselle quadrate, in ognuna una bottiglia diversa dalle vicine: il
    vetro, il riflesso, la polvere, la ceralacca, le magnum e le mezze; qualche casella vuota con la ragnatela"""
    rng = np.random.default_rng(seme)
    w, h, c = larga, 104, 12
    a = np.zeros((h, w, 4), np.uint8); a[..., 3] = 255
    a[...,:3] = LEGNO[2]
    a[0:7, :, :3] = LEGNO[3]; a[0, :, :3] = LEGNO[4]; a[6, :, :3] = LEGNO[1]; a[7, :, :3] = LEGNO[0]      # il piano di sopra
    nx = (w - 4) // c; messe = {}
    for r in range(7):
        for i in range(nx):
            x, y = 2 + i * c, 10 + r * c
            a[y:y + c, x:x + c, :3] = LEGNO[1]
            a[y:y + c - 2, x + 1:x + c - 1, :3] = DENTRO[0]
            a[y + c - 2, x:x + c, :3] = LEGNO[3]; a[y + c - 1, x:x + c, :3] = LEGNO[0]
            a[y:y + c - 2, x, :3] = LEGNO[2]
            if rng.random() < 0.17:                               # vuota
                if rng.random() < 0.5:
                    for dx, dy in TELA: a[y + dy, x + 1 + dx, :3] = (84, 78, 80) if (dx + dy) % 2 else (62, 56, 58)
                continue
            vicine = [messe.get(q) for q in ((i - 1, r), (i, r - 1), (i - 1, r - 1), (i + 1, r - 1), (i - 2, r))]
            while True:                                           # mai la stessa accanto
                v = int(rng.choice(5, p=(0.38, 0.22, 0.14, 0.15, 0.11)))
                k = int(rng.choice(9, p=(0.20, 0.17, 0.15, 0.09, 0.08, 0.11, 0.06, 0.07, 0.07)))
                if (v, k) not in vicine: break
            messe[(i, r)] = (v, k); f = GROSSA if k == 8 else FONDI[k]; V = VETRI[v]; ce = CERA[int(rng.integers(0, 4))]
            x0 = x + (2 if k == 8 else 3 + int(rng.choice((-1, 0, 0, 1)))); y0 = y + (2 if k == 8 else 4 if k == 7 else 3)
            for j, riga in enumerate(f):
                for q, ch in enumerate(riga):
                    if ch == '.' and not (k == 5 and 1 < j < 5 and 1 < q < 5): continue
                    col = (ce[1] if ch == 'C' else ce[0] if ch in 'c.' else (150, 118, 82) if ch == 's' else (110, 82, 56) if ch == 'S'
                           else (104, 98, 92) if ch == 'D' else (74, 70, 68) if ch == 'd' else V[int(ch)])
                    a[y0 + j, x0 + q, :3] = col
    a[h - 10:, :, :3] = LEGNO[1]; a[h - 10, :, :3] = LEGNO[3]; a[h - 1, :, :3] = ORLO                       # lo zoccolo
    for x in (0, w - 1):
        a[:, x, :3] = ORLO
    a[8:h - 1, 1, :3] = LEGNO[3]; a[8:h - 1, w - 2, :3] = LEGNO[0]
    for i, r in ((1, 2), (4, 4)) if seme % 2 else ((3, 1), (5, 5), (0, 4)):                       # i cartellini appesi alle assi
        x, y = 6 + i * c, 10 + r * c + c - 3
        a[y:y + 2, x + 1, :3] = (60, 46, 36); a[y + 2:y + 7, x:x + 4, :3] = (176, 158, 122); a[y + 6, x:x + 4, :3] = (128, 108, 78)
        a[y + 3, x + 1:x + 3, :3] = (96, 78, 58); a[y + 5, x + 1, :3] = (96, 78, 58)
    return contorno(a)


# ------------------------------------------------------------------------------------------- quello che hanno addosso le botti
RUBINETTO = ("..kk..", ".kOOk.", ".kOok.", "kkOokk", "kOoook", ".kkook", "...kok", "...kkk")
MARCHIO = ("..b.b..", ".b.b.b.", "b.bbb.b", ".bb.bb.", "b.bbb.b", ".b.b.b.", "..b.b..")
GESSO = {'XII': ("g.g.g.g", "g.g.g.g", ".g..g.g", ".g..g.g", "g.g.g.g", "g.g.g.g"), 'V': ("g...g", "g...g", ".g.g.", ".g.g.", "..g..", "..g..")}


def addosso(a, che, x, y):
    """rubinetto, marchio a fuoco, gesso o una colata di vino sul davanti della botte"""
    a = a.copy(); T = {'k': ORLO, 'O': OTTONE[3], 'o': OTTONE[2], 'b': LEGNO[0], 'g': (176, 164, 146)}
    if che == 'vino':
        for dx, n in ((0, 15), (1, 19), (2, 9), (4, 6)):
            for j in range(n):
                p = a[y + j, x + dx, :3].astype(int)
                if p.sum() > 150: a[y + j, x + dx, :3] = VINO[2] if dx == 0 and j < 5 else VINO[1]
        return a
    for j, r in enumerate({'rubinetto': RUBINETTO, 'marchio': MARCHIO}.get(che) or GESSO[che]):
        for i, ch in enumerate(r):
            if ch in T: a[y + j, x + i, :3] = T[ch]
    return a


# quali pezzi si danno il cambio: casa_cantina.py sceglie dal posto, non a caso (il labirinto resta quello)
VARIANTI = {'botte': ('botte', 'botte_b', 'botte_c', 'botte_d', 'botte_e'), 'botte_2': ('botte_2', 'botte_2b', 'botte_2c', 'botte_2d'),
            'botte_3': ('botte_3', 'botte_3b'), 'rastrelliera': ('rastrelliera', 'rastrelliera_2', 'rastrelliera_3')}


def variante(nome, x, y):
    v = VARIANTI.get(nome)
    return v[int((x * 0.7548776662 + y * 0.5698402910) % 1 * len(v))] if v else nome


# ------------------------------------------------------------------------------------------- i rottami
def asse(a, x0, y0, x1, y1, largo, t):
    """un'asse per terra: un rettangolo storto a due toni, con la testa chiara"""
    h, w = a.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    L = math.hypot(x1 - x0, (y1 - y0) / 0.62)
    ux, uy = (x1 - x0) / L, (y1 - y0) / 0.62 / L
    u = (xx - x0) * ux + (yy - y0) / 0.62 * uy
    v = -(xx - x0) * uy + (yy - y0) / 0.62 * ux
    m = (u >= 0) & (u <= L) & (abs(v) <= largo / 2)
    orlo = m & ((u < 1.2) | (u > L - 1.2) | (abs(v) > largo / 2 - 1.0))
    a[m] = (*LEGNO[t], 255)
    a[m & (v < -0.2), :3] = LEGNO[min(4, t + 1)]
    a[orlo, :3] = ORLO
    a[m & ~orlo & (u < 2.6), :3] = LEGNO[4]


def cerchio(a, cx, cy, r, q, da=0, fino=360):
    """un cerchio di ferro per terra, spezzato fra 'fino' e 'da'"""
    for g in np.arange(da, fino, 1.5):
        th = math.radians(g)
        x, y = cx + r * math.cos(th), cy + r * q * math.sin(th)
        for d, col in ((0, FERRO[2] if math.sin(th) < 0.1 else FERRO[1]), (1, FERRO[0])):
            i, j = int(round(x)), int(round(y)) + d
            if 0 <= i < a.shape[1] and 0 <= j < a.shape[0]:
                a[j, i] = (*col, 255)


def doghe():
    """il mucchio di doghe e cerchi di una botte finita in pezzi, 62 x 34"""
    a = np.zeros((34, 62, 4), np.uint8)
    cerchio(a, 44, 15, 14, 0.5, 20, 330)
    for q in ((6, 26, 41, 9, 9, 1), (22, 6, 57, 20, 9, 2), (4, 11, 36, 24, 8.5, 2), (27, 28, 58, 25, 8.5, 1), (15, 21, 48, 14, 9, 3)):
        asse(a, *q)
    cerchio(a, 21, 20, 12, 0.5, 150, 390)
    return a


# --------------------------------------------------------------------------- l'ascensore: il quadrante e i pulsanti


def quadrante(n=9):
    """il mezzo tondo coi piani sopra la porta: la lancetta va da destra (su) a sinistra (la cantina) in n fotogrammi"""
    w, h, cx, cy, R = 33, 19, 16, 16, 15.6
    out = np.zeros((h, w * n, 4), np.uint8)
    yy, xx = np.mgrid[:h, :w]
    d = np.hypot(xx - cx, yy - cy)
    base = np.zeros((h, w, 4), np.uint8)
    m = (d <= R + 0.5) & (yy <= cy) | (yy > cy) & (yy < cy + 3) & (abs(xx - cx) <= 16)
    base[m] = (*OTTONE[1], 255)
    base[m & ((xx - cx) + (yy - cy) < -13), :3] = OTTONE[2]
    base[m & (d > R - 0.8) & (yy <= cy) & ((xx - cx) + (yy - cy) < -9), :3] = OTTONE[3]
    f = (d <= R - 2.2) & (yy < cy)
    base[f, :3] = (206, 190, 150); base[f & (d > R - 3.6) & (xx + yy < 18), :3] = (164, 146, 108)
    for g in (18, 54, 90, 126, 162):                              # le tacche dei piani
        for r in (R - 4.6, R - 3.8):
            x, y = cx + r * math.cos(math.radians(g)), cy - r * math.sin(math.radians(g))
            base[int(round(y)), int(round(x)), :3] = (74, 50, 40)
    base[cy + 2, 1:32, :3] = OTTONE[0]
    for k in range(n):
        q = base.copy()
        g = math.radians(18 + 144 * k / (n - 1))
        for r in np.arange(0, R - 5.2, 0.4):
            q[int(round(cy - 1 - r * math.sin(g))), int(round(cx + r * math.cos(g))), :3] = (122, 28, 36)
        q[cy - 1:cy + 1, cx - 1:cx + 2, :3] = OTTONE[0]; q[cy - 1, cx - 1, :3] = OTTONE[3]
        out[:, k * w:(k + 1) * w] = q
    return out


def pulsanti():
    """la placca coi due pulsanti"""
    a = np.zeros((20, 11, 4), np.uint8); a[..., 3] = 255
    a[..., :3] = OTTONE[1]; a[0, :, :3] = a[:, 0, :3] = OTTONE[3]; a[-1, :, :3] = a[:, -1, :3] = OTTONE[0]
    for y in (3, 11):
        a[y:y + 5, 3:8, :3] = OTTONE[0]; a[y + 1:y + 4, 4:7, :3] = (206, 190, 150); a[y + 3, 4:7, :3] = (150, 134, 100)
    return a


# --------------------------------------------------------------------------- il diario, il pulsante della luce, il vino
def lettere(righe, toni):
    a = np.zeros((len(righe), max(map(len, righe)), 4), np.uint8)
    for y, q in enumerate(righe):
        for x, c in enumerate(q):
            if c in toni:
                a[y, x] = (*toni[c], 255)
    return a


DIARIO = lettere((".OOOOOOO.OOOOOOO.", ".OAAAAAAOBBBBBBO.", ".OAiiiiAOBiiiiBO.", "OAAAAAAAOBBBBBBBO", "OAiiiiAAOBiiiBBBO",
                  "OAAAAAAAOBBBBBBBO", "OLLLLLLLOLLLLLLLO", "OCCCCCCCOCCCCCCCO", ".OOOOOOOOOOOOOOO."),
                 {'O': (40, 26, 22), 'A': (226, 212, 176), 'B': (202, 186, 150), 'i': (146, 122, 96), 'L': (166, 146, 112),
                  'C': (112, 44, 44)})
MOCCOLO = lettere(("..n..", "..n..", ".wvw.", ".wvv.", ".wvv.", "gwvvg", ".ggg."),
                  {'n': (44, 32, 28), 'w': (232, 222, 196), 'v': (196, 182, 152), 'g': (118, 88, 46)})
# le bottiglie che galleggiano, sdraiate; sotto sono nel vino
BOTTIGLIA = lettere((".....OOOOOOOO.", ".OOOOOddccddddO", "OcddOdddddddddO", ".OOOOOeeeddeeO."),
                    {'O': (20, 26, 22), 'd': (44, 70, 52), 'c': (108, 142, 112), 'e': (30, 46, 36)})


def doga(x0, y0, x1, y1, t):
    """una doga sola che galleggia"""
    a = np.zeros((16, 40, 4), np.uint8)
    asse(a, x0, y0, x1, y1, 6, t)
    m = a[..., 3] > 0
    return a[np.ix_(m.any(1), m.any(0))]


def tavolino():
    """un tavolino di assi, 53 x 57 e il diario aperto sopra, col mozzicone di candela: dal tavolo rotto della cucina di
    Bru, i due capi e un pezzo di mezzo"""
    t = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/cucina/tavolo_rotto.png')).convert('RGBA'))
    a = np.concatenate([t[:, :15], t[:, 40:63], t[:, :15][:, ::-1]], 1).copy()
    for q, x, y in ((DIARIO, 17, 9), (MOCCOLO, 6, 6)):
        h, w = q.shape[:2]
        if q is DIARIO:                                            # l'ombra sotto il libro
            a[y + 2:y + h + 1, x + 2:x + w + 1, :3] = (a[y + 2:y + h + 1, x + 2:x + w + 1, :3] * 0.6).astype(np.uint8)
        m = q[..., 3] > 0
        a[y:y + h, x:x + w][m] = q[m]
    return a


def interruttore():
    """la placca col pulsante della luce, due fotogrammi: accesa (verde), spenta (rosso). Serve per le prove"""
    lettera = {'L': ('n..', 'n..', 'n..', 'n..', 'nnn'), 'U': ('n.n', 'n.n', 'n.n', 'n.n', 'nnn'), 'C': ('nnn', 'n..', 'n..', 'n..', 'nnn'),
               'E': ('nnn', 'n..', 'nn.', 'n..', 'nnn')}
    scritta = tuple('Ol' + 'm'.join(lettera[c][k].replace('.', 'm') for c in 'LUCE') + 'dO' for k in range(5))
    vuota = 'Ol' + 'm' * 15 + 'dO'
    corpo = lettere(('O' * 19, 'O' + 'l' * 17 + 'O', vuota) + scritta + (vuota, 'OlmmmmmkkkkkmmmmmdO', 'OlmmmmkbbbbbkmmmmdO', 'OlmmmkbwbbbbskmmmdO',
                     'OlmmmkbbbbbbskmmmdO', 'OlmmmkbbbbbbskmmmdO', 'OlmmmkbbbbbbskmmmdO', 'OlmmmmkssssskmmmmdO', 'OlmmmmmkkkkkmmmmmdO',
                     vuota, 'O' + 'd' * 17 + 'O', 'O' * 19),
                    {'O': (40, 28, 20), 'l': OTTONE[3], 'm': OTTONE[2], 'd': OTTONE[1], 'n': (62, 42, 22), 'k': (52, 36, 24)})
    out = []
    for b, w, q in (((92, 196, 104), (206, 246, 190), (52, 132, 72)), ((204, 56, 48), (250, 170, 140), (132, 30, 34))):
        a = corpo.copy()
        for y, riga in enumerate(("kbbbbbk", "bwbbbbs", "bbbbbbs", "bbbbbbs", "bbbbbbs", "ksssssk"), 10):
            for x, c in enumerate(riga, 6):
                if c != 'k':
                    a[y, x] = (*{'b': b, 'w': w, 's': q}[c], 255)
        out.append(a)
    return np.concatenate(out, 1)


ONDE = (192, 128, 16)                                              # la tessera delle onde e i suoi fotogrammi


def onde_vino():
    """le creste sul vino: trattini di un pixel, larghi e piatti, che nascono, scivolano e si spengono. Una tessera che si
    ripete, 16 fotogrammi che girano senza stacchi: somme di onde intere sulla tessera e sul giro"""
    w, h, n = ONDE
    rng = np.random.default_rng(12)
    yy, xx = np.mgrid[:h, :w]
    def campo(kx, ky, quante):                                     # tanti che pendono di qua quanti di la': le creste stanno in piano
        q = [((-1) ** i * int(rng.integers(0, kx + 1)), int(rng.integers(ky[0], ky[1] + 1)), int(rng.choice((-1, 1))), rng.random() * 6.283,
              0.6 + 0.8 * rng.random()) for i in range(quante)]
        return [sum(p * np.cos(6.28318 * (a * xx / w + b * yy / h + c * t / n) + f) for a, b, c, f, p in q) / math.sqrt(quante / 2) for t in range(n)]
    A, B = campo(2, (5, 9), 10), campo(5, (2, 6), 10)
    out = np.zeros((h, w * n, 4), np.uint8)
    for t in range(n):
        su = np.roll(A[t], 1, 0)
        cresta = (A[t] > 0.35) & (su <= 0.35)
        m1 = cresta & (B[t] > 0.7)
        m2 = m1 & (B[t] > 1.25)
        m3 = m1 & (B[t] > 2.0)
        # via i pixel soli
        for m in (m1, m2, m3):
            v = np.roll(m, 1, 1) | np.roll(m, -1, 1) | np.roll(np.roll(m, 1, 1), 1, 0) | np.roll(np.roll(m, -1, 1), 1, 0) | np.roll(np.roll(m, 1, 1), -1, 0) | np.roll(np.roll(m, -1, 1), -1, 0)
            m &= v
        o = out[:, t * w:(t + 1) * w]
        o[m1] = (*CRESTE[0], 255); o[m2] = (*CRESTE[1], 255); o[m3] = (*CRESTE[2], 255)
    return out


CRESTE = [(88, 25, 39), (118, 38, 54), (168, 80, 92)]              # le creste sul vino, dalla piu' scura
SPECCHI = [(104, 30, 46), (142, 50, 66), (196, 104, 112)]          # il filo del vino attorno alle cose


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    P = {'botte': botte(vene=((2, 24, 5), (4, 40, 6), (6, 27, 4))),
         'botte_2': botte(toni=2, assi=-1, vene=((1, 33, 5), (3, 25, 4), (5, 41, 5))),
         'botte_3': botte(toni=3, F=RUGGINE, vene=((2, 38, 6), (5, 26, 5))), 'botte_aperta': botte(vino=True, toni=2),
         'botte_rotta': botte(alto=[33, 27, 20, 29, 36, 41, 35, 24, 30], vene=((2, 34, 5),)),
         'botte_rotta_2': botte(alto=[24, 30, 38, 43, 33, 27, 36, 29, 22], toni=3, F=RUGGINE), 'doghe': doghe(), 'botte_grande': botte_grande(),
         'rastrelliera': rastrelliera(4), 'rastrelliera_2': rastrelliera(11), 'rastrelliera_3': rastrelliera(26),
         'botte_b': addosso(botte(toni=4, vene=((1, 30, 6), (5, 36, 4))), 'rubinetto', 18, 34),
         'botte_c': addosso(botte(toni=5, assi=-1, vene=((2, 41, 4), (6, 33, 6))), 'XII', 13, 33),
         'botte_d': addosso(botte(toni=7, vene=((3, 34, 7), (5, 24, 3))), 'vino', 25, 31),
         'botte_e': botte(toni=1, assi=-1, vene=((1, 40, 5), (4, 24, 4), (4, 35, 6))),
         'botte_2b': addosso(botte(toni=5, vene=((2, 32, 4), (4, 41, 5))), 'marchio', 17, 33),
         'botte_2c': botte(toni=4, assi=-1, vene=((3, 40, 5), (5, 30, 5), (2, 25, 3))),
         'botte_2d': addosso(botte(toni=2, vene=((1, 35, 6), (5, 25, 4))), 'V', 15, 33),
         'botte_3b': addosso(botte(toni=6, assi=-1, F=RUGGINE, vene=((1, 30, 5), (4, 35, 7))), 'vino', 15, 31),
         'tavolino_diario': tavolino(), 'interruttore': interruttore(), 'bottiglia': BOTTIGLIA,
         'botte_rifugio': rifugio(), 'doga_1': doga(3, 5, 34, 10, 2), 'doga_2': doga(3, 9, 30, 5, 1), 'onde_vino': onde_vino()}
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    for n, a in P.items():
        Image.fromarray(a).save(os.path.join(ART, CART, n + '.png'))
    os.makedirs(os.path.join(ART, 'pezzi/casa/ascensore'), exist_ok=True)
    for n, a in (('quadrante', quadrante()), ('pulsanti', pulsanti())):
        Image.fromarray(a).save(os.path.join(ART, 'pezzi/casa/ascensore', n + '.png'))
    if prove:
        o = Image.new('RGBA', (1560, 1000), (58, 60, 68, 255)); x = y = 8; alta = 0
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        for n, a in [('lei', np.asarray(lei))] + [(n, a) for n, a in P.items() if n != 'onde_vino']:
            k = 5 if a.shape[1] < 80 else 4
            z = Image.fromarray(a).resize((a.shape[1] * k, a.shape[0] * k), 0)
            if x + z.width > 1550: x, y, alta = 8, y + alta + 8, 0
            o.alpha_composite(z, (x, y)); x += z.width + 10; alta = max(alta, z.height)
        o.convert('RGB').save(os.path.join(prove, 'botti.png'))


if __name__ == '__main__':
    main()
