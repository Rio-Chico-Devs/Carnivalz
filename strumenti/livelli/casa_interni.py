# La grande casa, dentro (dicembre 2026). Bru, coi fogli 53 (il marmo sotto i tappeti), 54 (i quattro pavimenti) e 55
# (pareti, strutture, arredi e oggetti): "ecco i pavimenti, i tappeti e altri elementi per creare l'interno della casa".
#
#   /usr/bin/python3 -I strumenti/livelli/casa_interni.py MARMO PAVIMENTI ELEMENTI [cartella_anteprime]
#
# I fogli non sono alla scala del gioco (un pendolo alto 170 px, un'armatura 70): ogni elemento si stacca dal fondo
# (il blu-nero uniforme del foglio, tolto dal bordo del riquadro in dentro), si porta alla misura di Lei (MISURE:
# 1 m = 45 px; una porta 95 px, una libreria 90, il piano di un tavolo all'altezza della sua cintura) con la media
# dell'area (premoltiplicata: niente fondo nei bordi), poi tutti insieme si ricalcano con base.ricalca (una tavolozza
# sola, toni piatti, niente sfumature) e ognuno riprende la sua sagoma. I pavimenti restano piastrelle: gli scacchi
# un quadrato del foglio per casella, il tappeto la passatoia intera.
# I fogli non sono nel repository (sono di Bru): si committano solo i pezzi.
#
# Poi i fogli 65 (i quadri della famiglia) e 66 (le scale), dicembre 2026, Bru: "ecco i quadri della famiglia", "ecco
# altri pezzi, non usare le scale con la porta e quella a 3 scale sono una merda, le altre invece si":
#
#   /usr/bin/python3 -I strumenti/livelli/casa_interni.py --nuovi QUADRI SCALE [cartella_anteprime]
#
# stacca i NUOVI allo stesso modo (gli scalini alti 8 px, i ritratti alti quanto le finestre), li
# ricalca insieme, li aggiunge a elementi.json (il giro intero coi primi tre fogli li tiene) e rifa' l'atrio.
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                 # noqa: E402

ART = bs.ART
CART = 'pezzi/casa/interni/'
FONDO = np.array([20, 23, 28])    # il fondo dei fogli
SOGLIA_FONDO = 30                 # piu' vicino di cosi' (somma delle differenze) e' fondo

# nome -> (foglio, riquadro x0, y0, x1, y1, scala, tipo). Fogli: 0 il marmo, 1 i pavimenti, 2 gli elementi.
# Tipo 'in_piedi': un pezzo staccato dal fondo col piede in basso nel mezzo; 'parete': sta sul muro (finestre, quadri,
# porte, lo specchio), va nella mappa; 'buchi': come in_piedi, ma anche il fondo chiuso dentro e' trasparente
ELEMENTI = {
    # le strutture
    'scalone': (2, (22, 298, 240, 492), 1.0, 'in_piedi'),
    'scala_lato': (2, (256, 300, 366, 395), 1.0, 'in_piedi'),
    'scala_lato_2': (2, (256, 396, 366, 492), 1.0, 'in_piedi'),
    'camino': (2, (382, 298, 584, 492), 0.72, 'in_piedi'),
    'pendolo': (2, (612, 316, 686, 492), 0.58, 'in_piedi'),
    'colonna': (2, (718, 328, 780, 492), 1.0, 'in_piedi'),
    'colonna_2': (2, (774, 328, 822, 492), 1.0, 'in_piedi'),
    'arco': (2, (830, 328, 962, 492), 1.0, 'in_piedi'),
    'buco_legno': (2, (980, 326, 1136, 404), 0.62, 'in_piedi'),
    'buco_pietra': (2, (980, 414, 1136, 492), 0.62, 'in_piedi'),
    # gli arredi
    'letto': (2, (26, 550, 162, 724), 0.62, 'in_piedi'),
    'libreria': (2, (176, 586, 266, 724), 0.7, 'in_piedi'),
    'libreria_2': (2, (262, 586, 354, 724), 0.7, 'in_piedi'),
    'tavola': (2, (358, 578, 568, 724), 0.62, 'in_piedi'),
    'libreria_vecchia': (2, (566, 568, 667, 724), 0.66, 'in_piedi'),
    'armadio': (2, (667, 584, 782, 724), 0.62, 'in_piedi'),
    'baule': (2, (786, 658, 880, 724), 0.62, 'in_piedi'),
    'armatura_rotta': (2, (876, 652, 938, 724), 1.15, 'in_piedi'),
    'armatura': (2, (938, 646, 1006, 724), 1.15, 'in_piedi'),
    'vaso': (2, (1002, 656, 1054, 724), 0.75, 'in_piedi'),
    'vaso_2': (2, (1054, 656, 1104, 724), 0.75, 'in_piedi'),
    'candelabro': (2, (1110, 652, 1162, 724), 0.62, 'in_piedi'),
    'gabbia': (2, (1160, 652, 1212, 724), 0.66, 'in_piedi'),
    'libri': (2, (1212, 668, 1268, 724), 0.62, 'in_piedi'),
    'piedistallo_chiave': (2, (1266, 646, 1326, 724), 0.8, 'in_piedi'),
    'lampadario': (2, (1184, 560, 1262, 658), 0.7, 'in_piedi'),
    'lampadario_2': (2, (1260, 560, 1326, 652), 0.7, 'in_piedi'),
    # sulle pareti
    'quadro_vecchia': (2, (786, 562, 854, 650), 0.62, 'parete'),
    'quadro_famiglia': (2, (858, 562, 966, 650), 0.62, 'parete'),
    'quadro_uomo': (2, (966, 562, 1036, 650), 0.62, 'parete'),
    'quadro_ragazza': (2, (1036, 562, 1106, 650), 0.62, 'parete'),
    'specchio': (2, (1120, 562, 1180, 656), 0.8, 'parete'),
    'finestra_viola': (2, (992, 48, 1064, 154), 1.0, 'parete'),
    'finestra_oro': (2, (1062, 48, 1146, 154), 1.0, 'parete'),
    'finestra_arco': (2, (1002, 156, 1060, 264), 1.0, 'parete'),
    'porta_arco': (2, (1062, 156, 1132, 264), 1.0, 'parete'),
    'arco_pietra': (2, (1146, 48, 1226, 154), 1.1, 'parete'),
    'arco_pietra_2': (2, (1232, 48, 1328, 154), 1.1, 'parete'),
    'porta_doppia': (2, (1146, 156, 1230, 264), 1.0, 'parete'),
    'porta_ragnatele': (2, (1232, 156, 1328, 264), 1.0, 'parete'),
}
# le pareti e i pavimenti: rettangoli pieni dal foglio (niente fondo da togliere), alla loro scala
PARETI = {
    'carta_viola': (2, (692, 54, 826, 148), 0.56),
    'carta_verde': (2, (845, 54, 979, 148), 0.56),
    # per comporre la parete senza cuciture: il damascato si ripete ogni 26 px (a mezza goccia, 13 e 13), la boiserie
    # ogni tre pannelli (da un montante al montante di tre pannelli dopo); i listelli sono uguali lungo tutta la parete
    'carta_cella': (2, (720, 70, 746, 96), 16 / 26),
    'carta_cella_verde': (2, (852, 72, 878, 98), 16 / 26),
    'listello_alto': (2, (720, 50, 760, 61), 16 / 26),
    'listello': (2, (720, 136, 760, 148), 16 / 26),
    'boiserie_viola': (2, (695, 156, 825, 262), 16 / 26),
    'boiserie': (2, (849, 156, 978, 262), 16 / 26),
}
# gli strappi della carta viola (l'intonaco e i mattoni sotto): pezzi da spargere sulla parete
STRAPPI = (2, (693, 61, 825, 136), 16 / 26)
# le lastre di marmo del foglio 53 (le fughe misurate): le pulite (A) e quelle con la polvere e i sassolini (E)
LASTRE = {'x': [[52, 137, 225, 307, 393, 476, 562, 650], [694, 780, 867, 949, 1035, 1117, 1203, 1291]],
          'y': [[118, 201, 285], [417, 505, 592, 682]], 'lato': 40}
