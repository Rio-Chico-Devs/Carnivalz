"""Sotto il corridoio di Edge III headquarters, dai tre disegni di Bru (dicembre 2026: "ecco le tre scene, entrando
nel tubo scendi giu', ovvero dove vedi i laser con la porta, da li' vai su e hai i nuovi corridoi").

Uso: /usr/bin/python3 -I strumenti/livelli/hall.py CORRIDOI HALL SOTTO [anteprime] (i disegni non sono nel repo;
3 min), o hall.py --passi [anteprime]: pezzi, passi, specchio e json dalle mappe gia' scritte (dopo aver importato
ritocchi dell'editor nelle mappe: i pezzi si ritagliano dalla mappa).

- base_corridoi, "I corridoi": la porta in alto e' quella in fondo al corridoio (base.py), visto dall'altra parte;
  in basso il passaggio scende alla hall; a destra e a sinistra i corridoi continuano (per ora chiusi).
- base_hall, "La hall": l'arco in alto porta su ai corridoi; il tubo (l'ascensore di vetro) scende alla hall di sotto.
- base_sotto, "La hall di sotto": la stessa sala col tubo, la porta coi laser in basso (chiusa), le casse.

I tre disegni si ricalcano insieme come le altre sale (base.ricalca), con una tavolozza sola. I mobili liberi sono
pezzi ritagliati dalla mappa (in pezzi/base/<scena>/, non nell'editor: si ritocca la scena), coi pixel che non hanno
i colori del pavimento; quelli lunghi verso il fondo (il bancone, i divani di lato, le fioriere
lunghe) a fasce di 8 righe, ogni fascia col piede alla sua profondita' (la riga piu' quanto il mobile e' alto), cosi'
Lei ci passa dietro e accanto. Quelli contro il muro con dei buchi (le fioriere al muro, le piante negli angoli) sono
solo ostacoli. L'ingombro sul pavimento: le ultime D righe della sagoma, riga per riga da un bordo all'altro.
"""
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as bs  # noqa: E402

ART = bs.ART
W, H = bs.W, bs.H
SCENE = ['base_corridoi', 'base_hall', 'base_sotto']          # i disegni, nell'ordine degli argomenti
NOMI_IT = {'base_corridoi': 'I corridoi', 'base_hall': 'La hall', 'base_sotto': 'La hall di sotto'}
SEMI = {'base_corridoi': [(672, 380)], 'base_hall': [(672, 450)], 'base_sotto': [(330, 450)]}
VERSO = {'base_corridoi': [0, 1], 'base_hall': [0, 1], 'base_sotto': [0, 1]}

# dove Lei cammina (i passaggi stretti quanto basta perche' non si sovrapponga ai muri accanto)
PAVIMENTO = {
    'base_corridoi': [[(0, 327), (1344, 327), (1344, 437), (1170, 437), (1170, 409), (1140, 409), (1140, 421),
                       (736, 421), (736, 756), (607, 756), (607, 421), (200, 421), (200, 409), (175, 409),
                       (175, 435), (0, 435)],
                      [608, 198, 736, 330]],                      # davanti alla porta in alto
    'base_hall': [[(88, 346), (116, 329), (608, 329), (608, 203), (628, 203), (628, 100), (717, 100), (717, 203),
                   (736, 203), (736, 329), (1256, 329), (1256, 652), (1241, 667), (102, 667), (88, 652)]],
    'base_sotto': [[(88, 346), (116, 329), (608, 329), (608, 198), (736, 198), (736, 329), (1256, 329), (1256, 652),
                    (1241, 667), (859, 667), (859, 586), (818, 547), (526, 547), (486, 586), (486, 667), (102, 667),
                    (88, 652)]],
}
# il pavimento intero, per lo specchio (fino ai muri)
SPECCHIO = {
    'base_corridoi': [[(0, 325), (552, 325), (587, 305), (588, 192), (755, 192), (756, 305), (790, 325), (1344, 325),
                       (1344, 438), (1170, 438), (1170, 412), (1140, 412), (1140, 424), (755, 424), (755, 756),
                       (588, 756), (588, 424), (200, 424), (200, 412), (175, 412), (175, 438), (0, 438)]],
    'base_hall': [[(86, 346), (114, 327), (588, 327), (588, 197), (756, 197), (756, 327), (1258, 327), (1258, 654),
                   (1242, 670), (100, 670), (86, 655)]],
    'base_sotto': [[(86, 346), (114, 327), (588, 327), (588, 190), (756, 190), (756, 327), (1258, 327), (1258, 654),
                    (1242, 670), (860, 670), (860, 585), (820, 545), (524, 545), (484, 585), (484, 670), (100, 670),
                    (86, 655)]],
}
# i piedi delle colonne sul muro di fondo
_COL = [[172, 318, 206, 338], [427, 318, 461, 338], [884, 318, 919, 338], [1139, 318, 1176, 338]]
COLONNE = {n: _COL for n in SCENE}

