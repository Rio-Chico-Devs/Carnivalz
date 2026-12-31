# La cucina della grande casa (dicembre 2026, Bru, un disegno 1248x832, non nel repository: "usa questo per la cucina
# della grande casa, applicaci l'oscurita' e la luce che trapela dalla finestra, se non e' troppo fai un effetto vento
# fuori sulle foglie").
#
#   /usr/bin/python3 -I strumenti/livelli/casa_cucina.py DISEGNO [cartella_anteprime]      (25 s)
#   /usr/bin/python3 -I strumenti/livelli/casa_cucina.py --passi [cartella_anteprime]      (dalla mappa gia' scritta)
#   /usr/bin/python3 -I strumenti/livelli/casa_cucina.py --vento [cartella_anteprime]      (solo le masse di foglie, senza disegno)
#
# poi casa_stanze.py (le uscite della casa) e notte.py --zona casa_cucina (il buio e la luna dalla finestra).
#
# Il disegno e' alla scala dei corridoi (0,72: la parete viene alta 243 come nelle altre stanze, i piani di lavoro alla
# cintura di Lei): 900x600, BOX. L'interno e' ricalcato da solo (base.ricalca, coi vetri riempiti di una tinta piatta,
# cosi' la notte di fuori non gli ruba la tavolozza); quello che si vede fuori ha la sua: cielo a toni piatti, luna,
# foglie. Fuori e' un quadro solo, continuato anche dietro il telaio, le schegge di vetro, le ragnatele e le tende
# (che restano ferme). Le chiome sono poche masse grandi (`masse`: ALBERI e CESPUGLI), contorno compreso, che la pagina
# sposta intere dalla parte del vento (`vento` in modello.html); tronchi e rami no (LEGNO). Prima ondeggiava ogni pixel
# (v218), poi tanti ciuffetti ognuno per se' dentro un contorno fermo (v222): "sembra ancora troppo aria calda".
# <zona>_vento.png, due quadri uno sotto l'altro: sopra R il tono (indice in `toni` del json), G la massa (0 = fermo; i
# numeri vanno dalla piu' indietro alla piu' avanti), B 1 = e' fuori (si dipinge), +4 = legno (fermo); sotto R quello che si
# vede quando la massa si scosta (il cielo o la piega in ombra).
# `masse` nel json: [x, y, quanto va di lato in pixel, quanto scende, passi di ritardo] per ognuna.
# I mobili in mezzo alla stanza sono pezzi ritagliati dalla mappa (Lei ci passa dietro); quelli contro il muro no.
import heapq
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                 # noqa: E402
import casa_interni as ci         # noqa: E402
import pozze as pz                # noqa: E402

ART = bs.ART
ZONA = 'casa_cucina'
CART = 'pezzi/casa/cucina/'
W, H = 900, 600
MURO = 243                        # la riga dove la parete di fondo tocca il pavimento
NOTA = 'Scritto da strumenti/livelli/casa_cucina.py: non toccare a mano.'

# ---- la finestra (coordinate della mappa): i riquadri fra i listelli del telaio
COLONNE = [(232, 254), (258, 285), (289, 316), (320, 347), (351, 378), (387, 414), (420, 448), (452, 481), (485, 512),
           (522, 549), (553, 579), (584, 611), (616, 642), (646, 670)]
RIGHE = [(41, 74), (83, 117), (121, 157), (161, 196)]
QUADRO = (228, 38, 674, 200)      # il quadro di fuori: un poco piu' grande dei riquadri
# le schegge di vetro rimaste e i rampicanti secchi: fermi
SCHEGGE = [
    [(257, 65), (260, 65), (266, 75), (257, 75)], [(279, 48), (287, 45), (287, 62), (283, 62), (282, 54)],
    [(271, 75), (275, 66), (279, 62), (287, 59), (287, 75)], [(319, 40), (332, 40), (319, 57)],
    [(319, 65), (329, 75), (319, 75)], [(332, 75), (340, 71), (346, 63), (348, 63), (348, 75)],
    [(350, 40), (357, 40), (350, 48)], [(373, 40), (379, 40), (379, 48), (375, 43)], [(350, 65), (359, 75), (350, 75)],
    [(363, 75), (371, 70), (376, 61), (379, 61), (379, 75)], [(319, 82), (329, 82), (319, 91)],
    [(331, 82), (348, 82), (348, 94), (346, 102), (342, 95), (335, 90)], [(350, 82), (379, 82), (379, 118), (350, 118)],
    [(319, 144), (331, 158), (319, 158)], [(350, 144), (355, 146), (360, 158), (350, 158)],
    [(240, 192), (247, 191), (254, 185), (255, 197), (240, 197)], [(288, 189), (291, 190), (298, 197), (288, 197)],
    [(319, 181), (326, 188), (335, 197), (319, 197)], [(338, 197), (342, 191), (346, 185), (348, 185), (348, 197)],
    [(350, 183), (354, 185), (363, 197), (350, 197)], [(366, 197), (372, 191), (376, 180), (379, 180), (379, 197)],
    [(386, 40), (416, 40), (416, 56), (409, 54), (407, 46), (400, 46), (393, 52), (390, 58), (390, 75), (386, 75)],
    [(419, 57), (423, 62), (427, 69), (435, 73), (435, 75), (419, 75)],
    [(490, 40), (513, 40), (513, 75), (510, 75), (510, 58), (507, 51), (498, 46)],
    [(386, 166), (390, 181), (393, 188), (398, 195), (407, 194), (409, 181), (416, 181), (416, 197), (386, 197)],
    [(410, 163), (416, 163), (416, 168), (413, 174), (411, 174)], [(419, 184), (424, 189), (422, 193), (419, 195)],
    [(434, 193), (439, 193), (439, 197), (434, 197)],
    [(484, 172), (490, 181), (494, 191), (494, 195), (502, 194), (504, 191), (510, 184), (513, 174), (513, 197), (484, 197)],
    [(521, 40), (550, 40), (550, 75), (521, 75)], [(552, 40), (565, 40), (552, 52)], [(574, 40), (580, 40), (580, 52)],
    [(552, 64), (565, 75), (552, 75)], [(569, 75), (575, 68), (578, 59), (580, 59), (580, 75)],
    [(583, 40), (589, 40), (583, 52)], [(589, 63), (593, 66), (597, 75), (591, 75)],
    [(615, 47), (623, 50), (617, 63), (615, 63)], [(630, 75), (637, 68), (640, 61), (643, 61), (643, 75)],
    [(532, 82), (550, 82), (550, 104), (546, 98), (542, 91), (539, 90), (537, 99), (533, 91)],
    [(566, 82), (580, 82), (580, 99), (576, 92), (570, 86)],
    [(615, 82), (631, 82), (628, 88), (621, 92), (616, 90)], [(631, 82), (643, 82), (643, 89), (639, 97), (635, 96), (633, 88)],
    [(552, 141), (555, 143), (558, 150), (561, 158), (552, 158)],
    [(580, 135), (577, 136), (576, 145), (571, 149), (569, 153), (564, 158), (580, 158)],
    [(521, 176), (528, 183), (532, 185), (533, 193), (538, 193), (540, 191), (544, 184), (548, 178), (550, 178), (550, 197),
     (521, 197)],
    [(552, 179), (556, 183), (560, 191), (564, 194), (566, 192), (569, 186), (573, 183), (576, 176), (580, 172), (580, 197),
     (552, 197)],
    [(583, 179), (586, 183), (589, 189), (593, 194), (593, 197), (583, 197)],
    [(594, 197), (599, 193), (604, 187), (606, 183), (612, 181), (612, 197)],
    [(615, 185), (620, 189), (625, 193), (628, 195), (633, 194), (635, 190), (640, 182), (643, 181), (643, 197), (615, 197)],
    [(645, 184), (651, 189), (660, 190), (660, 197), (645, 197)],
]
LUNA = (481.5, 75.5, 19.6)        # centro e raggio
RAGNATELA = (270, 184, 17)        # quella davanti alle foglie: solo i suoi fili sono fermi (centro e raggio)
FOGLIE = (1.35, 1.7, 1.45)        # quanto si staccano le foglie dal loro tono medio (luce) e quanto sono verdi
TONI = (11, 5, 12)                # quanti toni hanno il cielo, la luna e le foglie (in quest'ordine nella tavolozza)
FOGLIE_DA = TONI[0] + TONI[1]
# le masse di foglie che il vento muove intere, poche e grandi. Gli alberi si piegano dal piede: [piano, piede (dentro
# QUADRO), quanti px si sposta chi sta 100 px piu' in alto, centri delle masse]; piano: 0 lontano, 1 gli alberi, 2 i cespugli,
# 3 la siepe davanti
ALBERI = [
    (1, (42, 124), 4.6, [(14, 26), (42, 16), (76, 22), (18, 58), (44, 48), (72, 46), (106, 52), (100, 73)]),
    (1, (402, 126), 4.6, [(340, 64), (366, 52), (382, 30), (404, 22), (432, 30), (398, 58), (430, 66), (346, 88), (372, 92)]),
    (0, (160, 124), 6.0, [(158, 92), (190, 90)])]
