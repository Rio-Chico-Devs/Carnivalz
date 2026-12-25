"""Il Vuoto Ardente, la campagna di Jerah: il livello finale (data/events.json, docs/mappe.md "Il Vuoto Ardente").
Dicembre 2026, Bru: "Cominciamo a creare anche il complesso industriale e il livello finale". Il gioco lo racconta a
scelte, senza mappa: i luoghi sono quelli delle sue scene, nell'ordine del percorso. "Davanti a te un deserto che
brucia di una luce rossa che non viene dal sole. All'orizzonte, una plaza de toros in fiamme": le dune (la
biglietteria rovesciata), l'arroyo secco (la lanterna che pulsa) e il carro ribaltato, il sentiero delle torce di
ferro nero, il piazzale davanti alla plaza (i cactus, i sombreros bruciati sui pali, il Fomentado), il patio delle
cuadrillas sotto le gradinate (il toril, la sala degli specchi, il carro illuminato del vecchio proprietario del
teatro), la giostra dei cavalli da picador, il banco di gioco, il proscenio sotto l'arco del ruedo (il falo'), il
tablao (le rose e le fiamme, il giocoliere, la botola), il callejon dietro la barrera, le travi di ferro nero e il
ruedo, dove aspetta Jerah. La pianta in pixel e' nostra. Fuori la luce rossa e' nei toni stessi (sabbia, terra
crepata); sotto le gradinate e nei carri e' buio, con la luce del fuoco. Tutto il resto sono segnaposto numerati:
149-190, la lista in vuoto_segnaposto.json. Usa il costruttore di squarcio.py.

  /usr/bin/python3 -I strumenti/livelli/vuoto_ardente.py [cartella_anteprime]       (20 s)
"""
import os
import sys

import numpy as np
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_stanze as cs                         # noqa: E402
import meridia as md                             # noqa: E402
import squarcio as sq                            # noqa: E402

NOTA = 'Scritto da strumenti/livelli/vuoto_ardente.py: non toccare a mano.'