# gli altri pavimenti del foglio 54, per le prossime stanze: il parquet a croce (16 quadrati, alcuni sfondati, accostati
# senza fuga) e il lastricato (la stessa griglia del marmo); le assi e gli altri pezzi del tappeto come tessere
PARQUET = {'x': [52, 122, 193, 263, 334], 'y': [76, 142, 209, 276, 342], 'lato': 36, 'fuga': 0}
LASTRICATO = {'x': [694, 780, 868, 950, 1035, 1117, 1204, 1291], 'y': [417, 505, 593, 682], 'lato': 40, 'fuga': 2}
# gli scacchi: la griglia dei quadrati nel foglio dei pavimenti (origine, passo), e il passo nel gioco
SCACCHI = {'x0': 694, 'y0': 76, 'px': 42.9, 'py': 44.8, 'nx': 14, 'ny': 6, 'lato': 32}
# le passatoie del tappeto (dentro i bordi d'oro, col fondo nei buchi), alla loro scala
TAPPETI = {'passatoia': (1, (140, 417, 239, 684), 0.75), 'passatoia_2': (1, (56, 417, 137, 684), 0.75),
           'passatoia_orizzontale': (1, (244, 434, 652, 514), 0.75), 'tappeto_angolo': (1, (244, 522, 652, 686), 0.75)}
PARETI_PAVIMENTO = {'assi': (1, (338, 78, 648, 340), 0.5)}

# I pezzi dei fogli dopo: nome -> (foglio, riquadro, scala, tipo). Fogli: 0 i quadri (65), 1 le scale (66). Dal foglio
# delle scale niente scalone con la porta ad arco e niente scalone a tre rampe (Bru: "sono una merda"). Tipo 'buchi':
# anche il fondo chiuso fra le colonnine e' trasparente (Bru l'ha tolto a mano dalle balaustre del giardino).
NUOVI = {
    'ritratto_vecchia': (0, (25, 149, 321, 646), 0.2, 'parete'),
    'ritratto_famiglia': (0, (357, 149, 654, 646), 0.2, 'parete'),
    'ritratto_signore': (0, (694, 135, 982, 657), 0.2, 'parete'),
    'ritratto_fanciulla': (0, (1024, 149, 1319, 648), 0.2, 'parete'),
    'scala_tappeto': (1, (49, 482, 317, 719), 0.6, 'buchi'),          # sale a sinistra, col pianerottolo
    'scala_tappeto_corta': (1, (368, 526, 543, 719), 0.6, 'buchi'),   # sale a sinistra, senza pianerottolo
    'scala_legno': (1, (977, 211, 1230, 392), 0.6, 'buchi'),          # sale a destra, col pianerottolo
    'scala_pietra': (1, (604, 487, 740, 720), 0.6, 'in_piedi'),       # fra due muri di pietra, verso il buio
    'ringhiera_lunga': (1, (810, 486, 1063, 568), 0.6, 'buchi'),
    'ringhiera': (1, (1108, 487, 1293, 569), 0.6, 'buchi'),
    'ringhiera_angolo': (1, (813, 609, 984, 717), 0.6, 'buchi'),
    'ringhiera_v': (1, (1009, 617, 1152, 720), 0.6, 'buchi'),
    'ringhiera_corta': (1, (1184, 623, 1296, 704), 0.6, 'buchi'),
}
MARGINE = 4                       # i riquadri dei NUOVI sono stretti: il bordo deve essere fondo
# Il foglio 67, gli scaloni rifatti (Bru: "ecco altri pezzi, devo poter salire le scale"):
#   casa_interni.py --scaloni FOGLIO [cartella_anteprime]
# alla scala delle scale del 66 (la porta in cima alta come le porte, ~96 px; gli scalini 10-12 px)
SCALONI = {
    'scalone_porta': (0, (87, 65, 583, 686), 0.6, 'buchi'),          # dritto fino al pianerottolo con la porta
    'scalone_imperiale': (0, (665, 176, 1271, 681), 0.6, 'buchi'),   # una rampa, poi due ai lati
}


def fondo(a, tutto=False):
    """il fondo del foglio nel riquadro: vicino al colore del fondo e collegato al bordo (o tutto, coi buchi)"""
    d = np.abs(a.astype(int) - FONDO).sum(-1)
    vic = d < SOGLIA_FONDO
    if tutto:
        return vic
    lab, n = ndimage.label(vic, structure=np.ones((3, 3)))
    bordo = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return np.isin(lab, bordo[bordo > 0])


def scala(rgb, alfa, s):
    """la media dell'area premoltiplicata (o lanczos se s > 1): niente fondo che entra nei bordi"""
    h, w = alfa.shape
    W, H = max(1, round(w * s)), max(1, round(h * s))
    a = alfa.astype(np.float32)
    pm = rgb.astype(np.float32) * a[..., None]
    modo = cv2.INTER_AREA if s <= 1 else cv2.INTER_LANCZOS4
    pm2 = cv2.resize(pm, (W, H), interpolation=modo)
    a2 = np.clip(cv2.resize(a, (W, H), interpolation=modo), 0, 1)
    rgb2 = np.clip(pm2 / np.maximum(a2[..., None], 1e-3), 0, 255)
    return rgb2, a2 > 0.5


def senza_puntini(rgb, m):
    """i tappeti: negli strappi restavano puntini e fili neri del bordo, uno per pixel (rumore): via i fili scuri larghi un
    pixel e i pezzetti staccati"""
    m = m.copy()
    L = np.asarray(rgb, float) @ np.array([.3, .59, .11])
    k = np.ones((2, 2), np.uint8)
    q = cv2.copyMakeBorder(m.astype(np.uint8), 2, 2, 2, 2, cv2.BORDER_REPLICATE)
    m &= (cv2.morphologyEx(q, cv2.MORPH_OPEN, k)[2:-2, 2:-2] > 0) | (L > 45)
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
    return np.isin(lb, [i for i in range(1, n) if st[i, 4] >= 24])


