"""La caverna segreta (docs/storia.md, «Nelle Pianure, un passo alla volta», punto 4): dietro il grande albero, dove
guardava lo slime; la vede solo chi osserva la scena. A stanze e corridoi squadrati, come un dungeon (Bru: "percorsi
lineari con aree piu' grandi ogni tanto"): dalla bocca un corridoio dritto sale all'entrata; a nord un corridoio porta
alla stanzetta dei cristalli; a est un corridoio ad angolo retto sale alla tana, dove un goblin stringe una pietra che
brilla (la Pietra Quieta) in mezzo alla roba che ha trascinato fin qui (due cartelli strappati dal sentiero).

Fatta con le tessere del foglio 152 di Bru (tessere_caverna.py: "dentro edifici e caverne ... lo stesso identico
tileset ... UGUALE"), coi colori del foglio:
- la roccia vista da sopra: continua, con la trama delle lastre del foglio (come nello screenshot 151);
- il pavimento: i ciottoli del foglio, cuciti a pezze senza giunture, coi sassolini; qualche piantina, crepa e sasso
  del foglio sparsi;
- le pareti: sopra il pavimento la parete a colonne (sud), sotto il ciglio che scende (nord), ai lati le creste (est,
  ovest), tutte fatte con le celle del foglio; gli angoli delle stanze tondi, coi pezzi d'angolo del foglio; al piede
  delle pareti l'ombra del foglio;
- i cristalli, i cartelli e il goblin con la sua pietra, ognuno con la sua ombra sul pavimento.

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
import tessere_caverna as tc      # noqa: E402
import pasto_goblin as pg         # noqa: E402
import tavolozza as _tav          # noqa: E402

LIV = rr.LIV
OGG = os.path.join(LIV, 'oggetti')
CAT = json.load(open(os.path.join(OGG, 'catalogo.json')))['oggetti']
NUOVI = os.path.join(LIV, 'pezzi', 'caverna')
REL = 'pezzi/caverna/'
W, H = 1280, 720
TAV = _tav.tavolozze()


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
# ogni tanto"): rettangoli (x0, y0, x1, y1) di pavimento, in pixel, sulle celle del foglio (28.75) quasi dappertutto.
# Fra due stanze una sopra l'altra ci sta la parete a colonne (74) piu' il ciglio (71); le aperture dei corridoi stanno
# lontane dagli angoli tondi delle stanze
PIANTA = {
    'bocca': (374, 604, 431, H),            # il corridoio dalla bocca, dritto in su fino all'entrata
    'entrata': (230, 402, 604, 604),        # la prima stanza
    'a_nord': (345, 230, 402, 402),         # dall'entrata a nord, dritto
    'cristalli': (144, 115, 489, 230),      # la stanzetta cieca dei cristalli
    'a_est': (604, 507, 891, 571),          # dall'entrata a est (il suo piede un gradino sopra quello dell'entrata) ...
    'su': (834, 316, 891, 507),             # ... e poi su, ad angolo retto
    'tana': (661, 144, 1179, 316),          # la tana del goblin, la stanza piu' grande
}
STANZE = ('entrata', 'cristalli', 'tana')   # quelle con gli angoli tondi del foglio
# dove il corridoio a est esce dall'entrata il bordo di sotto fa un gradino di una cella: l'angolo interno del foglio
GRADINI = {('entrata', 'se'): 'dentro_se'}
SPARSE = {'pianta': 7, 'sasso': 4}         # le crepe del foglio, pulite, restano troppo piccole


def ombra_cose(out, libero, cose):
    """l'ombra di ogni cosa in piedi sul pavimento: un ovale schiacciato al piede, un poco a destra (la luce viene da
    in alto a sinistra), scuro come l'ombra al piede delle pareti, coi colori del foglio"""
    H_, W_ = libero.shape
    pal = tc.tavolozza_foglio()
    yy, xx = np.mgrid[0:H_, 0:W_]
    m = np.zeros((H_, W_), bool)
    for (n, f_, x, y, piede, imp, fa) in cose:
        w_ = Image.open(os.path.join(LIV, f_)).size[0]
        rx = 13.0 if n == 'goblin' else max(5.0, 0.32 * w_)
        ry = 4.0 if n == 'goblin' else max(2.5, rx * 0.32)
        m |= ((xx - x - 3) / rx) ** 2 + ((yy - y + 1) / ry) ** 2 <= 1
    m &= libero
    c = out[m] * tc.SCURO_PIEDE
    out[m] = pal[((c[:, None] - pal[None]) ** 2).sum(-1).argmin(1)]
    return out