# i cespugli si piegano ognuno per se', da terra: [piano, quanto, centri]
CESPUGLI = [
    (0, 2.2, [(190, 114), (246, 110), (270, 105), (306, 101), (334, 104)]),
    (2, 3.0, [(18, 102), (54, 92), (80, 90), (68, 116), (98, 106), (120, 100), (138, 110), (424, 102), (366, 114), (392, 112)]),
    (3, 3.2, [(12, 140), (42, 140), (72, 138), (104, 140), (136, 140), (172, 140), (206, 138), (238, 140), (270, 138), (304, 138),
              (338, 138), (370, 136), (402, 140), (432, 140)])]
# [x, y, quanto va di lato, quanto scende, piano]: chi sta sottovento scende, chi sta sopravvento sale, come una chioma che gira
# attorno al piede; i rami lunghi cedono di piu'
MASSE = [(x, y, k * (py - y) / 100 + 0.018 * abs(x - px), 0.45 * k * (x - px) / 100, p) for p, (px, py), k, c in ALBERI for x, y in c]
MASSE += [(x, y, k, 0.28 * k, p) for p, k, c in CESPUGLI for x, y in c]
CIME = (1.0, 10)                  # le cime contro il cielo: quanti px piu' della loro massa; quanto cielo toccano, almeno
# le chiome lontane, nella foschia: hanno i toni del cielo (il ricalco le ha prese per nuvole), ma sono foglie e il vento le
# muove: dentro questi contorni (coordinate di QUADRO) lo sono i toni scuri, fino a quello dato
LONTANE = [
    (3, [(164, 81), (189, 81), (189, 103), (168, 103), (163, 98)]), (3, [(186, 81), (213, 81), (214, 93), (208, 102), (186, 102)]),
    (4, [(162, 119), (166, 110), (178, 109), (189, 108), (197, 108), (203, 111), (211, 119)]),
    (4, [(229, 119), (237, 110), (242, 103), (249, 99), (256, 97), (256, 119)]),
    (3, [(254, 119), (254, 100), (261, 95), (266, 91), (275, 92), (281, 91), (288, 91), (288, 119)]),
    (3, [(286, 119), (286, 96), (298, 95), (299, 90), (306, 89), (316, 90), (322, 101), (322, 119)]),
    (3, [(322, 82), (353, 82), (353, 119), (322, 119)]), (3, [(114, 82), (152, 82), (152, 119), (114, 119)])]
