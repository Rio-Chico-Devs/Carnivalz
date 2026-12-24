"""L'armatura di ferro nero e le due statue della grande casa (Bru, le loro immagini 97-103, non nel repo: "Ecco un
armatura e altre due statue da mettere nella grande casa l'armatura falla di ferro nero").

    /usr/bin/python3 -I strumenti/livelli/casa_armature.py SPADA_SX SPADA_DX SPADA_FRONTE ASCIA_SX ASCIA_DX ASCIA_FRONTE \
        STATUE [cartella_anteprime]

L'armatura (la maschera a becco, gli occhi verdi) in sei pose: con lo spadone puntato a terra e con l'ascia e lo scudo,
rivolta a sinistra, a destra e di fronte. Le immagini sono pixel art ingrandita 8 volte (1024 = 128 x 8): ogni blocco
8x8 torna un pixel (la mediana del suo interno), cosi' resta il loro disegno pixel per pixel, gia' alla scala di Lei
(la testa larga come la sua, l'armatura alta 63-65 px). Il fondo via (dal bordo, i blocchi del suo colore), i colori
del jpg raccolti in toni (DELTA), i pixel soli tolti,
e l'oro fatto ferro nero: il contorno il tono piu' scuro del ferro, ogni gruppo di toni d'oro (SOGLIE) un suo
tono dei FERRO (luce dall'alto a sinistra come nel disegno); gli occhi, la gemma, la lama dello spadone e quella
dell'ascia restano.
Le statue (la stella di ferro e bronzo, gli anelli bianco e bronzo, sui piedistalli di pietra): pixel finti di circa
5 px, quindi staccate dal fondo, portate all'altezza ALTE_STATUE (1 m = 45 px) e ricalcate insieme
(casa_interni.ricalca_tutto), senza il nero. Tutto in pezzi/casa/interni/ e nel suo elementi.json (casa_interni.ALTRI);
poi casa_stanze.py e casa_interni.py --atrio li mettono nelle stanze e notte.py rifa' la notte.
"""
import colorsys
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci         # noqa: E402
import jondoh_pezzi as jp         # noqa: E402

ART, CART = ci.ART, ci.CART
ARMATURE = ['armatura_ferro_spada_sx', 'armatura_ferro_spada_dx', 'armatura_ferro_spada',
            'armatura_ferro_ascia_sx', 'armatura_ferro_ascia_dx', 'armatura_ferro_ascia']
STATUE = ['statua_stella', 'statua_anelli']
ALTE_STATUE = 64                  # col piedistallo, ~1,4 m
BLOCCO = 8
DELTA = 7.0                       # due colori del jpg piu' vicini di cosi' (Lab) sono lo stesso tono
# il ferro nero a gradini netti, freddo, un poco di blu: 0 il contorno (il nero del disegno), poi i gruppi di toni
# dell'oro per luminosita' (SOGLIE): l'ombra piu' fonda, l'ombra, il corpo delle piastre, la luce, il riflesso. Ogni
# gruppo del disegno resta un suo tono, cosi' le piastre si staccano fra loro come nell'oro (v204 le metteva per
# quantili e il contorno, l'ombra e il corpo finivano quasi uguali: le mani sull'elsa erano una macchia)
FERRO = [(18, 19, 24), (34, 37, 46), (54, 59, 72), (80, 87, 104), (124, 133, 155), (168, 178, 200)]
SOGLIE = [40, 115, 160, 190]     # fra i gruppi dei toni d'oro: 21 | 73-109 | 125-143 | 183 | 196


