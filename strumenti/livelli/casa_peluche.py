"""La grande casa: la stanza dei peluche (dicembre 2026, il disegno di Bru, non nel repo: "ecco la stanza dei peluche falla
piu' grande metti altri oggetti coperti da veli e ingrandiscila per le proporzioni con i personaggi").

  /usr/bin/python3 -I strumenti/livelli/casa_peluche.py DISEGNO [cartella_prove]        40 s (10 s col ricalco gia' in
                                                                                         cartella_prove/ricalco.png)
  /usr/bin/python3 -I strumenti/livelli/casa_peluche.py --passi [cartella_prove]        passi e json dalla mappa scritta

Poi casa_stanze.py (le uscite) e notte.py --zona casa_peluche.

Le pareti, la cornice, la finestra e le ragnatele sono il disegno ricalcato alla sua misura (la parete e' alta due volte Lei);
il letto, i giochi e la botola sono rimpiccioliti alla misura di Lei. Il pavimento ha le caselle di 36 px di tutta la casa.
Bru (31 dicembre 2026): "la stanza dei giocattoli mi piace ma deve essere piu' piccola": il pavimento e' meno della meta' di
prima (la mappa 902 x 612 invece di 1344 x 756) e quello che c'e' dentro e' uguale. Le pareti sono accorciate (pareti): si tolgono pezzi larghi
quanto una riga della carta lungo le linee dove le due parti combaciano, quindi ogni pixel e' ancora del disegno.
Ogni gioco e' un pezzo a se', staccato a mano, nello stesso ordine del disegno; quattro sono disegni di Bru a parte (PUPAZZI). Gli oggetti sotto i teli vengono dai mucchi
coperti degli altri disegni di Bru (casa_ballatoio, casa_scalone): interi, specchiati, stretti o allungati togliendo e
aggiungendo le file di pixel che si notano meno (cuciture)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
sys.path.insert(0, os.path.join(QUI, '..', 'protagonisti'))
import casa_interni as ci    # noqa: E402
import specchia_luce as spl    # noqa: E402
import casa_scale as cs      # noqa: E402
import casa_stanze as st     # noqa: E402
import casa_botola           # noqa: E402
import casa_tappeto          # noqa: E402

ZONA = 'casa_peluche'
CART = 'pezzi/casa/peluche/'
W_D, H_D = 1344, 756         # il disegno
K = 0.6                      # il disegno e' fatto piu' grande dei personaggi: letto, giochi e botola a 0.6, le pareti restano

# I contorni dei giochi, a mano, sul bordo scuro. Ogni gruppo: l'origine e l'ingrandimento del ritaglio su cui sono presi
GIOCHI = {(96, 160, 6): {
    'bambola_blu': [(412, 118), (432, 104), (462, 108), (478, 84), (510, 80), (530, 88), (548, 70), (590, 66), (622, 82),
                    (640, 112), (652, 146), (664, 190), (664, 228), (648, 252), (636, 262), (664, 270), (690, 290), (694, 318),
                    (680, 332), (700, 350), (738, 392), (764, 398), (772, 424), (762, 454), (736, 470), (710, 462), (668, 436),
                    (640, 448), (646, 480), (644, 510), (624, 526), (594, 518), (562, 488), (530, 478), (494, 462), (486, 420),
                    (466, 436), (444, 424), (444, 394), (448, 360), (456, 330), (440, 314), (418, 296), (410, 250), (412, 200),
                    (408, 160)],
    'bambola_rossa': [(848, 140), (870, 112), (905, 96), (940, 92), (980, 100), (1012, 124), (1030, 160), (1036, 200),
                      (1030, 236), (1046, 250), (1076, 258), (1092, 284), (1092, 310), (1080, 326), (1100, 342), (1126, 356),
                      (1136, 384), (1122, 412), (1094, 420), (1066, 408), (1040, 402), (1024, 404), (1034, 430), (1030, 456),
                      (1008, 464), (982, 452), (960, 428), (940, 420), (926, 400), (910, 376), (900, 392), (880, 398),
                      (862, 384), (860, 352), (872, 324), (880, 300), (862, 314), (838, 308), (824, 288), (822, 250),
                      (826, 200), (832, 160)],
    'palla': ('cerchio', 1204, 330, 56),
    'orso_miele': [(200, 390), (206, 370), (222, 360), (244, 360), (262, 340), (290, 326), (330, 318), (364, 318), (372, 306),
                   (396, 300), (420, 310), (430, 336), (424, 356), (436, 384), (438, 420), (430, 452), (420, 474), (446, 474),
                   (474, 486), (494, 514), (512, 546), (532, 544), (556, 540), (576, 556), (578, 580), (560, 596), (520, 596),
                   (480, 588), (468, 600), (462, 622), (444, 650), (436, 690), (420, 730), (390, 742), (360, 730), (340, 700),
                   (326, 664), (310, 650), (296, 656), (270, 652), (258, 630), (260, 580), (262, 540), (266, 516), (250, 500),
                   (238, 476), (234, 446), (228, 440), (210, 430), (200, 412)],
    'bambola_verde': [(120, 560), (130, 534), (160, 514), (200, 508), (236, 524), (256, 548), (264, 580), (262, 620),
                      (256, 650), (284, 662), (310, 690), (318, 716), (312, 736), (340, 752), (354, 772), (346, 792),
                      (318, 800), (290, 786), (268, 772), (240, 784), (246, 810), (250, 832), (232, 842), (208, 836),
                      (192, 812), (186, 786), (166, 790), (140, 786), (128, 768), (136, 730), (146, 694), (160, 676),
                      (140, 668), (122, 640), (110, 610), (112, 580)],
    'bambola_celeste': [(462, 650), (476, 616), (506, 600), (546, 594), (584, 606), (610, 632), (620, 668), (622, 690),
                        (650, 688), (690, 696), (708, 712), (704, 736), (686, 744), (706, 764), (736, 778), (762, 780),
                        (768, 804), (756, 830), (730, 832), (700, 822), (676, 830), (690, 858), (696, 888), (680, 906),
                        (654, 896), (636, 870), (606, 866), (574, 838), (552, 826), (546, 850), (526, 856), (512, 836),
                        (512, 796), (518, 768), (500, 772), (476, 776), (452, 752), (444, 716), (450, 690)],
    'gatto_nero': [(676, 500), (694, 486), (716, 486), (722, 510), (712, 532), (726, 552), (752, 552), (766, 540), (760, 500),
                   (768, 478), (790, 478), (816, 490), (870, 482), (900, 480), (912, 452), (932, 444), (948, 466), (960, 500),
                   (972, 540), (980, 580), (974, 610), (980, 636), (960, 656), (926, 656), (900, 652), (860, 666), (846, 684),
                   (822, 690), (800, 676), (780, 656), (740, 652), (706, 630), (692, 602), (700, 570), (688, 546), (678, 520)],
    'bambola_bionda': [(200, 880), (220, 860), (260, 848), (300, 850), (326, 870), (330, 910), (322, 940), (350, 926),
                       (390, 910), (416, 910), (424, 930), (404, 950), (370, 962), (400, 968), (436, 976), (458, 992),
                       (446, 1010), (470, 1016), (510, 1014), (520, 1036), (506, 1056), (470, 1058), (436, 1056), (426, 1074),
                       (448, 1094), (462, 1120), (448, 1140), (424, 1138), (400, 1112), (382, 1098), (350, 1104), (314, 1074),
                       (292, 1040), (290, 1070), (270, 1096), (246, 1104), (236, 1086), (252, 1050), (262, 1030), (240, 1040),
                       (224, 1062), (196, 1066), (186, 1040), (160, 1036), (140, 1020), (146, 990), (162, 966), (186, 970),
                       (176, 930), (188, 900)],
    'caramella': [(530, 1150), (540, 1126), (566, 1120), (600, 1126), (622, 1140), (640, 1124), (662, 1130), (656, 1150),
                  (672, 1176), (656, 1190), (630, 1196), (600, 1196), (560, 1186), (536, 1172)]},
    (536, 172, 6): {
    'bambola_fiocco': [(104, 300), (110, 266), (122, 240), (150, 218), (178, 212), (180, 182), (200, 170), (236, 172),
                       (244, 196), (240, 214), (270, 224), (292, 244), (290, 262), (284, 300), (280, 340), (300, 356),
                       (312, 380), (300, 394), (284, 390), (296, 414), (318, 420), (324, 440), (314, 462), (292, 470),
                       (276, 458), (256, 474), (236, 476), (240, 496), (232, 514), (208, 516), (190, 496), (184, 478),
                       (158, 470), (142, 440), (144, 400), (130, 420), (108, 428), (96, 410), (106, 386), (130, 366),
                       (138, 348), (120, 344), (104, 330)],
    'gatto_bianco': [(290, 90), (304, 80), (330, 94), (350, 102), (390, 92), (420, 98), (440, 84), (460, 74), (476, 84),
                     (480, 120), (484, 160), (482, 200), (466, 230), (448, 244), (470, 264), (492, 290), (506, 284), (516, 260),
                     (508, 232), (524, 224), (542, 244), (544, 276), (530, 302), (504, 312), (480, 306), (470, 310), (496, 324),
                     (510, 344), (500, 366), (474, 372), (450, 360), (420, 366), (414, 384), (394, 392), (370, 386), (356, 364),
                     (352, 340), (336, 330), (324, 346), (306, 350), (298, 334), (312, 312), (318, 280), (334, 254), (318, 244),
                     (302, 220), (296, 190), (304, 170), (296, 130)],
    'bambola_viola': [(418, 398), (420, 378), (436, 370), (448, 384), (446, 404), (470, 420), (484, 450), (490, 484),
                      (486, 512), (500, 526), (530, 536), (544, 556), (530, 574), (506, 570), (510, 600), (500, 634),
                      (478, 642), (478, 666), (462, 684), (436, 682), (426, 660), (420, 644), (396, 640), (376, 664),
                      (350, 666), (328, 650), (330, 628), (350, 614), (344, 596), (324, 590), (322, 572), (344, 558),
                      (340, 544), (316, 536), (304, 500), (308, 456), (330, 424), (370, 404)]},
    (966, 156, 6): {
    'bambola_oliva': [(176, 250), (200, 218), (230, 202), (270, 196), (320, 204), (354, 226), (376, 260), (392, 310),
                      (394, 350), (388, 386), (370, 404), (350, 398), (340, 400), (352, 430), (360, 464), (350, 492),
                      (326, 496), (312, 480), (310, 500), (300, 530), (270, 534), (252, 530), (248, 556), (224, 574),
                      (190, 572), (166, 556), (168, 530), (178, 512), (150, 516), (110, 522), (84, 506), (72, 480), (80, 456),
                      (104, 450), (140, 456), (160, 440), (160, 410), (140, 410), (130, 392), (146, 366), (170, 350),
                      (166, 310), (166, 280)],
    'maiale': [(436, 268), (460, 264), (490, 286), (506, 314), (560, 308), (620, 314), (650, 308), (690, 304), (718, 322),
               (706, 346), (680, 370), (672, 390), (680, 430), (678, 480), (662, 500), (640, 494), (606, 516), (590, 546),
               (560, 550), (544, 530), (500, 524), (466, 528), (440, 520), (436, 504), (416, 480), (408, 430), (420, 380),
               (426, 364), (420, 334), (436, 318), (466, 320), (444, 296)],
    'bambola_ricci': [(800, 170), (812, 146), (838, 136), (862, 150), (880, 158), (906, 144), (930, 160), (950, 180),
                      (980, 204), (988, 240), (984, 290), (976, 330), (978, 356), (980, 380), (960, 396), (940, 384),
                      (936, 360), (920, 352), (926, 390), (934, 430), (930, 458), (906, 462), (890, 446), (884, 470),
                      (856, 474), (850, 500), (826, 520), (796, 516), (776, 496), (776, 466), (754, 446), (736, 448),
                      (712, 470), (682, 474), (674, 452), (690, 426), (700, 412), (734, 404), (740, 384), (756, 360),
                      (736, 360), (718, 344), (724, 324), (756, 314), (780, 316), (792, 300), (772, 284), (762, 250),
                      (768, 210), (786, 184)],
    'orso_grande': [(1100, 110), (1112, 92), (1144, 86), (1170, 100), (1186, 112), (1230, 108), (1270, 124), (1292, 140),
                    (1330, 138), (1356, 160), (1352, 194), (1326, 214), (1316, 220), (1316, 260), (1300, 300), (1290, 320),
                    (1306, 360), (1320, 410), (1322, 450), (1304, 476), (1270, 474), (1250, 470), (1256, 500), (1240, 540),
                    (1216, 572), (1180, 578), (1146, 560), (1134, 530), (1132, 494), (1090, 512), (1040, 522), (1000, 510),
                    (976, 480), (976, 440), (996, 414), (1040, 414), (1064, 420), (1076, 400), (1050, 404), (1022, 394),
                    (1014, 370), (1036, 336), (1076, 304), (1112, 288), (1100, 260), (1098, 210), (1102, 172), (1096, 140)],
    'orso_blu': [(1304, 320), (1314, 302), (1344, 298), (1380, 304), (1420, 302), (1446, 300), (1460, 280), (1484, 276),
                 (1504, 294), (1506, 326), (1512, 360), (1510, 400), (1500, 420), (1540, 432), (1590, 460), (1616, 490),
                 (1616, 540), (1600, 564), (1560, 570), (1520, 590), (1492, 610), (1480, 636), (1450, 640), (1430, 616),
                 (1426, 580), (1410, 550), (1396, 520), (1370, 500), (1334, 520), (1328, 480), (1332, 450), (1340, 436),
                 (1326, 410), (1316, 380), (1310, 350)],
    'bambola_rosa': [(1254, 500), (1280, 492), (1310, 496), (1330, 514), (1370, 522), (1400, 540), (1424, 580), (1432, 630),
                     (1440, 680), (1428, 714), (1400, 712), (1392, 690), (1396, 730), (1412, 770), (1420, 810), (1400, 826),
                     (1376, 820), (1372, 846), (1340, 848), (1318, 842), (1310, 872), (1290, 896), (1260, 898), (1244, 880),
                     (1250, 850), (1250, 830), (1214, 820), (1180, 836), (1146, 840), (1120, 810), (1120, 780), (1146, 776),
                     (1186, 776), (1196, 752), (1220, 716), (1190, 716), (1172, 700), (1176, 680), (1210, 670), (1214, 650),
                     (1202, 620), (1206, 580), (1222, 550), (1240, 520)],
    'orsetto': [(1532, 590), (1536, 566), (1556, 556), (1574, 570), (1580, 580), (1610, 576), (1640, 592), (1652, 620),
                (1644, 654), (1620, 672), (1636, 696), (1652, 716), (1644, 736), (1616, 736), (1604, 730), (1602, 756),
                (1630, 770), (1640, 794), (1624, 814), (1596, 812), (1570, 790), (1540, 790), (1526, 806), (1514, 834),
                (1490, 844), (1466, 832), (1466, 800), (1486, 770), (1492, 740), (1500, 716), (1480, 720), (1456, 720),
                (1448, 700), (1460, 682), (1496, 670), (1530, 662), (1534, 640), (1524, 612)],
    'cagnolino': [(664, 590), (680, 564), (706, 558), (726, 580), (756, 590), (780, 616), (790, 650), (796, 680), (784, 702),
                  (764, 690), (740, 680), (726, 690), (716, 706), (724, 740), (726, 770), (708, 788), (688, 776), (680, 750),
                  (660, 770), (640, 790), (632, 806), (600, 824), (570, 812), (566, 786), (584, 764), (570, 752), (536, 758),
                  (506, 760), (492, 740), (504, 716), (540, 704), (566, 700), (560, 690), (570, 668), (590, 650), (564, 640),
                  (548, 620), (556, 602), (590, 604), (620, 624), (640, 640), (650, 636), (640, 616)],
    'pallone': ('cerchio', 980, 606, 73),
    'orso_ocra': [(966, 860), (980, 834), (1010, 826), (1030, 834), (1070, 836), (1100, 860), (1118, 876), (1114, 906),
                  (1104, 936), (1082, 950), (1096, 980), (1112, 1010), (1110, 1040), (1086, 1046), (1062, 1036), (1040, 1040),
                  (1020, 1060), (1012, 1090), (996, 1116), (970, 1122), (950, 1106), (950, 1074), (958, 1048), (930, 1044),
                  (900, 1060), (860, 1062), (842, 1040), (842, 1006), (868, 1000), (910, 1008), (930, 996), (940, 974),
                  (912, 970), (902, 950), (914, 926), (950, 922), (980, 926), (978, 900)],
    'mostro': [(1060, 1120), (1080, 1090), (1104, 1060), (1130, 1036), (1156, 1036), (1170, 1056), (1166, 1080), (1200, 1062),
               (1240, 1060), (1280, 1074), (1310, 1106), (1316, 1120), (1350, 1088), (1370, 1100), (1384, 1140), (1400, 1190),
               (1406, 1216), (1384, 1214), (1350, 1196), (1330, 1176), (1318, 1170), (1306, 1210), (1284, 1236), (1286, 1262),
               (1264, 1284), (1240, 1278), (1240, 1250), (1200, 1246), (1168, 1234), (1160, 1250), (1130, 1254), (1120, 1238),
               (1130, 1216), (1144, 1206), (1128, 1170), (1126, 1130), (1110, 1120), (1080, 1130)],
    'bambola_marinara': [(1480, 960), (1490, 930), (1510, 890), (1550, 868), (1600, 870), (1640, 896), (1662, 940),
                         (1664, 990), (1650, 1040), (1620, 1056), (1600, 1046), (1604, 1080), (1620, 1110), (1612, 1138),
                         (1590, 1140), (1576, 1130), (1560, 1150), (1540, 1160), (1524, 1160), (1516, 1182), (1490, 1198),
                         (1466, 1186), (1460, 1160), (1474, 1134), (1440, 1130), (1404, 1144), (1384, 1130), (1390, 1104),
                         (1420, 1096), (1434, 1080), (1450, 1040), (1464, 1026), (1440, 1030), (1424, 1014), (1440, 996),
                         (1480, 996), (1474, 980)]},
    (96, 562, 6): {
    'orso_vecchio': [(80, 310), (100, 290), (130, 290), (146, 280), (170, 268), (210, 262), (214, 248), (240, 244), (270, 254),
                     (280, 276), (284, 310), (286, 360), (274, 392), (326, 392), (356, 396), (386, 420), (382, 440),
                     (350, 440), (330, 430), (336, 460), (350, 480), (390, 494), (400, 520), (380, 530), (350, 524), (322, 530),
                     (310, 548), (318, 572), (312, 600), (280, 604), (250, 580), (234, 548), (214, 520), (196, 490), (196, 470),
                     (176, 490), (150, 490), (138, 466), (150, 430), (170, 418), (190, 416), (160, 400), (138, 376), (130, 370),
                     (100, 370), (82, 344)],
    'orso_giallo': [(300, 170), (314, 140), (344, 132), (366, 142), (376, 130), (410, 118), (440, 116), (446, 94), (470, 84),
                    (492, 100), (498, 128), (488, 150), (504, 176), (508, 210), (496, 240), (510, 246), (540, 256), (568, 270),
                    (572, 294), (548, 304), (526, 302), (536, 326), (570, 326), (600, 322), (608, 350), (604, 384), (580, 396),
                    (540, 390), (514, 380), (496, 384), (498, 414), (486, 436), (450, 442), (426, 424), (408, 396), (404, 366),
                    (396, 350), (388, 372), (366, 380), (354, 364), (362, 320), (372, 290), (382, 270), (362, 256), (340, 230),
                    (334, 206), (310, 200)],
    'orso_rosso': [(394, 500), (400, 480), (424, 474), (440, 478), (480, 470), (514, 466), (520, 448), (546, 446), (566, 458),
                   (576, 484), (564, 500), (570, 530), (566, 560), (550, 588), (580, 594), (604, 612), (606, 632), (590, 660),
                   (566, 664), (566, 680), (590, 680), (604, 706), (594, 738), (566, 750), (540, 738), (528, 706), (506, 710),
                   (494, 716), (498, 740), (476, 752), (446, 744), (438, 712), (446, 690), (440, 666), (420, 664), (410, 642),
                   (424, 612), (440, 592), (426, 570), (426, 534), (404, 530)],
    'coniglio': [(624, 470), (638, 450), (656, 456), (670, 484), (676, 510), (700, 508), (712, 500), (714, 468), (730, 450),
                 (752, 456), (756, 484), (750, 512), (768, 540), (772, 576), (752, 604), (766, 610), (790, 630), (800, 650),
                 (784, 662), (766, 658), (764, 680), (784, 692), (806, 710), (802, 736), (780, 744), (752, 736), (730, 710),
                 (714, 716), (712, 740), (690, 752), (670, 742), (664, 712), (654, 690), (632, 696), (622, 676), (630, 640),
                 (650, 616), (660, 604), (636, 590), (632, 556), (640, 526), (630, 500)],
    'giochini': [(802, 660), (818, 634), (850, 624), (880, 634), (888, 648), (910, 642), (930, 630), (954, 632), (966, 650),
                 (960, 676), (972, 700), (984, 680), (1010, 668), (1044, 672), (1058, 700), (1054, 740), (1030, 764),
                 (1000, 766), (980, 750), (966, 740), (950, 760), (930, 774), (910, 768), (908, 746), (890, 750), (860, 758),
                 (826, 750), (824, 726), (836, 712), (812, 700), (802, 684)]},
    (384, 116, 5): {
    'letto_peluche': [(78, 100), (90, 64), (118, 54), (146, 62), (160, 92), (156, 150), (200, 150), (240, 120), (290, 98),
                      (350, 90), (400, 104), (436, 132), (446, 142), (458, 132), (490, 104), (540, 90), (600, 98), (660, 120),
                      (700, 150), (740, 150), (736, 96), (748, 66), (776, 54), (804, 64), (816, 96), (806, 130), (806, 430),
                      (790, 440), (786, 520), (806, 560), (816, 610), (816, 740), (806, 760), (812, 1000), (814, 1050),
                      (808, 1100), (806, 1350), (798, 1388), (746, 1388), (742, 1310), (150, 1310), (146, 1388), (90, 1388),
                      (82, 1350), (78, 1100), (72, 1060), (76, 1000), (84, 750), (72, 720), (70, 650), (84, 590), (106, 560),
                      (106, 440), (96, 400), (90, 130)]}}


def contorni():
    """nome -> contorno in px del disegno"""
    out = {}
    for (x0, y0, k), g in GIOCHI.items():
        for nome, c in g.items():
            if c[0] == 'cerchio':
                _, cx, cy, r = c
                a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
                c = [(cx + r * np.cos(t), cy + r * np.sin(t)) for t in a]
            out[nome] = [(x0 + (x - 34) / k, y0 + (y - 16) / k) for x, y in c]
    return out


def stacca(D, c, fascia=2.2):
    """il gioco dal pavimento: dentro il contorno a mano; nella fascia attorno al contorno decide il colore (GrabCut).
    -> ritaglio, maschera, origine (tutto a 2x)"""
    s = 2
    p = np.array(c)
    x0, y0 = np.floor(p.min(0)).astype(int) - 8
    x1, y1 = np.ceil(p.max(0)).astype(int) + 8
    x0, y0 = max(0, x0), max(0, y0)
    a = cv2.resize(D[y0:y1, x0:x1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.rint((p - [x0, y0]) * s).astype(np.int32)], 1)
    fuori = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    dentro = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    q = np.where(m > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
    q[fuori > fascia * 0.5 * s] = cv2.GC_BGD
    q[dentro > fascia * s] = cv2.GC_FGD
    cv2.grabCut(a[..., ::-1].copy(), q, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    r = ((q == cv2.GC_FGD) | (q == cv2.GC_PR_FGD)).astype(np.uint8)
    r |= (dentro > 1.0 * s).astype(np.uint8)                           # non rode piu' di un pixel dentro il contorno
    r = cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, sts, _ = cv2.connectedComponentsWithStats(r, connectivity=4)
    r = lb == 1 + int(np.argmax(sts[1:, 4]))
    return a, r, (x0, y0)


LUCE = np.array([0.3, 0.59, 0.11])


def tavolozza(rgb, m, quanti):
    """i colori dell'oggetto ridotti a 'quanti' (k-means in Lab, la tinta pesa un po' di piu' della luce)"""
    q = np.clip(np.rint(rgb), 0, 255).astype(np.uint8)
    L = cv2.cvtColor(q, cv2.COLOR_RGB2LAB).astype(np.float32) * [1, 1.4, 1.4]
    v = L[m].astype(np.float32)
    cv2.setRNGSeed(1)
    quanti = min(quanti, len(np.unique(v, axis=0)))
    _, l, c = cv2.kmeans(v, quanti, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.2), 4, cv2.KMEANS_PP_CENTERS)
    c = cv2.cvtColor(np.clip(np.rint(c / [1, 1.4, 1.4]), 0, 255).astype(np.uint8)[None], cv2.COLOR_LAB2RGB)[0]
    q[m] = c[l.ravel()]
    q[~m] = 0
    return q


