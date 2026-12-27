"""Il parco di Meridia dal disegno di Bru (dicembre 2026: "per meridia nella scena dove appare la nube e c'e' il laghetto,
voglio che sia cosi' la scena con le statue e tutto uguale all'immagine"; non nel repo): la piazza allagata con le
quattro statue d'angelo nell'acqua, le balaustre, la scala in mezzo che sale verso il sentiero fra le cancellate e la
citta', i camminamenti di pietra ai lati con le scalette che scendono nell'acqua, le macerie in basso.

Il disegno e' gia' alla scala di Lei (una statua col piedistallo e' alta 130 px, uno scalino 10): si ricalca a 1:1
(base.ricalca, 1344x756). Le statue sono pezzi tagliati dalla mappa (Lei passa dietro); l'acqua e' bassa e si guada
(`_guado`: i piedi sotto il pelo dell'acqua, la schiuma, le onde, come nella palude). Si cammina sui camminamenti, sulle
scale e nell'acqua; dietro le balaustre e oltre le cancellate no.

  /usr/bin/python3 -I strumenti/livelli/meridia_parco.py DISEGNO [cartella_anteprime]   (1 min)
Scrive art/livelli/meridia_parco.png, _passi, _guado, _prato, _fiori.json, _pezzi.json, .json e le statue in
pezzi/meridia/parco_statua_<n>.png. Le uscite le scrive meridia.py (STANZE['meridia_parco'], 'disegno').
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import base as bs                                # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
NOME = 'meridia_parco'
NOTA = 'Scritto da strumenti/livelli/meridia_parco.py: non toccare a mano.'
W, H = 1344, 756
VASCA = (112, 240, 1234, 756)                    # dentro la vasca, fin dove l'acqua puo' esserci
# le statue: riquadro (sul disegno); il piede e' l'ultima riga del piedistallo
STATUE = [(282, 248, 362, 396), (286, 500, 360, 648), (986, 250, 1062, 396), (990, 510, 1066, 650)]
# dove si cammina oltre all'acqua: poligoni sul disegno
CAMMINO = [
    [(30, 160), (124, 160), (124, 240), (102, 240), (102, 756), (0, 756), (0, 405), (30, 405)],   # a sinistra
    [(0, 680), (280, 680), (280, 756), (0, 756)],                                                  # le pietre in basso
    [(94, 418), (198, 418), (198, 556), (94, 556)],                                                # la scaletta sinistra
    [(1244, 160), (1344, 160), (1344, 756), (1244, 756), (1244, 240)],                              # a destra
    [(1100, 680), (1344, 680), (1344, 756), (1100, 756)],
    [(1150, 424), (1252, 424), (1252, 556), (1150, 556)],                                          # la scaletta destra
    [(566, 152), (784, 152), (784, 252), (566, 252)],                                              # la scala in mezzo
    [(592, 90), (758, 90), (758, 156), (592, 156)],                                                # il sentiero in cima
]
BLOCCHI = [(0, 0, W, 88), (100, 640, 282, 680), (1084, 640, 1246, 680), (280, 684, 424, 756), (936, 684, 1100, 756),
           (0, 140, 30, 405)]


def acqua_di(d):
    """l'acqua: blu scuro dentro la vasca, chiusa (le increspature chiare dentro restano acqua)"""
    q = d.astype(int)
    r, g, b = q[..., 0], q[..., 1], q[..., 2]
    m = (b > r + 18) & (b > g + 6) & ((r + g + b) < 330)
    x0, y0, x1, y1 = VASCA
    v = np.zeros((H, W), bool)
    v[y0:y1, x0:x1] = m[y0:y1, x0:x1]
    v = ndimage.binary_closing(v, iterations=3)
    v = ndimage.binary_fill_holes(v)
    lab, n = ndimage.label(v)
    if n > 1:
        dim = ndimage.sum(v, lab, np.arange(1, n + 1))
        v = np.isin(lab, 1 + np.nonzero(dim >= 0.02 * dim.max())[0])
    return v


def _box_mask(boxes, pad=0):
    m = np.zeros((H, W), bool)
    for x0, y0, x1, y1 in boxes:
        m[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad] = True
    return m


