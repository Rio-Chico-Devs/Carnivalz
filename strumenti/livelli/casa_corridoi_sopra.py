"""La grande casa, di sopra: i due corridoi dietro le porte delle balconate (dicembre 2026; Bru: "attraverso la porta sinistra
si va in un corridoio che va a sinistra con due porte ben distanti ... dall'altra parte un altro corridoio che ha altre due
porte ... dal corridoio destro alla fine si puo' andare su in soffitta") e quello della vecchia (v234, Bru: "a sinistra delle
scale su, fai il corridoio di destra che avra' una porta che porta alla stanza della vecchia").

  /usr/bin/python3 -I strumenti/livelli/casa_corridoi_sopra.py [cartella_prove]             2 s, dalla mappa di
                                                                                             casa_corridoio_alto e dai pezzi
  /usr/bin/python3 -I strumenti/livelli/casa_corridoi_sopra.py --passi [cartella_prove]     pezzi, passi e json dalle mappe
  (--zona ZONA davanti: una sola; i calcinacci li fa casa_macerie_pezzi.py)

Poi casa_stanze.py (le uscite) e notte.py --zona per tutti e tre.

Sono fatti col corridoio di legno disegnato da Bru (casa_scale.py, casa_corridoio_alto): stessa parete, stesso parquet, stessa
cornice. A sinistra il suo tratto lungo, senza scale; a destra il suo corridoio specchiato, con le scale in fondo che vanno su
in soffitta. Quello della vecchia, a terra a sinistra della scala col bivio, e' il gemello di casa_corridoio_alto: si scende la
scaletta e invece del ramo in basso si va dritti a sinistra, dove la carta si stacca e il parquet e' sfondato: di la' e' crollato
tutto (casa_crollo.py)."""
import copy
import json
import os
import sys

import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci    # noqa: E402
import casa_scale as cs      # noqa: E402

W, H, TERRA = 1344, 756, 487
SX, DX, VX = 'casa_corridoio_sx', 'casa_corridoio_dx', 'casa_corridoio_vecchia'
CAPO = 89                         # dove finisce a sinistra il corridoio di sinistra (269 - 5 caselle)
# le porte sulla parete: il pezzo, il mezzo, dove va
PORTE = {SX: [('porta_arco', 232, 'peluche'), ('porta_arco', 956, 'bagno')],
         DX: [('porta_doppia', 336, 'genitori'), ('porta_arco', 706, 'ripostiglio')],
         VX: [('porta_doppia', 596, 'vecchia')]}
# sulla parete: il pezzo, il mezzo, la riga piu' alta
MURO = {SX: [('quadro_ragazza', 342, 372), ('specchio', 594, 366), ('quadro_vecchia', 838, 372)],
        DX: [('quadro_uomo', 521, 372)],
        VX: [('quadro_vecchia', 712, 372), ('quadro_famiglia', 1128, 92), ('specchio', 1006, 86), ('strappo_2', 330, 413),
             ('strappo_0', 416, 360), ('strappo_alto', 282, 360), ('strappo_lungo', 140, 366), ('strappo_2', 214, 413),
             ('strappo_alto', 40, 360), ('strappo_2', 22, 413)]}
# in piedi contro la parete: il pezzo, x, y del piede, (largo, fondo) dell'ostacolo
PIEDI = {SX: [('pianta_secca', 1160, 506, (26, 8)), ('vaso', 116, 506, (28, 8))],
         DX: [('armatura_ferro_ascia_dx', 268, 502, (28, 8)), ('armatura_ferro_ascia_sx', 404, 502, (28, 8))],
         VX: [('credenza', 1226, 228, (58, 12)), ('vaso_2', 1290, 224, (24, 8)), ('pendolo', 508, 502, (32, 8)),
              ('vaso', 676, 504, (28, 8)), ('credenza_specchio', 400, 504, (58, 10)), ('pianta_secca', 446, 502, (24, 8)),
              ('sasso_3', 250, 506, (26, 8)), ('mucchio_2', 62, 512, (60, 16)), ('sasso_5', 118, 510, (16, 6)),
              ('trave_1', 190, 548, (40, 8))]}
MACERIE = 'pezzi/casa/macerie/'


