"""La base: il corridoio, la sala proiezione, la sala combattimento e l'infermeria, dai disegni di Bru (dicembre
2026: "ho le scene per la base, il corridoio, verso su si va alla sala proiezione, la porta destra la sala
combattimento, la porta sinistra infermeria, rifalle identiche ... il piu' uguale possibile e senza sbavature").

Uso: /usr/bin/python3 -I strumenti/livelli/base.py CORRIDOIO COMBATTIMENTO PROIEZIONE INFERMERIA [anteprime]
(i disegni non sono nel repo; 2 min), o base.py --passi [anteprime]: solo passi, pezzi e json dalle mappe scritte.

I disegni sono gia' quasi pixel art 1:1 (linee di 1 px), sporcati dalla compressione: si tengono a 1:1 (mappe
1344x756, la vista scorre di poco). Il rumore va via con un NLM leggero; dove il colore si stacca dalla sua media
(linee, bordi, scritte) resta il pixel, altrove (luce morbida, sfumature) una versione lisciata che non passa i bordi.
Una tavolozza Lab per sala (k-means, campioni meta' dettaglio meta' morbido, piu' i colori rari), i colori quasi
uguali uniti, poi pulizia: un pixel prende il colore piu' frequente attorno solo se gli e' vicino (le linee restano),
e nelle zone morbide una moda larga fra colori vicini fa fasce lisce. Le luci forti (la piattaforma e la colonna
della sala proiezione) hanno una tavolozza fine loro, con l'anello e le scintille protetti.
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pozze as pz  # noqa: E402
import teletrasporto as tt  # noqa: E402

RADICE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ART = os.path.join(RADICE, 'art', 'livelli')
NOMI = ['base_corridoio', 'base_combattimento', 'base_proiezione', 'base_infermeria']
W, H = 1344, 756

# zone di luce forte: (ellissi [cx, cy, rx, ry], rettangoli [x0, y0, x1, y1])
LUCI = {
    'base_proiezione': ([], [[600, 185, 746, 420]]),
}
# la luce sulla piattaforma: ellissi concentriche attorno all'anello (centro e assi misurati sul disegno, i raggi
# delle fasce letti dal profilo della luce: nucleo, tre fasce che calano, l'anello chiaro, tre fasce fuori); il
# colore di ogni fascia e' la mediana del disegno nella meta' davanti (dietro c'e' la colonna). Quello che si stacca
# dalla fascia (i bordi della colonna, le scintille) resta del disegno.
PIATTAFORMA = {
    'base_proiezione': ((671.2, 417.5, 54.0, 31.2), [0, 0.28, 0.47, 0.62, 0.92, 1.03, 1.10, 1.27, 1.45]),
}


# dove si cammina: il pavimento (poligoni e rettangoli) meno le cose in piedi sopra; restano i pezzi che toccano un
# seme (nel corridoio due: il corridoio e l'atrio davanti alla porta in basso, uniti da quella porta)
GUSCIO = [(210, 198), (1137, 198), (1247, 330), (1247, 670), (754, 670), (754, 756), (590, 756), (590, 670),
          (98, 670), (98, 330)]                               # le tre sale hanno le stesse pareti
PAVIMENTO = {
    'base_corridoio': [[0, 326, 1344, 425], [0, 425, 188, 440], [1158, 425, 1344, 440], [590, 198, 754, 552],
                       [628, 100, 717, 198],                  # il passaggio sotto l'arco, verso la sala proiezione
                       [55, 309, 140, 327], [1200, 309, 1290, 327],   # le soglie delle porte a sinistra e a destra
                       [510, 714, 835, 756], [625, 697, 716, 715]],   # l'atrio e la soglia della sua porta
    'base_combattimento': [GUSCIO], 'base_proiezione': [GUSCIO], 'base_infermeria': [GUSCIO],
}
OSTACOLI = {
    'base_corridoio': [[822, 298, 872, 346],                  # il terminale in piedi
                       [174, 406, 203, 441], [1141, 406, 1170, 441],  # gli spigoli del muro davanti
                       [172, 318, 206, 338], [427, 318, 461, 338], [884, 318, 919, 338], [1139, 318, 1176, 338],
                       [553, 698, 592, 722], [753, 698, 792, 722]],   # i piedi dei pilastri
    'base_proiezione': [[262, 150, 318, 218], [472, 90, 533, 228], [808, 90, 868, 228],
                        [115, 228, 218, 335], [98, 345, 182, 448], [93, 448, 152, 545], [85, 558, 157, 668],
                        [1124, 228, 1228, 335], [1162, 345, 1248, 448], [1193, 448, 1252, 545], [1188, 558, 1260, 668],
                        ('ellisse', 672, 447, 238, 113), [512, 266, 600, 345], [744, 266, 832, 345],
                        tt.ARTIGLI['davanti_sx'], tt.ARTIGLI['davanti_dx'],      # i piedistalli dei due artigli davanti
                        [(436, 455), (436, 415), (448, 378), (470, 350), (500, 341), (511, 347), (511, 455)],
                        [(907, 455), (907, 415), (895, 378), (873, 350), (843, 341), (832, 347), (832, 455)]],
                                                              # e i due ai lati: la punta in alto non si calpesta
    'base_combattimento': [[392, 135, 448, 218], [898, 135, 953, 218], [612, 155, 653, 210], [692, 155, 733, 210],
                           [(380, 255), (965, 255), (992, 585), (352, 585)],   # l'arena: la ringhiera e' chiusa
                           [488, 555, 548, 584], [798, 555, 855, 584]],
    'base_infermeria': [[234, 120, 303, 215], [1041, 120, 1110, 215],   # le librerie di fondo (arredi_base.py)
                        [128, 92, 212, 245], [105, 183, 162, 398],
                        [84, 332, 138, 548], [1132, 92, 1215, 245], [1182, 183, 1240, 398], [1206, 332, 1260, 548],
                        [470, 150, 543, 218], [797, 90, 881, 215],
                        [365, 200, 490, 480],                 # la statua sul piedistallo
                        [870, 380, 994, 490]],                # la scrivania con la sedia (arredi_base.py)
}
# riaperti sopra gli ostacoli: sul disco del teletrasporto si sale solo da dietro (v174, Bru: "dovresti poter salire
# sul portale ma solo da dietro"): il disco (l'ellisse un poco dentro l'oro, cosi' i piedi restano sul disco) e il
# passaggio sull'orlo di dietro, fra i due artigli di dietro
APERTI = {'base_proiezione': [('ellisse', 671.5, 416.5, 124, 67), [612, 296, 732, 372]]}
SEMI = {'base_corridoio': [(672, 380), (672, 735)], 'base_combattimento': [(672, 640)],
        'base_proiezione': [(672, 640)], 'base_infermeria': [(672, 640)]}
# l'arco in cima al corridoio: un pezzo col piede alla sua base, cosi' Lei che entra nel passaggio ci va sotto (si
# vede dentro l'apertura, trasparente nel pezzo)
ARCO = {'base_corridoio': ([588, 50, 756, 201], (672, 150))}
# Veronica (strumenti/protagonisti, alla scala di Lei, 40x74 coi piedi sulla riga 72): il piede in (x, y), un
# ostacolo attorno ai piedi. Yhvina in attesa nell'infermeria (Bru, dicembre 2026: "ecco lo sprite esatto e perfetto per
# la idle pose di yhvina ... lascia stare la camminata nella stanza infermeria, metteremo lei idle pose per testarla"):
# il suo foglio tale e quale, 24 fotogrammi 48x91 a 50 ms, fluttua: il suolo e' la riga 80 (il fotogramma 1, il piu'
# basso); dove stava in v138. Dalla v162 (Bru: "implementiamo la camminata verso sinistra di yhvina") Yhvina non e'
# piu' un pezzo fermo: va e viene nell'infermeria, in attesa ai due capi (CAMMINATORI in costruisci.py, la pagina)
# Dalla v177 Veronica non e' piu' un pezzo fermo: in guardia quando resta ferma un po' (GUARDIA_VERONICA in
# costruisci.py, un camminatore 'fermo': la pagina la disegna, i suoi piedi fermano Lei, si specchia nel pavimento)
PERSONAGGI = {}
PIEDI = {}                                                         # il piede nel disegno (se non e' 20, 72)
ANIMATI = {}
for _z, _ps in PERSONAGGI.items():
    OSTACOLI[_z] = OSTACOLI[_z] + [[x - 14, y - 8, x + 14, y + 3] for _, x, y in _ps]


# il colore pesa piu' della luce (Lab con a e b x1.6): la glassa rosa, lo schermo verde acqua e il rosso dei cavi
# dietro il vetro non diventano grigi
PESO = np.array([1, 1.6, 1.6], np.float32)


def lab(rgb):
    return cv2.cvtColor(np.ascontiguousarray(rgb, dtype=np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32) * PESO


def rgb_di(tav):
    return cv2.cvtColor(np.clip(tav / PESO, 0, 255).astype(np.uint8).reshape(-1, 1, 3),
                        cv2.COLOR_LAB2RGB).reshape(-1, 3)


def appiattisci(x, det, spread=5.5):
    """le facce lisce chiuse da linee (pareti, ante, cassetti) con poca variazione: un colore solo"""
    n, etich = cv2.connectedComponents((~det).astype(np.uint8), connectivity=4)
    x = x.copy()
    piatte = 0
    et = etich.reshape(-1)
    ordine = np.argsort(et, kind='stable')
    confini = np.searchsorted(et[ordine], np.arange(n + 1))
    for k in range(1, n):
        pix = ordine[confini[k]:confini[k + 1]]
        if len(pix) < 30:
            continue
        v = x[pix]
        m = np.median(v, 0)
        if np.percentile(np.sqrt(((v - m) ** 2).sum(-1)), 85) < spread:
            x[pix] = m
            piatte += 1
    return x, piatte


def piu_vicino(x, tav, peso=None):
    if peso is not None:
        x, tav = x * peso, tav * peso
    return np.concatenate([np.argmin(((x[i:i + 150000, None, :] - tav[None]) ** 2).sum(-1), 1)
                           for i in range(0, len(x), 150000)])


def macchie_rare(x, tav, soglia=10, minimo=5, nuovo=12):
    """le macchiette di un colore che la tavolozza non ha (la lingua rossa del serpente, lo scanner verde acqua):
    ogni gruppo di pixel vicini lontani dalla tavolozza, diviso per colore, aggiunge il suo colore"""
    i = piu_vicino(x, tav)
    lont = (np.sqrt(((x - tav[i]) ** 2).sum(-1)) > soglia).reshape(H, W)
    n, et = cv2.connectedComponents(lont.astype(np.uint8), connectivity=8)
    e = et.reshape(-1)
    ordine = np.argsort(e, kind='stable')
    confini = np.searchsorted(e[ordine], np.arange(n + 1))
    nuovi = []
    for k in range(1, n):
        pix = ordine[confini[k]:confini[k + 1]]
        if len(pix) < minimo:
            continue
        v = x[pix]
        diversi = len(np.unique(v, axis=0))
        cc = (pz.kmeans(v, min(4, len(v) // minimo, diversi)) if len(v) >= 2 * minimo and diversi > 1
              else np.median(v, 0)[None])
        lab_ = np.argmin(((v[:, None] - cc[None]) ** 2).sum(-1), 1)
        for j in range(len(cc)):
            w = v[lab_ == j]
            if len(w) < minimo:
                continue
            c = np.median(w, 0)
            tutti = np.concatenate([tav] + ([np.array(nuovi)] if nuovi else []))
            dmin = np.sqrt(((tutti - c) ** 2).sum(-1)).min()
            # un gruppo vero: piu' lontano dalla tavolozza di quanto sia sparso (la lingua sfuma, ma e' rossa)
            if dmin >= nuovo and np.percentile(np.sqrt(((w - c) ** 2).sum(-1)), 85) < max(10, 0.9 * dmin):
                nuovi.append(c)
    print('  macchie rare: colori in piu\'', len(nuovi))
    return np.concatenate([tav, np.array(nuovi, np.float32).reshape(-1, 3)])


def moda_vicini(idx, D, soglia, giri, dove=None):
    """3x3: il pixel con al piu' 2 uguali prende il colore piu' frequente attorno, se gli e' vicino"""
    for _ in range(giri):
        v = pz._vicini(idx)
        conta = (v[..., :, None] == v[..., None, :]).sum(-1)
        meglio = np.take_along_axis(v, conta.argmax(-1)[..., None], -1)[..., 0]
        mio = conta[..., 4]
        cambia = (conta.max(-1) > mio) & (D[idx, meglio] < soglia) & (mio <= 2)
        if dove is not None:
            cambia &= dove
        idx = np.where(cambia, meglio, idx)
    return idx


