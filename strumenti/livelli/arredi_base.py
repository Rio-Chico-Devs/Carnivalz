"""L'infermeria di Edge III headquarters: la scrivania e le librerie in proporzione coi personaggi (Bru, dicembre
2026: "la scrivania e' sproporzionata rispetto i personaggi e anche le librerie ... la scena e' della misura giusta,
solo scrivania e librerie sono troppo grandi", poi "Rimpiccioliscile tu").

Dalla mappa dell'infermeria di PRIMA: la scrivania con la sedia a 1/2 attorno al piede del suo fronte (il piano al
petto di Lei), le librerie di fondo a 2/3 attorno al loro piede (alte 90 px, piu' basse della porta). Si
rimpiccioliscono togliendo righe e colonne intere, in ogni gruppo quella piu' simile alla vicina: i pixel restano
quelli della mappa, le linee di un pixel, niente sfumature. Dove le librerie non ci sono piu': il muro liscio e, sul
pavimento, il riflesso del muro liscio del disegno, riga per riga (bande piatte). Sotto la scrivania: il pavimento a
pezzetti copiati dalla stessa riga (un PatchMatch che si sposta solo in orizzontale, mai dalle strutture verticali)
e le righe in prospettiva delle piastrelle continuate. I riflessi nuovi: ogni colonna capovolta sotto il piede, R =
S + alfa(d) (O - S) con la dissolvenza alfa(d) misurata sui riflessi del disegno, ai colori del riflesso; le righe
delle piastrelle restano. Le librerie d'angolo e laterali restano: dietro di loro il disegno non mostra le pareti.

/usr/bin/python3 -I strumenti/livelli/arredi_base.py [anteprime]    poi: base.py --passi
"""
import io
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pozze as pz  # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(QUI, '..', '..'))
ART = os.path.join(REPO, 'art', 'livelli')
NOME = 'base_infermeria'
PRIMA = '74f1abe'                  # l'infermeria coi mobili grandi
PAVIMENTO = 198                    # la prima riga di pavimento sotto il muro di fondo
STRISCIA = 345                     # fin qui il pavimento riflette il muro di fondo
MURO = 359                         # una colonna di muro liscio: il suo profilo, riga per riga
# nome, riquadro (x0, y0, x1, y1; x1 e y1 esclusi)
LIBRERIE = [('libreria_sx', (219, 81, 318, 215)), ('libreria_dx', (1026, 81, 1125, 215))]
F_LIBRERIE = 2 / 3
FINE_LIBRERIE = 336                # il loro riflesso arriva alla riga di piastrelle
SCRIVANIA = [(806, 272, 1058, 492), (893, 276, 976, 376)]   # GrabCut: la scrivania con le sue cose; la sedia
F_SCRIVANIA = 1 / 2
FINE_SCRIVANIA = 585               # il suo riflesso finisce prima della riga di piastrelle
FONTE_X = (180, 1165)              # da dove si copia il pavimento
# da dove non si copia: la statua col riflesso, la vetrina, il tavolino della stampante, le librerie d'angolo
NON_FONTE = [(300, 190, 506, 700), (797, 88, 882, 217), (468, 148, 545, 221), (126, 86, 217, 250),
             (1127, 86, 1219, 250)]
# le righe in prospettiva delle piastrelle che passano sotto la scrivania: due punti a occhio, poi si adattano
LINEE = [((832, 265), (837, 630)), ((982, 250), (1004, 600))]
RIGHE = [(258, 264), (335, 342), (416, 422), (500, 506), (583, 590)]   # le righe orizzontali (comprese)
SPECCHIO = 195                     # il piede del muro di fondo: la riga y del pavimento riflette la 2*195+1-y
GUIDA = 0.5                        # quanto conta, nel rammendo della striscia, il muro che vi si riflette
MURO_X = (357, 364)                # colonne di muro liscio: il profilo del muro, riga per riga
RIFLESSO_X = (882, 890)            # il muro liscio fra la vetrina e il poster: il suo riflesso, riga per riga
PAVIMENTO_NUDO = (17, 24, 28)      # sotto il muro di fondo, il pavimento senza riflesso
MONITOR = (825, 300, 842, 330)     # la cima del monitor, che GrabCut perde
ZOCCOLO = (814, 470, 1050, 488)    # lo zoccolo dorato coi piedini e l'ombra fra le gambe, che GrabCut perde