def fai(anteprime=None):
    rng = np.random.default_rng(41)
    pav, muro, piedi = tc.caverna(PIANTA, STANZE, W, H, seme=43, gradini=GRADINI)
    op = muro[..., 3] > 0
    libero = pav & ~op                                    # il pavimento scoperto
    out = tc.roccia_sopra(W, H, rng, dove=~pav)
    fonti = [tc.blocco(n)[0][3:-3, 3:-3, :3] for n in ('pavimento_1', 'pavimento_2')]
    out[pav] = tc.trama(fonti, W, H, rng, dove=pav)[pav]
    tc.ombra_piede(out, libero, piedi)
    out[op] = muro[op, :3]
    # ---- le cose in piedi
    os.makedirs(NUOVI, exist_ok=True)
    cose = []      # (nome, file, x, y del piede, piede nel disegno, impronta, fa luce)

    def metti(n, x, y, sost=None, alone=False, imp=None, luce=False, nome=None, di_legno=False):
        a, piede = ricolora(n, sost, alone)
        if di_legno:
            a = tc.legno(a)
        nome = nome or n
        _salva(nome, a, piede)
        w_ = a.shape[1]
        cose.append((nome, REL + nome + '.png', x, y, piede, imp if imp is not None else (max(6, w_ * 0.3), 5), luce))
    blu = {'pietra': 'acqua', 'chioma': 'acqua', 'muschio': 'acqua'}
    lilla = {'pietra': 'viola', 'chioma': 'viola', 'muschio': 'viola', 'acqua': 'viola'}
    # l'entrata (pavimento x 230-604, y 402-604): due cristalli piccoli contro le pareti
    metti('caverna_30', 254, 560, blu, True, luce=True, nome='cristallo_blu_1')
    metti('caverna_39', 584, 470, blu, True, luce=True, nome='cristallo_blu_2')
    # la stanzetta dei cristalli (pavimento x 144-489, y 115-230), in fondo al corridoio a nord
    metti('caverna_29', 186, 168, lilla, True, luce=True, nome='cristallo_lilla_2')
    metti('caverna_37', 452, 168, lilla, True, luce=True, nome='cristallo_lilla_3')
    metti('caverna_38', 214, 218, blu, True, luce=True, nome='cristallo_blu_5')
    # la tana (pavimento x 661-1179, y 144-316): i cristalli grandi, la roba trascinata
    metti('caverna_29', 1140, 196, lilla, True, luce=True, nome='cristallo_lilla_1')
    metti('caverna_27', 1150, 292, blu, True, luce=True, nome='cristallo_blu_3')
    metti('caverna_38', 1010, 186, blu, True, luce=True, nome='cristallo_blu_4')
    metti('caverna_46', 1020, 246, {}, nome='cartello_rubato_1', di_legno=True)
    metti('caverna_65', 1052, 256, {}, nome='cartello_rubato_2', di_legno=True)
    # il goblin, di spalle, chino sulla pietra che brilla (la stringe davanti a se')
    GX, GY = 928, 256
    a, piede = pietra_quieta()
    _salva('pietra_quieta', a, piede)
    cose.append(('pietra_quieta', REL + 'pietra_quieta.png', GX + 2, GY - 6, piede, (0, 0), True))
    with open(os.path.join(LIV, 'pezzi', 'pasto', 'goblin.json')) as f_:
        pg_piede = tuple(json.load(f_)['piede'])
    cose.append(('goblin', 'pezzi/pasto/goblin.png', GX, GY, pg_piede, (13, 5), True))
    # ---- le cose sparse del foglio e le ombre delle cose in piedi
    tutte = [(n, f_, x, y, piede, imp) for (n, f_, x, y, piede, imp, fa) in cose]
    vicino = np.zeros((H, W), bool)
    for (n, f_, x, y, piede, imp, fa) in cose:
        vicino[max(0, y - 40):y + 12, max(0, x - 30):x + 30] = True
    sassi = tc.spargi(out, libero, rng, SPARSE, evita=vicino)
    ombra_cose(out, libero, cose)
    rr._salva(out, os.path.join(LIV, 'caverna.png'))
    pezzi = [(f_, x, y, piede) for (n, f_, x, y, piede, imp, fa) in cose]
    # ---- dove si cammina: sul pavimento, non sulla parete, non sulle impronte delle cose
    cammino = pg.passi(tutte, bordi=False, misura=(H, W))
    cammino[~libero | sassi] = 0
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
        "stanze": [{"nome": "L'entrata", "rett": [160, 330, 680, 720]},
                   {"nome": "I cristalli", "rett": [70, 20, 560, 330]},
                   {"nome": "Il passaggio", "rett": [604, 316, 930, 640]},
                   {"nome": "La tana del goblin", "rett": [590, 50, 1250, 316]},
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
