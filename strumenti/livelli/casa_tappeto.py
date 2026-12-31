"""La grande casa: il tappeto sopra la botola della stanza dei peluche (dicembre 2026). Bru: "adesso copri la botola con un
tappeto", "il tappeto interagendoci puo' essere sollevato".

  /usr/bin/python3 -I strumenti/livelli/casa_tappeto.py [cartella_prove]        2 s, dai pezzi e dalla mappa scritta

Il tappeto e' quello viola della casa: il fregio e la stoffa sono le passatoie dei fogli di Bru, copiate pixel per pixel, coi
quattro lati e gli angoli a 45 gradi. Per terra e' un pezzo a se' (la botola resta nella mappa, sotto). Quando si solleva, il
lembo davanti si alza, si ripiega su se stesso e cade all'indietro: di profilo e' una curva, e ogni riga dello schermo prende la
riga del tappeto che si vede li' (niente pixel ammorbiditi), di dritto o di rovescio. Il rovescio e' lo stesso disegno coi toni
della trama che spunta dagli strappi delle passatoie. Scrive pezzi/casa/tappeto_botola.png (i fotogrammi, dal tappeto steso a
quello ripiegato) e 'tappeto' in casa_peluche.json; casa_peluche.py lo chiama da se'."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(os.path.dirname(os.path.dirname(QUI)), 'art', 'livelli')
INTERNI = os.path.join(ART, 'pezzi', 'casa', 'interni')
FILE = 'pezzi/casa/tappeto_botola.png'

X, Y, L, P = 1086, 583, 126, 98      # dove sta nella stanza: l'angolo in alto a sinistra, largo, profondo (la botola e'
#                                      x 1128-1197, y 598-667)
BORDO = 15                           # l'orlo scuro, un filo di stoffa e il fregio d'oro
STOFFA = (95, 49, 82)
SU, SOTTO, LATI = 88, 6, 5           # quanto spazio serve attorno al tappeto mentre si alza
MS = 55


def carica(nome):
    return np.asarray(Image.open(os.path.join(INTERNI, nome + '.png')).convert('RGBA')).copy()


def fregio(n, salta=0):
    """n righe del fregio, dal bordo verso l'interno (BORDO colonne): i tratti sani delle due sponde della passatoia, attaccati
    dove il disegno combacia meglio. 'salta' parte da un altro punto, cosi' i quattro lati non sono uguali"""
    p = carica('passatoia')
    tratti = [p[86:198, 58:73][:, ::-1], p[24:84, 1:16], p[101:160, 1:16]]
    tutto = [t[..., :3].astype(int) for t in tratti for t in (t, t[::-1])]
    k = salta % len(tutto)
    out = tutto[k][(salta * 7) % 20:]
    while len(out) < n:
        meglio = None
        for i, t in enumerate(tutto):
            for r in range(2, len(t) - 24):
                e = np.abs(out[-2:] - t[r - 2:r]).sum() + (400 if i == k else 0)     # le due righe prima dell'attacco uguali
                if meglio is None or e < meglio[0]:
                    meglio = (e, i, r)
        _, k, r = meglio
        out = np.concatenate([out, tutto[k][r:]])
    out = out[:n]
    # le due colonne verso la stoffa: li' accanto c'erano gli strappi della passatoia (toni chiari della trama)
    orlo = np.abs(out[:, 13:] - STOFFA).sum(2) > 90
    out[:, 13:][orlo & (out[:, 13:, 1] > 76)] = (89, 46, 66)
    return out.astype(np.uint8)