def moda_larga(idx, D, r, soglia, giri, dove):
    """moda in una finestra (2r+1)^2 fra colori vicini: fasce lisce, via le isole"""
    k = 2 * r + 1
    for _ in range(giri):
        best = np.zeros(idx.shape, np.float32)
        scelta = idx.copy()
        for j in np.unique(idx[dove]):
            c = cv2.boxFilter((idx == j).astype(np.float32), -1, (k, k), normalize=False)
            ok = (D[idx, j] < soglia) & (c > best)
            best = np.where(ok, c, best)
            scelta = np.where(ok, j, scelta)
        idx = np.where(dove, scelta, idx)
    return idx


def maschera_luci(nome):
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    ell, rett = LUCI.get(nome, ([], []))
    for cx, cy, rx, ry in ell:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
    for r in rett:
        d.rectangle(r, fill=255)
    return np.asarray(m) > 0


def ricalca(rgb, nome):
    rng = np.random.default_rng(1)
    dn = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(rgb), None, 3, 3, 5, 15)
    L = lab(dn)
    G = cv2.GaussianBlur(L, (0, 0), 3)
    det = np.sqrt(((L - G) ** 2).sum(-1)) > 4
    det = cv2.dilate(det.astype(np.uint8), np.ones((3, 3))) > 0
    morb = lab(cv2.ximgproc.dtFilter(dn, dn, 16, 10, mode=cv2.ximgproc.DTF_RF, numIters=3))
    x = np.where(det[..., None], L, morb).reshape(-1, 3)
    x, piatte = appiattisci(x, det)
    dv = det.reshape(-1)
    pd, pm = np.where(dv)[0], np.where(~dv)[0]
    camp = np.concatenate([x[rng.choice(pd, min(25000, len(pd)), replace=False)],
                           x[rng.choice(pm, min(25000, len(pm)), replace=False)]])
    tav = pz.kmeans(camp, 64)
    for _ in range(4):                       # i colori rari (un led, la glassa rosa) hanno il loro posto
        i = piu_vicino(x, tav)
        lont = x[np.sqrt(((x - tav[i]) ** 2).sum(-1)) > 8]
        if len(lont) < 12:
            break
        tav = np.concatenate([tav, pz.kmeans(lont[rng.choice(len(lont), min(8000, len(lont)), replace=False)],
                                             min(6, len(lont) // 2))])
    tav = macchie_rare(x, tav)
    uso = np.bincount(piu_vicino(x, tav), minlength=len(tav))
    tenuti = []
    for c in np.argsort(-uso):               # i quasi uguali uniti, resta il piu' usato
        if uso[c] and all(np.sqrt(((tav[c] - tav[k]) ** 2).sum()) >= 5 for k in tenuti):
            tenuti.append(c)
    tav = tav[tenuti]
    idx = piu_vicino(x, tav).reshape(H, W)
    D = np.sqrt(((tav[:, None] - tav[None]) ** 2).sum(-1))
    idx = moda_vicini(idx, D, 12, 4)
    idx = moda_larga(idx, D, 2, 10, 3, ~det)
    idx = moda_larga(idx, D, 5, 12, 3, ~det)
    idx = moda_vicini(idx, D, 12, 2)
    zm = maschera_luci(nome)
    if zm.any():
        # luce forte: la tavolozza fine della zona (luce pesata di piu'), l'anello e le scintille protetti
        peso = np.array([1.6, 1, 1], np.float32)       # qui la luce conta di piu'
        Lz = L[zm]
        cresta = ((L[..., 0] - cv2.GaussianBlur(L[..., 0], (0, 0), 2.5)) > 3)
        tz = pz.kmeans(Lz[rng.choice(len(Lz), min(20000, len(Lz)), replace=False)] * peso, 14) / peso
        base = len(tav)
        tav = np.concatenate([tav, tz])
        D = np.sqrt(((tav[:, None] - tav[None]) ** 2).sum(-1))
        liscio = lab(cv2.ximgproc.dtFilter(dn, dn, 8, 6, mode=cv2.ximgproc.DTF_RF, numIters=3))
        xz = np.where(cresta[..., None], L, liscio)[zm]
        iz = piu_vicino(xz, tav, peso)
        idx = idx.copy()
        idx[zm] = iz
        dentro = zm & ~cresta
        idx = moda_larga(idx, D, 2, 9, 3, dentro)
        idx = moda_vicini(idx, D, 12, 2, zm)
        print(' ', nome, 'luci: colori propri', base, '+', len(tz))
    if nome in PIATTAFORMA:
        (cx, cy, rx, ry), bordi = PIATTAFORMA[nome]
        yy, xx = np.mgrid[0:H, 0:W]
        rho = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        modello = np.zeros((H, W, 3), np.float32)
        dentro = rho < bordi[-1]
        colori = []
        for r0, r1 in zip(bordi, bordi[1:]):
            fascia = (rho >= r0) & (rho < r1)
            c = np.median(L[fascia & (yy > cy + 2)], 0)
            modello[fascia] = c
            colori.append(c)
        base = len(tav)
        tav = np.concatenate([tav, np.array(colori, np.float32)])
        D = np.sqrt(((tav[:, None] - tav[None]) ** 2).sum(-1))
        stacca = dentro & (np.sqrt(((L - modello) ** 2).sum(-1)) > 8)
        stacca &= ~pz.pezzetti(stacca, 3)          # i granelli soli restano fascia
        fascia_i = np.zeros((H, W), int)
        for k, (r0, r1) in enumerate(zip(bordi, bordi[1:])):
            fascia_i[(rho >= r0) & (rho < r1)] = base + k
        idx = idx.copy()
        tieni = dentro & stacca
        idx[dentro & ~stacca] = fascia_i[dentro & ~stacca]
        idx[tieni] = piu_vicino(L[tieni], tav)
        idx = moda_vicini(idx, D, 12, 2, dentro)
        print(' ', nome, 'piattaforma: fasce', len(colori), 'pixel del disegno', int(tieni.sum()))
    usati = np.unique(idx)
    nuovo = np.zeros(len(tav), int)
    nuovo[usati] = np.arange(len(usati))
    return rgb_di(tav[usati])[nuovo[idx]], len(usati)


def figure(d, forme, colore):
    for f in forme:
        if isinstance(f, tuple) and f[0] == 'ellisse':
            _, cx, cy, rx, ry = f
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=colore)
        elif isinstance(f[0], (list, tuple)):
            d.polygon([tuple(v) for v in f], fill=colore)
        else:
            d.rectangle([f[0], f[1], f[2] - 1, f[3] - 1], fill=colore)


def passi(nome):
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    figure(d, PAVIMENTO[nome], 255)
    figure(d, OSTACOLI.get(nome, []), 0)
    figure(d, APERTI.get(nome, []), 255)
    ok = np.asarray(m) > 0
    lib = np.ones_like(ok)                       # dove stanno i piedi interi (gli angoli dell'impronta)
    for dx, dy in pz.ANGOLI:
        lib &= np.roll(np.roll(ok, -dy, 0), -dx, 1)
    n, etich = cv2.connectedComponents(lib.astype(np.uint8), connectivity=4)
    tieni = np.zeros_like(lib)
    for x, y in SEMI[nome]:
        assert etich[y, x] > 0, (nome, x, y)
        tieni |= etich == etich[y, x]
    box = np.zeros_like(ok)
    for dx in range(-5, 5):
        box |= np.roll(tieni, dx, 1)
    piede = np.zeros_like(ok)
    for dy in range(-3, 3):
        piede |= np.roll(box, dy, 0)
    return ok & piede


def arco(nome, mappa):
    """il pezzo dell'arco: la mappa nel riquadro, trasparente nell'apertura (il buio collegato al seme)"""
    (x0, y0, x1, y1), (sx, sy) = ARCO[nome]
    pezzo = mappa[y0:y1, x0:x1]
    lum = pezzo.astype(int).sum(-1)
    scuro = (lum < 200).astype(np.uint8)
    _, etich = cv2.connectedComponents(scuro, connectivity=4)
    buco = etich == etich[sy - y0, sx - x0]
    a = np.where(buco, 0, 255).astype(np.uint8)
    os.makedirs(os.path.join(ART, 'pezzi', 'base'), exist_ok=True)
    f = 'pezzi/base/arco_corridoio.png'
    Image.fromarray(np.dstack([pezzo, a])).save(os.path.join(ART, f))
    return [[f, x0, y1, 0, y1 - y0]]


# lo specchio del pavimento nero (Bru: "l'effetto speculare per terra nei pavimenti che hanno le piastrelle nere"):
# dove la pagina disegna il riflesso di Lei e dei personaggi. E' il pavimento scuro dentro PAVIMENTO, senza i mobili
# (chiari o colorati) e senza i loro fili scuri (apertura 5x5, poi solo le parti grandi), coi buchi piccoli chiusi (le
# luci riflesse). Le fughe fra le piastrelle restano sopra il riflesso, come nei riflessi del disegno: le righe
# orizzontali lunghe e, delle verticali, le rette della griglia (passo regolare: i bordi dei riflessi dipinti sotto le
# pareti, verticali anche loro, non sono nella griglia), col loro filo chiaro.
SCURO = (90, 240)           # il pavimento: canale piu' chiaro e somma al massimo
FUGA = 15                   # quanto la fuga e' piu' scura della piastrella a 2 pixel (somma dei canali)


def _rette(vd, pav, smax=0.6, vicino=8):
    """le rette quasi verticali x = xb + s (y - y1) coi voti dei pixel scuri: [(xb, s, voti, frazione)], y1"""
    righe = np.where(pav.any(1))[0]
    y0, y1 = int(righe.min()), int(righe.max())
    n = y1 - y0
    pend = np.arange(-int(smax * n), int(smax * n) + 1) / n       # un pixel di spostamento in cima per passo
    A = np.zeros((len(pend), W), np.int32)
    V = np.zeros((len(pend), W), np.int32)
    vdi, pvi = vd.astype(np.int32), pav.astype(np.int32)
    ys = np.arange(y0, y1 + 1)
    for k, s in enumerate(pend):
        for y, d in zip(ys, np.round(s * (ys - y1)).astype(int)):
            if d >= 0:
                A[k, :W - d] += vdi[y, d:]; V[k, :W - d] += pvi[y, d:]
            else:
                A[k, -d:] += vdi[y, :W + d]; V[k, -d:] += pvi[y, :W + d]
    frac = A / np.maximum(V, 1)
    punti = np.where((A >= 40) & (frac >= 0.4), A, 0)
    xb_ = np.arange(W)
    out = []
    while True:
        k, xb = np.unravel_index(np.argmax(punti), punti.shape)
        if punti[k, xb] <= 0:
            break
        out.append((int(xb), float(pend[k]), int(A[k, xb]), float(frac[k, xb])))
        xt = xb + pend[k] * (y0 - y1)
        for kk, ss in enumerate(pend):
            punti[kk, (np.abs(xb_ - xb) <= vicino) & (np.abs(xb_ + ss * (y0 - y1) - xt) <= vicino)] = 0
    return out, y1


def _griglia(rette):
    """il passo e l'inizio della griglia che spiegano le rette forti; poi per ogni posto la retta migliore"""
    forti = np.array([r[0] for r in rette if r[3] >= 0.75], float)
    meglio = None
    for d in np.arange(60, 220, 0.25):
        for o in np.arange(0, d, 0.5):
            pos = np.arange(o, W, d)
            vic = np.abs(forti[:, None] - pos[None]).min(0) <= 4
            punti = vic.sum() - 0.5 * (~vic).sum()
            if meglio is None or punti > meglio[0]:
                meglio = (punti, d, o)
    _, d, o = meglio
    scelte = []
    for g in np.arange(o, W, d):
        c = [r for r in rette if abs(r[0] - g) <= 5]
        if c:
            scelte.append(max(c, key=lambda r: r[2]))
    return scelte, d, o


def _filo(L, m, verso):
    """allarga la fuga col suo filo chiaro: i pixel accanto piu' chiari della piastrella 3 pixel piu' in la'"""
    for _ in range(2):
        for passo in (-1, 1):
            if verso == 'v':
                acc = np.roll(m, passo, 1)
                piastra = np.roll(L, -3 * passo, 1)          # dal pixel accanto, 3 piu' in la' (lontano dalla fuga)
            else:
                acc = np.roll(m, passo, 0)
                piastra = np.roll(L, -3 * passo, 0)
            m = m | (acc & ~m & (L > piastra + 10))
    return m


def fughe(mappa, pav):
    L = mappa.astype(np.int32).sum(-1)
    P = np.pad(L, 2, mode='edge')
    c = P[2:-2, 2:-2]
    hd = (c < P[:-4, 2:-2] - FUGA) & (c < P[4:, 2:-2] - FUGA)        # piu' scura delle righe a 2 sopra e sotto
    vd = (c < P[2:-2, :-4] - FUGA) & (c < P[2:-2, 4:] - FUGA)        # e delle colonne a 2 a destra e a sinistra
    h = cv2.morphologyEx(hd.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8))
    h = cv2.morphologyEx(h, cv2.MORPH_OPEN, np.ones((1, 41), np.uint8)) > 0
    h &= (h.sum(1) >= 0.35 * np.maximum(1, pav.sum(1)))[:, None]     # righe lunghe: almeno un terzo del pavimento
    h = cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, 15), np.uint8)) > 0
    hh = cv2.dilate(h.astype(np.uint8), np.ones((5, 1), np.uint8)) > 0
    rette, y1 = _rette(vd & pav & ~hh, pav)
    scelte, d, o = _griglia(rette)
    v = np.zeros_like(vd)
    ys = np.arange(H)
    for xb, s, _, _ in scelte:
        xr = np.round(xb + s * (ys - y1)).astype(int)
        dentro = (xr >= 2) & (xr < W - 2)
        y_, x_ = ys[dentro], xr[dentro]
        # la fuga lungo tutta la retta (anche dove il contrasto e' poco), i pixel scuri accanto se ci sono
        for dx in (-2, -1, 0, 1, 2):
            v[y_, x_ + dx] |= vd[y_, np.clip(x_ + dx, 0, W - 1)] | (abs(dx) <= 1)
    v = _filo(L, v, 'v')
    h = _filo(L, h, 'o')
    return h | v, scelte, d, o