def taglia(fogli, elementi=None, margine=0):
    """ogni elemento: (rgb alla scala del gioco, maschera)"""
    out = {}
    for nome, (f, (x0, y0, x1, y1), s, tipo) in (ELEMENTI if elementi is None else elementi).items():
        a = fogli[f][max(0, y0 - margine):y1 + margine, max(0, x0 - margine):x1 + margine]
        fo = fondo(a, tipo == 'buchi')
        el = ~fo
        lab, n = ndimage.label(el, structure=np.ones((3, 3)))
        if n > 1:                          # via i puntini staccati (le scritte, i graffi del foglio)
            dim = ndimage.sum(el, lab, np.arange(1, n + 1))
            el = np.isin(lab, 1 + np.nonzero(dim >= 0.02 * dim.max())[0])
        out[nome] = scala(a, el, s)
    if elementi is not None:
        return out
    for nome, (f, (x0, y0, x1, y1), s) in list(PARETI.items()) + list(PARETI_PAVIMENTO.items()):
        a = fogli[f][y0:y1, x0:x1]
        out[nome] = scala(a, np.ones(a.shape[:2], bool), s)
    for nome, (f, (x0, y0, x1, y1), s) in TAPPETI.items():
        a = fogli[f][y0:y1, x0:x1]
        q, m = scala(a, ~fondo(a, True), s)
        out[nome] = q, senza_puntini(q, m)
    # gli strappi: nella carta viola, quello che non e' viola (l'intonaco, i mattoni), a pezzi staccati
    f, (x0, y0, x1, y1), s = STRAPPI
    a = fogli[f][y0:y1, x0:x1].astype(int)
    viola = (a[..., 0] - a[..., 1] > 40)
    strappo = ndimage.binary_opening(~viola, iterations=1)
    lab, n = ndimage.label(strappo, structure=np.ones((3, 3)))
    k = 0
    for i, sl in enumerate(ndimage.find_objects(lab)):
        m = lab[sl] == i + 1
        if m.sum() < 60:
            continue
        rgb, mm = scala(a[sl].astype(np.uint8), m, s)
        if mm.sum() < 12:
            continue
        out['strappo_%d' % k] = (rgb, mm); k += 1
    return out


def caselle(foglio):
    """gli scacchi: ogni quadrato del foglio alla misura di una casella (il passo nel gioco meno la fuga)"""
    S = SCACCHI
    lato = S['lato'] - 2
    bianche, nere = [], []
    for j in range(S['ny']):
        for i in range(S['nx']):
            x0 = S['x0'] + i * S['px'] + 2; y0 = S['y0'] + j * S['py'] + 2
            q = foglio[int(round(y0)):int(round(y0 + S['py'] - 5)), int(round(x0)):int(round(x0 + S['px'] - 5))]
            r = cv2.resize(q.astype(np.float32), (lato, lato), interpolation=cv2.INTER_AREA)
            (bianche if q.mean() > 110 else nere).append(r)
    return bianche, nere


def lastre(foglio):
    """le lastre di marmo: ognuna fra le sue fughe, alla misura di una casella (il passo meno la fuga)"""
    lato = LASTRE['lato'] - 2
    out = []
    for xs, ys in zip(LASTRE['x'], LASTRE['y']):
        for j in range(len(ys) - 1):
            for i in range(len(xs) - 1):
                q = foglio[ys[j] + 3:ys[j + 1] - 2, xs[i] + 3:xs[i + 1] - 2]
                out.append(cv2.resize(q.astype(np.float32), (lato, lato), interpolation=cv2.INTER_AREA))
    return out


def griglia(foglio, G):
    """le caselle di una griglia del foglio (fra le sue fughe), alla misura del passo nel gioco meno la fuga"""
    lato = G['lato'] - G['fuga']
    out = []
    for j in range(len(G['y']) - 1):
        for i in range(len(G['x']) - 1):
            d = 2 if G['fuga'] else 0
            q = foglio[G['y'][j] + d:G['y'][j + 1] - d, G['x'][i] + d:G['x'][i + 1] - d]
            out.append(cv2.resize(q.astype(np.float32), (lato, lato), interpolation=cv2.INTER_AREA))
    return out


def impacca(parti):
    """tutte le parti su una tela, a scaffali, col fondo riempito dai loro colori vicini (il ricalco non ci vede il
    fondo); -> tela, posizioni. La tela e' grande come una stanza della base (base.ricalca lavora a quella misura)"""
    W = bs.W
    x = y = riga = 0
    pos = {}
    for nome, (rgb, m) in sorted(parti.items(), key=lambda kv: -kv[1][1].shape[0]):   # a scaffali, i piu' alti prima
        h, w = m.shape
        if x + w > W:
            x, y, riga = 0, y + riga + 4, 0
        pos[nome] = (x, y)
        x += w + 4; riga = max(riga, h)
    H = bs.H
    assert y + riga <= H, ('troppe parti per una tela', y + riga)
    tela = np.zeros((H, W, 3), np.float32)
    piena = np.zeros((H, W), bool)
    for nome, (rgb, m) in parti.items():
        x, y = pos[nome]; h, w = m.shape
        tela[y:y + h, x:x + w][m] = rgb[m]
        piena[y:y + h, x:x + w] |= m
    # il fondo prende il colore del pixel pieno piu' vicino
    _, (iy, ix) = ndimage.distance_transform_edt(~piena, return_indices=True)
    tela = tela[iy, ix]
    return np.clip(np.rint(tela), 0, 255).astype(np.uint8), pos


def ricalca_tutto(parti):
    tela, pos = impacca(parti)
    R, n = bs.ricalca(tela, 'casa_interni')
    print('colori', n, 'tela', tela.shape)
    out = {}
    for nome, (rgb, m) in parti.items():
        x, y = pos[nome]; h, w = m.shape
        t = np.zeros((h, w, 4), np.uint8)
        t[..., :3] = R[y:y + h, x:x + w]
        t[..., 3] = np.where(m, 255, 0)
        t[~m, :3] = 0
        out[nome] = t
    return out, tela, R


def foglio_prova(pezzi, out, lei=None):
    """tutti i pezzi su un foglio grigio, Lei accanto al primo di ogni riga per la scala"""
    W = 1400
    x, y, riga = 10, 10, 0
    posti = []
    for nome, t in pezzi.items():
        h, w = t.shape[:2]
        if x + w > W - 10:
            x, y, riga = 10, y + riga + 20, 0
        posti.append((nome, x, y)); x += w + 12; riga = max(riga, h)
    H = y + riga + 10
    f = Image.new('RGBA', (W, H), (88, 92, 100, 255))
    for nome, x, y in posti:
        f.alpha_composite(Image.fromarray(pezzi[nome]), (x, y))
    if lei is not None:
        f.alpha_composite(lei, (W - 50, 10))
    f.convert('RGB').resize((W * 2, H * 2), Image.NEAREST).save(out)


def rifinisci(t):
    """via il bordo blu-nero del fondo rimasto attorno alla sagoma (due giri: il contorno marrone o grigio resta, e'
    il tono piu' scuro del suo colore) e i puntini staccati"""
    a = t[..., 3] > 0
    rgb = t[..., :3].astype(int)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    lu = rgb @ np.array([0.3, 0.59, 0.11])
    simile = (np.abs(rgb - FONDO).sum(-1) < 42) & (lu < 46) & (b - r >= 3)
    for _ in range(2):
        fuori = np.pad(~a, 1, constant_values=True)
        tocca = ndimage.binary_dilation(fuori, structure=np.ones((3, 3)))[1:-1, 1:-1]
        via = a & tocca & simile
        if not via.any():
            break
        a &= ~via
    lab, n = ndimage.label(a, structure=np.ones((3, 3)))
    if n > 1:
        dim = ndimage.sum(a, lab, np.arange(1, n + 1))
        a &= np.isin(lab, 1 + np.nonzero(dim >= 6)[0])
    out = t.copy()
    out[..., 3] = np.where(a, 255, 0)
    out[~a, :3] = 0
    return out


