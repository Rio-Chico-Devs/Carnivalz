"""La grande casa: in fondo al corridoio della vecchia, dove e' crollato tutto (31 dicembre 2026; Bru: "dal corridoio della
stanza della vecchia si arriva in una zona dove tutto e' crollato, sarebbe la parte superiore del dead end del piano terra ...
esci in uno spazietto dove vedi solo nero e il corridoio e' crollato").

    /usr/bin/python3 -I strumenti/livelli/casa_crollo.py [cartella_prove]      (3 s; prima casa_macerie_pezzi.py)

Il corridoio di Bru (casa_corridoio_alto.png specchiato: parete, cornici, bordi) arriva da destra alle stesse righe della mappa
di casa_corridoio_vecchia e si apre dove prima girava in giu'; poi si spezza: la parete coi mattoni del ballatoio sotto la carta
strappata, il parquet a denti di assi, sotto il taglio lo spessore e i travetti, e di la' solo il nero. Pietre e travi sono
quelle del corridoio crollato di sotto. Poi casa_stanze.py (le uscite) e notte.py --zona casa_crollo."""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_corridoi_sopra as co  # noqa: E402
import casa_interni as ci         # noqa: E402
import casa_scale as cs           # noqa: E402

ZONA = 'casa_crollo'
W, H, TERRA, C = 1344, 756, 487, 36
ANGOLO = 1080                                    # dove il corridoio si apre: a sinistra il pavimento continua in giu'
SANE, ROTTE = (0, 1, 2, 4, 5, 8, 14, 15), (3, 6, 7, 9, 11, 12, 13)
NERO = np.array(cs.NERO)
MACERIE = co.MACERIE
# il pezzo, il piede, l'ostacolo per terra (largo, fondo)
ARREDO = [('mucchio_1', 902, 566, (84, 34)), ('sasso_3', 968, 520, (26, 10)), ('mucchio_2', 1012, 636, (62, 20)),
          ('sasso_1', 948, 610, (16, 8)), ('sasso_5', 1110, 508, (16, 8)), ('sasso_4', 1052, 574, None), ('sasso_2', 868, 612, (20, 8)),
          ('trave_2', 1000, 562, None), ('trave_3', 1160, 548, None)]
# le travi rimaste a cavallo del taglio: nella mappa, si spengono verso il buio
TRAVI = [('trave_lunga', 842, 676), ('trave_1', 800, 548), ('trave_4', 1046, 680)]


def denti(n, passo, base, scarto, rng):
    """il profilo di un taglio nel legno: strisce larghe 'passo' (un'asse), ognuna rotta a una misura sua e a punta"""
    out, i = np.zeros(n), 0
    prima = 0.0
    while i < n:
        k = int(rng.integers(*passo))
        d = rng.uniform(-scarto, scarto)
        if abs(d - prima) < scarto * 0.4:
            d = -d
        prima = d
        punta = rng.uniform(0.2, 0.8) * k
        for j in range(i, min(n, i + k)):
            out[j] = base[j] + d + abs(j - i - punta) * rng.uniform(1.0, 1.5)
        i += k
    return out


def curva(punti, a, b):
    return np.interp(np.arange(a, b), [p[0] for p in punti], [p[1] for p in punti])


