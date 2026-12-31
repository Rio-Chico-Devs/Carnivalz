"""La grande casa: i calcinacci (31 dicembre 2026; Bru, il corridoio della vecchia "arriva in una zona dove tutto e' crollato,
sarebbe la parte superiore del dead end del piano terra").

    /usr/bin/python3 -I strumenti/livelli/casa_macerie_pezzi.py [cartella_prove]      (1 s, dalla mappa di casa_macerie)

Pietre, travi e mucchi ritagliati a mano dal corridoio crollato disegnato da Bru, 1:1, in pezzi/casa/macerie/. La sua mappa e'
schiarita per la notte dei corridoi (casa_corridoi.py --come-atrio): qui i colori tornano quelli del giorno delle altre stanze
(TINTA). Dove il disegno poggia sul marmo chiaro il ritaglio si stringe fino al contorno scuro."""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import casa_peluche as cp_        # noqa: E402
from casa_scale import ART        # noqa: E402

CART = 'pezzi/casa/macerie/'
TINTA = np.array([.60, .58, .60])
LUCE = np.array([.3, .59, .11])
FORME = {
    'sasso_1': [(356, 249), (363, 243), (368, 242), (375, 247), (377, 256), (370, 262), (366, 263), (357, 257)],
    'sasso_2': [(393, 234), (398, 230), (406, 226), (412, 224), (417, 229), (417, 236), (406, 243), (401, 245), (394, 239)],
    'sasso_3': [(427, 236), (430, 223), (433, 220), (450, 218), (456, 217), (460, 224), (459, 234), (441, 242), (436, 243)],
    'sasso_4': [(507, 221), (511, 217), (518, 216), (522, 220), (520, 226), (513, 229), (508, 226)],
    'sasso_5': [(570, 244), (577, 239), (581, 239), (590, 245), (590, 251), (582, 257), (573, 252)],
    'trave_1': [(368, 239), (374, 235), (380, 236), (406, 251), (416, 259), (411, 262), (409, 268), (402, 265), (383, 253)],
    'trave_2': [(532, 257), (545, 250), (557, 245), (563, 249), (560, 254), (541, 262), (534, 260)],
    'trave_3': [(407, 289), (418, 281), (425, 277), (428, 279), (423, 285), (413, 293), (408, 292)],
    'trave_4': [(546, 273), (550, 273), (562, 281), (566, 286), (560, 289), (550, 281)],
    'trave_lunga': [(540, 118), (546, 121), (551, 122), (546, 135), (534, 159), (522, 183), (516, 186), (511, 181), (519, 164),
                    (530, 142)],
    'mucchio_1': [(361, 175), (378, 166), (387, 168), (396, 180), (396, 170), (403, 160), (412, 156),
                  (420, 161), (420, 169), (428, 167), (439, 173), (440, 178), (449, 184), (450, 190), (443, 197), (433, 196),
                  (434, 207), (421, 217), (412, 212), (398, 206), (394, 216), (387, 221), (377, 216), (377, 209), (372, 199), (362, 192)],
    'mucchio_2': [(523, 189), (532, 178), (547, 168), (562, 174), (564, 180), (574, 178), (589, 186), (592, 197), (582, 209),
                  (572, 205), (569, 211), (556, 211), (549, 206), (540, 209), (526, 201)],
    'mucchio_3': [(426, 131), (437, 124), (463, 125), (471, 133), (482, 141), (485, 150), (479, 158), (471, 157), (472, 164),
                  (464, 168), (459, 163), (459, 176), (450, 183), (440, 176), (434, 168), (425, 161), (418, 146), (420, 137)],
}