def scrivi_pezzi(pezzi):
    """i pezzi in art/livelli/pezzi/casa/interni/ e il loro elenco (misura, piede, tipo)"""
    cart = os.path.join(ART, CART)
    os.makedirs(cart, exist_ok=True)
    elenco = {}
    for nome, t in pezzi.items():
        if nome.startswith(('casella_', 'lastra_', 'parquet_', 'lastricato_')):
            continue
        tipo = (ELEMENTI[nome][3] if nome in ELEMENTI else NUOVI[nome][3] if nome in NUOVI else
                ('parete' if nome in PARETI or nome.startswith('strappo')
                 else 'pavimento' if nome in PARETI_PAVIMENTO else 'tappeto'))
        if tipo == 'buchi':
            tipo = 'in_piedi'
        if nome in ELEMENTI or nome in NUOVI or nome in SCALONI or nome.startswith('strappo'):   # le tessere delle pareti restano intere
            t = rifinisci(t)
            ys, xs = np.nonzero(t[..., 3])
            t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        f = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': tipo}
    # le caselle degli scacchi in una striscia: prima le bianche, poi le nere
    b = [t for k, t in sorted(pezzi.items()) if k.startswith('casella_b')]
    n = [t for k, t in sorted(pezzi.items()) if k.startswith('casella_n')]
    Image.fromarray(np.concatenate(b + n, 1)).save(os.path.join(cart, 'caselle.png'))
    elenco['caselle'] = {'file': CART + 'caselle.png', 'lato': b[0].shape[0], 'bianche': len(b), 'nere': len(n),
                         'passo': SCACCHI['lato'], 'tipo': 'pavimento'}
    la = [t for k, t in sorted(pezzi.items()) if k.startswith('lastra_')]
    Image.fromarray(np.concatenate(la, 1)).save(os.path.join(cart, 'lastre.png'))
    elenco['lastre'] = {'file': CART + 'lastre.png', 'lato': la[0].shape[0], 'n': len(la), 'pulite': 14,
                        'passo': LASTRE['lato'], 'tipo': 'pavimento'}
    for nome, G in (('parquet', PARQUET), ('lastricato', LASTRICATO)):
        q = [t for k, t in sorted(pezzi.items()) if k.startswith(nome + '_')]
        Image.fromarray(np.concatenate(q, 1)).save(os.path.join(cart, nome + '.png'))
        elenco[nome] = {'file': CART + nome + '.png', 'lato': q[0].shape[0], 'n': len(q), 'passo': G['lato'],
                        'tipo': 'pavimento'}
    scrivi_elenco(elenco)
    return elenco


# gli altri elementi messi da casa_oggetti.py (immagini 82-86): anche loro restano
ALTRI = ['armadio_onda', 'pendolo_onda', 'poltrona_righe', 'scrittoio_onda', 'libreria_onda', 'divano_righe', 'pianoforte', 'comodino_onda',      # (casa_mobili.py)
         'sedia_dondolo', 'dormeuse', 'tavolino_lume', 'pianta_secca', 'mappamondo', 'letto_grande',      # (casa_letto.py)
         # casa_armature.py (Bru, immagini 97-103): l'armatura di ferro nero in sei pose e le due statue
         'armatura_ferro_spada_sx', 'armatura_ferro_spada_dx', 'armatura_ferro_spada', 'armatura_ferro_ascia_sx',
         'armatura_ferro_ascia_dx', 'armatura_ferro_ascia', 'statua_stella', 'statua_anelli',
         # casa_pranzo.py: la sala da pranzo, coi disegni di Bru rimontati
         'tavolata', 'sedia_fondo_1', 'sedia_fondo_2', 'sedia_fondo_3', 'sedia_spalle_1', 'sedia_spalle_2',
         'sedia_fondo_1_specchio', 'sedia_fondo_2_specchio', 'sedia_fondo_3_specchio', 'sedia_spalle_1_specchio',
         'sedia_spalle_2_specchio', 'vetrina_piatti', 'vetrina_piatti_2', 'credenza', 'credenza_specchio',
         'lampadario_catena',
         'carta_damasco', 'carta_damasco_muro', 'passatoia_cucina',
         # casa_vecchia.py: la stanza della vecchia
         'letto_vecchia', 'scrittoio', 'tappeto_vecchia', 'carta_vecchia', 'carta_vecchia_muro']


def scrivi_elenco(elenco):
    """elementi.json; i pezzi dei NUOVI e degli SCALONI gia' scritti restano (il giro coi primi tre fogli non li
    rifa')"""
    p = os.path.join(ART, CART, 'elementi.json')
    if os.path.exists(p):
        vecchi = json.load(open(p))['elementi']
        for nome in list(NUOVI) + list(SCALONI) + ALTRI:
            if nome not in elenco and nome in vecchi and os.path.exists(os.path.join(ART, vecchi[nome]['file'])):
                elenco[nome] = vecchi[nome]
    with open(p, 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/casa_interni.py: non toccare a mano.', 'elementi': elenco},
                  f, indent=1)


def nuovi(fogli, prove=None, elementi=None):
    """i quadri e le scale dei fogli 65 e 66 (o gli scaloni del 67): staccati, alla scala del gioco, ricalcati
    insieme, nell'elenco"""
    elementi = NUOVI if elementi is None else elementi
    parti = taglia(fogli, elementi, MARGINE)
    pezzi, tela, R = ricalca_tutto(parti)
    p = os.path.join(ART, CART, 'elementi.json')
    elenco = json.load(open(p))['elementi']
    fatti = {}
    for nome, t in pezzi.items():
        t = rifinisci(t)
        ys, xs = np.nonzero(t[..., 3])
        t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        f = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        tipo = elementi[nome][3]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1],
                        'tipo': 'in_piedi' if tipo == 'buchi' else tipo}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    scrivi_elenco(elenco)
    if prove:
        os.makedirs(prove, exist_ok=True)
        Image.fromarray(tela).save(os.path.join(prove, 'tela_nuovi.png'))
        Image.fromarray(R).save(os.path.join(prove, 'tela_nuovi_ricalco.png'))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        foglio_prova(fatti, os.path.join(prove, 'pezzi_nuovi.png'), lei.crop((0, 0, 40, 74)) if lei.width > 40 else lei)
        Image.fromarray(R).save(os.path.join(prove, 'tela_ricalco.png'))
    return elenco