def dal_git(cosa):
    r = subprocess.run(['git', '-C', REPO, 'show', '%s:art/livelli/%s' % (PRIMA, cosa)], capture_output=True,
                       check=True)
    return np.asarray(Image.open(io.BytesIO(r.stdout)).convert('RGB'))


def stringi(m, r):
    return ndimage.binary_erosion(m, np.ones((2 * r + 1, 2 * r + 1), bool), border_value=0)


def gonfia(m, r):
    return ndimage.binary_dilation(m, np.ones((2 * r + 1, 2 * r + 1), bool))


def maschera_scrivania(a):
    bgr = np.ascontiguousarray(a[..., ::-1])
    tot = np.zeros(a.shape[:2], bool)
    for (x0, y0, x1, y1) in SCRIVANIA:
        cv2.setRNGSeed(0)
        g = np.zeros(a.shape[:2], np.uint8)
        bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
        cv2.grabCut(bgr, g, (x0, y0, x1 - x0, y1 - y0), bg, fg, 6, cv2.GC_INIT_WITH_RECT)
        tot |= (g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)
    for (x0, y0, x1, y1) in (MONITOR, ZOCCOLO):
        tot[y0:y1, x0:x1] = True
    tot = ndimage.binary_fill_holes(tot)
    e, n = ndimage.label(tot)
    if n > 1:
        tot = e == 1 + np.argmax(ndimage.sum(tot, e, range(1, n + 1)))
    return tot


def costo_righe(px, mk):
    """quanto si perde a togliere ogni riga: la differenza con la piu' simile delle due vicine (dentro il mobile)"""
    p = px.astype(int)
    d = np.abs(p[1:] - p[:-1]).sum(-1) * (mk[1:] | mk[:-1]) + 765 * (mk[1:] ^ mk[:-1])
    d = d.sum(1).astype(float)
    c = np.full(len(px), np.inf)
    c[1:] = d
    c[:-1] = np.minimum(c[:-1], d)
    return c


def tenute(costo, f, ancora):
    """gli indici che restano: in ogni gruppo di p (allineati all'ancora) ne va via uno, il meno costoso, senza due di
    fila e con i passi piu' regolari possibile (Viterbi)"""
    n = len(costo)
    p = int(round(1 / (1 - f)))
    gruppi = [s for s in range(ancora % p, n - p + 1, p)]
    if not gruppi:
        return np.arange(n)
    med = float(np.median(costo[np.isfinite(costo)])) + 1
    G = len(gruppi)
    tot = np.array([costo[gruppi[0] + j] for j in range(p)])
    da = np.zeros((G, p), int)
    for g in range(1, G):
        nuovo = np.full(p, np.inf)
        for j in range(p):
            for i in range(p):
                gap = (gruppi[g] + j) - (gruppi[g - 1] + i)
                pen = 0.15 * med * abs(gap - p) + (50 * med if gap == 1 else 0)
                v = tot[i] + pen
                if v < nuovo[j]:
                    nuovo[j], da[g, j] = v, i
            nuovo[j] += costo[gruppi[g] + j]
        tot = nuovo
    via = []
    j = int(np.argmin(tot))
    for g in range(G - 1, -1, -1):
        via.append(gruppi[g] + j)
        j = da[g, j]
    return np.array(sorted(set(range(n)) - set(via)))


def riduci(a, mk, f, ancora):
    """il mobile (riquadro della maschera) senza le righe e le colonne che si somigliano: ritorna i pixel, la
    maschera e dove va l'angolo in alto a sinistra perche' l'ancora resti al suo posto"""
    ys, xs = np.nonzero(mk)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    px, m = a[y0:y1, x0:x1], mk[y0:y1, x0:x1]
    ax, ay = ancora
    r = tenute(costo_righe(px, m), f, ay - y0)
    c = tenute(costo_righe(px.transpose(1, 0, 2), m.T), f, ax - x0)
    nuovo, nm = px[np.ix_(r, c)], m[np.ix_(r, c)]
    nax, nay = int((c < ax - x0).sum()), int((r < ay - y0).sum())
    return nuovo, nm, (ax - nax, ay - nay), (y0 + r, x0 + c)