def ritaglia(M, nome):
    p = FORME[nome]
    x0, y0 = min(x for x, _ in p) - 2, min(y for _, y in p) - 2
    x1, y1 = max(x for x, _ in p) + 3, max(y for _, y in p) + 3
    im = Image.new('L', (x1 - x0, y1 - y0))
    ImageDraw.Draw(im).polygon([(x - x0, y - y0) for x, y in p], fill=255)
    m = np.asarray(im) > 0
    q = np.clip(M[y0:y1, x0:x1] * TINTA, 0, 255)
    L, r_b = q @ LUCE, q[..., 0] - q[..., 2]
    chiaro = (L > 58) & (r_b < 34) | (r_b > 24) & (q[..., 1] < q[..., 2] + 12) & (L > 34)   # il marmo; la passatoia viola
    croce = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8)
    for _ in range(5):                                                  # dal bordo in dentro fino al contorno scuro
        orlo = m & ~(cv2.erode(m.astype(np.uint8), croce, borderValue=0) > 0)
        via = orlo & chiaro
        if not via.any():
            break
        m &= ~via
    trave = nome.startswith('trave')
    if trave:
        q *= [.80, .86, .92]                                            # il legno meno arancio, come il pavimento
    for _ in range(3 if trave else 0):                                   # il filo chiaro rimasto lungo le travi
        orlo = m & ~(cv2.erode(m.astype(np.uint8), croce, borderValue=0) > 0)
        m &= ~(orlo & (L > 84))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=4)
    m = lb == 1 + int(np.argmax(st[1:, 4]))
    if trave:                                                           # il contorno, scuro e intero
        fuori = cv2.dilate(m.astype(np.uint8), croce) > 0
        q[fuori & ~m] = (30, 22, 16)
        m = fuori
    out = np.zeros(q.shape[:2] + (4,), np.uint8)
    out[..., :3] = np.round(q); out[..., 3] = 255
    out[~m] = 0
    ys, xs = np.nonzero(m)
    out = riduci(out[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
    if trave:
        return out
    out = np.pad(out, ((2, 2), (2, 2), (0, 0)))
    _, vic = cv2.distanceTransformWithLabels((out[..., 3] == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    da = np.zeros(vic.max() + 1, int); da[vic[out[..., 3] > 0]] = np.nonzero((out[..., 3] > 0).ravel())[0]
    out[..., :3] = out[..., :3].reshape(-1, 3)[da[vic]]                  # fuori lo stesso colore del bordo: orlo() lo scurisce
    return cp_.orlo(out)


def riduci(a, massimo=18):
    """pochi toni piatti: i colori del disegno piu' vicini si uniscono"""
    m = a[..., 3] > 0
    c, inv, n = np.unique(a[m][:, :3], axis=0, return_inverse=True, return_counts=True)
    c, n, dove = c.astype(float), n.astype(float), np.arange(len(c))
    vivi = list(range(len(c)))
    while len(vivi) > massimo:
        s = c[vivi]
        D = np.sqrt((((s[:, None] - s[None]) * [.55, .77, .4]) ** 2).sum(-1)) + np.eye(len(vivi)) * 1e9
        i, j = np.unravel_index(np.argmin(D), D.shape)
        x, y = vivi[i], vivi[j]
        if n[x] > n[y]:
            x, y = y, x
        n[y] += n[x]; dove[dove == x] = y; vivi.remove(x)
    out = a.copy(); out[m, :3] = c[dove[inv.reshape(-1)]].astype(np.uint8)
    return out


def strappi():
    """gli strappi della carta (pezzi/casa/interni/strappo_1, fatto per una carta alta 45 px) per le pareti alte 76: 'strappo_alto'
    la carta che pende dalla cornice, 'strappo_lungo' lo squarcio da cima a fondo con le assi scoperte in basso"""
    a = np.asarray(Image.open(os.path.join(ART, 'pezzi/casa/interni/strappo_1.png')).convert('RGBA')).copy()
    h, w = a.shape[:2]                                                   # 46 x 41: a sinistra la goccia, a destra lo squarcio
    alto, basso = a.copy(), a.copy()
    alto[24:] = 0; alto[:, 28:] = 0
    basso[:24, :29] = 0
    riga = lambda y: np.median(np.nonzero(basso[y, 24:, 3])[0])          # noqa: E731  dove passa lo squarcio
    taglio = 28                                                          # fin qui la prima copia, sotto la seconda
    dx = int(round(riga(taglio) - riga(4)))
    lungo = np.zeros((taglio + h - 4, w + 20, 4), np.uint8)
    for q, y0, x0 in ((basso[:taglio], 0, 20), (basso[4:], taglio, 20 + dx)):
        t = lungo[y0:y0 + len(q), x0:x0 + w]; t[q[..., 3] > 0] = q[q[..., 3] > 0]
    out = {}
    for nome, t in (('strappo_alto', alto), ('strappo_lungo', lungo)):
        ys, xs = np.nonzero(t[..., 3])
        out[nome] = t[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out


def main():
    M = np.asarray(Image.open(os.path.join(ART, 'casa_macerie.png')).convert('RGB')).astype(float)
    os.makedirs(os.path.join(ART, CART), exist_ok=True)
    ims = {}
    for nome in FORME:
        ims[nome] = ritaglia(M, nome)
        Image.fromarray(ims[nome]).save(os.path.join(ART, CART + nome + '.png'))
    for nome, t in strappi().items():
        ims[nome] = t
        Image.fromarray(t).save(os.path.join(ART, CART + nome + '.png'))
    print('macerie', {n: a.shape[1::-1] for n, a in ims.items()})
    if len(sys.argv) > 1:
        o = Image.new('RGBA', (1500, 900), (92, 66, 44, 255)); x = y = 8; h = 0
        for a in ims.values():
            im = Image.fromarray(a).resize((a.shape[1] * 5, a.shape[0] * 5), Image.NEAREST)
            if x + im.width > 1490:
                x, y, h = 8, y + h + 10, 0
            o.alpha_composite(im, (x, y)); x += im.width + 14; h = max(h, im.height)
        o.convert('RGB').save(os.path.join(sys.argv[1], 'macerie.png'))


if __name__ == '__main__':
    main()