SEGNAPOSTO = {
    149: ("La plaza all'orizzonte", "all'orizzonte la plaza de toros in fiamme, il cielo rosso", 1024, 200, 'muro'),
    150: ('Biglietteria', 'la biglietteria da corrida rovesciata, mezza sepolta nella sabbia', 140, 90, 'in_piedi'),
    151: ('Monete', 'monete sparse nella sabbia (per terra)', 28, 14, 'terra'),
    152: ('Razione', 'la razione ancora sigillata', 20, 16, 'in_piedi'),
    153: ('Lanterna', 'la lanterna spenta che pulsa come un cuore', 20, 28, 'in_piedi'),
    154: ('Carro ribaltato', 'il carro da mercante ribaltato', 200, 110, 'in_piedi'),
    155: ('Carico sparso', 'il carico sparso nella sabbia (per terra)', 64, 26, 'terra'),
    156: ('Torcia', 'torcia di ferro nero che si accende al tuo passaggio', 16, 64, 'in_piedi'),
    157: ('La plaza de toros', 'le mura della plaza de toros e la porta grande (la facciata)', 1024, 220, 'muro'),
    158: ('Cactus', 'cactus alto come un uomo', 40, 90, 'in_piedi'),
    159: ('Sombrero', 'sombrero bruciato appeso a un palo', 30, 80, 'in_piedi'),
    160: ('Fomentado', 'il Fomentado in maschera di toro, a braccia aperte (il nemico)', 64, 80, 'in_piedi'),
    161: ('Arcata', 'arcata sotto le gradinate', 160, 150, 'muro'),
    162: ('Sala specchi', "l'ingresso della sala degli specchi, ancora accesa", 120, 150, 'muro'),
    163: ('Il carro', 'il carro con la lampada alla finestra (la porta davanti)', 220, 130, 'in_piedi'),
    164: ('Sbarre', 'le sbarre del toril smontate pezzo per pezzo (per terra)', 130, 40, 'terra'),
    165: ('Attrezzi', 'la cassa degli attrezzi', 60, 36, 'in_piedi'),
    166: ('Petardo', 'un petardo del vecchio spettacolo pirotecnico', 12, 20, 'in_piedi'),
    167: ('Specchio', 'specchio che riflette i mondi che non ci sono piu\'', 100, 130, 'muro'),
    168: ('Specchio in piedi', 'specchio in piedi', 60, 110, 'in_piedi'),
    169: ('Scheggia', 'la scheggia che luccica', 10, 14, 'in_piedi'),
    170: ('Il vecchio', 'il vecchio proprietario del teatro (Raphael, il genio del teatro)', 40, 74, 'in_piedi'),
    171: ('Lampada', 'la lampada alla finestra', 60, 60, 'muro'),
    172: ('Tavolino', 'il tavolino con la bevanda', 60, 44, 'in_piedi'),
    173: ('La giostra', 'la giostra dei cavalli da picador che gira da sola, a luci spente', 300, 200, 'in_piedi'),
    174: ('Banco di gioco', 'il banco: tre bersagli di latta, la pistola a spuntoni incatenata', 260, 110, 'in_piedi'),
    175: ('Premi', 'i premi che nessuno ha mai vinto', 240, 90, 'muro'),
    176: ('Toro di pezza', 'il toro di pezza con un occhio solo', 24, 24, 'in_piedi'),
    177: ("Arco del ruedo", "l'arco d'ingresso al ruedo", 400, 220, 'muro'),
    178: ('Falo', "il falo' (lo accendi tu)", 48, 40, 'in_piedi'),
    179: ('Rose e fiamme', 'il cumulo di rose e fiamme sul tablao', 120, 80, 'in_piedi'),
    180: ('Il giocoliere', 'il giocoliere che si alza dalle fiamme (il nemico)', 40, 78, 'in_piedi'),
    181: ('Botola', 'la botola del tablao (si scardina: sotto, il callejon)', 56, 36, 'terra'),
    182: ('Drappi', 'corde e drappi bruciacchiati', 220, 140, 'muro'),
    183: ('La barrera', 'la barrera di legno rosso e giallo del ruedo', 1280, 60, 'muro'),
    185: ('Scala a pioli', 'scala a pioli (per terra)', 40, 100, 'terra'),
    186: ("L'ultimo drappo", "l'ultimo drappo, verso il ruedo", 80, 150, 'muro'),
    187: ('Medaglia', 'la medaglia della vecchia plaza', 14, 14, 'in_piedi'),
    188: ('Gradinate', 'le gradinate in fiamme tutto attorno al ruedo', 900, 180, 'muro'),
    189: ('Jerah', 'Jerah, la fonte (il boss finale)', 72, 90, 'in_piedi'),
    190: ('Corda', 'la corda che scende dalle travi', 20, 150, 'in_piedi'),
}
cs.SEGNAPOSTO.update(SEGNAPOSTO)