# ------------------------------------------------------------------------------------------------ l'atrio
# La prima stanza della casa: dalla scala del giardino si entra dalla porta in basso. Composta dai pezzi (non c'e' un
# disegno della stanza): in alto la parete di fondo (la cornice, la carta da parati viola, la boiserie), sul pavimento
# di marmo la passatoia viola fino ai ritratti di famiglia in fondo, fra le due colonne; la scala a sinistra, il camino
# spento, il pendolo, le finestre con le tende, le armature, i vasi. La vista e' la solita 3/4: i muri ai lati e quello
# davanti si vedono dall'alto, come una cornice scura.
ATRIO = {'nome': 'casa_atrio', 'W': 1024, 'H': 640, 'muro': 240, 'lato': 22, 'porta': (476, 548), 'seme': 11}
CORNICE = 14                      # la cornice in cima alla parete
# Lo scalone (v181, foglio 67, Bru: "devo poter salire le scale"): quello dritto, fino al pianerottolo con la porta
# del piano di sopra (chiusa, per ora), contro il muro di sinistra. Sta nella mappa e Lei ci cammina sopra: sul
# pianerottolo e sulla rampa fra le ringhiere. Righe e colonne del pezzo: 'dietro' dove il pianerottolo tocca il muro
# di fondo, 'davanti' il suo bordo, 'faccia' il fondo del suo spessore; 'alto' quanto sta sopra il pavimento (px sullo
# schermo). Sotto il bordo, ai lati della rampa, il pianerottolo poggia su una parete a pannelli (la boiserie).
# v182 (Bru: "togli le scale per adesso"): 'usa' False, lo scalone non c'e'; il resto resta pronto
SCALONE = {'usa': False, 'pezzo': 'scalone_porta', 'x': 22, 'dietro': 92, 'davanti': 160, 'faccia': 173, 'alto': 100,
           'pianerottolo': (10, 100, 288, 158),
           'rampa': [(104, 152), (194, 152), (218, 378), (82, 378)],
           # i due pilastrini in cima alla rampa (riquadri nel pezzo): pezzi a parte col piede alla loro base, cosi'
           # coprono Lei che passa dietro di loro sul pianerottolo (tagliati dal pezzo a ogni giro, non nell'editor)
           'pilastrini': {'sx': (80, 112, 100, 160), 'dx': (198, 112, 218, 160)}}
# Il camino al centro, in fondo alla passatoia, e sopra il ritratto di famiglia (v181, Bru: "il camino fallo centrale e
# sopra il ritratto di famiglia"; "nella prima sala d'entrata quello della famiglia, poi gli altri mano a mano che
# avanziamo"): il camino sporge dal muro di 22 px, il ritratto 4 px sopra la sua cappa
CAMINO = ('camino', 512, 22)
RITRATTO = 'ritratto_famiglia'
# A sinistra l'atrio e' aperto sul corridoio (v182, Bru: "se vai verso sinistra trovi il corridoio"): niente muro
# di lato fino a questa riga, il pavimento e la parete di fondo continuano fino al bordo
SINISTRA_APERTA = 540
# v203 (Bru: "nella grande casa dalla sala principale devi collegare il tappeto con la stanza a sinistra che ha il
# tappeto"): dalla passatoia di mezzo al bordo di sinistra un tratto della stessa passatoia, girata, sotto quella di
# mezzo; al bordo continua quella del corridoio (casa_corridoio: righe 322-403 al suo bordo destro, il centro 362
# portato nell'atrio dall'uscita, 264-540 -> 248-536). Il centro delle sue righe:
RACCORDO = 350
# e a destra sul salotto (casa_stanze.py: "Puoi creare il tutto e mettere dei placeholder nei punti dove ti serve
# qualcosa?"), allo stesso modo
DESTRA_APERTA = 540
# sulla parete (nella mappa): nome, x del centro, y della cima (notte.py ci cerca le finestre); simmetriche sul camino
# (v216, Bru: "every curtain same color": le tende della casa sono tutte viola, come la passatoia)
SUL_MURO = [('finestra_viola', 108, 44), ('finestra_viola', 334, 44), ('finestra_viola', 690, 44),
            ('finestra_viola', 916, 44)]
# in piedi (pezzi): nome, x del piede, y del piede, (largo, fondo) dell'ostacolo ai piedi, specchiato
IN_PIEDI = [('pendolo', 222, 246, (36, 8), False),
            ('vaso', 418, 292, (28, 10), False), ('vaso_2', 606, 292, (28, 10), False),
            # (v216, Bru: "remove the two armors on the upper right side")
            ('baule', 90, 566, (50, 10), False), ('libri', 336, 470, (30, 10), False),
            ('piedistallo_chiave', 768, 460, (40, 14), False), ('gabbia', 944, 560, (32, 10), False),
            # all'ingresso dal giardino, ai lati della porta in basso, due armature di ferro nero di fronte con lo
            # spadone (Bru, casa_armature.py; "all'entrata due con spade")
            ('armatura_ferro_spada', 452, 580, (24, 10), False), ('armatura_ferro_spada', 572, 580, (24, 10), False)]


# le tende di tutta la casa (v235, Bru: "dobbiamo omologare le finestre, metti tende a tutte"): i toni della finestra viola,
# dal buio al chiaro, per le tende dei disegni che erano d'un altro colore (la stoffa e il fregio)
STOFFA_VIOLA = np.array([(15, 0, 14), (35, 12, 25), (46, 25, 37), (48, 33, 50), (65, 41, 56), (78, 49, 72), (92, 60, 83),
                         (103, 68, 99), (115, 78, 104), (140, 97, 131)])
FREGIO_VIOLA = np.array([(58, 41, 27), (88, 58, 57), (122, 80, 82), (134, 98, 94), (140, 108, 88), (156, 122, 121),
                         (169, 129, 110), (188, 166, 141), (216, 191, 166)])


def su_scala(col, scala, k):
    """i colori, per luminosita' (per k), al tono piu' vicino della scala"""
    lu = np.array([0.3, 0.59, 0.11])
    return scala[np.abs((col @ lu * k)[:, None] - (scala @ lu)[None]).argmin(1)]


def senza_briciole(a):
    """v235: via i puntini neri rimasti attorno a un pezzo ritagliato (il bastone e il davanzale della finestra viola)"""
    a = a.copy()
    vicini = lambda p: (np.pad(p, 1)[:-2, 1:-1].astype(int) + np.pad(p, 1)[2:, 1:-1] + np.pad(p, 1)[1:-1, :-2]
                        + np.pad(p, 1)[1:-1, 2:])
    for _ in range(3):
        op = a[..., 3] > 127
        a[op & (vicini(op) < 4) & (a[..., :3] @ np.array([0.3, 0.59, 0.11]) < 27)] = 0
    op = a[..., 3] > 127
    a[op & (vicini(op) <= 1)] = 0
    return a


def _carica(el, nome):
    return np.asarray(Image.open(os.path.join(ART, el[nome]['file'])).convert('RGBA'))