def sinistra(K):
    M = np.zeros_like(K); M[:] = cs.NERO
    x = np.arange(CAPO, 1209)
    M[326:TERRA, CAPO:1209] = K[326:TERRA, 640 + (x - 640) % 269]        # la parete: quattro motivi alla volta
    M[326:TERRA, 640:1209] = K[326:TERRA, 640:1209]
    M[TERRA:576, 638:1224] = K[TERRA:576, 638:1224]                    # il pavimento: 14 caselle piu' in la'
    M[TERRA:576, 134:638] = K[TERRA:576, 638:1142]
    M[TERRA:576, CAPO:161] = K[TERRA:576, 269:341]                     # il capo, con l'ombra del muro
    M[560:576, 134:640] = K[560:576, 640 + (np.arange(134, 640) - 640) % 269]       # il bordo davanti
    M[346:576, CAPO - 15:CAPO] = K[346:576, 254:269]
    M[326:346, CAPO - 15:CAPO] = K[326:346, 1209:1224][:, ::-1]
    M[326:576, 1209:1224] = K[326:576, 1209:1224]
    M[560:] = np.where((np.arange(W) >= 1060)[None, :, None], K[560:], M[560:])
    return M


def vecchia(K, el):
    """K specchiata, senza il ramo che scende: parete, pavimento e bordo continuano a sinistra fino in fondo alla mappa; piu' ci si
    avvicina piu' il parquet e' rotto"""
    M = K.copy()
    x = np.arange(269)                                                  # la parete: quattro motivi piu' in la', oltre l'ombra
    M[326:TERRA, :269] = K[326:TERRA, x + 269]                          # del vecchio muro di fondo
    M[TERRA:560, :292] = K[TERRA:560, 504:796]                          # il pavimento: 14 caselle
    M[560:576, :292] = K[560:576, 292 + np.arange(292) % 269]           # il bordo davanti
    M[576:, :300] = cs.NERO
    rng = np.random.default_rng(23)
    strip = np.asarray(Image.open(os.path.join(cs.ART, el['parquet']['file'])).convert('RGB'))
    luce = [cs.lum(strip[:, k * 36:k * 36 + 36]).mean() for k in range(16)]
    prima = -1
    for i, x0 in enumerate(range(-32, 400, 36)):
        for j in range(2):
            if rng.random() > 0.95 - max(0, x0) / 330.0:
                continue
            k = int(rng.choice([k for k in (3, 6, 7, 9, 10, 11, 12, 13) if k != prima])); prima = k
            t = strip[:, k * 36:k * 36 + 36][:, ::-1 if (i + j) % 2 else 1]
            y0, a = TERRA + 36 * j, max(0, x0)
            q = M[y0:y0 + 36, a:x0 + 36]
            t = t[:, a - x0:] * (cs.lum(q).mean() / np.mean([luce[z] for z in (0, 1, 2, 4)]))
            M[y0 + 1:y0 + 36, a:x0 + 36] = np.clip(t[1:], 0, 255).astype(np.uint8)
    return M