def riduci(a, m, sx, sy):
    """piu' piccolo senza perdere i contorni: la media dell'area, ma dove almeno il 40% del pixel nuovo e' lo scuro del
    disegno (contorno, occhi, pieghe) vince lo scuro"""
    h, w = m.shape
    W_, H_ = max(1, round(w * sx)), max(1, round(h * sy))
    pm = a.astype(np.float32) * m[..., None]
    p = cv2.resize(m.astype(np.float32), (W_, H_), interpolation=cv2.INTER_AREA)
    out = cv2.resize(pm, (W_, H_), interpolation=cv2.INTER_AREA) / np.maximum(p, 1e-3)[..., None]
    mm = p > 0.5
    fx, fy = w / W_, h / H_
    L = a.astype(float) @ LUCE
    for y, x in zip(*np.nonzero(mm)):
        ya, yb, xa, xb = y * fy, (y + 1) * fy, x * fx, (x + 1) * fx
        i0, i1, j0, j1 = int(ya), min(h, int(np.ceil(yb))), int(xa), min(w, int(np.ceil(xb)))
        q = m[i0:i1, j0:j1]
        l = L[i0:i1, j0:j1][q]
        if len(l) < 2:
            continue
        peso = ((np.minimum(np.arange(i0, i1) + 1, yb) - np.maximum(np.arange(i0, i1), ya))[:, None]
                * (np.minimum(np.arange(j0, j1) + 1, xb) - np.maximum(np.arange(j0, j1), xa))[None])[q]
        buio = l < l.min() + 26
        if peso[buio].sum() >= 0.4 * peso.sum() and (out[y, x] @ LUCE) - l.min() > 8:
            v = a[i0:i1, j0:j1][q][buio].astype(float)
            out[y, x] = (v * peso[buio][:, None]).sum(0) / peso[buio].sum()
    return out, mm


