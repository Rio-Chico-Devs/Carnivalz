"""Lei salta di gioia, di fronte, dal disegno 18 di Bru ("lei che salta", con il seno che rimbalza): in aria le
braccia alzate a V con le mani aperte, gli occhi chiusi felici, le guance rosse, la bocca aperta, le gambe piegate
indietro, stelline d'oro e una nota. Il disegno e' una Lei piu' piccola (la testa larga 26 pixel invece di 34): qui
e' portato alla sua scala, sulla ferma (davanti_ferma.png): la testa e il corpo sono i suoi, il viso felice, le
braccia e le gambe ridisegnate a pixel con i suoi colori (le braccia: la mano della ferma capovolta e una fascia a 45
gradi, dietro le ciocche come nel disegno; le gambe piegate indietro e le spalle dal disegno).
Quando finisce un livello (Bru: "saltare per 3 volte, di seguito"), una volta sola, 23 fotogrammi 64x88 (la ferma
a x 12, y 12: le suole alla riga 84): contenta, si carica (ginocchia piegate), poi tre volte: stacca in punta di piedi
con le braccia su, in aria nella posa del disegno (11 pixel su), ricade in punta, atterra accosciata; alla fine un
rimbalzo e resta felice. I capelli restano indietro di un fotogramma (al piu' 2 pixel); il seno rimbalza di un
pixel: giu' quando sale, su in cima e mentre ricade, schiacciato quando atterra, su quando rimbalza. Le stelline d'oro
si accendono in aria e la nota sale.
uso: salto_davanti.py [anteprima_dir]   (scrive lei_chibi/davanti_salto.png e le durate in lei_chibi/corsa.json)"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = __file__.rsplit('/', 1)[0]
LEI = QUI + '/lei_chibi'
P = {'a': (6, 7, 15), 'b': (22, 37, 52), 'c': (74, 26, 52), 'd': (70, 30, 92), 'e': (98, 34, 62), 'f': (49, 59, 70),
     'g': (126, 33, 64), 'h': (97, 60, 20), 'i': (69, 79, 85), 'j': (87, 66, 125), 'k': (124, 58, 128),
     'l': (130, 85, 80), 'm': (127, 86, 89), 'n': (114, 91, 145), 'o': (156, 116, 82), 'p': (160, 114, 107),
     'q': (148, 136, 190), 'r': (185, 145, 108), 's': (202, 153, 78), 't': (140, 166, 183), 'u': (203, 164, 138),
     'v': (196, 166, 177), 'w': (196, 185, 225), 'x': (250, 214, 129), 'y': (228, 215, 241), 'z': (251, 217, 213),
     'R': (205, 120, 118), 'Q': (150, 70, 80)}
FERMA = np.asarray(Image.open(LEI + '/davanti_ferma.png').convert('RGBA')).copy()
H, W = FERMA.shape[:2]                     # 74 x 40


def metti(a, y0, x0, righe, sopra=True):
    """disegna una griglia di lettere ('.' trasparente, '_' cancella) con l'angolo in (x0, y0)"""
    for dy, r in enumerate(righe):
        for dx, ch in enumerate(r):
            y, x = y0 + dy, x0 + dx
            if ch == '.' or not (0 <= y < a.shape[0] and 0 <= x < a.shape[1]):
                continue
            if ch == '_':
                a[y, x] = 0
            elif sopra or a[y, x, 3] == 0:
                a[y, x, :3] = P[ch]; a[y, x, 3] = 255


# ---------------------------------------------------------------- il viso felice (dal disegno 18, alla sua scala)
# occhi chiusi ad arco, le guance rosse sotto, la bocca aperta col bordo scuro e la lingua rosa
# (righe 30-38 della ferma; gli occhi aperti erano alle righe 30-35, x 9-14 e 21-26)
# Bru nell'editor (fotogramma 1: "ti ho corretto ... il disegno della faccia felice"): gli occhi chiusi ad arco sottile
# (il blu scuro, le punte nere), le guance rosse, la bocca piccola aperta (rosso scuro sopra, la lingua); '.' resta la ferma
VISO = [  # da x 9, righe 29-39
    '.a..............a.',   # 29
    '..bbb.......bbbb..',   # 30
    '.....a....nr......',   # 31
    '.rrrra.pnnrrarrrr.',   # 32
    'rrrrr....nrr.rrrrr',   # 33
    'RRRrr.u..n.r.rRRRR',   # 34
    'rRRRr.m..p.r.rRRRr',   # 35
    '......r...........',   # 36
    '.......ggggg......',   # 37
    '.......QQRRR......',   # 38
    '........QRR.......',   # 39
]


