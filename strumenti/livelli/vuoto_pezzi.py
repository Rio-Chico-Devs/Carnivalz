"""I pezzi del Vuoto Ardente dai fogli di Bru (dicembre 2026: "Ecco per il vuoto ardente", fatti dai prompt che gli
avevamo dato; non nel repo): 126 i pavimenti (sabbia rossa pettinata a onde, cerchi, rombi e spina; carbone spaccato
dai tizzoni; scacchiere a vortice e spirali; lastre d'osso con gli intarsi d'ottone; assi nere borchiate; la sabbia con
i cerchi d'ottone; le grate sulla brace; i binari della giostra), 127 i muri visti dall'alto con le spine e i loro
angoli, e le minuzie (borchie, petali, cenere, solidi), 133 i muri di fondo (blocchi rossi con spine e anelli, cuoio
imbottito con le cinghie, tende di velluto legate), 135 un quarto del cerchio del ruedo, 123 l'arco d'adobe col
balcone, 124 le arcate di pietra nera foderate di nervi, 129 la porta di membrana fra le pieghe a orecchio, 131
l'ingresso della sala degli specchi (la scacchiera che sprofonda), 134 le mura d'adobe con la porta grande, 125
l'orizzonte (il cilindro di carbone sotto il cielo livido), 130 e 132 gli oggetti.

Alla scala di Lei come gli altri fogli: le tessere a 0.64 (64 px), i muri visti dall'alto a 0.36, quelli di fondo a
0.75 (160 px), le porte e gli archi misurati sul vano (una porta 2.4 m, 110 px), gli oggetti all'altezza che hanno nel
gioco; il quarto del ruedo schiacciato come un cerchio visto di tre quarti (0.605 x 0.39). Il fondo verde via, poi a
gruppi il ricalco (casa_interni.ricalca_tutto); negli oggetti il nero diventa il tono piu' scuro del loro colore. Le
monete, le merci e le sbarre del 132 hanno sotto un tappeto di cenere: via anche quello. I fogli 130 hanno i nomi
scritti sotto: i riquadri li lasciano fuori. Le ossa del 127 non si usano.

  /usr/bin/python3 -I strumenti/livelli/vuoto_pezzi.py F123 F124 F125 F126 F127 F129 F130 F131 F132 F133 F134 F135
      [cartella_anteprime]   (4 min; VUOTO_CACHE=FILE.npz tiene il ricalco)
Scrive art/livelli/pezzi/vuoto/<nome>.png e pezzi/vuoto/elementi.json.
"""
import colorsys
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
CART = 'pezzi/vuoto/'
FOGLI = (123, 124, 125, 126, 127, 129, 130, 131, 132, 133, 134, 135)
T = 'tessera'
PAV = 0.64
BORDO_S = 0.36

ELEMENTI = {}
for i, (n, x) in enumerate(zip(('sabbia_onde', 'sabbia_onde_v', 'sabbia_cerchi', 'sabbia_rombi', 'sabbia_spina'),
                               (323, 442, 562, 680, 800))):
    ELEMENTI[n] = (126, (x, 26, x + 102, 128), T, PAV)
for n, x in zip(('carbone_ragno', 'carbone_1', 'carbone_2'), (323, 442, 562)):
    ELEMENTI[n] = (126, (x, 146, x + 102, 249), T, PAV)
for n, x in zip(('scacchi_vortice', 'spirale_1', 'spirale_2'), (323, 442, 562)):
    ELEMENTI[n] = (126, (x, 267, x + 102, 369), T, PAV)
for n, x in zip(('osso_1', 'osso_2', 'assi_o', 'assi_v', 'assi_spina'), (324, 443, 562, 681, 799)):
    ELEMENTI[n] = (126, (x, 388, x + 102, 490), T, PAV)
for n, x in zip(('anello_1', 'anello_2', 'grata_1', 'grata_2'), (323, 442, 562, 680)):
    ELEMENTI[n] = (126, (x, 508, x + 102, 610), T, PAV)
for n, x in zip(('binari_v', 'binari_o', 'binari_curva_1', 'binari_curva_2'), (323, 442, 562, 680)):
    ELEMENTI[n] = (126, (x, 628, x + 102, 730), T, PAV)
