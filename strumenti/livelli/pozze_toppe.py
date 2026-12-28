#!/usr/bin/env python3
"""L'entrata della palude (le pozze): via le toppe squadrate (dicembre 2026, Bru: "ripristina la vecchia entrata alla
palude"). La mappa e' quella della v212 (commit BASE), tale e quale; solo dove, tolti gli alberi, il riempimento aveva
tagli dritti, blocchi piatti o resti di foglie, il buco si rifa' con pezzi interi del disegno vero (le pozze fuori dai
vecchi buchi e la palude della pianura, stessa mano e stessi colori), cuciti dove si somigliano (rattoppo.py).

  /usr/bin/python3 -I strumenti/livelli/pozze_toppe.py [anteprime/ [toppe da rifare...] [--scrivi]]   (45 s, 4 processi)

Senza anteprime, o con --scrivi, scrive pozze.png, il guado, il prato e la vita (vita_palude.fai).
"""
import io
import os
import subprocess
import sys

os.environ.setdefault('OMP_NUM_THREADS', '1')
import cv2                       # noqa: E402
import numpy as np               # noqa: E402
from PIL import Image            # noqa: E402
from scipy import ndimage        # noqa: E402

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import pozze as pz               # noqa: E402
import rattoppo as ra            # noqa: E402

ART = os.path.join(QUI, '..', '..', 'art', 'livelli')
BASE = 'be9b5bd'
W, H = 1280, 640
ERBA, TERRA = 1, 2
# le toppe: i buchi, e la guida (la classe voluta: tutta erba, tutta palude, o la palude sopra una linea)
TOPPE = {
    'acqua': ([[(56, 510), (82, 510), (82, 542), (56, 542)],
               [(132, 544), (170, 544), (186, 526), (232, 528), (232, 572), (212, 592), (188, 606), (100, 612), (100, 594),
                (128, 588), (124, 566)]], TERRA),
    'riva': ([[(0, 414), (22, 414), (28, 470), (20, 502), (0, 502)]], TERRA),
    'fango': ([[(134, 406), (178, 406), (178, 444), (116, 446), (134, 430)]], TERRA),
    'blocco': ([[(964, 240), (1030, 232), (1112, 236), (1124, 258), (1116, 288), (1100, 310), (1060, 310), (1040, 316),
                 (1034, 300), (1018, 286), (994, 282), (966, 272)]], TERRA),
    'macchia': ([[(1140, 306), (1140, 288), (1164, 272), (1204, 278), (1208, 300), (1236, 300), (1236, 330), (1246, 350), (1272, 350),
                  (1272, 388), (1172, 388), (1172, 354), (1148, 352)]],
                [(1140, 0), (1280, 0), (1280, 306), (1236, 309), (1205, 313), (1176, 317), (1140, 318)]),
    'quadretto': ([[(406, 592), (452, 592), (452, 630), (406, 630)], [(382, 620), (424, 616), (424, 640), (376, 640)]], ERBA),
    'ombra': ([[(546, 426), (567, 426), (567, 484), (546, 484)]], ERBA),
    'foglie': ([[(1236, 422), (1272, 422), (1272, 448), (1236, 448)]], ERBA),
    'fondo': ([[(1010, 612), (1096, 612), (1096, 640), (1010, 640)], [(1216, 606), (1280, 604), (1280, 640), (1190, 640)]],
              ERBA),
    'punto': ([[(1138, 494), (1156, 494), (1156, 514), (1138, 514)], [(1055, 422), (1088, 422), (1088, 452), (1055, 452)]],
              ERBA),
}
# la palude della pianura: dove non si copia (i buchi delle piante, i sassi bianchi, il legno col muschio)
PIANURA = (0, 262, 560, 640)
NO_PIANURA = [(196, 240, 266, 300), (178, 358, 222, 390), (134, 306, 224, 356), (388, 316, 476, 352), (0, 340, 60, 380),
              (0, 396, 560, 424), (120, 536, 160, 630), (170, 580, 260, 620), (340, 580, 430, 640), (20, 586, 60, 606),
              (206, 530, 250, 560), (320, 452, 350, 468)]


def di_base(nome):
    return Image.open(io.BytesIO(subprocess.run(['git', '-C', QUI, 'show', '%s:art/livelli/%s' % (BASE, nome)],
                                                capture_output=True, check=True).stdout))


def poligono(p, h=H, w=W):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.array(p, np.int32)], 1)
    return m.astype(bool)