def pavimento(el, K, rng):
    """(la maschera di quello che resta, l'immagine del parquet)"""
    strip = np.asarray(Image.open(os.path.join(cs.ART, el['parquet']['file'])).convert('RGB'))
    bersaglio = cs.lum(K[TERRA:TERRA + 72, 508:796]).mean()
    giusto = bersaglio / np.mean([cs.lum(strip[:, k * C:k * C + C]).mean() for k in SANE])
    P = np.zeros((H, W, 3), np.uint8)
    sx = np.full(H, float(W)); giu = np.full(W, -1.0)
    sx[TERRA:690] = denti(690 - TERRA, (4, 8), curva([(TERRA, 806), (520, 792), (560, 806), (600, 800), (636, 832), (668, 880), (690, 940)],
                                                    TERRA, 690), 11, rng)
    giu[770:ANGOLO] = denti(ANGOLO - 770, (4, 8), curva([(770, 600), (850, 636), (905, 662), (960, 640), (1004, 668), (1046, 648),
                                                         (ANGOLO, 664)], 770, ANGOLO), 8, rng)
    giu[ANGOLO:] = TERRA + 72
    yy, xx = np.mgrid[0:H, 0:W]
    F = (yy >= TERRA) & (xx >= sx[:, None]) & (yy <= giu[None, :])
    # i pezzi staccati dal resto (la punta di un'asse sola) via
    import cv2
    n, lb = cv2.connectedComponents(F.astype(np.uint8), connectivity=4)
    F = lb == lb[TERRA + 30, W - 20]
    prima = -1
    vicino = cv2.distanceTransform(F.astype(np.uint8), cv2.DIST_L2, 5)
    for y in range(TERRA, 690, C):
        for x in range(16 - C, W, C):
            a = max(0, x)
            q = vicino[y:y + C, a:x + C]
            if q.size == 0 or q.max() == 0:
                continue
            rischio = 0.75 if q.max() < 40 and x < ANGOLO - 20 else 0.28 if x < ANGOLO else 0.10
            scelta = ROTTE if rng.random() < rischio else SANE
            k = int(rng.choice([k for k in scelta if k != prima])); prima = k
            t = strip[:, k * C:k * C + C][:, ::-1 if rng.random() < 0.5 else 1]
            t = np.clip(t[:, a - x:] * giusto, 0, 255).astype(np.uint8)
            P[y:y + C, a:x + C] = t[:, :min(x + C, W) - a]
    return F, P


def spessore(M, F, rng):
    """sotto il taglio: le teste delle assi, i travetti che spuntano, e il buio"""
    import cv2
    sotto = np.zeros((H, W), bool)
    xs = np.nonzero(F[:, :ANGOLO].any(0))[0]
    fine = {x: np.nonzero(F[:, x])[0].max() for x in xs}
    travetti = [x for x in range(xs.min() + 26, ANGOLO - 14, 46)]
    for x0 in travetti:                                                # prima i travetti, dietro lo spessore
        y0 = min(fine.get(x, 0) for x in range(x0, x0 + 9))
        lungo = int(rng.integers(15, 26))
        for i in range(9):
            y1 = y0 + lungo + int(abs(i - rng.uniform(2, 6)) * -1.2)
            c = (92, 62, 40) if i == 0 else (40, 26, 17) if i == 8 else (66, 43, 28) if i % 4 else (55, 36, 23)
            for y in range(y0, y1):
                if not F[y, x0 + i]:
                    k = 1 - 0.55 * max(0, y - y0 - 8) / 20.0
                    M[y, x0 + i] = np.array(c) * k; sotto[y, x0 + i] = True
    for x in xs:
        y = fine[x]
        for d, c in ((1, (32, 20, 13)), (2, (84, 56, 36)), (3, (72, 47, 30)), (4, (72, 47, 30)), (5, (58, 37, 24)), (6, (32, 20, 13))):
            M[y + d, x] = c; sotto[y + d, x] = True
    # la punta delle assi rotte a sinistra: il legno chiaro appena spezzato
    chiaro = F & ~np.roll(F, 1, 1) & (np.arange(W)[None] < 1000)
    M[chiaro] = np.clip(M[chiaro] * 1.25 + 22, 0, 176)
    return sotto