ELEMENTI.update({
    'bordo_o': (127, (71, 72, 600, 190), T, BORDO_S),
    'bordo_v': (127, (670, 71, 782, 685), T, BORDO_S),
    'bordo_angolo_no': (127, (71, 259, 264, 444), 'terra', BORDO_S),
    'bordo_angolo_ne': (127, (333, 259, 527, 444), 'terra', BORDO_S),
    'bordo_angolo_so': (127, (71, 503, 265, 685), 'terra', BORDO_S),
    'bordo_angolo_se': (127, (333, 503, 527, 685), 'terra', BORDO_S),
    'borchia_1': (127, (906, 416, 943, 453), 'terra', 0.3),
    'borchia_2': (127, (1007, 416, 1044, 453), 'terra', 0.3),
    'borchia_3': (127, (1104, 412, 1148, 457), 'terra', 0.3),
    'petalo_1': (127, (900, 513, 949, 555), 'terra', 0.3),
    'petalo_2': (127, (999, 510, 1050, 554), 'terra', 0.3),
    'cenere_1': (127, (1089, 507, 1163, 556), 'terra', 0.36),
    'cenere_2': (127, (1193, 513, 1260, 559), 'terra', 0.36),
    'solido_1': (127, (893, 601, 956, 665), 'terra', 0.3),
    'solido_2': (127, (992, 604, 1059, 665), 'terra', 0.3),
    'solido_3': (127, (1095, 600, 1157, 666), 'terra', 0.3),
    'solido_4': (127, (1197, 600, 1257, 667), 'terra', 0.3),
    'muro_spine': (133, (25, 29, 1319, 240), 'muro', 0.75),
    'muro_cuoio': (133, (49, 282, 1294, 490), 'muro', 0.75),
    'muro_tende': (133, (49, 532, 1295, 740), 'muro', 0.75),
    'ruedo_quarto': (135, (49, 51, 975, 975), 'terra', (0.605, 0.39)),
    'arco_balcone': (123, (71, 83, 939, 953), 'muro', 0.34),
    'arcate_nervi': (124, (71, 254, 953, 770), 'muro', 0.46),
    'orizzonte': (125, (75, 75, 1418, 565), 'sfondo', ('largo', 1024)),
    'porta_membrana': (129, (78, 93, 1415, 560), 'muro', 0.72),
    'specchi_ingresso': (131, (103, 110, 792, 1010), 'muro', 0.24),
    'mura_porta': (134, (41, 69, 1452, 584), 'muro', 0.72),
    # 130: gli oggetti (i nomi scritti sotto restano fuori dai riquadri)
    'specchio': (130, (67, 33, 234, 324), 'in_piedi', ('alto', 110)),
    'scheggia': (130, (289, 240, 415, 320), 'terra', ('largo', 18)),
    'finestra_lume': (130, (461, 101, 676, 322), 'muro', ('largo', 64)),
    'tavolino': (130, (738, 130, 870, 324), 'in_piedi', ('alto', 50)),
    'toro': (130, (923, 171, 1121, 325), 'in_piedi', ('largo', 30)),
    'medaglia': (130, (1183, 163, 1266, 325), 'in_piedi', ('alto', 22)),
    'pira': (130, (42, 451, 264, 655), 'in_piedi', ('largo', 56)),
    'rose': (130, (307, 530, 523, 651), 'in_piedi', ('largo', 110)),
    'botola': (130, (580, 464, 778, 655), 'terra', ('largo', 60)),
    'scala_terra': (130, (829, 510, 1129, 611), 'terra', ('largo', 110)),
    'corda': (130, (1206, 445, 1245, 635), 'in_piedi', ('alto', 150)),
    # 132
    'biglietteria': (132, (121, 34, 387, 251), 'in_piedi', ('largo', 140)),
    'monete': (132, (489, 80, 699, 205), 'terra', ('largo', 44)),
    'razione': (132, (845, 98, 946, 188), 'in_piedi', ('largo', 22)),
    'lanterna_cuore': (132, (1112, 63, 1194, 222), 'in_piedi', ('alto', 30)),
    'carro': (132, (96, 291, 407, 484), 'in_piedi', ('largo', 200)),
    'escrescenza': (132, (1091, 281, 1215, 494), 'in_piedi', ('alto', 90)),
    'merci': (132, (482, 314, 706, 462), 'terra', ('largo', 64)),
    'torcia': (132, (838, 324, 886, 477), 'in_piedi', ('alto', 64)),
    'torcia_accesa': (132, (906, 322, 954, 477), 'in_piedi', ('alto', 64)),
    'cappello_palo': (132, (197, 521, 307, 723), 'in_piedi', ('alto', 80)),
    'astuccio': (132, (798, 539, 993, 703), 'in_piedi', ('largo', 60)),
    'sbarre': (132, (489, 552, 699, 691), 'terra', ('largo', 130)),
    'petardo': (132, (1132, 573, 1174, 673), 'in_piedi', ('alto', 20)),
})
CENERE = ('monete', 'merci', 'sbarre')           # col tappeto di cenere sotto
GRUPPI = [('terra', lambda n, e: e[0] in (126, 127, 135)),
          ('muri', lambda n, e: e[0] in (123, 124, 129, 131, 133, 134)),
          ('oggetti', lambda n, e: e[0] in (130, 132)),
          ('orizzonte', lambda n, e: e[0] == 125)]