# dove il pavimento e' libero: i suoi colori non sono dei mobili
CAMPIONI = {
    'base_corridoi': [(220, 345, 560, 405), (780, 350, 1130, 405), (630, 430, 715, 470), (630, 600, 715, 740),
                      (620, 210, 720, 320)],
    'base_hall': [(300, 345, 900, 485), (260, 525, 300, 660), (900, 450, 1040, 660), (620, 210, 720, 320),
                  (560, 490, 800, 530)],
    'base_sotto': [(300, 345, 480, 520), (260, 525, 470, 590), (880, 450, 1040, 660), (620, 210, 720, 320),
                   (560, 520, 800, 540)],
}

# i mobili: riquadri (uno o piu'), h = quanto e' alto (0: una fascia sola), D = righe d'ingombro sul pavimento,
# pezzo = se Lei ci passa dietro (altrimenti solo ostacolo), piede = il piede del pezzo se non e' il fondo,
# porta = un riquadro dell'ingombro che resta libero (le porte del tubo: l'uscita sta li' dentro, cosi' chi passa
# davanti al tubo non ci finisce dentro)
def M(*riq, h=0, D=24, pezzo=True, piede=None, porta=None):
    return {'riq': [list(r) for r in riq], 'h': h, 'D': D, 'pezzo': pezzo, 'piede': piede, 'porta': porta}