def _metti(M, t, x0, y0):
    """incolla un pezzo RGBA (pixel pieni) nella mappa RGB"""
    h, w = t.shape[:2]
    X0, Y0 = max(0, x0), max(0, y0)
    X1, Y1 = min(M.shape[1], x0 + w), min(M.shape[0], y0 + h)
    if X1 <= X0 or Y1 <= Y0:
        return
    q = t[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = q[..., 3] > 127
    M[Y0:Y1, X0:X1][a] = q[..., :3][a]


def _tessera(M, t, x0, y0, x1, y1, specchia=True):
    """riempie il rettangolo con la tessera; le copie vicine specchiate (niente cuciture: la carta e' simmetrica)"""
    h, w = t.shape[:2]
    for j, y in enumerate(range(y0, y1, h)):
        for i, x in enumerate(range(x0, x1, w)):
            q = t
            if specchia and i % 2: q = q[:, ::-1]
            if specchia and j % 2: q = q[::-1]
            q = q[:min(h, y1 - y), :min(w, x1 - x)]
            M[y:y + q.shape[0], x:x + q.shape[1]] = q[..., :3]


# I muri ai lati e davanti (v216, Bru: "repeat the wall pattern on the other walls"): il disegno della parete di fondo
# in piccolo attorno alla stanza, come nel disegno di Bru del corridoio delle macerie (casa_macerie): dal pavimento in
# fuori la boiserie bassa coi suoi pannellini, il listello, la carta da parati, il listello alto, la cornice; gli angoli
# a 45 gradi. Lo spessore in pixel:
MURI = 54


def dentro_muri(H, W, varchi):
    """il pavimento con la parete di fondo: attorno corrono i muri. varchi: 'sinistra', 'destra' (righe aperte, dalla
    parete di fondo a dove il muro riprende), 'sotto' (colonne aperte nel muro davanti). Lo usa anche notte.py"""
    m = np.zeros((H, W), bool)
    m[:H - MURI, MURI:W - MURI] = True
    if 'sinistra' in varchi:
        m[:varchi['sinistra'][1], :MURI] = True
    if 'destra' in varchi:
        m[:varchi['destra'][1], W - MURI:] = True
    if 'sotto' in varchi:
        m[H - MURI:, varchi['sotto'][0]:varchi['sotto'][1]] = True
    return m


def muri_carta(M, varchi, el, carta, toni):
    """dipinge i muri attorno alla stanza; toni = (scuro, medio, chiaro) del legno"""
    pavimento = dentro_muri(M.shape[0], M.shape[1], varchi)
    scuro, medio, chiaro = toni
    d = cv2.distanceTransform((~pavimento).astype(np.uint8), cv2.DIST_C, 3).astype(int)     # 1 = accanto al pavimento
    P = np.pad(d, 1, mode='edge')
    di_lato = np.abs(P[1:-1, 2:] - P[1:-1, :-2]) > np.abs(P[2:, 1:-1] - P[:-2, 1:-1])       # il muro corre in verticale
    H, W = d.shape
    Y, X = np.mgrid[:H, :W]
    lungo = np.where(di_lato, Y, X)
    bois = _carica(el, 'boiserie')[..., :3]
    cella = _carica(el, carta)[..., :3]
    la, lb = _carica(el, 'listello_alto')[..., :3], _carica(el, 'listello')[..., :3]
    # gli strati, da 1 in fuori: 19 righe della boiserie (dallo zoccolo alla riga chiara sopra i pannellini), 4 del
    # listello, 18 di carta, 4 del listello alto, 9 di cornice
    strati = [(bois, 64 - k) for k in range(19)] + [(lb, r) for r in (5, 3, 1, 0)] + [None] * 18 + \
        [(la, r) for r in (6, 4, 1, 0)] + [scuro, chiaro, chiaro] + [medio] * 4 + [scuro] * 2
    assert len(strati) == MURI
    for k, st in enumerate(strati, 1):
        q = d == k
        if st is None:
            M[q] = cella[Y[q] % cella.shape[0], X[q] % cella.shape[1]]
        elif isinstance(st, tuple):
            M[q] = st[0][st[1], lungo[q] % st[0].shape[1]]
        else:
            M[q] = st
    M[d > MURI] = scuro
    M[d == 1] = scuro                                    # il filo scuro dove il muro tocca il pavimento


def riduci_colori(M, massimo=250):
    """al piu' 'massimo' colori (l'editor tiene 254 colori per scena): i pezzi vengono da ricalchi diversi, coi loro
    toni quasi uguali; si unisce ogni volta la coppia piu' vicina (Lab), il piu' raro nel piu' usato. Nell'atrio di
    v181: 48 unioni, deltaE al piu' 2,2 (non si vede)"""
    cols, inv, cnt = np.unique(M.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    if len(cols) <= massimo:
        return M
    lab = cv2.cvtColor(cols.reshape(1, -1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
    lab[:, 0] *= 100 / 255
    lab[:, 1:] -= 128
    D = np.sqrt(((lab[:, None] - lab[None]) ** 2).sum(-1))
    np.fill_diagonal(D, 1e9)
    cnt = cnt.astype(float)
    dove = np.arange(len(cols))
    vivi = list(range(len(cols)))
    while len(vivi) > massimo:
        sub = D[np.ix_(vivi, vivi)]
        i, j = np.unravel_index(np.argmin(sub), sub.shape)
        a, b = vivi[i], vivi[j]
        if cnt[a] > cnt[b]:
            a, b = b, a
        cnt[b] += cnt[a]
        dove[dove == a] = b
        vivi.remove(a)
    return cols[dove[inv.reshape(-1)]].reshape(M.shape).astype(np.uint8)


def guscio(el, A):
    """pavimento di lastre e parete di fondo dell'atrio, senza tappeti, mobili e muri attorno: li usa anche la stanza
    dello scalone di pietra (casa_scale.py). Torna la mappa e i toni (scuro, medio, chiaro) del legno"""
    W, H, muro, lato = A['W'], A['H'], A['muro'], A['lato']
    rng = np.random.default_rng(A['seme'])
    M = np.zeros((H, W, 3), np.uint8)
    # il pavimento: le lastre di marmo, una per casella a caso (poche con la polvere), girate a caso
    ls = np.asarray(Image.open(os.path.join(ART, el['lastre']['file'])).convert('RGB'))
    c = el['lastre']; L = c['lato']; P = c['passo']
    tutte = [ls[:, k * L:(k + 1) * L] for k in range(c['n'])]
    pulite, polvere = tutte[:c['pulite']], tutte[c['pulite']:]
    pix = ls.reshape(-1, 3)
    lum = pix @ np.array([0.3, 0.59, 0.11])
    fuga = pix[np.argsort(lum)[len(lum) // 40]]                 # la fuga: fra i toni piu' scuri delle lastre
    M[:] = fuga
    for j in range((H - muro) // P + 1):
        for i in range((W - lato) // P + 1):
            q = polvere if rng.random() < 0.3 else pulite
            t = q[rng.integers(len(q))]
            t = np.rot90(t, rng.integers(4))
            x, y = lato + i * P + 1, muro + j * P + 1
            M[y:y + L, x:x + L] = t[:max(0, min(L, H - y)), :max(0, min(L, W - x))]
    # a sinistra, dove l'atrio e' aperto sul corridoio, una colonna di lastre in piu' (tagliata al bordo)
    for j in range((H - muro) // P + 1):
        q = polvere if rng.random() < 0.3 else pulite
        t = np.rot90(q[rng.integers(len(q))], rng.integers(4))
        y = muro + j * P + 1
        x = lato - P + 1
        M[y:y + L, 0:x + L] = t[:max(0, min(L, H - y)), -x:]
    # la parete di fondo: la cornice, il listello, il damascato (la sua cella ripetuta), il listello basso, la boiserie
    # (tre pannelli per tessera, ogni tanto quella con la carta strappata); qualche strappo nella carta
    cella = _carica(el, 'carta_cella')[..., :3]
    la, lb = _carica(el, 'listello_alto')[..., :3], _carica(el, 'listello')[..., :3]
    bois, bois_v = _carica(el, 'boiserie')[..., :3], _carica(el, 'boiserie_viola')[..., :3]
    hb = bois.shape[0]
    y_la, y_lb = CORNICE, muro - hb - lb.shape[0]
    for x in range(0, W, la.shape[1]):
        M[y_la:y_la + la.shape[0], x:x + la.shape[1]] = la[:, :W - x]
        M[y_lb:y_lb + lb.shape[0], x:x + lb.shape[1]] = lb[:, :W - x]
    y0c = y_la + la.shape[0]
    ch, cw = cella.shape[:2]
    for y in range(y0c, y_lb, ch):
        for x in range(0, W, cw):
            M[y:min(y_lb, y + ch), x:x + cw] = cella[:min(ch, y_lb - y), :W - x]
    for x in range(0, W, bois.shape[1]):
        t = bois_v if rng.random() < 0.3 else bois
        M[muro - hb:muro, x:x + t.shape[1]] = t[:, :W - x]
    strappi = sorted(k for k in el if k.startswith('strappo_'))
    for k in range(7):
        t = _carica(el, strappi[rng.integers(len(strappi))])
        if rng.random() < 0.5: t = t[:, ::-1]
        x = int(rng.integers(lato, W - lato - t.shape[1]))
        y = int(rng.integers(y0c, max(y0c + 1, y_lb - t.shape[0] + 1)))
        _metti(M, t, x, y)
    legno = bois.reshape(-1, 3)
    ll = legno @ np.array([0.3, 0.59, 0.11])
    scuro, medio, chiaro = (legno[np.argsort(ll)[int(len(ll) * f)]] for f in (0.04, 0.3, 0.7))
    M[:CORNICE] = medio
    M[CORNICE - 3:CORNICE - 1] = chiaro                         # il listello della cornice, preso dalla luce
    M[CORNICE - 1] = scuro
    M[:4] = scuro
    return M, (scuro, medio, chiaro)


def atrio(el, prove=None):
    A = ATRIO
    W, H, muro, lato = A['W'], A['H'], A['muro'], A['lato']
    M, (scuro, medio, chiaro) = guscio(el, A)
    bois = _carica(el, 'boiserie')[..., :3]
    hb = bois.shape[0]
    # la passatoia dalla galleria dei ritratti alla porta: il suo tratto di mezzo (le estremita' sono sfrangiate), una
    # copia dritta e una capovolta (niente cuciture)
    p = _carica(el, 'passatoia')
    mezzo = p[16:-16]
    oriz = np.rot90(mezzo)                                      # il tratto verso il corridoio, dal mezzo al bordo
    x, k = W // 2, 0
    while x > 0:
        q = oriz if k % 2 == 0 else oriz[:, ::-1]
        _metti(M, q, x - q.shape[1], RACCORDO - q.shape[0] // 2)
        x -= q.shape[1]; k += 1
    # v215 (Bru: "fai il tappeto che va verso sinistra qua", con la freccia verso destra): lo stesso fino al salotto,
    # girato dall'altra parte (gli strappi in basso: non e' la copia allo specchio di quello di sinistra)
    oriz = np.rot90(mezzo, -1)
    x, k = W // 2, 0
    while x < W:
        q = oriz if k % 2 == 0 else oriz[:, ::-1]
        _metti(M, q, x, RACCORDO - q.shape[0] // 2)
        x += q.shape[1]; k += 1
    y = muro
    k = 0
    while y < H:
        q = mezzo if k % 2 == 0 else mezzo[::-1]
        _metti(M, q, W // 2 - q.shape[1] // 2, y)
        y += q.shape[0]; k += 1
    for nome, x, y in SUL_MURO:
        t = _carica(el, nome)
        _metti(M, t, x - t.shape[1] // 2, y)
    # il ritratto di famiglia sopra la cappa del camino
    cam = el[CAMINO[0]]
    cam_y = muro + CAMINO[2]
    q = _carica(el, RITRATTO)
    _metti(M, q, CAMINO[1] - q.shape[1] // 2, cam_y - cam['h'] + 1 - 4 - q.shape[0])
    # lo scalone: prima la parete a pannelli sotto il bordo del pianerottolo, poi il pezzo (si cammina sopra)
    S_ = SCALONE
    sc = el[S_['pezzo']]
    sx0, sy0 = S_['x'], muro - S_['alto'] - S_['dietro']
    terra = muro + S_['davanti'] - S_['dietro']             # il pavimento sotto il bordo del pianerottolo
    for x in (range(sx0, sx0 + sc['w'], bois.shape[1]) if S_['usa'] else []):
        y = terra
        while y > sy0 + S_['faccia']:
            y0 = max(sy0 + S_['faccia'], y - hb)
            M[y0:y, x:min(x + bois.shape[1], sx0 + sc['w'])] = bois[hb - (y - y0):, :min(bois.shape[1], sx0 + sc['w'] - x)]
            y -= hb
    if S_['usa']:
        _metti(M, _carica(el, S_['pezzo']), sx0, sy0)
    # i muri ai lati (sotto i passaggi) e quello davanti, col disegno della parete di fondo
    p0, p1 = A['porta']
    varchi = {'sinistra': (muro, SINISTRA_APERTA), 'destra': (muro, DESTRA_APERTA), 'sotto': (p0, p1)}
    muri_carta(M, varchi, el, 'carta_cella', (scuro, medio, chiaro))
    # i pezzi in piedi: il camino, i pilastrini dello scalone, poi gli altri
    pezzi, ostacoli = [[cam['file'], CAMINO[1], cam_y, cam['w'] // 2, cam['h'] - 1]], []
    ostacoli.append((CAMINO[1] - 70, cam_y - 10, CAMINO[1] + 70, cam_y + 3))
    tutto = _carica(el, S_['pezzo'])
    os.makedirs(os.path.join(ART, CART, 'parti'), exist_ok=True)
    pilastrini = []
    for lato_p, (x0, y0, x1, y1) in (S_['pilastrini'].items() if S_['usa'] else []):
        f = CART + 'parti/%s_pilastrino_%s.png' % (S_['pezzo'], lato_p)
        Image.fromarray(tutto[y0:y1, x0:x1]).save(os.path.join(ART, f))
        pezzi.append([f, sx0 + (x0 + x1) // 2, sy0 + y1 - 1, (x1 - x0) // 2, y1 - y0 - 1])
        pilastrini.append((sx0 + x0 + 3, sy0 + y1 - 8, sx0 + x1 - 3, sy0 + y1 + 2))
    for nome, x, y, osta, spec in IN_PIEDI:
        e = el[nome]
        f = e['file']
        if spec:
            f = f.replace('.png', '_specchio.png')
            Image.fromarray(_carica(el, nome)[:, ::-1]).save(os.path.join(ART, f))
        pezzi.append([f, x, y, e['w'] // 2, e['h'] - 1])
        if osta:
            w_, d_ = osta
            ostacoli.append((x - w_ // 2, y - d_, x + w_ // 2, y + 3))
    # dove si cammina: il pavimento dentro i muri, fuori dalla porta in basso; non la scala (chiusa, per ora) ne' i
    # piedi delle cose
    ok = np.zeros((H, W), bool)
    ok[muro + 8:H - MURI - 2, MURI + 4:W - MURI - 4] = True
    ok[muro + 8:SINISTRA_APERTA - 4, :MURI + 4] = True        # verso il corridoio
    ok[muro + 8:DESTRA_APERTA - 4, W - MURI - 4:] = True      # verso il salotto
    ok[H - MURI - 4:, p0 + 6:p1 - 6] = True
    # lo scalone: niente pavimento sotto il pianerottolo ne' accanto alla rampa (Lei non ci sta dietro), poi il
    # pianerottolo e la rampa
    if S_['usa']:
        piena = np.zeros((H, W), bool)
        piena[sy0:sy0 + sc['h'], sx0:sx0 + sc['w']] = _carica(el, S_['pezzo'])[..., 3] > 0
        ok[:terra + 6, :sx0 + sc['w'] + 6] = False
        vicino = ndimage.binary_dilation(piena, structure=np.ones((3, 3)), iterations=22)
        ok[vicino & (np.arange(H)[:, None] < sy0 + sc['h'] + 4)] = False
        x0p, y0p, x1p, y1p = S_['pianerottolo']
        ok[sy0 + y0p:sy0 + y1p, sx0 + x0p:sx0 + x1p] = True
        rampa = np.zeros((H, W), np.uint8)
        cv2.fillPoly(rampa, [np.array([(sx0 + x, sy0 + y) for x, y in S_['rampa']], np.int32)], 1)
        ok |= rampa.astype(bool) & (np.arange(H)[:, None] < H - lato - 2)
    for x0, y0, x1, y1 in pilastrini:
        ok[y0:y1, x0:x1] = False
    for x0, y0, x1, y1 in ostacoli:
        ok[max(0, y0):y1, max(0, x0):x1] = False
    M = riduci_colori(M)
    Image.fromarray(M).save(os.path.join(ART, A['nome'] + '.png'))
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, A['nome'] + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, A['nome'] + '_prato.png'))
    nota = 'Scritto da strumenti/livelli/casa_interni.py: non toccare a mano.'
    with open(os.path.join(ART, A['nome'] + '_fiori.json'), 'w') as f:
        json.dump({'_nota': nota, 'fiori': []}, f)
    with open(os.path.join(ART, A['nome'] + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': nota, 'pezzi': pezzi}, f)
    meta = {'_nota': "L'atrio della grande casa, fatto da strumenti/livelli/casa_interni.py coi pezzi dei fogli di Bru: "
                     "dalla scala del giardino si entra dalla porta in basso.",
            'nome': "L'atrio della grande casa", 'mappa': A['nome'] + '.png', 'scala': 1, 'pixel': 1,
            'ingrandimento': 2, 'pezzi': A['nome'] + '_pezzi.json', 'passi': A['nome'] + '_passi.png',
            'prato': A['nome'] + '_prato.png', 'fiori': A['nome'] + '_fiori.json', 'limiti': [0, 0, W, H],
            'partenza': [512, 590], 'verso': [0, -1], 'nuvole': False, 'grotta': True,
            'interno': {'muro': muro, 'finestre': [[el[n]['file'], x - el[n]['w'] // 2, y] for n, x, y in SUL_MURO
                                                   if n.startswith('finestra')], 'varchi': varchi},
            'stanze': ([{'nome': 'Lo scalone', 'rett': [sx0, sy0, sx0 + sc['w'], sy0 + sc['h'] + 8]}] if S_['usa'] else []) +
                      [{'nome': 'Il camino', 'rett': [CAMINO[1] - 90, muro, CAMINO[1] + 90, muro + 70]},
                       {'nome': "L'atrio della grande casa", 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, A['nome'] + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        s = Image.fromarray(M).convert('RGBA')
        for pz_ in sorted(pezzi, key=lambda q: q[2]):
            t = Image.open(os.path.join(ART, pz_[0])).convert('RGBA')
            s.alpha_composite(t, (pz_[1] - pz_[3], pz_[2] - pz_[4]))
        s.convert('RGB').save(os.path.join(prove, 'atrio.png'))
        v = np.asarray(s.convert('RGB')).copy()
        v[~ok] = (v[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, 'atrio_passi.png'))
    print('atrio', (W, H), 'pezzi', len(pezzi), 'passi', int(ok.sum()))


def main():
    if sys.argv[1] == '--scaloni':               # gli scaloni rifatti (foglio 67), poi la stanza
        fogli = [np.asarray(Image.open(sys.argv[2]).convert('RGB'))]
        prove = sys.argv[3] if len(sys.argv) > 3 else None
        el = nuovi(fogli, prove, SCALONI)
        atrio(el, prove)
        return
    if sys.argv[1] == '--nuovi':                 # i quadri e le scale (fogli 65 e 66), poi la stanza
        fogli = [np.asarray(Image.open(p).convert('RGB')) for p in sys.argv[2:4]]
        prove = sys.argv[4] if len(sys.argv) > 4 else None
        el = nuovi(fogli, prove)
        atrio(el, prove)
        return
    if sys.argv[1] == '--atrio':                 # solo la stanza, dai pezzi gia' scritti (senza i fogli)
        el = json.load(open(os.path.join(ART, CART, 'elementi.json')))['elementi']
        atrio(el, sys.argv[2] if len(sys.argv) > 2 else None)
        return
    fogli = [np.asarray(Image.open(p).convert('RGB')) for p in sys.argv[1:4]]
    prove = sys.argv[4] if len(sys.argv) > 4 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    parti = taglia(fogli)
    bianche, nere = caselle(fogli[1])
    for k, c in enumerate(bianche):
        parti['casella_b%02d' % k] = (c, np.ones(c.shape[:2], bool))
    for k, c in enumerate(nere):
        parti['casella_n%02d' % k] = (c, np.ones(c.shape[:2], bool))
    for k, c in enumerate(lastre(fogli[0])):
        parti['lastra_%02d' % k] = (c, np.ones(c.shape[:2], bool))
    for k, c in enumerate(griglia(fogli[1], PARQUET)):
        parti['parquet_%02d' % k] = (c, np.ones(c.shape[:2], bool))
    for k, c in enumerate(griglia(fogli[1], LASTRICATO)):
        parti['lastricato_%02d' % k] = (c, np.ones(c.shape[:2], bool))
    pezzi, tela, R = ricalca_tutto(parti)
    pezzi['finestra_viola'] = senza_briciole(pezzi['finestra_viola'])
    if prove:
        Image.fromarray(tela).save(os.path.join(prove, 'tela.png'))
        Image.fromarray(R).save(os.path.join(prove, 'tela_ricalco.png'))
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        foglio_prova({k: v for k, v in pezzi.items() if not k.startswith(('casella', 'lastra', 'parquet_', 'lastricato_'))},
                     os.path.join(prove, 'pezzi.png'),
                     lei.crop((0, 0, 40, 74)) if lei.width > 40 else lei)
    el = scrivi_pezzi(pezzi)
    atrio(el, prove)


if __name__ == '__main__':
    main()