def viso_felice(a, dy=0):
    metti(a, 29 + dy, 9, VISO)


# ---------------------------------------------------------------- senza le braccia giu' (le braccia della ferma)
def senza_braccia(a):
    a = a.copy()
    for y in range(46, 61):
        for x in range(W):
            sin = x <= 11 or (y in (49, 50) and x == 12)
            des = (x >= 28) or (y <= 50 and x >= 26 and not (y == 46 and x <= 27))
            if sin or des:
                a[y, x] = 0
    return a


# ---------------------------------------------------------------- le braccia alzate a V (disegno 18)
# la mano e' quella della ferma capovolta (le dita in su, il pollice verso la testa), il braccio una fascia a 45
# gradi fino alla spalla; passa dietro la ciocca di capelli (che resta davanti, come nel disegno)
MANO = [  # le righe 60..53 della ferma, capovolte, da x 0
    '...aa......',
    '.aaafa..aa.',
    '.afaffaafa.',
    '..afafaafa.',
    'afbafabbaa.',
    'aafbafbbba.',
    '..aaffbbbba',
    '....aaffbba',
]


def braccio_sinistro(fascia):
    """righe (y, x0, stringa) del braccio sinistro alzato: la mano in alto a x -9, poi `fascia` righe a 45 gradi"""
    r = []
    y = 24 + (10 - fascia)
    x = -9 + (10 - fascia)
    for i, riga in enumerate(MANO):
        r.append((y + i, x, riga))
    y += len(MANO); bx = x + 6
    r.append((y, bx, 'affbba')); y += 1; bx += 1
    for i in range(fascia):
        r.append((y, bx, 'afbba' if i < fascia - 2 else ('afbia' if i == fascia - 2 else 'aiia'))); y += 1; bx += 1
    return r


def specchio(righe):
    return [(y, 39 - (x0 + len(s) - 1), s[::-1]) for y, x0, s in righe]


# ---------------------------------------------------------------- le gambe piegate indietro (disegno 18)
# righe 62-69 dal disegno alla scala di Lei; Bru (fotogramma 7: "ti ho corretto gli stivali durante il salto") ha tolto
# il piede alzato dietro il ginocchio
GAMBE = [  # da x 11
    '.......................',   # 60
    '.......................',   # 61
    '.abibamlabfbbamma......',   # 62
    '.abfbbaabffbbbaabb.....',   # 63
    '.abfbbbabfbbbbabbbb....',   # 64
    '..afbbbabfbbbabbbbaa...',   # 65
    '..afbbbabfbbbbbbaa.....',   # 66
    '...abbbabbbbbbba.......',   # 67
    '....abbaabbbbaa........',   # 68
    '.........aaaa..........',   # 69
]


def gambe_su(a):
    a = a.copy()
    a[62:, :] = 0
    metti(a, 60, 11, GAMBE[:2], sopra=False)
    metti(a, 62, 11, GAMBE[2:])
    return a


# le spalle con le braccia su: il bordo del guanto, la spalla e l'ascella in pelle (dal disegno, nei colori di Lei)
SPALLA_SIN = [  # da x 7, righe 39-45
    '.bim...',
    'aiifr..',
    '.bbrrpm',
    '.bprrr.',
    '.mppp..',
    '...pp..',
    '..._m..',
]
SPALLA_DES = [  # da x 23, righe 39-46
    '..mmaa.',
    '.mmfff.',
    '.mprff.',
    'mrrrbf.',
    '.rrrrra',
    '.rrrrpm',
    '.prpm__',
    '.cpm___',
]


