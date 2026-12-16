"""Le pozze: la scena dopo il masso, ricalcata dal disegno di Bru ("l'esatta immagine che vorrei vedere per il
passaggio verso le pozze d'acqua"). In fondo il bosco scuro coi grandi alberi a radici e la pozza che ci entra coi
raggi di luce; a sinistra l'acqua scura fra la terra bagnata; a destra il prato.

Il disegno sta sulla scena con una scala sola, 1280/1408 (1408x704 -> 1280x640): cosi' i suoi alberelli a serpente e i
cespugli sono esattamente i nostri (piante138), che diventano pezzi in piedi negli stessi posti (Lei ci passa dietro).
La mappa e' il disegno a toni piatti: il prato nei cinque toni del nostro (lo stesso del masso), il resto in una
tavolozza presa dal disegno; i puntini isolati vanno via; sotto i pezzi la terra attorno. I pezzi in VIA (Bru: "non
devono esserci") vanno via col loro albero nel disegno: il buco si ricuce col disegno stesso (ricuci, OpenCV).

  /usr/bin/python3 strumenti/livelli/pozze.py DISEGNO.jpg [anteprima.png]

Scrive art/livelli/pozze.png, _pezzi.json, _passi.png, _prato.png, _fiori.json, .json. Il disegno non va nel repo.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import pasto_goblin as pg         # noqa: E402

LIV = rr.LIV
NOME = 'pozze'
W, H = 1280, 640
LUM = np.array([0.299, 0.587, 0.114])
RAMPA = np.asarray(rr.PRATO_RAMPA, float)          # profondo, scuro, medio, base, luce
SFUMA = 0.7                                       # quanto si leva il rumore del disegno (per il prato)
NITIDO = 40                                       # quanto si ridanno i contorni dopo la riduzione (Bru: meno disturbo)
SU = 340                                          # fin qui il rammendo dei pezzi tolti e' a shift-map
PRIMA = (60, 1)                                   # il ricalco della v98 (NITIDO, pulizia): ci si fa il rammendo
COLORI = 64                                       # la tavolozza del resto (terra, acqua, bosco), dal disegno
P = 'pezzi/piante138/'
# le piante del disegno, trovate confrontando i nostri pezzi col disegno in scala (l'angolo in alto a sinistra)
PIANTE = [('albero_alto_138', 16, 403, 1), ('albero_alto_138', -42, 195, 1), ('albero_alto_138', 212, 74, 1),
          ('albero_alto_138', 854, 50, 1), ('albero_alto_138_specchio', 898, 409, 0),
          ('albero_alto_138_specchio', 1078, 405, 0), ('albero_alto_138_specchio', 1134, 155, 1),
          ('albero_alto_138_specchio', 208, 411, 1),
          ('cespuglio_138_4', 348, 582, 1), ('cespuglio_138_4', 204, 246, 1), ('cespuglio_138_5', 876, 594, 0),
          ('cespuglio_138_6', 1022, 235, 1), ('cespuglio_138_5', 856, 188, 1)]
# l'ultimo numero: 1 se la pianta sta sulla terra scura. Le punte chiare delle foglie sull'orlo, che sul prato si
# fondono, li' farebbero un alone: si usa una copia senza (pezzi/pozze/<nome>_scuro.png)
SCURI = 'pezzi/pozze/'


def _vicini(a, r=1):
    """gli spostamenti (2r+1)^2 di un array 2D, col bordo ripetuto"""
    p = np.pad(a, r, mode='edge')
    h, w = a.shape
    return np.stack([p[dy:dy + h, dx:dx + w] for dy in range(2 * r + 1) for dx in range(2 * r + 1)], -1)


def moda(q, quanti=2, volte=2):
    """i pixel con al piu' 'quanti' uguali nel 3x3 (lui compreso) prendono il colore piu' frequente attorno"""
    for _ in range(volte):
        v = _vicini(q)
        conta = (v[..., :, None] == v[..., None, :]).sum(-1)
        meglio = np.take_along_axis(v, conta.argmax(-1)[..., None], -1)[..., 0]
        solo = conta[..., 4] <= quanti
        q = np.where(solo, meglio, q)
    return q


def kmeans(x, k, giri=25, seme=3):
    """k-means++ (i colori rari ma lontani, come i fiori bianchi, hanno il loro posto)"""
    rng = np.random.default_rng(seme)
    c = [x[rng.integers(len(x))]]
    d = ((x - c[0]) ** 2).sum(-1)
    for _ in range(k - 1):
        c.append(x[rng.choice(len(x), p=d / d.sum())])
        d = np.minimum(d, ((x - c[-1]) ** 2).sum(-1))
    c = np.array(c, float)
    for _ in range(giri):
        d = ((x[:, None, :] - c[None]) ** 2).sum(-1)
        e = d.argmin(1)
        for i in range(k):
            if (e == i).any():
                c[i] = x[e == i].mean(0)
    return c


def vicino(a, tav):
    """l'indice del colore della tavolozza piu' vicino, a pezzi per la memoria"""
    out = np.empty(a.shape[:2], int)
    f = a.reshape(-1, 3); o = out.reshape(-1)
    for i in range(0, len(f), 65536):
        o[i:i + 65536] = ((f[i:i + 65536, None, :] - tav[None]) ** 2).sum(-1).argmin(1)
    return out


def scuro(n):
    """la copia di un pezzo senza le punte chiare che escono dall'orlo (sulla terra scura)"""
    a = np.asarray(Image.open(os.path.join(LIV, P + n + '.png')).convert('RGBA')).copy()
    op = a[..., 3] > 0
    p = np.pad(op, 1)
    vuoti = (~p[2:, 1:-1]).astype(int) + ~p[:-2, 1:-1] + ~p[1:-1, 2:] + ~p[1:-1, :-2]
    punte = op & (vuoti >= 2) & (a[..., :3].astype(float) @ LUM > 100)
    a[punte] = 0
    os.makedirs(os.path.join(LIV, SCURI), exist_ok=True)
    Image.fromarray(a, 'RGBA').save(os.path.join(LIV, SCURI + n + '_scuro.png'))
    return SCURI + n + '_scuro.png', int(punte.sum())


