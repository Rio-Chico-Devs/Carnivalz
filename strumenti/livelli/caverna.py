"""La caverna segreta (docs/storia.md, «Nelle Pianure, un passo alla volta», punto 4): dietro il grande albero, dove
guardava lo slime; la vede solo chi osserva la scena. A stanze e corridoi squadrati, come un dungeon (Bru: "percorsi
lineari con aree piu' grandi ogni tanto"): dalla bocca un corridoio dritto sale all'entrata, dove entra la luce del
giorno; a nord un corridoio porta alla stanzetta dei cristalli; a est un corridoio ad angolo retto sale alla tana, dove
un goblin stringe una pietra che brilla (la Pietra Quieta) in mezzo alla roba che ha trascinato fin qui (due cartelli
strappati dal sentiero, i sassi).

Fatta coi pezzi del foglio della caverna di Bru (strumenti/livelli/fogli/oggetti_caverna.png, ricalcati in
oggetti/caverna): la parete col muschio, le stalagmiti e le stalattiti, i cristalli, i massi col muschio, le
pozzanghere, le gocce, i cartelli; coi colori del gioco (tavolozza.py: la pietra, il muschio, l'acqua, l'ombra, il
viola dei cristalli), come le altre scene.
- Il pavimento di pietra come il prato delle altre scene: la base, le macchie piu' scure, le crepe e i sassolini.
- La roccia vista da sopra e' buia, con l'orlo; dove la roccia sta sopra il pavimento scende la parete (la parete del
  foglio di Bru, ripetuta), con le stalattiti e le gocce.
- La luce: buio dappertutto (il pavimento scende di due gradini lungo la sua rampa), tranne dove entra il giorno, attorno
  ai cristalli e attorno alla pietra del goblin; a cerchi, coi bordi mossi.
- Le cose in piedi all'ombra scendono di gradini come il pavimento; i cristalli e il goblin no (i cristalli fanno luce).

  python3 strumenti/livelli/caverna.py [cartella_anteprime]
Scrive art/livelli/caverna.png, _passi.png, _prato.png, _fiori.json, _pezzi.json, .json; i pezzi in
art/livelli/pezzi/caverna/.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..'))
import ruscello_radenna as rr     # noqa: E402
import prato as _prato            # noqa: E402
import pasto_goblin as pg         # noqa: E402
import tavolozza as _tav          # noqa: E402

LIV = rr.LIV
OGG = os.path.join(LIV, 'oggetti')
CAT = json.load(open(os.path.join(OGG, 'catalogo.json')))['oggetti']
NUOVI = os.path.join(LIV, 'pezzi', 'caverna')
REL = 'pezzi/caverna/'
W, H = 1280, 720
TAV = _tav.tavolozze()
PIETRA = [tuple(int(v) for v in c) for c in TAV['pietra']]
ACQUA = [tuple(int(v) for v in c) for c in TAV['acqua']]
OMBRA = (47, 41, 67)
FACCIA = 49                           # quanto e' alta la parete (quanto il pezzo di parete di Bru)


# ---------------------------------------------------------------- i pezzi
def _salva(nome, a, piede):
    os.makedirs(NUOVI, exist_ok=True)
    rr._salva(np.asarray(a, float), os.path.join(NUOVI, nome + '.png'))
    with open(os.path.join(NUOVI, nome + '.json'), 'w') as f:
        json.dump({'piede': [int(piede[0]), int(piede[1])]}, f)


def ricolora(n, sost=None, alone=False):
    """un pezzo del foglio della caverna coi colori del gioco. 'alone': via l'alone attorno ai cristalli (la luce la fa
    il pavimento)"""
    c = CAT[n]
    a = np.asarray(Image.open(os.path.join(OGG, c['file'])).convert('RGBA')).astype(float)
    if alone:
        op = a[..., 3] > 0
        luce = a[..., :3] @ np.array([0.299, 0.587, 0.114])
        scuro = op & (luce < 95)
        # l'alone: quello che non e' contorno e tocca il bordo del pezzo, passando solo fra pixel non scuri
        h, w = op.shape
        fuori = np.zeros((h, w), bool)
        pila = [(y, x) for y in range(h) for x in (0, w - 1)] + [(y, x) for x in range(w) for y in (0, h - 1)]
        while pila:
            y, x = pila.pop()
            if 0 <= y < h and 0 <= x < w and not fuori[y, x] and not scuro[y, x]:
                fuori[y, x] = True
                pila += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
        a[fuori] = 0
    s = sost if sost is not None else {'chioma': 'muschio', 'tronco': 'pietra', 'oro': 'muschio'}
    b = _tav.ricolora(a.astype(np.uint8), sostituisci=s).astype(float)
    return rr.fondi(b, True), tuple(c['piede'])


def pietra_quieta():
    """la Pietra Quieta: un sasso tondo che brilla, bianco e oro, col contorno scuro"""
    L = ['..kkkk..',
         '.kwwyyk.',
         'kwwwyyok',
         'kwwyyook',
         'kyyyoook',
         '.kyooak.',
         '..kkkk..']
    col = {'k': (155, 102, 115), 'w': (255, 250, 230), 'y': (255, 238, 183), 'o': (233, 195, 97), 'a': (206, 145, 96)}
    a = np.zeros((len(L), len(L[0]), 4), float)
    for j, r in enumerate(L):
        for i, ch in enumerate(r):
            if ch in col:
                a[j, i, :3] = col[ch]; a[j, i, 3] = 255
    return a, (4, 6)


# ---------------------------------------------------------------- la pianta: stanze e corridoi squadrati
# (Bru: "se entriamo in dei posti chiusi vorrei che fosse come in mistery dungeon, percorsi lineari con aree piu' grandi
# ogni tanto"): la logica dei dungeon a stanze e corridoi, a griglia di 16 pixel, niente obliquo. Rettangoli
# (x0, y0, x1, y1) di pavimento; dove la roccia sta sopra il pavimento scende la parete (FACCIA righe), quindi un
# corridoio da est a ovest e' alto la parete piu' il passaggio, uno da nord a sud e' largo solo il passaggio
GRIGLIA = 16
PIANTA = {
    'bocca': (384, 576, 432, 720),         # il corridoio dalla bocca, dritto in su fino all'entrata
    'entrata': (224, 352, 592, 576),       # la prima stanza: la luce del giorno dalla bocca
    'a_nord': (288, 224, 336, 352),        # dall'entrata a nord, dritto
    'cristalli': (160, 64, 448, 224),      # la stanzetta cieca dei cristalli, con la pozza
    'a_est': (592, 448, 784, 544),         # dall'entrata a est ...
    'su': (736, 336, 784, 544),            # ... e poi su, ad angolo retto
    'tana': (672, 96, 1184, 336),          # la tana del goblin, la stanza piu' grande
}


def pavimento():
    """le stanze e i corridoi: rettangoli dritti, allineati alla griglia"""
    m = np.zeros((H, W), bool)
    for (x0, y0, x1, y1) in PIANTA.values():
        assert all(v % GRIGLIA == 0 for v in (x0, y0, x1, y1))
        m[y0:y1, x0:x1] = True
    return m


def parete_trama():
    """la striscia della parete: i due pezzi di parete di Bru uno dopo l'altro, senza il contorno dei fianchi"""
    pezzi = []
    for n in ('caverna_1', 'caverna_0', 'caverna_1', 'caverna_1', 'caverna_0'):
        a, _ = ricolora(n)
        a = a[:FACCIA, 2:-2]
        pezzi.append(a)
    return np.concatenate(pezzi, 1)