# i tronchi e i rami dei tre alberi, che il vento non muove (Bru, v221: "l'effetto vento deve essere solo sulle foglie non
# sui tronchi"): seguiti a mano sul disegno, (x, y, mezza larghezza) dentro QUADRO
LEGNO = [
    # l'albero a sinistra: il tronco con le radici, i rami
    [(33, 119, 5), (35, 108, 4.5), (39, 98, 4), (41, 88, 4), (44, 80, 4.5), (48, 72, 4), (48, 62, 3), (50, 54, 3)],
    [(41, 118, 2), (43, 108, 2), (45, 97, 1.5), (48, 88, 1.5), (53, 84, 1.5), (58, 83, 1.5)],
    [(50, 54, 3), (46, 50, 2), (41, 46, 2), (40, 38, 3), (41, 28, 4), (42, 20, 2)], [(50, 54, 2.5), (55, 51, 2.5), (60, 48, 2)],
    [(43, 80, 2), (38, 77, 2.5), (34, 71, 2), (31, 64, 2), (31, 56, 1.8), (31, 48, 1.8)],
    [(49, 78, 2.5), (55, 75, 2), (62, 73, 2.2), (69, 71, 2), (73, 67, 2.2), (77, 63, 2), (83, 59, 1.8), (90, 56, 1.8)],
    [(73, 67, 1.6), (80, 67, 1.6), (87, 68, 1.8), (94, 71, 1.8), (101, 73, 2)],
    [(60, 101, 1.5), (66, 96, 1.3), (72, 93, 1.3), (78, 91, 1.6), (80, 87, 1.3), (80, 82, 1.2)],
    [(78, 91, 1.3), (83, 93, 1.2), (90, 97, 1.2)], [(80, 88, 1.2), (85, 86, 1.2), (91, 83, 1.2)],
    [(20, 83, 1.2), (24, 91, 1.4), (28, 99, 1.4)], [(17, 91, 1), (23, 95, 1.2), (28, 101, 1.2)],
    # quello in mezzo: il tronco, il braccio verso destra, le punte nude
    [(161, 121, 4), (163, 113, 4), (165, 106, 3.5), (163, 99, 3), (161, 92, 3), (161, 86, 2.5)],
    [(163, 90, 2), (166, 85, 2), (169, 81, 2), (170, 77, 1.8)], [(170, 77, 1.3), (167, 74, 1.3), (164, 71, 1.3)],
    [(166, 73, 1), (166.5, 69, 1)], [(170, 77, 1.3), (174, 75, 1.5), (178, 72.5, 1.3)], [(170, 76, 1), (170.5, 70, 1)],
    [(166, 104, 2.5), (170, 100, 2.5), (174, 96.5, 3), (179, 95.5, 3.3), (186, 96, 3), (192, 98, 1.8), (198, 100.5, 1.5),
     (203, 103, 1.4), (209, 106.5, 1.2)],
    [(202, 102, 1), (206, 99, 1.2), (208, 96, 1)], [(203, 103, 1), (204, 107, 1), (207, 109.5, 1)],
    [(164, 115, 1.3), (168, 110, 1.2), (177, 109, 1.2), (181, 105, 1.2), (184, 101.5, 1.2), (190, 100.5, 1)],
    [(184, 80, 1), (185, 76, 1), (188, 74, 1)],
    # quello a destra: il tronco largo, la forcella in alto, i rami verso sinistra e il tronco piu' lontano
    [(404, 121, 6), (403, 110, 5.5), (401, 100, 5), (398, 91, 4.5), (395, 83, 4.5), (393, 78, 3)],
    [(404, 99, 2.5), (407, 91, 2), (411, 84, 1.8), (414, 79, 1.5)], [(399, 84, 2.5), (400, 77, 1.8), (400, 70, 1.8)],
    [(400, 70, 1.8), (396, 64, 1.6), (392, 58, 1.5), (389, 52, 1.3)], [(400, 70, 1.8), (404, 65, 1.8), (406, 58, 1.8), (406, 50, 1.5)],
    [(405, 64, 1.3), (410, 61, 1.2), (415, 58, 1.2)],
    [(400, 118, 2), (394, 109, 2), (389, 104, 2), (384, 100, 1.8), (377, 100, 2), (371, 99, 1.8), (364, 96, 1.6), (355, 94, 1.5)],
    [(400, 105, 1.8), (395, 96, 1.8), (391, 88, 1.8), (386, 82, 1.8)], [(372, 99, 1.3), (380, 96, 1.2)],
    [(376, 46, 1.6), (376, 54, 1.8), (377, 62, 1.8), (380, 69, 1.6), (384, 75, 1.5)],
    [(377, 66, 1.2), (371, 70, 1.3), (365, 70, 1.2)], [(377, 66, 1.4), (371, 62, 1.3), (366, 57, 1.3), (362, 54, 1.3), (355, 54, 1.2)],
    [(366, 61, 1.2), (357, 63, 1.2)], [(370, 71, 1.2), (376, 78, 1.2)], [(355, 103, 1.2), (362, 101, 1.2), (370, 102, 1.2)],
    [(324, 89, 1.5), (328, 95, 1.6), (332, 101, 1.8), (335, 108, 2), (336, 117, 2.5)],
    [(330, 77, 1.2), (338, 75, 1.2), (345, 73, 1.3), (350, 77, 1.2)],
]

# ---- i mobili in mezzo alla stanza: il contorno del pezzo (piu' poligoni uniti), la riga del piede e, per la luna
# (notte.py), la loro pianta per terra e quanto sono alti; 'strisce': il piede cambia lungo x (il tavolo di traverso)
MOBILI = {
    'tavolo_rotto': {'scuro': True,
        'forma': [[(131, 312), (152, 312), (152, 315), (154, 315), (155, 313), (163, 311), (214, 311), (219, 313),
                   (221, 316), (229, 316), (231, 312), (255, 312), (257, 315), (257, 330), (259, 341), (258, 344), (254, 345),
                   (131, 345), (130, 343), (126, 342), (127, 333), (129, 322)],
                  [(131, 344), (138, 344), (138, 349), (190, 349), (190, 344), (197, 344), (197, 349), (248, 349), (248, 344),
                   (254, 344), (254, 368), (248, 368), (248, 355), (197, 355), (197, 368), (190, 368), (190, 355), (138, 355),
                   (137, 368), (131, 368)]],
        'piede': 368, 'pianta': [(126, 340), (259, 340), (259, 369), (126, 369)], 'alto': 28},
    'tavolo_traverso': {'scuro': True,
        'forma': [[(255, 371), (274, 361), (298, 350), (307, 346), (321, 340), (321, 333), (332, 332), (336, 331), (340, 329),
                   (344, 330), (369, 350), (369, 353), (367, 357), (366, 382), (362, 385), (359, 384), (358, 382), (332, 395),
                   (301, 412), (289, 417), (288, 421), (283, 423), (280, 420), (279, 413), (268, 405), (262, 402), (259, 402),
                   (258, 376)]],
        'piede': 421, 'pianta': [(256, 399), (341, 358), (369, 379), (284, 422)], 'alto': 28, 'strisce': 4},
    'isola': {
        'forma': [[(611, 307), (620, 307), (620, 302), (623, 298), (629, 297), (635, 297), (639, 300), (641, 307), (652, 307),
                   (653, 304), (659, 302), (666, 303), (668, 300), (671, 299), (672, 302), (670, 307), (694, 307), (699, 305),
                   (703, 303), (707, 303), (711, 305), (715, 307), (737, 307), (738, 303), (742, 302), (744, 305), (745, 302),
                   (751, 302), (752, 307), (762, 307), (762, 362), (611, 362)]],
        'piede': 362, 'pianta': [(611, 337), (762, 337), (762, 363), (611, 363)], 'alto': 30},
    'vaso_isola': {
        'forma': [[(767, 328), (770, 326), (780, 326), (783, 329), (782, 333), (784, 336), (784, 343), (780, 352), (781, 361),
                   (770, 362), (770, 354), (766, 343), (765, 335), (768, 332)]],
        'piede': 361, 'pianta': [(768, 352), (783, 352), (783, 362), (768, 362)], 'alto': 30},
    'pentolone': {'scuro': True,
        'forma': [[(822, 268), (826, 263), (832, 260), (841, 259), (850, 260), (856, 264), (859, 270), (861, 275), (863, 282),
                   (862, 290), (860, 297), (860, 302), (861, 308), (859, 310), (856, 310), (854, 303), (851, 303), (852, 310),
                   (854, 314), (852, 316), (847, 315), (845, 306), (838, 306), (829, 304), (828, 308), (825, 313), (821, 315),
                   (820, 312), (823, 304), (821, 298), (819, 290), (818, 283), (820, 275)]],
        'piede': 315, 'pianta': [(820, 298), (862, 298), (862, 316), (820, 316)], 'alto': 40},
    'lavello': {
        'forma': [[(868, 269), (878, 269), (877, 262), (879, 256), (881, 253), (888, 253), (890, 256), (892, 265), (892, 269),
                   (900, 269), (900, 373), (868, 373)]],
        'piede': 372, 'pianta': [(862, 292), (900, 292), (900, 374), (862, 374)], 'alto': 30},
    'vaso_lavello': {
        'forma': [[(863, 370), (864, 367), (870, 365), (875, 367), (876, 373), (878, 376), (880, 381), (878, 389), (874, 396),
                   (875, 402), (864, 402), (863, 396), (860, 387), (859, 379), (863, 375)]],     # VASO px piu' a sinistra
        'piede': 401, 'pianta': [(859, 390), (880, 390), (880, 403), (859, 403)], 'alto': 32},
    'bancone': {
        'forma': [[(622, 518), (709, 518), (709, 512), (714, 511), (717, 508), (720, 509), (722, 512), (727, 513), (729, 518),
                   (734, 518), (734, 577), (623, 577), (622, 546)]],
        'piede': 577, 'pianta': [(620, 549), (736, 549), (736, 580), (620, 580)], 'alto': 32},
    'pentola_rovesciata': {'scuro': True,
        'forma': [[(593, 546), (596, 541), (601, 537), (603, 533), (609, 530), (615, 532), (618, 538), (618, 546), (614, 551),
                   (608, 556), (602, 558), (597, 554), (594, 550)]],
        'piede': 557, 'pianta': [(595, 541), (618, 541), (618, 559), (595, 559)], 'alto': 16},
    'vasetti': {'scuro': True,
        'forma': [[(771, 561), (774, 553), (778, 549), (786, 548), (790, 553), (795, 560), (797, 565), (794, 572), (789, 575),
                   (784, 572), (776, 570), (771, 566)]],
        'piede': 574, 'pianta': [(771, 560), (797, 560), (797, 580), (771, 580)], 'alto': 16},
    'vaso_rame': {'scuro': True,
        'forma': [[(800, 541), (803, 535), (811, 533), (818, 534), (821, 539), (821, 544), (824, 549), (825, 555), (822, 560),
                   (815, 564), (806, 563), (800, 559), (798, 552), (800, 546)]],
        'piede': 563, 'pianta': [(798, 550), (825, 550), (825, 580), (798, 580)], 'alto': 24},
    'pentolone_basso': {'scuro': True,
        'forma': [[(828, 513), (831, 507), (838, 503), (846, 501), (854, 500), (861, 498), (863, 500), (859, 503), (863, 508),
                   (865, 513), (867, 520), (869, 527), (869, 533), (867, 541), (864, 547), (865, 551), (869, 552), (868, 555),
                   (862, 556), (860, 550), (856, 550), (856, 558), (852, 561), (849, 558), (849, 551), (843, 551), (836, 549),
                   (835, 555), (829, 558), (826, 555), (830, 549), (828, 543), (825, 537), (824, 530), (825, 522), (828, 517)]],
        'piede': 561, 'pianta': [(826, 541), (880, 541), (880, 580), (826, 580)], 'alto': 42},
    'cassa': {'scuro': True,
        'forma': [[(46, 515), (50, 516), (71, 526), (73, 530), (73, 559), (53, 573), (49, 574), (26, 561), (25, 531)]],
        'piede': 573, 'pianta': [(19, 553), (46, 544), (74, 557), (74, 580), (19, 580)], 'alto': 28},
    'cassetta': {'scuro': True,
        'forma': [[(74, 554), (89, 541), (93, 541), (110, 546), (112, 550), (112, 569), (101, 580), (91, 580), (75, 573)]],
        'piede': 580, 'pianta': [(74, 572), (90, 560), (113, 566), (113, 580), (74, 580)], 'alto': 20},
}
# ---- dove si cammina: il pavimento davanti ai mobili della parete (i loro piedi), il varco in basso
PAVIMENTO = [
    [(42, 268), (164, 268), (164, 274), (226, 274), (226, 269), (339, 269), (339, 251), (577, 251), (577, 269), (690, 269),
     (690, 274), (757, 274), (757, 271), (796, 271), (796, 268), (862, 268), (862, 400), (877, 400),
     (877, 577), (22, 577), (22, 366), (27, 366), (34, 350), (42, 330)],
    [(411, 575), (490, 575), (490, 600), (411, 600)]]