def piede(mk):
    """il centro della riga piu' bassa del mobile"""
    ys, xs = np.nonzero(mk)
    fondo = ys.max()
    riga = xs[ys >= fondo - 2]
    return int(round((riga.min() + riga.max()) / 2)), int(fondo)


def rammenda_righe(img, buco, fonte, contesto, guida=None, lato=7, giri=10, seme=5):
    """PatchMatch che si sposta solo in orizzontale: ogni pixel del buco prende il valore di un pixel vero della sua
    stessa riga, dal pezzetto lato x lato piu' simile che lo copre (mai una media). La guida (H, W, 3), se c'e',
    conta nel confronto: un pezzetto si prende dove la guida e' simile (qui il muro che si riflette)"""
    rng = np.random.default_rng(seme)
    r = lato // 2
    H, W = buco.shape
    I = img.astype(np.float32)
    noto = contesto & ~buco
    dentro = np.zeros((H, W), bool)
    dentro[r:H - r, r:W - r] = True
    ok = fonte & stringi(noto, r) & dentro
    T = gonfia(buco, r) & dentro
    T &= ok.any(1)[:, None]                        # i centri solo nelle righe che hanno fonti
    senza = np.nonzero(buco.any(1) & ~ok.any(1))[0]
    if len(senza):
        raise SystemExit('nessuna fonte nelle righe %s' % senza[:10].tolist())
    ty, tx = np.nonzero(T)
    N = len(ty)
    oy, ox = [v.ravel() for v in np.mgrid[-r:r + 1, -r:r + 1]]
    righe = np.unique(ty)
    cand = {y: np.nonzero(ok[y])[0] for y in righe}
    idx = np.full((H, W), -1, np.int64)
    idx[ty, tx] = np.arange(N)
    peso = (contesto | buco).astype(np.float32)
    py, px = ty[:, None] + oy[None], tx[:, None] + ox[None]
    wt = peso[py, px]
    nel_buco = buco[py, px]

    def a_caso():
        out = np.empty(N, np.int64)
        for y in righe:
            sel = ty == y
            c = cand[y]
            out[sel] = c[rng.integers(0, len(c), sel.sum())]
        return out

    G = None if guida is None else guida.astype(np.float32)

    def distanza(I, sx, sel):
        pt = I[py[sel], px[sel]]
        qx = sx[sel, None] + ox[None]
        ps = I[py[sel], qx]
        d = (wt[sel] * ((pt - ps) ** 2).sum(-1)).sum(-1)
        if G is not None:
            d += GUIDA * (((G[py[sel], px[sel]] - G[py[sel], qx]) ** 2).sum(-1)).sum(-1)
        return d

    def voto(sx, D):
        m = nel_buco
        flat = (py * W + px)[m]
        dd = np.broadcast_to(D[:, None], m.shape)[m] + rng.uniform(0, 1e-3, m.sum())
        sorg = (py * W + sx[:, None] + ox[None])[m]
        o = np.lexsort((dd, flat))
        primo = np.ones(len(o), bool)
        primo[1:] = flat[o][1:] != flat[o][:-1]
        return flat[o][primo], sorg[o][primo]

    sx = a_caso()
    tutti = np.ones(N, bool)
    D = distanza(I, sx, tutti)
    for _ in range(giri):
        def prova(c, sel):
            nonlocal sx, D
            c = np.clip(c, 0, W - 1)
            v = sel & ok[ty, c]
            if not v.any():
                return
            d = np.full(N, np.inf, np.float32)
            d[v] = distanza(I, c, v)
            meglio = d < D
            sx[meglio] = c[meglio]
            D[meglio] = d[meglio]
        for k in (1, 3, 9):
            for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                ny, nx = ty - dy * k, tx - dx * k
                sel = (ny >= 0) & (ny < H) & (nx >= 0) & (nx < W)
                j = np.full(N, -1)
                j[sel] = idx[ny[sel], nx[sel]]
                sel = j >= 0
                c = sx.copy()
                c[sel] = sx[j[sel]] + dx * k
                prova(c, sel)
        R = W / 2
        while R >= 1:
            prova(sx + np.rint(rng.uniform(-1, 1, N) * R).astype(np.int64), tutti)
            R /= 2
        prova(a_caso(), tutti)
        dove, sorg = voto(sx, D)
        I.reshape(-1, 3)[dove] = I.reshape(-1, 3)[sorg]
        D = distanza(I, sx, tutti)
    dove, sorg = voto(sx, D)
    out = img.copy().reshape(-1, 3)
    out[dove] = img.reshape(-1, 3)[sorg]
    return out.reshape(img.shape)