def arreda(M, zona, el):
    for nome, x, _ in PORTE[zona]:
        t = ci._carica(el, nome).copy()
        t[6:, 8:-8][t[6:, 8:-8, 3] < 128] = (15, 10, 8, 255)             # fra le due ante socchiuse si vede il buio
        ci._metti(M, t, x - t.shape[1] // 2, TERRA - t.shape[0])
    for nome, x, y in MURO[zona]:
        t = ci._carica(el, nome) if nome in el else np.asarray(Image.open(os.path.join(cs.ART, MACERIE + nome + '.png')).convert('RGBA'))
        ci._metti(M, t, x - t.shape[1] // 2, y)
    return M


def voce(zona, el):
    """STANZE per casa_scale.scrivi; quella di destra nelle misure del corridoio disegnato (poi si specchia tutto)"""
    S = copy.deepcopy(cs.STANZE['casa_corridoio_alto'])
    q = (lambda x: x) if zona == SX else (lambda x: W - 1 - x)
    S['uscite'] = {'sotto': S['uscite']['sotto']}
    if zona == SX:
        S.update(nome='Il corridoio di sinistra', ringhiere={}, pezzi={}, rampe=[])
        S['pavimento'] = [cs.rett(CAPO + 7, 496, 1202, 555), cs.rett(1083, 496, 1202, 756)]
        S['chiusi_passi'] = []
    elif zona == VX:
        S['nome'] = 'Il corridoio della vecchia'
        S['uscite'] = {'destra': {'rett': [0, 212, 16, 278], 'entrata': [28, None], 'verso': [1, 0]},
                       'crollo': {'rett': [1328, 496, 1344, 555], 'entrata': [1316, None], 'verso': [-1, 0]}}
        S['pavimento'] = S['pavimento'][:-1] + [cs.rett(1100, 496, 1344, 555)]
        S['partenza'], S['verso'] = (40, 246), (1, 0)
    else:
        S['nome'] = 'Il corridoio di destra'
        S['uscite']['soffitta'] = {'rett': [0, 212, 16, 278], 'entrata': [28, None], 'verso': [1, 0]}
    for _, x, chiave in PORTE[zona]:
        x = q(x)
        S['pavimento'].append(cs.rett(x - 20, TERRA, x + 20, 500))
        S['uscite'][chiave] = {'rett': [x - 18, TERRA, x + 18, TERRA + 10], 'entrata': [x, TERRA + 34], 'verso': [0, 1]}
    S['altri'] = []
    for nome, x, y, (w, d) in PIEDI[zona]:
        S['chiusi_passi'].append(cs.rett(q(x) - w // 2, y - d, q(x) + w // 2, y + 3))
        if zona == SX:                                                 # gli altri due dopo lo specchio
            S['altri'].append(piede(el, nome, x, y))
    return S


def piede(el, nome, x, y):
    if nome in el:
        return [el[nome]['file'], x, y, el[nome]['w'] // 2, el[nome]['h'] - 1]
    w, h = Image.open(os.path.join(cs.ART, MACERIE + nome + '.png')).size
    return [MACERIE + nome + '.png', x, y, w // 2, h - 1]


def specchia_uscita(u):
    x0, y0, x1, y1 = u['rett']
    return {'rett': [W - x1, y0, W - x0, y1], 'entrata': [W - 1 - u['entrata'][0], u['entrata'][1]],
            'verso': [-u['verso'][0], u['verso'][1]]}


def specchia(zona, S, el):
    """quello che scrivi ha scritto, specchiato: pezzi, passi, rampe"""
    A = lambda n: os.path.join(cs.ART, n)                              # noqa: E731
    with open(A(zona + '_pezzi.json')) as f:
        P = json.load(f)
    nuovi = []
    for f, x, y, px, py in P['pezzi']:
        im = Image.open(A(f)); w = im.width
        im.transpose(Image.FLIP_LEFT_RIGHT).save(A(f))
        x0 = W - (x - px) - w
        nuovi.append([f, x0 + w // 2, y, w // 2, py])
    P['pezzi'] = nuovi + [piede(el, n, x, y) for n, x, y, _ in PIEDI[zona]]
    with open(A(zona + '_pezzi.json'), 'w') as f:
        json.dump(P, f)
    Image.open(A(zona + '_passi.png')).transpose(Image.FLIP_LEFT_RIGHT).save(A(zona + '_passi.png'))
    with open(A(zona + '.json')) as f:
        j = json.load(f)
    j['partenza'][0], j['verso'][0] = W - 1 - j['partenza'][0], -j['verso'][0]
    j['rampe'] = [{'x0': W - 1 - r['x1'], 'x1': W - 1 - r['x0'], 'alto': round(r['alto'] + r['pende'] * (r['x1'] - r['x0']), 2),
                   'basso': round(r['basso'] + r['pende'] * (r['x1'] - r['x0']), 2), 'pende': -r['pende']} for r in j['rampe']]
    with open(A(zona + '.json'), 'w') as f:
        json.dump(j, f, indent=1, ensure_ascii=False)


def uscite(zona):
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    u = voce(zona, el)['uscite']
    return u if zona == SX else {k: specchia_uscita(v) for k, v in u.items()}


def main():
    args = sys.argv[1:]
    zone = (SX, DX, VX)
    if args[:1] == ['--zona']:
        zone, args = (args[1],), args[2:]
    solo = args[:1] == ['--passi']
    args = args[1:] if solo else args
    prove = args[0] if args else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    K = cs.leggi('casa_corridoio_alto')
    for zona in zone:
        if solo:
            M = cs.leggi(zona)
        else:
            M = sinistra(K) if zona == SX else vecchia(K[:, ::-1], el) if zona == VX else K[:, ::-1].copy()
            M = cs.salva(arreda(M, zona, el), zona)
        S = cs.STANZE[zona] = voce(zona, el)
        cs.scrivi(zona, M if zona == SX else M[:, ::-1], {}, prove)
        if zona != SX:
            specchia(zona, S, el)
        if prove:                                                      # come si vede, coi pezzi
            v = Image.fromarray(M).convert('RGBA')
            with open(os.path.join(cs.ART, zona + '_pezzi.json')) as f:
                for f_, x, y, px, py in sorted(json.load(f)['pezzi'], key=lambda p: p[2]):
                    v.alpha_composite(Image.open(os.path.join(cs.ART, f_)).convert('RGBA'), (x - px, max(0, y - py)))
            v.convert('RGB').save(os.path.join(prove, zona + '.png'))


if __name__ == '__main__':
    main()