def parete(M, K, B, rng):
    """la carta, la boiserie e le cornici che continuano dal corridoio e si strappano; sotto i mattoni, a gradini"""
    x = np.arange(W)
    muro = np.zeros((H, W, 3), np.uint8)
    muro[326:TERRA] = K[326:TERRA][:, 269 + (x - W) % 269]
    q = B[143:239, 36:168]                                              # dodici corsi di mattoni, 8 righe l'uno
    q = np.concatenate([q, q[:, ::-1]], 0)
    q = np.concatenate([q, q[::-1][:, ::-1]], 1)
    cima = 342
    corsi = range(cima, TERRA, 8)
    orlo = np.zeros(H, int)
    for i, y in enumerate(corsi):
        t = (y - cima) / float(TERRA - cima)
        base = 900 - 96 * t ** 0.8 + (12 if i % 2 else 0) + (18 if i in (4, 5, 11) else 0) - (10 if i in (8, 9) else 0)
        orlo[y:y + 8] = int(round(base / 4.0)) * 4
    mattone = np.zeros((H, W, 3), np.uint8)
    for y in range(cima, TERRA):
        mattone[y] = q[(y - cima) % len(q)][(x - 760) % q.shape[1]]
    visto = np.zeros((H, W), bool)
    # la carta strappata
    p, strappo = 0.0, np.zeros(H, int)                                  # una linea sola, che non segue i gradini dei mattoni
    for y in range(326, TERRA):
        t = max(0, y - cima) / float(TERRA - cima)
        if y % 3 == 0:
            p = np.clip(p + rng.uniform(-3.2, 3.2), -11, 11)
        strappo[y] = max(orlo[max(y, cima)] + 5, int(936 - 92 * t ** 0.8 + 7 * np.sin(y / 9.0) + p))
    for y in range(cima, TERRA):
        a, b = orlo[y], strappo[y]
        M[y, a:b] = mattone[y, a:b]; visto[y, a:] = True
        M[y, b:] = muro[y, b:]
        if (y - cima) % 8 == 7:                                        # sotto ogni mattone sporgente la sua ombra
            s = orlo[min(TERRA - 1, y + 1)]
            if s > a:
                M[y, a:s] = (52, 48, 42)
        M[y, a] = (58, 54, 46)
    # l'intonaco fra carta e mattoni: una fascia chiara, l'ombra del foglio
    larga = 5.0
    for y in range(cima, 440):
        larga = np.clip(larga + rng.uniform(-1.2, 1.2), 3, 9) if y % 3 == 0 else larga
        b = strappo[y]; n = int(larga)
        M[y, b - n:b] = (150, 141, 118); M[y, b - n] = (112, 104, 86); M[y, b - 1] = (176, 166, 140)
        M[y, b] = (M[y, b] * 0.5).astype(np.uint8)
    # la boiserie: le assi rotte a denti
    d = denti(TERRA - 436, (4, 8), curva([(436, 0), (TERRA, 0)], 436, TERRA), 9, rng)
    for y in range(436, TERRA):
        b = int(orlo[y] + 20 + d[y - 436])
        M[y, orlo[y]:b] = mattone[y, orlo[y]:b]
        M[y, b:] = muro[y, b:]
        M[y, orlo[y]] = (58, 54, 46)
        M[y, b:b + 2] = np.clip(muro[y, b:b + 2] * 1.35 + 12, 0, 255)
        M[y, b - 1] = (30, 22, 17)
    # la cornice in cima: la trave spezzata
    d = denti(TERRA, (3, 6), np.full(TERRA, orlo[cima] + 26.0), 9, rng)
    for y in range(326, cima + 1):
        b = int(d[y])
        M[y, b:] = muro[y, b:]; visto[y, b:] = True
        M[y, b] = np.clip(muro[y, b] * 1.4 + 14, 0, 255)
    return visto


def componi(K, B, el):
    rng = np.random.default_rng(58)
    M = np.zeros((H, W, 3), np.uint8); M[:] = cs.NERO
    parete(M, K, B, rng)
    F, P = pavimento(el, K, rng)
    M[F] = P[F]
    M[560:576, ANGOLO:] = K[560:576, 268:268 + W - ANGOLO]             # il bordo davanti e l'angolo
    fine = 662
    M[576:fine, ANGOLO:ANGOLO + 17] = K[576:fine, 268:285]
    for i, x in enumerate(range(ANGOLO, ANGOLO + 17)):                 # il bordo che scendeva, spezzato
        y = fine - int(3 + abs(i - 6) * 0.9 + (i % 5) * 1.6)
        M[y:fine, x] = cs.NERO
        M[y - 1, x] = (30, 20, 14)
    spessore(M, F, rng)
    # l'ombra della parete sul pavimento
    for y0, y1, v in ((TERRA, TERRA + 3, 0.55), (TERRA + 3, TERRA + 7, 0.8)):
        q = F[y0:y1]
        M[y0:y1][q] = (M[y0:y1][q] * v).astype(np.uint8)
    return M, F