def posa_aria(tela, ox, oy):
    """la posa del disegno sulla tela, con la ferma in (ox, oy)"""
    a = gambe_su(senza_braccia(FERMA))
    viso_felice(a)
    metti(a, 41, 14, ['mm'])                 # con le spalle su il collo si chiude: niente buchi accanto al girocollo
    metti(a, 41, 22, ['mm'])
    lei = np.zeros_like(tela)
    lei[oy:oy + H, ox:ox + W] = a
    ciocche = np.zeros(tela.shape[:2], bool)
    for y in range(36, 45):
        for x in list(range(4, 10)) + list(range(29, 35)):
            if a[y, x, 3]:
                ciocche[oy + y, ox + x] = True
    for righe in (braccio_sinistro(10), specchio(braccio_sinistro(8)),
                  [(39 + i, 7, r) for i, r in enumerate(SPALLA_SIN)], [(39 + i, 23, r) for i, r in enumerate(SPALLA_DES)]):
        for y, x0, s in righe:
            for i, ch in enumerate(s):
                yy, xx = oy + y, ox + x0 + i
                if ch == '_':
                    lei[yy, xx] = 0
                elif ch != '.' and not ciocche[yy, xx]:
                    lei[yy, xx, :3] = P[ch]; lei[yy, xx, 3] = 255
    return lei


# ---------------------------------------------------------------- le gambe a terra e in volo (dalla ferma)
GAMBA_SIN, GAMBA_DES = range(10, 19), range(19, 30)
PUNTA = (['.abba..', '.aba...', '..a....'], ['...abba', '....aba', '.....a.'])   # i piedi in punta, sotto la riga 69


def gambe(a, posa):
    """le gambe della ferma (righe 59-72) per la posa, scritte in `a` dalla riga 59 in giu': ritorna le righe usate"""
    if posa == 'ferma':
        righe = [(r, 0) for r in range(59, 73)]
    elif posa == 'piegata':          # accosciata: due righe in meno negli stinchi, le ginocchia verso il centro
        righe = [(59, 0), (60, 0), (61, 0), (62, 1), (63, 1), (64, 1), (66, 1), (67, 0), (69, 0), (70, 0),
                 (71, 0), (72, 0)]
    elif posa == 'mezza':            # un po' piegata: una riga in meno
        righe = [(r, 0) for r in range(59, 65)] + [(r, 0) for r in range(66, 73)]
    elif posa == 'tesa':             # tese, la punta in giu'
        righe = [(r, 0) for r in range(59, 70)]
    sorgente = FERMA
    y = 59
    for r, dentro in righe:
        for x in range(10, 30):
            c = sorgente[r, x]
            if c[3] == 0:
                continue
            xx = x + (dentro if x in GAMBA_SIN else -dentro)
            a[y, xx] = c
        y += 1
    if posa == 'tesa':
        for lato, x0 in ((0, 12), (1, 21)):
            for i, riga in enumerate(PUNTA[lato]):
                for j, ch in enumerate(riga):
                    if ch != '.':
                        a[y + i, x0 + j, :3] = P[ch]; a[y + i, x0 + j, 3] = 255
        y += len(PUNTA[0])
    return y - 59


# ---------------------------------------------------------------- le pose intere (64 x 74, la ferma a x 12)
OX = 12


def tela_posa(braccia, viso, posa_gambe):
    t = np.zeros((H, 64, 4), np.uint8)
    if braccia == 'su':
        sopra = posa_aria(np.zeros((H, 64, 4), np.uint8), OX, 0)
        sopra[59 :, :] = 0
        t[:59] = sopra[:59]
        if not viso:
            raise ValueError('in aria e\' sempre felice')
    else:
        a = FERMA.copy()
        if viso:
            viso_felice(a)
        a[59:, 10:30] = 0                      # le gambe le rimette `gambe`
        a[59:, :10][a[59:, :10, 3] > 0] = a[59:, :10][a[59:, :10, 3] > 0]
        t[:, OX:OX + W] = a
    if posa_gambe == 'su':
        g = gambe_su(senza_braccia(FERMA))
        t[59:, OX:OX + W][g[59:, :, 3] > 0] = g[59:][g[59:, :, 3] > 0]
        lunghe = 11
    else:
        g = np.zeros((H + 4, W, 4), np.uint8)
        lunghe = gambe(g, posa_gambe)
        gg = g[59:59 + 15]
        m = gg[..., 3] > 0
        t[59:59 + 15, OX:OX + W][m[:H - 59]] = gg[:H - 59][m[:H - 59]]
    return t, lunghe


