"""Le zone delle Pianure nello standard nuovo, una dopo l'altra (Bru: "adesso ricreiamo tutti i livelli"), fatte col
costruttore standard.py. Ogni zona e' una piantina a caselle da 48 pixel, larga 27 caselle (1296 pixel): Lei passa da
una zona all'altra tenendo la sua x, quindi il varco in cima a una zona sta alle stesse colonne del varco in fondo
alla zona dopo.

Legenda (standard.LEGENDA): '.' prato, ',' prato calmo, '=' sentiero, '~' acqua, 'b' ponte, ':' lastre antiche,
'#' bosco, 'T' quercia, 'W' salice, 'c' cespuglio, 'C' cespuglio grande, 's' sasso, 'S' rocce, 'R' roccia alta,
'a' 'w' 'r' 'f' fiori arancio, bianchi, rosa, a caso, 'e' erba alta, '@' Lei.

  python3 strumenti/livelli/zone_pianure.py [cartella_anteprime] [zona ...]
"""
import os
import sys

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import standard as st     # noqa: E402

T = st.T


def varco(c0, c1, y0, y1):
    return [c0 * T, y0, (c1 + 1) * T, y1]


ZONE = {}

# ---------------------------------------------------------------- 1. il prato dell'arrivo
# Lei appare qui, nel mezzo di un prato aperto chiuso dal bosco; attorno ai suoi piedi le macchie dell'erba sono torte
# a spirale (lo spazio si e' avvitato). Il prato attorno e' calmo; un sentierino comincia poco a nord e sale al varco
# nel bosco. A est uno stagno con le ninfee.
ZONE['comparsa'] = {
    'nome': "Il prato dell'arrivo", 'seme': 21, 'luce': 'aperto', 'torto': True, 'verso': [0, 1],
    'mappa': [
        "############.=.############",
        "##########...=..T##########",
        "#######.....==.......######",
        "#####..a....=.....c....####",
        "####...a...=,,.....ee...###",
        "###.T.....,,,,,,.........##",
        "##.......,,,,,,,,....T...##",
        "##.ee...,,,,,,,,,,.......##",
        "#...w...,,,,,@,,,,..s..~~~#",
        "#..ww...,,,,,,,,,,...~~~~~#",
        "##.......,,,,,,,,...~~~~~~#",
        "##..s.....,,,,,...ee.~~~~##",
        "###...c.........r..r...####",
        "#####.....T.....rr...######",
        "###########################",
    ],
    'ninfee': [(1086, 470, 14), (1116, 494, 9), (1052, 502, 8), (1166, 452, 11)],
    'stanze': [{"nome": "Dove appare Lei", "rett": [480, 300, 820, 520]},
               {"nome": "Verso la radura", "rett": [528, 0, 768, 200]}],
    'uscite': [{'rett': varco(12, 14, 0, 92), 'zona': 'guida', 'entrata': [None, 13 * T - 30], 'verso': [0, -1]}],
    'nota': "Il prato dove il proiettore lascia Lei, nello standard nuovo (strumenti/livelli/zone_pianure.py).",
}

# ---------------------------------------------------------------- 2. la radura della Guida
# Una radura vuota e calma, col salice in mezzo: qui Lei si ferma e la Guida le spiega la mappa. Il sentiero che
# viene dal prato si apre in due e gira attorno alla radura, poi si richiude e sale a nord, piu' a est.
ZONE['guida'] = {
    'nome': "La radura della Guida", 'seme': 33, 'luce': 'aperto', 'verso': [0, -1],
    'mappa': [
        "###############.=.#########",
        "##########T.....=..##T#####",
        "#######.......==.=....#####",
        "#####....a...=,,,,=.....###",
        "####........=,,,,,=..c...##",
        "###..c.....=,,W,,,=.......#",
        "##.........=,,,,,,=....r..#",
        "##..e......=,,,,,,=....rr.#",
        "##..ee......=,,,,=.....s..#",
        "###...w......====.....T..##",
        "####..ww......=.......#####",
        "#######.......=....########",
        "############.=@############",
    ],
    'stanze': [{"nome": "La Guida: le basi della mappa", "rett": [528, 144, 912, 432]},
               {"nome": "Verso il pasto del goblin", "rett": [672, 0, 912, 150]},
               {"nome": "Dal prato dell'arrivo", "rett": [528, 500, 768, 624]}],
    'uscite': [{'rett': varco(15, 17, 0, 92), 'zona': 'pasto', 'entrata': [None, 17 * T - 30], 'verso': [0, -1]},
               {'rett': varco(12, 14, 13 * T - 10, 13 * T), 'zona': 'comparsa', 'entrata': [None, 100],
                'verso': [0, 1]}],
    'nota': "La radura della Guida, nello standard nuovo (strumenti/livelli/zone_pianure.py).",
}

