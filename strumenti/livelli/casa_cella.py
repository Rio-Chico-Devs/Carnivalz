"""La cella di contenimento distrutta, nella parete da cui si arriva alla cantina allagata (casa_cantina_sotto.py). Bru:
"nel piano del rechazado fai da qualche parte sulla parete da dove arrivi una cella di contenimento distrutta".

Una cella d'acciaio murata nella pietra: architrave coi rivetti, strisce di pericolo, il vetro spesso sfondato da dentro (ne
restano le schegge attorno), le sbarre piegate in fuori; dietro, al buio, le lamiere graffiate e le catene. Acciaio, vetro,
strisce, lampada e catene sono i pixel dei fogli di Bru per lo Squarcio e i cunicoli; la rottura e' disegnata qui, a facce
piatte. Davanti, nel vino, la porta strappata e qualche scheggia. Senza argomenti scrive i pezzi in pezzi/casa/cantina/."""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CANT = 'pezzi/casa/cantina/'
L, A = 192, 200                                                    # quanto e' grande: l'ultima riga e' quella del vino
VANO = (18, 62, 174, 186)                                          # l'apertura
VINO, VINO_FILO = (47, 11, 21), (104, 30, 46)
VETRO = [(74, 98, 102), (92, 118, 121), (112, 140, 142), (146, 172, 170), (206, 226, 222)]
ACCIAIO = [(24, 28, 31), (38, 43, 47), (56, 62, 66), (78, 85, 88), (104, 111, 113), (140, 148, 148)]


def pezzo(f):
    return np.asarray(Image.open(os.path.join(ART, 'pezzi', f + '.png')).convert('RGBA')).copy()


def metti(M, p, x, y, k=1.0):
    h, w = p.shape[:2]
    a, b = max(0, x), max(0, y)
    c, d = min(M.shape[1], x + w), min(M.shape[0], y + h)
    q = p[b - y:d - y, a - x:c - x]
    m = q[..., 3] > 127
    M[b:d, a:c, :3][m] = np.clip(q[..., :3][m] * k, 0, 255).astype(np.uint8)
    M[b:d, a:c, 3][m] = 255


def poli(p):
    im = Image.new('L', (L, A)); ImageDraw.Draw(im).polygon([tuple(q) for q in p], fill=1)
    return np.asarray(im) > 0


def linea(M, p, c, dove=None):
    im = Image.new('L', (M.shape[1], M.shape[0])); ImageDraw.Draw(im).line([tuple(q) for q in p], fill=1)
    m = np.asarray(im) > 0
    if dove is not None:
        m &= dove
    M[m, :3] = c


def sbarra(M, x, y0, y1, piega, su=True):
    """una sbarra d'acciaio di quattro pixel, spezzata: parte dall'architrave (su) o dal davanzale e si piega in fuori"""
    n = abs(y1 - y0)
    for i in range(n):
        y = y0 + i if su else y0 - i
        dx = int(round(piega * (i / n) ** 2))
        for k, c in enumerate((ACCIAIO[4], ACCIAIO[3], ACCIAIO[2], ACCIAIO[0])):
            if i >= n - 3 and (k + i) % 3 == 0:                    # il capo spezzato
                continue
            M[y, x + dx + k] = (*(ACCIAIO[5] if k == 0 and i % 9 < 5 else c), 255)
        M[y, x + dx - 1] = (*ACCIAIO[0], 255)