def vecchi_buchi():
    """dove stavano le piante tolte (pozze.py): li' il riempimento non e' disegno, non si copia"""
    b = np.zeros((H, W), bool)
    for t in list(pz.PIANTE) + list(pz.VIA):
        a = np.asarray(Image.open(os.path.join(ART, pz.P + t[0] + '.png')).convert('RGBA'))[..., 3] > 0
        m = np.zeros((H + 600, W + 600), bool)
        m[300 + t[2]:300 + t[2] + a.shape[0], 300 + t[1]:300 + t[1] + a.shape[1]] = a
        b |= ndimage.binary_dilation(m[300:-300, 300:-300], np.ones((3, 3)), iterations=8 if 'albero' in t[0] else 6)
    return b


def classi(a):
    """erba (i toni del prato) o palude"""
    e = np.zeros(a.shape[:2], bool)
    for c in np.asarray(pz.RAMPA).astype(int):
        e |= (a.astype(int) == c).all(-1)
    return np.where(cv2.medianBlur(e.astype(np.uint8), 5) > 0, ERBA, TERRA)


def prepara():
    M = np.asarray(di_base('pozze.png').convert('RGB'))
    x0, y0, x1, y1 = PIANURA
    P = np.asarray(Image.open(os.path.join(ART, 'pianura.png')).convert('RGB'))
    tav = np.unique(M.reshape(-1, 3), axis=0)
    c, inv = np.unique(P.reshape(-1, 3), axis=0, return_inverse=True)       # sulla tavolozza delle pozze
    P = tav[np.argmin(((ra.lab(c)[:, None] - ra.lab(tav)[None]) ** 2).sum(-1), 1)][inv.reshape(-1)].reshape(P.shape)
    F = np.zeros((H, W + 10 + x1 - x0, 3), np.uint8)
    buono = np.zeros(F.shape[:2], bool)
    buchi = np.zeros((H, W), bool)
    for ps, _ in TOPPE.values():
        for p in ps:
            buchi |= poligono(p)
    F[:, :W] = M
    b = ~vecchi_buchi() & ~ndimage.binary_dilation(buchi, np.ones((3, 3)), iterations=2)
    b[:236] = False                                               # il bosco in fondo
    b[362:386, 180:220] = False                                   # il sasso bianco
    buono[:, :W] = b
    F[:y1 - y0, W + 10:] = P[y0:y1, x0:x1]
    b = np.ones((H, W), bool)
    for a0, b0, a1, b1 in NO_PIANURA:
        b[b0:b1, a0:a1] = False
    buono[:y1 - y0, W + 10:] = b[y0:y1, x0:x1]
    return M, buchi, F, buono, classi(F)


def toppa(nome):
    M, buchi, F, buono, cl = prepara()
    ps, g = TOPPE[nome]
    b = np.zeros((H, W), bool)
    for p in ps:
        b |= poligono(p)
    guida = np.full((H, W), g) if isinstance(g, int) else np.where(poligono(g), TERRA, ERBA)
    ys, xs = np.nonzero(b)
    m = 40
    s = (slice(max(0, ys.min() - m), min(H, ys.max() + m)), slice(max(0, xs.min() - m), min(W, xs.max() + m)))
    Y0, X0 = s[0].start, s[1].start
    noto = ~buchi[s]
    clM = np.where(noto, 0, guida[s])
    FL, L = ra.lab(F), ra.lab(M)[s]
    rng = np.random.default_rng(sum(map(ord, nome)))
    sp = set()
    for mezzo, quanti in ((14, 40), (8, 40), (5, 24)):
        sp |= set(ra.candidati(L, clM, noto, b[s], FL, buono, cl, quanti, mezzo, rng, 20, solo=True))
    sp = sorted(q for q in sp if abs(q[0] - X0) + abs(q[1] - Y0) > 20)
    et, sp2, zona = ra.cuci(M[s], b[s], np.where(b[s], guida[s], 0), FL, buono, cl, sp, giri=3,
                            pura=ERBA if g != TERRA else None, intoccabile=buchi[s] & ~b[s])
    R, cuc = ra.copia(M[s], et, sp2, zona, F)
    print(nome, 'pixel', int(b.sum()), 'spostamenti', len(sp), flush=True)
    return nome, s, R, zona, cuc