def pezzo(rgb, m):
    t = np.zeros(m.shape + (4,), np.uint8)
    t[..., :3] = rgb
    t[..., 3] = np.where(m, 255, 0)
    t[~m] = 0
    return t


# ---------------------------------------------------------------- gli oggetti sotto i teli
# i contorni a mano sulle mappe di casa: il telo con le sue casse
TELI = {'ballatoio': ('casa_ballatoio.png', [
            (357, 444), (365, 440), (378, 438), (388, 434), (394, 430), (398, 424), (402, 420), (414, 418), (432, 418),
            (450, 416), (453, 420), (456, 427), (461, 433), (463, 436), (466, 438), (469, 446), (471, 455), (473, 465), (474, 478),
            (479, 484), (480, 490), (477, 493), (477, 522), (355, 522), (354, 507), (350, 503), (348, 498), (348, 492), (350, 486),
            (353, 478), (354, 465), (355, 455), (357, 447)]),
        'scalone': ('casa_scalone.png', [
            (121, 504), (146, 502), (165, 501), (178, 500), (186, 502), (200, 502), (205, 509), (210, 515), (218, 518), (225, 522),
            (233, 525), (241, 526), (245, 530), (246, 548), (246, 566), (248, 575), (249, 583), (247, 589), (246, 593), (246, 608),
            (190, 608), (190, 602), (166, 602), (165, 611), (142, 611), (141, 607), (141, 614), (101, 614), (101, 563), (102, 545),
            (106, 535), (109, 525), (115, 516), (119, 508)]),
        'basso': ('casa_ballatoio.png', [
            (80, 278), (82, 274), (86, 267), (90, 259), (93, 257), (104, 256), (112, 254), (128, 254), (141, 255), (147, 260),
            (154, 263), (161, 265), (165, 271), (165, 285), (165, 303), (162, 310), (159, 313), (159, 319), (100, 319), (100, 322),
            (82, 322), (82, 300), (80, 298), (80, 288)])}