def pezzi():
    """(nome, file, x, y del piede, piede nel disegno, impronta), come scene_pianure.impiedi"""
    tutte = []
    for (n, x, y, sc) in PIANTE:
        f = scuro(n)[0] if sc else P + n + '.png'
        with open(os.path.join(LIV, P + n + '.json')) as fj:
            j = json.load(fj)
        piede, (w, h) = tuple(j['piede']), tuple(j['misura'])
        tutte.append((n, f, x + piede[0], y + piede[1], piede, rr.impronta(n, w, h)))
    return tutte


def coperto(tutte):
    """dove i pezzi coprono la mappa"""
    m = np.zeros((H, W), bool)
    for (n, f, fx, fy, piede, _) in tutte:
        a = np.asarray(Image.open(os.path.join(LIV, f)).convert('RGBA'))[..., 3] > 0
        h, w = a.shape
        x0, y0 = fx - piede[0], fy - piede[1]
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        m[ya:yb, xa:xb] |= a[ya - y0:yb - y0, xa - x0:xb - x0]
    return m


def ricalca(disegno, nitido=NITIDO, pulisci=2):
    """la mappa: il prato sulla nostra rampa, il resto il disegno ridotto per aree nella sua tavolozza"""
    d = Image.open(disegno).convert('RGB')
    DW, DH = d.size
    a = np.asarray(d.filter(ImageFilter.GaussianBlur(SFUMA))).astype(float)    # via il rumore del jpeg
    lum = a @ LUM
    # il prato: vicino alla rampa del nostro, verde, sotto il bosco, e intorno quasi tutto prato
    dist = np.sqrt(((a[..., None, :] - RAMPA[None, None]) ** 2).sum(-1)).min(-1)
    verde = (dist < 30) & (a[..., 1] - a[..., 0] > 30) & (lum > 72)
    intorno = _vicini(verde.astype(np.uint8), 4).mean(-1)
    prato = verde & (intorno > 0.55)
    prato[:int(140 * DH / H)] = False
    # i toni del prato: la rampa per luminosita' (le soglie a meta' fra i toni)
    soglie = (RAMPA[1:] @ LUM + RAMPA[:-1] @ LUM) / 2
    tono = np.searchsorted(soglie, lum)
    # il prato a toni puliti (i puntini via), sul disegno, prima di ridurlo
    t = np.where(prato, tono, -1)
    t = moda(t, 3)
    tono = np.where(prato & (t >= 0), t, tono)
    tutte = pezzi()
    cop = coperto(tutte)
    ys = ((np.arange(H) + 0.5) * DH / H).astype(int)
    xs = ((np.arange(W) + 0.5) * DW / W).astype(int)
    prato = prato[np.ix_(ys, xs)]
    tono = tono[np.ix_(ys, xs)]
    # il resto (fuori dai pezzi): il disegno ridotto per aree, cioe' ogni pixel la media dei punti del disegno che
    # copre (niente sfocatura, nessun punto perso), appena piu' netto; poi la tavolozza dal disegno e via solo i pixel
    # rimasti soli. Prima (sfocato, tavolozza sul disegno, moda 3x3) corteccia, muschio, felci e ninfee si impastavano
    a = np.asarray(d.resize((W, H), Image.BOX).filter(ImageFilter.UnsharpMask(1, nitido, 1))).astype(float)
    resto = ~prato & ~cop
    rng = np.random.default_rng(5)
    campione = a[resto][rng.choice(resto.sum(), 60000, replace=False)]
    tav = kmeans(campione, COLORI)
    q = vicino(a, tav) + len(RAMPA)
    q[prato] = tono[prato]
    q = moda(q, pulisci, 1)                         # via i pixel soli (e le coppie: Bru, "riduciamo ancora un po il disturbo")
    colori = np.concatenate([RAMPA, tav])
    return q, colori, prato, tutte, cop, a