DESTRA = {   # il salotto a destra e il tubo, uguali nelle due hall
    'bancomat': M((825, 268, 870, 344), D=14), 'ascensore': M((952, 142, 1067, 372), D=50, piede=345, porta=(990, 348, 1031, 373)),
    'terminale': M((1062, 305, 1086, 369), D=12),
    'poltrona_c1': M((1140, 331, 1200, 390), D=30), 'poltrona_c2': M((1080, 388, 1132, 456), D=30),
    'tavolo_c1': M((1146, 390, 1196, 462), D=40), 'divano_c1': M((1206, 368, 1257, 474), h=30, D=76),
    'divano_c2': M((1102, 510, 1202, 576), D=30), 'poltrona_c3': M((1040, 570, 1092, 638), D=30),
    'tavolo_c2': M((1108, 580, 1196, 634), D=26), 'divano_c3': M((1206, 552, 1257, 654), h=30, D=72),
    'divano_c4': M((1092, 628, 1210, 671), D=22),
}
BANCONE = M((212, 312, 253, 526), (84, 420, 256, 526), h=32, D=200)
MOBILI = {
    'base_corridoi': {
        'fioriera_1': M((70, 284, 164, 348), D=20, pezzo=False), 'fioriera_2': M((462, 284, 558, 348), D=20, pezzo=False),
        'fioriera_3': M((1180, 284, 1276, 348), D=20, pezzo=False), 'boccione': M((824, 250, 860, 348), D=16),
        'fioriera_sx': M((587, 478, 626, 590), h=40, D=66), 'fioriera_dx': M((717, 478, 756, 590), h=40, D=66),
    },
    'base_hall': dict(DESTRA, **{
        'bancone': BANCONE, 'pianta_1': M((78, 278, 150, 362), D=16, pezzo=False),
        'pianta_2': M((88, 596, 152, 671), D=16), 'panca': M((142, 630, 262, 671), D=16),
        'poltrona_a1': M((306, 562, 354, 628), D=30), 'tavolo_a': M((372, 568, 436, 622), D=26),
        'poltrona_a2': M((451, 562, 503, 628), D=30), 'poltrona_a3': M((373, 625, 433, 671), D=26),
        'fioriera_a': M((500, 526, 543, 660), h=40, D=92), 'divano_b1': M((542, 541, 593, 642), h=30, D=70),
        'tavolo_b': M((630, 568, 714, 622), D=26), 'divano_b2': M((613, 630, 731, 671), D=22),
        'divano_b3': M((751, 541, 802, 642), h=30, D=70), 'tavolino_b': M((736, 636, 774, 671), D=16),
        'fioriera_b': M((801, 526, 844, 660), h=40, D=92), 'pianta_3': M((842, 596, 900, 671), D=16),
        'pianta_4': M((1198, 270, 1262, 362), D=16, pezzo=False),
        'fioriera_c': M((1112, 462, 1206, 530), D=26), 'pianta_5': M((1200, 462, 1257, 560), D=16),
    }),
    'base_sotto': dict(DESTRA, **{
        'bancone': BANCONE, 'divano_sx': M((88, 550, 127, 648), h=30, D=66), 'panca': M((142, 628, 262, 671), D=16),
        'casse': M((340, 596, 484, 671), D=30), 'fioriera_muro': M((462, 284, 558, 348), D=20, pezzo=False),
        'fioriera_csx': M((500, 368, 542, 500), h=40, D=90), 'divano_csx': M((542, 378, 592, 478), h=30, D=68),
        'tavolo_centro': M((630, 406, 714, 458), D=26), 'divano_centro': M((612, 466, 730, 515), D=24),
        'tavolino_centro': M((735, 472, 774, 512), D=16), 'divano_cdx': M((750, 378, 802, 478), h=30, D=68),
        'fioriera_cdx': M((802, 368, 844, 500), h=40, D=90), 'fioriera_c': M((1112, 462, 1252, 530), D=26),
    }),
}
# l'arco in cima alla hall: come quello del corridoio (base.arco), Lei ci passa sotto
ARCO = {'base_hall': ([588, 50, 756, 201], (672, 150))}
FASCIA = 8


def chiave(a):
    a = a.astype(np.int64)
    return a[..., 0] << 16 | a[..., 1] << 8 | a[..., 2]


def colori_pavimento(nome, mappa):
    k = chiave(mappa)
    conta = {}
    for x0, y0, x1, y1 in CAMPIONI[nome]:
        v, c = np.unique(k[y0:y1, x0:x1], return_counts=True)
        for a, b in zip(v.tolist(), c.tolist()):
            conta[a] = conta.get(a, 0) + b
    tot = dict(zip(*[x.tolist() for x in np.unique(k, return_counts=True)]))
    # i chiari (muri, cuscini) che capitano nei campioni per poco non sono pavimento
    return np.array([a for a, b in conta.items()
                     if b >= 20 and (b >= 0.1 * tot[a] or max(a >> 16, a >> 8 & 255, a & 255) <= 70)])