def fai(anteprime=None):
    rng = np.random.default_rng(41)
    pav = pavimento()
    roccia = ~pav
    # la parete: le prime FACCIA righe di pavimento sotto la roccia
    su = np.zeros((H, W), int)
    for k in range(1, FACCIA + 1):
        sopra = np.zeros_like(roccia)
        sopra[k:] = roccia[:-k]                       # la roccia k righe sopra
        su[pav & sopra & (su == 0)] = k
    parete = su > 0
    terra = pav & ~parete
    # ---- il pavimento: la base, le macchie piu' scure allungate (come quelle del prato), qualche lastra piu'
    #      chiara, le crepe corte e i sassolini (alla luce piena: il buio lo fa dopo la luce)
    out = np.zeros((H, W, 3), float)
    out[:] = PIETRA[2]
    f = _prato.liscio(H, W, 48, 16, 43) * 0.65 + _prato.liscio(H, W, 16, 7, 44) * 0.35
    out[f > 0.64] = PIETRA[1]
    out[(f < 0.1) & terra] = PIETRA[3]
    for _ in range(160):                              # le crepe: corte, storte, scure col bordo chiaro sotto
        x, y = int(rng.integers(10, W - 20)), int(rng.integers(10, H - 10))
        if not terra[y, x]:
            continue
        for k in range(int(rng.integers(4, 10))):
            yy_ = y + (k // 3) * (1 if rng.random() < 0.5 else -1)
            if terra[yy_, x + k]:
                out[yy_, x + k] = PIETRA[0]
                out[yy_ + 1, x + k] = PIETRA[3]
    for _ in range(300):                              # i sassolini
        x, y = int(rng.integers(4, W - 6)), int(rng.integers(4, H - 6))
        if terra[y, x] and terra[y + 1, x + 1]:
            out[y, x:x + 2] = PIETRA[3]; out[y + 1, x:x + 2] = PIETRA[1]
    # ---- la roccia vista da sopra: buia, con l'orlo dove guarda il pavimento
    d = _prato.distanza(pav, 5)
    out[roccia] = OMBRA
    out[roccia & (d <= 4)] = (40, 36, 58)
    out[roccia & (d <= 2)] = PIETRA[0]
    out[roccia & (d == 1)] = PIETRA[1]
    # ---- la parete: la trama di Bru, colonna per colonna dal ciglio in giu'
    tr = parete_trama()
    th, tw = tr.shape[:2]
    ys, xs = np.nonzero(parete)
    righe = su[ys, xs] - 1
    px = tr[np.clip(righe, 0, th - 1), xs % tw]
    vis = px[:, 3] > 0
    out[ys[vis], xs[vis]] = px[vis, :3]
    out[ys[~vis], xs[~vis]] = PIETRA[0]
    # le stalattiti e le gocce sul ciglio della parete
    for (n, quanti) in (('caverna_25', 5), ('caverna_26', 4), ('caverna_49', 6), ('caverna_50', 5)):
        a, _ = ricolora(n)
        for _ in range(quanti):
            for _t in range(30):
                x = int(rng.integers(20, W - 60))
                cima = np.nonzero(su[:, x] == 1)[0]
                if len(cima) == 0:
                    continue
                y = int(cima[0])
                h_, w_ = a.shape[:2]
                if (su[y:y + h_, x:x + w_] > 0).all():
                    reg = out[y:y + h_, x:x + w_]
                    op = a[..., 3] > 0
                    reg[op] = a[..., :3][op]
                    break
    # ---- le pozzanghere, piatte sul pavimento
    pozze = [('caverna_15', 304, 176), ('caverna_14', 470, 530), ('caverna_12', 270, 520), ('caverna_16', 1060, 300),
             ('caverna_13', 800, 300), ('caverna_17', 520, 440), ('caverna_21', 1120, 230)]
    acqua = np.zeros((H, W), bool)
    for (n, x, y) in pozze:
        a, piede = ricolora(n, {'pietra': 'acqua', 'chioma': 'acqua', 'muschio': 'acqua'})
        h_, w_ = a.shape[:2]
        x0, y0 = x - w_ // 2, y - h_ // 2
        op = a[..., 3] > 0
        if not terra[y0:y0 + h_, x0:x0 + w_][op].all():
            continue
        out[y0:y0 + h_, x0:x0 + w_][op] = a[..., :3][op]
        acqua[y0:y0 + h_, x0:x0 + w_] |= op
    # ---- le cose in piedi
    os.makedirs(NUOVI, exist_ok=True)
    cose = []      # (nome, file, x, y del piede, piede nel disegno, impronta, fa luce)

    def metti(n, x, y, sost=None, alone=False, imp=None, luce=False, nome=None):
        a, piede = ricolora(n, sost, alone)
        nome = nome or n
        _salva(nome, a, piede)
        w_ = a.shape[1]
        cose.append((nome, REL + nome + '.png', x, y, piede, imp if imp is not None else (max(6, w_ * 0.3), 5), luce))
    blu = {'pietra': 'acqua', 'chioma': 'acqua', 'muschio': 'acqua'}
    lilla = {'pietra': 'viola', 'chioma': 'viola', 'muschio': 'viola', 'acqua': 'viola'}
    # l'entrata (pavimento x 224-592, y 401-576): stalagmiti contro le pareti, pochi cristalli piccoli, i massi
    metti('caverna_23', 246, 418); metti('caverna_33', 272, 428); metti('caverna_32', 240, 470)
    metti('caverna_24', 566, 420); metti('caverna_35', 548, 430)
    metti('caverna_30', 250, 566, blu, True, luce=True, nome='cristallo_blu_1')
    metti('caverna_39', 572, 470, blu, True, luce=True, nome='cristallo_blu_2')
    metti('caverna_45', 244, 540); metti('caverna_41', 560, 566); metti('caverna_60', 452, 420)
    # la stanzetta dei cristalli (pavimento x 160-448, y 113-224), in fondo al corridoio a nord
    metti('caverna_29', 186, 150, lilla, True, luce=True, nome='cristallo_lilla_2')
    metti('caverna_37', 424, 150, lilla, True, luce=True, nome='cristallo_lilla_3')
    metti('caverna_38', 214, 214, blu, True, luce=True, nome='cristallo_blu_5')
    metti('caverna_23', 410, 216); metti('caverna_34', 432, 222)
    # la tana (pavimento x 672-1184, y 145-336): i cristalli grandi, le stalagmiti, la roba trascinata
    metti('caverna_29', 1150, 176, lilla, True, luce=True, nome='cristallo_lilla_1')
    metti('caverna_27', 1160, 326, blu, True, luce=True, nome='cristallo_blu_3')
    metti('caverna_38', 1010, 160, blu, True, luce=True, nome='cristallo_blu_4')
    metti('caverna_23', 696, 168); metti('caverna_34', 722, 176); metti('caverna_24', 1168, 250)
    metti('caverna_33', 700, 326)
    metti('caverna_46', 1020, 236, {}, nome='cartello_rubato_1')
    metti('caverna_65', 1052, 246, {}, nome='cartello_rubato_2')
    metti('caverna_61', 1090, 190); metti('caverna_59', 1112, 206); metti('caverna_44', 860, 330)
    # il goblin, di spalle, chino sulla pietra che brilla (la stringe davanti a se')
    GX, GY = 928, 256
    a, piede = pietra_quieta()
    _salva('pietra_quieta', a, piede)
    cose.append(('pietra_quieta', REL + 'pietra_quieta.png', GX + 2, GY - 6, piede, (0, 0), True))
    with open(os.path.join(LIV, 'pezzi', 'pasto', 'goblin.json')) as f_:
        pg_piede = tuple(json.load(f_)['piede'])
    cose.append(('goblin', 'pezzi/pasto/goblin.png', GX, GY, pg_piede, (13, 5), True))
    # ---- la luce: buio dappertutto; il giorno dalla bocca, i cristalli, la pietra (a cerchi mossi)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    nl = (_prato.liscio(H, W, 30, 30, 47) - 0.5) * 0.2
    buio = np.full((H, W), 2, int)
    luci = [(408, 740, 150, 300)]                     # (x, y, raggio della luce piena, raggio della mezza luce)
    for (n, f_, x, y, piede, imp, fa) in cose:
        if fa:
            luci.append((x, y - 10, 36, 80) if n != 'goblin' else (x, y - 18, 70, 140))
    for (cx, cy, r1, r2) in luci:
        d_ = np.hypot(xx - cx, (yy - cy) / 0.75)
        buio = np.where(d_ / r2 + nl < 1, np.minimum(buio, 1), buio)
        buio = np.where(d_ / r1 + nl < 1, np.minimum(buio, 0), buio)
    # anche l'acqua delle pozzanghere scende di gradino al buio
    pg.scendi(out, np.zeros((H, W)), None)
    for i, c in enumerate(ACQUA):
        pg.RAMPE.setdefault(c, (np.asarray(ACQUA, float), i, 2))
    tutte = [(n, f_, x, y, piede, imp) for (n, f_, x, y, piede, imp, fa) in cose]
    out, ombra = pg.ombre(out, tutte)
    pg.scendi(out, np.where(pav, buio, 0))
    rr._salva(out, os.path.join(LIV, 'caverna.png'))
    # le cose in piedi al buio scendono come il pavimento (un file per ogni buio); quelle che fanno luce no
    pezzi = []
    for (n, f_, x, y, piede, imp, fa) in cose:
        b = min(1, int(buio[min(H - 1, int(y)), min(W - 1, int(x))]))     # un gradino al piu': si devono vedere
        if fa or b == 0:
            pezzi.append((f_, x, y, piede)); continue
        a = np.asarray(Image.open(os.path.join(LIV, f_)).convert('RGBA')).astype(float)
        op = a[..., 3] > 0
        rgb = a[..., :3].copy()
        pg.scendi(rgb, np.where(op, b, 0))
        a[..., :3] = rgb
        nome = os.path.splitext(os.path.basename(f_))[0] + '_buio%d' % b
        rr._salva(a, os.path.join(NUOVI, nome + '.png'))
        pezzi.append((REL + nome + '.png', x, y, piede))
    # ---- dove si cammina: sul pavimento, non sulla parete, non sulle impronte delle cose
    cammino = pg.passi(tutte, bordi=False, misura=(H, W))
    cammino[~terra] = 0
    cammino[:, :22] = 0; cammino[:, -22:] = 0
    rr._salva(cammino, os.path.join(LIV, 'caverna_passi.png'))
    rr._salva(np.zeros((H, W, 4)), os.path.join(LIV, 'caverna_prato.png'))
    nota = "Scritto da strumenti/livelli/caverna.py: non toccare a mano."
    with open(os.path.join(LIV, 'caverna_fiori.json'), 'w') as f_:
        json.dump({"_nota": nota, "fiori": []}, f_)
        f_.write('\n')
    with open(os.path.join(LIV, 'caverna_pezzi.json'), 'w') as f_:
        json.dump({"_nota": nota + " Ogni pezzo e' [file (da art/livelli/), x, y del piede nel mondo, x, y del piede "
                                   "nel disegno].",
                   "pezzi": [[p[0], int(p[1]), int(p[2]), int(p[3][0]), int(p[3][1])]
                             for p in sorted(pezzi, key=lambda p: p[2])]}, f_, indent=1, ensure_ascii=False)
        f_.write('\n')
    pianta = {
        "_nota": "La caverna segreta dietro il grande albero, fatta da strumenti/livelli/caverna.py: a stanze e "
                 "corridoi squadrati; l'entrata con la luce del giorno dalla bocca, la stanzetta dei cristalli, il "
                 "corridoio ad angolo, la tana del goblin che stringe la Pietra Quieta.",
        "nome": "La caverna segreta",
        "mappa": "caverna.png", "scala": 1, "pixel": 1, "ingrandimento": 2,
        "pezzi": "caverna_pezzi.json", "passi": "caverna_passi.png", "prato": "caverna_prato.png",
        "fiori": "caverna_fiori.json",
        "limiti": [0, 0, W, H], "partenza": [408, 690], "verso": [0, -1], "grotta": True,
        "stanze": [{"nome": "L'entrata", "rett": [224, 352, 592, 720]},
                   {"nome": "I cristalli", "rett": [160, 64, 448, 352]},
                   {"nome": "Il passaggio", "rett": [592, 336, 784, 544]},
                   {"nome": "La tana del goblin", "rett": [672, 96, 1184, 336]},
                   {"nome": "La caverna segreta", "rett": [0, 0, W, H]}],
    }
    with open(os.path.join(LIV, 'caverna.json'), 'w') as f_:
        json.dump(pianta, f_, indent=1, ensure_ascii=False)
        f_.write('\n')
    if anteprime:
        im = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert('RGBA')
        for (f_, x, y, piede) in sorted(pezzi, key=lambda p: p[2]):
            p = Image.open(os.path.join(LIV, f_)).convert('RGBA')
            im.paste(p, (int(x - piede[0]), int(y - piede[1])), p)
        im.convert('RGB').save(os.path.join(anteprime, 'caverna.png'))
    print('caverna: %dx%d, %d cose in piedi' % (W, H, len(pezzi)))


if __name__ == '__main__':
    fai(sys.argv[1] if len(sys.argv) > 1 else None)