def gonfia(m, r=1):
    return _vicini(m.astype(np.uint8), r).max(-1) > 0


def stringi(m, r=1):
    return _vicini(m.astype(np.uint8), r).min(-1) > 0


def pezzetti(m, minimo):
    """i pezzi connessi di m (4-vicini) piu' piccoli di 'minimo' pixel"""
    from collections import deque
    h, w = m.shape
    vis = np.zeros_like(m)
    via = np.zeros_like(m)
    for y0, x0 in zip(*np.nonzero(m)):
        if vis[y0, x0]:
            continue
        q = deque([(y0, x0)]); vis[y0, x0] = True; pezzo = []
        while q:
            y, x = q.popleft(); pezzo.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and m[ny, nx] and not vis[ny, nx]:
                    vis[ny, nx] = True; q.append((ny, nx))
        if len(pezzo) < minimo:
            ys, xs = zip(*pezzo); via[list(ys), list(xs)] = True
    return via


def riempi(q, buco):
    """i pixel nel buco prendono, dall'orlo verso dentro, il colore piu' frequente fra i vicini gia' fatti"""
    q = q.copy(); buco = buco.copy()
    while buco.any():
        v = _vicini(np.where(buco, -1, q))
        noti = v >= 0
        if not (noti.any(-1) & buco).any():
            break
        conta = ((v[..., :, None] == v[..., None, :]) & noti[..., None, :]).sum(-1) * noti
        meglio = np.take_along_axis(v, conta.argmax(-1)[..., None], -1)[..., 0]
        ora = buco & noti.any(-1)
        q[ora] = meglio[ora]; buco[ora] = False
    return q


# il bosco in fondo: sopra questa linea non si va (sotto le radici dei grandi alberi)
BOSCO = [(0, 215), (120, 228), (200, 242), (300, 222), (400, 212), (560, 205), (700, 205), (880, 212), (1000, 222),
         (1080, 240), (1160, 250), (1280, 250)]
ENTRATA = (503, 630)                              # dal masso (la sua strada esce in cima a x 503)
# il passaggio verso la palude: la pozza in fondo fra i due grandi alberi, coi raggi di luce; Lei la guada fino in
# cima (y 100-112), di la' l'ingresso della palude (palude.py). Fuori dalle ninfee
POZZA = [(530, 272), (530, 190), (570, 140), (590, 100), (700, 100), (730, 150), (770, 200), (770, 272)]


ANGOLI = [(-5, -3), (4, -3), (-5, 2), (4, 2), (0, 0)]   # i piedi di Lei (ANGOLI nella pagina)
USCITA = (590, 98, 700, 110)                      # verso la palude (costruisci.py)