def specchio(nome, mappa):
    """dove il pavimento nero riflette (vedi sopra)"""
    m = Image.new('L', (W, H), 0)
    figure(ImageDraw.Draw(m), PAVIMENTO[nome], 255)
    pav = np.asarray(m) > 0
    a = mappa.astype(np.int32)
    m0 = (pav & (a.max(-1) <= SCURO[0]) & (a.sum(-1) <= SCURO[1])).astype(np.uint8)
    ap = cv2.morphologyEx(m0, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, et, st, _ = cv2.connectedComponentsWithStats(ap, connectivity=4)
    grandi = np.isin(et, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 3000])
    m1 = (m0 > 0) & (cv2.dilate(grandi.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    n, et, st, _ = cv2.connectedComponentsWithStats((pav & ~m1).astype(np.uint8), connectivity=4)
    m2 = m1 | np.isin(et, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] <= 120])
    f, scelte, d, o = fughe(mappa, m2)           # le fughe si contano sul pavimento scuro (non sotto i mobili)
    return m2 & ~f, (m2, f, scelte, d, o)


NOMI_IT = {'base_corridoio': 'Il corridoio di Edge III headquarters', 'base_combattimento': 'La sala combattimento',
           'base_proiezione': 'La sala proiezione', 'base_infermeria': "L'infermeria"}