def main():
    import cv2
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    with open(os.path.join(cs.ART, ci.CART, 'elementi.json')) as f:
        el = json.load(f)['elementi']
    K = cs.leggi('casa_corridoio_alto')[:, ::-1]
    M, F = componi(K, cs.leggi('casa_ballatoio'), el)
    for nome, x, y in TRAVI:
        a = np.asarray(Image.open(os.path.join(cs.ART, MACERIE + nome + '.png')).convert('RGBA'))
        h, w = a.shape[:2]
        for j in range(h):
            for i in range(w):
                Y, X = y - h + 1 + j, x - w // 2 + i
                if a[j, i, 3]:
                    k = 1.0 if F[Y, X] else 0.86 if j < h * 0.72 else 0.62
                    M[Y, X] = a[j, i, :3] * k
    chiusi, scuro, pezzi = [], np.zeros((H, W), bool), []
    for nome, x, y, osta in ARREDO:
        a = np.asarray(Image.open(os.path.join(cs.ART, MACERIE + nome + '.png')).convert('RGBA'))
        pezzi.append([MACERIE + nome + '.png', x, y, a.shape[1] // 2, a.shape[0] - 1])
        q = a[-9:, :, 3] > 127
        for d in (1, 2, 3):
            ys, xs = np.nonzero(q)
            scuro[ys + y - 8 + (d + 1) // 2, xs + x - a.shape[1] // 2 + d] = True
        if osta:
            chiusi.append(cs.rett(x - osta[0] // 2, y - osta[1], x + osta[0] // 2, y + 3))
    scuro &= F
    M[scuro] = (M[scuro] * 0.55).astype(np.uint8)
    M = cs.salva(M, ZONA)
    # si cammina a 16 px dal taglio
    dentro = cv2.erode((F | (np.mgrid[0:H, 0:W][0] < TERRA) & (np.arange(W)[None] > 790)).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    lontano = cv2.distanceTransform(np.pad(dentro, 1, constant_values=1)[1:-1, 1:-1], cv2.DIST_L2, 5) > 15
    lontano[TERRA:TERRA + 72, ANGOLO - 6:] = True
    ok = F & lontano & (np.mgrid[0:H, 0:W][0] >= TERRA + 9)
    ok[555:, ANGOLO:] = False
    ok = cv2.morphologyEx(ok.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    bordi, _ = cv2.findContours(ok, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    piano = max(bordi, key=cv2.contourArea)[:, 0].tolist()
    cs.STANZE[ZONA] = {'nome': 'Il corridoio crollato', 'dx': 0, 'ringhiere': {}, 'pezzi': {}, 'cose': {}, 'rampe': [], 'finestre': [],
                       'pavimento': [piano, cs.rett(1180, 496, W, 555)], 'chiusi_passi': chiusi, 'altri': pezzi, 'partenza': (1290, 526),
                       'verso': (-1, 0), 'interno': {'muro': TERRA, 'chiaro': 1.75}, 'uscite': USCITE}
    cs.scrivi(ZONA, M, {}, prove)
    if prove:
        s = Image.fromarray(M).convert('RGBA')
        for f, x, y, px, py in sorted(pezzi, key=lambda p: p[2]):
            s.alpha_composite(Image.open(os.path.join(cs.ART, f)).convert('RGBA'), (x - px, y - py))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        s.alpha_composite(lei.crop((0, 0, 40, 74)), (1060, 470))
        s.convert('RGB').save(os.path.join(prove, ZONA + '.png'))


USCITE = {'destra': {'rett': [1328, 496, 1344, 555], 'entrata': [1316, None], 'verso': [-1, 0]}}

if __name__ == '__main__':
    main()
