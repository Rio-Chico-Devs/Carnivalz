"""La pianura e la salita: le due scene dopo le pozze, ricalcate dai disegni di Bru ("la continuazione dalla parte a
sinistra dell'entrata della palude e la successiva che porta su per la collina").

  pozze -> (a destra) pianura -> (a destra) salita -> (il sentiero in alto a sinistra: la cima, quando c'e' il disegno)

La pianura: a sinistra la palude continua dalle pozze (il bosco, la terra bagnata, l'acqua che si guada), in mezzo il
prato, a destra i terrazzi della collina. La salita: il sentiero di terra che sale coi gradini fra i terrazzi.
Il ricalco e' quello delle pozze (pozze.py): i disegni ridotti per aree a 1280x640 (la stessa scala, 1280/1408), il
prato sui cinque toni del nostro, il resto in una tavolozza dai due disegni, via i pixel soli e le coppie. I disegni
hanno le stesse piante delle pozze negli stessi posti (piante138): sono i nostri pezzi, in piedi negli stessi posti
(Bru: "perche' non hai usato i nostri alberi e arbusti?"); sotto, il disegno della pianta prende il terreno attorno.

  /usr/bin/python3 -I strumenti/livelli/pianura_salita.py PIANURA.jpg SALITA.jpg [anteprime/]

Scrive art/livelli/{pianura,salita}.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json (e _guado.png la
pianura), i pezzi in pezzi/{pianura,salita}/, e apre il bordo destro delle pozze. I disegni non vanno nel repo.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import pozze as pz                # noqa: E402
import pasto_goblin as pg         # noqa: E402

LIV = rr.LIV
W, H = 1280, 640
LUM = pz.LUM
RAMPA = pz.RAMPA
COLORI = 64
ROSA = 2                          # i fiori rosa sui rami delle piante: pochi pixel, hanno colori loro e restano anche soli
P = 'pezzi/piante138/'

# le piante dei disegni (l'angolo in alto a sinistra del nostro pezzo, 1 se specchiato), trovate confrontando i
# nostri pezzi col disegno in scala (anche solo il tronco, per quelle con la chioma fuori dal disegno)
PIANTE = {
    'pianura': [('cespuglio_138_4', 348, 582, 0), ('cespuglio_138_5', 876, 594, 0), ('cespuglio_138_4', 204, 246, 0),
                ('cespuglio_138_8', 374, 193, 0), ('cespuglio_138_6', 1022, 235, 0),
                ('cespuglio_138_5', 856, 188, 0), ('albero_alto_138', 854, -91, 0),
                ('albero_alto_138', 1134, 155, 1), ('albero_alto_138', 1086, -57, 1)],
    'salita': [('albero_alto_138', 16, 403, 0), ('albero_alto_138', 208, 411, 1), ('albero_alto_138', 0, -65, 0),
               ('albero_alto_138', 230, -97, 1), ('albero_alto_138', -42, 195, 0), ('albero_alto_138', 854, -91, 0),
               ('albero_alto_138', 1086, -57, 1), ('albero_alto_138', 1134, 155, 1),
               ('cespuglio_138_4', 348, 582, 0), ('cespuglio_138_5', 876, 594, 0), ('cespuglio_138_4', 204, 246, 0),
               ('cespuglio_138_8', 374, 193, 0), ('cespuglio_138_6', 415, 155, 0), ('cespuglio_138_5', 183, 45, 0),
               ('cespuglio_138_6', 1022, 235, 0), ('cespuglio_138_5', 856, 188, 0)],
}
# la pianura: il bosco della palude in alto a sinistra (sopra questa linea non si va: le radici dei grandi alberi), e
# fin dove la terra bagnata e l'acqua si camminano (a sinistra di PALUDE_X)
BOSCO = [(0, 195), (50, 200), (85, 238), (150, 248), (205, 236), (230, 214), (310, 214), (340, 200), (400, 196),
         (440, 206), (530, 205), (560, 172), (620, 162), (700, 150), (1280, 150)]
PALUDE_X = 680
# la salita: il sentiero, dal prato in basso fino al bordo sinistro in alto
# (tutto dentro si cammina: la terra, i gradini, i bordi scuri; i lati stanno sul prato, lontani dalle pareti)
SENTIERO = [(0, 56), (50, 56), (100, 62), (150, 94), (200, 95), (250, 106), (280, 128), (300, 155), (330, 180),
            (350, 212), (400, 224), (450, 226), (500, 267), (550, 294), (600, 334), (650, 370), (700, 390), (750, 400),
            (800, 410), (850, 426), (880, 443), (880, 490), (850, 491), (800, 501), (750, 501), (700, 491), (650, 459),
            (600, 411), (550, 381), (500, 351), (450, 311), (400, 301), (350, 271), (330, 248), (305, 228), (292, 205),
            (282, 188), (268, 176), (240, 160), (200, 161), (150, 158), (120, 150), (100, 112), (50, 110), (0, 110)]
# sotto le chiome dei due alberi in basso a sinistra continua la parete del terrazzo: li' sotto non si passa
PARETE = [(0, 390), (410, 390), (410, 440), (350, 440), (300, 445), (260, 455), (220, 470), (180, 482), (120, 500),
          (60, 505), (0, 510)]
# i passaggi fra le zone (costruisci.py): le y dove il bordo si apre
POZZE_DESTRA = (250, 640)         # il bordo destro delle pozze, verso la pianura
PIANURA_SINISTRA = (240, 640)
PIANURA_DESTRA = (455, 640)       # sotto il terrazzo piu' basso
SALITA_SINISTRA = (500, 640)      # sotto gli alberi in basso a sinistra


def ricalchi(disegni):
    """le mappe: il prato sulla nostra rampa, il resto i disegni ridotti per aree in una tavolozza sola (pozze.py)"""
    fatti = []
    for disegno in disegni:
        d = Image.open(disegno).convert('RGB')
        DW, DH = d.size
        a = np.asarray(d.filter(ImageFilter.GaussianBlur(pz.SFUMA))).astype(float)
        lum = a @ LUM
        dist = np.sqrt(((a[..., None, :] - RAMPA[None, None]) ** 2).sum(-1)).min(-1)
        verde = (dist < 30) & (a[..., 1] - a[..., 0] > 30) & (lum > 72)
        prato = verde & (pz._vicini(verde.astype(np.uint8), 4).mean(-1) > 0.55)
        soglie = (RAMPA[1:] @ LUM + RAMPA[:-1] @ LUM) / 2
        tono = np.searchsorted(soglie, lum)
        t = pz.moda(np.where(prato, tono, -1), 3)
        tono = np.where(prato & (t >= 0), t, tono)
        ys = ((np.arange(H) + 0.5) * DH / H).astype(int)
        xs = ((np.arange(W) + 0.5) * DW / W).astype(int)
        prato, tono = prato[np.ix_(ys, xs)], tono[np.ix_(ys, xs)]
        b = np.asarray(d.resize((W, H), Image.BOX).filter(ImageFilter.UnsharpMask(1, pz.NITIDO, 1))).astype(float)
        fatti.append((prato, tono, b))
    rng = np.random.default_rng(5)
    campioni = [b[~p][rng.choice((~p).sum(), 40000, replace=False)] for (p, _, b) in fatti]
    tav = pz.kmeans(np.concatenate(campioni), COLORI)
    rosa = lambda b: (b[..., 0] - b[..., 1] > 45) & (b[..., 2] - b[..., 1] > 5)
    tav = np.concatenate([tav, pz.kmeans(np.concatenate([b[rosa(b)] for (_, _, b) in fatti]), ROSA)])
    colori = np.concatenate([RAMPA, tav])
    mappe = []
    for (prato, tono, b) in fatti:
        q0 = pz.vicino(b, tav) + len(RAMPA)
        q0[prato] = tono[prato]
        q = pz.moda(q0, 2, 1)
        fiori = q0 >= len(colori) - ROSA
        q[fiori] = q0[fiori]
        mappe.append((q, prato, b))
    return mappe, colori


def sagoma(n, x, y, sp):
    """dove il nostro pezzo copre la scena, e il suo piede"""
    a = np.asarray(Image.open(os.path.join(LIV, P + n + '.png')).convert('RGBA'))[..., 3] > 0
    with open(os.path.join(LIV, P + n + '.json')) as f:
        px, py = json.load(f)['piede']
    h, w = a.shape
    if sp:
        a, px = a[:, ::-1], w - 1 - px
    m = np.zeros((H, W), bool)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    m[ya:yb, xa:xb] = a[ya - y:yb - y, xa - x:xb - x]
    return m, (x + px, y + py)


def verdi(c):
    """i colori del prato e dell'erba (anche le ombre scure sul prato)"""
    c = c.astype(int)
    return (c[:, 1] - c[:, 0] >= 12) & (c[:, 1] >= c[:, 2]) & (c @ LUM >= 40)