def passaggio(ok):
    """se Lei, coi suoi piedi, va dall'entrata del masso all'uscita verso la palude"""
    from collections import deque
    lib = np.ones_like(ok)
    for dx, dy in ANGOLI:
        lib &= np.roll(np.roll(ok, -dy, 0), -dx, 1)
    vis = np.zeros_like(ok); q = deque()
    for x in range(470, 560):
        if lib[H - 12, x]: vis[H - 12, x] = True; q.append((x, H - 12))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < W and 0 <= ny < H and lib[ny, nx] and not vis[ny, nx]:
                vis[ny, nx] = True; q.append((nx, ny))
    a, b, c_, d = USCITA
    return bool(vis[b:d, a:c_].any())


def apri(ok, lato, y0, y1, largo=26):
    """il bordo della mappa si apre fra y0 e y1: dove Lei arriva a largo pixel dal bordo, arriva fino al bordo (verso
    la zona accanto: le pozze a destra verso la pianura, pianura_salita.py)"""
    ok = ok.copy()
    if lato == 'destra':
        ok[y0:y1, W - largo:] = ok[y0:y1, W - largo - 1][:, None]
    else:
        ok[y0:y1, :largo] = ok[y0:y1, largo][:, None]
    return ok


def principale(ok):
    """dove si cammina, solo dove Lei arriva coi piedi dal pezzo piu' grande: niente tasche dove, entrando da un'altra
    zona, resterebbe chiusa (Bru: "tornando indietro spesso si rimane bloccati")"""
    lib = np.ones_like(ok)
    for dx, dy in ANGOLI:
        lib &= np.roll(np.roll(ok, -dy, 0), -dx, 1)
    lib &= ~pezzetti(lib, int(lib.sum() * 0.3) + 1)
    box = np.zeros_like(ok)
    for dx in range(-5, 5):
        box |= np.roll(lib, dx, 1)
    piede = np.zeros_like(ok)
    for dy in range(-3, 3):
        piede |= np.roll(box, dy, 0)
    return ok & piede


