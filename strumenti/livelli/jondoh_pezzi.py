"""I pezzi dei Cunicoli di Jondoh dai fogli 73 (le gallerie: pavimento, pareti, cordoli, angoli, cigli, buche, il
ponte marcio, nicchie, graffi, travi) e 74 (gli oggetti: carrelli, attrezzi, casse, barili, gabbie, l'altare, candele,
bracieri, lanterne, trivelle). Dicembre 2026, Bru: "Ecco gli elementi di jondo non devi per forza usarli tutti, ragiona
su coerenza e necessita' e eleganza".

I fogli hanno pixel finti di circa 2 px: ogni pezzo si stacca dal fondo (il verde del 73, il bianco del 74), si porta a
meta' (SCALA: un pixel finto = un pixel del gioco, la scala di Lei: un barile 35 px, il carrello 58) con la media
dell'area premoltiplicata e tutti si ricalcano insieme (base.ricalca, una tavolozza sola), come i fogli della casa
(casa_interni.taglia, ricalca_tutto). Il contorno nero degli oggetti diventa il tono piu' scuro del loro colore (niente
linee nere: la regola di Lei). Non usati (coerenza): il lampione da strada, la cassa del TNT con la scritta, il trapano a
batteria, la grata bassa.

  /usr/bin/python3 -I strumenti/livelli/jondoh_pezzi.py FOGLIO_73 FOGLIO_74 [cartella_anteprime]
Scrive art/livelli/pezzi/jondoh/<nome>.png e pezzi/jondoh/elementi.json (misura, piede, tipo).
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

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
CART = 'pezzi/jondoh/'
SCALA = 0.5

# nome: (foglio, riquadro nel foglio, tipo). tipo: 'tessera' (tutto il riquadro, senza il verde attorno), 'in_piedi'
# (un oggetto, il piede in basso al centro), 'muro' (sulla parete), 'terra' (per terra)
ELEMENTI = {
    # il foglio 73: le gallerie
    'pavimento': (73, (44, 44, 208, 208), 'tessera'),
    'schegge': (73, (255, 48, 335, 202), 'terra'),
    'muro_sx': (73, (400, 42, 484, 210), 'tessera'),
    'muro': (73, (505, 42, 840, 210), 'tessera'),
    'muro_dx': (73, (860, 42, 946, 210), 'tessera'),
    'lato_sx': (73, (1028, 40, 1112, 380), 'tessera'),
    'lato_dx': (73, (1153, 40, 1242, 380), 'tessera'),
    'ciglio_sx': (73, (18, 270, 64, 358), 'tessera'),
    'ciglio': (73, (83, 270, 400, 358), 'tessera'),
    'ciglio_dx': (73, (418, 270, 464, 358), 'tessera'),
    'buca_1': (73, (508, 282, 582, 358), 'terra'),
    'buca_2': (73, (606, 276, 688, 358), 'terra'),
    'buca_3': (73, (710, 268, 806, 360), 'terra'),
    'buca_4': (73, (834, 256, 950, 364), 'terra'),
    'angolo_no': (73, (40, 418, 170, 547), 'tessera'),
    'angolo_ne': (73, (208, 418, 337, 547), 'tessera'),
    'angolo_so': (73, (40, 586, 170, 714), 'tessera'),
    'angolo_se': (73, (208, 586, 337, 714), 'tessera'),
    'giunto_su': (73, (376, 418, 494, 547), 'tessera'),
    'giunto_giu': (73, (376, 586, 494, 714), 'tessera'),
    'corridoio_o': (73, (543, 418, 737, 547), 'tessera'),
    'corridoio_v': (73, (543, 566, 652, 714), 'tessera'),
    'curva': (73, (670, 418, 882, 714), 'tessera'),
    'ponte': (73, (922, 402, 1304, 527), 'tessera'),
    'nicchia': (73, (938, 546, 1020, 630), 'tessera'),
    'graffi': (73, (1046, 566, 1198, 630), 'tessera'),
    'graffi_lunghi': (73, (922, 650, 1198, 714), 'tessera'),
    'trave': (73, (1214, 586, 1306, 716), 'in_piedi'),
    # il foglio 74: gli oggetti
    'carrello': (74, (26, 38, 154, 146), 'in_piedi'),
    'piccone_pala': (74, (182, 40, 300, 146), 'in_piedi'),
    'piccone': (74, (350, 52, 444, 146), 'in_piedi'),
    'pala': (74, (486, 80, 600, 146), 'terra'),
    'casse': (74, (630, 40, 750, 146), 'in_piedi'),
    'barile': (74, (790, 56, 870, 146), 'in_piedi'),
    'carbone': (74, (1055, 80, 1150, 146), 'in_piedi'),
    'carriola': (74, (1185, 64, 1326, 146), 'in_piedi'),
    'gabbia_appesa': (74, (40, 156, 126, 310), 'in_piedi'),
    'gabbia': (74, (186, 176, 304, 310), 'in_piedi'),
    'gabbia_piccola': (74, (355, 190, 440, 285), 'in_piedi'),
    'altare': (74, (30, 364, 140, 450), 'in_piedi'),
    'candele': (74, (190, 374, 295, 450), 'in_piedi'),
    'pentacolo': (74, (320, 366, 475, 450), 'terra'),
    'runa': (74, (495, 370, 560, 445), 'in_piedi'),
    'braciere': (74, (620, 334, 725, 450), 'in_piedi'),
    'braciere_appeso': (74, (795, 340, 870, 440), 'in_piedi'),
    'lanterna': (74, (215, 514, 270, 595), 'in_piedi'),
    'lanterna_muro': (74, (365, 484, 440, 575), 'muro'),
    'faro': (74, (510, 484, 580, 590), 'in_piedi'),
    'lucerne': (74, (635, 520, 740, 595), 'in_piedi'),
    'martello': (74, (35, 634, 135, 745), 'in_piedi'),
    'trivella': (74, (160, 634, 325, 745), 'in_piedi'),
    'trivella_treppiede': (74, (355, 610, 450, 745), 'in_piedi'),
}


# gli oggetti col fondo anche dentro (fra le sbarre delle gabbie, le catene, le gambe dei treppiedi, il pentacolo)
BUCHI = {'gabbia_appesa', 'gabbia', 'gabbia_piccola', 'pentacolo', 'braciere_appeso', 'trivella_treppiede', 'faro',
         'lanterna_muro', 'piccone_pala', 'piccone', 'carriola', 'martello', 'lucerne'}


def fondo(a, foglio, tutto=False):
    """il fondo del foglio nel riquadro: il verde pieno del 73, il bianco del 74 (collegato al bordo)"""
    q = a.astype(int)
    if foglio == 73:                                    # il verde, e i suoi aloni (due pixel del foglio: uno del gioco)
        vic = (q[..., 1] > 120) & (q[..., 1] - q[..., 0] > 50) & (q[..., 1] - q[..., 2] > 50)
        vic = ndimage.binary_dilation(vic, iterations=2)
    else:
        vic = q.min(-1) > 228
    if tutto or foglio == 73:
        return vic
    lab, n = ndimage.label(vic, structure=np.ones((3, 3)))
    bordo = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    return np.isin(lab, bordo[bordo > 0])


def taglia(fogli):
    out = {}
    for nome, (f, (x0, y0, x1, y1), tipo) in ELEMENTI.items():
        a = fogli[f][y0:y1, x0:x1]
        fo = fondo(a, f, nome in BUCHI)
        el = ~fo
        if tipo != 'tessera':
            lab, n = ndimage.label(el, structure=np.ones((3, 3)))
            if n > 1:                                   # via i puntini staccati
                dim = ndimage.sum(el, lab, np.arange(1, n + 1))
                el = np.isin(lab, 1 + np.nonzero(dim >= (0.02 if nome != 'schegge' else 0.001) * dim.max())[0])
        out[nome] = ci.scala(a, el, SCALA)
    return out


def senza_nero(t):
    """il contorno nero degli oggetti (piu' scuro di tutto il resto, quasi senza colore) diventa il tono piu' scuro
    del colore che tocca: niente linee nere, come in Lei"""
    a = t[..., 3] > 0
    rgb = t[..., :3].astype(int)
    lum = rgb @ np.array([0.299, 0.587, 0.114])
    nero = a & (lum < 34) & (rgb.max(-1) - rgb.min(-1) < 22)
    if not nero.any() or nero.sum() > 0.6 * a.sum():
        return t
    resto = a & ~nero
    if not resto.any():
        return t
    _, (iy, ix) = ndimage.distance_transform_edt(~resto, return_indices=True)
    vicino = rgb[iy, ix]
    # il tono piu' scuro della famiglia vicina: il vicino, scurito al 55%
    out = t.copy()
    out[nero, :3] = np.clip(np.round(vicino[nero] * 0.55), 0, 255).astype(np.uint8)
    return out


def main():
    p73, p74 = sys.argv[1], sys.argv[2]
    prove = sys.argv[3] if len(sys.argv) > 3 else None
    fogli = {73: np.asarray(Image.open(p73).convert('RGB')), 74: np.asarray(Image.open(p74).convert('RGB'))}
    parti = taglia(fogli)
    vecchie = (bs.W, bs.H)
    pezzi, tela, R = ci.ricalca_tutto(parti)
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    elenco = {}
    fatti = {}
    for nome, t in pezzi.items():
        tipo = ELEMENTI[nome][2]
        if ELEMENTI[nome][0] == 74:
            t = senza_nero(t)
        ys, xs = np.nonzero(t[..., 3])
        t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        f = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        elenco[nome] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': tipo}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    with open(os.path.join(ART, CART, 'elementi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/jondoh_pezzi.py: non toccare a mano.', 'elementi': elenco},
                  f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        ci.foglio_prova(fatti, os.path.join(prove, 'pezzi_jondoh.png'), lei.crop((0, 0, 40, 74)))
        Image.fromarray(R).save(os.path.join(prove, 'tela_ricalco.png'))


if __name__ == '__main__':
    main()