PARTENZA = (450, 540)
# il varco per casa_stanze.py: solo quello in basso, sulla sala da pranzo. I due lati aperti del disegno sono chiusi (v234,
# Bru: "dalle pareti della cucina non si deve arrivare da nessuna parte, chiudile"): il muro davanti, col suo listello, sale
# fino al mobile che sta sopra; il vaso accanto al lavello si sposta di VASO pixel per fargli posto
VARCHI = {'sotto': {'rett': [411, 588, 490, 600], 'entrata': [450, 556], 'verso': [0, -1]}}
VASO = 14
LATI = {'sinistra': (0, 20, 506, 357), 'destra': (880, 900, 505, 373)}   # colonne, la cima del muro nel disegno, dove sale


def chiudi_lati(M):
    """i due lati chiusi, coi pixel del muro del disegno; una mappa gia' chiusa resta com'e'"""
    if (M[420:500, 11] == M[540, 11]).all():                             # il filo chiaro del listello
        return M
    M = M.copy()
    v = [(x + VASO, y) for x, y in MOBILI['vaso_lavello']['forma'][0]]
    m = poligoni([v])
    vaso = M.copy()
    M[373:404, 863:881] = M[373:404, 793:811]                            # la piastrella scura sotto il vaso: la sua gemella
    M[365:373, 877:893] = M[365:373, 893 + np.arange(16) % 7]              # il davanti del lavello dietro il vaso
    for x0, x1, su, a in LATI.values():
        cima, tronco = M[su:su + 12, x0:x1].copy(), M[su + 14:su + 62, x0:x1].copy()
        M[a:a + 12, x0:x1] = cima
        for y in range(a + 12, su + 14):
            M[y, x0:x1] = tronco[(y - a) % 48]
    ys, xs = np.nonzero(m)
    M[ys, xs - VASO] = vaso[ys, xs]
    return M


def poligoni(forme):
    """i pixel col centro dentro i poligoni (i bordi destro e basso esclusi: niente riga in piu' tutt'attorno)"""
    k = 4
    m = np.zeros((H * k, W * k), np.uint8)
    for f in forme:
        cv2.fillPoly(m, [np.round(np.array(f, float) * k - 0.5).astype(np.int32)], 1)
    return m.reshape(H, k, W, k).mean((1, 3)) >= 0.5


def sagoma(m, mappa):
    """il ritaglio di un mobile: dentro il suo contorno, senza i pixel chiari del pavimento rimasti sull'orlo"""
    f = poligoni(m['forma'])
    if m.get('scuro'):
        L = mappa.astype(int) @ np.array([3, 6, 1]) / 10
        for _ in range(2):
            orlo = f & ~(cv2.erode(f.astype(np.uint8), np.ones((3, 3), np.uint8), borderValue=0) > 0)
            f = f & ~(orlo & (L > 96))
    return f