def dritto():
    """il tappeto steso: i quattro lati col fregio (gli angoli tagliati a 45 gradi) e la stoffa coi segni delle passatoie"""
    T = np.zeros((P, L, 3), np.uint8); T[:] = STOFFA
    # i segni del tempo: strappi, macchie e fili tirati, presi dove la stoffa attorno e' liscia
    p, a = carica('passatoia'), carica('tappeto_angolo')
    for f, (x0, y0, x1, y1), (x, y), sp in SEGNI:
        q = {'p': p, 'a': a}[f][y0:y1, x0:x1]
        q = q[:, ::-1] if sp else q
        m = (q[..., 3] > 0) & (np.abs(q[..., :3].astype(int) - STOFFA).sum(2) > 0) & (q[..., :3].sum(2) > 110)
        T[y:y + q.shape[0], x:x + q.shape[1]][m] = q[..., :3][m]
    su, giu, sx, dx = fregio(L, 0), fregio(L, 3), fregio(P, 1), fregio(P, 4)
    yy, xx = np.mgrid[0:P, 0:L]
    for lato, d, i, k in ((su, yy, xx, 0), (giu, P - 1 - yy, xx, 1), (sx, xx, yy, 2), (dx, L - 1 - xx, yy, 3)):
        altri = [yy, P - 1 - yy, xx, L - 1 - xx]
        m = (d < BORDO) & np.all([d <= altri[j] if j > k else d < altri[j] for j in range(4) if j != k], 0)
        T[m] = lato[i[m], d[m]]
    return T


# (dal foglio p = passatoia, a = tappeto_angolo; il riquadro; dove, nel tappeto; specchiato)
SEGNI = [('p', (17, 30, 32, 66), (26, 30), False), ('a', (178, 66, 202, 92), (74, 48), False),
         ('p', (19, 5, 50, 16), (52, 22), False), ('p', (22, 169, 35, 189), (96, 30), True)]


# la trama che si vede negli strappi delle passatoie: e' il rovescio, dal piu' scuro al piu' chiaro
TRAMA = np.array([(46, 28, 40), (68, 48, 56), (90, 68, 72), (110, 86, 84), (127, 103, 96)])


