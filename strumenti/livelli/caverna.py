"""La caverna segreta (docs/storia.md, «Nelle Pianure, un passo alla volta», punto 4): dietro il grande albero, dove
guardava lo slime; la vede solo chi osserva la scena. A stanze e corridoi squadrati, come un dungeon (Bru: "percorsi
lineari con aree piu' grandi ogni tanto"): dalla bocca un corridoio dritto sale all'entrata; a nord un corridoio porta
alla stanzetta dei cristalli; a est un corridoio ad angolo retto sale alla tana, dove un goblin stringe una pietra che
brilla (la Pietra Quieta).

Fatta con le tessere del foglio 152 di Bru (tessere_caverna.py: "dentro edifici e caverne ... lo stesso identico
tileset ... UGUALE"), coi colori del foglio, e con le pareti spesse dei fogli 155 e 156:
- attorno il vuoto nero, come un precipizio (Bru, 154: "vuoto nero all'esterno come se fosse precipizio"); dove la
  roccia scende nel vuoto, alla base, un leggero nero a gradini;
- il pavimento: i ciottoli del foglio, cuciti a pezze senza giunture, coi sassolini; qualche piantina e sasso del
  foglio sparsi;
- le pareti: sopra il pavimento la parete a colonne (sud), sotto il ciglio che scende nel vuoto (nord), ai lati le
  pareti spesse due celle (la cima piatta e la cresta con la faccia di colonne); gli angoli delle stanze e delle curve
  dei corridoi tondi, coi pezzi d'angolo del foglio; al piede delle pareti l'ombra del foglio;
- le stanze lontane fra loro, coi corridoi in mezzo (Bru: "distanzia un po gli spazi aperti");
- i cristalli e il goblin con la sua pietra, ognuno con la sua ombra sul pavimento (Bru: "rimuovi i segnali di
  legno");
- al buio: la luce viene solo dai cristalli e da Lei, che respira, con la nebbiolina (BUIO, qui sotto).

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
W, H = 1536, 1120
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
# ogni tanto"): rettangoli (x0, y0, x1, y1) di pavimento, in pixel. Le stanze stanno lontane fra loro (Bru, 154:
# "distanzia un po gli spazi aperti"): fra le pareti di due cose diverse resta sempre il vuoto. I corridoi escono dalle
# stanze solo da sopra o da sotto, lontani dagli angoli tondi (che sono larghi quattro celle): a sinistra almeno 172
# pixel dall'angolo della stanza, a destra almeno 112
PIANTA = {
    'bocca': (480, 992, 544, H),            # dalla bocca, in fondo, dritto in su fino all'entrata
    'entrata': (160, 768, 912, 992),        # la prima stanza, larga
    'a_nord': (344, 544, 408, 768),         # dall'entrata in su, dritto ...
    'cristalli': (128, 352, 544, 544),      # ... fino alla stanzetta cieca dei cristalli
    'su_1': (720, 576, 784, 768),           # dall'entrata in su ...
    'a_est': (720, 512, 1184, 576),         # ... poi a destra ...
    'su_2': (1120, 320, 1184, 512),         # ... e di nuovo su
    'tana': (928, 96, 1408, 320),           # la tana del goblin
}
SPARSE = {'pianta': 9, 'sasso': 5, 'sassolino': 120}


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


# ---------------------------------------------------------------- il buio
# Bru (160): "un effetto buio su tutta la caverna dove la luce provviene solo dai cristalli? non metterne altri, il
# personaggio emana una leggera luce anche lui, il buio non deve essere totale, la luce deve pulsare, mettiamo anche
# una leggera nebbiolina nella scena". Qui solo i numeri, la pagina disegna (modello.html, buioGrotta): la luce che
# resta nel buio (moltiplicata sopra la scena: blu scuro, non nero), quanto e' schiacciata la luce (il pavimento in
# 3/4), quanto prende il colore del cristallo, i due cerchi, il tremolio, quanto si accende il cristallo stesso, la luce
# di Lei (per terra sotto i piedi, piu' schiacciata; 'corpo': quanto lei stessa ne e' accesa), la luce del giorno che
# entra dalla bocca (Bru: "vicino all'entrata simula la luce che entra da fuori ... naturale che sfoca piano piano":
# piena nel corridoio, poi un ventaglio morbido che cala fino al buio, con la polvere), la nebbiolina. Le luci dei
# cristalli escono da luci(): una per cristallo, nessun'altra.
BUIO = {
    'ambiente': [68, 74, 104],
    'schiaccia': 0.75,
    'tinta': 0.5,
    # due cerchi (Bru: "massimo due cerchi di illuminazione stessa superficie di adesso ... quello centrale piu' grande
    # e quello esterno con meno spessore"): [fin dove (parte del raggio), quanta luce], dal centro in fuori
    'anelli': [[0.53, 0.4], [0.74, 0.2]],
    # la luce trema (Bru: "l'animazione del glow e' scattosa piuttosto falla flickering"): quanto cala al piu', e tre
    # tremiti sovrapposti (volte al secondo); il cristallo stesso si accende di piu' quando la luce e' piena
    'tremolio': {'forza': 0.2, 'freq': [1.3, 2.9, 5.3]},
    'cristallo': [0.15, 0.45],
    'lei': {'r': 80, 'schiaccia': 0.6, 'anelli': [[0.47, 0.4], [0.7, 0.2]], 'corpo': 0.5, 'colore': [255, 236, 206]},
    'giorno': {'bocca': [480, 544, 992, 1120], 'lungo': 180, 'apre': 0.75, 'bordo': 12, 'morbido': [16, 0.35],
               'forza': [1.0, 0.75], 'curva': 1.7, 'colore': [255, 242, 210], 'tinta': 0.45,
               'polvere': 18, 'polvere_colore': [96, 88, 64]},
    'nebbia': {'lato': 256, 'semi': [777, 4242], 'quanto': [0.5, 0.32, 0.18, 0.08], 'veli': [0.025, 0.05, 0.075, 0.1],
               'colore': [176, 192, 218], 'vento': [[5.0, 1.0], [-3.0, 0.6]], 'nelbuio': 0.4},
}


# il margine dalle pareti (Bru: "crea un po di margine ai confini delle pareti in modo che la grafica del personaggio non
# attraversi la grafica delle pareti"): i piedi di Lei stanno lontani dalla roccia e dal vuoto MARGINE[0] pixel ai lati
# (meta' della sua figura), MARGINE[1] verso la parete sopra, MARGINE[2] verso il ciglio sotto
MARGINE = (15, 8, 6)


def lontano(libero):
    """dove i piedi di Lei possono stare: il pavimento scoperto, lontano dai bordi (fuori dalla mappa conta come
    pavimento: la bocca continua fuori)"""
    mx, su, giu = MARGINE
    H_, W_ = libero.shape
    P = np.pad(libero, ((su, giu), (mx, mx)), constant_values=True)
    m = libero.copy()
    for d in range(1, mx + 1):
        m &= P[su:su + H_, mx + d:mx + d + W_] & P[su:su + H_, mx - d:mx - d + W_]
    for d in range(1, su + 1):
        m &= P[su - d:su - d + H_, mx:mx + W_]
    for d in range(1, giu + 1):
        m &= P[su + d:su + d + H_, mx:mx + W_]
    return m


# dove arriva la luce (Bru, 164: "la luce non dovrebbe sovrapporsi alle rocce in quanto sono piu' alte dell'origine
# della luce, allo stesso modo la luce della protagonista dovrebbe al massimo illuminare la parete ma non la parte
# superiore dello stage"): tutto il pavimento; la parete che sale dal pavimento (la faccia delle colonne sopra il
# pavimento, nella stessa colonna di pixel) sempre meno salendo, fino a niente FACCIA pixel sopra (prima dei cappelli);
# la cima della roccia, le pareti di lato, il ciglio e il vuoto niente. La pagina moltiplica le luci per questa mappa
FACCIA = 40


def dove_luce(op, libero):
    """quanta luce puo' ricevere ogni pixel della mappa, da 0 a 1"""
    H_, W_ = op.shape
    libero = tc._dilata(tc._erodi(libero, 2), 2) & libero     # il pavimento vero: non le fessure fra le rocce
    lab, gr = tc._componenti(libero)
    libero = np.isin(lab, np.nonzero(gr >= 2000)[0]) & libero  # ne' le tasche piccole chiuse nella roccia
    vuoto = ~libero & ~op
    vuoto = tc._dilata(tc._erodi(vuoto, 2), 2) & vuoto          # il vuoto vero: non le fessure fra le colonne
    roccia = ~libero & ~vuoto
    r = np.zeros((H_, W_))
    r[libero] = 1.0
    d = np.full(W_, -1)          # per ogni colonna: quanto si e' saliti dall'ultimo pavimento (-1: non sopra il pavimento)
    for y in range(H_ - 1, -1, -1):
        d = np.where(libero[y], 0, np.where(roccia[y] & (d >= 0), d + 1, -1))
        su = roccia[y] & (d > 0) & (d < FACCIA)
        r[y, su] = (1 - d[su] / FACCIA) ** 1.5
    return r