def adatta_linea(a, buco, p0, p1, largo=4):
    """la riga di piastrelle: il pixel piu' scuro vicino alla retta per p0 e p1, riga per riga fuori dal buco;
    ritorna la retta x = q + k y e le righe dove si e' trovata"""
    (x0, y0), (x1, y1) = p0, p1
    k = (x1 - x0) / (y1 - y0)
    q = x0 - k * y0
    L = a.astype(int).sum(-1)
    ys, xs = [], []
    for y in range(PAVIMENTO + 4, 669):
        xc = int(round(q + k * y))
        xx = np.arange(xc - largo, xc + largo + 1)
        if buco[y, xx].any():
            continue
        i = int(np.argmin(L[y, xx]))
        if L[y, xx[i]] < 90:
            ys.append(y)
            xs.append(xx[i])
    k, q = np.polyfit(ys, xs, 1)
    return q, k, ys


def dipingi_linea(out, buco, q, k, visti, mezzo=3):
    """dentro il buco la riga di piastrelle: la sua sezione presa dalla riga vista piu' vicina"""
    fatto = np.zeros(buco.shape, bool)
    visti = np.array(visti)
    for y in np.nonzero(buco.any(1))[0]:
        xc = int(round(q + k * y))
        xx = np.arange(xc - mezzo, xc + mezzo + 1)
        if not buco[y, xx].any():
            continue
        v = visti[np.argmin(np.abs(visti - y))]
        xv = int(round(q + k * v))
        for x in xx:
            if buco[y, x]:
                out[y, x] = out[v, xv + (x - xc)]
                fatto[y, x] = True
    return fatto


def specchio(mk, fine):
    """dove si riflette sul pavimento: ogni colonna capovolta sotto il suo piede, fino alla riga 'fine'; per ogni
    pixel del riflesso la distanza dal piede e il pixel del mobile che riflette"""
    H, W = mk.shape
    r = np.zeros((H, W), bool)
    d = np.zeros((H, W), int)
    sy = np.zeros((H, W), int)
    for x in np.nonzero(mk.any(0))[0]:
        c = np.nonzero(mk[:, x])[0]
        b = c.max()
        for y in c:
            y2 = 2 * b + 1 - y
            if y2 < fine:
                r[y2, x] = True
                d[y2, x] = y2 - b
                sy[y2, x] = y
    return r, d, sy


def profilo(a, x0, x1):
    """il colore piu' frequente di ogni riga fra le colonne x0 e x1"""
    out = np.zeros((a.shape[0], 3), np.uint8)
    for y in range(a.shape[0]):
        v, c = np.unique(a[y, x0:x1], axis=0, return_counts=True)
        out[y] = v[c.argmax()]
    return out


def su_riga(y):
    return any(y0 <= y <= y1 for y0, y1 in RIGHE)


def colonne(mk):
    """per ogni colonna del mobile: la riga piu' alta e il piede"""
    out = {}
    for x in np.nonzero(mk.any(0))[0]:
        c = np.nonzero(mk[:, x])[0]
        out[int(x)] = (int(c.min()), int(c.max()))
    return out