def cella():
    M = np.zeros((A, L, 4), np.uint8)
    x0, y0, x1, y1 = VANO
    # il telaio: due montanti, l'architrave, il davanzale; attorno il filo scuro della pietra
    M[22:, 2:L - 2] = (30, 27, 24, 255)
    v, vr, st = pezzo('squarcio/vetrata'), pezzo('squarcio/varco'), pezzo('squarcio/pericolo')
    mont = v[4:124, 1:13]
    for y in range(24, A, 120):
        metti(M, mont, 4, y); metti(M, mont[:, ::-1], L - 16, y)
    metti(M, vr[0:18, 8:192], 4, 24)
    for x in range(4, L - 4, st.shape[1]):
        metti(M, st[:, :min(st.shape[1], L - 4 - x)], x, 42, 0.86)
    M[42, 4:L - 4, :3] = ACCIAIO[0]; M[57:62, 4:L - 4, :3] = ACCIAIO[1]; M[60:62, 16:L - 16, :3] = ACCIAIO[0]
    # le strisce consumate: graffi e pezzi saltati
    for a in ([(20, 58), (26, 43)], [(23, 58), (29, 43)], [(26, 58), (32, 43)], [(118, 58), (110, 43)], [(122, 58), (114, 43)]):
        linea(M, a, ACCIAIO[2]); linea(M, [(p[0] + 1, p[1]) for p in a], ACCIAIO[4])
    for p in ([(70, 42), (92, 42), (88, 47), (80, 46), (75, 50)], [(150, 58), (168, 58), (164, 52), (158, 54), (155, 50)]):
        M[poli(p), :3] = ACCIAIO[2]
    # dentro: le lamiere dello Squarcio al buio, il soffitto, il fondo piu' scuro ai lati, il vino entrato
    m = pezzo('squarcio/muro')
    dentro = np.zeros((A, L), bool); dentro[y0:y1, x0:x1] = True
    for x in range(x0, x1, m.shape[1]):
        for y in range(y1 - 20 - m.shape[0], y0 - m.shape[0], -m.shape[0]):
            q = m[max(0, y0 - y):, :min(m.shape[1], x1 - x)]
            metti(M, q, x, max(y, y0), 0.42)
    M[y1 - 20:y1, x0:x1] = (*ACCIAIO[0], 255)
    for a, b, k in ((0, 5, 0.35), (5, 11, 0.6), (11, 16, 0.8)):
        for s in (slice(x0 + a, x0 + b), slice(x1 - b, x1 - a)):
            M[y0:y1, s, :3] = (M[y0:y1, s, :3] * k).astype(np.uint8)
        M[y0 + a:y0 + b, x0:x1, :3] = (M[y0 + a:y0 + b, x0:x1, :3] * k).astype(np.uint8)
    M[y1 - 9:y1, x0:x1] = (*VINO, 255); M[y1 - 9, x0:x1] = (*VINO_FILO, 255)
    # i graffi sulle lamiere: colpi di quattro artigli, il solco scuro col filo di metallo vivo
    for gx, gy, n, dx, dy in ((70, 92, 4, 15, 31), (112, 84, 4, -13, 34), (92, 128, 3, 20, 14)):
        for i in range(n):
            a = [(gx + i * 6, gy + (i * 5) % 7), (gx + i * 6 + dx, gy + dy + (i * 3) % 8)]
            linea(M, a, (12, 14, 16)); linea(M, [(p[0] + 1, p[1]) for p in a], (92, 100, 101)); linea(M, [(p[0] - 1, p[1]) for p in a], (12, 14, 16))
    ca = pezzo('jondoh/catene')
    metti(M, ca, 36, y0, 0.62); metti(M, ca[:38, ::-1], 118, y0, 0.55)
    # il vetro rimasto: facce piatte con le bande chiare in diagonale; il buco ha il bordo vivo
    buco = poli([(x0 + a, y0 + b) for a, b in ((20, 0), (31, 15), (25, 27), (41, 43), (27, 55), (35, 71), (15, 82), (24, 97), (13, 109), (19, 124), (141, 124),
                                               (134, 111), (146, 98), (127, 86), (139, 66), (119, 51), (136, 37), (121, 24), (129, 9), (117, 0))])
    pende = [poli([(x0 + a, y0 + b) for a, b in p]) for p in (((44, 0), (50, 17), (55, 9), (61, 0)), ((78, 0), (83, 11), (90, 0)), ((98, 0), (103, 22), (109, 7), (112, 0)))]
    vetro = (dentro & ~buco) | (np.any(pende, 0) & dentro)
    yy, xx = np.mgrid[0:A, 0:L]
    b = (xx + yy) % 74
    t = np.where((b >= 20) & (b < 32), 2, np.where((b >= 36) & (b < 39), 2, 1))
    t = np.where((yy > y1 - 26) & (t == 1), 0, t)
    M[vetro, :3] = np.array(VETRO, np.uint8)[t[vetro]]
    vivo = vetro & cv2.dilate((dentro & ~vetro).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    M[vivo, :3] = VETRO[4]
    fuori = dentro & ~vetro & cv2.dilate(vetro.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    M[fuori, :3] = (14, 17, 19)
    for p in ([(31, 15), (12, 20), (0, 34)], [(41, 43), (22, 40), (9, 48), (0, 46)], [(22, 40), (14, 28)], [(35, 71), (14, 66), (0, 72)], [(24, 97), (10, 92), (0, 98)],
              [(121, 24), (138, 20), (155, 26)], [(119, 51), (136, 56), (155, 50)], [(136, 56), (144, 70)], [(127, 86), (142, 80), (155, 84)], [(146, 98), (155, 106)]):
        linea(M, [(x0 + a, y0 + c) for a, c in p], VETRO[3], vetro)
    # il davanzale, sfondato nel mezzo
    dav = v[103:117, 14:145]
    for x in range(x0, x1, dav.shape[1]):
        metti(M, dav[:, :min(dav.shape[1], x1 - x)], x, y1)
    rotto = poli([(66, y1 - 1), (74, y1 + 5), (71, y1 + 13), (124, y1 + 13), (119, y1 + 6), (128, y1 - 1)])
    M[rotto, :3] = VINO
    bordo = ~rotto & cv2.dilate(rotto.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (yy >= y1)
    M[bordo, :3] = ACCIAIO[5]
    M[y1 - 1, 16:L - 16][~rotto[y1 - 1, 16:L - 16], :3] = ACCIAIO[0]
    # le sbarre
    for x, n, p in ((56, 20, 9), (82, 37, -13), (106, 26, 16)):
        sbarra(M, x, y0, y0 + n, p)
    for x, n, p in ((60, 26, -11), (126, 33, 15)):
        sbarra(M, x, y1 + 2, y1 + 2 - n, p, False)
    metti(M, pezzo('squarcio/lampada_rossa'), L // 2 - 14, 0)
    return M


def porta():
    """la porta di ferro strappata, stesa di sbieco nel vino: la foglia della porta dello Squarcio schiacciata, coi suoi
    rivetti, lo spessore e il filo del vino attorno"""
    q = pezzo('squarcio/porta_ferro')[35:121, 66:123]
    righe = np.round(np.linspace(0, q.shape[0] - 1, 34)).astype(int)
    q = q[righe]
    h, w = q.shape[:2]
    out = np.zeros((h + 8, w + 26, 4), np.uint8)
    for y in range(h):
        dx = (h - y) * 22 // h
        out[y + 2, dx + 2:dx + 2 + w] = q[y]
    op = out[..., 3] > 0
    sotto = np.zeros_like(op)
    for k in (1, 2, 3):
        s = np.zeros_like(op); s[k:] = op[:-k]; s &= ~op & ~sotto
        out[s] = (*(ACCIAIO[4] if k == 1 else ACCIAIO[1]), 255); sotto |= s
    op |= sotto
    giu = np.zeros_like(op); giu[1:] = op[:-1]; giu &= ~op
    out[giu] = (*VINO_FILO, 255)
    # il vino che la copre in un angolo
    yy, xx = np.mgrid[0:h + 8, 0:w + 26]
    via = op & (yy + (xx - 8) * 0.55 > h + 22 + 1.5 * np.sin(xx * 0.7))
    filo = via & ~np.roll(via, 1, 0)
    out[via] = 0; out[filo] = (*VINO_FILO, 255)
    return out


def schegge():
    """tre mucchietti di vetro che spuntano dal vino"""
    out = []
    for forme in ([[(3, 16), (7, 2), (11, 16)], [(12, 16), (18, 7), (20, 16)]], [[(2, 13), (5, 5), (12, 13)], [(13, 13), (16, 1), (21, 13)], [(23, 13), (27, 8), (28, 13)]],
                  [[(2, 11), (9, 2), (12, 11)]]):
        im = Image.new('L', (31, 19)); d = ImageDraw.Draw(im)
        M = np.zeros((19, 31, 4), np.uint8)
        for p in forme:
            im = Image.new('L', (31, 19)); ImageDraw.Draw(im).polygon(p, fill=1)
            m = np.asarray(im) > 0
            M[m] = (*VETRO[1], 255)
            z = m & np.roll(m, 2, 1)
            M[m & ~z] = (*VETRO[3], 255)
            M[m & ~np.roll(m, -1, 1)] = (*VETRO[2], 255)
            y = max(q[1] for q in p)
            for x in range(min(q[0] for q in p) - 1, max(q[0] for q in p) + 2):
                M[y + 1, x] = (*VINO_FILO, 255)
        ys, xs = np.nonzero(M[..., 3])
        out.append(M[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    return out


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    P = {'cella_rotta': cella(), 'cella_porta': porta()}
    P.update({'cella_vetro_%d' % (i + 1): s for i, s in enumerate(schegge())})
    for n, a in P.items():
        Image.fromarray(a).save(os.path.join(ART, CANT, n + '.png'))
    print({n: a.shape[1::-1] for n, a in P.items()}, len(np.unique(P['cella_rotta'][..., :3].reshape(-1, 3), axis=0)), 'colori')
    if prove:
        o = Image.new('RGB', (1500, 1030), (47, 11, 21))
        o.paste((125, 118, 102), (0, 0, 990, 1010))
        z = Image.fromarray(P['cella_rotta']).resize((L * 5, A * 5), 0); o.paste(z, (10, 5), z)
        y = 20
        for n in ('cella_porta', 'cella_vetro_1', 'cella_vetro_2', 'cella_vetro_3'):
            z = Image.fromarray(P[n]); z = z.resize((z.width * 5, z.height * 5), 0); o.paste(z, (1010, y), z); y += z.height + 20
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA').crop((0, 0, 40, 74))
        z = lei.resize((200, 370), 0); o.paste(z, (1250, 600), z)
        o.save(prove)


if __name__ == '__main__':
    main()