def toppe(anteprime=None, solo=None):
    """la mappa BASE, quella nuova, i pixel toccati; con le anteprime tiene ogni toppa e rifa' solo quelle in 'solo'"""
    from multiprocessing import Pool
    M, buchi, F, buono, cl = prepara()
    out = M.copy()
    cuciture = np.zeros((H, W), bool)
    tocca = buchi.copy()
    with Pool(4) as pool:
        fatte = {q[0]: q[1:] for q in pool.imap_unordered(toppa, solo or list(TOPPE), chunksize=1)}
    for nome in TOPPE:
        f = os.path.join(anteprime, 'toppa_%s.npz' % nome) if anteprime else None
        if nome not in fatte:
            z = np.load(f)
            fatte[nome] = (slice(*z['s'][0]), slice(*z['s'][1])), z['R'], z['zona'], z['cuc']
        s, R, zona, cuc = fatte[nome]
        if f:
            np.savez(f, s=[(t.start, t.stop) for t in s], R=R, zona=zona, cuc=cuc)
        out[s][zona] = R[zona]
        tocca[s] |= zona
        cuciture[s] |= cuc & zona
    # le briciole scure delle foglie tolte, sparse nell'erba: il colore piu' comune attorno
    e = classi(out) == ERBA
    fuori = np.ones((H, W), bool)
    for c in np.asarray(pz.RAMPA).astype(int):
        fuori &= ~(out.astype(int) == c).all(-1)
    lab, n = ndimage.label(fuori, np.ones((3, 3)))
    quanti = np.bincount(lab.ravel(), minlength=n + 1)
    dentro = ndimage.binary_erosion(ndimage.binary_dilation(e, np.ones((3, 3)), iterations=3), np.ones((3, 3)), iterations=6)
    for k in np.nonzero(quanti <= 6)[0]:
        ys, xs = np.nonzero(lab == k)
        if k and dentro[ys, xs].all():
            for y, x in zip(ys, xs):
                q = out[max(0, y - 3):y + 4, max(0, x - 3):x + 4][~fuori[max(0, y - 3):y + 4, max(0, x - 3):x + 4]]
                if len(q):
                    c, t = np.unique(q, axis=0, return_counts=True)
                    out[y, x] = c[np.argmax(t)]
                    tocca[y, x] = True
    if anteprime:
        os.makedirs(anteprime, exist_ok=True)
        Image.fromarray(out).save(os.path.join(anteprime, 'toppe.png'))
        v = out.copy(); v[cuciture] = (255, 0, 0)
        Image.fromarray(v).save(os.path.join(anteprime, 'toppe_cuciture.png'))
        v = F.copy(); v[~buono] = (255, 0, 255)
        Image.fromarray(v).save(os.path.join(anteprime, 'toppe_foglio.png'))
    return M, out, tocca


def scrivi(M, out, tocca):
    """la mappa, il guado (dove l'acqua e' cambiata), il prato, dove si cammina, la vita"""
    guado = np.asarray(di_base('pozze_guado.png').convert('RGBA'))[..., 3] > 127
    passi = np.asarray(di_base('pozze_passi.png').convert('RGBA'))[..., 3] > 127
    prato = np.asarray(di_base('pozze_prato.png').convert('RGBA'))[..., 3] > 127
    # quanto spesso ogni colore, nella mappa di prima, era acqua del guado; poi la maggioranza attorno
    tav, inv, n = np.unique(M.reshape(-1, 3), axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(H, W)
    fra = (np.arange(H)[:, None] > 236) & passi
    acqua = np.bincount(inv[fra], guado[fra], len(tav)) / np.maximum(np.bincount(inv[fra], minlength=len(tav)), 1)
    codice = {tuple(c): k for k, c in enumerate(tav)}
    c, i2 = np.unique(out.reshape(-1, 3), axis=0, return_inverse=True)
    p = np.array([acqua[codice[tuple(q)]] for q in c])[i2.reshape(-1)].reshape(H, W).astype(np.float32)
    nuovo = cv2.GaussianBlur(p, (0, 0), 1.6) > 0.5
    nuovo = ndimage.binary_opening(nuovo, np.ones((3, 3)))
    nuovo = ndimage.binary_closing(nuovo, np.ones((3, 3)))
    guado = np.where(tocca, nuovo & passi, guado)
    lab, k = ndimage.label(guado)
    quanti = np.bincount(lab.ravel(), minlength=k + 1)
    guado &= (quanti[lab] >= 40) | ~tocca
    toni = np.zeros((H, W), bool)
    for t in np.asarray(pz.RAMPA).astype(int):
        toni |= (out.astype(int) == t).all(-1)
    prato = np.where(tocca, toni & (np.arange(H)[:, None] > 236), prato)
    Image.fromarray(out).save(os.path.join(ART, 'pozze.png'))
    for m, nome in ((guado, 'pozze_guado.png'), (prato, 'pozze_prato.png')):
        a = np.zeros((H, W, 4), np.uint8); a[m] = 255
        Image.fromarray(a).save(os.path.join(ART, nome))
    import vita_palude as vp
    vp.fai('pozze')
    print('guado', int(guado.sum()), 'prato', int(prato.sum()), 'colori', len(np.unique(out.reshape(-1, 3), axis=0)))


if __name__ == '__main__':
    a = [q for q in sys.argv[1:] if q != '--scrivi']
    fatto = toppe(a[0] if a else None, a[1:] or None)
    if '--scrivi' in sys.argv or not a:
        scrivi(*fatto)