def finestra(a):
    """(fuori, vetri, tende): i pixel di fuori (cielo e piante, senza telaio, tende, schegge, fili), tutto quello che
    sta dentro i riquadri, tende escluse (passa la luce), e le tende"""
    a = a.astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    L = (3 * r + 6 * g + b) / 10
    riq = np.zeros((H, W), bool)
    for y0, y1 in RIGHE:
        for x0, x1 in COLONNE:
            riq[y0:y1, x0:x1] = True
    # le tende: il rosso e l'oro della frangia, dai due lati
    tende = ((r - g >= 5) & (r - b >= -2)) | ((r - b >= 30) & (r >= 70))
    lati = np.zeros((H, W), bool); lati[30:205, 214:300] = True; lati[30:205, 600:690] = True
    t = cv2.morphologyEx((tende & lati).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(t, connectivity=4)
    t = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 400])
    t = cv2.dilate(t.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    vetri = riq & ~t
    # i fili della ragnatela davanti alle foglie e i bordi chiari dei vetri sfuggiti ai poligoni
    alto = L - cv2.morphologyEx(L.astype(np.float32), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cx, cy, rr = RAGNATELA
    yy, xx = np.mgrid[0:H, 0:W]
    tela = ((xx - cx) ** 2 + (yy - cy) ** 2 <= rr * rr) & (L > 42)
    luna = (xx - LUNA[0]) ** 2 + (yy - LUNA[1]) ** 2 <= (LUNA[2] + 2) ** 2
    fuori = vetri & ~poligoni(SCHEGGE) & ~tela & ~((alto > 34) & (L > 84) & ~luna)
    return fuori, vetri, t


def colori_di_fuori(a, fuori):
    """il quadro di fuori continuato dietro le cose ferme, a toni piatti: (indici, tavolozza, foglie, chiare)"""
    x0, y0, x1, y1 = QUADRO
    pieno = cv2.inpaint(a[:, :, ::-1].copy(), (~fuori).astype(np.uint8), 3, cv2.INPAINT_TELEA)[:, :, ::-1]
    q = pieno[y0:y1, x0:x1].copy()
    f = q.astype(int)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    L = (3 * r + 6 * g + b) / 10
    luna = np.zeros(L.shape, bool)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    luna[(xx - LUNA[0]) ** 2 + (yy - LUNA[1]) ** 2 <= LUNA[2] ** 2] = True
    foglie = ((b - r < 11) & (L < 62) & ~luna) | ((yy >= 160) & (L < 58))
    foglie = cv2.medianBlur(foglie.astype(np.uint8), 3) > 0
    n, lab, st, _ = cv2.connectedComponentsWithStats(foglie.astype(np.uint8), connectivity=8)
    foglie = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 14])
    n, lab, st, _ = cv2.connectedComponentsWithStats((~foglie).astype(np.uint8), connectivity=4)
    foglie |= np.isin(lab, [i for i in range(1, n) if st[i, 4] < 5])
    cielo = ~foglie & ~luna
    dn = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(q), None, 3, 5, 5, 15)
    morb = cv2.ximgproc.dtFilter(dn, dn, 7, 18, mode=cv2.ximgproc.DTF_RF, numIters=3)
    # le foglie: poco lisciate (le foglioline restano), il verde e lo stacco un poco piu' forti (FOGLIE)
    fg = bs.lab(cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(q), None, 2, 4, 3, 9))
    zero = np.array([0, 128, 128], np.float32) * bs.PESO
    medio = np.array([np.median(fg[foglie][:, 0]), 0, 0], np.float32)
    fg = (fg - zero - medio) * np.array(FOGLIE, np.float32) + zero + medio
    idx = np.zeros(L.shape, int); tav = []
    for m, sorg, k in ((cielo, bs.lab(morb), TONI[0]), (luna, bs.lab(dn), TONI[1]), (foglie, fg, TONI[2])):
        t = pz.kmeans(sorg[m].astype(np.float32), k)
        t = t[np.argsort(t[:, 0])]
        idx[m] = bs.piu_vicino(sorg[m], t) + len(tav)
        tav += list(t)
    tav = np.array(tav, np.float32)
    D = np.sqrt(((tav[:, None] - tav[None]) ** 2).sum(-1))
    # la scena e' larga H x W per le funzioni della base: qui il quadro, coi suoi H e W
    bh, bw = bs.H, bs.W
    bs.H, bs.W = L.shape
    idx = np.where(cielo, bs.moda_larga(idx, D, 1, 14, 2, cielo), idx)
    idx = np.where(cielo, bs.moda_vicini(idx, D, 30, 3), idx)
    j = bs.moda_vicini(idx, D, 30, 1)
    idx = np.where(foglie & (j >= FOGLIE_DA), j, idx)            # le foglie restano nei loro toni (niente cielo)
    bs.H, bs.W = bh, bw
    pal = np.asarray(bs.rgb_di(tav)).reshape(-1, 3)
    return idx, pal, foglie, luna


# le tende nella mappa (a mano): la stoffa e il fregio stanno qui dentro, il resto (telaio, cappa, buchi) lo dice il colore
TENDE = [[(220, 27), (303, 27), (298, 36), (291, 44), (283, 49), (276, 50), (268, 48), (262, 44), (260, 46), (260, 50), (258, 66),
          (257, 78), (254, 90), (250, 98), (247, 104), (247, 118), (244, 126), (238, 133), (236, 138), (236, 150), (237, 162),
          (239, 175), (241, 190), (243, 206), (243, 211), (229, 211), (226, 206), (223, 196), (223, 182), (226, 181), (226, 166),
          (222, 158), (220, 153)],
         [(599, 27), (679, 27), (679, 211), (656, 211), (657, 205), (659, 190), (661, 175), (663, 165), (664, 150), (664, 140),
          (662, 133), (659, 127), (655, 118), (652, 112), (649, 104), (647, 96), (645, 86), (643, 76), (641, 62), (640, 50),
          (639, 43), (632, 48), (623, 50), (614, 48), (606, 42), (601, 34)]]


def tende_viola(mappa):
    """v235: le tende del disegno, bordeaux, nei toni di quelle viola di tutta la casa. Quelle gia' viola restano"""
    M = mappa.copy()
    r, g, b = (M[..., i].astype(int) for i in range(3))
    gia = np.zeros((H, W), bool)
    for c in np.concatenate([ci.STOFFA_VIOLA, ci.FREGIO_VIOLA]):
        gia |= (M == c).all(2)
    qui = poligoni(TENDE) & ~gia
    stoffa = qui & (r - g >= 6) & (g - b <= 5)
    oro = qui & (r - b >= 14) & (g - b > 5) & ~stoffa
    M[stoffa] = ci.su_scala(M[stoffa], ci.STOFFA_VIOLA, 1.75)
    M[oro] = ci.su_scala(M[oro], ci.FREGIO_VIOLA, 1.5)
    return M