def poligono(punti):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon(punti, fill=1)
    return np.asarray(im) > 0


def sotto(linea):
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = zip(*linea)
    return yy >= np.interp(xx, bx, by)


def scena(nome, q, prato, colori, anteprima):
    # Bru: "perche' non hai usato i nostri alberi e arbusti?": le piante del disegno sono i nostri pezzi (piante138),
    # che stanno in piedi negli stessi posti; sotto, il disegno della pianta va via (anche l'orlo fino a 6 pixel che
    # ha i suoi colori: chiome, tronchi viola, fiori; non il buio, che nella palude e' la terra) e prende il terreno
    c = colori.astype(int)
    albero = ((c[:, 1] - c[:, 0] >= 8) & (c[:, 1] >= c[:, 2])) | ((c[:, 0] > c[:, 1]) & (c[:, 2] >= c[:, 1] - 8))
    albero[:len(RAMPA)] = False
    albero[len(c) - ROSA:] = True
    piante = []
    tolto = np.zeros((H, W), bool)
    for (n, x, y, sp) in PIANTE[nome]:
        m, piede = sagoma(n, x, y, sp)
        via = m.copy()
        for _ in range(6):
            via |= pz.gonfia(via, 1) & albero[q]
        tolto |= via
        w = Image.open(os.path.join(LIV, P + n + '.png')).size[0]
        piante.append((n, sp, m, piede, rr.impronta(n, w, 0), w))
    # il buco: dove si vede (l'orlo fuori dai nostri pezzi) col rammendo delle pozze (pezzetti veri della mappa, dalla
    # palude per la palude, dal resto per il resto: la trama continua; la moda lo faceva piatto, il pixel piu' vicino
    # a righe); sotto i pezzi, che non si vede, il pixel piu' vicino
    from scipy import ndimage
    import rammendo
    sagome = np.zeros((H, W), bool)
    for (_, _, m, _, _, _) in piante:
        sagome |= m
    _, (iy, ix) = ndimage.distance_transform_edt(tolto, return_indices=True)
    vicino = q[iy, ix]
    orlo = tolto & ~pz.stringi(sagome, 2)
    yy, xx = np.mgrid[0:H, 0:W]
    zona = (sotto(BOSCO) & (xx < PALUDE_X)).astype(int) if nome == 'pianura' else np.zeros((H, W), int)
    fuori = ~pz.gonfia(tolto, 4)
    fonti = np.stack([fuori & (zona == z) for z in range(zona.max() + 1)])
    q = rammendo.rammenda(vicino, colori, orlo, ~tolto, zona, fonti, lato=7)
    # le ombre ai piedi (come nelle pozze): sul prato lungo la sua rampa, sul resto un tono piu' scuro
    yy, xx = np.mgrid[0:H, 0:W]
    giu = np.zeros((H, W), int)
    for (n, sp, m, (fx, fy), _, w) in piante:
        rx = max(5.0, 0.32 * w); ry = max(2.5, rx * 0.32)
        if 'albero_alto' in n:
            rx, ry = max(13.0, 0.13 * w), 6.0
        e = ((xx - fx - 3) / rx) ** 2 + ((yy - fy + 1) / ry) ** 2
        giu += np.where(e < 0.55, 2, np.where(e <= 1, 1, 0))
    out = pg.scendi(colori[q].astype(float), giu)
    lum_c = colori @ LUM
    scuro = np.array([int(np.argmin(np.where(lum_c < lum_c[i] - 6, ((colori - colori[i] * 0.78) ** 2).sum(-1), 1e9)))
                      if lum_c[i] > lum_c.min() + 6 else i for i in range(len(colori))])
    fuori = (giu > 0) & (q >= len(RAMPA))
    q2 = q.copy()
    for k in range(2):
        q2 = np.where(fuori & (giu > k), scuro[q2], q2)
    out[fuori] = colori[q2][fuori]
    verde = verdi(colori)[q]
    coperto = np.zeros((H, W), bool)
    for (_, _, m, _, _, _) in piante:
        coperto |= m
    # il terreno: 0 prato (si cammina), 1 sentiero, 2 palude (terra bagnata e acqua), 3 il resto (rocce, pareti...)
    terra = np.full((H, W), 3)
    terra[verde] = 0
    if nome == 'salita':
        terra[poligono(SENTIERO)] = 1
    if nome == 'pianura':
        yy, xx = np.mgrid[0:H, 0:W]
        terra[sotto(BOSCO) & (xx < PALUDE_X) & (terra == 3)] = 2
    # sotto le piante: il terreno attorno
    from scipy import ndimage
    _, (iy, ix) = ndimage.distance_transform_edt(coperto, return_indices=True)
    terra = terra[iy, ix]
    if nome == 'salita':
        terra[coperto & poligono(PARETE)] = 3
    ok = terra < 3
    if nome == 'pianura':
        ok &= sotto(BOSCO)
    # i puntini (sassolini, ciuffi strani) dentro dove si cammina: si camminano
    ok |= ~ok & pz.pezzetti(~ok, 80)
    yy, xx = np.ogrid[:H, :W]
    for (n, _, m, (fx, fy), (rx, ry), _) in piante:
        ok &= ((xx - fx) / rx) ** 2 + ((yy - fy) / ry) ** 2 > 1
    ok[:76] = False
    ok[:, :22] = ok[:, -22:] = False
    if nome == 'pianura':
        ok = pz.apri(ok, 'sinistra', *PIANURA_SINISTRA)
        ok = pz.apri(ok, 'destra', *PIANURA_DESTRA)
    else:
        ok = pz.apri(ok, 'sinistra', *SALITA_SINISTRA)
    ok = pz.principale(ok)
    # i pezzi: i nostri, in piedi; sulla terra scura (la palude) la copia senza le punte chiare delle foglie (pozze.py)
    pezzi = []
    lum = out @ LUM
    for (n, sp, m, (fx, fy), _, _) in piante:
        nf = n + ('_specchio' if sp else '')
        if sp and not os.path.exists(os.path.join(LIV, P + nf + '.png')):
            raise SystemExit('manca ' + nf)
        with open(os.path.join(LIV, P + nf + '.json')) as f:
            px, py = json.load(f)['piede']
        attorno = pz.gonfia(m, 5) & ~pz.gonfia(m, 1) & (np.arange(H)[:, None] > fy - 40)
        scura = attorno.any() and lum[attorno].mean() < 70
        f = pz.scuro(nf)[0] if scura else P + nf + '.png'
        pezzi.append([f, int(fx), int(fy), int(px), int(py)])
    pezzi.sort(key=lambda p: p[2])
    rr._salva(out, os.path.join(LIV, nome + '.png'))
    cammino = np.zeros((H, W, 4), np.uint8)
    cammino[ok] = (255, 255, 255, 255)
    rr._salva(cammino, os.path.join(LIV, nome + '_passi.png'))
    pr = np.zeros((H, W, 4), np.uint8)
    pr[prato & ~coperto] = (255, 255, 255, 255)
    rr._salva(pr, os.path.join(LIV, nome + '_prato.png'))
    guado = None
    if nome == 'pianura':
        c = colori.astype(int)
        teal = (c[:, 2] - c[:, 0] >= 6) & (c[:, 1] - c[:, 2] < 9)
        teal[:len(RAMPA)] = False
        acqua = teal[q] & (terra == 2)
        acqua = pz.stringi(pz.gonfia(acqua, 2), 2)
        acqua = pz.gonfia(pz.stringi(acqua, 1), 1)
        acqua &= ~pz.pezzetti(acqua, 60)
        gu = np.zeros((H, W, 4), np.uint8)
        gu[pz.gonfia(acqua, 2) & ok] = (255, 255, 255, 255)
        rr._salva(gu, os.path.join(LIV, nome + '_guado.png'))
        guado = nome + '_guado.png'
    nota = "Scritto da strumenti/livelli/pianura_salita.py: non toccare a mano."
    with open(os.path.join(LIV, nome + '_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": []}, f)
        f.write('\n')
    with open(os.path.join(LIV, nome + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede "
                                   "nel disegno]. Le nostre piante (piante138) dove il disegno le ha.",
                   "pezzi": pezzi}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if nome == 'pianura':
        pianta = {
            "_nota": "La pianura, ricalcata dal disegno di Bru da strumenti/livelli/pianura_salita.py: a sinistra la "
                     "palude continua dalle pozze (il bosco, la terra bagnata, l'acqua che si guada), in mezzo il "
                     "prato, a destra i terrazzi della collina; di la' la salita.",
            "nome": "La pianura", "partenza": [60, 520], "verso": [1, 0],
            "stanze": [{"nome": "La palude", "rett": [0, 150, PALUDE_X, 420]},
                       {"nome": "Verso la salita", "rett": [1100, 440, 1280, 640]},
                       {"nome": "La pianura", "rett": [0, 0, W, H]}]}
    else:
        pianta = {
            "_nota": "La salita, ricalcata dal disegno di Bru da strumenti/livelli/pianura_salita.py: il sentiero di "
                     "terra sale coi gradini fra i terrazzi della collina, dal prato in basso fino in alto a "
                     "sinistra (di la' la cima, quando c'e' il disegno).",
            "nome": "La salita", "partenza": [60, 590], "verso": [1, 0],
            "stanze": [{"nome": "Il sentiero", "rett": [0, 40, 880, 500]},
                       {"nome": "La salita", "rett": [0, 0, W, H]}]}
    pianta.update({"mappa": nome + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2,
                   "pezzi": nome + "_pezzi.json", "passi": nome + "_passi.png", "prato": nome + "_prato.png",
                   "fiori": nome + "_fiori.json", "limiti": [0, 0, W, H]})
    if guado:
        pianta["guado"] = guado
    with open(os.path.join(LIV, nome + '.json'), 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if anteprima:
        im = Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).convert('RGBA')
        for p_ in pezzi:
            s = Image.open(os.path.join(LIV, p_[0])).convert('RGBA')
            im.paste(s, (p_[1] - p_[3], p_[2] - p_[4]), s)
        im.convert('RGB').save(os.path.join(anteprima, nome + '.png'))
        v = np.asarray(im.convert('RGB')).astype(float)
        v[~ok] = v[~ok] * 0.45 + np.array([200, 0, 0]) * 0.55
        Image.fromarray(v.astype(np.uint8)).save(os.path.join(anteprima, nome + '_passi.png'))
    print('%s: %d pezzi, %d pixel dove si cammina' % (nome, len(pezzi), ok.sum()))
    return ok


def pozze_a_destra():
    """le pozze si aprono a destra, verso la pianura"""
    f = os.path.join(LIV, 'pozze_passi.png')
    a = np.asarray(Image.open(f).convert('RGBA')).copy()
    ok = pz.apri(a[..., 3] > 127, 'destra', *POZZE_DESTRA)
    a[:] = 0
    a[ok] = (255, 255, 255, 255)
    Image.fromarray(a, 'RGBA').save(f)


def main(pianura, salita, anteprima=None):
    if anteprima:
        os.makedirs(anteprima, exist_ok=True)
    mappe, colori = ricalchi([pianura, salita])
    for nome, (q, prato, _) in zip(('pianura', 'salita'), mappe):
        if nome == 'salita':
            continue          # la salita ora e' il disegno nuovo, col sentiero fino alla cima (collina.py)
        scena(nome, q, prato, colori, anteprima)
    pozze_a_destra()


if __name__ == '__main__':
    main(*sys.argv[1:])