def main(disegno, anteprima=None):
    # Bru: via i pezzi in VIA e, sotto, il loro albero nel disegno. Il rammendo si fa sul ricalco della v98 (quello che
    # Bru ha visto: sul ricalco con meno disturbo veniva a blocchi dritti), poi passa, colore per colore, nel ricalco nuovo
    q0, colori0, _, tutte, cop, _ = ricalca(disegno, *PRIMA)
    # Bru (dopo i VIA): "togli i nostri alberi dall'entrata della palude, tutti, stonano troppo": via tutti
    via, tutte = list(tutte), []
    cop = coperto(tutte)
    q0, buco = ricuci(q0, colori0, via, cop)
    q, colori, prato, _, _, a = ricalca(disegno)
    q[buco] = vicino(colori0[q0[buco]][:, None], colori)[:, 0]
    q = np.where(gonfia(buco, 2), moda(q, 2, 1), q)
    prato = np.where(buco, q < len(RAMPA), prato)
    # sotto i pezzi: l'orlo attorno a ognuno (dove il disegno ha ancora un po' del suo albero) prende la terra attorno
    q = riempi(q, gonfia(cop, 2) & ~cop)
    # l'acqua: i colori verde-azzurri scuri sotto il bosco, con le ninfee e le foglioline che ci galleggiano
    c = colori.astype(int)
    teal = (c[:, 2] - c[:, 0] >= 6) & (c[:, 1] - c[:, 2] < 9)
    teal[:len(RAMPA)] = False
    acqua = teal[q]
    acqua = stringi(gonfia(acqua, 2), 2)              # le ninfee e le foglioline dentro
    acqua = gonfia(stringi(acqua, 1), 1)              # via i fili sottili (i bordi scuri della terra)
    acqua &= ~pezzetti(acqua, 60)
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = zip(*BOSCO)
    bosco = yy < np.interp(xx, bx, by)
    # le ombre ai piedi delle piante: sul prato lungo la sua rampa, sul resto un tono piu' scuro della tavolozza
    out = colori[q]
    giu = np.zeros((H, W), int)
    for (n, f, fx, fy, piede, imp) in tutte:
        w = Image.open(os.path.join(LIV, f)).size[0]
        rx = max(5.0, 0.32 * w); ry = max(2.5, rx * 0.32); cx, cy = fx + 3, fy - 1
        if 'albero_alto' in n:
            rx, ry = max(13.0, 0.13 * w), 6.0
        e = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
        giu += np.where(e < 0.55, 2, np.where(e <= 1, 1, 0))
    out = pg.scendi(out, giu)
    lum = colori @ LUM
    scuro = np.array([int(np.argmin(np.where(lum < lum[i] - 6, ((colori - colori[i] * 0.78) ** 2).sum(-1), 1e9)))
                      if lum[i] > lum.min() + 6 else i for i in range(len(colori))])
    fuori = (giu > 0) & (q >= len(RAMPA))
    q2 = q.copy()
    for _ in range(2):
        q2 = np.where(fuori & (giu > _), scuro[q2], q2)
    out[fuori] = colori[q2][fuori]
    rr._salva(out, os.path.join(LIV, NOME + '.png'))
    # dove si cammina: sotto il bosco, fuori dall'acqua e dalle impronte; solo il pezzo che tocca l'entrata
    cammino = pg.passi(tutte, misura=(H, W))
    # Bru: "nell'entrata tutto il pavimento percorribile fino agli alberi solidi": tutto sotto il bosco, l'acqua si guada
    ok = (cammino[..., 3] > 0) & ~bosco
    from PIL import ImageDraw
    pol = Image.new('L', (W, H), 0)
    ImageDraw.Draw(pol).polygon(POZZA, fill=1)
    pol = np.asarray(pol) > 0
    lum_ = colori @ LUM
    # le foglie verdi (verdi davvero: l'acqua chiara, verde-azzurra, faceva finte ninfee e chiudeva la pozza) e i fiori
    vivo = ((c[:, 1] - c[:, 0] >= 20) & (c[:, 1] - c[:, 2] >= 12) & (lum_ >= 55)) | (lum_ >= 150)
    ninfee = pol & stringi(gonfia(vivo[q], 2), 2)
    ninfee &= pezzetti(ninfee, 600)                 # non i raggi di luce, lunghi
    ninfee[:135] = False                            # lassu' solo i raggi
    ninfee &= ~pezzetti(ninfee, 15)
    pozza = pol & acqua & ~gonfia(ninfee, 3)
    ok |= pozza & stringi(pozza | ok, 2)
    buchi = pol & ~ok
    ok |= buchi & pezzetti(buchi, 150)              # i bastoncini nell'acqua: si guadano (Bru: "non riesco a passare")
    ok = apri(ok, 'destra', 250, H)                 # a destra la pianura (pianura_salita.py)
    ok = principale(ok)
    passa = passaggio(ok)
    cammino[:] = 0
    cammino[ok] = (255, 255, 255, 255)
    rr._salva(cammino, os.path.join(LIV, NOME + '_passi.png'))
    gu = np.zeros((H, W, 4), np.uint8)
    gu[gonfia((pol | ~bosco) & acqua & ~pezzetti(acqua, 200), 2)] = (255, 255, 255, 255)   # tutta l'acqua si guada
    rr._salva(gu, os.path.join(LIV, NOME + '_guado.png'))
    pr = np.zeros((H, W, 4), np.uint8)
    pr[prato & ~cop] = (255, 255, 255, 255)
    rr._salva(pr, os.path.join(LIV, NOME + '_prato.png'))
    nota = "Scritto da strumenti/livelli/pozze.py: non toccare a mano."
    with open(os.path.join(LIV, NOME + '_fiori.json'), 'w') as f:
        json.dump({"_nota": nota, "fiori": []}, f)
        f.write('\n')
    with open(os.path.join(LIV, NOME + '_pezzi.json'), 'w') as f:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede "
                                   "nel disegno].",
                   "pezzi": [[t[1], int(t[2]), int(t[3]), int(t[4][0]), int(t[4][1])]
                             for t in sorted(tutte, key=lambda t: t[3])]}, f, indent=1, ensure_ascii=False)
        f.write('\n')
    pianta = {
        "_nota": "Le pozze, ricalcate dal disegno di Bru da strumenti/livelli/pozze.py: dopo il masso; in fondo il "
                 "bosco scuro e la pozza con le ninfee, a sinistra l'acqua fra la terra bagnata, a destra il prato "
                 "(di la' la pianura vuota, poi la salita alla collina).",
        "nome": "Le pozze",
        "mappa": NOME + ".png", "scala": 1, "pixel": 1, "ingrandimento": 2,
        "pezzi": NOME + "_pezzi.json", "passi": NOME + "_passi.png", "prato": NOME + "_prato.png",
        "fiori": NOME + "_fiori.json", "guado": NOME + "_guado.png",
        # salendo nella pozza in fondo Lei rimpicciolisce (da 1 a y0 fino a s1 a y1), l'illusione della prospettiva
        "prospettiva": {"y0": 215, "y1": 100, "s1": 0.5},
        "limiti": [0, 0, W, H], "partenza": [ENTRATA[0], ENTRATA[1]], "verso": [0, -1],
        "stanze": [{"nome": "Dal masso", "rett": [400, 520, 640, 640]},
                   {"nome": "Verso la palude", "rett": [530, 60, 770, 272]},
                   {"nome": "L'acqua fra la terra", "rett": [0, 230, 560, 640]},
                   {"nome": "Verso la pianura", "rett": [1100, 360, 1280, 640]},
                   {"nome": "Le pozze", "rett": [0, 0, W, H]}],
    }
    with open(os.path.join(LIV, NOME + '.json'), 'w') as f:
        json.dump(pianta, f, indent=1, ensure_ascii=False)
        f.write('\n')
    if anteprima:
        im = Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).convert('RGBA')
        for t in sorted(tutte, key=lambda t: t[3]):
            p_ = Image.open(os.path.join(LIV, t[1])).convert('RGBA')
            im.paste(p_, (int(t[2] - t[4][0]), int(t[3] - t[4][1])), p_)
        im.convert('RGB').save(anteprima)
    print('%s: %dx%d, %d pezzi, %d pixel dove si cammina; tolti %d pezzi, rifatti %d pixel; verso la palude: %s'
          % (NOME, W, H, len(tutte), ok.sum(), len(via), buco.sum(), 'si passa' if passa else 'CHIUSO'))