# i colori sotto la luce rossa che non viene dal sole (toni piatti, luce da in alto a sinistra)
V = {
    'sabbia': [(122, 62, 50), (156, 82, 60), (186, 104, 72), (212, 132, 90)],      # profonda, ombra, base, cresta
    'crepata': (150, 84, 64), 'crepa': (100, 52, 44), 'crepa_luce': (174, 102, 76),
    'pietra': [(140, 82, 66), (128, 74, 60)], 'pietra_fuga': (96, 54, 46), 'pietra_luce': (160, 96, 76),
    'assi': (118, 62, 44), 'assi_luce': (146, 82, 58), 'assi_giunto': (82, 42, 32), 'nodo': (96, 50, 38),
    'battuta': [(110, 64, 50), (98, 56, 46)],
    'arena': [(204, 126, 84), (190, 114, 76)], 'arena_riga': (228, 156, 110),
    'vuoto': (22, 9, 11), 'brace_px': (150, 54, 34),
    'adobe': (158, 86, 66), 'adobe_luce': (176, 100, 76), 'adobe_ombra': (124, 64, 52), 'trave': (64, 34, 28),
    'trave_luce': (96, 54, 42), 'legno_muro': (104, 56, 40), 'legno_giunto': (72, 38, 30),
    'legno_luce': (130, 72, 50),
    'barrera': (166, 46, 40), 'barrera_ombra': (120, 32, 30), 'barrera_oro': (206, 158, 62),
    'gradinate': (84, 38, 34), 'gradinate_luce': (110, 50, 42),
    'ferro': (38, 34, 38), 'ferro_luce': (70, 62, 66), 'ferro_ombra': (24, 20, 24), 'rivetto': (96, 86, 88),
    # per il costruttore di squarcio.py
    'bordo': (44, 22, 20), 'bordo_filo': (100, 54, 44), 'buio': (20, 9, 10), 'muro': (124, 64, 52),
    'muro_luce': (158, 86, 66), 'lamiera_luce': (146, 82, 58), 'lamiera_giunto': (82, 42, 32),
}
TINTE = {'fuoco': [255, 140, 70], 'brace': [255, 92, 56], 'lume': [255, 206, 150]}  # noqa: E501
CALDO = [120, 74, 62]             # il buio caldo sotto le gradinate