def nativo(p):
    """la pixel art ingrandita 8 volte riportata a 1:1: la fase della griglia, la mediana di ogni blocco"""
    a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)
    meglio = None
    for oy in range(BLOCCO):
        for ox in range(BLOCCO):
            H, W = (a.shape[0] - oy) // BLOCCO, (a.shape[1] - ox) // BLOCCO
            b = a[oy:oy + H * BLOCCO, ox:ox + W * BLOCCO].reshape(H, BLOCCO, W, BLOCCO, 3)
            v = float(b.std(axis=(1, 3)).mean())
            if meglio is None or v < meglio[0]:
                meglio = (v, ox, oy)
    _, ox, oy = meglio
    H, W = (a.shape[0] - oy) // BLOCCO, (a.shape[1] - ox) // BLOCCO
    b = a[oy:oy + H * BLOCCO, ox:ox + W * BLOCCO].reshape(H, BLOCCO, W, BLOCCO, 3)[:, 2:6, :, 2:6]
    return np.median(b.transpose(0, 2, 1, 3, 4).reshape(H, W, 16, 3), axis=2).round().astype(np.uint8)


def senza_fondo(rgb, soglia=22):
    """il fondo: i pixel del suo colore raggiunti dal bordo o chiusi fra le parti; poi ritaglio stretto"""
    fondo = np.median(np.concatenate([rgb[:3].reshape(-1, 3), rgb[-3:].reshape(-1, 3)]), axis=0)
    vicino = np.abs(rgb.astype(int) - fondo).sum(-1) <= soglia
    lab, n = ndimage.label(vicino)
    bordo = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    # anche il fondo chiuso fra le parti (fra l'asta e il corpo): le macchie del suo colore di almeno 6 pixel
    dim = ndimage.sum(vicino, lab, np.arange(1, n + 1))
    chiuso = set((1 + np.nonzero(dim >= 6)[0]).tolist())
    via = np.isin(lab, list(bordo | chiuso))
    m = ~via
    lab2, n = ndimage.label(m, structure=np.ones((3, 3)))
    if n > 1:                                      # solo l'oggetto (niente puntini staccati)
        dim = ndimage.sum(m, lab2, np.arange(1, n + 1))
        m = lab2 == 1 + int(np.argmax(dim))
    ys, xs = np.nonzero(m)
    sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    return rgb[sl], m[sl]


def lab_di(c):
    return cv2.cvtColor(np.asarray(c, np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float) * \
        np.array([100 / 255, 1, 1]) - np.array([0, 128, 128])


def toni(parti):
    """i colori del jpg raccolti in toni: in ordine di quanti sono, ognuno va col tono gia' visto piu' vicino (Lab)"""
    tutti = np.concatenate([rgb[m] for rgb, m in parti.values()])
    cols, cnt = np.unique(tutti, axis=0, return_counts=True)
    ordine = np.argsort(-cnt)
    L = lab_di(cols)
    centri, pesi, assegna = [], [], np.zeros(len(cols), int)
    for i in ordine:
        if centri:
            d = np.linalg.norm(np.array(centri) - L[i], axis=1)
            j = int(np.argmin(d))
            if d[j] < DELTA:
                assegna[i] = j
                continue
        assegna[i] = len(centri); centri.append(L[i]); pesi.append(cols[i])
    tono = {tuple(cols[i]): tuple(pesi[assegna[i]]) for i in range(len(cols))}
    out = {}
    for nome, (rgb, m) in parti.items():
        q = rgb.copy()
        ys, xs = np.nonzero(m)
        for y, x in zip(ys, xs):
            q[y, x] = tono[tuple(rgb[y, x])]
        out[nome] = (q, m)
    return out


def soli(rgb, m):
    """un pixel senza nessun vicino uguale (gli otto attorno) prende il colore piu' comune fra i vicini"""
    out = rgb.copy()
    H, W = m.shape
    for y in range(H):
        for x in range(W):
            if not m[y, x]:
                continue
            vic = [tuple(rgb[yy, xx]) for yy in range(max(0, y - 1), min(H, y + 2))
                   for xx in range(max(0, x - 1), min(W, x + 2)) if (yy, xx) != (y, x) and m[yy, xx]]
            if vic and tuple(rgb[y, x]) not in vic:
                c = max(set(vic), key=vic.count)
                if vic.count(c) >= 3:
                    out[y, x] = c
    return out


def oro(c):
    h, s, v = colorsys.rgb_to_hsv(*(np.asarray(c) / 255.0))
    return 25 / 360 <= h <= 70 / 360 and s > 0.6 and v > 0.08     # l'oro e' saturo: la lama dell'ascia (s 0,35) resta


def nero(c):
    c = np.asarray(c, float)
    return np.dot(c, (0.299, 0.587, 0.114)) < 34 and c.max() - c.min() < 22


def ferro_nero(t):
    """il contorno nero il tono piu' scuro del ferro (niente linee nere: e' il nero del ferro), ogni tono d'oro il
    tono del ferro del suo gruppo; gli occhi, la gemma e le lame restano"""
    a = t[..., 3] > 0
    out = t.copy()
    for c in np.unique(t[a][:, :3], axis=0):
        if nero(c):
            k = 0
        elif oro(c):
            k = 1 + int(np.searchsorted(SOGLIE, np.dot(c, (0.299, 0.587, 0.114))))
        else:
            continue
        out[a & np.all(t[..., :3] == c, axis=-1), :3] = FERRO[k]
    return out


def armature(percorsi, prove):
    parti = {}
    for nome, p in zip(ARMATURE, percorsi):
        parti[nome] = senza_fondo(nativo(p))
    parti = toni(parti)
    fatti = {}
    for nome, (rgb, m) in parti.items():
        rgb = soli(rgb, m)
        t = np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)])
        t[~m] = 0
        fatti[nome] = ferro_nero(t)
    return fatti