def scrivi(nome, mappa):
    Image.fromarray(mappa).save(os.path.join(ART, nome + '.png'))
    ok = passi(nome)
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, nome + '_prato.png'))
    sp, _ = specchio(nome, mappa)                # dove il pavimento nero riflette Lei e i personaggi
    im = np.zeros((H, W, 4), np.uint8)
    im[sp] = 255
    Image.fromarray(im).save(os.path.join(ART, nome + '_specchio.png'))
    nota = 'Scritto da strumenti/livelli/base.py: non toccare a mano.'
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': nota, 'fiori': []}, f)
    pezzi = arco(nome, mappa) if nome in ARCO else []
    pezzi += [[f, x, y, *PIEDI.get(f, (20, 72))] for f, x, y in PERSONAGGI.get(nome, [])]
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': nota, 'pezzi': pezzi}, f)
    partenza = {'base_corridoio': [672, 380]}.get(nome, [672, 640])
    meta = {'nome': NOMI_IT[nome], 'partenza': partenza, 'verso': [0, 1] if nome == 'base_corridoio' else [0, -1],
            '_nota': 'La base, ricalcata dal disegno di Bru da strumenti/livelli/base.py.',
            'stanze': [{'nome': NOMI_IT[nome], 'rett': [0, 0, W, H]}],
            'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'grotta': True,
            'specchio': nome + '_specchio.png'}
    if nome in ANIMATI:
        meta['animati'] = ANIMATI[nome]
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    return ok