# Bru: "togli l'albero e l'arbusto che sono dentro le pozze dell'entrata che stonano": in basso, vicino all'entrata
# dal masso (i piedi nel mondo)
VIA = [('albero_alto_138_specchio', 300, 636), ('cespuglio_138_4', 380, 626),
       # Bru, cerchiati in giallo: "non devono esserci"
       ('albero_alto_138', 62, 420), ('albero_alto_138', 316, 299), ('cespuglio_138_4', 236, 290)]


def _cv2():
    try:
        import cv2
    except ImportError:
        sys.exit("serve OpenCV con xphoto: /usr/bin/python3 -m pip install --break-system-packages --no-deps "
                 "opencv-contrib-python-headless")
    return cv2


def ondula(q, m, ampio=4, passo=24, seme=11):
    """dentro m ogni pixel preso un po' piu' in la', di uno spostamento liscio (una griglia di numeri a caso,
    ingrandita morbida) che va a zero verso il bordo di m: le rive dritte diventano storte, senza rumore"""
    rng = np.random.default_rng(seme)
    gy, gx = H // passo + 2, W // passo + 2

    def campo():
        g = Image.fromarray(rng.uniform(-1, 1, (gy, gx)).astype(np.float32))
        return np.asarray(g.resize((gx * passo, gy * passo), Image.BICUBIC))[:H, :W]
    dentro, cur = np.zeros((H, W)), m.copy()
    for _ in range(8):
        cur = stringi(cur, 1); dentro += cur
    f = dentro / 8 * ampio
    yy, xx = np.mgrid[0:H, 0:W]
    sy = np.clip(yy + np.rint(campo() * f).astype(int), 0, H - 1)
    sx = np.clip(xx + np.rint(campo() * f).astype(int), 0, W - 1)
    out = q.copy()
    out[m] = q[sy[m], sx[m]]
    return out