# ---------------------------------------------------------------- 3. il pasto del goblin
# In mezzo alla radura, sui resti della piazza antica mangiati dall'erba, il goblin divora la sua preda. Il sentiero
# viene da sud, attraversa la piazza e risale a nord-ovest verso il ruscello.
GOBLIN = (12 * T + 24, 8 * T + 30)
ZONE['pasto'] = {
    'nome': "Il pasto del goblin", 'tutta': "Il prato del goblin", 'seme': 45, 'luce': 'aperto', 'verso': [0, -1],
    'mappa': [
        "#########.=.###############",
        "#######T..=..#####T########",
        "######....=.......#########",
        "####..c...=....e.....######",
        "###......==.........c..####",
        "##..S....=..............###",
        "##.......:::::.......T...##",
        "#..e....::::::::.........##",
        "#.......::,:::::.....s....#",
        "#..a....:::::::::........##",
        "##.aa....:::::::.....e...##",
        "##........:::::=........###",
        "###...T........=..r......##",
        "####............=...c...###",
        "######.....s....=.....#####",
        "##########......=..########",
        "###############.=@#########",
    ],
    'cose': [('pezzi/pasto/preda.png', GOBLIN[0] - 5, GOBLIN[1] - 3, None),
             ('pezzi/pasto/goblin.png', GOBLIN[0], GOBLIN[1], None)],
    'animati': {'pezzi/pasto/goblin.png': {'file': 'pezzi/pasto/goblin_fotogrammi.png', 'n': 6, 'ms': 85},
                'pezzi/pasto/preda.png': {'file': 'pezzi/pasto/preda_fotogrammi.png', 'n': 6, 'ms': 85}},
    'stanze': [{"nome": "Il pasto del goblin", "rett": [384, 288, 816, 576]},
               {"nome": "Dalla radura", "rett": [672, 680, 912, 816]},
               {"nome": "Verso il ruscello", "rett": [384, 0, 624, 150]}],
    'uscite': [{'rett': varco(9, 11, 0, 92), 'zona': 'ruscello', 'entrata': [None, 15 * T - 30], 'verso': [0, -1]},
               {'rett': varco(15, 17, 17 * T - 10, 17 * T), 'zona': 'guida', 'entrata': [None, 100],
                'verso': [0, 1]}],
    'nota': "Il pasto del goblin, nello standard nuovo (strumenti/livelli/zone_pianure.py).",
}

# ---------------------------------------------------------------- 4. il ruscello
# Il ruscello entra da ovest, scende sotto il ponte di legno e a est si allarga nello stagno delle ninfee, profondo e
# scuro nel mezzo. A sud del ponte i resti della piazza antica; il sentiero sale a nord verso l'albero.
ZONE['ruscello'] = {
    'nome': "Il ruscello", 'seme': 57, 'luce': 'aperto', 'verso': [0, -1],
    'mappa': [
        "#############.=.###########",
        "#####T######..=..##########",
        "###......c....=.......T.###",
        "##...a.......=.....e.....##",
        "#...aa......=.............#",
        "~~~~.......=.........~~~~~#",
        "~~~~~~~....=.....~~~~~~~~~~",
        "#..~~~~~~~~b~~~~~~~~~~~~~~~",
        "#.....~~~~~b~~~~~~~~~~~~~~~",
        "##..s...:::=:.....~~~~~~~~#",
        "##....T.:::=::.....w..s..##",
        "###......::=::....ww.c...##",
        "####...e..=.:.........#####",
        "######....=.......#########",
        "#########.=@###############",
    ],
    'ninfee': [(1010, 330, 13), (1040, 352, 9), (1180, 300, 12), (1150, 286, 8), (930, 430, 10)],
    'stanze': [{"nome": "Il ponte", "rett": [480, 300, 620, 420]},
               {"nome": "Lo stagno", "rett": [820, 240, 1296, 460]},
               {"nome": "La piazza antica", "rett": [380, 430, 680, 600]}],
    'uscite': [{'rett': varco(13, 15, 0, 92), 'zona': 'albero', 'entrata': [None, 22 * T - 30], 'verso': [0, -1]},
               {'rett': varco(9, 11, 15 * T - 10, 15 * T), 'zona': 'pasto', 'entrata': [None, 100],
                'verso': [0, 1]}],
    'nota': "Il ruscello, nello standard nuovo (strumenti/livelli/zone_pianure.py).",
}