def cucitura(t, via=None):
    """la fila di pixel, dall'alto in basso, che si nota meno (seam carving): colonna per riga"""
    a, m = t[..., :3].astype(float), t[..., 3] > 0
    h, w = m.shape
    q = np.pad(a, ((0, 0), (1, 1), (0, 0)), mode='edge')
    mq = np.pad(m, ((0, 0), (1, 1)))
    salto = np.abs(q[:, 2:] - q[:, :-2]).sum(-1)                       # quello che si tocca se il pixel va via
    salto = np.where(mq[:, 2:] & mq[:, :-2], salto, np.where(m, 160, 40))
    if via is not None:
        salto = salto + via
    C = salto.copy(); P = np.zeros((h, w), int)
    for y in range(1, h):
        su = np.pad(C[y - 1], 1, constant_values=1e9)
        tre = np.stack([su[:-2] + 6, su[1:-1], su[2:] + 6])
        k = tre.argmin(0)
        P[y] = k - 1
        C[y] += tre.min(0)
    x = np.zeros(h, int)
    x[-1] = int(C[-1].argmin())
    for y in range(h - 1, 0, -1):
        x[y - 1] = np.clip(x[y] + P[y, x[y]], 0, w - 1)
    return x


def stringi(t, n):
    for _ in range(n):
        x = cucitura(t)
        t = np.stack([np.delete(t[y], x[y], 0) for y in range(t.shape[0])])
    return t


def allarga(t, n):
    """n colonne in piu': si raddoppiano le cuciture che si notano meno, ognuna una volta sola"""
    h, w = t.shape[:2]
    idx = np.tile(np.arange(w), (h, 1))
    q, scelte = t, np.zeros((h, w), int)
    for _ in range(n):
        x = cucitura(q)
        scelte[np.arange(h), idx[np.arange(h), x]] += 1
        q = np.stack([np.delete(q[y], x[y], 0) for y in range(h)])
        idx = np.stack([np.delete(idx[y], x[y]) for y in range(h)])
    return np.stack([np.repeat(t[y], 1 + scelte[y], 0) for y in range(h)])


def alza(t, n):
    return allarga(t.transpose(1, 0, 2), n).transpose(1, 0, 2)