def rovescio(T):
    """la stessa stoffa vista da sotto: il disegno si intuisce appena, coi toni della trama"""
    def masse(m, area):                                                 # solo macchie intere, niente puntini
        n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
        return np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= area])
    lum = T.astype(float) @ (0.299, 0.587, 0.114)
    k = np.full((P, L), 3)                                              # la stoffa liscia
    d = np.minimum.reduce([np.mgrid[0:P, 0:L][0], P - 1 - np.mgrid[0:P, 0:L][0], np.mgrid[0:P, 0:L][1],
                           L - 1 - np.mgrid[0:P, 0:L][1]])
    nel = (d >= 4) & (d < BORDO - 1)
    k[masse(nel & (lum < 80), 6)] = 2                                   # il fregio, appena
    k[masse(nel & (lum > 112), 8)] = 4
    segno = masse((d >= BORDO) & (np.abs(T.astype(int) - STOFFA).sum(2) > 40), 10)
    segno = cv2.morphologyEx(segno.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    k[segno] = 2                                                        # gli strappi, piu' scuri; il cuore di piu'
    k[masse(cv2.erode(segno.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0, 6)] = 1
    k[d == 0] = 1
    return k


def mossa(durata=0.95, passi=1200, giri=60):
    """il tappeto di profilo mentre lo si solleva: una catena di nodi (uno ogni 2 px, dal lato in fondo, che resta fermo, a
    quello davanti) col suo peso e la sua rigidita', tirata su per il lembo davanti e lasciata cadere all'indietro. Per ogni
    istante d (quanto viene avanti) e h (quanto e' alta) di ogni nodo"""
    n = P // 2 + 1
    q = np.stack([np.arange(n) * 2.0, np.zeros(n)], 1)
    prima, dt, storia = q.copy(), durata / passi, []
    for k in range(passi + 1):
        t = k / passi
        storia.append(q.copy())
        v = (q - prima) * 0.985
        prima = q.copy()
        a = np.zeros_like(q); a[:, 1] = -PESO
        q = q + v + a * dt * dt
        tieni = t < LASCIA
        if tieni:                                                       # la mano: il lembo su e indietro, ad arco
            u = t / LASCIA
            u = u * u * (3 - 2 * u)
            mano = np.array([P - (P + FINE) * u, ALTO * np.sin(np.pi * u ** 0.9) ** 0.8])
        for _ in range(giri):
            if tieni:
                q[-1] = mano
            q[0] = (0, 0)
            for pari in (0, 1):                                         # i nodi restano a 2 px uno dall'altro
                i = np.arange(pari, n - 1, 2)
                e = q[i + 1] - q[i]
                l = np.hypot(e[:, 0], e[:, 1])[:, None] + 1e-9
                c = e * (0.5 * (l - 2.0) / l)
                q[i] += c; q[i + 1] -= c
            if _ % 20 == 0:                                             # la rigidita': niente pieghe secche
                m = q[1:-1] - (q[:-2] + q[2:]) / 2
                q[1:-1] -= m * RIGIDO; q[:-2] += m * RIGIDO / 2; q[2:] += m * RIGIDO / 2
            q[:, 1] = np.maximum(q[:, 1], 0)
            q[:FERMO, 1] = 0                                            # il lato in fondo resta a terra
            # il lembo ripiegato sta sopra la parte ancora stesa
            giro = int(np.argmax(q[:, 0]))
            if giro < n - 1:
                sotto = np.interp(q[giro:, 0], q[:giro + 1, 0], q[:giro + 1, 1], left=-9, right=-9)
                su = np.where(q[giro:, 0] >= 0, sotto + SPESSO * np.minimum(1, np.arange(n - giro) / 3.0), 0)
                q[giro:, 1] = np.maximum(q[giro:, 1], su)
        terra = q[:, 1] < 0.05                                          # chi tocca il pavimento non scivola
        prima[terra] = q[terra]
    return np.array(storia)


# la mossa: il peso della stoffa, quanto e' rigida, quanto e' spessa; fino a dove va la mano, quanto in alto, quando lascia
PESO, RIGIDO, SPESSO, FINE, ALTO, LASCIA, FERMO = 900.0, 0.12, 3.0, 70, 40, 0.72, 4

ONDA = 1.3
ANTICIPO = 0.055                     # la sponda di sinistra, dove sta Lei, parte prima di quella di destra
OMBRA = 0.42                         # l'ombra per terra: nero, una forza sola


def fotogramma(storia, t, T, R):
    """il tappeto a un istante (0 steso, 1 ripiegato), visto dal gioco: la terra non e' schiacciata e l'altezza sale sullo
    schermo pixel per pixel, quindi ogni punto sta alla riga d - h. Colonna per colonna, a ogni riga la stoffa piu' vicina a
    chi guarda; con un'ombra per terra di una tinta sola"""
    A = np.zeros((SU + P + SOTTO, LATI + L + LATI, 4), np.uint8)
    ombra = np.zeros(A.shape[:2], bool)
    n = storia.shape[1]
    s = np.arange(0, P, 0.25)
    for x in range(L):
        tx = np.clip(t * (1 + ANTICIPO) - ANTICIPO * x / (L - 1), 0, 1)
        q = storia[int(round(tx * (len(storia) - 1)))]
        d, h = np.interp(s / 2.0, np.arange(n), q[:, 0]), np.interp(s / 2.0, np.arange(n), q[:, 1])
        dd, dh = np.gradient(d), np.gradient(h)
        l = np.hypot(dd, dh) + 1e-9
        dd, dh = dd / l, dh / l
        # la piega non e' una riga tirata col righello: un'onda di un pixel, che cresce mentre si ripiega
        riga = np.floor(d - h + 1e-6).astype(int) + SU + int(round(ONDA * min(1, tx * 1.5) * np.sin(x / 19.0 + 0.9)))
        # l'ombra: la luce viene dall'alto, un po' da dietro e da sinistra
        alto = h > 1.2
        if alto.any():
            r = np.floor(d[alto] + 0.35 * h[alto]).astype(int) + SU
            c = LATI + x + np.round(0.22 * h[alto]).astype(int)
            ok = (r >= 0) & (r < A.shape[0]) & (c < A.shape[1])
            ombra[r[ok], c[ok]] = True
        for i in np.argsort(d + h, kind='stable'):                      # chi e' piu' vicino copre gli altri
            y = riga[i]
            if not 0 <= y < A.shape[0]:
                continue
            k = min(P - 1, int(s[i]))
            if dd[i] - dh[i] > 0:                                       # di dritto
                A[y, LATI + x, :3] = T[k, x] if dh[i] < 0.3 else np.minimum(255, T[k, x] * 1.14)
            else:                                                       # di rovescio: scuro dove pende verso chi guarda
                luce = -0.35 * dh[i] - 0.94 * dd[i]
                g = R[k, x] + (-2 if luce < 0.05 else -1 if luce < 0.62 else 0 if luce < 0.955 else 1)
                A[y, LATI + x, :3] = TRAMA[int(np.clip(g, 0, 4))]
            A[y, LATI + x, 3] = 255
    # dove la stoffa gira, in fondo alla piega, spunterebbe un filo del dritto largo un pixel: e' buio, il tono piu' scuro
    if t > 0.5:
        for x in range(L):
            c = np.nonzero(A[:, LATI + x, 3])[0][-4:]
            for y in c[A[c, LATI + x, 1] * 1.6 < A[c, LATI + x, 0]]:
                A[y, LATI + x, :3] = TRAMA[0]
    pieno = A[..., 3] > 0
    # lo spessore della stoffa: un filo d'ombra sotto e a destra di tutta la sagoma
    ombra[1:, 1:] |= pieno[:-1, :-1]
    ombra[1:] |= pieno[:-1]
    A[ombra & ~pieno] = (0, 0, 0, int(255 * OMBRA))
    return A


TEMPI = (0, .06, .12, .18, .24, .30, .36, .42, .49, .56, .63, .71, .82, 1)      # i fotogrammi, nella mossa
RAGNATELA = [(1244, 584), (1237, 618), (1223, 645), (1201, 667), (1177, 684), (1150, 695), (1248, 695), (1248, 584)]


def fai(prove=None):
    """scrive il foglio dei fotogrammi; ritorna 'tappeto' per il json della stanza"""
    storia, T = mossa(), dritto()
    R = rovescio(T)
    F = np.array([fotogramma(storia, t, T, R) for t in TEMPI])
    x0, y0, h, w = X - LATI, Y - SU, F.shape[1], F.shape[2]
    # la ragnatela dell'angolo sta davanti al tappeto: dove passano i suoi fili (sono nella mappa) il tappeto non c'e'
    M = np.asarray(Image.open(os.path.join(ART, 'casa_peluche.png')).convert('RGB')).astype(int)[y0:y0 + h, x0:x0 + w]
    zona = np.zeros((h, w), np.uint8)
    cv2.fillPoly(zona, [np.array(RAGNATELA, np.int32) - (x0, y0)], 1)
    fili = (zona > 0) & (M.max(2) - M.min(2) < 56) & (M @ (0.299, 0.587, 0.114) > 95)
    F[:, fili] = 0
    Image.fromarray(F.transpose(1, 0, 2, 3).reshape(h, -1, 4)).save(os.path.join(ART, FILE))
    if prove:
        S = Image.open(os.path.join(ART, 'casa_peluche.png')).convert('RGBA')
        for nome, k in (('steso', 0), ('a_meta', 6), ('sollevato', -1)):
            v = S.copy(); v.alpha_composite(Image.fromarray(F[k]), (x0, y0))
            v.convert('RGB').crop((960, 480, 1290, 720)).resize((990, 720), 0).save(os.path.join(prove, 'tappeto_%s.png' % nome))
    # 'zona': dove Lei lo puo' usare; 'via': dove non puo' stare mentre si muove (sopra, e dove ricade); 'lato': dove si sposta
    return {'file': FILE, 'n': len(F), 'w': w, 'h': h, 'x': x0, 'y': y0, 'ms': MS,
            'zona': [X - 36, Y - 34, X + L + 24, Y + P + 14], 'via': [X - 8, Y - 78, X + L + 5, Y + P + 3],
            'lato': [X - 15, Y + 20, Y + P - 6]}


if __name__ == '__main__':
    prove_ = sys.argv[1] if len(sys.argv) > 1 else None
    if prove_:
        os.makedirs(prove_, exist_ok=True)
    f_ = os.path.join(ART, 'casa_peluche.json')
    with open(f_) as fh:
        meta = json.load(fh)
    meta['tappeto'] = fai(prove_)
    with open(f_, 'w') as fh:
        json.dump(meta, fh, indent=1, ensure_ascii=False)
    print('tappeto', {k: v for k, v in meta['tappeto'].items()})