def drappo():
    """la tenda di destra con le sue due mantovane, gia' viola, dalla mappa scritta: per la finestra di scorcio della
    stanza dei peluche (casa_peluche.py)"""
    M = np.asarray(Image.open(os.path.join(ART, ZONA + '.png')).convert('RGB'))
    m = np.zeros((H, W), bool)
    for c in np.concatenate([ci.STOFFA_VIOLA, ci.FREGIO_VIOLA]):
        m |= (M == c).all(2)
    dentro = poligoni(TENDE[1:])
    m = (cv2.morphologyEx((m & dentro).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0) & dentro
    t = np.dstack([M, m * np.uint8(255)])[27:211, 598:681].copy()
    q = t[..., 3] > 0                                                  # negli strappi il fondo delle pieghe, non la notte
    viola = np.zeros(q.shape, bool)
    for c in np.concatenate([ci.STOFFA_VIOLA, ci.FREGIO_VIOLA]):
        viola |= (t[..., :3] == c).all(2)
    t[q & ~viola, :3] = ci.STOFFA_VIOLA[1]
    return t


def telaio(a, mappa, fuori, vetri, tende, pal):
    """il telaio, le schegge e le ragnatele con la loro tavolozza (dal ricalco dell'interno i grigi venivano bruni)"""
    z = np.zeros((H, W), bool); z[34:207, 222:682] = True
    z &= ~fuori & ~tende
    dn = bs.lab(cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(a), None, 2, 4, 3, 11))
    t = pz.kmeans(dn[z].astype(np.float32), 18)
    t = np.concatenate([t, bs.lab(pal.reshape(1, -1, 3).astype(np.uint8))[0]]).astype(np.float32)
    idx = np.zeros((H, W), int)
    idx[z] = bs.piu_vicino(dn[z], t[:18])
    idx[z & vetri] = bs.piu_vicino(dn[z & vetri], t)
    D = np.sqrt(((t[:, None] - t[None]) ** 2).sum(-1))
    idx = bs.moda_vicini(idx, D, 10, 2, z & (cv2.erode(z.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0))
    col = np.asarray(bs.rgb_di(t)).reshape(-1, 3); col[-len(pal):] = pal
    mappa[z] = col[idx[z]]
    # l'edera sul davanzale: i suoi verdi
    q = cv2.GaussianBlur(np.ascontiguousarray(a), (0, 0), 0.6).astype(int)
    e = np.zeros((H, W), bool); e[190:228, 240:660] = True
    e &= (q[..., 1] - q[..., 2] >= 14) & (q[..., 1] >= q[..., 0] + 1) & ~fuori & ~tende
    v = bs.lab(a)
    t = pz.kmeans(v[e].astype(np.float32), 5)
    mappa[e] = np.asarray(bs.rgb_di(t)).reshape(-1, 3)[bs.piu_vicino(v[e], t)]
    return mappa


def legno(a, foglie):
    """tronchi e rami (LEGNO) e gli steli bruni dei cespugli: quello che il vento non muove"""
    x0, y0, x1, y1 = QUADRO
    f = a[y0:y1, x0:x1].astype(int)
    yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]].astype(float)
    m = np.zeros(f.shape[:2], bool)
    for ramo in LEGNO:
        for (ax, ay, ra), (bx, by, rb) in zip(ramo, ramo[1:]):
            t = np.clip(((xx - ax) * (bx - ax) + (yy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            m |= np.hypot(xx - ax - t * (bx - ax), yy - ay - t * (by - ay)) <= ra + (rb - ra) * t
    bruni = foglie & (f[..., 0] >= f[..., 1]) & (f[..., 0] >= f[..., 2] - 2)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bruni.astype(np.uint8), connectivity=8)
    return m | np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 4])