def ricuci(q, colori, via, cop):
    """il buco dei pezzi tolti riempito col disegno stesso. Il bosco (sopra la linea del bosco) a pezzi interi copiati
    da altrove nel bosco e cuciti dove si somigliano (lo shift-map di OpenCV: i tronchi restano interi); poi il resto
    col rammendo (rammendo.py): la terra e l'acqua da sotto il bosco (con le sue radici), fuori dal prato e senza le
    cose chiare (il sasso bianco: verrebbe doppio); dove il pezzo stava sul prato, dal prato li' vicino. Mai da sotto i
    pezzi (li' c'e' il ricalco dei nostri alberi) ne' dalla pozza in fondo (le ninfee, i raggi). I pixel restano quelli
    della tavolozza: torna l'indice, e il buco"""
    import rammendo
    cv2 = _cv2()
    img = np.clip(np.rint(colori[q]), 0, 255).astype(np.uint8)
    yy, xx = np.mgrid[0:H, 0:W]
    bx, by = zip(*BOSCO)
    linea = np.interp(xx, bx, by)
    prato = q < len(RAMPA)
    sotto = gonfia(cop, 3)
    buco = np.zeros((H, W), bool)
    erba = np.zeros((H, W), bool)
    for t in via:
        b = gonfia(coperto([t]), 3)
        buco |= b
        anello = gonfia(b, 6) & ~b & ~sotto
        if prato[anello].mean() > 0.5:
            erba |= b
    noto = ~buco & ~sotto
    noto[:250, 530:770] = False
    alto = buco & (yy < linea - 20)
    erba &= ~alto
    c = colori[q]
    chiaro = ((c @ LUM) >= 140) & (c.max(-1) - c.min(-1) < 40)  # il sasso bianco (non i riflessi dell'acqua)
    chiaro = gonfia(chiaro & ~pezzetti(chiaro, 15), 4)
    # nella terra niente pezzetti che toccano il prato (porterebbero macchie d'erba) ne' cespugli verdi (doppi)
    vivo = (c[..., 1] - c[..., 0] >= 30) & ((c @ LUM) >= 75)
    vivo = gonfia(vivo & ~pezzetti(vivo, 20), 3)
    terra_ok = (yy >= linea - 20) & ~gonfia(prato, 4) & ~chiaro & ~vivo
    # il bosco e la terra appena sotto (fino a SU): insieme, shift-map dal bosco e dalla terra (cuciture storte, non la
    # riga dritta fra bosco e terra; i tronchi restano interi)
    su = buco & ~erba & (yy < SU)
    r = SU + 40
    a = np.ascontiguousarray(img[:r, :, ::-1])
    d = np.zeros_like(a)
    fonte = noto & ((yy < linea - 20) | terra_ok)
    cv2.xphoto.inpaint(a, (fonte[:r] * 255).astype(np.uint8), d, cv2.xphoto.INPAINT_SHIFTMAP)
    pal = np.clip(np.rint(colori), 0, 255).astype(np.int64)
    chiave = lambda c: (c[..., 0].astype(np.int64) << 16) | (c[..., 1].astype(np.int64) << 8) | c[..., 2]
    indice = {}
    for i, k in enumerate(chiave(pal).tolist()):
        indice.setdefault(k, i)
    q = q.copy()
    m = su[:r]
    q[:r][m] = [indice.get(k, -1) for k in chiave(d[..., ::-1][m]).tolist()]
    q = riempi(q, q < 0)                            # i pochi pixel che nessuno spostamento raggiunge: dai vicini
    # il resto (il prato e la terra piu' giu'): il rammendo, per zone (0 bosco, 1 terra e acqua, 2 prato)
    vicino = np.zeros((H, W), bool)
    if erba.any():
        ys, xs = np.nonzero(erba)
        vicino[max(0, ys.min() - 160):ys.max() + 160, max(0, xs.min() - 160):xs.max() + 160] = True
    zona = np.where(yy < linea - 20, 0, np.where(prato, 2, 1))
    zona[buco & ~alto] = 1
    zona[erba] = 2
    # i tronchi col muschio, nella terra, non si copiano (venivano tre volte uguali)
    muschio = (c[..., 1] - c[..., 2] >= 30) & ((c @ LUM) >= 70) & ~prato
    muschio = gonfia(muschio & ~pezzetti(muschio, 20), 5)
    fonti = np.stack([noto & (yy < linea) & ~vivo, noto & terra_ok & ~muschio, noto & prato & vicino])
    contesto = ~sotto
    contesto[:250, 530:770] = False
    q = rammendo.rammenda(q, colori, buco & ~su, contesto, zona, fonti, lato=9)
    # la terra e l'acqua rammendate, e 6 pixel attorno (le rive dritte stavano sull'orlo del buco): rese storte
    giu_ = gonfia(buco & ~su & ~erba, 6) & (yy >= SU)
    q = np.where(giu_, moda(ondula(q, giu_), 2, 1), q)
    return q, buco


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