# ---------------------------------------------------------------- stelline e nota (il disegno: oro del cerchio)
STELLA = {'punto': ['x'], 'piccola': ['.x.', 'xxx', '.x.'],
          'grande': ['..s..', '..x..', 'sxxxs', '..x..', '..s..']}
NOTA = ['.xx.', '.x.x', '.x..', 'xx..', 'xs..']


def stellina(t, cx, cy, forma):
    g = STELLA[forma]
    metti(t, cy - len(g) // 2, cx - len(g[0]) // 2, g)


# ---------------------------------------------------------------- l'animazione
TW, TH, OY = 64, 88, 12            # la tela; la ferma a (OX, OY): le suole alla riga 84
# (nome, braccia, viso felice, gambe, salto in pixel (None: a terra), seno, stelline, ms)
# il seno rimbalza di un pixel: resta su quando lei scende, giu' quando sale, oltre in cima, schiacciato all'atterraggio
UNO = [   # un salto: stacca dall'accosciata, in aria con le gambe piegate indietro, atterra accosciata
    ('stacco',   'su',  True,  'tesa',    3,    -1, 0, 60),
    ('sale',     'su',  True,  'su',      8,    -1, 1, 60),
    ('colmo',    'su',  True,  'su',      11,    1, 2, 90),
    ('colmo2',   'su',  True,  'su',      11,    1, 3, 90),
    ('scende',   'su',  True,  'tesa',    5,     1, 4, 60),
    ('atterra',  'su',  True,  'piegata', None, -1, 5, 100),
]
# Bru: "l'animazione dovrebbe farla saltare per 3 volte, di seguito e' un'animazione che parte quando completi un
# livello": una volta sola, tre salti di fila (dall'accosciata dell'atterraggio stacca subito di nuovo)
SEQUENZA = [
    ('contenta', 'giu', True,  'ferma',   None,  0, 0, 160),
    ('carica1',  'giu', True,  'mezza',   None,  1, 0, 70),
    ('carica2',  'giu', True,  'piegata', None,  0, 0, 110),
] + UNO * 3 + [
    ('rimbalzo', 'giu', True,  'mezza',   None,  1, 0, 90),
    ('felice',   'giu', True,  'ferma',   None,  0, 0, 520),
]
STELLINE = [  # per stato: (x, y della ferma, forma)
    [],
    [(-1, 19, 'piccola'), (38, 44, 'punto')],
    [(-1, 19, 'grande'), (1, 23, 'punto'), (-1, 43, 'piccola'), (38, 44, 'piccola')],
    [(-1, 19, 'grande'), (-1, 43, 'punto'), (38, 44, 'piccola')],
    [(-1, 19, 'piccola'), (1, 23, 'punto'), (-1, 43, 'piccola'), (38, 44, 'punto')],
    [(-1, 19, 'punto'), (-1, 43, 'punto')],
]
NOTA_SU = [None, 0, 1, 2, 3, 4]    # la nota sale piano finche' e' in aria


def lineare(r, r0, d0, r1, d1):
    t = min(max((r - r0) / float(r1 - r0), 0.0), 1.0)
    return d0 + (d1 - d0) * t


def posa_su_tela(tela, src, sposta):
    """src 74 x 64 (la ferma a x OX); sposta(y, x) = di quanto sale quel pixel. Colonna per colonna, dall'alto: se fra
    due righe vicine si apre un buco di un pixel, lo riempie la riga di sopra (si allunga), come nella corda"""
    for x in range(src.shape[1]):
        prima = None
        for r in np.nonzero(src[:, x, 3])[0]:
            d = OY + r - int(np.floor(sposta(r, x) + 0.5))
            if prima is not None and prima[0] == r - 1 and d - prima[1] == 2:
                tela[d - 1, x] = src[r - 1, x]
            if 0 <= d < tela.shape[0]:
                tela[d, x] = src[r, x]
            prima = (r, d)


def fotogrammi():
    fot, durate = [], []
    alzo_prima = 0
    for k, (nome, braccia, felice, posa_g, salto, seno, st, ms) in enumerate(SEQUENZA):
        src, lunghe = tela_posa(braccia, felice, posa_g)
        alzo = salto if salto is not None else lunghe - 14     # a terra: le suole restano alla riga 72
        coda_prima = alzo_prima

        def sposta(r, x, alzo=alzo, seno=seno, coda_prima=coda_prima):
            xl = x - OX
            ritardo = alzo + min(max(coda_prima - alzo, -2), 2)   # i capelli restano indietro, al piu' 2 pixel
            if r <= 13:                                      # il ciuffo: la punta resta indietro di un fotogramma
                return lineare(r, 13, alzo, 0, ritardo)
            if 36 <= r <= 45 and (xl <= 9 or xl >= 29):      # le ciocche: la punta di sotto resta indietro
                return lineare(r, 36, alzo, 45, ritardo)
            if 43 <= r <= 49 and 12 <= xl <= 24:             # il seno
                return alzo + seno
            return alzo
        t = np.zeros((TH, TW, 4), np.uint8)
        posa_su_tela(t, src, sposta)
        for x, y, forma in STELLINE[st]:
            stellina(t, OX + x, OY + y - alzo, forma)
        if NOTA_SU[st] is not None:
            metti(t, OY + 17 - alzo - NOTA_SU[st], OX + 40, NOTA)
        fot.append(t); durate.append(ms)
        alzo_prima = alzo
    return fot, durate


def main():
    fot, durate = fotogrammi()
    Image.fromarray(np.concatenate(fot, axis=1)).save(os.path.join(LEI, 'davanti_salto.png'))
    p = os.path.join(LEI, 'corsa.json')
    c = json.load(open(p))
    c['durate_ms']['davanti_salto'] = durate
    c['_salto'] = ("Lei salta di gioia quando finisce un livello, di fronte, dal disegno 18 di Bru (davanti_salto.png, "
                   "%d fotogrammi 64x88, la ferma a x 12, y 12, suole alla riga 84), una volta sola: si carica e fa "
                   "tre salti di fila, in aria con le braccia su, gli occhi chiusi felici e la bocca aperta, le gambe "
                   "piegate indietro, le stelline e la nota; atterra accosciata e stacca di nuovo, alla fine un "
                   "rimbalzo e resta felice. I capelli restano indietro, il seno rimbalza di un pixel. Fatta da "
                   "strumenti/protagonisti/salto_davanti.py." % len(fot))
    json.dump(c, open(p, 'w'), ensure_ascii=False, indent=2)
    open(p, 'a').write('\n')
    print(len(fot), 'fotogrammi', TW, 'x', TH, 'durate', durate, sum(durate), 'ms')
    if len(sys.argv) > 1:
        prev = sys.argv[1]
        z = 5
        gif = []
        for f in fot:
            im = Image.new('RGB', (TW * z, TH * z), (88, 130, 72))
            g = Image.fromarray(f).resize((TW * z, TH * z), Image.NEAREST)
            im.paste(g, (0, 0), g); gif.append(im)
        gif[0].save(prev + '/salto.gif', save_all=True, append_images=gif[1:], duration=durate, loop=0)
        fg = Image.new('RGB', (len(fot) * (TW * 4 + 6), TH * 4), (40, 40, 48))
        for k, f in enumerate(fot):
            g = Image.fromarray(f).resize((TW * 4, TH * 4), Image.NEAREST)
            fg.paste(g, (k * (TW * 4 + 6), 0), g)
        fg.save(prev + '/salto_foglio.png')


if __name__ == '__main__':
    main()