def anteprima_passi(mappa, ok, out):
    v = mappa.copy()
    v[~ok] = (v[~ok] * 0.45 + np.array([200, 0, 0]) * 0.55).astype(np.uint8)
    Image.fromarray(v).save(out)


def main():
    # --passi [anteprime]: rifa' solo passi, pezzi e json dalle mappe gia' scritte (senza i disegni)
    solo = sys.argv[1] == '--passi'
    disegni = [None] * 4 if solo else sys.argv[1:5]
    prove = (sys.argv[2] if len(sys.argv) > 2 else None) if solo else (sys.argv[5] if len(sys.argv) > 5 else None)
    if prove:
        os.makedirs(prove, exist_ok=True)
    for nome, p in zip(NOMI, disegni):
        if solo:
            mappa, n = np.asarray(Image.open(os.path.join(ART, nome + '.png')).convert('RGB')), '-'
        else:
            a = np.asarray(Image.open(p).convert('RGB'))
            assert a.shape[:2] == (H, W), a.shape
            mappa, n = ricalca(a, nome)
            if nome == 'base_infermeria':          # la scrivania e le librerie di fondo alla scala dei personaggi
                import arredi_base
                mappa, _ = arredi_base.rimpicciolisci(mappa)
        ok = scrivi(nome, mappa)
        if prove:
            anteprima_passi(mappa, ok, os.path.join(prove, nome + '_passi.png'))
        print(nome, 'colori', n, 'passi', int(ok.sum()))


if __name__ == '__main__':
    main()