def teli():
    out = {}
    for nome, (f, c) in TELI.items():
        M = np.asarray(Image.open(os.path.join(cs.ART, f)).convert('RGB'))
        x0, y0 = np.min(c, 0); x1, y1 = np.max(c, 0)
        m = cs.poligono([c], *M.shape[:2])[y0:y1 + 1, x0:x1 + 1]
        a = M[y0:y1 + 1, x0:x1 + 1]
        L = a.astype(float) @ LUCE
        for _ in range(3):                                             # i pixel chiari dello sfondo attorno al contorno
            fuori = np.pad(~m, 1, constant_values=True)
            tocca = cv2.dilate(fuori.astype(np.uint8), np.ones((3, 3), np.uint8))[1:-1, 1:-1] > 0
            via = m & tocca & (L > 62)
            if not via.any():
                break
            m &= ~via
        out[nome] = pezzo(a, m)
    b, s, p = out['ballatoio'], out['scalone'], out['basso']
    out = {'telo_casse': b, 'telo_lungo': s, 'telo_basso': p, 'telo_poltrona': stringi(b, 46),
           'telo_armadio': alza(stringi(b, 58), 44), 'telo_sgabello': stringi(p, 26)[:, ::-1]}
    return {k: orlo(t) for k, t in out.items()}