def campo(rng, H, W, passo):
    g = np.random.default_rng(int(rng.integers(1 << 30))).random((H // passo + 4, W // passo + 4))
    return ndimage.gaussian_filter(ndimage.zoom(g, passo, order=3)[:H, :W], passo / 8)


def sabbia(M, m, rng):
    """le dune: due toni di pendio a chiazze larghe, e le increspature del vento (la cresta un tono piu' chiara, sotto
    un pixel un tono piu' scuro)"""
    H, W = m.shape
    T = V['sabbia']
    q = campo(rng, H, W, 120)
    idx = np.where(q < np.quantile(q, 0.4), 1, 2)
    yy, xx = np.mgrid[0:H, 0:W]
    r = (yy + 7 * np.sin(xx / 41.0 + yy / 173.0) + 3 * np.sin(xx / 17.0)) % 23
    cresta = r < 1
    sotto = (r >= 1) & (r < 2)
    out = np.where(cresta, idx + 1, np.where(sotto, idx - 1, idx))
    T = np.array(T, np.uint8)
    M[m] = T[np.clip(out, 0, 3)][m]


def crepata(M, m, rng):
    """la terra crepata dell'arroyo: le zolle (celle intorno a semi a caso), la crepa scura e sotto il filo di luce"""
    H, W = m.shape
    semi = np.zeros((H, W), bool)
    n = int(m.sum() / 2200) + 4
    semi[rng.integers(0, H, n), rng.integers(0, W, n)] = True
    _, (iy, ix) = ndimage.distance_transform_edt(~semi, return_indices=True)
    lab = iy * W + ix
    crepa = (lab != np.roll(lab, 1, 0)) | (lab != np.roll(lab, 1, 1))
    M[m] = V['crepata']
    M[m & np.roll(crepa, 1, 0) & ~crepa] = V['crepa_luce']
    M[m & crepa] = V['crepa']


def pietra(M, m, rng):
    """le lastre di pietra del patio: file di 32, lastre di 48 sfalsate, due toni, la fuga scura e il filo di luce"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    fila = yy // 32
    sx = (xx + (fila % 2) * 24) // 48
    tono = (sx * 7 + fila * 13) % 3 == 0
    M[m] = V['pietra'][0]
    M[m & tono] = V['pietra'][1]
    fuga = ((yy % 32) == 0) | (((xx + (fila % 2) * 24) % 48) == 0)
    M[m & ((yy % 32) == 1) & ~fuga] = V['pietra_luce']
    M[m & fuga] = V['pietra_fuga']


def assi(M, m, rng):
    """le assi di legno: file di 12, le teste sfalsate, la riga di luce in cima, qualche nodo"""
    H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    fila = yy // 12
    off = (fila * 53) % 120
    M[m] = V['assi']
    M[m & ((yy % 12) == 1)] = V['assi_luce']
    M[m & ((yy % 12) == 0)] = V['assi_giunto']
    M[m & (((xx + off) % 120) == 0)] = V['assi_giunto']
    for _ in range(int(m.sum() / 6000)):
        ys, xs = np.nonzero(m)
        i = rng.integers(len(ys)); y, x = ys[i], xs[i]
        if (y % 12) in (4, 5, 6, 7) and x + 3 < W:
            M[y:y + 2, x:x + 3] = V['nodo']


def battuta(M, m, rng):
    H, W = m.shape
    q = campo(rng, H, W, 64)
    M[m] = V['battuta'][0]
    M[m & (q < np.quantile(q, 0.35))] = V['battuta'][1]


def vuoto(M, m, rng):
    """il vuoto sotto le travi: rosso-nero, qualche brace lontana"""
    M[m] = V['vuoto']
    ys, xs = np.nonzero(m)
    for i in rng.integers(0, len(ys), int(m.sum() / 1800)):
        M[ys[i], xs[i]] = V['brace_px']


MATERIALI = {'sabbia': sabbia, 'crepata': crepata, 'pietra': pietra, 'assi': assi, 'battuta': battuta,
             'vuoto': vuoto, 'lamiera': assi, 'cemento': lambda M, m, rng, olio=0: pietra(M, m, rng)}


def parete(M, S):
    """la parete di fondo: l'adobe sotto le gradinate (le travi scure in cima, lo zoccolo, le toppe d'intonaco, le
    crepe) o le assi di un carro e di un teatro"""
    h, W = S['parete'], S['W']
    rng = np.random.default_rng(77 + S['seme'])
    P = M[:h]
    if S.get('muro') == 'legno':
        xx = np.arange(W)[None, :].repeat(h, 0)
        P[:] = V['legno_muro']
        P[(xx % 24) == 0] = V['legno_giunto']
        P[(xx % 24) == 1] = V['legno_luce']
        P[:14] = V['trave']; P[13] = V['trave_luce']
    else:
        P[:] = V['adobe']
        for _ in range(int(W * h / 9000)):                  # toppe d'intonaco piu' chiare
            x, y = rng.integers(0, W - 40), rng.integers(24, max(25, h - 40))
            w, hh = rng.integers(24, 70), rng.integers(10, 26)
            P[y:y + hh, x:x + w] = V['adobe_luce']
        m = np.zeros((h, W), bool); m[24:h - 18] = True
        md.crepe(P, m, rng, int(W / 200) + 2, V['adobe_ombra'])
        P[:20] = V['trave']; P[18:20] = V['trave_luce']
        for x in range(0, W, 96):                           # le travi delle gradinate sopra, di testa
            P[:20, x:x + 10] = V['trave_luce']; P[:20, x + 10:x + 12] = V['adobe_ombra']
    P[h - 16:] = V['adobe_ombra'] if S.get('muro') != 'legno' else V['legno_giunto']
    P[h - 16] = V['adobe_luce'] if S.get('muro') != 'legno' else V['legno_luce']
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)


# ---------------------------------------------------------------- i luoghi fatti a mano
def tablao(M, cammina, S, rng):
    """il tablao: il palco di assi chiare con la faccia davanti piu' scura e i gradini in mezzo"""
    x0, y0, x1, y1 = S['tablao']
    m = np.zeros(M.shape[:2], bool); m[y0:y1, x0:x1] = True
    assi(M, m, rng)
    M[m] = np.clip(M[m].astype(int) + 16, 0, 255).astype(np.uint8)
    M[y1:y1 + 14, x0:x1] = V['assi_giunto']
    M[y1, x0:x1] = V['assi_luce']
    cx = (x0 + x1) // 2
    for i, y in enumerate(range(y1, y1 + 14, 5)):           # tre gradini davanti
        M[y:y + 5, cx - 60 - 8 * i:cx + 60 + 8 * i] = V['assi'] if i % 2 == 0 else V['assi_luce']
    cammina[y1:y1 + 12, x0:cx - 70] = False
    cammina[y1:y1 + 12, cx + 70:x1] = False


def travi(M, cammina, S, rng):
    """sopra il ruedo: il vuoto, e le travi di ferro nero su cui si cammina (filo di luce in cima, rivetti)"""
    H, W = M.shape[:2]
    m = np.ones((H, W), bool)
    vuoto(M, m, rng)
    cammina[:] = False
    tutte = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in S['travi']:
        M[y0:y1, x0:x1] = V['ferro']
        if x1 - x0 >= y1 - y0:                              # orizzontale
            M[y0:y0 + 2, x0:x1] = V['ferro_luce']; M[y1 - 3:y1, x0:x1] = V['ferro_ombra']
            M[y0 + 6, x0 + 6:x1 - 6:16] = V['rivetto']; M[y1 - 8, x0 + 6:x1 - 6:16] = V['rivetto']
        else:
            M[y0:y1, x0:x0 + 2] = V['ferro_luce']; M[y0:y1, x1 - 3:x1] = V['ferro_ombra']
            M[y0 + 6:y1 - 6:16, x0 + 6] = V['rivetto']; M[y0 + 6:y1 - 6:16, x1 - 8] = V['rivetto']
        tutte[y0:y1, x0:x1] = True
    cammina[ndimage.binary_erosion(tutte, iterations=3, border_value=1)] = True      # le travi unite restano unite


def ruedo(M, cammina, S, rng):
    """il ruedo: l'arena ovale di sabbia chiara (due toni a chiazze larghe) con le due righe dei picadores vicino
    alla barrera, la barrera rossa col corrimano d'oro, fuori le gradinate; aperto dove arrivano il palco (in basso), il
    callejon (a sinistra) e la corda dalle travi (in alto a destra)"""
    H, W = M.shape[:2]
    cx, cy, rx, ry = S['ovale']
    yy, xx = np.mgrid[0:H, 0:W]
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    M[:] = V['gradinate']
    M[((yy % 24) < 2) & (d > 1.12)] = V['gradinate_luce']    # le file delle gradinate
    dentro = d <= 1
    q = campo(rng, H, W, 140)
    M[dentro] = V['arena'][0]
    M[dentro & (q < np.quantile(q, 0.4))] = V['arena'][1]
    rr = np.sqrt(d)
    for r in (0.72, 0.8):                                   # le due righe, larghe un pixel e mezzo
        M[dentro & (np.abs(rr - r) < 0.75 / ry)] = V['arena_riga']
    anello = (d > 1) & (d <= 1.11)
    M[anello] = V['barrera']
    M[(d > 1.08) & (d <= 1.11)] = V['barrera_ombra']
    M[(d > 1) & (d <= 1.025)] = V['barrera_oro']
    cammina[:] = dentro & (d < 0.95)
    for k, (tipo, a, b) in S['varchi'].items():             # i varchi nella barrera e nelle gradinate
        m = np.zeros((H, W), bool)
        if tipo == 'giu':
            m[cy:, a:b] = True
        elif tipo == 'sinistra':
            m[a:b, :cx] = True
        else:
            m[:cy, a:b] = True
        m &= ~dentro | (d > 0.9)
        pietra(M, m, rng)
        M[m & (((xx - a) < 4) | ((b - xx) < 4)) & (tipo != 'sinistra')] = V['pietra_fuga']
        cammina[m] = True


STANZE = {
    'vuoto_inizio': {
        'titolo': 'Il deserto rosso', 'W': 1024, 'H': 704, 'seme': 1, 'pavimento': 'sabbia', 'aperto': True,
        'panorama': 200,
        'segnaposto': [(149, 0, 0), (158, 180, 420), (158, 860, 520)],
        'uscite': {'sinistra': ('sinistra', 380, 560), 'destra': ('destra', 380, 560)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'vuoto_dune': {
        'titolo': 'Fra le dune', 'W': 1024, 'H': 640, 'seme': 2, 'pavimento': 'sabbia', 'aperto': True,
        'segnaposto': [(150, 480, 380), (151, 560, 420), (151, 400, 450), (151, 620, 470), (152, 360, 400)],
        'uscite': {'destra': ('destra', 380, 560), 'su': ('su', 440, 584)},
        'partenza': (940, 470), 'verso': (-1, 0)},
    'vuoto_arroyo': {
        'titolo': "L'arroyo secco", 'W': 1280, 'H': 640, 'seme': 3, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('crepata', (0, 250, 1280, 430))],
        'segnaposto': [(153, 640, 360), (158, 300, 560), (158, 1000, 200)],
        'uscite': {'sinistra': ('sinistra', 440, 600), 'su': ('su', 1040, 1180)},
        'partenza': (60, 520), 'verso': (1, 0)},
    'vuoto_riva': {
        'titolo': 'Il carro ribaltato', 'W': 1024, 'H': 640, 'seme': 4, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('crepata', (700, 0, 1024, 640))],
        'segnaposto': [(154, 460, 350), (155, 520, 400), (155, 380, 430), (155, 600, 470)],
        'uscite': {'giu': ('giu', 760, 900), 'sinistra': ('sinistra', 240, 400)},
        'partenza': (830, 580), 'verso': (0, -1)},
    'vuoto_lanterne': {
        'titolo': 'Il sentiero delle torce', 'W': 1024, 'H': 960, 'seme': 5, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('battuta', (420, 0, 604, 960))],
        'segnaposto': [(156, 400, y) for y in range(160, 940, 120)] + [(156, 624, y) for y in range(160, 940, 120)],
        'uscite': {'giu': ('giu', 440, 584), 'destra': ('destra', 600, 760), 'su': ('su', 440, 584)},
        'partenza': (512, 900), 'verso': (0, -1)},
    'vuoto_radura': {
        'titolo': 'Il piazzale della plaza', 'W': 1024, 'H': 704, 'seme': 6, 'pavimento': 'sabbia', 'aperto': True,
        'facciata': 220,
        'segnaposto': [(157, 0, 0), (158, 150, 420), (158, 880, 380), (158, 260, 610), (158, 800, 640),
                       (159, 330, 330), (159, 700, 320), (159, 620, 560), (160, 512, 450)],
        'uscite': {'giu': ('giu', 440, 584), 'porta': ('porta', 512, 226)},
        'partenza': (512, 640), 'verso': (0, -1)},
    'vuoto_patio': {
        'titolo': 'Il patio delle cuadrillas', 'W': 1280, 'H': 704, 'seme': 7, 'pavimento': 'pietra', 'parete': 200,
        'lati': {'sinistra': [(300, 460)], 'giu': [(580, 700)], 'su': [(240, 360), (860, 980)]},
        'segnaposto': [(161, 420, 40), (161, 1020, 40), (162, 240, 46), (163, 1100, 480), (156, 600, 240),
                       (156, 820, 240)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 300, 460), 'specchi': ('su', 240, 360),
                   'giostra': ('su', 860, 980), 'carro': ('porta', 1100, 482)},
        'luci': [(600, 270, 170, 'fuoco'), (820, 270, 170, 'fuoco'), (1100, 400, 150, 'lume'), (300, 250, 140, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (640, 640), 'verso': (0, -1)},
    'vuoto_toril': {
        'titolo': 'Il toril', 'W': 1024, 'H': 640, 'seme': 8, 'pavimento': 'battuta',
        'vuoti': [(0, 0, 160, 640), (360, 0, 1024, 280), (160, 480, 1024, 640)], 'tubi_lato': True,
        'lati': {'destra': [(300, 460)]},
        'segnaposto': [(164, 640, 420), (165, 540, 340), (166, 260, 200)],
        'uscite': {'destra': ('destra', 300, 460), 'su': ('su', 180, 340)},
        'luci': [(700, 380, 150, 'fuoco'), (260, 140, 130, 'brace')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (960, 380), 'verso': (-1, 0)},
    'vuoto_specchi': {
        'titolo': 'La sala degli specchi', 'W': 1024, 'H': 640, 'seme': 9, 'pavimento': 'assi', 'parete': 190,
        'muro': 'legno', 'lati': {'giu': [(452, 572)]},
        'segnaposto': [(167, 90, 44), (167, 300, 44), (167, 620, 44), (167, 830, 44), (168, 260, 360),
                       (168, 440, 470), (168, 640, 340), (168, 780, 500), (168, 180, 560), (169, 520, 330)],
        'uscite': {'giu': ('giu', 452, 572)},
        'luci': [(200, 220, 160, 'lume'), (512, 220, 160, 'lume'), (820, 220, 160, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (512, 590), 'verso': (0, -1)},
    'vuoto_carovana': {
        'titolo': 'Il carro illuminato', 'W': 768, 'H': 544, 'seme': 10, 'pavimento': 'assi', 'parete': 170,
        'muro': 'legno', 'lati': {'giu': [(324, 444)]},
        'segnaposto': [(170, 300, 320), (171, 540, 50), (172, 420, 330)],
        'uscite': {'giu': ('giu', 324, 444)},
        'luci': [(570, 210, 200, 'lume'), (380, 360, 120, 'lume')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (384, 490), 'verso': (0, -1)},
    'vuoto_giostra': {
        'titolo': 'La giostra dei cavalli', 'W': 1024, 'H': 704, 'seme': 11, 'pavimento': 'pietra', 'parete': 190,
        'lati': {'giu': [(452, 572)], 'sinistra': [(300, 460)], 'destra': [(300, 460)]},
        'segnaposto': [(161, 60, 36), (161, 804, 36), (173, 512, 500)],
        'uscite': {'giu': ('giu', 452, 572), 'sinistra': ('sinistra', 300, 460), 'destra': ('destra', 300, 460)},
        'luci': [(512, 260, 140, 'brace')], 'tinte': TINTE, 'ambiente': [100, 62, 54],
        'partenza': (512, 640), 'verso': (0, -1)},
    'vuoto_baraccone': {
        'titolo': 'Il banco di gioco', 'W': 1024, 'H': 640, 'seme': 12, 'pavimento': 'pietra', 'parete': 180,
        'lati': {'sinistra': [(280, 440)], 'su': [(452, 572)]},
        'segnaposto': [(174, 700, 340), (175, 680, 60), (176, 820, 400), (161, 60, 30)],
        'uscite': {'sinistra': ('sinistra', 280, 440), 'su': ('su', 452, 572)},
        'luci': [(700, 260, 170, 'lume'), (300, 400, 130, 'fuoco')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (80, 360), 'verso': (1, 0)},
    'vuoto_proscenio': {
        'titolo': "Sotto l'arco del ruedo", 'W': 1024, 'H': 640, 'seme': 13, 'pavimento': 'pietra', 'parete': 220,
        'lati': {'giu': [(452, 572)], 'su': [(452, 572)]},
        'segnaposto': [(177, 312, 0), (178, 300, 440)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 452, 572)},
        'luci': [(300, 420, 220, 'fuoco'), (512, 250, 160, 'brace')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (512, 590), 'verso': (0, -1)},
    'vuoto_palco': {
        'titolo': 'Il tablao', 'W': 1280, 'H': 704, 'seme': 14, 'pavimento': 'assi', 'parete': 180, 'muro': 'legno',
        'lati': {'giu': [(580, 700)], 'su': [(580, 700)]}, 'tablao': (200, 180, 1080, 400), 'extra': tablao,
        'segnaposto': [(181, 360, 300), (179, 820, 330), (180, 680, 360)],
        'uscite': {'giu': ('giu', 580, 700), 'su': ('su', 580, 700), 'botola': ('dentro', 360, 300, 416, 336)},
        'luci': [(820, 300, 240, 'fuoco'), (400, 260, 150, 'brace'), (640, 560, 140, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (640, 640), 'verso': (0, -1)},
    'vuoto_callejon': {
        'titolo': 'Il callejon', 'W': 1280, 'H': 544, 'seme': 15, 'pavimento': 'battuta',
        'vuoti': [(0, 0, 60, 200), (180, 0, 900, 200), (1000, 0, 1280, 200), (0, 400, 1280, 544)],
        'tubi_lato': True, 'lati': {'destra': [(220, 380)]},
        'segnaposto': [(182, 240, 40), (182, 620, 40), (186, 1100, 30), (183, 0, 410), (185, 100, 60),
                       (185, 930, 60)],
        'uscite': {'botola': ('su', 60, 180), 'scala': ('su', 900, 1000), 'destra': ('destra', 220, 380)},
        'luci': [(400, 300, 150, 'fuoco'), (800, 300, 150, 'fuoco'), (1200, 300, 150, 'brace')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (120, 300), 'verso': (1, 0)},
    'vuoto_travi': {
        'titolo': 'Fra le travi', 'W': 1024, 'H': 640, 'seme': 16, 'pavimento': 'vuoto', 'aperto': True,
        'travi': [(0, 300, 1024, 336), (100, 336, 180, 640), (200, 140, 1024, 176), (600, 176, 640, 300)],
        'extra': travi,
        'segnaposto': [(187, 820, 166)],
        'uscite': {'giu': ('giu', 100, 180), 'destra': ('destra', 300, 336)},
        'partenza': (140, 600), 'verso': (0, -1)},
    'vuoto_ruedo': {
        'titolo': 'Il ruedo', 'W': 1280, 'H': 960, 'seme': 17, 'pavimento': 'sabbia', 'aperto': True,
        'ovale': (640, 560, 560, 360), 'extra': ruedo,
        'varchi': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 520, 640), 'travi': ('su', 980, 1100)},
        'segnaposto': [(188, 40, 0), (189, 640, 520), (190, 1040, 330)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 520, 640), 'travi': ('su', 980, 1100)},
        'partenza': (640, 880), 'verso': (0, -1)},
}
LEGAMI = [(('vuoto_inizio', 'sinistra'), ('vuoto_dune', 'destra')),
          (('vuoto_inizio', 'destra'), ('vuoto_arroyo', 'sinistra')),
          (('vuoto_arroyo', 'su'), ('vuoto_riva', 'giu')),
          (('vuoto_riva', 'sinistra'), ('vuoto_lanterne', 'destra')),
          (('vuoto_dune', 'su'), ('vuoto_lanterne', 'giu')),
          (('vuoto_lanterne', 'su'), ('vuoto_radura', 'giu')),
          (('vuoto_radura', 'porta'), ('vuoto_patio', 'giu')),
          (('vuoto_patio', 'sinistra'), ('vuoto_toril', 'destra')),
          (('vuoto_patio', 'specchi'), ('vuoto_specchi', 'giu')),
          (('vuoto_patio', 'carro'), ('vuoto_carovana', 'giu')),
          (('vuoto_patio', 'giostra'), ('vuoto_giostra', 'giu')),
          (('vuoto_toril', 'su'), ('vuoto_giostra', 'sinistra')),
          (('vuoto_giostra', 'destra'), ('vuoto_baraccone', 'sinistra')),
          (('vuoto_baraccone', 'su'), ('vuoto_proscenio', 'giu')),
          (('vuoto_proscenio', 'su'), ('vuoto_palco', 'giu')),
          (('vuoto_palco', 'su'), ('vuoto_ruedo', 'giu')),
          (('vuoto_palco', 'botola'), ('vuoto_callejon', 'botola')),
          (('vuoto_callejon', 'scala'), ('vuoto_travi', 'giu')),
          (('vuoto_callejon', 'destra'), ('vuoto_ruedo', 'sinistra')),
          (('vuoto_travi', 'destra'), ('vuoto_ruedo', 'travi'))]


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    sq.costruisci(STANZE, LEGAMI, SEGNAPOSTO, MATERIALI, 'vuoto', NOTA, 'pezzi/vuoto/segnaposto/', prove,
                  pareti=parete, colori=V)


if __name__ == '__main__':
    main()