def dissolvenza(a, mks, fine, nudo):
    """quanto riflette il pavimento, misurato sul disegno: R - P = alfa(d) (O - P), alfa(d) = p0 + p1 d, con O il
    pixel del mobile, R quello che lo riflette a distanza d dal piede e P il pavimento senza riflesso (nudo); fuori
    dalle righe delle piastrelle. Ritorna (p0, p1) e la tavolozza del riflesso"""
    Os, Rs, ds, tav = [], [], [], []
    for mk in mks:
        for x, (cima, b) in colonne(mk).items():
            for d in range(1, b - cima + 2):
                yr, yo = b + d, b + 1 - d
                if yr >= fine:
                    break
                if su_riga(yr):
                    continue
                Os.append(a[yo, x]); Rs.append(a[yr, x]); ds.append(d)
    O, R, d = np.array(Os, float), np.array(Rs, float), np.array(ds, float)
    G = O - nudo
    M = np.concatenate([np.stack([G[:, c], d * G[:, c]], 1) for c in range(3)])
    y = np.concatenate([(R - nudo)[:, c] for c in range(3)])
    p = np.linalg.lstsq(M, y, rcond=None)[0]
    v, c = np.unique(np.array(Rs, np.uint8), axis=0, return_counts=True)
    return (float(p[0]), float(p[1])), v[c >= 15]


def rifletti(out, sotto, dove, fine, p, tav):
    """il riflesso del mobile nuovo (dove, gia' disegnato in out): ogni colonna capovolta sotto il suo piede, R = S +
    alfa(d) (O - S) con S il pavimento sotto (sotto: un colore o un'immagine), al colore piu' vicino della tavolozza;
    le righe delle piastrelle restano"""
    t = tav.astype(float)
    for x, (cima, b) in colonne(dove).items():
        for d in range(1, b - cima + 2):
            yr, yo = b + d, b + 1 - d
            if yr >= fine:
                break
            al = max(0.0, p[0] + p[1] * d)
            if su_riga(yr) or al <= 0:
                continue
            S = np.asarray(sotto[yr, x] if np.ndim(sotto) == 3 else sotto, float)
            r = S + al * (out[yo, x].astype(float) - S)
            out[yr, x] = tav[((t - r) ** 2).sum(1).argmin()]


def verticali(a):
    """i pixel di strutture verticali (le righe in prospettiva, i bordi dei riflessi): un salto di colore col vicino
    di sinistra o di destra che si ripete in almeno 5 delle 7 righe attorno; allargati di 2 pixel ai lati"""
    L = a.astype(int).sum(-1)
    g = np.zeros(L.shape, bool)
    g[:, 1:-1] = (np.abs(L[:, 1:-1] - L[:, :-2]) > 15) | (np.abs(L[:, 1:-1] - L[:, 2:]) > 15)
    gg = ndimage.maximum_filter(g, size=(1, 3))
    c = ndimage.uniform_filter(gg.astype(float), size=(7, 1)) * 7
    return ndimage.binary_dilation(g & (c >= 4.5), np.ones((1, 5), bool))


