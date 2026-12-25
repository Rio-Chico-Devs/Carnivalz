"""I pezzi di Meridia dai fogli di Bru (dicembre 2026: "Ecco meridia poi dimmi se ti manca qualcosa", fatti dai prompt che
gli avevamo dato; non nel repo):
- 108, 117, 119 le facciate a moduli in tre materiali (pietra con le paraste art deco, mattoni anneriti, cemento e vetro):
  tre piani terra (la saracinesca, la vetrina rotta, l'ingresso), cinque piani (due finestre buie, una accesa, rotte, la
  tenda a meta', il balcone), il cornicione, i capi e le fessure fra due palazzi;
- 109 i pezzi comuni: la scala antincendio (un piano e il fondo con la scaletta), il pluviale, i tetti visti dall'alto
  (le strisce coi parapetti, gli angoli), la cisterna, il condizionatore, il lucernario, il comignolo;
- 112 le strade di periferia di giorno (asfalto, buche, lastre del marciapiede, il cemento del garage, la ceramica,
  l'erba morta, la terra, i cordoli, la mezzeria, le strisce, il tombino, la caditoia, i muri del negozio e del garage,
  il pilastro, le rampe), 121 le strade del centro di notte (asfalto bagnato, pozzanghere, ciottoli, lastre, i binari
  del tram, i cordoli, il tombino, la grata del vapore, le minuzie);
- 120 gli oggetti dei negozi (scaffali, carrello, casse, l'auto smontata, il banco, l'armadio degli attrezzi, le gomme,
  i giornali, l'edicola, gli attrezzi al muro), 122 quelli della strada (lampioni, insegne al neon senza lettere, la
  cabina, l'idrante, la cassetta, la pensilina, la metro, i sacchi, le casse, il bidone, il taxi, la berlina, la tenda,
  i panni stesi, la sopraelevata coi suoi piloni);
- i palazzi grandi del centro: 110 la base del grattacielo, 111 l'hotel, 113 la tavola calda, 115 la porta del jazz
  club sotto la strada, 116 il cinema, 118 la banca; 114 il profilo della citta' sotto la nube.

Ogni foglio va alla scala di Lei misurando le porte (Lei e' alta 73, una porta 92-104, quella della banca 126): le
facciate a moduli 0.92, i palazzi grandi ognuno la sua; i pavimenti a 0.6 (le lastre 43 px, i ciottoli 8); gli oggetti
all'altezza che hanno nel gioco (1 m = 45 px). Il fondo verde si toglie (le tessere e i moduli perdono il bordo, dove
restava il filo scuro e verde); si ricalcano a gruppi (una tavolozza per gruppo, casa_interni.ricalca_tutto); negli
oggetti e nei palazzi il contorno nero diventa il tono piu' scuro del loro colore (jondoh_pezzi.senza_nero).

  /usr/bin/python3 -I strumenti/livelli/meridia_pezzi.py F108 F109 F110 F111 F112 F113 F114 F115 F116 F117 F118 F119 F120
      F121 F122 [cartella_anteprime]   (3 min)
Scrive art/livelli/pezzi/meridia/<nome>.png e pezzi/meridia/elementi.json (misura, piede, tipo).
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                                # noqa: E402
import casa_interni as ci                        # noqa: E402
import jondoh_pezzi as jp                        # noqa: E402
import squarcio_pezzi as sp                      # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = 'pezzi/meridia/'
FOGLI = (108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122)

T, M = 'tessera', 'modulo'
KIT = 0.92                      # le facciate a moduli: la porta dei mattoni 100 px nel foglio, 92 nel gioco
PAV = 0.6                       # i pavimenti

ELEMENTI = {}


def _kit(f, k, terra, piani, corn, capi):
    for n, b in zip(('saracinesca', 'vetrina', 'ingresso'), terra):
        ELEMENTI['%s_terra_%s' % (k, n)] = (f, b, M, KIT)
    for n, b in zip(('buio', 'luce', 'rotto', 'tenda', 'balcone'), piani):
        ELEMENTI['%s_piano_%s' % (k, n)] = (f, b, M, KIT)
    ELEMENTI[k + '_cornicione'] = (f, corn, M, KIT)
    for n, b in capi.items():
        ELEMENTI['%s_%s' % (k, n)] = (f, b, M, KIT)


_kit(108, 'pietra', [(25, 26, 262, 280), (289, 26, 527, 280), (553, 26, 791, 284)],
     [(25, 309, 262, 493), (289, 309, 526, 493), (553, 309, 791, 493), (818, 309, 1055, 493), (1082, 309, 1318, 493)],
     (25, 518, 263, 606),
     {'parasta_sx': (288, 520, 336, 730), 'parasta_dx': (361, 520, 409, 730), 'capo_sx': (444, 517, 505, 687),
      'capo_dx': (529, 517, 589, 687), 'cornice_sx': (612, 519, 674, 606), 'cornice_dx': (698, 519, 760, 606),
      'fessura': (784, 517, 845, 687)})
_kit(117, 'mattoni', [(23, 26, 260, 292), (289, 26, 525, 292), (554, 26, 790, 311)],
     [(26, 334, 257, 532), (291, 334, 522, 532), (557, 334, 787, 532), (822, 334, 1052, 532), (1087, 334, 1318, 532)],
     (26, 559, 257, 674),
     {'spigolo_tubo_sx': (291, 559, 336, 730), 'spigolo_tubo_dx': (359, 559, 404, 730),
      'spigolo_sx': (438, 559, 482, 730), 'spigolo_dx': (506, 559, 550, 730), 'cornice_sx': (588, 564, 632, 674),
      'cornice_dx': (656, 564, 700, 674), 'fessura_sx': (738, 559, 788, 730), 'fessura_dx': (812, 559, 867, 730)})
_kit(119, 'cemento', [(23, 26, 261, 285), (288, 26, 526, 285), (553, 26, 791, 291)],
     [(26, 316, 258, 508), (291, 316, 524, 508), (556, 316, 788, 508), (821, 316, 1053, 508), (1086, 316, 1318, 508)],
     (23, 542, 261, 658),
     {'capo_sx': (291, 537, 323, 730), 'capo_dx': (360, 537, 392, 730), 'cornice_sx': (419, 537, 497, 594),
      'capo2_sx': (552, 537, 584, 730), 'capo2_dx': (614, 537, 647, 730), 'cornice_dx': (670, 537, 749, 594),
      'tubo': (790, 537, 853, 730)})

TETTO = 0.58                    # i tetti visti dall'alto: la striscia 96 px
ELEMENTI.update({
    'scala_fuoco': (109, (26, 26, 260, 224), 'muro', KIT),
    'scala_fuoco_fondo': (109, (310, 26, 545, 224), 'muro', KIT),
    'pluviale': (109, (610, 26, 645, 224), 'muro', KIT),
    'lucernario': (109, (892, 233, 1033, 324), 'in_piedi', ('largo', 80)),
    'comignolo': (109, (1083, 214, 1139, 324), 'in_piedi', ('alto', 60)),
    'cisterna': (109, (520, 272, 659, 512), 'in_piedi', ('alto', 150)),
    'condizionatore': (109, (739, 252, 842, 324), 'in_piedi', ('largo', 54)),
    'tetto_orlo_sx': (109, (26, 321, 192, 730), T, TETTO),
    'tetto_orlo_dx': (109, (250, 321, 417, 730), T, TETTO),
    'tetto_orlo_giu': (109, (507, 564, 837, 730), T, TETTO),
    'tetto_angolo_no': (109, (892, 376, 1059, 540), T, TETTO),
    'tetto_angolo_ne': (109, (1098, 376, 1264, 540), T, TETTO),
    'tetto_angolo_so': (109, (892, 564, 1059, 730), T, TETTO),
    'tetto_angolo_se': (109, (1098, 564, 1264, 730), T, TETTO),
})


def _celle(f, nome, xs, ys, sc=PAV):
    i = 1
    for (y0, y1) in ys:
        for (x0, x1) in xs:
            ELEMENTI['%s_%d' % (nome, i)] = (f, (x0, y0, x1, y1), T, sc)
            i += 1


_R2 = [(28, 97), (101, 170)]
_celle(112, 'asfalto', [(28, 96), (100, 169)], _R2)
_celle(112, 'buca', [(198, 256), (261, 318)], _R2)
_celle(112, 'lastra', [(347, 416), (420, 489)], _R2)
_celle(112, 'cemento_garage', [(519, 588), (593, 662)], [(28, 170)])
_celle(112, 'ceramica', [(691, 761), (764, 834)], [(28, 97), (101, 171)])
_celle(112, 'erba_morta', [(863, 931), (936, 1003)], [(29, 97), (102, 170)])
_celle(112, 'terra_battuta', [(1032, 1102), (1105, 1175)], [(28, 171)])
ELEMENTI.update({
    'cordolo_o': (112, (26, 222, 171, 267), T, PAV),
    'cordolo_v': (112, (196, 192, 226, 298), T, PAV),
    'cordolo_angolo_1': (112, (250, 215, 309, 274), T, PAV),
    'cordolo_angolo_2': (112, (334, 215, 393, 274), T, PAV),
    'mezzeria': (112, (418, 222, 564, 268), T, PAV),
    'zebra': (112, (589, 208, 734, 281), T, PAV),
    'posto_auto': (112, (760, 193, 865, 297), T, PAV),
    'tombino_g': (112, (890, 223, 941, 267), 'terra', ('largo', 30)),
    'caditoia_g': (112, (965, 232, 1015, 258), 'terra', ('largo', 28)),
    'crepa_1': (112, (1044, 234, 1068, 254), 'terra', PAV),
    'crepa_2': (112, (1128, 236, 1150, 255), 'terra', PAV),
    'muro_negozio': (112, (26, 307, 240, 450), T, 1.05),
    'muro_negozio_sx': (112, (264, 307, 323, 450), T, 1.05),
    'muro_negozio_dx': (112, (348, 307, 408, 450), T, 1.05),
    'muro_garage': (112, (461, 314, 674, 443), T, 1.16),
    'pilastro_garage': (112, (699, 313, 743, 443), 'in_piedi', ('alto', 112)),
    'bordo_sx': (112, (272, 470, 303, 607), T, 0.7),
    'bordo_dx': (112, (328, 470, 359, 607), T, 0.7),
    'bordo_angolo_no': (112, (392, 474, 423, 506), T, 0.7),
    'bordo_angolo_ne': (112, (439, 474, 470, 506), T, 0.7),
    'bordo_angolo_so': (112, (392, 520, 423, 552), T, 0.7),
    'bordo_angolo_se': (112, (439, 520, 470, 552), T, 0.7),
    'bordo_fronte': (112, (26, 506, 240, 537), T, 0.7),
    'rampa_giu': (112, (504, 471, 653, 590), 'terra', 0.9),
    'rampa_su': (112, (679, 471, 827, 590), 'terra', 0.9),
})
for i, b in enumerate([(1204, 46, 1236, 74), (1243, 85, 1276, 116), (1284, 49, 1314, 74), (1204, 87, 1234, 112),
                       (1290, 88, 1312, 106), (1203, 130, 1225, 148), (1248, 131, 1269, 149), (1283, 127, 1303, 154)]):
    ELEMENTI['minuzia_g_%d' % (i + 1)] = (112, b, 'terra', 0.5)

_celle(121, 'asfalto_bagnato', [(28, 169), (198, 340), (372, 513), (542, 684)], [(28, 170)])
_celle(121, 'pozzanghera', [(716, 858), (890, 1031)], [(28, 170)])
_celle(121, 'ciottoli', [(28, 169), (198, 340), (371, 513)], [(213, 354)])
_celle(121, 'lastra_n', [(542, 684), (716, 858), (890, 1031)], [(213, 354)])
ELEMENTI.update({
    'binari_o': (121, (28, 400, 170, 542), T, PAV),
    'binari_v': (121, (198, 400, 340, 542), T, PAV),
    'binari_incrocio': (121, (369, 400, 510, 542), T, PAV),
    'cordolo_n_o': (121, (26, 583, 313, 657), T, PAV),
    'cordolo_n_v': (121, (338, 583, 412, 728), T, PAV),
    'cordolo_n_angolo_1': (121, (444, 583, 518, 657), T, PAV),
    'cordolo_n_angolo_2': (121, (550, 583, 624, 657), T, PAV),
    'tombino': (121, (659, 587, 738, 653), 'terra', ('largo', 36)),
    'grata_vapore': (121, (771, 594, 863, 647), 'terra', ('largo', 40)),
    'caditoia': (121, (897, 601, 974, 639), 'terra', ('largo', 32)),
    'giornale_terra': (121, (32, 685, 84, 726), 'terra', 0.5),
    'lattina': (121, (114, 686, 154, 724), 'terra', 0.45),
    'foglio_terra': (121, (184, 684, 234, 725), 'terra', 0.5),
    'lattina_2': (121, (266, 688, 307, 723), 'terra', 0.45),
    'vetri': (121, (446, 684, 496, 728), 'terra', 0.5),
    'macchia_olio': (121, (532, 693, 576, 717), 'terra', 0.6),
    'foglia': (121, (622, 694, 652, 718), 'terra', 0.5),
    'foglie': (121, (686, 685, 736, 726), 'terra', 0.5),
    'macchia_2': (121, (770, 692, 803, 716), 'terra', 0.6),
    'sassolini': (121, (847, 693, 874, 715), 'terra', 0.6),
    'sassolini_2': (121, (925, 695, 948, 712), 'terra', 0.6),
})

ELEMENTI.update({
    'lampione': (122, (35, 28, 148, 251), 'in_piedi', ('alto', 150)),
    'lampione_rotto': (122, (190, 28, 294, 251), 'in_piedi', ('alto', 150)),
    'lampada_muro': (122, (346, 94, 408, 174), 'muro', ('alto', 32)),
    'insegna_verticale': (122, (465, 35, 551, 245), 'muro', ('alto', 130)),
    'neon_freccia': (122, (595, 89, 761, 168), 'muro', ('largo', 76)),
    'neon_cocktail': (122, (821, 77, 899, 176), 'muro', ('alto', 40)),
    'neon_stella': (122, (964, 78, 1064, 176), 'muro', ('alto', 42)),
    'neon_rotto': (122, (1123, 91, 1260, 177), 'muro', ('largo', 60)),
    'cabina': (122, (36, 284, 144, 456), 'in_piedi', ('alto', 106)),
    'distributore_giornali': (122, (187, 310, 250, 426), 'in_piedi', ('alto', 46)),
    'idrante': (122, (300, 340, 343, 415), 'in_piedi', ('alto', 30)),
    'cassetta_posta': (122, (392, 327, 451, 422), 'in_piedi', ('alto', 50)),
    'pensilina': (122, (501, 253, 704, 428), 'in_piedi', ('alto', 112)),
    'metro': (122, (735, 224, 1002, 426), 'in_piedi', ('largo', 180)),
    'sacchi_1': (122, (1039, 308, 1155, 389), 'in_piedi', ('largo', 54)),
    'sacchi_2': (122, (1189, 308, 1302, 394), 'in_piedi', ('largo', 52)),
    'casse': (122, (38, 490, 142, 588), 'in_piedi', ('alto', 44)),
    'bidone': (122, (196, 497, 248, 583), 'in_piedi', ('alto', 40)),
    'taxi': (122, (303, 461, 531, 595), 'in_piedi', ('largo', 196)),
    'berlina': (122, (581, 444, 841, 592), 'in_piedi', ('largo', 210)),
    'tenda_negozio': (122, (899, 471, 1146, 551), 'muro', ('largo', 200)),
    'pilone': (122, (1218, 479, 1288, 722), 'in_piedi', 0.905),
    'panni': (122, (38, 624, 542, 724), 'muro', ('largo', 330)),
    'ferrovia': (122, (716, 603, 1150, 745), 'in_piedi', 0.905),
    'scaffale_caduto': (120, (56, 33, 372, 196), 'in_piedi', ('largo', 190)),
    'carrello': (120, (457, 37, 592, 189), 'in_piedi', ('alto', 46)),
    'cassa_negozio': (120, (661, 36, 919, 180), 'in_piedi', ('largo', 150)),
    'cassa_chiusa': (120, (992, 53, 1116, 179), 'in_piedi', ('alto', 40)),
    'auto_davanti': (120, (71, 241, 184, 354), 'in_piedi', ('largo', 84)),
    'auto_dietro': (120, (243, 234, 350, 354), 'in_piedi', ('largo', 84)),
    'auto_lato_1': (120, (24, 378, 206, 470), 'in_piedi', ('largo', 190)),
    'auto_lato_2': (120, (219, 378, 401, 462), 'in_piedi', ('largo', 190)),
    'banco': (120, (439, 262, 705, 401), 'in_piedi', ('largo', 150)),
    'armadio_attrezzi': (120, (781, 227, 915, 413), 'in_piedi', ('alto', 84)),
    'gomme': (120, (994, 265, 1101, 404), 'in_piedi', ('alto', 44)),
    'giornali_1': (120, (439, 450, 540, 535), 'in_piedi', ('largo', 40)),
    'giornali_2': (120, (560, 454, 662, 535), 'in_piedi', ('largo', 40)),
    'giornali_3': (120, (683, 449, 784, 535), 'in_piedi', ('largo', 40)),
    'pagina_1': (120, (838, 461, 936, 527), 'terra', ('largo', 26)),
    'pagina_2': (120, (958, 463, 1051, 528), 'terra', ('largo', 26)),
    'pagina_3': (120, (1070, 469, 1164, 526), 'terra', ('largo', 26)),
    'edicola': (120, (52, 505, 334, 724), 'in_piedi', ('largo', 210)),
    'scaffali_muro': (120, (435, 572, 758, 724), 'muro', ('largo', 240)),
    'attrezzi_muro': (120, (833, 585, 1168, 712), 'muro', ('largo', 250)),
    # i palazzi grandi: la scala dalla porta
    'grattacielo': (110, (56, 142, 1096, 809), 'muro', 0.72),
    'hotel': (111, (67, 163, 793, 1170), 'muro', 0.63),
    'tavola_calda': (113, (106, 146, 1238, 625), 'muro', 0.51),
    'jazz': (115, (62, 126, 962, 890), 'muro', 0.39),
    'cinema': (116, (133, 100, 891, 924), 'muro', 0.71),
    'banca': (118, (107, 85, 1045, 808), 'muro', 0.74),
    'profilo': (114, (0, 148, 1493, 493), 'sfondo', ('largo', 1024)),
})
GRUPPI = [('facciate', lambda n, e: e[0] in (108, 117, 119, 109)),
          ('giorno', lambda n, e: e[0] == 112),
          ('notte', lambda n, e: e[0] in (121, 122)),
          ('negozi', lambda n, e: e[0] == 120),
          ('palazzi_a', lambda n, e: e[0] in (110, 116, 118)),
          ('palazzi_b', lambda n, e: e[0] in (111, 113, 115)),
          ('profilo', lambda n, e: e[0] == 114)]
BORDO = 3                       # le tessere e i moduli perdono 3 pixel del foglio: il filo scuro e verde del bordo
COLORI = 40                     # al piu', negli oggetti
COLORI_PALAZZI = 72


def taglia(fogli):
    parti = {}
    for nome, (f, (x0, y0, x1, y1), tipo, sc) in ELEMENTI.items():
        a = fogli[f][y0:y1, x0:x1]
        if tipo in (T, M):
            v = sp.verde(a, 0)
            pieno = ~v
            ys, xs = np.nonzero(pieno)
            a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            b = BORDO if tipo == M or nome.startswith(('tetto', 'muro_', 'bordo_')) else 2
            a = a[b:-b, b:-b] if min(a.shape[:2]) > 4 * b else a
            v = sp.verde(a, 0)
            if v.any() and (~v).any():                  # il verde rimasto dentro: il colore del pixel vicino
                _, (iy, ix) = ndimage.distance_transform_edt(v, return_indices=True)
                a = a.copy(); a[v] = a[iy[v], ix[v]]
            el = np.ones(a.shape[:2], bool)
        elif f == 114:
            el = np.ones(a.shape[:2], bool)
        else:
            el = ~sp.verde(a, 2)
            lab, n = ndimage.label(el, structure=np.ones((3, 3)))
            if n > 1:                                   # via i puntini staccati
                dim = ndimage.sum(el, lab, np.arange(1, n + 1))
                soglia = 6 if tipo == 'terra' else 0.02 * dim.max()
                el = np.isin(lab, 1 + np.nonzero(dim >= soglia)[0])
        parti[nome] = sp.scala(a, el, sc)
    return parti


def ricalca(parti):
    out, tele = {}, {}
    vecchie = (bs.W, bs.H)
    for g, chi in GRUPPI:
        sub = {n: p for n, p in parti.items() if chi(n, ELEMENTI[n])}
        if not sub:
            continue
        L = max(1344, max(m.shape[1] for _, m in sub.values()) + 8)
        area = sum((m.shape[0] + 4) * (m.shape[1] + 4) for _, m in sub.values())
        bs.W, bs.H = L, max(756, int(area * 1.8 / L) + max(m.shape[0] for _, m in sub.values()))
        try:
            pezzi, tela, R = ci.ricalca_tutto(sub)
        finally:
            bs.W, bs.H = vecchie
        out.update(pezzi)
        tele[g] = R
        print('gruppo', g, len(sub), 'pezzi')
    return out, tele


def main():
    fogli = {n: np.asarray(Image.open(p).convert('RGB')) for n, p in zip(FOGLI, sys.argv[1:16])}
    prove = sys.argv[16] if len(sys.argv) > 16 else None
    cache = os.environ.get('MERIDIA_CACHE')              # (per rifare solo i passi dopo il ricalco)
    if cache and os.path.exists(cache):
        z = np.load(cache)
        pezzi, tele = {k: z[k] for k in z.files}, {}
    else:
        parti = taglia(fogli)
        pezzi, tele = ricalca(parti)
        if cache:
            np.savez_compressed(cache, **pezzi)
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    elenco, fatti = {}, {}
    for nome, t in sorted(pezzi.items()):
        f, _, tipo, _ = ELEMENTI[nome]
        t = t.copy()
        if tipo in (T, M) or f == 114:                  # il fondo verde attorno alla sagoma (i gradini, i parapetti a
            q = t[..., :3].astype(int)                  # scalini): trasparente; quello rimasto dentro, il vicino
            soglia = 40 if nome.startswith(('erba_morta', 'terra_battuta')) else 12
            mx = np.maximum(q[..., 0], q[..., 2])
            v = (((q[..., 1] - mx > soglia) & (q[..., 1] > 50)) | ((q[..., 1] > 28) & (q[..., 1] > 2 * mx + 8))) & \
                (t[..., 3] > 0)
            if v.any():
                lab, n = ndimage.label(v)
                bordo = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
                dim = ndimage.sum(v, lab, np.arange(1, n + 1))
                fuori = np.isin(lab, [i for i in bordo if i and dim[i - 1] >= 12])
                t[fuori] = 0
                dentro = v & ~fuori
                if dentro.any() and (~v).any():
                    _, (iy, ix) = ndimage.distance_transform_edt(v, return_indices=True)
                    t[dentro, :3] = t[iy[dentro], ix[dentro], :3]
        if tipo not in (T, M) and f != 114:
            q = t[..., :3].astype(int)                  # il verde rimasto attorno (gli aloni), se non e' tutto
            via = (q[..., 1] - np.maximum(q[..., 0], q[..., 2]) > 40) & (t[..., 3] > 0)
            if via.sum() < 0.3 * (t[..., 3] > 0).sum():
                t[via] = 0
            if not (t[..., 3] > 0).any():
                print('  VUOTO (saltato):', nome)
                continue
            q = t[..., :3].astype(int)                  # il verde scuro rimasto sugli orli e nei buchi (non i vetri
            r_, g_, b_ = q[..., 0], q[..., 1], q[..., 2]  # verdeacqua: quelli hanno il blu)
            cand = (t[..., 3] > 0) & (((g_ - np.maximum(r_, b_) > 12) & (g_ > 1.25 * r_) & (g_ > 1.12 * b_)) |
                                     ((g_ > 28) & (g_ > 2 * np.maximum(r_, b_) + 8)))
            fo = t[..., 3] == 0
            via = ndimage.binary_propagation(fo, mask=fo | cand, structure=np.ones((3, 3))) & cand
            if via.sum() < 0.5 * (t[..., 3] > 0).sum():
                t[via] = 0
            else:
                via[:] = False
            resto = cand & ~via & (g_ - np.maximum(r_, b_) > 20) & (b_ < 0.8 * g_)
            if resto.any() and (~resto & (t[..., 3] > 0)).any():
                _, (iy, ix) = ndimage.distance_transform_edt(resto | (t[..., 3] == 0), return_indices=True)
                t[resto, :3] = t[iy[resto], ix[resto], :3]
            t = jp.senza_nero(t)
            vis = t[..., 3] > 0
            n = COLORI_PALAZZI if f in (110, 111, 113, 115, 116, 118) else COLORI
            t[vis, :3] = ci.riduci_colori(t[vis, :3][:, None], n)[:, 0]
            ys, xs = np.nonzero(t[..., 3])
            t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        fp = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, fp))
        h, w = t.shape[:2]
        elenco[nome] = {'file': fp, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': tipo}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    with open(os.path.join(ART, CART, 'elementi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/meridia_pezzi.py: non toccare a mano.', 'elementi': elenco},
                  f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        grandi = ('grattacielo', 'hotel', 'tavola_calda', 'jazz', 'cinema', 'banca', 'profilo')
        ci.foglio_prova({n: t for n, t in fatti.items() if n not in grandi}, os.path.join(prove, 'pezzi_meridia.png'),
                        lei.crop((0, 0, 40, 74)))
        ci.foglio_prova({n: t for n, t in fatti.items() if n in grandi}, os.path.join(prove, 'palazzi_meridia.png'),
                        lei.crop((0, 0, 40, 74)))


if __name__ == '__main__':
    main()