def luci(cose):
    """la luce di ogni cristallo: al centro del cristallo, grande quanto lui (i cristalli grandi illuminano di piu'),
    del colore dei suoi pixel chiari; ognuna trema col suo tempo"""
    out = []
    for i, (nome, f_, x, y, piede, imp, fa) in enumerate(cose):
        if not nome.startswith('cristallo'):
            continue
        a = np.asarray(Image.open(os.path.join(LIV, f_)).convert('RGBA')).astype(float)
        px = a[a[..., 3] > 0][:, :3]
        lum = px @ np.array([0.299, 0.587, 0.114])
        c = [int(round(v)) for v in px[lum >= np.percentile(lum, 80)].mean(0)]
        h = a.shape[0]
        out.append({'x': int(x), 'y': int(round(y - piede[1] + h / 2)), 'r': int(round(115 + 1.8 * h)),
                    'colore': c, 'fase': round((i * 0.381) % 1, 3), 'pezzo': f_})
    return out


def fai(anteprime=None):
    rng = np.random.default_rng(41)
    pav, muro, piedi = tc.caverna(PIANTA, W, H, seme=43)
    muro = tc.orli(muro, pav, np.random.default_rng(7))   # i bordi dritti delle pareti di lato, a gobbe di roccia
    op = muro[..., 3] > 0
    libero = pav & ~op                                    # il pavimento scoperto
    out = np.zeros((H, W, 3))
    out[:] = tc.NERO                                      # il vuoto
    fonti = [tc.pavimento_pulito(n)[3:-3, 3:-3] for n in ('pavimento_1', 'pavimento_2')]   # senza sassolini
    out[pav] = tc.trama(fonti, W, H, rng, dove=pav)[pav]
    tc.ombra_piede(out, libero, tc.roccia_grande(op))     # l'ombra al piede della roccia
    out[op] = muro[op, :3]
    tc.sfumatura(out, op, ~pav & ~op)                     # alla base, la roccia si perde nel vuoto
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
    # l'entrata (pavimento x 160-912, y 768-992): due cristalli piccoli contro le pareti
    metti('caverna_30', 196, 960, blu, True, luce=True, nome='cristallo_blu_1')
    metti('caverna_39', 884, 836, blu, True, luce=True, nome='cristallo_blu_2')
    # la stanzetta dei cristalli (pavimento x 128-544, y 352-544), in fondo al corridoio a nord
    metti('caverna_29', 172, 404, lilla, True, luce=True, nome='cristallo_lilla_2')
    metti('caverna_37', 508, 404, lilla, True, luce=True, nome='cristallo_lilla_3')
    metti('caverna_38', 200, 500, blu, True, luce=True, nome='cristallo_blu_5')
    # la tana (pavimento x 928-1408, y 96-320): i cristalli grandi
    metti('caverna_29', 1372, 148, lilla, True, luce=True, nome='cristallo_lilla_1')
    metti('caverna_27', 1378, 296, blu, True, luce=True, nome='cristallo_blu_3')
    metti('caverna_38', 1262, 140, blu, True, luce=True, nome='cristallo_blu_4')
    # il goblin, di spalle, chino sulla pietra che brilla (la stringe davanti a se')
    GX, GY = 1196, 214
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
    sassi |= tc.spargi_piedi(out, libero & ~sassi, rng, piedi, evita=vicino)   # i sassi interi al piede delle pareti
    ombra_cose(out, libero, cose)
    rr._salva(out, os.path.join(LIV, 'caverna.png'))
    pezzi = [(f_, x, y, piede) for (n, f_, x, y, piede, imp, fa) in cose]
    # ---- dove si cammina: sul pavimento, non sulla parete, non sulle impronte delle cose
    cammino = pg.passi(tutte, bordi=False, misura=(H, W))
    cammino[~libero | sassi] = 0
    cammino[~lontano(libero)] = 0
    cammino[:, :22] = 0; cammino[:, -22:] = 0
    rr._salva(cammino, os.path.join(LIV, 'caverna_passi.png'))
    rr._salva(np.zeros((H, W, 4)), os.path.join(LIV, 'caverna_prato.png'))
    Image.fromarray(np.round(255 * dove_luce(op, libero)).astype(np.uint8), 'L').save(os.path.join(LIV, 'caverna_luce.png'))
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
                 "corridoi squadrati, al buio (la luce viene dai cristalli e da Lei); l'entrata, la stanzetta dei "
                 "cristalli, il corridoio ad angolo, la tana del goblin che stringe la Pietra Quieta.",
        "nome": "La caverna segreta",
        "mappa": "caverna.png", "scala": 1, "pixel": 1, "ingrandimento": 2,
        "pezzi": "caverna_pezzi.json", "passi": "caverna_passi.png", "prato": "caverna_prato.png",
        "fiori": "caverna_fiori.json", "luce": "caverna_luce.png",
        "limiti": [0, 0, W, H], "partenza": [512, 1100], "verso": [0, -1], "grotta": True,
        "buio": dict(BUIO, luci=luci(cose)),
        "stanze": [{"nome": "L'entrata", "rett": [90, 690, 990, H]},
                   {"nome": "I cristalli", "rett": [50, 260, 620, 690]},
                   {"nome": "Il passaggio", "rett": [640, 420, 1260, 690]},
                   {"nome": "La tana del goblin", "rett": [850, 0, 1490, 420]},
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