def rimpicciolisci(a, anteprime=None):
    H, W = a.shape[:2]
    righe = np.arange(H)[:, None]
    muro = profilo(a, *MURO_X)
    rifl_muro = profilo(a, *RIFLESSO_X)
    sfondo = a.copy()
    buco = np.zeros((H, W), bool)
    pezzi = []
    # le librerie di fondo: rettangoli col loro riflesso fino alla riga di piastrelle. Dietro: il muro liscio, sotto:
    # il riflesso del muro liscio, riga per riga (bande piatte, come nel disegno)
    for nome, (x0, y0, x1, y1) in LIBRERIE:
        mk = np.zeros((H, W), bool)
        mk[y0:y1, x0:x1] = True
        pezzi.append((nome, mk, F_LIBRERIE, FINE_LIBRERIE))
        for y in range(y0, FINE_LIBRERIE):
            sfondo[y, x0:x1] = muro[y] if y < PAVIMENTO else rifl_muro[y]
        buco[y0:FINE_LIBRERIE, x0:x1] = True
    # la scrivania con la sedia: GrabCut; il buco col suo riflesso e, sotto la striscia, tutto il suo riquadro
    mk = maschera_scrivania(a)
    pezzi.append(('scrivania', mk, F_SCRIVANIA, FINE_SCRIVANIA))
    r, _, _ = specchio(mk, FINE_SCRIVANIA)
    resto = gonfia(mk, 2) | ndimage.binary_dilation(r, np.ones((3, 7), bool))
    ys, xs = np.nonzero(resto)
    resto[STRISCIA:FINE_SCRIVANIA, xs.min():xs.max() + 1] = True
    resto &= (righe < FINE_SCRIVANIA) & ~buco
    buco |= resto
    # le righe in prospettiva delle piastrelle sotto la scrivania, prima del rammendo (cosi' lo guidano)
    linee = []
    for p0, p1 in LINEE:
        q, k, visti = adatta_linea(a, resto, p0, p1)
        fatto = dipingi_linea(sfondo, resto, q, k, visti)
        resto &= ~fatto
        linee.append((q, k))
        print('linea x = %.1f + %.4f y, vista in %d righe, dipinta in %d pixel' % (q, k, len(visti), fatto.sum()))
    # il pavimento: dalla stessa riga, fuori dai mobili, lontano dalle righe in prospettiva e dalle strutture verticali
    fonte = np.zeros((H, W), bool)
    fonte[PAVIMENTO:669, FONTE_X[0]:FONTE_X[1]] = True
    for (x0, y0, x1, y1) in NON_FONTE:
        fonte[y0:y1, x0:x1] = False
    for q, k in linee:
        xc = np.rint(q + k * np.arange(H)).astype(int)
        for y in range(STRISCIA, H):
            fonte[y, max(0, xc[y] - 5):xc[y] + 6] = False
    v = verticali(a)
    v[:STRISCIA] = False
    fonte &= ~v
    fonte &= a.astype(int).sum(-1) < 330            # solo il pavimento scuro e i riflessi, non le basi dei pilastri
    contesto = np.ones((H, W), bool)
    # la guida: nella striscia, il muro (gia' senza le librerie grandi) che vi si riflette
    guida = np.zeros((H, W, 3), np.float32)
    for y in range(PAVIMENTO - 4, STRISCIA):
        ym = 2 * SPECCHIO + 1 - y
        if 0 <= ym < H:
            guida[y] = sfondo[ym]
    sfondo = rammenda_righe(sfondo, resto, fonte, contesto, guida)
    # i mobili piccoli e i loro riflessi, con la dissolvenza misurata sul disegno
    nudo = np.array(PAVIMENTO_NUDO, float)
    out = sfondo.copy()
    scatole = {}
    for nome, mk, f, fine in pezzi:
        px, nm, (ox, oy), _ = riduci(a, mk, f, piede(mk))
        h, w = nm.shape
        dove = np.zeros((H, W), bool)
        dove[oy:oy + h, ox:ox + w] = nm
        out[dove] = px[nm]
        if nome.startswith('libreria'):
            p, tav = dissolvenza(a, [m for n, m, _, _ in pezzi if n.startswith('libreria')], fine, nudo)
            rifletti(out, nudo, dove, fine, p, tav)
        else:
            p, tav = dissolvenza(a, [mk], fine, nudo)
            rifletti(out, sfondo, dove, fine, p, tav)
        scatole[nome] = [int(ox), int(oy), int(ox + w), int(oy + h)]
        print(nome, 'ora', scatole[nome], 'alfa(d) = %.3f %+.5f d' % p, 'tavolozza', len(tav))
    if anteprime:
        os.makedirs(anteprime, exist_ok=True)
        Image.fromarray(sfondo).save(os.path.join(anteprime, 'sfondo.png'))
    return out, scatole


def main():
    anteprime = sys.argv[1] if len(sys.argv) > 1 else None
    a = dal_git(NOME + '.png')
    out, scatole = rimpicciolisci(a, anteprime)
    Image.fromarray(out).save(os.path.join(ART, NOME + '.png'))
    if anteprime:
        Image.fromarray(np.concatenate([a, out], 0)).save(os.path.join(anteprime, 'prima_dopo.png'))


if __name__ == '__main__':
    main()
