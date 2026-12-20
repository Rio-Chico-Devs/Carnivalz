"""La degenza, la stanza dopo l'infermeria (Bru, dicembre 2026: "questa e' la stanza dopo la stanza con la statua e la
scrivania, ti ho diviso anche gli elementi dalla stanza nel caso ci sia bisogno di dividerli cosi da renderli
riutilizzabili").

Uso: /usr/bin/python3 -I strumenti/livelli/degenza.py STANZA ELEMENTI [anteprime] (i due disegni non sono nel repo;
2 min), o degenza.py --passi [anteprime]: solo passi, specchio e json dalla mappa e dai pezzi gia' scritti.

La stanza e il foglio degli elementi (posati sul colore del pavimento) si ricalcano insieme come le altre sale della
base (base.ricalca), con una tavolozza sola. Ogni elemento diventa un pezzo in pezzi/base/ (dove l'alfa del disegno e'
almeno 128), riusabile in altre stanze: la capsula criogenica senza il pannello coi tubi (pezzo a parte), la macchina
senza il monitor coi cavi (a parte), la flebo col suo tubicino. Nella stanza i pezzi stanno dove il disegno ha i suoi
oggetti (template matching sulla mappa ricalcata, alla stessa scala): le 15 capsule mediche (la colonna a destra e'
lo specchio), le 5 criogeniche, il terminale, la macchina, il comodino, la flebo, il carrello coi flaconi, il cestino;
cosi' Lei ci passa dietro. Il carrello coi teli e il cestino in basso non hanno un elemento uguale: pezzi ritagliati
dalla mappa. Sotto i pezzi la mappa tiene i suoi oggetti (le sagome coincidono).
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as bs  # noqa: E402

NOME = 'base_degenza'
ART = bs.ART
W, H = bs.W, bs.H
CART = 'pezzi/base/'
FONDO = np.array([30, 40, 48], np.float32)      # il pavimento: sotto gli elementi del foglio, come nella stanza

# gli elementi del foglio: l'angolo in alto a sinistra della loro sagoma nel disegno
ELEMENTI = {'capsula_crio': (628, 35), 'capsula_medica': (483, 230), 'capsula_vuota': (706, 258),
            'terminale': (661, 344), 'macchina': (513, 362), 'comodino': (787, 384), 'flebo': (606, 473),
            'carrello_flaconi': (494, 483), 'carrello_teli': (700, 491), 'cestino': (814, 501), 'porta': (486, 592),
            'lampada_muro': (770, 615)}
TUBICINO = (611, 487)                           # il tubicino della flebo, staccato dal resto
CRIO_X = (628, 715)                             # la capsula criogenica: simmetrica fra queste colonne
MACCHINA_X = 555                                # la macchina finisce qui, poi il cavo e il monitor

# dove la stanza ha gli oggetti (vicino a): si cerca il punto esatto +-14 px
VICINO = {'capsula_crio': [(563, 73), (700, 73), (836, 73), (972, 73), (1110, 73)],
          'capsula_medica': [(396, 299), (641, 299), (885, 299), (396, 399), (641, 399), (885, 399), (396, 499),
                             (641, 499), (885, 499), (396, 600), (885, 600)],
          'capsula_medica_specchio': [(1130, 299), (1130, 399), (1130, 499), (1130, 600)],
          'terminale': [(305, 460)], 'macchina': [(343, 145)], 'comodino': [(403, 169)], 'flebo': [(856, 398)],
          'carrello_flaconi': [(312, 615)], 'cestino': [(1244, 217)]}
# gli oggetti della stanza senza un elemento uguale: ritagliati dalla mappa nel riquadro (i pixel chiari, piu' il
# bordo scuro di un pixel)
DALLA_STANZA = {'carrello_teli_degenza': [300, 236, 368, 318], 'cestino_degenza': [848, 655, 886, 708]}

# l'ingombro sul pavimento di ogni pezzo: [x0, quanto sopra il piede, x1 dalla destra] (pixel del pezzo)
INGOMBRO = {'capsula_crio': (0, 38, 0), 'capsula_medica': (4, 32, 2), 'capsula_medica_specchio': (2, 32, 4),
            'terminale': (0, 26, 0), 'macchina': (0, 22, 0), 'comodino': (0, 18, 0), 'flebo': (2, 14, 2),
            'carrello_flaconi': (0, 28, 0), 'cestino': (2, 20, 2), 'carrello_teli_degenza': (4, 30, 4),
            'cestino_degenza': (2, 18, 2)}

# il pavimento: fra le pareti (l'angolo in alto a destra e' smussato), piu' il passaggio della porta in basso
PAVIMENTO = [[(297, 200), (1262, 200), (1292, 214), (1292, 707), (728, 707), (728, 756), (614, 756), (614, 707),
              (297, 707)]]
SEMI = [(671, 650)]
NOMI_IT = 'La degenza'


def ricalca_insieme(stanza, elementi):
    """la stanza sopra, gli elementi (sul pavimento) sotto: una tavolozza sola"""
    R = np.asarray(Image.open(stanza).convert('RGB'))
    E = np.asarray(Image.open(elementi).convert('RGBA')).astype(np.float32)
    assert R.shape[:2] == (H, W) and E.shape[:2] == (H, W), (R.shape, E.shape)
    a = E[..., 3:] / 255
    Ec = (E[..., :3] * a + FONDO * (1 - a)).round().astype(np.uint8)
    bs.H = 2 * H
    try:
        tutto, n = bs.ricalca(np.vstack([R, Ec]), NOME)
    finally:
        bs.H = H
    return tutto[:H], tutto[H:], E[..., 3] >= 128, n


def sagome(alfa):
    """nome -> (maschera, x, y) di ogni pezzo del foglio, ritagliata al suo riquadro"""
    n, et, st, _ = cv2.connectedComponentsWithStats(alfa.astype(np.uint8), connectivity=8)

    def comp(xy):
        for i in range(1, n):
            if abs(st[i][0] - xy[0]) <= 2 and abs(st[i][1] - xy[1]) <= 2:
                return et == i
        raise KeyError(xy)

    out = {}
    for nome, xy in ELEMENTI.items():
        m = comp(xy)
        if nome == 'flebo':
            m |= comp(TUBICINO)
        if nome == 'capsula_crio':
            tutto = m.copy()
            ys, xs = np.nonzero(m)
            tieni = (xs <= CRIO_X[1])
            dx = xs > (CRIO_X[0] + CRIO_X[1]) / 2           # a destra resta solo cio' che ha lo specchio a sinistra
            sx = CRIO_X[0] + CRIO_X[1] - xs
            tieni &= ~dx | m[ys, np.clip(sx, 0, W - 1)]
            m = np.zeros_like(m)
            m[ys[tieni], xs[tieni]] = True
            out['pannello_tubi'] = tutto & ~m
        if nome == 'macchina':
            out['monitor_cavi'] = m.copy()
            out['monitor_cavi'][:, :MACCHINA_X + 1] = False
            m[:, MACCHINA_X + 1:] = False
        out[nome] = m
    for nome, m in list(out.items()):
        ys, xs = np.nonzero(m)
        out[nome] = (m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min()))
    return out


def scrivi_pezzo(nome, rgb, m):
    im = np.dstack([rgb, np.where(m, 255, 0).astype(np.uint8)])
    im[~m, :3] = 0
    Image.fromarray(im).save(os.path.join(ART, CART + nome + '.png'))


def pezzi_elementi(el, alfa):
    """ogni elemento del foglio come pezzo (anche la capsula medica a specchio, per la colonna a destra)"""
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    sg = sagome(alfa)
    for nome, (m, x, y) in sg.items():
        h, w = m.shape
        scrivi_pezzo(nome, el[y:y + h, x:x + w], m)
    m, x, y = sg['capsula_medica']
    h, w = m.shape
    scrivi_pezzo('capsula_medica_specchio', el[y:y + h, x:x + w][:, ::-1], m[:, ::-1])
    return sorted(sg) + ['capsula_medica_specchio']


def leggi_pezzo(nome):
    a = np.asarray(Image.open(os.path.join(ART, CART + nome + '.png')).convert('RGBA'))
    return a[..., :3], a[..., 3] > 0


def trova_posti(mappa):
    """il punto di ogni oggetto della stanza: l'elemento (coi suoi pixel ricalcati) col residuo piu' basso"""
    St = mappa.astype(np.float32)
    posti = []
    for nome, vic in VICINO.items():
        t, m = leggi_pezzo(nome)
        h, w = m.shape
        mk = np.dstack([m.astype(np.float32)] * 3)
        for vx, vy in vic:
            x0, y0 = vx - 14, vy - 14
            zona = St[y0:y0 + h + 28, x0:x0 + w + 28]
            res = cv2.matchTemplate(zona, t.astype(np.float32), cv2.TM_SQDIFF, mask=mk) / (m.sum() * 3)
            v, _, (px, py), _ = cv2.minMaxLoc(res)
            posti.append([CART + nome + '.png', x0 + px, y0 + py + h, 0, h])
            print('  ', nome, 'in', (x0 + px, y0 + py), 'scarto', round(float(np.sqrt(v)), 1))
    return posti


def pezzi_stanza(mappa):
    """gli oggetti senza elemento: i pixel chiari o colorati del riquadro, i buchi piccoli chiusi, piu' un pixel di
    bordo"""
    out = []
    for nome, (x0, y0, x1, y1) in DALLA_STANZA.items():
        r = mappa[y0:y1, x0:x1].astype(int)
        chiaro = (r.max(-1) > 90) | ((r.max(-1) - r.min(-1)) > 40)
        n, et, st, _ = cv2.connectedComponentsWithStats(chiaro.astype(np.uint8), connectivity=8)
        grande = np.isin(et, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 40])
        n, et, st, _ = cv2.connectedComponentsWithStats((~grande).astype(np.uint8), connectivity=4)
        bordo = np.zeros_like(grande)
        bordo[[0, -1], :] = True
        bordo[:, [0, -1]] = True
        fuori = np.isin(et, np.unique(et[bordo]))
        buchi = ~grande & ~fuori & np.isin(et, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] <= 24])
        m = cv2.dilate((grande | buchi).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        ys, xs = np.nonzero(m)
        m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        X, Y = x0 + int(xs.min()), y0 + int(ys.min())
        h, w = m.shape
        scrivi_pezzo(nome, mappa[Y:Y + h, X:X + w], m)
        out.append([CART + nome + '.png', X, Y + h, 0, h])
        print('  ', nome, 'in', (X, Y), (w, h))
    return out


def ostacoli(pezzi):
    rett = []
    for f, x, y, px, py in pezzi:
        nome = f[len(CART):-4]
        w = Image.open(os.path.join(ART, f)).size[0]
        a, su, b = INGOMBRO[nome]
        X = x - px
        rett.append([X + a, y - su, X + w - b, y + 1])
    return rett


def scrivi(mappa, pezzi):
    bs.PAVIMENTO[NOME] = PAVIMENTO
    bs.OSTACOLI[NOME] = ostacoli(pezzi)
    bs.SEMI[NOME] = SEMI
    Image.fromarray(mappa).save(os.path.join(ART, NOME + '.png'))
    ok = bs.passi(NOME)
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, NOME + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, NOME + '_prato.png'))
    sp, _ = bs.specchio(NOME, mappa)
    im = np.zeros((H, W, 4), np.uint8)
    im[sp] = 255
    Image.fromarray(im).save(os.path.join(ART, NOME + '_specchio.png'))
    nota = 'Scritto da strumenti/livelli/degenza.py: non toccare a mano.'
    with open(os.path.join(ART, NOME + '_fiori.json'), 'w') as f:
        json.dump({'_nota': nota, 'fiori': []}, f)
    with open(os.path.join(ART, NOME + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': nota, 'pezzi': pezzi}, f)
    meta = {'nome': NOMI_IT, 'partenza': list(SEMI[0]), 'verso': [0, -1],
            '_nota': 'La degenza, ricalcata dal disegno di Bru da strumenti/livelli/degenza.py.',
            'stanze': [{'nome': NOMI_IT, 'rett': [0, 0, W, H]}],
            'mappa': NOME + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': NOME + '_pezzi.json', 'passi': NOME + '_passi.png', 'prato': NOME + '_prato.png',
            'fiori': NOME + '_fiori.json', 'limiti': [0, 0, W, H], 'grotta': True,
            'specchio': NOME + '_specchio.png'}
    with open(os.path.join(ART, NOME + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    return ok


def main():
    solo = sys.argv[1] == '--passi'
    prove = (sys.argv[2] if len(sys.argv) > 2 else None) if solo else (sys.argv[3] if len(sys.argv) > 3 else None)
    if prove:
        os.makedirs(prove, exist_ok=True)
    if solo:
        mappa = np.asarray(Image.open(os.path.join(ART, NOME + '.png')).convert('RGB'))
        with open(os.path.join(ART, NOME + '_pezzi.json')) as f:
            pezzi = json.load(f)['pezzi']
        n = '-'
    else:
        mappa, el, alfa, n = ricalca_insieme(sys.argv[1], sys.argv[2])
        print('elementi', pezzi_elementi(el, alfa))
        pezzi = trova_posti(mappa) + pezzi_stanza(mappa)
    ok = scrivi(mappa, pezzi)
    if prove:
        bs.anteprima_passi(mappa, ok, os.path.join(prove, NOME + '_passi.png'))
        v = mappa.copy()
        for f, x, y, px, py in pezzi:
            p = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))
            h, w = p.shape[:2]
            X, Y = x - px, y - py
            v[Y:Y + h, X:X + w][p[..., 3] > 0] = p[..., :3][p[..., 3] > 0]
        Image.fromarray(v).save(os.path.join(prove, NOME + '_pezzi.png'))
    print(NOME, 'colori', n, 'pezzi', len(pezzi), 'passi', int(ok.sum()))


if __name__ == '__main__':
    main()
