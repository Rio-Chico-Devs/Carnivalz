"""La grande casa: il letto a baldacchino dei genitori, piu' grande. Bru (31 dicembre 2026): "il letto dei genitori piu' grande".

  /usr/bin/python3 -I strumenti/livelli/casa_letto.py [cartella_prove]        10 s, dal pezzo del foglio di Bru

Il letto del foglio (casa_interni.py, letto.png, 74 x 104) era un letto a una piazza accanto a Lei: qui e' 1,59 volte tanto, e
ci si dorme in due. I pixel restano della misura di tutti gli altri: il disegno si ingrandisce coi suoi bordi veri (fra un pixel
e l'altro), torna a pochi toni piatti, senza pixel soli, e riprende il contorno scuro di un pixel (casa_peluche.orlo).
Scrive pezzi/casa/interni/letto_grande.png e la sua voce in elementi.json; poi casa_stanze.py e notte.py --zona casa_camera."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_interni as ci    # noqa: E402
import casa_peluche as cp    # noqa: E402

ART = os.path.join(os.path.dirname(os.path.dirname(QUI)), 'art', 'livelli')
W, H = 118, 165
TONI = 34


def ingrandisci(a, w, h):
    m = (a[..., 3] > 0).astype(np.float32)
    f = a[..., :3].astype(np.float32)
    # fuori dal disegno, il colore di dentro piu' vicino: il bordo non si mescola col vuoto
    _, lab = cv2.distanceTransformWithLabels((m == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    di = np.zeros(lab.max() + 1, int)
    di[lab[m > 0]] = np.nonzero((m > 0).ravel())[0]
    f = f.reshape(-1, 3)[di[lab]]
    g = cv2.resize(f, (w, h), interpolation=cv2.INTER_CUBIC)
    mm = cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC) > 0.5
    g += (g - cv2.GaussianBlur(g, (0, 0), 1.1)) * 0.45                  # i bordi di nuovo netti
    return cp.pezzo(cp.tavolozza(np.clip(g, 0, 255), mm, TONI), mm)


def pulisci(a, giri=3, minimo=3):
    """le macchie sotto 'minimo' pixel prendono il colore piu' comune attorno (a parita', il piu' vicino)"""
    m = a[..., 3] > 0
    q = a[..., :3].astype(int)
    c = (q[..., 0] << 16) | (q[..., 1] << 8) | q[..., 2]
    c[~m] = -1
    h, w = c.shape
    for _ in range(giri):
        n = c.copy()
        for col in np.unique(c[m]):
            k, lb, sts, _c = cv2.connectedComponentsWithStats((c == col).astype(np.uint8), connectivity=8)
            for i in np.nonzero(sts[:, 4] < minimo)[0]:
                if i == 0:
                    continue
                for y, x in zip(*np.nonzero(lb == i)):
                    y0, x0 = max(0, y - 1), max(0, x - 1)
                    v = c[y0:y + 2, x0:x + 2]
                    v = v[(v >= 0) & (lb[y0:y + 2, x0:x + 2] != i)]
                    if len(v):
                        u, t = np.unique(v, return_counts=True)
                        d = np.abs(np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], 1) - q[y, x]).sum(1)
                        n[y, x] = u[np.argmax(t * 100 - d)]
        c = n
    out = a.copy()
    out[m, 0], out[m, 1], out[m, 2] = (c[m] >> 16) & 255, (c[m] >> 8) & 255, c[m] & 255
    return out


def sagoma(a):
    """via dal bordo il buio del foglio rimasto negli angoli; le tacche dei montanti richiuse col colore accanto"""
    m = a[..., 3] > 0
    L = a[..., :3].astype(float) @ cp.LUCE
    for _ in range(4):
        fuori = np.pad(~m, 1, constant_values=True).astype(np.uint8)
        tocca = cv2.dilate(fuori, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8))[1:-1, 1:-1] > 0
        m &= ~(tocca & (L < 40))
    q = np.pad(m, 6).astype(np.uint8)
    q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_CLOSE, np.ones((9, 1), np.uint8)), cv2.MORPH_CLOSE, np.ones((1, 3), np.uint8))
    n = q[6:-6, 6:-6] > 0
    _, lab = cv2.distanceTransformWithLabels((~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    di = np.zeros(lab.max() + 1, int)
    di[lab[m]] = np.nonzero(m.ravel())[0]
    return cp.pezzo(a[..., :3].reshape(-1, 3)[di[lab]], n)


def trave(a, y0, y1, x0, x1):
    """una trave liscia: righe intere di un tono solo, il piu' comune della riga"""
    for y in range(y0, y1):
        r = a[y, x0:x1]
        v = r[:, :3].astype(int)
        legno = v[v[:, 0] - v[:, 2] > 24] if (v[:, 0] - v[:, 2] > 24).mean() > 0.4 else v
        u, t = np.unique(legno, axis=0, return_counts=True)
        r[:, :3] = u[t.argmax()]
    return a


def main():
    prove = sys.argv[1] if len(sys.argv) > 1 else None
    a = np.asarray(Image.open(os.path.join(ART, ci.CART, 'letto.png')).convert('RGBA')).copy()
    k = H / a.shape[0]
    t = pulisci(ingrandisci(a, W, H))
    t = trave(t, round(28 * k), round(34 * k), round(5.3 * k), round(69 * k))      # quella del baldacchino
    t = trave(t, round(95.5 * k), round(97.6 * k), round(7 * k), round(68 * k))      # il listello in fondo alla pediera
    t = cp.orlo(sagoma(t))
    f = ci.CART + 'letto_grande.png'
    Image.fromarray(t).save(os.path.join(ART, f))
    h, w = t.shape[:2]
    pe = os.path.join(ART, ci.CART, 'elementi.json')
    with open(pe) as fh:
        elenco = json.load(fh)['elementi']
    elenco['letto_grande'] = {'file': f, 'w': w, 'h': h, 'piede': [w // 2, h - 1], 'tipo': 'in_piedi'}
    ci.scrivi_elenco(elenco)
    print('letto_grande', w, 'x', h, 'colori', len(np.unique(t[t[..., 3] > 0][:, :3], axis=0)))
    if prove:
        os.makedirs(prove, exist_ok=True)
        lei = np.asarray(Image.open(os.path.join(QUI, '..', 'protagonisti', 'lei_chibi', 'davanti_ferma.png')).convert('RGBA'))
        o = Image.new('RGBA', (w + 60, h + 8), (70, 70, 84, 255))
        o.alpha_composite(Image.fromarray(t), (4, 4))
        o.alpha_composite(Image.fromarray(lei[:74, :40]), (w + 14, h - 70))
        o.resize((o.width * 8, o.height * 8), 0).convert('RGB').save(os.path.join(prove, 'letto_grande.png'))


if __name__ == '__main__':
    main()