def masse(idx, pal, foglie, leg):
    """le foglie divise in MASSE, i pezzi interi che il vento sposta: (dove sono foglie; massa di ogni pixel, 1.. dalla piu'
    indietro alla piu' avanti; cosa si vede quando la massa si scosta; [x, y, di lato, in giu', passi di ritardo] per ognuna)"""
    h, w = idx.shape
    yy, xx = np.mgrid[0:h, 0:w]
    lontane = np.zeros((h, w), bool)
    for tono, forma in LONTANE:
        m = np.zeros((h, w), np.uint8)
        cv2.fillPoly(m, [np.array(forma, np.int32)], 1)
        lontane |= (m > 0) & (idx <= tono)
    # il contorno grigio delle chiome e le ombre dentro (i due toni piu' spenti del cielo stanno solo li'; il terzo a pezzetti):
    # se restano fermi le foglie scivolano dentro una sagoma ferma, ed e' l'aria calda ("sembra ancora troppo aria calda")
    alone = (idx == 0) | (idx == 2)
    n, lab, st, _ = cv2.connectedComponentsWithStats((idx == 3).astype(np.uint8), connectivity=4)
    vicino = cv2.dilate((foglie | alone).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    alone |= np.isin(lab, [i for i in range(1, n) if st[i, 4] < 90 and (vicino & (lab == i)).any()])
    n, lab, st, _ = cv2.connectedComponentsWithStats((lontane | foglie | alone).astype(np.uint8), connectivity=8)
    fo = (foglie | lontane | alone) & np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 60]) & ~leg
    # si parte dalle chiazze chiare e ci si allarga verso il buio: il confine fra due ciuffi cade nella piega scura
    lum = pal @ np.array([0.3, 0.59, 0.11])
    L = cv2.GaussianBlur((lum[idx] * fo).astype(np.float32), (0, 0), 1.7) / np.maximum(
        cv2.GaussianBlur(fo.astype(np.float32), (0, 0), 1.7), 1e-4)
    cima = fo & (L >= cv2.dilate(np.where(fo, L, -1).astype(np.float32), np.ones((9, 9), np.uint8)) - 1e-6)
    _, semi = cv2.connectedComponents(cima.astype(np.uint8), connectivity=8)
    lab = semi.copy()
    coda = [(-L[y, x], int(y), int(x)) for y, x in zip(*np.nonzero(cima))]
    heapq.heapify(coda)
    while coda:
        c, y, x = heapq.heappop(coda)
        for Y, X in ((y, x + 1), (y + 1, x), (y, x - 1), (y - 1, x)):
            if 0 <= Y < h and 0 <= X < w and fo[Y, X] and not lab[Y, X]:
                lab[Y, X] = lab[y, x]
                heapq.heappush(coda, (max(c, -L[Y, X]), Y, X))
    # quelli troppo grandi si dividono, i pezzetti si uniscono al vicino con cui confinano di piu'
    n = lab.max()
    cv2.setRNGSeed(1)
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        q = int(round(len(ys) / 170.0))
        if q >= 2:
            _, e, _ = cv2.kmeans(np.stack([xs, ys * 1.25], 1).astype(np.float32), q, None, (3, 30, 0.1), 3, cv2.KMEANS_PP_CENTERS)
            for i in range(1, q):
                n += 1
                lab[ys[e[:, 0] == i], xs[e[:, 0] == i]] = n
    while True:
        aree = np.bincount(lab.ravel(), minlength=n + 1)
        for k in np.argsort(aree):
            if k == 0 or not 0 < aree[k] < 40:
                continue
            m = (lab == k).astype(np.uint8)
            v = lab[(cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & (lab != k) & (lab > 0)]
            if len(v):
                lab[lab == k] = np.bincount(v).argmax()
                break
        else:
            break
    # ogni ciuffo va con la massa piu' vicina: il confine fra due masse resta nelle pieghe scure. Quelli contro il cielo aperto
    # sono le cime: seguono la loro massa un momento dopo e vanno un poco piu' in la'
    n_, c, st, _ = cv2.connectedComponentsWithStats((~fo & ~leg).astype(np.uint8), connectivity=4)
    aperto = cv2.dilate(np.isin(c, [i for i in range(1, n_) if st[i, 4] >= 120]).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    pezzi = {}
    for k in range(1, n + 1):
        m = lab == k
        if m.any():
            cx, cy = xx[m].mean(), yy[m].mean()
            i = min(range(len(MASSE)), key=lambda q: (MASSE[q][0] - cx) ** 2 + 1.35 * (MASSE[q][1] - cy) ** 2)
            cima = MASSE[i][4] < 3 and (aperto & m).sum() >= CIME[1] and m.sum() >= 60
            pezzi.setdefault((MASSE[i][4], MASSE[i][1], i, k if cima else 0), []).append(k)
    ordine, nuovo, dati = sorted(pezzi), np.zeros(n + 1, int), []
    for i, (_, _, q, cima) in enumerate(ordine):
        nuovo[pezzi[ordine[i]]] = i + 1
        m = np.isin(lab, pezzi[ordine[i]])
        a, b = MASSE[q][2:4]
        dati.append([round(float(xx[m].mean()), 1), round(float(yy[m].mean()), 1), round(a + CIME[0] * (cima > 0), 2),
                     round(b * (1 + 0.3 * (cima > 0)), 2), int(cima > 0)])
    assert len(dati) < 256, len(dati)
    lab = nuovo[lab]
    for k in range(1, len(dati) + 1):                          # i pezzetti staccati dalla loro massa restano fermi
        n_, c, st, _ = cv2.connectedComponentsWithStats((lab == k).astype(np.uint8), connectivity=8)
        lab[np.isin(c, [i for i in range(1, n_) if st[i, 4] < 30])] = 0
    # dietro: il cielo dove la massa, scostandosi, scopre il suo orlo; se no le foglie piu' in ombra
    cielo = ~fo & ~leg
    orlo = np.zeros((h, w), bool)
    for dx, dy in ((1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (-1, 0), (-2, 0), (0, 1), (0, -1)):
        orlo |= np.roll(cielo, (dy, dx), (0, 1))
    _, vic = cv2.distanceTransformWithLabels((~cielo).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    tono = np.zeros(vic.max() + 1, int); tono[vic[cielo]] = idx[cielo]
    # la piega fra due masse: il tono delle foglie attorno, un poco piu' scuro; accosto al legno mai il cielo
    L = cv2.GaussianBlur((lum[idx] * fo).astype(np.float32), (0, 0), 2.2) / np.maximum(cv2.GaussianBlur(fo.astype(np.float32), (0, 0), 2.2), 1e-4)
    piega = np.abs(0.8 * L[..., None] - lum[None, None, FOGLIE_DA:]).argmin(2) + FOGLIE_DA
    piega = np.where(lum[piega] < lum[idx], piega, idx)
    manica = (cv2.distanceTransform((~leg).astype(np.uint8), cv2.DIST_L2, 3) <= 2.6) & (cv2.dilate(cielo.astype(np.uint8), np.ones((3, 3), np.uint8)) == 0)
    dietro = np.where(lab > 0, np.where(orlo & ~manica, tono[vic], piega), idx)
    return lab, dietro, dati


def scrivi_vento(idx, pal, foglie, leg, f, prove):
    """<zona>_vento.png e <zona>_vento.json"""
    pal, volo = np.asarray(pal, float), in_volo(np.asarray(pal))
    lab, dietro, dati = masse(idx, pal, foglie, leg)
    im = np.zeros((idx.shape[0] * 2, idx.shape[1], 3), np.uint8)
    im[:len(idx), :, 0] = idx; im[:len(idx), :, 1] = lab
    im[:len(idx), :, 2] = f * 1 + leg * 4
    im[len(idx):, :, 0] = dietro
    Image.fromarray(im).save(os.path.join(ART, ZONA + '_vento.png'), optimize=True)
    with open(os.path.join(ART, ZONA + '_vento.json'), 'w') as g:
        json.dump({'_nota': NOTA, 'file': ZONA + '_vento.png', 'x': QUADRO[0], 'y': QUADRO[1],
                   'toni': [[int(c) for c in p] for p in pal], 'foglie_da': FOGLIE_DA, 'volo': volo, 'masse': dati}, g)
    a = np.bincount(lab.ravel())[1:]
    print('masse', len(dati), 'grandi', np.percentile(a, [5, 50, 95]).astype(int), 'cime', sum(d[4] > 0 for d in dati))
    if prove:
        os.makedirs(prove, exist_ok=True)
        c = np.random.default_rng(3).integers(60, 256, (len(dati) + 1, 3)); c[0] = 0
        v = np.clip(255 * (pal / 255.0) ** 0.55 * 1.15, 0, 255)
        o = np.where((lab > 0)[..., None], 0.5 * v[idx] + 0.5 * c[lab], v[idx]); o[leg] = (230, 60, 60); o[~f] *= 0.4
        d = v[dietro].copy(); d[~f] *= 0.4
        t = np.concatenate([o, d], 0).astype(np.uint8)
        Image.fromarray(t).resize((t.shape[1] * 4, t.shape[0] * 4), Image.NEAREST).save(os.path.join(prove, 'masse.png'))


def in_volo(pal):
    """le foglie che il vento porta via: [chiaro, scuro], due verdi (in volo prendono la luna: un poco piu' chiare della
    chioma, scure contro il cielo) e quella secca"""
    lum = pal @ np.array([0.3, 0.59, 0.11])
    v = [FOGLIE_DA + int(k) for k in np.argsort(lum[FOGLIE_DA:])]
    return [[[int(1.4 * c) for c in pal[v[-1]]], [int(c) for c in pal[v[3]]]],
            [[int(1.25 * c) for c in pal[v[-2]]], [int(c) for c in pal[v[4]]]], [[84, 86, 58], [32, 34, 26]]]


def scrivi_passi(mappa, prove):
    """i pezzi, dove si cammina e il json, dalla mappa"""
    cart = os.path.join(ART, CART)
    os.makedirs(cart, exist_ok=True)
    ok = poligoni(PAVIMENTO)
    pezzi, usati = [], set()
    for nome, m in MOBILI.items():
        f = sagoma(m, mappa)
        ok &= ~poligoni([m['pianta']])
        ys, xs = np.nonzero(f)
        X0, X1, Y0, Y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        passo = m.get('strisce') or (X1 - X0)
        for i, sx in enumerate(range(X0, X1, passo)):
            ex = min(X1, sx + passo)
            q = np.zeros((Y1 - Y0, ex - sx, 4), np.uint8)
            q[..., :3] = mappa[Y0:Y1, sx:ex]; q[..., 3] = f[Y0:Y1, sx:ex] * 255
            q[q[..., 3] == 0] = 0
            if not q[..., 3].any():
                continue
            piede = m['piede']
            if m.get('strisce'):                 # il davanti della pianta a questa x
                col = poligoni([m['pianta']])[:, sx:ex].any(1)
                piede = int(np.nonzero(col)[0].max()) if col.any() else piede
            file = CART + nome + ('_%02d' % i if m.get('strisce') else '') + '.png'
            Image.fromarray(q).save(os.path.join(ART, file)); usati.add(os.path.basename(file))
            pezzi.append([file, int(sx + (ex - sx) // 2), piede, int((ex - sx) // 2), int(piede - Y0)])
    for f in os.listdir(cart):                   # i ritagli di prima che non servono piu'
        if f.endswith('.png') and f not in usati:
            os.remove(os.path.join(cart, f))
    n, lab = cv2.connectedComponents(ok.astype(np.uint8), connectivity=4)
    ok = lab == lab[PARTENZA[1], PARTENZA[0]]
    im = np.zeros((H, W, 4), np.uint8); im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, ZONA + '_passi.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, ZONA + '_prato.png'))
    with open(os.path.join(ART, ZONA + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, ZONA + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': pezzi}, f)
    # per notte.py: i vetri, la luna per terra (la finestra proiettata sul pavimento) e i mobili che le fanno ombra
    xs = [x for c in COLONNE for x in c]; ys = [y for r in RIGHE for y in r]
    luna = {'lungo': 1.25, 'pende': -0.16, 'cala': 0.4, 'alone': 0.42, 'fronde': [[200, 262], [262, 316], [316, 372], [560, 612], [612, 700]],
            'forza_fronde': 0.5,
            'cose': [[m['pianta'], m['alto']] for m in MOBILI.values()]}
    vento = json.load(open(os.path.join(ART, ZONA + '_vento.json'), encoding='utf-8'))
    meta = {'_nota': NOTA + ' Dal disegno di Bru a 0,72.', 'nome': 'La cucina', 'mappa': ZONA + '.png', 'scala': 1,
            'pixel': 1, 'ingrandimento': 2, 'pezzi': ZONA + '_pezzi.json', 'passi': ZONA + '_passi.png',
            'prato': ZONA + '_prato.png', 'fiori': ZONA + '_fiori.json', 'limiti': [0, 0, W, H],
            'partenza': list(PARTENZA), 'verso': [0, -1], 'nuvole': False, 'grotta': True,
            'interno': {'muro': MURO, 'finestre': [['mappa', min(xs), min(ys), max(xs), max(ys)]],
                        'vetri': ZONA + '_vetri.png', 'chiaro': 1.08, 'forza': 0.88, 'luna': luna},
            'vento': {k: v for k, v in vento.items() if k != '_nota'},
            'stanze': [{'nome': 'La cucina', 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, ZONA + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    print('pezzi', len(pezzi), 'passi', int(ok.sum()))
    if prove:
        os.makedirs(prove, exist_ok=True)
        v = mappa.copy()
        v[~ok] = (v[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        for u in VARCHI.values():
            x0, y0, x1, y1 = u['rett']
            v[y0:y1, x0:x1] = (v[y0:y1, x0:x1] * 0.4 + np.array([0, 220, 255]) * 0.6).astype(np.uint8)
        Image.fromarray(v).save(os.path.join(prove, 'passi.png'))
        v = (mappa * 0.35).astype(np.uint8)
        for m in MOBILI.values():
            f = sagoma(m, mappa); v[f] = mappa[f]
        Image.fromarray(v).save(os.path.join(prove, 'pezzi.png'))


def main():
    if sys.argv[1] == '--passi':
        mappa = tende_viola(chiudi_lati(np.asarray(Image.open(os.path.join(ART, ZONA + '.png')).convert('RGB'))))
        Image.fromarray(mappa).save(os.path.join(ART, ZONA + '.png'))
        return scrivi_passi(mappa, sys.argv[2] if len(sys.argv) > 2 else None)
    if sys.argv[1] == '--vento':                 # il quadro com'e' scritto: si rifanno solo le masse
        mappa = np.asarray(Image.open(os.path.join(ART, ZONA + '.png')).convert('RGB'))
        with open(os.path.join(ART, ZONA + '_vento.json'), encoding='utf-8') as g:
            v = json.load(g)
        im = np.asarray(Image.open(os.path.join(ART, v['file'])).convert('RGB'))[:QUADRO[3] - QUADRO[1]]
        idx, seg = im[..., 0].astype(int), im[..., 2]
        prove = sys.argv[2] if len(sys.argv) > 2 else None
        scrivi_vento(idx, np.array(v['toni']), idx >= FOGLIE_DA, (seg & 4) > 0, (seg & 1) > 0, prove)
        return scrivi_passi(mappa, prove)
    prove = sys.argv[2] if len(sys.argv) > 2 else None
    D = Image.open(sys.argv[1]).convert('RGB')
    assert D.size == (1248, 832), D.size
    a = np.asarray(D.resize((W, H), Image.BOX))
    fuori, vetri, tende = finestra(a)
    dentro = a.copy()
    dentro[fuori] = np.median(a[fuori], 0).astype(np.uint8)          # la notte di fuori: una tinta sola
    bs.W, bs.H = W, H
    mappa, n = bs.ricalca(dentro, ZONA)
    idx, pal, foglie, luna = colori_di_fuori(a, fuori)
    x0, y0, x1, y1 = QUADRO
    q = pal[idx]
    f = fuori[y0:y1, x0:x1]
    mappa = telaio(a, mappa.copy(), fuori, vetri, tende, pal)
    mappa[y0:y1, x0:x1][f] = q[f]
    mappa = tende_viola(chiudi_lati(mappa))
    colori = len(np.unique(mappa.reshape(-1, 3), axis=0))
    print('colori: interno', n, 'fuori', len(pal), 'in tutto', colori)
    assert colori <= 254, colori                 # l'editor tiene 254 colori per scena
    Image.fromarray(mappa).save(os.path.join(ART, ZONA + '.png'))
    v = np.zeros((H, W, 4), np.uint8); v[vetri] = 255
    Image.fromarray(v).save(os.path.join(ART, ZONA + '_vetri.png'))
    scrivi_vento(idx, pal, idx >= FOGLIE_DA, legno(a, foglie), f, prove)       # si muovono solo le foglie
    if prove:
        os.makedirs(prove, exist_ok=True)
        Image.fromarray(q.astype(np.uint8)).resize((q.shape[1] * 3, q.shape[0] * 3), Image.NEAREST).save(
            os.path.join(prove, 'fuori.png'))
        o = mappa[y0:y1, x0:x1].copy(); o[~f] = (o[~f] * 0.4 + np.array([255, 0, 160]) * 0.6).astype(np.uint8)
        t = np.concatenate([mappa[y0:y1, x0:x1], o], 0)
        Image.fromarray(t).resize((t.shape[1] * 3, t.shape[0] * 3), Image.NEAREST).save(os.path.join(prove, 'finestra.png'))
        Image.fromarray(mappa).save(os.path.join(prove, 'mappa.png'))
    scrivi_passi(mappa, prove)


if __name__ == '__main__':
    main()