# ---------------------------------------------------------------- 5. l'albero
# Il grande albero si vede gia' dal ruscello. Il sentiero sale a ovest e lo lascia di lato; si puo' anche girargli
# attorno: a est fra le radici e il ruscello, dietro (nascosti dalla chioma) lungo il piede della rupe, e di nuovo a
# ovest. Dall'altopiano scende la cascatella nella pozza, il ruscello gira attorno all'albero e se ne va a est; sui
# sassi si passa dall'altra parte, in un angolo che non porta da nessuna parte (i fiori, una roccia). Sotto l'albero
# la radura calma, lo slime e i coniglietti. La grotta e' ai piedi della rupe, dietro il cespuglio fitto e scuro,
# diverso dagli altri; i graffi nell'erba ci portano (il goblin ci trascina la sua roba); il varco e' di fianco.
TRONCO = (19 * T + 24, 10 * T + 44)
ZONE['albero'] = {
    'nome': "L'albero", 'seme': 69, 'luce': 'aperto', 'verso': [0, -1],
    'mappa': [
        "#########.=.##^^^^^^^^^^~^^",
        "#######T..=...^^^^^^^^^^~^^",
        "######....=...^^^^^^^^^^~^^",
        "#####..c..=...||||||||||V||",
        "####......=....O||||||||V||",
        "###.......=...K......~~~~~~",
        "##..a.....=..x.......~~~~~~",
        "##..aa....=.x.........~~~~~",
        "##........=x.,,,,......~~~.",
        "##.....s..=.,,,,,,.....~~..",
        "##........=.,,,,,,.G...oow.",
        "##..CC....=.,,,,,,.....~~r#",
        "##........=..,,,,,,....~~.#",
        "###..e....=............~~##",
        "###..ee...==...c.......~~~~",
        "####.......=..........~~~~~",
        "####........=..........####",
        "###...a.....=.....F......##",
        "###..aa.....=....s.....r.##",
        "####........=.......rr..###",
        "#######......=......#######",
        "#############.=@###########",
    ],
    'cose': [('pezzi/pianure/slime.png', 14 * T + 24, 12 * T + 30, None),
             ('pezzi/pianure/coniglio_1.png', TRONCO[0] - 92, TRONCO[1] + 14, None),
             ('pezzi/pianure/coniglio_2.png', TRONCO[0] - 60, TRONCO[1] + 26, None)],
    'animati': {'pezzi/pianure/slime.png': {'file': 'pezzi/pianure/slime_fotogrammi.png', 'n': 4, 'ms': 190},
                'pezzi/pianure/coniglio_1.png': {'file': 'pezzi/pianure/coniglio_1_fotogrammi.png', 'n': 2,
                                                 'ms': 520},
                'pezzi/pianure/coniglio_2.png': {'file': 'pezzi/pianure/coniglio_2_fotogrammi.png', 'n': 2,
                                                 'ms': 680}},
    'stanze': [{"nome": "Il grande albero", "rett": [576, 384, 1104, 624]},
               {"nome": "La radura dello slime", "rett": [576, 384, 912, 648]},
               {"nome": "La cascatella", "rett": [1008, 192, 1296, 400]},
               {"nome": "Oltre il ruscello", "rett": [1152, 384, 1296, 576]},
               {"nome": "Verso il masso", "rett": [384, 0, 624, 150]},
               {"nome": "Dal ruscello", "rett": [576, 900, 816, 1056]}],
    'uscite': [{'rett': varco(13, 15, 22 * T - 10, 22 * T), 'zona': 'ruscello', 'entrata': [None, 100],
                'verso': [0, 1]}],
    'nota': "La scena dell'albero, nello standard nuovo (strumenti/livelli/zone_pianure.py).",
}


def main():
    anteprime = sys.argv[1] if len(sys.argv) > 1 else None
    zone = sys.argv[2:] or list(ZONE)
    for n in zone:
        sc = st.scena(ZONE[n])
        pezzi = sc.scrivi(n)
        if anteprime:
            sc.anteprima(pezzi).save(os.path.join(anteprime, n + '.png'))
        print('%s: %dx%d, %d cose in piedi' % (n, sc.W, sc.H, len(pezzi)))


if __name__ == '__main__':
    main()
