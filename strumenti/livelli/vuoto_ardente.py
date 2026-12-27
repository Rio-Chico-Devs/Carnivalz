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
Dicembre 2026 (Bru: "Ecco per il vuoto ardente", i fogli 123-135 dai nostri prompt): le stanze coi pezzi di
vuoto_pezzi.py (`KIT`): i pavimenti a celle di 60 (la sabbia pettinata a scacchiera di onde dritte e di traverso, il
carbone spaccato dai tizzoni nell'arroyo, le lastre chiare con gli intarsi d'ottone, le assi nere a parquet e a spina,
la scacchiera che sprofonda nella sala degli specchi, le spirali nel banco di gioco, le grate sulla brace nel toril, gli
anelli d'ottone sul sentiero delle torce, i binari attorno alla giostra), i muri di fondo ripetuti dalla cucitura
migliore (blocchi rossi con le spine e gli anelli, cuoio imbottito con le cinghie, tende di velluto legate), i muri di
lato e davanti visti dall'alto con gli angoli, le porte (la sala degli specchi, le arcate foderate di nervi, la
membrana fra le pieghe a orecchio, l'arco col balcone verso il ruedo, le mura con la porta grande), l'orizzonte col
cilindro di carbone, il ruedo dal suo quarto ripetuto quattro volte; gli oggetti al posto dei segnaposto.

  /usr/bin/python3 -I strumenti/livelli/vuoto_ardente.py [cartella_anteprime]       (20 s)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_stanze as cs                         # noqa: E402
import meridia as md                             # noqa: E402
import squarcio as sq                            # noqa: E402

NOTA = 'Scritto da strumenti/livelli/vuoto_ardente.py: non toccare a mano.'
ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
GV = 'pezzi/vuoto/'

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


MATERIALI_CODICE = {'sabbia': sabbia, 'crepata': crepata, 'pietra': pietra, 'assi': assi, 'battuta': battuta,
                    'vuoto': vuoto}       # prima dei fogli di Bru


# ---------------------------------------------------------------- i pezzi dei fogli (vuoto_pezzi.py)
_PZ, _EL = {}, {}
LATO = 60                       # la cella del pavimento
SP = 37                         # i muri di lato visti dall'alto (bordo_v)
FR = 39                         # il muro davanti visto dall'alto (bordo_o)


def pz(nome):
    if nome not in _PZ:
        _PZ[nome] = np.asarray(Image.open(os.path.join(ART, GV + nome + '.png')).convert('RGBA'))
    return _PZ[nome]


def tipo_pezzo(nome):
    if not _EL:
        _EL.update(json.load(open(os.path.join(ART, GV, 'elementi.json')))['elementi'])
    return _EL[nome]['tipo']


# i pavimenti: (modo, tessere); 'scacchiera' le alterna come le caselle, 'caso' una per cella dalla stanza e dalla cella
PAVIMENTI = {
    'sabbia': ('scacchiera', ('sabbia_onde', 'sabbia_onde_v')),
    'rombi': ('caso', ('sabbia_rombi',)), 'cerchi': ('caso', ('sabbia_cerchi',)),
    'carbone': ('caso', ('carbone_1', 'carbone_2', 'carbone_ragno')),
    'osso': ('scacchiera', ('osso_1', 'osso_2')),
    'assi': ('scacchiera', ('assi_o', 'assi_v')),
    'spina': ('caso', ('assi_spina',)),
    'scacchi': ('caso', ('scacchi_vortice',)),
    'spirale': ('scacchiera', ('spirale_1', 'spirale_2')),
    'grata': ('scacchiera', ('grata_1', 'grata_2')),
    'anelli': ('scacchiera', ('anello_1', 'anello_2')),
}


def riempi(M, m, nome):
    modo, nomi = PAVIMENTI[nome]
    ys, xs = np.nonzero(m)
    if not len(ys):
        return
    for gy in range(ys.min() // LATO * LATO, ys.max() + 1, LATO):
        for gx in range(xs.min() // LATO * LATO, xs.max() + 1, LATO):
            i, j = gx // LATO, gy // LATO
            k = (i + j) % len(nomi) if modo == 'scacchiera' else \
                (i * 73856093 ^ j * 19349663 ^ sq.SEME[0] * 83492791) % len(nomi)
            sq.incolla(M, pz(nomi[k])[:LATO, :LATO], gx, gy, m)


MATERIALI = {k: (lambda M, m, rng, *altro, k=k: riempi(M, m, k)) for k in PAVIMENTI}
MATERIALI['vuoto'] = vuoto


def unita(t, p, margine):
    """il pezzo che si ripete: p colonne da dove la cucitura salta meno (lontano dalle teste)"""
    q = t.astype(int)
    d = [np.abs(q[:, c] - q[:, c + p]).sum() for c in range(margine, t.shape[1] - margine - p)]
    c = margine + int(np.argmin(d))
    return t[:, c:c + p]


def fascia(t, p, margine, L, centro=None):
    """una striscia lunga L dal pezzo t ripetuto (periodo p); 'centro': dove cade il mezzo di un'unita'"""
    u = unita(t, p, margine)
    off = 0 if centro is None else (centro - p // 2) % p
    s = np.concatenate([u] * (L // p + 3), axis=1)
    return s[:, p - off:p - off + L]


_FV = {}


def fascia_v(L):
    """il muro di lato visto dall'alto, lungo L"""
    if L not in _FV:
        t = pz('bordo_v')
        _FV[L] = fascia(t.transpose(1, 0, 2), 105, 20, L).transpose(1, 0, 2)
    return _FV[L]


def fascia_o(L):
    return fascia(pz('bordo_o'), 87, 20, L)


PARETI = {'spine': ('muro_spine', 102, 55), 'cuoio': ('muro_cuoio', 251, 40), 'tende': ('muro_tende', 341, 40)}


def parete_kit(M, S):
    """la parete di fondo: il muro del foglio ripetuto dalla sua cucitura migliore, il piede sulla riga 'parete';
    sopra il buio"""
    h, W = S['parete'], S['W']
    nome, p, mg = PARETI[S.get('muro', 'spine')]
    s = fascia(pz(nome), p, mg, W, W // 2)
    M[:h] = V['buio']
    sq.incolla(M, s, 0, h - s.shape[0])
    M[h:h + 4] = (M[h:h + 4].astype(float) * 0.8).astype(np.uint8)


def stipiti_kit(M, S, x0, x1, h):
    """i varchi nella parete: ai lati i muri del passaggio visti dall'alto (non dove c'e' una porta del foglio)"""
    if any(a <= (x0 + x1) // 2 <= b for a, b in S.get('porte_su', [])):
        return
    s = fascia_v(h + 2)
    sq.incolla(M, s, x0, 0)
    sq.incolla(M, s, x1 - SP, 0)


def lati_kit(M, cammina, S):
    """i muri di lato e davanti visti dall'alto, aperti dove passano le uscite, gli angoli in basso"""
    W, H = S['W'], S['H']
    a = S.get('lati', {})
    sx_ok, dx_ok, giu = np.ones((H, W), bool), np.ones((H, W), bool), np.ones((H, W), bool)
    for y0, y1 in a.get('sinistra', []):
        sx_ok[y0:y1] = False
    for y0, y1 in a.get('destra', []):
        dx_ok[y0:y1] = False
    for x0, x1 in a.get('giu', []):
        giu[:, x0:x1] = False
    v = fascia_v(H)
    sq.incolla(M, v, 0, 0, sx_ok)
    sq.incolla(M, v, W - SP, 0, dx_ok)
    sq.incolla(M, fascia_o(W), 0, H - FR, giu)
    so, se = pz('bordo_angolo_so'), pz('bordo_angolo_se')
    if sx_ok[H - 1, 0]:
        sq.incolla(M, so, 0, H - so.shape[0], giu & sx_ok)
    if dx_ok[H - 1, W - 1]:
        sq.incolla(M, se, W - se.shape[1], H - se.shape[0], giu & dx_ok)
    muro = np.zeros((H, W), bool)
    muro[:, :SP] = True; muro[:, W - SP:] = True; muro[H - FR:] = True
    for y0, y1 in a.get('sinistra', []):
        muro[y0:y1, :SP] = False
    for y0, y1 in a.get('destra', []):
        muro[y0:y1, W - SP:] = False
    for x0, x1 in a.get('giu', []):
        muro[H - FR:, x0:x1] = False
    cammina[ndimage.binary_dilation(muro, iterations=8)] = False
    for y0, y1 in a.get('sinistra', []):
        cammina[y0 + 8:y1 - 8, :SP + 10] = True
    for y0, y1 in a.get('destra', []):
        cammina[y0 + 8:y1 - 8, W - SP - 10:] = True
    for x0, x1 in a.get('giu', []):
        cammina[H - FR - 10:, x0 + 8:x1 - 8] = True


def bordi_kit(M, vuoto_m):
    """il buio dei corridoi stretti (rosso-nero, qualche brace) e i loro muri visti dall'alto, nel buio"""
    H, W = vuoto_m.shape
    vuoto(M, vuoto_m, np.random.default_rng(5 + sq.SEME[0]))
    pav = ~vuoto_m
    su = np.zeros((H, W), bool); su[1:] = vuoto_m[:-1] & pav[1:]
    giu = np.zeros((H, W), bool); giu[1:] = pav[:-1] & vuoto_m[1:]
    sx = np.zeros((H, W), bool); sx[:, 1:] = vuoto_m[:, :-1] & pav[:, 1:]
    dx = np.zeros((H, W), bool); dx[:, 1:] = pav[:, :-1] & vuoto_m[:, 1:]
    for y in np.nonzero(su.any(1))[0]:
        for a, b in sq.corse(su[y]):
            sq.incolla(M, fascia_o(b - a + 2 * FR), a - FR, y - FR, vuoto_m)
    for y in np.nonzero(giu.any(1))[0]:
        for a, b in sq.corse(giu[y]):
            sq.incolla(M, fascia_o(b - a + 2 * FR), a - FR, y, vuoto_m)
    for x in np.nonzero(sx.any(0))[0]:
        for a, b in sq.corse(sx[:, x]):
            sq.incolla(M, fascia_v(b - a + 2 * SP), x - SP, a - SP, vuoto_m)
    for x in np.nonzero(dx.any(0))[0]:
        for a, b in sq.corse(dx[:, x]):
            sq.incolla(M, fascia_v(b - a + 2 * SP), x, a - SP, vuoto_m)


def toni(nome):
    """i toni di una tessera dal piu' scuro al piu' chiaro"""
    c = np.unique(pz(nome)[:LATO, :LATO, :3].reshape(-1, 3), axis=0)
    return c[np.argsort(c @ np.array([0.299, 0.587, 0.114]))]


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
    riempi(M, m, 'spina')                                   # il palco: le assi nere a spina
    T = toni('assi_spina')
    scuro, medio, chiaro = T[1], T[len(T) // 2], T[-2]
    M[y1:y1 + 14, x0:x1] = scuro
    M[y1, x0:x1] = chiaro
    cx = (x0 + x1) // 2
    for i, y in enumerate(range(y1, y1 + 14, 5)):           # tre gradini davanti
        M[y:y + 5, cx - 60 - 8 * i:cx + 60 + 8 * i] = medio if i % 2 == 0 else chiaro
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
    M[((yy % 24) < 2) & (d > 1.0)] = V['gradinate_luce']     # le file delle gradinate
    q = pz('ruedo_quarto')                                  # il quarto in alto a destra: il centro nel suo angolo
    qh, qw = q.shape[:2]                                    # in basso a sinistra; gli altri tre specchiati
    tondo = np.zeros((2 * qh, 2 * qw, 4), np.uint8)
    tondo[:qh, qw:] = q
    tondo[:qh, :qw] = q[:, ::-1]
    tondo[qh:] = tondo[:qh][::-1]
    sq.incolla(M, tondo, cx - qw, cy - qh)
    dentro = d <= 1
    cammina[:] = d < 0.88
    for k, (tipo, a, b) in S['varchi'].items():             # i varchi nella barrera e nelle gradinate
        m = np.zeros((H, W), bool)
        if tipo == 'giu':
            m[cy:, a:b] = True
        elif tipo == 'sinistra':
            m[a:b, :cx] = True
        else:
            m[:cy, a:b] = True
        riempi(M, m & ~dentro, 'osso')
        cammina[m & (~dentro | (d > 0.8))] = True


def allarga(t, W):
    """un pezzo largo quasi quanto la stanza: le colonne dei bordi ripetute fino a W"""
    w = t.shape[1]
    if w >= W:
        return t[:, (w - W) // 2:(w - W) // 2 + W]
    s = (W - w) // 2
    return np.concatenate([t[:, :1].repeat(s, 1), t, t[:, -1:].repeat(W - w - s, 1)], axis=1)


def orizzonte(M, cammina, S, rng):
    """in cima l'orizzonte del foglio (il cielo livido, il cilindro di carbone, le guglie nere nella sabbia rossa), il
    fondo storto per entrare nella sabbia pettinata; le guglie non si attraversano"""
    t = allarga(pz('orizzonte')[:, 2:-2], S['W']).copy()
    h, W = t.shape[:2]
    xs = np.arange(W)
    prof = h - 14 + np.round(6 * np.sin(xs / 37.0 + 1.0) + 4 * np.sin(xs / 13.0 + 2.0) + 3 * np.sin(xs / 5.3)).astype(int)
    t[np.arange(h)[:, None] >= prof[None, :]] = 0
    sq.incolla(M, t, 0, 0)
    lum = t[..., :3].astype(float) @ np.array([0.299, 0.587, 0.114])
    guglie = (lum < 70) & (t[..., 3] > 0)
    guglie[:S['panorama']] = False
    cammina[:h][ndimage.binary_dilation(guglie, iterations=8)] = False


def mura(M, cammina, S, rng):
    """le mura della plaza con la porta grande (il foglio): curve verso chi guarda, la porta in fondo al centro"""
    t = allarga(pz('mura_porta'), S['W'])
    y0 = S['mura']
    cielo = allarga(pz('orizzonte')[:, 2:-2], S['W'])[:120]
    M[:120] = cielo[..., :3]
    sq.incolla(M, t, 0, y0)
    m = np.zeros(cammina.shape, bool)
    a = t[..., 3] > 0
    m[max(0, y0):y0 + t.shape[0]] = a[max(0, -y0):]
    cammina[ndimage.binary_dilation(m, iterations=10)] = False


def binari(M, cammina, S, rng):
    """attorno alla giostra l'anello dei binari: dritti sui lati, le curve negli angoli (girate a quattro)"""
    x0, y0, x1, y1 = S['binari']                            # in celle del pavimento
    o, v = pz('binari_o')[:LATO, :LATO], pz('binari_v')[:LATO, :LATO]
    c1, c2 = pz('binari_curva_1')[:LATO, :LATO], pz('binari_curva_2')[:LATO, :LATO]   # da sinistra in giu', da su a destra
    ang = {'no': c1[:, ::-1], 'ne': c1, 'so': c2, 'se': c2[:, ::-1]}
    for i in range(x0, x1 + 1):
        for j in range(y0, y1 + 1):
            if (i in (x0, x1)) and (j in (y0, y1)):
                t = ang[('n' if j == y0 else 's') + ('o' if i == x0 else 'e')]
            elif j in (y0, y1):
                t = o
            elif i in (x0, x1):
                t = v
            else:
                continue
            sq.incolla(M, t, i * LATO, j * LATO)


def fiamma(x, y, r=150, tipo='fuoco'):
    """la luce di una torcia accesa: sulla fiamma, in cima alla torcia"""
    return (x, y - 52, r, tipo)


# 'oggetti': i pezzi dei fogli (nome, x, y: in piedi il piede, per terra e sul muro il mezzo in basso, gli sfondi l'angolo
# in alto a sinistra); 'segnaposto' quelli che mancano ancora
TORCE = [('torcia_accesa' if (k % 2 == 0) == (x < 512) else 'torcia', x, y)
         for k, y in enumerate(range(160, 940, 120)) for x in (400, 624)]
STANZE = {
    'vuoto_inizio': {
        'titolo': 'Il deserto rosso', 'W': 1024, 'H': 704, 'seme': 1, 'pavimento': 'sabbia', 'aperto': True,
        'panorama': 168, 'extra': orizzonte,
        'oggetti': [('escrescenza', 180, 470), ('escrescenza', 860, 560)],
        'uscite': {'sinistra': ('sinistra', 380, 560), 'destra': ('destra', 380, 560)},
        'partenza': (512, 600), 'verso': (0, -1)},
    'vuoto_dune': {
        'titolo': 'Fra le dune', 'W': 1024, 'H': 640, 'seme': 2, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('rombi', (420, 300, 660, 480))],
        'oggetti': [('biglietteria', 520, 400), ('monete', 574, 434), ('monete', 414, 464), ('monete', 634, 484),
                    ('razione', 380, 420)],
        'uscite': {'destra': ('destra', 380, 560), 'su': ('su', 440, 584)},
        'partenza': (940, 470), 'verso': (-1, 0)},
    'vuoto_arroyo': {
        'titolo': "L'arroyo secco", 'W': 1280, 'H': 640, 'seme': 3, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('carbone', (0, 240, 1280, 420))],
        'oggetti': [('lanterna_cuore', 640, 360), ('escrescenza', 300, 560), ('escrescenza', 1000, 200)],
        'uscite': {'sinistra': ('sinistra', 440, 600), 'su': ('su', 1040, 1180)},
        'partenza': (60, 520), 'verso': (1, 0)},
    'vuoto_riva': {
        'titolo': 'Il carro ribaltato', 'W': 1024, 'H': 640, 'seme': 4, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('carbone', (720, 0, 1024, 640))],
        'oggetti': [('carro', 460, 350), ('merci', 552, 426), ('merci', 412, 456), ('merci', 632, 496)],
        'uscite': {'giu': ('giu', 760, 900), 'sinistra': ('sinistra', 240, 400)},
        'partenza': (830, 580), 'verso': (0, -1)},
    'vuoto_lanterne': {
        'titolo': 'Il sentiero delle torce', 'W': 1024, 'H': 960, 'seme': 5, 'pavimento': 'sabbia', 'aperto': True,
        'terreno': [('anelli', (420, 0, 600, 960))],
        'oggetti': TORCE,
        'uscite': {'giu': ('giu', 440, 584), 'destra': ('destra', 600, 760), 'su': ('su', 440, 584)},
        'partenza': (512, 900), 'verso': (0, -1)},
    'vuoto_radura': {
        'titolo': 'Il piazzale della plaza', 'W': 1024, 'H': 704, 'seme': 6, 'pavimento': 'sabbia', 'aperto': True,
        'mura': -22, 'extra': mura, 'terreno': [('cerchi', (420, 300, 600, 420))],
        'segnaposto': [(160, 512, 470)],
        'oggetti': [('escrescenza', 150, 450), ('escrescenza', 880, 430), ('escrescenza', 260, 620),
                    ('escrescenza', 800, 650), ('cappello_palo', 330, 440), ('cappello_palo', 700, 440),
                    ('cappello_palo', 620, 580)],
        'uscite': {'giu': ('giu', 440, 584), 'porta': ('porta', 512, 316)},
        'partenza': (512, 640), 'verso': (0, -1)},
    'vuoto_patio': {
        'titolo': 'Il patio delle cuadrillas', 'W': 1280, 'H': 704, 'seme': 7, 'pavimento': 'osso', 'parete': 200,
        'muro': 'spine', 'porte_su': [(240, 360), (860, 980)],
        'lati': {'sinistra': [(300, 460)], 'giu': [(580, 700)], 'su': [(240, 360), (860, 980)]},
        'segnaposto': [(163, 1100, 480)],
        'oggetti': [('specchi_ingresso', 300, 204), ('arcate_nervi', 920, 204), ('torcia_accesa', 600, 240),
                    ('torcia_accesa', 820, 240)],
        'uscite': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 300, 460), 'specchi': ('su', 240, 360),
                   'giostra': ('su', 860, 980), 'carro': ('porta', 1100, 482)},
        'luci': [fiamma(600, 240, 170), fiamma(820, 240, 170), (1100, 400, 150, 'lume'), (300, 250, 140, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (640, 640), 'verso': (0, -1)},
    'vuoto_toril': {
        'titolo': 'Il toril', 'W': 1024, 'H': 640, 'seme': 8, 'pavimento': 'grata',
        'vuoti': [(0, 0, 160, 640), (360, 0, 1024, 280), (160, 480, 1024, 640)], 'tubi_lato': True,
        'lati': {'destra': [(300, 460)]},
        'oggetti': [('sbarre', 705, 460), ('astuccio', 540, 340), ('petardo', 260, 200)],
        'uscite': {'destra': ('destra', 300, 460), 'su': ('su', 180, 340)},
        'luci': [(700, 380, 150, 'fuoco'), (260, 140, 130, 'brace')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (960, 380), 'verso': (-1, 0)},
    'vuoto_specchi': {
        'titolo': 'La sala degli specchi', 'W': 1024, 'H': 640, 'seme': 9, 'pavimento': 'scacchi', 'parete': 190,
        'muro': 'cuoio', 'lati': {'giu': [(452, 572)]},
        'oggetti': [('specchio', 140, 196), ('specchio', 350, 196), ('specchio', 670, 196), ('specchio', 880, 196),
                    ('specchio', 260, 360), ('specchio', 440, 470), ('specchio', 640, 340), ('specchio', 780, 500),
                    ('specchio', 180, 560), ('scheggia', 520, 330)],
        'uscite': {'giu': ('giu', 452, 572)},
        'luci': [(200, 220, 160, 'lume'), (512, 220, 160, 'lume'), (820, 220, 160, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (512, 590), 'verso': (0, -1)},
    'vuoto_carovana': {
        'titolo': 'Il carro illuminato', 'W': 768, 'H': 544, 'seme': 10, 'pavimento': 'assi', 'parete': 170,
        'muro': 'tende', 'lati': {'giu': [(324, 444)]},
        'segnaposto': [(170, 300, 320)],
        'oggetti': [('finestra_lume', 570, 120), ('tavolino', 420, 330)],
        'uscite': {'giu': ('giu', 324, 444)},
        'luci': [(570, 210, 200, 'lume'), (380, 360, 120, 'lume')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (384, 490), 'verso': (0, -1)},
    'vuoto_giostra': {
        'titolo': 'La giostra dei cavalli', 'W': 1024, 'H': 704, 'seme': 11, 'pavimento': 'sabbia', 'parete': 190,
        'muro': 'spine', 'binari': (5, 4, 11, 9), 'extra': binari,
        'lati': {'giu': [(452, 572)], 'sinistra': [(300, 460)], 'destra': [(300, 460)]},
        'segnaposto': [(173, 512, 500)],
        'oggetti': [('arcate_nervi', 232, 194), ('arcate_nervi', 792, 194)],
        'uscite': {'giu': ('giu', 452, 572), 'sinistra': ('sinistra', 300, 460), 'destra': ('destra', 300, 460)},
        'luci': [(512, 260, 140, 'brace')], 'tinte': TINTE, 'ambiente': [100, 62, 54],
        'partenza': (512, 640), 'verso': (0, -1)},
    'vuoto_baraccone': {
        'titolo': 'Il banco di gioco', 'W': 1024, 'H': 640, 'seme': 12, 'pavimento': 'spirale', 'parete': 180,
        'muro': 'tende', 'lati': {'sinistra': [(280, 440)], 'su': [(432, 592)]},
        'segnaposto': [(174, 700, 340), (175, 680, 60)],
        'oggetti': [('toro', 820, 400)],
        'uscite': {'sinistra': ('sinistra', 280, 440), 'su': ('su', 432, 592)},
        'luci': [(700, 260, 170, 'lume'), (300, 400, 130, 'fuoco')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (80, 360), 'verso': (1, 0)},
    'vuoto_proscenio': {
        'titolo': "Sotto l'arco del ruedo", 'W': 1024, 'H': 640, 'seme': 13, 'pavimento': 'osso', 'parete': 220,
        'muro': 'spine', 'porte_su': [(452, 572)],
        'lati': {'giu': [(452, 572)], 'su': [(452, 572)]},
        'oggetti': [('porta_membrana', 512, 224), ('pira', 300, 440)],
        'uscite': {'giu': ('giu', 452, 572), 'su': ('su', 452, 572)},
        'luci': [(300, 420, 220, 'fuoco'), (512, 250, 160, 'brace')], 'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (512, 590), 'verso': (0, -1)},
    'vuoto_palco': {
        'titolo': 'Il tablao', 'W': 1280, 'H': 704, 'seme': 14, 'pavimento': 'assi', 'parete': 180, 'muro': 'tende',
        'porte_su': [(580, 700)],
        'lati': {'giu': [(580, 700)], 'su': [(580, 700)]}, 'tablao': (200, 180, 1080, 400), 'extra': tablao,
        'segnaposto': [(180, 680, 360)],
        'oggetti': [('arco_balcone', 640 + 144 - 170, 184), ('botola', 388, 336), ('rose', 820, 330)],
        'uscite': {'giu': ('giu', 580, 700), 'su': ('su', 580, 700), 'botola': ('dentro', 360, 300, 416, 336)},
        'luci': [(820, 300, 240, 'fuoco'), (400, 260, 150, 'brace'), (640, 560, 140, 'lume')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (640, 640), 'verso': (0, -1)},
    'vuoto_callejon': {
        'titolo': 'Il callejon', 'W': 1280, 'H': 544, 'seme': 15, 'pavimento': 'assi',
        'vuoti': [(0, 0, 60, 200), (180, 0, 900, 200), (1000, 0, 1280, 200), (0, 400, 1280, 544)],
        'tubi_lato': True, 'lati': {'destra': [(220, 380)]},
        'segnaposto': [(182, 240, 40), (182, 620, 40), (186, 1100, 30)],
        'oggetti': [('scala_terra', 120, 270), ('scala_terra', 950, 270)],
        'uscite': {'botola': ('su', 60, 180), 'scala': ('su', 900, 1000), 'destra': ('destra', 220, 380)},
        'luci': [(400, 300, 150, 'fuoco'), (800, 300, 150, 'fuoco'), (1200, 300, 150, 'brace')],
        'tinte': TINTE, 'ambiente': CALDO,
        'partenza': (120, 300), 'verso': (1, 0)},
    'vuoto_travi': {
        'titolo': 'Fra le travi', 'W': 1024, 'H': 640, 'seme': 16, 'pavimento': 'vuoto', 'aperto': True,
        'travi': [(0, 300, 1024, 336), (100, 336, 180, 640), (200, 140, 1024, 176), (600, 176, 640, 300)],
        'extra': travi,
        'oggetti': [('medaglia', 820, 166)],
        'uscite': {'giu': ('giu', 100, 180), 'destra': ('destra', 300, 336)},
        'partenza': (140, 600), 'verso': (0, -1)},
    'vuoto_ruedo': {
        'titolo': 'Il ruedo', 'W': 1280, 'H': 960, 'seme': 17, 'pavimento': 'sabbia', 'aperto': True,
        'ovale': (640, 560, 555, 356), 'extra': ruedo,
        'varchi': {'giu': ('giu', 580, 700), 'sinistra': ('sinistra', 520, 640), 'travi': ('su', 980, 1100)},
        'segnaposto': [(188, 40, 0), (189, 640, 520)],
        'oggetti': [('corda', 1040, 330)],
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


KIT = {'stipiti': stipiti_kit, 'lati': lati_kit, 'bordi': bordi_kit, 'pezzo': pz, 'tipo': tipo_pezzo,
       'cartella': GV, 'materiali': MATERIALI, 'stipite': SP}


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    sq.costruisci(STANZE, LEGAMI, SEGNAPOSTO, MATERIALI, 'vuoto', NOTA, 'pezzi/vuoto/segnaposto/', prove,
                  pareti=parete_kit, colori=V, kit=KIT)


if __name__ == '__main__':
    main()
