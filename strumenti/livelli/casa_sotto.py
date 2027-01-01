"""Sotto la grande casa (1 gennaio 2027): quello che le stanze sotto la botola hanno in comune. La scala (casa_discesa.py), la stanza
di studio (casa_studio.py), il cammino a chiocciola (casa_tunnel.py) e la stanza del boss (casa_altare.py) sono pezzi di casa
ricuciti col filo rosso, come la bambola. Qui: i pezzi, le cuciture, le toppe, la passatoia, e come si scrive una stanza."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import deforma as df              # noqa: E402

ART = ci.ART
NERO = (0, 2, 3)
LUCE = np.array([.3, .59, .11])


def pezzo(nome):
    """un pezzo per nome: della casa, 'cucito:<ritratto>' o un percorso"""
    if nome.startswith('cucito:'):
        f = 'pezzi/casa/sotto/ritratto_%s_cucito.png' % nome[7:]
    elif '/' in nome:
        f = nome if nome.endswith('.png') else nome + '.png'
    else:
        f = ci.CART + nome + '.png'
    return np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))


def corsia(el, lunga):
    """la passatoia in lungo: la parte di mezzo del pezzo, dritta e capovolta"""
    p = ci._carica(el, 'passatoia')
    m = p[16:-16]
    fondo = np.median(m[:, 20:50][m[:, 20:50, 3] > 127][:, :3], 0).astype(np.uint8)
    q = np.where(m[..., 3:] > 127, m[..., :3], fondo)
    t = np.concatenate([q, q[::-1]])
    return t[np.arange(lunga) % t.shape[0]]


def filo_per_terra(M, P, dove):
    """il filo rosso sfilato, molle per terra: un pixel, e sotto la sua ombra; P i punti (x, y) in ordine"""
    H, W = dove.shape
    q = np.round(P).astype(int)
    giro = []
    for a, b in zip(q[:-1], q[1:]):
        x, y = df._linea(a[0], a[1], b[0], b[1])
        giro += list(zip(x[:-1], y[:-1]))
    giro = [(x, y) for x, y in giro if 1 <= x < W - 1 and 1 <= y < H - 2 and dove[y, x] and dove[y + 1, x]]
    for x, y in giro:
        M[y + 1, x] = (M[y + 1, x] * 0.5).astype(np.uint8)
    for i, (x, y) in enumerate(giro):
        M[y, x] = df.FILO['chiaro'] if i % 5 else df.FILO['medio']


def cucitura_dritta(T, x, y0, y1, rng):
    """due teli uniti: il taglio scuro e i punti a cavallo, uno ogni dieci pixel"""
    T[y0:y1, x - 1:x + 1] = (18, 10, 14)
    for y in range(y0 + 4, y1 - 3, 10):
        a, b = int(rng.integers(4, 7)), int(rng.integers(4, 7))
        df.punto(T, (x - a, y + int(rng.integers(-1, 2))), (x + b, y + int(rng.integers(-1, 2))))


def _tessuto(el, che, rng):
    """un quadrato di pavimento o di tappeto, da tagliare storto"""
    if che == 'tappeto':
        t = pezzo('tappeto_vecchia')[30:110, 40:250, :3]
        return np.tile(np.concatenate([np.concatenate([t, t[:, ::-1]], 1), np.concatenate([t[::-1], t[::-1, ::-1]], 1)]), (2, 1, 1))
    lato, passo, quanti = (36, 36, [0, 1, 2, 4, 5, 8, 14, 15]) if che == 'parquet' else (38, el['lastre']['passo'], list(range(14)))
    s = np.asarray(Image.open(os.path.join(ART, ci.CART, che + '.png')).convert('RGB'))
    M = np.zeros((9 * passo, 9 * passo, 3), np.uint8); M[:] = (70, 62, 56)
    for j in range(9):
        for i in range(9):
            k = quanti[int(rng.integers(len(quanti)))]
            M[j * passo:j * passo + lato, i * passo:i * passo + lato] = s[:, k * lato:(k + 1) * lato]
    return M


def toppe(M, el, elenco, pav, rng):
    """pezzi di altri pavimenti cuciti sopra: il taglio scuro attorno e i punti rossi a cavallo del bordo"""
    H, W = M.shape[:2]
    for (cx, cy), r, n, che, giro in elenco:
        T = _tessuto(el, che, rng)
        K = df.ingrandisci(T)
        a = np.sort(np.arange(n) * 2 * np.pi / n + rng.uniform(-0.28, 0.28, n))
        R = r * rng.uniform(0.82, 1.18, n)
        P = np.stack([cx + R * np.cos(a), cy + 0.86 * R * np.sin(a)], 1)
        m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1)
        m = (m > 0) & pav
        if not m.any():
            continue
        ys, xs = np.nonzero(m)
        g = np.deg2rad(giro)
        u = (xs - cx) * np.cos(g) + (ys - cy) * np.sin(g) + T.shape[1] / 2
        v = -(xs - cx) * np.sin(g) + (ys - cy) * np.cos(g) + T.shape[0] / 2
        M[ys, xs] = (df.campiona(K, u, v, True) * 0.86).astype(np.uint8)
        orlo = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~m & pav
        M[orlo] = (16, 10, 14)
        for i in range(n):
            p, q = P[i], P[(i + 1) % n]
            e = q - p; l = np.hypot(*e); e = e / l; nn = np.array([e[1], -e[0]])
            k = max(2, int(l // 11))
            for j in range(k):
                c = p + e * l * (j + 0.5) / k
                f = 5.0
                x, y = c + nn * f, c - nn * f
                X = np.round([x, y]).astype(int)
                if all(0 <= w < W and 0 <= z < H and pav[z, w] for w, z in X):
                    df.punto(M, tuple(X[0]), tuple(X[1]))


def cuciture_pareti(M, quale, pav, vicina, rng, passo=15, fessura=64):
    """dove due pareti si toccano, punti a cavallo; dove fra due pareti resta il vuoto, il filo che le tiene, a zigzag"""
    H, W = quale.shape
    coppie = {}
    # le pareti che si toccano
    for d, (A, B) in (('o', (quale[:, :-1], quale[:, 1:])), ('v', (quale[:-1], quale[1:]))):
        ys, xs = np.nonzero((A != B) & (A >= 0) & (B >= 0))
        for y, x in zip(ys, xs):
            a, b = int(quale[y, x]), int(quale[y + 1, x] if d == 'v' else quale[y, x + 1])
            coppie.setdefault((min(a, b), max(a, b)), []).append((x, y))
    for (a, b), P in coppie.items():
        P = np.array(P, float)
        if len(P) < 12:
            continue
        for x, y in P.astype(int):
            M[y, x] = (16, 9, 13)
        # lungo la giunta, ordinata per quanto e' lontana dal pavimento
        h = vicina[P[:, 1].astype(int), P[:, 0].astype(int)]
        P = P[np.argsort(h)]; h = np.sort(h)
        for t in np.arange(8, h.max() - 4, 11):
            i = int(np.argmin(np.abs(h - t)))
            z = P[np.abs(h - t) < 7]
            c = P[i]
            e = z[-1] - z[0]; l = np.hypot(*e)
            if l < 1: continue
            n = np.array([-e[1], e[0]]) / l
            f = 5.5
            df.punto(M, tuple(np.round(c + n * f).astype(int)), tuple(np.round(c - n * f).astype(int)))


def lacci(M, quale, coppie, passo=17, fessura=70):
    """fra due pareti che si aprono a ventaglio: il filo passa da un orlo all'altro come i lacci di un busto.
    coppie: [(p0, direzione a, direzione b, quanto e' lungo)]: dal pavimento in fuori"""
    for p, da, db, lungo in coppie:
        p, da, db = np.array(p, float), np.array(da, float), np.array(db, float)
        prima = None
        for i, t in enumerate(np.arange(10, lungo, passo)):
            a, b = p + da * t, p + db * t
            if np.hypot(*(a - b)) > fessura:
                break
            x = (a + da * 0 + (a - b) / max(1, np.hypot(*(a - b))) * 4, b + (b - a) / max(1, np.hypot(*(a - b))) * 4)
            A, B = (tuple(np.round(v).astype(int)) for v in x)
            df.punto(M, A, B)
            if prima is not None:
                df.punto(M, prima[i % 2], (A, B)[(i + 1) % 2], grosso=False)
            prima = (A, B)


# ------------------------------------------------------------------------------------------------- le candele e la notte
# La luce blu delle candele (notte.py, SPETTRO) qui la mette la pagina, gruppo per gruppo (json 'candele', modello.html CANDELE):
# nella stanza del boss sono spente finche' Lei non ci passa. 'r' la distanza a cui si accendono, 'luce' [raggio a meta', forza].
SPETTRO = np.array([0.46, 0.64, 1.0])
NOTTE = np.array([0.43, 0.51, 0.74])
ALZO = (9, 12, 22)
PASSO_FIGURE = 8


def sotto_json():
    with open(os.path.join(ART, 'pezzi/casa/sotto/sotto.json'), encoding='utf-8') as f:
        return json.load(f)['elementi']


def gruppo_candele(E, nome, x, y, accese=False, r=150, forza=None, raggio=None, piede=None, sopra=0):
    """un gruppo di candele con la base in (x, y): il pezzo e la voce per la pagina. 'sopra': quanto e' alto cio' su cui sta"""
    q = E[nome]
    px, py = q['piede']
    cime = [[int(x - px + a), int(y - py + b), f] for a, b, f in q['cime']]
    n = len(cime)
    return [q['file'], int(x), int(y), px, py], {
        'x': int(x), 'y': int(y), 'piede': int(y if piede is None else piede), 'cime': cime, 'r': r,
        'luce': [raggio or int(25 + 6.0 * min(n, 8) ** 0.8), round(forza or min(0.72, 0.34 + 0.06 * n), 2)], **({'accese': True} if accese else {})}


def campana(dx, dy, R, forza):
    """quanto illumina il pavimento attorno: piena sotto le fiamme, meta' a un raggio, niente a due e mezzo (senza bordo)"""
    d2 = (dx * dx + (1.22 * dy) ** 2) / float(R * R)
    t = np.clip(1 - d2 / 6.25, 0, 1)
    return forza * t * t / (1 + d2) ** 1.5


def scrivi_notte(zona, livello, prove=None, colore=None, figura=0.62, luci=()):
    """lo strato della notte (liscio) e la luce addosso a chi cammina; 'livello' (H, W) quanto resta della luna; 'luci' altri
    strati [(maschera 0-1, colore)]"""
    base = (NOTTE if colore is None else np.array(colore))[None, None, :] * livello[..., None]
    fig = np.maximum(base, NOTTE[None, None, :] * figura)
    for m, c in luci:
        base = base + (np.array(c)[None, None, :] - base) * m[..., None]
        fig = fig + (np.array(c)[None, None, :] - fig) * (m * 0.9)[..., None]
    H, W = livello.shape
    alto = np.round(np.clip(base, 0, 1) * 255).astype(np.uint8)
    k = PASSO_FIGURE
    h, w = -(-H // k), -(-W // k)
    f = np.pad(fig, ((0, h * k - H), (0, w * k - W), (0, 0)), mode='edge').reshape(h, k, w, k, 3).mean((1, 3))
    tela = np.zeros((H + h, W, 3), np.uint8)
    tela[:H] = alto
    tela[H:, :w] = np.round(np.clip(f, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(tela).save(os.path.join(ART, zona + '_notte.png'), optimize=True)
    with open(os.path.join(ART, zona + '_notte.json'), 'w') as g:
        json.dump({'_nota': 'Scritto da strumenti/livelli/%s.py: non toccare a mano.' % zona, 'file': zona + '_notte.png', 'w': W, 'h': H,
                   'alzo': list(ALZO), 'lumi': [], 'nebbia': None, 'fuori': [int(v) for v in alto[0, 0]],
                   'figure': {'ay': H, 'w': w, 'h': h, 'n': 1, 'passo': k}}, g)
    L = alto.astype(int)
    print('notte', zona, 'salto massimo fra pixel vicini', np.abs(np.diff(L, axis=0)).max(), np.abs(np.diff(L, axis=1)).max())
    return base


def anteprima(zona, M, pezzi, base, candele, prove, lei=None, accese=None, scala=1.0):
    """la stanza come nel gioco, di notte, con le candele accese (o solo quelle in 'accese')"""
    s = Image.fromarray(M).convert('RGBA'); T = {}
    for f, x, y, px, py in sorted(pezzi + ([['LEI', lei[0], lei[1], 20, 72]] if lei else []), key=lambda p: p[2]):
        t = T.setdefault(f, (Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')) if f == 'LEI'
                             else Image.open(os.path.join(ART, f))).convert('RGBA'))
        q = Image.new('RGBA', s.size); q.paste(t, (x - px, y - py)); s.alpha_composite(q)
    a = np.asarray(s.convert('RGB')).astype(float) / 255
    H, W = a.shape[:2]
    b = base.copy()
    for i, g in enumerate(candele):
        if accese is not None and i not in accese: continue
        R, f = g['luce']
        x0, x1, y0, y1 = max(0, g['x'] - 3 * R), min(W, g['x'] + 3 * R), max(0, g['y'] - 3 * R), min(H, g['y'] + 3 * R)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
        m = campana(xx - g['x'], yy - g['y'] + 6, R, f)[..., None]
        b[y0:y1, x0:x1] += (SPETTRO - b[y0:y1, x0:x1]) * m
    a = a * np.clip(b, 0, 1)
    a = 1 - (1 - a) * (1 - np.array(ALZO) / 255.0)
    F = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/fiamma_spettro.png')).convert('RGBA')).astype(float) / 255
    for i, g in enumerate(candele):
        if accese is not None and i not in accese: continue
        for x, y, forma in g['cime']:
            w, h, r = (13, 24, 0) if forma == 'grande' else (9, 16, 24)
            n = (x * 7 + y * 3) % 16
            q = F[r:r + h, n * w:(n + 1) * w]
            X, Y = x - w // 2, y - h + 1
            if X < 0 or Y < 0 or X + w > W or Y + h > H: continue
            d = a[Y:Y + h, X:X + w]
            a[Y:Y + h, X:X + w] = np.maximum(d, q[..., :3] * q[..., 3:])
    o = Image.fromarray(np.round(np.clip(a, 0, 1) * 255).astype(np.uint8))
    o.save(os.path.join(prove, zona + '_notte.png'))
    return o


# ------------------------------------------------------------------------------------------------- scrivere una stanza
def fiamme_coperte(zona, pezzi, candele):
    """le fiammelle si disegnano sopra tutto: quelle che una cosa davanti copre si tolgono (la candela resta, nascosta)"""
    G, tolte = {}, 0
    for q in candele:
        vive = []
        for x, y, forma in q['cime']:
            coperta = False
            for f, a, b, px, py in pezzi:
                if b <= q['piede'] + 1: continue
                if f not in G: G[f] = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))[..., 3] > 127
                u, v = x - (a - px), y - (b - py)
                coperta = coperta or 0 <= u < G[f].shape[1] and bool(G[f][max(0, v - 6):max(0, v + 1), u].any())
            if not coperta: vive.append([x, y, forma])
        tolte += len(q['cime']) - len(vive)
        q['cime'] = vive
    candele[:] = [q for q in candele if q['cime']]
    if tolte: print('  fiammelle nascoste:', zona, tolte)


def scrivi_zona(zona, nome, M, ok, pezzi, uscite, partenza, verso, prove=None, stretta=(7, 15), **altro):
    """la mappa, dove si cammina (quello che si raggiunge dalla partenza), i pezzi e il json"""
    H, W = M.shape[:2]
    n, lb = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4)
    assert ok[partenza[1], partenza[0]], ('la partenza e\' chiusa', zona)
    ok = lb == lb[partenza[1], partenza[0]]
    # coi piedi larghi di Lei si arriva a ogni uscita
    s = cv2.erode(ok.astype(np.uint8), np.ones(stretta, np.uint8))
    _, ls = cv2.connectedComponents(s, connectivity=4)
    qui = ls[partenza[1], partenza[0]]
    assert qui, ('la partenza e\' stretta', zona)
    for u, v in uscite.items():
        x0, y0, x1, y1 = v['rett']
        assert (ls[max(0, y0 - 6):y1 + 6, max(0, x0 - 12):x1 + 12] == qui).any(), ('uscita chiusa', zona, u)
    M = ci.riduci_colori(M, 250)
    Image.fromarray(M).save(os.path.join(ART, zona + '.png'))
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, zona + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, zona + '_prato.png'))
    fiamme_coperte(zona, pezzi, altro.get('candele', []))
    nota = 'Scritto da strumenti/livelli/%s.py: non toccare a mano.' % zona
    for coda, voce in (('fiori', []), ('pezzi', pezzi)):
        with open(os.path.join(ART, '%s_%s.json' % (zona, coda)), 'w') as f:
            json.dump({'_nota': nota, coda: voce}, f)
    with open(os.path.join(ART, zona + '.json'), 'w', encoding='utf-8') as f:
        json.dump(dict({'_nota': nota, 'nome': nome, 'mappa': zona + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2, 'pezzi': zona + '_pezzi.json',
                        'passi': zona + '_passi.png', 'prato': zona + '_prato.png', 'fiori': zona + '_fiori.json', 'limiti': [0, 0, W, H],
                        'partenza': [int(v) for v in partenza], 'verso': list(verso), 'nuvole': False, 'grotta': True, 'fondo': list(NERO),
                        'stanze': [{'nome': nome, 'rett': [0, 0, W, H]}]}, **altro), f, indent=1, ensure_ascii=False)
    print(zona, (W, H), 'pezzi', len(pezzi), 'colori', len(np.unique(M.reshape(-1, 3), axis=0)), 'passi', int(ok.sum()))
    if prove:
        v = M.copy(); v[~ok] = (v[~ok] * 0.5 + np.array([190, 0, 0]) * 0.4).astype(np.uint8)
        for u in uscite.values():
            x0, y0, x1, y1 = u['rett']
            v[y0:y1, x0:x1] = (v[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, zona + '_passi.png'))
    return M, ok


def ellisse_chiusa(ok, x, y, rx, ry):
    H, W = ok.shape
    x0, x1, y0, y1 = max(0, int(x - rx)), min(W, int(x + rx) + 1), max(0, int(y - ry)), min(H, int(y + ry) + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    ok[y0:y1, x0:x1] &= ((xx - x) / float(rx)) ** 2 + ((yy - y) / float(ry)) ** 2 > 1