def statue(R, acqua_disegno):
    """ogni statua dalla mappa: dentro il suo riquadro tutto quello che non e' acqua, il pezzo piu' grande"""
    out = []
    for i, (x0, y0, x1, y1) in enumerate(STATUE):
        q = R[y0:y1, x0:x1].astype(int)
        r, g, b = q[..., 0], q[..., 1], q[..., 2]
        acq = (b > r + 18) & (b > g + 6) & ((r + g + b) < 330)
        m = ~acq
        lab, n = ndimage.label(m)
        if n > 1:
            dim = ndimage.sum(m, lab, np.arange(1, n + 1))
            m = lab == 1 + int(np.argmax(dim))
        m = ndimage.binary_fill_holes(m)
        ys, xs = np.nonzero(m)
        t = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        t[m, :3] = R[y0:y1, x0:x1][m]
        t[m, 3] = 255
        t = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        piede = (x0 + xs.min() + t.shape[1] // 2, y0 + ys.max())
        sag = np.zeros((H, W), bool)
        sag[y0:y1, x0:x1] = m
        out.append((t, piede, sag))
    return out


def main():
    d = np.asarray(Image.open(sys.argv[1]).convert('RGB'))
    prove = sys.argv[2] if len(sys.argv) > 2 else None
    if d.shape[:2] != (H, W):
        d = cv2.resize(d, (W, H), interpolation=cv2.INTER_AREA)
    assert (bs.W, bs.H) == (W, H)
    if os.environ.get('RIUSA') and os.path.exists(os.path.join(ART, NOME + '.png')):   # (rifa' solo i passi)
        R = np.asarray(Image.open(os.path.join(ART, NOME + '.png')).convert('RGB'))
    else:
        R, n = bs.ricalca(d, NOME)
        print('ricalco', n, 'colori')
    Image.fromarray(R).save(os.path.join(ART, NOME + '.png'))
    acqua = acqua_di(d)
    cam = Image.new('L', (W, H), 0)
    dr = ImageDraw.Draw(cam)
    for p in CAMMINO:
        dr.polygon(p, fill=255)
    pezzi = []
    os.makedirs(os.path.join(ART, 'pezzi/meridia'), exist_ok=True)
    for i, (t, (fx, fy), sag) in enumerate(statue(R, acqua)):
        f = 'pezzi/meridia/parco_statua_%d.png' % (i + 1)
        Image.fromarray(t).save(os.path.join(ART, f))
        h, w = t.shape[:2]
        pezzi.append([f, int(fx), int(fy), w // 2, h - 1])     # dietro la statua c'e' l'acqua: si guada
    cammina = (np.asarray(cam) > 0) | acqua
    for x0, y0, x1, y1 in BLOCCHI:
        cammina[y0:y1, x0:x1] = False
    for p in pezzi:                                     # i piedistalli
        _, fx, fy, px, py = p
        cammina[fy - 26:fy + 4, fx - px + 2:fx + px - 2] = False
    lab, nn = ndimage.label(cammina)
    PARTENZA = (40, 530)
    ok = lab == lab[PARTENZA[1], PARTENZA[0]]
    assert ok[428:632, 0:12].any(), 'uscita a sinistra fuori dal cammino'
    print('passi', int(ok.sum()), 'acqua', int(acqua.sum()), 'acqua raggiunta', int((acqua & ok).sum()), 'pezzi', len(pezzi))
    im = np.zeros((H, W, 4), np.uint8)
    im[ok] = 255
    Image.fromarray(im).save(os.path.join(ART, NOME + '_passi.png'))
    g = np.zeros((H, W, 4), np.uint8)
    g[acqua] = 255
    Image.fromarray(g).save(os.path.join(ART, NOME + '_guado.png'))
    Image.fromarray(np.zeros((H, W, 4), np.uint8)).save(os.path.join(ART, NOME + '_prato.png'))
    with open(os.path.join(ART, NOME + '_fiori.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'fiori': []}, f)
    with open(os.path.join(ART, NOME + '_pezzi.json'), 'w') as f:
        json.dump({'_nota': NOTA, 'pezzi': sorted(pezzi, key=lambda q: q[2])}, f)
    meta = {'_nota': 'Il parco di Meridia: ricalcato dal disegno di Bru da strumenti/livelli/meridia_parco.py.',
            'nome': 'Il parco', 'mappa': NOME + '.png', 'scala': 1, 'pixel': 1, 'ingrandimento': 2,
            'pezzi': NOME + '_pezzi.json', 'passi': NOME + '_passi.png', 'prato': NOME + '_prato.png',
            'fiori': NOME + '_fiori.json', 'guado': NOME + '_guado.png', 'limiti': [0, 0, W, H],
            'partenza': list(PARTENZA), 'verso': [1, 0], 'nuvole': False, 'panorama': [[0, 88]],
            'stanze': [{'nome': 'Il parco', 'rett': [0, 0, W, H]}]}
    with open(os.path.join(ART, NOME + '.json'), 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    if prove:
        os.makedirs(prove, exist_ok=True)
        s = Image.fromarray(R).convert('RGBA')
        for p in sorted(pezzi, key=lambda q: q[2]):
            s.alpha_composite(Image.open(os.path.join(ART, p[0])).convert('RGBA'), (p[1] - p[3], p[2] - p[4]))
        s.convert('RGB').save(os.path.join(prove, NOME + '.png'))
        vv = np.asarray(s.convert('RGB')).copy()
        vv[~ok] = (vv[~ok] * 0.55 + np.array([200, 0, 0]) * 0.45).astype(np.uint8)
        vv[acqua & ok] = (vv[acqua & ok] * 0.6 + np.array([0, 200, 255]) * 0.4).astype(np.uint8)
        Image.fromarray(vv).save(os.path.join(prove, NOME + '_passi.png'))


if __name__ == '__main__':
    main()