GRANDI = ('arco_balcone', 'arcate_nervi', 'orizzonte', 'porta_membrana', 'specchi_ingresso', 'mura_porta',
          'muro_spine', 'muro_cuoio', 'muro_tende', 'ruedo_quarto')


def senza_cenere(a, el, tutto=False):
    """via il tappeto di cenere: grigio poco saturo, raggiunto dal bordo (o tutto: fra le sbarre intrecciate)"""
    q = a.astype(float) / 255
    mx, mn = q.max(-1), q.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    lum = q @ np.array([0.299, 0.587, 0.114])
    cand = el & (sat < 0.16) & (lum > 0.25) & (lum < 0.72)
    fo = ~el
    fo[0, :] = fo[-1, :] = True
    fo[:, 0] = fo[:, -1] = True
    via = cand if tutto else ndimage.binary_propagation(fo, mask=fo | cand, structure=np.ones((3, 3))) & cand
    el = el & ~via
    lab, n = ndimage.label(el, structure=np.ones((3, 3)))
    if n > 1:
        dim = ndimage.sum(el, lab, np.arange(1, n + 1))
        el = np.isin(lab, 1 + np.nonzero(dim >= 0.01 * dim.max())[0])
    return el


def taglia(fogli):
    parti = {}
    for nome, (f, (x0, y0, x1, y1), tipo, sc) in ELEMENTI.items():
        a = fogli[f][y0:y1, x0:x1]
        if tipo == T:
            v = sp.verde(a, 0)
            ys, xs = np.nonzero(~v)
            a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            b = 3 if nome.startswith('bordo') else 2
            a = a[b:-b, b:-b]
            v = sp.verde(a, 0)
            if v.any() and (~v).any():
                _, (iy, ix) = ndimage.distance_transform_edt(v, return_indices=True)
                a = a.copy(); a[v] = a[iy[v], ix[v]]
            el = np.ones(a.shape[:2], bool)
        elif f == 125:
            el = ~sp.verde(a, 1)
        else:
            el = ~sp.verde(a, 2)
            lab, n = ndimage.label(el, structure=np.ones((3, 3)))
            if n > 1:
                dim = ndimage.sum(el, lab, np.arange(1, n + 1))
                soglia = 6 if tipo == 'terra' else 0.02 * dim.max()
                el = np.isin(lab, 1 + np.nonzero(dim >= soglia)[0])
            if nome in CENERE:
                el = senza_cenere(a, el, nome == 'sbarre')
        if isinstance(sc, tuple) and not isinstance(sc[0], str):
            parti[nome] = jp.scala2(a, el, sc[0], sc[1])
        else:
            parti[nome] = sp.scala(a, el, sc)
    return parti


def ricalca(parti):
    out = {}
    vecchie = (bs.W, bs.H)
    for g, chi in GRUPPI:
        sub = {n: p for n, p in parti.items() if chi(n, ELEMENTI[n])}
        L = max(1344, max(m.shape[1] for _, m in sub.values()) + 8)
        area = sum((m.shape[0] + 4) * (m.shape[1] + 4) for _, m in sub.values())
        bs.W, bs.H = L, max(756, int(area * 1.8 / L) + max(m.shape[0] for _, m in sub.values()))
        try:
            pezzi, tela, R = ci.ricalca_tutto(sub)
        finally:
            bs.W, bs.H = vecchie
        out.update(pezzi)
        print('gruppo', g, len(sub), 'pezzi')
    return out