def sagoma(mappa, pav, riq):
    """il mobile: nel riquadro i pixel senza i colori del pavimento, le parti di almeno 30 pixel, i buchi chiusi, piu'
    un pixel di bordo (dentro il riquadro)"""
    dentro = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in riq:
        dentro[y0:y1, x0:x1] = True
    ogg = dentro & ~np.isin(chiave(mappa), pav)
    n, et, st, _ = cv2.connectedComponentsWithStats(ogg.astype(np.uint8), connectivity=8)
    m = np.isin(et, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 30])
    ys, xs = np.nonzero(dentro)
    box = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    # i buchi: quello che non tocca il bordo dei riquadri
    n, et = cv2.connectedComponents((dentro & ~m).astype(np.uint8), connectivity=4)
    tocca = set(np.unique(et[box][[0, -1], :]).tolist()) | set(np.unique(et[box][:, [0, -1]]).tolist())
    tocca |= set(np.unique(et[~dentro]).tolist())
    buchi = (et > 0) & ~np.isin(et, list(tocca))
    m = (m | buchi)
    m = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & dentro
    return m


def pezzi_scena(nome, mappa):
    """ritaglia i pezzi; torna (pezzi, ostacoli, maschere)"""
    corto = nome[5:]
    cart = os.path.join(ART, 'pezzi', 'base', corto)
    if os.path.isdir(cart):
        shutil.rmtree(cart)
    os.makedirs(cart)
    pav = colori_pavimento(nome, mappa)
    pezzi, ost, tutte = [], np.zeros((H, W), bool), np.zeros((H, W), bool)
    for ogg, d in MOBILI[nome].items():
        m = sagoma(mappa, pav, d['riq'])
        ys, xs = np.nonzero(m)
        if not len(ys):
            print('   VUOTO', nome, ogg)
            continue
        fondo = int(ys.max())
        tutte |= m
        for y in range(fondo - d['D'], fondo + 1):            # l'ingombro: riga per riga da un bordo all'altro
            r = np.nonzero(m[y])[0]
            if len(r):
                ost[y, r.min():r.max() + 1] = True
        if d['porta']:
            x0, y0, x1, y1 = d['porta']
            ost[y0:y1, x0:x1] = False
        if not d['pezzo']:
            continue
        piede = d['piede'] or fondo + 1
        # le fasce: il piede di ogni riga e' la riga piu' l'altezza del mobile (al massimo il piede del mobile)
        righe = list(range(int(ys.min()), fondo + 1))
        if d['h']:
            gruppi = {}
            for y in righe:
                fy = min(piede, (y // FASCIA * FASCIA + FASCIA - 1) + d['h'] + 1)
                gruppi.setdefault(fy, []).append(y)
        else:
            gruppi = {piede: righe}
        for i, (fy, rr) in enumerate(sorted(gruppi.items())):
            y0, y1 = rr[0], rr[-1] + 1
            mm = m[y0:y1]
            cx = np.nonzero(mm.any(0))[0]
            if not len(cx):
                continue
            x0, x1 = int(cx.min()), int(cx.max()) + 1
            mm = mm[:, x0:x1]
            im = np.dstack([mappa[y0:y1, x0:x1], np.where(mm, 255, 0).astype(np.uint8)])
            im[~mm, :3] = 0
            f = 'pezzi/base/%s/%s%s.png' % (corto, ogg, '_%d' % i if len(gruppi) > 1 else '')
            Image.fromarray(im).save(os.path.join(ART, f))
            pezzi.append([f, x0, fy, 0, fy - y0])
    if nome in ARCO:
        (x0, y0, x1, y1), (sx, sy) = ARCO[nome]
        p = mappa[y0:y1, x0:x1]
        _, et = cv2.connectedComponents((p.astype(int).sum(-1) < 200).astype(np.uint8), connectivity=4)
        a = np.where(et == et[sy - y0, sx - x0], 0, 255).astype(np.uint8)
        f = 'pezzi/base/%s/arco.png' % corto
        Image.fromarray(np.dstack([p, a])).save(os.path.join(ART, f))
        pezzi.append([f, x0, y1, 0, y1 - y0])
    return pezzi, ost, tutte


def passi(nome, ost):
    m = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(m)
    bs.figure(d, PAVIMENTO[nome], 255)
    bs.figure(d, COLONNE.get(nome, []), 0)
    ok = (np.asarray(m) > 0) & ~ost
    lib = np.ones_like(ok)
    for dx, dy in bs.pz.ANGOLI:
        lib &= np.roll(np.roll(ok, -dy, 0), -dx, 1)
    n, et = cv2.connectedComponents(lib.astype(np.uint8), connectivity=4)
    tieni = np.zeros_like(lib)
    for x, y in SEMI[nome]:
        assert et[y, x] > 0, (nome, x, y)
        tieni |= et == et[y, x]
    box = np.zeros_like(ok)
    for dx in range(-5, 5):
        box |= np.roll(tieni, dx, 1)
    piede = np.zeros_like(ok)
    for dy in range(-3, 3):
        piede |= np.roll(box, dy, 0)
    return ok & piede


def specchio(nome, mappa, tutte):
    if not SPECCHIO[nome]:                       # pavimento chiaro (la stanza della protagonista): niente riflesso
        return np.zeros((H, W), bool)
    bs.PAVIMENTO[nome] = SPECCHIO[nome]
    sp, _ = bs.specchio(nome, mappa)
    sp &= ~tutte
    return sp


def scrivi(nome, mappa, prove=None, fonte='hall.py', nota_meta='Sotto il corridoio di Edge III headquarters'):
    pezzi, ost, tutte = pezzi_scena(nome, mappa)
    ok = passi(nome, ost)
    sp = specchio(nome, mappa, tutte)
    Image.fromarray(mappa).save(os.path.join(ART, nome + '.png'))
    for suff, mk in (('_passi', ok), ('_specchio', sp), ('_prato', np.zeros((H, W), bool))):
        if suff == '_specchio' and not sp.any():
            continue
        im = np.zeros((H, W, 4), np.uint8)
        im[mk] = 255
        Image.fromarray(im).save(os.path.join(ART, nome + suff + '.png'))
    nota = 'Scritto da strumenti/livelli/%s: non toccare a mano.' % fonte
    with open(os.path.join(ART, nome + '_fiori.json'), 'w') as f:
        json.dump({'_nota': nota, 'fiori': []}, f)
    with open(os.path.join(ART, nome + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': nota, 'pezzi': pezzi}, f)
    meta = {'nome': NOMI_IT[nome], 'partenza': list(SEMI[nome][0]), 'verso': VERSO[nome],
            '_nota': '%s: ricalcata dal disegno di Bru da strumenti/livelli/%s.' % (nota_meta, fonte),
            'stanze': [{'nome': NOMI_IT[nome], 'rett': [0, 0, W, H]}],
            'mappa': nome + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': nome + '_pezzi.json', 'passi': nome + '_passi.png', 'prato': nome + '_prato.png',
            'fiori': nome + '_fiori.json', 'limiti': [0, 0, W, H], 'grotta': True}
    if sp.any():
        meta['specchio'] = nome + '_specchio.png'
    with open(os.path.join(ART, nome + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        bs.anteprima_passi(mappa, ok, os.path.join(prove, nome + '_passi.png'))
        v = (mappa * 0.55).astype(np.uint8)
        for f, x, y, px, py in pezzi:
            p = np.asarray(Image.open(os.path.join(ART, f)).convert('RGBA'))
            h, w = p.shape[:2]
            X, Y = x - px, y - py
            a = p[..., 3] > 0
            v[Y:Y + h, X:X + w][a] = p[..., :3][a]
        Image.fromarray(v).save(os.path.join(prove, nome + '_pezzi.png'))
        v = mappa.copy()
        v[sp] = (v[sp] * 0.4 + np.array([0, 160, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, nome + '_specchio.png'))
    print(nome, 'pezzi', len(pezzi), 'passi', int(ok.sum()), 'specchio', int(sp.sum()))


# i tre raggi della porta coi laser (base_sotto): il ricalco li lascia con l'alone seghettato, qui sono ridisegnati a
# bande piatte come nel disegno: il nucleo (una riga chiara fra due rosa), poi l'alone sul fondo in tre gradini, e
# attorno agli emettitori lo stesso alone tondo. Sotto l'alone c'e' il fondo della porta: ogni pixel tinto del ricalco
# torna al grigio della porta (fra quelli sopra e sotto i raggi) che tinto gli somiglia di piu'.
LASER = {'righe': (621, 650, 681), 'x': (576, 767), 'rosso': (232, 70, 80),
         'nucleo': ((254, 194, 188), (238, 162, 158)), 'alfa': (0.45, 0.45, 0.28, 0.28, 0.13)}


def laser(mappa):
    m = mappa.astype(np.int32).copy()
    R = np.array(LASER['rosso']); xa, xb = LASER['x']
    ecc = lambda c: c[..., 0] - (c[..., 1] + c[..., 2]) / 2
    # i grigi della porta: sopra e sotto i raggi, non tinti
    cam = np.vstack([m[cy + dy, xa:xb + 1] for cy in LASER['righe'] for dy in list(range(-12, -6)) + list(range(7, 13))])
    cam = cam[ecc(cam) < 15]
    col, n = np.unique(cam, axis=0, return_counts=True)
    P = col[n >= 3]
    alfe = np.array([0.0, 0.13, 0.2, 0.28, 0.35, 0.45, 0.55, 0.65])
    tinte = (P[:, None, :] * (1 - alfe[None, :, None]) + R * alfe[None, :, None]).reshape(-1, 3)
    for cy in LASER['righe']:
        y0, y1, x0, x1 = cy - 9, cy + 10, xa - 10, xb + 11
        blocco = m[y0:y1, x0:x1]
        fondo = blocco.copy()
        tinto = ecc(blocco) > 20
        chiaro = blocco.sum(-1) > 560                      # il nucleo: il fondo non si vede
        T = blocco[tinto & ~chiaro]
        if len(T):
            k = ((T[:, None, :] - tinte[None]) ** 2).sum(-1).argmin(1)
            fondo[tinto & ~chiaro] = P[k // len(alfe)]
        for y in range(y1 - y0):                           # sotto il nucleo: il fondo delle righe accanto
            for x in range(x1 - x0):
                if chiaro[y, x]:
                    yy = y + (2 if y + y0 >= cy else -2)
                    fondo[y, x] = fondo[min(max(yy, 0), y1 - y0 - 1), x]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx = np.where(xx < xa, xa - xx, np.where(xx > xb, xx - xb, 0))
        d = np.round(np.hypot(dx, yy - cy)).astype(int)
        out = fondo.copy()
        for i, a in enumerate(LASER['alfa']):
            s = d == i + 2
            out[s] = np.round(fondo[s] * (1 - a) + R * a)
        out[d == 1] = LASER['nucleo'][1]
        out[d == 0] = LASER['nucleo'][0]
        m[y0:y1, x0:x1] = out
    return m.astype(np.uint8)


def main():
    solo = sys.argv[1] == '--passi'
    prove = sys.argv[2 if solo else 4] if len(sys.argv) > (2 if solo else 4) else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    if solo:
        mappe = [np.asarray(Image.open(os.path.join(ART, n + '.png')).convert('RGB')) for n in SCENE]
    else:
        R = [np.asarray(Image.open(f).convert('RGB')) for f in sys.argv[1:4]]
        assert all(r.shape[:2] == (H, W) for r in R)
        bs.H = 3 * H
        try:
            tutto, n = bs.ricalca(np.vstack(R), 'base_hall')
        finally:
            bs.H = H
        mappe = [tutto[i * H:(i + 1) * H] for i in range(3)]
        mappe[2] = laser(mappe[2])
        print('colori', n)
    for nome, mappa in zip(SCENE, mappe):
        scrivi(nome, np.ascontiguousarray(mappa), prove)


if __name__ == '__main__':
    main()