def statue(p):
    """le due statue staccate dal fondo scuro (anche dentro la stella e gli anelli), all'altezza del gioco"""
    a = np.asarray(Image.open(p).convert('RGB'))
    fondo = np.median(np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3)]), axis=0)
    d = np.abs(a.astype(int) - fondo).sum(-1)
    ogg = ndimage.binary_opening(d > 26, structure=np.ones((3, 3)))
    lab, n = ndimage.label(ogg, structure=np.ones((3, 3)))
    dim = ndimage.sum(ogg, lab, np.arange(1, n + 1))
    grandi = 1 + np.argsort(-dim)[:2]
    # da sinistra a destra: la stella, gli anelli; ognuna coi suoi pezzi vicini (le ragnatele, i fili sottili)
    centri = sorted(grandi, key=lambda k: ndimage.center_of_mass(ogg, lab, k)[1])
    parti = {}
    sl = ndimage.find_objects(lab)
    met = (sl[int(centri[0]) - 1][1].stop + sl[int(centri[1]) - 1][1].start) // 2
    for nome, k, (x0, x1) in zip(STATUE, centri, ((0, met), (met, a.shape[1]))):
        m = np.zeros_like(ogg); m[:, x0:x1] = ogg[:, x0:x1]
        dimk = ndimage.sum(m, lab, np.arange(1, n + 1))
        m = np.isin(lab, 1 + np.nonzero(dimk >= 40)[0]) & m
        ys, xs = np.nonzero(m)
        sl = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        parti[nome] = ci.scala(a[sl], m[sl], ALTE_STATUE / (ys.max() - ys.min() + 1))
    pezzi, _, _ = ci.ricalca_tutto(parti)
    return {nome: jp.senza_nero(t) for nome, t in pezzi.items()}


def main():
    if len(sys.argv) < 8:
        sys.exit(__doc__)
    percorsi, prove = sys.argv[1:8], (sys.argv[8] if len(sys.argv) > 8 else None)
    fatti = armature(percorsi[:6], prove)
    fatti.update(statue(percorsi[6]))
    pe = os.path.join(ART, CART, 'elementi.json')
    elenco = json.load(open(pe))['elementi']
    for nome, t in fatti.items():
        ys, xs = np.nonzero(t[..., 3])
        t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        fatti[nome] = t
        f = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': 'in_piedi'}
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    ci.scrivi_elenco(elenco)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        ci.foglio_prova(fatti, os.path.join(prove, 'armature_statue.png'), lei.crop((0, 0, 40, 74)) if lei.width > 40 else lei)


if __name__ == '__main__':
    main()