def sabbia_rossa(t, rif):
    """l'orizzonte: la cenere grigia delle dune nei toni della sabbia rossa (le tessere), per luminosita'; il cielo e il
    carbone restano"""
    q = t[..., :3].astype(float)
    mx, mn = q.max(-1), q.min(-1)
    sat = (mx - mn) / np.maximum(mx, 1)
    H = t.shape[0]
    giu = np.arange(H)[:, None] > H * 0.42
    cen = (t[..., 3] > 0) & (sat < 0.12) & (mx > 70) & giu
    toni = np.unique(rif[..., :3].reshape(-1, 3), axis=0)
    lt = toni @ np.array([0.299, 0.587, 0.114])
    ordine = np.argsort(lt)
    toni, lt = toni[ordine], lt[ordine]
    lq = q @ np.array([0.299, 0.587, 0.114])
    lo, hi = np.percentile(lq[cen], 3), np.percentile(lq[cen], 97)
    u = np.clip((lq - lo) / max(1, hi - lo), 0, 1)
    k = np.clip(np.round(u * (len(toni) - 1)).astype(int), 0, len(toni) - 1)
    out = t.copy()
    out[cen, :3] = toni[k[cen]]
    return out


def main():
    fogli = {n: np.asarray(Image.open(p).convert('RGB')) for n, p in zip(FOGLI, sys.argv[1:13])}
    prove = sys.argv[13] if len(sys.argv) > 13 else None
    cache = os.environ.get('VUOTO_CACHE')
    if cache and os.path.exists(cache):
        z = np.load(cache)
        pezzi = {k: z[k] for k in z.files}
    else:
        pezzi = ricalca(taglia(fogli))
        if cache:
            np.savez_compressed(cache, **pezzi)
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    elenco, fatti = {}, {}
    for nome in sorted(pezzi):
        t = pezzi[nome].copy()
        f, _, tipo, _ = ELEMENTI[nome]
        if nome == 'sbarre':                            # (anche dopo il ricalco: la cenere fra le sbarre)
            t[~senza_cenere(t[..., :3], t[..., 3] > 0, True)] = 0
        q = t[..., :3].astype(int)
        mx = np.maximum(q[..., 0], q[..., 2])
        v = (((q[..., 1] - mx > 12) & (q[..., 1] > 50)) | ((q[..., 1] > 28) & (q[..., 1] > 2 * mx + 8))) & \
            (t[..., 3] > 0)
        if v.any():                                     # il verde attorno: trasparente; quello dentro, il vicino
            lab, n = ndimage.label(v)
            fo = t[..., 3] == 0
            bordo = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
            vicino_fondo = set(np.unique(lab[ndimage.binary_dilation(fo) & v]))
            fuori = np.isin(lab, [i for i in (bordo | vicino_fondo) if i])
            if fuori.sum() < 0.5 * (t[..., 3] > 0).sum():
                t[fuori] = 0
            dentro = v & ~fuori
            if dentro.any() and (~v & (t[..., 3] > 0)).any():
                _, (iy, ix) = ndimage.distance_transform_edt(dentro | (t[..., 3] == 0), return_indices=True)
                t[dentro, :3] = t[iy[dentro], ix[dentro], :3]
        if tipo != T:
            if not (t[..., 3] > 0).any():
                print('  VUOTO (saltato):', nome)
                continue
            if f not in (125, 126, 127, 135):
                t = jp.senza_nero(t)
            vis = t[..., 3] > 0
            t[vis, :3] = ci.riduci_colori(t[vis, :3][:, None], 64 if nome in GRANDI else 40)[:, 0]
            ys, xs = np.nonzero(t[..., 3])
            t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        if nome == 'orizzonte':
            t = sabbia_rossa(t, pezzi['sabbia_onde'])
        fp = CART + nome + '.png'
        Image.fromarray(t).save(os.path.join(ART, fp))
        h, w = t.shape[:2]
        elenco[nome] = {'file': fp, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': tipo}
        fatti[nome] = t
        print(' ', nome, w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    with open(os.path.join(ART, CART, 'elementi.json'), 'w') as f:
        json.dump({'_nota': 'Scritto da strumenti/livelli/vuoto_pezzi.py: non toccare a mano.', 'elementi': elenco},
                  f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA')
        ci.foglio_prova({n: t for n, t in fatti.items() if n not in GRANDI}, os.path.join(prove, 'pezzi_vuoto.png'),
                        lei.crop((0, 0, 40, 74)))
        ci.foglio_prova({n: t for n, t in fatti.items() if n in GRANDI}, os.path.join(prove, 'grandi_vuoto.png'),
                        lei.crop((0, 0, 40, 74)))


if __name__ == '__main__':
    main()
