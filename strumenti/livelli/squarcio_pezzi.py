"""I pezzi dello Squarcio Industriale dai fogli di Bru (dicembre 2026: "Ecco quelle per il complesso industriale",
fatti dai prompt che gli avevamo dato; non nel repo): 105 pavimenti e muri (lamiera striata, griglie, cemento, la terra
rossa, minuzie; la parete di lastre rivettate e le sue tessere coi tubi, i capi; i muri di lato visti dall'alto, il muro
davanti, gli angoli; il varco e la porta nel muro, la scala di ferro; gli orli dei corridoi stretti sul buio; le strisce
gialle e nere; il nastro coi suoi capi e la passerella), 106 gli oggetti (armadietti, scaffale piegato, casse sventrate,
la valvola, la pozza d'olio, la luce rossa, il computer, il quadro elettrico, gli armadi dei server, la poltrona, la
scrivania coi diari, la tanica, la cassetta, la bottiglia, le mattonelle smosse, i macchinari, i rottami), 109 e 110 i
pezzi grandi (le vetrate, la console degli schermi, i monitor coi circuiti, la turbina, l'insegna, i cumuli di lamiere,
il container, lo squarcio), 107 il Padiglione, 108 il cielo rosso sopra la discarica.

Il fondo verde si toglie (e i suoi aloni: due pixel), poi ogni pezzo va alla scala di Lei: le tessere del 105 restano 1:1
(una lastra 81 px, la parete 84 per fascia: il foglio e' gia' a quella scala, la porta e la scala piu' grandi), gli
oggetti alla loro altezza nel gioco (`ALTO`: il foglio li disegna tutti della stessa grandezza). Si ricalcano a gruppi
(una tavolozza per gruppo: tessere; oggetti, pezzi grandi e Padiglione; il cielo), come i fogli della casa
(casa_interni.ricalca_tutto). Negli oggetti il contorno nero diventa il tono piu' scuro del loro colore e restano al piu'
40 colori (jondoh_pezzi); nelle tessere il nero resta (il buio dei corridoi stretti, le fughe).

  /usr/bin/python3 -I strumenti/livelli/squarcio_pezzi.py F105 F106 F107 F108 F109 F110 [cartella_anteprime]   (1 min)
Scrive art/livelli/pezzi/squarcio/<nome>.png e pezzi/squarcio/elementi.json (misura, piede, tipo).
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                                # noqa: E402
import casa_interni as ci                        # noqa: E402
import jondoh_pezzi as jp                        # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = 'pezzi/squarcio/'

# nome: (foglio, riquadro, tipo, scala o ('alto', px) o ('largo', px)). tipo: 'tessera' (tutto il riquadro), 'in_piedi'
# (il piede in basso al centro), 'muro' (sulla parete), 'terra' (per terra), 'sfondo' (il cielo, il Padiglione)
T = 'tessera'
ELEMENTI = {
    'lamiera': (105, (21, 42, 352, 126), T, 1.0),
    'griglia': (105, (366, 42, 533, 126), T, 1.0),
    'cemento': (105, (547, 42, 797, 126), T, 1.0),
    'terra': (105, (812, 42, 1060, 126), T, 1.0),
    'minuzie': (105, (1086, 46, 1300, 123), 'terra', 1.0),
    'muro': (105, (21, 168, 352, 252), T, 1.0),
    'tubi_a': (105, (366, 168, 447, 252), T, 1.0),
    'tubi_b': (105, (451, 168, 533, 252), T, 1.0),
    'tubi_c': (105, (547, 168, 628, 252), T, 1.0),
    'tubi_d': (105, (632, 168, 712, 252), T, 1.0),
    'tubi_e': (105, (716, 168, 797, 252), T, 1.0),
    'muro_sx': (105, (811, 168, 859, 252), T, 1.0),
    'muro_dx': (105, (929, 168, 978, 252), T, 1.0),
    'muro_alto': (105, (998, 168, 1164, 274), T, 1.0),
    'lato_sx': (105, (50, 294, 73, 378), T, 1.0),
    'lato_dx': (105, (134, 294, 157, 378), T, 1.0),
    'fronte': (105, (189, 326, 352, 378), T, 1.0),
    'angolo_no': (105, (366, 294, 447, 378), T, 1.0),
    'angolo_ne': (105, (451, 294, 533, 378), T, 1.0),
    'angolo_so': (105, (552, 294, 628, 378), T, 1.0),
    'angolo_se': (105, (632, 294, 708, 378), T, 1.0),
    'varco': (105, (21, 399, 178, 496), T, 1.3),
    'porta_ferro': (105, (199, 399, 347, 496), T, 1.3),
    'scala_ferro': (105, (381, 399, 493, 506), T, 0.8),
    'diag_sx': (105, (21, 525, 81, 609), T, 1.0),
    'diag_dx': (105, (125, 525, 185, 609), T, 1.0),
    'orlo_su_1': (105, (189, 525, 270, 609), T, 1.0),
    'orlo_su_2': (105, (274, 525, 358, 609), T, 1.0),
    'orlo_v': (105, (362, 525, 446, 609), T, 1.0),
    'orlo_angolo_1': (105, (450, 525, 533, 609), T, 1.0),
    'orlo_angolo_2': (105, (547, 525, 628, 609), T, 1.0),
    'orlo_angolo_3': (105, (632, 525, 713, 609), T, 1.0),
    'nastro': (105, (827, 525, 892, 714), T, 1.0),
    'nastro_testa': (105, (912, 538, 992, 714), 'in_piedi', 1.0),
    'nastro_coda': (105, (1016, 525, 1097, 713), 'in_piedi', 1.0),
    'passerella': (105, (1113, 535, 1318, 714), 'in_piedi', 1.0),
    'pericolo': (105, (21, 662, 100, 682), T, 1.0),
    'pericolo_v': (105, (305, 630, 325, 714), T, 1.0),
    # gli oggetti (106), all'altezza (o larghezza) che hanno nel gioco
    'armadietto': (106, (65, 26, 160, 234), 'in_piedi', ('alto', 84)),
    'armadietto_aperto': (106, (271, 26, 406, 234), 'in_piedi', ('alto', 84)),
    'scaffale': (106, (488, 25, 630, 231), 'in_piedi', ('alto', 100)),
    'cassa_legno': (106, (705, 48, 864, 210), 'in_piedi', ('alto', 46)),
    'cassa_metallo': (106, (931, 50, 1092, 210), 'in_piedi', ('alto', 46)),
    'valvola': (106, (1157, 46, 1307, 208), 'in_piedi', ('alto', 96)),
    'pozza_olio': (106, (25, 284, 199, 367), 'terra', ('largo', 64)),
    'lampada_rossa': (106, (286, 251, 389, 375), 'muro', ('alto', 36)),
    'computer': (106, (474, 254, 644, 417), 'in_piedi', ('alto', 60)),
    'quadro': (106, (698, 180, 863, 426), 'muro', ('alto', 90)),
    'server': (106, (950, 235, 1064, 430), 'in_piedi', ('alto', 110)),
    'server_rotto': (106, (1175, 237, 1300, 431), 'in_piedi', ('alto', 110)),
    'poltrona': (106, (52, 408, 174, 568), 'in_piedi', ('alto', 54)),
    'scrivania': (106, (244, 407, 429, 575), 'in_piedi', ('alto', 66)),
    'tanica': (106, (509, 440, 601, 568), 'in_piedi', ('alto', 30)),
    'cassetta': (106, (722, 446, 845, 564), 'in_piedi', ('alto', 30)),
    'bottiglia': (106, (963, 452, 1057, 563), 'in_piedi', ('alto', 24)),
    'mattonelle': (106, (1143, 459, 1320, 555), 'terra', ('largo', 60)),
    'macchina_1': (106, (20, 590, 209, 736), 'in_piedi', ('alto', 76)),
    'macchina_2': (106, (242, 589, 428, 737), 'in_piedi', ('alto', 76)),
    'rottami_1': (106, (479, 619, 637, 725), 'in_piedi', ('largo', 80)),
    'rottami_2': (106, (696, 608, 871, 729), 'in_piedi', ('largo', 90)),
    'rottami_3': (106, (910, 595, 1108, 730), 'in_piedi', ('largo', 100)),
    # i pezzi grandi (109, 110)
    'vetrata': (109, (41, 42, 462, 381), 'muro', ('alto', 128)),
    'vetrata_assi': (110, (22, 22, 449, 384), 'muro', ('alto', 128)),
    'console': (109, (506, 42, 953, 391), 'in_piedi', ('alto', 150)),
    'monitor': (109, (995, 48, 1308, 239), 'muro', ('largo', 170)),
    'turbina': (109, (999, 269, 1292, 496), 'in_piedi', ('alto', 200)),
    'insegna': (109, (685, 415, 836, 552), 'in_piedi', ('alto', 62)),
    'cumulo_1': (109, (42, 487, 388, 717), 'in_piedi', ('largo', 220)),
    'cumulo_2': (109, (421, 544, 743, 718), 'in_piedi', ('largo', 200)),
    'container': (109, (829, 582, 1133, 718), 'in_piedi', ('largo', 180)),
    'squarcio': (109, (1183, 520, 1300, 730), 'in_piedi', ('alto', 96)),
    # il Padiglione (107) e il cielo (108)
    'padiglione': (107, (15, 27, 1481, 626), 'sfondo', ('largo', 760)),
    'cielo': (108, (0, 0, 1493, 640), 'sfondo', ('largo', 1280)),
}
GRUPPI = [('tessere', lambda n, e: e[0] == 105),
          ('oggetti', lambda n, e: e[0] in (106, 107, 109, 110)),
          ('cielo', lambda n, e: e[0] == 108)]
TOGLI_BORDO = 2                 # le tessere perdono 2 pixel di bordo: li' resta il filo verde del fondo
COLORI = 40


def verde(a, aloni=2):
    q = a.astype(int)
    v = (q[..., 1] > 120) & (q[..., 1] - q[..., 0] > 50) & (q[..., 1] - q[..., 2] > 50)
    return ndimage.binary_dilation(v, iterations=aloni) if aloni else v


def scala(rgb, el, sc):
    h, w = el.shape
    if isinstance(sc, tuple):
        tipo, px = sc
        s = px / (h if tipo == 'alto' else w)
    else:
        s = sc
    if s == 1.0:
        return rgb.astype(np.float32), el
    if s > 1:                                           # in su: vicino per vicino, i pixel restano netti
        W, H = round(w * s), round(h * s)
        r2 = cv2.resize(rgb.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
        e2 = cv2.resize(el.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST) > 0
        return r2, e2
    return jp.scala2(rgb, el, s, s)


def taglia(fogli):
    parti = {}
    for nome, (f, (x0, y0, x1, y1), tipo, sc) in ELEMENTI.items():
        a = fogli[f][y0:y1, x0:x1]
        if f == 108:                                    # il cielo: tutto
            el = np.ones(a.shape[:2], bool)
        else:
            el = ~verde(a, 1 if tipo == T else 2)
            if tipo != T:
                lab, n = ndimage.label(el, structure=np.ones((3, 3)))
                if n > 1:                               # via i puntini staccati (non dalle minuzie)
                    dim = ndimage.sum(el, lab, np.arange(1, n + 1))
                    soglia = 8 if nome == 'minuzie' else 0.02 * dim.max()
                    el = np.isin(lab, 1 + np.nonzero(dim >= soglia)[0])
        parti[nome] = scala(a, el, sc)
    return parti


def ricalca(parti):
    """a gruppi; una tela grande quanto serve"""
    out, tele = {}, {}
    vecchie = (bs.W, bs.H)
    for g, chi in GRUPPI:
        sub = {n: p for n, p in parti.items() if chi(n, ELEMENTI[n])}
        if not sub:
            continue
        L = max(1344, max(m.shape[1] for _, m in sub.values()))
        area = sum((m.shape[0] + 4) * (m.shape[1] + 4) for _, m in sub.values())
        bs.W, bs.H = L, max(756, int(area * 1.8 / L) + max(m.shape[0] for _, m in sub.values()))
        try:
            pezzi, tela, R = ci.ricalca_tutto(sub)
        finally:
            bs.W, bs.H = vecchie
        out.update(pezzi)
        tele[g] = R
    return out, tele


def main():
    fogli = {n: np.asarray(Image.open(p).convert('RGB')) for n, p in zip((105, 106, 107, 108, 109, 110), sys.argv[1:7])}
    prove = sys.argv[7] if len(sys.argv) > 7 else None
    parti = taglia(fogli)
    pezzi, tele = ricalca(parti)
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    elenco, fatti = {}, {}
    for nome, t in pezzi.items():
        f, _, tipo, _ = ELEMENTI[nome]
        t = t.copy()
        if tipo == T:                                   # (dove il foglio era verde resta trasparente: i vani)
            b = TOGLI_BORDO
            t = t[b:-b, b:-b] if nome not in ('lato_sx', 'lato_dx', 'pericolo_v') else t[b:-b, 1:-1]
            q = t[..., :3].astype(int)                  # il filo verde rimasto: il colore del pixel vicino non verde
            v = (q[..., 1] - np.maximum(q[..., 0], q[..., 2]) > 14) & (t[..., 3] > 0)
            if v.any() and (~v).any():
                _, (iy, ix) = ndimage.distance_transform_edt(v, return_indices=True)
                t[v, :3] = t[iy[v], ix[v], :3]
        else:
            q = t[..., :3].astype(int)                  # il verde rimasto attorno (gli aloni)
            t[(q[..., 1] - np.maximum(q[..., 0], q[..., 2]) > 24) & (t[..., 3] > 0)] = 0
            if f != 108:
                t = jp.senza_nero(t)
                vis = t[..., 3] > 0
                if f != 107:
                    t[vis, :3] = ci.riduci_colori(t[vis, :3][:, None], COLORI)[:, 0]
            ys, xs = np.nonzero(t[..., 3])
            t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        fp = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, fp))
        h, w = t.shape[:2]
        elenco[nome] = {'file': fp, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': tipo}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    with open(os.path.join(ART, CART, 'elementi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/squarcio_pezzi.py: non toccare a mano.', 'elementi': elenco},
                  f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        piccoli = {n: t for n, t in fatti.items() if n not in ('cielo', 'padiglione')}
        ci.foglio_prova(piccoli, os.path.join(prove, 'pezzi_squarcio.png'), lei.crop((0, 0, 40, 74)))
        for g, R in tele.items():
            Image.fromarray(R).save(os.path.join(prove, 'tela_%s.png' % g))


if __name__ == '__main__':
    main()