def orlo(t):
    """la sagoma ripulita e il suo contorno: un pixel, il tono scuro del colore che tocca"""
    m = cv2.morphologyEx((np.pad(t[..., 3], 2) > 0).astype(np.uint8), cv2.MORPH_OPEN, np.ones((4, 4), np.uint8))[2:-2, 2:-2]
    n, lb, sts, _ = cv2.connectedComponentsWithStats(m, connectivity=4)
    m = lb == 1 + int(np.argmax(sts[1:, 4]))
    n, lb, sts, _ = cv2.connectedComponentsWithStats((~np.pad(m, 1)).astype(np.uint8), connectivity=4)
    m |= (lb != lb[0, 0])[1:-1, 1:-1]                                  # i buchi dentro
    q = np.pad(m, 1)
    dentro = m & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
    ys, xs = np.nonzero(m)
    a = t[..., :3].astype(float)
    L = a @ LUCE
    # il colore di dentro piu' vicino, scurito fino al tono dei contorni (30-40)
    _, lab = cv2.distanceTransformWithLabels((~dentro).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    di = np.zeros(lab.max() + 1, int); di[lab[dentro]] = np.nonzero(dentro.ravel())[0]
    vicino = a.reshape(-1, 3)[di[lab]]
    k = np.clip(34 / np.maximum(vicino @ LUCE, 1), 0, 1)[..., None]
    a = np.where((m & ~dentro)[..., None], vicino * k, a)
    return pezzo(tavolozza(a, m, 26), m)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------------------------------------------------------- la stanza
SU, GIU_D, SX, DX_D = 187, 697, 103, 1243        # il pavimento nel disegno
PASSO_CARTA = 34                                 # le righe della carta
MENO_X, MENO_Y, SU_FINESTRA = 442, 144, 72       # quanto e' piu' stretta e meno profonda la stanza; quanto sale la finestra
W, H, DX, GIU = W_D - MENO_X, H_D - MENO_Y, DX_D - MENO_X, GIU_D - MENO_Y
VARCO = (415, 487)                               # l'apertura in basso
C = 36                                           # le caselle della casa
G0 = VARCO[0] - 9 * C                            # una fuga delle caselle: due intere nell'apertura


def caselle_disegno(D, i, j, ni, nj):
    """un blocco di caselle del pavimento del disegno (67 x 63,5 px l'una) alla misura della casa (36 x 36)"""
    a = D[round(187 + 63.5 * j):round(187 + 63.5 * (j + nj)), round(1.7 + 67.05 * i):round(1.7 + 67.05 * (i + ni))]
    t, _ = riduci(a, np.ones(a.shape[:2], bool), C * ni / a.shape[1], C * nj / a.shape[0])
    return t


def come(a, modello):
    """il pavimento del disegno coi colori del nostro parquet (media e contrasto in Lab, poi il tono piu' vicino dei suoi)"""
    L = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    N = cv2.cvtColor(modello, cv2.COLOR_RGB2LAB).astype(np.float32).reshape(-1, 3)
    v = L.reshape(-1, 3)
    chiari, chiari_n = v[v[:, 0] > 60], N[N[:, 0] > 60]
    L = (L - chiari.mean(0)) * (chiari_n.std(0) / chiari.std(0)) + chiari_n.mean(0)
    toni = np.unique(modello.reshape(-1, 3), axis=0)
    T = cv2.cvtColor(toni[None], cv2.COLOR_RGB2LAB)[0].astype(np.float32)
    return toni[((L.reshape(-1, 1, 3) - T[None]) ** 2).sum(-1).argmin(1)].reshape(L.shape)


def pavimento(D, el, rng):
    """le nostre caselle e tre zone rovinate del disegno. Un quadro intero, tagliato poi dalla stanza"""
    F = np.zeros((H, W, 3), np.uint8)
    F[SU:, G0:] = 0
    q = np.zeros((H - SU, W - G0 + C, 3), np.uint8)
    st.pavimento(q, 'parquet', el, rng, 0, 0.14)
    F[SU:, G0:] = q[:, :W - G0]
    nostro = ci._carica(el, 'parquet')[..., :3]
    def posa(t, i, j):
        t = come(t, nostro)
        y, x = SU + C * j, G0 + C * i
        F[y:y + t.shape[0], x:x + t.shape[1]] = t[:H - y, :W - x]
    posa(caselle_disegno(D, 5, 4, 4, 4), 7, 4)                         # il quadrato di assi rotte
    posa(caselle_disegno(D, 10, 0, 3, 1), 9, 0)                        # contro la parete di fondo
    posa(caselle_disegno(D, 10, 0, 3, 1)[:, ::-1], 12, 6)
    return F


def carta_pulita(R, sagoma):
    """la parete di fondo senza letto, cuore e giochi: sotto ci vanno le righe della carta prese piu' in la' sulla stessa
    parete. Le righe si stringono verso il basso (prospettiva): lo spostamento segue la riga. Le assi del battiscopa: solo dove
    c'era un gioco, dal punto della parete che combacia meglio, con la luce di quel punto (verso l'angolo e' piu' buio)"""
    M = R.copy()
    def copia(x0, x1, y0, y1, n):
        for y in range(y0, y1):
            k = 1 + (142 - y) * 0.00063                                # quanto e' larga la parete a questa riga
            s = int(round(n * PASSO_CARTA * k))
            M[y, x0:x1] = R[y, x0 + s:x1 + s]
    copia(388, 492, 41, 143, 8)
    copia(492, 545, 41, 143, 5)
    Y0, Y1 = 143, SU + 1
    m = cv2.dilate(sagoma.astype(np.uint8), np.ones((5, 5), np.uint8))[Y0:Y1] > 0
    m[:, 384:550] = True                                               # il letto, colla sua ombra
    A = R[Y0:Y1].astype(np.float32)
    colonne = cv2.dilate(m.any(0).astype(np.uint8)[None], np.ones((1, 13), np.uint8))[0]
    n, lb = cv2.connectedComponents(colonne[None].astype(np.uint8), connectivity=4)
    for i in range(1, n):
        xs = np.nonzero(lb[0] == i)[0]
        x0, x1 = max(130, xs[0] - 6), min(1216, xs[-1] + 7)
        q = m[:, x0:x1]
        meglio = None
        for s in range(-700, 701):
            a, b = x0 + s, x1 + s
            if a < 262 or b > 966 or m[:, a:b].any():
                continue
            v, o = A[:, a:b], A[:, x0:x1]
            g = np.clip(o[~q].mean() / v[~q].mean(), 0.8, 1.1)
            e = np.abs(o - g * v)[~q].mean()
            if meglio is None or e < meglio[0]:
                meglio = (e, g, a, b)
        e, g, a, b = meglio
        M[Y0:Y1, x0:x1][q] = np.clip(np.rint(g * A[:, a:b][q]), 0, 255)
    return M


def taglio(A, s, da, a, passo=3):
    """la linea, riga per riga, da cui togliere s colonne senza che si noti: quello che si tocca dopo (x e x + s) e' uguale.
    La linea sta fra le colonne da e a"""
    v = A.astype(np.float32)
    h, w = v.shape[:2]
    d = np.minimum(np.abs(v[:, s:] - v[:, :-s]).sum(-1), 220)
    d = cv2.blur(np.pad(d, ((0, 0), (0, s)), constant_values=220), (3, 3))
    c = d + np.pad(d, ((0, 0), (1, 0)), mode='edge')[:, :-1]
    c[:, :da] = c[:, a:] = 1e6
    t, p = c.copy(), np.zeros((h, w), int)
    for y in range(1, h):
        su = np.pad(t[y - 1], passo, constant_values=1e9)
        opz = np.stack([su[passo + k:passo + k + w] + abs(k) * (6 + 0.4 * np.minimum(c[y], 400)) for k in range(-passo, passo + 1)])
        k = opz.argmin(0)
        p[y] = k - passo
        t[y] = c[y] + opz.min(0)
    x = np.zeros(h, int)
    x[-1] = t[-1].argmin()
    for y in range(h - 1, 0, -1):
        x[y - 1] = np.clip(x[y] + p[y, x[y]], 0, w - 1)
    return x


def accorcia(A, tagli):
    """toglie da A i pezzi (quante colonne, da, a), dall'ultimo al primo: i numeri sono quelli di A com'e' all'inizio"""
    for s, da, a in sorted(tagli, key=lambda t: -t[1]):
        x = taglio(A, s, da, a)
        A = np.stack([np.concatenate([A[y, :x[y]], A[y, x[y] + s:]]) for y in range(len(A))])
    return A


def pareti(R):
    """le pareti e la cornice del disegno alla misura della stanza. Gli angoli, le ragnatele e la finestra restano interi"""
    def tanti(da, a, n, tot):
        q = [tot // n + (i < tot % n) for i in range(n)]
        z = (a - da - max(q)) / n
        return [(q[i], int(da + i * z), int(da + (i + 1) * z) - 6) for i in range(n)]
    gira = lambda a: a.transpose(1, 0, 2)
    M = np.zeros((H, W, 3), np.uint8)
    M[:, :SX + 1] = gira(accorcia(gira(R[:, :SX + 1]), [(36, 205, 262), (36, 262, 320), (36, 482, 540), (36, 540, 597)]))
    M[:, DX:] = gira(accorcia(gira(R[:, DX_D:]), [(36, 238, 318), (36, 322, 400), (36, 404, 482), (36, 486, 578)]))
    M[:SU + 1] = accorcia(R[:SU + 1], tanti(168, 1178, 13, MENO_X))
    resto = MENO_X - 57                                                # l'apertura era larga 129
    M[GIU:] = accorcia(R[GIU_D:], tanti(195, 583, 6, resto // 2) + [(57, 612, 672)] + tanti(764, 1150, 6, resto - resto // 2))
    return M


def ragnatele(D, M, giochi):
    """le ragnatele degli angoli passano sul pavimento nuovo: i fili chiari e grigi del disegno, in due tinte, ognuna spostata
    col suo angolo (quelle della finestra colla finestra)"""
    L = D.astype(float) @ LUCE
    fondo = cv2.morphologyEx(L.astype(np.float32), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    fondo = cv2.GaussianBlur(fondo, (0, 0), 2)
    grigio = D.max(2).astype(int) - D.min(2) < 50
    filo = grigio & ~giochi & (L - fondo > 20)
    forte = filo & (L - fondo > 44)
    A = M.astype(float)
    for p, dx, dy in (([(96, 150), (162, 186), (160, 194), (144, 212), (106, 230), (96, 232)], 0, 0),
                      ([(1246, 150), (1194, 190), (1204, 214), (1236, 234), (1246, 234)], MENO_X, 0),
                      ([(96, 594), (103, 612), (112, 636), (130, 660), (160, 682), (192, 695), (96, 695)], 0, MENO_Y),
                      ([(1244, 584), (1237, 618), (1223, 645), (1201, 667), (1177, 684), (1150, 695), (1248, 695),
                        (1248, 584)], MENO_X, MENO_Y),
                      ([(98, 318), (120, 324), (112, 352), (98, 360)], 0, SU_FINESTRA),
                      ([(96, 456), (106, 500), (96, 530)], 0, SU_FINESTRA)):
        z = cs.poligono([p], H_D, W_D)
        for m, k in ((filo & ~forte & z, 0.42), (forte & z, 0.8)):
            y, x = np.nonzero(m)
            A[y - dy, x - dx] = A[y - dy, x - dx] * (1 - k) + np.array([186, 170, 152]) * k
    return np.rint(A).astype(np.uint8)


# le tende della finestra (v235, Bru: "metti tende a tutte"): il muro e' di scorcio, l'altezza va verso sinistra. Le due
# mantovane e la tenda della cucina, e le stesse allo specchio, stese e poi portate sul muro lungo i fianchi della finestra
TENDA_X = (43, 101)                              # dal bastone all'orlo
DIETRO, DAVANTI = (214, 1.36), (379, 0.6)        # i due bordi: la y al bastone e quanto scende ogni pixel verso destra


def tende(M):
    """la mappa con le tende e la maschera della stoffa"""
    import casa_cucina as cc
    M = M.copy()
    d = cc.drappo()
    d = np.concatenate([d[:136], d[170:]], 0)                          # piu' corta: via un pezzo liscio sotto il laccio
    q = np.concatenate([d[:, ::-1], d], 1)
    hv, wu = q.shape[:2]
    fregio = np.zeros((hv, wu), bool)
    for c in ci.FREGIO_VIOLA:
        fregio |= (q[..., :3] == c).all(2)
    X0, X1 = TENDA_X
    y0, y1, n, s = DIETRO[0] - 2, int(DAVANTI[0] + DAVANTI[1] * (X1 - X0)) + 3, X1 - X0, 4
    xx, yy = np.meshgrid((np.arange(n * s) + 0.5) / s, y0 + (np.arange((y1 - y0) * s) + 0.5) / s)
    b, f = DIETRO[0] + DIETRO[1] * xx, DAVANTI[0] + DAVANTI[1] * xx
    v, u = (xx / n * hv).astype(int), np.floor((yy - b) / (f - b) * wu).astype(int)
    dentro = (u >= 0) & (u < wu)
    u = np.clip(u, 0, wu - 1)
    dentro &= q[v, u, 3] > 0
    media = lambda z: z.reshape(y1 - y0, s, n, s).mean((1, 3))
    peso = media(dentro.astype(float))
    m = peso >= 0.5
    L = media((q[v, u, :3] @ LUCE) * dentro) / np.maximum(peso, 1e-6)
    oro = m & (media((fregio[v, u] & dentro).astype(float)) >= 0.42 * peso)
    scala = lambda l, t: t[np.abs(l[:, None] - (t @ LUCE)[None]).argmin(1)]
    t = np.zeros(m.shape + (3,), np.uint8)
    k = L[m & ~oro].mean()
    t[m] = scala(k + (L[m] - k) * 1.35, ci.STOFFA_VIOLA[1:])           # la media spegne le pieghe: un poco piu' nette
    t[oro] = scala(L[oro] * 1.12, ci.FREGIO_VIOLA)
    # l'ombra sulla parete, sotto le tende
    stoffa = np.zeros((H, W), bool); stoffa[y0:y1, X0:X1] = m
    sotto = stoffa.copy()
    for i in (1, 2):
        sotto[i:, 1:] |= stoffa[:-i, :-1]
    sotto &= ~stoffa; sotto[:, :X0] = False; sotto[:, SX:] = False
    M[sotto] = (M[sotto] * 0.62).astype(np.uint8)
    M[y0:y1, X0:X1][m] = t[m]
    # il bastone: i toni di quello delle altre finestre, coi pomoli ai capi
    p = np.asarray(Image.open(os.path.join(cs.ART, 'pezzi/casa/interni/finestra_viola.png')).convert('RGBA'))
    ya, yb = DIETRO[0] - 4, DAVANTI[0] + 5
    M[ya:yb, X0 - 2:X0 + 1] = np.median(p[2:5, 14:56, :3], 1).astype(np.uint8)
    pomo = p[1:6, 0:5].transpose(1, 0, 2)
    for y, z in ((ya - pomo.shape[0], pomo), (yb, pomo[::-1])):
        w = M[y:y + z.shape[0], X0 - 3:X0 - 3 + z.shape[1]]
        w[z[..., 3] > 127] = z[z[..., 3] > 127][:, :3]
    return M, stoffa


def dentro_pavimento():
    m = np.zeros((H, W), bool)
    m[SU + 1:GIU, SX + 1:DX - 2] = True
    m[GIU:, VARCO[0]:VARCO[1]] = True
    return m


CUORE = [(98, 200), (104, 180), (130, 140), (160, 108), (210, 82), (250, 80), (310, 82), (350, 100), (385, 130), (412, 160),
         (440, 130), (480, 98), (515, 80), (580, 80), (630, 90), (680, 120), (715, 165), (738, 205), (738, 300), (720, 335),
         (680, 385), (620, 440), (540, 500), (470, 560), (420, 592), (380, 565), (300, 510), (220, 455), (160, 405), (120, 350),
         (98, 310)]
CUORE = [(418 + (x - 34) / 8, 52 + (y - 16) / 8) for x, y in CUORE]
BOTOLA = (1049, 490, 1196, 637)

# dove vanno i giochi: ogni gruppo resta nel suo angolo, piu' piccolo ma con lo stesso ordine (l'angolo nel disegno, nella stanza)
X_LETTO = 292
ANGOLI = {'alto_sx': ((SX, SU), (SX, SU)), 'letto': ((465, SU), (X_LETTO, SU)), 'alto_dx': ((DX_D, SU), (DX, SU)),
          'basso_sx': ((SX, GIU_D), (SX, GIU))}
GRUPPO = {(96, 160, 6): 'alto_sx', (536, 172, 6): 'letto', (966, 156, 6): 'alto_dx', (96, 562, 6): 'basso_sx', (384, 116, 5): 'letto'}
# i pupazzi disegnati da Bru a parte (casa_pupazzi.py), ognuno nel mucchio dove c'e' gia' un suo simile: il pezzo, x e y del
# piede, quanto e' profondo per terra (caramella e cane sono sdraiati)
PUPAZZI = [('caramellona', 193, 262, 11), ('gattone', 345, 263, 8), ('cagnone', 692, 283, 15), ('orso_cappuccio', 171, 514, 8)]
CART_PUPAZZI = 'pezzi/casa/pupazzi/'
# i teli: il pezzo, x e y del piede, specchiato
POSTI_TELI = [('telo_armadio', 412, 240, False), ('telo_casse', 530, 264, False), ('telo_sgabello', 142, 470, False),
              ('telo_lungo', 300, 544, False), ('telo_basso', 556, 544, True), ('telo_poltrona', 590, 400, True)]


# il letto e la botola piu' piccoli dei giochi: accanto a Lei (40 x 74) e al letto dei genitori (74 px) quello del disegno,
# anche a 0,6, era un letto da giganti
MISURA = {'letto_peluche': 0.42}
K_BOTOLA, K_CUORE = 0.48, 0.52


def giochi(D):
    """i giochi e il letto staccati e rimpiccioliti: nome -> (pezzo, x del mezzo, y del piede); e la loro sagoma nel disegno"""
    fuori, sagoma = {}, np.zeros((H_D, W_D), np.uint8)
    for g_, g in GIOCHI.items():
        (ax, ay), (nx, ny) = ANGOLI[GRUPPO[g_]]
        for nome in g:
            a, m, (x0, y0) = stacca(D, contorni()[nome])
            k = MISURA.get(nome, K)
            q, mm = riduci(a, m, k / 2, k / 2)
            t = pezzo(tavolozza(q, mm, 40 if nome == 'letto_peluche' else 22), mm)
            ys, xs = np.nonzero(mm)
            x1, y1 = nx + (x0 - ax) * k, ny + (y0 - ay) * k             # l'angolo in alto a sinistra del ritaglio, nella stanza
            if GRUPPO[g_] == 'letto' and nome != 'letto_peluche':
                x1 -= 14                                               # accostati al letto, che e' piu' stretto
            t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            h, w = t.shape[:2]
            fuori[nome] = (t, int(round(x1 + xs.min())) + w // 2, int(round(y1 + ys.min())) + h - 1)
            s = cv2.resize(m.astype(np.uint8), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
            sagoma[y0:y0 + s.shape[0], x0:x0 + s.shape[1]] |= s[:H_D - y0, :W_D - x0]
    return fuori, cv2.dilate(sagoma, np.ones((5, 5), np.uint8)) > 0


def ombra(M, t, x, y, giu, largo=0):
    """l'ombra per terra di un oggetto: la sua parte bassa spostata in basso a destra, una tinta sola"""
    h, w = t.shape[:2]
    m = np.zeros((H, W), bool)
    q = t[max(0, h - giu):, :, 3] > 0
    y0, x0 = y - q.shape[0] + 1, x - w // 2
    for d in range(1, 3 + largo):
        yy, xx = np.nonzero(q)
        yy, xx = yy + y0 + (d + 1) // 2, xx + x0 + d
        ok = (yy > SU) & (yy < H) & (xx < DX - 2) & (xx > SX)
        m[yy[ok], xx[ok]] = True
    m &= dentro_pavimento()
    return m


def componi(D, R, el, G, sagoma, T):
    rng = np.random.default_rng(63)                                     # un seme senza buchi sulla porta
    muri = pareti(carta_pulita(R, sagoma))
    M = muri.copy()
    F = pavimento(D, el, rng)
    p = dentro_pavimento()
    M[p] = F[p]
    # l'ombra al piede dei muri, a gradini netti
    for y0, y1, k in ((SU + 1, SU + 5, 0.55), (SU + 5, SU + 9, 0.78)):
        M[y0:y1, SX + 1:DX - 2] = (M[y0:y1, SX + 1:DX - 2] * k).astype(np.uint8)
    for x0, x1, k in ((SX + 1, SX + 4, 0.62), (SX + 4, SX + 8, 0.82), (DX - 5, DX - 2, 0.62), (DX - 9, DX - 5, 0.82)):
        M[SU + 9:GIU, x0:x1] = (M[SU + 9:GIU, x0:x1] * k).astype(np.uint8)
    # la botola, chiusa: per terra, ci si cammina sopra; la copre il tappeto (casa_tappeto.py)
    x0, y0, x1, y1 = BOTOLA
    a = D[y0:y1, x0:x1]
    t, mm = riduci(a, np.ones(a.shape[:2], bool), K_BOTOLA, K_BOTOLA)
    t = tavolozza(t, mm, 24)
    bx, by = int(round(DX - (DX_D - x0) * K)), int(round(GIU - (GIU_D - y0) * K_BOTOLA))
    M[by + 1:by + t.shape[0] + 2, bx + 1:bx + t.shape[1] + 2] = (M[by + 1:by + t.shape[0] + 2, bx + 1:bx + t.shape[1] + 2] * 0.6)
    M[by:by + t.shape[0], bx:bx + t.shape[1]] = t
    # il cuore sulla parete, sopra il letto
    a, m, _ = stacca(D, CUORE, 1.2)
    t, mm = riduci(a, m, K_CUORE / 2, K_CUORE / 2)
    t = tavolozza(t, mm, 14)
    ys, xs = np.nonzero(mm)
    t, mm = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1], mm[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    hy, hx = 74, X_LETTO - mm.shape[1] // 2
    o = np.zeros((H, W), bool); o[hy + 2:hy + 2 + mm.shape[0], hx + 1:hx + 1 + mm.shape[1]] = mm
    M[o] = (M[o] * 0.78).astype(np.uint8)
    M[hy:hy + mm.shape[0], hx:hx + mm.shape[1]][mm] = t[mm]
    # le ombre per terra
    scuro = np.zeros((H, W), bool)
    for nome, (t, x, y) in G.items():
        scuro |= ombra(M, t, x, y, 10 if nome == 'letto_peluche' else 14, 2 if nome == 'letto_peluche' else 0)
    for nome, x, y, giu in PUPAZZI:
        t = np.asarray(Image.open(os.path.join(cs.ART, CART_PUPAZZI, nome + '.png')).convert('RGBA'))
        scuro |= ombra(M, t, x, y, 14 if giu < 10 else t.shape[0], 1)
    lx = G['letto_peluche']
    scuro[lx[2] - 10:lx[2] - 1, lx[1] - 28:lx[1] + 28] = True           # sotto il letto
    for nome, x, y, sp in POSTI_TELI:
        t = T[nome][:, ::-1] if sp else T[nome]
        scuro |= ombra(M, t, x, y, 30, 4)
    M[scuro] = (M[scuro] * 0.52).astype(np.uint8)
    M = ragnatele(D, M, sagoma)
    # fuori dalla cornice il buio della casa
    L = muri.astype(float) @ LUCE
    q = ((L < 34) & (muri.max(2).astype(int) - muri.min(2) < 14)).astype(np.uint8)
    n, lb = cv2.connectedComponents(q, connectivity=4)
    M[np.isin(lb, [lb[4, 4], lb[H - 4, 200], lb[H - 4, W - 200], lb[300, 4], lb[300, W - 5]]) & (q > 0)] = cs.NERO
    return M


# quanto e' profondo per terra ogni oggetto: li' Lei non passa (il letto: tutto)
FONDO = {'telo_armadio': 26, 'telo_casse': 40, 'telo_sgabello': 20, 'telo_lungo': 44, 'telo_basso': 26, 'telo_poltrona': 32,
         'letto_peluche': 80}
MURO_SX = {'muro': 103, 'scala': 2.6, 'lungo': 1.55, 'pende': 0.30, 'cala': 0.35, 'alone': 0.42}


def stanza(pezzi):
    """STANZE per casa_scale.scrivi: i passi, i pezzi, la luna dalla finestra di sinistra"""
    chiusi, cose = [], []
    for f, x, y, px, _ in pezzi:
        nome = os.path.basename(f)[:-4]
        w, h = Image.open(os.path.join(cs.ART, f)).size
        base = nome.replace('_specchio', '')
        if base in FONDO:
            m, d = w // 2 - 4, FONDO[base]
            chiusi.append(cs.rett(x - m, y - d, x + m, y + 3))
            if base == 'letto_peluche':
                cose.append([[[x - m, y - d], [x + m, y - d], [x + m, y], [x - m, y]], 34])
            else:
                cose.append([[[x - m, y - d], [x + m, y - d], [x + m, y - 2], [x - m, y - 2]], h - d])
        elif w > 24:                                                   # i giochi: si passa dietro e davanti, non sopra
            giu = {n: q for n, _, _, q in PUPAZZI}.get(nome, 9)
            m = round(w * (0.34 if giu < 10 else 0.42))
            chiusi.append(cs.rett(x - m, y - giu, x + m, y + 2))
    return {'nome': 'La stanza dei peluche', 'dx': 0, 'ringhiere': {}, 'pezzi': {}, 'cose': {}, 'rampe': [], 'finestre': [],
            'pavimento': [cs.rett(SX + 9, SU + 9, DX - 11, GIU - 7), cs.rett(VARCO[0] + 10, GIU - 9, VARCO[1] - 10, H)],
            'chiusi_passi': chiusi, 'altri': pezzi, 'partenza': (sum(VARCO) // 2, H - 60), 'verso': (0, -1),
            'interno': {'muro': SU, 'varchi': {'sotto': list(VARCO)}, 'stanza': [SX, 0, DX, GIU], 'vetri': ZONA + '_vetri.png',
                        'forza': 0.8, 'chiaro': 1.3, 'luna_lato': dict(MURO_SX, cose=cose)},
            'uscite': USCITE, 'tappeto': casa_tappeto.fai, 'botola': casa_botola.fai}


USCITE = {'sotto': {'rett': [VARCO[0] + 10, H - 12, VARCO[1] - 10, H], 'entrata': [sum(VARCO) // 2, H - 44], 'verso': [0, -1]},
          'botola': {'rett': [696, 465, 746, 515], 'entrata': [720, 452], 'verso': [0, -1]}}          # il vano, quando e' aperta (casa_botola.py)


def main():
    args = sys.argv[1:]
    prove = args[1] if len(args) > 1 else None
    if prove:
        os.makedirs(prove, exist_ok=True)
    if args[0] == '--passi':
        with open(os.path.join(cs.ART, ZONA + '_pezzi.json')) as f:
            pezzi = json.load(f)['pezzi']
        cs.STANZE[ZONA] = stanza(pezzi)
        return cs.scrivi(ZONA, cs.leggi(ZONA), {}, prove)
    D = np.asarray(Image.open(args[0]).convert('RGB'))
    assert D.shape == (H_D, W_D, 3), D.shape
    if prove and os.path.exists(os.path.join(prove, 'ricalco.png')):   # il ricalco gia' fatto
        R = np.asarray(Image.open(os.path.join(prove, 'ricalco.png')).convert('RGB'))
    else:
        R = cs.ricalca(D, np.ones((H_D, W_D), bool), 170).astype(np.uint8)
        if prove:
            Image.fromarray(R).save(os.path.join(prove, 'ricalco.png'))
    el = json.load(open(os.path.join(cs.ART, ci.CART, 'elementi.json')))['elementi']
    G, sagoma = giochi(D)
    T = teli()
    cart = os.path.join(cs.ART, CART)
    os.makedirs(cart, exist_ok=True)
    for f in os.listdir(cart):
        if f.endswith('.png'):
            os.remove(os.path.join(cart, f))
    pezzi = []
    def metti(nome, t, x, y):
        Image.fromarray(np.ascontiguousarray(t)).save(os.path.join(cart, nome + '.png'))
        pezzi.append([CART + nome + '.png', int(x), int(y), t.shape[1] // 2, t.shape[0] - 1])
    for nome, (t, x, y) in G.items():
        metti(nome, t, x, y)
    for nome, x, y, _ in PUPAZZI:
        w, h = Image.open(os.path.join(cs.ART, CART_PUPAZZI, nome + '.png')).size
        pezzi.append([CART_PUPAZZI + nome + '.png', x, y, w // 2, h - 1])
    for nome, x, y, sp in POSTI_TELI:
        metti(nome + ('_specchio' if sp else ''), spl.soli(spl.mobile(T[nome])) if sp else T[nome], x, y)
    M, stoffa = tende(componi(D, R, el, G, sagoma, T))
    M = cs.salva(M, ZONA)
    # i vetri della finestra: restano chiari di notte, e da li' entra la luna
    a = D.astype(int)
    v = np.zeros((H_D, W_D), bool)
    v[326:464, 46:86] = (a[326:464, 46:86, 2] > a[326:464, 46:86, 0] + 12) & (a[326:464, 46:86].sum(2) > 170)
    v = cv2.morphologyEx(cv2.morphologyEx(v.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN,
                         np.ones((3, 3), np.uint8)) > 0
    im = np.zeros((H, W, 4), np.uint8); im[:-SU_FINESTRA][v[SU_FINESTRA:H, :W]] = 255
    im[stoffa] = 0                                                     # dietro le tende non passa
    Image.fromarray(im).save(os.path.join(cs.ART, ZONA + '_vetri.png'))
    cs.STANZE[ZONA] = stanza(pezzi)
    cs.scrivi(ZONA, M, {}, prove)
    if prove:
        s_ = Image.fromarray(M).convert('RGBA')
        for f, x, y, px, py in sorted(pezzi, key=lambda p: p[2]):
            s_.alpha_composite(Image.open(os.path.join(cs.ART, f)).convert('RGBA'), (x - px, y - py))
        s_.convert('RGB').save(os.path.join(prove, 'mappa.png'))


if __name__ == '__main__':
    main()
